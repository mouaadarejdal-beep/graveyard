# Graveyard — Software Requirements Specification

**Version:** 0.2 — REVISED DESIGN BASELINE (OWNER FINAL APPROVAL PENDING)  
**Date:** 2026-11-15  
**Owner:** Project owner  
**Status:** Phase 3 audit incorporated; technical direction selected by assistant at owner request. **NOT FINAL until the owner explicitly approves this version.**  
**Target:** Kiroween 2026, Frankenstein category; December 4, 2026 deadline.

> **Decision convention:** **[APPROVED]** refers only to explicit Phase 1 owner commitments (DEC-01–05 and Frankenstein category). **[SELECTED FOR v0.2 — PENDING OWNER APPROVAL]** means an assistant-chosen design baseline requested by the owner, **not** an approved change. **[EXTERNAL]** records published competition conditions; verify submission-time requirements. **[VALIDATION REQUIRED]** identifies a technical or submission dependency that must be demonstrated before claiming a guarantee. Every MVP **MUST** in this revision is a proposed final requirement until the owner approves v0.2. In a conflict, v0.2’s specific normative rule governs over older explanatory prose; the goal is to remove such conflicts before final approval.

## 1. Purpose and overview

Graveyard is a **local-first web application** that accepts a public GitHub repository URL, safely obtains a bounded local copy, analyzes Git history and supported source code, and displays potentially neglected or risky maintenance areas. It classifies findings as **Tombstones** (inactive files), **Ghosts** (possibly unused code elements), **Bus-Factor Graves** (historically concentrated contributors), and **Cobwebs** (potentially aging technical-debt markers). It generates a structured report and a transparent **Haunting Score** from 0–100 together with analysis coverage.

Graveyard provides *investigation signals*, not proof of poor quality, abandonment, actual staffing risk, or safe code removal. A repository, file, or symbol cannot be assumed defective solely because it is old, infrequently changed, or apparently unreferenced.

## 2. Users and use cases

**Primary users:** individual developers, maintainers, students, and reviewers inspecting public GitHub projects. **[SELECTED FOR v0.2 — PENDING OWNER APPROVAL]** Multi-user hosting and organizational access are out of MVP scope.

- **UC-01:** A user enters a public GitHub repository URL and receives either a report or a comprehensible rejection/failure reason.
- **UC-02:** A maintainer filters Tombstones, reviews their last modification evidence, and decides whether they warrant inspection.
- **UC-03:** A developer reviews suspected Ghosts and their uncertainty before independently verifying any deletion.
- **UC-04:** A reviewer inspects historical contributor concentration without interpreting it as a verified personnel bus factor.
- **UC-05:** A user views old TODO/FIXME markers with available provenance or an explicit unknown-age label.
- **UC-06:** A reviewer sees score contributions, unsupported checks, and incomplete history; exports machine-readable findings.

## 3. Approved scope and goals

### 3.1 Approved decisions

| Decision | Status | Binding scope |
|---|---|---|
| DEC-01 | **[APPROVED]** | Local-first web application; hosted service is not needed for initial use. |
| DEC-02 | **[APPROVED]** | Approximately 45–55% of Graveyard's own measured source lines are Python; do not add meaningless code. |
| DEC-03 | **[APPROVED]** | Git-based analysis is language-independent; MVP Ghost analysis targets Python, JavaScript and TypeScript. |
| DEC-04 | **[APPROVED]** | Explainable weighted Haunting Score with visible coverage indicators. |
| DEC-05 | **[APPROVED]** | Focused, polished Kiroween MVP aimed at December 4, 2026. |

### 3.2 Goals (MVP)

- Safely inspect public GitHub repositories without running their checked-out code.
- Deliver all four named finding categories with truthful classification and coverage.
- Separate Git facts, heuristics, unsupported capabilities, errors, and incomplete results.
- Provide usable evidence and navigable findings in a graveyard-themed dashboard.
- Keep outputs deterministic for identical inputs, analysis parameters, and available history, to the extent external repository state is held constant.
- Make capabilities extensible without asserting parity across source languages.

### 3.3 Non-goals (MVP)

No automatic deletion or changes to analyzed repositories; no claims of verified unreachable code; no GitHub write access; no execution of cloned project code, package installation, or builds; no user authentication or multi-tenant hosting; no AI-generated remediation; no continuous monitoring; no comparison of multiple repositories; no guarantee that all repository languages receive equivalent source analysis. **[SELECTED FOR v0.2 — PENDING OWNER APPROVAL]** PDF export, cloud storage, and CI integration are post-MVP candidates.

## 4. Scope tiers and expansion

**MVP MUST:** bounded acquisition; basic Git history and four findings; Python and JS/TS Ghost support with honestly delimited checks; JSON report; score and coverage; dashboard; negative/security tests; documented local operation.

**Possible later extensions (OPTIONAL):** deeper Java/C/C++ analysis, CSS selectors/reference checks, richer symbol resolution, trend comparisons, optional PDF/CSV export, dependency graphs, CI integrations, deployment, and remediation guidance. None are approved MVP commitments.

