"""Test helper components for jc-etlforge.

This module hosts concrete Source/Transformer/Sink implementations used
across the test suite. Keeping them here (instead of in ``conftest.py``)
avoids the pytest anti-pattern of importing from ``conftest``, which can
create duplicate module instances under ``--import-mode=importlib`` and
lead to duplicated fixture registration.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from jc_etlforge.core.base import Sink, Source, Transformer
from jc_etlforge.core.context import PipelineContext


class ListSource(Source):
    """Source that yields items from an in-memory list."""

    def __init__(self, data: list[Any], name: str = "list-source") -> None:
        super().__init__(name)
        self.data = data

    def read(self, context: PipelineContext) -> Iterator[Any]:
        yield from self.data


class DoubleTransformer(Transformer):
    """Transformer that multiplies numeric records by two."""

    def __init__(self, name: str = "double") -> None:
        super().__init__(name)

    def process(self, record: Any, context: PipelineContext) -> Any:
        return record * 2


class FilterOddTransformer(Transformer):
    """Transformer that drops odd records (returns ``None`` for them)."""

    def __init__(self, name: str = "filter-odd") -> None:
        super().__init__(name)

    def process(self, record: Any, context: PipelineContext) -> Any:
        return record if record % 2 == 0 else None


class ListSink(Sink):
    """Sink that accumulates records in an in-memory list."""

    def __init__(self, name: str = "list-sink") -> None:
        super().__init__(name)
        self.collected: list[Any] = []

    def write(self, record: Any, context: PipelineContext) -> None:
        self.collected.append(record)