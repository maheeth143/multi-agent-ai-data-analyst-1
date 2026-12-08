# Autonomous Multi-Agent AI Data Analyst — Draft Requirements

**Status: DRAFT — PENDING TEAM REVIEW**

**Approval state:** The user has authorized proceeding to architecture proposals and has imposed the mandatory ₹0 additional-expenditure constraint recorded below. Detailed requirements, inferred requirements, MVP priorities, acceptance criteria, operational numerical limits, developer assignments, and unresolved decision proposals remain pending approval. The ₹0 constraint is binding, not a provisional preference. This document does not authorize application development.

**Implementation state:** Documentation only. No application, tests, or build tooling are claimed as implemented. No measured analytical, performance, or comparative results are available.

## 1. Authority, interpretation, and review conventions

- [PROJECT_SPEC.md](PROJECT_SPEC.md) is the primary source of truth. Section references such as “Spec §4” refer to its numbered sections.
- [AGENTS.md](AGENTS.md) supplies repository constraints, approval gates, collaboration rules, and supplemental requirements.
- [README.md](README.md) provides orientation; [CONTRIBUTING.md](CONTRIBUTING.md) provides collaboration guidance, with known stale two-developer wording.
- This draft records requirements and decision questions. It does not define database tables, endpoint shapes, Pydantic classes, LangGraph topology, deployment configuration, or detailed implementation design.
- **E — Explicit:** directly required by PROJECT_SPEC.md. **I — Inferred:** supports explicit behavior but is not directly specified and needs approval. **P — Proposed:** recommended scope, policy, criterion, or ownership. **A — AGENTS constraint:** supplemental repository requirement. **U — User constraint:** explicit subsequent user instruction; the mandatory zero-additional-cost instruction dated 2026-12-08 takes precedence over the specification's weaker free-first preference.
- Every acceptance criterion, priority, ownership assignment, and selected decision option below is a **proposal**, even where the underlying requirement is explicit.
- **M/S/C:** proposed Must/Should/Could priority for the first demonstrable MVP. A deferred explicit requirement remains part of the full project unless the team approves a specification change.
- **D1:** Developer 1, whose AI/orchestration scope is supplied by the user. **D2\*/D3\*:** proposed allocations, not approved assignments. “Shared” denotes work requiring coordinated interfaces, not undefined ownership.
- Dependencies in the functional catalog are capability prerequisites, not an instruction to execute every specialist in a fixed sequence.
- DEC options remain **PROPOSED — PENDING TEAM APPROVAL**, except that mandatory user constraints cannot be treated as optional alternatives. In particular, DEC-017 must obey the binding ₹0 expenditure and paid-service restrictions; exact provider selection remains unresolved.

## 2. Project overview and problem statement

The Autonomous Multi-Agent AI Data Analyst is a local analytics platform intended to work like a virtual data analytics department. A user uploads a CSV or Excel dataset and states an analytical objective in natural language. The system inspects data, chooses relevant analytical work, coordinates specialists, performs calculations through Python, verifies evidence, and produces an understandable report.

The problem is the coordination of data preparation, analysis, modeling when appropriate, interpretation, and verification. The central requirement is objective-aware dynamic orchestration rather than a fixed sequence that invokes all specialists for every dataset. The project also serves as an educational and demonstrable AIML engineering project. Sources: Spec §§1–2, 5, 15–17.

### 2.1 Objectives

1. Accept CSV/Excel datasets and natural-language objectives.
2. Inspect quality, prepare data, and disclose analytical limitations.
3. Generate tasks and explicit dependencies from the objective and dataset profile.
4. Select, skip, repeat, or reassign specialists when justified by evidence.
5. Execute dependent work sequentially and independent work concurrently within approved limits.
6. Produce relevant EDA, charts, and business interpretation.
7. Assess ML suitability; prepare features, train, compare, and evaluate models when justified.
8. Ground calculations in Python outputs and claims in traceable evidence.
9. Audit results, correct rejected work, and replan within approved budgets.
10. Expose progress and retain execution, audit, usage, and artifact records.
11. Generate an approved, downloadable analytical report.
12. Evaluate measured correctness, completion, selection, audit effectiveness, runtime, tokens, and estimated cost against single-agent and fixed-workflow baselines.

These objectives are explicit in Spec §§1–8, 10–15, 17. They do not establish superiority over the baselines before controlled evaluation.

### 2.2 Users, inputs, and outputs

**Explicit user:** a person uploading a dataset and requesting analysis. Specific business personas, expertise, accessibility needs, and domain-specific requirements are unresolved. Developers and project evaluators are additional stakeholders, not automatically production user roles.

**Inputs:** uploaded dataset, natural-language objective, configured provider credential, approved operation/resource policies, intermediate results, and audit feedback.

**Outputs:** validation result, profile, preprocessing information, plan and task progress, EDA findings, relevant charts, applicable ML results, business insights, audit results, evidence-backed recommendations, limitations, and downloadable report. Dataset/model downloads beyond the report are not established requirements.

### 2.3 Expected lifecycle

Validate and store the upload; profile the dataset; interpret the objective; plan tasks; route to capabilities; execute ready tasks; record evidence and usage; supervise and adapt; audit; correct and re-audit where necessary; authorize reporting; display and export approved results.

This is a lifecycle description, not a fixed agent chain. Data preprocessing must complete before dependent EDA/ML. EDA and ML may overlap only when actually independent. Relevant outputs must be audited before final report generation. Sources: Spec §§4–8, 11.

### 2.4 Boundaries and unapproved assumptions

**Explicit initial boundary:** a working local prototype. Spec §13 originally permits minimal or zero service cost; the user's mandatory instruction dated 2026-12-08 strengthens this to **zero additional monetary expenditure (₹0)**. Six distinct specialist responsibilities; controlled Docker-isolated Python execution; metadata in SQLite and files locally.

**Proposed boundary:** trusted local single-user operation, limited approved analytical operations, no durable resume initially, and one report format. These are proposals under DEC-001, DEC-003, DEC-019, and DEC-023, not existing explicit requirements.

No requirement is established for external data connectors, streaming, enterprise accounts, production multi-tenancy, cross-job conversational memory, deep learning, unrestricted AutoML, or arbitrary generated-code execution. Spec §§9, 13–14 list paid APIs, cloud deployment, managed databases, PostgreSQL, and object storage as future options. This is not permission to incur charges: the subsequent user constraint requires local infrastructure and prohibits paid services unless all three developers explicitly approve a future exception. No such exception is currently approved.

## 3. Explicit technology constraints

| Area | Specified constraint | Source / qualification |
|---|---|---|
| Frontend | React, Vite, HTML, CSS, JavaScript | Spec §9; replacing this stack needs an explicit change |
| Backend | Python, FastAPI, Pydantic | Spec §9 |
| Orchestration | LangGraph; LangChain Core where useful | Spec §9; Core is conditional, not a required extra layer |
| Analytics | Pandas, NumPy, SciPy, Statsmodels | Spec §§8–9 |
| ML | Scikit-learn | Spec §§8–9 |
| Visualization | Plotly, Matplotlib, Seaborn | Spec §9; per-chart library selection remains open |
| Metadata | SQLite initially, accessed through SQLAlchemy | Spec §§9–10 |
| Files | Local original/cleaned datasets, charts, applicable models, exported reports | Spec §10 |
| Execution | Docker-isolated Python; controlled approved operations | Spec §§9, 12 |
| Prohibited execution | No arbitrary LLM-generated code inside FastAPI | Spec §9; this is not an optional MVP deferral |
| Communication | REST and SSE live progress | Spec §§9, 11 |
| LLM | Start with an eligible free-tier cloud API; configurable provider abstraction | Spec §9; Gemini is an example only, not an approved provider |
| Credential/cost | One configured provider-layer API key; environment variables; ₹0 additional expenditure; only eligible free-tier APIs and free/open-source libraries | Spec §§12–13, strengthened by mandatory user constraint dated 2026-12-08 |

### 3.1 Mandatory project constraint — zero additional expenditure (₹0)

Source: explicit user instruction dated 2026-12-08. This is binding even while other parts of this document remain draft.

- The project must operate with **zero additional monetary expenditure (₹0)**. Free-first is not sufficient.
- Use only eligible free-tier LLM APIs, free and open-source libraries, and locally hosted infrastructure. The permitted external service exception is the eligible free-tier LLM API; it does not authorize hosted application infrastructure or paid cloud services.
- Gemini API free tier is a candidate only. Verify current eligibility, quotas, privacy terms, and no-charge operation before selecting any provider. Neither Gemini nor any exact model is approved by this document.
- Do not enable paid billing, paid API fallbacks, paid subscriptions, or paid cloud services. A configurable provider abstraction must not introduce an automatic paid fallback.
- Bound API requests, retries, concurrency, and tokens; track usage and manage free-tier quotas. When a free-tier limit is exhausted, stop gracefully with an explicit quota-exhaustion outcome and preserved diagnostic evidence. Do not upgrade, purchase capacity, or switch to a paid service.
- Use mock LLM providers for routine development and automated testing to conserve live quotas. Routine development includes local iteration, debugging, and demonstrations of component behavior with simulated responses; it must not require live API access. Deliberately planned free-tier API integration checks are separate from routine development and automated testing and must respect verified provider eligibility, approved privacy policies, available free-tier quotas, and the mandatory ₹0 additional-expenditure budget.
- Any future paid service requires **explicit approval from all three developers** before billing, subscription, fallback, or service activation. This is a future change-control gate, not a present exception to ₹0 operation.
- Operational numerical limits remain unresolved; the monetary limit is explicitly ₹0.

