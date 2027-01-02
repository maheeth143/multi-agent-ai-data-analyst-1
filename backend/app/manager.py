"""Synchronous control graph. Each invocation owns one private Supervisor."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Protocol, TypedDict

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from pydantic import PositiveInt

from backend.app.agent_contracts import ContractModel, NonBlankText, TaskId
from backend.app.llm_provider import LLMProvider
from backend.app.planner import CATALOG_VERSION, failure
from backend.app.planning import PlanningFailure, PlanningRequest
from backend.app.router import Router, RoutingContext, RoutingOutcome
from backend.app.scheduler import Capacity
from backend.app.supervisor import PlanningStopped, Supervisor
from backend.app.workflow import (
    Budget,
    Completion,
    Dispatch,
    Output,
    PublicationGate,
    WorkflowState,
)


class ExecutionAdapter(Protocol):
    def execute(
        self, dispatch: Dispatch, inputs: tuple[Output, ...], unresolved: tuple[str, ...]
    ) -> Completion:
        """Complete one authorized dispatch or raise InterruptedError on interruption."""
        ...


@dataclass(frozen=True)
class Services:
    provider: LLMProvider
    router: Router
    executor: ExecutionAdapter
    verify: Callable[[Completion], bool]
    replan_provider: LLMProvider | None = None


class Run(ContractModel):
    job_id: NonBlankText
    request: PlanningRequest
    dataset_ready: bool
    authorized: bool
    capacity: Capacity = Capacity()
    budget: Budget = Budget()
    step_limit: PositiveInt = 64


class Outcome(ContractModel):
    job_id: NonBlankText
    reason: NonBlankText
    workflow: WorkflowState | None
    planning_failure: PlanningFailure | None
    publication: PublicationGate | None
    trace: tuple[str, ...]
    steps: int
    batches: tuple[tuple[str, ...], ...]
    decisions: tuple[str, ...]


class Input(TypedDict):
    run: Run


class Final(TypedDict):
    outcome: Outcome


type Phase = Literal["plan", "route", "schedule", "execute", "supervise", "replan", "finalize"]


class Control(Input, total=False):
    """Only run exists at entry. Each phase adds channels through partial updates."""

    services: Services
    job: Supervisor
    failure: PlanningFailure
    routes: dict[TaskId, RoutingOutcome]
    dispatches: tuple[Dispatch, ...]
    results: tuple[Completion, ...]
    trace: tuple[str, ...]
    steps: int
    batches: tuple[tuple[str, ...], ...]
    decisions: tuple[str, ...]
    reason: str
    next_phase: Phase
    outcome: Outcome


def route(state: Control):
    if "job" not in state or "services" not in state:
        raise ValueError("Routing requires a planned job and services")
    router = state["services"].router
    routes = {}
    for task in state["job"].revision.plan.tasks:
        slots = tuple(name for edge in task.dependencies for name in edge.required_output_names)
        context = RoutingContext(
            authorized=state["run"].authorized,
            version=CATALOG_VERSION,
            input_names=slots or ("dataset",),
        )
        routes[task.task_id] = router.route(task, context)
    return {"routes": routes, "next_phase": "schedule"}


def schedule(state: Control):
    if "job" not in state or "routes" not in state:
        raise ValueError("Scheduling requires a job and routes")
    job = state["job"]
    batch = job.dispatch(state["routes"], dataset_ready=state["run"].dataset_ready)
    if not batch:
        # Synchronous runs cannot poll or resume an outstanding attempt.
        if job.active:
            return {"reason": "WAITING_FOR_ACTIVE_WORK", "next_phase": "finalize"}
        return {"next_phase": "finalize"}
    names = tuple(d.route.task.capability_ref for d in batch)
    return {
        "dispatches": batch,
        "batches": state.get("batches", ()) + (names,),
        "next_phase": "execute",
    }


def execute(state: Control):
    if "job" not in state or "services" not in state or "dispatches" not in state:
        raise ValueError("Execution requires a job, services and dispatches")
    job = state["job"]
    results = []
    for dispatch in state["dispatches"]:
        if dispatch not in job.active:
            return {"reason": "STALE_DISPATCH", "next_phase": "finalize"}
        required = {edge.predecessor_task_id for edge in dispatch.route.task.dependencies}
        inputs = tuple(output for output in job.outputs if output.task_id in required)
        try:
            result = state["services"].executor.execute(dispatch, inputs, job.state.unresolved)
        except InterruptedError:
            job.interrupt()
            return {"next_phase": "finalize"}
        except Exception:
            return {"reason": "ADAPTER_FAILURE", "next_phase": "finalize"}
        results.append(result)
    return {"results": tuple(results), "next_phase": "supervise"}


def next_control(job: Supervisor) -> Phase:
    if job.state.phase == "replanning":
        return "replan"
    if job.state.phase == "running":
        return "route"
    return "finalize"


def supervise(state: Control):
    if "job" not in state or "dispatches" not in state or "results" not in state:
        raise ValueError("Supervision requires a job, dispatches and results")
    job = state["job"]
    decisions = list(state.get("decisions", ()))
    for dispatch, result in zip(state["dispatches"], state["results"], strict=True):
        if not isinstance(result, Completion) or result.dispatch != dispatch:
            return {
                "reason": "MISMATCHED_COMPLETION",
                "next_phase": "finalize",
                "decisions": tuple(decisions),
            }
        action = job.complete(result)
        decisions.append(action)
        if dispatch in job.active:
            return {"reason": action, "next_phase": "finalize", "decisions": tuple(decisions)}
        if job.state.phase != "running":
            break
    return {"decisions": tuple(decisions), "next_phase": next_control(job)}


def replan(state: Control):
    if "job" not in state or "services" not in state or "decisions" not in state:
        raise ValueError("Replanning requires a job, services and prior decisions")
    job = state["job"]
    services = state["services"]
    action = job.replan(services.replan_provider or services.provider)
    return {"decisions": state["decisions"] + (action,), "next_phase": next_control(job)}


def finalize(state: Control) -> Final:
    if "trace" not in state or "steps" not in state:
        raise ValueError("Finalization requires a trace and step count")
    job = state.get("job")
    reason = state.get("reason")
    if job is None:
        if "failure" not in state or not reason:
            raise ValueError("Finalization without a job requires a planning failure and reason")
    else:
        if reason and job.state.phase in {"running", "replanning"}:
            job.interrupt()
        reason = reason or job.state.reason
    return {
        "outcome": Outcome(
            job_id=state["run"].job_id,
            reason=reason,
            workflow=job.state if job else None,
            planning_failure=state.get("failure"),
            publication=job.publication() if job else None,
            trace=state["trace"] + ("finalize",),
            steps=state["steps"],
            batches=state.get("batches", ()),
            decisions=state.get("decisions", ()),
        )
    }


class Manager:
    def __init__(self, services: Callable[[Run], Services]):
        def plan(state: Control):
            run = state["run"]
            try:
                if run.authorized is not True:
                    raise PlanningStopped(failure("POLICY_VIOLATION", "Run is not authorized."))
                if run.dataset_ready is not True:
                    raise PlanningStopped(failure("INVALID_INPUT", "Dataset is not ready."))
                ports = services(run)
                job = Supervisor(
                    run.job_id,
                    run.request,
                    ports.provider,
                    ports.verify,
                    capacity=run.capacity,
                    budget=run.budget,
                )
            except PlanningStopped as stop:
                return {
                    "failure": stop.failure,
                    "reason": stop.failure.error.code,
                    "next_phase": "finalize",
                }
            return {"job": job, "services": ports, "next_phase": "route"}

        graph = StateGraph(Control, input_schema=Input, output_schema=Final)
        graph.add_edge(START, "plan")
        transitions = {
            plan: ["route"],
            route: ["schedule"],
            schedule: ["execute"],
            execute: ["supervise"],
            supervise: ["route", "replan"],
            replan: ["route", "replan"],
        }
        for node, destinations in transitions.items():
            graph.add_node(node.__name__, self._bounded(node))
            graph.add_conditional_edges(
                node.__name__,
                lambda state: state["next_phase"],
                [*destinations, "finalize"],
            )
        graph.add_node("finalize", finalize)
        graph.add_edge("finalize", END)
        self._graph = graph.compile()

    @staticmethod
    def _bounded(node):
        def step(state: Control):
            trace = state.get("trace", ()) + (node.__name__,)
            update = node(state)
            if len(trace) >= state["run"].step_limit and update["next_phase"] != "finalize":
                update.update(reason="STEP_LIMIT", next_phase="finalize")
            return {**update, "trace": trace, "steps": len(trace)}

        return step

    def invoke(self, run: Run) -> Outcome:
        with tracing_context(enabled=False, parent=False):
            result = self._graph.invoke(
                {"run": run}, config={"recursion_limit": run.step_limit + 4}
            )
        return result["outcome"]
