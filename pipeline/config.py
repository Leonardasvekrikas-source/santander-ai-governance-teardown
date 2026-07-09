"""Central config: paths, seeds, and LLM backend selection.

LLM backend is intentionally pluggable. Two supported modes:
  1. Hosted API   -> set LLM_API_KEY in .env (pay-as-you-go).
                     NOTE: a consumer chat-app subscription does not necessarily cover the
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
RAW_DIR = DATA_DIR / "raw"
OUTPUTS_DIR = ROOT / "pipeline" / "outputs"
VENDOR_DIR = ROOT / "vendor"
ADAPTERS_DIR = ROOT / "pipeline" / "adapters"
FINDINGS_DIR = ROOT / "findings"


def vendor_python(repo: str) -> Path:
    """Return the interpreter of a vendored repo's OWN venv.

    Per-repo isolation (see README, Methodology): each vendored tool is invoked in its own venv via
    subprocess, never installed into this shared env. Fails LOUDLY if the venv is missing
    so a fresh clone points the user at the setup step instead of silently half-running.
    """
    venv = VENDOR_DIR / repo / ".venv"
    candidates = [venv / "Scripts" / "python.exe", venv / "bin" / "python"]
    for py in candidates:
        if py.exists():
            return py
    raise RuntimeError(
        f"No venv for vendored repo '{repo}' at {venv}. "
        f"Build the vendored environments first: `make envs` "
        f"(or `bash scripts/setup_envs.sh`). Each repo gets its OWN env (see README, Methodology)."
    )


def run_adapter(repo: str, adapter: str, argv: list[str]) -> None:
    """Run one of our adapter scripts inside a vendored repo's OWN venv (subprocess).

    `adapter` is a filename under pipeline/adapters/. Non-zero exit raises (fail loud).
    """
    import subprocess

    cmd = [str(vendor_python(repo)), str(ADAPTERS_DIR / adapter), *[str(a) for a in argv]]
    print(f"  -> [{repo} venv] {adapter} {' '.join(str(a) for a in argv)}")
    subprocess.run(cmd, check=True)

# LLM backend — read at runtime, never committed.
LLM_API_KEY = os.environ.get("LLM_API_KEY")           # hosted mode
LLM_BASE_URL = os.environ.get("LLM_BASE_URL")         # local/Ollama mode; unset for hosted
LLM_MODEL = os.environ.get("LLM_MODEL", "set-me")     # depends on the chosen backend


def require_llm_backend() -> None:
    """Fail loudly (project rule: no silent half-states) if no backend is configured."""
    if not LLM_API_KEY and not LLM_BASE_URL:
        raise RuntimeError(
            "No LLM backend configured. Set LLM_API_KEY (hosted) or LLM_BASE_URL (local "
            "Ollama) in .env. A chat-app subscription does not cover programmatic API calls."
        )