LLMs plan, coordinate, and interpret; Python performs calculations. Dataset contents are untrusted and must not override system instructions. Additional libraries/services require explanation of purpose, alternatives, and cost before approval. No dependency versions or additions are approved by this draft.

## 4. Functional requirements

Each row provides its description, source, proposed priority/owner, dependencies, proposed acceptance criteria, and open decision references. All criteria require approved fixtures and policies before execution. No test outcomes are claimed.

### 4.1 Dataset intake and preparation

| ID / origin | Requirement and source | Priority / owner proposal | Dependencies | Proposed acceptance criteria | Open decisions |
|---|---|---|---|---|---|
| FR-001 · E | Accept CSV and Excel uploads. Spec §§1, 9, 11, 14. | M · D2*, D3* UI | FR-002 | Approved valid CSV/Excel fixtures upload successfully and receive dataset references. | DEC-005 |
| FR-002 · E | Validate upload type/size and safely handle files. Spec §§11–12; path validation also A. | M · D2* | Approved upload/security policy | Approved valid fixtures pass; disallowed, oversized, malformed, and unsafe-path cases fail with understandable errors. | DEC-005, DEC-007, DEC-013 |
| FR-003 · E | Store originals locally and create dataset metadata. Spec §§10, 14. | M · D2* | FR-001–002 | Accepted uploads have a retrievable original and matching record; storage failure is explicit. | DEC-018, DEC-020 |
| FR-004 · E | Profile types, missing values, duplicates, and quality issues. Spec §§3, 11, 14. | M · D2*, D1 integration | FR-003, FR-033 | Profile values match approved Python reference results; quality findings are available to planning. | DEC-005–006 |
| FR-005 · E | Clean/preprocess data for dependent analyses. Spec §§3, 6–7. | M · D2*, D1 integration | FR-004, FR-033 | Approved transformations produce a usable output reference and disclose changes, unresolved issues, and warnings. | DEC-006 |
| FR-006 · I | Trace each result to the dataset version actually used. Inferred from Spec §§6, 8, 10. | M · D1 + D2* | FR-003, FR-005, FR-030 | Results identify their input version; relevant preprocessing changes do not silently reuse stale results. | DEC-009, DEC-011, DEC-018 |

### 4.2 Objective understanding and orchestration

| ID / origin | Requirement and source | Priority / owner proposal | Dependencies | Proposed acceptance criteria | Open decisions |
|---|---|---|---|---|---|
| FR-007 · E | Interpret the natural-language objective using dataset profile. Spec §§1–2, 4, 11. | M · D1 | FR-004, FR-026 | Approved objective fixtures yield structured intent consistent with the request and available data. | DEC-010, DEC-016–017 |
| FR-008 · I | Detect essential ambiguity or unsupported intent without inventing missing meaning. Inferred from Spec §§4, 7–8. | M · D1, D3* presentation | FR-007 | Missing targets/columns and unsupported objectives produce an actionable stop initially; interactive clarification remains deferred. | DEC-016 |
| FR-009 · E | Planner creates tasks/dependencies, using a DAG when appropriate. Spec §§4, 6. | M · D1 | FR-007, FR-019 | Plans express prerequisites; invalid task references and unschedulable dependency cycles are rejected. | DEC-009–011 |
| FR-010 · E | Route by capabilities, objective, and data; support justified skip/repeat/reassignment. Spec §§4–5. | M · D1 | FR-009, approved capability contract | Contrasting objectives produce justified selections; non-ML analysis does not invoke ML automatically. | DEC-008, DEC-010 |
| FR-011 · E | Schedule dependent tasks in the required order. Spec §§4, 6. | M · D1 | FR-009–010, FR-019 | Dependent EDA/ML cannot start before required preprocessing succeeds; unmet/failed prerequisites are handled explicitly. | DEC-009, DEC-011–013 |
| FR-012 · E | Execute independent tasks concurrently within limits. Spec §§4, 6, 12–13. | M · D1 + D2* | FR-011, approved limits | Independent fixture tasks overlap when permitted; dependent tasks do not; approved concurrency is never exceeded. | DEC-007, DEC-013 |

### 4.3 Specialists

| ID / origin | Requirement and source | Priority / owner proposal | Dependencies | Proposed acceptance criteria | Open decisions |
|---|---|---|---|---|---|
| FR-013 · E | Compute descriptive statistics, numerical/categorical distributions, and outliers. Spec §3. | M · D2*, D1 integration | FR-005, FR-020, FR-033 | Values match reference calculations; unsuitable operations generate limitations rather than invented results. | DEC-006, DEC-024 |
| FR-014 · E | Analyze relationships, correlations, patterns, and trends. Spec §3. | M · D2*, D1 integration | FR-005, FR-020, FR-033 | Methods fit supported data types; findings cite computed results and relevant limitations. | DEC-006, DEC-024 |
| FR-015 · E | Select charts, explain findings, and save artifacts. Spec §3. | M · D3*, D2* execution integration | Relevant results, FR-030, FR-033 | Each chart maps to underlying data/results, includes an explanation, and is retrievable. | DEC-006, DEC-014, DEC-023 |
| FR-016 · E | Assess ML necessity/suitability and classify classification/regression/clustering. Spec §§3, 5, 7. | M · D1 screening, D2* specialist | FR-004, FR-007, FR-019 | Suitable fixtures are classified correctly; unsuitable cases provide reasons without forced training. | DEC-010, DEC-015 |
| FR-017 · E | Prepare features/targets, select/train/compare/evaluate models, explain metrics and limitations. Spec §3. | M · D2* | FR-005, FR-016, FR-020, FR-033 | Approved ML cases produce execution-backed comparisons under agreed evaluation/leakage policies and disclose limitations. | DEC-013, DEC-015 |
| FR-018 · E | Interpret findings into objective-related insights, risks, opportunities, and recommendations. Spec §3. | M · D3* interpretation integration, D1 coordination | Relevant findings, FR-020 | Recommendations cite supporting findings; assumptions and uncertain interpretation are disclosed and audited. | DEC-008, DEC-014 |

### 4.4 Contracts, evidence, auditing, and recovery

| ID / origin | Requirement and source | Priority / owner proposal | Dependencies | Proposed acceptance criteria | Open decisions |
|---|---|---|---|---|---|
| FR-019 · E | Validate agent inputs/outputs with Pydantic; outputs include task ID, agent name, status, findings, metrics, evidence/artifact references, warnings, errors. Spec §8. | M · D1, all producers/consumers | Approved contracts | Conforming messages pass; invalid/missing required fields fail validation and cannot become successful results. | DEC-008 |
| FR-020 · E | Ground calculations and claims in Python execution evidence. Spec §§3, 8. | M · D1 + D2*, all specialists | FR-019, FR-033 | Numerical findings have resolvable evidence; unsupported values/claims are rejected by agreed verification. | DEC-014, DEC-018, DEC-025 |
| FR-021 · E | Audit numbers, conclusions, charts, and ML evaluation; accept/reject results. Spec §3. | M · D1 audit integration, D2* verification, D3* review fixtures | FR-019–020, relevant results | Approved seeded errors are detected; decisions identify evidence and affected results. | DEC-014, DEC-024 |
| FR-022 · E | Send audit feedback for correction/rerun and re-audit. Spec §§3–4, 7, 11. | M · D1 | FR-021, FR-024 | Rejection triggers approved correction; invalidated dependents are addressed before re-approval. | DEC-011–014 |
| FR-023 · E | Gate report generation on relevant audit checks and Manager/Supervisor approval. Spec §§4, 6, 11. | M · D1 + D3* report integration | FR-021–022 | Required rejections or missing approval block final analytical report generation. | DEC-014, DEC-021, DEC-023 |
| FR-024 · E | Retry/replan for justified failures, findings, poor models, or unsuitable data; handle timeouts/rate limits. Spec §§4, 7, 12–13. | M · D1, D2* execution | FR-019, FR-026, approved policies | Injected recoverable failures use approved actions; retries/replans/API calls remain within budgets. | DEC-011–013 |
| FR-025 · I + A | Terminate exhausted/unrecoverable workflows with explicit details. Inferred from bounded execution in Spec §§7, 12–13; explicit in AGENTS.md. | M · D1 + D2* | FR-024, FR-029 | Exhaustion reaches an agreed terminal state, records reasons, and stops further automatic work. | DEC-008, DEC-012–013, DEC-021 |

### 4.5 Platform, progress, storage, reporting, and evaluation

