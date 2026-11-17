# Graveyard release audit · 17 November 2026

For the subsequent Fedora public worker, its verification and current launch instructions, see [Public GitHub scanning](PUBLIC_SCANNING.md). The fixture-only results below describe the earlier implementation.

**Release decision: hold the MVP.** The local fixture demo produces reproducible Git evidence and downloadable partial reports. Three classifiers, the weighted score and a validated public-repository worker are missing. Passing the current suites establishes fixture behavior only.

Audited the working tree on `feat/url-validation` at base `b691683`, including pre-existing uncommitted and untracked implementation files. A checkout of the base commit alone does not contain this application. The requested root AGENTS.md and docs/SPEC.md, docs/RESEARCH.md and docs/PLAN.md are absent. The matching sources in `schema/`, including `SPEC (1).md` v0.2, identify themselves as provisional. The criteria below use that draft for traceability. No detector rule, score policy, worker architecture or release exception was approved during this audit.

## Observed fixture results

| CLI and HTTP fixture | Tracked files | History | Evaluable file ages | Tombstones | Coverage rows | Report / score |
|---|---:|---|---:|---:|---:|---|
| mixed | 8 | full | 8 | 8 | 32 | partial / null |
| limited | 8 | depth 2 | 1 | 1 | 32 | partial / null |

Both use commit `dab0734822c156f5d5b71127e3482e07efc8dca3` and reference time 2026-11-17 00:00 UTC. Only `src/app.py` has an observed touch in the shallow scan. In the full fixture it has ten touching commits and an 80% top-author share. That share appears in the evidence. There is no Bus-Factor classification. Files with sample functions and TODO/FIXME comments yield no source findings because those checks are skipped. Neither fixture exercises score arithmetic.

## Requirement and acceptance evidence

Test names below refer to files in `backend/tests/` or `frontend/src/`. Verified rows apply to the stated local scope. Missing rows have no positive end-to-end evidence.

| Acceptance | Requirements | Result and evidence |
|---|---|---|
| AC-01 | FR-001, FR-002 | Verified URL intake, fixed GitHub authority and normalization in repository_url.py, test_repository_url.py and test_pipeline.py. Transport config disables redirects. Actual remote redirects remain untested. |
| AC-02 | FR-003, FR-007 | Partial. JobManager and test_pipeline.py cover admission, busy, failure, unavailable report and fixture success with partial status. Git process tests cover timeout/cancellation. Remote not-found, private and network outcomes have no implementation. No UI cancellation control. |
| AC-03 | FR-004, FR-026 | Partial. test_repository_acquisition.py and test_evidence.py cover a no-checkout clone, inert scripts/hooks, skipped links, submodule and LFS pointer. File transport is reserved for application-owned fixtures. Public worker isolation is outstanding. |
| AC-04 | FR-005, FR-006 | Partial. test_git_process.py, test_workspace.py, test_repository_acquisition.py and test_evidence.py exercise shared deadlines, output limits, file count, byte limits and cleanup on failure. The source reader is tested independently. Directory-size checks observe checkpoints. No hard disk, transfer, CPU, memory or process-count enforcement. |
| AC-05 | FR-008, FR-010, FR-011 | Verified for fixtures. git_history.py and test_git_history.py cover moving HEAD, empty/true root, unusual paths, timestamps, exclusions and unknown age. Full and limited exports identify the pinned commit. |
| AC-06 | FR-012, FR-015 | Verified for fixtures. Frozen boundary, custom settings, rename/re-add, merge, future timestamp, shallow boundary and work-limit cases in test_git_history.py. Strictly greater than 365 elapsed days by default. |
| AC-07 | FR-013, FR-014 | Partial. contributors.py and test_evidence.py verify distinct touching commits, exact author grouping, ties, unknown authors and shares. The pipeline emits no concentration finding at any threshold. |
| AC-08 | FR-020, FR-021, FR-022, FR-023 | Missing Ghost acceptance. A suffix map supplies language labels. The pipeline explicitly skips unsupported Ghost languages. Python/JS/TS have no parser or symbol check. No pluggable detector registry. Git history still covers eligible paths across languages. |
| AC-09 | FR-024, FR-025 | Missing. git_process.py has a blame command adapter. No scanner finds markers, calls blame for them, counts them or interprets attribution boundaries. |
| AC-10 | FR-030, FR-031 | Partial. report.py validates finding IDs, certainty, status and field shape. pipeline.py emits observed evidence, threshold, method and limitations for Tombstones. Unavailable checks stay visible. Other finding types lack runtime evidence. |
| AC-11 | FR-032, FR-033 | Missing score computation. Check counts enforce flagged ≤ assessed ≤ eligible. Coverage represents skipped checks. Both exports contain a null score, an explanation and empty components. The frontend's supplied-number rendering test exercises presentation only. |
| AC-12 | FR-034, FR-036 | Partial. Report, schema and same-report download pass test_pipeline.py and the HTTP smoke. Failures of acquisition/validation withhold reports. No independent detector-failure pipeline. File evidence and settings use open dictionaries. Summary/score components and complete settings disclosure are unfinished. |
| AC-13 | FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-046 | Partial. App.tsx, ReportView.tsx, report.test.tsx, the production build and real HTTP cover fixture intake, status API, identity, four category controls, search logic, details markup, coverage and export. Rendered text distinguishes skipped checks. Browser interaction, keyboard flow, contrast and narrow-screen acceptance are open. |
| AC-14 | FR-035 | Verified for current fixture findings, coverage, author evidence and pinned identity in test_pipeline.py. Both reruns use a frozen clock. Numeric-score repeatability remains untestable. |
| AC-15 | NFR-SEC-04, NFR-SEC-07 | Partial. Anchored cleanup and replacement tests in test_workspace.py, unusual-byte paths in test_git_history.py and escaped repository text in report.test.tsx. Browser execution and host filesystem isolation remain unverified. |
| AC-16 | NFR-LANG-01 | Open. The diagnostic count below exceeds the target. Approved counter and final release inventory are outstanding. |
| AC-17 | NFR-DOC-01 | Partial. Existing Fedora environment reproduced both fixtures, compiled assets and real HTTP exports. README and architecture guide document startup and boundaries. A fresh installation and independent new-developer walkthrough remain open. |

