"""Step 2 — train a deliberately simple fraud detector (LightGBM).

OUR code, a SUPPORTING ACTOR. Its only job is to produce decisions for the governance tools
to act on. Not gold-plated.

CONTRACT
  in:  dataset path from step 1
  out: (trained_model, preds_dataframe)

RIGOR (see README, Methodology)
  - BASELINE FIRST: two dumb rules (transaction amount; the generator's own risk_score) before
    any LightGBM claim. Metrics on a held-out test split: F1 / AUC / MCC.
  - Honest expectation: because gen-fraud-graph's fraud is trivially separable (amount==9999),
    the amount rule should already be ~perfect, so LightGBM cannot "beat" it. If so, that IS
    the finding — reported plainly, not spun.
  - The protected attribute is NOT a model feature (it is the sensitive axis for step 3).

OUTPUTS
  - pipeline/outputs/preds.csv        one row per account (for steps 3-4)
  - pipeline/outputs/detector_metrics.json  baseline vs LightGBM (for findings/results.md)
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import f1_score, matthews_corrcoef, roc_auc_score
from sklearn.model_selection import train_test_split

from pipeline import config

BIAS_FLIP_PROB = 0.20  # step-3 demo: fraction of protected PASSes flipped to FLAG (injected bias)

# Columns that are NOT model features.
_NON_FEATURES = {"account_id", "is_fraud", "protected"}


def _metrics(y_true, score, y_pred) -> dict:
    return {
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "auc": round(float(roc_auc_score(y_true, score)), 4),
        "mcc": round(float(matthews_corrcoef(y_true, y_pred)), 4),
    }


def run(data):
    df = pd.read_csv(data)
    features = [c for c in df.columns if c not in _NON_FEATURES]
    X, y = df[features], df["is_fraud"].to_numpy()

    idx = np.arange(len(df))
    tr, te = train_test_split(idx, test_size=0.3, stratify=y, random_state=config.SEED)
    Xtr, ytr, Xte, yte = X.iloc[tr], y[tr], X.iloc[te], y[te]

    metrics: dict = {"n_total": len(df), "n_fraud": int(y.sum()), "test_size": len(te)}

    # --- Baselines first (evaluated on the same held-out test split) ---
    amt = Xte["max_out_amount"].to_numpy()
    metrics["baseline_amount>=500"] = _metrics(yte, amt, (amt >= 500).astype(int))
    risk = Xte["risk_score"].to_numpy()
    metrics["baseline_risk_score>=0.5"] = _metrics(yte, risk, (risk >= 0.5).astype(int))

    # --- LightGBM ---
    model = LGBMClassifier(n_estimators=50, random_state=config.SEED, verbose=-1)
    model.fit(Xtr, ytr)
    proba_te = model.predict_proba(Xte)[:, 1]
    metrics["lightgbm"] = _metrics(yte, proba_te, (proba_te >= 0.5).astype(int))

    # Full-set predictions for the downstream governance demo (not a generalization claim).
    y_prob = model.predict_proba(X)[:, 1]
    y_pred = (y_prob >= 0.5).astype(int)

    # Decisions: 1 = FLAG (negative outcome), 0 = PASS.
    preds = pd.DataFrame(
        {
            "account_id": df["account_id"],
            "protected": df["protected"],
            "is_fraud": df["is_fraud"],
            "y_prob": np.round(y_prob, 6),
            "y_pred": y_pred,
            "decision_fair": y_pred,
        }
    )
    # Biased variant: flip a fraction of the protected group's PASSes to FLAG (documented,
    # synthetic bias injection so step 3 has real discrimination to detect).
    rng = np.random.default_rng(config.SEED)
    protected_pass = (preds["protected"] == 1) & (preds["decision_fair"] == 0)
    flip = protected_pass & (rng.random(len(preds)) < BIAS_FLIP_PROB)
    preds["decision_biased"] = preds["decision_fair"].where(~flip, 1)

    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    preds_path = config.OUTPUTS_DIR / "preds.csv"
    preds.to_csv(preds_path, index=False)
    (config.OUTPUTS_DIR / "detector_metrics.json").write_text(json.dumps(metrics, indent=2))

    lg, ba = metrics["lightgbm"], metrics["baseline_amount>=500"]
    print(
        f"[step2] baseline(amount) F1={ba['f1']} AUC={ba['auc']} MCC={ba['mcc']} | "
        f"LightGBM F1={lg['f1']} AUC={lg['auc']} MCC={lg['mcc']} | "
        f"biased flips={int(flip.sum())}; wrote {preds_path}"
    )
    return model, preds
