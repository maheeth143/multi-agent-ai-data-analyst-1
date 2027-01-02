import json
from dataclasses import replace
from unittest.mock import DEFAULT, patch

import pytest
from pydantic import ValidationError

from backend.app.csv_preparation import PreparationConfig, prepare_csv
from backend.app.csv_preparation_adapter import CSV_PREPARATION
from backend.app.csv_profiler import profile_csv
from backend.app.csv_quality import DatasetIntegrityError
from backend.app.dataset_registry import DatasetRegistry, SourceRef
from backend.app.llm_provider import MockLLMProvider
from backend.app.manager import Manager, Run, Services, route
from backend.app.planner import failure, provider_request
from backend.app.planning import PlanningRequest
from backend.app.router import Route
from backend.app.scheduler import Capacity
from backend.app.supervisor import PlanningStopped, Supervisor
from backend.app.workflow import Dispatch
from demo.demo_csv_auditor import DATASET
from demo.demo_csv_quality import SAMPLE, quality_plan
from demo.demo_dispatch import mock_inputs, mock_plan


@pytest.fixture
def registered(tmp_path):
    path = tmp_path / "private.csv"
    path.write_bytes(SAMPLE.encode())
    registry = DatasetRegistry()
    registry.register(DATASET, path)
    return registry, path


def preparation(job="one", attempt="a"):
    task = next(t for t in mock_plan().tasks if t.capability_ref == "prepare")
    return Dispatch(
        job_id=job,
        revision_id=1,
        attempt_id=attempt,
        reservation_id="reservation",
        route=Route(
            task=task, specialist_id=CSV_PREPARATION.specialist_id, version=CSV_PREPARATION.version
        ),
    )


def test_registration_and_binding_are_write_once(registered):
    registry, path = registered
    wrong = DATASET.model_copy(update={"sha256": "0" * 64})
    with pytest.raises(ValueError):
        DatasetRegistry().register(wrong, path)
    with pytest.raises(ValueError):
        registry.register(DATASET, path)
    with pytest.raises(ValueError):
        registry.bind("one", wrong)
    job = registry.bind("one", DATASET)
    newer = DATASET.model_copy(update={"version": "2"})
    registry.register(newer, path)
    with pytest.raises(ValueError):
        registry.bind("one", newer)
    assert registry.bind("two", newer).source.dataset == newer
    assert str(path) not in job.source.model_dump_json()
    with pytest.raises(ValidationError):
        job.source.job_id = "two"
    with pytest.raises(ValidationError):
        SourceRef(job_id="one", dataset=DATASET, path=path)


def test_binding_rechecks_registered_bytes_before_claiming_job(registered):
    registry, path = registered
    path.write_bytes(b"item,units\nX,999\n")
    with pytest.raises(ValueError, match="Invalid CSV size or content"):
        registry.bind("one", DATASET)
    path.write_bytes(SAMPLE.encode())
    assert registry.bind("one", DATASET).source.dataset == DATASET


def test_csv_registry_rejects_xlsx_path_even_with_matching_digest(registered):
    _, path = registered
    workbook = path.with_suffix(".xlsx")
    workbook.write_bytes(path.read_bytes())
    with pytest.raises(ValueError, match="Expected CSV file"):
        DatasetRegistry().register(DATASET, workbook)


def test_exact_job_revision_and_evidence_required(registered):
    registry, path = registered
    job = registry.bind("one", DATASET)
    other = registry.bind("two", DATASET)
    dispatch = preparation()
    with pytest.raises(ValueError):
        other.execute(dispatch, (), ())
    item = job.execute(dispatch, (), ())
    foreign = other.execute(preparation("two"), (), ())
    with pytest.raises(ValueError):
        job.execute(dispatch, (), ())
    assert not other.verify(item)
    assert job.resolve(job.source, 1, item.output).rows[1] == ("B", "")
    for update in (
        {"output_ref": str(path)},
        {"evidence_refs": ("../other.csv",)},
        {"task_id": "other"},
        {"output_name": "quality_findings"},
    ):
        forged = item.output.model_copy(update=update)
        assert not job.verify(item.model_copy(update={"output": forged}))
        with pytest.raises(ValueError):
            job.resolve(job.source, 1, forged)
    for source, revision, output in (
        (other.source, 1, item.output),
        (job.source, 1, foreign.output),
        (job.source, 2, item.output),
    ):
        with pytest.raises(ValueError):
            job.resolve(source, revision, output)
    job.execute(preparation(attempt="retry"), (), ())
    with pytest.raises(ValueError):
        job.resolve(job.source, 1, item.output)


