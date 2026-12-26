import json

import pytest
from pydantic import ValidationError

from backend.app.llm_provider import MockLLMProvider
from backend.app.planner import Planner, provider_request
from backend.app.planning import PlanningFailure, PlanningRequest, PlanningSuccess
from backend.app.task_dag import TaskDAG


def request(*outcomes, intent="descriptive", disposition="resolved", numeric=True, limit=5):
    return PlanningRequest.model_validate(
        {
            "schema_version": "1.0",
            "contract_type": "PlanningRequest",
            "objective": {
                "text": "Check sales data quality" if outcomes == ("quality",) else "Analyze sales",
                "intent": intent,
                "disposition": disposition,
                "requested_outcomes": outcomes,
            },
            "profile": {
                "profile_id": "synthetic",
                "row_count": 100,
                "has_numeric_columns": numeric,
            },
            "constraints": {
                "max_tasks": limit,
                "allowed_agents": [
                    "data_engineer",
                    "eda",
                    "visualization",
                    "business_analyst",
                    "quality_auditor",
                ],
            },
        }
    )


def task(label, agent, capability, *inputs):
    return {
        "label": label,
        "agent_name": agent,
        "capability_ref": capability,
        "predecessor_labels": list(inputs),
        "requiredness": "required",
    }


def sales():
    return {
        "kind": "plan_proposal",
        "requested_coverage": ["summary", "chart", "interpretation"],
        "tasks": [
            task("clean", "data_engineer", "prepare"),
            task("stats", "eda", "summary", "clean"),
            task("plot", "visualization", "chart", "stats"),
            task("explain", "business_analyst", "interpretation", "stats"),
            task("verify", "quality_auditor", "audit", "clean", "stats", "plot", "explain"),
        ],
    }


def quality():
    return {
        "kind": "plan_proposal",
        "requested_coverage": ["quality"],
        "tasks": [
            task("check", "data_engineer", "quality"),
            task("review", "quality_auditor", "audit", "check"),
        ],
    }


def run(req, proposal):
    provider = MockLLMProvider({provider_request(req): json.dumps(proposal)})
    return Planner(provider).plan(req)


def test_distinct_plans_and_independent_tasks():
    full = request("summary", "chart", "interpretation")
    small = request("quality", numeric=False, limit=2)
    planner = Planner(
        MockLLMProvider(
            {
                provider_request(full): json.dumps(sales()),
                provider_request(small): json.dumps(quality()),
            }
        )
    )
    result = planner.plan(full)
    assert isinstance(result, PlanningSuccess)
    assert result == planner.plan(full)
    plan = result.plan
    assert plan.omissions[0].agent_name == "ml"
    assert "Descriptive" in plan.omissions[0].reason
    ids = {t.capability_ref: t.task_id for t in plan.tasks}
    assert set(ids) == {"prepare", "summary", "chart", "interpretation", "audit"}
    assert "clean" not in ids.values()
    graph = TaskDAG(plan)
    assert graph.ready_tasks({}) == (ids["prepare"],)
    accepted = {ids["prepare"]: "execution_valid", ids["summary"]: "execution_valid"}
    assert set(graph.ready_tasks(accepted)) == {ids["chart"], ids["interpretation"]}
    assert graph.topological_order()[-1] == ids["audit"]
    assert plan.tasks[1].dependencies[0].required_output_names == ("prepared_data",)
    short = planner.plan(small)
    assert isinstance(short, PlanningSuccess)
    assert [t.capability_ref for t in short.plan.tasks] == ["quality", "audit"]
    assert short.plan.tasks[1].dependencies[0].predecessor_task_id == short.plan.tasks[0].task_id


@pytest.mark.parametrize(
    ("index", "field", "value", "code"),
    [
        (0, "label", "stats", "INVALID_DAG"),
        (1, "predecessor_labels", ["absent"], "INVALID_DAG"),
        (1, "predecessor_labels", ["stats"], "INVALID_DAG"),
        (0, "predecessor_labels", ["stats"], "INVALID_DAG"),
        (1, "predecessor_labels", [], "INVALID_INPUTS"),
        (2, "predecessor_labels", ["clean"], "INVALID_INPUTS"),
        (4, "predecessor_labels", ["plot"], "AUDIT_REQUIRED"),
        (4, "predecessor_labels", ["stats", "clean", "plot", "explain", "plot"], "AUDIT_REQUIRED"),
        (2, "agent_name", "eda", "ROLE_MISMATCH"),
        (2, "agent_name", "manager", "INVALID_PROPOSAL"),
        (2, "capability_ref", "execute_python", "UNKNOWN_CAPABILITY"),
        (2, "script", "print(1)", "INVALID_PROPOSAL"),
        (2, "label", "a" * 49, "INVALID_PROPOSAL"),
        (2, "requiredness", "optional", "INVALID_PROPOSAL"),
    ],
)
def test_rejects_invalid_proposals(index, field, value, code):
    proposal = sales()
    proposal["tasks"][index][field] = value
    result = run(request("summary", "chart", "interpretation"), proposal)
    assert isinstance(result, PlanningFailure)
    assert result.error.code == code


def test_missing_audit():
    proposal = quality()
    proposal["tasks"].pop()
    assert run(request("quality"), proposal).error.code == "AUDIT_REQUIRED"


def test_claimed_coverage_cannot_replace_required_tasks():
    proposal = quality()
    proposal["requested_coverage"] = ["summary"]
    assert run(request("summary"), proposal).error.code == "COVERAGE_MISMATCH"
    assert run(request("quality"), proposal).error.code == "COVERAGE_MISMATCH"


@pytest.mark.parametrize("intent", ["classification", "regression", "clustering"])
def test_ml_deferred_before_provider_call(intent):
    req = request("predict_sales", intent=intent)
    result = Planner(MockLLMProvider({})).plan(req)
    assert result.status == "unsupported"
    assert result.error.code == "ML_DEFERRED"


@pytest.mark.parametrize(
    ("req", "code"),
    [
        (request("summary", numeric=False), "PROFILE_INCOMPATIBLE"),
        (request("quality", limit=1), "CONSTRAINT_CONFLICT"),
        (request("quality", disposition="ambiguous"), "NEEDS_INPUT"),
        (request(), "NEEDS_INPUT"),
        (request("forecast"), "UNSUPPORTED_INTENT"),
    ],
)
def test_preflight(req, code):
    assert Planner(MockLLMProvider({})).plan(req).error.code == code


def test_forbidden_auditor():
    data = request("quality").model_dump()
    data["constraints"]["allowed_agents"] = ["data_engineer"]
    req = PlanningRequest.model_validate(data)
    assert run(req, quality()).error.code == "CONSTRAINT_CONFLICT"


def test_provider_failure_is_sanitized_and_never_retried():
    class Offline:
        calls = 0

        def generate_structured(self, prompt, response_model):
            self.calls += 1
            raise TimeoutError("private diagnostic")

    provider = Offline()
    result = Planner(provider).plan(request("quality"))
    assert result.error.code == "PROVIDER_FAILURE"
    assert "private" not in result.model_dump_json()
    assert provider.calls == 1


def test_malformed_json():
    req = request("quality")
    result = Planner(MockLLMProvider({provider_request(req): "{"})).plan(req)
    assert result.error.code == "INVALID_PROPOSAL"


def test_profile_rejects_raw_data():
    data = request("quality").model_dump()
    data["profile"]["rows"] = [[1]]
    with pytest.raises(ValidationError):
        PlanningRequest.model_validate(data)
