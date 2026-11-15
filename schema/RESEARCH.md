# Graveyard · Phase 4 technical research

**15 November 2026 · Owner review pending**

## Executive summary

Use **FastAPI, React/TypeScript with Vite, and a restricted Git worker** for the local MVP. Keep job control, Git evidence, scoring and the JSON report in Python. Use Python's AST for Python Ghosts and a short-lived, syntax-only TypeScript compiler worker for JavaScript and TypeScript. Serve the built dashboard and API from the same loopback origin. This gives you control over the graveyard interface and a plausible route to 45–55% Python authored SLOC. The actual ratio depends on the code and tests.

Keep all four finding types, the explainable score and coverage, and JSON export. Start with Git history reachable from one pinned default-branch commit. If the full acquisition exceeds the budget, use a clearly labeled bounded scan only when the retry fits the same job budget. Withhold historical metrics when the sample cannot support them. In a local fixture, a depth-one clone attributed a 2020 TODO line to a 2025 boundary commit. Showing that attribution as the TODO's age would be misleading.

The two biggest release risks are **containing untrusted acquisition** and **making a score interpretable when coverage varies**. Choose one supported launch environment first. Fedora/Linux is the suggested first target, subject to proving worker isolation and resource enforcement on the actual machine. Record an explicit unsupported or partial result when a budget or detector prevents a check.

**Competition decision.** The official Kiroween rules require actual Kiro use. Your chosen ChatGPT and Codex workflow conflicts with that submission condition. Treat DEC-05, the Frankenstein category, and §16/A-02 as decisions to revisit explicitly. December 4 can remain a personal demo target if you choose. Competition status remains your decision. [Official rules][C1]

## Methodology and authority

- Read the attached `SPEC (1).md`, which identifies itself as **v0.2, owner final approval pending**. Its §17 serves as the decision register in this review. The attachment set contained no separate decision log.
- Treated DEC-01 through DEC-05 and the previously approved Frankenstein target as existing commitments. The new no-Kiro instruction governs this research and the recommended workflow. Proposed v0.2 requirements, thresholds, architecture and acceptance mechanics remain subject to approval. A recommendation below that changes the draft is called out explicitly.
- Checked primary documentation and official competition rules. **Documented** means the cited source establishes the capability. **Observed** means a small local probe reproduced the behavior. **Recommendation** means an engineering choice for Graveyard. **Assumption** means a planning input that needs confirmation or measurement.
- Ran one disposable two-commit Git probe with Git 2.52.0 and independently checked the score arithmetic. The probe used synthetic data and no public repository. Capability documentation and the probe supply evidence for the design. Performance, isolation, Ghost accuracy and the actual authored SLOC ratio still need validation.

## R1 · Repository acquisition and Git analysis

### Acquisition choices

| Option | Verified capability and trade-off | Fit |
|---|---|---|
| Git CLI from Python | Supports no-checkout clone, single-branch history, shallow history, object reads, diff and blame. The worker must bound processes and parse machine-oriented outputs. [Git clone][G1] · [Object reads][G4] · [Blame][G6] | **Recommended.** Explicit subprocess boundary and one reference implementation for history semantics. |
| GitPython | Python Repo/object interface and access to Git commands. Convenient, with Git still part of the deployment and a wrapper between application and command policy. [GitPython][G8] | Useful for trusted repository scripts. Little benefit here over a narrow command adapter. |
| pygit2 | libgit2 bindings expose object access, history traversal, diffs and blame. Native dependency and library-version behavior need validation. In-process use shares the caller's failure domain. [pygit2][G9] | Revisit if profiling identifies Git process overhead. Run it inside the worker if adopted. |
| Dulwich | Python implementation of Git formats and protocols, with an optional native acceleration path. Test fetch, shallow history, traversal and blame parity on the chosen release before relying on them. [Dulwich][G10] | Alternative when removing the system Git dependency is more valuable than using Git's CLI semantics. |
| GitHub REST or archive | REST can supply metadata. GitHub can return 404 for private resources, which limits anonymous diagnosis. An archive gives a snapshot, without the local commit graph needed for this design. [Repository metadata][G11] · [REST troubleshooting][G12] | Optional metadata preflight. An archive can serve a future snapshot-only mode. |
| Blobless partial clone | Filters can defer blobs and Git can fetch missing objects on demand. This adds network activity to phases that would otherwise be offline, including some blame reads. [Partial clone][G13] | Defer pending measured benefit and a policy for every later fetch. |

### Recommended acquisition contract

1. Accept a strictly parsed HTTPS GitHub repository URL. Rebuild it from validated owner and repository segments, with one interpretation of the optional trailing slash or `.git`. Reject credentials, port overrides, query, fragment, ambiguous encoding and unexpected path segments before interpreting the request as Git input. Use an explicit argument vector, fixed command options and a trusted executable. Classify anonymous private/not-found as **unavailable or nonpublic**, alongside distinguishable invalid URL, timeout, network/rate-limit and other Git errors. **FR-003/AC-02 clarification:** fixtures may emulate distinct internal causes, but the public UI cannot reliably tell an anonymous private repository from a nonexistent one. [Git configuration][G2] · [REST troubleshooting][G12]
2. Give every job a private nonprivileged worker and owned temporary directory. Use a fresh Git environment and controlled config, template, credentials, proxy and protocol settings. Disable redirects for the proposed MVP policy. A repository rename may require the user to resubmit its canonical address. Keep TLS validation on. Disable submodule recursion and avoid checkout entirely. Exclude symlink and submodule modes from source reads, skip LFS pointers with a coverage reason, and never resolve those references. Apply network policy at the worker boundary as well as URL validation. [Git clone][G1] · [Git configuration][G2] · [Tree listing][G3]
3. Fetch one default branch without tags and pin the acquired commit. Prefer the full ancestor graph of that commit within budget. Report completeness against that reachable graph. Other refs, deleted branches and history rewritten before the fetch fall outside this scope. After a size or time failure, allow at most one bounded-depth fallback, only if the same end-to-end deadline and applicable cumulative budget permit it. Start with a candidate depth of 500 for validation, with the actual boundary and traversed coverage reported. A depth is a graph limit, and elapsed history varies by repository. If a retry sees another head, the final report identifies the actually analyzed commit. A failed acquisition produces a structured diagnostic. [Git clone][G1] · [Shallow detection][G14]
4. Walk the pinned tree, inspect object sizes before reading eligible blobs, and cap cumulative bytes, object count and analyzer work. Use byte-safe machine output with NUL-delimited path fields where supported and an unambiguous display encoding for unusual filenames. Keep blob text and author names inert throughout the return path. Use a bounded number of jobs and a single deadline across acquisition and analysis. [Tree listing][G3] · [Object reads][G4]
5. On termination, stop the worker and descendants, reap them and remove only the owned run directory. Use a dedicated parent and ownership checks for any startup sweep of abandoned directories. Record cleanup failure without broad deletion or leaking host paths. If cancellation is hidden in the first UI, timeout and error cleanup still apply.

