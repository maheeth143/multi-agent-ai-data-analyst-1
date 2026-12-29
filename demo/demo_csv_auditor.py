"""Two synthetic local quality runs with real profiling and mock planning."""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend.app.csv_auditor import CSVQualityAuditor
from backend.app.csv_profiler import CSVProfile, profile_csv
from backend.app.csv_quality import CSVQualityAdapter, DatasetVersion
from backend.app.manager import Manager, Outcome, Services
from demo.demo_csv_quality import SAMPLE, quality_plan

DATASET = DatasetVersion(
    dataset_id="sample", version="1", sha256=sha256(SAMPLE.encode()).hexdigest()
)


def run_fixture(
    path: Path, dataset: DatasetVersion = DATASET
) -> tuple[Outcome, CSVQualityAdapter, CSVQualityAuditor]:
    run, provider = quality_plan("csv-audit-demo")
    producer = CSVQualityAdapter(run.job_id, path, dataset)
    auditor = CSVQualityAuditor(run.job_id, path, dataset, producer)
    services = Services(provider, auditor.router, auditor, auditor.verify)
    return Manager(lambda _: services).invoke(run), producer, auditor


def show(path: Path) -> None:
    outcome, producer, auditor = run_fixture(path)
    for evidence in auditor.audits:
        decision = evidence.completion.audit
        if decision is None:
            print(evidence.completion.result.errors)
            continue
        profile = producer.resolve(outcome.job_id, decision.scope[0])
        print("Revision", decision.revision_id, "profile", profile.to_dict())
        print("Independent measurements", evidence.measurements)
        print(
            decision.outcome,
            [finding.code for finding in decision.findings],
            "resolved rejections",
            len(decision.resolves_decision_refs),
        )
    print(outcome.decisions, outcome.reason, outcome.publication)


def main() -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "sample.csv"
        path.write_bytes(SAMPLE.encode())
        print("A | Real CSV quality check")
        show(path)
        print("B | Inject one incorrect row count before recording the first profile")
        first = True

        def corrupt_once(source: Path) -> CSVProfile:
            nonlocal first
            profile = profile_csv(source)
            if first:
                first = False
                return replace(profile, row_count=profile.row_count + 1)
            return profile

        with patch("backend.app.csv_quality.profile_csv", side_effect=corrupt_once):
            show(path)


if __name__ == "__main__":
    main()