def test_preparation_reference_binds_version_and_config(registered):
    _, path = registered
    refs = set()
    dispatch = preparation()
    for dataset, config in (
        (DATASET, PreparationConfig()),
        (DATASET.model_copy(update={"version": "2"}), PreparationConfig()),
        (DATASET, PreparationConfig(fill_missing=(("units", "0"),))),
    ):
        registry = DatasetRegistry()
        registry.register(dataset, path)
        job = registry.bind("one", dataset, config)
        item = job.execute(dispatch, (), ())
        refs.add(item.output.output_ref)
    assert len(refs) == 3


@pytest.mark.parametrize("invalidated", ["quality", "prepare"])
def test_replan_refreshes_revision_bound_evidence(registered, invalidated):
    registry, path = registered
    job = registry.bind("one", DATASET)
    request, proposal = mock_inputs()
    data = request.model_dump(mode="json")
    data["profile"] = quality_plan("one")[0].request.profile.model_dump()
    data["objective"]["requested_outcomes"] = ["quality", "summary"]
    request = PlanningRequest.model_validate(data)
    proposal["requested_coverage"] = ["quality", "summary"]
    tasks = {task["label"]: task for task in proposal["tasks"]}
    quality = mock_inputs(quality=True)[1]["tasks"][0]
    tasks["audit"]["predecessor_labels"] = ["quality", "prepare", "summary"]
    proposal["tasks"] = [quality, tasks["prepare"], tasks["summary"], tasks["audit"]]
    provider = MockLLMProvider({provider_request(request): json.dumps(proposal)})
    services = Services(provider, job.router, job, job.verify)
    run = Run(job_id="one", request=request, authorized=True, dataset_ready=True)
    supervisor = Supervisor("one", request, provider, job.verify, capacity=Capacity(workers=2))

    def execute_roots(revision, previous=()):
        routes = route({"job": supervisor, "services": services, "run": run})["routes"]
        outputs = {}
        for dispatch in supervisor.dispatch(routes, dataset_ready=True):
            assert dispatch.revision_id == revision
            item = job.execute(dispatch, (), ())
            if not outputs:
                # The other specialist still has its old attempt as its latest receipt.
                for old in previous:
                    for requested in (1, 2):
                        with pytest.raises(ValueError, match="Stale or mismatched CSV evidence"):
                            job.resolve(job.source, requested, old)
            assert supervisor.complete(item) == "ACCEPTED"
            outputs[dispatch.route.task.capability_ref] = item.output
        assert set(outputs) == {"quality", "prepare"}
        return outputs

    original = execute_roots(1)
    assert job.resolve(job.source, 1, original["prepare"]).row_count == 3
    assert supervisor.invalidate(original[invalidated].task_id) == "REPLAN_REQUIRED"
    assert supervisor.replan(provider) == "REPLANNED"
    assert supervisor.outputs == ()
    current = execute_roots(2, original.values())
    with pytest.raises(ValueError, match="Stale dispatch revision"):
        job.execute(preparation(attempt="late"), (), ())
    for name, old in original.items():
        assert current[name].attempt_id != old.attempt_id
        assert current[name].output_ref != old.output_ref
        assert job.resolve(job.source, 2, current[name]).row_count == 3
    assert not supervisor.publication().analytical_acceptance
    assert not supervisor.publication().eligible
    path.write_bytes(b"changed\n")
    with pytest.raises(ValueError):
        job.resolve(job.source, 2, current["prepare"])


def test_snapshot_and_source_drift(registered):
    registry, path = registered
    job = registry.bind("one", DATASET)
    dispatch = preparation()

    def change_original(snapshot, config):
        assert snapshot != path
        path.write_bytes(b"private,changed\n")
        assert snapshot.read_bytes() == SAMPLE.encode()
        return prepare_csv(snapshot, config)

    with patch("backend.app.csv_preparation_adapter.prepare_csv", side_effect=change_original):
        failed = job.execute(dispatch, (), ())
    assert job.verify(failed) and failed.output is None
    assert failed.result.errors[0].code == "INVALID_DATASET_VERSION"
    assert "private" not in failed.model_dump_json()
    with patch("backend.app.csv_preparation_adapter.prepare_csv") as prepare:
        assert job.execute(preparation(attempt="b"), (), ()).output is None
        prepare.assert_not_called()


