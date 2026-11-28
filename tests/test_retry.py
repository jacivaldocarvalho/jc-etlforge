"""Tests for the with_retry helper."""

from __future__ import annotations

import pytest

from jc_etlforge.core.engine.retry import with_retry


def test_decorator_retries_until_success() -> None:
    calls = {"n": 0}

    @with_retry(retries=3, backoff=0.0, exceptions=(ValueError,))
    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("boom")
        return "ok"

    assert flaky() == "ok"
    assert calls["n"] == 3


def test_decorator_raises_after_exhaustion() -> None:
    @with_retry(retries=2, backoff=0.0, exceptions=(ValueError,))
    def always_fails() -> None:
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        always_fails()


def test_decorator_does_not_retry_other_exceptions() -> None:
    calls = {"n": 0}

    @with_retry(retries=3, backoff=0.0, exceptions=(ValueError,))
    def wrong_error() -> None:
        calls["n"] += 1
        raise TypeError("nope")

    with pytest.raises(TypeError, match="nope"):
        wrong_error()
    assert calls["n"] == 1


def test_rejects_invalid_retries() -> None:
    with pytest.raises(ValueError, match="retries must be >= 1"):
        with_retry(retries=0)


def test_rejects_negative_backoff() -> None:
    with pytest.raises(ValueError, match="backoff must be >= 0"):
        with_retry(backoff=-1.0)
