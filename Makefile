.PHONY: run install clean lint-strict help

run: ## Check the local configuration. Pass CLI flags with ARGS="--format json".
	@uv run --locked --offline alea check-config $(ARGS)

install: ## Install ALEA and its locked development tools with uv.
	uv sync --locked --group dev

clean: ## Remove build outputs, coverage data and tool caches. Keep the virtual environment.
	rm -rf -- build dist .coverage .pytest_cache .ruff_cache .mypy_cache
	find src tests -type d -name __pycache__ -prune -exec rm -rf -- {} +

lint-strict: ## Check src and tests with strict mypy and Flake8.
	uv run --locked --offline mypy --strict src tests
	uv run --locked --offline flake8 --max-line-length=88 src tests

help: ## List the Make targets and show ALEA's command-line help.
	@echo "Make targets"
	@awk -F ':.*## ' '/^[a-zA-Z0-9_-]+:.*## / {printf "  make %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n'
	@uv run --locked --offline alea --help