| ID / origin | Requirement and source | Priority / owner proposal | Dependencies | Proposed acceptance criteria | Open decisions |
|---|---|---|---|---|---|
| FR-026 · E | Configurable LLM abstraction using one provider-layer key. Spec §§9, 13. | M · D1, D2* configuration | Approved provider/privacy policy | Agents use common provider boundary; credentials use environment configuration; provider specifics stay behind the boundary. | DEC-004, DEC-017 |
| FR-027 · E + U | Track tokens and bound requests, throttling, retries, execution time, and concurrency; manage free-tier quotas under the mandatory ₹0 constraint. Spec §§12–13; user instruction 2026-12-08. | M · D1 + D2* | FR-026, FR-029 | Usage is recorded; free-tier exhaustion terminates gracefully with explicit reasons and no paid fallback; unavailable usage is marked, not fabricated, and quota enforcement must not depend on assumed unlimited capacity. | DEC-012–013, DEC-017 |
| FR-028 · E | Expose and display task/agent progress via REST/SSE. Spec §§9, 11. | M · D1 events, D2* API, D3* UI | FR-019, FR-029 | Displayed identities/statuses match authoritative records, including terminal outcomes and approved reconnect behavior. | DEC-008, DEC-021–022 |
| FR-029 · E | Persist dataset/job/task metadata, executions, results, artifacts, audits, usage/statistics, report metadata in SQLite/SQLAlchemy. Spec §§9–10. | M · D2*, D1 consumer | Approved persistence contract | A job can be traced through linked metadata, attempts, results, audits, artifacts, and usage. | DEC-018–020, DEC-025 |
| FR-030 · E | Store original/cleaned data, charts, applicable models, reports locally; state holds references/metadata, not large datasets. Spec §10. | M · D2*, D1 consumer | FR-003, approved artifact contract | References resolve to permitted files; workflow state excludes large datasets; missing artifacts are explicit. | DEC-009, DEC-018–020 |
| FR-031 · E | Generate a report with methodology, findings, charts, applicable metrics, limitations, recommendations, and audit results. Spec §§14, 17. | M · D3*, D1 gate | FR-018, FR-023, FR-030 | Approved jobs produce reports covering the objective, performed methods, evidence, applicable outputs, audit outcomes, and limitations. | DEC-014, DEC-023 |
| FR-032 · E | Display results/charts/applicable metrics/recommendations and download the report. Spec §§11, 14, 17. | M · D3*, D2* retrieval | FR-015, FR-031 | Approved results are viewable and the agreed export downloads; absent optional results are explained. | DEC-021–023 |
| FR-033 · E | Run approved operations in Docker-isolated Python, not arbitrary generated code in FastAPI. Spec §§8–9, 12. | M · D2*, D1 tool boundary | Approved operation/isolation policies | Approved operations run under limits; unapproved operations fail; timeout/resource violations return structured errors. | DEC-006–007, DEC-013 |
| FR-034 · E | Compare dynamic behavior with single-agent/fixed baselines using measured correctness, completion, selection, audit, runtime, tokens, cost. Spec §§14–15. | S for initial MVP; required final project · Shared | Working baselines, approved protocol | Controlled cases yield actual measurements with conditions/limitations and no untested superiority claims. | DEC-024–025 |
| FR-035 · E, conditional | Cache where appropriate. Spec §13. | C · D1 + D2* | FR-026, cache/privacy policy if adopted | If used, only approved matching inputs/configuration reuse results; relevant changes invalidate reuse. Initial deferral explains why caching is not appropriate yet. | DEC-004, DEC-020 |

## 5. Non-functional requirements

All verification methods are proposals. No operational numerical target is implied by words such as practical, reliable, or responsive. Operational numerical limits remain unresolved; the monetary limit is explicitly ₹0.

| ID / area | Requirement and origin/source | Proposed verification | Unresolved decisions |
|---|---|---|---|
| NFR-001 Performance | Practical local stage/job latency under execution bounds. Limits E: Spec §§12–13; responsiveness targets P. | Measure validation, profiling, planning, execution, progress, report, and total latency on stated hardware/workloads. | DEC-001, DEC-013, DEC-024 |
| NFR-002 Reliability | Bounded recovery for failures/timeouts/rate limits. E: Spec §§4, 7, 12. | Inject provider, worker, task, and storage failures; verify recovery/terminal outcomes. | DEC-012–013, DEC-019, DEC-021 |
| NFR-003 Security | Safe files, restricted isolation/packages/network/resources, secrets protection, dataset prompt-injection defense. E: Spec §§9, 12; path/credential restrictions A. | Exercise unsafe paths, disguised/malformed files, malicious cell instructions, unapproved operations, and restricted worker actions. | DEC-003, DEC-005–007, DEC-013 |
| NFR-004 Privacy | Review provider terms and protect sensitive data. E: Spec §12; detailed payload/log/retention policy P. | Inspect outbound payloads and logs against approved data policy; verify redaction/exclusions. | DEC-004, DEC-017, DEC-020 |
| NFR-005 Correctness | Python-backed values and evidence-supported methods/claims. E: Spec §§3, 8, 15. | Compare trusted fixture calculations and seed incorrect claims/charts/metrics for audit. | DEC-006, DEC-014–015, DEC-024 |
| NFR-006 Maintainability | Small understandable increments, consistent structure, documented connections. E: Spec §16; reviews/docs A. | Review component purpose, interfaces, actual commands, and phase validation evidence. | DEC-002, DEC-024, DEC-026 |
| NFR-007 Modularity | Distinct orchestration roles, specialists, provider boundary. E: Spec §§3–4, 9. | Exercise components through contracts; verify provider changes do not require specialist rewrites. | DEC-002, DEC-008–010, DEC-017 |
| NFR-008 Scalability | Bounded parallel local execution. E: Spec §§6, 9, 13; capacity envelope P. | Increase approved data size/task concurrency; verify limits and readable overload behavior. | DEC-003, DEC-005, DEC-013 |
| NFR-009 Observability | Recorded executions/audits/usage/timing and visible progress. E: Spec §§4, 9–11, 13. | Trace displayed job through tasks, attempts, results, artifacts, audits, and usage. | DEC-008, DEC-018, DEC-020, DEC-022 |
| NFR-010 Reproducibility | Evidence for repeatable evaluation. E: Spec §§8, 15; detailed provenance I/P. | Repeat approved calculations with recorded inputs/settings; compare within approved tolerances and disclose LLM variability. | DEC-018, DEC-024–025 |
| NFR-011 Resource limits | Bound uploads/data, CPU/memory/time/packages/network, retries/API calls/concurrency. E: Spec §§6–7, 12–13. | Deliberately reach approved limits; verify enforcement, cleanup, reasons, and termination. | DEC-005, DEC-007, DEC-012–013 |
| NFR-012 Zero additional cost | Mandatory ₹0 additional monetary expenditure; only eligible free-tier LLM APIs, free/open-source libraries, and local infrastructure. No paid billing, API fallback, subscription, or cloud service. Track tokens, bound API use, manage quotas, and terminate gracefully on free-tier exhaustion. Routine development and automated testing must use mock LLM providers. Future paid services require explicit approval from all three developers. E: Spec §§9, 13, strengthened by U: 2026-12-08 and the approved mock-development correction. | Verify no-charge configuration/eligibility and absence of paid fallbacks; record job/attempt token/request usage; simulate quota exhaustion with mocks and verify graceful termination without billing or paid calls. Routine development and automated testing must not require live API access. Deliberately planned free-tier API integration checks must respect provider eligibility, approved privacy policies, available free-tier quotas, and ₹0 expenditure. Mark unavailable usage honestly and enforce conservative bounds. | DEC-013, DEC-017, DEC-020, DEC-024 |
| NFR-013 Usability | Understandable upload/objective/progress/results journey. E: Spec §11; detailed usability/accessibility criteria P. | Walk through normal, invalid-input, ML-skip, ambiguity, failure, and audit-recovery journeys. | DEC-003, DEC-016, DEC-021–024 |
| NFR-014 Testability | Validate phases and evaluate actual behavior. E: Spec §§14–16; test areas/tool agreement A; routine development and automated testing use mock LLM providers U: 2026-12-08 and the approved correction. | Check contracts, calculations, dependencies, retries, isolation, audits, and end-to-end cases using mock LLM providers for routine development and automated testing. Separately identify deliberately planned free-tier API integration checks and verify provider eligibility, privacy-policy compliance, quota availability, and ₹0 expenditure before live calls. | DEC-024–025 |

### 5.1 Measurable limits requiring approval

| Approval item | Required definition; no value approved |
|---|---|
| Dataset envelope | Extensions, encodings/dialects, worksheet behavior, file size, rows, columns, supported types |
| Performance | Hardware/workload matrix; stage/total latency thresholds and measurement method |
| Worker limits | CPU, memory, task runtime, package availability, network/filesystem permissions |
| Job budgets | Total runtime, attempts, replans, API calls, model comparison work, cleanup behavior |
| Concurrency | Active jobs, active tasks, worker capacity, provider request concurrency |
| Usage/quota | Monetary constraint is fixed at ₹0 additional expenditure. Token/request limits, free-tier quota accounting, throttling/backoff, conservative unknown-usage handling, and quota-exhaustion behavior need operational values; these cannot authorize paid usage. |
| Correctness | Reference fixtures, numeric tolerances, audit detection criteria, model evaluation rules |
| Progress | Acceptable state-to-display delay, snapshot/reconnect consistency |
| Storage | Retention/deletion, artifact capacity, missing-file and storage-exhaustion behavior |

