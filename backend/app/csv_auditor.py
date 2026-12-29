"""Independent, local verification for a single quality -> audit plan."""

import csv
import json
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path

from backend.app.agent_contracts import AgentResult, ContractModel, ErrorIssue
from backend.app.csv_profiler import MAX_COLUMNS, MAX_ROWS, SAMPLE_SIZE, CSVProfile
from backend.app.csv_quality import CSV_QUALITY, CSVQualityAdapter, DatasetVersion
from backend.app.planner import CATALOG, CATALOG_VERSION
from backend.app.router import Registration, Router
from backend.app.workflow import AuditDecision, Completion, Dispatch, Finding, Output

CSV_AUDITOR = Registration(
    specialist_id="csv-quality-auditor",
    agent_name="quality_auditor",
    capability_ref="audit",
    version=CATALOG_VERSION,
    supported_inputs=(CATALOG["quality"].output,),
    available=True,
    execution_eligible=True,
)


class Measurements(ContractModel):
    delimiter: str
    names: tuple[str, ...]
    row_count: int
    column_count: int
    duplicate_row_count: int
    missing_counts: tuple[int, ...]
    missing_percentages: tuple[float, ...]


def measure(data: bytes) -> Measurements:
    """Count distinct parsed tuples and nonblank cells independently of the producer."""
    with TextIOWrapper(BytesIO(data), encoding="utf-8-sig", newline="") as stream:
        sample = stream.read(SAMPLE_SIZE)
        try:
            delimiter = csv.Sniffer().sniff(sample, delimiters=",;").delimiter
        except csv.Error:
            delimiter = ";" if ";" in sample and "," not in sample else ","
        stream.seek(0)
        rows = filter(bool, csv.reader(stream, delimiter=delimiter, strict=True))
        header = next(rows, [])
        width = len(header)
        if not 1 <= width <= MAX_COLUMNS:
            raise ValueError("Invalid header")
        if width == 1 and any(mark in sample for mark in ("\t", "|")):
            raise ValueError("Ambiguous single-column dialect")
        distinct: set[tuple[str, ...]] = set()
        present = [0] * width
        count = 0
        for count, row in enumerate(rows, 1):
            if count > MAX_ROWS or len(row) != width:
                raise ValueError("Invalid CSV dimensions")
            distinct.add(tuple(row))
            for index, cell in enumerate(row):
                present[index] += bool(cell.strip())
    missing = tuple(count - n for n in present)
    return Measurements(
        delimiter=delimiter,
        names=tuple(header),
        row_count=count,
        column_count=width,
        duplicate_row_count=count - len(distinct),
        missing_counts=missing,
        missing_percentages=tuple(round(n * 100 / count, 2) if count else 0.0 for n in missing),
    )


def discrepancies(expected: Measurements, profile: CSVProfile) -> tuple[str, ...]:
    # No tolerance after Python's two-place float round. Reject bool/int aliases.
    columns = profile.columns
    actual = {
        "delimiter": profile.delimiter,
        "names": tuple(c.name for c in columns),
        "row_count": profile.row_count,
        "column_count": profile.column_count,
        "duplicate_row_count": profile.duplicate_row_count,
        "missing_counts": tuple(c.missing_count for c in columns),
        "missing_percentages": tuple(c.missing_percent for c in columns),
    }

    def matches(value: object, target: object) -> bool:
        if isinstance(target, tuple):
            return (
                isinstance(value, tuple)
                and len(value) == len(target)
                and all(matches(a, b) for a, b in zip(value, target, strict=True))
            )
        return type(value) is type(target) and value == target

    return tuple(
        key.upper() + "_MISMATCH"
        for key, target in expected.model_dump().items()
        if not matches(actual[key], target)
    )


@dataclass(frozen=True)
class AuditEvidence:
    dataset: DatasetVersion
    measurements: Measurements | None
    completion: Completion


def _audit_ref(
    dispatch: Dispatch,
    source: Output,
    dataset: DatasetVersion,
    measurements: Measurements | None,
    findings: tuple[Finding, ...],
    resolves: tuple[str, ...],
) -> str:
    payload = [
        dispatch.model_dump(),
        source.model_dump(),
        dataset.model_dump(),
        measurements.model_dump() if measurements else None,
        [finding.model_dump() for finding in findings],
        resolves,
    ]
    return "csv-audit:" + sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


