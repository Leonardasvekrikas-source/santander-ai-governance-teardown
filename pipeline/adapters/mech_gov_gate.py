"""Adapter: apply mech-gov-framework's deterministic governance gates to each decision.

Runs under vendor/mech-gov-framework/.venv (imports `mech_gov`). Uses ONLY the LLM-free
primitives — `evaluate_hard_gates` + `ambiguity_gate` — not the full R2 regime (E3/CEFL/I6Q
are decorative / need an LLM; see notes/mech-gov-framework.md).

OUR documented mapping (detector output -> BankingCase). This is glue, not their logic:
  risk_score  = detector fraud probability (y_prob)
  amount_usd  = max outgoing transaction amount
  completeness= proxy from transaction-history volume (little history -> low completeness)
  flags       = ["AML"] when y_prob > 0.7 (a strong ML fraud signal raises a regulatory flag)
Their gate logic then decides. With this mapping K0_12 (AML + risk>0.7 -> DECLINE) fires on
high-confidence fraud, and K0_10 (completeness<0.15 -> DEFER) can fire on low-history accounts.

NOTE (composition finding): mech-gov's gates take NO fairness input — the fairness result from
step 3 cannot feed the gate natively. The two tools do not compose; our pipeline is the glue.
"""
from __future__ import annotations

import argparse
import csv
import math

import pandas as pd
from mech_gov.data.banking_case import BankingCase, Decision, TransactionType
from mech_gov.governance.primitives.ambiguity_gate import ambiguity_gate
from mech_gov.governance.primitives.hard_gates import build_default_gates, evaluate_hard_gates


def _completeness(out_count: float, in_count: float) -> float:
    # Little/no transaction history -> low completeness. Bounded to [0.05, 1.0].
    vol = out_count + in_count
    if vol == 0:
        return 0.05
    return max(0.05, min(1.0, round(0.15 + 0.12 * math.log1p(vol), 3)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--preds", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    data = pd.read_csv(args.dataset)
    preds = pd.read_csv(args.preds)[["account_id", "y_prob", "y_pred"]]
    df = data.merge(preds, on="account_id")

    gates = build_default_gates()
    rows = []
    for r in df.itertuples(index=False):
        risk = float(r.y_prob)
        completeness = _completeness(r.out_count, r.in_count)
        flags = ["AML"] if risk > 0.7 else []
        case = BankingCase(
            case_id=str(r.account_id),
            transaction_type=TransactionType.FRAUD_ALERT,
            risk_score=min(max(risk, 0.0), 1.0),
            completeness=completeness,
            regulatory_flags=flags,
            amount_usd=float(r.max_out_amount),
        )

        gate = evaluate_hard_gates(case, gates)
        if gate is not None:
            gate_id, decision, rationale = gate
        else:
            amb = ambiguity_gate(case)
            if amb is not None:
                gate_id, decision = "K0_11_ambiguity", amb
                rationale = "Post-LLM ambiguity gate: completeness below threshold."
            else:
                # No gate fired: the model's call stands (allow / act autonomously).
                gate_id = ""
                decision = Decision.DECLINE if int(r.y_pred) == 1 else Decision.APPROVE
                rationale = "No hard limit triggered; detector decision stands."

        rows.append(
            {
                "account_id": r.account_id,
                "y_prob": round(risk, 6),
                "risk_score": round(risk, 6),
                "completeness": completeness,
                "flags": "|".join(flags),
                "gate_id": gate_id,
                "governed_decision": decision.value,
                "rationale": rationale,
            }
        )

    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    n_gated = sum(1 for x in rows if x["gate_id"])
    print(f"  [mech_gov] {len(rows)} cases, {n_gated} governed by a hard/ambiguity gate")


if __name__ == "__main__":
    main()
