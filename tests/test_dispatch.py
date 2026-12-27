from concurrent.futures import ThreadPoolExecutor

import pytest
from pydantic import ValidationError

from backend.app.planner import CATALOG_VERSION
from backend.app.router import Registration, Route, Router, RoutingContext
from backend.app.scheduler import Capacity, Scheduler, TaskState
from demo.demo_dispatch import mock_plan, mock_routes, simulate, simulated_output


def registration(name="mock", **changes):
    values = dict(
        specialist_id=name,
        agent_name="data_engineer",
        capability_ref="quality",
        version=CATALOG_VERSION,
        supported_inputs=["dataset"],
        available=True,
        execution_eligible=True,
    )
    return Registration.model_validate(values | changes)


context = RoutingContext(authorized=True, version=CATALOG_VERSION, input_names=["dataset"])


def test_lexical_choice_after_filtering():
    task = mock_plan(True).tasks[0]
    registrations = [registration("z"), registration("a", available=False), registration("b")]
    for order in (registrations, reversed(registrations)):
        result = Router(order).route(task, context)
        assert isinstance(result, Route)
        assert result.specialist_id == "b"
        assert result.task == task


@pytest.mark.parametrize(
    ("registrations", "change", "ctx", "code"),
    [
        ([], {}, {}, "UNREGISTERED"),
        ([registration()], {"capability_ref": "unknown"}, {}, "UNKNOWN_CAPABILITY"),
        ([registration()], {"agent_name": "eda"}, {}, "ROLE_MISMATCH"),
        ([registration(agent_name="eda")], {}, {}, "ROLE_MISMATCH"),
        ([registration(available=False)], {}, {}, "UNAVAILABLE"),
        ([registration(execution_eligible=False)], {}, {}, "INELIGIBLE"),
        ([registration(version="2")], {}, {}, "UNSUPPORTED_VERSION"),
        ([registration()], {}, {"version": "2"}, "UNSUPPORTED_VERSION"),
        ([registration(supported_inputs=[])], {}, {}, "INCOMPATIBLE_INPUTS"),
        ([registration()], {}, {"input_names": ()}, "INCOMPATIBLE_INPUTS"),
        ([registration()], {}, {"authorized": False}, "UNAUTHORIZED"),
    ],
)
def test_route_rejections(registrations, change, ctx, code):
    task = mock_plan(True).tasks[0].model_copy(update=change)
    result = Router(registrations).route(task, context.model_copy(update=ctx))
    assert result.code == code


def test_independent_auditor():
    with pytest.raises(ValueError, match="multiple roles"):
        Router([registration(), registration(agent_name="quality_auditor", capability_ref="audit")])


@pytest.mark.parametrize("workers", [1, 2])
def test_sales_integration(workers):
    plan = mock_plan()
    before = plan.model_dump_json()
    independent = [["chart"], ["interpretation"]] if workers == 1 else [["chart", "interpretation"]]
    assert simulate(plan, workers) == [["prepare"], ["summary"], *independent, ["audit"]]
    assert plan.model_dump_json() == before
    assert all(r.specialist_id.startswith("mock-") for r in mock_routes(plan).values())


def test_quality_and_terminal():
    plan = mock_plan(True)
    assert simulate(plan, 1) == [["quality"], ["audit"]]
    scheduler = Scheduler(plan)
    for task in plan.tasks:
        scheduler.update(task.task_id, simulated_output(task))
    batch = scheduler.select(mock_routes(plan), dataset_ready=True)
    assert batch.dispatches == batch.blocked == ()


@pytest.mark.parametrize(
    ("state", "reason"),
    [
        (TaskState(phase="succeeded"), "DEPENDENCY_WAIT"),
        (TaskState(phase="succeeded", acceptance="execution_valid"), "MISSING_OUTPUT"),
        (TaskState(phase="succeeded", rejected=True), "PREDECESSOR_BLOCKED"),
        (TaskState(phase="failed"), "PREDECESSOR_BLOCKED"),
        (TaskState(phase="running"), "DEPENDENCY_WAIT"),
    ],
)
def test_blocked_audit(state, reason):
    plan = mock_plan(True)
    scheduler = Scheduler(plan)
    scheduler.update(plan.tasks[0].task_id, state)
    batch = scheduler.select(mock_routes(plan), dataset_ready=True)
    assert not batch.dispatches
    assert batch.blocked[-1].reason == reason


