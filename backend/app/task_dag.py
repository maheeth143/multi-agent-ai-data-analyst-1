"""Deterministic structural validation and readiness for a plan's task DAG."""

from collections.abc import Mapping, Set
from graphlib import CycleError, TopologicalSorter

from backend.app.agent_contracts import ExecutionPlan, RequiredAcceptance, TaskId, TaskSpec


class TaskDAG:
    def __init__(self, plan: ExecutionPlan) -> None:
        tasks: dict[TaskId, TaskSpec] = {}
        for task in plan.tasks:
            if task.task_id in tasks:
                raise ValueError(f"duplicate task ID: {task.task_id}")
            tasks[task.task_id] = task

        sorter: TopologicalSorter[TaskId] = TopologicalSorter()
        for task_id in sorted(tasks):
            predecessors = set()
            for dependency in tasks[task_id].dependencies:
                predecessor = dependency.predecessor_task_id
                if predecessor == task_id:
                    raise ValueError(f"task {task_id} depends on itself")
                if predecessor not in tasks:
                    raise ValueError(f"task {task_id} references missing dependency {predecessor}")
                predecessors.add(predecessor)
            sorter.add(task_id, *sorted(predecessors))

        try:
            sorter.prepare()
        except CycleError as exc:
            cycle = " -> ".join(exc.args[1])
            raise ValueError(f"task dependency cycle: {cycle}") from exc

        order = []
        while sorter.is_active():
            wave = sorted(sorter.get_ready())
            order.extend(wave)
            sorter.done(*wave)
        self._tasks = tasks
        self._order = tuple(order)

    def topological_order(self) -> tuple[TaskId, ...]:
        """Return task IDs in dependency waves, ordered lexically within each wave."""
        return self._order

    def ready_tasks(
        self,
        accepted: Mapping[TaskId, RequiredAcceptance],
        *,
        pending_task_ids: Set[TaskId] | None = None,
    ) -> tuple[TaskId, ...]:
        """Return candidates whose predecessors have the supplied acceptance levels.

        Acceptance and pending IDs come from the caller's current state. A formal audit
        satisfies an execution-valid edge. Output, lineage and policy checks belong
        to the caller before dispatch.
        """
        return tuple(
            task_id
            for task_id in self._order
            if task_id not in accepted
            and (pending_task_ids is None or task_id in pending_task_ids)
            and all(
                accepted.get(dependency.predecessor_task_id) == "formal_audit"
                or (
                    dependency.required_acceptance == "execution_valid"
                    and accepted.get(dependency.predecessor_task_id) == "execution_valid"
                )
                for dependency in self._tasks[task_id].dependencies
            )
        )
