import socket
from pathlib import Path

import pytest

from backend.app.csv_quality import CSV_QUALITY, CSVQualityAdapter
from backend.app.manager import Manager, Services
from backend.app.router import Registration, Router
from backend.app.workflow import Completion
from demo.demo_csv_quality import SAMPLE, quality_plan, run_fixture
from demo.demo_supervisor import synthetic_result


@pytest.fixture
def sample(tmp_path: Path) -> Path:
    path = tmp_path / "sample.csv"
    path.write_text(SAMPLE, encoding="utf-8")
    return path


def test_real_profile_stops_before_missing_auditor(sample, monkeypatch):
    def offline(*args):
        pytest.fail("Unexpected network connection")

    monkeypatch.setattr(socket.socket, "connect", offline)
    outcome, adapter = run_fixture(sample)
    assert outcome.batches == (("quality",),)
    assert outcome.decisions == ("ACCEPTED",)
    assert outcome.reason == "SPECIALIST_UNAVAILABLE"
    assert outcome.publication is not None
    assert not outcome.publication.analytical_acceptance and not outcome.publication.eligible
    (item,) = adapter.completions
    assert item.output is not None and adapter.verify(item)
    assert item.output.output_name == "quality_findings"
    assert item.result.metric_refs == item.result.finding_refs == (item.output.output_ref,)
    assert item.result.evidence_refs == item.output.evidence_refs == item.result.metric_refs
    profile = adapter.resolve(outcome.job_id, item.output)
    assert (profile.row_count, profile.column_count, profile.duplicate_row_count) == (3, 2, 1)
    assert [column.inferred_type for column in profile.columns] == ["string", "integer"]
    assert profile.columns[1].missing_count == 1
    assert profile.columns[1].missing_percent == 33.33
    assert [issue.code for issue in profile.quality_issues] == ["duplicate_rows"]
    assert sample.read_text(encoding="utf-8") == SAMPLE
    assert str(sample) not in item.model_dump_json()


def test_references_are_scoped_and_exact(sample):
    _, first = run_fixture(sample, "one")
    _, second = run_fixture(sample, "two")
    (item,) = first.completions
    assert item.output is not None
    forged = item.output.model_copy(update={"evidence_refs": ("foreign",)})
    assert not first.verify(item.model_copy(update={"output": forged}))
    assert not second.verify(item)
    for adapter, job, output in (
        (first, "two", item.output),
        (second, "two", item.output),
        (first, "one", forged),
        (first, "one", item.output.model_copy(update={"output_ref": "fake"})),
    ):
        with pytest.raises(ValueError, match="Unknown CSV"):
            adapter.resolve(job, output)
    for adapter in (first, second):
        denied = adapter.execute(item.dispatch, (), ())
        assert denied.result.errors[0].code == "INVALID_DISPATCH"
        assert not adapter.verify(denied)
    assert first.verify(item)


def test_malformed_csv_uses_bounded_replanning(sample):
    sample.write_text("a,b\nprivate,2,3\n", encoding="utf-8")
    outcome, adapter = run_fixture(sample)
    assert outcome.reason == "REPLAN_EXHAUSTED"
    assert outcome.workflow is not None and outcome.workflow.replans == 1
    assert outcome.workflow.retries == 0
    assert outcome.publication is not None and not outcome.publication.eligible
    assert len(adapter.completions) == 2
    for item in adapter.completions:
        assert item.output is item.audit is None
        assert item.result.errors[0].code == "INVALID_CSV"
        assert not item.result.metric_refs and not item.result.finding_refs
        assert "private" not in item.model_dump_json()


def test_route_and_inputs_checked_before_file_access(sample):
    _, source = run_fixture(sample)
    (item,) = source.completions
    assert item.output is not None
    dispatch = item.dispatch
    for change in ({"version": "old"}, {"specialist_id": "other"}, {}):
        adapter = CSVQualityAdapter(dispatch.job_id, sample.with_name("absent.csv"))
        route = dispatch.route.model_copy(update=change)
        denied = adapter.execute(
            dispatch.model_copy(update={"route": route}), () if change else (item.output,), ()
        )
        assert adapter.verify(denied)
        assert denied.output is None and denied.result.errors[0].recovery_class == "policy"


@pytest.mark.parametrize(
    "error,reason", [(PermissionError, "PERMANENT_FAILURE"), (InterruptedError, "INTERRUPTED")]
)
def test_file_errors_preserve_stop_policy(sample, monkeypatch, error, reason):
    def fail(path):
        raise error("private file details")

    monkeypatch.setattr("backend.app.csv_quality.profile_csv", fail)
    outcome, adapter = run_fixture(sample)
    assert outcome.reason == reason
    assert outcome.publication is not None and not outcome.publication.eligible
    if error is PermissionError:
        (item,) = adapter.completions
        assert item.result.errors[0].code == "CSV_READ_FAILED"
        assert "private" not in item.model_dump_json()
    else:
        assert not adapter.completions


def test_synthetic_rejection_exhausts_correction_with_fresh_profiles(sample):
    run, provider = quality_plan("rejection")
    adapter = CSVQualityAdapter(run.job_id, sample)
    auditor = Registration(
        specialist_id="mock-auditor",
        agent_name="quality_auditor",
        capability_ref="audit",
        version=CSV_QUALITY.version,
        supported_inputs=("quality_findings",),
        available=True,
        execution_eligible=True,
    )
    rejections: list[Completion] = []

    class RejectingFixture:
        def execute(self, dispatch, inputs, unresolved) -> Completion:
            if dispatch.route.specialist_id != auditor.specialist_id:
                return adapter.execute(dispatch, inputs, unresolved)
            assert adapter.resolve(dispatch.job_id, inputs[0]).row_count == 3
            item = synthetic_result(dispatch, inputs, unresolved, reject="quality_findings")
            rejections.append(item)
            return item

    services = Services(
        provider,
        Router([CSV_QUALITY, auditor]),
        RejectingFixture(),
        lambda item: adapter.verify(item) or item in rejections,
    )
    outcome = Manager(lambda _: services).invoke(run)
    assert outcome.reason == "CORRECTION_EXHAUSTED"
    assert outcome.publication is not None and not outcome.publication.eligible
    first, second = adapter.completions
    assert first.output is not None and second.output is not None
    assert first.output.output_ref != second.output.output_ref
