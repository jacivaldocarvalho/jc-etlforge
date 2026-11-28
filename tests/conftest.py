"""Shared pytest fixtures for jc-etlforge tests.

Helper components live in ``tests.helpers`` — never import from this
module. ``conftest.py`` is loaded by pytest as a plugin, and importing it
as a regular module can duplicate fixture registration under
``--import-mode=importlib``.
"""

from __future__ import annotations

import pytest

from tests.helpers import (
    DoubleTransformer,
    FilterOddTransformer,
    ListSink,
    ListSource,
)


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