@pytest.mark.parametrize("quality", [True, False], ids=["quality", "preparation"])
def test_changed_snapshot_discards_result_and_cleans_up(registered, quality):
    registry, path = registered
    job = registry.bind("one", DATASET)
    run, provider = quality_plan("one")
    if quality:
        target = "backend.app.csv_quality.profile_csv"
        reader = profile_csv
    else:
        target = "backend.app.csv_preparation_adapter.prepare_csv"
        reader = prepare_csv

    def tamper(snapshot, *args):
        assert snapshot != path
        result = reader(snapshot, *args)
        snapshot.write_bytes(b"private,changed\n")
        return result

    with patch(target, side_effect=tamper) as read:
        if quality:
            services = Services(provider, job.router, job, job.verify)
            outcome = Manager(lambda _: services).invoke(run)
            assert not outcome.publication.analytical_acceptance
            assert not outcome.publication.eligible
        else:
            job.execute(preparation(), (), ())

    read.assert_called_once()
    assert not read.call_args.args[0].exists()
    assert path.read_bytes() == SAMPLE.encode()
    (failed,) = job.completions
    assert job.verify(failed) and failed.output is None
    assert failed.result.errors[0].code == "INVALID_DATASET_VERSION"
    assert "private" not in failed.model_dump_json()


def test_replacing_profile_invalidates_its_audit_in_same_revision(registered):
    registry, _ = registered
    job = registry.bind("one", DATASET)
    run, provider = quality_plan("one")
    services = Services(provider, job.router, job, job.verify)
    Manager(lambda _: services).invoke(run)
    first, audit = job.completions
    assert job.resolve(job.source, 1, audit.output).completion.audit.outcome == "accepted"

    retry = first.dispatch.model_copy(update={"attempt_id": "replacement"})
    replacement = job.execute(retry, (), ())
    assert job.resolve(job.source, 1, replacement.output).row_count == 3
    assert not job.verify(audit)
    for stale in (first, audit):
        with pytest.raises(ValueError, match="Stale or mismatched CSV evidence"):
            job.resolve(job.source, 1, stale.output)


def test_registry_correction_replaces_profile_and_audit(registered):
    registry, path = registered
    job = registry.bind("one", DATASET)
    run, provider = quality_plan("one")
    services = Services(provider, job.router, job, job.verify)
    bad = replace(profile_csv(path), row_count=99)
    # Only corrupt the first producer result. Recompute the correction from the snapshot.
    with patch("backend.app.csv_quality.profile_csv", wraps=profile_csv, side_effect=[bad, DEFAULT]):
        result = Manager(lambda _: services).invoke(run)

    assert result.decisions == ("ACCEPTED", "CORRECTION", "ACCEPTED", "AUDIT_ACCEPTED")
    original, rejected, corrected, accepted = job.completions
    assert rejected.audit.scope == (original.output,)
    assert rejected.audit.findings[0].code == "ROW_COUNT_MISMATCH"
    assert accepted.audit.scope == (corrected.output,)
    assert accepted.audit.resolves_decision_refs == (rejected.audit.audit_id,)
    for old in (original, rejected):
        for revision in (1, 2):
            with pytest.raises(ValueError, match="Stale or mismatched CSV evidence"):
                job.resolve(job.source, revision, old.output)
    profile = job.resolve(job.source, 2, corrected.output)
    audit = job.resolve(job.source, 2, accepted.output)
    assert audit.measurements.row_count == profile.row_count == 3
    assert result.publication.analytical_acceptance and not result.publication.eligible


@pytest.mark.parametrize(
    "change", [{"version": "2"}, {"dataset_id": "other"}], ids=["stale-version", "foreign-dataset"]
)
def test_matching_profile_values_do_not_transfer_evidence(registered, change):
    registry, path = registered
    target = DATASET.model_copy(update=change)
    registry.register(target, path)
    previous = registry.bind("one", DATASET)
    current = registry.bind("two", target)
    profiles = []
    for job in (previous, current):
        run, provider = quality_plan(job.source.job_id)
        services = Services(provider, job.router, job, job.verify)
        Manager(lambda _: services).invoke(run)
        profiles.append(job.resolve(job.source, 1, job.completions[0].output))

    assert profiles[0] == profiles[1]
    with pytest.raises(ValueError, match="Stale or mismatched CSV evidence"):
        current.resolve(current.source, 1, previous.completions[0].output)
    # Hold job, digest and receipt constant to isolate the dataset ID or version.
    wrong = SourceRef(job_id=current.source.job_id, dataset=DATASET)
    with pytest.raises(ValueError, match="Stale or mismatched CSV evidence"):
        current.resolve(wrong, 1, current.completions[0].output)


