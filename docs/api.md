# API reference

This is the public API of `jc-etlforge`. Everything here is stable within
a major version. Internal modules (anything under `jc_etlforge.core.engine.*`
that is not re-exported) may change without notice.

## Top-level package

```python
from jc_etlforge import (
    # Core
    Component,
    Source,
    Transformer,
    Sink,
    Pipeline,
    PipelineContext,
    # Exceptions
    EtlForgeError,
    PipelineError,
    ComponentError,
    ConfigurationError,
    ExecutionError,
    RetryExhaustedError,
    PluginError,
    # Engines
    Executor,
    ThreadedExecutor,
    ProcessExecutor,
    with_retry,
    # Built-in components
    JsonSource,
    CsvSource,
    PositionalFileSource,
    RegexTransformer,
    RenameTransformer,
    FilterTransformer,
    JsonSink,
    CsvSink,
    PositionalFileSink,
    FieldSpec,
    # Plugins
    load_plugins,
    get_plugin,
    list_plugins,
    register_plugin,
    clear_registry,
)
```

---

## Core

### `Pipeline`

A linear chain of `Source → [Transformer, …] → Sink`.

```python
Pipeline(name: str = "pipeline")
```

| Method | Description |
|--------|-------------|
| `source(source: Source) -> Pipeline` | Set the source. Raises `PipelineError` if already set. |
| `transform(transformer: Transformer) -> Pipeline` | Append a transformer. |
| `sink(sink: Sink) -> Pipeline` | Set the sink. Raises `PipelineError` if already set. |
| `validate() -> None` | Raise `PipelineError` if source or sink is missing. |
| `run(context=None, *, executor="thread", max_workers=1, retries=1, retry_backoff=0.1) -> PipelineContext` | Execute. Returns the context with metrics. |
| `from_config(config: dict) -> Pipeline` *(classmethod)* | Build from a dict. Resolves `type` against built-ins, then plugins. |
| `__enter__() -> PipelineContext` | Context manager entry. |
| `__exit__(...) -> None` | Context manager exit. |
| `__rshift__(other) -> Pipeline` | Composition sugar (`pipeline >> transformer`). |

### `PipelineContext`

Dataclass and context manager carrying state through a run.

| Attribute | Type | Description |
|-----------|------|-------------|
| `name` | `str` | Pipeline name. |
| `config` | `dict[str, Any]` | Arbitrary config mapping. |
| `logger` | `logging.Logger` | Logger (defaults to `jc_etlforge`). |
| `metrics` | `Counter[str]` | Named event counts. |
| `started_at` | `float \| None` | Monotonic timestamp on `__enter__`. |
| `elapsed` | `float` (property) | Seconds since `__enter__`. |
| `record(metric, value=1)` | `None` | Increment a counter. |

### `Source`, `Transformer`, `Sink`

Abstract base classes. Subclass one and implement:

- `Source.read(context) -> Iterator[record]`
- `Transformer.process(record, context) -> record | None | list`
- `Sink.write(record, context) -> None`

`Source.run`, `Transformer.run`, `Sink.run` are provided by the base and
should not be overridden unless you know what you are doing.

---

## Exceptions

All derive from `EtlForgeError`.

| Exception | Raised by |
|-----------|-----------|
| `PipelineError` | `Pipeline.validate`, `Pipeline.run` (bad executor) |
| `ComponentError` | Built-in components on I/O or parse failures |
| `ConfigurationError` | `load_config`, `Pipeline.from_config` |
| `ExecutionError` | Engine failures |
| `RetryExhaustedError` | `Pipeline._apply_transformer` after retries; `__cause__` is the original exception |
| `PluginError` | `load_plugins`, `get_plugin`, `register_plugin` |

---

## Engines

### `Executor`

Abstract base. Implement `map(func, records) -> Iterator` and
`shutdown()`.

### `ThreadedExecutor(max_workers=1)`

Runs `func` across records in a thread pool. `func` does not need to be
picklable.

### `ProcessExecutor(max_workers=1)`

Runs `func` across records in a process pool. `func` **must** be
picklable — use a module-level function, not a closure.

### `with_retry(retries=3, backoff=0.1, exceptions=(Exception,))`

Decorator (and context-manager form) that retries a callable with
exponential backoff. `retries` is the total number of attempts.

---

## Built-in components

### Sources

| Class | Constructor |
|-------|-------------|
| `JsonSource` | `(path, records_key=None, encoding="utf-8", name=None)` |
| `CsvSource` | `(path, delimiter=",", encoding="utf-8", name=None)` |
| `PositionalFileSource` | `(path, layout, encoding="utf-8", skip_blank_lines=True, name=None)` |

### Transformers

| Class | Constructor |
|-------|-------------|
| `RegexTransformer` | `(field, pattern, replacement, flags=0, missing="skip", name=None)` |
| `RenameTransformer` | `(mapping, name=None)` |
| `FilterTransformer` | `(field, op, value, name=None)` |

`RegexTransformer.field` accepts a `str` or a `list[str]`.

### Sinks

| Class | Constructor |
|-------|-------------|
| `JsonSink` | `(path, encoding="utf-8", name=None)` |
| `CsvSink` | `(path, fields=None, delimiter=",", encoding="utf-8", name=None)` |
| `PositionalFileSink` | `(path, layout, encoding="utf-8", name=None)` |

### `FieldSpec`

```python
FieldSpec(start: int, end: int, align: str = "left", fill: str = " ")
```

Used by `PositionalFileSink` for zero-padding and right-alignment.

---

## Plugins

### `load_plugins(group="jc_etlforge.transformers", *, entry_points=None, registry=None) -> dict[str, type[Transformer]]`

Discover and validate plugins. Idempotent. Does not run at import time.

### `get_plugin(name, registry=None) -> type[Transformer]`

Look up a plugin by name. Raises `PluginError` if not found.

### `list_plugins(registry=None) -> dict[str, type[Transformer]]`

Return a copy of the registry.

### `register_plugin(name, transformer_cls, registry=None) -> None`

Manually register a plugin. Useful for tests.

### `clear_registry(registry=None) -> None`

Clear the registry. Intended for tests.

---

## Config

### `jc_etlforge.config.load_config(path) -> dict[str, Any]`

Load a pipeline config from `.yaml`/`.yml` or `.json`. Raises
`ConfigurationError` on missing file, bad parse, unsupported extension,
or non-mapping root.
