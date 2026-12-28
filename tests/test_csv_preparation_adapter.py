from pathlib import Path

import pytest

from backend.app.agent_contracts import TaskSpec
from backend.app.csv_preparation import PreparationConfig, PreparedDataset
from backend.app.csv_preparation_adapter import (
    CSV_PREPARATION,
    CSVPreparationAdapter,
)
from backend.app.planner import CATALOG_VERSION
from backend.app.router import Route
from backend.app.workflow import Dispatch, Output

SOURCE = "name,score\nA,10\nB,\nA,10\n"


@pytest.fixture
def sample(tmp_path: Path) -> Path:
    path = tmp_path / "sample.csv"
    path.write_text(SOURCE, encoding="utf-8")
    return path


def make_dispatch(
    job_id: str = "job-one",
    attempt_id: str = "attempt-one",
    *,
    specialist_id: str = CSV_PREPARATION.specialist_id,
    version: str = CATALOG_VERSION,
    capability_ref: str = "prepare",
    dependencies: tuple = (),
) -> Dispatch:
    task = TaskSpec(
        task_id="task-prepare",
        spec_version=1,
        capability_ref=capability_ref,
        agent_name="data_engineer",
        purpose="prepared_data",
        dependencies=dependencies,
        requiredness="required",
    )
    route = Route(
        task=task,
        specialist_id=specialist_id,
        version=version,
    )
    return Dispatch(
        job_id=job_id,
        revision_id=1,
        attempt_id=attempt_id,
        reservation_id="reservation-one",
        route=route,
    )


def test_registration_matches_existing_prepare_capability():
    assert CSV_PREPARATION.capability_ref == "prepare"
    assert CSV_PREPARATION.agent_name == "data_engineer"
    assert CSV_PREPARATION.supported_inputs == ("dataset",)
    assert CSV_PREPARATION.execution_eligible


def test_success_returns_exact_prepared_data_and_preserves_source(sample):
    adapter = CSVPreparationAdapter(
        "job-one",
        sample,
        PreparationConfig(
            fill_missing=(("score", "0"),),
            drop_duplicate_rows=True,
        ),
    )
    dispatch = make_dispatch()

    item = adapter.execute(dispatch, (), ())

    assert item.dispatch == dispatch
    assert item.output is not None
    assert item.output.output_name == "prepared_data"
    assert item.result.status == "succeeded"
    assert item.result.artifact_refs == item.result.evidence_refs
    assert adapter.verify(item)
    prepared = adapter.resolve("job-one", item.output)
    assert isinstance(prepared, PreparedDataset)
    assert prepared.columns == ("name", "score")
    assert prepared.rows == (("A", "10"), ("B", "0"))
    assert prepared.applied_operations == ("fill_missing", "drop_duplicate_rows")
    assert sample.read_text(encoding="utf-8") == SOURCE
    assert str(sample) not in item.model_dump_json()


def test_receipts_are_scoped_and_forgery_is_rejected(sample):
    first = CSVPreparationAdapter("job-one", sample)
    second = CSVPreparationAdapter("job-two", sample)
    item = first.execute(make_dispatch(), (), ())
    assert item.output is not None

    forged_output = item.output.model_copy(update={"output_ref": "forged"})
    forged = item.model_copy(update={"output": forged_output})
    assert not first.verify(forged)
    assert not second.verify(item)

    with pytest.raises(ValueError, match="Unknown CSV preparation"):
        first.resolve("job-two", item.output)
    with pytest.raises(ValueError, match="Unknown CSV preparation"):
        first.resolve("job-one", forged_output)
    with pytest.raises(ValueError, match="Unknown CSV preparation"):
        second.resolve("job-two", item.output)


