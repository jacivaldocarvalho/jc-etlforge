"""Concrete Sink implementations for JSON, CSV, and positional files.

Sinks are streaming: they open the output file on the first record and
close it on pipeline completion. Because the base ``Sink.run`` calls
``write`` per record, each sink here uses an internal file handle that is
lazily opened and closed via a context manager to guarantee flushes even
on errors.

The recommended usage is still inside ``with pipeline as ctx:`` — the
pipeline context manager handles cleanup.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

from jc_etlforge.core.base import Sink
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.exceptions import ComponentError


@dataclass(frozen=True)
class FieldSpec:
    """Formatting rules for a single positional field.

    Attributes:
        start: Zero-based start offset (inclusive).
        end: Zero-based end offset (exclusive).
        align: ``"left"`` pads on the right, ``"right"`` pads on the left.
        fill: Padding character (default space, use ``"0"`` for numerics).
    """

    start: int
    end: int
    align: str = "left"
    fill: str = " "

    def __post_init__(self) -> None:
        if self.start < 0 or self.end <= self.start:
            raise ComponentError(
                f"invalid FieldSpec bounds: ({self.start}, {self.end})"
            )
        if self.align not in {"left", "right"}:
            raise ComponentError(
                f"FieldSpec align must be 'left' or 'right', got {self.align!r}"
            )
        if len(self.fill) != 1:
            raise ComponentError(
                f"FieldSpec fill must be a single character, got {self.fill!r}"
            )

    @property
    def width(self) -> int:
        return self.end - self.start

    def format(self, value: Any) -> str:
        """Format ``value`` into exactly ``width`` characters."""
        text = str(value)[: self.width]
        if self.align == "left":
            return text.ljust(self.width, self.fill)
        return text.rjust(self.width, self.fill)


class _FileSink(Sink):
    """Base for sinks that write line-oriented files.

    Subclasses implement ``_open``, ``_write_record``, and ``_close``.
    """

    def __init__(
        self,
        path: str | Path,
        encoding: str = "utf-8",
        name: str | None = None,
    ) -> None:
        super().__init__(name or f"{type(self).__name__.lower()}:{Path(path).name}")
        self.path = Path(path)
        self.encoding = encoding
        self._handle: TextIO | None = None
        self._count = 0

    def write(self, record: dict[str, Any], context: PipelineContext) -> None:
        if self._handle is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._handle = self.path.open("w", encoding=self.encoding, newline="")
            self._open()
        try:
            self._write_record(record)
        except Exception as exc:  # noqa: BLE001 - re-raised as ComponentError
            self._close()
            raise ComponentError(
                f"{type(self).__name__} failed writing to {self.path}: {exc}"
            ) from exc
        self._count += 1

    def _open(self) -> None:
        """Hook for subclasses to write headers after the file is opened."""

    def _write_record(self, record: dict[str, Any]) -> None:  # pragma: no cover
        raise NotImplementedError

    def _close(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None

    def run(self, records, context: PipelineContext) -> None:  # type: ignore[override]
        try:
            super().run(records, context)
        finally:
            self._close()

    @property
    def count(self) -> int:
        """Number of records written so far."""
        return self._count


class JsonSink(_FileSink):
    """Write records to a JSON file.

    The output is a JSON array of objects. Records are buffered in memory
    and dumped on close — acceptable for the record volumes typical of
    CLI-driven pipelines, and produces a well-formed JSON document.
    """

    def __init__(
        self,
        path: str | Path,
        encoding: str = "utf-8",
        name: str | None = None,
    ) -> None:
        super().__init__(path, encoding, name)
        self._buffer: list[dict[str, Any]] = []

    def _write_record(self, record: dict[str, Any]) -> None:
        self._buffer.append(record)

    def _close(self) -> None:
        if self._handle is not None and self._buffer:
            json.dump(self._buffer, self._handle, ensure_ascii=False, indent=2)
            self._buffer.clear()
        super()._close()


class CsvSink(_FileSink):
    """Write records to a CSV file.

    The field order is taken from ``fields``; records missing a field are
    written as empty strings, and extra fields are ignored.
    """

    def __init__(
        self,
        path: str | Path,
        fields: list[str] | None = None,
        delimiter: str = ",",
        encoding: str = "utf-8",
        name: str | None = None,
    ) -> None:
        super().__init__(path, encoding, name)
        self.fields = fields
        self.delimiter = delimiter
        self._writer: csv.DictWriter | None = None

    def _open(self) -> None:
        assert self._handle is not None
        if self.fields is None:
            raise ComponentError(
                "CsvSink requires 'fields' (or a prior record) to write the header"
            )
        self._writer = csv.DictWriter(
            self._handle,
            fieldnames=self.fields,
            delimiter=self.delimiter,
            extrasaction="ignore",
        )
        self._writer.writeheader()

    def _write_record(self, record: dict[str, Any]) -> None:
        if self._writer is None:
            self._open()
        assert self._writer is not None
        self._writer.writerow({k: record.get(k, "") for k in self.fields or []})


class PositionalFileSink(_FileSink):
    """Write records to a fixed-width (positional) text file.

    The ``layout`` maps field names to either:

    * a plain ``(start, end)`` tuple — kept for backward compatibility,
      equivalent to ``FieldSpec(start, end, align="left", fill=" ")``;
    * a :class:`FieldSpec`, which allows per-field alignment and fill.

    For numeric identifiers (``00001``) use ``FieldSpec(0, 5, "right", "0")``.
    """

    def __init__(
        self,
        path: str | Path,
        layout: dict[str, tuple[int, int] | FieldSpec],
        encoding: str = "utf-8",
        name: str | None = None,
    ) -> None:
        super().__init__(path, encoding, name)
        if not layout:
            raise ComponentError("PositionalFileSink requires a non-empty layout")
        self.layout: dict[str, FieldSpec] = {
            field: (
                spec
                if isinstance(spec, FieldSpec)
                else FieldSpec(spec[0], spec[1])
            )
            for field, spec in layout.items()
        }

    def _write_record(self, record: dict[str, Any]) -> None:
        assert self._handle is not None
        parts: list[str] = []
        for field, spec in self.layout.items():
            parts.append(spec.format(record.get(field, "")))
        self._handle.write("".join(parts) + "\n")