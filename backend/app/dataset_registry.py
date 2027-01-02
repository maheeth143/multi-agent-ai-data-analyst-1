"""Synchronous local bindings for already admitted, trusted CSV originals."""

from pathlib import Path

from backend.app.agent_contracts import ContractModel, NonBlankText
from backend.app.csv_auditor import CSV_AUDITOR, AuditEvidence, CSVQualityAuditor
from backend.app.csv_preparation import PreparationConfig, PreparedDataset
from backend.app.csv_preparation_adapter import CSV_PREPARATION, CSVPreparationAdapter
from backend.app.csv_profiler import CSVProfile
from backend.app.csv_quality import CSV_QUALITY, CSVQualityAdapter, DatasetVersion
from backend.app.router import Router
from backend.app.workflow import Completion, Dispatch, Output


class SourceRef(ContractModel):
    job_id: NonBlankText
    dataset: DatasetVersion


class DatasetRegistry:
    """Trusted composition root only. Never register from task or planner fields."""

    def __init__(self) -> None:
        self._sources: dict[tuple[str, str], tuple[DatasetVersion, Path]] = {}
        self._jobs: set[str] = set()

    def register(self, dataset: DatasetVersion, path: Path) -> None:
        key = dataset.dataset_id, dataset.version
        if key in self._sources:
            raise ValueError("Dataset version already registered")
        original = path.resolve(strict=True)
        dataset.read(original)
        self._sources[key] = dataset, original

    def bind(
        self, job_id: str, dataset: DatasetVersion, config: PreparationConfig = PreparationConfig()
    ) -> "JobEvidence":
        source = SourceRef(job_id=job_id, dataset=dataset)
        entry = self._sources.get((dataset.dataset_id, dataset.version))
        if entry is None or entry[0] != dataset or job_id in self._jobs:
            raise ValueError("Unknown dataset version or job already bound")
        dataset.read(entry[1])
        job = JobEvidence(source, entry[1], config)
        self._jobs.add(job_id)
        return job


class JobEvidence:
    """One Manager executor/verifier per job. Resolution grants no audit approval."""

    router = Router([CSV_QUALITY, CSV_PREPARATION, CSV_AUDITOR], revision_bound=True)

    def __init__(self, source: SourceRef, path: Path, config: PreparationConfig):
        self._source = source
        self._path = path
        job, dataset = source.job_id, source.dataset
        self._quality = CSVQualityAdapter(job, path, dataset, snapshot=True)
        self._audit = CSVQualityAuditor(job, path, dataset, self._quality)
        self._prepare = CSVPreparationAdapter(job, path, config, dataset=dataset)
        self._attempts: dict[str, Completion] = {}
        self._revision = 0
        self._latest: dict[str, str] = {}

    @property
    def source(self) -> SourceRef:
        return self._source

    @property
    def completions(self) -> tuple[Completion, ...]:
        return tuple(self._attempts.values())

    def execute(
        self, dispatch: Dispatch, inputs: tuple[Output, ...], unresolved: tuple[str, ...]
    ) -> Completion:
        attempt = dispatch.attempt_id
        specialist = dispatch.route.specialist_id
        if dispatch.job_id != self.source.job_id or attempt in self._attempts:
            raise ValueError("Foreign job or reused attempt")
        if dispatch.revision_id < self._revision:
            raise ValueError("Stale dispatch revision")
        if specialist == CSV_PREPARATION.specialist_id:
            executor = self._prepare
        elif specialist in (CSV_QUALITY.specialist_id, CSV_AUDITOR.specialist_id):
            executor = self._audit
        else:
            raise ValueError("Unknown CSV specialist")
        item = executor.execute(dispatch, inputs, unresolved)
        self._revision = dispatch.revision_id
        self._attempts[attempt] = item
        self._latest[specialist] = attempt
        return item

    def verify(self, item: Completion) -> bool:
        if self._attempts.get(item.dispatch.attempt_id) != item:
            return False
        if item.output is not None:
            try:
                self.source.dataset.read(self._path)
            except InterruptedError:
                raise
            except (ValueError, OSError):
                return False
        if item.dispatch.route.specialist_id == CSV_PREPARATION.specialist_id:
            return self._prepare.verify(item)
        return self._audit.verify(item)

    def resolve(
        self, source: SourceRef, revision_id: int, output: Output
    ) -> CSVProfile | PreparedDataset | AuditEvidence:
        item = self._attempts.get(output.attempt_id)
        if (
            source != self.source
            or item is None
            or item.output != output
            or type(revision_id) is not int
            or item.dispatch.revision_id != revision_id
            or revision_id != self._revision
            or self._latest.get(item.dispatch.route.specialist_id) != output.attempt_id
            or not self.verify(item)
        ):
            raise ValueError("Stale or mismatched CSV evidence")
        specialist = item.dispatch.route.specialist_id
        if specialist == CSV_PREPARATION.specialist_id:
            return self._prepare.resolve(source.job_id, output)
        if specialist == CSV_QUALITY.specialist_id:
            return self._quality.resolve(source.job_id, output)
        return next(audit for audit in self._audit.audits if audit.completion == item)