## 6. Proposed MVP and exclusions

### Must have

CSV/approved Excel upload and validation; local storage/profile; controlled disclosed preprocessing; objective interpretation; distinct Manager responsibilities; dynamic selection/dependencies; bounded parallelism; all six specialist responsibilities; small approved analytics catalog; EDA/charts/business interpretation; conditional ML; Pydantic contracts and evidence; audit/correction/re-audit/report gates; bounded failure handling; Docker isolation; configurable provider; SQLite records/local artifacts; REST/SSE UI; one report export; meaningful correctness/security/recovery checks.

These form a narrow complete lifecycle. DEC-015 provisionally proposes controlled classification, regression, and clustering coverage, subject to workload estimation. Any reduction must explicitly record deferred scope rather than imply the full specification has been satisfied.

### Should have

Broader representative fixtures, preprocessing/chart coverage, and controlled model comparisons; detailed per-stage timing/usage; comparative baseline experiments. Baseline evaluation may follow first integration but remains required for final project claims.

### Could have

Safe caching if justified; additional report formats; a dependency graph view; interpreted-objective confirmation. The latter two are proposed improvements, not explicit requirements.

### Proposed exclusions

Paid billing, paid API fallbacks, paid subscriptions, and paid cloud services are prohibited by the mandatory ₹0 constraint, not merely deferred MVP preferences. Any future paid-service exception needs explicit approval from all three developers. Other proposed exclusions: public multi-user deployment; managed databases, PostgreSQL/object storage; external connectors/streaming; enterprise accounts/tenancy; deep learning/unrestricted AutoML; cross-job memory; durable checkpoint/resume initially; interactive clarification initially; cancellation and partial final reports initially, subject to expected runtime review.

Reasons: protect a complete dynamic, verifiable local lifecycle from unrelated platform scope. These exclusions do not authorize weakened isolation, missing audits, or fabricated results. Future upgrades remain separate proposals.

### 6.1 Final-project documentation and presentation deliverables

These deliverables are explicitly required by PROJECT_SPEC.md §14, Phase 10. They are separate from application functional requirements and do not add or renumber FR-001–FR-035. Their acceptance evidence is proposed; neither deliverable is claimed as completed. They belong to final-project delivery, rather than prerequisites for the first integrated MVP.

| Deliverable | Classification / source | Proposed acceptance evidence |
|---|---|---|
| Architecture diagrams | Explicit final-project documentation deliverable; Spec §14, Phase 10, “Create architecture diagrams.” | Versioned diagrams accessible to all three developers, identifying component responsibilities, dynamic orchestration, data/evidence flow, execution-isolation and storage boundaries. A review record confirms consistency with the approved architecture and actual implementation; planned components are labeled. Diagram format and detailed ownership remain open. |
| Recorded project demonstration | Explicit final-project presentation deliverable; Spec §14, Phase 10, “Record a project demonstration.” | An accessible recording identifies the demonstrated version and shows dataset upload, objective entry, dynamic agent/task activity, relevant results, audit outcome, and report retrieval. It identifies limitations and any mock responses; it does not present simulated calculations, model scores, or provider behavior as live measured results. Any live API calls are deliberately planned and comply with eligibility, privacy, free-tier quotas, and ₹0 expenditure. Final recording scope, format, and ownership remain open. |

Producing these artifacts does not authorize publishing, deployment, paid recording/hosting tools, or unapproved architecture decisions. Use existing local resources and approved free/open-source tooling under the ₹0 constraint.

## 7. Use cases and failure scenarios

| ID | Scenario / flow | Proposed observable outcome | Traceability |
|---|---|---|---|
| UC-01 | Valid sales-performance request: upload/profile/plan/EDA/charts/interpret/audit/report | Relevant evidence-backed report; ML skipped when unnecessary | FR-001–015, FR-018–023, FR-028–033 |
| UC-02 | Suitable predictive objective | Appropriate training/comparison/evaluation and audited limitations | FR-016–017, FR-020–023 |
| UC-03 | Customer segmentation objective | Supported clustering and defensible segment interpretation, no invented target | FR-007, FR-010, FR-016–018 |
| UC-04 | Invalid/disallowed/oversized/malformed/unsafe upload | Clear rejection; invalid dataset does not begin analysis | FR-001–003 |
| UC-05 | Missingness, duplicates, or bad types | Approved cleaning; adaptation or explicit unusable outcome; disclosed changes | FR-004–006, FR-024–025 |
| UC-06 | Essential objective ambiguity or missing column | Actionable stop initially; no silent invented meaning | FR-007–008; DEC-016 |
| UC-07 | Unsuitable ML target/data | Explain refusal; approved alternate analysis or explicit unsuccessful outcome | FR-016, FR-024–025 |
| UC-08 | Agent failure, worker timeout/resource violation | Classified error; bounded retry/replan if permitted; dependents controlled | FR-011, FR-024–025, FR-033 |
| UC-09 | Provider rate limit/timeout/unavailability/invalid structured output | Bounded recovery, recorded attempts/usage, explicit exhaustion | FR-019, FR-024–027 |
| UC-10 | Audit rejects chart, metric, or claim | Correct affected work, address invalidated dependents, re-audit; report blocked meanwhile | FR-020–024 |
| UC-11 | Retry/replan/API/runtime budget exhausted | Terminal outcome and diagnostic evidence; no further automatic work | FR-025, FR-027, FR-029 |
| UC-12 | Progress viewing, reconnect, report retrieval | State-consistent display; approved results and export retrievable | FR-028–032; DEC-022–023 |
| UC-13 · P | Backend/worker interruption or restart | Mark interrupted work explicitly; no automatic durable resume initially | DEC-019; NFR-002 |
| UC-14 · P | Storage failure, missing artifact, duplicate request | No false success or wrong artifact; agreed consistency/error policy applies | DEC-018, DEC-021 |

Cancellation, partial results, duplicate-submission semantics, worker cleanup, interrupted writes, and storage exhaustion need precise approved behavior. Scenario descriptions are acceptance proposals, not implemented workflows.

## 8. Cross-cutting acceptance proposal

1. Approved CSV/Excel fixtures reach valid profiles; negative fixtures fail safely.
2. Recorded transformations and dataset identity make results traceable to actual inputs.
3. Contrasting objectives demonstrate different justified agent selections and conditional ML refusal.
4. Dependent tasks never start before prerequisites; independent tasks can overlap within limits.
5. Invalid messages/plans cannot be accepted as successful executions.
6. Numerical/chart/model values match approved Python evidence and tolerances.
7. Seeded unsupported claims and incorrect results exercise audit rejection and correction.
8. Required rejection or missing approval blocks final reporting.
9. Injected provider/worker failures follow approved bounded recovery and terminal outcomes. Mocked free-tier quota exhaustion terminates gracefully, records the reason, and makes no paid fallback calls.
10. Isolation checks demonstrate approved operation and resource/network/filesystem restrictions.
11. Progress, persistence, artifacts, and final UI refer to the same job/task/result versions.
12. Export contains performed methodology, evidence-backed findings, applicable metrics, limitations, recommendations, and audit results.
13. Measured evaluation uses documented fixtures, comparable baseline conditions, and disclosed limitations; no superiority claim precedes evidence. Routine development and automated testing must use mock LLM providers and do not consume live quotas. Mock-based measurements are labeled as such and cannot establish live-provider quality or latency.
14. Configuration and dependency/service review demonstrate ₹0 additional expenditure, eligible free-tier access, free/open-source libraries, local infrastructure, and no enabled paid billing/subscription/fallback. Deliberately planned free-tier API integration checks are distinct from routine development and automated testing and must respect provider eligibility, approved privacy policies, available free-tier quotas, and the mandatory ₹0 budget.

Test tooling, fixtures, thresholds, and detailed expected results require DEC-024 approval. No test commands are currently configured or prescribed by this draft.

## 9. Proposed three-developer responsibility allocation

DEC-002 proposes a hybrid allocation: stable platform owners with specialist work redistributed after workload estimation. D1's stated scope is established by the user; detailed deliverables and all D2/D3 assignments below remain proposals.

| Developer | Proposed primary ownership | Integration obligations |
|---|---|---|
| D1 — AI/orchestration | Manager; Planner/Router/Scheduler/Supervisor; LangGraph; shared state; Pydantic contracts; provider abstraction; conditional selection; recovery; audit integration | Specialist contracts, events, persistence records, report eligibility, orchestration evaluation |
| D2* — Backend/execution/data | FastAPI; uploads/profiling/preprocessing; SQLite/SQLAlchemy; local storage; Docker workers; operation catalog; Data Engineer/EDA/ML computational implementations | Structured evidence/errors, verification operations, resource enforcement, job/API integration |
| D3* — Frontend/visualization/reporting | React/Vite; objective/upload/progress/results UI; Visualization Specialist; Business Analyst interpretation integration; report/export | Safe explanations, evidence-linked charts/reports, UI lifecycle/reconnect, presentation checks |

