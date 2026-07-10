# What broke

The most valuable file in this repo. Every time a vendored tool fails to install, run,
accept our data, or do what it claims — log it here with enough detail to be a *finding*,
not a shrug. Do not fix silently; document first.

## Entry template
### <tool> — <what you were trying to do>
- **Expected:**
- **What happened:**
- **Error / evidence:**
- **Root cause (your read):**
- **Worked around by:** _(or: did not work around)_
- **Bug, design gap, or half-baked/autoresearch smell?**

---

_(entries below)_

### environment setup (`make`) — running the three bootstrap targets
- **Expected:** `make init && make vendor && make readonly` per the README.
- **What happened:** `make` and `uv` were both absent from this Windows box. Ran the
  underlying commands directly instead: installed `uv` with `python -m pip install --user uv`,
  then `uv sync` (= `make init`), then `bash scripts/add_submodules.sh` (= `make vendor`) and
  `bash scripts/clone_readonly.sh` (= `make readonly`).
- **Error / evidence:** `command -v make` -> MISSING; `command -v uv` -> MISSING.
- **Root cause (your read):** host tooling gap, not a repo defect. `uv` install was clean.
- **Worked around by:** invoking the Makefile's underlying commands directly. `uv` now on PATH
  at `~/AppData/Roaming/Python/Python314/Scripts/uv`.
- **Bug, design gap, or half-baked/autoresearch smell?** Neither — environment friction only.
  Note for reproducibility: README assumes `make` + `uv` are preinstalled; they were not here.

### all vendored repo URLs resolved — no 404s
- All 4 submodules and all 8 study-only clones cloned successfully. None of the org repo URLs
  404'd on this run. (Task flagged some *might* 404; none did.)

### gen-fraud-graph — reproducibility: fraud rings and embeddings are non-deterministic
- **Expected:** identical config → identical output, so a specific fraud decision is
  reproducible (project rules — README, Methodology: seeds fixed in config.py; a fresh clone
  either runs, or fails loudly).
- **What happened:** ran `--scale 0.0001 --provider fake --workers 1` twice, identical args.
  Accounts identical; normal-transaction graph identical; **fraud_cases.csv differs** (which
  accounts/depths per ring) and **embedding columns differ** every run.
- **Error / evidence:** `diff` of the two runs — ACCOUNTS IDENTICAL, TX GRAPH IDENTICAL,
  EMB DIFFERS, FRAUD DIFFERS. Source: `random.seed()` is set only inside the worker chunks
  (`generator.py:77` seeds by `start_id`, `:154` by `start_tx_id`). The fraud-ring generator
  (`typologies.py`) runs in the *main* process and never seeds `random`; `fake` embeddings
  call `np.random.rand` with no seed. `Config` exposes no seed parameter at all.
- **Root cause (your read):** design gap — seeding was bolted onto the per-worker code path
  for determinism-within-a-shard, but the main-process fraud step and the embedding layer were
  never covered. No global/config seed knob exists.
- **Worked around by:** not yet. Will pin a seed in our pipeline glue (or a minimal documented
  patch to Config) when the slice needs reproducible labels — logging here first per the prime
  directive. **Did not edit vendored code.**
- **Bug, design gap, or half-baked/autoresearch smell?** **Design gap**, not a smell — the code
  is otherwise well-tested and hand-written. But it means the tool as-shipped does not meet a
  "fixed seed → reproducible dataset" bar for the fraud labels.
