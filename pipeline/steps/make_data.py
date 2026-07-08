"""Step 1 — generate synthetic fraud data with `gen-fraud-graph`.

Vendored tool: vendor/gen-fraud-graph (submodule, own env).
Claim to verify: generates realistic synthetic fraud graphs (scales to 100M+ accounts).

CONTRACT
  in:  none
  out: a dataset (frame or path) with features + a fraud label + at least one attribute
       usable as a protected attribute for the fairness step.

RIGOR
  - Keep it small for the slice; you are not benchmarking their scale claim here.
  - If it will not run / produces nothing usable, STOP and log to findings/what-broke.md.
    Do NOT fabricate a fallback dataset silently — if you substitute one, say so loudly.
"""
from __future__ import annotations


def run():
    raise NotImplementedError(
        "Read vendor/gen-fraud-graph, then generate a small synthetic set here. "
        "Log any friction to findings/what-broke.md."
    )