Quality Auditor responsibility remains distinct: D1 proposes audit contracts/coordination/gates; D2 supplies deterministic verification; D3 contributes independent fixtures and report/presentation checks. This is not a decision to create separate services or to require human approval for every job. All developers agree audit policy and review seeded-error evidence.

D2's proposed workload is substantial. Named implementation leads and reviewers must be agreed for every specialist and shared interface before overlapping work. Logical agent responsibilities must remain distinct even if one developer implements several.

## 10. Developer 1 detail

### 10.1 Components and responsibilities

| Component | D1 responsibility | Requirement references |
|---|---|---|
| AI Manager | Coordinate objective/profile/plan/execution/recovery/report eligibility | FR-007–012, FR-022–025 |
| Planner | Decompose tasks and validate prerequisites | FR-009 |
| Router | Capability-based selection and reasons; preliminary ML screening | FR-010, FR-016 |
| Scheduler | Ready-task execution, dependencies, concurrency, bounded attempts | FR-011–012, FR-024, FR-027 |
| Supervisor | Evaluate outcomes, initiate replanning, process audit feedback, authorize eligibility | FR-022–025 |
| LangGraph integration | Realize approved dynamic behavior without prescribing topology here | FR-009–012, FR-024 |
| Shared workflow state | Reference/metadata contract and approved lifecycle | FR-006, FR-019, FR-030 |
| Agent contracts | Pydantic input/output validation and failure semantics | FR-019–020 |
| Specialist integration | Invoke each capability and handle successful/unsuitable/failed outcomes | FR-004–005, FR-013–018, FR-021 |
| Provider integration | Structured interpretation/planning through shared configurable provider | FR-007, FR-026–027 |
| Telemetry | Transitions, reasons, attempts, budgets, usage association | FR-027–029 |
| Evaluation | Selection/scheduling/recovery/audit/cost evidence | FR-034 |

### 10.2 Inputs, outputs, and dependencies

**Inputs:** dataset/profile references; objective; approved capabilities/operations; provider/policies; validated execution/results/evidence; audit feedback.

**Outputs:** interpreted objective; tasks/dependencies/selections; dispatches/transitions; bounded recovery/correction decisions; progress/history/usage records; report eligibility or explicit unsuccessful outcome.

| Dependency | D1 receives | D1 supplies |
|---|---|---|
| D2* dataset services | Identity/version, profile, quality, cleaned-data references | Required profile information and task context |
| D2* execution | Supported operations, evidence, timing/errors, enforcement | Validated operation requests and correlation information |
| D2* persistence | Record/retrieve metadata/artifacts/history | Task/attempt/plan/result/audit/usage associations |
| Specialist owners | Capabilities, prerequisites, result/error guarantees | Objective, inputs, dependencies, permitted policies |
| D3* UI | State/reason/warning presentation | Stable events and safe user-facing explanations |
| D3* report | Report assembly from approved results | Eligible references, audit decisions, limitations |

### 10.3 Shared agreements required

Job submission information; dataset profile information; plan/dependency semantics; capability declarations; agent request/result fields; execution requests/evidence; audit decisions; state/persistence ownership; event vocabulary; report eligibility. Exact schemas, statuses, identifiers, versioning, optionality, and endpoint shapes are deferred to approved architecture/contracts work.

### 10.4 Proposed deliverables and order after approval

1. Confirm scope, ownership, supported cases, limits, acceptance criteria.
2. Produce reviewed contracts, lifecycle, evidence/state requirements, routing/recovery/audit policies.
3. Validate interfaces with fixtures/mock LLM providers after tooling approval; use mocks for routine development and automated testing.
4. Integrate provider boundary and structured objective interpretation.
5. Implement validated planning/routing/dependency scheduling.
6. Integrate controlled isolated execution and a complete analytical path.
7. Integrate remaining specialists and bounded parallel scheduling.
8. Add correction/replanning/exhaustion and final report gates.
9. Complete persistence, SSE, and reporting integration.
10. Produce correctness/failure/isolation checks and measured baseline evaluations.

Persistence/events and isolation must be considered in approved interfaces before real execution; this list does not authorize postponing safety or evidence. D1 integration ownership does not automatically assign all specialist calculation, database, frontend, or report implementation to D1.

## 11. Decision register — priority order

**Decision proposals remain pending approval; mandatory user constraints are binding.** Selected options do not override the ₹0 constraint. “Blocks” names affected work; requirements and architecture approval remain overarching gates for application implementation. Options below are alternatives for review, not detailed designs; prohibited alternatives are identified explicitly.

### DEC-001 — MVP capability baseline

- **Problem:** Full vision exceeds an initial increment; supported cases are not defined.
- **Options:** A: narrow complete lifecycle — advantage: demonstrates central behavior early; disadvantage: limited coverage. B: broad specialists first — advantage: richer analytics; disadvantage: integration/audit proof delayed. C: fixed pipeline first — advantage: simpler prototype; disadvantage: cannot satisfy dynamic MVP, only a temporary baseline.
- **Provisional proposal:** A.
- **Technical justification:** Validate the evidence/approval lifecycle with a small approved capability set.
- **Developer impact:** D1 constrains planning; D2 constrains operations/models; D3 constrains views/exports.
- **Blocks implementation:** Yes: scope, estimates, architecture, acceptance. Open: supported scenarios and deferred full-project requirements.

### DEC-002 — Ownership and review boundaries

- **Problem:** D2/D3 and specialist leads are unassigned.
- **Options:** A: layer ownership — advantage: clear platform boundaries; disadvantage: uneven workload. B: specialist ownership — advantage: distributed domain work; disadvantage: infrastructure overlap. C: hybrid — advantage: balances specialists with stable platform owners; disadvantage: more handoff agreements.
- **Provisional proposal:** C.
- **Technical justification:** Preserve interface accountability while redistributing workload after estimation.
- **Developer impact:** All three need named leads/reviewers; proposed allocation is in §9.
- **Blocks implementation:** Yes: parallel development/handoffs. Open: named assignments, capacity, reviewer coverage.

### DEC-003 — User/deployment/access boundary

- **Problem:** Local prototype does not define access, user count, or exposure.
- **Options:** A: trusted local single-user — advantage: small operational scope; disadvantage: not suitable for shared/public access. B: multi-user — advantage: broader use; disadvantage: authentication, authorization, separation, and capacity scope.
- **Provisional proposal:** A.
- **Technical justification:** Align initial security/capacity assumptions with local prototype purpose without silently adding tenancy.
- **Developer impact:** D1 job assumptions; D2 access/storage boundaries; D3 session/user experience.
- **Blocks implementation:** Yes: security and job/API/storage design. Open: actual binding/exposure policy and simultaneous jobs.

### DEC-004 — Privacy and outbound data

- **Problem:** Allowed LLM payload content is undefined.
- **Options:** A: approved non-sensitive data and minimized summaries — advantage: less exposure; disadvantage: restricted use/context. B: sanitized samples — advantage: richer context; disadvantage: missed sensitive values. C: raw data after explicit privacy approval — advantage: maximum context; disadvantage: greater exposure/payload cost.
- **Provisional proposal:** A.
- **Technical justification:** Minimize outbound information; summaries also require sensitivity review. Provider terms must still be checked.
- **Developer impact:** D1 prompt payloads; D2 profile/redaction/logging; D3 permitted-use messaging.
- **Blocks implementation:** Yes: real provider use with user data. Open: permitted fields, sensitive-data response, provider terms.

### DEC-005 — Dataset contract

- **Problem:** Format variants, sheets, parsing, and size support are unspecified.
- **Options:** A: narrow documented support — advantage: predictable parsing/testing; disadvantage: rejects some usable files. B: broad automatic handling — advantage: convenience; disadvantage: more ambiguity/failure cases/dependencies.
- **Provisional proposal:** A.
- **Technical justification:** Establish exact valid/invalid fixtures before implementation.
- **Developer impact:** D1 reliable profiles; D2 parsers/validation; D3 restrictions/errors.
- **Blocks implementation:** Yes: upload/profile acceptance. Open: extensions, encodings, delimiters, sheets, formulas, multiple files, size/shape limits.

### DEC-006 — Analytics and cleaning policy

- **Problem:** Cleaning does not authorize unrestricted meaning-changing transformations.
- **Options:** A: allowlist with disclosure — advantage: bounded/auditable; disadvantage: narrower coverage. B: approve consequential transformations interactively — advantage: user control; disadvantage: interrupts autonomy. C: unrestricted automatic transformations — advantage: flexibility; disadvantage: meaning/verification risk.
- **Provisional proposal:** A.
- **Technical justification:** Preserve originals and make supported operations verifiable; stop unsupported or unsafe cases.
- **Developer impact:** D1 capability-bound planning; D2 operations; D3 transformation/limitation display.
- **Blocks implementation:** Yes: preprocessing/analytics. Open: operations, allowed defaults, data-quality thresholds, refusal conditions.

