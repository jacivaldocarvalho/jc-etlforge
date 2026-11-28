"""Tests for ThreadedExecutor."""

from __future__ import annotations

from jc_etlforge.core.engine.thread import ThreadedExecutor


def test_single_worker_is_sequential() -> None:
    order: list[int] = []

    def work(n: int) -> int:
        order.append(n)
        return n * 2

    with ThreadedExecutor(max_workers=1) as engine:
        result = list(engine.map(work, [1, 2, 3]))

    assert result == [2, 4, 6]
    assert order == [1, 2, 3]


def test_multiple_workers_preserves_order() -> None:
    with ThreadedExecutor(max_workers=4) as engine:
        result = list(engine.map(lambda n: n * 2, range(20)))

    assert result == [n * 2 for n in range(20)]


def test_rejects_invalid_workers() -> None:
    import pytest

    with pytest.raises(ValueError, match="max_workers must be >= 1"):
        ThreadedExecutor(max_workers=0)