- **Reported upstream:** [SantanderAI/gen-fraud-graph#25](https://github.com/SantanderAI/gen-fraud-graph/issues/25).

### gen-fraud-graph — data realism: injected fraud is perfectly separable (caveat, not a crash)
- **Expected:** a dataset usable for "benchmarking graph-based fraud detection models" (README)
  should have some feature overlap between fraud and normal.
- **What happened:** every fraud edge has `amount == 9999.0`; normal edges span 10.01–499.95.
  Measured `max(normal) < min(fraud)` → **True**: separable by `amount > 500` alone (100%
  precision/recall). Descriptions come from disjoint fixed vocabularies too; account
  `risk_score` is uniform random, uncorrelated with fraud.
- **Root cause (your read):** synthetic generator uses constant/sentinel values for the fraud
  signal. Fine for a smoke test, misleading as a "benchmark".
- **Worked around by:** n/a — nothing broke. Flagged so the downstream detector's near-perfect
  score is reported as *the data being trivial*, not the detector being good (project rules:
  "it ran" is not "it works"; no overclaiming).
- **Bug, design gap, or half-baked/autoresearch smell?** Design/realism limitation. The
  "benchmarking … GNN" framing in the README is oversold relative to what the data supports.
- **Recalibrated after reading their README — accessed 2026-07-09:** the precise
  characterization is *solid engineering with a self-defeating default* — the rings are
  genuinely relational (4–7 hops, verified real), but the hardcoded constant amount makes that
  structure unnecessary for detection, defeating the README's own GNN/AML-benchmarking use
  case. Critique unchanged; wording now exact.
- **Reported upstream:** [SantanderAI/gen-fraud-graph#26](https://github.com/SantanderAI/gen-fraud-graph/issues/26) (no difficulty knob) and [#27](https://github.com/SantanderAI/gen-fraud-graph/issues/27) (separability).

### mutatis-mutandis — `run_mul` (multidimensional discrimination testing) crashes
- **Expected:** `run_mul(...)` audits several sensitive attributes at once — the paper's
  headline feature ("From Single to *Multidimensional* Discrimination", JAIR 2025, cited in
  the README).
- **What happened:** raises `KeyError` immediately.
- **Error / evidence:** `situation_testing.py:118` — `self.df[[sensitive_att]]` where
  `sensitive_att` is a *list* (`["Gender","Race"]`); `[[...]]` makes pandas treat the inner
  list as a single tuple column key → `KeyError: "None of [Index([('Gender','Race')]...`.
  Reproduced on pandas 3.0.3. Separately, line 133 has a `return` *inside* the `for a in
  range(len(sensitive_att))` loop, so even if line 118 were fixed it would process only the
  first attribute. Coverage report confirms lines 118-133 are never executed by the tests.
- **Root cause (your read):** never-run code path. `[[sensitive_att]]` should be
  `[sensitive_att]` (a list already), and the `return` is mis-indented (should be after the
  loop). Two independent bugs stacked in one method.
- **Worked around by:** not using `run_mul`. For the pipeline we only need single-attribute
  standard ST, which works. **Did not edit vendored code.**
- **Bug, design gap, or half-baked/autoresearch smell?** **Bug** (two of them), in an
  untested method. Not an autoresearch smell — it's genuine research code, but the secondary
  entry point was clearly never exercised.

### mutatis-mutandis — cfST `include_centers=True` uses removed `DataFrame.append`
- **Expected:** counterfactual situation testing with `include_centers=True` runs.
- **What happened:** `AttributeError: 'DataFrame' object has no attribute 'append'`.
- **Error / evidence:** `situation_testing.py:185` calls `temp_tst_search.append(...)`.
  `DataFrame.append` was **removed in pandas 2.0**; `pyproject` requires `pandas>=2.0`
  (installed 3.0.3), so this path cannot run as shipped. Reproduced. Lines 184-193 are
  uncovered by the test suite.
- **Root cause (your read):** code written against pandas < 2.0, never updated for the
  dependency floor the package itself declares. Should be `pd.concat([...])`.
- **Worked around by:** using cfST *without* `include_centers` (the default), which works.
  **Did not edit vendored code.**
- **Bug, design gap, or half-baked/autoresearch smell?** **Bug** — dependency/API drift in an
  untested branch. Note the pattern: the tool's 89% coverage / green CI hides exactly the two
  broken paths (this one + `run_mul`).

### mech-gov-framework — documented test install (`.[dev]`) fails to even collect
- **Expected:** README: "`pip install -e ".[dev]"` # tests" → `pytest` runs the suite.
- **What happened:** collection aborts with `ModuleNotFoundError: No module named 'matplotlib'`.
- **Error / evidence:** `tests/conftest.py:6` hard-imports `matplotlib` (to set the Agg
  backend) for *all* tests, but `matplotlib` lives only in the `[viz]` extra, not `[dev]`.
  `.github/workflows/ci.yml:66` installs `.[dev,viz]` for the test job — so CI is green while
  the documented user command is not.
- **Root cause (your read):** dependency mis-declaration — either matplotlib belongs in
  `[dev]`, or conftest should import it lazily / only for `test_figures.py`.
- **Worked around by:** installing `.[dev,viz]`; suite then passes (192 passed, 95% cov).
  **Did not edit vendored code.**
- **Bug, design gap, or half-baked/autoresearch smell?** Minor packaging **bug** + doc
  inconsistency. Not a product crash, but "runs as documented" fails for a fresh user.

### mech-gov-framework — E3 commit-reveal "entropy" primitive is decorative (claims != does)
- **Expected:** per its docstring, E3 "prevents seed-conditioning attacks where the LLM
  manipulates entropy" via a commit → generate(seeded) → reveal(verify) protocol.
- **What happened:** it is a no-op dressed as a security control.
- **Error / evidence:** (1) `e3_reveal` recomputes `sha256(commit.nonce)` and compares to
  `commit.nonce_hash`, which was set to `sha256(commit.nonce)` — same nonce held in the same
  object in the same process, so `verified` is **True by construction** and cannot fail.
  (2) The committed `selection_seed` is **read nowhere** (grep across `src/`), and `commit.nonce`
  is used only to compute the hash and to store `entropy_nonce` in metadata — it is **never
  passed to `generate_cefl_candidates`**, so it does not seed generation. The mechanism has
  zero causal effect on the decision. Confirmed by code read + grep.
- **Root cause (your read):** commit-reveal is a protocol between mutually distrusting parties
  separated in time; here there is one process, no adversary, and the "revealed" value is the
  same in-memory value. Cargo-culted cryptography.
- **Worked around by:** n/a — nothing crashes. Flagged because "it ran / verified=True" is
  meaningless here (project rule: check it does the thing it claims, not just exits 0). For the
  pipeline we'll use the deterministic hard gates and skip the E3/CEFL/I6Q layer.
- **Bug, design gap, or half-baked/autoresearch smell?** **Half-baked / spec-driven smell.**
  Combined with 25 verbatim "the design spec §X" comments and numbered `Bug N fix` markers,
  this looks like ceremony generated to match a spec rather than a control earned by a threat.

### llm_bridge — README claims Python 3.9+ but package requires 3.10+ (cosmetic)
- **Expected:** README + badge + Requirements section all say "Python 3.9+".
- **What happened:** `pyproject` sets `requires-python = ">=3.10"`, so `pip install` on 3.9
  would be refused despite the stated support (ruff/black also target py39, adding to the
  mixed signal).
- **Error / evidence:** README "Requirements: Python 3.9+" vs `pyproject.toml` L10
  `requires-python = ">=3.10"`.
- **Worked around by:** n/a — we use 3.12. Doesn't affect the pipeline.
- **Bug, design gap, or half-baked/autoresearch smell?** Cosmetic doc/packaging inconsistency
  only. Note for balance: this repo is otherwise the cleanest of the four (zero-deps core is
  CI-enforced and verified; import purity confirmed; 33 tests / 91% cov). No real breakage.

---

## Piece 2 — integration friction (wiring the slice)

### Published together, not integrated — mech-gov's gate has no fairness input
- **Note on framing (checked):** no Santander README claims these tools compose or form an
  integrated suite/stack — grepped all repo READMEs; every "suite/stack/pipeline/compose" hit is
  intra-repo. So the critique is NOT "they broke a promised integration" (a strawman); it is that
  they are *published together* under the org, one per governance question, yet ship with no
  shared schemas/interfaces/integration layer.
- **Concrete instance:** mech-gov's `evaluate_hard_gates`/`ambiguity_gate` (and the full R2
  regime) take only a `BankingCase` (risk/completeness/flags/amount). There is **no hook** for a
  fairness signal. The step-3 fairness result cannot feed the step-4 gate natively.
- **Worked around by:** our pipeline is the glue — the fairness result is carried forward by hand
  into the step-5 report, not consumed by the gate. The glue itself is the evidence: four
  subprocess adapters across four venvs (`pipeline/adapters/`) because the tools don't even share
  an environment. Documented, not hidden.
- **Bug, design gap, or half-baked/autoresearch smell?** **Suite-level design gap** (not any one
  repo's bug): the integration burden falls entirely on the adopter. This is the project's
  headline finding — a drawer of tools, not a stack.

### gen-fraud-graph reproducibility — fixed at the adapter, no vendored edit
- **Expected (from earlier finding):** identical config → identical output.
- **What happened:** our step-1 adapter seeds `random` + `numpy` in the SAME process before
  calling `FraudGraphGenerator`, so the main-process fraud-ring + fake-embedding RNGs become
  deterministic. Verified: `data/dataset.csv` is byte-identical across two runs.
- **Worked around by:** adapter-level seeding (`pipeline/adapters/gen_fraud_graph_run.py`).
  **Vendored code untouched** — the fix lives entirely in our glue, as planned.
- **Bug, design gap, or half-baked/autoresearch smell?** Resolves the earlier design-gap finding
  for our purposes; the upstream tool still ships without a seed knob.

### llm_bridge report — minor ungrounded boilerplate (not a leak)
- **Expected:** the report uses only the facts provided (system prompt forbids inventing).
- **What happened:** `gpt-oss:20b` reproduced all case facts correctly (decision, gate K0_12,
  risk 0.997, fairness 1/1002) but added procedural sentences not in the inputs — "the customer
  is notified per standard decline procedures", "the transaction is logged".
- **Root cause (your read):** normal LLM boilerplate; the prompt constrains *facts* but the
  model fills in generic banking procedure. Harmless here, but it is ungrounded generation.
- **Worked around by:** appending the verbatim facts block to every report so any drift is
  auditable. Not suppressed.
- **Bug, design gap, or half-baked/autoresearch smell?** Neither — expected LLM behaviour;
  logged for honesty. This is exactly the kind of thing `autoguardrails` (studied-only) claims
  to police; out of scope for this slice.

---

## Verification pass (2026-07-09) — self-audit, same rules applied to our own work

### our findings/results.md — the bootstrap CI is an asserted number with no artifact
- **Expected:** the "95% bootstrap CI [0.355, 0.524]" (results.md, risk_score AUC) is backed
  by a committed script or logged output somewhere in the repo.
- **What happened:** it is not. `grep -rni bootstrap` (excluding vendor/.venv) hits only the
  results.md sentence itself and an unrelated "bootstrap targets" heading in this file. No
  script under `pipeline/` or `scripts/` computes a bootstrap; `pipeline/outputs/
  detector_metrics.json` records point estimates only (risk_score AUC 0.4731, test split).
- **Root cause (your read):** the corrections pass computed the CI in-session and wrote the
  number into results.md without committing the computation or its output.
- **Worked around by:** deliberately NOT recreated during verification — the missing artifact
  is the finding; quietly regenerating it would hide that. The point estimates were re-derived
  fresh and match: full-set AUC(risk_score) = 0.4379 (results.md says 0.438; README rounds to
  0.44) and test-split 0.4731 (artifact: detector_metrics.json). The CI itself remains
  unverifiable as committed.
- **Bug, design gap, or half-baked/autoresearch smell?** Our own **rigor gap** — an asserted
  number with no reproducible artifact, in the file whose header demands "keep it clean and
  quantitative." Fix (pending review): commit the bootstrap script + logged output, or drop
  the CI to a footnote marked unreproduced.
- **Resolved 2026-07-09:** review authorized the fix — `scripts/bootstrap_auc.py` (B=10,000,
  seed 42, percentile method, degenerate resamples skipped-and-counted) is now committed with
  its raw output as `findings/bootstrap_auc.txt`. Fresh CI **[0.3542, 0.5242]**; the asserted
  [0.355, 0.524] did **not** exactly reproduce (lower bound 3rd decimal) and results.md now
  carries the artifact-backed number with a supersession note. Conclusion unchanged either
  way: the CI straddles 0.5.

### our pyproject.toml — description asserts the "stack" the thesis refutes (flagged, not fixed)
- **What happened:** `pyproject.toml:4` describes the project as "A critical teardown of
  Santander's open-source AI-governance **stack**…" — asserting exactly the framing the
  README/results refute ("a drawer of tools, not a stack"; "stack" was our word, not theirs).
- **Worked around by:** flagged only; left unedited because it is outside the authorized edit
  list for this pass. One-word fix ("stack" → "tooling"/"repos") awaiting review.
- **Resolved 2026-07-09:** review authorized the one-word fix — pyproject.toml:4 now says
  "AI-governance tooling"; nothing else in the file changed.

---

## Publish pass (2026-07-09) — stranger-test findings on a fresh clone of the public repo

### scripts/add_submodules.sh (`make vendor`) — not idempotent; fails on every clone
- **Expected:** a stranger can follow the README "Run it" sequence top to bottom on a fresh
  clone.
- **What happened:** `make vendor` (= `bash scripts/add_submodules.sh`) fails immediately:
  `fatal: 'vendor/gen-fraud-graph' already exists in the index`, exit 128. This happens on
  *any* clone — `.gitmodules` already records the submodules, so `git submodule add` can never
  succeed again; it is an author-time bootstrap command that landed in a user-facing sequence.
- **Error / evidence:** run on a fresh `--recursive` clone of the public repo, 2026-07-09.
- **Root cause (your read):** the Run it block was written while bootstrapping the repo and
  never re-tested from a clone.
- **Worked around by:** README now marks `make vendor` as author-time bootstrap — skip after
  cloning (`git clone --recursive` already populates `vendor/`).
- **Bug, design gap, or half-baked/autoresearch smell?** Doc gap, **ours**.

### pipeline/adapters/mech_gov_gate.py — undeclared pandas dep; SHIPPED broken in the initial public push
- **Expected:** fresh clone reaches the documented end state — steps 1–4 complete, step 5
  fails loudly for want of an LLM backend.
- **What happened:** step 4 crashed on the fresh clone before the gate ever ran:
  `ModuleNotFoundError: No module named 'pandas'` inside the mech-gov-framework venv. Steps
  1–3 reproduced the documented numbers; the run never reached step 5's designed loud failure.
- **Error / evidence:** `mech_gov_gate.py:24` (`import pandas as pd`); mech-gov-framework
  declares numpy/pydantic/pyyaml/scipy/scikit-learn — **no pandas**; `setup_envs.sh` installed
  bare `-e "."`. Confirmed by running the adapter directly in the fresh venv.
- **Root cause (your read):** OUR adapter's dependency was never declared in OUR env spec. On
  the author's machine the mech-gov venv contained pandas 3.0.3 left over from the
  teardown-era `.[dev,viz]` test-suite install, so every local run since then silently
  depended on stale state. **The bug shipped in the initial public push** and was caught the
  same day, by the stranger test on a fresh clone — not by any local run.
- **Worked around by:** `setup_envs.sh` now installs `-e "." pandas` for mech-gov-framework,
  with a comment saying exactly whose dependency it is.
- **Bug, design gap, or half-baked/autoresearch smell?** **Our bug** — and an instance of this
  repo's own thesis landing in our own glue: "it ran" is not "it works." Stale local state
  made "it ran" true on the author's machine while "it works from a fresh clone" was false
  the entire time.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/img/stale-venv-dark.svg">
  <img alt="Side by side: on the author's machine the adapter's pandas import succeeds only because of a stale leftover install; on a fresh clone pandas is nowhere and the import breaks with ModuleNotFoundError." src="../docs/img/stale-venv-light.svg" width="680">
</picture>

*The two machines, side by side — "it ran" versus "it works".*
