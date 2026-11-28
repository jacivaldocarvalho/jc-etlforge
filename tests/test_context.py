"""Tests for PipelineContext."""

from __future__ import annotations

from jc_etlforge.core.context import PipelineContext


def test_context_manager_records_elapsed_time() -> None:
    ctx = PipelineContext(name="demo")
    assert ctx.started_at is None
    assert ctx.elapsed == 0.0

    with ctx:
        assert ctx.started_at is not None
    assert ctx.elapsed > 0.0


def test_context_exit_on_error_logs_but_does_not_swallow() -> None:
    ctx = PipelineContext(name="demo")
    try:
        with ctx:
            raise ValueError("boom")
    except ValueError:
        pass
    else:  # pragma: no cover
        raise AssertionError("exception should propagate")


def test_record_increments_metrics() -> None:
    ctx = PipelineContext(name="demo")
    ctx.record("rows.read")
    ctx.record("rows.read", 2)
    assert ctx.metrics["rows.read"] == 3
