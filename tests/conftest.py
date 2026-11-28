"""Shared pytest fixtures for jc-etlforge tests.

Helper components live in ``tests.helpers`` — never import from this
module. ``conftest.py`` is loaded by pytest as a plugin, and importing it
as a regular module can duplicate fixture registration under
``--import-mode=importlib``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.helpers import (
    DoubleTransformer,
    FilterOddTransformer,
    ListSink,
    ListSource,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def list_source() -> ListSource:
    """A source yielding ``[1, 2, 3]``."""
    return ListSource([1, 2, 3])


@pytest.fixture
def list_sink() -> ListSink:
    """An empty in-memory sink."""
    return ListSink()


@pytest.fixture
def double_transformer() -> DoubleTransformer:
    """A transformer that doubles numeric records."""
    return DoubleTransformer()


@pytest.fixture
def filter_odd_transformer() -> FilterOddTransformer:
    """A transformer that keeps only even records."""
    return FilterOddTransformer()


@pytest.fixture
def fixtures_dir() -> Path:
    """Path to the test fixtures directory."""
    return FIXTURES_DIR


@pytest.fixture
def json_fixture(fixtures_dir: Path) -> Path:
    return fixtures_dir / "sample.json"


@pytest.fixture
def csv_fixture(fixtures_dir: Path) -> Path:
    return fixtures_dir / "sample.csv"


@pytest.fixture
def positional_fixture(fixtures_dir: Path) -> Path:
    return fixtures_dir / "sample_posicional.txt"


@pytest.fixture
def positional_layout() -> dict[str, tuple[int, int]]:
    # email field is 17 chars wide ("alice@example.com"), so end = 15 + 17 = 32.
    return {"id": (0, 5), "name": (5, 15), "email": (15, 32)}
