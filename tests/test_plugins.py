"""Tests for plugin discovery, validation and resolution."""

from __future__ import annotations

from typing import Any

import pytest

from jc_etlforge.core.exceptions import PluginError
from jc_etlforge.plugins import (
    clear_registry,
    get_plugin,
    list_plugins,
    load_plugins,
    register_plugin,
)
from tests.helpers import DummyTransformer


class FakeEntryPoint:
    """Minimal EntryPoint stand-in for tests.

    ``obj`` is the object that ``load()`` returns when it succeeds (the
    class a real entry point would point to). If ``raises`` is provided,
    ``load()`` raises it instead, simulating a broken import.
    """

    def __init__(
        self,
        name: str,
        value: str,
        obj: Any = None,
        raises: BaseException | None = None,
    ) -> None:
        self.name = name
        self.value = value
        self._obj = obj
        self._raises = raises

    def load(self) -> Any:
        if self._raises is not None:
            raise self._raises
        return self._obj


@pytest.fixture(autouse=True)
def _clean_registry() -> None:
    """Every test starts and ends with an empty global registry."""
    clear_registry()
    yield
    clear_registry()


def test_load_plugins_from_entry_points() -> None:
    eps = [FakeEntryPoint("dummy", "dummy:DummyTransformer", DummyTransformer)]
    registry = load_plugins(entry_points=eps, registry={})
    assert registry == {"dummy": DummyTransformer}


def test_load_plugins_is_idempotent() -> None:
    eps = [FakeEntryPoint("dummy", "dummy:DummyTransformer", DummyTransformer)]
    registry = load_plugins(entry_points=eps, registry={})
    load_plugins(entry_points=eps, registry=registry)
    assert registry == {"dummy": DummyTransformer}


def test_load_plugins_rejects_non_transformer() -> None:
    eps = [FakeEntryPoint("bad", "bad:NotATransformer", object)]
    with pytest.raises(PluginError, match="must be a Transformer subclass"):
        load_plugins(entry_points=eps, registry={})


def test_load_plugins_wraps_load_errors() -> None:
    eps = [
        FakeEntryPoint(
            "bad", "bad:Boom", raises=RuntimeError("import failed")
        )
    ]
    with pytest.raises(PluginError, match="failed to load plugin 'bad'"):
        load_plugins(entry_points=eps, registry={})


def test_get_plugin_raises_on_unknown() -> None:
    with pytest.raises(PluginError, match="unknown plugin 'nope'"):
        get_plugin("nope")


def test_register_and_get_plugin() -> None:
    register_plugin("dummy", DummyTransformer)
    assert get_plugin("dummy") is DummyTransformer
    assert list_plugins() == {"dummy": DummyTransformer}


def test_register_plugin_rejects_non_transformer() -> None:
    with pytest.raises(PluginError, match="must be a Transformer subclass"):
        register_plugin("bad", object)  # type: ignore[arg-type]


def test_clear_registry() -> None:
    register_plugin("dummy", DummyTransformer)
    clear_registry()
    assert list_plugins() == {}