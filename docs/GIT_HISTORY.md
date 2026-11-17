# Microtask 1.3 — Git history and Tombstones

## Scope and prerequisite record

Work started on `feat/url-validation`, HEAD `1d04b53`, with uncommitted Microtask
1.2 acquisition files and a modified `docs/SETUP.md`. Those changes were retained.
The existing backend suite passed **185 tests** before implementation. URL
validation, frozen acquisition metadata, the pinned commit, the controlled Git
runner, shared run limits, and owned-workspace cleanup are reused.

The requested root `AGENTS.md` and canonical `docs/SPEC.md`, `docs/RESEARCH.md`,
and `docs/PLAN.md` are absent. Their counterparts are `schema/agents.md`,
`schema/SPEC (1).md`, `schema/RESEARCH.md`, and `schema/PLAN.md`. They were read
without changing their draft/approval labels. The explicit Microtask 1.3 request
authorizes this fixture-only increment; it does not finalize the whole baseline.
The timestamp, current-path, merge, and shallow-boundary rules below implement
FR-010/011/012/015 and the detailed Git evidence recommendations in research R1.

Worker isolation and hard resource containment remain unverified. Public
acquisition and scan endpoints remain disabled. Only generated, trusted local
fixtures are supported; this is not an arbitrary local-repository scanner.
No external networks or public repositories are used in the tests.

## How the analysis works

A **pinned commit** is an exact Git snapshot identified by its complete object ID.
The analyzer uses that ID even if a branch subsequently moves. It lists that
snapshot's tracked entries and walks the available ancestor graph: the commits
that lead to the snapshot. All paths are parsed as NUL-delimited bytes, sorted by
raw bytes, and returned with both a display path and reversible base64 identity.
The base64 field distinguishes names whose display escaping looks identical.
Paths are never used as filesystem destinations or Git path expressions.

Git eligibility includes every regular tracked blob, executable or otherwise,
regardless of extension, language, size, binary contents, generated/vendor status,
or LFS-pointer contents. This layer reads **metadata only**, not source blobs;
source-file exclusions and source-byte budgets belong to future source analyzers.
Symlinks, submodule entries, and `.git` path components are returned as skipped
with reasons. Their contents/targets are never followed or fetched.

For each eligible current path:

1. Traverse the visible ancestor graph from the pinned commit, visiting each
   commit at most once per path.
2. Inspect additions, modifications, and mode/type changes in non-merge commits.
   A genuine root can supply an addition. Stop at an observed addition or
   deletion on each traversed branch, avoiding earlier unrelated path reuse.
3. Disable rename/copy detection. A rename is a deletion at the old path and an
   addition at the new one; history starts at the new name. No file-lifetime or
   cross-name identity is claimed. Complex reuse across merges remains ambiguous.
4. Skip commits with multiple parents as independent touches, while traversing
   both/all parent histories. Consequently merge-only resolutions can be missed;
   a file created only in a merge can have unknown age. Every result carries this
   method limitation.
5. Select the **newest valid committer timestamp** among touches, not the first
   commit returned by Git and not the author timestamp. The lexicographically
   greatest full object ID breaks equal-timestamp ties deterministically.
6. Calculate `(reference_time - selected_time).total_seconds() / 86400`.
   The reference is explicitly supplied and normalized to UTC. Do not round days
   before classification. A Tombstone candidate requires **strictly more than
   365 elapsed 24-hour days**, or the configured positive threshold.

Commit dates are user-supplied Git metadata. They are not a trustworthy wall clock
or proof of file quality. Missing, malformed, unrepresentable, or future touching
timestamps make the file's inactivity and Tombstone decision `null`. A separately
available valid observation is retained, with an anomaly warning, but cannot
silently hide the uncertainty. Non-monotonic valid dates are handled by choosing
the maximum timestamp. There is no additional arbitrary historical date cutoff.

## Incomplete evidence

Raw commit objects retain their true parent IDs even when a shallow clone makes
Git treat a boundary as a root. A commit with a parent outside the enumerated
graph is a boundary: its presumed additions are **not** counted. This also
handles the analyzer's configured commit limit conservatively.

- A shallow/bounded file with a genuine visible touch can retain a date and a
  candidate decision, labeled `observed_in_history` and `incomplete`.
- A file supported only by the boundary has unknown age and `tombstone: null`.
- Empty repositories return `partial`, `limited`, `empty_history`, no commit ID,
  and no files. A true one-commit repository can supply valid root evidence; its
  graph may be full, with `single_commit_history` warning about the short sample.
- Unknown acquisition history is never promoted to full. Future scoring must
  apply its own coverage rules before using these observations.
- A Git failure, corrupt/missing object, deadline, cancellation, or output
  overflow raises the existing safe structured `AcquisitionError`. It never
  fabricates an empty or completed analysis. The acquisition context still
  performs cleanup. The future report/job layer can serialize `error.as_dict()`.

`full` means the reachable graph of the pinned default-branch snapshot within
the declared method, not all refs, rewritten/deleted history, or merge-edit
coverage. Result-level method limitations apply even to completed file evidence.

## Integration and structured result

