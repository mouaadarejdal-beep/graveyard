# Graveyard

Local-first investigation of repository maintenance signals: **Tombstones**
(inactive files), **Ghosts** (suspected unused functions), **Bus-Factor Graves**
(historical contribution concentration), and **Cobwebs** (aging TODO/FIXME markers).
The planned dashboard explains coverage and its Haunting Score and exports JSON.

## Current state

Development environment and application shell only. The dashboard connects to a
real backend health endpoint. Scanning, detectors, scoring, report export and
worker containment are not implemented. There are no fabricated analysis results.

The original documents in `schema/` remain unchanged and provisional:

- [Specification v0.2](schema/SPEC%20%281%29.md)
- [Technical research](schema/RESEARCH.md)
- [MVP plan](schema/PLAN.md)

This setup follows the proposed FastAPI + React/TypeScript/Vite stack. It does not
mark the draft specification or its remaining decisions as approved.

## Prerequisites

- Linux (initial setup verified on Fedora 45)
- `uv` for the project-local Python 3.13 environment
- Node.js 22.12 or later within the 22.x line, with npm
- Git and Make

`uv` downloads Python 3.13 if needed; it does not replace the system Python.
Dependency installation needs network access. Normal application startup needs
no API key, GitHub token, database, or environment file.

## Install

From the repository root:

```bash
make setup
```

Python dependencies are resolved in `uv.lock`; frontend dependencies are resolved
in `frontend/package-lock.json`. Keep both files in version control. Use
`uv sync --locked` and `npm --prefix frontend ci` to reproduce the installation.
The `.venv`, `node_modules`, and build output are ignored by Git.

## Develop

Use two terminals in the repository root:

```bash
make dev-api
```

```bash
make dev-ui
```

Open **http://127.0.0.1:5173**. The page should say **Backend connected**.
Vite proxies `/api` to the backend at `127.0.0.1:8000`; no permissive CORS setting
is needed. API docs are at http://127.0.0.1:8000/docs and health is at
http://127.0.0.1:8000/api/health. Stop each server with Ctrl+C.

## Verify and build

```bash
make check
make build
make serve
```

`make check` runs Python lint/format checks, backend tests, frontend tests and
TypeScript checking. After building, `make serve` serves the compiled dashboard
and API together at **http://127.0.0.1:8000**. Restart the backend after the first
build so it can discover `frontend/dist`. These commands use loopback addresses.

## Layout

```text
backend/src/graveyard/   FastAPI application
backend/tests/          API and static-serving checks
frontend/src/           React shell and API client checks
schema/                 Original specification, research and plan
docs/SETUP.md           Environment verification and remaining work
```

## Implementation boundaries

Remote acquisition stays disabled until its worker boundary is demonstrated.
Podman being installed does not prove filesystem, egress, CPU, memory, disk, or
transfer limits. No scanned repository code should ever run or have dependencies
installed. The draft's detector contracts, score details, competition decisions,
and 45–55% authored Python release gate remain open; scaffold SLOC is not a
release acceptance measurement.

Setup references: [Vite guide](https://vite.dev/guide/) and
[FastAPI server documentation](https://fastapi.tiangolo.com/deployment/manually/).