## 5. Conceptual components and data flow

1. **Repository input/validation:** parse URL, enforce GitHub-only policy, reject disallowed shapes, and bind a repository identity.
2. **Acquisition controller:** fetch into an isolated temporary workspace with limits and cleanup; record acquisition completeness.
3. **Git analyzer:** extract tracked-file changes, commits, contributor evidence, and available line history independent of language.
4. **Language capability registry and analyzers:** detect language by documented rules and run only eligible, bounded static checks without executing checked-out code.
5. **Finding classifier:** normalize signals into documented types, evidence, certainty, and availability states.
6. **Scoring/coverage engine:** aggregate eligible findings with an explainable formula and track unavailable or failed analysis.
7. **Report builder and web UI:** produce machine-readable output and render understandable interactive exploration.

**Flow:** URL → validation → bounded checkout/history → Git + supported static scans → normalized findings/coverage → score/report → dashboard. A failure path returns a structured diagnostic, not a fabricated success report.

**Chosen v0.2 architecture [SELECTED FOR v0.2 — PENDING OWNER APPROVAL]:** A local-first modular monolith: Python 3 backend with FastAPI HTTP/JSON API; React + TypeScript frontend built with Vite; Git CLI for history; Python `ast` for narrow Python checks; a JavaScript/TypeScript syntax-aware analyzer using the TypeScript compiler API, run separately without evaluating repository scripts; pytest and Vitest for tests. Backend owns repository acquisition, findings normalization, score, and JSON export. Frontend owns presentation. No authentication, database, public multi-user service, or microservices in MVP. A Node-based analyzer process is trusted application code, never repository code; it must not load untrusted project plugins/configuration as executable modules. Frontend library/style selection (including Tailwind) is an implementation detail. Subject to feasibility verification for 45–55% Python SLOC.

## 6. Functional requirements

Every requirement below is an MVP MUST unless explicitly marked provisional or OPTIONAL. IDs are stable identifiers for traceability; acceptance conditions appear in §14.

### 6.1 Repository intake and lifecycle

- **FR-001 — Input:** Accept one repository URL supplied through the web interface; reject empty or malformed input with actionable feedback.
- **FR-002 — Host allowlist:** Accept only supported public `https://github.com/{owner}/{repository}` repository URLs, optionally with a trailing slash or `.git`. Reject credentials, non-HTTPS schemes, non-GitHub hosts, unexpected path shapes, fragments, and query parameters; normalize only validated inputs. Redirect policy [SELECTED FOR v0.2 — PENDING OWNER APPROVAL]: reject HTTP redirects from repository acquisition by default; do not follow to an unvalidated endpoint. A GitHub rename may be reported with a safe failure and canonical URL guidance. Never accept arbitrary URL rewrites.
- **FR-003 — Reachability:** Distinguish invalid URL, unavailable/nonpublic repository, network failure, and Git acquisition failure without exposing secrets in errors.
- **FR-004 — Safe acquisition:** Clone/fetch without invoking code from the repository, without submodule recursion, without Git LFS auto-fetch, and without trusting repository Git configuration as executable commands. Use a dedicated temporary workspace.
- **FR-005 — Resource caps:** Enforce bounded wall time, transferred data, occupied disk, tracked file count, individual file size, and total analyzer work. Default proposed limits: 120 s end-to-end wall time, 512 MiB owned workspace, 10,000 tracked files, 2 MiB per source text file, 25 MiB total eligible source bytes per analyzer, 5 MiB aggregate captured subprocess output, and one active scan per local instance. **[VALIDATION REQUIRED]** A genuine hard network-transfer cap and process-tree CPU/memory cap require enforcement design; without reliable pre-acquisition limiting, reject overlarge repositories before/while acquiring and clearly label any transfer cap as best-effort. Limits are configurable but must never be silently disabled. AC-04 tests only limits the environment truly enforces.
- **FR-006 — Cleanup:** Remove temporary repository workspaces after success, cancellation, or failure, with a safe cleanup-failure diagnostic. Never delete paths outside the owned workspace.
- **FR-007 — State model:** Show `queued` (if supported), `running`, `completed`, `partial`, `failed`, or `cancelled` states; never display partial results as complete. MVP permits one active scan; concurrent requests receive a clear busy/retry response. Cancellation is optional only if not exposed by UI; if exposed it MUST terminate the whole process group and clean up.
- **FR-008 — Repository identity:** Record normalized URL, resolved commit hash/ref, scan timestamp, and whether history is full/limited/unknown. Reports on moving branches MUST identify the analyzed commit.

### 6.2 Universal Git analysis

