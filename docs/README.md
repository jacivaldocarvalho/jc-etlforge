# jc-etlforge documentation

This directory hosts the long-form documentation for `jc-etlforge`. The
top-level [`README.md`](../README.md) is the entry point; the files here go
deeper into architecture, decisions, and API.

## Contents

| Document | What it covers |
|----------|----------------|
| [`architecture.md`](architecture.md) | Layered architecture, data flow, and execution model (with Mermaid diagrams). |
| [`api.md`](api.md) | Public API reference: classes, functions, and their contracts. |
| [`adr/`](adr/README.md) | Architecture Decision Records — the *why* behind the code. |

## Reading order

If you are new to the project, read in this order:

1. [`../README.md`](../README.md) — what it is and how to install.
2. [`architecture.md`](architecture.md) — how the pieces fit together.
3. [`adr/README.md`](adr/README.md) — the decisions that shaped the design.
4. [`api.md`](api.md) — the contract of each public class.

## Contributing to docs

- Every architectural decision that is not obvious from the code gets an
  ADR (see [`adr/README.md`](adr/README.md) for the template).
- Diagrams use [Mermaid](https://mermaid.js.org/) so they render on
  GitHub without external tooling.
- API docs are hand-written, not generated: the goal is to explain the
  *contract*, not to dump signatures.
