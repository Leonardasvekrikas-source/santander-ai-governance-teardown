"""Step 1 — generate synthetic fraud data with `gen-fraud-graph`, then derive a per-account
tabular dataset for the (tabular) detector.

Vendored tool: vendor/gen-fraud-graph (own venv, invoked via subprocess).

CONTRACT
  in:  none
  out: a dataset (frame or path) with features + a fraud label + at least one attribute
       usable as a protected attribute for the fairness step.

DESIGN NOTES
  - We aggregate the transaction GRAPH (normal + fraud edges) into per-account features so a
    plain LightGBM detector can consume it. We are NOT training a GNN (out of scope).
  - Label `is_fraud` = the account belongs to a fraud ring (fraud_cases.involved_accounts).
  - gen-fraud-graph ships NO protected attribute, so we SYNTHESIZE one (seeded, Bernoulli 0.5,
    independent of features). This is stated loudly; it is our addition, not their data.
  - The 768-d edge embeddings are random noise for the `fake` provider — ignored here.
  - Known caveat (see notes/gen-fraud-graph.md): fraud edges all have amount == 9999, so the
    label is trivially separable. That is reported honestly downstream, not hidden.
"""
from __future__ import annotations

import shutil

import numpy as np
import pandas as pd

from pipeline import config

SCALE = 0.0002  # ~2,000 accounts / ~18,000 transactions — small, enough signal for the slice


def _read_concat(glob_dir, pattern) -> pd.DataFrame:
    files = sorted(glob_dir.glob(pattern))
    if not files:
        return pd.DataFrame()
    return pd.concat((pd.read_csv(f) for f in files), ignore_index=True)


def run():
    raw = config.RAW_DIR
    if raw.exists():
        shutil.rmtree(raw)
    raw.mkdir(parents=True, exist_ok=True)

    # 1. Generate the graph in gen-fraud-graph's OWN venv (seeded there for reproducibility).
    config.run_adapter(
        "gen-fraud-graph",
        "gen_fraud_graph_run.py",
        ["--scale", SCALE, "--out", raw, "--seed", config.SEED],
    )

    # 2. Load the graph CSVs.
    accounts = _read_concat(raw / "accounts", "accounts_*.csv")
    tx_normal = _read_concat(raw / "transactions", "transactions_*.csv")
    tx_fraud = pd.read_csv(raw / "fraud" / "transactions_fraud.csv")
    fraud_cases = pd.read_csv(raw / "fraud" / "fraud_cases.csv")
    if accounts.empty or tx_normal.empty:
        raise RuntimeError(
            f"gen-fraud-graph produced no usable data under {raw}. Not fabricating a "
            f"fallback (fail loud — see README, Methodology). Check the generator output."
        )

    # A real detector sees ALL transactions, including the suspicious ones — aggregate both.
    edges = pd.concat([tx_normal, tx_fraud], ignore_index=True)[["src_id", "dst_id", "amount"]]

    # 3. Per-account features from the graph.
    out_g = edges.groupby("src_id")["amount"]
    in_g = edges.groupby("dst_id")["amount"]
    feats = pd.DataFrame({"account_id": accounts["account_id"]}).set_index("account_id")
    feats["out_count"] = out_g.count()
    feats["in_count"] = in_g.count()
    feats["total_out_amount"] = out_g.sum()
    feats["mean_out_amount"] = out_g.mean()
    feats["max_out_amount"] = out_g.max()
    feats["max_in_amount"] = in_g.max()
    feats["distinct_dst"] = edges.groupby("src_id")["dst_id"].nunique()
    feats = feats.fillna(0.0)
    # account-level signals the generator provides
    feats = feats.join(accounts.set_index("account_id")[["balance", "risk_score"]])

    # 4. Label: account is part of a fraud ring.
    fraud_accts: set[str] = set()
    for involved in fraud_cases["involved_accounts"]:
        fraud_accts.update(str(involved).split("|"))
    feats["is_fraud"] = feats.index.isin(fraud_accts).astype(int)

    # 5. Synthesize a protected attribute — seeded, independent of features/label. OUR addition.
    rng = np.random.default_rng(config.SEED)
    feats["protected"] = rng.integers(0, 2, size=len(feats))

    df = feats.reset_index()
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = config.DATA_DIR / "dataset.csv"
    df.to_csv(out_csv, index=False)

    n_fraud = int(df["is_fraud"].sum())
    print(
        f"[step1] {len(df)} accounts, {n_fraud} fraud ({100 * n_fraud / len(df):.1f}%), "
        f"protected split {df['protected'].mean():.2f}; wrote {out_csv}"
    )
    return out_csv
