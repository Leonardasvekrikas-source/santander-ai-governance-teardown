"""Step 5 — draft a governed regulatory-style report via `llm_bridge`.

Vendored tool: vendor/llm_bridge (own venv, invoked via subprocess).
The step closest to real reporting work: an LLM drafts the report, but only for a decision
that already passed the fairness + governance steps.

CONTRACT
  in:  governed decision (step 4 result), fairness report (step 3 result)
  out: pipeline/outputs/report.md

RIGOR
  - require_llm_backend() first so a missing backend fails LOUDLY (real-backend-only; no mock).
  - The report is built from verbatim pipeline facts; the underlying facts are appended for
    audit so any hallucination is visible. Note leakage/off-policy output in what-broke.md.
"""
from __future__ import annotations

from pipeline import config


def run(decision, fairness):
    config.require_llm_backend()  # loud fail if no LLM_API_KEY / LLM_BASE_URL

    out = config.OUTPUTS_DIR / "report.md"
    fairness_json = config.OUTPUTS_DIR / "fairness_fair.json"  # honest-decision audit
    config.run_adapter(
        "llm_bridge",
        "llm_bridge_report.py",
        ["--decisions", decision["decisions_csv"], "--fairness", fairness_json, "--out", out],
    )
    print(f"[step5] governed report written to {out}")
    return str(out)
