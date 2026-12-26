# multi-agent-ai-data-analyst-1
Autonomous multi-agent data analytics system with dynamic agent orchestration, machine learning, evidence-based verification and AI-driven insights.

## Python agent foundation

Use the implementation worktree with an installed CPython 3.12 and uv 0.13.13.
In PowerShell, set `$uvTool` and `$python312` to the absolute paths of those executables.
Run from the worktree root:

```powershell
& $uvTool sync --locked --group dev --python $python312 --no-python-downloads --no-build
& ./.venv/Scripts/python.exe -m pytest
& ./.venv/Scripts/ruff.exe check .
& $uvTool pip check --python ./.venv/Scripts/python.exe
```

- `backend/app/agent_contracts.py` contains strict internal subsets of the draft task, plan,
  and result contracts. The result uses the draft's `1.0` discriminator for local validation.
  Full wire envelopes, catalog and reference resolution, and lifecycle transitions are deferred.
- `backend/app/task_dag.py` validates graph structure and returns deterministic dependency
  waves. Readiness uses acceptance levels and optional pending IDs supplied by the caller.
  Dispatch requires additional checks for outputs, lineage and policy.
- `backend/app/llm_provider.py` validates fixture JSON against the requested Pydantic model.
  The tests exercise the mock locally and call the existing health route through ASGI.

## Mock Planner example

Run this Python snippet from the repository root using the implementation environment.
Supply an interpreted objective with outcomes from `quality`, `summary`, `chart`, and
`interpretation`. The latter three require a nonempty profile with numeric columns.
A validated plan proposes work. Execution and audit decisions happen later.

```python
import json
from backend.app.llm_provider import MockLLMProvider
from backend.app.planner import Planner, provider_request
from backend.app.planning import PlanningRequest

request = PlanningRequest(
    schema_version="1.0", contract_type="PlanningRequest",
    objective=dict(text="Check sales quality", disposition="resolved",
                   intent="descriptive", requested_outcomes=["quality"]),
    profile=dict(profile_id="synthetic", row_count=100, has_numeric_columns=True),
    constraints=dict(max_tasks=2, allowed_agents=["data_engineer", "quality_auditor"]),
)
proposal = dict(kind="plan_proposal", requested_coverage=["quality"], tasks=[
    dict(label="check", agent_name="data_engineer", capability_ref="quality",
         predecessor_labels=[], requiredness="required"),
    dict(label="review", agent_name="quality_auditor", capability_ref="audit",
         predecessor_labels=["check"], requiredness="required"),
])
mock = MockLLMProvider({provider_request(request): json.dumps(proposal)})
print(Planner(mock).plan(request).model_dump_json(indent=2))
```

## Simulated routing and scheduling

Run `.venv\Scripts\python.exe demo_dispatch.py` from the repository root. The demo
uses synthetic profiles, registrations and completion states. It prints dispatch
selections for sales and quality plans, plus blocking reasons.

The Router chooses the lowest eligible specialist ID in lexical order. Pass current
trusted routes to each `Scheduler.select` call. One scheduler instance owns one plan.
Selection reserves slots in DAG order under a local lock (default capacity one).
Use `update` to record running or terminal observations and supply accepted output
names and levels separately from completion. Reservations last in memory only.

## Supervisor simulation

Run `.venv\Scripts\python.exe demo_supervisor.py` for seven synthetic scenarios.
Use one serialized caller per in-memory job. Supply current Router decisions and a
trusted verifier for completion identity, evidence and safe retry clearance. The demo
uses a synthetic receipt store. Changed outputs require explicit invalidation.
Provisional limits allow one retry per capability, two retries per job, one revised
proposal and one correction. Rejected proposals consume the revision budget.
Analytical acceptance still requires a separate report audit and publication authorization
before any report can be released.

## LangGraph Manager and specialist integration

Run `.venv\Scripts\python.exe demo_manager.py` for local node traces and simulated outcomes.
`Manager.invoke(Run(...))` creates per-run services and a Supervisor. The provisional limit
is 64 work nodes plus finalization. The recursion guard allows four extra steps.
Batches execute sequentially. Internal graph state references live Python services and
the Supervisor, so runs are synchronous and in memory with no checkpoint resume or
runtime deadline. Tracing is disabled during invocation.

Developer 2 and 3 adapters use the internal contracts in `backend/app/manager.py` and
`workflow.py`. Register a distinct specialist ID, role, capability, catalog version,
supported input slots, availability and execution eligibility with the Router.
Supply authorization from trusted application policy. Implement
`execute(dispatch, inputs, unresolved)` for authorized dispatches only. Inputs are
accepted predecessor outputs. Dataset access must be supplied separately by the
trusted execution layer. Unresolved IDs identify prior audit rejections.

Return a `Completion` echoing the dispatch (job, revision, attempt, reservation, task
and specialist), with a matching `AgentResult`. Success needs a fresh output reference,
catalog output name and matching evidence references. Use registered artifact references
for files. The independent auditor binds decisions to the exact revision and output scope.
Failures carry structured errors and recovery classes. A separate trusted verifier
must validate identity, reference availability, evidence and safe retry clearance.
The demo receipt store simulates this boundary. Report publication stays disabled.
