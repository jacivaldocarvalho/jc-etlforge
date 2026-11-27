"""Pipeline composition and execution.

A :class:`Pipeline` wires one source, zero or more transformers, and one
sink into a linear chain (later sprints will support DAGs and branches).
The ``>>`` operator composes components, and the pipeline itself is a
context manager that yields a :class:`PipelineContext` on entry.
"""

from __future__ import annotations

from types import TracebackType
from typing import Any

from jc_etlforge.core.base import Sink, Source, Transformer
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.exceptions import PipelineError


class Pipeline:
    """A linear chain of Source -> [Transformer, ...] -> Sink.

    Example:
        >>> pipeline = Pipeline("demo")
        >>> pipeline.source(MySource())            # doctest: +SKIP
        >>> pipeline.transform(MyTransformer())    # doctest: +SKIP
        >>> pipeline.sink(MySink())                # doctest: +SKIP
        >>> with pipeline as ctx:                  # doctest: +SKIP
        ...     pipeline.run(ctx)
    """

    def __init__(self, name: str = "pipeline") -> None:
        self.name = name
        self._source: Source | None = None
        self._transformers: list[Transformer] = []
        self._sink: Sink | None = None
        self._context: PipelineContext | None = None

    # -- builder API -------------------------------------------------------

    def source(self, source: Source) -> Pipeline:
        if self._source is not None:
            raise PipelineError(f"pipeline {self.name!r} already has a source")
        self._source = source
        return self

    def transform(self, transformer: Transformer) -> Pipeline:
        self._transformers.append(transformer)
        return self

    def sink(self, sink: Sink) -> Pipeline:
        if self._sink is not None:
            raise PipelineError(f"pipeline {self.name!r} already has a sink")
        self._sink = sink
        return self

    # -- operator composition ---------------------------------------------

    def __rshift__(self, other: Any) -> Pipeline:
        """Allow ``source >> pipeline`` or ``pipeline >> sink`` sugar."""
        if isinstance(other, Source):
            return self.source(other)
        if isinstance(other, Transformer):
            return self.transform(other)
        if isinstance(other, Sink):
            return self.sink(other)
        raise TypeError(f"cannot compose Pipeline with {type(other).__name__}")

    # -- context manager ---------------------------------------------------

    def __enter__(self) -> PipelineContext:
        self._context = PipelineContext(name=self.name)
        self._context.__enter__()
        return self._context

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._context is not None:
            self._context.__exit__(exc_type, exc, tb)
            self._context = None

    # -- execution ---------------------------------------------------------

    def validate(self) -> None:
        """Raise :class:`PipelineError` if the pipeline is incomplete."""
        if self._source is None:
            raise PipelineError(f"pipeline {self.name!r} has no source")
        if self._sink is None:
            raise PipelineError(f"pipeline {self.name!r} has no sink")

    def run(self, context: PipelineContext | None = None) -> PipelineContext:
        """Execute the pipeline and return the context with metrics."""
        self.validate()
        ctx = context or self._context
        if ctx is None:
            raise PipelineError(
                "pipeline.run requires a context; use 'with pipeline as ctx:'"
            )
        ctx.logger.info("pipeline %s starting", self.name)

        records: Any = self._source.run(ctx)  # type: ignore[union-attr]
        for transformer in self._transformers:
            records = transformer.run(records, ctx)
        self._sink.run(records, ctx)  # type: ignore[union-attr]

        ctx.logger.info(
            "pipeline %s finished in %.3fs: %s",
            self.name,
            ctx.elapsed,
            dict(ctx.metrics),
        )
        return ctx