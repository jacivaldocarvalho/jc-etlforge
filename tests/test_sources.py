"""Tests for concrete Source implementations."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jc_etlforge.components.sources import (
    CsvSource,
    JsonSource,
    PositionalFileSource,
)
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.exceptions import ComponentError


def _drain(source, ctx: PipelineContext) -> list[dict]:
    return list(source.run(ctx))


def test_json_source_reads_array(json_fixture: Path) -> None:
    ctx = PipelineContext(name="t")
    records = _drain(JsonSource(json_fixture), ctx)
    assert records[0] == {"id": 1, "name": "Alice", "email": "alice@example.com"}
    assert len(records) == 3


def test_json_source_reads_object_with_key(tmp_path: Path) -> None:
    path = tmp_path / "wrapped.json"
    path.write_text(
        json.dumps({"items": [{"a": 1}, {"a": 2}]}), encoding="utf-8"
    )
    ctx = PipelineContext(name="t")
    records = _drain(JsonSource(path, records_key="items"), ctx)
    assert records == [{"a": 1}, {"a": 2}]


def test_json_source_errors_on_missing_file(tmp_path: Path) -> None:
    ctx = PipelineContext(name="t")
    with pytest.raises(ComponentError, match="could not read"):
        _drain(JsonSource(tmp_path / "nope.json"), ctx)


def test_csv_source_reads_rows(csv_fixture: Path) -> None:
    ctx = PipelineContext(name="t")
    records = _drain(CsvSource(csv_fixture), ctx)
    assert records[0] == {
        "id": "1",
        "name": "Alice",
        "email": "alice@example.com",
    }
    assert len(records) == 3


def test_positional_source_reads_layout(
    positional_fixture: Path, positional_layout: dict
) -> None:
    ctx = PipelineContext(name="t")
    records = _drain(
        PositionalFileSource(positional_fixture, positional_layout), ctx
    )
    assert records[0]["id"] == "00001"
    assert records[0]["name"].strip() == "Alice"
    assert records[0]["email"] == "alice@example.com"


def test_positional_source_rejects_empty_layout(tmp_path: Path) -> None:
    with pytest.raises(ComponentError, match="non-empty layout"):
        PositionalFileSource(tmp_path / "x.txt", {})


def test_positional_source_rejects_invalid_bounds(tmp_path: Path) -> None:
    with pytest.raises(ComponentError, match="invalid layout"):
        PositionalFileSource(tmp_path / "x.txt", {"bad": (5, 3)})