### Git evidence rules to approve

| Signal | Recommendation | Caveats and specification effect |
|---|---|---|
| Tombstones | Compare each available commit against its parents under an explicit merge rule. For MVP, skip ordinary merge commits as independent touches and traverse both parent histories. Count a distinct commit once per current path. Use committer time, fixed UTC reference, and strictly more than 365 elapsed days. Define “last” as the newest observed valid committer timestamp over eligible touches, with a deterministic SHA tie break. Record chosen commit, time, path and history extent. | This pins choices left open by FR-011/012. Path-based history resets at renames and can join unrelated reuse of a pathname, so report the scope as current path and stop at an observed re-addition where identity is clear. Merge-only conflict edits may be missed under the proposed merge policy. Non-ancestral chronology, rebases and implausible/future timestamps need an anomaly rule. Dates are Git metadata supplied by committers. [Git log][G5] · [Git diff-tree][G15] |
| Bus-Factor Graves | Reuse the same touch evidence. For each eligible path, divide the highest author count by distinct observed touching commits. Keep v0.2's threshold of at least 5 commits and share ≥80%; four of five flags, three of five does not. Use a documented exact author name/email normalization rule with no guessed alias merges. Keep bots in the denominator under that policy. Expose per-author counts, preferably with display names and report-local identifiers rather than raw email by default. | Squashes, bots, aliases, missing identities, pair work and shallow samples distort concentration. Skip scores for paths with unusable identity evidence. This measures observed contribution concentration, which is narrower than the CHAOSS contributor absence concept. [Git log][G5] · [CHAOSS contributor absence][M1] |
| Cobweb age | Group detected marker lines by file, then use bounded line blame against the pinned commit. Read committer time consistently with Tombstones and expose the attributed commit. Strictly more than 180 elapsed days flags. When blame reaches a shallow boundary, times out, or yields unusable metadata, age is unknown. A full-history root can be a legitimate attribution, even if blame uses a boundary marker for it. | A changed line can contain an older marker; movement/copy and whitespace policy also affect attribution. The observable is last attributable line change. Avoid expensive move/copy tracking in the first release and document the policy. [Git blame][G6] |
| Limited history | Compare visible history with shallow boundary information. Exclude presumed file touches that arise solely from treating a shallow boundary as an initial add. Keep legitimate observed changes, attach sample scope and qualify recent observations. If reliable evidence stops at the boundary, report unknown. | FR-015/AC-05/AC-09 need fixtures for true root versus shallow boundary, shallow histories with usable recent evidence, and merge or rename counterexamples. [Git blame][G6] · [Shallow detection][G14] |

**Observed in the local probe.** `--no-checkout` left the working file absent, while `ls-tree` still listed the tracked path. Reading its last commit returned distinct author and committer dates. Full blame gave the marker's 2020 committer date, and depth one gave the 2025 boundary date. Both runs emitted a blame boundary marker. Shallow state and boundary identity together are needed to interpret that marker.

### Limits and security guarantees

| Budget in FR-005 | Practical enforcement or decision |
|---|---|
| 120 s end-to-end and one scan | Monotonic deadline with cleanup time reserved, single active worker, bounded requests and process-tree termination. A timeout should still return a useful error. A browser timer supplies status only. |
| 512 MiB workspace | Use a supported filesystem quota or bounded isolated volume and verify behavior throughout fetch/pack writes. Polling can detect growth and stop work but allows overshoot. Make the environment restriction explicit if a hard quota is required. |
| 10,000 tracked files, 2 MiB per source file, 25 MiB per analyzer, 5 MiB aggregate captured output | Stream and count entries, reject or skip blobs by object size before decoding, cap total bytes and work items, and read process streams incrementally. Specify which cap stops the scan versus yields partial coverage. Buffers, decoded text, parser trees and final JSON add memory overhead. Define a bounded findings/report policy and disclose any result truncation. |
| CPU, memory and process count | A Fedora/Linux worker can use delegated cgroup v2 to bound CPU, memory and process count. Validate delegation and process-tree termination on the actual launch path. A cgroup controls resources; filesystem and network isolation require separate controls. [Linux cgroup v2][G16] |
| Network transfer | Neither commit depth nor GitHub's reported size is a hard wire-byte cap. A hard cap requires enforced accounting and cutoff at a controlled network boundary, with a precise definition of metered bytes. If that remains unavailable, approve documented best-effort acquisition and bounded time/workspace, or decline arbitrary scans in that environment. [Git clone][G1] · [Repository metadata][G11] |

A subprocess with a deadline is easy to launch and leaves it sharing the user account’s filesystem and network privileges. For Fedora, evaluate a rootless container or equivalent restricted worker with approved mounts, separate network policy and cgroup limits. A rootless container narrows access according to its actual configuration and still shares the host kernel. Prove the supported configuration before enabling arbitrary remote scans. [Podman run][G18] · [Linux cgroup v2][G16]

