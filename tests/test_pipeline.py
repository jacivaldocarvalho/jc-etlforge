"""Tests for Pipeline composition and execution."""

from __future__ import annotations

import pytest

from jc_etlforge.core.exceptions import PipelineError
from jc_etlforge.core.pipeline import Pipeline
from tests.helpers import (
    DoubleTransformer,
    FilterOddTransformer,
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