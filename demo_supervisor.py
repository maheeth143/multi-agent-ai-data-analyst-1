"""Synthetic Manager scenarios. No real workers, analysis or audit decisions."""

import json

from backend.app.agent_contracts import AgentResult, ErrorIssue
from backend.app.llm_provider import MockLLMProvider
from backend.app.planner import CATALOG, provider_request
from backend.app.scheduler import Capacity
from backend.app.supervisor import Supervisor
from backend.app.workflow import AuditDecision, Budget, Completion, Finding, Output
from demo_dispatch import mock_inputs, mock_routes


class Simulation:
    def __init__(self, budget=Budget(), quality=False):
        self.request, self.proposal = mock_inputs(quality)
        self.receipts = {}
        self.job = Supervisor(
            "synthetic",
            self.request,
            self.provider(self.proposal),
            self.verify,
            budget=budget,
            capacity=Capacity(workers=2),
        )

    def provider(self, proposal):
        return MockLLMProvider({provider_request(self.request): json.dumps(proposal)})

    def verify(self, item):
        return self.receipts.get(item.dispatch.attempt_id) == item

    def dispatch(self):
        return self.job.dispatch(mock_routes(self.job.revision.plan), dataset_ready=True)

    def result(self, dispatch, failure=None, reject=None, correctable=True):
        task = dispatch.route.task
        ref = "simulated:" + dispatch.attempt_id
        evidence = ["evidence:" + ref]
        errors = []
        output = audit = None
        if failure:
            errors.append(
                ErrorIssue(
                    kind="error",
                    code="SIMULATED",
                    category="execution",
                    scope_refs=[],
                    safe_message="Simulated failure",
                    origin="simulation",
                    evidence_refs=evidence,
                    recovery_class=failure,
                )
            )
        else:
            output = Output(
                task_id=task.task_id,
                attempt_id=dispatch.attempt_id,
                output_name=CATALOG[task.capability_ref].output,
                output_ref=ref,
                evidence_refs=evidence,
            )
            if task.agent_name == "quality_auditor":
                findings = []
                if reject:
                    affected = next(o for o in self.job.outputs if o.output_name == reject)
                    findings.append(
                        Finding(
                            task_id=affected.task_id,
                            output_ref=affected.output_ref,
                            code="SIMULATED_DISCREPANCY",
                            correctable=correctable,
                        )
                    )
                audit = AuditDecision(
                    audit_id=ref,
                    revision_id=dispatch.revision_id,
                    outcome="rejected" if reject else "accepted",
                    scope=self.job.outputs,
                    findings=findings,
                    resolves_decision_refs=() if reject else self.job.state.unresolved,
                )
        result = AgentResult(
            schema_version="1.0",
            contract_type="AgentResult",
            task_id=task.task_id,
            agent_name=task.agent_name,
            status="failed" if failure else "succeeded",
            finding_refs=[],
            metric_refs=[],
            artifact_refs=[],
            evidence_refs=evidence,
            warnings=[],
            errors=errors,
        )
        item = Completion(dispatch=dispatch, result=result, output=output, audit=audit)
        self.receipts[dispatch.attempt_id] = item
        return item

    def finish(self, reject=None):
        waves = []
        for _ in self.job.revision.plan.tasks:
            batch = self.dispatch()
            waves.append([d.route.task.capability_ref for d in batch])
            for dispatch in batch:
                action = self.job.complete(self.result(dispatch, reject=reject))
                if action != "ACCEPTED":
                    return waves, action
        raise RuntimeError("Simulation did not reach an audit")


def main():
    print("SIMULATION ONLY | synthetic evidence and independent mock auditor")
    sim = Simulation()
    print("A", sim.finish(), sim.job.publication())
    sim = Simulation()
    first = sim.result(sim.dispatch()[0], "transient")
    print("B", sim.job.complete(first), sim.finish())
    sim = Simulation()
    for _ in range(2):
        print("C", sim.job.complete(sim.result(sim.dispatch()[0], "transient")))
    sim = Simulation()
    print("D", sim.finish("chart_artifact"), sim.finish())
    approval = sim.job.attempts[-1].completion
    sim.job.invalidate(sim.job.outputs[0].task_id)
    print("D old approval", sim.job.complete(approval), sim.job.publication().analytical_acceptance)
    sim = Simulation()
    failed = sim.result(sim.dispatch()[0], "transient")
    sim.job.complete(failed)
    retry = sim.result(sim.dispatch()[0])
    print(
        "E late",
        sim.job.complete(failed),
        "retry",
        sim.job.complete(retry),
        "duplicate",
        sim.job.complete(retry),
    )
    sim.job.invalidate(retry.result.task_id)
    print("E", sim.job.replan(sim.provider(sim.proposal)), sim.job.complete(retry))
    sim = Simulation(Budget(replans=2))
    print("F", sim.job.complete(sim.result(sim.dispatch()[0], "invalid_input")))
    revised = json.loads(json.dumps(sim.proposal))
    for task in revised["tasks"]:
        if task["label"] == "prepare":
            task["label"] = "clean"
        task["predecessor_labels"] = [
            "clean" if label == "prepare" else label for label in task["predecessor_labels"]
        ]
    print(
        "F",
        sim.job.replan(sim.provider({})),
        sim.job.replan(sim.provider(revised)),
        len(sim.job.revisions),
    )
    print("F", sim.job.complete(sim.result(sim.dispatch()[0], "invalid_input")))
    sim = Simulation()
    late = sim.result(sim.dispatch()[0])
    print("G", sim.job.interrupt(), sim.job.complete(late))


if __name__ == "__main__":
    main()
