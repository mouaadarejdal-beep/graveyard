# Implementation status

For the subsequent Fedora public worker, its verification and current launch instructions, see [Public GitHub scanning](PUBLIC_SCANNING.md). The fixture-only results below describe the earlier implementation.

**Status: partial application; not a completed MVP.** This record distinguishes
implemented behavior from pending policies, security validation and release gates.

See [Final audit](FINAL_AUDIT.md) for the subsequent stabilization changes, current test counts, measured working-tree share and release decision. The sections below record the earlier implementation handoff.

## Completed and verified

- Strict offline GitHub URL validation and normalization.
- Trusted local-fixture acquisition, pinned commit/ref identity, full/shallow/empty
  history metadata, owned-workspace cleanup and fail-closed public acquisition.
- Language-independent current-path Git analysis and Tombstones, including strict
  >365-day UTC classification, unknown ages, rename/re-addition and merge rules.
- Shared author evidence from already-read commit objects; distinct touching
  commits, exact identity grouping, per-author shares, tied leaders, unknown
  author counts and deterministic ordering. No personnel ownership claims.
- Bounded source object reads with source-size/aggregate limits and explicit
  nonregular, binary, generated/vendor, LFS and encoding exclusions.
- Application-owned full and shallow mixed-language fixtures. Fixture construction,
  acquisition and analysis share a deadline, cancellation and output budget.
- Single-active-job FastAPI orchestration, queued/running/partial/failure states,
  three retained jobs, safe error messages, session token, Origin/Host validation,
  content-type and body-size enforcement, restrictive response headers.
- Pydantic report schema 1.0, stable finding IDs, coverage, validated JSON download,
  local JSON schema/OpenAPI endpoints and offline CLI fixture-to-JSON output.
- React integration, fixture controls, polling, error states, report display,
  category/search filters, evidence details, contributor distribution, coverage
  table, unavailable-score explanations and same-report JSON download.
- Python and frontend automated tests; type checking and production build.

## Implemented but not fully verified

- Responsive graveyard visual design, keyboard/focus affordances, labels and
  status announcements: source/type/SSR tests pass, but real browser interaction,
  visual layout, keyboard traversal, Firefox/Chromium parity and WCAG acceptance
  are unverified. The connected browser host reported unavailable.
- Structured report models validate the current fixture output. Schema validation
  and consistency must expand with each remaining detector/scorer; AC-12 is partial.
- A safe `git blame --line-porcelain --root --no-textconv` adapter exists, but marker
  attribution/parsing is not implemented or verified. It must not be described as
  completed Cobweb analysis.
- Fedora launch instructions use installed pinned dependencies. A clean-machine
  install and real HTTP/browser launch were not verified during this increment.

## Partially complete

| Component | Working | Remaining |
|---|---|---|
| Contributor analysis | Author evidence, counts, shares, ties, unknowns, merge deduplication | Bus-Factor classification and its uncertainty/eligibility rule |
| Acquisition/security | Fixture lifecycle, shared time/output budgets, tracked/source limits, safe cleanup | Validated isolated worker, public transport, hard resource guarantees |
| Report/dashboard | Live fixture jobs, Tombstones, contributor evidence, all category/coverage views, download | Real Ghost/Bus-Factor/Cobweb findings and computed score |
| Acceptance | Regression and fixture/API/client checks | Full detector, scoring, browser, release and SLOC evidence |

## Blocked or missing

1. **Policy approval.** The canonical requested AGENTS.md and docs/SPEC.md,
   RESEARCH.md and PLAN.md are absent. Their schema/ counterparts were read and
   remain provisional. R-04 explicitly says owner final approval pending. The
   prior Microtask 1.4 request specifically forbade adopting unapproved defaults.
   The owner has been asked to approve for this implementation:
   - file-level Bus-Factor >=5 distinct touches and top share >=80%;
   - existing current-path/merge/identity semantics;
   - narrow Python AST and JS/TS syntax-aware Ghost scope;
   - Cobweb last-attributed-touch age >180 days with unknown boundaries;
   - weights 25/30/25/20, assessed denominators, missing-category exclusion and
     >=2 evaluable categories including Git, without the research's additional
     unapproved five-file/50% coverage floor.
   No answer has been received. These dependent detectors and the scoring engine
   have **not** been implemented. Their coverage says `policy_approval_pending`;
   score is null with that reason. No absence-of-risk conclusion is fabricated.
