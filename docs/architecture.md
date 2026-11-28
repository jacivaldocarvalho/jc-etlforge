# Architecture

`jc-etlforge` is a small, layered framework. This document explains the
layers, the data flow, and the execution model. For *why* each decision
was made, see the [ADRs](adr/README.md).

## Layers

```mermaid
flowchart TB
    subgraph CLI["CLI layer"]
        info["info"]
        validate["validate"]
        run["run"]
        plugins["plugins list"]
    end

    subgraph Config["Config layer"]
        load["load_config\n(YAML/JSON → dict)"]
        from_config["Pipeline.from_config\n(dict → Pipeline)"]
    end

    subgraph Core["Core layer"]
        pipeline["Pipeline\n(Source → Transformer… → Sink)"]
        context["PipelineContext\n(logger, metrics, config)"]
        executor["Executor\n(thread | process | sequential)"]
        retry["with_retry\n(exponential backoff)"]
    end

    subgraph Components["Built-in components"]
        sources["Sources\nJsonSource, CsvSource,\nPositionalFileSource"]
        transformers["Transformers\nRegexTransformer,\nRenameTransformer,\nFilterTransformer"]
        sinks["Sinks\nJsonSink, CsvSink,\nPositionalFileSink"]
    end

    subgraph Plugins["Plugins (entry points)"]
        third_party["jc_etlforge.transformers\n(third-party packages)"]
    end

    info --> Core
    validate --> Config
    run --> Config
    plugins --> Plugins
    load --> from_config
    from_config --> pipeline
    pipeline --> context
    pipeline --> executor
    executor --> retry
    pipeline --> sources
    pipeline --> transformers
    pipeline --> sinks
    from_config -.->|resolve type| Components
    from_config -.->|resolve type| Plugins
```

The **CLI** is a thin shell: it parses arguments, loads config, and
delegates to the core. The **core** is engine-agnostic: it wires a
`Source`, zero or more `Transformer`s, and a `Sink`, and lets an
`Executor` decide how to fan out `process` calls. The **components** are
the built-in implementations; **plugins** extend them without forking.

## Data flow

A pipeline is a lazy stream of `dict[str, Any]` records. Nothing is read
until the sink pulls; each transformer yields records one at a time.

```mermaid
sequenceDiagram
    participant CLI
    participant Pipeline
    participant Source
    participant Transformer
    participant Sink
    participant Context

    CLI->>Pipeline: from_config(dict)
    CLI->>Context: __enter__()
    CLI->>Pipeline: run(ctx, executor, workers, retries)
    Pipeline->>Source: read(ctx)
    loop for each record
        Source-->>Pipeline: record
        Pipeline->>Transformer: process(record, ctx)
        Transformer-->>Pipeline: transformed | None | list
        Pipeline->>Context: record("rows.transformed")
    end
    Pipeline->>Sink: write(record, ctx)
    Sink-->>Pipeline: None
    Pipeline->>Context: record("rows.written")
    CLI->>Context: __exit__()
    CLI-->>CLI: print metrics
```

The **lazy** design means memory usage is bounded by the largest single
record, not by the input size. That is why `JsonSource`, `CsvSource`, and
`PositionalFileSource` all use generators.

## Execution model

`Pipeline.run` accepts three knobs:

| Knob | Default | Effect |
|------|---------|--------|
| `executor` | `"thread"` | `"thread"` uses `ThreadPoolExecutor`; `"process"` uses `ProcessPoolExecutor`. |
| `max_workers` | `1` | `1` runs sequentially (no pool overhead); `>1` fans out `transformer.process` across workers. |
| `retries` | `1` | Total attempts per record when `process` raises. `1` means "no retry". |

With `max_workers=1` the pipeline runs in the calling thread. With
`max_workers>1`, `_apply_transformer` binds `_run_transformer` (a
module-level function) via `functools.partial` and hands it to the
engine. The module-level function is what makes `ProcessExecutor`
picklable — see [ADR-0003](adr/0003-executor-abstraction-and-pickling.md).

Metrics are counted in the **parent** process (inside
`_apply_transformer`), not in the worker. This is what makes
`rows.transformed`, `rows.filtered`, and `rows.failed` accurate even with
`executor="process"`. See
[ADR-0002](adr/0002-pipeline-context-and-metrics.md).

## Error model

Every framework error derives from `EtlForgeError`, with one subclass per
layer:

| Exception | Raised by | CLI exit code |
|-----------|-----------|---------------|
| `ConfigurationError` | `load_config`, `Pipeline.from_config` | 3 |
| `PipelineError` | `Pipeline.validate`, `Pipeline.run` (bad executor) | 4 |
| `ExecutionError` / `RetryExhaustedError` | `Pipeline._apply_transformer` after retries | 4 |
| `PluginError` | `load_plugins`, `get_plugin`, `register_plugin` | 5 |

Exit codes are part of the CLI's public contract — scripts depend on
them. See [ADR-0005](adr/0005-config-format-and-exit-codes.md).
