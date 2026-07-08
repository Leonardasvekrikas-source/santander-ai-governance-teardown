# Results

Honest measurement. Includes the runs that went badly. No cherry-picking. This file is
also the *seed* a future paper would grow from — so keep it clean and quantitative.

## Baseline
_(The dumb baseline the fancy tools must beat. Numbers here BEFORE any "X improves Y" claim.)_

## Detector
- Dataset: gen-fraud-graph synthetic, seed 42
- Fraud rate:
- Metrics under skew: F1 / AUC / MCC

## Fairness (mutatis-mutandis)
_(What it reported. Did the decision change under protected-attribute flips?)_

## Governance gate (mech-gov-framework)
_(What passed the gate, what got blocked, what a "hard limit" actually did.)_

## Report (llm_bridge)
_(Did the governed report come out on-policy? Anything leak past a guardrail?)_

## Reproducibility note
Single seed (42) for v1. Multi-seed variance + a second dataset are the deliberate later
layer for the paper — not part of v1.
