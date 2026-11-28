"""Plugin discovery for jc-etlforge.

Plugins are third-party transformers (and, in future releases, sources and
sinks) registered via the ``jc_etlforge.transformers`` entry-point group.
The public surface is intentionally small:

    load_plugins  — discover and validate plugins, returning a registry.
    get_plugin    — look up a plugin by name in the global registry.
    list_plugins  — return the current registry (name -> class).
    register_plugin — add a plugin manually (useful for tests).
    clear_registry — clear the registry (intended for tests).

Nothing is loaded automatically at import time: callers opt in by calling
``load_plugins()``. This keeps the framework deterministic and testable.
"""

from __future__ import annotations

from jc_etlforge.plugins.loader import (
    clear_registry,
    get_plugin,
    list_plugins,
    load_plugins,
    register_plugin,
)

__all__ = [
    "clear_registry",
    "get_plugin",
    "list_plugins",
    "load_plugins",
    "register_plugin",
]
