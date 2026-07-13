"""Dataset verification: the teardown's two headline checks, runnable on demand.

Promotes the label-recovery and ring-closure checks (run inline during the
verification passes and recorded in findings/results.md) into a committed script,
plus the seed-42 run invariants. Paths come from pipeline.config; run after
`make pipeline` (step 1 must have produced data/). Exits nonzero on any failure —
no silent half-states.

Run: uv run python scripts/verify_dataset.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402

from pipeline import config  # noqa: E402

EXPECTED_ACCOUNTS = 2000  # seed-42, scale 0.0002 run config (findings/results.md)
EXPECTED_FRAUD = 48


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    sys.exit(1)


def main() -> None:
    dataset_csv = config.DATA_DIR / "dataset.csv"
    fraud_dir = config.RAW_DIR / "fraud"
    for p in (dataset_csv, fraud_dir / "fraud_cases.csv", fraud_dir / "transactions_fraud.csv"):
        if not p.exists():
            fail(f"{p} not found — generate the data first (`make pipeline`, step 1).")

    failures = 0

    # 1. Label recovery: is_fraud == (max_out_amount >= 500), 0 mismatches expected.
    df = pd.read_csv(dataset_csv)
    mismatches = int((df["is_fraud"] != (df["max_out_amount"] >= 500).astype(int)).sum())
    print(f"[label-recovery] rows={len(df)} mismatches={mismatches}")
    if mismatches:
        print("FAIL: label is no longer a pure max_out_amount threshold.")
        failures += 1

    # 2. Ring closure: every declared ring's consecutive pairs (incl. last->first)
    #    exist as fraud edges.
    cases = pd.read_csv(fraud_dir / "fraud_cases.csv")
    edges = pd.read_csv(fraud_dir / "transactions_fraud.csv")
    edge_set = set(zip(edges["src_id"], edges["dst_id"]))
    broken = 0
    for _, row in cases.iterrows():
        ring = row["involved_accounts"].split("|")
        expected = list(zip(ring, ring[1:] + ring[:1]))
        missing = [p for p in expected if p not in edge_set]
        status = "CLOSED" if not missing else f"BROKEN missing={missing}"
        print(f"[ring-closure] {row['pattern_id']}: depth={row['depth']} -> {status}")
        if missing or len(ring) != row["depth"]:
            broken += 1
    print(f"[ring-closure] {len(cases) - broken}/{len(cases)} rings closed")
    if broken:
        print("FAIL: at least one declared ring does not close.")
        failures += 1

    # 3. Invariants of the seeded run.
    n_fraud = int(df["is_fraud"].sum())
    depth_sum = int(cases["depth"].sum())
    print(f"[invariants] accounts={len(df)} fraud={n_fraud} "
          f"fraud_edges={len(edges)} sum_of_depths={depth_sum}")
    if len(df) != EXPECTED_ACCOUNTS:
        print(f"FAIL: expected {EXPECTED_ACCOUNTS} accounts, got {len(df)}.")
        failures += 1
    if n_fraud != EXPECTED_FRAUD:
        print(f"FAIL: expected {EXPECTED_FRAUD} fraud accounts, got {n_fraud}.")
        failures += 1
    if len(edges) != depth_sum:
        print("FAIL: fraud edge count != sum of declared ring depths (stray fraud edges).")
        failures += 1

    if failures:
        sys.exit(1)
    print("OK: all dataset checks passed.")


if __name__ == "__main__":
    main()
