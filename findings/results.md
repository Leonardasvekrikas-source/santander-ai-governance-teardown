# Results

Honest measurement. Includes the runs that went badly. No cherry-picking. This file is
also the *seed* a future paper would grow from — so keep it clean and quantitative.

**Run config:** seed 42, gen-fraud-graph scale 0.0002 → 2,000 accounts / ~18k transactions,
48 fraud accounts (2.4%), single run. LLM backend for the report: local Ollama `gpt-oss:20b`
via llm_bridge's OpenAI-compatible path.

## Baseline
The dumb baselines the fancy tools must beat — measured on a held-out 30% test split (600
accounts) BEFORE any governance claim.

| Rule | F1 | AUC | MCC |
|---|---|---|---|
| `max_out_amount >= 500` (dumb amount threshold) | **1.000** | **1.000** | **1.000** |
| gen-fraud-graph's own `risk_score >= 0.5` | 0.036 | 0.473 | −0.032 |

Two findings, stated plainly:
1. The amount rule is **perfect** — because gen-fraud-graph injects every fraud edge at exactly
   `amount == 9999` while normal edges are ≤ 500 (no overlap). The fraud is trivially
   separable; this is a property of the *data*, not a modelling achievement.
2. The generator's own `risk_score` is **worse than random** (AUC 0.47) — it is uniform noise,
   uncorrelated with ring membership. A "risk score" that carries no risk signal.

## Detector
- Small LightGBM (50 trees), same test split.

| Model | F1 | AUC | MCC |
|---|---|---|---|
| LightGBM | 1.000 | 1.000 | 1.000 |

**The fancy detector only ties the dumb amount rule (1.0 vs 1.0).** On this data a one-line
threshold is as good as a gradient-boosted model — because the task is trivial. No overclaiming:
LightGBM adds nothing here, and we say so.

## Fairness (mutatis-mutandis)
Single-attribute situation testing over a *synthesized* protected attribute (seeded,
independent of features — ours, not the tool's data), k = 20. Run on both the honest detector
decisions and a deliberately biased variant (protected PASSes flipped to FLAG at p = 0.2, 202
flips) to test whether the tool actually detects discrimination.

| Decisions audited | Individuals flagged | mean org_diff |
|---|---|---|
| `decision_fair` (honest detector) | **1 / 1002** | 0.000 |
| `decision_biased` (injected bias) | **973 / 1002** | 0.202 |

The tool cleanly separates fair from biased — it genuinely does situation testing, not just
exit-0. (Consistent with the teardown check: 40/40 on a rigged set, 0/40 on a fair one.)
Caveat: only the single-attribute path works; `run_mul` and `include_centers` crash.

## Governance gate (mech-gov-framework)
Deterministic LLM-free primitives only (`evaluate_hard_gates` + `ambiguity_gate`). Detector
output mapped to a `BankingCase` by our documented heuristic (y_prob→risk; y_prob>0.7→AML flag).

| Governed decision | Count |
|---|---|
| APPROVE (no gate; detector call stands) | 1,952 |
| DECLINE (hard gate **K0_12** fired) | 48 |

The hard limit fires on all 48 high-confidence fraud cases (AML flag + risk > 0.7 → automatic
DECLINE). The gate demonstrably *does something* — it is not a pass-through.

**Composition finding:** mech-gov's gates take **no fairness input**. The step-3 fairness
result cannot feed the gate natively — the fairness tool and the governance tool do not compose;
our pipeline is the glue that carries the fairness result forward (into the report) by hand.

## Report (llm_bridge)
Local `gpt-oss:20b` drafted a governed decision report for the declined case `acc_13` (656
tokens). It was **on-policy and faithful** to the provided facts (decision, gate K0_12, risk
0.997, fairness audit 1/1002 all reproduced correctly; no invented names/amounts/laws). Minor:
it added procedural boilerplate not in the inputs ("customer is notified", "transaction is
logged") — harmless, but not grounded in the facts (noted in what-broke.md). The verbatim
facts are appended to every report for audit, so any drift is visible.

## Reproducibility note
Single seed (42) for v1. Our gen-fraud-graph adapter seeds the global RNG before generation,
so `data/dataset.csv` is **identical across runs** (verified) — this fixes gen-fraud-graph's
own non-determinism without editing vendored code. Multi-seed variance + a second dataset are
the deliberate later layer for the paper — not part of v1.

## One-paragraph honest summary
The slice composes end to end, but the headline is sober: the synthetic data makes fraud
detection trivial (a one-line rule ties LightGBM), so the *detector* proves nothing here. The
two governance tools that carry real weight — mutatis-mutandis situation testing and
mech-gov's deterministic hard gates — genuinely work: the first distinguishes fair from biased
decisions, the second declines every high-risk case. But they do **not** compose with each
other natively (no shared interface; we glue them), and the "smart" layers around them add
little (the generator's risk_score is noise; the detector is redundant; mech-gov's E3/CEFL
machinery was skipped as decorative). The value is in two deterministic-ish primitives, not in
the ML.
