# llm_bridge

**Governance question it addresses:** None directly — it's *plumbing* (the LLM-backend
abstraction the pipeline's "governed report" step calls).
**One-line claim (from their README):** "A tiny, vendor-neutral LLM client library — one
interface for OpenAI, DeepSeek, Alibaba Qwen, AWS Bedrock and Google Gemini (or bring your
own AI backend)."
**Link:** https://github.com/SantanderAI/llm_bridge

## What it actually does
A small adapter library. One interface (`LLMClient` with `chat()` / `complete()` returning a
normalised `LLMResponse`: content + token counts + latency + raw), and a thin builder per
backend behind a registry keyed by provider name:
- **`mock`** — offline, echoes the last user message (or a fixed/`responder` string).
- **`callable`** — wrap any function `(messages, temperature, max_tokens, **kwargs) -> str |
  LLMResponse`. The BYO-backend path.
- **`openai`** (+ OpenAI-compatible via `base_url`: Azure, vLLM, **Ollama**), **`deepseek`**,
  **`qwen`** (all via the OpenAI SDK), **`bedrock`/`aws`** (boto3 Converse), **`google`/
  `gemini`** (google-genai).

Design property that's actually enforced: **zero required dependencies.** The core
(`mock`, `callable`) is pure stdlib; vendor SDKs are optional extras, registered with *lazy*
builders so `import llm_bridge` never imports a vendor SDK. There's even a CI guard
(`scripts/check_no_required_deps.py`) that fails the build if a required dep sneaks in.

## Does it run?
- [x] Installs cleanly in its own env (`uv pip install -e '.[dev]'`, Python 3.12)
- [x] Runs the documented examples (`mock`, `callable` offline)
- [x] Does what it claims — verified, not just exit 0

Notes (own venv):
- `pytest` — **33 passed, 91% coverage** (gate 80).
- `scripts/check_no_required_deps.py` — exits 0 (zero-deps invariant holds).
- **Verified import purity:** after `import llm_bridge`, `sys.modules` contains **none** of
  `openai`/`boto3`/`google` — the lazy-registration claim is real.
- `mock.complete("hello world")` → `[mock] hello world`; a `callable` backend round-trips a
  fraud-report string with correct token accounting.
- Asking for a vendor provider **without** its SDK fails cleanly with a helpful `ImportError`
  ("install llm-bridge[google]"), not an obscure traceback.
- Did **not** exercise the real cloud providers (no keys / no network by policy); their
  adapters are read-reviewed only. They're thin and look correct (standard SDK calls,
  `getattr` guards on usage), but I can't attest to live behaviour.

## Solid or half-baked?
**Solid — the cleanest, best-scoped repo of the four integrated ones, and no autoresearch
smell.** Evidence:
- Genuine multi-contributor history (initial release 2026-06-17 → 2026-07-08) with *external*
  feature PRs (`oborges`: deepseek #13, qwen #12) and a real, specific bugfix (`Baruch Lopez`
  #14: "avoid retrying callable backends on TypeError") — organic growth, not a one-day dump.
- Careful engineering: the `callable` adapter introspects the backend's signature
  (`inspect.signature` + `bind`) to support both `(messages, …)` and `(messages)`-only
  functions without executing them; clean ABC; typed; normalised response; sensible aliases
  (`aws`→bedrock, `gemini`→google).
- Honest scope. It explicitly does *not* reimplement retries/streaming — "the SDKs do the
  heavy lifting; llm_bridge just normalises the calls." It claims to be tiny and is.
- 33 tests / 91% coverage, full OSS hygiene, and a CI invariant guarding its headline
  zero-deps property. It does exactly what it says and no more.

Minor nits (not bugs):
- **Version-floor doc inconsistency.** README + badge say "Python 3.9+" and ruff/black target
  py39, but `pyproject` sets `requires-python = ">=3.10"`, so a 3.9 install would be refused
  despite the claim. Cosmetic; doesn't affect us (we use 3.12).
- `openai_sdk` always passes `max_tokens`; newer OpenAI *reasoning* models want
  `max_completion_tokens`, so those specific models would error. Fine for standard chat
  models (gpt-4o-mini etc.). Forward-compat risk only.

## Would it slot into a real pipeline (e.g. my OSL Pay reporting work)?
**Yes — cleanly, and it's the right choice for our slice's report step.** Zero required deps
means no dependency conflict with the rest of the pipeline. Two natural ways in, both matching
the project's "bring your own LLM backend (`LLM_API_KEY` or local Ollama)" rule:
- `create_llm({"provider": "openai", "base_url": <ollama or gateway>, "model": …})` for a
  local Ollama / hosted OpenAI-compatible endpoint, or
- `create_llm({"provider": "callable", "callable": my_fn})` to wrap any backend we already
  have.
It needs **its own** backend + key/endpoint (a consumer chat-app *subscription* does not cover
programmatic API calls — a project ground rule), and providers without a shipped adapter are
reached via the `openai`-compatible path or a `callable` wrapper. For OSL-Pay reporting this is
genuinely reusable as a provider-neutral seam.

## Verdict
**solid** — small, focused, honestly scoped, well-tested plumbing that does exactly what it
claims; zero-deps core is real and CI-enforced, lazy provider loading verified, offline paths
work, vendor paths fail gracefully without their SDK. The best-engineered repo in the
integrated set. Only cosmetic nits (a 3.9-vs-3.10 doc mismatch). Use as-is for the report step.
