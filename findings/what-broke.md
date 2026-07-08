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
  reproducible (CLAUDE.md: "Seeds fixed in config.py", "Reproducible: a fresh clone either
  runs, or fails loudly").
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
  score is reported as *the data being trivial*, not the detector being good (CLAUDE.md: "It
  ran is not it works", "No overclaiming").
- **Bug, design gap, or half-baked/autoresearch smell?** Design/realism limitation. The
  "benchmarking … GNN" framing in the README is oversold relative to what the data supports.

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
