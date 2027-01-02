import socket

import pytest
from langsmith import tracing_context
from langsmith.utils import tracing_is_enabled

from backend.app.manager import Control, execute, finalize, replan, route, schedule, supervise
from backend.app.planner import Planner
from backend.app.planning import PlanningFailure
from backend.app.workflow import Budget
from demo.demo_manager import SyntheticAdapter, fixture


def invoke(scenario="sales", workers=2):
    manager, run = fixture(scenario, workers)
    return manager.invoke(run)


@pytest.mark.parametrize(
    "workers,independent",
    [(1, (("chart",), ("interpretation",))), (2, (("chart", "interpretation"),))],
)
def test_compiled_sales_graph(workers, independent):
    result = invoke(workers=workers)
    assert result.trace == ("plan",) + ("route", "schedule", "execute", "supervise") * len(
        result.batches
    ) + ("finalize",)
    assert result.batches == (("prepare",), ("summary",), *independent, ("audit",))
    assert result.workflow is not None and result.publication is not None
    assert result.workflow.phase == "analytically_accepted"
    assert result.publication.analytical_acceptance
    assert not result.publication.eligible
    assert "REPORT_AUDIT_REQUIRED" in result.publication.blockers


def test_quality_plan_immutable_and_independent(monkeypatch):
    plans = []
    original = Planner.plan

    def record(self, request):
        result = original(self, request)
        assert not isinstance(result, PlanningFailure)
        plans.append((result.plan, result.plan.model_dump_json()))
        return result

    monkeypatch.setattr(Planner, "plan", record)
    result = invoke("quality")
    assert result.batches == (("quality",), ("audit",))
    assert len(plans) == 1
    plan, before = plans[0]
    assert plan.model_dump_json() == before


@pytest.mark.parametrize("scenario,reason", [("clarify", "NEEDS_INPUT"), ("ml", "ML_DEFERRED")])
def test_planning_stops_before_router(scenario, reason):
    result = invoke(scenario)
    assert result.trace == ("plan", "finalize")
    assert result.reason == reason
    assert result.steps == 1
    assert result.planning_failure is not None
    assert result.planning_failure.error.code == reason
    assert result.workflow is None and result.publication is None


@pytest.mark.parametrize("node", [route, schedule, execute, supervise, replan, finalize])
def test_run_alone_is_insufficient_after_planning(node):
    _, run = fixture()
    with pytest.raises(ValueError, match="requires"):
        node({"run": run})


def test_finalization_without_job_requires_planning_stop():
    manager, run = fixture("clarify")
    failure = manager.invoke(run).planning_failure
    assert failure is not None
    state: Control = {"run": run, "trace": ("plan",), "steps": 1}
    with pytest.raises(ValueError, match="planning failure and reason"):
        finalize({**state, "reason": failure.error.code})
    with pytest.raises(ValueError, match="planning failure and reason"):
        finalize({**state, "failure": failure})


def test_retry_and_invocation_isolation():
    manager, run = fixture("retry")
    for name in ("one", "two"):
        result = manager.invoke(run.model_copy(update={"job_id": name}))
        assert result.workflow is not None
        assert result.workflow.job_id == name
        assert result.workflow.retries == 1
        assert result.batches[:3] == (("prepare",), ("prepare",), ("summary",))
        assert result.decisions[:2] == ("RETRY", "ACCEPTED")
        assert result.reason == "AUDIT_ACCEPTED"


@pytest.mark.parametrize(
    "scenario,reason,count",
    [
        ("exhaust", "RETRY_EXHAUSTED", 2),
        ("permanent", "PERMANENT_FAILURE", 1),
        ("policy", "POLICY_VIOLATION", 1),
        ("interrupt", "INTERRUPTED", 1),
        ("stale", "MISMATCHED_COMPLETION", 2),
        ("blocked", "SPECIALIST_UNAVAILABLE", 0),
    ],
)
def test_terminal_paths(scenario, reason, count):
    result = invoke(scenario)
    assert result.reason == reason
    assert result.trace.count("execute") == count
    assert result.workflow is not None and result.publication is not None
    assert result.workflow.phase in {"failed", "interrupted"}
    assert not result.publication.analytical_acceptance
    if scenario == "blocked":
        assert result.trace == ("plan", "route", "schedule", "finalize")