Even without a worktree, Git and parsers process untrusted bytes. Use supported, patched versions, low privilege, narrow writable and readable mounts, no user credentials or secrets, HTTPS egress confined to acquisition, and offline analyzer processes. Worker isolation and hostile-input handling need separate acceptance evidence. Binding the UI to loopback still leaves browser-origin concerns: use same-origin assets and API, enforce expected Host and Origin for job creation or a per-launch request token, reject unexpected cross-origin submission, and apply a request body cap. UI fields sourced from repositories are plain text, with no HTML injection path. Keep raw clone errors and full source out of normal logs. **A URL allowlist, timeout and temporary directory alone leave parser and Git failure risks.** [Git configuration][G2] · [OWASP CSRF][G17]

## R2 · Multi-language static analysis

Parsing converts text into a syntax tree. An unused-symbol check also needs to decide which references point to which definition. A same-name identifier might be a property, a shadowed local, or a type-only reference. Proving that an entity is never used may require analyzing imports, reflection, framework registration, generated code and runtime input. Graveyard's Ghosts should remain **suspected unused** candidates backed by a narrow rule.

| Approach | Verified capability | Decision for MVP |
|---|---|---|
| Python `ast` and `tokenize` | Syntax tree for declarations and names, token stream including comments. Parsing does not resolve all names and does not establish executability or runtime use. [AST][P1] · [Tokenizer][P2] | Use trusted Python runtime over eligible blobs. Pin supported grammar/version. Handle parse/encoding failures explicitly. |
| TypeScript compiler API | Parses JS/TS using source-file kinds. Compiler programs and the checker supply richer symbol information with a suitable host. [Compiler API][P3] | Use syntax-only, bounded app-owned Node worker. Supply explicit source kinds and parser options. No repository config, plugins, module resolution, project builds, imports of analyzed files, or dependency installs. |
| Tree-sitter | Builds concrete syntax trees across grammars, including error recovery. Symbol binding and eligibility logic remain detector work. [Tree-sitter][P4] | Candidate when adding more grammar-based detectors or removing Node is worthwhile. Pin each grammar and reject locally ambiguous recovered syntax for Ghost eligibility. |
| Ruff / Vulture | Ruff F841 finds unused local variables and targets a different symbol class. Vulture offers dead-code heuristics, confidence ranks and whitelists, with limitations around dynamic code. [Ruff][P5] · [Vulture][P6] | Useful reference checks on fixtures. Avoid making their default broader output the contract. |
| TypeScript `noUnusedLocals` / typescript-eslint | Existing unused-local diagnostics and JS/TS lexical checks with their own rule definitions. [TS option][P7] · [typescript-eslint][P8] | Compare outcomes on curated samples. Adopting a lint engine would require app-owned config, sandboxing, explicit eligibility semantics and fitting reports to its rule behavior. |

**Python Ghosts.** Consider top-level undecorated underscore-prefixed function definitions in supported `.py` files. Exclude dunder names, explicit exports, ambiguous redefinitions, and detectable reflection/registration contexts. For a first conservative check, let any plausible syntactic load of the function's name suppress a flag. Accept missed candidates when shadowing is ambiguous. Imported private functions, string registration and framework discovery across files can still make a flagged function live. Record detector ID, name, location, where the search occurred and the excluded constructs.

**JS/TS Ghosts.** Start with supported `.js/.mjs` and `.ts/.mts` using unambiguous ES module syntax, and top-level named function declarations with bodies. Skip declaration files, classic scripts/globals, JSX/TSX, CommonJS or mixed module idioms, detectable dynamic escape patterns and unsupported syntax. Suppress alias/re-export and default export cases conservatively. Only runtime reference contexts are eligible to suppress a flag under the proposed rule. When syntax or lexical binding remains ambiguous, skip or suppress. Document self-recursion handling consistently in both languages. A conservative MVP can count it as a reference, leaving some dead self-recursive functions unflagged. **FR-022/AC-08 clarification:** confirm the explicit module and file extension subset and what an eligible reference means. Compare against fixtures with shadowing, method/property names, shorthand values, type-only references and externally invoked functions.

| Repository language | Git findings | Ghost detector | TODO/FIXME detection |
|---|---|---|---|
| Python | Tombstones and contribution concentration when history is evaluable | Partial, narrow underscore-function heuristic | Comment tokens for supported files |
| JavaScript / TypeScript | Same Git checks | Partial, narrow ES-module function heuristic | Parser-guided comment spans if the implementation passes fixtures for strings, regexes and templates |
| Java, HTML, CSS, C/C++, other eligible languages | Same Git checks, with identical history semantics | Explicitly unsupported | Experimental literal text scan in eligible text, with a warning that strings and examples may match |
| Binary, oversized, generated, vendor or ambiguous inputs | Document the Git eligibility policy separately from source exclusions | Skip with a reason | Skip with a reason |

**Capability contract.** A registry maps language and source kind to a detector version, supported patterns, needs and limits. Input is already-vetted bytes and safe path metadata. Output includes rule ID, considered/evaluated/flagged counts, evidence locations, omissions and failure state. Keep experimental text matches visible. Exclude them from the scored cohort until marker precision is demonstrated or the owner explicitly chooses to include them. Adding Java or CSS later means adding a registered validator and its coverage accounting. The Git layer and core report identity stay independent of parser choices.

## R3 · Explainable Haunting Score

### Model comparison

| Model | Benefit | Limitation |
|---|---|---|
| Raw findings count | Easy to audit | Large repos score higher simply because they offer more opportunities. |
| Prevalence by assessed cohort, weighted mean | Bounded, explainable, reproducible with frozen counts and a formula version | Changes with cohort, history and detector choice; correlated categories can double-weight related symptoms. |
| Calibrated statistical model | Could eventually estimate a specific observed maintenance outcome | Needs labeled data, sampling and validation. The MVP has none. |

Recommend v0.2's weighted prevalence as a **policy-defined investigation index**. Use base weights 25% Tombstones, 30% Ghosts, 25% Bus-Factor Graves, 20% Cobwebs, subject to owner approval. These weights express prioritization. Neither the weights nor the resulting score have scientific calibration. Publish the version, raw signal counts, eligible/assessed counts, included categories, base weights, effective weights and component points. Score display can round to one decimal, while JSON retains a documented precision and uses unrounded inputs.

