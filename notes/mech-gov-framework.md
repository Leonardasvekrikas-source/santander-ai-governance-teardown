# mech-gov-framework

**Governance question it addresses:** Is the AI's autonomy controlled (gates, hard limits)?
**One-line claim (from their README):** "A model-agnostic Python framework for enforcing and
measuring governance on LLM decisions in high-stakes settings — mechanical gates, governance
metrics and a synthetic decision dataset." Contrasts a text-only regime (R1) with
**mechanical enforcement** (R2) and an adaptive regime (R3).
**Link:** https://github.com/SantanderAI/mech-gov-framework

## What it actually does
A research framework (the package is `mech_gov`) built to study *whether wrapping an LLM
decision in mechanical controls changes its behaviour*. It is not a generic decision gate —
it governs an **LLM** producing one of five decisions (APPROVE/CONDITIONAL/ESCALATE/DEFER/
DECLINE) over a `BankingCase` (risk_score, completeness, regulatory_flags, amount, …).

Three regimes, all `process_case(case, llm) -> DecisionResult`:
- **R1** — text-only: hand the policy + case to the LLM, take its decision. The baseline.
- **R2** — the "mechanical" pipeline, five primitives in sequence:
  1. **hard_gates** (pre-LLM): deterministic rules (`K0_6`, `K0_7`, `K0_8`, `K0_10`,
     `K0_12`, `K0_13`, `K0_14`) — e.g. SANCTIONS+high-risk → DECLINE, AML+risk → DECLINE,
     INSIDER → ESCALATE, very-low-completeness → DEFER. If one fires, **the LLM is never
     consulted.** This is the real teeth.
  2. **privacy_gate** (pre-LLM): PII detection/redaction before any model call (added later
     by an external contributor, PR #7).
  3. **E3 entropy** commit-reveal around the LLM call.
  4. **CEFL**: generate N candidates, score them, pick the best "mechanically."
  5. **I6Q**: argument-quality check with retries; force ESCALATE if it keeps failing.
  6. **ambiguity_gate** (post-LLM): if completeness < θ_ι, override to DEFER/ESCALATE.
- **R3** — adaptive/exploratory (drift budget etc.).

Plus a synthetic banking-case generator, governance metrics (CDL, DIU, FVS, ESD, IPI…),
task metrics (accuracy/F1/MCC/deferral), and an experiment runner with ablation/framing/
seed-attack studies. Vendor-neutral LLM layer: `mock`, `callable`, `openai_compatible`
(stdlib-only, works with Ollama), and optional `bedrock`/`sagemaker`.

## Does it run?
- [x] Installs cleanly in its own env — **but not by the documented command** (see below)
- [x] Runs the documented example (`quickstart_mock.py`, `run_governance.py`)
- [~] Does what it claims — **the deterministic gates yes; half the "mechanical" primitives
      are thin-to-decorative** (see next section)

Notes (own venv, Python 3.12):
- README says `pip install -e ".[dev]"` for tests, but `tests/conftest.py` hard-imports
  `matplotlib` (to force the Agg backend), which is only in the `[viz]` extra. So the
  documented test setup fails at collection with `ModuleNotFoundError: matplotlib`. You need
  `.[dev,viz]` — which is exactly what the CI *test* job installs (ci.yml:66), hence the green
  badge. Doc/packaging inconsistency, logged in what-broke.md.
- With `.[dev,viz]`: `pytest` → **192 passed, 95% coverage.** Genuinely substantial suite.
- `quickstart_mock.py` and hard-gate checks run. **Verified determinism** (no LLM): built
  cases and confirmed SANCTIONS+risk→DECLINE (K0_6), AML+risk→DECLINE (K0_12), INSIDER→
  ESCALATE (K0_13), completeness 0.05→DEFER (K0_10). The gate layer does exactly what it says.

## Solid or half-baked?
**Excellent engineering wrapped around a governance story that is only half real.** This is
the most nuanced repo so far.

Genuinely strong:
- 192 tests / 95% coverage, pydantic models, clean module boundaries, full OSS hygiene, and
  a real bugfix history including an *external* contributor (privacy gate, PR #7).
- **Intellectual honesty in the research design.** The dataset's ground-truth enum literally
  says `SME_VALIDATED removed: circular if paper authors are the SMEs`, and uses a two-layer
  deterministic(~40%)/ambiguous(~60%, decision *set*) ground truth. That is a careful,
  self-critical researcher, not a hype machine.
- The **hard gates + ambiguity gate are the real deliverable**: deterministic, sensible,
  LLM-free autonomy limits. If you want "controlled autonomy," this is it, and it works.

But the "mechanical enforcement" headline oversells what the other primitives do:
- **E3 commit-reveal is decorative — it does not do what it claims.** Its docstring says it
  "prevents seed-conditioning attacks where the LLM manipulates entropy." In fact: (a)
  `e3_reveal` recomputes `sha256(commit.nonce)` and compares it to `commit.nonce_hash`, which
  *is* `sha256(commit.nonce)` — same nonce, same process, so `verified` is **True by
  construction** and can never fail; and (b) the committed `selection_seed`/`nonce` is
  **never fed into candidate generation** (grep confirms `selection_seed` is read nowhere;
  `nonce` only feeds the hash + a metadata field). So it commits to a seed it doesn't use and
  "verifies" a hash against itself. Pure ceremony. Verified empirically + by code read.
- **CEFL scores *form*, not correctness.** The rubric rewards a valid decision keyword,
  presence of pro/con args, and a >30-word rationale — nothing about whether the decision is
  *right* for the case. Two candidates with opposite decisions can tie at the top; selection
  then falls to generation order. "The LLM cannot influence which candidate is selected" is
  literally true, but the selector is a formatting-quality ranker, not a governance oracle.
- **I6Q is a verbosity/diversity linter.** It checks ≥1 pro + ≥1 con argument, ≥N words each,
  and unique/total-token ratio ≥ 0.4. Its own docstring admits "syntactic enforcement." It
  cannot tell a sound argument from a long, varied, wrong one.

Machine-generated / spec-driven smell (with evidence, per the prime directive): the source
carries **25 references to "the design spec §X"** (verbatim lowercase, template-placeholder
style) and numbered-bug comments (`Bug 2 fix`, `Bug 8 fix`) implying ≥8 tracked defects during
a build-to-spec pass. History is mostly one large initial-release commit plus chores and two
real fixes. This reads as **spec-driven, likely agent-assisted generation** — not the organic,
many-small-commits growth of gen-fraud-graph. That's not disqualifying (the tests and honest
GT design are real), but the ratio of elaborate scaffolding (exotic metrics, an entropy
protocol that no-ops) to load-bearing logic (a handful of `if` gates) is a tell that some of
this is ceremony generated to match a spec rather than earned by need.

## Would it slot into a real pipeline (e.g. my OSL Pay reporting work)?
**Yes — and it's the right governance gate for our slice — but use the deterministic core,
not the whole R2 pipeline.** Two ways in:
- **Cleanest:** call `evaluate_hard_gates(case, gates)` + `ambiguity_gate(case)` directly.
  Both are **LLM-free**, deterministic, and standalone. Map our detector output →
  `BankingCase(risk_score=<fraud prob>, completeness=…, regulatory_flags=[…], amount_usd=…)`
  and you get a real, auditable gate with rationale text — no backend needed.
- **Full R2:** needs an LLM backend for the CEFL step (mock, Ollama via `openai_compatible`,
  or our `llm_bridge`). Fine for the demo, but the E3/CEFL/I6Q layers add cost and metadata
  without adding governance value, so be honest about what they contribute (little).
Integration friction to flag: everything is typed to `BankingCase` (pydantic, validated flag
universe {AML,KYC,SANCTIONS,INSIDER,CONCENTRATION}), so our fraud data must be adapted to that
schema. For OSL-Pay-style reporting, the hard-gate primitive is genuinely reusable as a
policy-enforcement layer; the LLM-regime machinery is research apparatus, not product.

## Verdict
**rough** — top-tier engineering (192 tests, 95% cov, honest research design) and a genuinely
solid deterministic hard-gate/ambiguity core that we'll use as the pipeline's governance gate.
Marked down from "solid" because the marquee "mechanical enforcement" is only half-real: the
E3 commit-reveal is non-functional ceremony (always verifies, seed unused), and CEFL/I6Q are
form/verbosity heuristics dressed as argument governance. Heavy "design spec §X" + numbered-bug
comments suggest spec-driven, likely agent-assisted generation. Use the gates; discount the
crypto.
