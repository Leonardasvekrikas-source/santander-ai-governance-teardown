"""Adapter: generate a small synthetic fraud graph with gen-fraud-graph.

Runs under vendor/gen-fraud-graph/.venv (imports `gen_fraud_graph`). Writes CSVs to --out.

Reproducibility fix (see notes/gen-fraud-graph.md + findings/what-broke.md): gen-fraud-graph
never seeds the fraud-ring generator (main process) or its `fake` embeddings, so fraud
placement varies run-to-run. We seed the GLOBAL RNG here, in the adapter, BEFORE calling their
generator — the fraud step runs in this same process, so it becomes deterministic. Account /
normal-transaction workers already self-seed by shard id. This fixes reproducibility WITHOUT
editing vendored code.
"""
from __future__ import annotations

import argparse
import random

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser(description="Seeded gen-fraud-graph run for the pipeline slice.")
    ap.add_argument("--scale", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--fraud-rings", type=int, default=None)
    args = ap.parse_args()

    # Seed the main-process RNGs the fraud-ring generator + fake fraud embeddings use.
    random.seed(args.seed)
    np.random.seed(args.seed)

    from gen_fraud_graph import Config, FraudGraphGenerator

    cfg = Config(
        scale_factor=args.scale,
        num_fraud_rings=args.fraud_rings,
        embedding_provider="fake",
        workers=1,
        output_format="csv",
        output_dir=args.out,
    )
    FraudGraphGenerator(cfg).run()


if __name__ == "__main__":
    main()
