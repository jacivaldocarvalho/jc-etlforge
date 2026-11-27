"""Base abstractions for ETL components.

Every component in a pipeline is either a :class:`Source`, a
:class:`Transformer`, or a :class:`Sink`. They share a tiny contract:

* a ``name`` for logging and errors,
* a ``run`` method that takes a :class:`PipelineContext`,
* a ``__call__`` convenience so components can be invoked like functions.

Concrete implementations live in ``jc_etlforge.components`` (Sprint 3).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from typing import Any

from jc_etlforge.core.context import PipelineContext


class Component(ABC):
    """Common behaviour for all pipeline components."""

    def __init__(self, name: str | None = None) -> None:
        self.name = name or type(self).__name__

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return f"{type(self).__name__}(name={self.name!r})"

    @abstractmethod
    def run(self, *args: Any, **kwargs: Any) -> Any:
        """Execute the component. Signature varies per subclass."""


class Source(Component, ABC):
    """Produces data for a pipeline.

    ``read`` returns an iterator of records. Implementations should be
    lazy so large inputs don't need to fit in memory.
    """

    @abstractmethod
    def read(self, context: PipelineContext) -> Iterator[Any]:
        """Yield records from the underlying data store."""

    def run(self, context: PipelineContext) -> Iterator[Any]:
        context.logger.debug("source %s starting", self.name)
        for record in self.read(context):
            context.record("rows.read")
            yield record
        context.logger.debug("source %s finished", self.name)


class Transformer(Component, ABC):
    """Transforms a stream of records.

    ``process`` receives one record and returns zero, one, or many records
    (``None`` or an iterable). Returning ``None`` filters the record out.
    """

    @abstractmethod
    def process(self, record: Any, context: PipelineContext) -> Any:
        """Transform a single record."""

    def run(
        self, records: Iterable[Any], context: PipelineContext
    ) -> Iterator[Any]:
        context.logger.debug("transformer %s starting", self.name)
        for record in records:
            result = self.process(record, context)
            if result is None:
                context.record("rows.filtered")
                continue
            if isinstance(result, (list, tuple, Iterator)):
                yield from result
            else:
                yield result
            context.record("rows.transformed")
        context.logger.debug("transformer %s finished", self.name)


class Sink(Component, ABC):
    """Consumes records from a pipeline."""

    @abstractmethod
    def write(self, record: Any, context: PipelineContext) -> None:
        """Persist a single record."""

    def run(
        self, records: Iterable[Any], context: PipelineContext
    ) -> None:
        context.logger.debug("sink %s starting", self.name)
        for record in records:
            self.write(record, context)
            context.record("rows.written")
        context.logger.debug("sink %s finished", self.name)
