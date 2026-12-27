import pytest

from backend.app.workflow import Budget
from demo.demo_dispatch import mock_routes
from demo.demo_supervisor import Simulation


def test_sales_completion_separates_publication():
    sim = Simulation()
    assert not sim.job.publication().analytical_acceptance
    waves, action = sim.finish()
    assert waves == [["prepare"], ["summary"], ["chart", "interpretation"], ["audit"]]
    assert action == "AUDIT_ACCEPTED"
    gate = sim.job.publication()
    assert gate.analytical_acceptance and not gate.eligible
    assert "REPORT_AUDIT_REQUIRED" in gate.blockers
    assert len(sim.job.attempts) == 5 and not sim.job.active
    with pytest.raises(ValueError, match="Invalid transition"):
        sim.dispatch()


@pytest.mark.parametrize(
    "field",
    [
        "job_id",
        "revision_id",
        "attempt_id",
        "reservation_id",
        "specialist_id",
        "task_id",
        "agent_name",
    ],
)
def test_wrong_identity_leaves_reservation_active(field):
    sim = Simulation()
    dispatch = sim.dispatch()[0]
    item = sim.result(dispatch)
    raw = item.model_dump()
    if field == "specialist_id":
        raw["dispatch"]["route"][field] = "impostor"
    elif field in {"task_id", "agent_name"}:
        raw["result"][field] = "eda"
    else:
        raw["dispatch"][field] = 2 if field == "revision_id" else "other"
    assert sim.job.complete(raw) in {"STALE_OR_DUPLICATE", "IDENTITY_MISMATCH"}
    assert sim.job.active == (dispatch,) and sim.dispatch() == ()
    assert sim.job.complete(item) == "ACCEPTED"
    assert sim.job.complete(item) == "STALE_OR_DUPLICATE"
    assert len(sim.job.attempts) == 1


def test_result_requires_independent_receipt_and_strict_schema():
    sim = Simulation()
    item = sim.result(sim.dispatch()[0])
    raw = item.model_dump()
    raw["accepted"] = True
    assert sim.job.complete(raw) == "INVALID_RESULT"
    sim.receipts.clear()
    assert sim.job.complete(item) == "UNVERIFIED"
    assert not sim.job.outputs and sim.dispatch() == ()


@pytest.mark.parametrize(
    "change", [{"output_name": "wrong"}, {"evidence_refs": ()}, {"attempt_id": "obsolete"}]
)
def test_inconsistent_verified_output_is_terminal(change):
    sim = Simulation()
    item = sim.result(sim.dispatch()[0])
    item = item.model_copy(update={"output": item.output.model_copy(update=change)})
    sim.receipts[item.dispatch.attempt_id] = item
    assert sim.job.complete(item) == "INVALID_RESULT"
    assert sim.job.state.phase == "failed" and not sim.job.outputs


def test_retry_preserves_history_and_releases_slot():
    sim = Simulation()
    first = sim.result(sim.dispatch()[0], "transient")
    assert sim.job.complete(first) == "RETRY"
    (second,) = sim.dispatch()
    assert second.route == first.dispatch.route
    assert second.attempt_id != first.dispatch.attempt_id
    assert second.reservation_id != first.dispatch.reservation_id
    assert sim.job.complete(first) == "STALE_OR_DUPLICATE"
    assert not sim.job.outputs
    assert sim.job.complete(sim.result(second)) == "ACCEPTED"
    assert sim.dispatch()[0].route.task.capability_ref == "summary"
    assert sim.job.attempts[0].completion == first


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        ("policy", "POLICY_VIOLATION"),
        ("permanent", "PERMANENT_FAILURE"),
        ("security", "POLICY_VIOLATION"),
    ],
)
def test_no_blind_retry(failure, reason):
    sim = Simulation()
    assert sim.job.complete(sim.result(sim.dispatch()[0], failure)) == reason
    assert sim.job.state.retries == 0 and sim.job.state.phase == "failed"


def test_retry_budget_per_task():
    sim = Simulation()
    for expected in ("RETRY", "RETRY_EXHAUSTED"):
        assert sim.job.complete(sim.result(sim.dispatch()[0], "transient")) == expected
    assert len(sim.job.attempts) == 2
    assert sim.job.state.phase == "failed"
    with pytest.raises(ValueError):
        sim.dispatch()


def test_job_limit_spans_capabilities():
    sim = Simulation(Budget(job_retries=1))
    for failure, action in [
        ("transient", "RETRY"),
        (None, "ACCEPTED"),
        ("transient", "RETRY_EXHAUSTED"),
    ]:
        assert sim.job.complete(sim.result(sim.dispatch()[0], failure)) == action
    assert sim.job.state.retries == 1


def test_unavailable_implementation():
    sim = Simulation()
    assert not sim.job.dispatch(mock_routes(sim.job.revision.plan, "prepare"), dataset_ready=True)
    assert sim.job.state.reason == "SPECIALIST_UNAVAILABLE"


def test_revision_budget_counts_rejections_and_keeps_original():
    sim = Simulation(Budget(replans=2))
    original = sim.job.revision
    with pytest.raises(ValueError):
        sim.job.replan(sim.provider(sim.proposal))
    invalid = sim.result(sim.dispatch()[0], "invalid_input")
    assert sim.job.complete(invalid) == "REPLAN_REQUIRED"
    without_audit = {**sim.proposal, "tasks": sim.proposal["tasks"][:-1]}
    assert sim.job.replan(sim.provider(without_audit)) == "REPLAN_REJECTED"
    assert sim.job.revisions == (original,)
    assert sim.job.replan(sim.provider(sim.proposal)) == "REPLANNED"
    assert sim.job.revisions[0] == original and sim.job.revision.revision_id == 2
    new = sim.dispatch()[0]
    assert sim.job.complete(invalid) == "STALE_OR_DUPLICATE"
    assert sim.job.active == (new,)
    assert sim.job.complete(sim.result(new, "invalid_input")) == "REPLAN_EXHAUSTED"


