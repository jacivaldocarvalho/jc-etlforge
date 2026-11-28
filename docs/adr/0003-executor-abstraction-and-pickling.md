# 0003 — Executor abstraction and pickling

- **Status:** Accepted
- **Date:** 2026-11-27
- **Deciders:** project maintainer

## Context

We wanted optional parallel execution without changing the
`Transformer.process` contract (one record in, zero/one/many out). The
naive approach — a closure that captures `transformer` and `ctx` and
pass it to `ProcessPoolExecutor.map` — fails with:

```
PicklingError: Can't pickle local object
  <function Pipeline._apply_transformer.<locals>.call>
```

Closures are not picklable. Process pools require picklable callables.

## Decision

The callable passed to the engine is a **module-level function**
(`_run_transformer`), bound with `functools.partial` to carry the
transformer and retry parameters:

```python
bound = partial(_run_transformer, transformer, retries=retries, retry_backoff=retry_backoff)
engine.map(bound, records)
```

`_run_transformer` builds its own throwaway `PipelineContext`; it does
not receive the parent's context (which is not picklable — it has a
logger and a `Counter`).

The `Executor` ABC exposes a single `map(func, records)` method. With
`max_workers=1`, both engines fall back to a sequential loop, avoiding
pool overhead.

## Consequences

### Positive

- `ProcessExecutor` works end-to-end, tested by
  `test_run_with_process_executor` and the Sprint 6 manual smoke test.
- The same `Pipeline` code path serves both engines — no branching in
  `Pipeline.run` beyond choosing the engine class.
- Adding a future engine (async, GPU, remote) is a matter of
  implementing `Executor.map`.

### Negative

- `Transformer.process` implementations must be picklable when used
  with `ProcessExecutor`. Built-in components are (they are module-level
  classes); custom transformers defined inside a function are not. This
  is documented, but is a real constraint.
- The parent's context is not visible in the worker. A transformer that
  reads `context.config` inside `process` sees an empty config under
  `executor="process"`. Also documented.
- Retry happens in the worker, so the parent sees a single
  `RetryExhaustedError` per failed record, not the intermediate
  attempts. That is the desired behavior, but worth noting.

### Neutral

- `functools.partial` of a module-level function is picklable if the
  function and its arguments are. Both conditions hold here.

## Alternatives considered

- **Only support threads.** Rejected: CPU-bound transformers would not
  scale, and the whole point of adding `ProcessExecutor` was to cover
  that case.
- **Make `PipelineContext` picklable.** Rejected: a logger is not
  picklable by default, and serializing a `Counter` across processes is
  a round-trip for no benefit.
- **Pass `(transformer, ctx, record)` as a tuple and use a global
  worker function.** Rejected: same pickling problem with `ctx`.
- **Use `multiprocessing.Pool` directly.** Rejected: it is a different
  API surface, and `concurrent.futures` is the modern, portable choice.
