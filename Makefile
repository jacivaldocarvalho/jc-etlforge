# jc-etlforge — developer tasks
#
# Usage:
#   make install        # editable install with dev extras
#   make lint           # ruff check
#   make format         # ruff format (modifies files)
#   make test           # pytest with coverage
#   make check          # lint + test (what CI runs)
#   make build          # sdist + wheel + twine check
#   make clean          # remove build artifacts and caches
#   make pre-commit     # install and run pre-commit hooks
#   make publish-test   # upload to TestPyPI
#   make publish        # upload to PyPI

PYTHON ?= python
PIP ?= $(PYTHON) -m pip
PACKAGE := jc-etlforge

.PHONY: help install lint format test check build clean pre-commit publish-test publish

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

install:  ## Install the package with dev extras in editable mode
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

lint:  ## Run ruff check
	$(PYTHON) -m ruff check src tests

format:  ## Run ruff format (modifies files)
	$(PYTHON) -m ruff format src tests

test:  ## Run pytest with coverage
	$(PYTHON) -m pytest --cov=jc_etlforge --cov-report=term-missing

check: lint test  ## Run lint and tests (matches CI)

build: clean  ## Build sdist and wheel, then validate with twine
	$(PYTHON) -m build
	$(PYTHON) -m twine check dist/*

clean:  ## Remove build artifacts and caches
	rm -rf dist/ build/ src/*.egg-info .pytest_cache .ruff_cache .coverage htmlcov/
	find . -type d -name '__pycache__' -prune -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete

pre-commit:  ## Install and run pre-commit hooks
	$(PIP) install pre-commit
	pre-commit install
	pre-commit run --all-files

publish-test: build  ## Upload to TestPyPI (requires TWINE_* env vars)
	$(PYTHON) -m twine upload --repository testpypi dist/*

publish: build  ## Upload to PyPI (requires TWINE_* env vars)
	$(PYTHON) -m twine upload dist/*