| Category | Numerator / assessed denominator |
|---|---|
| Tombstones | Flagged files / eligible files with usable last-touch evidence. Disclose assessed vs eligible counts and history boundary. |
| Ghosts | Flagged candidates / successfully enumerated symbols eligible under exactly the same check rules. Report per-language counts. Pooling gives more influence to languages with more eligible functions; document that choice. |
| Bus-Factor Graves | Flagged paths / eligible paths with ≥5 valid distinct touching commits and usable identities. Report coverage over all eligible paths and separate insufficient history. |
| Cobwebs | Files with ≥1 reliably aged marker above threshold / eligible files whose scored marker state is conclusive. A scanned file with no marker is conclusive. One verified old marker is conclusive positive even with another unknown marker. A file with known young markers and unresolved markers is inconclusive. Experimental scans are outside the recommended scored cohort. |

The Cobweb rule **clarifies and narrows §8.1/FR-024–025**. Its wording about “completed marker and attribution scans” and “only unknown-age markers” leaves mixed young/unknown files ambiguous. Define counted files and marker sightings separately. A zero measured denominator, unsupported detector or failed category yields unavailable. A measured nonzero denominator with no flags yields zero. Report a partial cohort only when its eligibility and omissions are visible.

**Proposed coverage policy for §8.2/AC-11.** Require at least two eligible categories, including Tombstones or Bus-Factor Graves, as drafted. To replace the subjective “sufficient” test for provisional MVP validation, propose an additional starting floor of **five assessed Git file scopes and at least 50% of the eligible Git file cohort** for each historical Git category that enters the score. This is a deliberately simple product policy and needs sensitivity testing on small fixtures. Complete small repositories can still show all four categories even when the headline score is unavailable. Withhold Git categories if history scope is unknown or touches cannot be reproduced. Known bounded history can qualify as provisional when the counted evidence excludes untrustworthy boundary inference. Retain the same base weights and renormalize only over eligible categories. Treat results as limited in comparability whenever a category is excluded, coverage is partial, history is bounded, or versions, settings or eligible language mix differ materially. Display the reason alongside the score.

| Worked case | Inputs and calculation | Output |
|---|---|---|
| All four categories | T 40/100 → 40; G 10/50 → 20; B 30/50 → 60; C 5/50 → 10. Weighted points 10 + 6 + 15 + 2. Assume Git coverage meets the approved rule. | **33.0 / 100** |
| Ghosts unsupported | Same T, B and C. Renormalize over the remaining weights with (10 + 15 + 2) / 0.70. Effective weights about 35.7%, 35.7%, 28.6%. | **38.6 / 100**, limited comparability. The higher score follows from the changed mix, with identical surviving counts. |
| Zero versus unavailable | Zero flagged of 10 assessed Tombstone files and 2/10 Cobweb files, with other categories unavailable and sufficient Git coverage. Compute (0.25 × 0 + 0.20 × 20) / 0.45. | **8.9 / 100**, limited comparability. If Tombstones also have no usable denominator, return `null`. |
| No historical eligibility | Ghosts = 20 and Cobwebs = 10, but T and B cannot be evaluated; the proposed gate requires T or B. | **`null`**, reason `insufficient_git_evidence`. |

Deterministic comparison requires resolved commit **and** evidence scope, shallow boundaries, tool/detector versions, settings, formula version and a frozen UTC reference time. Store these with sorted findings and stable raw path identity. A stable untouched library can have many Tombstones, a single-maintainer project can score high on concentration, and a conditional reference can hide or create apparent Ghosts. A headline score should support investigation inside a report. Cross-repository league tables need a much stronger comparability study.

## R4 · Architecture recommendation

| Architecture | Developer effort and maintainability | UI, testing and local release | Security boundary and Python share |
|---|---|---|---|
| **FastAPI + React/TypeScript + Vite** | Two toolchains and an API contract. Clear separation makes scoring easy to test and UI iteration independent of Git. Use a single dashboard, a small report model and only the state needed for one scan. | Greatest direct control over the themed explorer, accessibility, loading/error states and evidence details. FastAPI supports API tests and static file serving. Build the React frontend with Vite, then serve the static build alongside the API. Node is also needed at runtime for the proposed JS/TS engine. | Natural split between meaningful Python analysis and authored TS/UI code and tests. Worker isolation is still required. Most plausible fit of these options for the range, with no guaranteed percentage. [FastAPI static files][A1] · [FastAPI testing][A2] · [React][A3] · [Vite][A4] |
| Python + Streamlit | Fastest prototype for forms, tables and simple charts. Its script rerun and widget/session behavior make job lifecycle and progress state more deliberate as complexity grows. | Good for demonstrating the report model quickly. Deep customization and a polished evidence explorer may require extra component work. Preserve a separate worker and unique job identity across reruns. | Usually Python-heavy if the UI remains mostly standard Streamlit. A JS/TS analyzer alone may contribute too few authored lines. Framework internals and installed dependencies do not count. [Streamlit rerun][A5] · [Widget behavior][A6] |
| FastAPI + Jinja templates + small browser-side TypeScript | Fewer frontend abstractions, with one server-rendered flow. Polling, filtering or partial HTML updates still need a clear ownership model. | Lower upfront setup and strong HTML/CSS control. More manual interaction and state testing if the explorer grows. | Same worker boundary. Meaningful HTML/CSS/TS count under the proposed inventory, but the final balance is less predictable with a thin frontend. A credible fallback if React effort threatens the deadline and the measured ratio remains viable. [FastAPI templates][A7] |

### Proposed components and responsibilities

