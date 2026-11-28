"""Tests for concrete Transformer implementations."""

from __future__ import annotations

import pytest

from jc_etlforge.components.transformers import (
    FilterTransformer,
    RegexTransformer,
    RenameTransformer,
)
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.exceptions import ComponentError


@pytest.fixture
def ctx() -> PipelineContext:
    return PipelineContext(name="t")


def test_regex_transformer_substitutes(ctx: PipelineContext) -> None:
    t = RegexTransformer("email", r"@example\.com$", "@example.org")
    out = t.process({"email": "a@example.com"}, ctx)
    assert out == {"email": "a@example.org"}


def test_regex_transformer_applies_to_multiple_fields(ctx: PipelineContext) -> None:
    t = RegexTransformer(["name", "email"], r"\s+$", "")
    out = t.process({"name": "Alice ", "email": "a@example.com  "}, ctx)
    assert out == {"name": "Alice", "email": "a@example.com"}


def test_regex_transformer_skips_missing_field(ctx: PipelineContext) -> None:
    t = RegexTransformer("email", "x", "y")
    record = {"name": "a"}
    out = t.process(record, ctx)
    # Contract: when the field is absent and missing='skip', the record's
    # *content* is preserved (the transformer always returns a copy, so
    # identity is not part of the contract).
    assert out == record
    assert out is not record  # documents the copy-on-write behaviour


def test_regex_transformer_errors_on_missing_field(ctx: PipelineContext) -> None:
    t = RegexTransformer("email", "x", "y", missing="error")
    with pytest.raises(ComponentError, match="not found"):
        t.process({"name": "a"}, ctx)


def test_regex_transformer_rejects_empty_field_list() -> None:
    with pytest.raises(ComponentError, match="at least one field"):
        RegexTransformer([], "x", "y")


def test_rename_transformer(ctx: PipelineContext) -> None:
    t = RenameTransformer({"id": "identifier"})
    assert t.process({"id": 1, "name": "a"}, ctx) == {"identifier": 1, "name": "a"}


def test_filter_transformer_eq(ctx: PipelineContext) -> None:
    t = FilterTransformer("status", "eq", "active")
    assert t.process({"status": "active"}, ctx) == {"status": "active"}
    assert t.process({"status": "inactive"}, ctx) is None


def test_filter_transformer_regex(ctx: PipelineContext) -> None:
    t = FilterTransformer("email", "regex", r"@example\.com$")
    assert t.process({"email": "a@example.com"}, ctx) is not None
    assert t.process({"email": "a@other.com"}, ctx) is None


def test_filter_transformer_rejects_invalid_op() -> None:
    with pytest.raises(ComponentError, match="op must be one of"):
        FilterTransformer("x", "between", 1)
