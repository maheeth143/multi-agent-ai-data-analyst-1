"""In-memory execution binding for deterministic CSV preparation."""

from pathlib import Path

from backend.app.agent_contracts import AgentResult, ErrorIssue
from backend.app.csv_preparation import (
    PreparationConfig,
    PreparedDataset,
    prepare_csv,
)
from backend.app.csv_profiler import CSVProfileError
from backend.app.planner import CATALOG, CATALOG_VERSION
from backend.app.router import Registration
from backend.app.workflow import Completion, Dispatch, Output

CSV_PREPARATION = Registration(
    specialist_id="csv-preparer",
    agent_name="data_engineer",
    capability_ref="prepare",
    version=CATALOG_VERSION,
    supported_inputs=("dataset",),
    available=True,
    execution_eligible=True,
)


def _completion(
    dispatch: Dispatch, record: PreparedDataset | ErrorIssue
) -> Completion:
    task = dispatch.route.task
    ref = (
        f"prepared:{dispatch.job_id}:"
        f"{dispatch.revision_id}:{dispatch.attempt_id}"
    )
    output = None
    if isinstance(record, PreparedDataset):
        output = Output(
            task_id=task.task_id,
            attempt_id=dispatch.attempt_id,
            output_name=CATALOG["prepare"].output,
            output_ref=ref,
            evidence_refs=(ref,),
        )

    result = AgentResult(
        schema_version="1.0",
        contract_type="AgentResult",
        task_id=task.task_id,
        agent_name=task.agent_name,
        status="succeeded" if output else "failed",
        finding_refs=(),
        metric_refs=(),
        evidence_refs=(ref,) if output else (),
        artifact_refs=(ref,) if output else (),
        warnings=(),
        errors=(record,) if isinstance(record, ErrorIssue) else (),
    )
    return Completion(dispatch=dispatch, result=result, output=output)


class CSVPreparationAdapter:
    """Bind a trusted local path/config; never accept paths from task inputs."""

    def __init__(
        self,
        job_id: str,
        path: str | Path,
        config: PreparationConfig = PreparationConfig(),
    ) -> None:
        self._job_id = job_id
        self._path = Path(path)
        self._config = config
        self._records: dict[str, tuple[Dispatch, PreparedDataset | ErrorIssue]] = {}

    def execute(
        self,
        dispatch: Dispatch,
        inputs: tuple[Output, ...],
        unresolved: tuple[str, ...],
    ) -> Completion:
        route = dispatch.route
        task = route.task

        def error(code: str, recovery: str) -> ErrorIssue:
            return ErrorIssue(
                kind="error",
                code=code,
                category="execution",
                scope_refs=(task.task_id,),
                safe_message="CSV preparation could not complete.",
                origin=CSV_PREPARATION.specialist_id,
                evidence_refs=(),
                recovery_class=recovery,
            )

        if dispatch.job_id != self._job_id or dispatch.attempt_id in self._records:
            return _completion(dispatch, error("INVALID_DISPATCH", "policy"))

        if (
            route.specialist_id != CSV_PREPARATION.specialist_id
            or route.version != CSV_PREPARATION.version
            or task.agent_name != CSV_PREPARATION.agent_name
            or task.capability_ref != CSV_PREPARATION.capability_ref
            or task.dependencies
            or inputs
        ):
            record: PreparedDataset | ErrorIssue = error(
                "INVALID_PREPARATION_ROUTE", "policy"
            )
        else:
            try:
                record = prepare_csv(self._path, self._config)
            except InterruptedError:
                raise
            except CSVProfileError:
                record = error("INVALID_CSV", "invalid_input")
            except (TypeError, ValueError):
                record = error("INVALID_PREPARATION_CONFIG", "invalid_input")
            except OSError:
                record = error("CSV_READ_FAILED", "permanent")

        self._records[dispatch.attempt_id] = (dispatch, record)
        return _completion(dispatch, record)

    @property
    def completions(self) -> tuple[Completion, ...]:
        """Return execution receipts; acceptance remains the Supervisor's job."""
        return tuple(
            _completion(dispatch, record)
            for dispatch, record in self._records.values()
        )

    def verify(self, item: Completion) -> bool:
        receipt = self._records.get(item.dispatch.attempt_id)
        return receipt is not None and item == _completion(*receipt)

    def resolve(self, job_id: str, output: Output) -> PreparedDataset:
        """Resolve only the exact prepared output belonging to this job."""
        receipt = self._records.get(output.attempt_id)
        if (
            job_id != self._job_id
            or receipt is None
            or not isinstance(receipt[1], PreparedDataset)
            or output != _completion(*receipt).output
        ):
            raise ValueError("Unknown CSV preparation output for this job")
        return receipt[1]
