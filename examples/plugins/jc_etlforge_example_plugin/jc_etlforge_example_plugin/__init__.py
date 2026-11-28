"""Two plugin patterns: a string transformer and a configurable type converter."""

from jc_etlforge.core.base import Transformer
from jc_etlforge.core.exceptions import ComponentError


class TitleCaseTransformer(Transformer):
    """Title-case a string field in a copied record."""

    def __init__(self, field: str, missing: str = "skip") -> None:
        super().__init__()
        if missing not in {"skip", "error"}:
            raise ComponentError(f"invalid missing policy: {missing!r}")
        self.field = field
        self.missing = missing

    def process(self, record: dict, context: object) -> dict:
        result = dict(record)
        if self.field not in result:
            if self.missing == "error":
                raise ComponentError(f"missing field: {self.field!r}")
            return result
        if not isinstance(result[self.field], str):
            raise ComponentError(f"field {self.field!r} must be a string")
        result[self.field] = result[self.field].title()
        return result


class CastTransformer(Transformer):
    """Convert one field in a copied record."""

    def __init__(self, field: str, to: str, missing: str = "skip", on_error: str = "error") -> None:
        super().__init__()
        if to not in {"int", "float", "str", "bool"}:
            raise ComponentError(f"invalid cast target: {to!r}")
        if missing not in {"skip", "error"}:
            raise ComponentError(f"invalid missing policy: {missing!r}")
        if on_error not in {"keep", "null", "error"}:
            raise ComponentError(f"invalid error policy: {on_error!r}")
        self.field = field
        self.to = to
        self.missing = missing
        self.on_error = on_error

    def process(self, record: dict, context: object) -> dict:
        result = dict(record)
        if self.field not in result:
            if self.missing == "error":
                raise ComponentError(f"missing field: {self.field!r}")
            return result
        value = result[self.field]
        try:
            if self.to == "bool":
                result[self.field] = str(value).strip().lower() in {"1", "true", "yes", "y", "t"}
            else:
                result[self.field] = {"int": int, "float": float, "str": str}[self.to](value)
        except (ValueError, TypeError, OverflowError) as exc:
            if self.on_error == "error":
                raise ComponentError(f"cannot cast field {self.field!r} to {self.to}") from exc
            if self.on_error == "null":
                result[self.field] = None
        return result
