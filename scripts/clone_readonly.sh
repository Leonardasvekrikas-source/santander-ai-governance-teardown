#!/usr/bin/env bash
# STUDY-ONLY repos — read for the teardown, gitignored, throwaway.
set -euo pipefail
ORG=https://github.com/SantanderAI
mkdir -p vendor/_readonly
for r in autoguardrails auto-bayesian linear-adapter-trainer genetic-algorithm \
         sota-stressed-datasets ralph ralph-vault-skill causal-perception-implementation; do
  git clone --depth 1 "$ORG/$r.git" "vendor/_readonly/$r"
done
echo "Study-only repos cloned to vendor/_readonly/ (not tracked)."