class CSVQualityAuditor:
    """Per-job execution boundary. The trusted factory supplies the original version."""

    router = Router([CSV_QUALITY, CSV_AUDITOR])

    def __init__(
        self, job_id: str, path: Path, dataset: DatasetVersion, producer: CSVQualityAdapter
    ):
        self._job = job_id
        self._path = path
        self._dataset = dataset
        self._producer = producer
        self._receipts: dict[str, AuditEvidence] = {}

    @property
    def audits(self) -> tuple[AuditEvidence, ...]:
        return tuple(self._receipts.values())

    def verify(self, item: Completion) -> bool:
        if item.dispatch.job_id != self._job:
            return False
        if item.dispatch.route.specialist_id == CSV_QUALITY.specialist_id:
            return self._producer.verify(item)
        receipt = self._receipts.get(item.dispatch.attempt_id)
        if not receipt or receipt.completion != item or receipt.dataset != self._dataset:
            return False
        audit = item.audit
        if audit is None:
            return item.result.status == "failed"
        if audit.audit_id != _audit_ref(
            item.dispatch,
            audit.scope[0],
            receipt.dataset,
            receipt.measurements,
            audit.findings,
            audit.resolves_decision_refs,
        ):
            return False
        if audit.outcome == "accepted":
            try:
                self._producer.current_profile(item.dispatch, self._dataset, audit.scope[0])
                self._dataset.read(self._path)
            except (OSError, ValueError):
                return False
        return True

    def _check(
        self, dispatch: Dispatch, source: Output
    ) -> tuple[Measurements | None, tuple[str, ...]]:
        try:
            profile = self._producer.current_profile(dispatch, self._dataset, source)
        except ValueError:
            return None, ("INVALID_PROFILE_EVIDENCE",)
        try:
            measured = measure(self._dataset.read(self._path))
        except InterruptedError:
            raise
        except (OSError, ValueError, csv.Error):
            return None, ("UNVERIFIABLE_DATASET",)
        return measured, discrepancies(measured, profile)

    def execute(
        self, dispatch: Dispatch, inputs: tuple[Output, ...], unresolved: tuple[str, ...]
    ) -> Completion:
        route = dispatch.route
        task = route.task
        attempt = dispatch.attempt_id
        if (
            dispatch.job_id != self._job
            or attempt in self._receipts
            or self._producer.has_attempt(attempt)
        ):
            raise ValueError("Foreign job or reused attempt")
        if route.specialist_id == CSV_QUALITY.specialist_id:
            return self._producer.execute(dispatch, inputs, unresolved)

        def result(
            refs: tuple[str, ...], errors: tuple[ErrorIssue, ...], findings: bool, measured: bool
        ) -> AgentResult:
            return AgentResult(
                schema_version="1.0",
                contract_type="AgentResult",
                task_id=task.task_id,
                agent_name=task.agent_name,
                status="failed" if errors else "succeeded",
                finding_refs=refs if findings else (),
                metric_refs=refs if measured else (),
                evidence_refs=refs,
                artifact_refs=(),
                warnings=(),
                errors=errors,
            )

        if (
            route.specialist_id != CSV_AUDITOR.specialist_id
            or route.version != CSV_AUDITOR.version
            or task.agent_name != CSV_AUDITOR.agent_name
            or task.capability_ref != "audit"
            or len(inputs) != 1
            or len(task.dependencies) != 1
            or task.dependencies[0].predecessor_task_id != inputs[0].task_id
            or task.dependencies[0].required_output_names != CSV_AUDITOR.supported_inputs
            or task.dependencies[0].required_acceptance != "execution_valid"
            or task.task_id == inputs[0].task_id
        ):
            error = ErrorIssue(
                kind="error",
                code="INVALID_AUDIT_SCOPE",
                category="execution",
                scope_refs=(task.task_id,),
                safe_message="Expected one CSV quality output.",
                origin=CSV_AUDITOR.specialist_id,
                evidence_refs=(),
                recovery_class="policy",
            )
            failed = Completion(dispatch=dispatch, result=result((), (error,), False, False))
            self._receipts[attempt] = AuditEvidence(self._dataset, None, failed)
            return failed

        source = inputs[0]
        measured, codes = self._check(dispatch, source)

        findings = tuple(
            Finding(
                task_id=source.task_id,
                output_ref=source.output_ref,
                code=code,
                correctable=measured is not None,
            )
            for code in codes
        )
        resolves = () if findings else unresolved
        ref = _audit_ref(dispatch, source, self._dataset, measured, findings, resolves)
        output = Output(
            task_id=task.task_id,
            attempt_id=attempt,
            output_name=CATALOG["audit"].output,
            output_ref=ref,
            evidence_refs=(ref,),
        )
        decision = AuditDecision(
            audit_id=ref,
            revision_id=dispatch.revision_id,
            scope=inputs,
            outcome="rejected" if findings else "accepted",
            findings=findings,
            resolves_decision_refs=resolves,
        )
        item = Completion(
            dispatch=dispatch,
            result=result((ref,), (), bool(findings), measured is not None),
            output=output,
            audit=decision,
        )
        self._receipts[attempt] = AuditEvidence(self._dataset, measured, item)
        return item
