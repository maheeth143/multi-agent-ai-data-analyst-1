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

Run `.venv\Scripts\python.exe -m demo.demo_dispatch` from the repository root. The demo
uses synthetic profiles, registrations and completion states. It prints dispatch
selections for sales and quality plans, plus blocking reasons.

The Router chooses the lowest eligible specialist ID in lexical order. Pass current
trusted routes to each `Scheduler.select` call. One scheduler instance owns one plan.
Selection reserves slots in DAG order under a local lock (default capacity one).
Use `update` to record running or terminal observations and supply accepted output
names and levels separately from completion. Reservations last in memory only.

## Supervisor simulation

Run `.venv\Scripts\python.exe -m demo.demo_supervisor` for seven synthetic scenarios.
Use one serialized caller per in-memory job. Supply current Router decisions and a
trusted verifier for completion identity, evidence and safe retry clearance. The demo
uses a synthetic receipt store. Changed outputs require explicit invalidation.
Provisional limits allow one retry per capability, two retries per job, one revised
proposal and one correction. Rejected proposals consume the revision budget.
Analytical acceptance still requires a separate report audit and publication authorization
before any report can be released.

## LangGraph Manager and specialist integration

Run `.venv\Scripts\python.exe -m demo.demo_manager` for local node traces and simulated outcomes.
`Manager.invoke(Run(...))` creates per-run services and a Supervisor. The provisional limit
is 64 work nodes plus finalization. The recursion guard allows four extra steps.
Batches execute sequentially. Internal graph state references live Python services and
the Supervisor, so runs are synchronous and in memory with no checkpoint resume or
runtime deadline. Tracing is disabled during invocation.

### Milestone 6B local CSV quality integration

Run `.venv\Scripts\python.exe -m demo.demo_csv_quality` from the repository root.
The mock Planner proposes quality and audit. The Manager dispatches Developer 2's
`profile_csv` through [CSVQualityAdapter](backend/app/csv_quality.py). The synthetic
fixture has three rows, two columns, one duplicate row and one missing units value.
The expected execution decision is `ACCEPTED`. No independent auditor is registered,
so the job stops with `SPECIALIST_UNAVAILABLE` and publication stays blocked.

Use a fresh adapter per invocation with a trusted job ID and local fixture path.
Register `CSV_QUALITY` and pass the adapter and its `verify` method to `Services`.
The adapter retains immutable profiles in memory. The output, metrics, findings
when present, and evidence refer to the same profile. Use `resolve(job_id, output)`
with the exact output supplied by the Supervisor. Historical receipts do not grant
approval. CSV validation failures use the existing bounded invalid-input policy.

Run `.venv\Scripts\python.exe -m pytest tests/test_csv_quality.py` for integration
checks including simulated audit rejection. This in-process demo uses trusted
fixtures only. Isolated upload execution, preparation and EDA remain pending.

### Milestone 6C local independent CSV audit

Run from the repository root in the existing environment.

```powershell
.venv\Scripts\python.exe -m demo.demo_csv_auditor
.venv\Scripts\python.exe -m pytest tests/test_csv_auditor.py
```

Scenario A verifies three rows, two columns, one duplicate and one missing units
value (33.33%). Scenario B changes the first reported row count to four. The
Supervisor requests a fresh profile and a second audit. Both scenarios leave
report publication disabled. The 6B demo still exercises the missing-auditor path.

For a quality-only plan, follow [the demo factory](demo/demo_csv_auditor.py).
Supply the producer and [CSVQualityAuditor](backend/app/csv_auditor.py) with the
same trusted job ID, original path and immutable `DatasetVersion` (dataset ID,
version and expected SHA-256 of the original bytes). Obtain these from trusted
registration metadata before execution. The fixture uses a known literal.
Use fresh instances per run and pass the auditor's router, executor and verifier
to Manager services. The execution boundary delegates quality to D2. The separate
`csv-quality-auditor` registration accepts only one current `quality_findings` output.
Profile references bind the dispatch, dataset and full profile. Audit receipts
in `auditor.audits` bind independent measurements and findings to that exact output.

The local verifier reads UTF-8 with optional BOM, uses the same bounded comma or
semicolon detection policy and strict CSV parsing, and skips physical blank lines.
It checks ordered headers by position (including repeated or blank names), dimensions,
and duplicate count as total rows minus distinct untrimmed field tuples. Missing
counts equal rows minus nonblank cells after stripping whitespace. Percentages
must equal Python `round(missing * 100 / rows, 2)` exactly (binary float, ties
to even), or `0.0` for no rows. Counts must be exact integers. Ambiguous single-column
samples containing tabs or pipes fail closed. Measurement mismatches allow bounded
correction. Missing or stale evidence and source integrity failures block approval.

This scope excludes inferred types, issue prose, preparation, EDA and report claims.
The profiler and verifier share Python's CSV parser and dialect heuristics. The
verifier keeps distinct rows in memory during the check. File checks are point-in-time
and require a stable local fixture. D2 integration still needs a trusted immutable
version resolver and isolated execution. Durable audit storage and report approval
remain pending.

### Milestone 6D local dataset registry

Use [DatasetRegistry](backend/app/dataset_registry.py) from trusted application
code with an already admitted CSV and an independently supplied DatasetVersion.
Each registry permits one registration per (dataset ID, version) and one binding
per job. Only registration takes a filesystem path. Never derive it from task
data, filenames in a proposal, or evidence references.