- **FR-010 — Tracked files:** Enumerate tracked files and detect whether history data exists; exclude internal `.git` metadata from source analysis. A repository with no commits MUST produce an explicit limited/empty-history result.
- **FR-011 — File inactivity:** For each eligible tracked file, report its last observed commit date and days since that date, or `unknown` when unavailable. Explain that this is historical modification activity, not file quality.
- **FR-012 — Tombstones:** Mark files exceeding the configured inactivity threshold as candidates. Proposed default: **strictly greater than 365 elapsed 24-hour days**, relative to a fixed UTC reference instant, using documented Git committer timestamps as the last observed change time. If the available history is truncated, show `observed_in_history` and an incompleteness warning; never claim a verified repository-lifetime age.
- **FR-013 — Contributors:** Derive per-scope contribution distribution from Git commits and record the basis (e.g., commits touching the file or directory). Where identity/ownership is unreliable, mark results as estimates.
- **FR-014 — Bus-Factor Graves:** Flag high contribution concentration under a documented rule and present the historical counts/distribution. Do not infer present-day team membership, availability, or validated bus factor. Proposed v0.2 rule: per eligible tracked file, count distinct observed commits touching it; group exact author identities by normalized `Name <email>` (no speculative alias merging), and compute top-author share = top author touching commits / all observed touching commits. Flag if at least 5 observed touching commits and top share >= 0.80. If identity data are missing/ambiguous or history incomplete, label the evidence as an estimate. Bots are not automatically excluded without an explicit reproducible detection rule. This is **historical contribution concentration**, not actual bus factor.
- **FR-015 — History limits:** Detect and label shallow, bounded, unavailable, or otherwise incomplete history where possible; avoid representing incomplete samples as repository-wide facts.

### 6.3 Source and marker analysis

- **FR-020 — Language capability registry:** For each detected language, publish the supported scan types and their declared level (`complete`, `partial`, `experimental`, `unavailable`) plus actual run status. `Complete` is relative to a defined check, not perfect semantic analysis.
- **FR-021 — Python Ghosts:** Identify at least one explicitly documented class of potentially unused Python symbols using non-executing static analysis; retain symbol location, detection rule, and limitations. Proposed narrow baseline: Python `ast` detects **file-local underscore-prefixed top-level functions** with no syntactic `Name` reference in that file; exclude decorated functions, `__dunder__` names, exported/public names, syntax errors, and ambiguous dynamic constructs where identifiable. Results are `suspected_unused` only; no inter-file inference. Positive/counterexample fixtures define the exact check. This deliberately conservative class is a baseline, not a complete unused-code engine.
- **FR-022 — JS/TS Ghosts:** Identify at least one explicitly documented class of potentially unused JavaScript and TypeScript symbols, with the same evidence/limitations contract as FR-021. Proposed narrow baseline: JS and TS separately parse supported files with the TypeScript compiler API and flag file-local, non-exported, non-decorated named functions that have no in-file identifier reference outside their declaration; ignore type-only contexts for runtime reference counts. Do not execute `tsconfig`/bundler plugins, evaluate repository source, or infer cross-file unused exports. For JSX/TSX and syntax ambiguities, report unsupported/incomplete as appropriate. Supported syntaxes and known false-positive classes must be documented and fixture-tested.
- **FR-023 — Unsupported languages:** For Java, HTML, CSS, C/C++, and other languages, Git analysis continues; unsupported Ghost checks MUST explicitly return `unsupported`, not "zero Ghosts." Future analyzers must be pluggable without changing finding/report identity semantics.
- **FR-024 — Cobweb markers:** Locate eligible TODO/FIXME-style markers in supported text/source files without requiring package execution. Exclude or limit binary, generated, and large files according to stated rules. Proposed MVP: search literal TODO/FIXME markers case-insensitively in eligible source/text files, excluding binary, generated/vendor, minified, oversized files. For Python use tokenizer-visible comments; for JS/TS use parser/trivia-aware comments where reliable; other languages may use an `experimental` line scan explicitly labeled as not comment-aware. Count matched markers and affected eligible files separately. No false claim that text matches are comment-only in experimental languages.
- **FR-025 — Marker age:** When line-attribution history is available, give the last attributable modification date as a proxy, not necessarily the marker's birth date; otherwise return `unknown`. Proposed default threshold: strictly greater than 180 elapsed days for the last attributable change date from available `git blame`-equivalent evidence. This is a *last-touch proxy*, NOT proof of marker creation date. If blame unavailable, age is `unknown` and must not be aged into a Cobweb.
- **FR-026 — Static-scan boundaries:** Never import modules, execute scripts, build checked-out source, install dependencies, or resolve arbitrary remote resources to classify code. Inspect symlink targets and file paths without escaping allowed boundaries.

### 6.4 Findings, scoring and report

