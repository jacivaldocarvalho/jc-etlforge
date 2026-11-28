"""Tests for ProcessExecutor."""

from __future__ import annotations

import pytest

from jc_etlforge.core.engine.process import ProcessExecutor


def _double(n: int) -> int:
    # Module-level function so it is picklable across processes.
    return n * 2


def test_single_worker_is_sequential() -> None:
    with ProcessExecutor(max_workers=1) as engine:
        result = list(engine.map(_double, [1, 2, 3]))

    assert result == [2, 4, 6]


def test_multiple_workers_preserves_order() -> None:
    with ProcessExecutor(max_workers=2) as engine:
        result = list(engine.map(_double, range(10)))

    assert result == [n * 2 for n in range(10)]


def test_rejects_invalid_workers() -> None:
    with pytest.raises(ValueError, match="max_workers must be >= 1"):
        ProcessExecutor(max_workers=0)
