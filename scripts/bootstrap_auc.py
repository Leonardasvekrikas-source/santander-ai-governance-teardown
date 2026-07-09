"""Bootstrap CI for the full-set AUC of gen-fraud-graph's bundled `risk_score`.

Input: data/dataset.csv — produced by the seed-42 pipeline (step 1, `make pipeline`);
byte-identical across runs thanks to the adapter-level seeding
(pipeline/adapters/gen_fraud_graph_run.py). This script backs the CI cited in
findings/results.md ("The generator's bundled risk_score carries no detectable signal")
with a committed, reproducible artifact — see findings/bootstrap_auc.txt for the logged
output and findings/what-broke.md ("Verification pass (2026-07-09)") for why it exists.

Method: full-set AUC(is_fraud, risk_score) over all rows (the population behind the
0.438 claim), then a nonparametric bootstrap over rows: B resamples of size n drawn with
replacement, 95% percentile CI. Degenerate resamples (all-positive or all-negative, where
AUC is undefined) are skipped EXPLICITLY and counted — never silently imputed.

Run: uv run python scripts/bootstrap_auc.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

B = 10_000            # bootstrap resamples
BOOTSTRAP_SEED = 42   # fixed; same seed -> same CI, per the repo's reproducibility bar
DATASET = Path(__file__).resolve().parent.parent / "data" / "dataset.csv"


def main() -> None:
    if not DATASET.exists():
        raise SystemExit(
            f"ERROR: {DATASET} not found. Generate it first with the seed-42 pipeline "
            f"(`make pipeline`, step 1) — data/ is gitignored, so a fresh clone starts empty."
        )

    df = pd.read_csv(DATASET)
    y = df["is_fraud"].to_numpy()
    score = df["risk_score"].to_numpy()
    n = len(df)

    point = roc_auc_score(y, score)

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    aucs: list[float] = []
    skipped = 0  # resamples with zero positives (or zero negatives): AUC undefined
    for _ in range(B):
        idx = rng.integers(0, n, size=n)
        y_b = y[idx]
        n_pos = int(y_b.sum())
        if n_pos == 0 or n_pos == n:
            skipped += 1
            continue
        aucs.append(roc_auc_score(y_b, score[idx]))

    lo, hi = np.percentile(aucs, [2.5, 97.5])

    print(f"dataset            : {DATASET.name} (n={n}, positives={int(y.sum())})")
    print(f"point estimate     : full-set AUC(risk_score) = {point:.4f}")
    print(f"bootstrap          : B={B}, seed={BOOTSTRAP_SEED}, percentile method")
    print(f"95% CI             : [{lo:.4f}, {hi:.4f}]")
    print(f"skipped resamples  : {skipped} (degenerate: single-class, AUC undefined)")
    print(f"valid resamples    : {len(aucs)}")


if __name__ == "__main__":
    sys.exit(main())