- **FR-030 — Findings:** Emit a stable schema for each finding: ID, category, title, scope/path and optional symbol/line, observed evidence, detection method, severity/priority if defined, certainty class, analysis status, and limitations.
- **FR-031 — Truthfulness:** Distinguish `observed_fact`, `heuristic`, `suspected_unused`, `unsupported`, `incomplete`, and `failed` as appropriate; do not present absence of evidence as evidence of absence. Availability (`unsupported` etc.) should not be conflated with confidence/certainty.
- **FR-032 — Haunting Score:** When enough eligible analysis is available, output a value in [0,100], category contributions, weights, calculation/version, analyzed denominators, and a clear explanation. Score formula, eligible denominators and missing-data policy are explicitly defined in §8 as a **v0.2 proposal pending owner approval**.
- **FR-033 — Coverage:** Report capabilities attempted/supported/completed/failed/skipped, reasons, historical completeness, and scope counts. Unsupported checks MUST NOT contribute as zero-risk observations.
- **FR-034 — JSON export:** Produce one versioned, UTF-8 JSON report describing repository identity, run metadata, findings, category metrics, score or a reason for no score, coverage, errors/warnings, and configuration. JSON is the required MVP export. PDF, CSV and hosted history are outside the MVP.
- **FR-035 — Repeatability:** With identical repository commit, analyzer versions, settings, and defined reference time, deterministic checks produce logically equivalent findings and score; timestamps and nondeterministic execution metadata may differ.
- **FR-036 — Error accounting:** Surface independent analyzer failures without discarding valid findings from other analyzers; if critical acquisition fails, emit a diagnostic without a misleading score.

### 6.5 Dashboard

- **FR-040 — Input and status:** Show a prominent repository URL input, run/progress state, and readable validation or processing errors.
- **FR-041 — Overview:** Show repository identity/commit, Haunting Score or `not available`, explanation, and visible coverage limitations.
- **FR-042 — Categories:** Show Tombstones, Ghosts, Bus-Factor Graves, and Cobwebs with counts, explanatory descriptions, and a way to inspect each category.
- **FR-043 — Explorer:** Provide a searchable/filterable findings table or list, with file/symbol scope, category, certainty, and evidence details.
- **FR-044 — Uncertainty:** Visually distinguish facts, heuristics, suspected unused code, unsupported scans, and failed or incomplete analysis; never use presentation alone to disguise caveats.
- **FR-045 — Readability:** Apply a deliberate graveyard theme without sacrificing accessible text contrast, keyboard navigation for core interactions, legible charts, or non-color status cues.
- **FR-046 — Export:** Offer the versioned JSON report to the local user upon successful or partial analysis where a valid report exists.

## 7. Language coverage contract

The matrix below states **planned MVP targets**, not claims of universal language-semantic accuracy. All rows assume the repository can be safely acquired and required history exists. `Complete*` refers only to the *defined* Git checks and remains conditioned on history completeness.

| Language | Defined Git checks | Ghost check | Cobweb check | Notes |
|---|---|---|---|---|
| Python | Complete* | Partial — underscore-prefixed top-level functions (file-local) | Partial — eligible markers | Dynamic features limit certainty |
| JavaScript | Complete* | Partial — non-exported named functions (file-local) | Partial | Framework conventions may hide references |
| TypeScript | Complete* | Partial — non-exported named functions (file-local) | Partial | TS syntax/config handling requires defined scope |
| Java | Complete* | Unavailable MVP | Experimental / basic marker search | No semantic Ghost promise |
| C/C++ | Complete* | Unavailable MVP | Experimental / basic marker search | Macro/preprocessor complexity |
| HTML | Complete* | Unavailable (function-level) | Experimental / basic marker search | Not a source-function language in same sense |
| CSS | Complete* | Unavailable MVP | Experimental / basic marker search | Unused selector checks are optional future work |
| Others | Complete* | Unavailable unless registered | Experimental if eligible text | No unsupported zero-finding claim |

**Support-state definitions:** `complete`: implementation covers all explicitly defined cases of a narrow check; `partial`: only a documented subset; `experimental`: lower-confidence limited check; `unavailable`: check not performed. **Run status is separately reported** (`completed`, `skipped`, `failed`, `incomplete`). Language classification may be ambiguous or polyglot and must not prevent universal Git checks.

## 8. Haunting Score — explicit v0.2 proposal (NOT YET APPROVED)

**Approved principle DEC-04:** a reproducible 0–100 weighted investigation signal with category breakdown and visible coverage. **The specific numbers and rules below are assistant-selected defaults pending owner approval**, not facts about repository quality.

### 8.1 Category weights and denominators

Proposed fixed base weights: Tombstones **0.25**, Ghosts **0.30**, Bus-Factor Graves **0.25**, Cobwebs **0.20**. Compute category signals in [0,100] using documented eligible/assessed denominators:

- **Tombstones T** = 100 × (flagged eligible tracked files / eligible tracked files with evaluable last-change time). Incomplete history may make T provisional; no evaluable files means unavailable, not zero.
- **Ghosts G** = 100 × (suspected-unused eligible symbols / all successfully enumerated eligible symbols covered by the *same narrow checks* in Python/JS/TS). Report per-language denominators and syntax failure counts. No supported eligible symbols means unavailable; checks that cannot reliably count their denominator are excluded and their Ghost contribution unavailable.
- **Bus-Factor Graves B** = 100 × (flagged eligible file scopes / eligible files with at least 5 observed touching commits and usable contributor identities). Lack of minimum-history files makes B unavailable, not zero.
- **Cobwebs C** = 100 × (eligible analyzed files containing at least one TODO/FIXME marker whose attributable last-touch age exceeds 180 days / eligible files with completed marker and attribution scans). Files containing only unknown-age markers are excluded from the aged denominator but included in coverage counts. A count of aged markers is reported separately.

