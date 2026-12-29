import pytest

from backend.app.agent_contracts import DependencySpec, TaskSpec
from backend.app.csv_preparation import PreparedDataset
from backend.app.eda_adapter import EDA_SUMMARIZER, EDASummaryAdapter
from backend.app.planner import CATALOG_VERSION
from backend.app.router import Route
from backend.app.workflow import Dispatch, Output


def make_dispatch(
    *,
    specialist_id=EDA_SUMMARIZER.specialist_id,
    version=CATALOG_VERSION,
    capability_ref="summary",
    dependency=True,
):
    dependencies = (
        (
            DependencySpec(
                predecessor_task_id="task-prepare",
                required_acceptance="execution_valid",
                required_output_names=("prepared_data",),
                failure_policy_ref="policy:stop",
            ),
        )
        if dependency
        else ()
    )

    task = TaskSpec(
        task_id="task-summary",
        spec_version=1,
        capability_ref=capability_ref,
        agent_name="eda",
        purpose="statistics",
        dependencies=dependencies,
        requiredness="required",
    )

    return Dispatch(
        job_id="job-one",
        revision_id=1,
        attempt_id="attempt-summary",
        reservation_id="reservation-summary",
        route=Route(
            task=task,
            specialist_id=specialist_id,
            version=version,
        ),
    )


def prepared_output():
    return Output(
        task_id="task-prepare",
        attempt_id="attempt-prepare",
        output_name="prepared_data",
        output_ref="prepared-ref",
        evidence_refs=("prepared-ref",),
    )


class PreparationStub:
    def __init__(self):
        self.dataset = PreparedDataset(
            columns=("score", "group"),
            rows=(
                ("10", "A"),
                ("20", "B"),
                ("", "A"),
            ),
            source_profile=None,
            applied_operations=(),
        )

    def resolve(self, job_id, output):
        if job_id != "job-one" or output != prepared_output():
            raise ValueError("Unknown prepared output")

        return self.dataset


def test_registration_matches_catalog():
    assert EDA_SUMMARIZER.agent_name == "eda"
    assert EDA_SUMMARIZER.capability_ref == "summary"
    assert EDA_SUMMARIZER.supported_inputs == ("prepared_data",)
    assert EDA_SUMMARIZER.execution_eligible


def test_success_returns_statistics():
    adapter = EDASummaryAdapter(
        "job-one",
        PreparationStub(),
    )

    dispatch = make_dispatch()

    item = adapter.execute(
        dispatch,
        (prepared_output(),),
        (),
    )

    assert item.output is not None
    assert item.output.output_name == "statistics"
    assert item.result.status == "succeeded"
    assert adapter.verify(item)

    summary = adapter.resolve("job-one", item.output)

    assert summary.row_count == 3
    assert summary.columns[0].kind == "numeric"
    assert summary.columns[1].kind == "categorical"


def test_forged_output_is_rejected():
    adapter = EDASummaryAdapter(
        "job-one",
        PreparationStub(),
    )

    item = adapter.execute(
        make_dispatch(),
        (prepared_output(),),
        (),
    )

    forged = item.output.model_copy(
        update={"output_ref": "forged"}
    )

    with pytest.raises(ValueError, match="Unknown EDA summary"):
        adapter.resolve("job-one", forged)


def test_other_job_is_rejected():
    adapter = EDASummaryAdapter(
        "job-one",
        PreparationStub(),
    )

    item = adapter.execute(
        make_dispatch(),
        (prepared_output(),),
        (),
    )

    with pytest.raises(ValueError, match="Unknown EDA summary"):
        adapter.resolve("other-job", item.output)


@pytest.mark.parametrize(
    "dispatch,inputs,unresolved",
    [
        (
            make_dispatch(specialist_id="wrong"),
            (prepared_output(),),
            (),
        ),
        (
            make_dispatch(version="old"),
            (prepared_output(),),
            (),
        ),
        (
            make_dispatch(capability_ref="quality"),
            (prepared_output(),),
            (),
        ),
        (
            make_dispatch(dependency=False),
            (prepared_output(),),
            (),
        ),
        (
            make_dispatch(),
            (),
            (),
        ),
        (
            make_dispatch(),
            (prepared_output(),),
            ("task-prepare",),
        ),
    ],
)
def test_invalid_routes_and_inputs_fail_safely(
    dispatch,
    inputs,
    unresolved,
):
    adapter = EDASummaryAdapter(
        "job-one",
        PreparationStub(),
    )

    item = adapter.execute(
        dispatch,
        inputs,
        unresolved,
    )

    assert item.output is None
    assert item.result.status == "failed"
    assert item.result.errors[0].code == "INVALID_EDA_ROUTE"
    assert adapter.verify(item)


def test_untrusted_prepared_output_is_rejected():
    class RejectingPreparation:
        def resolve(self, job_id, output):
            raise ValueError("Unknown output")

    adapter = EDASummaryAdapter(
        "job-one",
        RejectingPreparation(),
    )

    item = adapter.execute(
        make_dispatch(),
        (prepared_output(),),
        (),
    )

    assert item.output is None
    assert item.result.errors[0].code == "INVALID_EDA_INPUT"
    assert adapter.verify(item)


def test_duplicate_attempt_does_not_replace_receipt():
    adapter = EDASummaryAdapter(
        "job-one",
        PreparationStub(),
    )

    dispatch = make_dispatch()

    first = adapter.execute(
        dispatch,
        (prepared_output(),),
        (),
    )

    duplicate = adapter.execute(
        dispatch,
        (prepared_output(),),
        (),
    )

    assert first.output is not None
    assert duplicate.output is None
    assert duplicate.result.errors[0].code == "INVALID_DISPATCH"

    assert adapter.verify(first)
    assert not adapter.verify(duplicate)
    assert len(adapter.completions) == 1