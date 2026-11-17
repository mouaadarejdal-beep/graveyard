# Repository acquisition: fixture-only increment

For the subsequent Fedora public worker, its verification and current launch instructions, see [Public GitHub scanning](PUBLIC_SCANNING.md). The fixture-only results below describe the earlier implementation.

This document records the acquisition increment. See [Final audit](FINAL_AUDIT.md) for current fixture API, source-reader and security validation results.

This page records Microtask 1.2. The additive Microtask 1.3 integration is described
in [Git history and Tombstones](GIT_HISTORY.md): the lease now supports history
analysis using its existing shared Git runner and budget. Public scanning remains
disabled, and the acquisition metadata and cleanup contract are unchanged.

This implements the local-fixture scope authorized by the Microtask 1.2 request.
The requested root `AGENTS.md` and `docs/SPEC.md`, `docs/RESEARCH.md`, and
`docs/PLAN.md` are absent in this checkout. Their existing counterparts are
`schema/agents.md`, `schema/SPEC (1).md`, `schema/RESEARCH.md`, and `schema/PLAN.md`.
Those files were read and left unchanged, including their provisional approval
labels. There is no separate detailed Microtask 1.2 plan in this checkout. The
architecture remains Python/FastAPI, React/TypeScript, and the Git CLI.

## Enabled behavior and boundary

`RepositoryIdentity.from_url()` calls the existing URL validator once. The frozen
identity checks owner/repository fields and URL consistency without normalizing
again. This preserves the validator's one-suffix rule: `repo.git.git` becomes the
repository identity `repo.git`, with transport URL `repo.git.git`.

`AcquisitionController.acquire()` always raises `isolation_unavailable`. No public
transport, local-path input, scan endpoint, or runtime opt-in switch is enabled.
The health response continues to report `scanning_enabled: false`.

Only `backend/tests/repository_fixtures.py` supplies a transport to the controller's
private `_acquire()` context. It generates synthetic repositories and enables the
file protocol for that test invocation only. The Git adapter's `_clone()` owns the
fixed clone options; the test helper supplies the generated source and override.
`--no-local` prevents Git's local hardlink optimization. This helper must not be
wired into application requests or used with arbitrary local repositories.

The context acquires a copy without checkout, verifies its metadata, yields an
internal repository lease, then cleans up. The lease's path is valid only within
the context. A caller failure also triggers cleanup. A controller rejects a second
active lease with `busy`; a future application must own one controller per instance.
There is no scan-state API or analyzer in this increment.

## Git command policy

The adapter finds Git on the fixed OS executable path, resolves the executable,
passes an argument list without a shell, closes unrelated descriptors, disables
stdin, and starts a new process session. It constructs an environment rather than
inheriting the user's credentials, Git options, proxies, loader variables, or
language search paths. HOME, XDG configuration, and temporary writes use the run
directory. System/global Git configuration and system attributes are suppressed.

Configuration denies all protocols by default, disables prompts and credential
helpers, rejects redirects, retains TLS checking, disables submodule recursion,
uses empty application-owned hooks/templates, and disables automatic maintenance
and filesystem monitors. The fixture clone has `--no-checkout`, `--single-branch`,
`--no-tags`, and `--no-recurse-submodules`. No checkout, submodule, Git LFS, build,
dependency installer, or repository script command is invoked. No partial clone,
shared object database, or fallback acquisition is implemented.

No-checkout means tracked symlinks, scripts, attributes, LFS pointers, and submodule
entries remain Git data. Tree paths are read as NUL-delimited bytes, counted, and
never used as filesystem destinations. This increment does not decode source
blobs, follow links, detect source eligibility, or run analyzers.

## Commit and history identity

The controller verifies `HEAD^{commit}`, validates the complete object ID, reads
the symbolic HEAD when available, checks shallow state, runs a bounded Git
connectivity check, and enumerates the pinned tree. Subsequent inspection uses the
resolved object ID, not a moving branch name.

Metadata includes normalized identity, full commit ID, resolved ref, UTC acquisition
time, tracked-entry count, history scope, and warnings. `full` describes the pinned
commit and its reachable ancestors; it does not include every remote branch or
deleted/rewritten history. A shallow copy is `limited` with `shallow_history`.
Missing HEAD is considered empty only when HEAD is symbolic and there are neither
refs nor objects. Empty repositories return no commit, `limited`, and `empty_history`.
Broken metadata, missing objects, and failed connectivity checks fail acquisition.
`unknown` is reserved in the contract; uncertain successful results are not invented.

