.PHONY: setup install configure remove-key run web cli demo test lint lint-strict benchmark graphs doctor clean help environment moulinette moulinette-test moulinette-evaluate moulinette-resume moulinette-graphs local-setup run-local model-benchmark

UV_CACHE_DIR ?= $(CURDIR)/.uv-cache
MPLCONFIGDIR ?= $(CURDIR)/.cache/matplotlib
export UV_CACHE_DIR MPLCONFIGDIR
ALEA = uv run --locked --offline --extra visualization
MOULINETTE_SIZE ?= 8
MOULINETTE_SEED ?= 42
MOULINETTE_PROFILE ?= groq
OLLAMA_MODEL ?= qwen3.5:4b
export OLLAMA_MODEL
MOULINETTE_OUTPUT ?= runs/moulinette-live-$(MOULINETTE_SIZE)
MOULINETTE_CASES = runs/moulinette-diverse-$(MOULINETTE_SIZE).jsonl
MOULINETTE_PER_CHAPTER_8 = 2
MOULINETTE_PER_CHAPTER_100 = 25
MOULINETTE_PER_CHAPTER_500 = 125
MOULINETTE_PER_CHAPTER_1000 = 250
MOULINETTE_PER_CHAPTER_5000 = 1250
MOULINETTE_PER_CHAPTER = $(MOULINETTE_PER_CHAPTER_$(MOULINETTE_SIZE))

environment:
	@command -v uv >/dev/null || { printf '%s\n' 'Install uv from https://docs.astral.sh/uv/getting-started/installation/ and retry.'; exit 1; }
	@command -v python3 >/dev/null || { printf '%s\n' 'Install Python 3.11 or newer with your Linux package manager and retry.'; exit 1; }
	@python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { printf '%s\n' 'Python 3.11 or newer is required.'; exit 1; }
	@uv sync --locked --extra visualization --no-python-downloads || { printf '%s\n' 'Check Python, package index access and available disk space, then rerun make setup.'; exit 1; }

setup: environment ## Install locked dependencies and verify the engine offline.
	@$(ALEA) python -m pytest -q tests/test_combinatorics.py tests/test_reference_dataset.py
	@$(ALEA) alea inspect --profile mock

install: setup ## Alias for setup.

configure: ## Select a provider or replace its credential.
	@$(ALEA) python scripts/configure.py $(ARGS)

remove-key: ## Remove the consented local Groq credential.
	@$(ALEA) python scripts/configure.py --remove-key

run: web ## Prepare dependencies and launch ALEA.

web: environment ## Serve ALEA at http://127.0.0.1:8765 by default.
	@$(ALEA) python -m alea.evaluation.workspace $(ARGS)

cli: environment ## Prepare dependencies and launch the interactive terminal.
	@$(ALEA) alea interactive --default-profile gateway $(ARGS)

demo: ## Solve representative scripted exercises offline.
	@for exercise in win combinations moments normal; do $(ALEA) alea solve --profile mock --demo "$$exercise" || exit; done

test: ## Run the locked test suite.
	@$(ALEA) python -m pytest $(ARGS)

lint: lint-strict ## Run strict typing, Flake8, and Ruff checks.
	@$(ALEA) ruff check .
	@$(ALEA) ruff format --check .

lint-strict: ## Check strict typing and Flake8.
	@$(ALEA) mypy --strict src tests scripts remote
	@$(ALEA) flake8 --jobs 1 --max-line-length=88 src tests scripts remote

benchmark: ## Audit the reference dataset and pilot selection entirely offline.
	@$(ALEA) python -m alea.evaluation.run --profile mock --dataset reference-v1 --pilot --audit

local-setup: ## Check the installed Ollama model using the local launcher.
	@$(ALEA) python -m alea.evaluation.workspace --local --check --set model.id "$$OLLAMA_MODEL" $(ARGS)

run-local: ## Launch ALEA offline with an installed Ollama model.
	@$(ALEA) python -m alea.evaluation.workspace --local --set model.id "$$OLLAMA_MODEL" $(ARGS)

model-benchmark: moulinette-evaluate ## Screen a candidate with the default eight-case A-D pilot.