### DEC-007 — Worker/isolation policy

- **Problem:** Docker is fixed, but worker lifecycle/permissions are not.
- **Options:** A: per-job isolated worker — advantage: clearer separation; disadvantage: startup cost. B: reusable pool — advantage: lower repeated startup cost; disadvantage: cleanup/cross-job complexity.
- **Provisional proposal:** A.
- **Technical justification:** Simpler initial isolation reasoning, subject to measured startup cost; either option needs restricted files/network/packages/resources.
- **Developer impact:** D1 dispatch/errors; D2 enforcement; D3 worker outcome display.
- **Blocks implementation:** Yes: real calculations. Open: approved operation interface, permissions, cleanup, enforcement and supported host environment.

### DEC-008 — Contracts and statuses

- **Problem:** Required fields exist but types/transitions/error semantics do not.
- **Options:** A: common envelope with typed task payloads — advantage: consistent handling plus specific detail; disadvantage: version discipline. B: separate schemas — advantage: local flexibility; disadvantage: inconsistent integration. C: free-form content — advantage: quick start; disadvantage: weak validation.
- **Provisional proposal:** A.
- **Technical justification:** Allow uniform validation without erasing task-specific requirements.
- **Developer impact:** D1 contract lead; D2/D3 producers/consumers and fixtures.
- **Blocks implementation:** Yes: cross-component integration. Open: identifiers, status transitions, optionality, error categories, compatibility.

### DEC-009 — Shared state and dependencies

- **Problem:** Reference-based state is required but ownership/content/semantics are open.
- **Options:** A: minimal reference state and explicit dependencies — advantage: bounded state/provenance; disadvantage: retrieval interfaces. B: rich duplicated results — advantage: convenient access; disadvantage: consistency/growth risks. Neither permits large datasets in shared state.
- **Provisional proposal:** A.
- **Technical justification:** Avoid duplicate authoritative data and support traceable task readiness.
- **Developer impact:** D1 state/dependencies; D2 references/persistence; D3 projected state.
- **Blocks implementation:** Yes: workflow/persistence integration. Open: authority, concurrent updates, dependency failure handling.

### DEC-010 — Dynamic planning/routing policy

- **Problem:** Model discretion versus enforced constraints is undefined.
- **Options:** A: LLM-only — advantage: flexible; disadvantage: difficult to bound. B: rules-only — advantage: predictable; disadvantage: narrow coverage. C: LLM proposals validated against capabilities/policy — advantage: adaptive and enforceable; disadvantage: validator work.
- **Provisional proposal:** C.
- **Technical justification:** Dependency/safety/budget compliance cannot rely only on model instruction following.
- **Developer impact:** D1 validation/selection; D2 operation declarations; D3 selection explanations.
- **Blocks implementation:** Yes: Planner/Router. Open: capability catalog, selection evidence, fallback rules, Manager/ML screening split.

### DEC-011 — Revisions, repeats, invalidation

- **Problem:** Replanning/repetition must remain schedulable and traceable.
- **Options:** A: acyclic plan revisions with identified attempts — advantage: history/dependency validation; disadvantage: revision bookkeeping. B: mutable cyclic task graph — advantage: direct loops; disadvantage: termination/provenance complexity.
- **Provisional proposal:** A.
- **Technical justification:** Separate execution attempts from changed plans and define dependent-result invalidation.
- **Developer impact:** D1 revisions; D2 versions/history; D3 corrected-plan presentation.
- **Blocks implementation:** Yes: replanning/result reuse. Open: revision authority, reuse/invalidation rules, active-task treatment.

### DEC-012 — Failure/recovery policy

- **Problem:** Retry/reassign/replan/stop criteria are absent.
- **Options:** A: uniform retries — advantage: simple; disadvantage: wastes work on permanent failures. B: classified failures with allowed actions — advantage: targeted recovery; disadvantage: policy effort.
- **Provisional proposal:** B.
- **Technical justification:** Distinguish transient provider issues, invalid output, unsuitable data, execution faults, and exhaustion.
- **Developer impact:** D1 policy; D2 structured errors; D3 recovery/failure explanation.
- **Blocks implementation:** Yes: recovery. Open: categories, backoff/rate-limit policy, retry eligibility, reassignment rules.

### DEC-013 — Limits and budgets

- **Problem:** Required limit categories lack values and accounting scope.
- **Options:** A: per-task only — advantage: simple; disadvantage: repeated work can exceed total budget. B: job budgets plus task/attempt limits — advantage: total bounded consumption; disadvantage: coordinated accounting.
- **Provisional proposal:** B.
- **Technical justification:** Bound all attempts/replans under an overall stop condition; derive operational values from approved workloads/hardware and verified free quotas. Additional expenditure is fixed at ₹0; quota exhaustion must stop gracefully rather than trigger purchases or paid fallback.
- **Developer impact:** D1 scheduling/provider accounting; D2 worker enforcement; D3 exhaustion messaging.
- **Blocks implementation:** Yes: safe execution/acceptance. Open: all numerical limits in §5.1, counter ownership, reservations and accounting.

### DEC-014 — Audit/approval authority

- **Problem:** Analytical acceptance, report authorization, and report prose verification overlap.
- **Options:** A: final-only audit — advantage: fewer stages; disadvantage: late errors/broad reruns. B: audit relevant analytical outputs plus assembled-report claims — advantage: covers computations/interpretation; disadvantage: more review. C: mandatory human approval per report — advantage: oversight; disadvantage: reduced autonomy/user burden.
- **Provisional proposal:** B.
- **Technical justification:** Distinguish Auditor acceptance from Supervisor authorization and prevent unsupported report claims.
- **Developer impact:** D1 gates/corrections; D2 verification; D3 evidence-safe reporting.
- **Blocks implementation:** Yes: audit/report acceptance. Open: coverage, warning treatment, report-text validation, final approval semantics.

### DEC-015 — ML coverage/evaluation

- **Problem:** Exact ML scope and valid evaluation policy are absent.
- **Options:** A: one problem type first — advantage: smaller scope; disadvantage: explicit deferral. B: controlled classification/regression/clustering — advantage: matches stated types; disadvantage: more evaluation work. C: broad automated search — advantage: breadth; disadvantage: resource/leakage complexity.
- **Provisional proposal:** B, subject to workload estimation.
- **Technical justification:** Cover specified types with small supported operations rather than uncontrolled search; record any reduced scope.
- **Developer impact:** D1 routing/suitability; D2 specialist evaluation; D3 metrics/limitations.
- **Blocks implementation:** Yes: ML. Open: algorithms, targets/features, splits, leakage prevention, imbalance, metrics, clustering validation, poor-model policy, comparison budgets.

### DEC-016 — Ambiguous objectives

- **Problem:** Missing meaning/target can invalidate analysis.
- **Options:** A: interactive clarification — advantage: resolves intent; disadvantage: interaction states. B: actionable stop — advantage: simple/safe; disadvantage: resubmission. C: proceed with assumptions — advantage: continuity; disadvantage: wrong-question risk.
- **Provisional proposal:** B initially; interactive clarification may follow.
- **Technical justification:** Do not invent essential intent while keeping initial lifecycle small.
- **Developer impact:** D1 detection; D2 outcome persistence; D3 clear resubmission guidance.
- **Blocks implementation:** Yes: objective handling. Open: ambiguity rules and actionable feedback; interactive support deferred.

### DEC-017 — LLM provider

- **Problem:** Exact provider/model and eligibility remain unresolved. The user's mandatory instruction dated 2026-12-08 requires ₹0 additional expenditure; free-first is insufficient. Gemini API free tier is a candidate, not approved.
- **Options:** A: eligible free-tier cloud API — advantage: satisfies the allowed API category if eligibility/no-charge operation are verified; disadvantage: quotas, availability, and privacy restrictions. B: paid API — possible service breadth is its historical advantage, but it violates the current mandatory constraint and is unavailable; reconsideration requires explicit approval from all three developers before any activation. C: local model — potential data locality, but resource/operations burden and changed provider scope; not selected or implicitly authorized by the local-infrastructure requirement, and cannot incur additional expenditure.
- **Provisional proposal:** A; exact provider remains unresolved. ₹0 operation, no paid billing/subscriptions/cloud services/fallbacks, and the all-three-developer future exception gate are mandatory, not provisional.
- **Technical justification:** Compare verified free-tier eligibility, privacy terms, structured-output behavior, quota/reset rules, and usage availability. Keep one provider boundary with bounded requests/retries/tokens/concurrency, token tracking, quota management, and graceful explicit termination on exhaustion. Never automatically switch to a paid provider or enable billing. Use mock LLM providers for routine development and automated testing. Deliberately planned free-tier API integration checks are separate and must respect provider eligibility, approved privacy policies, available free-tier quotas, and the mandatory ₹0 budget.
- **Developer impact:** D1 implements mock/live provider contracts, usage/quota handling, and bounded exhaustion outcomes; D2 enforces no-charge configuration and persists usage/errors; D3 displays quota limits/exhaustion and clear termination reasons. All three must explicitly approve any future paid service before billing, subscription, fallback, or activation.
- **Blocks implementation:** Yes: live provider use until exact provider/model, eligibility, terms, free quotas, usage accounting, and exhaustion policy are verified. Once normal implementation/tooling gates are satisfied, routine development and automated testing must use mock LLM providers without consuming live API quota. Deliberately planned free-tier API integration checks additionally require eligibility, privacy-policy, quota, and ₹0 compliance. No paid exception is approved.

