"""Single-writer, in-memory workflow coordination for validated descriptive plans."""

from collections.abc import Callable, Mapping
from uuid import uuid4

from pydantic import TypeAdapter, ValidationError

from backend.app.agent_contracts import AgentResult, NonBlankText, TaskId
from backend.app.llm_provider import LLMProvider
from backend.app.planner import CATALOG, Planner
from backend.app.planning import PlanningFailure, PlanningRequest
from backend.app.router import Route, RoutingOutcome
from backend.app.scheduler import Capacity, Scheduler, TaskState
from backend.app.task_dag import TaskDAG
from backend.app.workflow import (
    Attempt,
    AuditDecision,
    Budget,
    Completion,
    Dispatch,
    Output,
    PublicationGate,
    Revision,
    WorkflowState,
)


def classify(result: AgentResult) -> str:
    classes = {issue.recovery_class for issue in result.errors}
    if result.status == "interrupted":
        return "INTERRUPTED"
    if classes & {"policy", "security", "unauthorized"}:
        return "POLICY_VIOLATION"
    if result.status in {"failed", "timed_out"}:
        if classes == {"transient"}:
            return "TRANSIENT"
        if classes == {"invalid_input"}:
            return "INVALID_INPUT"
    return "PERMANENT_FAILURE"


class PlanningStopped(ValueError):
    def __init__(self, failure: PlanningFailure):
        super().__init__(failure.error.code)
        self.failure = failure


