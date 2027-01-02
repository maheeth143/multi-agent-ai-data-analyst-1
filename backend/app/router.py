"""Resolve a task against an explicit snapshot of trusted registrations."""

from collections.abc import Iterable
from typing import Literal

from backend.app.agent_contracts import (
    AgentName,
    ContractModel,
    Items,
    NonBlankText,
    TaskId,
    TaskSpec,
)
from backend.app.planner import CATALOG, CATALOG_VERSION


class Registration(ContractModel):
    specialist_id: NonBlankText
    agent_name: AgentName
    capability_ref: NonBlankText
    version: NonBlankText
    supported_inputs: Items[NonBlankText]
    available: bool
    execution_eligible: bool


class RoutingContext(ContractModel):
    authorized: bool
    version: NonBlankText
    input_names: Items[NonBlankText]


class Route(ContractModel):
    task: TaskSpec
    specialist_id: NonBlankText
    version: NonBlankText
    revision_bound: bool = False


class RoutingFailure(ContractModel):
    task_id: TaskId
    code: Literal[
        "UNKNOWN_CAPABILITY",
        "ROLE_MISMATCH",
        "UNAUTHORIZED",
        "UNSUPPORTED_VERSION",
        "UNREGISTERED",
        "UNAVAILABLE",
        "INCOMPATIBLE_INPUTS",
        "INELIGIBLE",
    ]


type RoutingOutcome = Route | RoutingFailure


class Router:
    def __init__(
        self, registrations: Iterable[Registration], *, revision_bound: bool = False
    ) -> None:
        # The trusted executor's evidence store determines the lifetime of its outputs.
        self._revision_bound = revision_bound
        self._registrations = sorted(registrations, key=lambda r: r.specialist_id)
        roles = {}
        for registration in self._registrations:
            if (
                roles.setdefault(registration.specialist_id, registration.agent_name)
                != registration.agent_name
            ):
                raise ValueError("A specialist identity cannot represent multiple roles")

    def route(self, task: TaskSpec, context: RoutingContext) -> RoutingOutcome:
        """Select the lexically first eligible specialist ID. Inputs describe slots only."""

        def reject(code: str) -> RoutingFailure:
            return RoutingFailure(task_id=task.task_id, code=code)

        capability = CATALOG.get(task.capability_ref)
        if capability is None:
            return reject("UNKNOWN_CAPABILITY")
        if task.agent_name != capability.agent:
            return reject("ROLE_MISMATCH")
        if not context.authorized:
            return reject("UNAUTHORIZED")
        if context.version != CATALOG_VERSION:
            return reject("UNSUPPORTED_VERSION")
        required = {name for edge in task.dependencies for name in edge.required_output_names}
        if not required:
            required = {"dataset"}
        if required != set(context.input_names):
            return reject("INCOMPATIBLE_INPUTS")

        candidates = [r for r in self._registrations if r.capability_ref == task.capability_ref]
        if not candidates:
            return reject("UNREGISTERED")
        candidates = [r for r in candidates if r.agent_name == task.agent_name]
        if not candidates:
            return reject("ROLE_MISMATCH")
        candidates = [r for r in candidates if r.version == context.version]
        if not candidates:
            return reject("UNSUPPORTED_VERSION")
        candidates = [r for r in candidates if required <= set(r.supported_inputs)]
        if not candidates:
            return reject("INCOMPATIBLE_INPUTS")
        candidates = [r for r in candidates if r.execution_eligible]
        if not candidates:
            return reject("INELIGIBLE")
        for candidate in candidates:
            if candidate.available:
                return Route(
                    task=task,
                    specialist_id=candidate.specialist_id,
                    version=context.version,
                    revision_bound=self._revision_bound,
                )
        return reject("UNAVAILABLE")
