"""Test helper components for jc-etlforge.

This module hosts concrete Source/Transformer/Sink implementations used
across the test suite. Keeping them here (instead of in ``conftest.py``)
avoids the pytest anti-pattern of importing from ``conftest``, which can
create duplicate module instances under ``--import-mode=importlib`` and
lead to duplicated fixture registration.

It also hosts ``DummyTransformer``, a trivial Transformer used by plugin
tests (``test_plugins.py`` and ``test_cli.py``). Centralizing it here
keeps test modules from importing each other.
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


class FlakyTransformer(Transformer):
    """Transformer that raises on the first ``failures`` calls, then works.

    ``failures`` and ``succeed_after`` are class attributes (not instance
    state) on purpose: they must survive pickling for the ProcessExecutor
    tests. The default is 0 failures, so the transformer is a no-op by
    default.
    """

    failures: int = 0
    succeed_after: int = 0
    attempts: list[int] = []  # per-instance, reset by constructor

    def __init__(self, name: str = "flaky") -> None:
        super().__init__(name)
        self._attempts = 0

    def process(self, record: Any, context: PipelineContext) -> Any:
        self._attempts += 1
        if self._attempts <= type(self).failures:
            raise RuntimeError(f"transient failure #{self._attempts}")
        return record


class DummyTransformer(Transformer):
    """Trivial Transformer used by plugin and CLI tests.

    Defined here (not in a test module) so both ``test_plugins.py`` and
    ``test_cli.py`` can import it without importing each other.
    """

    def process(self, record: Any, context: PipelineContext) -> Any:
        return record
