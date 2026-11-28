# 0004 — Plugin system via entry points

- **Status:** Accepted
- **Date:** 2026-11-27
- **Deciders:** project maintainer

## Context

Third parties need to add transformers (and, in the future, sources and
sinks) without forking the framework. The options are:

1. **Import path convention** — the user imports their class and passes
   it to `Pipeline.transform(...)`. Simple, but incompatible with a
   declarative YAML config.
2. **Global registry populated at import** — automatic, but
   non-deterministic and hard to test.
3. **Entry points** — the standard Python mechanism for plugin
   discovery. `pip install` registers the plugin; `importlib.metadata`
   finds it.

## Decision

Use entry points under the group `jc_etlforge.transformers`. A plugin
package declares:

```toml
[project.entry-points."jc_etlforge.transformers"]
titlecase = "my_pkg:TitleCaseTransformer"
```

The loader (`jc_etlforge.plugins.loader`) exposes:

- `load_plugins(group, *, entry_points=None, registry=None)` — discover
  and validate, returning a registry. **Idempotent.** Does **not** run
  at import time.
- `get_plugin(name)` — look up by name in the global registry.
- `list_plugins()` — return a copy of the registry.
- `register_plugin(name, cls)` — manual registration, for tests.
- `clear_registry()` — for tests.

`Pipeline.from_config` resolves a component's `type` first against the
built-in registry, then against the plugin registry.

Nothing is loaded automatically. Callers opt in by calling
`load_plugins()`. This keeps the framework deterministic and testable.

## Consequences

### Positive

- Standard Python mechanism — no custom importer, no monkey-patching.
- Testable: `entry_points` and `registry` are injectable parameters.
- `jc-etlforge plugins list` gives the user visibility into what is
  loaded.
- Adding a plugin is `pip install` + a `pyproject.toml` entry — no
  code changes to `jc-etlforge`.

### Negative

- Entry points are only discoverable for **installed** packages. A
  plugin in a cloned repo without `pip install -e` will not appear.
  This is a Python ecosystem property, not a design choice.
- The registry is module-level state. Tests must call
  `clear_registry()` between cases; we use an autouse fixture.
- Plugin names are global — two packages registering `titlecase` would
  collide. No namespacing yet. Documented.

### Neutral

- The group name (`jc_etlforge.transformers`) is hardcoded as a default
  but can be overridden in `load_plugins(group=...)`. Future source and
  sink groups will follow the same pattern.

## Alternatives considered

- **Import path convention only.** Rejected: incompatible with YAML
  config, which is a Sprint 6 requirement.
- **Automatic loading at import time.** Rejected: non-deterministic,
  slows down `import jc_etlforge`, and makes tests order-dependent.
- **A `Plugin` base class with a `register()` classmethod.**
  Rejected: requires the plugin to be imported before registration,
  which defeats the purpose of entry-point discovery.
- **`pkg_resources`.** Rejected: deprecated, and `importlib.metadata`
  is the standard since Python 3.8.
