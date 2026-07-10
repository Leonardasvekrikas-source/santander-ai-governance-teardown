# gen-fraud-graph

**Governance question it addresses:** None directly — it's *plumbing*. Synthetic-data
generator that feeds the rest (the pipeline slice's data source).
**One-line claim (from their README):** "Synthetic fraud graph generator for training and
benchmarking graph-based fraud detection models in financial services."
**Link:** https://github.com/SantanderAI/gen-fraud-graph

## What it actually does
A CSV generator for a synthetic financial transaction *graph*, in three linear phases
(`generator.py::FraudGraphGenerator.run`):

1. **Accounts** — N account nodes (`acc_0…`), each with a random `balance` (100–100k),
   a random `risk_score` (0–1), and a hardcoded `creation_date` of `2023-01-01`.
2. **Transactions** — M normal edges: pick two distinct random accounts, a random amount
   (10–500), a hardcoded timestamp, and a description sampled from a fixed list of 10
   ("grocery store purchase", "salary deposit", …). Each edge gets an embedding vector.
3. **Fraud rings** — R cyclic money-laundering patterns. Each ring is a cycle of `depth`
   (4–7) *distinct* accounts wired src→dst→…→src, every edge amount fixed at **9999.0**,
   descriptions drawn from a fixed "suspicious" list ("offshore transfer to tax haven", …).
   Writes `fraud/transactions_fraud.csv` (the edges) + `fraud/fraud_cases.csv` (ring
   metadata: `pattern_id, start_acc_id, pattern_type="cycle", depth, involved_accounts`).

Embeddings come from `EmbeddingGenerator` with three backends: `fake` (numpy random,
768-dim, default), `local` (SentenceTransformers all-MiniLM-L6-v2), `openai`
(text-embedding-3-small). Accounts and transactions are sharded across
`ProcessPoolExecutor` workers; there's real resume support (append + row-count skip) and a
`neptune` bulk-load output format alongside generic CSV. A `verify` module re-reads the
output and checks every declared cycle is backed by real edges.

Scale is a single knob: `scale_factor=1.0` → ~10M accounts / ~90M tx; `0.0001` → ~1k / ~9k.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/img/laundering-ring-dark.svg">
  <img alt="A five-account laundering ring with directed edges and a thicker closing edge completing the cycle, next to ordinary two-account traffic; ring edges carry 9,999 and suspicious memos, normal edges 10 to 500 and everyday memos." src="../docs/img/laundering-ring-light.svg" width="680">
</picture>

*What the generator builds: a real cycle — every member stamped with the same amount and memo vocabulary.*

## Does it run?
- [x] Installs cleanly in its own env
- [x] Runs the documented example
- [x] Does what it claims (**mostly** — generates a valid graph; but see the caveats,
      which bear on its *stated* benchmarking purpose)

Notes (own venv, uv, Python 3.12):
- `uv pip install -e '.[dev]'` — clean.
- `pytest` — **45 passed, 98.35% coverage** (23s). Coverage gate `fail_under=90` is real
  and met.
- CLI `--scale 0.0001 --provider fake --workers 2` — ran; produced exactly 1,000 accounts,
  9,000 transactions, 57 fraud tx across 10 rings. Counts match the README's scale table.
- `python -m gen_fraud_graph.verify` — "All fraud patterns verified successfully."
- **Independently verified** (not trusting their verify): all 10 cycles close (last→first
  edge present), embeddings are 768-dim on both normal and fraud edges, and **0 accounts
  are reused across rings** — the disjoint-ring bugfix (#14) genuinely holds. (This session's
  check was not logged; re-verified 2026-07-09 on the pipeline's seed-42 output with the same
  result — 10/10 closed, 0 reused — recorded in `findings/results.md`, "Ring closure".)

## Solid or half-baked?
**Solid, and genuinely hand-engineered — not an autoresearch dump.** Evidence:
- **Real commit history** spanning 2026-05-26 → 2026-07-08, ~16 commits, *multiple external
  contributors* with signed CLAs (fabio-rovai, akhilesharora, sergioballesteros-vd) and
  merged bugfix PRs (#12 remainder rows across batches, #14 disjoint fraud-ring accounts).
  This is the opposite of the "single-day dump" pattern the project warns about.
- **Substantive test suite**: 577 lines across 9 files, one per module, incl. end-to-end
  generator and verify tests. 98% coverage is earned, not decorative.
- Clean module separation, typed dataclass config, docstrings, a maintained CHANGELOG that
  honestly documents the two bugfixes, and full OSS hygiene (Apache-2.0 + NOTICE, CONTRIBUTING,
  SECURITY, CODEOWNERS, CI matrix, CodeQL, codecov, OpenSSF Scorecard, dep-scan, dependabot —
  badge set per their README, accessed 2026-07-09).
- Honest README: explicitly says the PyPI badge is pre-provisioned and `pip install` will
  fail until published. That's a corrected doc (PR #15), not overclaiming.

Two real weaknesses — both about *data realism / reproducibility*, not code quality:

1. **The injected fraud is trivially separable — undercuts the "benchmarking" claim.**
   Fraud edges all have `amount == 9999.0`; normal edges are 10.01–499.95. Measured: the
   two are **perfectly separable by amount alone** (max normal < min fraud). A one-line
   `amount > 500` rule scores 100% precision/recall. Descriptions are also drawn from
   disjoint fixed vocabularies (normal vs "suspicious"), so text is a second giveaway. And
   account `risk_score` is uniform random noise, uncorrelated with ring membership. So the
   default is **self-defeating**: the generator injects genuinely relational structure —
   4–7-hop cyclic laundering rings, real and independently verified — then stamps every ring
   edge with a constant amount that makes that structure unnecessary for detection (no feature
   overlap, no label noise, no ambiguity). The *graph topology* is the only part that would
   require a graph method to find — but you'd never need one given the amount tell, which
   defeats the README's own GNN/AML-benchmarking use case. **For our pipeline this is a feature to exploit and a caveat to
   report, not a blocker**: it gives the detector a clean, known-easy target, which is fine
   for a plumbing demo as long as we *say* the task is trivial and don't claim the detector
   is impressive.

2. **Not reproducible — no seed; the project's "seeds fixed" bar (README, Methodology) is not met by this tool.**
   `Config` has no seed parameter. Worker chunks self-seed `random` by `start_id`/`start_tx_id`,
   so **accounts and the normal-transaction graph are incidentally reproducible**. But the
   fraud-ring generator (`typologies.py`) runs in the main process and **never seeds**, and
   `fake` embeddings use `np.random.rand` with **no seed**. Measured across two identical runs:
   accounts identical, normal-tx graph identical, **fraud rings differ, embeddings differ.**
   Consequence for the pipeline: the fraud *labels* move every run, so a specific fraud
   decision can't be reproduced. We'll need to pin this ourselves (seed in our glue, or a
   minimal documented patch — logged in what-broke.md first, per the prime directive).

Minor: `neptune` format drops the embedding on transaction edges (keeps it on account
nodes); the generic-CSV transaction schema keeps it. Internally consistent, just asymmetric.

## Would it slot into a real pipeline (e.g. my OSL Pay reporting work)?
**Yes, with glue** — as exactly what it is: a data-source stub for demos/tests, not a
realistic fraud benchmark. For *this* project's slice it's the right feeder into the
detector. Before relying on it: (a) pin a seed for reproducible labels, (b) treat the
detector task as known-trivial and report it as such, (c) if we ever want a real benchmark,
we'd have to overlap the fraud/normal amount and description distributions ourselves — the
tool gives no knob for that. For OSL-Pay-style reporting it's only useful as synthetic
load/test data, never as a stand-in for real transaction distributions.

## Verdict
**solid engineering with a self-defeating default** — real, tested, multi-contributor work
with clean OSS hygiene (CI, codecov, CodeQL, OpenSSF Scorecard; parallel workers; resume
support; an honest PyPI-not-yet-live disclosure); runs and does what the code claims. The two
caveats stand unchanged and are about the *data*, not the code: (1) the injected relational
structure — genuinely real 4–7-hop rings — is made unnecessary for detection by its own
hardcoded amounts, defeating the stated GNN/AML-benchmarking use case; (2) fraud rings and
embeddings are non-reproducible as shipped (no seed). Both worked around in our glue and
reported honestly downstream.
