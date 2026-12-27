"""Run the compiled Manager graph with isolated, synthetic specialist fixtures."""

import json

from backend.app.llm_provider import MockLLMProvider
from backend.app.manager import Manager, Run, Services
from backend.app.planner import CATALOG, CATALOG_VERSION, provider_request
from backend.app.router import Registration, Router
from backend.app.scheduler import Capacity
from backend.app.workflow import Completion, Dispatch, Output

from .demo_dispatch import mock_inputs
from .demo_supervisor import synthetic_result


class SyntheticAdapter:
    def __init__(self, scenario):
        self.scenario = scenario
        self.receipts = {}

    def execute(
        self, dispatch: Dispatch, inputs: tuple[Output, ...], unresolved: tuple[str, ...]
    ) -> Completion:
        first = not self.receipts
        if self.scenario == "interrupt":
            raise InterruptedError
        if self.scenario == "stale" and self.receipts:
            return next(iter(self.receipts.values()))
        failure = None
        if self.scenario == "exhaust" or (first and self.scenario == "retry"):
            failure = "transient"
        elif first and self.scenario in {"replan", "invalid_revision"}:
            failure = "invalid_input"
        elif self.scenario in {"policy", "permanent"}:
            failure = self.scenario
        reject = "chart_artifact" if self.scenario == "correct" and not unresolved else None
        item = synthetic_result(dispatch, inputs, unresolved, failure, reject)
        self.receipts[dispatch.attempt_id] = item
        return item


def fixture(scenario="sales", workers=2):
    quality = scenario == "quality"
    request, proposal = mock_inputs(quality)
    if scenario == "clarify":
        objective = request.objective.model_copy(update={"disposition": "ambiguous"})
        request = request.model_copy(update={"objective": objective})
    if scenario == "ml":
        objective = request.objective.model_copy(update={"intent": "regression"})
        request = request.model_copy(update={"objective": objective})
    run = Run(
        job_id="demo-" + scenario,
        request=request,
        dataset_ready=True,
        authorized=True,
        capacity=Capacity(workers=workers),
        step_limit=3 if scenario == "limit" else 64,
    )

    def services(run):
        prompt = provider_request(run.request)
        revised = json.loads(json.dumps(proposal))
        if scenario == "invalid_revision":
            revised["tasks"].pop()
        else:
            for task in revised["tasks"]:
                if task["label"] == "prepare":
                    task["label"] = "clean"
                task["predecessor_labels"] = [
                    "clean" if name == "prepare" else name for name in task["predecessor_labels"]
                ]
        registrations = []
        for name, spec in CATALOG.items():
            inputs = [CATALOG[p].output for p in spec.prerequisites] or ["dataset"]
            if name == "audit":
                inputs = [c.output for key, c in CATALOG.items() if key != "audit"]
            registrations.append(
                Registration(
                    specialist_id="mock-" + spec.agent,
                    agent_name=spec.agent,
                    capability_ref=name,
                    version=CATALOG_VERSION,
                    supported_inputs=inputs,
                    available=scenario != "blocked",
                    execution_eligible=True,
                )
            )
        adapter = SyntheticAdapter(scenario)
        return Services(
            provider=MockLLMProvider({prompt: json.dumps(proposal)}),
            router=Router(registrations),
            executor=adapter,
            verify=lambda item: adapter.receipts.get(item.dispatch.attempt_id) == item,
            replan_provider=MockLLMProvider({prompt: json.dumps(revised)}),
        )

    return Manager(services), run


def main():
    print("SIMULATION ONLY | sequential synthetic batches | publication disabled")
    for scenario in (
        "sales",
        "sales-single",
        "quality",
        "retry",
        "exhaust",
        "correct",
        "replan",
        "interrupt",
        "clarify",
        "blocked",
        "limit",
    ):
        manager, run = fixture(scenario, workers=1 if scenario == "sales-single" else 2)
        result = manager.invoke(run)
        print(scenario, result.reason, result.steps, " -> ".join(result.trace))
        if result.batches:
            print("  ", " / ".join("+".join(batch) for batch in result.batches), result.decisions)


if __name__ == "__main__":
    main()
