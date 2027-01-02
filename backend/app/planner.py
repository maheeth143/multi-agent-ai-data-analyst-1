"""Single-proposal planning. Catalog entries describe capabilities only."""

import json
from dataclasses import dataclass
from types import MappingProxyType

from pydantic import ValidationError

from backend.app.agent_contracts import (
    AgentName,
    DependencySpec,
    ErrorIssue,
    ExecutionPlan,
    TaskSpec,
)
from backend.app.llm_provider import LLMProvider
from backend.app.planning import (
    PlanningFailure,
    PlanningOutcome,
    PlanningProposal,
    PlanningRequest,
    PlanningSuccess,
    SelectionReason,
    ValidatedPlan,
)
from backend.app.task_dag import TaskDAG


@dataclass(frozen=True)
class Capability:
    agent: AgentName
    output: str
    prerequisites: tuple[str, ...] = ()


# One output per capability in the descriptive catalog. Audit covers every selected output.
CATALOG_VERSION = "1.0"
CATALOG = MappingProxyType(
    {
        "quality": Capability("data_engineer", "quality_findings"),
        "prepare": Capability("data_engineer", "prepared_data"),
        "summary": Capability("eda", "statistics", ("prepare",)),
        "chart": Capability("visualization", "chart_artifact", ("summary",)),
        "interpretation": Capability("business_analyst", "claims", ("summary",)),
        "audit": Capability("quality_auditor", "audit_decision"),
    }
)


def provider_request(request: PlanningRequest) -> str:
    return json.dumps(
        {
            "request": request.model_dump(mode="json"),
            "catalog_version": CATALOG_VERSION,
            "capabilities": {
                name: {"agent_name": spec.agent, "requires": spec.prerequisites}
                for name, spec in CATALOG.items()
            },
            "audit_scope": "all_non_audit_tasks",
        },
        sort_keys=True,
    )


def failure(code: str, message: str, status="rejected") -> PlanningFailure:
    recovery = "unsupported" if status == "unsupported" else "invalid_input"
    if code == "PROVIDER_FAILURE":
        recovery = "transient"
    elif code == "POLICY_VIOLATION":
        recovery = "policy"
    return PlanningFailure(
        status=status,
        error=ErrorIssue(
            kind="error",
            code=code,
            category="planning",
            scope_refs=(),
            safe_message=message,
            origin="planner",
            evidence_refs=(),
            recovery_class=recovery,
        ),
    )


def required_capabilities(request: PlanningRequest) -> set[str] | PlanningFailure:
    objective = request.objective
    outcomes = set(objective.requested_outcomes)
    if objective.disposition == "unsupported":
        return failure("UNSUPPORTED_INTENT", "Unsupported objective.", "unsupported")
    if objective.disposition == "ambiguous" or objective.intent == "unknown":
        return failure("NEEDS_INPUT", "Clarify the analytical objective.", "needs_input")
    if objective.intent != "descriptive":
        return failure(
            "ML_DEFERRED", "ML suitability assessment and training are unavailable.", "unsupported"
        )
    if not outcomes:
        return failure("NEEDS_INPUT", "Specify requested outcomes.", "needs_input")
    if outcomes - {"quality", "summary", "chart", "interpretation"}:
        return failure("UNSUPPORTED_INTENT", "Unsupported descriptive outcome.", "unsupported")

    required = outcomes | {"audit"}
    if outcomes - {"quality"}:
        if not request.profile.row_count or not request.profile.has_numeric_columns:
            return failure(
                "PROFILE_INCOMPATIBLE",
                "Numeric summaries require rows and numeric columns.",
                "unsupported",
            )
        required.update(("prepare", "summary"))
    constraints = request.constraints
    if len(required) > constraints.max_tasks or any(
        CATALOG[name].agent not in constraints.allowed_agents for name in required
    ):
        return failure("CONSTRAINT_CONFLICT", "Required capabilities exceed the allowed plan.")
    return required


def _build_graph(proposal: PlanningProposal) -> ExecutionPlan:
    # Unique labels receive local IDs. Duplicate labels share an ID so TaskDAG rejects them.
    ids = {
        label: f"task-{i}" for i, label in enumerate(sorted({t.label for t in proposal.tasks}), 1)
    }
    outputs = {t.label: CATALOG[t.capability_ref].output for t in proposal.tasks}
    tasks = []
    for task in proposal.tasks:
        dependencies = tuple(
            DependencySpec(
                predecessor_task_id=ids.get(label, "unresolved"),
                required_acceptance="execution_valid",
                required_output_names=(outputs[label],) if label in outputs else (),
                failure_policy_ref="policy:stop",
            )
            for label in task.predecessor_labels
        )
        tasks.append(
            TaskSpec(
                task_id=ids[task.label],
                spec_version=1,
                agent_name=task.agent_name,
                capability_ref=task.capability_ref,
                purpose=CATALOG[task.capability_ref].output,
                dependencies=dependencies,
                requiredness=task.requiredness,
            )
        )
    return ExecutionPlan(tasks=tasks)


def _validate_proposal(
    request: PlanningRequest, proposal: PlanningProposal, required: set[str]
) -> PlanningOutcome:
    if len(proposal.tasks) > request.constraints.max_tasks:
        return failure("CONSTRAINT_CONFLICT", "Task count exceeds the request limit.")
    for task in proposal.tasks:
        capability = CATALOG.get(task.capability_ref)
        if capability is None:
            return failure("UNKNOWN_CAPABILITY", "Unknown capability.")
        if task.agent_name != capability.agent:
            return failure("ROLE_MISMATCH", "Role does not own the proposed capability.")

    graph = _build_graph(proposal)
    try:
        TaskDAG(graph)
    except ValueError as exc:
        return failure("INVALID_DAG", str(exc))

    labels = {task.capability_ref: task.label for task in proposal.tasks}
    if "audit" not in labels:
        return failure("AUDIT_REQUIRED", "A final audit is required.")
    if (
        set(labels) != required
        or len(labels) != len(proposal.tasks)
        or set(proposal.requested_coverage) != set(request.objective.requested_outcomes)
    ):
        return failure(
            "COVERAGE_MISMATCH",
            "Propose each required capability once and cover the requested outcomes.",
        )

    for task in proposal.tasks:
        if task.capability_ref == "audit":
            expected = set(labels.values()) - {task.label}
            code = "AUDIT_REQUIRED"
        else:
            expected = {labels[name] for name in CATALOG[task.capability_ref].prerequisites}
            code = "INVALID_INPUTS"
        if set(task.predecessor_labels) != expected or len(task.predecessor_labels) != len(
            expected
        ):
            return failure(code, "Dependency inputs do not match the required scope.")

    omission = SelectionReason(
        agent_name="ml", reason="Descriptive outcomes require no model.", evidence_refs=()
    )
    return PlanningSuccess(
        status="validated", plan=ValidatedPlan(tasks=graph.tasks, omissions=(omission,))
    )


class Planner:
    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    def plan(self, request: PlanningRequest) -> PlanningOutcome:
        required = required_capabilities(request)
        if isinstance(required, PlanningFailure):
            return required
        try:
            response = self.provider.generate_structured(
                provider_request(request), PlanningProposal
            )
            proposal = PlanningProposal.model_validate(
                response.model_dump() if isinstance(response, PlanningProposal) else response
            )
        except ValidationError:
            return failure("INVALID_PROPOSAL", "Invalid provider response schema or agent role.")
        except Exception:
            return failure("PROVIDER_FAILURE", "The provider could not produce a proposal.")
        return _validate_proposal(request, proposal, required)