All signals are capped to [0,100]. A category with an eligible, completely evaluated nonzero denominator and **zero flags** yields 0. A category with **no measurable denominator** is unavailable. Mark thresholds, date basis, normalization and exclusion rules in the JSON report.

### 8.2 Aggregation and minimum evidence

Let E be the subset of eligible, successfully completed categories, with weights w_i and category signals s_i. Calculate `H = sum(w_i * s_i for i in E) / sum(w_i for i in E)` if **at least two categories** are eligible, **at least one is Git-based** (T or B), and **the acquisition and Git history coverage is sufficient to interpret the included historical signals**. Otherwise `score = null` with reason. Excluded categories contribute neither numerator nor denominator. Display both original weights and effective renormalized weights, included/excluded categories and why, plus explicit `score_comparability = limited` whenever fewer than four categories participated. A score computed from incomplete but usable bounded history must be marked `provisional` and describe the observed window; if completeness is unknown, withhold history-based contributions unless a bounded evidence interpretation is valid.

The score is a **maintenance investigation signal**, not a validated quality grade, security score, staffing bus factor or fair across-language ranking. Changing excluded checks, history depth, or analyzer coverage can change a score even if source files do not change. Include `formula_version="1.0"`, raw counts, denominators, components, base and effective weights, and no-score explanations. AC-11 must recalculate from frozen fixtures and assert null/limited cases. The score must never silently treat a failed or unsupported category as zero.

## 9. Security and operational constraints

- **NFR-SEC-01:** Repository URLs must be strictly parsed and host-allowlisted; no credentials in URL; no arbitrary SSH, Git protocol, file protocol, or non-GitHub clone source.
- **NFR-SEC-02:** Treat redirects, DNS resolution, proxies, Git helpers, Git config, submodules, LFS, and alternate remote endpoints as potential external-network or command-execution paths. Use a dedicated nonprivileged worker and private temporary workspace with Git system/global config suppressed or overridden, protocols and executable helpers/filters restricted, credential prompts disabled, no submodule recursion or LFS smudge, and no execution of project-supplied hooks/plugins. Restrict egress to the validated GitHub acquisition path where enforceable. **[VALIDATION REQUIRED]** OS-specific isolation and DNS/redirect/proxy controls must be threat-tested before claiming security. If required isolation is unavailable, fail closed or explicitly restrict supported launch environments; do not call ordinary Git defaults a sandbox.
- **NFR-SEC-03:** No execution of any repository-provided script, hook, build or binary; no dependency installation; analyzers must not run project-defined plugins/config scripts.
- **NFR-SEC-04:** Restrict file reads and writes to owned workspaces; prevent symlink/path traversal and unintended deletion; handle adversarial path names and malformed source safely.
- **NFR-SEC-05:** Bound elapsed time, memory/CPU where practical, network transfer, disk, number and sizes of files, and subprocess output. Concrete proposed application budgets are in FR-005. CPU/memory/network guarantees depend on the chosen worker isolation mechanism and require real enforcement tests; unsupported hard-limit claims MUST be removed or labeled best-effort.
- **NFR-SEC-06:** Use secure temporary directories, nonprivileged execution, cancellation/timeout termination, and cleanup after all paths, including crashes as feasible. Document residual crash cleanup behavior.
- **NFR-SEC-07:** Do not display untrusted repository text as executable HTML/JS; escape/sanitize all text displayed in reports and UI.
- **NFR-SEC-08:** Avoid sending repository contents to third-party services in MVP unless explicitly authorized; protect logs against tokens/credentials and excessive source disclosure.
- **NFR-SEC-09:** Document what local-first protects and does *not* protect; do not overstate containerization/sandbox guarantees.

## 10. Other non-functional requirements

