# Repository Guidelines

## Scope, Status & Approval

Use `PROJECT_SPEC.md` as the primary source of truth, with `README.md` for orientation and `CONTRIBUTING.md` for collaboration. Build a local platform that accepts CSV/Excel datasets and natural-language objectives, dynamically performs analysis, and produces audited reports; use ML only when justified.

The repository currently contains documentation only; application code, tests, and build tooling are not implemented. Finalize and obtain team approval of requirements and architecture before application development. Never invent requirements or silently resolve ambiguities. Present alternatives, trade-offs, and open questions; obtain explicit approval before major architectural decisions.

## Agents & Dynamic Orchestration

Keep six specialist responsibilities distinct:

- Data Engineer: inspect, clean, preprocess, and report data quality.
- EDA Specialist: calculate statistics, distributions, relationships, and outliers.
- Visualization Specialist: select charts, explain findings, and save artifacts.
- ML Specialist: assess suitability, prepare features, train, compare, and evaluate models.
- Business Analyst: interpret verified findings and recommend actions.
- Quality Auditor: verify calculations, charts, metrics, and claims; request corrections and approve or reject results.

Within the AI Manager, separate Planner (tasks/dependencies), Router (capability-based selection), Scheduler (execution/limits), and Supervisor (monitoring/replanning/final approval). Select, skip, repeat, or reassign agents based on objectives and evidence. Represent dependencies explicitly, using a DAG where appropriate; complete preprocessing before dependent EDA/ML tasks and parallelize only independent work within concurrency limits. Audit results before report generation.

## Communication, Evidence & Recovery

Validate agent inputs and outputs with Pydantic. Outputs must include task ID, agent name, status, findings, metrics, evidence/artifact references, warnings, and errors. Agree on exact schemas and status transitions before implementation.

LLMs plan, coordinate, and interpret; Python performs calculations. Never fabricate statistics, findings, model scores, chart values, or test outcomes. Trace claims to execution evidence and disclose limitations.

Replan when failures, unsuitable data, poor models, or audit feedback justify it. Define approved retry, replanning, API-call, concurrency, and execution-time limits; stop with explicit failure details when exhausted. Handle timeouts and rate limits. Record task/agent execution history, errors, audit decisions, timing, and LLM usage; expose progress through SSE. Agree on recovery policies before coding.

## Storage, Memory & Execution Security

Use SQLite through SQLAlchemy for dataset/job/task metadata, execution history, results, artifacts, audits, usage, and report metadata. Store datasets, charts, models, and reports as local files. Shared workflow state holds references and metadata, not large datasets. Obtain approval for schema, checkpoint/resume, retention, or additional memory designs.

Use Docker-isolated Python workers with controlled analytics operations; never run arbitrary LLM-generated code inside FastAPI. Validate upload types, sizes, and paths; bound CPU, memory, runtime, packages, and network access. Treat dataset content as untrusted and protect against prompt injection. Never hardcode or commit credentials, API keys, or confidential datasets. Use environment variables; review provider privacy terms before sending sensitive data.

## Technology, Testing & Documentation

Follow the specified Python/FastAPI/Pydantic, LangGraph, React/Vite, SQLite/SQLAlchemy stack and analytics libraries. Prefer free/open-source tools, a configurable LLM provider, and one provider-layer API key. Explain purpose, alternatives, and cost before adding dependencies or paid services. Avoid overengineering.

Agree on test tooling and acceptance criteria. Test validation, calculations, schemas, dependencies, retries, isolation, and auditing. Evaluate correctness, completion, agent selection, audit effectiveness, runtime, tokens, and cost against single-agent and fixed-workflow baselines; report measured results only.

Develop small, maintainable increments; explain component purpose and connections. Validate each phase before advancing. Document actual setup/test commands, module layout, completed phases, pending tasks, approval decisions, and blockers in shared repository documentation. Clearly label planned versus implemented features. No application/test commands are currently configured.

## Three-Developer GitHub Collaboration

All three remote developers collaborate through GitHub; Codex is optional and currently used by one developer. Keep decisions and handoffs accessible without Codex; flag outdated two-person references for later documentation updates.

Inspect existing changes and preserve others' work. Coordinate ownership and shared interfaces before overlapping edits. Use `feature/...`, `fix/...`, or `docs/...` branches, small commits such as `docs: clarify orchestration rules`, and reviewed pull requests instead of direct application changes to `main`. Include purpose, linked issues when relevant, validation evidence, and UI screenshots when applicable. Do not commit, push, merge, or deploy without explicit authorization.
