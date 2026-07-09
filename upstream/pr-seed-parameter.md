# [DRAFT — not filed] PR: add an optional `seed` parameter to `Config` for reproducible generation

> Draft PR description for `SantanderAI/gen-fraud-graph`. Not filed, no branch pushed.
> Companion to [`issue-no-seed.md`](./issue-no-seed.md).

## Motivation
Two runs with identical configuration currently produce different fraud labels and different
embeddings: per-worker chunks self-seed by shard id (`generator.py:77`, `generator.py:154`),
but the fraud-ring stage (`typologies.py`, main process) and the `fake` embedding provider
(`embeddings.py:80`, `np.random.rand`) never seed, and `Config` has no seed field. Evidence
and diff procedure: [`findings/what-broke.md` L37–L57](../findings/what-broke.md).

For a dataset generator aimed at benchmarking (and published in a governance/audit context),
"same config → same dataset" is the property that makes reported numbers checkable. This PR
adds it with a one-field, backwards-compatible change.

## Proposed change (minimal diff sketch)

```python
# src/gen_fraud_graph/config.py
@dataclass
class Config:
    ...
    seed: int | None = None   # None = current (unseeded) behaviour


# src/gen_fraud_graph/generator.py — entry point of FraudGraphGenerator.run()
def run(self) -> None:
    if self.config.seed is not None:
        random.seed(self.config.seed)      # covers main-process fraud-ring generation
        np.random.seed(self.config.seed)   # covers the fake embedding provider
    ...
```

CLI mirror:

```python
parser.add_argument("--seed", type=int, default=None,
                    help="Seed for reproducible output (default: unseeded)")
```

Notes on scope:
- **Backwards compatible:** default `None` leaves every existing invocation bit-for-bit
  unchanged.
- **Worker chunks are untouched.** They already self-seed by shard id and are deterministic;
  the gap is only the main-process fraud stage and the embeddings. (A follow-up could derive
  worker seeds from `config.seed` so that *different* seeds also vary the account/transaction
  layer, but that changes existing behaviour and is deliberately out of scope here.)
- **Global-RNG caveat:** seeding module-level `random`/`np.random` affects the host process.
  The cleaner long-term shape is instance RNGs (`random.Random(seed)` /
  `np.random.default_rng(seed)`) threaded through `typologies.py` and `embeddings.py` — larger
  diff, happy to do it instead if maintainers prefer.

## How we know it works
We have been running exactly this logic from outside the package (seeding the globals in the
same process immediately before `FraudGraphGenerator(cfg).run()` —
`pipeline/adapters/gen_fraud_graph_run.py` L28–L30 in our repo) and verified the final dataset
is **byte-identical across runs** with the same seed
([`findings/what-broke.md` L177–L185](../findings/what-broke.md)). The PR moves that fix to
where it belongs.

## Suggested test
```python
def test_seed_reproducible(tmp_path):
    cfgs = [Config(scale_factor=0.0001, embedding_provider="fake", workers=1,
                   output_dir=str(tmp_path / d), seed=42) for d in ("a", "b")]
    for cfg in cfgs:
        FraudGraphGenerator(cfg).run()
    assert (tmp_path / "a" / "fraud_cases.csv").read_bytes() == \
           (tmp_path / "b" / "fraud_cases.csv").read_bytes()
```
