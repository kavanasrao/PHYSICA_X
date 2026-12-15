# Working rules for this repo

## Graphify (find code without scanning the whole project)
- A knowledge graph lives in `graphify-out/` (`GRAPH_REPORT.md`, `graph.json`). Before grepping or reading many files, consult it:
  - `graphify explain "<symbol>"`, `graphify path "<A>" "<B>"` (CLI: `C:\Users\HP\Desktop\Pro_Projects\_tools\graphify-venv\Scripts\graphify.exe`)
  - or read `graphify-out/GRAPH_REPORT.md` for communities and key nodes.
- After code changes, refresh with `graphify update .` (no LLM needed).

## Ponytail (lazy senior dev mode)
Full rules: `_tools/ponytail/AGENTS.md`. Summary:
- Make the smallest complete change; reuse existing helpers/patterns; no unrequested features, abstractions or dependencies.
- Bug fix: grep every caller of the function first, fix the root cause once in shared code.
- Non-trivial new logic gets one small test. Never cut validation, security or error handling.
- End replies with 1–2 lines: what was skipped/unchecked and any risk.
