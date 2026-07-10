# Diagrams

Seven diagrams, each in a light and dark variant, all standalone SVG under [`img/`](./img).
Every number in them is the repo's own: sourced from [`findings/results.md`](../findings/results.md)
and [`findings/what-broke.md`](../findings/what-broke.md), single seeded run (seed 42,
2,000 accounts / 48 fraud).

## 1. Stack vs drawer
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/stack-vs-drawer-dark.svg">
  <img alt="Left: four tools drawn flush as a stack where outputs snap into inputs. Right: the same four tools spaced apart, each in its own environment, joined only by a bar labeled your adapters." src="img/stack-vs-drawer-light.svg" width="680">
</picture>

The project's thesis: we expected a stack — one tool per governance question, composing — and
found a drawer of standalone tools whose only integration layer is the one you write yourself.

## 2. The missing wire
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/pipeline-missing-wire-dark.svg">
  <img alt="The five pipeline stages joined by adapter arrows; a dashed wire from the fairness tool toward the governance gate stops at a closed port because the gate exposes no fairness input." src="img/pipeline-missing-wire-light.svg" width="680">
</picture>

The one slice we wired end to end — and the connection that cannot be made: mech-gov's gate
takes only a `BankingCase`, so the fairness verdict has no port into the decision it should
inform.

## 3. The amount void
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/amount-void-dark.svg">
  <img alt="A to-scale number line from 0 to 10,000: normal amounts form a thin band between 10 and 500, every fraud amount sits at exactly 9,999, and the space between is empty." src="img/amount-void-light.svg" width="680">
</picture>

Why the detector's perfect score means nothing: normal amounts live in 10–500, every fraud
edge is exactly 9,999, and any boundary in the void between scores 100%.

## 4. The laundering ring
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/laundering-ring-dark.svg">
  <img alt="A five-account laundering ring with directed edges and a thicker closing edge completing the cycle, next to ordinary two-account traffic; ring edges carry 9,999 and suspicious memos, normal edges 10 to 500 and everyday memos." src="img/laundering-ring-light.svg" width="680">
</picture>

The structure is real (10/10 rings close, depths 4–7) — but every ring edge is stamped with
the same amount and a memo from a disjoint "suspicious" vocabulary, so the graph is never
needed to find it.

## 5. Matched pairs
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/matched-pairs-dark.svg">
  <img alt="Two near-identical cases differing only in group receive opposite decisions and get flagged; tally bars show 1 of 1002 flagged for the known-fair oracle versus 973 of 1002 for the known-biased one." src="img/matched-pairs-light.svg" width="680">
</picture>

How situation testing works (the card values are illustrative), and what it measured on our
controls: 1/1002 flagged for the known-fair oracle vs 973/1002 for the known-biased one —
tool validation, not a fairness audit.

## 6. The bootstrap CI
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/bootstrap-ci-dark.svg">
  <img alt="Histogram of 10,000 bootstrap resamples of the risk_score AUC, centered near 0.44, with the 95 percent interval 0.354 to 0.524 bracketed and the 0.5 coin-flip line inside it." src="img/bootstrap-ci-light.svg" width="680">
</picture>

The generator's bundled `risk_score`: point estimate 0.438, 95% CI [0.354, 0.524] — 0.5 is
inside the interval, so the honest claim is "no detectable signal", not "worse than random".
Artifact: [`../findings/bootstrap_auc.txt`](../findings/bootstrap_auc.txt).

## 7. The stale venv
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/stale-venv-dark.svg">
  <img alt="Side by side: on the author's machine the adapter's pandas import succeeds only because of a stale leftover install; on a fresh clone pandas is nowhere and the import breaks with ModuleNotFoundError." src="img/stale-venv-light.svg" width="680">
</picture>

Our own bug, drawn honestly: the adapter imported pandas that no env spec declared; a stale
leftover made it run locally, and the fresh-clone stranger test broke the same day the repo
went public.
