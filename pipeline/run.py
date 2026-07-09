"""The pipeline slice: one fraud decision, end to end.

Linear. Five steps. NOT a DAG (a deliberate rule — see README, Methodology). Each step is
deliberately thin — the point
is to see where Santander's governance tools compose and where they break, and to LOG the
breakage (findings/what-broke.md) rather than paper over it.
"""
from __future__ import annotations

from pipeline.steps import (
    make_data,
    train_detector,
    fairness_test,
    governance_gate,
    draft_report,
)


def main() -> None:
    data = make_data.run()                              # gen-fraud-graph -> synthetic data
    model, preds = train_detector.run(data)             # LightGBM baseline detector
    fairness = fairness_test.run(model, data, preds)    # mutatis-mutandis
    decision = governance_gate.run(preds, fairness)     # mech-gov-framework
    draft_report.run(decision, fairness)                # llm_bridge -> governed report
    print("Pipeline finished. Check pipeline/outputs/ and findings/.")


if __name__ == "__main__":
    main()
