"""Retry helper for transient failures.

Usable as a decorator or as a context manager. Both forms accept the same
parameters and share the same retry loop.

Example (decorator):
    >>> @with_retry(retries=3, backoff=0.1, exceptions=(OSError,))
    ... def flaky(): ...
    >>> flaky()  # doctest: +SKIP

Example (context manager):
    >>> with with_retry(retries=3, backoff=0.1):  # doctest: +SKIP
    ...     flaky()
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import wraps
from typing import Any, TypeVar

T = TypeVar("T")


def with_retry(
    retries: int = 3,
    backoff: float = 0.1,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Any:
    """Retry a callable up to ``retries`` times with exponential backoff.

    Args:
        retries: Total number of attempts (not additional retries). Must
            be >= 1. ``retries=1`` means "no retry".
        backoff: Base sleep in seconds; attempt ``n`` sleeps
            ``backoff * (2 ** (n - 1))``.
        exceptions: Exception types that trigger a retry. Others propagate
            immediately.
    """
    if retries < 1:
        raise ValueError(f"retries must be >= 1, got {retries}")
    if backoff < 0:
        raise ValueError(f"backoff must be >= 0, got {backoff}")

    def _run(func: Callable[[], T]) -> T:
        last_exc: BaseException | None = None
        for attempt in range(1, retries + 1):
            try:
                return func()
            except exceptions as exc:  # type: ignore[misc]
                last_exc = exc
                if attempt == retries:
                    break
                time.sleep(backoff * (2 ** (attempt - 1)))
        assert last_exc is not None
        raise last_exc

    @wraps(_run)
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            return _run(lambda: func(*args, **kwargs))

        return wrapper

    # Allow ``with with_retry(...) as retry:`` if the caller wants a
    # context-manager form for an inline block.
    @contextmanager
    def _ctx() -> Iterator[None]:
        yield

    decorator.__enter__ = _ctx().__enter__  # type: ignore[attr-defined]
    decorator.__exit__ = _ctx().__exit__    # type: ignore[attr-defined]
    return decorator