| Other cross-cutting requirement | Evidence and disposition |
|---|---|
| NFR-SEC-01, NFR-SEC-02, NFR-SEC-03 | URL tests and Git environment/argv tests pass. No remote transport, repository command execution or analyzer plugin loading in the supported fixture flow. Host-level credential, filesystem and egress separation is absent. |
| NFR-SEC-05, NFR-SEC-06 | Same-group termination and owned cleanup have controlled tests. The scan runs under the local user's privileges. Escaped descendants, OS crash cleanup and hard limits remain unverified. |
| NFR-SEC-08, NFR-SEC-09 | Local fixtures, same-origin API, input-independent Git errors, redacted body-validation feedback and documented worker limitations. No third-party analysis service. Author digests and names in exports remain linkable. |
| NFR-REL-01, NFR-REL-02 | Safe generic job failure and stable fixture evidence pass test_pipeline.py. Per-detector error isolation and score reproducibility remain open. |
| NFR-PERF-01 | Fedora 45, Intel Core i5-7300U, Git 2.56.1, Python 3.13.18. One local HTTP measurement from submission through repeated download took 0.42 s full and 0.28 s shallow, including polling, for an 8-file/10-commit source fixture. Larger histories and remote acquisition were not benchmarked. |
| NFR-UX-01, NFR-MAINT-01 | CSS media queries, focus controls, escaped text, client tests and separable Git/report modules exist. Browser parity, WCAG acceptance, replaceable source analyzers and failure isolation remain open. |

The local dashboard satisfies the local-first direction of DEC-01. DEC-02–04 are open as covered by AC-07–11 and AC-16. DEC-05 and the competition conditions in draft section 16 remain unresolved under the no-Kiro workflow. No public demo, submission or eligibility review formed part of this audit. DEC, R and A entries in the draft retain their original approval status.

## Stabilization changes and verification

