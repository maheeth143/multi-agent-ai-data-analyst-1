from itertools import permutations

import pytest
from pydantic import ValidationError

from backend.app.agent_contracts import AgentResult, ExecutionPlan, TaskSpec
from backend.app.llm_provider import LLMProvider, MockLLMProvider
from backend.app.task_dag import TaskDAG


def dependency(task_id, acceptance="execution_valid"):
    return {
        "predecessor_task_id": task_id,
        "required_acceptance": acceptance,
        "required_output_names": ["prepared_data"],
        "failure_policy_ref": "policy:stop",
    }


def task(task_id, *dependencies, agent_name="data_engineer"):
    return {
        "task_id": task_id,
        "spec_version": 1,
        "capability_ref": "capability:example",
        "agent_name": agent_name,
        "purpose": "Exercise the planning foundation",
        "dependencies": list(dependencies),
        "requiredness": "required",
    }


def result(status="succeeded", **overrides):
    return {
        "schema_version": "1.0",
        "contract_type": "AgentResult",
        "task_id": "prepare",
        "agent_name": "data_engineer",
        "status": status,
        "finding_refs": [],
        "metric_refs": [],
        "evidence_refs": [],
        "artifact_refs": [],
        "warnings": [],
        "errors": [],
        **overrides,
    }


def issue(**overrides):
    return {
        "kind": "error",
        "code": "INVALID_INPUT",
        "category": "execution",
        "scope_refs": [],
        "safe_message": "The input is invalid.",
        "origin": "data_engineer",
        "evidence_refs": [],
        "recovery_class": "invalid_input",
        **overrides,
    }


def test_accepts_valid_contracts_and_round_trips_json():
    raw = task("inspect", dependency("prepare"), agent_name="eda")
    validated = TaskSpec.model_validate(raw)
    assert validated.dependencies[0].predecessor_task_id == "prepare"
    assert TaskSpec.model_validate_json(validated.model_dump_json()) == validated
    assert AgentResult.model_validate(result(finding_refs=["finding:1"])).status == "succeeded"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("task_id", 42),
        ("task_id", "   "),
        ("spec_version", "1"),
        ("spec_version", True),
        ("spec_version", 0),
        ("agent_name", "planner"),
        ("dependencies", "prepare"),
        ("purpose", None),
        ("unexpected", 1),
    ],
)
def test_rejects_invalid_task_fields(field, value):
    with pytest.raises(ValidationError) as exc:
        TaskSpec.model_validate({**task("prepare"), field: value})
    assert exc.value.errors()[0]["loc"] == (field,)


def test_rejects_invalid_nested_dependency():
    with pytest.raises(ValidationError, match="required_acceptance"):
        TaskSpec.model_validate(task("eda", dependency("prepare", "succeeded")))


@pytest.mark.parametrize(
    ("tasks", "message"),
    [
        ([task("a"), task("a")], "duplicate task ID: a"),
        ([task("a", dependency("b"))], "missing dependency b"),
        ([task("a", dependency("a"))], "depends on itself"),
        (
            [task("a", dependency("c")), task("b", dependency("a")), task("c", dependency("b"))],
            "task dependency cycle",
        ),
    ],
)
def test_rejects_invalid_dags(tasks, message):
    with pytest.raises(ValueError, match=message):
        TaskDAG(ExecutionPlan.model_validate({"tasks": tasks}))


def test_topological_order_is_deterministic_for_permutations():
    tasks = (
        task("b"),
        task("a"),
        task("c", dependency("b"), dependency("a")),
        task("d", dependency("a")),
    )
    for ordering in permutations(tasks):
        dag = TaskDAG(ExecutionPlan.model_validate({"tasks": list(ordering)}))
        assert dag.topological_order() == ("a", "b", "c", "d")


def test_ready_tasks_honor_independence_and_acceptance_levels():
    plan = ExecutionPlan.model_validate(
        {
            "tasks": [
                task("prepare"),
                task("profile"),
                task("eda", dependency("prepare")),
                task("report", dependency("eda", "formal_audit"), dependency("profile")),
            ]
        }
    )
    dag = TaskDAG(plan)
    assert dag.ready_tasks({}) == ("prepare", "profile")
    assert dag.ready_tasks({}, pending_task_ids={"profile"}) == ("profile",)
    assert dag.ready_tasks({"prepare": "execution_valid"}) == ("profile", "eda")
    assert dag.ready_tasks({"prepare": "formal_audit"}) == ("profile", "eda")
    accepted = {"prepare": "execution_valid", "profile": "execution_valid", "eda": "execution_valid"}
    assert dag.ready_tasks(accepted) == ()
    assert dag.ready_tasks({**accepted, "eda": "formal_audit"}) == ("report",)


def test_mock_replays_fresh_typed_responses():
    fixtures = {"create plan": '{"tasks":[]}'}
    provider: LLMProvider = MockLLMProvider(fixtures)
    fixtures["create plan"] = "{}"
    first = provider.generate_structured("create plan", ExecutionPlan)
    second = provider.generate_structured("create plan", ExecutionPlan)
    assert first == second == ExecutionPlan(tasks=())
    assert first is not second


@pytest.mark.parametrize("payload", ["{", '{"tasks":2}', '{"tasks":[],"surprise":true}'])
def test_mock_fails_closed_on_invalid_responses(payload):
    provider = MockLLMProvider({"create plan": payload})
    with pytest.raises(ValidationError):
        provider.generate_structured("create plan", ExecutionPlan)


def test_mock_rejects_unknown_prompts():
    with pytest.raises(LookupError, match="no mock response"):
        MockLLMProvider({}).generate_structured("create plan", ExecutionPlan)


def test_result_preserves_structured_error():
    raw = result("failed", errors=[issue()], evidence_refs=["evidence:diagnostic"])
    validated = AgentResult.model_validate(raw)
    assert validated.errors[0].code == "INVALID_INPUT"
    assert validated.errors[0].recovery_class == "invalid_input"
    assert AgentResult.model_validate_json(validated.model_dump_json()) == validated


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        (result("failed", errors=[]), "requires a structured error"),
        (result("failed", errors=[issue(code=12)]), "valid string"),
        (result("failed", errors=[issue(safe_message=" ")]), "non-whitespace"),
        (result("succeeded", errors=[issue()]), "cannot carry errors"),
        (result("not_applicable"), "requires an explanatory warning"),
        (result("refused", errors=[issue()], metric_refs=["metric:1"]), "cannot publish"),
        (result("running"), "succeeded"),
        (result(schema_version="2.0"), "1.0"),
    ],
)
def test_rejects_result_contract_violations(raw, message):
    with pytest.raises(ValidationError, match=message):
        AgentResult.model_validate(raw)