Use this example with synthetic fixtures and a mock provider only. The Manager
can still send a mismatched planning profile to the provider (B-03). Registry
checks during execution do not verify the profile before planning.

The Manager checks authorization and dataset readiness before calling its
services factory. A trusted factory can raise `PlanningStopped` with a safe
planning failure if registration checks fail. See
[`test_factory_rejects_changed_source_before_planning`](tests/test_dataset_registry.py)
for a digest check at binding time. The example below binds in advance and
assumes the fixture stays unchanged until planning.

```python
registry = DatasetRegistry()
registry.register(dataset, trusted_path)
job = registry.bind(run.job_id, dataset, config)
services = Services(provider, job.router, job, job.verify)
outcome = Manager(lambda _: services).invoke(run)
```

Omit config for D2's default preparation. Keep job.source as the immutable,
path-free job and dataset reference. Use job.resolve(job.source, revision_id,
output) with the exact Supervisor-selected Output. It checks the latest attempt
per specialist in the current execution revision and rechecks the original
SHA-256. The job.completions history records execution only. Supervisor and
audit decisions still govern use of results.

The synchronous registry uses temporary verified copies for D2's path-based
readers. It assumes trusted local directories and adds file I/O. It provides
no durable storage, isolation or upload admission. Prepared evidence binds
the original version, dispatch, configuration and prepared result in memory.
Persisting transformed versions, EDA and auditing preparation remain pending.
The independent auditor still supports only the quality-only plan.

Run `.venv\Scripts\python.exe -m pytest tests/test_dataset_registry.py` locally.

### Specialist integration for D2 and D3

These are internal Python contracts. The controlled catalog in
`backend.app.planner` uses version `1.0`. Each entry needs a registered implementation.

| Capability | Role | Required input slots | Output name |
| --- | --- | --- | --- |
| quality | data_engineer | dataset | quality_findings |
| prepare | data_engineer | dataset | prepared_data |
| summary | eda | prepared_data | statistics |
| chart | visualization | statistics | chart_artifact |
| interpretation | business_analyst | statistics | claims |
| audit | quality_auditor | every selected analytical output | audit_decision |

ML requests currently return `ML_DEFERRED`. To register a specialist, supply one
`Registration` per capability to the job's Router. Use distinct producer and auditor
identities. This synthetic fragment illustrates a single summary binding:

```python
from backend.app.agent_contracts import AgentResult, ErrorIssue
from backend.app.manager import ExecutionAdapter, Manager, Services
from backend.app.planner import CATALOG_VERSION
from backend.app.router import Registration, Router
from backend.app.workflow import Completion, Dispatch, Output
from demo.demo_supervisor import synthetic_result

summary = Registration(
    specialist_id="mock-eda", agent_name="eda", capability_ref="summary",
    version=CATALOG_VERSION, supported_inputs=["prepared_data"],
    available=True, execution_eligible=True,
)
router = Router([summary])

class SyntheticSummary:
    def execute(self, dispatch: Dispatch, inputs: tuple[Output, ...],
                unresolved: tuple[str, ...]) -> Completion:
        if dispatch.route.specialist_id != summary.specialist_id or dispatch.route.task.capability_ref != "summary":
            raise ValueError("Unexpected dispatch")
        return synthetic_result(dispatch, inputs, unresolved)
```

For a full run, see [demo/demo_manager.py](demo/demo_manager.py). Pass a per-run factory to
`Manager` returning `Services(provider, router, executor, verify)`. Include every
required registration. Replace the fixture with an executor that maps the authorized
specialist ID, capability and version to a controlled worker operation. Derive
availability, execution eligibility and run authorization from trusted application state.

- Echo the exact `Dispatch` in `Completion`. It carries job_id, revision_id, attempt_id,
  reservation_id and route. Read task_id and agent_name from `dispatch.route.task`.
- Resolve immutable predecessor `Output` references by task ID and output name.
  Root tasks receive an empty tuple. Bind the job to a scoped dataset reference
  separately in the factory. The profile is a summary. Keep raw rows inside the worker.
- Return an `AgentResult` with schema_version `1.0`, contract_type `AgentResult`,
  matching task and role, status, finding_refs, metric_refs, evidence_refs, artifact_refs,
  warnings and errors. Supply empty collections where applicable. Success requires a
  fresh versioned output_ref, expected output_name, matching task and attempt IDs,
  and identical nonempty evidence_refs on the result and output. Register artifacts
  before referencing them. Warnings currently block successful acceptance.
- For failed execution omit output and audit. Include an `ErrorIssue` with kind
  `error`, code, category, scope_refs, safe_message, origin, evidence_refs and
  recovery_class. Only verified transient failures or timeouts qualify for retry.
  Invalid input may trigger replanning. Policy and security errors stop the job.
- The trusted verifier must independently check identity, evidence, artifact integrity
  and safe retry clearance. Only the Supervisor promotes results. The independent
  auditor returns `backend.app.workflow.AuditDecision` for the current revision and
  exact input scope, using the output reference as audit_id. Acceptance must resolve
  outstanding rejection IDs from `unresolved`.

The demo simulates verification and execution. Real worker isolation, reference
resolution and report-specific audit are pending. Publication stays disabled.