- FastAPI previously reflected invalid submitted fields in 422 responses. The handler preserves the documented validation-detail list with a constant actionable message. The client now displays that message. Early request rejections also receive the API cache and security headers.
- The pipeline read every eligible blob solely to determine its language while both source detectors were skipped. It now labels paths from their suffix, preserves the bounded reader for actual source analysis, and records unsupported Ghost scopes as ineligible. The regression test fails on any blob read in the fixture pipeline.
- A failed status or report fetch previously caused App to label the server job failed. The client now keeps its last known status and offers retry for the same job or stop following. A missing score also gets a neutral badge and the backend's reason. These UI changes compile. Real browser interaction remains unverified.
- The Git, HTTP, job and rendering layers have distinct responsibilities. Remaining quality limitations include the request-size middleware's reliance on Starlette's private request-body cache, shallow client-side report validation, duplicated type definitions across languages, and an older health client used only by its tests. A malformed nested report could pass the client's shape check. The supported client currently consumes the local server's validated output.

| Verification actually run | Result |
|---|---|
| Existing pytest / Vitest baseline | 232 / 16 passed |
| Three new backend regressions against original behavior | All three failed as expected. A targeted sandbox run first timed out at TestClient startup. The established local suite produced the three assertion failures. |
| Full pytest after repairs, including API integration and controlled Git/security fixtures | 235 passed |
| Vitest, including validation feedback regression | 17 passed |
| TypeScript no-emit and production Vite build | Both passed on Node 22.23.1 |
| Ruff check, Ruff format check, tracked diff whitespace check | Passed |
| Offline CLI, both fixture selectors | Valid schema 1.0 JSON, results above |
| Temporary loopback Uvicorn server, built index/assets, session, both jobs, status and repeated download | Passed. Reports validated via Pydantic and each job's repeated downloads matched byte for byte. Server stopped. |
| Connected browser inventory | Host unavailable. No browser acceptance claim. |

## Python working-tree measurement

**2,863 / 3,788 = 75.58% Python**, diagnostic physical code lines. Counts include the current uncommitted implementation, tests and authored build/configuration files. Other totals are TSX 421, TypeScript 224, CSS 182, JSON 43, TOML 24, Make 18 and HTML 13. TSX includes embedded markup. Synthetic fixture literals remain part of their containing source. Documentation, dependencies, ignored generated output, lockfiles and interpreter-version selectors are excluded. No code was added for language balance.

The requested pinned release counter is absent. This independent measurement uses the already-installed Pygments 2.21.0 lexer and does not substitute for the project's final AC-16 measurement. Reproduce at the audited working tree from the project root:

```bash
.venv/bin/python - <<'PY'
from collections import Counter
from pathlib import Path
from subprocess import check_output
from pygments import lex, __version__
from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, String

assert __version__ == "2.21.0"
types = {".py": "python", ".ts": "typescript", ".tsx": "tsx", ".css": "css",
         ".html": "html", ".toml": "toml", ".json": "json"}
totals = Counter()
for raw in check_output(["git", "ls-files", "-co", "--exclude-standard", "-z"]).split(b"\0"):
    if not raw:
        continue
    path = Path(raw.decode())
    lang = "make" if path.name == "Makefile" else types.get(path.suffix)
    if not lang or path.name == "package-lock.json":
        continue
    active = False
    for token, value in lex(path.read_text(), get_lexer_by_name(lang)):
        for i, segment in enumerate(value.split("\n")):
            if i:
                totals[lang] += int(active)
                active = False
            if token not in Comment and token not in String.Doc and segment.strip():
                active = True
    totals[lang] += int(active)
print(dict(sorted(totals.items())), sum(totals.values()))
print(f"{100 * totals['python'] / sum(totals.values()):.2f}%")
PY
```

## Fedora startup, tests and reading order

With Git, Make, uv, Python 3.13 and Node 22.12–22.x available, run `make setup` on first install. That step obtains locked dependencies and was not needed on the audit machine. From the checkout root:

```bash
npm --prefix frontend run build
.venv/bin/uvicorn graveyard.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` and choose a fixture. Use a single server process because jobs and the session token are process-local. In a separate terminal:

```bash
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run typecheck
npm --prefix frontend run build
.venv/bin/python -m graveyard --fixture mixed
.venv/bin/python -m graveyard --fixture limited
```

Start with `test_pipeline.py` for the user-visible contract, then read `pipeline.py` and `report.py`. Follow `demo.py`, `repository_url.py`, `repository_acquisition.py`, `workspace.py` and `git_process.py` through the acquisition lifecycle. Read `git_history.py`, `contributors.py` and their tests for evidence semantics. Finish with `jobs.py`, `app.py`, `report.ts`, `App.tsx` and `ReportView.tsx`. The architecture guide diagrams this flow.
