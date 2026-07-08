"""Step 3 — fairness-test the detector's decisions with `mutatis-mutandis`.

Vendored tool: vendor/mutatis-mutandis (own venv, invoked via subprocess).

We run the estimator TWICE for an honest baseline-vs-biased contrast (per the plan):
  - decision_fair   : the honest detector output  -> expect ~no discrimination
  - decision_biased : protected PASSes flipped     -> expect discrimination detected
Only the single-attribute standard-ST path is used (run_mul / include_centers are broken —
see notes/mutatis-mutandis.md). We validated in the teardown that this path genuinely detects
discrimination (40/40 on a rigged set, 0/40 on a fair one), so this is a real check, not exit-0.

CONTRACT
  in:  model, dataset path, preds dataframe
  out: {"fair": <summary>, "biased": <summary>}
"""
from __future__ import annotations

import json

from pipeline import config


def _run_one(decision_col: str, out_name: str) -> dict:
    dataset = config.DATA_DIR / "dataset.csv"
    preds = config.OUTPUTS_DIR / "preds.csv"
    out = config.OUTPUTS_DIR / out_name
    config.run_adapter(
        "mutatis-mutandis",
        "mutatis_fairness.py",
        ["--dataset", dataset, "--preds", preds, "--decision-col", decision_col, "--out", out],
    )
    return json.loads(out.read_text())


def run(model, data, preds):
    fair = _run_one("decision_fair", "fairness_fair.json")
    biased = _run_one("decision_biased", "fairness_biased.json")
    print(
        f"[step3] fairness contrast — "
        f"fair: {fair['n_flagged_discriminated']}/{fair['n_protected_individuals']} flagged "
        f"(mean_diff {fair['mean_org_diff']}) | "
        f"biased: {biased['n_flagged_discriminated']}/{biased['n_protected_individuals']} flagged "
        f"(mean_diff {biased['mean_org_diff']})"
    )
    return {"fair": fair, "biased": biased}
