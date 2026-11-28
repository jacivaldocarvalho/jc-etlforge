"""Entry-point based plugin discovery.

A plugin is a subclass of :class:`jc_etlforge.core.base.Transformer`
registered under the ``jc_etlforge.transformers`` entry-point group. For
example, a third-party package can declare in its ``pyproject.toml``:

    [project.entry-points."jc_etlforge.transformers"]
    my-transformer = "my_pkg.transformers:MyTransformer"

The loader validates that each entry point resolves to a Transformer
subclass and returns a registry mapping the entry-point name to the class.

``load_plugins`` is idempotent and does **not** touch the global registry
unless called without an explicit ``registry`` argument. Tests can pass a
custom ``entry_points`` iterable and a throwaway ``registry`` dict.
"""

from __future__ import annotations

from collections.abc import Iterable
from importlib.metadata import EntryPoint, entry_points

from jc_etlforge.core.base import Transformer
from jc_etlforge.core.exceptions import PluginError

PLUGIN_GROUP = "jc_etlforge.transformers"

# Global registry. Populated by ``load_plugins()``; never touched
# implicitly at import time.
_REGISTRY: dict[str, type[Transformer]] = {}


def _iter_entry_points(
    group: str, entry_points_override: Iterable[EntryPoint] | None
) -> Iterable[EntryPoint]:
    if entry_points_override is not None:
        return entry_points_override
    return entry_points(group=group)


def load_plugins(
    group: str = PLUGIN_GROUP,
    *,
    entry_points: Iterable[EntryPoint] | None = None,
    registry: dict[str, type[Transformer]] | None = None,
) -> dict[str, type[Transformer]]:
    """Discover and validate plugins, returning a registry.

    Args:
        group: Entry-point group to scan. Defaults to
            ``jc_etlforge.transformers``.
        entry_points: Optional iterable of entry points (for tests). When
            omitted, ``importlib.metadata.entry_points`` is used.
        registry: Optional registry to populate. When omitted, the global
            registry is used.

    Returns:
        A dict mapping plugin name to Transformer subclass.

    Raises:
        PluginError: If a plugin fails to load or is not a Transformer.
    """
    target = _REGISTRY if registry is None else registry
    for ep in _iter_entry_points(group, entry_points):
        if ep.name in target:
            # Already loaded — idempotent.
            continue
        try:
            obj = ep.load()
        except Exception as exc:  # noqa: BLE001 — re-raised as PluginError
            raise PluginError(
                f"failed to load plugin {ep.name!r} from {ep.value!r}: {exc}"
            ) from exc
        if not (isinstance(obj, type) and issubclass(obj, Transformer)):
            raise PluginError(
                f"plugin {ep.name!r} must be a Transformer subclass, "
                f"got {obj!r}"
            )
        target[ep.name] = obj
    return target


def get_plugin(
    name: str,
    registry: dict[str, type[Transformer]] | None = None,
) -> type[Transformer]:
    """Return the plugin class registered under ``name``.

    Raises:
        PluginError: If no plugin with that name is registered.
    """
    source = _REGISTRY if registry is None else registry
    try:
        return source[name]
    except KeyError as exc:
        raise PluginError(
            f"unknown plugin {name!r}; registered plugins: "
            f"{sorted(source) or 'none'}"
        ) from exc


def list_plugins(
    registry: dict[str, type[Transformer]] | None = None,
) -> dict[str, type[Transformer]]:
    """Return a copy of the current registry (name -> class)."""
    source = _REGISTRY if registry is None else registry
    return dict(source)


def register_plugin(
    name: str,
    transformer_cls: type[Transformer],
    registry: dict[str, type[Transformer]] | None = None,
) -> None:
    """Manually register a plugin. Useful for tests and ad-hoc extensions."""
    if not (
        isinstance(transformer_cls, type)
        and issubclass(transformer_cls, Transformer)
    ):
        raise PluginError(
            f"cannot register {transformer_cls!r} as {name!r}: "
            f"must be a Transformer subclass"
        )
    target = _REGISTRY if registry is None else registry
    target[name] = transformer_cls


def clear_registry(
    registry: dict[str, type[Transformer]] | None = None,
) -> None:
    """Clear the registry. Intended for tests."""
    target = _REGISTRY if registry is None else registry
    target.clear()