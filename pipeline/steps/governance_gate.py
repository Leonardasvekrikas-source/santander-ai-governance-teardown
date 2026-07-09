"""Step 4 — wrap the decision in a governance regime with `mech-gov-framework`.

Vendored tool: vendor/mech-gov-framework (own venv, invoked via subprocess).

We use the deterministic, LLM-free primitives (`evaluate_hard_gates` + `ambiguity_gate`) —
the genuinely solid core of this repo — not the full R2 regime (E3/CEFL/I6Q are decorative /
need an LLM; see notes/mech-gov-framework.md). The adapter maps detector output -> BankingCase
via a documented heuristic.

CONTRACT
  in:  preds dataframe, fairness report
  out: {"decisions_csv": path, "counts": {...}, "gates_fired": {...}}

RIGOR (see README, Methodology)
  - Prove a hard limit actually fires — assert >=1 gate triggered, else surface loudly.
"""
from __future__ import annotations

import csv
from collections import Counter

from pipeline import config


def run(preds, fairness):
    dataset = config.DATA_DIR / "dataset.csv"
    preds_csv = config.OUTPUTS_DIR / "preds.csv"
    out = config.OUTPUTS_DIR / "decisions.csv"
    config.run_adapter(
        "mech-gov-framework",
        "mech_gov_gate.py",
        ["--dataset", dataset, "--preds", preds_csv, "--out", out],
    )

    with open(out, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    decisions = Counter(r["governed_decision"] for r in rows)
    gates = Counter(r["gate_id"] for r in rows if r["gate_id"])

    if not gates:
        raise RuntimeError(
            "No hard/ambiguity gate fired on any case — the governance gate passed everything "
            "through, so it did nothing. That contradicts the slice's goal (prove a hard "
            "limit actually fires). Check the detector->BankingCase mapping in the adapter."
        )

    print(f"[step4] governed decisions: {dict(decisions)} | gates fired: {dict(gates)}")
    return {"decisions_csv": str(out), "counts": dict(decisions), "gates_fired": dict(gates)}
