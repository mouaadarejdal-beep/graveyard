# Graveyard

A local-first investigation of repository maintenance signals: **Tombstones**,
**Ghosts**, **Bus-Factor Graves**, and **Cobwebs**. Findings are investigation
signals, not proof of bad code or safe deletion.

## Current state

The dashboard connects React to FastAPI jobs,
Git history, Tombstones, contributor counts, coverage and validated JSON export.
Public GitHub scanning is available on Fedora through an opt-in, runtime-verified worker.
See [Fedora worker setup and limits](docs/PUBLIC_SCANNING.md). Bus-Factor
classification, Ghosts, Cobwebs and the score are unavailable pending approval of
the draft policies; the dashboard explicitly explains these gaps.

See [Final audit](docs/FINAL_AUDIT.md) for release findings and verification. See [Implementation status](docs/IMPLEMENTATION_STATUS.md) for actual tests,
acceptance evidence and blockers, and [Architecture and study guide](docs/ARCHITECTURE_GUIDE.md)
for a beginner-friendly walkthrough. The MVP is **not yet complete**.

## Run with the existing local environment

From the repository root:

```bash
npm --prefix frontend run build
.venv/bin/uvicorn graveyard.app:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** and choose **Explore mixed-language demo** or
**Try incomplete history**. Both create and analyze real synthetic Git histories
locally; neither downloads a repository. To enable the public URL field, start the same server with
`GRAVEYARD_PUBLIC_SCAN=1` after running the Fedora security checks. Use one server process; do not expose it
beyond loopback. Stop with Ctrl+C.

For hot reload, run these in separate terminals:

```bash
.venv/bin/uvicorn graveyard.app:app --host 127.0.0.1 --port 8000 --reload
npm --prefix frontend run dev
```

Open port **5173**. Vite proxies `/api` to port 8000. Local report schema is at
`/api/report-schema`, OpenAPI at `/openapi.json`, and health at `/api/health`.
Interactive API docs that load a third-party CDN are disabled.

The offline CLI also works without the dashboard:

```bash
.venv/bin/python -m graveyard --fixture mixed > /tmp/graveyard-report.json
.venv/bin/python -m graveyard --fixture limited > /tmp/graveyard-limited.json
```

## Install on a fresh Fedora environment

Requirements: Linux (development environment Fedora 45), Git, Make, `uv`,
Python 3.13, Node 22.12–22.x and npm. Installation requires external network access:

```bash
make setup
```

This uses `uv.lock` and `frontend/package-lock.json`. No new installation was
performed in this implementation session; clean-machine reproducibility still
needs verification. No API key, GitHub token, database or environment file is needed.

## Verify

```bash
.venv/bin/ruff check backend
.venv/bin/ruff format --check backend
timeout --signal=INT --kill-after=5s 30s .venv/bin/pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build
```

Existing `make check`, `make build`, `make dev-api`, `make dev-ui` and `make serve`
commands remain available. TestClient requires working local event-loop sockets;
restricted execution environments may require their narrowly scoped test permission.
Tests do not use public repositories or external services.

## Boundaries

- Repository code is never executed; no checkout, builds, hooks or dependency
  installation is performed on analyzed content.
- Current-path Git history deliberately skips merge commits as touches while
  traversing parents. Renames reset the path history. Unknown evidence stays unknown.
- Git dates and author identities are unverified metadata, not proof of quality,
  employment, availability or actual ownership.
- Public Git and analysis run in a rootless Bubblewrap namespace under a bounded
  systemd user service. The broker limits delivered Git response bodies to 32 MiB.
  DNS, TLS, HTTP framing and retransmissions add wire traffic.
- The original documents in [schema/](schema/) remain provisional. Their outstanding
  detector/score approvals, Kiro/competition conflict and authored-code counting
  gate are recorded in the implementation status; no requirements were silently rewritten.
