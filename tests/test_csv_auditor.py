import csv
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import pytest

from backend.app.csv_auditor import CSV_AUDITOR, CSVQualityAuditor, measure
from backend.app.csv_profiler import profile_csv
from backend.app.csv_quality import CSV_QUALITY, CSVQualityAdapter
from demo.demo_csv_auditor import DATASET, run_fixture
from demo.demo_csv_quality import SAMPLE


@pytest.fixture
def sample(tmp_path: Path) -> Path:
    path = tmp_path / "sample.csv"
    path.write_bytes(SAMPLE.encode())
    return path


def test_real_profile_independent_approval(sample):
    with patch("backend.app.csv_quality.profile_csv", wraps=profile_csv) as profiler:
        run, producer, auditor = run_fixture(sample)
    profiler.assert_called_once_with(sample)
    assert CSV_AUDITOR.specialist_id != CSV_QUALITY.specialist_id
    assert run.batches == (("quality",), ("audit",))
    assert run.decisions == ("ACCEPTED", "AUDIT_ACCEPTED")
    assert (
        run.publication and run.publication.analytical_acceptance and not run.publication.eligible
    )
    (evidence,) = auditor.audits
    item = evidence.completion
    assert item.audit and item.output and auditor.verify(item)
    assert item.audit.scope == (producer.completions[0].output,)
    assert item.audit.audit_id == item.output.output_ref
    assert item.result.metric_refs == item.output.evidence_refs == (item.audit.audit_id,)
    assert evidence.dataset == DATASET
    assert evidence.measurements and evidence.measurements.model_dump() == dict(
        delimiter=",",
        names=("item", "units"),
        column_count=2,
        row_count=3,
        duplicate_row_count=1,
        missing_counts=(0, 1),
        missing_percentages=(0.0, 33.33),
    )
    assert not auditor.verify(item.model_copy(update={"audit": None}))
    sample.write_bytes(SAMPLE.replace("10", "11").encode())
    assert not auditor.verify(item)


def test_modified_before_profiling_stops_without_reading_as_profile(sample):
    sample.write_bytes(SAMPLE.replace("A", "C").encode())
    with patch("backend.app.csv_quality.profile_csv") as profiler:
        run, producer, auditor = run_fixture(sample)
    profiler.assert_not_called()
    assert run.reason == "POLICY_VIOLATION" and not auditor.audits
    assert producer.completions[0].result.errors[0].code == "INVALID_DATASET_VERSION"
    assert run.publication and not run.publication.eligible


def test_unversioned_profile_cannot_be_promoted(sample):
    run, producer, auditor = run_fixture(sample)
    legacy = CSVQualityAdapter(run.job_id, sample)
    profile = legacy.execute(producer.completions[0].dispatch, (), ())
    assert profile.output
    verifier = CSVQualityAuditor(run.job_id, sample, DATASET, legacy)
    denied = verifier.execute(auditor.audits[0].completion.dispatch, (profile.output,), ())
    assert denied.audit and denied.audit.outcome == "rejected"
    assert denied.audit.findings[0].code == "INVALID_PROFILE_EVIDENCE"


def test_profile_content_is_bound_even_when_dispatch_is_identical(sample):
    run, producer, auditor = run_fixture(sample)
    original = producer.completions[0]
    assert original.output
    other = CSVQualityAdapter(run.job_id, sample, DATASET)
    altered = replace(profile_csv(sample), row_count=9)
    with patch("backend.app.csv_quality.profile_csv", return_value=altered):
        replacement = other.execute(original.dispatch, (), ())
    assert replacement.output and replacement.output.output_ref != original.output.output_ref
    verifier = CSVQualityAuditor(run.job_id, sample, DATASET, other)
    denied = verifier.execute(auditor.audits[0].completion.dispatch, (original.output,), ())
    assert denied.audit and denied.audit.findings[0].code == "INVALID_PROFILE_EVIDENCE"


def test_positional_headers_bom_quoted_newline_and_exact_duplicates():
    data = '\ufeff\nx;x;\r\n"a\r\nb"; ;\r\n\n"a\r\nb"; ;\r\n"a\r\nb";;NA\r\n'
    actual = measure(data.encode())
    assert actual.names == ("x", "x", "")
    assert actual.delimiter == ";" and actual.row_count == 3
    assert actual.duplicate_row_count == 1
    assert actual.missing_counts == (0, 3, 2)
    assert actual.missing_percentages == (0.0, 100.0, 66.67)


def test_empty_data_and_rounding():
    assert measure(b"single\n").missing_percentages == (0.0,)
    assert measure(b'a\n""\n' + b"1\n" * 31).missing_percentages == (3.12,)


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("row_count", 4, "ROW_COUNT"),
        ("column_count", 1, "COLUMN_COUNT"),
        ("duplicate_row_count", 0, "DUPLICATE_ROW_COUNT"),
        ("duplicate_row_count", True, "DUPLICATE_ROW_COUNT"),
        ("delimiter", ";", "DELIMITER"),
        ("name", "wrong", "NAMES"),
        ("missing_count", 0, "MISSING_COUNTS"),
        ("missing_percent", 33.331, "MISSING_PERCENTAGES"),
        ("missing_percent", float("nan"), "MISSING_PERCENTAGES"),
    ],
)
def test_wrong_profile_exhausts_budget(sample, field, value, code):
    profile = profile_csv(sample)
    if field in ("name", "missing_count", "missing_percent"):
        first, second = profile.columns
        bad = replace(profile, columns=(first, replace(second, **{field: value})))
    else:
        bad = replace(profile, **{field: value})
    with patch("backend.app.csv_quality.profile_csv", return_value=bad):
        run, _, auditor = run_fixture(sample)
    assert run.reason == "CORRECTION_EXHAUSTED"
    assert run.workflow and run.workflow.corrections == 1 and len(run.workflow.unresolved) == 2
    assert (
        run.publication
        and not run.publication.analytical_acceptance
        and not run.publication.eligible
    )
    assert len(auditor.audits) == 2
    for evidence in auditor.audits:
        decision = evidence.completion.audit
        assert decision and decision.outcome == "rejected"
        (finding,) = decision.findings
        assert finding.code == code + "_MISMATCH" and finding.correctable
        assert finding.output_ref == decision.scope[0].output_ref


