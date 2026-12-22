# Autonomous Multi-Agent Data Analytics System — Approved Architecture Baseline

*APPROVED — TEAM REVIEW COMPLETE; ADRs FINALIZED (2026-12-22)*

This document records the team-approved architecture baseline and finalized ADR set for the Autonomous Multi-Agent AI Data Analyst. It preserves implementation guidance, decision rationale, integration boundaries, and technical details that still require implementation-level validation. Approval of this document does not by itself claim that application code, runtime tests, or deployment validation have been completed.

## 1. Document status and authority

### 1.1 Sources and interpretation

- [PROJECT_SPEC.md](PROJECT_SPEC.md) is the primary specification, subject to subsequent explicit user constraints.
- [REQUIREMENTS.md](REQUIREMENTS.md) supplies FR-001–035, NFR-001–014, and DEC-001–026 traceability. Its recorded detailed approval state remains draft.
- [AGENTS.md](AGENTS.md) governs repository constraints, architecture approval, safe execution, evidence, and collaboration.
- [CONTRIBUTING.md](CONTRIBUTING.md) governs collaboration, with known stale two-developer wording; [README.md](README.md) supplies orientation.
- The reviewed ten-section architecture analysis is the design foundation. The project owner's subsequent document-creation instruction supplies the refinements recorded here.

The project owner authorized creation of this draft and subsequent corrections V-01–V-06 to ARCHITECTURE.md only. Inclusion of the proposed resolutions is authorized; note that the team has approved the architecture baseline for implementation, and record the approvers (D1 / maheeth143, D2 / prasadvanka69, D3 / swathi0829) and 22/12/2026. No application code, directories, Pydantic classes, dependencies, commits, pushes, or merges are authorized by this document. Application/test tooling is not implemented; no runtime measurements, application test passes, or analytical results are claimed.

| Label | Meaning |
|---|---|
| Established requirement | Explicit master-specification or repository obligation; detailed acceptance policy may still require approval |
| Binding user constraint | Subsequent explicit instruction, including ₹0 expenditure and no confidential external transmission |
| Proposed architecture | Recommended design awaiting team review, including the preserved architecture baseline |
| Assumption | Condition requiring confirmation; not an established requirement |
| Unresolved decision | Selection, operational value, contract detail, or authority not established by recorded evidence |
| Proposed deferral | Suggested sequencing or exclusion requiring approval; not removal of a specification obligation |

D1's AI and Agent Orchestration responsibility is established by the project owner. The team has confirmed the three-developer project baseline, with D2 and D3 responsibilities to be implemented through the agreed handoffs. All 26 ADRs in Section 24 are **APPROVED — TEAM DECISIONS FINALIZED (2026-12-22)**, based on the project owner's explicit confirmation.

### 1.2 Requirements approval governance issue — GOV-001

The project owner reports that team requirements approval has occurred. The evidence retrieved during the preceding architecture analysis does not establish approval of individual DEC selections:

- Requirements [PR #5](https://github.com/maheeth143/multi-agent-ai-data-analyst-1/pull/5) was merged. Its description retained draft status, required team review, and explicitly did not finalize architectural decisions.
- The retrieved PR comments and submitted-review records were empty; the issue search returned no associated decision records.
- REQUIREMENTS.md still records D1, D2, and D3 review as pending and DEC options as provisional.

These are observations of previously retrieved records, not proof that approval outside those records did not occur. The owner's report and repository approval record are not reconciled. Requirements approval is therefore **reported by the owner; supporting scope/evidence requires confirmation**. No approvers, approval dates, accepted DEC options, or team consent are inferred.

Resolution: keep requirements-governance evidence separate from the approved architecture baseline and finalized ADR set. The requirements document's own approval state and any requirements-level acceptance conditions must be reconciled in REQUIREMENTS.md through a separately reviewed change; this architecture correction does not retroactively change that file or infer additional requirements approvals. GOV-001 is therefore a requirements-documentation follow-up, not evidence that the architecture baseline or ADRs remain unapproved.

### 1.3 Binding constraints and unresolved assumptions

Preserve Python/FastAPI/Pydantic, LangGraph, React/Vite/JavaScript, SQLite/SQLAlchemy, local files, Docker, and the specified analytics/visualization libraries. LLMs plan and interpret; Python calculates. Six specialist responsibilities remain distinct. Audits precede final reporting.

The system must require **₹0 additional monetary expenditure**: no paid billing, APIs, cloud services, subscriptions, or automatic paid fallback. Routine development and automated testing use mock LLM providers. Planned live checks require verified eligible free-tier access. Confidential datasets must not be transmitted to external providers, including through revealing samples, summaries, logs, or prompts. See Sections 16–17.

Assumptions requiring confirmation: existing hardware and storage can support the approved workload; an eligible no-charge Docker environment is available; initial access can be limited to a trusted local user. No provider quota, hardware capacity, operational numerical limit, or dependency version is invented here.

## 2. System context and boundaries

The user uploads CSV/Excel data and provides an analytical objective. The local platform validates and profiles data, generates relevant tasks, selects specialists, executes approved operations, audits evidence, and publishes an approved report.

Inside the boundary: dataset/job services, Manager, specialist adapters, operation catalog, local workers, evidence/audit/report services, REST/SSE, metadata and artifact storage. Outside: untrusted user inputs, host/runtime, and a deliberately enabled eligible free-tier LLM API. The external LLM is not a storage service or execution worker.

The initial access proposal is trusted local single-user use. Simultaneous jobs and their capacity limits remain unresolved. Public deployment, multi-tenancy, enterprise identity, streaming/external connectors, unrestricted AutoML, and cross-job conversational memory are not established initial scope. These are proposed exclusions, not silently approved changes.

Full-project capabilities remain traceable. Classification and regression are proposed initial ML priorities; clustering remains specification-required and requires an explicit delivery/deferral decision. Downloadable reporting remains required; no particular PDF/DOCX requirement was found in the original specification (Section 18).

## 3. High-level architecture

Recommend a modular backend with a separate local runner rather than six agent microservices. Components share versioned contracts and are composed through explicit ports.

```mermaid
flowchart LR
    U[Local user] --> UI[React / Vite frontend]
    UI -->|REST commands and queries| API[FastAPI transport]
    API --> APP[Application services]
    API -->|SSE progress| UI
    APP --> DB[(SQLite / SQLAlchemy)]
    API -->|Incremental transition polling| DB
    APP --> FILES[Local immutable datasets and artifacts]
    RUN[Local orchestration runner] --> APP
    RUN -->|Claim profiling and analysis work| DB
    RUN --> M[AI Manager / LangGraph]
    M --> AG[Six specialist adapters]
    M --> P[Provider and quota boundary]
    AG --> P
    P --> MOCK[Default mock provider]
    P -. planned eligible live checks .-> FREE[Free-tier LLM API]
    AG --> EX[Controlled execution adapter]
    EX --> W[Docker analytical operations]
    W -->|Scoped files| FILES
    EX --> APP
    APP --> REP[Report assembly and publication]
```

Arrows represent interactions, not unrestricted resource permissions. API polling and runner claim arrows reach SQLite through application/repository ports, not direct ORM access in transport/orchestration logic. Workers do not receive database credentials, provider secrets, Docker control, or arbitrary host paths. Logical specialist separation does not require separate servers.

## 4. Logical component responsibilities and dependency direction

| Component/layer | Responsibility | Boundary |
|---|---|---|
| React presentation | Upload, objective, progress, limitations, results and report retrieval | REST/SSE only; no direct agent/provider invocation |
| FastAPI transport | Validate requests; map responses/errors; stream progress; serve registered files | No planning or analytical calculations |
| Application services | Dataset/job use cases, persisted profiling requests, transactional transitions/claims, artifact registration, publication | Coordinate domain rules through declared ports |
| Domain and contracts | Identity, lifecycle, dependencies, policies, evidence, budgets | Independent of transport, ORM, provider SDKs |
| AI Manager | Planner, Router, Scheduler, Supervisor and graph integration; consume completed dataset profiles | Cannot bypass policies, quotas, or audit gates; does not own initial upload profiling |
| Specialist adapters | Fulfil one distinct analytical responsibility | Use operation/provider ports and validated envelopes |
| Execution infrastructure | Launch, monitor, stop and clean Docker attempts | Approved operations only |
| Provider infrastructure | Mock/live adapters, payload policy, quota and usage | Sole route to external LLM calls |
| Persistence/storage | Linked metadata, history, safe file resolution and integrity | No direct worker writes to SQLite |
| Reporting | Assemble approved material, verify final content, render and publish | Cannot independently approve analytical claims |

Dependency direction:

```text
Transport -> Application -> Domain/contracts
Orchestration -> Domain/contracts + declared ports
Specialists -> Domain/contracts + operation/provider ports
Infrastructure -> implementations of declared ports
Composition entry points -> concrete wiring
```

Orchestration does not query ORM models directly. Specialists do not construct host paths or shell commands. Workers do not import LangGraph. The frontend consumes public projections rather than internal graph state. Reports refer to approved immutable versions rather than a mutable latest-output path.

Preserved technologies: Pandas/NumPy/SciPy/Statsmodels for selected calculations; Scikit-learn for controlled ML; Plotly/Matplotlib/Seaborn for approved charts. LangChain Core is conditional where useful. Standard-library logging is sufficient initially. Proposed pytest and frontend testing tools, Excel engines, provider SDKs, transport clients, and rendering additions require purpose/alternative/license/cost review before installation. No versions or additional dependencies are approved here.

## 5. Deployment architecture

Proposed local processes:

1. React/Vite development frontend, with later local build-serving arrangement to be agreed.
2. FastAPI process for commands, snapshots, SSE, uploads, and retrieval.
3. Separate orchestration runner entry point in the same Python codebase.
4. Docker containers executing controlled analytical attempts.
5. SQLite and local file directories; no paid cloud infrastructure.

The application persists accepted analysis jobs and, provisionally, separate dataset-profiling work items (Section 7.1). The local runner claims both through repository/application ports using transactional ownership. FastAPI never launches profiling directly. The Manager starts analytical planning only after the referenced profile is completed, execution-valid and current for the selected dataset version.

Runner-to-FastAPI progress uses SQLite-backed persisted transition history with incremental polling, followed by SSE to React (Section 15). This is a proposed MVP selection, not final team approval. No Redis, Celery, broker, or new messaging service is mandatory. Claim/event polling cadence, bounded batches, ownership expiry, shutdown behavior, and active work limits remain unresolved numerical/contract decisions.

Persist work ownership as runner identity, ownership epoch/fencing token and liveness/lease information. Claims and attempt admission are transactional and require valid current ownership. Heartbeats/renewals update persisted liveness; expiry, clock assumptions and detection thresholds need approval. A stale runner must stop dispatch and its token must fail later state/result/publication commits, even if a worker eventually returns. Fencing alone cannot stop an old container: identify and stop/reconcile old attempts before allowing a new run to overlap the same work. Multiple runners are not implicitly supported.

An API-only restart reopens snapshots and polling without interrupting work owned by a healthy runner. Frontend reconnection only reconciles display state. Runner loss or complete application interruption triggers ownership-based reconciliation and explicit interruption, not automatic execution resumption (Section 19).

Separation avoids tying a job to an HTTP request or browser connection. It adds local process supervision and interruption reconciliation. Provider access stays in the trusted backend/runner; network-disabled analytical workers cannot call the LLM.

Per-attempt containers remain provisional under ADR-007. Validate host compatibility, startup overhead, isolation enforcement, and cleanup on actual existing hardware before selecting that lifecycle. Do not assume Docker Desktop license eligibility or introduce a paid runtime; approve a compatible no-charge Docker environment.

## 6. Proposed repository structure

This is a future layout, not a statement that these directories exist or authorization to create them.

```text
backend/
  app/
    main.py                    # FastAPI composition entry point
    runner.py                  # Local runner composition entry point
    api/
      routes/
      sse/
    contracts/
    domain/
      lifecycle/
      policies/
    application/
      services/
      ports/
    orchestration/
      manager/
      planner/
      router/
      scheduler/
      supervisor/
      graph/
    agents/
      data_engineer/
      eda/
      visualization/
      ml/
      business_analyst/
      quality_auditor/
    providers/
      mock/
      live/
      quota/
    infrastructure/
      persistence/
      storage/
      execution/
      events/
      configuration/
    reporting/
  tests/
    contracts/
    orchestration/
    integration/
workers/
  operations/
    profiling/
    preprocessing/
    eda/
    visualization/             # Proposed D3 chart implementation ownership
    ml/
    verification/
  runtime/
  tests/
frontend/
  src/
    api/
    features/
      datasets/
      jobs/
      results/
      reports/
    components/
  tests/
evaluation/
  fixtures/
  baselines/
  protocols/
docs/
  decisions/
  contracts/
  diagrams/
  handoffs/
local-data/                    # Runtime files; must be excluded from Git
```

## 7. Complete upload-to-report data flow

1. User uploads a file through React. FastAPI bounds the stream, validates metadata, and generates internal storage identity.
2. FastAPI/application services register the immutable original dataset after safe staging, then create a persisted profiling request. Return dataset identity and pending profiling status without waiting for parsing. Reconcile file/registration failures under Section 14; unregistered originals are not claimable.
3. The local runner claims the profiling work item, reserves capacity and dispatches a controlled deterministic Docker parse/profile operation under an approved profiling policy. Invalid parsing produces an explicit rejected/unusable state; FastAPI does not parse or launch containers.
4. The runner validates/registers the profile, quality information and evidence, then transactionally records completed profiling status and result references in SQLite. React obtains status through the dataset API and reconciled progress. Upload acceptance alone is not analytical readiness.
5. User submits an objective referencing an available original version with completed, execution-valid profiling. Proposed MVP behavior rejects premature analysis submission with actionable profiling status rather than creating a hidden waiting analysis job. The application creates an analysis job with a policy/budget snapshot and duplicate-request semantics.
6. Runner claims the job. Manager obtains permitted profile information and interprets intent through the default mock or deliberately enabled live provider.
7. Planner proposes tasks and explicit prerequisites. Deterministic validation rejects unsupported operations, invalid bindings, cycles, missing safety/audit prerequisites, and inadmissible work.
8. Router chooses eligible capabilities and records reasons, including justified ML omission.
9. Scheduler admits ready attempts within job, task, worker, and provider limits.
10. Specialists select approved operations; workers calculate and render; the execution adapter validates completion and artifact manifests.
11. Coordinator records results, evidence, artifacts, warnings/errors, timing and usage. Persist each observable state transition and its event identifier transactionally; FastAPI incrementally polls committed history before delivering SSE.
12. Supervisor continues, retries, revises, or stops. Changed preparation invalidates affected downstream results.
13. Quality Auditor checks analytical evidence, methods, chart values and interpretation; rejected material receives bounded correction and re-audit.
14. Supervisor verifies objective coverage, current audit coverage, evidence availability, and policies, then authorizes report assembly.
15. Report service assembles approved content; report claims/presentation are checked; any changed claim requires appropriate re-audit.
16. Final publication gate binds approval to the exact report/content manifest. Register and expose the approved report; mark the job successful only after successful publication.

Failed or interrupted jobs retain diagnostics under retention policy; diagnostics are not an approved partial analytical report.

```mermaid
sequenceDiagram
    actor User
    participant UI as React
    participant API as FastAPI / services
    participant DB as Metadata and files
    participant R as Runner / Manager
    participant W as Docker operations
    participant A as Quality Auditor
    participant P as Report service
    User->>UI: Upload dataset
    UI->>API: POST dataset
    API->>DB: Register original and persisted profiling request
    API-->>UI: Dataset identity and pending profile status
    R->>DB: Claim profiling with current ownership
    R->>W: Bounded deterministic parse/profile
    W-->>R: Profile and evidence
    R->>DB: Commit completed profile and transition
    API->>DB: Poll committed dataset transitions
    API-->>UI: Completed profiling status
    UI->>API: Submit objective and dataset reference
    API->>DB: Persist accepted job
    API-->>UI: Job reference
    R->>DB: Claim job and read references
    R->>R: Interpret, plan, validate and route
    R->>W: Dispatch ready approved operations
    W-->>R: Results and artifact manifests
    R->>DB: Commit attempts, evidence, state and transition
    API->>DB: Incremental transition retrieval
    API-->>UI: SSE notifications / refreshed snapshots
    R->>A: Audit current results and claims
    A-->>R: Version-bound decision
    R->>P: Authorize eligible report assembly
    P-->>A: Assembled report claims for checks
    A-->>R: Report check outcome
    R->>P: Authorize publication if gates pass
    P->>DB: Register published report
    UI->>API: Retrieve approved report
```

The sequence shows a successful path; rejection loops and interruptions are described in Sections 19–20. Dataset services own upload registration and request creation, the runner owns profiling dispatch/completion, and the Manager consumes completed profiles. All real profiling calculations use the common controlled execution boundary.

### 7.1 Asynchronous profiling lifecycle — proposed resolution V-04

Compare two pending options:

- **Separate persisted profiling work item (recommended):** dataset-scoped identity/lifecycle, available before an objective exists, and no misleading analytical report/audit phases. Trade-off: define a small additional lifecycle and shared work-claim adapter.
- **Shared analysis-job lifecycle with a profiling job kind:** reuses job admission/history, but requires type-specific phases and can confuse profiling completion with analysis/report success. It still must not invoke the Manager or require an objective for initial profiling.

The shared profiling-workflow approach is covered by the finalized ADR decisions. Its concrete database schema and implementation details remain subject to the approved contracts and technical validation; do not treat this paragraph as authorization to invent unapproved schema fields.

Candidate profiling lifecycle: pending -> claimed -> running -> completed, with running -> retry_wait -> pending only for classified recoverable errors, and explicit failed/rejected/interrupted outcomes. Exact enums require contract approval. Persist dataset/version, requested operation/policy, deadline, ownership token, attempt identities, errors, profile/evidence references and timing. Bind completion to the current original content identity and expected profiling request; reject duplicate or stale attempt promotion.

The runner schedules wake-ups and admits profiling alongside analytical work under global worker limits. Bound queue wait, attempts, runtime, resources and output using a profiling deadline/policy approved before dispatch; all numerical values remain open. Malformed/unsupported input is rejected without blind retry. Transient worker errors permit bounded retries; runner loss marks claimed/running profiling interrupted with no automatic resume. No objective, LLM call, formal report audit or report publication is needed for initial deterministic profiling.

API-only restart does not recreate requests or reset ownership/budgets. Idempotent upload/request admission returns the same registered request for a matching retry. Pending unclaimed work can be claimed normally if its deadline remains valid; interrupted claimed work requires a new explicitly requested run after reconciliation. Failed/interrupted/rejected profiling cannot make a dataset analysis-ready.

Data Engineer owns the profiling operation semantics shared by initial profiling and later analytical inspection. It references/reuses a compatible current profile; it does not automatically repeat upload profiling. Changed dataset versions or a justified new inspection require an explicit controlled request/task and new evidence.

## 8. AI Manager architecture

The Manager is an application coordinator, not an unrestricted prompt. Its distinct roles collaborate through validated state and policy ports.

| Role | Responsibilities | Enforced limits |
|---|---|---|
| Planner | Interpret objective into capability-level tasks, dependencies, inputs and completion criteria; propose revisions | Cannot create executable source, unsupported capabilities, or alter budgets |
| Router | Filter by capability, preconditions and policy; select specialist and record reason | Cannot force ML or bypass suitability; reassignment needs equivalent registered capability |
| Scheduler | Compute readiness and wait reasons, reserve resources, dispatch attempts, own bounded wake-up scheduling and monitor completion | Actual prerequisites, overall job deadline and separate worker/provider concurrency controls apply |
| Supervisor | Assess objective coverage/results and waiting/deadlock diagnoses; enforce recovery budgets and terminal outcomes; accept revisions; coordinate gates | Cannot override formal audit rejection, privacy policy or exhaustion |
| State coordinator | Validate/apply transitions, identify duplicates/late results, persist authoritative changes | Parallel specialists cannot mutate job state directly |
| Policy engine | Enforce approved capabilities, recovery, outbound-data, budgets and report rules | LLM suggestions never grant authority |

### 8.1 Capability registry and specialist interface

Each capability declares ID/version, specialist responsibility, task types, input/output contract versions, dataset preconditions, approved operations, evidence obligations, resource category, LLM requirement, and permitted outcomes. D2 supplies analytical capabilities; D3 supplies chart/report-related capabilities; D1 integrates the registry.

The Router filters eligibility before any ranking or bounded LLM assistance. Missing coverage produces an explicit unsupported outcome. Preliminary Manager screening identifies potential ML intent; the ML Specialist confirms suitability before training.

A specialist receives a request envelope with job/revision/task/attempt identity, objective, typed payload, dataset/predecessor references, policy and budget references, deadline, and correlation identity. It returns a validated result envelope. Provider and execution access are injected interfaces, not unrestricted authority.

### 8.2 Dynamic generation, supervision and bounded execution

Plans can omit, repeat, or reassign specialists when justified. Intermediate findings can trigger a new accepted revision; specialists cannot silently append work. The LLM proposes analytical work, while deterministic validators enforce capability, dependency, policy, evidence, and budget constraints.

A task is ready only if required predecessors meet its declared acceptance level (Section 11.3), input artifacts are available, the capability is eligible, and it is not superseded. Dispatch additionally requires resource/budget admission; a task unable to acquire temporary capacity is waiting, not running or permanently blocked. Independent tasks may overlap; dependent EDA/ML waits for preparation. Feature selection or suitability dependent on EDA prevents premature ML dispatch.

Absence of ready and running tasks does not establish deadlock. Classify ready, running, dependency-waiting, retry-backoff-waiting, temporary-resource-waiting and permanently blocked tasks separately. Dependency wait is valid only if a live predecessor/accepted bounded recovery can still produce the required current result. An irrecoverable failed/rejected predecessor, unsupported capability or unsatisfiable binding becomes permanently blocked unless an accepted revision repairs it.

Scheduler owns wake-up scheduling: predecessor completion/invalidation, resource release, bounded retry timer or bounded capacity recheck triggers reevaluation. Persist wait reason, relevant dependency/resource, next eligible wake-up where applicable and deadline; publish meaningful transitions rather than an event per idle poll. Use event/timer-driven waiting with bounded rechecks, not a busy loop. Wake no later than the overall job deadline, which continues to apply during queueing, backoff and resource waits. Temporary throttling is not permission to wait indefinitely for free quota to reset.

When nothing can run, first check scheduled wake-ups, live prerequisites, resource-release prospects and deadline. Report true no-progress/unsatisfiable dependencies to the Supervisor only when no permitted bounded path remains; the Supervisor chooses a budget-admissible revision or explicit terminal outcome. Every retry/revision consumes the same overall budget; no reset on replan. Neither waiting nor repeated readiness checks can extend the deadline or create unbounded retries.

## 9. LangGraph control workflow

LangGraph represents the reusable Manager control workflow. It does not encode one node per specialist in a mandatory all-agent chain. Its state contains references, control decisions and small scheduling projections.

```mermaid
flowchart TD
    S[Start: job and profile references] --> I[Interpret objective]
    I --> P[Planner proposes plan or revision]
    P --> V[Validate and route]
    V --> D[Schedule ready tasks]
    D --> C[Collect validated completions]
    C --> U[Supervisor evaluates]
    U -->|More ready work| D
    U -->|Bounded wait remains| H[Scheduler awaits timer or resource event]
    H -->|Wake and recheck deadline| D
    H -->|Deadline or unrecoverable wait| U
    U -->|Changed analytical work| P
    U -->|Review ready| A[Quality Auditor]
    A -->|Correction required| P
    A -->|Accepted evidence and claims| G[Supervisor assembly gate]
    G --> R[Assemble report]
    R --> Q[Validate report claims and presentation]
    Q -->|Correction required| P
    Q -->|Accepted| F[Final publication gate]
    F --> E[Publish and succeed]
    I -->|Essential ambiguity| X[Explicit unsuccessful outcome]
    V -->|Unrecoverable validation| X
    U -->|Unrecoverable or exhausted| X
    A -->|Unrecoverable or exhausted| X
    G -->|Missing coverage or integrity| X
    F -->|Publication integrity failure| X
```

Policy guards apply at every node, including report validation. Correctable gate failures can use bounded revision policy rather than immediately stop; exhaustion always terminates. Graph loops are control transitions; each accepted analytical task graph remains acyclic.

LangGraph state reducers must not become a second authoritative business store. A coordinator consumes immutable completion messages and applies state transitions through application ports. Graph-level implicit retries or provider SDK retries must not multiply the explicit Scheduler/provider retry budgets. Exact LangGraph API/version and completion-dispatch integration require contract tests after tooling approval.

Business persistence does not imply durable graph resume. Persisted wait metadata explains a wait but does not authorize resuming an interrupted job after runner loss. A graph checkpointer or additional cross-job store requires a separate approved persistence/recovery design; neither is silently adopted.

## 10. Dynamic analytical task DAG

The analytical DAG is job-specific plan data generated from objective, profile, capabilities and evidence. Its nodes are logical tasks; edges bind actual required inputs. LangGraph runs the control workflow that validates and schedules this data.

```mermaid
flowchart TD
    P[Prepare dataset version] --> E1[Summarize sales by region]
    P --> E2[Summarize sales by period]
    E1 --> V1[Render regional chart]
    E2 --> V2[Render trend chart]
    E1 --> B[Interpret objective-related findings]
    E2 --> B
    E1 --> A[Audit current evidence and claims]
    E2 --> A
    V1 --> A
    V2 --> A
    B --> A
```

This descriptive example contains no ML task. Ordinary edges permit execution-valid current outputs under their contracts; Business Analyst input does not require the downstream audit node to have completed. Formal audit reviews the resulting evidence and interpretations without adding an audit-to-producer cycle. Audit and reporting remain mandatory control gates even where selected audit tasks appear in the analytical plan. There must be one authoritative record of each audit decision, not competing graph/plan approvals.

Validate references, input/output compatibility, cycles, approved operations, preparation dependencies, suitability prerequisites, objective coverage, required audit scope, and budget admissibility before activating a plan.

An **attempt** repeats an unchanged task specification and semantic inputs. A **revision** changes tasks, bindings, method/configuration or assignment. Preserve parent revision, change reason, result reuse and downstream invalidation. Reuse requires matching inputs, operation/configuration versions and policy compatibility.

Pause affected dispatch while accepting a revision. Stop obsolete work when safe; otherwise retain its completion as superseded and exclude it from current results. Late messages cannot revive invalidated approvals. Required versus optional task failure semantics remain unresolved under ADR-021.

## 11. Shared state and conceptual contracts

These are conceptual specifications for future versioned Pydantic communication contracts. No classes or exact schemas are implemented.

| Concept | Proposed fields/meaning |
|---|---|
| Job state | ID, objective, dataset/profile references, lifecycle, active revision, policy snapshot, budgets, audit/report references, terminal reason |
| Task specification | ID, capability, instructions, input bindings, predecessors, required/optional designation, completion criteria |
| Task execution state | Readiness/wait classification, assignment, current attempt, timing, result reference, wait reason/next wake-up/deadline and permanent-block reason |
| Request envelope | Schema version; job/revision/task/attempt IDs; agent; typed payload; references; policies; deadline; correlation ID |
| Result envelope | Task ID, agent name, status, findings, metrics, evidence/artifact references, warnings and errors; attempt/revision/schema identity |
| Dataset reference | Dataset/version ID, profile, content identity, transformation lineage, integrity/availability metadata |
| Artifact reference | ID/type, producing attempt, inputs, integrity, availability; internal storage key is not a public absolute path |
| Evidence reference | Execution/result ID, operation/version/parameters, input identities, metric/table/row selector, environment reference |
| Warning | Code, category, severity, affected scope, explanation, evidence and required treatment |
| Error | Code/category, origin, affected scope, safe message, diagnostic reference, recovery classification |
| Audit decision | Exact reviewed result/claim/report versions, coverage/checks, outcome, findings, corrections, audit policy version |
| Execution budget | Configured limits, reservations, consumption, uncertain usage, admission capacity and exhaustion reason |
| Progress event | Type, identities, state version, sequence, timestamp, safe payload |
| Plan revision | Parent, reason, accepted DAG, changed/reused/invalidated tasks and outputs |
| Task attempt | Exact inputs/configuration, execution/provider calls, start/end, outcome, evidence/artifacts/errors |
| Work ownership | Work kind/ID, runner identity, current epoch/fencing token, persisted liveness/lease information, attempt admission and reconciliation outcome |
| Profiling work item | Dataset/version, operation/policy/deadline, candidate lifecycle, ownership/attempts, profile/evidence references; separate from analysis-job phases provisionally |
| Output acceptance | Execution validation, formal audit coverage/decision and currentness/invalidation tracked separately; dependent input threshold declared by contract |

Numerical claims bind to the evidence selector that supports them, not merely any execution ID. Empty findings are distinguishable from failed/missing results. Unsupported or unknown metrics are not represented as fabricated zero values.

### 11.1 Proposed job lifecycle

```mermaid
stateDiagram-v2
    [*] --> accepted
    accepted --> running: Runner claims job
    running --> replanning: Accepted change required
    running --> waiting: Bounded dependency, backoff or resource wait
    waiting --> running: Scheduler wake and readiness check
    waiting --> replanning: Supervisor accepts correction
    replanning --> running: Valid revision
    running --> auditing: Required work ready
    auditing --> replanning: Rejected material
    auditing --> assembling_report: Analytical approval and coverage
    assembling_report --> validating_report
    validating_report --> replanning: Claim correction
    validating_report --> succeeded: Publication gate and storage succeed
    accepted --> unsuccessful
    running --> unsuccessful
    waiting --> unsuccessful: Deadline, exhaustion or owner loss
    replanning --> unsuccessful
    auditing --> unsuccessful
    assembling_report --> unsuccessful
    validating_report --> unsuccessful
    succeeded --> [*]
    unsuccessful --> [*]
```

`unsuccessful` is a diagram grouping, not a finalized API status. `waiting` is a proposed aggregate stage when no analysis task is running but bounded work remains; individual task wait reasons stay distinct. Candidate explicit outcomes are failed, quota_exhausted, budget_exhausted, interrupted and needs_input. Exact enum names versus reason codes require ADR-008 approval. Every nonterminal stage can terminate; no final report is implied by retained diagnostics. This is the analysis-job lifecycle; the separate proposed profiling lifecycle is in Section 7.1. API restart/frontend reconnection do not transition a healthy runner-owned job to interrupted.

### 11.2 Task lifecycle and concurrent updates

Proposed task execution transitions: pending/dependency_wait -> ready -> running -> succeeded; running -> retry_wait -> ready only after its bounded timer and revalidation; ready -> resource_wait -> ready when capacity changes; running -> failed otherwise. Permanently blocked, skipped and superseded require explicit reasons. Waiting for a live prerequisite differs from permanent blocking. No wait can extend the job deadline. Exact statuses and the distinction between persisted status versus reason fields remain provisional under ADR-008. Audit validity is separate from execution success: a successfully executed result can later be rejected or invalidated.

Manager coordinator owns transitions; Scheduler owns readiness/admission; Supervisor owns accepted revision and eligibility decisions; quota manager owns reservations; Auditor owns audit decisions; application/storage services own durable publication. UI is a projection only.

Parallel specialists return immutable completion messages. Apply short version-checked transactions, deduplicate by attempt identity, and reject stale ownership tokens, revisions and input bindings. Do not share ORM sessions across concurrent work. Persist result registration and the corresponding authoritative state transition/history atomically before downstream readiness or SSE delivery. Worker/provider capacity reservations are independent and must be released or conservatively reconciled on failure.

Persist accepted plans, attempts, results, audits, policy/budget snapshots, usage, history and report metadata. Keep scheduling projections and live handles in memory. Keep large datasets/tables/models/charts/reports in local files. State authority and exact transaction boundaries require approval.

### 11.3 Execution validation versus formal audit — proposed resolution V-05

Track acceptance as separate dimensions rather than a single success flag:

| Conceptual level | Meaning and permitted use |
|---|---|
| Produced/unvalidated | Returned output exists but envelope, operation, lineage and integrity checks have not passed; no dependent use |
| Execution-valid | Envelope/parameters, approved execution completion, exact input lineage, artifact availability/integrity and required deterministic checks pass; ordinary dependent analysis may consume it if its contract permits |
| Formally audit-accepted | Quality Auditor has accepted the exact result/claim version for the required checks/coverage; necessary for report eligibility, not inferred from execution validity |
| Rejected or invalidated | Formal rejection or changed/missing/corrupt upstream evidence makes output ineligible for further dependent use and reporting; prior approvals cannot restore it implicitly |

Execution-valid means valid execution evidence, not proof that every method or business claim is correct. Each dependency contract declares its required level; ordinary EDA, charts, ML and Business Analyst interpretation can use current execution-valid results without waiting for the final audit of their own downstream claims. Intermediate verified findings mean this execution-validation threshold unless a contract explicitly requires formal acceptance. If a particular task requires earlier formal audit, create an acyclic audit prerequisite over already-produced inputs; never make that prerequisite depend on the consuming task's future output.

Auditor tasks can inspect execution-valid evidence and issue independent decisions. Analytical results, chart content and interpretations must receive required formal acceptance before the Supervisor authorizes report assembly (Gate A); the assembled report then requires final claim/presentation checks and publication approval (Gate B). No weakening of the earlier analytical gate is proposed.

Formal rejection or input invalidation stops affected dispatch, invalidates the downstream result/claim lineage and associated audit, assembly and publication authorizations, and supersedes affected in-flight work. Corrected outputs receive new immutable identities and appropriate re-audit. If an already-published manifest is discovered invalid, mark it invalidated and stop presenting it as currently approved; preserve historical decisions under retention policy. Supervisor cannot override formal Auditor rejection or promote execution-valid output to audit-accepted.

## 12. Specialist responsibilities and interfaces

| Specialist | Inputs and responsibility | Outputs and dependencies | Reasoning versus execution |
|---|---|---|---|
| Data Engineer | Dataset/profile, quality and objective constraints; select approved cleaning/preparation | Quality findings, transformation manifest, prepared version, unresolved issues; dependent analyses wait for required preparation | LLM selects/explains within policy; Python parses/profiles/transforms |
| EDA Specialist | Prepared inputs and relevant objective; choose summaries, distributions, relationships and outliers | Evidence-backed metrics/tables/findings; required input versions must exist | LLM proposes/interprets methods; Python calculates all values |
| Visualization Specialist | Relevant data/results, objective and chart catalog | Chart specification/artifact, plotted-value references, explanation; depends on actual plotted inputs | LLM selects encoding/explanation; Python aggregates/renders under controlled operations |
| ML Specialist | Objective/target, profile, prepared inputs and evaluation policy | Suitability decision, pipeline/split/features, model comparisons, metrics/artifacts and limitations | LLM reasons about suitability/methods; Python fits/evaluates |
| Business Analyst | Current execution-valid findings permitted by input contracts, objective, context and limitations; any explicitly required earlier audit must be acyclic | Evidence-linked implications/recommendations for subsequent formal audit, with uncertainty and assumptions | LLM interprets; any new numerical calculation returns to Python |
| Quality Auditor | Immutable results, chart/model evidence, interpretations and report manifest | Independent version-bound accept/reject decision, coverage and correction requests | Python verifies calculations/integrity; LLM assists claim/method reasoning without inventing truth |

All use the common request/result envelope and declared capability interface. D3 is proposed to own chart operation implementations, visualization, Business Analyst integration and report generation. D2 owns execution infrastructure and integration of those chart operations into the restricted runtime; ownership does not permit bypassing isolation.

Initial upload profiling is a runner-dispatched deterministic work item that reuses Data Engineer operation semantics without an LLM invocation. Data Engineer consumes a compatible current profile rather than automatically profiling the original again; a changed version or justified inspection creates explicit work. Specialist identity does not imply a mandatory LLM call. A descriptive job omits ML; unsuitable ML data produces an explicit suitability outcome rather than forced training.

Training-dependent transforms must be fitted only on training partitions. Target leakage, temporal leakage, imbalance, metrics, model comparison bounds and poor-model policy require approved ML contracts. Recommendations distinguish association from causation. Audit checks should include independent expectations/recomputation where practical, not merely compare an output with itself.

## 13. Controlled execution and isolation

Flow: specialist request -> capability/parameter validation -> resource admission -> restricted Docker attempt -> approved operation -> validated result/artifact manifest -> evidence registration -> structured completion.

Operations are versioned names and typed parameters. Reject arbitrary source, shell commands, imports, unrestricted expressions, dynamic package installation and user-controlled container flags/mounts. Never execute arbitrary LLM-generated code inside FastAPI or introduce it through the worker interface.

Proposed restrictions: non-root execution where supported; read-only input/root filesystem where practical; attempt-scoped output/tmp; no worker network; no provider keys, database mounts or Docker socket; fixed approved packages; CPU/memory/process/runtime/output limits; host-enforced stop and cleanup. Resource enforcement must be verified rather than assumed from containerization.

Per-attempt containers are **provisional**, pending host feasibility and team approval. Compare them with per-job containers and reusable pools under ADR-007. No hardware capacities or operating limits are selected. If existing resources cannot support admitted work within ₹0, reduce workload or stop; do not buy capacity.

The trusted execution adapter alone controls Docker. It maps registered references to scoped paths and validates outputs, including traversal/symlink/oversize attempts. Worker labels/attempt identities support cleanup and late-completion fencing. A request timeout must not leave untracked computation running.

## 14. Persistence and immutable artifact management

SQLite through SQLAlchemy stores dataset/version metadata, proposed profiling work items/status/result references, jobs, revisions/tasks, attempts/executions, results/evidence, artifact metadata, audit decisions, ownership/liveness/fencing, usage/reservations, timing/transition history and reports. This is a conceptual grouping, not an approved physical schema.

Local files hold original/transformed datasets, larger result tables, charts, model artifacts and reports. Originals are preserved; transformations and corrected outputs create new immutable versions. Immutability does not prohibit policy-controlled deletion; deletion must update availability metadata and preserve permitted lineage/tombstones without retaining deleted sensitive content.

Proposed consistency protocol:

1. Write under attempt-scoped staging.
2. Validate manifest, permitted path, integrity and size.
3. Publish immutable files locally.
4. Transactionally register available metadata and linked result.
5. Mark attempt success only when required registered outputs exist.

Filesystem and SQLite commits are not one transaction. Define reconciliation for published-but-unregistered files, incomplete records, missing/corrupted artifacts, storage exhaustion and cleanup failures. Missing evidence blocks dependent acceptance/publication. Retention/deletion, migration tooling, indexes, storage capacity and model artifact safety remain open.

Use short coordinated writes and state-version/ownership checks. Persist each observable state mutation and corresponding history event in the same transaction; a failed event write rolls back that transition. Allocate a durable monotonic event identifier in the serialized write path, distinct from timestamps and state versions. No SSE event is emitted for an uncommitted transition. Event retention, indexes, migration and bounded-reader settings remain policy/schema decisions (Section 15).

WAL is a candidate concurrency configuration, not an approval of unlimited writers. Keep polling/heartbeat reads and writes short, never hold database transactions while waiting on Docker, providers or SSE clients, and use bounded lock-error recovery. Durable records and wait timers support diagnosis but do not imply checkpoint/resume. Prohibit loading untrusted model artifacts as executable serialized objects.

## 15. API, SSE and frontend integration

Endpoint shapes are proposals; no API is implemented.

| Endpoint | Purpose |
|---|---|
| POST /datasets | Accept upload and return dataset/profile state |
| GET /datasets/{id} | Dataset metadata, profile and allowed-use information |
| GET /datasets/{id}/events | Proposed dataset/profiling SSE stream using the same scoped transition-history protocol |
| POST /jobs | Accept objective/dataset/configuration; return job reference |
| GET /jobs/{id} | Authoritative versioned job snapshot |
| GET /jobs/{id}/tasks | Current and historical task/revision/attempt projection |
| GET /jobs/{id}/events | SSE progress |
| GET /jobs/{id}/results | Current results with audit/validity labels |
| GET /jobs/{id}/report | Published approved report |
| GET /artifacts/{id} | Authorized registered artifact retrieval |
| GET /health | Safe process/dependency readiness |

POST /jobs should not wait for completion. Proposed duplicate handling uses an idempotency key plus payload identity: matching retry returns the original job; conflicting reuse is rejected. Exact scope/lifetime and failed-submission behavior require approval. Cancellation and partial final reports are proposed deferrals, subject to expected-runtime review.

### 15.1 SQLite-backed progress delivery — proposed resolution V-03

Recommend persisted SQLite transition history with incremental FastAPI polling for MVP runner-to-API communication. FastAPI emits scoped SSE to React. Existing SQLAlchemy/application ports provide access; no Redis, Celery or additional messaging infrastructure is mandatory. This refines ADR-022's snapshot/live proposal with a concrete cross-process mechanism; final team approval is pending.

- **Transactional producer:** runner/application coordinator commits state, required result references and a corresponding transition record atomically. Dataset/profile transitions follow the same principle. Include stream kind/identity, state/revision/attempt identity, safe event type/payload and a durable monotonic event ID allocated in the write path. Consumers see only committed events.
- **Identifiers/order:** use strictly increasing non-reused history IDs with committed ordering, not timestamps or process-local counters. Gaps are allowed; filtered streams omit unrelated IDs. Do not interpret every numeric gap as event loss. State versions and snapshot reconciliation establish projection consistency.
- **Incremental retrieval:** FastAPI's application/event-reader port retrieves scoped records after its cursor, ordered by event ID in bounded batches. Advance cursors only through processed/emitted records; do not skip undispatched batch remainder. Expensive/large evidence stays behind references, not in SSE payloads. Slow clients use bounded buffering and disconnect/reconcile when necessary.
- **Initial snapshot/reconnection:** obtain an authoritative scoped snapshot and committed history high-water mark H in one consistent short database read. Emit the snapshot with H, then poll scoped events after H. A valid Last-Event-ID may support bounded catch-up while retained, but no indefinite complete-replay guarantee is made. When a cursor is stale, unknown, beyond current history or too far behind, explicitly reset to a fresh snapshot/high-water mark rather than silently skipping updates. After a terminal event, refresh authoritative final state.
- **Duplicates:** notification delivery can duplicate events, while snapshot reset can replace an unavailable history interval; neither exactly-once nor delivery of every historical event is guaranteed. React ignores already-applied event IDs and older state versions, and reconciles inconsistent/newer projections through snapshots. Duplicate notifications never redispatch work or change authoritative state.
- **Bounds/contention:** limit polling frequency, batch size, concurrent readers, query time, lock retries, catch-up work and per-client buffers under approved policy. Use a shared/scoped API poller where practical rather than one full database scan per client. Add appropriate cursor/scope indexes after schema approval. Timer-based idle polling and bounded backoff avoid busy-waiting; no open read transaction is held while delivering SSE. All numerical values remain unresolved.
- **API restart:** rebuild readers/cursors from client cursors or snapshots and retained history. Do not modify healthy runner ownership, recreate profiling requests, repeat analytical operations or reset usage. Terminal transitions committed while API was unavailable remain discoverable through history or authoritative snapshots. Progress delivery failure cannot turn a successful execution into a duplicate run.

Alternatives: local IPC sockets/pipes can reduce polling latency but add endpoint lifecycle, security and lost-message reconciliation; an in-memory process-local bus alone cannot bridge separate processes or survive API restart; other local messaging can be evaluated later but adds operational/dependency burden. Persisted history is both required execution evidence and the proposed MVP progress source, not a new mandatory broker.

SSE heartbeat, history retention/pruning, reader cadence, delay targets, exact reset/handshake/event vocabulary and cursor schema require approval. Retention must never leave a client silently trusting an unavailable history interval; snapshot reset remains the recovery path. Dataset/profiling and job streams share protocol primitives while keeping scope and lifecycle distinct.

```mermaid
sequenceDiagram
    participant UI as React
    participant API as Snapshot / SSE API
    participant DB as SQLite transition history
    participant S as State coordinator
    UI->>API: Connect or reconnect with optional cursor
    API->>DB: Read consistent scoped snapshot and high-water H
    DB-->>API: Snapshot and H
    API-->>UI: Snapshot with cursor H
    S->>DB: Atomically commit state and event E after H
    API->>DB: Bounded incremental poll after H
    DB-->>API: Committed scoped event E
    API-->>UI: SSE event E and state version
    UI->>UI: Ignore duplicates and reconcile versions
    Note over UI,API: API restart rebuilds polling without interrupting healthy runner
```

React shows selected/skipped capabilities, task/attempt status, corrections, limitations and terminal reasons. Dynamic plans make naive percentages misleading; use stage/task progress unless a stable percentage definition is approved. Browser disconnect does not cancel backend work. Public projections exclude raw paths, secrets and confidential diagnostic payloads.

## 16. Security and privacy

Binding rule: **no confidential dataset transmission to external providers**. Provider privacy-term review is necessary but does not waive this restriction. Do not send confidential rows, labels, samples, revealing aggregates, or derived text. If sensitivity cannot be safely established under policy, block outbound use; use mock fixtures for development, not invented real findings.

Proposed controls:

- Local binding/access policy and restricted browser origins; no implicit public deployment.
- Safe generated file names, reference-to-path resolution, traversal/symlink checks, bounded streams and decompression/parser work.
- Explicit CSV/Excel encoding, worksheet, formula and macro policy; no formula/macro execution.
- Treat objectives, cell contents, column names and provider output as untrusted. Separate data from instructions; enforce operation authorization independently of prompts.
- Permit only approved non-confidential minimized profile/evidence payloads. Summaries can still disclose sensitive information.
- Environment-based credentials, no secret-bearing worker mounts, no credentials or confidential fixtures in Git.
- Redacted structured logs; raw prompts/responses/datasets excluded by default. Retention/deletion applies to logs and diagnostics too.
- Sanitize report/chart HTML, labels and links; do not execute dataset-provided scripts or formulas.
- Approved image/package versions and verified network/filesystem/resource restrictions; no automatic package downloads during analysis.

Detailed access controls, sensitivity classification, permitted fields, retention and deletion scopes require approval. Prompt-injection resistance is a validation/policy boundary, not a promise that instructions alone eliminate attacks.

## 17. LLM provider, quota and mandatory zero-cost operation

Centralize all calls from Planner, specialists, audit reasoning, report prose and repair attempts behind one configurable provider abstraction with one configured provider-layer API key. Agents cannot instantiate SDKs directly.

| Mode | Required behavior |
|---|---|
| Routine development, debugging and automated tests | Mock LLM by default; no live calls or API key required |
| Deliberately planned live integration check | Explicit eligible free-tier provider/model, verified no-charge access and available quota, approved non-confidential payloads |
| Quota exhausted or safe admission unavailable | Explicit graceful stop and diagnostic preservation; no paid fallback or purchase |

Gemini API free tier is a **candidate**, not selected. Verify current eligibility, model capabilities, privacy terms, quota/reset rules, structured outputs and usage availability before approval. Do not invent those facts. A local model is not implicitly approved and cannot require new spending. No billing, paid APIs, paid cloud services, subscriptions, hosted tracing, or automatic paid fallback may be enabled. Future paid-service changes require explicit approval from all three developers; none is granted here.

### 17.1 Central admission and accounting

1. Validate selected provider/model and runtime mode against approved configuration.
2. Enforce outbound privacy policy and schema.
3. Check deadline, request/token budgets, shared quota and provider concurrency.
4. Atomically reserve admissible capacity before the call.
5. Apply bounded request/response size, deadline and retry policy.
6. Reconcile actual usage and release only unused capacity known to be safe.
7. Record provider request, task/attempt association, timing, errors and unknown consumption.

All attempts/replans share the same overall job budget. Global provider quota covers concurrent project jobs and survives restart. External use of the same key may be invisible, so provider rejection remains authoritative; dedicated project credential use is proposed subject to provider terms.

A timeout may have consumed quota. Unavailable usage is marked unknown and accounted conservatively; it is never fabricated as zero or treated as unlimited capacity. Retry-after/reset waits must fit approved deadlines; no unbounded sleep until capacity returns. Hidden SDK/graph retries must be disabled or included in central accounting.

### 17.2 Unresolved operational limits

Operational numerical values remain unresolved: uploads/rows/columns; CPU/memory/processes/output/runtime; active jobs/tasks/containers; provider concurrency; requests/tokens per job and global window; attempts/replans/model comparisons; backoff; cleanup; storage/retention; performance and correctness tolerances. The monetary limit alone is fixed at **₹0 additional expenditure**.

Approve a validated policy configuration before real execution. Missing required bounds should fail admission rather than imply unlimited operation. Mocks can test symbolic/tiny fixture limits without asserting those values are approved operating limits.

## 18. Independent audit and report publication

Quality Auditor decisions bind to immutable result/claim versions. Deterministic checks verify values, chart data, dataset lineage and ML evaluation; LLM assistance evaluates supported reasoning but cannot substitute for numerical evidence. Independent fixtures/recomputation reduce correlated producer/auditor errors.

Gate A — analytical approval and assembly eligibility:

- Required tasks and objective coverage are satisfied under policy.
- Current evidence and artifacts exist and match their integrity metadata.
- Required computations, charts and interpretations are accepted by the Auditor.
- No unresolved rejection, stale approval, or unhandled warning blocks eligibility.
- Supervisor records an assembly authorization bound to the eligible manifest.

Gate B — final publication:

- Assemble only authorized material; validate final claims, chart packaging, sanitization and presentation.
- Any newly generated prose must be audited. Changed analytical claims require renewed analytical acceptance; cosmetic changes require appropriate presentation revalidation.
- Supervisor authorizes the exact report/content manifest; storage registers successful publication before job success.

The Supervisor cannot override an Auditor rejection. Execution validity permits contracted intermediate consumption, not report eligibility. Auditor review depends on already-produced results/claims; it is never a prerequisite that also depends on its own consumer's future output. Rejection/invalidation propagates through dependent results and all affected approval manifests (Section 11.3). The report renderer cannot self-approve analytical claims. Mandatory human approval for every job is not assumed.

### 18.1 Export compatibility check

PROJECT_SPEC.md §14, Phase 8 requires structured analytical reports and report export; §17 requires a downloadable analytical report. It does **not** prescribe PDF, DOCX, or multiple export formats. The HTML mention in Spec §9 belongs to the frontend stack, not an export mandate. REQUIREMENTS.md FR-031–032 likewise leave exact format to DEC-023.

Therefore self-contained HTML is a compatible **proposed initial format**, pending ADR-023 approval. PDF/DOCX are alternative/additional formats, not identified specification-required formats being silently deferred. If another approved export requirement is supplied later, reassess rather than treat this draft as a waiver.

Reports include objective/scope, dataset/preparation, performed methodology, findings/charts, applicable ML metrics, recommendations, assumptions, limitations, audit outcomes and provenance. Propose embedded/local assets for portable HTML without remote dependencies. No confidential information may leak through external asset requests.

## 19. Failure recovery and termination

| Failure class | Proposed allowed response |
|---|---|
| Transient provider/network failure | Bounded backoff/retry if quota, deadline and policy permit |
| Temporary throttling | Scheduler owns a bounded wake-up; Supervisor enforces recovery budgets/deadline; distinguish from exhausted quota |
| Dependency/backoff/resource wait | Wait only while a permitted bounded path remains; timer/event reevaluation, not busy-wait or automatic deadlock |
| Invalid structured output | Reject; bounded schema repair if allowed |
| Invalid parameters/unsupported operation | Reject before execution; revise only within approved catalog |
| Worker crash/timeout/resource violation | Stop/reconcile/clean; classify before retry |
| Unsuitable ML data | Return suitability evidence; permitted alternate plan or explicit stop, not repeated forced training |
| Poor model performance | Limited justified comparisons/corrections or honest limitations; no promise of a better model |
| Audit rejection | Block reporting; correct affected work, invalidate dependents, re-audit |
| Policy/security violation | Stop; no automatic weakening of protections |
| Storage/missing evidence/integrity failure | Block acceptance/publication; apply approved recovery or stop |
| Quota/execution budget exhaustion | Explicit terminal outcome, no further automatic consumption or paid fallback |

The recovery matrix defines who may retry, reassign, revise, wait or stop. Exact categories/statuses/backoff/limits need approval. Record error, affected attempts, actions, cumulative usage and terminal reason. A new revision cannot reset consumed budget.

Success requires published approved output. Explicit unsuccessful outcomes retain diagnostics without labeling them approved partial reports. Optional-task failure, cancellation and partial-success semantics remain open; no automatic best-effort success is inferred.

### 19.1 Ownership-based interruption and reconciliation — proposed resolution V-02

| Situation | Proposed behavior |
|---|---|
| Frontend disconnect/reconnect | Runner and workers continue; React reconnects SSE and reconciles snapshots, without new execution |
| API-only restart | Healthy runner ownership, profiling, tasks and budgets remain intact; FastAPI restarts incremental polling/streams, not job execution |
| Runner failure/loss of ownership | Recovery service fences the previous owner, stops/reconciles its attempts, and records interrupted outcomes for claimed active analysis/profiling; no automatic continuation of that work |
| Complete application interruption | After restart, reconcile persisted ownership, usage/reservations and container/file manifests; fence lost owners and mark their active work interrupted, never infer completed success or resumable execution |

Proposed application recovery service is invoked by runner startup or explicit recovery, not by API startup unconditionally failing every active job. API readiness may inspect liveness and expose degraded state but cannot revoke healthy ownership merely because its own process restarted. Serialize reconciliation with claim/commit transactions through compare-and-set ownership versions. Stale liveness triggers policy-controlled ownership checks; expiry/detection and safe clock semantics remain unresolved rather than guessed.

Before each dispatch, reserve/admit an attempt under the current work ownership token and record dispatch intent/attempt identity; associate launched containers with that identity. Completion, heartbeat, task state, profile promotion and report publication must check that token plus current revision/inputs in their transactions. A lost owner cannot regain authority by late heartbeat or commit. Do not assume exactly-once external effects: uncertain launches and in-flight calls remain recorded until reconciled, and unknown provider usage stays conservatively accounted.

Once ownership is lost, do not reassign unfinished tasks of that analysis/profiling run to a new runner as implicit resume. Fence/stop old containers and reject their late success commits. If cleanup cannot prove an old attempt stopped or isolated safely, block conflicting execution and expose the uncertainty; do not start a duplicate. Pending work never claimed can be admitted normally if its deadline/policy permit. Interrupted work needs a new explicit user request/run after reconciliation, with fresh identities and budget admission; consumed provider quota is not reset.

Scheduler-owned wake-ups from the lost run do not restart execution. Incomplete outputs remain unavailable. The service persists interruption/reconciliation transitions for API snapshot/SSE retrieval. This preserves the proposed MVP explicit-interruption policy, without a durable LangGraph checkpoint/resume feature.

## 20. Architecture scenarios

### 20.1 Descriptive sales analysis without ML

Registered upload -> persisted profiling request -> runner-dispatched deterministic profile -> execution-valid profile -> interpret descriptive intent -> prepare -> independent relevant summaries -> charts/interpretation -> formal audit -> assembly and publication gates. Router records ML omission. No training task or mandatory ML LLM invocation is added.

### 20.2 Justified classification or regression

Manager screens predictive intent; ML Specialist confirms target/data/evaluation suitability. Use approved preparation, leakage-safe feature pipeline and split, bounded model comparison, computed metrics and limitations. Auditor checks evaluation and claims before reporting. Temporal data does not automatically receive random splits. Classification/regression are proposed first priorities; supported algorithms and evaluation rules remain undecided.

### 20.3 Unsuitable ML data

Missing/invalid target, unsupported structure or inadequate approved evaluation conditions yield structured suitability reasons. Supervisor may propose an authorized alternative consistent with intent; otherwise stop. Do not silently replace requested prediction with descriptive output or force a model.

### 20.4 Independent concurrent tasks

After preparation, unrelated summaries on the same immutable dataset version may overlap. An ML task that needs an EDA feature-selection result must wait. Capacity, not the number of specialist names, controls concurrency.

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant B as Resource authority
    participant A as Worker attempt A
    participant C as Worker attempt B
    participant P as State coordinator
    S->>S: Verify current prerequisites and independence
    S->>B: Reserve permitted capacity
    B-->>S: Both example tasks admitted
    par Independent task A
        S->>A: Scoped approved operation
        A-->>P: Completion and evidence
    and Independent task B
        S->>C: Scoped approved operation
        C-->>P: Completion and evidence
    end
    P->>P: Version-check and commit each completion
    P-->>S: Updated readiness
```

The diagram assumes both tasks are admitted. Otherwise Scheduler records temporary resource wait and schedules a bounded release/timer wake-up under the same job deadline; it does not launch unadmitted work or declare deadlock solely because nothing is running.

### 20.5 Agent failure and bounded retry

Record a provider timeout and uncertain usage against its attempt. Classify it, check all cumulative budgets, then retry with bounded backoff only if allowed. A permanent input/policy error follows correction/stop policy rather than identical retry. Exhaustion blocks dependents and terminates explicitly.

### 20.6 Auditor rejection and corrective replanning

For a chart with incorrect aggregation, block report eligibility; create a correction revision; invalidate the chart and dependent claims; rerun the approved operation; re-audit changed material. Reuse unaffected evidence only when lineage remains valid.

```mermaid
sequenceDiagram
    participant A as Auditor
    participant S as Supervisor
    participant P as Planner / validator
    participant E as Scheduler / execution
    participant R as Report gate
    A-->>S: Reject exact chart and affected claims
    S->>R: Invalidate affected results and approval manifests
    S->>P: Request bounded corrective revision
    P-->>S: Valid revision and invalidation set
    S->>E: Activate current correction tasks
    E-->>A: Corrected evidence and claims
    A-->>S: Version-bound re-audit outcome
    S->>R: Restore eligibility only if all gates pass
```

### 20.7 Free-tier quota exhaustion

Quota manager refuses admission or normalizes provider exhaustion. Stop new LLM calls; reconcile in-flight operations and unknown usage; preserve evidence; terminate explicitly as quota exhausted. UI explains why no approved final report exists. No upgrade, paid fallback, unapproved provider switch, or automatic local-model substitution.

### 20.8 Application interruption

Frontend reconnect refreshes snapshots/cursors. API-only restart rebuilds SQLite history polling and SSE without interrupting a healthy runner or repeating profiling. Runner loss or complete application interruption triggers the ownership/fencing rules in Section 19.1: stop/reconcile old work, reject stale commits and record explicit interrupted outcomes rather than resume. Partial files are not promoted; old waits or persisted history do not restart computation. A new user-requested run follows safe cleanup and new admission. This applies to both claimed profiling work and analysis jobs.

## 21. Testing and comparative evaluation

All test tooling, acceptance fixtures, thresholds and commands require agreement before implementation. No tests have run for an application that does not yet exist. Routine automated tests use mock LLM providers; they may combine mocked reasoning with real isolated Python calculations where testing execution.

| Area | Required proposed checks |
|---|---|
| Contracts/lifecycle | Missing/invalid fields, incompatible versions, illegal transitions, invalid references |
| Planning/routing | Objective contrasts, unsupported capabilities, essential ambiguity, ML omission/refusal, invalid DAGs |
| Scheduling | Acceptance-level prerequisites, independent overlap, bounded dependency/backoff/resource waits, wake-up ownership, no busy-wait, deadline expiry and genuine no-progress detection |
| Revisions/recovery | Classified actions, cumulative limits, invalidation, late/duplicate completions, in-flight supersession |
| Provider/quota | Mock default, no routine live calls, reservation races, timeout/unknown usage, exhaustion, no paid routes |
| Calculations/ML | Trusted fixture values/tolerances, leakage prevention, valid splits/metrics, honest unsuitable outcomes |
| Isolation/security | Forbidden operations/network/filesystem, unsafe uploads, prompt injection, resource kill and cleanup |
| Persistence | Interrupted writes, orphan outputs, missing/corrupt evidence, duplicate submissions, atomic state/history commits, stale ownership and uncertain launch reconciliation |
| Profiling | Async request admission, runner-only dispatch, readiness gating, no duplicate Data Engineer profiling, bounded failures, API-only restart and runner-loss distinction |
| Audit/report | Execution-valid intermediate use, acyclic audit prerequisites, seeded wrong metrics/claims/charts, transitive approval invalidation, correction/re-audit and gate bypass |
| SSE/UI | Monotonic IDs, bounded incremental polling, scoped ID gaps, duplicate delivery, stale cursor reset, atomic snapshot boundary, API restart, terminal state and safe content |

Proposed tools: pytest for Python; Vitest/React Testing Library for frontend; targeted browser-flow automation after contracts stabilize. These are unapproved additions, not installed dependencies. Manual review complements meaningful automated checks.

Compare dynamic orchestration with single-agent and fixed-workflow baselines under documented equivalent datasets/objectives, analytical operations, hardware/environment, privacy constraints, evaluation conditions and defined budget comparisons. Record architecture differences rather than hiding them. Include supported and unsuitable datasets, non-ML objectives, independent work, injected failures and seeded audit errors.

Measure analytical correctness, completion, selection accuracy, audit detection/false rejection, runtime, requests/tokens and monetary expenditure. Approve reference answers/adjudication and tolerances. Record software/data/configuration versions and relevant seeds. Do not claim novelty or superiority before measured results.

Mock orchestration measurements cannot establish live LLM reasoning quality or latency. Deliberately planned free-tier integration/evaluation is separate, eligibility/privacy/quota-checked and ₹0. Mock outputs and live observations must be labeled. Unknown usage/cost inputs are disclosed; do not invent provider prices to estimate cost. Actual additional expenditure must remain ₹0.

### 21.1 Mermaid documentation validation — V-06

All eight Mermaid sources have been manually reviewed for consistency with the proposed corrected design: component architecture; asynchronous upload-to-report sequence; Manager control/wait workflow; analytical DAG with execution-valid dependencies; analysis-job lifecycle including bounded waiting; SQLite-polling/SSE sequence; admitted concurrent tasks; and rejection/correction with approval invalidation.

No already available approved Mermaid parser was found in the checked local command/module environment: the `mmdc` command and local `mermaid` / `@mermaid-js/mermaid-cli` modules were unavailable. No dependency was installed and no external/paid rendering service was used. Manual source/structure checks are not parser execution or rendered visual QA. **Outstanding documentation validation check: parse and render all eight diagrams in an approved available Mermaid environment, identify its version, and inspect layout/readability before claiming parser/render success.** No successful parser validation is claimed.

### 21.2 Correction review record

V-01–V-05 are addressed as proposed document semantics, not implementation acceptance or team-approved decisions. V-06 source consistency review is complete; parser/render validation remains outstanding as explicitly recorded above. Coverage/traceability checks must preserve all 26 sections/ADRs/DECs, 35 FRs, 14 NFRs, six specialists, four Manager roles, nine D1 milestones and eight scenarios. These document checks do not verify runtime safeguards, provider eligibility, Docker feasibility or application tests.

## 22. Proposed developer responsibilities and integration

Stable platform ownership plus distributed specialist work is recommended; final owners/reviewers require agreement.

| Developer | Proposed implementation ownership | Interfaces supplied/consumed |
|---|---|---|
| D1: established AI/orchestration scope | Manager roles, LangGraph, shared state/contracts, registry, planning/routing/scheduling, recovery/revisions, provider/quota, audit/report gates | Receives profiles/capabilities/evidence/persistence; supplies validated tasks/transitions/events/eligibility |
| D2: proposed backend/execution/data | FastAPI/uploads, persisted profiling requests, runner work-claim/recovery persistence ports, SQLite transition-history polling/SSE, files, Docker runtime, profile/preparation/EDA/ML operations and verification infrastructure | Supplies operation catalogs, resource enforcement, ownership/evidence/errors, transactional state/history and snapshots |
| D3: proposed visualization/interpretation/reporting | React/Vite; chart operation implementations; Visualization Specialist; Business Analyst integration; report generation/export and presentation checks | Supplies chart capability/results, safe interpretations/reports; consumes common execution/provider ports and eligibility manifest |

D3 ownership of worker-side chart operations reduces D2's workload. D2 owns image/runtime integration and execution enforcement; D3 chart code uses the same approved worker contract and tests. D1 owns shared provider invocation policy, while D3 owns Business Analyst prompt/task integration without direct SDK calls.

Quality Auditor is distinct: D1 coordinates decisions/gates, D2 implements numerical verification, D3 contributes independent chart/report claim fixtures and presentation checks. Audit authorship should not become unquestioned self-approval by the producer.

Estimate operation and UI workloads before assignment; do not assume equal effort from directory count. Name a lead and reviewer for each contract and specialist. Keep decisions, fixtures and handoffs accessible through GitHub without Codex. Use small reviewed branches/PRs; no commit/push/merge/deploy without separate authorization. Stale two-developer text and escaped Markdown are flagged for later authorized correction only.

## 23. Developer 1 milestones D1-M1 through D1-M9

All milestones follow baseline/architecture, applicable contracts, tooling and policy approval. They are dependency-ordered proposals, not current authorization to code.

| Milestone | Objective/components and deliverables | Interfaces and D2/D3 dependencies | Acceptance criteria and required tests | Blocking decisions |
|---|---|---|---|---|
| D1-M1: Contract baseline | Define identities, lifecycle, task/revision/attempt, evidence, audit/budget semantics; deliver contract specs, fixtures, capability declarations | D2 confirms dataset/execution/storage; D3 confirms chart/result/event/report needs | Reviewed normal/error examples; subsequent schema/version/transition/reference tests | GOV-001; DEC-002, 008–014, 018, 021–025 |
| D1-M2: Provider boundary | Mock provider, structured response validation, payload filter, quota ledger and normalized usage/errors | D2 configuration/persistence ports; D3 mode/error vocabulary | No routine live calls; malformed response, timeout, reservation race, unknown usage and no-fallback tests | DEC-004, 008, 012–013, 017, 024 |
| D1-M3: State coordinator | Single transition authority, attempt deduplication, ownership fencing, acceptance metadata and transactional state/history integration | D2 ownership/liveness/repository/event-reader ports; D3 cursor/snapshots | Duplicate/late completion, concurrent update, atomic history, terminal-state and stale-owner/version tests | DEC-008–009, 011, 018–022 |
| D1-M4: Planner and Router | Intent, validated DAGs, capability selection/reasons, unsupported/ambiguous outcomes | D2 profile/analytics catalog; D3 chart/interpretation capability fixtures | Cycles, missing prerequisites, unsupported operations, descriptive/predictive contrast and ambiguity tests | DEC-001, 005–006, 009–010, 015–016 |
| D1-M5: Scheduler and LangGraph | Generic control workflow, acceptance-aware ready-task dispatch, bounded independent execution and Scheduler-owned wake-ups | D2 execution/capacity and profiling dispatch ports; D3 wait events | No premature starts; test-double overlap; bounded dependency/backoff/resource waits; no busy-wait; deadline and true no-progress detection | DEC-007, 009, 012–013, 021–022 |
| D1-M6: Recovery and revisions | Supervisor budgets/terminal policies, retry/replan, downstream result/approval invalidation and interruption reconciliation | D2 liveness/fencing/failure/cleanup; D3 revision/restart display | Transient/permanent distinction, cumulative counters, stale exclusion, API-only restart versus runner loss and in-flight revision tests | DEC-011–013, 018–021 |
| D1-M7: Audit/report gates | Audit coordination, eligible evidence manifest, corrective workflow and publication authorization | D2 verification operations; D3 report assembly/claim/presentation checks | Seeded bad metrics/charts/claims; re-audit; stale/missing evidence and gate-bypass tests | DEC-014, 018, 021, 023–025 |
| D1-M8: Real local integration | Async profiling/readiness plus descriptive/ML/refusal/failure/quota/interruption across services | D2 worker/storage/API/history polling; D3 chart operations/UI/report; mock LLM default | Actual Python evidence; isolation; scoped SSE cursor reconciliation; API restart without duplicate work; runner-loss fencing/no-resume | DEC-001–007, 013, 015, 018–024 |
| D1-M9: Evaluation and handoff | Baseline harness, measured records, limitations, diagrams and shared handoff | D2 calculation/environment evidence; D3 journey/report/demo evidence | Approved comparable protocol and provenance; correct mock/live labels; no unmeasured superiority | DEC-024–026; DEC-004/017 for planned live work |

After approvals, D1-M1–M7 can largely use mock providers and execution/persistence test doubles, progressively integrating agreed ports. They do not require a completed UI or live provider selection. Real storage, worker isolation, calculations, UI and live-model properties require their respective integration evidence; mocks cannot certify them.

Classification/regression are first proposed ML integration priorities, while clustering retains a full-project delivery obligation. Record sequencing and any approved deferral explicitly in milestones rather than treating D1-M8 as proof of all specification coverage when capabilities are missing.

## 24. Architecture decision records

Each ADR preserves its corresponding DEC identifier and lists related FR/NFR requirements. The project owner has confirmed that the team finalized all 26 ADRs on 2026-12-22; the individual status lines below record that finalized state. The approval baseline and approvers are recorded in the document history above and PR #7. The recommendation and options text is retained as decision rationale; implementation must follow the team's finalized decisions and must not treat unselected alternatives as approved. Trade-offs do not permit violation of binding constraints.

### ADR-001 — MVP capability baseline

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-001; FR-007–034; NFR-001, NFR-006, NFR-014; Spec §§2–7, 14–17.
- **Problem:** Broad vision lacks an approved first complete delivery envelope.
- **Options/trade-offs:** A: narrow complete dynamic lifecycle—early integration proof but limited breadth. B: broad specialists first—richer operations but delayed audit/integration evidence. C: fixed pipeline first—simple baseline but does not satisfy dynamic orchestration.
- **Recommended selection:** A, with explicit supported cases and deferred obligations.
- **Technical justification:** Demonstrate selection, execution evidence, correction and publication together before increasing catalog breadth.
- **Developer impact:** D1 constrains planning; D2 bounds operations/models; D3 bounds charts/views/export. All estimate supported cases.
- **Blocking scope/open items:** Scope, estimates and acceptance. Approve representative datasets/objectives, capability coverage and deferred full-project work.

### ADR-002 — Workload-balanced ownership

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-002; FR-004–005, FR-013–019, FR-021, FR-028–033; NFR-006–007.
- **Problem:** Platform-only allocation overloads D2 and leaves specialist/review ownership unclear.
- **Options/trade-offs:** A: strict layers—clear boundaries, uneven work. B: specialist ownership—distributed domain work, infrastructure duplication. C: hybrid—stable interfaces and workload balance, more coordination.
- **Recommended selection:** C. D1 owns AI/orchestration integration; D2 backend/data/execution/persistence; D3 chart operation implementations, visualization, Business Analyst integration, frontend and report generation.
- **Technical justification:** D3 can own chart logic inside the controlled worker contract while D2 owns enforcement/runtime. Preserve six logical responsibilities without six deployments.
- **Developer impact:** D1 supplies common envelopes/provider gates; D2 integrates chart operations into runtime; D3 owns chart tests, interpretation and reports. All name leads/reviewers and estimate workload.
- **Blocking scope/open items:** Parallel handoffs and overlapping files. Proposed D2/D3 assignments are not team-approved; estimate ML/verification and UI/report effort before confirming capacity.

### ADR-003 — Local access and runner deployment

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-003; FR-028–029; NFR-002–003, NFR-008, NFR-013.
- **Problem:** Local prototype does not define user exposure or job execution ownership.
- **Options/trade-offs:** A: API-owned execution—fewer processes, coupled lifecycle. B: trusted local application plus separate runner—clearer failures/long jobs, extra supervision. C: multi-user distributed service—broader use, authentication/capacity scope.
- **Recommended selection:** B, using persisted job/profiling claims, runner liveness and ownership fencing without an initial broker; API-only restart preserves healthy runner work. Trusted local access remains pending confirmation.
- **Technical justification:** Separate HTTP lifetimes from analysis while avoiding unnecessary infrastructure.
- **Developer impact:** D1 runner/ownership handling; D2 access, claiming and shutdown services; D3 asynchronous job UX.
- **Blocking scope/open items:** Job/API/security design; approve binding/exposure, simultaneous jobs, claim/liveness/fencing contracts and process supervision. Section 19.1 proposes API/frontend/runner/full-interruption semantics; exact thresholds remain unresolved. No public deployment implied.

### ADR-004 — Outbound data and confidentiality

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22); confidentiality prohibition remains binding, not optional.
- **Traceability:** DEC-004; FR-026–027; NFR-003–004, NFR-012.
- **Problem:** LLM context must be useful without external disclosure of confidential datasets.
- **Options/trade-offs:** A: approved non-confidential minimized summaries—less exposure, limited context. B: sanitized non-confidential samples—richer context, harder assurance. C: raw data—more context, greater exposure; confidential transmission is unavailable under the current instruction.
- **Recommended selection:** A, with field-level policy and no raw rows by default.
- **Technical justification:** Enforce payload minimization and confidentiality independently of model instruction following or provider assurances.
- **Developer impact:** D1 payload gate; D2 safe profiling/redaction/logging; D3 permitted-use explanations and no remote asset leaks.
- **Blocking scope/open items:** Live user-data calls; approve sensitivity classification, permitted fields and terms. Unknown sensitivity blocks outbound use. Provider terms do not waive confidentiality.

### ADR-005 — Dataset contract

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-005; FR-001–004; NFR-003, NFR-008, NFR-011, NFR-013.
- **Problem:** CSV/Excel variants, parsing and supported workload are unspecified.
- **Options/trade-offs:** A: narrow documented support—predictable fixtures, some rejections. B: broad automatic parsing—convenience, ambiguity and more dependencies/failure modes.
- **Recommended selection:** A, with explicit CSV dialect/encoding and Excel worksheet/formula/macro behavior. Initial deterministic profiling is asynchronous: upload services register originals and requests; runner claims/dispatches Docker profiling; Manager consumes completed profiles (Section 7.1).
- **Technical justification:** Make upload/profile validity reproducible before broadening parser behavior.
- **Developer impact:** D1 stable profile expectations; D2 parser/validation; D3 restrictions and errors.
- **Blocking scope/open items:** Intake/profile implementation; extensions, sheets, formulas, multi-file handling, parser engine and shape/size limits remain unresolved. Approve separate dataset-profiling work items (recommended) versus shared job-kind lifecycle, readiness/idempotency and bounded failure policy; neither lifecycle selection is team-approved.

### ADR-006 — Controlled analytics and cleaning

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-006; FR-005, FR-013–017, FR-020, FR-033; NFR-003, NFR-005, NFR-011.
- **Problem:** Cleaning and analytical autonomy must not silently change meaning or create unsafe execution.
- **Options/trade-offs:** A: disclosed allowlist—auditable, narrower coverage. B: interactive consequential-change approval—user control, more interruptions. C: unrestricted transformations—flexible, unacceptable meaning/security risk.
- **Recommended selection:** A with versioned operations, preconditions, disclosure and unsupported-case refusal.
- **Technical justification:** Bounded deterministic operations connect planning to verifiable execution and preserve originals.
- **Developer impact:** D1 capability validation; D2 preparation/EDA/ML catalog; D3 controlled chart operations and disclosures.
- **Blocking scope/open items:** Real calculations; approve operation names/parameters/defaults, consequential transformations, quality thresholds and refusal conditions.

### ADR-007 — Provisional Docker worker lifecycle

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22); hardware feasibility validation remains an implementation gate.
- **Traceability:** DEC-007; FR-012, FR-033; NFR-001–003, NFR-008, NFR-011–012.
- **Problem:** Docker is specified, but lifecycle, host compatibility and permissions are not.
- **Options/trade-offs:** A: per-job container—lower repeated startup, residual state/cleanup complexity. B: per-attempt container—fresh boundaries and traceability, startup/resource overhead. C: reusable pool—efficient, more contamination/cleanup controls.
- **Recommended selection:** B provisionally, with job-scoped immutable inputs and attempt outputs. This refines/differs from DEC-007's provisional per-job option; it does not replace it by approval.
- **Technical justification:** Clean attempt boundaries simplify timeout cleanup and provenance, if actual existing hardware supports them.
- **Developer impact:** D1 attempt/resource dispatch; D2 runtime/isolation/cleanup feasibility; D3 chart packaging and outcome display.
- **Blocking scope/open items:** Real execution; benchmark approved workloads, verify no-charge runtime and enforced limits, then obtain team selection. No capacity or startup performance is assumed.

### ADR-008 — Versioned envelopes and lifecycle

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-008; FR-019, FR-025, FR-028; NFR-002, NFR-007, NFR-009.
- **Problem:** Required output fields lack exact type/version/error/transition contracts.
- **Options/trade-offs:** A: common envelope plus typed payloads—consistent, compatibility discipline. B: independent schemas—flexible, inconsistent integration. C: free-form messages—quick, weak validation.
- **Recommended selection:** A with future Pydantic validation; separate execution success, dependency acceptance and formal audit status. Declare wait reasons/deadlines, ownership tokens, event cursors and profiling work-kind contracts (Sections 7.1, 11 and 15).
- **Technical justification:** Shared handling preserves task-specific semantics and prevents malformed results becoming successful evidence.
- **Developer impact:** D1 contract lead; D2/D3 producers/consumers and fixtures.
- **Blocking scope/open items:** Integration; IDs, optionality, status enums/reason codes, compatibility, transitions and required warning/error treatment.

### ADR-009 — Reference state and analytical dependencies

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-009; FR-006, FR-009–012, FR-019, FR-030; NFR-007–010.
- **Problem:** Shared-state content, authority and concurrent mutation can undermine task correctness.
- **Options/trade-offs:** A: minimal references plus coordinator—consistent, retrieval overhead. B: duplicated rich results—convenient, growth/staleness. Neither permits large datasets in workflow state.
- **Recommended selection:** A, explicit input/dependency acceptance bindings, immutable completions and ownership/version-checked transitions. Ordinary tasks may consume execution-valid inputs under contract; formal audit acceptance is not inferred and report gates remain mandatory.
- **Technical justification:** A single logical authority enforces readiness/wake-up state and prevents late results overwriting current state. Distinct execution-validation/audit thresholds avoid circular audit dependencies without weakening publication approval.
- **Developer impact:** D1 state/Scheduler; D2 repository/version transactions; D3 projected snapshots.
- **Blocking scope/open items:** Orchestration/persistence contracts; approve authority, dependency acceptance, concurrency and blocked-task semantics.

### ADR-010 — Dynamic planning and routing policy

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-010; FR-007, FR-009–010, FR-016; NFR-003, NFR-005, NFR-007.
- **Problem:** LLM flexibility alone cannot enforce safety or task suitability.
- **Options/trade-offs:** A: LLM-only—adaptive, hard to bound. B: rules-only—predictable, narrow language coverage. C: validated LLM proposals—adaptive and enforceable, validator effort.
- **Recommended selection:** C with capability registry, deterministic dependency/policy validation and explicit reasons.
- **Technical justification:** Objective-aware selection does not require granting models execution authority or invoking all agents.
- **Developer impact:** D1 Planner/Router validators; D2 analytical capabilities; D3 chart/interpretation declarations and UI explanations.
- **Blocking scope/open items:** Dynamic planning; capability catalog, selection/reassignment policy, objective coverage and preliminary-versus-specialist ML suitability.

### ADR-011 — Attempts, plan revisions and invalidation

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-011; FR-006, FR-009, FR-022, FR-024; NFR-002, NFR-009–010.
- **Problem:** Repeated work must remain bounded, schedulable and auditable.
- **Options/trade-offs:** A: immutable acyclic revisions plus attempts—traceable, bookkeeping. B: mutable cyclic analytical graph—direct loops, difficult invalidation/termination.
- **Recommended selection:** A; preserve unchanged retries separately from changed tasks, supersede affected dependents and invalidate their associated audit/assembly/publication approvals when upstream evidence is rejected or invalidated (Section 11.3).
- **Technical justification:** Keep control loops in LangGraph while each analytical revision remains a valid DAG.
- **Developer impact:** D1 revisions/in-flight policy; D2 linked histories/lineage; D3 correction visualization.
- **Blocking scope/open items:** Replanning/reuse; approve reuse identity, invalidation closure, late completions and active-task treatment.

### ADR-012 — Classified recovery

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-012; FR-024–027, FR-033; NFR-002, NFR-011–012.
- **Problem:** Uniform retries waste quota and cannot repair permanent failures.
- **Options/trade-offs:** A: retry uniformly—simple, repeated bad work. B: classify with allowed actions—targeted, policy effort.
- **Recommended selection:** B: explicit retry/replan/reassign/wait/stop matrix, Scheduler-owned timer/resource/dependency wake-ups and Supervisor-enforced cumulative budgets/terminal outcomes. No-ready/no-running alone is not deadlock (Section 8.2).
- **Technical justification:** Transient provider issues differ from unsuitable data, policy violations, bad parameters, audit rejection and exhaustion.
- **Developer impact:** D1 recovery/Supervisor; D2 errors/worker stop; D3 clear recovery/terminal messaging.
- **Blocking scope/open items:** Recovery behavior; categories, eligibility, timeouts, backoff and SDK/graph retry accounting remain open.

### ADR-013 — Hierarchical budgets and centralized quota

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22); ₹0 monetary constraint remains binding.
- **Traceability:** DEC-013; FR-012, FR-024–027; NFR-001, NFR-008, NFR-011–012.
- **Problem:** Independent attempts/replans/jobs can exceed resources or shared free quota.
- **Options/trade-offs:** A: per-task limits—simple, aggregate overruns. B: job/task limits plus global provider/worker admission—bounded totals, reservation coordination.
- **Recommended selection:** B with atomic reservations, persistent consumption and conservative unknown-usage accounting. Queue, dependency, backoff and resource waits remain within the overall job deadline; profiling has its own approved bounded policy/deadline and shares global capacity.
- **Technical justification:** Retries, revisions and concurrent calls consume shared finite resources and cannot reset budgets.
- **Developer impact:** D1 admission/usage; D2 persistence and worker enforcement; D3 exhaustion progress/reasons.
- **Blocking scope/open items:** Safe real execution. **All operational numerical limits remain unresolved**; derive approved values from verified eligible quotas, workloads and existing hardware. No invented capacity, quota or default unlimited setting.

### ADR-014 — Audit authority and publication gates

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-014; FR-020–023, FR-031; NFR-005, NFR-009–010.
- **Problem:** Analytical acceptance, Manager authorization and report prose verification overlap.
- **Options/trade-offs:** A: final-only audit—fewer checks, late errors. B: analytical plus assembled-report checks—broader coverage, extra work. C: human every job—oversight, reduced autonomy and new interaction scope.
- **Recommended selection:** B. Auditor accepts exact versions; Supervisor cannot override rejection and enforces separate assembly/publication gates. Execution-valid intermediate use follows declared contracts; formal audit remains required for analytical report assembly and final publication checks. Audit prerequisites must be acyclic; no assumed per-job human gate.
- **Technical justification:** Verified calculations alone do not validate newly generated claims or stale report inputs.
- **Developer impact:** D1 audit/revision/gates; D2 deterministic verification; D3 report claim and presentation checks.
- **Blocking scope/open items:** Report trust/publication; coverage, warning treatment, objective sufficiency, independent fixtures and exact manifest approval semantics.

### ADR-015 — Initial ML priorities and retained full scope

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-015; FR-016–017, FR-020–021, FR-034; NFR-005, NFR-010–011; Spec §3 ML Specialist and §5 segmentation example.
- **Problem:** ML breadth must match workload while preserving specification-required classification, regression and clustering.
- **Options/trade-offs:** A: one type first—small, greater deferral. B: prioritize controlled classification/regression initially and schedule clustering explicitly—practical supervised core, clustering delivery still owed. C: all three initially—full type coverage, larger validation load. D: broad automated search—breadth, excessive resource/leakage complexity.
- **Recommended selection:** B as an implementation-priority proposal, not an approved scope reduction. Clustering remains a full-project obligation; team must approve its milestone/any initial deferral explicitly.
- **Technical justification:** Classification/regression share supervised pipeline/evaluation structure; clustering requires distinct suitability and validation. Do not claim full specification completion before retained capabilities exist.
- **Developer impact:** D1 routes all declared supported types and refuses unsupported-yet tasks honestly; D2 estimates models/evaluation/clustering milestone; D3 presents supported types/metrics/limitations accurately.
- **Blocking scope/open items:** ML implementation and completion claims; algorithms, splits, leakage controls, imbalance, metrics, comparison budget, poor-model and clustering policy. REQUIREMENTS.md's provisional three-type MVP remains unreconciled, not edited or silently superseded.

### ADR-016 — Essential objective ambiguity

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-016; FR-007–008, FR-025; NFR-005, NFR-013.
- **Problem:** Missing target/meaning can cause correct calculations for the wrong question.
- **Options/trade-offs:** A: interactive clarification—resolves intent, extra state/UI. B: actionable stop—safe/simple, resubmission. C: silent assumptions—continuous, unsupported meaning.
- **Recommended selection:** B initially; interactive clarification is a proposed later extension.
- **Technical justification:** Preserve user intent without inventing essential requirements or adding an unapproved conversational lifecycle.
- **Developer impact:** D1 detects ambiguity; D2 persists outcome; D3 actionable resubmission guidance.
- **Blocking scope/open items:** Objective handling; define essential ambiguity, supported intent and safe feedback. Deferral needs explicit approval.

### ADR-017 — Mock default and eligible live provider

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22); mock routine use and zero-cost restrictions remain binding.
- **Traceability:** DEC-017; FR-026–027; NFR-004, NFR-012, NFR-014.
- **Problem:** Exact live provider/model, privacy, eligibility and accounting are unverified.
- **Options/trade-offs:** A: eligible free-tier cloud API—allowed planned integration, quota/privacy restrictions. B: local model—locality, resource/operations burden and changed scope. C: paid API—potential breadth but prohibited under current instruction, not an available selection.
- **Recommended selection:** Mock default; select A only after verification and approval. **Gemini free tier remains a candidate, not finalized.** No automatic fallback or provider switch.
- **Technical justification:** Separate routine reproducible development from scarce live quota and keep provider specifics behind one boundary.
- **Developer impact:** D1 mock/live interfaces and accounting; D2 no-charge configuration/usage persistence; D3 mode and exhaustion disclosure.
- **Blocking scope/open items:** Live calls only after exact provider/model, terms, eligibility, quota/usage and no-confidential-payload checks. Approved mock implementation can proceed independently. No quotas/prices are assumed.

### ADR-018 — Linked metadata and immutable artifacts

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-018; FR-003, FR-006, FR-020, FR-029–030; NFR-002, NFR-009–010.
- **Problem:** Audits must refer to exact evidence despite retries, failures and file/database split storage.
- **Options/trade-offs:** A: immutable linked outputs/manifests—traceable, registration/reconciliation work. B: overwrite latest—simple, loses attempt/audit history.
- **Recommended selection:** A with staged writes, integrity checks, transactional result/state/history registration and orphan reconciliation. Persist profiling request/status, ownership/liveness/fencing and monotonic transition history alongside analysis metadata; exact schema remains open.
- **Technical justification:** Prevent stale approvals or success records for incomplete/missing files.
- **Developer impact:** D1 exact-version references; D2 schema/files/consistency; D3 approved-version retrieval.
- **Blocking scope/open items:** Storage/report trust; schema, migrations, failed writes, missing files, exhaustion, model artifacts and retention-aware deletion semantics.

### ADR-019 — Interruption versus durable resume

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-019; FR-025, FR-029; NFR-002, NFR-009.
- **Problem:** Persisted history alone cannot safely resume in-flight workers or provider side effects.
- **Options/trade-offs:** A: explicit interruption/new run—smaller scope, repeated work. B: durable checkpoint/resume—saves work, complex reconciliation/idempotency.
- **Recommended selection:** A initially. API-only restart/frontend reconnect preserve healthy runner work; runner loss/full interruption trigger ownership-fenced reconciliation and explicit interruption for claimed active profiling/analysis. No automatic LangGraph checkpoint/resume or cross-job memory (Section 19.1).
- **Technical justification:** Avoid promising recovery without consistent ownership, usage and artifact reconciliation.
- **Developer impact:** D1 interruption/fencing; D2 startup/orphan cleanup; D3 interruption/new-run UX.
- **Blocking scope/open items:** Lifecycle policy blocks integration; durable resume can be explicitly deferred. Approve runner liveness/expiry/clock thresholds, fencing, uncertain launch/cleanup handling and new-run admission. Never redispatch lost-run tasks as implicit resume or allow conflicting work while old execution remains unresolved.

### ADR-020 — Retention, deletion and caching

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-020; FR-029–030, FR-035; NFR-003–004, NFR-009, NFR-012.
- **Problem:** Retained datasets/logs and response reuse can expose data or reuse stale results.
- **Options/trade-offs:** A: explicit retention/deletion, no initial response cache—simpler privacy, repeated calls. B: controlled cache—quota savings, invalidation/privacy burden. C: indefinite retention—easy debugging, unbounded exposure/storage.
- **Recommended selection:** A initially. Caching is not appropriate until safe identity, invalidation and privacy policies are proven; FR-035 is conditional, not erased.
- **Technical justification:** Establish data lifetime and secrets handling before cross-call reuse. Immutable lineage still permits policy-controlled deletion.
- **Developer impact:** D1 no unsafe reuse; D2 cleanup/redaction/deletion; D3 retained/deleted/missing messaging.
- **Blocking scope/open items:** Real-data retention/security blocks; cache can defer. Durations, deletion scope, logs/prompts, cleanup failures and confidential fixture handling remain open.

### ADR-021 — Job outcomes, duplicates and partial delivery

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-021; FR-023, FR-025, FR-028, FR-032; NFR-002, NFR-013.
- **Problem:** Duplicate submissions and optional/cancelled work can make completion/report eligibility ambiguous.
- **Options/trade-offs:** A: full approved reports or explicit unsuccessful outcome—clear gates, limited control. B: cancellation/qualified partial reports—useful for long jobs, cleanup/acceptance complexity. Duplicate handling: idempotent admission adds bookkeeping; unrestricted retries can duplicate work/quota.
- **Recommended selection:** A initially, subject to runtime review; propose payload-bound idempotency keys. Require completed current execution-valid profiling before analysis admission; propose separate persisted profiling work items sharing infrastructure primitives, rather than silently creating waiting analysis jobs. Preserve diagnostic evidence without a partial final report label.
- **Technical justification:** Keep successful publication and intended objective coverage unambiguous while preventing duplicate resource use.
- **Developer impact:** D1 lifecycle/optional-task policy; D2 idempotency and cleanup; D3 clear terminal outcomes.
- **Blocking scope/open items:** Job/API/UI integration; expected runtime, idempotency scope, cancellation deferral and optional failure acceptance need approval.

### ADR-022 — SQLite transition history, incremental polling and SSE

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-022; FR-028–029; NFR-009, NFR-013.
- **Problem:** Separate runner/API processes need reliable progress transfer without a broker; clients can disconnect, restart or duplicate events.
- **Options/trade-offs:** A: SQLite-backed persisted transition history plus incremental polling/SSE and snapshot reconciliation—reuses required local persistence and recovers API downtime, but needs bounded indexed polling/retention. B: local IPC sockets/pipes with reconciliation—lower notification latency, endpoint/security/restart complexity. C: other local messaging—potential richer delivery, additional dependencies/operations. A durable complete-replay event subsystem offers stronger history delivery but increases scope; an in-memory bus alone cannot bridge restarts/processes reliably.
- **Recommended selection:** A provisionally. Atomically persist state and monotonic non-reused event IDs; FastAPI retrieves scoped batches after a cursor and emits SSE. Read snapshot plus high-water mark consistently; deduplicate and reset stale cursors to authoritative snapshots (Section 15.1). No guaranteed indefinite complete replay and no mandatory Redis/Celery/additional infrastructure.
- **Technical justification:** Required SQLite history bridges process lifetimes and supports bounded catch-up without making notifications authoritative. API restart rebuilds readers without interrupting healthy runner work. Filtered event ID gaps are expected, not proof of loss.
- **Developer impact:** D1 supplies transactional transition semantics and safe identities; D2 owns history persistence, bounded event-reader/polling and SSE protocol; D3 owns cursor/snapshot reconciliation and duplicate-safe UI updates.
- **Blocking scope/open items:** Progress integration, not isolated calculations; team approval, schema/indexes/retention, cursor/reset vocabulary, scoped snapshot consistency, polling/batch/buffer/lock-retry bounds, heartbeat and display-latency targets. All numerical values remain unresolved. Refines DEC-022's provisional snapshot/live recommendation; does not approve its selection.

### ADR-023 — Proposed initial HTML export

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-023; FR-015, FR-023, FR-031–032; NFR-005, NFR-013; Spec §14 Phase 8 and §17.
- **Problem:** Downloadable report is required but exact format is not specified.
- **Options/trade-offs:** A: self-contained HTML—fits web delivery, limited print fidelity. B: PDF—stable sharing, pagination/rendering QA. C: DOCX—editable, added document tooling. D: multiple initially—choice, multiplied verification.
- **Recommended selection:** A initially, with safe embedded chart/assets and portability checks.
- **Technical justification:** Original specification requires export/download but does not prescribe PDF, DOCX or multiple formats; HTML is compatible. PDF/DOCX are alternatives, not identified required formats being waived. Any later approval evidence to the contrary must be reconciled.
- **Developer impact:** D1 eligible manifest/gates; D2 immutable storage/retrieval; D3 report generation, chart packaging and presentation checks.
- **Blocking scope/open items:** Reporting, not mock orchestration; team confirms format, offline assets, sanitization, accessibility and content checks.

### ADR-024 — Tests, acceptance and fair baselines

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-024; FR-019–025, FR-033–034; NFR-001–005, NFR-010, NFR-012–014.
- **Problem:** Tooling, fixture truth, thresholds and comparison protocol are unapproved.
- **Options/trade-offs:** A: manual demos only—low setup, weak repeatability. B: layered automated contracts/calculations/integration plus manual checks—meaningful evidence, harness effort. C: broad UI automation first—flow coverage, slower core feedback.
- **Recommended selection:** B; proposed pytest and frontend tools require review. Routine tests use mock LLMs; planned live checks are separate.
- **Technical justification:** Match tests to dependency acceptance, waiting/deadlock, restart ownership, async profiling, transactional progress polling, numerical/isolation/quota and publication risks, then compare baselines under documented conditions. Mermaid source review is separate from the outstanding parser/render check in Section 21.1.
- **Developer impact:** D1 control/recovery tests; D2 calculations/security/storage; D3 charts/UI/report; all agree adjudication.
- **Blocking scope/open items:** Implementation/test-tool agreement and all quality/superiority claims; fixtures, metrics, tolerances, fair budgets, reference labels and measured targets.

### ADR-025 — Reproducibility and provenance depth

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-025; FR-006, FR-020, FR-029, FR-034; NFR-004, NFR-009–010.
- **Problem:** Final outputs alone cannot explain or repeat calculations or decisions.
- **Options/trade-offs:** A: input/operation/environment/configuration identities, seeds and evidence—useful, metadata work. B: complete raw prompts/responses—richer debug, privacy/storage risk. C: outputs only—small, weak auditability.
- **Recommended selection:** A with redacted approved decision/prompt provenance, not raw confidential content.
- **Technical justification:** Reproduce Python operations and explain choices without claiming deterministic LLM output or retaining prohibited data.
- **Developer impact:** D1 decision/provider configuration; D2 input/environment versions; D3 provenance and limitations display.
- **Blocking scope/open items:** Evidence/evaluation; exact version/seeding policy, redaction, retention and numeric tolerance requirements.

### ADR-026 — Shared documentation and governance corrections

- **Status:** APPROVED — TEAM DECISION FINALIZED (2026-12-22).
- **Traceability:** DEC-026; FR-028, FR-034; NFR-006, NFR-014; Spec §§14–16; AGENTS.md collaboration rules.
- **Problem:** Stale two-person wording, escaped Markdown, phase ambiguity and GOV-001 impede reliable three-developer handoffs.
- **Options/trade-offs:** A: reviewed GitHub-accessible corrections/decisions—shared truth, review effort. B: chat-only clarification—quick, unavailable/stale for others.
- **Recommended selection:** A in a later authorized documentation change. Record actual approval evidence/version/conditions; distinguish governance Phase 3 from implementation milestones.
- **Technical justification:** Codex is optional; every developer must access architecture, decisions, interfaces, diagrams and handoffs through repository/GitHub records.
- **Developer impact:** All review roster/ownership, approval reconciliation, final diagram/demo ownership and actual implemented commands/status.
- **Blocking scope/open items:** Reliable parallel handoffs; no need to modify other documents now. GOV-001 remains a separate requirements-documentation follow-up. The architecture baseline and ADR set are recorded as approved/finalized; implementation must still satisfy the technical, contract, safety, and validation gates listed in this section. Mermaid parser/render verification remains an explicit documentation check.

## 25. Technical risks, implementation blockers and readiness

| Risk | Proposed control / remaining evidence |
|---|---|
| Plausible unsupported claims or correlated producer/auditor error | Evidence selectors, independent fixtures/recomputation, analytical and report gates |
| Stale results or approvals after replan | Immutable revisions, invalidation closure, input manifests and late-result fencing |
| Parallel quota/resource overspend | Central atomic reservations, cumulative budgets and unknown-usage accounting |
| Missing/partial files despite metadata success | Staging/registration protocol, reconciliation and integrity checks |
| ML leakage or invalid evaluation | Train-only transforms, target exclusion, approved splits/metrics and suitability checks |
| Confidential disclosure or prompt injection | No confidential external transmission, minimized approved payloads, deterministic operation authorization and redaction |
| Docker isolation assumed rather than verified | Host feasibility tests, explicit restrictions, timeout kill and cleanup evidence |
| Uneven developer workload/integration drift | D3 chart implementation ownership, estimates, named contract reviewers and fixtures |
| Local hardware/free-tier availability insufficient | Narrow approved workloads, fail admission/terminate gracefully; never buy fallback capacity |
| Governance ambiguity | Keep GOV-001 requirements-documentation follow-up separate from the finalized architecture baseline and ADR decisions |
| Legitimate waits treated as deadlock or endless polling | Distinct wait classes, Scheduler-owned bounded wake-ups, Supervisor deadline/exhaustion decisions |
| API restart interrupts healthy work or stale runner duplicates it | Persisted liveness/fencing; ownership-based reconciliation, no automatic resume and unresolved-cleanup admission block |
| Progress lost between processes or profiling dispatch duplicated | Transactional SQLite history/incremental polling, idempotent profiling requests and runner-only execution |

Critical implementation blockers:

- Reconcile the requirements document's own approval record separately; this does not reopen the approved architecture baseline or finalized ADR set.
- Use the approved architecture baseline and finalized ADR decisions as the implementation reference; resolve the remaining technical, operational, safety, and validation details below before relying on them in a working runtime.
- Confirm MVP/support matrix, retained clustering delivery, named ownership and reviewers.
- Specify and validate the dataset/operation/ML contracts, profiling-work-item schema, readiness rules, versioned envelopes, wait statuses, acceptance thresholds, revisions and transitive result/approval invalidation in accordance with the finalized ADRs.
- Set and document the still-unresolved operational numerical limits, reservations, recovery and exhaustion policy without changing the approved ADR decisions.
- Validate the approved Docker lifecycle and enforcement on existing hardware at ₹0.
- Specify and test persistence/schema/consistency, liveness/fencing/clock policy, retention, interruption-versus-API-restart behavior, uncertain launch cleanup, duplicates and optional-task semantics.
- Specify and test audit authority/coverage, report manifest/publication and the approved HTML format.
- Specify and test SQLite-history polling/SSE protocol and bounds, test tooling, fixtures, tolerances and fair evaluation protocol.
- For live calls only: select/verify exact eligible provider/model, privacy/payload policy, quota and usage accounting. Confidential transmission remains prohibited regardless of provider choice.

Outstanding documentation validation: execute Mermaid parser/render checks for all eight diagrams in an approved available environment (Section 21.1). This remains unverified, not a fabricated pass or an application runtime test. The ADR selections are finalized; operational numerical values, implementation contracts, environment feasibility, and acceptance evidence remain to be completed.

Proposed deferrals requiring confirmation: public/multi-user deployment; durable resume; cross-job memory; response caching; interactive clarification; cancellation/partial final reports; additional report formats; richer UI graph views. Clustering is retained required scope with proposed later sequencing, not erased. No safety/audit/evidence requirement may be deferred to enable unsafe real execution.

Architecture readiness: the architecture baseline and 26 ADR decisions are approved/finalized. The document is ready to guide implementation planning; runtime implementation readiness still depends on completing the technical, operational, safety, and validation work listed above. D1, D2, and D3 deliverables require integration evidence, and live-provider/Docker-isolation properties must not be claimed without verification.

Next action: use this approved baseline for implementation planning, maintain traceable D1/D2/D3 handoffs, and record implementation/test evidence as work is completed. Requirements-documentation reconciliation remains a separate governance follow-up.

## 26. Requirements traceability

The mappings below establish design coverage, not implementation, tests, or requirements-document approval. The architecture baseline and ADR decisions are approved; this traceability table does not claim that the mapped functionality has been implemented or tested. Requirements retain their original classifications in REQUIREMENTS.md. FR-006 and FR-008 are inferred; FR-025 is inferred plus explicit AGENTS.md constraint. Detailed acceptance criteria/targets remain pending confirmation. Subsequent user constraints override weaker free-first flexibility without editing PROJECT_SPEC.md.

### 26.1 Functional requirements

| Requirement | Architecture sections | Related ADRs |
|---|---|---|
| FR-001 CSV/Excel upload | 2, 7, 13, 15 | 005, 007 |
| FR-002 Safe validation | 7, 13, 16 | 003, 005–007, 013 |
| FR-003 Original storage/metadata | 7, 14 | 005, 018, 020 |
| FR-004 Profiling | 5, 7, 11–15, 19–20 | 005–008, 018–019, 021–022 |
| FR-005 Preparation | 7, 10, 12–14 | 006–007, 009 |
| FR-006 Dataset-version lineage | 10–11, 14, 18 | 009, 011, 018, 025 |
| FR-007 Objective understanding | 8–10, 17 | 010, 016–017 |
| FR-008 Ambiguity/unsupported intent | 8, 11, 19–20 | 010, 016 |
| FR-009 Task planning/dependencies | 8–10 | 009–011 |
| FR-010 Capability routing/selection | 8–10, 12 | 008, 010 |
| FR-011 Sequential prerequisites | 7–8, 10–11, 20 | 009, 011–014 |
| FR-012 Bounded parallel work | 8, 11, 13, 20 | 007, 009, 013 |
| FR-013 Statistics/distributions/outliers | 12–13, 21 | 006, 024 |
| FR-014 Relationships/trends | 12–13, 20–21 | 006, 024 |
| FR-015 Charts and explanations | 12–13, 18, 22 | 002, 006, 014, 023 |
| FR-016 ML necessity/suitability | 8, 12, 20, 23 | 010, 015 |
| FR-017 ML pipelines/comparison/evaluation | 12–13, 20–21, 23 | 006, 013, 015 |
| FR-018 Business interpretation | 12, 18, 22 | 002, 008, 014 |
| FR-019 Pydantic envelopes | 8, 11–13, 21 | 008–010, 024 |
| FR-020 Python evidence | 7, 11–14, 18, 21 | 006, 014, 018, 025 |
| FR-021 Independent auditing | 12, 18, 20–22 | 014, 024 |
| FR-022 Correction/re-audit | 9–11, 18–20 | 011–014 |
| FR-023 Report approval gate | 7, 9, 18 | 014, 021, 023 |
| FR-024 Adaptive bounded recovery | 8–11, 17, 19–20 | 011–013 |
| FR-025 Explicit exhausted/unrecoverable stop | 11, 17, 19–20 | 008, 012–013, 019, 021 |
| FR-026 Configurable provider/key | 4, 8, 17 | 004, 017 |
| FR-027 Usage/quota and bounds | 11, 17, 19–21 | 012–013, 017 |
| FR-028 REST/SSE progress | 5, 7, 11, 14–15, 19–20 | 008, 018–019, 021–022 |
| FR-029 SQLite metadata/history | 5, 7, 11, 14–15, 17, 19 | 018–022, 025 |
| FR-030 Local artifacts/reference state | 6, 11, 13–14 | 009, 018–020 |
| FR-031 Report content | 7, 18, 22 | 014, 023 |
| FR-032 Results/export retrieval | 15, 18 | 021–023 |
| FR-033 Controlled Docker calculations | 5, 12–13, 21 | 006–007, 013 |
| FR-034 Measured baselines | 21, 23 | 024–025 |
| FR-035 Conditional caching | 14, 17, 25 | 004, 020 |

### 26.2 Non-functional requirements

| Requirement | Architecture sections | Related ADRs |
|---|---|---|
| NFR-001 Performance | 5, 13, 17, 21 | 001, 007, 013, 024 |
| NFR-002 Reliability | 5, 7–11, 14–15, 19–21 | 008–009, 011–013, 018–019, 021–022 |
| NFR-003 Security | 2, 5, 13, 15–16, 21 | 003–008, 010, 020, 024 |
| NFR-004 Privacy | 1, 14, 16–17, 21 | 004, 017, 020, 025 |
| NFR-005 Correctness | 8, 11–12, 18, 21 | 006, 010, 014–016, 024 |
| NFR-006 Maintainability | 4, 6, 22–25 | 001–002, 024, 026 |
| NFR-007 Modularity | 3–6, 8–12, 17 | 002, 008–010, 017 |
| NFR-008 Bounded scalability | 5, 8, 11, 13, 17 | 003, 005, 007, 009, 013 |
| NFR-009 Observability | 7, 11, 14–15, 17–19 | 008–009, 011, 014, 018–020, 022, 025 |
| NFR-010 Reproducibility | 10–14, 18, 21 | 009, 011, 014–015, 018, 024–025 |
| NFR-011 Resource limits | 8, 13, 17, 19 | 005–007, 012–013, 015 |
| NFR-012 ₹0 expenditure | 1, 5, 13, 17, 21 | 004, 007, 012–013, 017, 020, 024 |
| NFR-013 Usability | 7, 11, 15, 18–20 | 003, 005, 016, 021–023 |
| NFR-014 Testability | 21, 23, 25 | 001, 017, 024–026 |

### 26.3 Master specification and governance coverage

| Source | Architecture coverage |
|---|---|
| Spec §§1–2 vision/goals | Sections 2–3 and 7; complete objective-to-report lifecycle |
| Spec §3 six specialists | Sections 8 and 12; separate responsibilities and execution interfaces |
| Spec §§4–7 orchestration/dynamic selection/dependencies/replanning | Sections 8–11, 19–20; control workflow separate from analytical DAG |
| Spec §8 evidence/contracts | Sections 11–14 and 18; future versioned Pydantic contracts, Python evidence |
| Spec §§9–10 stack/storage | Sections 3–6, 13–15 and 17; no stack replacement |
| Spec §11 user workflow | Sections 7, 15 and 18–20 |
| Spec §12 security/reliability | Sections 13, 16–17 and 19–21 |
| Spec §13 cost | Sections 1 and 17; subsequent mandatory ₹0 instruction is stricter and binding |
| Spec §14 implementation/reporting/presentation | Sections 6, 18 and 21–23; governance phases distinguished from implementation milestones |
| Spec §15 research/evaluation | Section 21 and D1-M9; measured dynamic/single-agent/fixed comparisons, no assumed novelty/superiority |
| Spec §16 incremental development | Sections 4, 21–25; approval, small milestones and actual validation evidence |
| Spec §17 final deliverable | Sections 7, 12 and 18; approved findings, applicable ML, audit and downloadable report |
| Requirements §6.1 diagrams/demo | Diagrams in Sections 3, 7, 9–11, 15 and 20 are draft designs; final as-built diagrams and version-labeled recorded demonstration remain future deliverables, with mock/live disclosure and ownership/format approval pending |
| AGENTS.md / CONTRIBUTING.md | Sections 1, 16, 21–25; approval gates, three-developer collaboration, small reviewed changes, secrets protection |
| Owner-reported approval versus retrieved records | GOV-001 in Section 1.2; no fabricated approvers/dates/DEC approval |
| Subsequent mandatory user constraints | Sections 1, 16–17, ADR-004/013/017/024; ₹0, mock default, no paid fallback, verified planned live access, no confidential external transmission |
| Owner-authorized proposed corrections V-01–V-06 | Sections 5, 7–12, 14–15, 18–25; bounded waits, ownership-fenced restart, SQLite progress polling, asynchronous profiling, acceptance levels and explicit outstanding Mermaid parser/render check. Authorization to include proposals is not team approval. |

### 26.4 Technical references

These explain framework/runtime behavior used in the proposal; they do not approve dependencies, versions, quotas or operational policies. Consult the selected versions again before implementation.

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api): control flow, state and reducers.
- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence): graph checkpoint/store capabilities are separate from business metadata decisions.
- [SQLite WAL](https://www.sqlite.org/wal.html): concurrency and single-writer constraints.
- [Docker resource constraints](https://docs.docker.com/engine/containers/resource_constraints/): explicit CPU/memory enforcement rather than assumed container limits.

**End state: APPROVED ARCHITECTURE BASELINE; ALL 26 ADRs FINALIZED (2026-12-22). Application implementation and runtime/deployment validation remain separate work and must be evidenced as completed.**
