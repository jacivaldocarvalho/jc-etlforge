# 0001 — Use modern typing and Python 3.10+

- **Status:** Accepted
- **Date:** 2026-11-27
- **Deciders:** project maintainer

## Context

The project was bootstrapped with `requires-python = ">=3.9"` and used
`typing.Optional`, `typing.Iterable`, `typing.Iterator`, and quoted
annotations (`"Pipeline"`). `ruff` flagged these under the `UP` rules,
and the build started failing on GitHub Actions because `ubuntu-latest`
(now Ubuntu 26.04) does not ship a Python 3.9 build.

Python 3.9 reached end-of-life in October 2025. The only reason to keep
it was compatibility with a hypothetical user, and there was no evidence
that user existed.

## Decision

Raise the minimum to Python 3.10 and adopt the canonical modern syntax:

- `X | None` instead of `Optional[X]` (PEP 604).
- `list[X]`, `dict[K, V]`, `type[X]` instead of `List`, `Dict`, `Type`
  (PEP 585).
- `collections.abc.Iterable` / `Iterator` / `Callable` instead of
  `typing.*`.
- Drop quotes in annotations — `from __future__ import annotations`
  already makes them strings at runtime.

Align `ruff`'s `target-version` with `requires-python` so the linter and
the package metadata cannot drift.

## Consequences

### Positive

- No more `UP` warnings — the linter and the code agree.
- The CI matrix (3.10, 3.11, 3.12) matches the package metadata.
- `ubuntu-latest` works again; the `ubuntu-24.04` pin is removed.
- Modern typing is shorter and more readable.

### Negative

- Users on Python 3.9 cannot install the package. This is acceptable:
  Python 3.9 is EOL and has no security patches.
- Some older tools (e.g., mypy < 0.990) do not understand `X | None`
  in `from __future__ import annotations` contexts. We do not depend on
  those tools.

### Neutral

- The `from __future__ import annotations` import stays — it is still
  needed for forward references.

## Alternatives considered

- **Keep 3.9 and silence the `UP` rules.** Rejected: it hides real
  deprecations and keeps the CI pin alive for no benefit.
- **Keep 3.9 and use `typing_extensions`.** Rejected: adds a dependency
  for a dead Python version.
- **Raise to 3.11+.** Rejected as too aggressive: 3.10 is the current
  floor for most distributions (Ubuntu 22.04 LTS, Debian 12).