def test_stronger_edge_acceptance():
    plan = mock_plan()
    first, summary, *rest = plan.tasks
    edge = summary.dependencies[0].model_copy(update={"required_acceptance": "formal_audit"})
    summary = summary.model_copy(update={"dependencies": (edge,)})
    plan = plan.model_copy(update={"tasks": (first, summary, *rest)})
    scheduler = Scheduler(plan)
    routes = mock_routes(plan)
    state = simulated_output(first)
    scheduler.update(first.task_id, state)
    assert not scheduler.select(routes, dataset_ready=True).dispatches
    scheduler.update(first.task_id, state.model_copy(update={"acceptance": "formal_audit"}))
    assert scheduler.select(routes, dataset_ready=True).dispatches[0].task == summary


def test_transitive_rejection():
    plan = mock_plan()
    scheduler = Scheduler(plan)
    first, summary = plan.tasks[:2]
    scheduler.update(first.task_id, TaskState(phase="succeeded", rejected=True))
    scheduler.update(summary.task_id, simulated_output(summary))
    assert not scheduler.select(mock_routes(plan), dataset_ready=True).dispatches


def test_occupied_capacity_and_duplicate_prevention():
    plan = mock_plan()
    scheduler = Scheduler(plan)
    routes = mock_routes(plan)
    for task in plan.tasks[:2]:
        scheduler.update(task.task_id, simulated_output(task))
    first = scheduler.select(routes, dataset_ready=True).dispatches[0].task
    for expected in ("RESERVED", "RUNNING"):
        batch = scheduler.select(routes, dataset_ready=True)
        assert not batch.dispatches
        assert {b.reason for b in batch.blocked} == {expected, "CAPACITY", "DEPENDENCY_WAIT"}
        scheduler.update(first.task_id, TaskState(phase="running"))
    scheduler.update(first.task_id, simulated_output(first))
    assert (
        scheduler.select(routes, dataset_ready=True).dispatches[0].task.capability_ref
        == "interpretation"
    )


def test_concurrent_selection_reserves_once():
    plan = mock_plan(True)
    scheduler = Scheduler(plan)
    routes = mock_routes(plan)
    with ThreadPoolExecutor(max_workers=2) as pool:
        batches = list(pool.map(lambda _: scheduler.select(routes, dataset_ready=True), range(4)))
    assert sum(len(batch.dispatches) for batch in batches) == 1


def test_missing_dataset_route_and_unavailable():
    plan = mock_plan(True)
    scheduler = Scheduler(plan)
    routes = mock_routes(plan)
    first, audit = plan.tasks
    assert scheduler.select(routes, dataset_ready=False).blocked[0].reason == "MISSING_DATASET"
    assert scheduler.select({}, dataset_ready=True).blocked[0].reason == "NO_VALID_ROUTE"
    assert not scheduler.select(
        {first.task_id: routes[audit.task_id]}, dataset_ready=True
    ).dispatches
    batch = scheduler.select(mock_routes(plan, "quality"), dataset_ready=True)
    assert not batch.dispatches
    assert batch.blocked[0].reason == "UNAVAILABLE"


def test_audit_waits_for_every_output():
    plan = mock_plan()
    scheduler = Scheduler(plan, Capacity(workers=2))
    for task in plan.tasks[:-2]:
        scheduler.update(task.task_id, simulated_output(task))
    batch = scheduler.select(mock_routes(plan), dataset_ready=True)
    assert [r.task.capability_ref for r in batch.dispatches] == ["interpretation"]
    assert batch.blocked[-1].task_id == plan.tasks[-1].task_id


def test_invalid_capacity_and_state():
    with pytest.raises(ValidationError):
        Capacity(workers=True)
    with pytest.raises(ValidationError):
        TaskState(phase="failed", acceptance="execution_valid")


def test_auditor_cannot_reuse_producer_identity_after_registry_change():
    plan = mock_plan(True)
    scheduler = Scheduler(plan)
    routes = mock_routes(plan)
    producer = scheduler.select(routes, dataset_ready=True).dispatches[0]
    scheduler.update(producer.task.task_id, simulated_output(producer.task))
    audit = plan.tasks[-1]
    registration = Registration(
        specialist_id=producer.specialist_id,
        agent_name="quality_auditor",
        capability_ref="audit",
        version=CATALOG_VERSION,
        supported_inputs=["quality_findings"],
        available=True,
        execution_eligible=True,
    )
    routes[audit.task_id] = Router([registration]).route(
        audit,
        RoutingContext(authorized=True, version=CATALOG_VERSION, input_names=["quality_findings"]),
    )
    batch = scheduler.select(routes, dataset_ready=True)
    assert not batch.dispatches
    assert batch.blocked[0].reason == "AUDITOR_CONFLICT"
