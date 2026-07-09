#!/usr/bin/env bash
# Build ONE isolated venv per integrated vendored repo (per-repo isolation, README Methodology —
# they were released the same day with unknown pins and must not share an env).
# Idempotent: re-running just re-syncs each venv. Requires `uv` on PATH.
set -euo pipefail

PY=3.12
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# repo -> pip target (extras the PIPELINE needs at runtime, not full dev);
# extra args after the target are OUR adapters' own runtime deps, installed alongside.
build () {
  local repo="$1" target="$2"
  shift 2
  local dir="$ROOT/vendor/$repo"
  echo "=== $repo ==="
  if [ ! -d "$dir" ]; then
    echo "  MISSING: $dir — run 'make vendor' first." >&2
    exit 1
  fi
  ( cd "$dir" \
    && { [ -d .venv ] || uv venv --python "$PY" .venv; } \
    && uv pip install --python .venv -e "$target" "$@" )
}

build gen-fraud-graph    "."          # numpy/pandas/tqdm; fake embeddings need nothing extra
build mutatis-mutandis   "."          # numpy/pandas/scipy/sklearn
build mech-gov-framework "." pandas   # pandas is OUR adapter's dep (mech_gov_gate.py imports it; mech-gov itself does not declare it)
build llm_bridge         ".[openai]"  # OpenAI SDK for the openai-compatible/Ollama report path

echo
echo "All vendored envs built. The pipeline invokes each via its own .venv (see pipeline/config.py::vendor_python)."
