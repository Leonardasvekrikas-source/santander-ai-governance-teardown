#!/usr/bin/env bash
# INTEGRATED repos — part of the deliverable, kept as submodules for provenance.
set -euo pipefail
ORG=https://github.com/SantanderAI
git submodule add "$ORG/gen-fraud-graph.git"    vendor/gen-fraud-graph
git submodule add "$ORG/mutatis-mutandis.git"   vendor/mutatis-mutandis
git submodule add "$ORG/mech-gov-framework.git" vendor/mech-gov-framework
git submodule add "$ORG/llm_bridge.git"         vendor/llm_bridge
echo "Submodules added. Remember: each gets its OWN env (see README, Methodology)."