class Supervisor:
    def __init__(
        self,
        job_id: str,
        request: PlanningRequest,
        provider: LLMProvider,
        verify: Callable[[Completion], bool],
        *,
        budget: Budget = Budget(),
        capacity: Capacity = Capacity(),
    ):
        self._job = TypeAdapter(NonBlankText).validate_python(job_id, strict=True)
        initial = Planner(provider).plan(request)
        if isinstance(initial, PlanningFailure):
            raise PlanningStopped(initial)
        self._request = request
        self._verify = verify
        self._budget = budget
        self._capacity = capacity
        self._revisions = [Revision(revision_id=1, plan=initial.plan, reason="INITIAL")]
        self._scheduler = Scheduler(initial.plan, capacity)
        self._active: dict[str, Dispatch] = {}
        self._history: list[Attempt] = []
        self._accepted: dict[TaskId, Completion] = {}
        self._audits: list[AuditDecision] = []
        self._approval: AuditDecision | None = None
        self._unresolved: list[str] = []
        self._retries: dict[str, int] = {}
        self._corrections = self._replans = 0
        self._phase = "running"
        self._reason = "INITIAL"
        self._affected: set[str] = set()

    @property
    def revision(self) -> Revision:
        return self._revisions[-1]

    @property
    def revisions(self) -> tuple[Revision, ...]:
        return tuple(self._revisions)

    @property
    def attempts(self) -> tuple[Attempt, ...]:
        return tuple(self._history)

    @property
    def active(self) -> tuple[Dispatch, ...]:
        return tuple(self._active.values())

    @property
    def audits(self) -> tuple[AuditDecision, ...]:
        return tuple(self._audits)

    @property
    def outputs(self) -> tuple[Output, ...]:
        return tuple(self._accepted[key].output for key in sorted(self._accepted))

    @property
    def state(self) -> WorkflowState:
        return WorkflowState(
            job_id=self._job,
            revision_id=self.revision.revision_id,
            phase=self._phase,
            reason=self._reason,
            retries=sum(self._retries.values()),
            replans=self._replans,
            corrections=self._corrections,
            unresolved=self._unresolved,
        )

    def _require(self, *phases):
        if self._phase not in phases:
            raise ValueError(f"Invalid transition from {self._phase}")

    def _stop(self, reason: str, phase="failed"):
        for pending in self.active:
            self._history.append(Attempt(dispatch=pending, outcome="INTERRUPTED"))
            self._scheduler.update(pending.route.task.task_id, TaskState(phase="interrupted"))
        self._active.clear()
        self._phase, self._reason = phase, reason
        return reason

    def interrupt(self):
        self._require("running", "replanning")
        return self._stop("INTERRUPTED", "interrupted")

    def dispatch(
        self, routes: Mapping[TaskId, RoutingOutcome], *, dataset_ready: bool
    ) -> tuple[Dispatch, ...]:
        self._require("running")
        # A fresh Scheduler cannot see producer identities retained from an earlier revision.
        producers = {item.dispatch.route.specialist_id for item in self._accepted.values()}
        for route in routes.values():
            if (
                isinstance(route, Route)
                and route.task.agent_name == "quality_auditor"
                and route.specialist_id in producers
            ):
                self._stop("POLICY_VIOLATION")
                return ()
        batch = self._scheduler.select(routes, dataset_ready=dataset_ready)
        if not batch.dispatches and not self._active:
            reasons = {item.reason for item in batch.blocked}
            if reasons & {"UNAUTHORIZED", "INELIGIBLE", "AUDITOR_CONFLICT", "ROLE_MISMATCH"}:
                self._stop("POLICY_VIOLATION")
            elif reasons & {"MISSING_DATASET", "INCOMPATIBLE_INPUTS", "MISSING_OUTPUT"}:
                self._stop("INVALID_INPUT")
            else:
                self._stop("SPECIALIST_UNAVAILABLE")
            return ()
        started = []
        for route in batch.dispatches:
            task = route.task
            dispatch = Dispatch(
                job_id=self._job,
                revision_id=self.revision.revision_id,
                attempt_id=uuid4().hex,
                reservation_id=uuid4().hex,
                route=route,
            )
            self._active[task.task_id] = dispatch
            self._scheduler.update(task.task_id, TaskState(phase="running"))
            started.append(dispatch)
        return tuple(started)

    def complete(self, message: Completion | dict) -> str:
        """Only a trusted adapter may supply messages and verify identity, evidence and cleanup."""
        try:
            item = Completion.model_validate(
                message.model_dump() if isinstance(message, Completion) else message
            )
        except ValidationError:
            return "INVALID_RESULT"
        dispatch = item.dispatch
        task = dispatch.route.task
        result = item.result
        if self._active.get(task.task_id) != dispatch:
            return "STALE_OR_DUPLICATE"
        if result.task_id != task.task_id or result.agent_name != task.agent_name:
            return "IDENTITY_MISMATCH"
        try:
            verified = self._verify(item)
        except Exception:
            return "VERIFICATION_FAILED"
        if verified is not True:
            return "UNVERIFIED"
        if result.status == "succeeded":
            outcome = self._validate_success(item)
        elif item.output or item.audit:
            outcome = "INVALID_RESULT"
        else:
            outcome = classify(result)
        del self._active[task.task_id]
        self._history.append(Attempt(dispatch=dispatch, completion=item, outcome=outcome))
        if outcome == "ACCEPTED":
            self._accept(item)
            return outcome
        if outcome == "AUDITED":
            self._scheduler.update(task.task_id, TaskState(phase="succeeded"))
            return self._audit(item.audit)
        if outcome == "TRANSIENT":
            name = task.capability_ref
            count = self._retries.get(name, 0)
            if (
                count >= self._budget.task_retries
                or sum(self._retries.values()) >= self._budget.job_retries
            ):
                self._scheduler.update(task.task_id, TaskState(phase="failed"))
                return self._stop("RETRY_EXHAUSTED")
            self._retries[name] = count + 1
            self._scheduler.update(task.task_id, TaskState(phase="retry_wait"))
            self._scheduler.update(task.task_id, TaskState(phase="ready"))
            self._reason = "RETRY"
            return self._reason
        self._scheduler.update(
            task.task_id, TaskState(phase="interrupted" if outcome == "INTERRUPTED" else "failed")
        )
        if outcome == "INVALID_INPUT":
            return self._request_revision({task.task_id}, outcome)
        if outcome == "INTERRUPTED":
            return self.interrupt()
        return self._stop(outcome)

    def _validate_success(self, item: Completion) -> str:
        task = item.dispatch.route.task
        output = item.output
        if (
            not item.result.evidence_refs
            or not output
            or (
                output.task_id != task.task_id
                or output.attempt_id != item.dispatch.attempt_id
                or output.output_name != CATALOG[task.capability_ref].output
                or output.evidence_refs != item.result.evidence_refs
                or any(
                    a.completion
                    and a.completion.output
                    and a.completion.output.output_ref == output.output_ref
                    for a in self._history
                )
            )
        ):
            return "INVALID_RESULT"
        if item.result.warnings:
            return "BLOCKING_WARNING"
        if task.agent_name != "quality_auditor":
            return "INVALID_RESULT" if item.audit else "ACCEPTED"
        audit = item.audit
        if (
            not audit
            or audit.scope != self.outputs
            or audit.revision_id != self.revision.revision_id
            or audit.audit_id != output.output_ref
            or len(audit.scope) != len(self.revision.plan.tasks) - 1
            or any(
                c.dispatch.route.specialist_id == item.dispatch.route.specialist_id
                for c in self._accepted.values()
            )
        ):
            return "INVALID_AUDIT"
        if audit.outcome == "accepted":
            if audit.findings or audit.resolves_decision_refs != tuple(self._unresolved):
                return "INVALID_AUDIT"
        elif (
            not audit.findings
            or audit.resolves_decision_refs
            or any(
                f.task_id not in self._accepted
                or self._accepted[f.task_id].output.output_ref != f.output_ref
                for f in audit.findings
            )
        ):
            return "INVALID_AUDIT"
        return "AUDITED"

    def _accept(self, item: Completion) -> None:
        output = item.output
        self._accepted[output.task_id] = item
        self._scheduler.update(
            output.task_id,
            TaskState(
                phase="succeeded", acceptance="execution_valid", output_names=[output.output_name]
            ),
        )

    def _audit(self, audit: AuditDecision) -> str:
        self._audits.append(audit)
        if audit.outcome == "accepted":
            self._unresolved.clear()
            self._approval = audit
            self._phase = "analytically_accepted"
            self._reason = "AUDIT_ACCEPTED"
            return self._reason
        self._unresolved.append(audit.audit_id)
        affected = {f.task_id for f in audit.findings}
        if not all(f.correctable for f in audit.findings):
            self._invalidate(affected)
            return self._stop("AUDIT_REJECTED")
        if self._corrections >= self._budget.corrections:
            self._invalidate(affected)
            return self._stop("CORRECTION_EXHAUSTED")
        self._corrections += 1
        self._activate(self.revision.plan, affected, "CORRECTION")
        return "CORRECTION"

    def _invalidate(self, affected):
        self._approval = None
        invalid = set(affected)
        tasks = {t.task_id: t for t in self.revision.plan.tasks}
        for key in TaskDAG(self.revision.plan).topological_order():
            if any(d.predecessor_task_id in invalid for d in tasks[key].dependencies):
                invalid.add(key)
            if key in invalid:
                self._accepted.pop(key, None)

    def _request_revision(self, affected, reason):
        self._invalidate(affected)
        self._affected = affected
        self._stop(reason, "replanning")
        if self._replans >= self._budget.replans:
            return self._stop("REPLAN_EXHAUSTED")
        return "REPLAN_REQUIRED"

    def invalidate(self, task_id: TaskId):
        """Trusted notification that a previously accepted analytical output changed."""
        self._require("running", "analytically_accepted")
        if task_id not in self._accepted:
            raise ValueError("Expected an accepted analytical task")
        return self._request_revision({task_id}, "OUTPUT_CHANGED")

    def replan(self, provider: LLMProvider):
        self._require("replanning")
        self._replans += 1
        result = Planner(provider).plan(self._request)
        if isinstance(result, PlanningFailure):
            if self._replans >= self._budget.replans:
                return self._stop("REPLAN_EXHAUSTED")
            self._reason = result.error.code
            return "REPLAN_REJECTED"
        self._activate(result.plan, self._affected, "REPLANNED")
        return self._reason

    def _activate(self, plan, affected, reason):
        current = {t.task_id: t for t in plan.tasks}
        changed = {t.task_id for t in self.revision.plan.tasks if current.get(t.task_id) != t}
        # Expire revision-local evidence and its dependents before restoring scheduler state.
        expired = {
            task_id
            for task_id, item in self._accepted.items()
            if item.dispatch.route.revision_bound
        }
        self._invalidate(affected | changed | expired)
        self._revisions.append(
            Revision(revision_id=self.revision.revision_id + 1, plan=plan, reason=reason)
        )
        self._scheduler = Scheduler(plan, self._capacity)
        for item in tuple(self._accepted.values()):
            self._accept(item)
        self._phase, self._reason = "running", reason

    def publication(self) -> PublicationGate:
        approved = bool(
            self._phase == "analytically_accepted"
            and self._approval
            and self._approval.revision_id == self.revision.revision_id
            and self._approval.scope == self.outputs
            and not self._unresolved
        )
        blockers = ["REPORT_AUDIT_REQUIRED", "PUBLICATION_AUTHORIZATION_REQUIRED"]
        if not approved:
            blockers.append("CURRENT_ANALYTICAL_APPROVAL_REQUIRED")
        if self._unresolved:
            blockers.append("UNRESOLVED_REJECTION")
        return PublicationGate(analytical_acceptance=approved, blockers=blockers)
