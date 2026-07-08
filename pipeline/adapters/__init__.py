"""Adapter scripts, each run BY a vendored repo's own venv python (never imported into the
pipeline env). They must depend only on that repo's package + stdlib/numpy — never on the
`pipeline` package — because they execute in a different interpreter. Data crosses the
boundary as files (paths passed on argv)."""
