# Environment setup record

For the subsequent Fedora public worker, its verification and current launch instructions, see [Public GitHub scanning](PUBLIC_SCANNING.md). The fixture-only results below describe the earlier implementation.

For the current fixture application, use [README](../README.md),
[Architecture guide](ARCHITECTURE_GUIDE.md), and
[Implementation status](IMPLEMENTATION_STATUS.md). The historical setup results
below do not describe completion of the remaining detectors or MVP acceptance.

Setup scope: install reproducible development dependencies, provide a runnable
API/UI shell, and verify build and health connectivity. No product milestone or
pending specification decision is marked complete by this setup.

## Runtime choices

- Python 3.13, managed by uv and selected by `.python-version`. This avoids tying
  the initial backend/parser toolchain to the host's Python 3.15 installation.
- Node 22.x, selected in `frontend/.nvmrc` for users of nvm, with an engine minimum
  of 22.12. The existing host Node meets this requirement.
- FastAPI and Uvicorn backend; React/TypeScript/Vite frontend; pytest, Ruff and
  Vitest development checks. Exact resolutions live in the lockfiles.
- No system-wide package changes, database, credentials, or cloud services.

## Verification coverage

`make check` checks health response semantics, unexpected Host rejection, disabled
public scanning, static serving with preserved API routing, frontend health failures,
Python lint/formatting, and TypeScript compilation. `make build` creates the
production assets. A real HTTP smoke check should cover both Vite's API proxy and
the built same-origin dashboard when changing launch configuration.

These checks do not establish browser accessibility, detector accuracy, security
containment, or MVP acceptance. Browser visual QA belongs to dashboard development.

## Earlier implementation milestones

The approved fixture-only acquisition increment now provides URL-identity handoff,
no-checkout acquisition of generated test repositories, commit/history metadata,
bounded subprocess output and deadlines, and owned-workspace cleanup tests. See
[Repository acquisition](REPOSITORY_ACQUISITION.md) for commands and precise evidence.
The current scan route accepts the two application-owned fixtures only. These local tests do not
validate worker isolation, hard disk quotas, or network/resource containment.

Microtask 1.3 adds fixture-only, language-independent Git history evidence and
Tombstone detection using that same acquisition budget. See
[Git history and Tombstones](GIT_HISTORY.md) for semantics, examples, and tests.

1. Resolve the pending baseline decisions identified in `schema/PLAN.md` Gate 0.
2. Validate a restricted worker on the supported Linux launch path, including
   owned-directory cleanup, process termination and declared resource limits.
3. Extend the fixture-based acquisition with Git evidence, then detectors,
   coverage, report schema and score using approved semantics.
4. Build the report dashboard, export and acceptance fixtures.
5. Pin and run the authored SLOC counter on a representative implementation and
   again at release. Do not add padding to reach a language percentage.

No arbitrary repository is cloned during environment setup. No commit, push,
merge, deployment, competition submission or `.kiro` usage is implied.

## Observed setup results — 2026-11-15

- Fedora 45; uv 0.13.8; project Python 3.13.18; Node 22.23.1;
  npm 10.9.8; Git 2.56.1; GNU Make 4.4.1.
- Rootless Podman reports cgroup v2 with systemd management. No worker image was
  pulled and no containment or hard resource limit is claimed.
- Three backend and three frontend tests pass; Python lint/format checks and
  TypeScript checking pass; the Vite production build succeeds.
- Real HTTP checks pass for backend health, the Vite `/api` proxy, the development
  index and the compiled index served by FastAPI. Temporary servers were stopped
  after verification.
- No vulnerabilities were reported by npm during initial dependency installation.