2. **Public scanning.** No arbitrary remote or local repository scanning is
   enabled. The Git process shares the current user's privileges. Hard disk,
   wire-byte, CPU, memory, process-count and escaped-descendant limits, hostile
   parser containment, cleanup after OS crashes and release sandbox/egress
   guarantees remain unverified. Resource counters are not a sandbox.
3. **45–55% Python authored-code target.** No approved counter/version was found;
   `scc` is not installed. An interim physical-count method was proposed to the
   owner, not silently substituted for the required pinned method. No compliant
   measurement or percentage claim is made, and no code padding was added.
4. **Kiro/competition conflict.** Original documents still contain Kiro and
   competition obligations that conflict with the user's no-Kiro workflow. Those
   requirements were not silently rewritten. Competition/release disposition is
   unresolved; no Kiro, commit, push, merge, publication or deployment was done.

## Actual verification evidence

- Baseline: 213 backend tests passed; existing frontend had 3 passing tests.
- After shared evidence/source reads: 220 backend tests passed.
- After API/report integration: 226 backend tests passed in 16.14 seconds.
- Final regression run: **232 backend tests passed in 26.67 seconds**, including
  real-history contribution shares, mixed languages, repeatability and shared
  merge-ancestor deduplication. This run used the existing approved test command.
- Frontend: **16 tests passed** across two files; TypeScript and Vite production
  build passed. Tests include filtering, unavailable coverage/score, safe errors,
  API payloads, version rejection, server rendering and inert hostile path text.
- Ruff lint/format and tracked-diff whitespace checks passed.
- Offline `.venv/bin/python -m graveyard --fixture mixed` completed and emitted a
  JSON report only after cleanup. The file is a real fixture report, not mock data.
- Some sandboxed TestClient runs stalled in event-loop startup and were terminated.
  The existing approved exact local pytest command passed outside that sandbox.
  This is test-environment evidence, not validation of repository worker isolation.
- No dependencies were installed and no external network/public repository was used.

## Acceptance map

| Criterion | State and evidence |
|---|---|
| AC-01 | Verified URL validation; API rejects invalid input before acquisition. |
| AC-02 | Partial: local safe errors/busy/failure states; public network outcomes disabled. |
| AC-03 | Partial: inert fixture code/hooks/links; hostile worker containment unverified. |
| AC-04 | Partial: tested deadline/output/file/source limits and cleanup; hard caps unverified. |
| AC-05 | Verified component/fixture report pinned identity and known/unknown modification evidence. |
| AC-06 | Verified frozen strict Tombstone boundary and configured threshold. |
| AC-07 | Counts/shares tested, including 80%; classification blocked on rule approval. |
| AC-08 | Blocked: source Ghost detectors missing pending scope approval. |
| AC-09 | Blocked: marker detector/attribution missing pending policy approval. |
| AC-10 | Partial: Tombstone findings carry IDs/evidence/method/uncertainty; other detectors missing. |
| AC-11 | Blocked: score policy approval and scoring engine missing. |
| AC-12 | Partial: current JSON report validated/exported; complete detector failure isolation remains. |
| AC-13 | Partial: integrated fixture dashboard built; browser verification and three detectors missing. |
| AC-14 | Verified current evidence/findings repeatability; full score/report acceptance remains partial. |
| AC-15 | Partial: cleanup/path/HTML escaping and request defenses tested; browser/worker proof missing. |
| AC-16 | Blocked: approved pinned SLOC tool and actual 45–55% measurement missing. |
| AC-17 | Partial: launch/study guide and CLI fixture verified; clean Fedora install unverified. |

## Source state and continuation

Work began on feat/url-validation at 1d04b53 with existing uncommitted Microtasks
1.2/1.3. During this session HEAD moved externally to b691683 (`git analyzer`),
including the shared-author/source-read work then present. The agent made no Git
commit and preserved the resulting checkout. Later changes remain reviewable in
Git status. The original schema documents and dependency lockfiles are unchanged.

The next work is policy approval followed by the remaining detectors/scorer and
corresponding acceptance fixtures. This is a real dependency, not a completed
milestone or a claim that the requested MVP is done. Independent infrastructure,
UI, testing and learning documentation were carried forward while awaiting it.
