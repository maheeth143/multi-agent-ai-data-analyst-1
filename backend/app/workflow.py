"""Immutable local workflow records. References identify individual output versions."""

from typing import Literal

from pydantic import NonNegativeInt, PositiveInt

from backend.app.agent_contracts import AgentResult, ContractModel, Items, NonBlankText, TaskId
from backend.app.planning import ValidatedPlan
from backend.app.router import Route


class Budget(ContractModel):
    task_retries: NonNegativeInt = 1
    job_retries: NonNegativeInt = 2
    replans: NonNegativeInt = 1
    corrections: NonNegativeInt = 1


class Revision(ContractModel):
    revision_id: PositiveInt
    plan: ValidatedPlan
    reason: NonBlankText


class Dispatch(ContractModel):
    job_id: NonBlankText
    revision_id: PositiveInt
    attempt_id: NonBlankText
    reservation_id: NonBlankText
    route: Route


class Output(ContractModel):
    task_id: TaskId
    attempt_id: NonBlankText
    output_name: NonBlankText
    output_ref: NonBlankText
    evidence_refs: Items[NonBlankText]


class Finding(ContractModel):
    task_id: TaskId
    output_ref: NonBlankText
    code: NonBlankText
    correctable: bool


class AuditDecision(ContractModel):
    audit_id: NonBlankText
    revision_id: PositiveInt
    outcome: Literal["accepted", "rejected"]
    scope: Items[Output]
    findings: Items[Finding]
    resolves_decision_refs: Items[NonBlankText]


class Completion(ContractModel):
    dispatch: Dispatch
    result: AgentResult
    output: Output | None = None
    audit: AuditDecision | None = None


class Attempt(ContractModel):
    dispatch: Dispatch
    outcome: NonBlankText
    completion: Completion | None = None


class WorkflowState(ContractModel):
    job_id: NonBlankText
    revision_id: PositiveInt
    phase: Literal["running", "replanning", "analytically_accepted", "failed", "interrupted"]
    reason: NonBlankText
    retries: NonNegativeInt
    replans: NonNegativeInt
    corrections: NonNegativeInt
    unresolved: Items[NonBlankText]


class PublicationGate(ContractModel):
    analytical_acceptance: bool
    eligible: Literal[False] = False
    blockers: Items[NonBlankText]
