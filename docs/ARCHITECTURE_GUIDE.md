# Studying Graveyard

## 1. What currently works

Graveyard is a local React application backed by Python/FastAPI. It can build a
synthetic Git repository, acquire a bounded copy without checking out its files,
inspect commit history, detect Tombstones, count historical author contributions,
and present a validated JSON report in a searchable dashboard.

The current implementation is **partial**, not a complete MVP. Bus-Factor
classification, Ghost detection, Cobweb attribution/classification and the
Haunting Score are waiting for approval of the draft policies. They return
explicit unavailable coverage, not invented results. See IMPLEMENTATION_STATUS.md.
Fedora public scans require opt-in and an offline worker probe. See [public scanning](PUBLIC_SCANNING.md).

## 2. Architecture and responsibilities

```mermaid
flowchart TD
    UI[React dashboard] -->|same-origin JSON plus local session token| API[FastAPI routes]
    API --> JOB[Single active job / bounded in-memory retention]
    JOB --> DEMO[Application-owned synthetic repository]
    DEMO --> ACQ[Acquisition controller / owned workspace]
    ACQ --> GIT[Controlled Git process / shared limits]
    GIT --> HIST[Pinned current-path history / author evidence]
    HIST --> LANG[Language label from path suffix]
    HIST --> TOMB[Tombstone classification]
    HIST --> COUNTS[Distinct author commit counts]
    TOMB --> REPORT[Pydantic report validation]
    COUNTS --> REPORT
    LANG --> REPORT
    REPORT -->|after cleanup succeeds| JOB
    JOB --> UI
    REPORT --> JSON[Versioned JSON download]
    PUBLIC[Public GitHub URL] --> JOB
    JOB --> WORKER[Verified rootless Git and analysis worker]
    WORKER --> BROKER[Per-repository HTTPS broker]
    WORKER --> HIST
```

The browser never runs analysis. Python owns Git evidence and report validation.
The job manager moves long work away from the web request's event loop. The
acquisition context controls the lifetime of its temporary repository and cleans
it before a report is published. This modular monolith has no database, login,
cloud service, persistent job queue, or public hosting.

## 3. Directory map

```text
backend/src/graveyard/
  app.py                    HTTP routes and request protections
  jobs.py                   one active job, state, report retention
  pipeline.py               joins acquisition, analysis and report validation
  demo.py                   trusted deterministic synthetic repository builder
  repository_url.py         GitHub URL grammar and normalization
  repository_acquisition.py pinned commit identity and repository lease
  git_process.py            sanitized Git invocation and process limits
  workspace.py              owned temporary-directory cleanup
  git_history.py            shared current-path touch evidence and Tombstones
  contributors.py           exact author identity and distinct commit counts
  source_files.py           bounded metadata/blob reads and eligibility
  report.py                 versioned Pydantic report models
  __main__.py               offline fixture-to-JSON command
backend/tests/              local Git fixtures and unit/API/regression tests
frontend/src/
  main.tsx                  React entry point
  App.tsx                   connection, scan controls and job polling
  ReportView.tsx            score/coverage/evidence/contributor presentation
  report.ts                 API client, types and pure display/filter helpers
  style.css                 responsive graveyard visual system
  *.test.ts*                API, presentation and escaping tests
schema/                     original provisional requirements/research/plan
docs/                       implementation evidence and learning guides
```

## 4. From URL to report

Try **Explore mixed-language demo**. The browser obtains a local session token,
then sends `POST /api/scans` with the explicit fixture selector and the synthetic
identity `https://github.com/graveyard-fixtures/mixed`. This URL is metadata; it
does not identify a repository that Graveyard downloads.

The backend validates the URL, admits one job, creates ten deterministic commits
in a disposable local repository, and acquires a no-checkout copy through the
existing acquisition seam. It resolves the complete commit ID. Every subsequent
history lookup uses that ID, so a moving branch cannot change the analyzed tree.

The analyzer enumerates tracked entries, reads commit objects and non-merge path
changes, computes activity, and retains authors from the same reads. The pipeline labels languages from path suffixes. No active detector needs blob
contents. The separately tested source reader applies byte limits and exclusions
when called. The pipeline converts evidence to
findings and coverage, validates `Report`, and returns it only after cleanup.

