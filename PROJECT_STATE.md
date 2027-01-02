# AMDA project handoff

## 1. Project overview

Turn local CSV/Excel data and natural-language objectives into independently audited reports. Use ML only when justified.

- D1 owns Manager orchestration, shared contracts, specialist integration, ML screening and audit coordination.
- D2 owns backend execution, dataset processing, Data Engineer, EDA, ML computation and numerical verification.
- D3 owns visualization, Business Analyst integration, frontend, reporting and presentation checks.

See [AGENTS.md](AGENTS.md) for permanent constraints, [PROJECT_SPEC.md](PROJECT_SPEC.md) for scope,
[REQUIREMENTS.md](REQUIREMENTS.md) §§5.1 and 9 for limits and ownership, [ARCHITECTURE.md](ARCHITECTURE.md) §§18 and 22–23
for gates and handoffs, [README.md](README.md) for usage and [CONTRIBUTING.md](CONTRIBUTING.md) for reviews.

## 2. Current checkpoint

- Updated 2027-01-02. Local `feature/dataset-evidence` at `5ce2872`, matching cached `origin/main`, no upstream.
  Remote freshness was not checked in this checkpoint review. Existing implementation remains uncommitted.
- Nothing staged. Modified `AGENTS.md`, `README.md`, `backend/app/csv_quality.py` and `backend/app/csv_preparation_adapter.py`.
  B-01 also modifies `backend/app/router.py` and `backend/app/supervisor.py`.
  Planning checks modify `backend/app/manager.py`, `backend/app/planner.py` and `tests/test_manager.py`.
  Untracked `backend/app/dataset_registry.py`, `tests/test_dataset_registry.py` and this handoff.
  Preserve untracked `.codex/`, `RTK.md` and `.pytest-local-6d-20261229/`. Avoid blanket staging.
- Validation (2027-01-02): 96 focused tests passed with one strict expected failure (B-03). Ruff and diff checks passed.
  After documented uv 0.13.13 locked synchronization, full regression passed 294 tests with one B-03 xfail.
  Sync installed only the missing locked `python-multipart==0.0.37`; manifest and lockfile hashes stayed unchanged.
  Python 3.12.7 and foundation packages match the lock. `uv pip check` passed for all 49 installed packages.
- Commit split tested in external copies of HEAD: planning gate first passed 61 Manager/Planner tests.
  Registry first failed `test_factory_rejects_changed_source_before_planning`, which needs the gate's factory
  rejection handling. Commit the gate before registry/evidence, keeping that regression with the registry.

## 3. Completed milestones

The early numbering below is a working map from commit order. Only 6B–6D are explicitly numbered in the local README.
These increments are separate from the specification phases and architectural D1-M1–M9.

| Increment | Implemented scope | Publication to GitHub |
| --- | --- | --- |
| 1 | Internal Pydantic contracts, DAG and mock provider (`4d068e7`) | Merged #12 |
| 2 | Validated descriptive Planner (`ddcb997`) | Merged #12 |
| 3 | Capability Router and dependency-aware Scheduler (`f3c7d1c`) | Merged #12 |
| 4 | Supervisor, bounded retries, revisions and audit gates (`10c6d9a`) | Merged #12 |
| 5 | Synchronous LangGraph Manager (`512071f`) | Merged #12 |
| 6A | Specialist registration guidance and deterministic CSV profiling | Merged #12 and #14 |
| 6B | Manager phase checks and real quality dispatch | Merged #15 |
| 6C | Independent CSV quality audit and bounded correction (`fb07bda`) | Pushed on `feature/quality-auditor`, merged #17 |

