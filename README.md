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