moulinette: environment ## Generate the balanced offline corpus (MOULINETTE_SIZE=8,100,500,1000,5000).
	@test -n "$(MOULINETTE_PER_CHAPTER)" || { printf '%s\n' 'Choose MOULINETTE_SIZE=8, 100, 500, 1000 or 5000.'; exit 2; }
	@$(ALEA) python -m alea.evaluation.moulinette "$(MOULINETTE_CASES)" --seed $(MOULINETTE_SEED) --per-chapter $(MOULINETTE_PER_CHAPTER)

moulinette-test: environment ## Verify every Moulinette family and staged corpus offline.
	@$(ALEA) python -m pytest -q tests/test_moulinette.py $(ARGS)

moulinette-evaluate: $(if $(filter ollama,$(MOULINETTE_PROFILE)),,environment) ## Run an A-D campaign (remote requires AUTHORIZE=1 and reviewed quota).
	@test "$(MOULINETTE_PROFILE)" = ollama || test "$(AUTHORIZE)" = 1 || { printf '%s\n' 'Remote inference requires explicit confirmation: add AUTHORIZE=1 after reviewing quota.'; exit 2; }
	@test -n "$(MOULINETTE_PER_CHAPTER)" || { printf '%s\n' 'Choose MOULINETTE_SIZE=8, 100, 500, 1000 or 5000.'; exit 2; }
	@test -f "$(MOULINETTE_CASES)" || { printf '%s\n' 'Generate the matching cases first with make moulinette.'; exit 2; }
	@$(ALEA) python -m alea.evaluation.moulinette "$(MOULINETTE_CASES)" --profile "$(MOULINETTE_PROFILE)" --seed $(MOULINETTE_SEED) --per-chapter $(MOULINETTE_PER_CHAPTER) --output "$(MOULINETTE_OUTPUT)" $(if $(filter 1,$(AUTHORIZE)),--authorize-inference) $(ARGS)

moulinette-resume: $(if $(filter ollama,$(MOULINETTE_PROFILE)),,environment) ## Resume an A-D campaign (remote requires AUTHORIZE=1).
	@test "$(MOULINETTE_PROFILE)" = ollama || test "$(AUTHORIZE)" = 1 || { printf '%s\n' 'Resuming remote inference requires explicit confirmation: add AUTHORIZE=1.'; exit 2; }
	@test -f "$(MOULINETTE_CASES)" || { printf '%s\n' 'The matching case file is missing; regenerate it with the original seed.'; exit 2; }
	@test -d "$(MOULINETTE_OUTPUT)" || { printf '%s\n' 'The campaign output/checkpoint directory does not exist.'; exit 2; }
	@$(ALEA) python -m alea.evaluation.moulinette "$(MOULINETTE_CASES)" --profile "$(MOULINETTE_PROFILE)" --seed $(MOULINETTE_SEED) --per-chapter $(MOULINETTE_PER_CHAPTER) --output "$(MOULINETTE_OUTPUT)" $(if $(filter 1,$(AUTHORIZE)),--authorize-inference) $(ARGS) --resume

moulinette-graphs: environment ## Regenerate Moulinette SVG graphs from a completed run (MOULINETTE_OUTPUT=...).
	@test -f "$(MOULINETTE_OUTPUT)/results.json" || { printf '%s\n' 'No completed results.json at MOULINETTE_OUTPUT.'; exit 2; }
	@$(ALEA) python -c 'from pathlib import Path; import sys; from alea.evaluation.moulinette import figures; figures(Path(sys.argv[1]), Path(sys.argv[1]).name)' "$(MOULINETTE_OUTPUT)"

graphs: ## Render scripted normal density and distribution graphs.
	@$(ALEA) alea solve --profile mock --demo normal --graphs --sample-graphs --graph-format png --graph-format svg $(ARGS)

doctor: environment ## Probe the selected model without a solve.
	@$(ALEA) python scripts/configure.py --doctor $(ARGS)

clean: ## Remove build outputs and test caches. Preserve user data and evidence.
	rm -rf -- build dist .coverage .pytest_cache .ruff_cache .mypy_cache
	find src tests -type d -name __pycache__ -prune -exec rm -rf -- {} +

help: ## List public commands, even before installation.
	@awk -F ':.*## ' '/^[a-z][a-z-]*:.*## / {printf "  make %-13s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
