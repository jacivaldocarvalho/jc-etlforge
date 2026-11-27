# jc-etlforge

[![CI](https://github.com/jacivaldocarvalho/jc-etlforge/actions/workflows/ci.yml/badge.svg)](https://github.com/jacivaldocarvalho/jc-etlforge/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A **minimalist, plugin-driven ETL framework** for Python with declarative
pipelines, concurrency support, and a first-class CLI.

> Status: **Sprint 1 (foundation)** — the package is installable, the CLI
> responds to `--version` and `info`, and CI is green. Pipeline execution,
> plugins, and concurrency land in upcoming sprints.

---

## Why jc-etlforge?

Most ETL tools are either too heavy (full platforms) or too ad-hoc (one-off
scripts). `jc-etlforge` aims at the sweet spot: **small, composable, and
extensible**, built around four primitives:

- **Source** — where data comes from (CSV, JSON, positional files, DBs, APIs).
- **Transformer** — how data is reshaped (regex, rename, filter, …).
- **Sink** — where data goes (CSV, JSON, DBs, …).
- **Pipeline** — a DAG that wires sources, transformers, and sinks together.

Pipelines are declared in YAML, executed by pluggable engines (threaded or
multiprocessing), and extended through **entry-point plugins** — no forks
required.

---

## Installation

```bash
pip install jc-etlforge
```

For development:

```bash
git clone https://github.com/jacivaldocarvalho/jc-etlforge.git
cd jc-etlforge
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

---

## Quickstart

```bash
jc-etlforge --version
jc-etlforge info
```

Expected output for `info`:

```
jc-etlforge version: 0.1.0
Python: 3.12.x
Platform: Linux-...
```

---

## Roadmap

| Sprint | Scope |
|--------|-------|
| 1 | Project bootstrap, packaging, CLI skeleton, CI |
| 2 | Core abstractions (`Source`, `Transformer`, `Sink`, `Pipeline`) |
| 3 | Concrete JSON / CSV / positional components |
| 4 | Threaded and multiprocessing execution engines |
| 5 | Entry-point plugin system |
| 6 | Full CLI (`run`, `validate`, `plugins list`) |
| 7 | PyPI release, docs, changelog |

---

## License

MIT — see [LICENSE](LICENSE).