"""Tests for concrete Sink implementations."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from jc_etlforge.components.sinks import (
    CsvSink,
    FieldSpec,
    JsonSink,
    PositionalFileSink,
)
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.exceptions import ComponentError


def test_json_sink_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "out.json"
    ctx = PipelineContext(name="t")
    sink = JsonSink(out)
    records = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    with ctx:
        sink.run(records, ctx)
    assert json.loads(out.read_text(encoding="utf-8")) == records


def test_csv_sink_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "out.csv"
    ctx = PipelineContext(name="t")
    sink = CsvSink(out, fields=["id", "name"])
    with ctx:
        sink.run([{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}], ctx)
    with out.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows == [{"id": "1", "name": "Alice"}, {"id": "2", "name": "Bob"}]


def test_csv_sink_requires_fields(tmp_path: Path) -> None:
    ctx = PipelineContext(name="t")
    sink = CsvSink(tmp_path / "out.csv")
    with pytest.raises(ComponentError, match="requires 'fields'"), ctx:
        sink.run([{"id": 1}], ctx)


def test_positional_sink_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "out.txt"
    layout = {
        "id": FieldSpec(0, 5, align="right", fill="0"),
        "name": FieldSpec(5, 15, align="left", fill=" "),
    }
    ctx = PipelineContext(name="t")
    sink = PositionalFileSink(out, layout)
    with ctx:
        sink.run([{"id": "1", "name": "Alice"}], ctx)
    line = out.read_text(encoding="utf-8").rstrip("\n")
    assert line[0:5] == "00001"
    assert line[5:15].strip() == "Alice"


def test_positional_sink_accepts_plain_tuple_layout(tmp_path: Path) -> None:
    """Backward-compatible (start, end) still works, defaulting to left/space."""
    out = tmp_path / "out.txt"
    ctx = PipelineContext(name="t")
    sink = PositionalFileSink(out, {"name": (0, 10)})
    with ctx:
        sink.run([{"name": "Alice"}], ctx)
    line = out.read_text(encoding="utf-8").rstrip("\n")
    assert line == "Alice     "


def test_pipeline_roundtrip_json_to_csv(tmp_path: Path) -> None:
    """End-to-end: read JSON, rename, write CSV."""
    from jc_etlforge.components.sources import JsonSource
    from jc_etlforge.components.transformers import RenameTransformer
    from jc_etlforge.core.pipeline import Pipeline

    src = tmp_path / "in.json"
    src.write_text(
        json.dumps([{"id": 1, "name": "Alice"}]), encoding="utf-8"
    )
    out = tmp_path / "out.csv"

    pipeline = (
        Pipeline("json-to-csv")
        .source(JsonSource(src))
        .transform(RenameTransformer({"id": "identifier"}))
        .sink(CsvSink(out, fields=["identifier", "name"]))
    )
    with pipeline:
        pipeline.run()

    with out.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows == [{"identifier": "1", "name": "Alice"}]