- **NFR-REL-01:** All anticipated failures produce structured user-visible errors or partial status, not silent successful scans.
- **NFR-REL-02:** Outputs should be reproducible for pinned commits and fixed configuration/reference time as defined by FR-035.
- **NFR-PERF-01:** Analysis runs under configured budgets; no fixed latency promise until benchmark repository profiles are approved. No universal performance promise for arbitrary public repos. For a locally stored benchmark fixture with <= 100 files and <= 100 commits, target <= 30 s scan on a documented reference machine, excluding external network acquisition; report measured results in release documentation. The 120 s wall limit remains the default upper bound, subject to enforcement validation.
- **NFR-UX-01:** Dashboard works on standard current desktop browsers and handles narrow screens gracefully. Support current desktop Firefox and Chromium, keyboard operation of primary controls, visible focus, non-color-only statuses, and text contrast targeting WCAG 2.2 AA where applicable; narrow screens must not hide the essential report or export.
- **NFR-MAINT-01:** Language analyzers should be replaceable/extendable through a documented capability contract, with versioned outputs and isolated failures.
- **NFR-LANG-01:** Measure Python fraction as Python logical/source lines divided by eligible authored project SLOC across languages, excluding blank/comment-only lines, generated/vendor dependencies, build artifacts, and lockfiles. The 45–55% range is a **hard proposed MVP acceptance gate consistent with approved DEC-02**. Count nonblank, non-comment-only authored source code across backend, frontend, analyzer and tests, using a pinned release version of `scc` (or one other explicitly fixed tool before first measurement); include eligible `.py`, `.ts`, `.tsx`, `.js`, `.jsx`, and other authored code, with its treatment of mixed-language files documented. Exclude generated, vendored, dependencies, build artifacts, lockfiles, fixtures containing third-party repository code, and documentation. Do not exclude legitimate frontend/test code merely to inflate Python share. Publish tool version, command, inventory and exclusions with the release. **[VALIDATION REQUIRED]** Actual final percentage cannot be guaranteed in advance.
- **NFR-DOC-01:** Provide local setup/use instructions, safety limitations, supported-check descriptions, run examples, and known limitations by MVP completion.

## 11. Report structure / conceptual schema

A report MUST contain fields conceptually equivalent to:

- `schema_version`, `analyzer_version`, `run_id`, `started_at`, `completed_at`, `status`;
- `repository`: original/normalized public URL where safe, resolved commit SHA, reference, history completeness;
- `settings`: thresholds, exclusions, budgets relevant to interpretation, reference time;
- `coverage`: per-language and per-check capability, run status, scope examined, omission/failure reasons;
- `summary`: counts by category and certainty, total eligible scopes;
- `score`: numeric score **or null with reason**, formula version, weights, component scores, denominators, excluded categories;
- `findings[]`: unique ID, category, evidence, normalized path, optional line/symbol, detector/check ID, certainty, status, caveats;
- `warnings[]` / `errors[]`: machine-readable code plus user-readable message without leaking secrets.

Use `schema_version="1.0"`; report JSON must preserve numbers, booleans and `null` as types, define stable `finding_id` based on commit SHA + detector ID + normalized repository-relative path + symbol/location key, and sort finding arrays deterministically. Repository-provided text is inert data, not HTML. Normalize display paths as `/`-separated relative paths while retaining safe encoding for unusual filenames; do not silently drop undecodeable paths. Per-check availability (`completed`, `failed`, `skipped`, `incomplete`) is distinct from observation certainty (`observed_fact`, `heuristic`, `suspected_unused`); `unsupported` is a capability state, not a finding. Score numbers use finite, bounded values, and `score=null` must include a machine-readable reason. Exact optional field names are implementation details so long as schema validation fixtures and documentation match.

## 12. UI and visual behavior

The graveyard aesthetic should express findings through relevant visuals, category symbols, charts and explanations—not merely decorative darkness. The overview must disclose whether the score is valid, incomplete, or absent. Category count and search/filter controls must remain usable without relying on animation. A finding detail must expose source file location, observation, method, uncertainty, and why a human might investigate it. Filters must not change the underlying report or score. Raw source snippets (if shown) must be safe text and limited in size.

MVP is one local dashboard with URL input, job status, overview and score, four category views, a searchable/filterable findings explorer, evidence and coverage details, and JSON download; no authentication or persistent database. The interface uses a clear graveyard aesthetic without relying on animations; layout/color implementation remains flexible.

## 13. Edge cases and failure behavior

| Case | Expected behavior |
|---|---|
| Malformed, encoded, non-GitHub, or credential-bearing URL | Reject before cloning; safe message. |
| Repository unavailable, private, deleted, or rate/network limited | Distinct actionable failure; no fabricated report. |
| Repository changed between URL submission and clone | Analyze resolved pinned commit; report it. |
| Empty or one-commit repository | Limited history explicitly noted; no divide-by-zero or invented age. |
| Shallow/incomplete history or rename/copy | Note limitations; no unsupported certainty for ages/ownership. |
| Huge repository or resource exhaustion | Stop bounded work, report limit and status, cleanup. |
| Submodules, Git LFS pointers, symlinks, unusual filenames | Never automatically fetch external linked content; handle safely or skip with coverage reason. |
| Binary, minified, generated or massive source file | Apply documented exclusions or scan limits and record skipped scope. |
| Polyglot project | Universal Git checks plus only registered language analyzers; capability coverage per language. |
| Dynamic Python imports, JS reflection, framework auto-discovery | Candidate Ghost status only; explain false positive possibility. |
| Parser crash or unsupported syntax | Keep independent findings, mark detector failed/partial, avoid normal score inflation. |
| TODO modified/renamed without reliable original provenance | Age proxy/unknown; do not claim original creation date. |
| Zero eligible findings or zero eligible scan targets | Distinguish clean scan from no data; score governed by the v0.2 selected coverage rule, pending approval. |
| UI display of repository-provided HTML/scripts | Render as inert escaped text. |