### DEC-018 — Persistence/artifact/provenance contract

- **Problem:** Required storage categories lack relationships and consistency semantics.
- **Options:** A: linked metadata with immutable result/artifact references — advantage: provenance; disadvantage: version/retrieval work. B: overwrite current outputs — advantage: simplicity; disadvantage: lost audit/attempt evidence.
- **Provisional proposal:** A.
- **Technical justification:** Preserve the exact evidence reviewed by each audit without deciding physical schema here.
- **Developer impact:** D1 linked records; D2 consistency/files; D3 correct approved-version retrieval.
- **Blocks implementation:** Yes: storage/report trust. Open: schema, failed writes, missing files, storage exhaustion, model artifact policy.

### DEC-019 — Restart/checkpoint/resume

- **Problem:** Interrupted jobs need defined behavior; durable resume is not explicit.
- **Options:** A: explicit interruption/failure and new run — advantage: smaller scope; disadvantage: repeated work. B: durable resume — advantage: preserves work; disadvantage: reconciliation/idempotency complexity.
- **Provisional proposal:** A.
- **Technical justification:** Avoid claiming resume without consistency guarantees; preserve diagnostics for interrupted work.
- **Developer impact:** D1 outcomes; D2 restart reconciliation; D3 interruption explanation.
- **Blocks implementation:** Lifecycle policy yes; durable resume can be deferred. Open: orphan worker cleanup, startup reconciliation, user retry semantics.

### DEC-020 — Retention/deletion/secrets/cache

- **Problem:** Data lifetime and reusable results are unspecified.
- **Options:** A: explicit retention/deletion, no initial cache — advantage: simpler privacy/invalidation; disadvantage: repeated calls. B: policy plus controlled cache — advantage: efficiency; disadvantage: identity/invalidation/privacy work. C: indefinite retention — advantage: debugging; disadvantage: unbounded exposure/storage.
- **Provisional proposal:** A.
- **Technical justification:** Establish lifecycle and secret/log controls before adding reusable stored responses; document initial caching deferral.
- **Developer impact:** D1 no unsafe reuse; D2 deletion/cleanup; D3 retained/deleted result messaging.
- **Blocks implementation:** Retention/security yes; cache no. Open: retention duration, deletion scope, logs, redaction, cleanup, confidential fixture policy.

### DEC-021 — Jobs/cancellation/partial results

- **Problem:** Cancellation, duplicate submission, and partial-success semantics are absent.
- **Options:** A: simple success/failure lifecycle, no cancellation/partial final report — advantage: smaller scope; disadvantage: less control. B: cancellation and qualified partial delivery — advantage: useful for long jobs; disadvantage: cleanup/approval complexity.
- **Provisional proposal:** A, subject to expected job runtime.
- **Technical justification:** Keep final-report approval unambiguous; retain diagnostic evidence without labeling failed work approved.
- **Developer impact:** D1 transitions; D2 duplicate/worker behavior; D3 terminal outcomes.
- **Blocks implementation:** Yes: job/API/UI lifecycle. Open: runtime suitability, duplicate requests, optional-task failure meaning, cancellation deferral.

### DEC-022 — Progress/SSE consistency

- **Problem:** Initial state, ordering, reconnect/replay are undefined.
- **Options:** A: snapshot plus live events, refresh authoritative state on reconnect — advantage: simpler recovery; disadvantage: no guaranteed complete replay. B: durable replayable stream — advantage: richer history; disadvantage: ordering/persistence work.
- **Provisional proposal:** A.
- **Technical justification:** Keep displayed state consistent without requiring a new durable event subsystem.
- **Developer impact:** D1 transitions; D2 snapshot/events; D3 reconciliation/reconnect.
- **Blocks implementation:** Progress integration yes; calculation work no. Open: event vocabulary, ordering, identities, delay targets.

### DEC-023 — Report format/content

- **Problem:** Download exists as a requirement, but format/presentation are open.
- **Options:** A: HTML — advantage: fits web presentation; disadvantage: print/share fidelity. B: PDF — advantage: stable sharing; disadvantage: pagination/rendering QA. C: DOCX — advantage: editable; disadvantage: document tooling/layout. D: multiple initially — advantage: choice; disadvantage: multiplied QA.
- **Provisional proposal:** A, subject to team confirmation.
- **Technical justification:** One format bounds initial export effort; evidence/content requirements remain unchanged.
- **Developer impact:** D1 eligible evidence; D2 store/serve; D3 assembly/layout.
- **Blocks implementation:** Reporting yes; earlier orchestration no. Open: final format, chart packaging, portability, required content/presentation checks.

### DEC-024 — Testing/acceptance/baselines

- **Problem:** Tooling, fixtures, thresholds, and comparative protocol are unapproved.
- **Options:** A: manual demos only — advantage: low setup; disadvantage: insufficient repeatability. B: automated contracts/calculations/integration plus targeted manual checks/experiments — advantage: meaningful evidence; disadvantage: fixture/harness work. C: broad UI automation first — advantage: user-flow coverage; disadvantage: weak feedback before contracts stabilize.
- **Provisional proposal:** B.
- **Technical justification:** Match tests to correctness/safety risks and compare baselines under documented comparable conditions. Routine development and automated testing must use mock LLM providers to conserve quotas (mandatory user constraint and approved correction). Deliberately planned free-tier API integration checks and live-provider evaluation must respect provider eligibility, approved privacy policies, available free-tier quotas, and the mandatory ₹0 budget and be distinguished from mock results; no paid test service is permitted.
- **Developer impact:** D1 orchestration tests; D2 calculations/security/storage; D3 journeys/reports; shared evaluation.
- **Blocks implementation:** Test-tool/acceptance agreement yes; all quality claims yes. Open: tooling/dependencies, fixtures, metrics, adjudication, fair budgets, thresholds.

### DEC-025 — Reproducibility/provenance depth

- **Problem:** Final outputs alone cannot explain or repeat analysis.
- **Options:** A: input identity, operations/parameters, versions, seeds/settings, provider/configuration, evidence — advantage: useful reproducibility; disadvantage: metadata work. B: complete raw prompts/responses/inputs — advantage: richer debugging; disadvantage: privacy/storage. C: final outputs only — advantage: minimal storage; disadvantage: weak auditability.
- **Provisional proposal:** A.
- **Technical justification:** Record enough to repeat calculations and explain decisions without promising identical LLM outputs; any prompt provenance must follow privacy policy.
- **Developer impact:** D1 decision context; D2 execution environment; D3 provenance/limitations presentation.
- **Blocks implementation:** Evidence/evaluation yes; exact UI view can follow. Open: version/seeding policy, redacted prompt provenance, retention.

### DEC-026 — Documentation corrections/phases

- **Problem:** CONTRIBUTING.md still has two-developer wording, escaped Markdown, and ambiguous phase numbering across governance/implementation discussions.
- **Options:** A: reviewed later documentation correction — advantage: clear shared baseline; disadvantage: small review task. B: leave in chat — advantage: no edit; disadvantage: stale source for collaborators.
- **Provisional proposal:** A.
- **Technical justification:** GitHub-accessible shared guidance must reflect all three developers; distinguish requirements phase from Spec §14 dataset-management Phase 2.
- **Developer impact:** All three review roster, workflow, and phase terminology.
- **Blocks implementation:** No technical blocker; resolve before parallel handoffs. This draft does not authorize modifying other files.

## 12. Source traceability and classification

The row-level FR/NFR references are the detailed requirement-to-source mapping. This reverse index checks coverage of the master specification without claiming every recommended detail appears there.