CSV preparation merged in #16. Main additionally includes deterministic EDA (#18), the React/Vite starter (#19),
dataset storage (#20) and an upload endpoint (#21). All four are now present in the checkout.
**Report publication remains disabled** even after quality approval.

## 4. Current milestone — 6D local dataset registry

In progress, local and uncommitted. No verified successor. Start with the files listed in §2 and the README's 6D example.

- Implemented in memory for trusted fixtures: write-once version registration, job binding, SHA-256 checks, verified snapshots,
  dispatch to quality/preparation/audit, scoped receipts and resolution. Prepared evidence binds configuration and output.
- D1 fixed premature planning. Three regressions showed the Planner ran despite missing authorization or
  dataset readiness. Both flags are now checked before service creation. The Manager also handles
  `PlanningStopped` from the factory. A test factory rejects changed bytes at bind time before provider use.
- Registry tests verify correction and independent re-audit, including rejection of superseded audit
  receipts within a revision. Quality and preparation discard results and clean up altered snapshots.
  Matching profiles across versions or IDs cannot transfer evidence. Publication stays blocked.
  The README flags the mock-only planning limitation (B-03).
- Unfinished: authoritative planning profiles, storage and EDA integration, persistent transformed versions
  and independent preparation/statistics checks. The registry assumes admitted data. Worker isolation remains unverified.

## 5. Agent implementation status

| Agent | Verified scope and gap |
| --- | --- |
| AI Manager | Four roles integrated. Mock planning, sequential execution and in-memory recovery. Durable coordination and deadlines pending. |
| Data Engineer | Real CSV profiling and preparation. Local 6D binds both to one source. Excel processing pending. |
| EDA Agent | Checkout has `eda.py` and `EDASummaryAdapter`. Local registry lacks `summary` dispatch. |
| ML Agent | Planner returns `ML_DEFERRED`. No training path verified. |
| Visualization Agent | Chart capability and simulated dispatch. No real chart producer verified. |
| Business Analyst | Interpretation capability and simulated dispatch. Evidence-backed claims pending. |
| Quality Auditor | Checks CSV dimensions, headers, duplicates and missing values. Quality-only scope excludes types, preparation, EDA and reports. |

## 6. Outstanding defects and blockers

- **B-01 · Fixed locally · D1.** Use `JobEvidence.router` to mark registry routes revision-bound. On revision changes,
  the Supervisor invalidates these outputs and descendants before scheduling fresh work. No cross-revision reuse or audit transfer.
  On 2027-01-01 both replan cases reproduced stale retention with the HEAD Supervisor in a temporary copy.
  Strengthened `test_replan_refreshes_revision_bound_evidence` to reject old receipts after the first new
  dispatch, before both specialists refresh. Both cases failed without the registry's current-revision
  check and passed with the existing local fix.
- **B-02 · Open policy decision · D2 with D1.** `csv_preparation.py` filters missing rows before filling or dropping columns.
  Reproduced locally, unchanged on main. With rows `A,` and `B,2`, enabling row filtering removes A even when filling or dropping
  the blank column. `applied_operations` lists fill/drop first. D2 to agree whether to filter original rows
  or only remaining blanks after transformation, and how to record that order.
- **B-03 · Open integration gap · D1 + D2.** A 100-row synthetic planning profile drove accepted preparation of a 3-row CSV.
  Strict xfail `test_mismatched_row_count_blocks_registered_planning` confirms the mock planner is called.
  Positive preparation coverage now uses the three-row fixture profile. Identity binding remains unresolved.

## 7. Team dependencies

- D1 and D2 must agree on preparation semantics and the profile/storage contract. Preserve revision scoping when integrating main.
- Main's `StoredDataset` has ID, SHA-256 and internal path, no immutable version or planning profile.
  Upload JSON omits the path. Keep registration server-side and CSV-only. Locked `python-multipart==0.0.37` is installed.
- Main's `EDASummaryAdapter` calls `CSVPreparationAdapter.resolve(job_id, output)`. Agree how to enforce
  `JobEvidence.resolve(source, revision_id, output)` for prepared inputs and statistics, including corrections.
- D3 builds on the frontend starter. Agree with D1/D2 on progress events, chart evidence, report claims and independent audit fixtures.

## 8. Next action

1. D1 + D2 agree B-02 and B-03 before closing 6D. Bind verified profile metadata to ID, version and digest
   before planning, remove the strict xfail when fixed and preserve mock-only planning.
2. Use completed D2 profile evidence at the services factory and recheck before replanning. Readiness
   flags and successful binding alone cannot prove profile identity. Reuse the same-byte stale/foreign fixtures.
   After integration run storage, upload and EDA tests alongside local regressions, Ruff and both CSV demos.
3. Keep AGENTS.md governance changes separate and exclude RTK/Codex configuration and pytest output.

## 9. Continuation rules

Update this file after each meaningful milestone, completed task or blocker resolution. Replace stale entries instead of appending reports.
Recheck Git and relevant code, date test evidence and label unverified claims. Follow [AGENTS.md](AGENTS.md) for permanent constraints.
