# Santander AI Governance Teardown

[![CI](https://github.com/Leonardasvekrikas-source/santander-ai-governance-teardown/actions/workflows/ci.yml/badge.svg)](https://github.com/Leonardasvekrikas-source/santander-ai-governance-teardown/actions/workflows/ci.yml)

> An honest look at Banco Santander's open-source AI-governance tooling — what each tool
> does, whether it works, and what happens when you actually try to wire a fraud decision
> through several of them at once.

**Status:** v1 shipped — 4 of the ~12 repos examined in depth, one end-to-end slice wired.

## Why
Banks run AI that can deny a loan or freeze an account over suspected fraud. Governance is
the layer that lets them do that responsibly and *prove* it (EU AI Act, fair-lending, GDPR
explainability). Santander open-sourced roughly a dozen governance tools. This project reads
the core ones and wires a realistic fraud decision through four of them to see what it takes
to make them work *together*.

## TL;DR of findings
**We expected a stack — one tool per governance question, composing into a pipeline. We found
a drawer of tools, and no stack in it.** The four repos on the critical path are published
together under one org, one per governance question, but they share no common schemas, no
interfaces, and no integration layer. Concretely, the governance gate (`mech-gov-framework`)
cannot take a fairness signal as input; the fairness tool and the gate never touch. The entire
burden of making them interoperate falls on the adopter — and this repo's `pipeline/` *is* that
evidence: four subprocess bridges across four isolated virtual environments, because the tools
do not even share a dependency set. Nobody claims they compose (we checked the READMEs; "stack"
was our word) — but publishing a *governance* portfolio and leaving integration entirely to the
reader is itself the finding.

The reception makes the contrast two-sided: Santander's own repos never claim composition (our
grep stands), yet third-party coverage described the release as a "Hardened AI Production
Stack" ([opensourceforu.com](https://opensourceforu.com/2026/06/santander-open-sources-ai-production-stack-on-github/),
accessed 2026-07-09) of 11 production-grade projects
([fintech.garden](https://fintech.garden/news/2026-07-07-banco-santander-opens-up-its-ai-lab-to-the-world-with-11-production-grade-github/),
accessed 2026-07-09). One commentary piece goes further, calling `mech-gov-framework`,
`autoguardrails` and `mutatis-mutandis` together an "end-to-end governance stack" and
recommending the first for production architecture from the first live API call
([interestingengineering.substack.com](https://interestingengineering.substack.com/p/banco-santanders-open-stack),
accessed 2026-07-09) — written from the documentation, not from running the tools together. To
our knowledge, this teardown is the first attempt to actually do that.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/stack-vs-drawer-dark.svg">
  <img alt="Left: four tools drawn flush as a stack where outputs snap into inputs. Right: the same four tools spaced apart, each in its own environment, joined only by a bar labeled your adapters." src="docs/img/stack-vs-drawer-light.svg" width="680">
</picture>

*What we expected, and what a fresh clone actually finds.*

Two supporting results from the slice, both sober:
- **The most-starred repo ships trivially-separable synthetic fraud.** In `gen-fraud-graph`,
  the fraud label is *exactly* `max_out_amount >= 500` (0 mismatches in 2,000 accounts) because
  fraud edges are hardcoded to a constant amount. A one-line rule scores a perfect 1.0 and a
  LightGBM model only ties it. The graph structure is real but redundant with respect to the
  label; there is no config knob to make the data harder.
- **A governance-tooling org shipped a data generator with no seed.** Governance means
  auditability means reproducibility — yet we had to seed the global RNG from *outside* the tool
  to get byte-identical output. The suite fails its own premise.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/amount-void-dark.svg">
  <img alt="A to-scale number line from 0 to 10,000: normal amounts form a thin band between 10 and 500, every fraud amount sits at exactly 9,999, and the space between is empty." src="docs/img/amount-void-light.svg" width="680">
</picture>

*The separability finding, to scale — any boundary in the gap scores 100%.*

Full numbers and caveats: [`findings/results.md`](./findings/results.md). Every point of
friction: [`findings/what-broke.md`](./findings/what-broke.md). All diagrams with
explanations: [`docs/diagrams.md`](./docs/diagrams.md).

## The governance map
Santander published roughly one tool per governance question. Verdicts below are for the four
repos examined in depth (the pipeline's critical path); the rest are cloned but **outside v1
scope** — deliberately deferred, not an oversight (see [Scope & honesty](#scope--honesty);
three are agent scaffolding, barely governance).

| Question | Tool | Verdict |
|---|---|---|
| Fair / non-discriminatory? | `mutatis-mutandis` | **rough** — core single-attribute situation testing genuinely detects discrimination; `run_mul` (multidimensional) and `include_centers` both crash; green CI hides exactly those paths |
| | `causal-perception-implementation` | _outside v1 scope_ |
| Explainable? | `auto-bayesian` | _outside v1 scope_ |
| Autonomy controlled? | `mech-gov-framework` | **rough** — genuinely solid deterministic hard-gate core; but the marquee "mechanical enforcement" is half-decorative (E3 commit-reveal is a no-op; CEFL/I6Q are form/verbosity heuristics); heavy spec-driven smell |
| On-policy LLM? | `autoguardrails` | _outside v1 scope_ |
| Holds up under stress? | `sota-stressed-datasets` | _outside v1 scope_ |
| Plumbing / enablers | `gen-fraud-graph` | **solid engineering, self-defeating default** — tested, multi-contributor, CI/codecov/CodeQL/Scorecard, resume support, honest PyPI-status note; but the injected relational structure (real 4–7-hop rings) is made unnecessary for detection by its own hardcoded amounts, and fraud/embeddings are (as shipped) non-reproducible |
| | `llm_bridge` | **solid** — the cleanest of the four; zero-deps core CI-enforced and verified, does exactly what it claims |
| | `linear-adapter-trainer`, `genetic-algorithm`, `ralph`, `ralph-vault-skill` | _outside v1 scope (agent scaffolding)_ |

Reported upstream (gen-fraud-graph): [#25](https://github.com/SantanderAI/gen-fraud-graph/issues/25) (seed),
[#26](https://github.com/SantanderAI/gen-fraud-graph/issues/26) (config),
[#27](https://github.com/SantanderAI/gen-fraud-graph/issues/27) (separability).

Per-tool teardowns: [`notes/`](./notes).

## The pipeline slice
One fraud decision, wired end to end. Each vendored tool runs in **its own venv** via a
subprocess adapter (per-repo isolation — they were released the same day with unknown pins and
must not share an environment); data crosses the boundaries as files.

`gen-fraud-graph` → detector (LightGBM) → `mutatis-mutandis` → `mech-gov-framework` → `llm_bridge`

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pipeline-missing-wire-dark.svg">
  <img alt="The five pipeline stages joined by adapter arrows; a dashed wire from the fairness tool toward the governance gate stops at a closed port because the gate exposes no fairness input." src="docs/img/pipeline-missing-wire-light.svg" width="680">
</picture>

*The slice as wired — and the wire that cannot exist.*

What each stage actually established (stated precisely — see `findings/results.md` for why the
weaker phrasings are the honest ones):

1. **Data** — 2,000 accounts, 48 fraud; reproducible only because *we* seeded the generator.
2. **Detector** — LightGBM ties a one-line amount rule at F1/AUC/MCC = 1.0. The task is trivial;
   the model proves nothing here, and the generator's bundled `risk_score` carries no detectable
   signal (AUC 0.44, 95% CI straddles 0.5).
3. **Fairness** — **validated the tool, not our detector.** Situation testing cleanly separates a
   known-fair decision oracle (1/1002 flagged) from a known-biased one (973/1002). There is no
   real protected attribute in the data, so this is tool-validation against controls, not a
   fairness audit of the detector.
4. **Governance gate** — the hard gate **executes** and fires deterministically (K0_12 declines
   all 48 fraud cases). On trivially-separable data this shows the gate runs, **not** that it
   discriminates well on ambiguous cases — that remains untested.
5. **Report** — a local LLM drafted a faithful, fact-grounded report for one declined case. This
   is "the LLM behaved on one benign case," **not** a guardrail test: `autoguardrails`, the tool
   that would enforce policy, is not wired in.

Code: [`pipeline/`](./pipeline). The glue lives in [`pipeline/adapters/`](./pipeline/adapters) —
its size and shape are part of the finding.

## Run it
```bash
make init      # set up tooling env (uv)
make vendor    # author-time bootstrap — skip after cloning; git clone --recursive already populates vendor/
make readonly  # clone the STUDY-ONLY repos for the teardown
make envs      # build ONE isolated venv per integrated repo (per-repo isolation)
make pipeline  # run the one slice end to end
```
**Fresh clone:** use `git clone --recursive <url>` (or run
`git submodule update --init --recursive` after a plain clone) — the integrated repos are git
submodules under `vendor/` and otherwise arrive empty.

**No `make` (e.g. plain Windows)?** The targets are thin wrappers — `uv sync` (= `make init`)
and `uv run python -m pipeline.run` (= `make pipeline`); the rest are one-line bash scripts
under `scripts/` (see the `Makefile`). Friction logged in `findings/what-broke.md`.

LLM backend (step 5 only): set `LLM_API_KEY` (hosted) or `LLM_BASE_URL` (local Ollama, e.g.
`http://localhost:11434/v1`) + `LLM_MODEL` in `.env`. Real backend only — step 5 fails loudly
without one; steps 1–4 run regardless. See `pipeline/config.py`.

## Methodology
The working rules we held every session of this project to — they explain the shape of
everything above:
- **Every claim traces to a committed artifact.** If a number appears in a doc, a script or
  logged output in this repo backs it (`scripts/`, [`findings/`](./findings)). Where an
  earlier draft asserted a number without an artifact, that gap was itself logged, then closed.
- **Failures are findings.** When a tool broke, it went into
  [`findings/what-broke.md`](./findings/what-broke.md) *before* any workaround — "here is
  where it broke" is a primary output of a teardown, not something to patch over.
- **Vendored code is never modified.** Every fix lives in our glue
  ([`pipeline/adapters/`](./pipeline/adapters)); `vendor/` stays byte-identical to upstream.
- **Baseline first.** No comparative claim without a dumb baseline measured before it.
- **Reproducible or loudly broken.** One declared seed (42, `pipeline/config.py`); a fresh
  clone either runs or fails with a clear message — no silent half-states, no fabricated
  fallbacks.
- **Deliberately boring plumbing.** The pipeline is a linear script, not a DAG framework, and
  every vendored repo runs in its own isolated venv — the tools were released the same day
  with unknown pins, so: one repo per bubble.

## Scope & honesty
- **Examined in depth:** the four pipeline repos above. **Not yet examined:** the other ~8
  (studied-only clones under `vendor/_readonly/`). The structural finding stands on the four
  most integration-relevant tools; it is a demonstrated pattern, not a proof about the full
  set — about a dozen repos (11 at the 25 June 2026 launch per press coverage, linked in the
  TL;DR above; the org has grown since).
- **Single seed (42), single run, one small synthetic dataset.** Multi-seed variance and a
  second dataset are a deliberate later layer, not v1.
- **Vendored code is unmodified.** Where a tool needed help to run (e.g. gen-fraud-graph's
  missing seed), the fix lives in *our* glue, never in `vendor/`.

## Attribution
All vendored code is (c) Banco Santander, Apache-2.0, used unmodified as git submodules.
Datasets under CC BY 4.0. This repo studies their work and attempts to wire it together; it does
not claim authorship of it. Source: https://github.com/SantanderAI

## What this is not
Not a platform, not a product, not a RAG bot, not an endorsement. A teardown.

## About
Leonardas Vekrikas — data scientist (fraud & financial-crime ML), Vilnius.
[LinkedIn](https://www.linkedin.com/in/leonardas-vekrikas-j0125/)
