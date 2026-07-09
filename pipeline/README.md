# pipeline/ — Piece 2 (the one slice)

One realistic fraud decision, wired end to end through Santander's tools:

`gen-fraud-graph` -> detector (LightGBM) -> `mutatis-mutandis` -> `mech-gov-framework` -> `llm_bridge`

- `run.py` — the linear driver. Five steps in a line. **Not a DAG** (a deliberate rule — see
  the root README's Methodology section).
- `steps/` — one thin module per step. Each is a stub until you read the vendored tool and
  wire it. The stubs deliberately raise `NotImplementedError` so nothing silently no-ops.
- `config.py` — seeds, paths, and LLM backend selection (env-driven, never hardcoded).
- `outputs/` — generated artifacts (gitignored).

Run: `make pipeline` (or `uv run python -m pipeline.run`).
What worked and what broke: `../findings/`.
