"""Step 5 — draft a governed regulatory-style report via `llm_bridge`.

Vendored tool: vendor/llm_bridge (submodule, own env).
This is the step closest to your OSL Pay work: an LLM drafts the report, but only for a
decision that already passed the fairness + governance steps.

CONTRACT
  in:  governed decision, fairness report
  out: a written report artifact in pipeline/outputs/

RIGOR
  - Call pipeline.config.require_llm_backend() first so a missing key fails loudly.
  - Note whether the output is actually on-policy, and whether anything leaks past a
    guardrail. Friction -> findings/what-broke.md.
"""
from __future__ import annotations

from pipeline import config


def run(decision, fairness):
    config.require_llm_backend()
    raise NotImplementedError(
        "Read vendor/llm_bridge, then generate a governed report here into "
        "pipeline/outputs/. Log friction to findings/what-broke.md."
    )
