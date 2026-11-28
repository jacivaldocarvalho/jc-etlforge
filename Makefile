# jc-etlforge — developer tasks
#
# Usage:
#   make install        # editable install with dev extras
#   make lint           # ruff
#   make test           # pytest with coverage
#   make check          # lint + test (what CI runs)
#   make build          # sdist + wheel + twine check
#   make clean          # remove build artifacts and caches
#   make publish-test   # upload to TestPyPI
#   make publish        # upload to PyPI

PYTHON ?= python
PIP ?= $(PYTHON) -m pip
PACKAGE := jc-etlforge

.PHONY: help install lint test check build clean publish-test publish

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

install:  ## Install the package with dev extras in editable mode
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

lint:  ## Run ruff
	$(PYTHON) -m ruff check src tests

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

publish-test: build  ## Upload to TestPyPI (requires TWINE_* env vars)
	$(PYTHON) -m twine upload --repository testpypi dist/*

publish: build  ## Upload to PyPI (requires TWINE_* env vars)
	$(PYTHON) -m twine upload dist/*
