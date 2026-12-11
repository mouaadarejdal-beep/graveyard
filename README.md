# Graveyard

Graveyard turns Git history into an interactive cemetery for maintainers inheriting
unfamiliar repositories. Enter a chapel to browse a directory, select a headstone
to inspect a file, and follow a Tombstone to the commit evidence behind it.
Graveyard flags files for review based on observed inactivity.

![Graveyard showing a saved full-history investigation](docs/images/showcase.jpg)

## Try the interactive showcase

The showcase needs Node 22.12–22.x and npm. It includes two saved reports produced
by the real analyzer. The full-history case and the shallow-history case use the
same synthetic repository, so you can compare coverage on the same files.

```bash
npm --prefix frontend ci
npm --prefix frontend run build:showcase
python3 -m http.server 8080 --bind 127.0.0.1 --directory frontend/dist-showcase
```

Open **http://127.0.0.1:8080**. Publish the contents of
`frontend/dist-showcase/` to a static web host to share the interactive showcase.
It serves saved reports and does not run scans. Use the local edition below for
live analysis. See the [Kiroween submission brief](docs/KIROWEEN_SUBMISSION.md)
for the draft entry, demo walkthrough, and remaining requirements.

## Current state

**Available:** saved full- and limited-history cases, file inactivity evidence, coverage, contributor counts and JSON export. Live repository scans require the separate local Fedora edition.

**Not available yet:** Bus-Factor classification, Ghosts, Cobwebs and the overall score. Missing evidence is treated as unknown, not as a diagnosis.

The dashboard connects React to FastAPI jobs,
Git history, Tombstones, contributor counts, coverage and validated JSON export.
Public GitHub scanning is available on Fedora through a runtime-verified worker.
See [Fedora worker setup and limits](docs/PUBLIC_SCANNING.md). Bus-Factor
classification, Ghosts, Cobwebs and the score are unavailable pending approval of
the draft policies; the dashboard explicitly explains these gaps.

See [Implementation status](docs/IMPLEMENTATION_STATUS.md) for analyzer coverage
and acceptance evidence, and the [architecture guide](docs/ARCHITECTURE_GUIDE.md)
for a walkthrough.

## Run with the existing local environment

From the repository root:

```bash
make build
make serve
```

Open **http://127.0.0.1:8000**, paste a public GitHub repository URL, and click
**Investigate**. The URL field becomes available when the Fedora worker passes its
startup checks. See [Fedora worker setup and limits](docs/PUBLIC_SCANNING.md).

**Mixed-language demo** and **Incomplete history** analyze synthetic Git histories
locally. Run `make serve GRAVEYARD_PUBLIC_SCAN=0` for fixture-only mode. Run one
server process on loopback and stop it with Ctrl+C.

For hot reload, run these in separate terminals:

```bash
make dev-api
make dev-ui
```

Open port **5173**. Vite proxies `/api` to port 8000. Local report schema is at
`/api/report-schema`, OpenAPI at `/openapi.json`, and health at `/api/health`.
Interactive API docs that load a third-party CDN are disabled.

The offline CLI also works without the dashboard:

```bash
.venv/bin/python -m graveyard --fixture mixed > /tmp/graveyard-report.json
.venv/bin/python -m graveyard --fixture limited > /tmp/graveyard-limited.json
```

To refresh the showcase data, put the successful CLI outputs in
`frontend/public/fixtures/mixed.json` and `frontend/public/fixtures/limited.json`,
then rebuild the showcase.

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
