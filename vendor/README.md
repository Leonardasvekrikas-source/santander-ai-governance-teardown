# vendor/ — Santander's code, not ours

- **Integrated repos** (used by the pipeline) are git **submodules** here:
  `gen-fraud-graph`, `mutatis-mutandis`, `mech-gov-framework`, `llm_bridge`.
  Their code stays unmodified; provenance is preserved for Apache-2.0 attribution/NOTICE.
- **Study-only repos** (read for the teardown, not run) are throwaway clones under
  `_readonly/` and are gitignored.

Do **not** edit vendored code to make it work. Log friction to `../findings/what-broke.md`.

Run `make vendor` (submodules) and `make readonly` (study clones).
