"""Step 2 — train a deliberately simple fraud detector (LightGBM).

This is OUR code and a SUPPORTING ACTOR. Do not gold-plate it. Its only job is to produce
decisions for the governance tools to act on.

CONTRACT
  in:  dataset from step 1
  out: (trained_model, predictions)

RIGOR
  - Record F1 / AUC / MCC under the real class skew in findings/results.md.
  - Establish this as the BASELINE before any governance tool is claimed to add value.
"""
from __future__ import annotations


def run(data):
    raise NotImplementedError(
        "Train a small LightGBM detector on the step-1 data. Log metrics to "
        "findings/results.md as the baseline."
    )