## 14. Acceptance criteria (provisional verification catalog)

These describe observable results. “Ready” means a proposed v0.2 rule is explicit enough to test, not that a test has passed or the owner has approved it; “Conditional” requires proof of the stated enforcement or environment.

| ID | Maps to | Testable acceptance condition | Status |
|---|---|---|---|
| AC-01 | FR-001/002 | Valid public HTTPS GitHub repository form is accepted; invalid host/scheme/credentials/path/query variants are rejected before clone starts. | Ready on proposed reject-redirect policy |
| AC-02 | FR-003/007 | Simulated not-found, private/unavailable, offline, timeout, and clone error produce distinguishable non-success states. | Ready |
| AC-03 | FR-004/026, NFR-SEC-03 | A fixture containing package scripts, Git hooks, submodules and LFS pointers does not cause any checked-out code execution or recursive/LFS acquisition. | Conditional: validate isolation |
| AC-04 | FR-005/006 | Enforced 120 s runtime, 512 MiB workspace, 10k file, 2 MiB source-file and other declared limits can be triggered; process tree terminates safely and only owned files are cleaned. Unsupported hard resource guarantees are marked best-effort and cannot be counted as passed. | **CONDITIONAL:** enforcement validation |
| AC-05 | FR-008/010/011 | Report identifies exact commit and last observed modification evidence for tracked fixture files, including unknown/limited history case. | Ready |
| AC-06 | FR-012 | Files on each side of the configured age threshold are classified predictably using frozen reference time. | Ready on selected v0.2 threshold; owner approval pending |
| AC-07 | FR-013/014 | With >=5 file-touching commits, a fixture at exactly 80% flags, one below 80% does not; fewer than five commits is insufficient evidence; identities and coverage are disclosed. | **READY on selected v0.2 rule** |
| AC-08 | FR-020–023 | Python, JS and TS fixtures demonstrate the narrow file-local unused-function rule, used references, exported/public symbols, unsupported syntax, and unsupported-language `unsupported` status; no unverified repository-wide claims. | **READY on selected v0.2 rule** |
| AC-09 | FR-024/025 | TODO/FIXME fixtures are found under documented scanning rules; blame failure shows `unknown` rather than invented age. | Ready on selected v0.2 marker rules; owner approval pending |
| AC-10 | FR-030/031 | Every finding has required evidence, certainty, and method; independent capability statuses distinguish unsupported/failed/incomplete. | Ready |
| AC-11 | FR-032/033 | Fixed synthetic fixtures independently reproduce each prevalence score, 25/30/25/20 weighted aggregation, effective weights, unavailable/zero distinction, 2-category minimum, and null-score cases. | **READY on selected v0.2 rule** |
| AC-12 | FR-034/036 | Versioned JSON validates against an agreed schema; one detector failure preserves other findings and reports failed coverage. | Conditional: validate schema version 1.0 |
| AC-13 | FR-040–046 | End-to-end fixture scan shows input/status/overview/four category views/search/filter/evidence/coverage and usable JSON download; Firefox/Chromium and keyboard core flows work. | READY on selected v0.2 baseline |
| AC-14 | FR-035, NFR-REL-02 | Re-running pinned commit with frozen time/settings yields equivalent findings and score after excluding run metadata. | Ready |
| AC-15 | NFR-SEC-04/07 | Traversal/symlink and HTML-injection fixtures cannot escape owned workspace or render executable repository content. | Conditional: validate isolation |
| AC-16 | NFR-LANG-01 | Pinned SLOC tool, manifest and documented exclusions yield an independently repeatable Python share between 45% and 55% inclusive, without artificial code or selective omission of legitimate authored files. | **CONDITIONAL:** pin tool and measure final code |
| AC-17 | NFR-DOC-01 | New developer can follow documented local setup to run a bounded fixture analysis and understand documented known limitations. | Ready |

## 15. Testing strategy

- **Unit tests:** URL grammar and normalization, time thresholds and frozen clocks, contributor aggregation, capability states, JSON schema, weighted-score arithmetic using the owner-approved final formula.
- **Fixture integration tests:** minimal Git repositories with predefined histories (including renames, multiple authors, TODO attribution), Python/JS/TS positive and counterexample Ghost fixtures, mixed-language repos and unsupported-language repos.
- **Security/negative tests:** hostile URL variants, malicious filename/symlink, oversized files, submodules and LFS, hooks, parser crashes, timeouts, cleanup failures, output escaping; explicitly test that checkout code is never executed.
- **End-to-end UI tests:** known fixture URL → progress → findings → source evidence → correct uncertainty → JSON export; errors and partial states.
- **Property/metamorphic tests:** scores in [0,100], score stays equivalent for identical frozen inputs, no zero-risk implication from unsupported scans, no path escapes, deterministic threshold boundaries.
- **Manual evaluation:** real public repositories of varied sizes/languages; compare detector outputs against known references and document false positives/false negatives instead of assuming perfect precision.
- **Exit criterion [PROPOSED—APPROVAL REQUIRED]:** critical security and state tests pass; all unblocked MVP acceptance criteria pass; blocked items are resolved or explicitly downgraded with owner approval before release.