def test_correction_requires_new_profile_and_decision(sample):
    good = profile_csv(sample)
    with patch(
        "backend.app.csv_quality.profile_csv", side_effect=[replace(good, row_count=99), good]
    ):
        run, producer, auditor = run_fixture(sample)
    assert run.decisions == ("ACCEPTED", "CORRECTION", "ACCEPTED", "AUDIT_ACCEPTED")
    assert (
        run.publication and run.publication.analytical_acceptance and not run.publication.eligible
    )
    first, second = auditor.audits
    rejected, accepted = first.completion.audit, second.completion.audit
    assert (
        rejected and accepted and rejected.outcome == "rejected" and accepted.outcome == "accepted"
    )
    assert accepted.revision_id == rejected.revision_id + 1
    assert accepted.resolves_decision_refs == (rejected.audit_id,)
    assert rejected.scope != accepted.scope
    renewed = CSVQualityAuditor(run.job_id, sample, DATASET, producer)
    stale = renewed.execute(second.completion.dispatch, rejected.scope, (rejected.audit_id,))
    assert (
        stale.audit and stale.audit.outcome == "rejected" and not stale.audit.resolves_decision_refs
    )


@pytest.mark.parametrize(
    "change", [{"dataset_id": "foreign"}, {"version": "2"}, {"sha256": "0" * 64}]
)
def test_dataset_binding(sample, change):
    run, producer, original = run_fixture(sample)
    auditor = CSVQualityAuditor(run.job_id, sample, DATASET.model_copy(update=change), producer)
    item = original.audits[0].completion
    assert item.audit
    denied = auditor.execute(item.dispatch, item.audit.scope, ())
    assert denied.audit and denied.audit.outcome == "rejected"
    assert not denied.audit.findings[0].correctable


@pytest.mark.parametrize(
    "change",
    [
        {"evidence_refs": ()},
        {"evidence_refs": ("foreign",)},
        {"output_ref": "other"},
        {"attempt_id": "stale"},
        {"task_id": "other"},
        {"output_name": "summary"},
    ],
)
def test_tampered_scope(sample, change):
    run, producer, original = run_fixture(sample)
    item = original.audits[0].completion
    assert item.audit
    forged = item.audit.scope[0].model_copy(update=change)
    auditor = CSVQualityAuditor(run.job_id, sample, DATASET, producer)
    result = auditor.execute(item.dispatch, (forged,), ())
    assert result.audit is None or result.audit.outcome == "rejected"
    assert not result.result.metric_refs


def test_missing_scope_foreign_job_and_attempt_replay(sample):
    run, producer, original = run_fixture(sample)
    item = original.audits[0].completion
    assert item.audit
    auditor = CSVQualityAuditor(run.job_id, sample, DATASET, producer)
    for change in ({"job_id": "other"}, {"attempt_id": item.audit.scope[0].attempt_id}):
        with pytest.raises(ValueError):
            auditor.execute(item.dispatch.model_copy(update=change), item.audit.scope, ())
    denied = auditor.execute(item.dispatch, (), ())
    assert denied.result.status == "failed" and denied.audit is None and auditor.verify(denied)
    with pytest.raises(ValueError):
        auditor.execute(item.dispatch, item.audit.scope, ())


@pytest.mark.parametrize("data", [b"", b"\xff", b"a,b\n1\n", b'a,b\n1,"bad\n', b"a|b\n1|2\n"])
def test_invalid_or_unsupported_input(sample, data):
    sample.write_bytes(data)
    with pytest.raises((ValueError, csv.Error)):
        measure(data)
    run, _, _ = run_fixture(sample, DATASET.model_copy(update={"sha256": sha256(data).hexdigest()}))
    assert run.reason in {"REPLAN_EXHAUSTED", "AUDIT_REJECTED"}
    assert (
        run.publication
        and not run.publication.analytical_acceptance
        and not run.publication.eligible
    )


def test_changed_bytes_with_same_measurements_are_terminal(sample, monkeypatch):
    execute = CSVQualityAuditor.execute

    def change_before_audit(self, dispatch, inputs, unresolved):
        if inputs:
            sample.write_bytes(SAMPLE.replace("A", "Z").encode())
        return execute(self, dispatch, inputs, unresolved)

    monkeypatch.setattr(CSVQualityAuditor, "execute", change_before_audit)
    run, _, auditor = run_fixture(sample)
    assert run.reason == "AUDIT_REJECTED" and run.workflow and run.workflow.corrections == 0
    assert (
        run.publication
        and not run.publication.analytical_acceptance
        and not run.publication.eligible
    )
    decision = auditor.audits[0].completion.audit
    assert decision and decision.findings[0].code == "UNVERIFIABLE_DATASET"
    assert not decision.findings[0].correctable