| PROJECT_SPEC.md section | Requirements / draft coverage |
|---|---|
| §1 Project Vision | FR-001, FR-007, FR-009–010, FR-031–032; overview/objectives |
| §2 Main Goal | FR-007, FR-009–018, FR-021–024, FR-031; project purpose |
| §3 Multi-Agent Architecture | FR-004–005, FR-013–018, FR-020–022; NFR-005, NFR-007; six specialist responsibilities |
| §4 AI Manager and Orchestration | FR-007, FR-009–012, FR-022–024, FR-028; NFR-002, NFR-007, NFR-009 |
| §5 Dynamic Agent Selection | FR-010, FR-016; illustrative use cases, not fixed flows |
| §6 Sequential/Parallel Execution | FR-009, FR-011–012, FR-023; FR-006 inferred lineage; NFR-008, NFR-011 |
| §7 Adaptive Replanning | FR-005, FR-016, FR-022, FR-024–025; FR-008 inferred ambiguity handling; NFR-002 |
| §8 Evidence-Based Execution | FR-019–020, FR-033; FR-006/008 inferred support; NFR-005, NFR-010 |
| §9 Technology Stack | FR-001, FR-026, FR-028–030, FR-033; §3 constraints; NFR-003, NFR-007–008 |
| §10 Database/File Storage | FR-003, FR-029–030; FR-006 inferred; NFR-009 |
| §11 User Workflow | FR-001–004, FR-007, FR-022–023, FR-028, FR-032; NFR-013 |
| §12 Security/Reliability | FR-002, FR-024–027, FR-033; NFR-001–004, NFR-011 |
| §13 Cost Strategy | FR-012, FR-024–027, FR-035; NFR-001, NFR-008–009, NFR-011–012 |
| §14 Implementation Roadmap | FR-001–004, FR-031–032, FR-034; NFR-014; incremental delivery; §6.1 explicit final-project architecture diagrams and recorded demonstration with proposed acceptance evidence; public deployment remains optional and constrained by ₹0 |
| §15 Research/Contribution | FR-034; NFR-005, NFR-010, NFR-014; measured comparisons, no assumed novelty/superiority |
| §16 Development Instructions | NFR-006, NFR-014; incremental understandable work, phase validation, documentation |
| §17 Final Deliverable | FR-031–032; final cleaned-data information, EDA/charts, applicable ML, insights, audit, recommendations/report |

**Inferred requirements:** FR-006 and FR-008 are not verbatim master-spec obligations. FR-025 is inferred from the master specification's bounded execution and explicitly reinforced by AGENTS.md. Reproducibility metadata beyond execution evidence is I/P under NFR-010 and DEC-025.

**Repository supplements:** AGENTS.md requires approval before implementation; agreed schemas/statuses/recovery policies/test tooling; safe paths; explicit exhaustion; three-developer GitHub handoffs; no unauthorized commit/push/merge/deploy. README.md is orientation only. CONTRIBUTING.md reinforces small branches/PRs/reviews/secrets protection but has stale roster wording.

**Mandatory subsequent user constraint (2026-12-08) and approved corrections:** ₹0 additional expenditure supersedes the master specification's minimal-cost/free-first flexibility. Traceability: §2.4 boundaries; §3.1 project constraints; FR-027; NFR-012 and NFR-014; §5.1 operational quota limits; §8 acceptance checks; DEC-013, DEC-017, DEC-024. Eligible free-tier APIs, free/open-source libraries, local infrastructure, no paid billing/fallback/subscription/cloud service, quota-aware termination, mock LLM providers for routine development and automated testing, and explicit all-three-developer approval before any future paid service are binding user requirements, not invented master-spec statements. Deliberately planned free-tier API integration checks must respect provider eligibility, approved privacy policies, available free-tier quotas, and ₹0 expenditure. PROJECT_SPEC.md is preserved unchanged.

**Proposals rather than source mandates:** detailed developer allocations beyond D1's established AI/orchestration assignment; all priorities/acceptance thresholds; selected DEC options; single-user operation; per-job worker lifecycle; plan revisions; common envelopes; immutable references; no initial resume/cache/cancellation; HTML format; detailed test/provenance strategy. Operational numerical limits remain unresolved; the monetary limit is explicitly ₹0. These proposals do not silently amend PROJECT_SPEC.md.

## 13. Contradictions, open questions, and blockers

| Issue / question | Classification and required resolution | Decision |
|---|---|---|
| Three developers versus two listed in CONTRIBUTING.md | Actual documentation inconsistency; correct later with authorization | DEC-002, DEC-026 |
| Escaped Markdown and phase numbering | Documentation defect/naming ambiguity; separate governance and roadmap phases | DEC-026 |
| Dynamic versus example sequences | Interpretation risk, not permission for fixed all-agent execution | DEC-010 |
| DAGs versus repeated work | Representation question; attempts/revisions/invalidation unresolved | DEC-009, DEC-011 |
| EDA/ML parallelism | Only independent tasks may overlap; actual prerequisites take precedence | DEC-009, DEC-013 |
| Manager ML selection versus specialist suitability | Define preliminary screening and specialist confirmation | DEC-010, DEC-015 |
| Auditor versus Supervisor versus report prose | Define decision authority, required coverage, report-claim verification | DEC-014 |
| Roadmap lists agents before isolation | Develop against fixtures/test doubles first; no unsafe real execution authorized | DEC-007, DEC-024 |
| Narrow MVP versus specified ML types | B proposed, workload contingent; any reduction needs explicit deferral | DEC-001, DEC-015 |
| Stack alternatives | No stack contradiction found; React/Vite, FastAPI, LangGraph, Pydantic, SQLite/SQLAlchemy, Docker retained | §3; changes require approval |
| Unknown provider/privacy terms | Gemini not approved; select eligible provider and payload policy | DEC-004, DEC-017 |
| Master specification allows minimal cost/future paid upgrades; user now mandates ₹0 | Subsequent explicit user instruction takes precedence; no paid service may be activated without explicit approval from all three developers. Provider eligibility and free quotas still need verification. | §3.1, NFR-012, DEC-017 |
| Missing exact schemas/statuses/limits | Core integration and safety blockers; no values invented | DEC-008–013 |
| Missing job/storage lifecycle | Define duplicate handling, failed writes, missing artifacts, cleanup, interruption, partial success | DEC-018–022 |
| Missing analytics/model policies | Approve methods, cleaning, evaluation, leakage controls, model suitability | DEC-006, DEC-015 |
| Missing target users/usability/accessibility details | Confirm local user assumptions and initial usability acceptance | DEC-003, DEC-016, DEC-024 |
| Missing tooling, measured targets, fair baselines | No configured commands/results; approve before implementation/claims | DEC-013, DEC-024–025 |

**Critical implementation blockers:** approved requirements/MVP; ownership; dataset/operation contracts; privacy/provider selection; state/status/dependencies; limits/recovery; isolation; audit/report gates; persistence/lifecycle; test tooling/acceptance. Report format and SSE semantics specifically block their respective integrations. Caching, durable resume, interactive clarification, and richer visualizations may be deferred explicitly.

No major architecture is finalized here. Exact database schema, workflow topology, API endpoints, worker configuration, and code structure require a later, separately authorized architecture review.

## 14. Team approval checklist and next steps

All review boxes intentionally remain unchecked; they track remaining review, not whether explicit user constraints are binding. The ₹0 requirement is already mandatory. Draft creation and permission to proceed to architecture proposals do not approve every unresolved detail or authorize application implementation.

- [ ] All three developers reviewed this draft and understand explicit/inferred/proposed distinctions.
- [ ] Confirm project objectives, users, local deployment boundary, and technology constraints.
- [ ] Review FR-001–035 and explicitly accept/revise inferred requirements.
- [ ] Review NFR-001–014 and approve measurable targets/fixtures without invented values.
- [ ] Approve MVP inclusions, deferred requirements, exclusions, and ML workload estimate.
- [ ] Assign named owners/reviewers for every specialist, platform area, and shared interface.
- [ ] Review each DEC-001–026; record accepted option, conditions, approvers, date, and any deferred work in a later authorized revision.
- [ ] Approve dataset support, cleaning/analytics catalog, and model evaluation policies.
- [ ] Approve privacy/outbound data, exact provider, credentials/logging/retention policy.
- [ ] Verify compliance with mandatory ₹0 operation: eligible free-tier API, free/open-source libraries, local infrastructure, no paid billing/subscription/cloud service/fallback, token/quota controls, graceful exhaustion, mock LLM providers for routine development and automated testing, eligibility/privacy/quota/₹0 checks for deliberately planned live integration, and the all-three-developer future paid-service approval gate.
- [ ] Approve contracts/statuses, state/dependency semantics, and revision/invalidation requirements.
- [ ] Approve numerical resource/API/retry/replan/concurrency/time budgets and exhaustion behavior.
- [ ] Approve isolation, worker permissions, package/network restrictions, and cleanup requirements.
- [ ] Approve audit authority, correction/re-audit, report validation, and final eligibility rules.
- [ ] Approve storage consistency, interruption, duplicate, partial-success, and progress/reconnect policies.
- [ ] Confirm report format and required presentation/content checks.
- [ ] Approve test tooling, acceptance criteria, provenance, fixtures, and baseline protocol.
- [ ] Confirm final-project architecture-diagram and recorded-demonstration ownership, formats, and proposed acceptance evidence in §6.1, separate from application functional requirements.
- [ ] Authorize a later correction of stale collaboration documentation; no other file changed by this draft.
- [ ] Approve the requirements baseline after resolving or explicitly deferring blockers.
- [ ] Review and approve the proposed architecture before application development; permission to proceed to architecture proposals has been supplied, but design choices remain subject to approval.

**Developer review record:** D1 pending; D2 pending; D3 pending. No team approval recorded.

**Recommended next step:** carry the mandatory ₹0 constraint into architecture proposals, resolve blocking details, and record approvals before implementation. GitHub commit/push/PR actions still need explicit authorization. This documentation update does not authorize commits, pushes, merges, deployment, dependency installation, or application code; prior permission to proceed to architecture proposals does not finalize their decisions.
