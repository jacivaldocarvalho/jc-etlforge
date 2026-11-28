"""End-to-end pipeline tests using real fixture files."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from jc_etlforge.components.sinks import (
    CsvSink,
    FieldSpec,
    JsonSink,
    PositionalFileSink,
)
from jc_etlforge.components.sources import (
    CsvSource,
    JsonSource,
    PositionalFileSource,
)
from jc_etlforge.components.transformers import (
    FilterTransformer,
    RegexTransformer,
)
from jc_etlforge.core.pipeline import Pipeline


def test_json_to_csv_with_regex_and_filter(
    json_fixture: Path, tmp_path: Path
) -> None:
    out = tmp_path / "out.csv"
    pipeline = (
        Pipeline("json-to-csv")
        .source(JsonSource(json_fixture))
        .transform(FilterTransformer("id", "ne", 2))
        .transform(RegexTransformer("email", r"@example\.com$", "@example.org"))
        .sink(CsvSink(out, fields=["id", "name", "email"]))
    )
    with pipeline as ctx:
        pipeline.run()

    with out.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [r["id"] for r in rows] == ["1", "3"]
    assert all(r["email"].endswith("@example.org") for r in rows)
    assert ctx.metrics["rows.filtered"] == 1


def test_positional_to_json(
    positional_fixture: Path,
    positional_layout: dict,
    tmp_path: Path,
) -> None:
    out = tmp_path / "out.json"
    pipeline = (
        Pipeline("pos-to-json")
        .source(PositionalFileSource(positional_fixture, positional_layout))
        # Positional slices preserve the fixed-width padding; trim it
        # explicitly with a single RegexTransformer over the text fields.
        .transform(RegexTransformer(["name", "email"], r"\s+$", ""))
        .sink(JsonSink(out))
    )
    with pipeline:
        pipeline.run()

    data = json.loads(out.read_text(encoding="utf-8"))
    assert [r["id"] for r in data] == ["00001", "00002", "00003"]
    assert [r["name"] for r in data] == ["Alice", "Bob", "Carol"]
    assert [r["email"] for r in data] == [
        "alice@example.com",
        "bob@example.com",
        "carol@example.com",
    ]


def test_csv_to_positional(csv_fixture: Path, tmp_path: Path) -> None:
    out = tmp_path / "out.txt"
    layout = {
        "id": FieldSpec(0, 5, align="right", fill="0"),
        "name": FieldSpec(5, 15, align="left", fill=" "),
    }
    pipeline = (
        Pipeline("csv-to-pos")
        .source(CsvSource(csv_fixture))
        .sink(PositionalFileSink(out, layout))
    )
    with pipeline:
        pipeline.run()

    lines = out.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    assert lines[0][0:5] == "00001"
    assert lines[0][5:15].strip() == "Alice"