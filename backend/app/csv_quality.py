"""In-memory quality binding for trusted local CSV fixtures, one instance per run."""

from pathlib import Path

from backend.app.agent_contracts import AgentResult, ErrorIssue
from backend.app.csv_profiler import CSVProfile, CSVProfileError, profile_csv
from backend.app.planner import CATALOG, CATALOG_VERSION
from backend.app.router import Registration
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


def _completion(dispatch: Dispatch, record: CSVProfile | ErrorIssue) -> Completion:
    task = dispatch.route.task
    ref = f"csv:{dispatch.job_id}:{dispatch.revision_id}:{dispatch.attempt_id}"
    output = None
    if isinstance(record, CSVProfile):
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

    def __init__(self, job_id: str, path: Path):
        self._job_id = job_id
        self._path = path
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
                record = profile_csv(self._path)
            except CSVProfileError:
                record = error("INVALID_CSV", "invalid_input")
            except InterruptedError:
                raise
            except OSError:
                record = error("CSV_READ_FAILED", "permanent")
        self._records[dispatch.attempt_id] = (dispatch, record)
        return _completion(dispatch, record)

    @property
    def completions(self) -> tuple[Completion, ...]:
        """Execution receipts only. Acceptance belongs to the Supervisor."""
        return tuple(_completion(dispatch, record) for dispatch, record in self._records.values())

    def verify(self, item: Completion) -> bool:
        receipt = self._records.get(item.dispatch.attempt_id)
        return receipt is not None and item == _completion(*receipt)

    def resolve(self, job_id: str, output: Output) -> CSVProfile:
        """Resolve the exact versioned profile containing metrics and quality findings."""
        receipt = self._records.get(output.attempt_id)
        if (
            job_id != self._job_id
            or receipt is None
            or not isinstance(receipt[1], CSVProfile)
            or output != _completion(*receipt).output
        ):
            raise ValueError("Unknown CSV quality output for this job")
        return receipt[1]
