"""Pipeline composition and execution.

A :class:`Pipeline` wires one source, zero or more transformers, and one
sink into a linear chain. The ``>>`` operator composes components, and the
pipeline itself is a context manager that yields a
:class:`PipelineContext` on entry.

Sprint 4 adds optional parallel execution: ``Pipeline.run`` accepts
``executor`` (``"thread"`` or ``"process"``), ``max_workers``, and
``retries``. With the defaults (``max_workers=1``, no retries) the
behaviour is identical to Sprint 3.

To support ``ProcessExecutor``, the per-record callable passed to the
engine is a **module-level function** (:func:`_run_transformer`), not a
closure. Closures are not picklable and would break the process pool.

Metrics are always counted in the **parent** process (inside
``_apply_transformer``), so they flow back to the returned context even
when ``executor="process"``. The worker's throwaway context is only used
for logging and error messages.
"""

from __future__ import annotations

from collections.abc import Iterator
from functools import partial
from types import TracebackType
from typing import Any

from jc_etlforge.core.base import Sink, Source, Transformer
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.engine.base import Executor
from jc_etlforge.core.engine.process import ProcessExecutor
from jc_etlforge.core.engine.retry import with_retry
from jc_etlforge.core.engine.thread import ThreadedExecutor
from jc_etlforge.core.exceptions import PipelineError, RetryExhaustedError

_EXECUTORS: dict[str, type[Executor]] = {
    "thread": ThreadedExecutor,
    "process": ProcessExecutor,
}


def _run_transformer(
    transformer: Transformer,
    record: Any,
    retries: int,
    retry_backoff: float,
) -> Any:
    """Apply ``transformer.process`` to ``record`` with optional retries.

    This is a **module-level function** so ``ProcessExecutor`` can pickle
    it. It builds a throwaway ``PipelineContext`` for the worker — metrics
    are counted in the parent, not here, so the throwaway context is only
    used for logging.
    """
    ctx = PipelineContext(name=f"worker:{transformer.name}")
    if retries <= 1:
        return transformer.process(record, ctx)

    @with_retry(retries=retries, backoff=retry_backoff)
    def _attempt() -> Any:
        return transformer.process(record, ctx)

    try:
        return _attempt()
    except Exception as exc:
        raise RetryExhaustedError(
            f"transformer {transformer.name!r} failed after "
            f"{retries} attempts on record {record!r}"
        ) from exc


class Pipeline:
    """A linear chain of Source -> [Transformer, ...] -> Sink.

    Example:
        >>> pipeline = Pipeline("demo")
        >>> pipeline.source(MySource())            # doctest: +SKIP
        >>> pipeline.transform(MyTransformer())    # doctest: +SKIP
        >>> pipeline.sink(MySink())                # doctest: +SKIP
        >>> with pipeline as ctx:                  # doctest: +SKIP
        ...     pipeline.run(ctx, max_workers=4)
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

    def run(
        self,
        context: PipelineContext | None = None,
        *,
        executor: str = "thread",
        max_workers: int = 1,
        retries: int = 1,
        retry_backoff: float = 0.1,
    ) -> PipelineContext:
        """Execute the pipeline and return the context with metrics.

        Args:
            context: Pipeline context. If ``None``, the one from the
                enclosing ``with pipeline as ctx:`` is used.
            executor: ``"thread"`` or ``"process"``.
            max_workers: Concurrency level. ``1`` keeps execution
                sequential (no pool overhead).
            retries: Total attempts per record when a transformer raises.
            retry_backoff: Base backoff in seconds for retries.

        Note:
            Per-record metrics (``rows.transformed``, ``rows.filtered``,
            ``rows.failed``) are counted in the parent process regardless
            of the executor, so they are accurate even with
            ``executor="process"``.
        """
        self.validate()
        ctx = context or self._context
        if ctx is None:
            raise PipelineError(
                "pipeline.run requires a context; use 'with pipeline as ctx:'"
            )
        if executor not in _EXECUTORS:
            raise PipelineError(
                f"unknown executor {executor!r}; "
                f"expected one of {sorted(_EXECUTORS)}"
            )

        ctx.logger.info(
            "pipeline %s starting (executor=%s, workers=%d, retries=%d)",
            self.name,
            executor,
            max_workers,
            retries,
        )

        engine_cls = _EXECUTORS[executor]
        with engine_cls(max_workers=max_workers) as engine:
            records: Iterator[Any] = self._source.run(ctx)  # type: ignore[union-attr]
            for transformer in self._transformers:
                records = self._apply_transformer(
                    transformer, records, ctx, engine, retries, retry_backoff
                )
            self._sink.run(records, ctx)  # type: ignore[union-attr]

        ctx.logger.info(
            "pipeline %s finished in %.3fs: %s",
            self.name,
            ctx.elapsed,
            dict(ctx.metrics),
        )
        return ctx

    @staticmethod
    def _apply_transformer(
        transformer: Transformer,
        records: Iterator[Any],
        ctx: PipelineContext,
        engine: Executor,
        retries: int,
        retry_backoff: float,
    ) -> Iterator[Any]:
        """Run one transformer, fanning out ``process`` via ``engine``.

        Metrics are counted here, in the parent process, so they are
        accurate regardless of the executor. The worker's throwaway
        context (built in :func:`_run_transformer`) only carries the
        logging name.
        """
        bound = partial(
            _run_transformer,
            transformer,
            retries=retries,
            retry_backoff=retry_backoff,
        )
        try:
            for result in engine.map(bound, records):
                if result is None:
                    ctx.record("rows.filtered")
                    continue
                if isinstance(result, (list, tuple)):
                    yield from result
                else:
                    yield result
                ctx.record("rows.transformed")
        except RetryExhaustedError:
            ctx.record("rows.failed")
            raise