"""Tests for Pipeline composition and execution."""

from __future__ import annotations

import pytest

from jc_etlforge.core.exceptions import PipelineError, RetryExhaustedError
from jc_etlforge.core.pipeline import Pipeline
from tests.helpers import (
    DoubleTransformer,
    FilterOddTransformer,
    FlakyTransformer,
    ListSink,
    ListSource,
)


def test_pipeline_runs_source_to_sink() -> None:
    source = ListSource([1, 2, 3])
    sink = ListSink()
    pipeline = Pipeline("simple").source(source).sink(sink)

    with pipeline as ctx:
        result = pipeline.run()

    assert sink.collected == [1, 2, 3]
    assert result.metrics["rows.read"] == 3
    assert result.metrics["rows.written"] == 3
    assert ctx is result


def test_pipeline_with_transformer() -> None:
    sink = ListSink()
    pipeline = (
        Pipeline("doubled")
        .source(ListSource([1, 2, 3]))
        .transform(DoubleTransformer())
        .sink(sink)
    )

    with pipeline:
        pipeline.run()

    assert sink.collected == [2, 4, 6]


def test_pipeline_with_filter_transformer() -> None:
    sink = ListSink()
    pipeline = (
        Pipeline("evens")
        .source(ListSource([1, 2, 3, 4]))
        .transform(FilterOddTransformer())
        .sink(sink)
    )

    with pipeline as ctx:
        ctx = pipeline.run()

    assert sink.collected == [2, 4]
    assert ctx.metrics["rows.filtered"] == 2


def test_rshift_operator_composition() -> None:
    sink = ListSink()
    pipeline = Pipeline("shift") >> ListSource([10]) >> DoubleTransformer() >> sink

    with pipeline:
        pipeline.run()

    assert sink.collected == [20]


def test_pipeline_requires_source_and_sink() -> None:
    with pytest.raises(PipelineError, match="has no source"):
        Pipeline("empty").validate()

    with pytest.raises(PipelineError, match="has no sink"):
        Pipeline("only-source").source(ListSource([])).validate()


def test_pipeline_rejects_duplicate_source_and_sink() -> None:
    pipeline = Pipeline("dup").source(ListSource([])).sink(ListSink())

    with pytest.raises(PipelineError, match="already has a source"):
        pipeline.source(ListSource([]))
    with pytest.raises(PipelineError, match="already has a sink"):
        pipeline.sink(ListSink())


def test_run_without_context_raises() -> None:
    pipeline = Pipeline("nocontext").source(ListSource([])).sink(ListSink())

    with pytest.raises(PipelineError, match="requires a context"):
        pipeline.run()


def test_run_with_threaded_executor() -> None:
    sink = ListSink()
    pipeline = (
        Pipeline("threaded")
        .source(ListSource([1, 2, 3, 4]))
        .transform(DoubleTransformer())
        .sink(sink)
    )
    with pipeline:
        pipeline.run(executor="thread", max_workers=2)

    assert sink.collected == [2, 4, 6, 8]


def test_run_with_process_executor() -> None:
    sink = ListSink()
    pipeline = (
        Pipeline("processed")
        .source(ListSource([1, 2, 3, 4]))
        .transform(DoubleTransformer())
        .sink(sink)
    )
    with pipeline:
        pipeline.run(executor="process", max_workers=2)

    assert sink.collected == [2, 4, 6, 8]


def test_run_rejects_unknown_executor() -> None:
    pipeline = (
        Pipeline("bad").source(ListSource([1])).sink(ListSink())
    )
    with pipeline, pytest.raises(PipelineError, match="unknown executor"):
        pipeline.run(executor="celery")


def test_run_rejects_invalid_max_workers() -> None:
    pipeline = Pipeline("w").source(ListSource([1])).sink(ListSink())
    with pipeline, pytest.raises(ValueError, match="max_workers must be >= 1"):
        pipeline.run(max_workers=0)


def test_run_retries_transient_failures() -> None:
    # Reset the class-level failure counter for test isolation.
    FlakyTransformer.failures = 2
    try:
        sink = ListSink()
        pipeline = (
            Pipeline("retry")
            .source(ListSource([1]))
            .transform(FlakyTransformer())
            .sink(sink)
        )
        with pipeline:
            pipeline.run(retries=3, retry_backoff=0.0)
        assert sink.collected == [1]
    finally:
        FlakyTransformer.failures = 0


def test_run_raises_after_retries_exhausted() -> None:
    FlakyTransformer.failures = 5
    try:
        pipeline = (
            Pipeline("exhausted")
            .source(ListSource([1]))
            .transform(FlakyTransformer())
            .sink(ListSink())
        )
        with pipeline, pytest.raises(
            RetryExhaustedError, match="failed after 3 attempts"
        ):
            pipeline.run(retries=3, retry_backoff=0.0)
    finally:
        FlakyTransformer.failures = 0

def test_process_executor_preserves_metrics() -> None:
    """Metrics are counted in the parent, so they flow back with processes."""
    sink = ListSink()
    pipeline = (
        Pipeline("processed-metrics")
        .source(ListSource([1, 2, 3, 4]))
        .transform(FilterOddTransformer())
        .sink(sink)
    )
    with pipeline as ctx:
        pipeline.run(executor="process", max_workers=2)

    assert sink.collected == [2, 4]
    assert ctx.metrics["rows.filtered"] == 2
    assert ctx.metrics["rows.transformed"] == 2

def test_from_config_resolves_plugin_transformer() -> None:
    from jc_etlforge.core.pipeline import Pipeline
    from jc_etlforge.plugins import clear_registry, register_plugin
    from tests.helpers import DummyTransformer

    clear_registry()
    register_plugin("dummy", DummyTransformer)
    try:
        config = {
            "source": {"type": "JsonSource", "path": "/tmp/x.json"},
            "transformers": [{"type": "dummy"}],
            "sink": {"type": "CsvSink", "path": "/tmp/x.csv", "fields": []},
        }
        pipeline = Pipeline.from_config(config)
        assert isinstance(pipeline._transformers[0], DummyTransformer)
    finally:
        clear_registry()