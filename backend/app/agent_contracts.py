"""Local contract subsets for planning and recording execution outcomes."""

from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def require_text(value: str) -> str:
    if not value.strip():
        raise ValueError("must contain non-whitespace text")
    return value


def freeze_list(value: object) -> object:
    return tuple(value) if isinstance(value, list) else value


type NonBlankText = Annotated[str, AfterValidator(require_text)]
type TaskId = NonBlankText
type Items[T] = Annotated[tuple[T, ...], BeforeValidator(freeze_list)]

AgentName = Literal[
    "data_engineer", "eda", "visualization", "ml", "business_analyst", "quality_auditor"
]
RequiredAcceptance = Literal["execution_valid", "formal_audit"]
ExecutionOutcome = Literal[
    "succeeded", "not_applicable", "refused", "failed", "timed_out", "interrupted"
]
TaskStatus = Literal[
    "pending", "dependency_wait", "ready", "blocked", "skipped", "superseded",
    "resource_wait", "running", "retry_wait", ExecutionOutcome,
]


class ContractModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class DependencySpec(ContractModel):
    predecessor_task_id: TaskId
    required_acceptance: RequiredAcceptance
    required_output_names: Items[NonBlankText]
    failure_policy_ref: NonBlankText


class TaskSpec(ContractModel):
    """Task fields needed for the structural DAG pass."""

    task_id: TaskId
    spec_version: Annotated[int, Field(gt=0)]
    capability_ref: NonBlankText
    agent_name: AgentName
    purpose: NonBlankText
    dependencies: Items[DependencySpec]
    requiredness: Literal["required", "optional"]


class ExecutionPlan(ContractModel):
    """Embedded analytical graph projection."""

    tasks: Items[TaskSpec]


class IssueDetail(ContractModel):
    code: NonBlankText
    category: NonBlankText
    scope_refs: Items[NonBlankText]
    safe_message: NonBlankText
    origin: NonBlankText
    evidence_refs: Items[NonBlankText]


class ErrorIssue(IssueDetail):
    kind: Literal["error"]
    recovery_class: NonBlankText


class WarningIssue(IssueDetail):
    kind: Literal["warning"]
    severity: NonBlankText
    required_treatment: NonBlankText


class AgentResult(ContractModel):
    """Structural subset of the draft AgentResult, for internal use only."""

    schema_version: Literal["1.0"]
    contract_type: Literal["AgentResult"]
    task_id: TaskId
    agent_name: AgentName
    status: ExecutionOutcome
    finding_refs: Items[NonBlankText]
    metric_refs: Items[NonBlankText]
    evidence_refs: Items[NonBlankText]
    artifact_refs: Items[NonBlankText]
    warnings: Items[WarningIssue]
    errors: Items[ErrorIssue]

    @model_validator(mode="after")
    def validate_outcome(self) -> Self:
        if self.status == "succeeded":
            if self.errors:
                raise ValueError("successful results cannot carry errors")
            return self

        if self.finding_refs or self.metric_refs or self.artifact_refs:
            raise ValueError("unsuccessful results cannot publish findings, metrics or artifacts")
        if self.status == "not_applicable":
            if not self.warnings:
                raise ValueError("not_applicable requires an explanatory warning")
        elif not self.errors:
            raise ValueError(f"{self.status} requires a structured error")
        return self