The test fixture's GitHub-form identity is synthetic metadata. The tests make no
claim about that public URL's existence, availability, or contents.

## Limits and errors

All configured limits must be finite and positive. Current defaults:

| Limit | Implemented evidence and limitation |
|---|---|
| 120-second acquisition budget, 1-second termination reserve | A monotonic deadline shared by all Git commands and metadata inspection. Cancellation is checked before launch and while draining streams. OS scheduling, blocked kernel operations, and cleanup are not proven hard real-time bounds. The lease consumer must receive its own shared-budget integration when analysis is added. |
| 5 MiB combined subprocess output | Both stdout and stderr are drained incrementally and counted across commands. Overflow stops the process group. Stderr is discarded, not returned or logged. |
| 10,000 tracked entries | Enforced while parsing the bounded tree output; includes regular files, symlinks, and gitlinks. Output overflow can stop acquisition before entry counting. |
| 512 MiB observed workspace size | Checked after transport and identification by summing filesystem entry sizes without following symlinks. This is a logical-size checkpoint, not a hard disk quota, continuous monitor, or wire-byte cap; acquisition can overshoot it. |
| One active acquisition per controller | Nonblocking admission lock, held through the lease and cleanup. |

The proposed 2 MiB source-file and 25 MiB per-analyzer budgets are not implemented:
there are no source reads or analyzers yet. CPU, memory, process-count, and network
transfer caps are not implemented. No resource limit is silently advertised as a
verified sandbox guarantee.

Stable diagnostics cover disabled isolation, busy, cancelled, timeout, output/file/
observed-workspace limits, Git availability/failure, invalid metadata, workspace
failure, termination failure, and cleanup failure. Messages contain neither raw
Git stderr nor submitted URLs or host paths. Private/not-found, network, and redirect
failure classification awaits a verified public transport; no fixture test claims
to validate those remote outcomes.

### Structured component contract

Successful acquisition yields a frozen `_AcquiredRepository` lease with `path` and
`AcquisitionMetadata`. Metadata records the exact commit and history limitations;
an empty repository has no invented SHA. The path is usable only inside the
context. The operation is successful only after context exit also completes:
cleanup failure raises an error even if metadata was already yielded.

Expected acquisition failures raise `AcquisitionError`. Its `as_dict()` returns
`status`, `code`, `message`, `cleanup_failed`, and `termination_failed` without raw
stderr or host paths. Timeouts use `status: failed` and `code: timeout`;
cancellation uses `status: cancelled` and `code: cancelled`. Secondary termination
or cleanup failures preserve the primary acquisition code and set their flag.
Invalid URLs retain the existing validator's safe `ValueError` contract and never
reach Git. These are component results, not a scan-state API or report schema.

## Termination and cleanup

The runner sends TERM to the process group, escalates to KILL, and reaps its direct
child. Both waits share one termination reserve. It also stops same-group
descendants when their parent exited before them.
Orphaned grandchildren depend on the OS for reaping. A descendant that creates a
new session is not contained by this mechanism; the future worker boundary must
cover that case. OS termination failures are reported, not treated as proof the
process stopped. Their reporting is tested by fault injection after stopping real
helpers; actual unkillable processes and blocked kernel I/O are not tested.

The workspace parent must already exist, be owned by the current user, and have no
group/other permissions. Each run gets a random private directory. Cleanup uses an
open parent directory descriptor, verifies the run directory's device/inode, and
requires Python's symlink-resistant `rmtree`. It rejects replacement directories
or symlinks and never accepts a repository-supplied deletion path. The parent is
not deleted. Cleanup errors are visible; when an acquisition error already exists,
its code is preserved and `cleanup_failed` is set.

Automatic stale-run recovery after application/OS crashes is not implemented.
Failed cleanup can leave a run directory for operator review. The current process
shares the user's privileges: private directories and process groups do not stop
same-user malicious processes or establish filesystem/network isolation.

## Automated verification and acceptance scope

Run with the existing local environment, without package resolution or networking:

```bash
.venv/bin/ruff check backend
.venv/bin/ruff format --check backend
timeout --signal=INT --kill-after=5s 30s .venv/bin/pytest backend/tests -q
```

