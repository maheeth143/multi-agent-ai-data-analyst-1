"""In-memory execution binding for deterministic EDA summaries."""

from backend.app.agent_contracts import AgentResult, ErrorIssue
from backend.app.csv_preparation_adapter import CSVPreparationAdapter
from backend.app.eda import EDASummary, summarize_dataset
from backend.app.planner import CATALOG, CATALOG_VERSION
from backend.app.router import Registration
from backend.app.workflow import Completion, Dispatch, Output

EDA_SUMMARIZER = Registration(
    specialist_id="eda-summarizer",
    agent_name="eda",
    capability_ref="summary",
    version=CATALOG_VERSION,
    supported_inputs=("prepared_data",),
    available=True,
    execution_eligible=True,
)


def _completion(
    dispatch: Dispatch,
    record: EDASummary | ErrorIssue,
) -> Completion:
    task = dispatch.route.task

    ref = (
        f"statistics:{dispatch.job_id}:"
        f"{dispatch.revision_id}:{dispatch.attempt_id}"
    )

    output = None

    if isinstance(record, EDASummary):
        output = Output(
            task_id=task.task_id,
            attempt_id=dispatch.attempt_id,
            output_name=CATALOG["summary"].output,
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

    return Completion(
        dispatch=dispatch,
        result=result,
        output=output,
    )


class EDASummaryAdapter:
    """Resolve trusted prepared data and produce a statistics output."""

    def __init__(
        self,
        job_id: str,
        preparation: CSVPreparationAdapter,
    ) -> None:
        self._job_id = job_id
        self._preparation = preparation
        self._records: dict[
            str, tuple[Dispatch, EDASummary | ErrorIssue]
        ] = {}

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
                safe_message="EDA summary could not be completed.",
                origin=EDA_SUMMARIZER.specialist_id,
                evidence_refs=(),
                recovery_class=recovery,
            )

        if (
            dispatch.job_id != self._job_id
            or dispatch.attempt_id in self._records
        ):
            return _completion(
                dispatch,
                error("INVALID_DISPATCH", "policy"),
            )

        valid_dependency = (
            len(task.dependencies) == 1
            and task.dependencies[0].required_acceptance == "execution_valid"
            and task.dependencies[0].required_output_names == ("prepared_data",)
            and len(inputs) == 1
            and inputs[0].task_id
            == task.dependencies[0].predecessor_task_id
            and inputs[0].output_name == "prepared_data"
        )

        if (
            route.specialist_id != EDA_SUMMARIZER.specialist_id
            or route.version != EDA_SUMMARIZER.version
            or task.agent_name != EDA_SUMMARIZER.agent_name
            or task.capability_ref != EDA_SUMMARIZER.capability_ref
            or not valid_dependency
            or unresolved
        ):
            record: EDASummary | ErrorIssue = error(
                "INVALID_EDA_ROUTE",
                "policy",
            )
        else:
            try:
                prepared = self._preparation.resolve(
                    self._job_id,
                    inputs[0],
                )
                record = summarize_dataset(prepared)

            except InterruptedError:
                raise

            except (TypeError, ValueError):
                record = error(
                    "INVALID_EDA_INPUT",
                    "invalid_input",
                )

        self._records[dispatch.attempt_id] = (dispatch, record)

        return _completion(dispatch, record)

    @property
    def completions(self) -> tuple[Completion, ...]:
        """Return immutable execution receipts."""
        return tuple(
            _completion(dispatch, record)
            for dispatch, record in self._records.values()
        )

    def verify(self, item: Completion) -> bool:
        receipt = self._records.get(item.dispatch.attempt_id)

        return (
            receipt is not None
            and item == _completion(*receipt)
        )

    def resolve(
        self,
        job_id: str,
        output: Output,
    ) -> EDASummary:
        """Resolve only the exact successful statistics output."""
        receipt = self._records.get(output.attempt_id)

        if (
            job_id != self._job_id
            or receipt is None
            or not isinstance(receipt[1], EDASummary)
            or output != _completion(*receipt).output
        ):
            raise ValueError("Unknown EDA summary output for this job")

        return receipt[1]