| Component | Responsibility and boundary |
|---|---|
| React dashboard | Validates basic input for usability, starts one scan, polls status, displays categories, evidence and coverage, and downloads the exact versioned JSON held by the API. Filters do not alter the score. |
| FastAPI API and job controller | Binds to loopback, enforces request policy and authoritative URL validation, starts one worker, tracks status and stores the current report in memory. A restart clears ephemeral results. A second request receives a clear busy response. |
| Acquisition and Git evidence worker | Owns temporary paths, remote fetch, pinned tree inspection, metadata extraction, wall and I/O accounting, and cleanup. Network access is limited to the acquisition phase under the supported policy. |
| Detector adapters | Python checks AST and comment tokens. A bounded trusted Node subprocess receives vetted JS/TS bytes and returns structured results. Experimental text marker scan is separately labeled. Detector outputs are validated and cannot trigger remote reads. |
| Findings and report layer | Normalizes evidence and capability status. Use separate fields for support level, execution result, observation certainty and job status. Build the score from the same report counts presented in the UI. Validate and sort JSON. |
| Report schema | Proposed application schema version 1.0, separate from formula/detector versions and from the JSON Schema dialect. Keep inputs, scope, SHA, findings and typed scores in one report. Include a reversible encoded raw path identity for unusual filenames and deterministic ordering. Define IDs as stable per pinned input; cross-commit tracking is outside this design. [JSON Schema 2020-12][A9] |

```mermaid
flowchart TD
    UI["Loopback dashboard"] --> API["API and job controller"]
    API --> GIT["Restricted acquisition and Git worker"]
    GIT --> DET["Offline source detectors"]
    GIT --> REPORT["Findings, coverage and score"]
    DET --> REPORT
    REPORT --> OUT["Versioned JSON report"]
    OUT --> UI
```

The split is logical. Run one local application with worker subprocesses. A long scan stays outside the web request lifecycle. Keep one in-memory job/report, with no persistent database or public hosting dependency. Map expected Git, detector and budget failures to structured diagnostics. Capture independent detector failures as partial results. Static assets and API share an origin in normal use. Keep launch instructions and supply a reproducible local fixture for demo and verification.

### Measuring 45–55% Python authored SLOC

Use the **code-line** field of one pinned `scc` release on a version-controlled inventory or documented inclusion rule for the same commit. Count authored backend, frontend, analyzer, test and other eligible code, including meaningful HTML/CSS. Document treatment of mixed-language files, comments, build scripts/configuration and authored fixtures. Exclude generated, third-party, vendor, build, lock and documentation artifacts as in NFR-LANG-01. Apply the same rules to Python and non-Python. Publish the selected counter version, invocation, code-line totals and inventory with the release. [scc][A8]

`Python share = Python code lines / total eligible code lines`.

With 1,000 Python code lines, an eligible non-Python count of **819–1,222** puts the result inside the interval. At 800 non-Python lines the result is 55.6%; at 1,200 it is 45.5%. Those are arithmetic illustrations, with no forecast of project size. **NFR-LANG-01 conflict to resolve:** the draft says “logical/source lines” but the selected counter reports physical code lines under tool-defined rules. Approve physical authored code lines explicitly. Measure after a representative end-to-end slice and again before release. If useful code ends outside the band, review the architecture or request a scope decision. Preserve legitimate code and tests regardless of language.

## R5 · Owner-controlled AI development workflow

Use one committed approved `SPEC.md` as the requirements authority once the owner approves a revision. A decision log records decision ID, affected requirement IDs, options, approval date, rationale and commit SHA. The progress record tracks each future milestone's state, verification evidence and commit or PR. The repository contains canonical decisions. Conversations can explain decisions and handoffs using references to the corresponding files and SHAs.

| Stage | Input | Responsibilities | Expected output | Validation criteria | Approval gate | Handoff |
|---|---|---|---|---|---|---|
| ChatGPT | Idea, current spec, questions, known constraints | Clarify goals and explain options in plain language. Ask the owner about consequential ambiguity. | Proposed requirement wording and decisions to consider | Statements map to owner intent and preserve approved DEC items | Owner approves or revises each scope change | Exact spec revision, questions and approved decisions to Work |
| ChatGPT Work | Attached specification, decision log and primary sources | Research and compare designs. Separate fact, test result, recommendation and assumption. | This report, architecture, decision matrix and validation criteria | Claims trace to sources and known evidence. Conflicts and unknowns are visible | **Current stop.** Owner reviews this research and agrees how to resolve changes before implementation planning | Approved IDs, revised spec version and the research used for each choice |
| Codex CLI / VS Code | Approved spec SHA, milestone brief and acceptance IDs, branch/worktree, known commands and allowed paths | CLI inspects the repository, proposes a plan and runs approved repo-level operations. VS Code supports focused editing and debugging with editor context and manual diff inspection. Use one active writer per branch/worktree. | Reviewable patch, changed files, test output and unresolved findings | Patch stays in scope, follows the approved design, and has a reproducible verification command or procedure | First approve the plan or scope. Pause for architectural changes, new dependencies, required network/elevation or edits beyond scope | Branch name, base/head SHA, diff and verification evidence |
| Testing | Branch and approved acceptance rules | Run targeted checks, then wider checks and manual browser/fixture review. Reproduce bugs, inspect causes, retest and preserve prior passing behavior. | Pass/fail/skipped list with commands, tool versions and environment | Acceptance IDs map to real evidence; failures and skips are explicit | Owner reviews unmet criteria and explicitly decides any deferral | Reviewed test summary and known limitations into PR |
| Git/GitHub | Verified patch and provenance | Use small commits and a PR against the intended branch; preserve change and review history. Review `git status`, `git diff`, staged diff and base-to-head diff. | Reviewable commits and PR with scope, decisions and tests | Review unexpected files, dependencies, lock changes and changed behavior. Check there are no secrets or unrelated edits | Explicit owner authorization for merge and any publication. A solo project can use a recorded self-review | Approved SHA and release checklist |
| Delivery | Approved SHA, clean install instructions, benchmark evidence, authored SLOC record | Reproduce a local install and demo scan. Verify the export and supported platform, browser and limits. | Local release instructions, demo and evidence record | A fresh setup can reach a valid report and can understand partial/error behavior | Owner approves the release and any separate public submission | Release SHA/tag and user-facing instructions |