def test_factory_rejects_changed_source_before_planning(registered):
    registry, path = registered
    run, provider = quality_plan("one")
    # Preserve shape and row count while changing the registered content.
    path.write_bytes(SAMPLE.replace("10", "11").encode())

    def services(requested: Run) -> Services:
        try:
            job = registry.bind(requested.job_id, DATASET)
        except DatasetIntegrityError as exc:
            raise PlanningStopped(failure("POLICY_VIOLATION", "Dataset changed.")) from exc
        return Services(provider, job.router, job, job.verify)

    with patch.object(provider, "generate_structured") as plan:
        result = Manager(services).invoke(run)
    plan.assert_not_called()
    assert result.reason == "POLICY_VIOLATION"
    assert result.workflow is None and result.publication is None
    assert str(path) not in result.model_dump_json()


@pytest.mark.xfail(strict=True, raises=pytest.fail.Exception, reason="B-03: unbound profile")
def test_mismatched_row_count_blocks_registered_planning(registered):
    registry, _ = registered
    job = registry.bind("one", DATASET)
    request, proposal = mock_inputs()
    assert request.profile.row_count == 100  # Registered CSV has three rows.
    run = Run(job_id="one", request=request, authorized=True, dataset_ready=True)
    provider = MockLLMProvider({provider_request(request): json.dumps(proposal)})
    services = Services(provider, job.router, job, job.verify)
    with patch.object(provider, "generate_structured", wraps=provider.generate_structured) as plan:
        Manager(lambda _: services).invoke(run)
    if plan.called:
        pytest.fail("Planner received a profile inconsistent with the registered CSV")
    assert job.completions == ()


@pytest.mark.parametrize("quality", [True, False])
def test_manager_with_registered_source(registered, quality):
    registry, path = registered
    job = registry.bind("one", DATASET, PreparationConfig(drop_duplicate_rows=True))
    if quality:
        run, provider = quality_plan("one")
    else:
        request, proposal = mock_inputs()
        request = request.model_copy(update={"profile": quality_plan("one")[0].request.profile})
        run = Run(job_id="one", request=request, authorized=True, dataset_ready=True)
        provider = MockLLMProvider({provider_request(request): json.dumps(proposal)})
    services = Services(provider, job.router, job, job.verify)
    result = Manager(lambda _: services).invoke(run)
    assert result.publication is not None and not result.publication.eligible
    first = job.completions[0]
    evidence = job.resolve(job.source, 1, first.output)
    if quality:
        assert result.decisions == ("ACCEPTED", "AUDIT_ACCEPTED")
        audit = job.resolve(job.source, 1, job.completions[1].output)
        assert audit.measurements.row_count == evidence.row_count == 3
        assert audit.completion.audit.scope == (first.output,)
    else:
        assert result.decisions == ("ACCEPTED",)
        assert result.reason == "SPECIALIST_UNAVAILABLE"
        assert evidence.rows == (("A", "10"), ("B", ""))
    assert path.read_bytes() == SAMPLE.encode()
    path.write_bytes(b"item,units\nC,11\n")
    assert not job.verify(first)
    with pytest.raises(ValueError):
        job.resolve(job.source, 1, first.output)
    if quality:
        assert not job.verify(audit.completion)
        with pytest.raises(ValueError):
            job.resolve(job.source, 1, audit.completion.output)


def test_task_text_cannot_redirect_source_or_substitute_version(registered, tmp_path):
    registry, path = registered
    decoy = tmp_path / "other.csv"
    decoy.write_bytes(b"item,units\nX,999\n")
    job = registry.bind("one", DATASET)
    dispatch = preparation()
    task = dispatch.route.task.model_copy(update={"purpose": str(decoy)})
    route = dispatch.route.model_copy(update={"task": task})
    item = job.execute(dispatch.model_copy(update={"route": route}), (), ())
    assert job.resolve(job.source, 1, item.output).rows[0] == ("A", "10")
    for update in ({"version": "2"}, {"dataset_id": "other"}, {"sha256": "0" * 64}):
        wrong = SourceRef(job_id="one", dataset=DATASET.model_copy(update=update))
        with pytest.raises(ValueError):
            job.resolve(wrong, 1, item.output)
    assert path.read_bytes() == SAMPLE.encode()
