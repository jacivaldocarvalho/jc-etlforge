"""Concrete Source implementations for JSON, CSV, and positional files.

Each source is lazy: it yields one record at a time so large inputs do not
need to fit in memory. Records are plain ``dict[str, Any]`` — the common
shape that sinks and transformers operate on.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from jc_etlforge.core.base import Source
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.exceptions import ComponentError


class JsonSource(Source):
    """Read a JSON file and yield records.

    The file must contain either a JSON array of objects or an object with
    a single top-level key whose value is an array of objects (the key is
    configurable). Each object becomes one record.

    Args:
        path: Path to the JSON file.
        records_key: If the JSON is an object, the key under which the
            records array lives. Ignored when the root is an array.
        encoding: Text encoding used to read the file.
    """

    def __init__(
        self,
        path: str | Path,
        records_key: str | None = None,
        encoding: str = "utf-8",
        name: str | None = None,
    ) -> None:
        super().__init__(name or f"json-source:{Path(path).name}")
        self.path = Path(path)
        self.records_key = records_key
        self.encoding = encoding

    def read(self, context: PipelineContext) -> Iterator[dict[str, Any]]:
        try:
            text = self.path.read_text(encoding=self.encoding)
        except OSError as exc:
            raise ComponentError(
                f"JsonSource could not read {self.path}: {exc}"
            ) from exc
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ComponentError(
                f"JsonSource could not parse {self.path}: {exc}"
            ) from exc

        if isinstance(data, list):
            records = data
        elif isinstance(data, dict) and self.records_key is not None:
            records = data.get(self.records_key, [])
        elif isinstance(data, dict):
            records = [data]
        else:
            raise ComponentError(
                f"JsonSource expected array or object in {self.path}, "
                f"got {type(data).__name__}"
            )

        for record in records:
            if not isinstance(record, dict):
                raise ComponentError(
                    f"JsonSource expected object records in {self.path}, "
                    f"got {type(record).__name__}"
                )
            yield record


class CsvSource(Source):
    """Read a CSV file and yield one record per row.

    The first row is treated as the header. All values are strings; use a
    transformer (e.g. ``RenameTransformer`` or a custom one) to coerce
    types.

    Args:
        path: Path to the CSV file.
        delimiter: Field delimiter (default ``","``).
        encoding: Text encoding used to read the file.
    """

    def __init__(
        self,
        path: str | Path,
        delimiter: str = ",",
        encoding: str = "utf-8",
        name: str | None = None,
    ) -> None:
        super().__init__(name or f"csv-source:{Path(path).name}")
        self.path = Path(path)
        self.delimiter = delimiter
        self.encoding = encoding

    def read(self, context: PipelineContext) -> Iterator[dict[str, Any]]:
        try:
            with self.path.open(
                "r", encoding=self.encoding, newline=""
            ) as handle:
                reader = csv.DictReader(handle, delimiter=self.delimiter)
                for row in reader:
                    yield dict(row)
        except OSError as exc:
            raise ComponentError(
                f"CsvSource could not read {self.path}: {exc}"
            ) from exc


class PositionalFileSource(Source):
    """Read a fixed-width (positional) text file and yield records.

    Each line is sliced according to a layout: a mapping of field name to
    ``(start, end)`` character offsets, inclusive-exclusive (Python slice
    semantics). Lines shorter than the layout's maximum end are padded
    with spaces on the right so slicing never raises.

    This is the component that handles legacy positional files, including
    those produced by mainframe systems (after EBCDIC-to-ASCII conversion).

    Args:
        path: Path to the positional file.
        layout: Mapping ``field_name -> (start, end)``.
        encoding: Text encoding used to read the file.
        skip_blank_lines: If ``True``, lines that are empty after
            ``rstrip()`` are ignored.
    """

    def __init__(
        self,
        path: str | Path,
        layout: dict[str, tuple[int, int]],
        encoding: str = "utf-8",
        skip_blank_lines: bool = True,
        name: str | None = None,
    ) -> None:
        super().__init__(name or f"positional-source:{Path(path).name}")
        if not layout:
            raise ComponentError("PositionalFileSource requires a non-empty layout")
        for field, bounds in layout.items():
            start, end = bounds
            if start < 0 or end <= start:
                raise ComponentError(
                    f"invalid layout for field {field!r}: {bounds!r}"
                )
        self.path = Path(path)
        self.layout = layout
        self.encoding = encoding
        self.skip_blank_lines = skip_blank_lines
        self._max_end = max(end for _, end in layout.values())

    def read(self, context: PipelineContext) -> Iterator[dict[str, Any]]:
        try:
            with self.path.open("r", encoding=self.encoding) as handle:
                for raw in handle:
                    line = raw.rstrip("\r\n")
                    if self.skip_blank_lines and not line.strip():
                        continue
                    if len(line) < self._max_end:
                        line = line.ljust(self._max_end)
                    yield {
                        field: line[start:end]
                        for field, (start, end) in self.layout.items()
                    }
        except OSError as exc:
            raise ComponentError(
                f"PositionalFileSource could not read {self.path}: {exc}"
            ) from exc
