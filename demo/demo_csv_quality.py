"""Real profiling of a synthetic fixture, mock planning and no registered auditor."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.app.csv_quality import CSV_QUALITY, CSVQualityAdapter
from backend.app.llm_provider import MockLLMProvider
from backend.app.manager import Manager, Outcome, Run, Services
from backend.app.planner import provider_request
from backend.app.planning import DatasetProfile
from backend.app.router import Router
from demo.demo_dispatch import mock_inputs

SAMPLE = "item,units\nA,10\nB,\nA,10\n"


def quality_plan(job_id: str) -> tuple[Run, MockLLMProvider]:
    request, proposal = mock_inputs(quality=True)
    # Declared fixture metadata for planning, independent of measured output.
    profile = DatasetProfile(profile_id="sample", row_count=3, has_numeric_columns=True)
    request = request.model_copy(update={"profile": profile})
    run = Run(job_id=job_id, request=request, authorized=True, dataset_ready=True)
    provider = MockLLMProvider({provider_request(request): json.dumps(proposal)})
    return run, provider


def run_fixture(path: Path, job_id: str = "csv-demo") -> tuple[Outcome, CSVQualityAdapter]:
    run, provider = quality_plan(job_id)
    adapter = CSVQualityAdapter(job_id, path)
    services = Services(provider, Router([CSV_QUALITY]), adapter, adapter.verify)
    return Manager(lambda _: services).invoke(run), adapter


def main() -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "sample.csv"
        path.write_text(SAMPLE, encoding="utf-8")
        outcome, adapter = run_fixture(path)
        print("Synthetic CSV | real profile_csv | mock planner | no auditor")
        for item in adapter.completions:
            if item.output is not None:
                profile = adapter.resolve(outcome.job_id, item.output)
                print(json.dumps(profile.to_dict()))
            else:
                print(item.result.errors)
        print(outcome.decisions, outcome.reason, outcome.publication)


if __name__ == "__main__":
    main()
