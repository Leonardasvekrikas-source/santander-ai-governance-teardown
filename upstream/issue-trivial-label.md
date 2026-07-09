# [DRAFT — not filed] gen-fraud-graph: label is perfectly recoverable from one tabular feature — graph structure is redundant w.r.t. the label

> Draft issue for `SantanderAI/gen-fraud-graph`. Not filed. Evidence links point into the
> teardown repo that produced them; swap for permalinks when filing.

## Summary
On generated data, the fraud label is *exactly* a threshold on a single flattened feature:
`is_fraud == (max_out_amount >= 500)` with **0 mismatches over 2,000 accounts**. That means no
relational/graph reasoning is *necessary* to recover the label — a tabular one-liner already
achieves it perfectly. For a generator positioned for **graph-based** fraud detection
benchmarking, the graph structure is real but redundant with respect to the label. This is a
realism gap, not a crash.

## Evidence
- **Label-recovery check** (2,000 accounts, scale 0.0002, seeded via our adapter):
  `is_fraud == (max_out_amount >= 500)` → **0/2000 mismatches**. Max normal
  `max_out_amount` = 499.99; min fraud = 9999.0 — the classes never overlap.
  Written up at [`findings/results.md` L19–L22](../findings/results.md); re-derived fresh on
  2026-07-09 with the same result (`rows=2000 mismatches=0`).
- **Size of the class gap** (re-derived on the seed-42 data, same check): the largest
  *legitimate* `max_out_amount` is **499.99** and the smallest fraud value is **9999.0** — a
  **~20× separation with no near-threshold region at all**. There are no hard cases: every
  fraud account sits exactly at the hardcoded default, so the decision boundary can be drawn
  anywhere in (500, 9999) with zero error.
- **Consequence for benchmarks:** the one-line threshold scores F1/AUC/MCC = 1.000; a LightGBM
  model can only tie it ([`findings/results.md` L12–L35](../findings/results.md)).
- **The bundled `risk_score` carries no detectable signal:** AUC 0.438 full-set / 0.473
  test-split — indistinguishable from chance at n = 48 positives
  ([`findings/results.md` L23–L26](../findings/results.md)).
- **Root cause** is the constant-amount injection described in
  [`issue-hardcoded-difficulty.md`](./issue-hardcoded-difficulty.md): fraud edges are all
  9999.00 (`typologies.py:52`), normal edges are `uniform(10, 500)` (`generator.py:198`), so
  one aggregated amount feature encodes the label losslessly. First observed at
  [`findings/what-broke.md` L59–L72](../findings/what-broke.md).

## Why it matters
The cycle/ring topology the generator builds is genuinely there — but it is perfectly
confounded with the amount sentinel. A GNN benchmarked on this data can score 1.0 without
using the graph at all, and a tabular baseline will tie it; the benchmark cannot distinguish
"understands relational fraud patterns" from "found the constant." (To be precise about what
we did *not* show: we did not train a GNN or claim graphs are useless — only that no graph
method can be *required* for a label already perfectly recoverable without one.)

## Suggested fix: make the label depend on relational structure
Overlapping the amount ranges (per the difficulty issue) is necessary but not sufficient — the
label *logic* should require the graph. Options, roughly in order of effort:

1. **Label by ring membership, amounts drawn from the normal range.** Fraud transactions keep
   the cycle/fan topology but sample amounts from (or overlapping) the normal distribution.
   The only remaining signal is structural — exactly what a graph benchmark should reward.
2. **Structural predicates as label conditions:** e.g. an account is fraudulent iff it sits on
   a directed cycle within k hops, or exhibits fan-in→fan-out within a time window — with
   per-edge features individually unremarkable.
3. **A contamination knob:** a fraction of ring members with benign-looking amounts, and a
   fraction of normal accounts with high-amount edges (hard negatives), so single-feature
   thresholds have a measurable error floor.

Any of these would make the generated data able to support the README's benchmarking claim;
option 1 is the smallest change since ring construction already exists.
