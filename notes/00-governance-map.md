# The governance map (feeds README)

Working thesis: Santander published roughly one tool per governance question. Confirm or
break this as you go — if the map does not hold, that itself is a finding.

| Question | Tool(s) | Confirmed? | Verdict |
|---|---|---|---|
| Fair / non-discriminatory | mutatis-mutandis, causal-perception-implementation | mutatis-mutandis: yes (individual discrimination testing) | mutatis-mutandis: **rough** (core single-attr ST works & detects discrimination; `run_mul` multidimensional path + `include_centers` cfST both crash; green CI hides them) |
| Explainable | auto-bayesian | | |
| Autonomy controlled (gates, hard limits) | mech-gov-framework | yes (governs LLM decisions via mechanical gates) | **rough** (deterministic hard-gate/ambiguity core is genuinely solid & LLM-free; but E3 commit-reveal is decorative no-op, CEFL/I6Q are form/verbosity heuristics; 25 "design spec" refs → spec-driven/agent-assisted smell) |
| Generative output on-policy | autoguardrails | | |
| Holds up under stress | sota-stressed-datasets | | |
| Plumbing / enablers | llm_bridge, gen-fraud-graph, linear-adapter-trainer, genetic-algorithm, ralph, ralph-vault-skill | gen-fraud-graph: yes (pure plumbing); llm_bridge: yes (LLM-backend abstraction) | gen-fraud-graph: **solid** (tested, multi-contributor; data is trivially separable + non-reproducible fraud/embeddings). llm_bridge: **solid** (cleanest of the four; zero-deps core CI-enforced & verified, 33 tests/91% cov, organic multi-contributor history) |

## Open questions to answer by the end
- How much of this is genuine engineering vs autoresearch-generated scaffolding?
- Do the tools assume each other, or are they truly standalone?
- Which single tool is actually production-worthy today?
