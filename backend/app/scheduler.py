"""One in-memory scheduler per validated plan. No worker execution."""

from collections.abc import Mapping
from threading import Lock
from typing import Self

from pydantic import PositiveInt, model_validator

from backend.app.agent_contracts import (
    ContractModel,
    Items,
    NonBlankText,
    RequiredAcceptance,
    TaskId,
    TaskStatus,
)
from backend.app.planner import CATALOG_VERSION
from backend.app.planning import ValidatedPlan
from backend.app.router import Route, RoutingFailure, RoutingOutcome
from backend.app.task_dag import TaskDAG


class TaskState(ContractModel):
    phase: TaskStatus
    acceptance: RequiredAcceptance | None = None
    output_names: Items[NonBlankText] = ()
    rejected: bool = False

    @model_validator(mode="after")
    def check_acceptance(self) -> Self:
        if self.acceptance and (self.phase != "succeeded" or self.rejected):
            raise ValueError("Only successful, unrejected outputs may carry acceptance")
        return self


class Capacity(ContractModel):
    workers: PositiveInt = 1


class Blocked(ContractModel):
    task_id: TaskId
    reason: NonBlankText


class Selection(ContractModel):
    dispatches: Items[Route]
    blocked: Items[Blocked]


class Scheduler:
    def __init__(self, plan: ValidatedPlan, capacity: Capacity = Capacity()) -> None:
        self._dag = TaskDAG(plan)
        self._tasks = {task.task_id: task for task in plan.tasks}
        self._states = {key: TaskState(phase="pending") for key in self._tasks}
        self._reserved: set[TaskId] = set()
        self._producers: set[str] = set()
        self._capacity = capacity.workers
        self._lock = Lock()

    def update(self, task_id: TaskId, state: TaskState) -> None:
        """Record caller observations. Running or terminal observations consume reservations."""
        with self._lock:
            if task_id not in self._tasks:
                raise KeyError(task_id)
            if state.phase in {
                "running",
                "succeeded",
                "failed",
                "timed_out",
                "interrupted",
                "blocked",
                "skipped",
                "superseded",
                "refused",
                "not_applicable",
            }:
                self._reserved.discard(task_id)
            self._states[task_id] = state

    def select(self, routes: Mapping[TaskId, RoutingOutcome], *, dataset_ready: bool) -> Selection:
        """Reserve selected tasks atomically. Supply current trusted routes on every call."""
        with self._lock:
            running = sum(s.phase == "running" for s in self._states.values())
            slots = self._capacity - running - len(self._reserved)
            # Invalidate downstream acceptance if an upstream output was rejected or lost.
            accepted = {}
            for key in self._dag.topological_order():
                state = self._states[key]
                if state.acceptance and key in self._dag.ready_tasks(
                    accepted, pending_task_ids={key}
                ):
                    if self._outputs_present(key):
                        accepted[key] = state.acceptance
            ready = set(self._dag.ready_tasks(accepted))
            selected = []
            blocked = []
            for key in self._dag.topological_order():
                state = self._states[key]
                if state.phase == "succeeded" and not state.rejected:
                    continue
                route = routes.get(key)
                reason = self._block_reason(key, ready, dataset_ready)
                if reason is None:
                    if isinstance(route, RoutingFailure):
                        reason = route.code
                    elif (
                        not isinstance(route, Route)
                        or route.task != self._tasks[key]
                        or route.version != CATALOG_VERSION
                    ):
                        reason = "NO_VALID_ROUTE"
                    elif (
                        route.task.agent_name == "quality_auditor"
                        and route.specialist_id in self._producers
                    ):
                        reason = "AUDITOR_CONFLICT"
                    elif slots <= 0:
                        reason = "CAPACITY"
                    else:
                        selected.append(route)
                        slots -= 1
                        continue
                blocked.append(Blocked(task_id=key, reason=reason))
            result = Selection(dispatches=selected, blocked=blocked)
            self._reserved.update(route.task.task_id for route in selected)
            self._producers.update(
                route.specialist_id
                for route in selected
                if route.task.agent_name != "quality_auditor"
            )
            return result

    def _outputs_present(self, key: TaskId) -> bool:
        return all(
            set(edge.required_output_names).issubset(
                self._states[edge.predecessor_task_id].output_names
            )
            for edge in self._tasks[key].dependencies
        )

    def _block_reason(self, key: TaskId, ready: set[TaskId], dataset_ready: bool) -> str | None:
        state = self._states[key]
        if key in self._reserved:
            return "RESERVED"
        if state.rejected:
            return "REJECTED"
        if state.phase not in {"pending", "ready", "dependency_wait", "resource_wait"}:
            return state.phase.upper()
        dependencies = self._tasks[key].dependencies
        if not dependencies and dataset_ready is not True:
            return "MISSING_DATASET"
        for edge in dependencies:
            source = self._states[edge.predecessor_task_id]
            if source.rejected or source.phase in {
                "failed",
                "blocked",
                "timed_out",
                "interrupted",
                "refused",
                "skipped",
                "not_applicable",
                "superseded",
            }:
                return "PREDECESSOR_BLOCKED"
            if source.acceptance and not set(edge.required_output_names).issubset(
                source.output_names
            ):
                return "MISSING_OUTPUT"
        if key not in ready:
            return "DEPENDENCY_WAIT"
        return None