The existing acquisition lease retains `path`, unchanged `AcquisitionMetadata`,
and its context-managed lifetime. An additive `analyze_history(settings)` method
uses a private reference to the same Git runner. It does not create a new worker,
reset a deadline/output counter, change URL validation, or enable a transport.

Inside the existing **test-owned** fixture harness:

```python
from datetime import UTC, datetime
from graveyard.git_history import HistorySettings

with acquire_fixture(controller, fixture) as acquired:
    result = acquired.analyze_history(
        HistorySettings(reference_time=datetime(2026, 11, 17, tzinfo=UTC))
    )
    payload = result.as_dict()
# Cleanup has completed successfully before delivering payload.
```

`HistoryResult` contains repository identity, pinned commit/ref, reference instant,
threshold, graph extent, boundary IDs, applied work limits, actual examined
commit/path counts, status, method/version, limitations, and sorted file evidence.
Each `FileHistory` contains path identity, mode, eligibility, availability status,
evidence basis, selected commit/time, elapsed days, nullable Tombstone decision,
and warnings. `as_dict()` adds tracked/eligible/evaluable/unknown/skipped/Tombstone
counts for future coverage and score work. `True` means a heuristic candidate;
`False` means evaluable but below/equal to the threshold; `null` means unassessed
or unknown. Evidence is Git metadata, not proof that a file needs removal.

This JSON-ready component output is independent of FastAPI and the dashboard.
It is not the final versioned report schema and computes no Haunting Score or
other finding categories.

## Commands and limits

All analyzer commands run through the existing sanitized, default-deny Git
adapter, with an argument list and no shell. Repository configuration cannot
enable external diff helpers through these commands.

| Command | Purpose |
|---|---|
| `git ls-tree -r -z --full-tree <pinned-id>` | List tracked entries with byte-safe paths and modes, without checkout. |
| `git rev-parse --is-shallow-repository` | Recheck whether the acquired copy is shallow. |
| `git rev-list --topo-order --max-count=<limit+1> <pinned-id> --` | List reachable commits, with one extra entry to detect truncation. |
| `git cat-file commit <id>` | Read true parents and raw committer timestamps, including shallow-boundary parents. |
| `git diff-tree --root --no-commit-id --name-status -r -z --no-renames --no-ext-diff --no-textconv <id> --` | Get non-merge path changes without rename inference, executable helpers, or content conversion. |

Defaults bound history to 1,000 commits and 100,000 per-path commit visits.
Reaching the commit cap labels the graph limited. Exhausting the path-work cap
marks unfinished files incomplete and withholds their inactivity decision,
preserving already completed files. The existing 120-second deadline, 5 MiB
aggregate subprocess output cap, cancellation, and 10,000 tracked-entry cap are
shared across acquisition and analysis. Repeated analyses inside one lease also
consume that same budget.

These controls are not a sandbox or hard CPU/memory/disk/network guarantee.
Git itself processes input with the current user's privileges. No checkout,
source execution, hooks, filters, submodule recursion, or LFS fetch occurs during
analysis. Test construction uses `init`, `add`, `commit`, `checkout`, `merge`,
and `update-ref` only on generated disposable fixtures; those construction
commands are not analyzer operations.

## Verification

Run entirely from the existing local environment:

```bash
.venv/bin/ruff check backend
.venv/bin/ruff format --check backend
timeout --signal=INT --kill-after=5s 30s .venv/bin/pytest backend/tests -q
```

The new tests cover old/recent/exact-boundary timestamps (including one-second
edges), configured thresholds, repeated and non-monotonic timestamps, SHA ties,
different author/committer dates, empty/root/shallow/bounded graphs, unknown
history, rename/re-addition, both merge parents and merge-only changes, mixed
languages, unusual path bytes, inert hostile-looking content, skipped symlinks
and submodules, large/binary/generated files, unavailable/damaged history, and
shared timeout/cancellation/output limits. Unusable timestamp cases use fault
injection at the Git adapter because acquisition normally rejects corrupt objects.

Observed verification on 2026-11-17: **213 backend tests passed in 7.08 seconds**
(185 existing tests plus 28 new history cases). Ruff lint and formatting checks
passed. No new dependencies were installed and no network access was used.

- **AC-05 / FR-008/010/011/015:** pinned commit, tracked paths, selected modification
  evidence, and explicit empty/unknown/limited cases verified at component level.
- **AC-06 / FR-012:** strict configured threshold with frozen UTC reference verified.
- **FR-035 / partial AC-14:** repeatable evidence for identical fixture and settings;
  whole-report/score repeatability is outside this task.
- Worker isolation, complete AC-03/04/15, UI, final JSON report, and score remain open.

Example: `old.py` last changed at `2025-11-16T00:00:00Z`. At reference instant
`2026-11-17T00:00:00Z`, inactivity is 366 days, so it is a Tombstone candidate.
A file last changed at `2025-11-17T00:00:00Z` is exactly 365 days old and is not
flagged. An unknown date is never converted to a zero-day or infinitely old date.

Recommended next microtask: contributor evidence and Bus-Factor Graves using the
documented Git scope, after reviewing these semantics. Do not enable arbitrary
scans until the separate worker-isolation blocker is resolved. Microtask 1.3
stops here; no contributor analysis, Ghosts, Cobwebs, score, commit, push, or
deployment is included.