def test_replan_invalidates_dependents_and_approval():
    sim = Simulation()
    sim.finish()
    approval = sim.job.attempts[-1].completion
    outputs = {o.output_name: o for o in sim.job.outputs}
    sim.job.invalidate(outputs["statistics"].task_id)
    assert not sim.job.publication().analytical_acceptance
    assert sim.job.outputs == (outputs["prepared_data"],)
    sim.job.replan(sim.provider(sim.proposal))
    assert sim.job.complete(approval) == "STALE_OR_DUPLICATE"
    assert not sim.job.publication().eligible
    assert sim.finish()[0] == [["summary"], ["chart", "interpretation"], ["audit"]]


def test_rejection_requires_correction_and_current_reaudit():
    sim = Simulation()
    assert sim.finish("chart_artifact")[1] == "CORRECTION"
    rejected = sim.job.attempts[-1].completion
    assert "UNRESOLVED_REJECTION" in sim.job.publication().blockers
    preserved = sim.job.outputs
    assert len(preserved) == 3
    assert sim.job.complete(rejected) == "STALE_OR_DUPLICATE"
    assert sim.finish() == ([["chart"], ["audit"]], "AUDIT_ACCEPTED")
    current = sim.job.attempts[-1].completion.audit
    assert current.resolves_decision_refs == (rejected.audit.audit_id,)
    assert set(preserved) < set(current.scope)
    assert current.scope != rejected.audit.scope
    assert sim.job.publication().analytical_acceptance


@pytest.mark.parametrize("field", ["scope", "revision_id", "resolves_decision_refs"])
def test_stale_or_incomplete_audit_cannot_clear_rejection(field):
    sim = Simulation(quality=True)
    sim.finish("quality_findings")
    prior = sim.job.attempts[-1].completion.audit
    sim.job.complete(sim.result(sim.dispatch()[0]))
    item = sim.result(sim.dispatch()[0])
    change = {field: getattr(prior, field)}
    item = item.model_copy(update={"audit": item.audit.model_copy(update=change)})
    sim.receipts[item.dispatch.attempt_id] = item
    assert sim.job.complete(item) == "INVALID_AUDIT"
    assert sim.job.state.unresolved and not sim.job.publication().analytical_acceptance


def test_correction_limit_and_terminal_rejection():
    sim = Simulation(quality=True)
    assert sim.finish("quality_findings")[1] == "CORRECTION"
    assert sim.finish("quality_findings")[1] == "CORRECTION_EXHAUSTED"
    assert sim.job.state.phase == "failed" and not sim.job.outputs
    assert not sim.job.publication().eligible


def test_interruption_reconciles_parallel_attempts():
    sim = Simulation()
    for _ in range(2):
        sim.job.complete(sim.result(sim.dispatch()[0]))
    pending = [sim.result(d) for d in sim.dispatch()]
    assert len(pending) == 2
    sim.job.interrupt()
    assert not sim.job.active and sim.job.state.phase == "interrupted"
    assert all(sim.job.complete(message) == "STALE_OR_DUPLICATE" for message in pending)
    assert all(a.outcome == "INTERRUPTED" for a in sim.job.attempts[-2:])
    with pytest.raises(ValueError):
        sim.dispatch()


def test_changed_task_identity_disallows_reuse():
    sim = Simulation()
    sim.finish()
    sim.job.invalidate(
        next(o.task_id for o in sim.job.outputs if o.output_name == "chart_artifact")
    )
    for task in sim.proposal["tasks"]:
        if task["label"] == "prepare":
            task["label"] = "aaa"
        task["predecessor_labels"] = [
            "aaa" if name == "prepare" else name for name in task["predecessor_labels"]
        ]
    assert sim.job.replan(sim.provider(sim.proposal)) == "REPLANNED"
    assert not sim.job.outputs
    assert sim.dispatch()[0].route.task.capability_ref == "prepare"


def test_retained_producer_cannot_audit_after_revision():
    sim = Simulation()
    sim.finish("chart_artifact")
    routes = mock_routes(sim.job.revision.plan)
    audit = next(t for t in sim.job.revision.plan.tasks if t.capability_ref == "audit")
    routes[audit.task_id] = routes[audit.task_id].model_copy(update={"specialist_id": "mock-eda"})
    assert not sim.job.dispatch(routes, dataset_ready=True)
    assert sim.job.state.reason == "POLICY_VIOLATION"


def test_blocking_warning_prevents_acceptance():
    sim = Simulation()
    item = sim.result(sim.dispatch()[0])
    raw = item.model_dump()
    raw["result"]["warnings"] = [
        dict(
            kind="warning",
            code="MISSING",
            category="analysis",
            scope_refs=[],
            safe_message="Missing data",
            origin="simulation",
            evidence_refs=[],
            severity="limitation",
            required_treatment="block",
        )
    ]
    sim.receipts[item.dispatch.attempt_id] = type(item).model_validate(raw)
    assert sim.job.complete(raw) == "BLOCKING_WARNING"
    assert not sim.job.publication().analytical_acceptance


def test_noncorrectable_rejection_stops():
    sim = Simulation(quality=True)
    sim.job.complete(sim.result(sim.dispatch()[0]))
    rejection = sim.result(sim.dispatch()[0], reject="quality_findings", correctable=False)
    assert sim.job.complete(rejection) == "AUDIT_REJECTED"
    assert sim.job.audits == (rejection.audit,)
    assert sim.job.state.corrections == 0
    assert not sim.job.publication().eligible