def test_rejection_needs_new_audit_and_preserves_unaffected_tasks():
    result = invoke("correct")
    assert result.workflow is not None and result.publication is not None
    assert result.workflow.corrections == 1
    assert result.workflow.revision_id == 2
    assert result.batches[-3:] == (("audit",), ("chart",), ("audit",))
    assert result.decisions[-3:] == ("CORRECTION", "ACCEPTED", "AUDIT_ACCEPTED")
    assert result.publication.analytical_acceptance and not result.publication.eligible


def test_replan_through_supervisor():
    result = invoke("replan")
    assert result.trace[4:7] == ("supervise", "replan", "route")
    assert result.workflow is not None
    assert result.workflow.replans == 1 and result.workflow.revision_id == 2
    assert result.decisions[:2] == ("REPLAN_REQUIRED", "REPLANNED")
    assert result.reason == "AUDIT_ACCEPTED"


def test_invalid_revision_consumes_each_proposal():
    manager, run = fixture("invalid_revision")
    result = manager.invoke(run.model_copy(update={"budget": Budget(replans=2)}))
    assert result.trace[-3:] == ("replan", "replan", "finalize")
    assert result.workflow is not None and result.publication is not None
    assert result.workflow.revision_id == 1
    assert result.workflow.replans == 2 and result.reason == "REPLAN_EXHAUSTED"
    assert not result.publication.eligible


@pytest.mark.parametrize("limit", [1, 3, 4, 5])
def test_step_exhaustion_interrupts_before_further_work(limit):
    manager, run = fixture()
    result = manager.invoke(run.model_copy(update={"step_limit": limit}))
    assert result.workflow is not None and result.publication is not None
    assert result.reason == "STEP_LIMIT" and result.workflow.phase == "interrupted"
    assert result.steps == limit
    assert len(result.trace) == limit + 1 and result.trace[-1] == "finalize"
    assert not result.publication.eligible


@pytest.mark.parametrize(
    "flags,reason,recovery",
    [
        ({"authorized": False}, "POLICY_VIOLATION", "policy"),
        ({"dataset_ready": False}, "INVALID_INPUT", "invalid_input"),
        ({"authorized": False, "dataset_ready": False}, "POLICY_VIOLATION", "policy"),
    ],
)
def test_planning_requires_authorization_and_ready_dataset(monkeypatch, flags, reason, recovery):
    def unexpected_plan(*args):
        pytest.fail("Planning started before authorization and dataset readiness")

    monkeypatch.setattr(Planner, "plan", unexpected_plan)
    manager, run = fixture()
    result = manager.invoke(run.model_copy(update=flags))
    assert result.reason == reason
    assert result.planning_failure.error.recovery_class == recovery
    assert result.trace == ("plan", "finalize")
    assert result.workflow is None and result.publication is None


def test_verifier_failure_cannot_unlock_dependencies(monkeypatch):
    original = SyntheticAdapter.execute

    def without_receipt(self, *args):
        item = original(self, *args)
        self.receipts.clear()
        return item

    monkeypatch.setattr(SyntheticAdapter, "execute", without_receipt)
    result = invoke()
    assert result.reason == "UNVERIFIED"
    assert result.batches == (("prepare",),)


def test_graph_cannot_assign_producer_as_auditor(monkeypatch):
    from backend.app.router import Router

    original = Router.route

    def conflict(self, task, context):
        route = original(self, task, context)
        if task.agent_name == "quality_auditor":
            return route.model_copy(update={"specialist_id": "mock-data_engineer"})
        return route

    monkeypatch.setattr(Router, "route", conflict)
    result = invoke("quality")
    assert result.reason == "POLICY_VIOLATION"
    assert result.batches == (("quality",),)
    assert result.publication is not None
    assert not result.publication.eligible


def test_offline_execution_disables_tracing(monkeypatch):
    connections = []

    def deny(*args):
        connections.append(True)
        raise AssertionError("unexpected network connection")

    monkeypatch.setattr(socket.socket, "connect", deny)
    original = SyntheticAdapter.execute

    def offline(self, *args):
        assert not tracing_is_enabled()
        return original(self, *args)

    monkeypatch.setattr(SyntheticAdapter, "execute", offline)
    with tracing_context(enabled="local"):
        assert invoke().reason == "AUDIT_ACCEPTED"
    assert not connections
