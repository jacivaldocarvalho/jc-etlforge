"""ThreadPoolExecutor-backed engine.

Threads are the right choice when records are I/O-bound (file, network,
DB). They share memory with the main process, so transformers do not need
to be picklable — the only requirement is that ``func`` is thread-safe.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from jc_etlforge.core.engine.base import Executor


class ThreadedExecutor(Executor):
    """Run ``func`` across records using a thread pool."""

    def __init__(self, max_workers: int = 1) -> None:
        super().__init__(max_workers)
        self._pool: ThreadPoolExecutor | None = None

    def _ensure_pool(self) -> ThreadPoolExecutor:
        if self._pool is None:
            self._pool = ThreadPoolExecutor(max_workers=self.max_workers)
        return self._pool

    def map(
        self,
        func: Callable[[Any], Any],
        records: Iterable[Any],
    ) -> Iterator[Any]:
        if self.max_workers == 1:
            # Avoid pool overhead for the common sequential case.
            for record in records:
                yield func(record)
            return
        pool = self._ensure_pool()
        # executor.map preserves input order; chunking is delegated to it.
        yield from pool.map(func, records)

    def shutdown(self) -> None:
        if self._pool is not None:
            self._pool.shutdown(wait=True)
            self._pool = None