## 16. Kiro / Kiroween constraints

**[EXTERNAL, verified 2026-11-14]** Official rules: https://kiroween.devpost.com/rules ; event page: https://kiroween.devpost.com/ . Check these again before submission.

- Category target: **Frankenstein** **[APPROVED]**; clearly demonstrate meaningful integration of technologies rather than superficial multi-language file counts.
- Project must be a functioning application developed using Kiro; application should match the provided demonstration and instructions **[EXTERNAL]**.
- Repository must contain the root `/.kiro` directory and it must not be ignored **[EXTERNAL]**. Kiro specs/steering/hooks may document actual usage, but their exact contents are not specified here.
- Official deadline: **December 4, 2026, 2:00 PM Pacific Time (22:00 UTC)** **[EXTERNAL]**.
- Competition rules restrict eligible code to projects newly created and built during the submission period, **October 30–December 4, 2026**; pre-existing code must be handled as the official rules specify **[EXTERNAL]**.
- Submission needs a working application URL/test access and a written explanation of meaningful Kiro usage **[EXTERNAL]**. **[VALIDATION REQUIRED]** Local-first remains approved, but judge-accessibility is a separate requirement: supply a reproducible local install and a judge-accessible working application link or test build, with clear setup/testing instructions; a recording alone is insufficient. Include a public YouTube demo no longer than 3 minutes, root `.kiro` committed, a public GitHub repository with source, instructions and applicable open-source license, and truthful new-project/eligible-code provenance. Verify the final Devpost submission fields and category before filing.
- Do not create `PLAN.md`, `AGENTS.md`, Kiro hooks, steering files or implementation tasks as part of this spec-drafting step.

## 17. Decision register — do not mistake selected defaults for owner approval

| ID | v0.2 selection | Status |
|---|---|---|
| R-01 | Tombstones: >365 elapsed days, UTC reference, committer timestamp | **Selected; owner final approval pending** |
| R-02 | Cobwebs: TODO/FIXME; last-touch age proxy >180 days, unknown when unattributable | **Selected; owner final approval pending** |
| R-03 | Narrow file-local Python/JS/TS function Ghost checks, with explicit exclusions | **Selected; owner final approval pending** |
| R-04 | File-level top-contributor >=80% with >=5 observed touching commits | **Selected; owner final approval pending** |
| R-05 | Category prevalence signals, 25/30/25/20 weights, minimum two categories with Git evidence | **Selected; owner final approval pending** |
| R-06 | Separate check availability, capability, finding certainty and job status | **Selected; owner final approval pending** |
| R-07 | 120 s, 512 MiB workspace, 10k files, 2 MiB per file and related default budgets | **Selected; enforcement validation required** |
| R-08 | Full history within caps; otherwise qualified/incomplete evidence | **Selected; owner final approval pending** |
| R-09 | Single-page dashboard, four categories, explorer and coverage | **Selected; owner final approval pending** |
| R-10 | Versioned JSON only; PDF/CSV post-MVP | **Selected; owner final approval pending** |
| A-01 | Python + FastAPI and React/TypeScript/Vite modular monolith | **Selected; owner final approval pending** |
| A-02 | Local-first plus verified judge-accessible working-app URL and demonstration | **Validation required before submission** |
| A-03 | Nonprivileged restricted worker; deny unsafe helpers/config, restrict network, fail closed | **Isolation enforcement validation required** |
| A-04 | Pinned SLOC tool, eligible authored code including tests, strict 45–55% gate | **Selected; tool pin and real measurement required** |
| A-05 | Current Firefox/Chromium, keyboard and WCAG 2.2 AA target; fixture benchmark | **Selected; owner final approval pending** |

**Outstanding release risks, not invitations to silently widen scope:** judge-accessible functional app, actual use of Kiro and `.kiro` artifacts, OS-specific sandbox/egress enforcement, objective Git network/resource caps, real 45–55% SLOC measurement, and all acceptance tests. If any chosen parameter cannot be implemented safely, propose a new owner-reviewed change rather than fabricating compliance.

## 18. Owner approval gates

- **Gate 1 — Requirements discovery:** Approved DEC-01 through DEC-05.
- **Gate 2 — Draft generation:** Authorized by owner; this file is a review draft, not final approval.
- **Gate 3 — Validation and resolution:** Audit completed; recommendations integrated as explicitly pending v0.2 selections. Validate feasibility, security, SLOC and submission mechanics before claiming release readiness.
- **Gate 4 — Final specification:** Requires explicit owner approval of v0.2 and demonstrable treatment of validation dependencies. Only then may this file be designated **FINAL**. Final approval of requirements does not falsely certify that release tests, isolation or competition submission have passed.

**End of provisional SPEC.md v0.2. No application code or implementation task artifacts are included. This document is NOT FINAL without owner approval.**
