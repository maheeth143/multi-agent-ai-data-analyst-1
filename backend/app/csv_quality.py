"""In-memory quality binding for trusted local CSV fixtures, one instance per run."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import Field

from backend.app.agent_contracts import AgentResult, ContractModel, ErrorIssue, NonBlankText
from backend.app.csv_profiler import CSVProfile, CSVProfileError, profile_csv
from backend.app.planner import CATALOG, CATALOG_VERSION
from backend.app.router import Registration
from backend.app.upload_policy import MAX_FILE_SIZE_BYTES
from backend.app.workflow import Completion, Dispatch, Output

CSV_QUALITY = Registration(
    specialist_id="csv-profiler",
    agent_name="data_engineer",
    capability_ref="quality",
    version=CATALOG_VERSION,
    supported_inputs=("dataset",),
    available=True,
    execution_eligible=True,
)


class DatasetIntegrityError(ValueError):
    pass


class DatasetVersion(ContractModel):
    dataset_id: NonBlankText
    version: NonBlankText
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    def read(self, path: Path) -> bytes:
        if path.suffix.lower() != ".csv" or not path.is_file():
            raise DatasetIntegrityError("Expected CSV file")
        with path.open("rb") as source:
            data = source.read(MAX_FILE_SIZE_BYTES + 1)
        if len(data) > MAX_FILE_SIZE_BYTES or sha256(data).hexdigest() != self.sha256:
            raise DatasetIntegrityError("Invalid CSV size or content")
        return data

    @contextmanager
    def snapshot(self, path: Path) -> Iterator[Path]:
        """Give path-based readers a private copy of the exact verified bytes."""
        data = self.read(path)
        with TemporaryDirectory() as directory:
            copy = Path(directory) / "source.csv"
            copy.write_bytes(data)
            del data
            yield copy
            self.read(copy)
            self.read(path)


def _completion(
    dispatch: Dispatch, record: CSVProfile | ErrorIssue, dataset: DatasetVersion | None = None
) -> Completion:
    task = dispatch.route.task
    ref = f"csv:{dispatch.job_id}:{dispatch.revision_id}:{dispatch.attempt_id}"
    output = None
    if isinstance(record, CSVProfile):
        if dataset:
            payload = [dataset.model_dump(), dispatch.model_dump(), record.to_dict()]
            ref += ":" + sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        output = Output(
            task_id=task.task_id,
            attempt_id=dispatch.attempt_id,
            output_name=CATALOG["quality"].output,
            output_ref=ref,
            evidence_refs=(ref,),
        )
    result = AgentResult(
        schema_version="1.0",
        contract_type="AgentResult",
        task_id=task.task_id,
        agent_name=task.agent_name,
        status="succeeded" if output else "failed",
        finding_refs=(ref,) if isinstance(record, CSVProfile) and record.quality_issues else (),
        metric_refs=(ref,) if output else (),
        evidence_refs=(ref,) if output else (),
        artifact_refs=(),
        warnings=(),
        errors=(record,) if isinstance(record, ErrorIssue) else (),
    )
    return Completion(dispatch=dispatch, result=result, output=output)


class CSVQualityAdapter:
    """The trusted caller binds the file. No path comes from a task or reference."""

    def __init__(
        self,
        job_id: str,
        path: Path,
        dataset: DatasetVersion | None = None,
        *,
        snapshot: bool = False,
    ):
        if snapshot and dataset is None:
            raise ValueError("Snapshot requires a dataset version")
        self._snapshot = snapshot
        self._job_id = job_id
        self._path = path
        self._dataset = dataset
        self._records: dict[str, tuple[Dispatch, CSVProfile | ErrorIssue]] = {}

    def execute(
        self, dispatch: Dispatch, inputs: tuple[Output, ...], unresolved: tuple[str, ...]
    ) -> Completion:
        route = dispatch.route
        task = route.task

        def error(code: str, recovery: str) -> ErrorIssue:
            return ErrorIssue(
                kind="error",
                code=code,
                category="execution",
                scope_refs=(task.task_id,),
                safe_message="CSV quality profiling could not complete.",
                origin=CSV_QUALITY.specialist_id,
                evidence_refs=(),
                recovery_class=recovery,
            )

        if dispatch.job_id != self._job_id or dispatch.attempt_id in self._records:
            return _completion(dispatch, error("INVALID_DISPATCH", "policy"))

        record: CSVProfile | ErrorIssue
        if (
            route.specialist_id != CSV_QUALITY.specialist_id
            or route.version != CSV_QUALITY.version
            or task.agent_name != CSV_QUALITY.agent_name
            or task.capability_ref != CSV_QUALITY.capability_ref
            or task.dependencies
            or inputs
        ):
            record = error("INVALID_QUALITY_ROUTE", "policy")
        else:
            try:
                if self._snapshot and self._dataset:
                    with self._dataset.snapshot(self._path) as source:
                        record = profile_csv(source)
                else:
                    if self._dataset:
                        self._dataset.read(self._path)
                    record = profile_csv(self._path)
                    if self._dataset:
                        self._dataset.read(self._path)
            except CSVProfileError:
                record = error("INVALID_CSV", "invalid_input")
            except ValueError:
                record = error("INVALID_DATASET_VERSION", "policy")
            except InterruptedError:
                raise
            except OSError:
                record = error("CSV_READ_FAILED", "permanent")
        self._records[dispatch.attempt_id] = (dispatch, record)
        return _completion(dispatch, record, self._dataset)

    @property
    def completions(self) -> tuple[Completion, ...]:
        """Execution receipts only. Acceptance belongs to the Supervisor."""
        return tuple(
            _completion(dispatch, record, self._dataset)
            for dispatch, record in self._records.values()
        )

    def verify(self, item: Completion) -> bool:
        receipt = self._records.get(item.dispatch.attempt_id)
        return receipt is not None and item == _completion(*receipt, self._dataset)

    def has_attempt(self, attempt_id: str) -> bool:
        return attempt_id in self._records

    def current_profile(
        self, dispatch: Dispatch, dataset: DatasetVersion, output: Output
    ) -> CSVProfile:
        """Audit only the latest attempt for this version in the current revision."""
        latest = next(reversed(self._records), None)
        if (
            dataset != self._dataset
            or latest is None
            or latest != output.attempt_id
            or self._records[latest][0].revision_id != dispatch.revision_id
        ):
            raise ValueError("Stale or foreign CSV evidence")
        return self.resolve(dispatch.job_id, output)

    def resolve(self, job_id: str, output: Output) -> CSVProfile:
        """Resolve the exact versioned profile containing metrics and quality findings."""
        receipt = self._records.get(output.attempt_id)
        if (
            job_id != self._job_id
            or receipt is None
            or not isinstance(receipt[1], CSVProfile)
            or output != _completion(*receipt, self._dataset).output
        ):
            raise ValueError("Unknown CSV quality output for this job")
        return receipt[1]
