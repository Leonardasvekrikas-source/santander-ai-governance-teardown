"""Step 4 — wrap the decision in a governance regime with `mech-gov-framework`.

Vendored tool: vendor/mech-gov-framework (submodule, own env).
Claim to verify: governance regimes, hard gates, governance metrics — decides what the AI
may act on alone vs what is blocked / escalated.

CONTRACT
  in:  predictions, fairness report
  out: a governed decision (e.g. allow / block / escalate) + why

RIGOR
  - Make a "hard limit" actually trigger at least once — prove the gate does something,
    not just passes everything through.
  - Any friction -> findings/what-broke.md.
"""
from __future__ import annotations


def run(preds, fairness):
    raise NotImplementedError(
        "Read vendor/mech-gov-framework, then apply a governance gate here. "
        "Show a hard limit firing. Log friction to findings/what-broke.md."
    )
