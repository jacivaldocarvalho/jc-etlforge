"""jc-etlforge: a minimalist, plugin-driven ETL framework.

This package exposes the public API for building and running ETL pipelines
declaratively, with support for plugins, concurrency, and a CLI.
"""

from __future__ import annotations

from jc_etlforge.components import (
    CsvSink,
    CsvSource,
    FieldSpec,
    FilterTransformer,
    JsonSink,
    JsonSource,
    PositionalFileSink,
    PositionalFileSource,
    RegexTransformer,
    RenameTransformer,
)
from jc_etlforge.core import (
    Component,
    ComponentError,
    ConfigurationError,
    EtlForgeError,
    ExecutionError,
    Executor,
    Pipeline,
    PipelineContext,
    PipelineError,
    PluginError,
    ProcessExecutor,
    RetryExhaustedError,
    Sink,
    Source,
    ThreadedExecutor,
    Transformer,
    with_retry,
)
from jc_etlforge.plugins import (
    clear_registry,
    get_plugin,
    list_plugins,
    load_plugins,
    register_plugin,
)

__version__ = "0.6.0"

__all__ = [
    "__version__",
    "Component",
    "ComponentError",
    "ConfigurationError",
    "CsvSink",
    "CsvSource",
    "EtlForgeError",
    "ExecutionError",
    "Executor",
    "FieldSpec",
    "FilterTransformer",
    "JsonSink",
    "JsonSource",
    "Pipeline",
    "PipelineContext",
    "PipelineError",
    "PluginError",
    "PositionalFileSink",
    "PositionalFileSource",
    "ProcessExecutor",
    "RegexTransformer",
    "RenameTransformer",
    "RetryExhaustedError",
    "Sink",
    "Source",
    "ThreadedExecutor",
    "Transformer",
    "clear_registry",
    "get_plugin",
    "list_plugins",
    "load_plugins",
    "register_plugin",
    "with_retry",
]