**Persistent instructions.** Once planning is authorized, consider a concise root `AGENTS.md` that points to the approved `SPEC.md`, identifies prerequisite checks and test commands, and states which changes require owner approval. Include no secret data. Review any nested instruction files and overrides that apply to the working directory. Codex discovers instructions by scope and closer instructions can refine broader ones. Treat `AGENTS.md` as guidance, alongside real permission settings and Git review. Use only Graveyard's own development workspace as the agent work context. Third-party repositories scanned by Graveyard are data, including any instructions they contain. [OpenAI AGENTS.md][W1]

**Permissions.** Start repo investigation with read-only access. When implementation is authorized, use workspace-bounded writing with reviewable escalations and keep network access off unless a scoped action needs it. Codex sandbox mode controls access and approval policy controls when actions may require approval. Check the installed environment's options. Review the command, working directory and reason before granting escalation. Keep credentials outside prompts and logs. Do not authorize pushes, merges, publishing or destructive commands by default. [Codex permissions][W2]

**Planning and debugging.** Before editing, verify the branch, clean/dirty state and approved spec revision. A proposed milestone brief should identify the outcome, relevant acceptance IDs, intended files/boundaries and verification steps. Make each future change small enough to test and review on its own. Use the CLI for reproducible checks and VS Code for focused inspection, breakpoints with appropriate trusted tooling, and review. If an assistant proposes a new framework, changed detector scope, scoring changes or altered acceptance rules, record it as a proposal and route it back to the owner. After approval, update the canonical spec before implementing that change. [Codex CLI][W3] · [Codex IDE][W4] · [GitHub reviews][W5]

**Handoff.** Use a compact handoff with project or repository, branch/base/head SHA, approved spec version, decision and acceptance IDs, scope, recent diff, verified commands/results, known failures and the exact pending owner decision. Explicitly make the files available to the receiving session. Verify the receiving session has the intended branch and files before it acts. ChatGPT Work provides a reviewable artifact; the handoff is a workflow you control across surfaces. [ChatGPT Work][W6]

## R6 · Feasibility and smallest credible MVP

| Essential MVP | Deferred or optional, subject to approval |
|---|---|
| One public GitHub URL at a time in the supported local launch environment, pinned default-branch commit and honest history coverage | All refs, private or authenticated scans, other hosting providers, persistent scan history and public deployment |
| Language-independent Git evidence, Tombstones, file-level Bus-Factor Graves | Directory ownership, true staffing bus factor, rename/copy tracking across file lifetimes |
| Narrow Python, JavaScript and TypeScript Ghosts with explicit unsupported and error states | Cross-file symbols, JSX/TSX coverage, framework-specific registration and other-language Ghost detectors |
| TODO/FIXME search, bounded age lookup, unknown-age state | Marker birth reconstruction, broad comment accuracy across other languages |
| Versioned, coverage-qualified Haunting Score and JSON report | Ranking across repositories, empirical score calibration, PDF/CSV |
| Graveyard-themed dashboard with four categories, search/filter, evidence, status, coverage, JSON download and accessible core controls | Decorative animations, multi-page exploration, multiple concurrent jobs, and cancel control. Timeout/process cleanup remains essential. |
| Negative/security fixtures, deterministic example scans, repeatable setup and disclosure of measured limits | Additional OS support and resource claims beyond what has been tested |

Keep a demo fixture with distinct outcomes across all four categories and a second fixture that demonstrates uncertainty. The hero view can show a score or reason for its absence at the top, followed by four category controls and one reusable evidence table. Treat the themed visuals as part of navigation and identification. Keyboard access, visible focus, text contrast and textual status cues belong in the core flow. [WCAG 2.2][A10]

| Risk | Impact and release implication |
|---|---|
| Git/worker containment and resource limits | **Critical.** A valid URL does not make remote content safe. Release arbitrary scans only on a launch path that passes the approved isolation and cleanup boundary. |
| Shallow/merge/rename semantics and blame cost | **High.** Strongly affect age, concentration and score. Narrow path semantics and a cap on blame work protect interpretability and response time. |
| Ghost quality across three language labels | **High.** Existing parser capability leaves project-specific rule correctness unproven. Freeze conservative rule semantics and test positives and counterexamples. |
| Python ratio, browser polish and setup | **High.** Real measured code and tests determine the ratio. Installation and mobile-width layout can consume time late in development. |
| Competition eligibility | **Blocking for the published competition path** under the no-Kiro decision. Separate that from the product release and demo target. [Official rules][C1] |

**Planning estimate.** For one developer using AI assistance and learning the stack, allow **12–18 focused developer-days** for the scoped local release under the assumptions of one OS, one dashboard and no public hosting. Approximate effort is 3–5 days for Git and supported worker controls, 3–4 for detectors, reporting and score, 3–4 for dashboard/API integration, and 3–5 for validation, setup and rework. This is an engineering estimate. Unproven hard network/disk containment or scope expansion can exceed it. December 4 is 19 calendar days after November 15. A polished local demo by then is plausible with consistent availability, narrow detector coverage and early confirmation of the worker environment. Full release acceptance remains uncertain, especially in part-time study hours. Keep unresolved criteria visible if a demo occurs before release.

### Published competition constraints and conflicts

The official rules list the submission deadline as **December 4, 2026 at 5:00 p.m. Eastern (2:00 p.m. Pacific; 22:00 UTC)** and the submission period beginning October 30. The Frankenstein category calls for meaningful integration of technologies. The rules also include actual Kiro use, a root `/.kiro` directory in the submitted repository, a write-up about that use, a functional application URL with any necessary test-access details, a public licensed GitHub repository, a public YouTube demonstration described as under three minutes, and new-project constraints. The rules permit standard libraries/frameworks/starter templates and require disclosure of other incorporated pre-existing code or work. Submitted work must be built during the submission period. A local installer is useful for Graveyard, but acceptance of an installer in place of the required functional application URL is unverified. Do not spend scope on public hosting unless you separately choose that outcome. DEC-05, the previously approved category, A-02 and §16 need an explicit owner disposition. [Official rules][C1] · [Event page][C2]

## Decision matrix

