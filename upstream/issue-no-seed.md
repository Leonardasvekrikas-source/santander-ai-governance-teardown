# [FILED 2026-07-09 as SantanderAI/gen-fraud-graph#25 — https://github.com/SantanderAI/gen-fraud-graph/issues/25] gen-fraud-graph: no seed parameter — fraud rings and embeddings are non-deterministic

> Filed — see header. Evidence links below point into this repo; the filed version uses
> SHA-pinned permalinks.

## Summary
`Config` exposes no seed parameter, and two of the three generation stages never seed their
RNGs — so two runs with **identical arguments** produce **different fraud labels and different
embeddings**. For a dataset whose stated purpose is benchmarking fraud detection, this means a
reported score cannot be tied to a reproducible dataset.

## What we observed
Ran the generator twice with identical arguments (`--scale 0.0001 --provider fake --workers 1`)
and diffed the outputs:

- accounts: **identical**
- normal-transaction graph: **identical**
- `fraud_cases.csv` (which accounts / ring depths): **differs between runs**
- embedding columns: **differ between runs**

Full write-up with the diff procedure: [`findings/what-broke.md` L37–L57](../findings/what-broke.md)
("gen-fraud-graph — reproducibility").

## Why (code locations)
Seeding exists, but only inside the per-worker chunks:

- `src/gen_fraud_graph/generator.py:77` — `random.seed(start_id)` (account workers)
- `src/gen_fraud_graph/generator.py:154` — `random.seed(start_tx_id)` (transaction workers)

That is why accounts and normal transactions *are* deterministic. But:

- the fraud-ring generator (`src/gen_fraud_graph/typologies.py`) runs in the **main process**
  and never seeds `random`;
- the `fake` embedding provider calls `np.random.rand` unseeded
  (`src/gen_fraud_graph/embeddings.py:80`);
- `src/gen_fraud_graph/config.py` contains no seed field at all (grep for `seed`: zero hits).
- The gap exists at the **documented interface**, not just in code: the README's CLI reference
  documents `--scale`, `--provider`, `--workers`, `--format`, `--skip-accounts` and `--output`
  — and no seed flag anywhere
  (https://github.com/SantanderAI/gen-fraud-graph, accessed 2026-07-09).

So the two stages that determine *which accounts are fraudulent* and *what their embeddings
look like* are exactly the unseeded ones.

## Why it matters
Reproducibility is not a nice-to-have for this tool's audience: benchmark results, fairness
audits, and any governance/audit trail built on generated data all need "same config → same
dataset." Right now the fraud labels — the most important column — are the non-reproducible
part.

## Proposed fix (workaround we verified)
We worked around this **without modifying the package**, by seeding the global RNGs in the
same process immediately before constructing the generator:

```python
# our adapter (pipeline/adapters/gen_fraud_graph_run.py, L28–L30)
random.seed(args.seed)
np.random.seed(args.seed)
# ...then:
FraudGraphGenerator(cfg).run()
```

Because the fraud-ring stage runs in the caller's process, this makes it deterministic; we
verified the final dataset is **byte-identical across runs** with the same seed
([`findings/what-broke.md` L177–L185](../findings/what-broke.md), "fixed at the adapter").

The upstream-proper version of this is a `seed` field on `Config` (default `None` =
current behaviour, fully backwards-compatible). A concrete diff sketch is in the companion
PR draft: [`pr-seed-parameter.md`](./pr-seed-parameter.md).
