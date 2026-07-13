# Results

Honest measurement. Includes the runs that went badly. No cherry-picking. This file is
also the *seed* a future paper would grow from — so keep it clean and quantitative, and keep
the claims to exactly what the numbers support.

**Run config:** seed 42, gen-fraud-graph scale 0.0002 → 2,000 accounts / ~18k transactions,
48 fraud accounts (2.4%), single run. LLM backend for the report: local Ollama `gpt-oss:20b`
via llm_bridge's OpenAI-compatible path.

## Baseline
Dumb baselines, measured on a held-out 30% test split (600 accounts) BEFORE any governance claim.

| Rule | F1 | AUC | MCC |
|---|---|---|---|
| `max_out_amount >= 500` (dumb amount threshold) | **1.000** | **1.000** | **1.000** |
| gen-fraud-graph's own `risk_score >= 0.5` | 0.036 | 0.473 | −0.032 |

1. **The fraud label is a deterministic threshold on one edge feature.** On the full 2,000
   accounts, `is_fraud == (max_out_amount >= 500)` with **0 mismatches** — the label is exactly
   recoverable from a single feature (fraud ring edges are injected at a constant 9,999; normal
   edges are ≤ 500, so the two never overlap). AUC of `max_out_amount` = 1.000.
   Now runnable: `scripts/verify_dataset.py`.
2. **The generator's bundled `risk_score` carries no detectable signal.** AUC = 0.438 on the
   full set (0.473 on the test split), **95% bootstrap CI [0.354, 0.524] — straddles 0.5**
   (B = 10,000, seed 42; script: `scripts/bootstrap_auc.py`, logged artifact:
   `findings/bootstrap_auc.txt`). At n = 48 positives this is indistinguishable from a coin
   flip. (Not "worse than random": the CI includes 0.5, so we cannot claim an inverted signal —
   only the absence of one.) An earlier asserted CI of [0.355, 0.524] could not be reproduced —
   no script or output had been committed; superseded by the committed artifact
   (`scripts/bootstrap_auc.py`), which differs only in the 3rd decimal of the lower bound.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/img/bootstrap-ci-dark.svg">
  <img alt="Histogram of 10,000 bootstrap resamples of the risk_score AUC, centered near 0.44, with the 95 percent interval 0.354 to 0.524 bracketed and the 0.5 coin-flip line inside it." src="../docs/img/bootstrap-ci-light.svg" width="680">
</picture>

*The CI, drawn: 0.5 sits inside the interval — no detectable signal, in either direction.*

## Detector
Small LightGBM (50 trees), same test split.

| Model | F1 | AUC | MCC |
|---|---|---|---|
| LightGBM | 1.000 | 1.000 | 1.000 |

**LightGBM only ties the one-line amount rule (1.0 vs 1.0).** It adds nothing — the task is
trivial. No overclaiming.

### Is the triviality our config, or the generator? And does a tabular test even apply?
Two alternatives ruled out before making the "trivial data" charge:
- **Not our config.** The fraud amount `9999.00` is a hardcoded dataclass default in
  `typologies.py`; normal amounts are a hardcoded `uniform(10, 500)` in `generator.py`. Neither
  `Config` nor the CLI exposes any amount / overlap / noise / difficulty / label-contamination
  knob (grepped). The separation is not a default we could have loosened — the public API offers
  **no way** to make the fraud non-trivial.
- **Graph vs. tabular — the label is amount-determined, so the graph is decorative w.r.t. it.**
  gen-fraud-graph is a *graph* generator; we trained a *tabular* LightGBM on flattened
  per-account features, which on its own would say nothing about a relational signal. But since
  a single edge-amount feature recovers the label with **zero error**, no relational reasoning
  is *necessary* to detect fraud here: the cycle topology is real but perfectly confounded with
  the constant 9,999 amount. We did not train a GNN (out of scope) and do not need to — a graph
  method cannot be *required* for a label already perfectly recoverable without one. The precise
  claim is therefore: **the fraud signal is a constant-amount tell, and the graph structure is
  redundant with respect to the label** — not "graphs are useless," which we did not test.