| Tests | Evidence | Acceptance scope |
|---|---|---|
| Existing URL tests and identity handoff | Invalid URL rejection; exactly one suffix normalization; public entry point starts no subprocess | FR-001/002, AC-01 |
| Full/shallow/empty/moving-head/damaged fixtures | Exact commit, history scope, no fabricated empty result | FR-008/010/015; acquisition portion of AC-05/14 |
| Hostile-content and command-policy tests | No checkout, hook/script execution, recursive submodule or LFS acquisition; controlled environment; default-denied local transport | FR-004/026; fixture evidence toward AC-03 |
| Failed clone, busy, cancellation and timeout | Safe non-success diagnostics and lock release | FR-003/007; local portion of AC-02 |
| Output/count boundaries and workspace observation | Budget enforcement as described above; partial-workspace cleanup | FR-005/006; limited evidence toward AC-04 |
| Process helper with descendant | Same-process-group termination, including an exited parent | FR-005/007, NFR-SEC-06; partial AC-04 evidence |
| Symlink, directory replacement, and cleanup failure tests | Outside sentinels preserved; parent-descriptor anchored deletion; visible cleanup failure | FR-006, NFR-SEC-04/06; filesystem portion of AC-15 |
| Existing application tests | Scanning remains disabled and no acquisition endpoint is exposed | Fail-closed integration regression |

AC-03/04/15 are not complete: worker isolation and hard resource limits remain
unverified. AC-05's modification evidence, AC-14's findings/score repeatability,
AC-15's UI escaping, and full AC-17 setup evidence belong to later increments.

### FR-003 through FR-008 verification map

| Requirement | Verified in this increment | Still open |
|---|---|---|
| FR-003 | Invalid input rejected before Git; missing Git, launch/clone failure and timeout produce safe distinct errors. AC-01 and local portion of AC-02. | Anonymous unavailable/nonpublic and network failure classification; public transport disabled. |
| FR-004 | Private workspace, fixed no-checkout clone, controlled environment/configuration, inert hooks/scripts/submodules/LFS fixture. Local portion of AC-03; NFR-SEC-02/03. | Independent worker isolation and hostile Git parser containment. |
| FR-005 | Shared acquisition deadline, aggregate output cap, tracked-entry cap, workspace-size checkpoint and per-controller admission lock. Partial AC-04; NFR-SEC-05. | Hard disk/transfer/CPU/memory/process caps, application-wide admission and analysis budgets. |
| FR-006 | Success/failure/cancellation/timeout cleanup, symlink and directory replacement refusal, visible cleanup failure. Partial AC-04/15; NFR-SEC-04/06. | Crash recovery and hostile same-user race containment. |
| FR-007 | Typed success lease, structured failure/timeout/cancellation diagnostics, busy rejection, lock release and same-group termination. Local portion of AC-02/04. | Whole-worker containment and user-visible scan state lifecycle. |
| FR-008 | Normalized identity, exact pinned SHA/ref, UTC timestamp and full/shallow/empty history metadata. Acquisition portion of AC-05. | Integration into a scan report; last-modification evidence is outside this task. |

Observed validation on 2026-11-16: the initial 174-test suite passed; after the
completion changes, all 185 backend tests passed in 7.02 seconds (zero failures or
skips). Tests used only generated local repositories and trusted process helpers;
no public clone, external network access, or dependency installation was performed.
This is fixture evidence, not network-isolation or worker-containment certification.
The added cases cover direct-child KILL/reaping, injected termination failures,
invalid clone depth, missing/unlaunchable Git, and directory replacement cleanup.
Final `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .` (19 files), and
`git diff --check` passed. One intermediate Ruff line-length failure was corrected
before those final checks. `git diff -- schema` was empty. Verification used the
existing Python 3.13.18 environment and Git 2.56.1.

## Next approval and verification gate

Select and validate the Fedora/Linux worker mechanism (proposed rootless Podman),
mounts, CPU/memory/process limits, hard workspace cap, and credential exclusion.
Use controlled offline probes before enabling arbitrary repository acquisition.
Then resolve GitHub-only egress/DNS/redirect enforcement and the hard-versus-best-
effort transfer policy, with owner-approved budgets. Public transport remains
disabled until those dependencies and its own tests are satisfied. No new
dependencies, images, external services, or credentials were needed for this slice.
