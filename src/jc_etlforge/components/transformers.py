"""Concrete Transformer implementations.

Transformers receive a single record and return zero, one, or many
records. Returning ``None`` filters the record out; returning a list or
tuple fans it out. Each transformer here is stateless and safe to reuse
across pipeline runs.
"""

from __future__ import annotations

import re
from typing import Any

from jc_etlforge.core.base import Transformer
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.exceptions import ComponentError


class RegexTransformer(Transformer):
    """Apply a regex substitution to one or more fields of a record.

    Args:
        field: Name of the field to transform, or a list of field names.
            When a list is given, the same pattern/replacement is applied
            to every listed field (fields absent from the record are
            handled according to ``missing``).
        pattern: Regex pattern to search for.
        replacement: Replacement string (supports backreferences).
        flags: Optional regex flags (e.g. ``re.IGNORECASE``).
        missing: What to do when a field is absent — ``"skip"`` keeps the
            record unchanged for that field, ``"error"`` raises
            ``ComponentError``.
    """

    def __init__(
        self,
        field: str | list[str],
        pattern: str,
        replacement: str,
        flags: int = 0,
        missing: str = "skip",
        name: str | None = None,
    ) -> None:
        self.fields: list[str] = (
            [field] if isinstance(field, str) else list(field)
        )
        if not self.fields:
            raise ComponentError("RegexTransformer requires at least one field")
        if missing not in {"skip", "error"}:
            raise ComponentError(
                f"RegexTransformer missing must be 'skip' or 'error', "
                f"got {missing!r}"
            )
        super().__init__(name or f"regex:{','.join(self.fields)}")
        self.pattern = re.compile(pattern, flags)
        self.replacement = replacement
        self.missing = missing

    def process(
        self, record: dict[str, Any], context: PipelineContext
    ) -> dict[str, Any]:
        new_record = dict(record)
        for field in self.fields:
            if field not in new_record:
                if self.missing == "error":
                    raise ComponentError(
                        f"RegexTransformer field {field!r} not found "
                        f"in record: {record!r}"
                    )
                continue
            new_record[field] = self.pattern.sub(
                self.replacement, str(new_record[field])
            )
        return new_record


class RenameTransformer(Transformer):
    """Rename fields in a record according to a mapping.

    Fields absent from the record are left alone (no error), which makes
    the transformer safe to apply to heterogeneous inputs.
    """

    def __init__(
        self,
        mapping: dict[str, str],
        name: str | None = None,
    ) -> None:
        super().__init__(name or "rename")
        self.mapping = dict(mapping)

    def process(
        self, record: dict[str, Any], context: PipelineContext
    ) -> dict[str, Any]:
        return {self.mapping.get(key, key): value for key, value in record.items()}


class FilterTransformer(Transformer):
    """Keep records whose field matches (or fails to match) a predicate.

    The predicate is expressed as ``field op value``, where ``op`` is one
    of ``eq``, ``ne``, ``in``, ``not_in``, ``regex``, ``not_regex``.
    """

    _OPS = {"eq", "ne", "in", "not_in", "regex", "not_regex"}

    def __init__(
        self,
        field: str,
        op: str,
        value: Any,
        name: str | None = None,
    ) -> None:
        super().__init__(name or f"filter:{field}:{op}")
        if op not in self._OPS:
            raise ComponentError(
                f"FilterTransformer op must be one of {sorted(self._OPS)}, "
                f"got {op!r}"
            )
        self.field = field
        self.op = op
        self.value = value

    def _matches(self, actual: Any) -> bool:
        if self.op == "eq":
            return actual == self.value
        if self.op == "ne":
            return actual != self.value
        if self.op == "in":
            return actual in self.value
        if self.op == "not_in":
            return actual not in self.value
        if self.op == "regex":
            return re.search(self.value, str(actual)) is not None
        if self.op == "not_regex":
            return re.search(self.value, str(actual)) is None
        raise AssertionError(f"unreachable op: {self.op}")

    def process(
        self, record: dict[str, Any], context: PipelineContext
    ) -> dict[str, Any] | None:
        if self.field not in record:
            return None
        return record if self._matches(record[self.field]) else None