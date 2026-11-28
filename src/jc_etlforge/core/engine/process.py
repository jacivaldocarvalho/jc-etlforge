"""ProcessPoolExecutor-backed engine.

Processes are the right choice when records are CPU-bound. The trade-off
is that both the callable and the records must be picklable. Because
transformers live in ``jc_etlforge.components`` (importable modules) and
records are plain dicts, this works for the built-in components; custom
transformers defined inside a function or with closures will not be
picklable and will raise at ``map`` time.

Metrics: the ``PipelineContext`` is not pickled, but ``Pipeline`` counts
per-record metrics in the **parent** (see ``Pipeline._apply_transformer``),
so ``rows.transformed``, ``rows.filtered``, and ``rows.failed`` are
accurate even with this engine. The worker's throwaway context is only
used for logging and error messages.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from typing import Any

from jc_etlforge.core.engine.base import Executor


class ProcessExecutor(Executor):
    """Run ``func`` across records using a process pool."""

    def __init__(self, max_workers: int = 1) -> None:
        super().__init__(max_workers)
        self._pool: ProcessPoolExecutor | None = None

    def _ensure_pool(self) -> ProcessPoolExecutor:
        if self._pool is None:
            self._pool = ProcessPoolExecutor(max_workers=self.max_workers)
        return self._pool

    def map(
        self,
        func: Callable[[Any], Any],
        records: Iterable[Any],
    ) -> Iterator[Any]:
        if self.max_workers == 1:
            for record in records:
                yield func(record)
            return
        pool = self._ensure_pool()
        yield from pool.map(func, records)

    def shutdown(self) -> None:
        if self._pool is not None:
            self._pool.shutdown(wait=True)
            self._pool = None
