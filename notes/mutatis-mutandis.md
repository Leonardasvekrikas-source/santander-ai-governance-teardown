# mutatis-mutandis

**Governance question it addresses:** Is it fair / non-discriminatory? (individual
discrimination testing).
**One-line claim (from their README):** Situation-testing estimator with counterfactual
comparators — "Auditing a decision rule for discrimination against a protected group."
**Link:** https://github.com/SantanderAI/mutatis-mutandis

## What it actually does
Research code accompanying the paper *Mutatis Mutandis: Revisiting the Comparator in
Discrimination Testing* (Álvarez & Ruggieri). The importable part is the
`situation_testing` package — a k-NN **situation testing** estimator (`SituationTesting`):

For each individual in the protected group, it finds the *k* nearest neighbours within the
protected group (control) and within the non-protected group (test), using a mixed-type
distance (`kdd2011dist`: normalized Manhattan for continuous/ordinal, overlap for nominal).
It then compares the rate of the *negative* outcome in each neighbourhood: `diff = p1 - p2`
(protected neg-rate − non-protected neg-rate). A positive diff beyond `tau` → discrimination
("cfST: Yes"), with a one-sided Wald confidence interval. A **counterfactual** variant
(`cfST`) draws the test centre from a counterfactual twin dataset (`cf_df`) instead of the
factual data, and additionally codes per-individual "counterfactual unfairness" (0/1/2).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/img/matched-pairs-dark.svg">
  <img alt="Two near-identical cases differing only in group receive opposite decisions and get flagged; tally bars show 1 of 1002 flagged for the known-fair oracle versus 973 of 1002 for the known-biased one." src="../docs/img/matched-pairs-light.svg" width="680">
</picture>

*Situation testing in one picture — and our two control oracles from the pipeline run.*

The rest of the repo is the paper's Law School case study: an R script + Stan model to build
the counterfactual data (`get_cf_data_law_school.R`, `law_school_train.stan`), an experiment
driver (`run_exp_law_school.py`), a notebook for figures, and committed `results/`+`figures/`.
The Law School dataset itself is **not** redistributed — you fetch it yourself.

## Does it run?
- [x] Installs cleanly in its own env (`uv pip install -e '.[dev]'`, Python 3.12)
- [x] Runs the documented example (the Python `SituationTesting` API)
- [x] Does what it claims — **for the single-attribute path only** (see below)

Notes:
- `pytest` — **13 passed, 89% coverage** (coverage gate is 80, met).
- **Functional validity check** (not just exit 0): built a matched dataset where F and M
  have identical score distributions but F is systematically denied. The estimator flagged
  **40/40** protected individuals (org_diff=1.0, cfST=Yes); on a fair score-based rule it
  flagged **0/40** (org_diff=0.0). So the core standard-ST method genuinely detects
  individual discrimination and correctly stays silent when there is none. This is real.
- **Did NOT run** the R/Stan counterfactual-data pipeline (no R on this box; README says
  "Under the current setup, the RStan models are not required"). We only exercise the Python
  package — the part the pipeline would integrate. `results/`+`figures/` are committed
  precomputed outputs, so I can't independently attest to their regeneration.

## Solid or half-baked?
**Genuine academic research code — not autoresearch-generated — but with real, shipped bugs
in its secondary features and a test suite whose green CI is misleading.**

Provenance: authored by José M. Álvarez, ported from his own research repo
(`cc-jalvarez/revisiting-the-comparator`). History is thin (initial release 2026-06-17, then
mostly CI/deps/security chores + one author README revision). No autoresearch/ralph smell —
this is a human researcher's code. But it carries the classic research-code failure mode:
the exact path used in the paper works; everything around it is fragile or broken.

Three concrete defects, all confirmed empirically on the declared dependency (pandas ≥ 2.0;
installed 3.0.3), all in **untested** lines:

1. **`run_mul` (multidimensional testing) is completely non-functional.** It crashes at entry
   (`situation_testing.py:118`, `self.df[[sensitive_att]]` with a *list* argument → pandas
   reads it as a tuple key → `KeyError`). Even past that, `run_mul` has a **`return` inside
   its `for` loop** (line 133) so it would only ever process the first attribute. This is
   striking because "From Single to **Multidimensional** Discrimination" is the title of the
   very JAIR paper the README cites — the multidimensional entry point does not run.
2. **The `include_centers=True` counterfactual path is dead on arrival.** Line 185 calls
   `DataFrame.append`, **removed in pandas 2.0**. Repo requires pandas ≥ 2.0, so this raises
   `AttributeError: 'DataFrame' object has no attribute 'append'`. Confirmed.
3. **Misleading coverage.** 89% coverage / green CI, but the *only* uncovered lines
   (118-133, 184-193) are exactly the two broken paths above. The freshly-written toy tests
   exercise only the happy single-attribute path, giving false confidence that the tool is
   solid end-to-end.

Methodological quirks (not crashes, but worth flagging for anyone trusting the numbers):
- **Two separate scalers.** `setup_baseline` fits a *fresh* `StandardScaler` on `df` and
  *another* on `cf_df` (lines 77-81), so factual and counterfactual features end up on
  different scales — distances between them (the whole point of cfST) are then computed
  across inconsistent units.
- **Divisor over-counts.** `kdd2011dist` divides the summed distance by the *total* attribute
  count including the sensitive attribute, even though the sensitive attribute is excluded
  from `relevant_atts` at run time — so distances are systematically scaled down.
- **Fragile + stateful attribute filtering.** `relevant_atts` is filtered with a substring
  test (`att not in sensitive_att`, line 168) that works only because the example names
  aren't substrings of each other, and it *mutates `self.relevant_atts` in place*, so repeated
  `run` calls with different sensitive attributes are not idempotent.

## Would it slot into a real pipeline (e.g. my OSL Pay reporting work)?
**With glue, and only the single-attribute standard-ST path.** Two integration gaps for our
fraud slice specifically:
- **No protected attribute in the data.** `gen-fraud-graph` accounts have balance/risk_score/
  name only — no gender/race/age. To run a fairness test we must *synthesize* a protected
  attribute onto accounts (and decide how, honestly, it relates to the fraud label). That's a
  design choice to surface in pipeline planning, not gloss over.
- **cfST needs a counterfactual twin dataset** produced by the paper's causal (R/Stan)
  model — we won't have that for synthetic fraud data. So we'd use plain standard ST, or
  fabricate a `cf_df`, and say which.
Avoid `run_mul` and `include_centers=True` entirely (both broken). For OSL-Pay-style work it
could audit a single-axis protected group, but the multidimensional feature you'd likely want
is exactly the broken one.

## Verdict
**rough** — the core single-attribute situation-testing estimator genuinely works and
correctly detects discrimination, but it is one working path surrounded by shipped, untested
bugs: the headline *multidimensional* entry point (`run_mul`) crashes, the `include_centers`
counterfactual path is dead on pandas ≥ 2.0, and the green 89% CI hides exactly those gaps.
Usable in the pipeline only on its happy path, with a synthesized protected attribute.