@pytest.mark.parametrize(
    "dispatch,inputs",
    [
        (make_dispatch(job_id="other-job"), ()),
        (make_dispatch(specialist_id="wrong-specialist"), ()),
        (make_dispatch(version="old-version"), ()),
        (make_dispatch(capability_ref="quality"), ()),
        (make_dispatch(), (Output(
            task_id="upstream",
            attempt_id="upstream-attempt",
            output_name="prepared_data",
            output_ref="upstream-ref",
            evidence_refs=("upstream-ref",),
        ),)),
    ],
)
def test_invalid_dispatch_or_inputs_are_rejected(sample, dispatch, inputs):
    adapter = CSVPreparationAdapter("job-one", sample)
    item = adapter.execute(dispatch, inputs, ())
    assert item.output is None
    assert item.result.errors[0].code == "INVALID_DISPATCH" if dispatch.job_id != "job-one" else (
        item.result.errors[0].code == "INVALID_PREPARATION_ROUTE"
    )
    if dispatch.job_id != "job-one":
        assert not adapter.verify(item)
    else:
        assert adapter.verify(item)


def test_duplicate_attempt_does_not_replace_original_receipt(sample):
    adapter = CSVPreparationAdapter("job-one", sample)
    dispatch = make_dispatch()
    first = adapter.execute(dispatch, (), ())
    duplicate = adapter.execute(dispatch, (), ())
    assert first.output is not None
    assert duplicate.output is None
    assert duplicate.result.errors[0].code == "INVALID_DISPATCH"
    assert adapter.verify(first)
    assert not adapter.verify(duplicate)
    assert len(adapter.completions) == 1


def test_invalid_csv_returns_structured_failure_without_output(sample):
    sample.write_text("a,b\nprivate,1,2\n", encoding="utf-8")
    adapter = CSVPreparationAdapter("job-one", sample)
    item = adapter.execute(make_dispatch(), (), ())
    assert item.output is None
    assert item.result.status == "failed"
    assert item.result.errors[0].code == "INVALID_CSV"
    assert not item.result.artifact_refs
    assert "private" not in item.model_dump_json()
    assert adapter.verify(item)


def test_invalid_configuration_returns_structured_failure(sample):
    adapter = CSVPreparationAdapter(
        "job-one",
        sample,
        PreparationConfig(drop_columns=("unknown-column",)),
    )
    item = adapter.execute(make_dispatch(), (), ())
    assert item.output is None
    assert item.result.errors[0].code == "INVALID_PREPARATION_CONFIG"
    assert adapter.verify(item)


def test_read_failure_returns_safe_permanent_error(sample, monkeypatch):
    def fail(*args, **kwargs):
        raise PermissionError("private path details")

    monkeypatch.setattr(
        "backend.app.csv_preparation_adapter.prepare_csv",
        fail,
    )
    adapter = CSVPreparationAdapter("job-one", sample)
    item = adapter.execute(make_dispatch(), (), ())
    assert item.output is None
    assert item.result.errors[0].code == "CSV_READ_FAILED"
    assert item.result.errors[0].recovery_class == "permanent"
    assert "private path details" not in item.model_dump_json()


def test_interruption_propagates_without_receipt(sample, monkeypatch):
    def interrupt(*args, **kwargs):
        raise InterruptedError("stop")

    monkeypatch.setattr(
        "backend.app.csv_preparation_adapter.prepare_csv",
        interrupt,
    )
    adapter = CSVPreparationAdapter("job-one", sample)
    with pytest.raises(InterruptedError):
        adapter.execute(make_dispatch(), (), ())
    assert adapter.completions == ()


def test_cross_job_and_wrong_route_are_rejected_before_file_access(sample):
    missing = sample.with_name("does-not-exist.csv")
    wrong_route = make_dispatch(specialist_id="wrong")
    adapter = CSVPreparationAdapter("job-one", missing)
    item = adapter.execute(wrong_route, (), ())
    assert item.output is None
    assert item.result.errors[0].code == "INVALID_PREPARATION_ROUTE"
    assert adapter.verify(item)

    other_job = CSVPreparationAdapter("job-one", missing)
    denied = other_job.execute(make_dispatch(job_id="other-job"), (), ())
    assert denied.result.errors[0].code == "INVALID_DISPATCH"
    assert not other_job.verify(denied)
