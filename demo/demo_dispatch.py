"""Synthetic planning and dispatch only. No analytical computation or audit decisions."""

import json

from backend.app.llm_provider import MockLLMProvider
from backend.app.planner import CATALOG, CATALOG_VERSION, Planner, provider_request
from backend.app.planning import PlanningRequest, PlanningSuccess, ValidatedPlan
from backend.app.router import Registration, Router, RoutingContext
from backend.app.scheduler import Capacity, Scheduler, TaskState


def mock_inputs(quality=False):
    outcomes = ["quality"] if quality else ["summary", "chart", "interpretation"]
    names = (
        ["quality", "audit"]
        if quality
        else ["prepare", "summary", "chart", "interpretation", "audit"]
    )
    request = PlanningRequest(
        schema_version="1.0",
        contract_type="PlanningRequest",
        objective=dict(
            text="Inspect quality" if quality else "Describe sales",
            intent="descriptive",
            disposition="resolved",
            requested_outcomes=outcomes,
        ),
        profile=dict(profile_id="synthetic", row_count=100, has_numeric_columns=True),
        constraints=dict(
            max_tasks=5, allowed_agents=sorted({CATALOG[name].agent for name in names})
        ),
    )
    tasks = [
        dict(
            label=name,
            capability_ref=name,
            agent_name=CATALOG[name].agent,
            predecessor_labels=names[:-1] if name == "audit" else CATALOG[name].prerequisites,
            requiredness="required",
        )
        for name in names
    ]
    proposal = dict(kind="plan_proposal", tasks=tasks, requested_coverage=outcomes)
    return request, proposal


def mock_plan(quality=False) -> ValidatedPlan:
    request, proposal = mock_inputs(quality)
    provider = MockLLMProvider({provider_request(request): json.dumps(proposal)})
    result = Planner(provider).plan(request)
    if not isinstance(result, PlanningSuccess):
        raise ValueError(result.error.code)
    return result.plan


def mock_routes(plan, unavailable=None):
    registrations = []
    contexts = {}
    for task in plan.tasks:
        inputs = [name for edge in task.dependencies for name in edge.required_output_names] or [
            "dataset"
        ]
        registrations.append(
            Registration(
                specialist_id=f"mock-{task.agent_name}",
                agent_name=task.agent_name,
                capability_ref=task.capability_ref,
                version=CATALOG_VERSION,
                supported_inputs=inputs,
                available=task.capability_ref != unavailable,
                execution_eligible=True,
            )
        )
        contexts[task.task_id] = RoutingContext(
            authorized=True, version=CATALOG_VERSION, input_names=inputs
        )
    router = Router(registrations)
    return {t.task_id: router.route(t, contexts[t.task_id]) for t in plan.tasks}


def simulated_output(task):
    return TaskState(
        phase="succeeded",
        acceptance="execution_valid",
        output_names=[CATALOG[task.capability_ref].output],
    )


def simulate(plan, workers):
    routes = mock_routes(plan)
    scheduler = Scheduler(plan, Capacity(workers=workers))
    waves = []
    for _ in plan.tasks:
        batch = scheduler.select(routes, dataset_ready=True)
        if not batch.dispatches:
            raise RuntimeError(batch.blocked)
        waves.append([r.task.capability_ref for r in batch.dispatches])
        for route in batch.dispatches:
            if route.task.capability_ref == "audit":
                return waves
            scheduler.update(route.task.task_id, simulated_output(route.task))
    raise RuntimeError("Audit never selected")


def main():
    print("SIMULATION ONLY | dispatch selections, no analysis or audit approval")
    sales = mock_plan()
    for workers in (1, 2):
        print("Sales", workers, simulate(sales, workers))
    small = mock_plan(quality=True)
    print("Quality", simulate(small, 1))
    scheduler = Scheduler(small)
    routes = mock_routes(small)
    first = small.tasks[0].task_id
    for label, state in [
        ("unavailable", None),
        ("reserve", None),
        ("repeat", None),
        ("running", TaskState(phase="running")),
        ("unaccepted", TaskState(phase="succeeded")),
    ]:
        if state:
            scheduler.update(first, state)
        current = mock_routes(small, "quality") if label == "unavailable" else routes
        batch = scheduler.select(current, dataset_ready=True)
        print(
            label,
            [r.task.capability_ref for r in batch.dispatches],
            [b.reason for b in batch.blocked],
        )
    failed = Scheduler(small)
    failed.update(first, TaskState(phase="failed"))
    print("Failure", [b.reason for b in failed.select(routes, dataset_ready=True).blocked])


if __name__ == "__main__":
    main()
