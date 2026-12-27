"""Internal planning projections. Objective interpretation belongs to the caller."""

from typing import Annotated, Literal

from pydantic import Field

from backend.app.agent_contracts import (
    AgentName,
    ContractModel,
    ErrorIssue,
    ExecutionPlan,
    Items,
    NonBlankText,
)

type Label = Annotated[str, Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,47}$")]
type ShortText = Annotated[NonBlankText, Field(max_length=100)]


class DatasetProfile(ContractModel):
    profile_id: ShortText
    row_count: Annotated[int, Field(ge=0, le=2**63 - 1)]
    has_numeric_columns: bool


class AnalyticalObjective(ContractModel):
    text: Annotated[NonBlankText, Field(max_length=2000)]
    disposition: Literal["resolved", "ambiguous", "unsupported"]
    intent: Literal["descriptive", "classification", "regression", "clustering", "unknown"]
    requested_outcomes: Annotated[Items[ShortText], Field(max_length=8)]


class PlanningConstraints(ContractModel):
    max_tasks: Annotated[int, Field(ge=1, le=32)]
    allowed_agents: Annotated[Items[AgentName], Field(max_length=6)]


class PlanningRequest(ContractModel):
    schema_version: Literal["1.0"]
    contract_type: Literal["PlanningRequest"]
    objective: AnalyticalObjective
    profile: DatasetProfile
    constraints: PlanningConstraints


class TaskProposal(ContractModel):
    label: Label
    agent_name: AgentName
    capability_ref: ShortText
    predecessor_labels: Annotated[Items[Label], Field(max_length=32)]
    requiredness: Literal["required"]


class PlanningProposal(ContractModel):
    kind: Literal["plan_proposal"]
    tasks: Annotated[Items[TaskProposal], Field(min_length=1, max_length=32)]
    requested_coverage: Annotated[Items[ShortText], Field(max_length=8)]


class SelectionReason(ContractModel):
    agent_name: Literal["ml"]
    reason: NonBlankText
    evidence_refs: Items[NonBlankText]


class ValidatedPlan(ExecutionPlan):
    omissions: Items[SelectionReason]


class PlanningSuccess(ContractModel):
    status: Literal["validated"]
    plan: ValidatedPlan


class PlanningFailure(ContractModel):
    status: Literal["rejected", "unsupported", "needs_input"]
    error: ErrorIssue


type PlanningOutcome = PlanningSuccess | PlanningFailure
