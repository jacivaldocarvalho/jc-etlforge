# 0002 — PipelineContext and metrics

- **Status:** Accepted
- **Date:** 2026-11-27
- **Deciders:** project maintainer

## Context

Every component in a pipeline needs cross-cutting state: a logger, a
config mapping, a metrics bag, and a timestamp. Passing these as
individual arguments would clutter every `Source.read`, `Transformer.process`,
and `Sink.write` signature.

Metrics are tricky: they must be *accurate* even when the pipeline runs
in parallel. Where you count matters.

## Decision

Introduce a single `PipelineContext` dataclass, implemented as a context
manager. It carries `name`, `config`, `logger`, `metrics`, and
`started_at`. Components receive it as the second argument (after the
record).

Count metrics in the **parent** process, inside
`Pipeline._apply_transformer`, not inside the worker that runs
`transformer.process`. The worker builds a throwaway `PipelineContext`
for logging only.

## Consequences

### Positive

- One object to pass around instead of four.
- `with pipeline as ctx:` gives a natural scope for `started_at` and
  `elapsed`.
- Metrics are accurate with `ThreadedExecutor` and `ProcessExecutor`,
  because counting happens where the results are collected, not where
  they are produced.
- Components stay small: they do not need to know about metrics at all.

### Negative

- The parent must iterate over `engine.map` results to count. With a
  hypothetical async executor that returns results out of order, the
  parent would still be the right place — but the counting loop would
  need to be async-aware. Not a problem today.
- The worker's throwaway context has no metrics. A transformer that
  reads `context.metrics` inside `process` will see an empty counter
  under `executor="process"`. Documented, but a sharp edge.

### Neutral

- The context is mutable (`record()` increments the counter). A frozen
  dataclass would force `record` to return a new context, which is
  worse ergonomics for a framework.

## Alternatives considered

- **Global logger and metrics module.** Rejected: hard to test, hard to
  have two pipelines in the same process.
- **Count in the worker and aggregate via `multiprocessing.Manager`.**
  Rejected: adds IPC overhead for a counter, and `Manager` proxies are
  not picklable in all Python versions.
- **Worker returns `(result, event)` tuples and parent aggregates.**
  Considered. Rejected for Sprint 4 because it complicates the
  `Transformer.process` contract for a metric that is already accurate
  when counted in the parent.
