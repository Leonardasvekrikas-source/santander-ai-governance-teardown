ORG := https://github.com/SantanderAI

.PHONY: init vendor readonly pipeline lint clean

init:
	uv sync

vendor:
	bash scripts/add_submodules.sh

readonly:
	bash scripts/clone_readonly.sh

pipeline:
	uv run python -m pipeline.run

lint:
	uv run ruff check .

clean:
	rm -rf pipeline/outputs/* data/*
