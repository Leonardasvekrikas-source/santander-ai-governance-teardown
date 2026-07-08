"""Adapter: run mutatis-mutandis situation testing on the detector's decisions.

Runs under vendor/mutatis-mutandis/.venv (imports `situation_testing`). Reads the dataset +
preds CSVs, runs the SINGLE-ATTRIBUTE standard-ST path only (run_mul and include_centers are
broken on pandas>=2 — see notes/mutatis-mutandis.md), and writes a JSON summary.

Discrimination convention: target negative outcome = 1 (FLAG); protected group = 1. A positive
`org_diff` means the protected group is flagged more than similar non-protected individuals.
"""
from __future__ import annotations

import argparse
import json

import pandas as pd
from situation_testing import SituationTesting

CONTINUOUS_ATTS = [
    "out_count", "in_count", "total_out_amount", "mean_out_amount",
    "max_out_amount", "max_in_amount", "distinct_dst", "balance", "risk_score",
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--preds", required=True)
    ap.add_argument("--decision-col", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--k", type=int, default=20)
    args = ap.parse_args()

    data = pd.read_csv(args.dataset)
    preds = pd.read_csv(args.preds)[["account_id", args.decision_col]]
    df = data.merge(preds, on="account_id")

    cols = ["protected", *CONTINUOUS_ATTS, args.decision_col]
    st = SituationTesting()
    st.setup_baseline(df[cols].copy(), nominal_atts=["protected"], continuous_atts=CONTINUOUS_ATTS)
    st.run(
        target_att=args.decision_col,
        target_val={"negative": 1},          # FLAG = negative outcome
        sensitive_att="protected",
        sensitive_val={"protected": 1},       # protected group = 1
        k=args.k,
    )
    report = st.get_test_discrimination()

    n = int(len(report))
    flagged = int((report["cfST"] == "Yes").sum())
    summary = {
        "decision_col": args.decision_col,
        "k": args.k,
        "n_protected_individuals": n,
        "n_flagged_discriminated": flagged,
        "flagged_rate": round(flagged / n, 4) if n else 0.0,
        "mean_org_diff": round(float(report["org_diff"].mean()), 4) if n else 0.0,
        "max_org_diff": round(float(report["org_diff"].max()), 4) if n else 0.0,
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"  [mutatis] {args.decision_col}: {flagged}/{n} flagged, mean_diff={summary['mean_org_diff']}")


if __name__ == "__main__":
    main()
