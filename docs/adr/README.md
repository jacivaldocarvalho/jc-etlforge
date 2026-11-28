# Architecture Decision Records

This directory records the **architectural decisions** that shaped
`jc-etlforge`. An ADR is a short, immutable document that captures:

- **Context** — the problem and the forces at play.
- **Decision** — what we chose to do.
- **Consequences** — what becomes easier, what becomes harder.
- **Alternatives considered** — what we did *not* choose, and why.

ADRs are **not** updated after they are accepted. If a decision changes,
we write a new ADR that supersedes the old one (and link both). This is
the practice described by Michael Nygard in
[*Documenting Architecture Decisions*](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

## Index

| ID | Title | Status |
|----|-------|--------|
| [0001](0001-use-modern-typing-and-python-310.md) | Use modern typing and Python 3.10+ | Accepted |
| [0002](0002-pipeline-context-and-metrics.md) | PipelineContext and metrics | Accepted |
| [0003](0003-executor-abstraction-and-pickling.md) | Executor abstraction and pickling | Accepted |
| [0004](0004-plugin-system-via-entry-points.md) | Plugin system via entry points | Accepted |
| [0005](0005-config-format-and-exit-codes.md) | Config format and exit codes | Accepted |

## Template

When adding a new ADR, copy this template into
`docs/adr/NNNN-short-title.md`:

```markdown
# NNNN — Short title

- **Status:** Proposed | Accepted | Superseded by [NNNN](NNNN-...md)
- **Date:** YYYY-MM-DD
- **Deciders:** who was in the room

## Context

What is the problem? What forces are at play (technical, business,
team)? What constraints exist?

## Decision

What did we choose? Be specific — name the classes, modules, or
interfaces.

## Consequences

### Positive

- What becomes easier.

### Negative

- What becomes harder. Be honest — every decision has a cost.

### Neutral

- What changes but is neither good nor bad.

## Alternatives considered

- **Alternative A:** why we did not choose it.
- **Alternative B:** why we did not choose it.
```

## Conventions

- **File name:** `NNNN-kebab-case-title.md`, where `NNNN` is a
  zero-padded sequential number.
- **Immutability:** once `Accepted`, do not edit. Supersede instead.
- **Scope:** one decision per ADR. If a discussion branches, split it.
- **Length:** 1–2 pages. If it's longer, it's probably two ADRs.