The browser polls `GET /api/scans/{id}`, retrieves
`GET /api/scans/{id}/report`, and renders it. The download link returns the same
stored report. Three jobs are retained; older jobs disappear. Restarting the
backend loses all reports and rotates the session token.

A public GitHub URL enters the restricted worker when the user opts in and the startup probe succeeds. Otherwise it receives HTTP 503 with `isolation_unavailable`.

### Functions and classes to follow in a debugger

| Entry point | Responsibility |
|---|---|
| `create_app` → `JobManager.start` | Validate the request, reserve the single worker slot, return the job ID. |
| `JobManager._run` → `scan_fixture` | Run the fixture in a thread, record progress and publish a terminal state. |
| `acquire_demo` → `AcquisitionController._acquire` → `_identify` | Construct the fixture, enter an owned workspace and resolve the pinned tree. |
| `GitProcess._execute` and `RunBudget` | Drain both output pipes and enforce shared deadline and byte accounting. |
| `analyze_history` → `identify_author` → `contribution_evidence` | Traverse current paths, record touching commits and aggregate author shares. |
| `finding_id`, `Report`, `OwnedWorkspace.__exit__` | Generate stable IDs, validate report structure and complete cleanup before publication. |
| `App` → `loadReport` → `ReportView` | Fetch the stored report, render findings and expose its download URL. |

## 5. Important Python concepts

- **Context managers** (`with acquire_demo(...)`) ensure cleanup happens even
  when analysis raises an exception. A result is not published until exit succeeds.
- **Frozen dataclasses** hold Git evidence without accidental mutation. A file's
  `touches` tuple contains distinct observed commits and author identities.
- **Pinned identity** means the full Git object ID, not a branch name such as main.
- **Elapsed days** are seconds divided by 86,400. Tombstones require strictly
  greater than 365 days. Exactly 365 does not qualify.
- **Current-path semantics** restart on additions/renames and avoid following
  names across unrelated file incarnations. Merge commits are skipped as touches,
  but all parents are traversed. Shallow boundaries never become invented adds.
- **Author identity** uses exact UTF-8 name/email pairs with outer ASCII spaces
  trimmed. Case and internal spacing are preserved; aliases and mailmaps are not
  merged. Emails are grouped through a digest and not included in default reports.
  This digest is an identifier, not a guarantee of anonymization.
- **Contribution share** is an author's distinct touching commits divided by all
  observed touching commits. Unknown author commits stay in the denominator and
  are separately counted. Equal top shares retain every tied identity.
- **Pydantic models** validate report fields, count relationships, score bounds,
  and unique finding IDs. `null` represents unavailable evidence, never zero risk.

`git_process.py` passes argument lists without a shell, suppresses inherited Git
configuration, denies protocols by default, drains bounded output, and terminates
process groups on cancellation/timeouts. These are controls, **not a sandbox**.

## 6. React frontend

`App` owns the local session, URL, active job, result, and error state. An effect
polls the backend and aborts outstanding requests when the job changes or the
component unmounts. If polling fails, Retry status check resumes the same job.
Stop following scan releases the client view while the server manages the job. It never calculates findings or changes the report.

`ReportView` owns presentation filters: category, query, language and coverage
gaps. Filtering changes visible rows, not score inputs. A finding opens evidence
with its method, certainty and limitations. Contributor tables explain historical
counts without claiming current ownership. Missing scores display an em dash and
reason; unavailable categories display an em dash rather than zero findings.

All repository text is rendered as ordinary React text. There is no HTML injection
API. Controls have labels, keyboard focus indicators, a skip link and status/error
announcements. Responsive CSS reduces columns and preserves horizontally
scrollable tables. Actual browser/accessibility acceptance remains unverified
because the connected browser host was unavailable in this session.

## 7. Communication and security boundary

