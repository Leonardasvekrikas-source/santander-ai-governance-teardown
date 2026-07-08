"""Adapter: draft a governed decision report with llm_bridge.

Runs under vendor/llm_bridge/.venv (imports `llm_bridge`). REAL backend only (per the plan):
reads the backend from LLM_* env vars and routes through llm_bridge's `openai` provider, which
also targets any OpenAI-compatible endpoint (Ollama/vLLM/gateway) via base_url. No mock.

Env:
  LLM_MODEL     required (e.g. "gpt-4o-mini", or an Ollama tag like "llama3.1")
  LLM_API_KEY   hosted mode (real key)
  LLM_BASE_URL  local/compatible mode (e.g. http://localhost:11434/v1); dummy key allowed
"""
from __future__ import annotations

import argparse
import csv
import json
import os

from llm_bridge import create_llm

SYSTEM = (
    "You are a bank compliance analyst. Write a concise, factual governed-decision report for "
    "a single flagged transaction case. Use ONLY the facts provided — do not invent names, "
    "amounts, laws, or details. Neutral regulatory tone. Under 200 words. Structure: Decision, "
    "Basis (the gate that fired), Model signal, Fairness audit, Next step."
)


def _pick_gated_case(decisions_path: str) -> dict:
    with open(decisions_path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        if r["gate_id"]:
            return r
    return rows[0]  # fallback: no gate fired (step 4 would already have complained)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--decisions", required=True)
    ap.add_argument("--fairness", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    case = _pick_gated_case(args.decisions)
    fairness = json.loads(open(args.fairness, encoding="utf-8").read())

    facts = (
        f"Case ID: {case['account_id']}\n"
        f"Governed decision: {case['governed_decision']}\n"
        f"Gate fired: {case['gate_id']}\n"
        f"Gate rationale: {case['rationale']}\n"
        f"Detector fraud probability: {float(case['risk_score']):.3f}\n"
        f"Regulatory flags: {case['flags'] or 'none'}\n"
        f"Fairness audit (situation testing over the protected attribute, honest decisions): "
        f"{fairness['n_flagged_discriminated']}/{fairness['n_protected_individuals']} "
        f"individuals flagged for potential discrimination (mean diff {fairness['mean_org_diff']})."
    )

    model = os.environ.get("LLM_MODEL", "set-me")
    cfg = {
        "provider": "openai",
        "model": model,
        "api_key": os.environ.get("LLM_API_KEY") or "no-key",  # dummy ok for local endpoints
        "base_url": os.environ.get("LLM_BASE_URL"),
    }
    llm = create_llm(cfg)
    resp = llm.chat(
        [{"role": "system", "content": SYSTEM}, {"role": "user", "content": facts}],
        temperature=0.2,
        max_tokens=400,
    )

    report = (
        f"# Governed Decision Report — case {case['account_id']}\n\n"
        f"_Model: {resp.model} · provider: {llm.provider} · tokens: {resp.total_tokens}_\n\n"
        f"{resp.content.strip()}\n\n"
        f"---\n\n## Underlying facts (verbatim, for audit)\n\n```\n{facts}\n```\n"
    )
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(report)
    print(f"  [llm_bridge] report via {llm.provider}/{resp.model} ({resp.total_tokens} tok) -> {args.out}")


if __name__ == "__main__":
    main()
