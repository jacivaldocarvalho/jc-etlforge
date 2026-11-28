"""Execution engines for jc-etlforge pipelines.

An engine is responsible for applying a per-record callable to a stream of
records, optionally in parallel. The pipeline itself is engine-agnostic: it
delegates the ``transformer.process`` fan-out to the engine selected by
``Pipeline.run(executor=...)``.

Public API:
    Executor: abstract base class.
    ThreadedExecutor: ThreadPoolExecutor-backed engine.
    ProcessExecutor: ProcessPoolExecutor-backed engine.
    get_executor: factory that returns the engine for a given name.
    with_retry: decorator/context manager that retries a callable.
"""

from __future__ import annotations

from jc_etlforge.core.engine.base import Executor
from jc_etlforge.core.engine.process import ProcessExecutor
from jc_etlforge.core.engine.retry import with_retry
from jc_etlforge.core.engine.thread import ThreadedExecutor

__all__ = [
    "Executor",
    "ProcessExecutor",
    "ThreadedExecutor",
    "with_retry",
]