Production assets and `/api` share a loopback origin. Development Vite proxies
`/api` to FastAPI. No permissive CORS policy is enabled. Scan POSTs require a
same-origin-readable random session token, an accepted Origin when present,
JSON content type and a body no larger than 4096 bytes. Unexpected Host values
are rejected. Responses use no-store for API data, nosniff, no-referrer and a
restrictive Content Security Policy. Swagger's CDN-dependent page is disabled;
the local OpenAPI document remains at `/openapi.json`.

These protections reduce browser-origin request attacks; they do not authenticate
other local processes. Bind only to loopback. Public Git runs inside isolated namespaces with a tmpfs workspace and cgroup limits.
The application-owned demos run locally. See [Fedora worker evidence and limitations](PUBLIC_SCANNING.md).

## 8. Haunting Score: proposed policy, not yet executed

The draft proposes prevalence signals for four categories, each computed as
`100 × flagged scopes / assessed eligible scopes`, weighted 25% Tombstones,
30% Ghosts, 25% Bus-Factor Graves, and 20% Cobwebs. Missing categories would be
excluded and the remaining weights renormalized. At least two evaluable categories,
including Git evidence, would be required. Incomplete history would require a
provisional result; unknown completeness may require withholding Git contributions.

The research additionally proposes a five-file/50% coverage floor that the draft
specification does not contain. The owner has been asked which baseline applies.
**The application does not execute either proposal yet.** Its score is `null`
with `policy_approval_pending`. Example arithmetic (not a verified scoring module):
signals 40, 10, 60, 20 with all four base weights produce
`0.25×40 + 0.30×10 + 0.25×60 + 0.20×20 = 32`.

## 9. Launch, test and debug on Fedora

Use the existing installed environment without dependency resolution:

```bash
npm --prefix frontend run build
.venv/bin/uvicorn graveyard.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. Select a demo. Stop with Ctrl+C. For development,
run `.venv/bin/uvicorn graveyard.app:app --host 127.0.0.1 --port 8000 --reload`
and `npm --prefix frontend run dev` in separate terminals; open port 5173.

For a terminal-only report:

```bash
.venv/bin/python -m graveyard --fixture mixed > /tmp/graveyard-report.json
.venv/bin/python -m graveyard --fixture limited > /tmp/graveyard-limited.json
```

Progress goes to stderr; stdout contains JSON after successful cleanup. Use the
limited fixture to study unknown ages. The demo reference time is frozen at
2026-11-17 UTC so findings are reproducible.

```bash
.venv/bin/ruff check backend
.venv/bin/ruff format --check backend
timeout --signal=INT --kill-after=5s 30s .venv/bin/pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build
```

TestClient needs a functioning local event-loop/socketpair environment. This
session's restricted sandbox sometimes stalled at startup; the exact approved
local test command completed outside that sandbox. No external network was used.
Do not turn a sandbox failure into an application security guarantee.

For a fresh Fedora machine, use the pinned `uv.lock`, `frontend/package-lock.json`,
Python 3.13 and Node 22.12–22.x. `make setup` installs dependencies and requires
network permission; it was not run during this implementation. A clean-machine
installation remains unverified. Existing `make` development commands remain valid.

In VS Code, select `.venv/bin/python`, start uvicorn in its debugger, and set
breakpoints in `pipeline.scan_fixture`, `git_history.analyze_history`, and
`report.Report`. Inspect the browser's network panel for job/report requests.
Tests are the safest place to investigate malformed histories and time limits.

## 10. Suggested reading order

1. `docs/GIT_HISTORY.md` and this guide: vocabulary, evidence and limitations.
2. `repository_url.py` and its tests: a small pure validation boundary.
3. `demo.py` and `repository_fixtures.py`: understand synthetic histories.
4. `repository_acquisition.py`, `workspace.py`, `git_process.py`: lifecycle and limits.
5. `git_history.py`, `contributors.py`, `source_files.py`: shared evidence.
6. `report.py`, `pipeline.py`: conversion into validated results.
7. `jobs.py`, `app.py`, `test_pipeline.py`: asynchronous HTTP integration.
8. `frontend/src/report.ts`, `App.tsx`, `ReportView.tsx`: client and presentation.
9. `IMPLEMENTATION_STATUS.md`: what still prevents an MVP completion claim.
