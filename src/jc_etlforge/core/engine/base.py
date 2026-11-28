"""Abstract Executor contract.

Concrete engines wrap ``concurrent.futures`` executors and expose a single
``map`` method that applies ``func`` to each record in ``records``, yielding
results in the original order. This is the only contract the pipeline
relies on, which keeps engines swappable (and makes a future async engine
trivial to add).

The ``func`` passed to ``map`` must be a **module-level callable** so that
``ProcessExecutor`` can pickle it. Closures are not supported by design —
use ``functools.partial`` or a ``__call__`` object if you need to bind
arguments.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator
from typing import Any


class Executor(ABC):
    """Applies a callable to a stream of records, optionally in parallel.

    Args:
        max_workers: Upper bound on concurrent workers. ``1`` means
            sequential execution (the engine may still use a pool
            internally, but should avoid it when possible).
    """

    def __init__(self, max_workers: int = 1) -> None:
        if max_workers < 1:
            raise ValueError(f"max_workers must be >= 1, got {max_workers}")
        self.max_workers = max_workers

    @abstractmethod
    def map(
        self,
        func: Callable[[Any], Any],
        records: Iterable[Any],
    ) -> Iterator[Any]:
        """Apply ``func`` to each record, yielding results in order.

        ``func`` must be picklable for process-based engines. Use a
        module-level function or a ``functools.partial`` of one; never a
        closure defined inside another function.
        """

    def __enter__(self) -> Executor:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.shutdown()

    @abstractmethod
    def shutdown(self) -> None:
        """Release resources. Every engine must implement this.

        Implementations should be idempotent — calling ``shutdown`` twice
        (e.g. explicitly and then via ``__exit__``) must be safe.
        """