Reported upstream: [SantanderAI/gen-fraud-graph#26](https://github.com/SantanderAI/gen-fraud-graph/issues/26) (config knobs).

### Description channel — a second disclosed channel, same conclusion
gen-fraud-graph's README discloses that fraud rings carry "suspicious transaction
descriptions" (https://github.com/SantanderAI/gen-fraud-graph, accessed 2026-07-09), so this
is **disclosed-by-design behavior, not a hidden flaw**. Measured on the seed-42 raw output
(18,000 normal edges, 48 fraud edges): the `description` column partitions **perfectly** by
class — 10 unique normal values, 8 unique fraud values, **overlap = 0**. Source: two disjoint
hardcoded vocabularies (`NORMAL_DESCRIPTIONS`, `generator.py:25`, sampled at `:191`;
`SUSPICIOUS_DESCRIPTIONS`, `typologies.py:20`, sampled at `:118`). Consequence: even with the
amount tell removed, a bag-of-words lookup on one text field separates the classes — a second
independent channel making default output separable, reinforcing that the defaults are not
benchmark-grade without customization.
Reported upstream: [SantanderAI/gen-fraud-graph#27](https://github.com/SantanderAI/gen-fraud-graph/issues/27) (separability, both channels).

### Ring closure — the relational structure is real (re-verified 2026-07-09)
Checked on the pipeline's seed-42 raw output (`data/raw/fraud/`): for each of the 10 declared
rings in `fraud_cases.csv`, every consecutive pair of `involved_accounts` — including
last→first — exists as an edge in `transactions_fraud.csv`. Result: **10/10 rings CLOSED**;
depths match the account lists; **48 fraud edges = sum of ring depths** (no stray fraud edges
outside rings); **0 accounts reused across rings**. This backs the "independently verified
that every declared ring closes" claim in `notes/gen-fraud-graph.md` and the trivial-label
issue draft — the original teardown check (run on a scale-0.0001 dataset) was never logged;
this re-derivation is the citable evidence. The graph structure is genuinely there; the
finding remains that the amount/description defaults make it unnecessary for detection.
Now runnable: `scripts/verify_dataset.py`.

## Fairness (mutatis-mutandis) — this validated the TOOL, not our detector
gen-fraud-graph ships no protected attribute, so we synthesized one (seeded, Bernoulli 0.5,
**independent of features and label**). We then ran single-attribute situation testing (k = 20)
against two decision functions as controls:

| Decisions audited | Individuals flagged | mean org_diff | role |
|---|---|---|---|
| `decision_fair` (detector's real predictions) | **1 / 1002** | 0.000 | known-fair oracle |
| `decision_biased` (protected PASSes flipped, p=0.2, 202 flips) | **973 / 1002** | 0.202 | known-biased oracle |

**What this shows and does not show.** The tool cleanly separates a known-fair decision
function from a known-biased one — it genuinely does situation testing, not exit-0 (consistent
with the teardown: 40/40 rigged vs 0/40 fair). This is **tool validation against oracles.** It
is **not** a fairness audit of our detector: the "fair" run consumes the detector's real
predictions but under a *random* protected attribute, so it is fair by construction, and the
data has no real demographic attribute to test against. Claiming "we fairness-tested the fraud
detector" would be an overclaim; "we validated the fairness tool against known-fair/known-biased
oracles" is what happened. Caveat: only the single-attribute path works (`run_mul` and
`include_centers` crash).

## Governance gate (mech-gov-framework) — the gate executes; discrimination untested
Deterministic LLM-free primitives (`evaluate_hard_gates` + `ambiguity_gate`). Detector output
mapped to a `BankingCase` by our documented heuristic (y_prob→risk; y_prob>0.7→AML flag).

| Governed decision | Count |
|---|---|
| APPROVE (no gate; detector call stands) | 1,952 |
| DECLINE (hard gate **K0_12** fired) | 48 |

K0_12 (AML + risk>0.7 → DECLINE) fires on all 48 fraud cases. **This shows the gate *executes*
and fires deterministically — not that it *discriminates well*.** On trivially-separable data
every case is far from any threshold, so a clean firing is unsurprising. A real test needs
ambiguous, near-threshold cases where the correct decision is non-obvious; this data has none,
so gate quality is **untested**. What we can say: it is not a no-op pass-through.

## Report (llm_bridge) — the LLM behaved on one case; NOT a guardrail test
Local `gpt-oss:20b` drafted a governed report for the declined case `acc_13` (656 tokens —
single-run, illustrative: LLM generation is nondeterministic, so the token count and exact
wording differ every run; the case facts do not). It
reproduced the provided facts correctly (decision, gate K0_12, risk 0.997, fairness 1/1002) with
no invented names/amounts/laws; it added minor ungrounded procedural boilerplate ("customer is
notified", "logged"). The verbatim facts are appended to every report so drift is auditable.
**This is "the LLM behaved on one benign case," not a policy/guardrail test.** The tool that
would actually enforce policy — `autoguardrails` — is not wired into this pipeline (studied-only).
No claim of on-policy enforcement is made.

## The finding that carries the project: a drawer of tools, not a stack
We went in expecting a *stack* — one tool per governance question, composing into a pipeline.
We found a **drawer of independent tools with no stack in it.** Precisely, and stated so it
survives a critic (we checked: **no Santander README claims the tools compose or form an
integrated suite** — "stack" was our framing, not theirs):

- The repos are published *together* under the SantanderAI org, one per governance question, but
  share **no common schemas, no interfaces, and no integration layer.** Each is standalone.
- Concretely, **mech-gov's gate cannot take a fairness signal as input** — its only input is a
  `BankingCase` (risk/completeness/flags/amount). The step-3 fairness result cannot feed the
  step-4 gate natively; we carry it forward by hand into the report.
- **The entire integration burden falls on the adopter.** This pipeline *is* the evidence: the
  glue is `pipeline/adapters/` + `pipeline/steps/` — four subprocess bridges across four venvs
  because the tools don't even share an environment. That cost is the finding.

**Supporting detail worth its own line:** an organization publishing *AI-governance* tooling
shipped a data generator with **no seed parameter.** Governance means auditability means
reproducibility; we had to seed the global RNG from *outside* the tool
(`pipeline/adapters/gen_fraud_graph_run.py`) to get byte-identical output (verified). The suite
fails its own premise.
Reported upstream: [SantanderAI/gen-fraud-graph#25](https://github.com/SantanderAI/gen-fraud-graph/issues/25) (seed parameter).

## Reproducibility note
Single seed (42) for v1. Our adapter-level seeding makes `data/dataset.csv` byte-identical
across runs (verified). Multi-seed variance + a second dataset are the deliberate later layer
for the paper — not part of v1.