All recommendations in this table are pending. The references in the first column connect to the attached specification. “Critical” can block a safe or eligible release, “high” can change scope or results, and “medium” primarily affects repeatability or delivery quality.

| Decision ID / spec mapping | Options considered | Recommended option | Supporting evidence | Consequences | Severity if unresolved | Owner approval required |
|---|---|---|---|---|---|---|
| PH4-01 · DEC-05, §16, A-02 | Keep published competition submission path; retain Dec 4 as an internal demo target; rebaseline schedule | Keep the no-Kiro workflow. Decide separately whether Dec 4 remains the local demo date, and record disposition of competition-specific commitments. | [Official rules][C1] | Resolves inconsistency among calendar, demo, judging and public delivery expectations. | Critical for competition | Yes, scope and target |
| PH4-02 · FR-002–003, R-08 | Git CLI, GitPython, pygit2, Dulwich, GitHub REST/archive; full, shallow, or blobless | Git CLI, no worktree, full single-branch history within caps and at most one bounded fallback. Reject redirects. Group anonymous private/not-found. | [Clone][G1] · [Git config][G2] · [GitHub errors][G12] · [Partial clone][G13] | Bounded evidence contract, system Git dependency, renamed repository URL may require resubmission. Approve history fallback rules after measurements. | High | Yes, acquisition policy |
| PH4-03 · R-07, A-03, AC-03/04/15 | Broad local platform support, one validated Linux environment, reject unsafe targets | One validated Fedora/Linux launch path first, process and filesystem separation, hard caps only where demonstrated, explicit best-effort or restriction for wire bytes as approved. | [cgroup v2][G16] · [Git configuration][G2] | Safer supported boundary and smaller test matrix. Unsupported environments require a clear diagnostic or documented restriction. | Critical | Yes, launch scope and resource guarantees |
| PH4-04 · R-01/R-02/R-04 | Path history vs rename/copy, author vs committer clock, concentration by commits vs churn, last-touch vs marker birth | Current-path non-merge touch evidence, fixed UTC reference and committer time; >365 days, ≥5 commits and ≥80%, >180-day marker line proxy with unknown boundaries. | [Git log][G5] · [Diff][G15] · [Blame][G6] · local probe | Repeatable observations; disclose merge-only, path reuse, attribution and identity limitations. | High | Yes, historical semantics and thresholds |
| PH4-05 · R-03, FR-020–025 | Python AST/TS API, Tree-sitter, broader lint engines | AST and syntax-only TypeScript compiler API. Narrow private Python and JS/TS ES-module functions. Experimental text markers where needed. | [AST][P1] · [TS compiler API][P3] · [Tree-sitter][P4] | Lower false-positive exposure and explicit skips; runtime Node dependency. | High | Yes, detector contract |
| PH4-06 · DEC-04, R-05/R-06, AC-11 | Raw counts, weighted prevalence, calibrated model | Weighted prevalence at 25/30/25/20 with explicit denominator rules, coverage floors, partial renormalization and null gates. Keep experimental text matches outside scored cohort. | [R3 examples](#r3--explainable-haunting-score) · [Blame][G6] | Reproducible but sensitive to evidence mix. More repositories receive an explained null or provisional score. | High | Yes, score policy |
| PH4-07 · A-01, R-09/R-10, A-05 | FastAPI + React, Streamlit, FastAPI templates | FastAPI + React/TS and single loopback dashboard with versioned JSON and isolated worker. | [FastAPI][A1] · [React][A3] · [Streamlit][A5] · [Templates][A7] | More UI control and two toolchains. Keep one stateful job and limited runtime dependencies. | High | Yes, application architecture |
| PH4-08 · DEC-02, A-04, AC-16 | Physical code-line count, logical statements, GitHub language bytes | Pin `scc`, measure authored physical code lines with tests and a documented inventory. Preserve the 45–55% release range. | [scc][A8] · [R4 measurement](#measuring-4555-python-authored-sloc) | Actual ratio is measurable and reviewable. A ratio miss needs a decision, with legitimate tests and features preserved. | High | Yes, measurement definition and tool pin |
| PH4-09 · release criteria and workflow | Conversation-only changes, owner-controlled repo workflow, automated publication | Commit approval decisions and conduct scoped Codex work with reviewed plans, test evidence, diffs and Git release gates. | [Codex approvals][W2] · [GitHub review][W5] | Reproducible handoffs and clear architecture authority. Tool setup belongs to a later approved phase. | Medium | Yes, owner adopts the workflow |

## Research validation checklist

The evidence below distinguishes tool capability, local observations and future experiments. The experiments define proof needed for the architecture and scope decision. They are not scheduled work items.

| Claim or requirement | Research status | Experiment or evidence still needed |
|---|---|---|
| Git can fetch without checkout, inspect a pinned tree, report shallow state and read line provenance. FR-008/010/015, AC-05/09 | **Documented and observed** on a synthetic Git 2.52.0 fixture. Full and shallow blame gave different dates; both emitted a boundary marker. | Use a frozen fixture set for empty/no-head, branch move, genuine root, shallow boundary, merges, renames, delete/re-add, unusual filenames and contributor/date cases. Verify thresholds at the exact boundaries. |
| Public HTTPS GitHub restrictions, no project execution, cleanup and resource enforcement. AC-01–04/15 | **Documented primitives. Integration unverified.** No remote fetch, containment check or filesystem/network limit test was performed. | On the supported OS, verify URL and redirects, anonymous failure classes, sanitized environment, absence of credential access and project execution, read/write/egress limits, symlink/submodule/LFS handling, CPU/memory/disk and output limits, process-tree termination, owned-path cleanup and inert UI rendering. Validate claimed network bytes at the chosen enforcement point, or label them best-effort. |
| Python/JS/TS syntax parsing and separation from unused-symbol proof. AC-08/09 | **Documented. Detector behavior unverified.** No detector code ran. | Compare curated positives and counterexamples, including exports, shadowing, aliases, type-only TS uses, dynamic use, grammar mismatch and JS comments vs strings/templates/regex. Verify unsupported languages retain Git results. |
| Score arithmetic and missing categories. AC-11 | **Calculated and cross-checked** for full and missing-Ghost examples. Score validity as a risk predictor is undemonstrated. | Independently recalculate frozen fixtures including zero/null, coverage-floor edges, mixed Cobweb attribution and depth changes. Measure sensitivity to weight and eligibility choices. |
| Deterministic versioned report and independent partials. AC-10/12/14 | **Design proposed. No schema validation yet.** | Compare identical runs after excluding allowed run metadata. Validate types, precision, IDs, ordering and encoded path identity. Force one isolated detector failure and verify other categories survive. |
| Framework and dashboard feasibility. AC-13 | **Documented framework primitives. UI unverified.** | Validate clean local startup, loopback origin and request checks, status/error/partial flow, search and filters, exact JSON download, keyboard operation, focus, contrast and Chromium/Firefox. |
| 45–55% Python authored source lines. AC-16 | **Counter capability verified. Percentage unmeasured.** | Approve the inventory and fixed tool release. Measure a representative vertical slice, then repeat on the release commit. |
| Performance, time estimate and setup. NFR-PERF-01, AC-17 | **Judgment only.** Git probe timing has no benchmark value. | Measure documented local reference machine with the spec's ≤100-file/≤100-commit fixture, target ≤30 s excluding network, plus bounded small/medium remote scans. Check wall time, memory, disk and blame cutoff. Have a fresh setup follow the instructions. |
| Official workflow and competition conditions | **Documented.** Current official docs describe CLI, IDE, instruction scoping and permissions. Published rules conflict with the no-Kiro choice. | Verify actual Codex permission controls on the owner's installed client when configuration is authorized. Confirm competition disposition and any release/demo date separately. |

## Open questions for owner approval

1. **Competition and date · PH4-01.** Should December 4 remain your internal demo target, or should the project get a new target? Explicitly resolve DEC-05, the category and judge/public-submission requirements in the next spec revision.
2. **Architecture and supported environment · PH4-02/03/07.** Approve FastAPI + React/TS, Git CLI with bounded default-branch evidence, and Fedora/Linux first. Decide whether a documented best-effort network cap is acceptable if hard disk, deadline and process containment are proven. If a hard network cap is mandatory, keep the release of arbitrary scans conditional on its proof.
3. **Evidence and detector scope · PH4-04/05.** Approve the path, timestamp, shallow-boundary and concentration semantics, plus the narrow Python and JS/TS Ghost rules. Confirm the experimental marker policy.
4. **Score · PH4-06.** Approve or adjust the weights, minimum coverage, mixed-marker denominator and provisional/null behavior.
5. **Acceptance and workflow · PH4-08/09.** Confirm physical authored code lines with the 45–55% range and the owner-reviewed handoffs. Pin the counter release and validate the launch environment before claiming the relevant gates have passed.

**Approval gate.** This report is ready for review. Implementation planning begins only after your decision on the scope and pending recommendations.

## Primary sources

[Git and worker controls](#r1--repository-acquisition-and-git-analysis) · [Source analysis](#r2--multi-language-static-analysis) · [Frameworks](#r4--architecture-recommendation) · [OpenAI and GitHub](#r5--owner-controlled-ai-development-workflow)

[G1]: https://git-scm.com/docs/git-clone
[G2]: https://git-scm.com/docs/git-config
[G3]: https://git-scm.com/docs/git-ls-tree
[G4]: https://git-scm.com/docs/git-cat-file
[G5]: https://git-scm.com/docs/git-log
[G6]: https://git-scm.com/docs/git-blame
[G8]: https://gitpython.readthedocs.io/en/stable/tutorial.html
[G9]: https://www.pygit2.org/repository.html
[G10]: https://www.dulwich.io/
[G11]: https://docs.github.com/en/rest/repos/repos#get-a-repository
[G12]: https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api#404-not-found-for-an-existing-resource
[G13]: https://git-scm.com/docs/partial-clone
[G14]: https://git-scm.com/docs/git-rev-parse
[G15]: https://git-scm.com/docs/git-diff-tree
[G16]: https://docs.kernel.org/admin-guide/cgroup-v2.html
[G17]: https://community.owasp.org/attacks/csrf
[G18]: https://docs.podman.io/en/stable/markdown/podman-run.1.html
[P1]: https://docs.python.org/3/library/ast.html
[P2]: https://docs.python.org/3/library/tokenize.html
[P3]: https://github.com/microsoft/TypeScript/wiki/Using-the-Compiler-API
[P4]: https://tree-sitter.github.io/tree-sitter/
[P5]: https://docs.astral.sh/ruff/rules/unused-variable/
[P6]: https://github.com/jendrikseipp/vulture
[P7]: https://www.typescriptlang.org/tsconfig/noUnusedLocals.html
[P8]: https://typescript-eslint.io/rules/no-unused-vars/
[M1]: https://www.chaoss.community/kb/metric-contributor-absence-factor/
[A1]: https://fastapi.tiangolo.com/tutorial/static-files/
[A2]: https://fastapi.tiangolo.com/tutorial/testing/
[A3]: https://react.dev/learn
[A4]: https://vite.dev/guide/
[A5]: https://docs.streamlit.io/develop/api-reference/execution-flow/st.rerun
[A6]: https://docs.streamlit.io/develop/concepts/architecture/widget-behavior
[A7]: https://fastapi.tiangolo.com/advanced/templates/
[A8]: https://github.com/boyter/scc
[A9]: https://json-schema.org/draft/2020-12/
[A10]: https://www.w3.org/TR/WCAG22/
[W1]: https://learn.chatgpt.com/docs/agent-configuration/agents-md
[W2]: https://learn.chatgpt.com/docs/agent-approvals-security
[W3]: https://learn.chatgpt.com/docs/codex/cli
[W4]: https://learn.chatgpt.com/docs/codex/ide
[W5]: https://docs.github.com/en/pull-requests/reference/pull-request-reviews
[W6]: https://learn.chatgpt.com/docs/get-started-with-work
[C1]: https://kiroween.devpost.com/rules
[C2]: https://kiroween.devpost.com/
