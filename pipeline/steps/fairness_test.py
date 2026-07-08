"""Step 3 — fairness-test the detector's decisions with `mutatis-mutandis`.

Vendored tool: vendor/mutatis-mutandis (submodule, own env).
Claim to verify: situation testing — flags whether a decision would change if a protected
attribute changed.

CONTRACT
  in:  model, dataset, predictions
  out: a fairness report object (structure TBD — read their API)

RIGOR
  - Confirm it actually does situation testing, not just exits 0 (CLAUDE.md).
  - If it will not run or will not accept our data shape, STOP and write the exact failure
    to findings/what-broke.md. Do NOT stub past it.
"""
from __future__ import annotations


def run(model, data, preds):
    raise NotImplementedError(
        "Read vendor/mutatis-mutandis, then wire the fairness test here. "
        "Log friction to findings/what-broke.md."
    )
