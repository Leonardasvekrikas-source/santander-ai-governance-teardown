# Santander AI Governance Teardown

> An honest look at Banco Santander's open-source AI-governance stack — what each tool
> does, whether it works, and what happens when you actually wire a fraud decision through
> it.

**Status:** in progress.

## Why
Banks run AI that can deny a loan or freeze an account over suspected fraud. Governance is
the layer that lets them do that responsibly and *prove* it (EU AI Act, fair-lending, GDPR
explainability). Santander open-sourced roughly a dozen governance tools; nobody has
stress-tested them together. This does.

## TL;DR of findings
_(Fill last. One honest paragraph: what composes, what breaks, what is solid vs half-baked.)_

## The governance map
Santander published roughly one tool per governance question:

| Question | Tool | Verdict (solid / rough / half-baked) |
|---|---|---|
| Fair? | `mutatis-mutandis`, `causal-perception-implementation` | _tbd_ |
| Explainable? | `auto-bayesian` | _tbd_ |
| Controlled? | `mech-gov-framework` | _tbd_ |
| On-policy LLM? | `autoguardrails` | _tbd_ |
| Holds up? | `sota-stressed-datasets` | _tbd_ |

Per-tool teardowns live in [`notes/`](./notes).

## The pipeline slice
One realistic fraud decision, end to end:

`gen-fraud-graph` (synthetic data) -> detector (LightGBM) -> `mutatis-mutandis` (fairness
test) -> `mech-gov-framework` (governance gate) -> `llm_bridge` (governed report)

Code in [`pipeline/`](./pipeline). What worked and what broke: [`findings/`](./findings).

## Run it
```bash
make init      # set up tooling env (uv)
make vendor    # add the INTEGRATED repos as submodules
make readonly  # clone the STUDY-ONLY repos for the teardown
make envs      # build ONE isolated venv per integrated repo (per-repo isolation)
make pipeline  # run the one slice end to end
```
LLM backend (step 5 only): set `LLM_API_KEY` (hosted) or `LLM_BASE_URL` (local Ollama, e.g.
`http://localhost:11434/v1`) + `LLM_MODEL` in `.env`. Real backend only — step 5 fails loudly
without one; steps 1–4 run regardless. See `pipeline/config.py`.

## Attribution
All vendored code is (c) Banco Santander, Apache-2.0, used unmodified as git submodules.
Datasets under CC BY 4.0. This repo studies and composes their work; it does not claim
authorship of it. Source: https://github.com/SantanderAI

## What this is not
Not a platform, not a product, not a RAG bot, not an endorsement. A teardown.
