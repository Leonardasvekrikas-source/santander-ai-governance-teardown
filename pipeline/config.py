"""Central config: paths, seeds, and LLM backend selection.

LLM backend is intentionally pluggable. Two supported modes:
  1. Hosted API   -> set LLM_API_KEY in .env (pay-as-you-go).
                     NOTE: a Claude Max subscription powers the apps, not necessarily the
                     programmatic API. Confirm before assuming it is free.
  2. Local model  -> set LLM_BASE_URL=http://localhost:11434/v1 (Ollama, OpenAI-compatible),
                     if llm_bridge supports a custom base URL.

Never hardcode a key. .env is gitignored.
"""
from __future__ import annotations
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

SEED = 42  # fix everything to this; multi-seed variance is a later (paper) layer

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUTS_DIR = ROOT / "pipeline" / "outputs"

# LLM backend — read at runtime, never committed.
LLM_API_KEY = os.environ.get("LLM_API_KEY")           # hosted mode
LLM_BASE_URL = os.environ.get("LLM_BASE_URL")         # local/Ollama mode; unset for hosted
LLM_MODEL = os.environ.get("LLM_MODEL", "set-me")     # depends on the chosen backend


def require_llm_backend() -> None:
    """Fail loudly (per CLAUDE.md) if no backend is configured before the report step."""
    if not LLM_API_KEY and not LLM_BASE_URL:
        raise RuntimeError(
            "No LLM backend configured. Set LLM_API_KEY (hosted) or LLM_BASE_URL (local "
            "Ollama) in .env. The Claude subscription does not cover programmatic calls."
        )
