# Graveyard · MVP plan

**Status:** Draft for owner review  
**Basis:** Attached `SPEC (1).md` v0.2 and [Phase 4 research](https://chatgpt.com/library?file_id=libfile_eb9872c665888191af648947d1d1ec5b&account_id=personal). The plan assumes the research direction for estimating milestones. The owner still needs to approve the pending decisions and the next spec revision before implementation begins.

## MVP outcome

Run Graveyard locally, enter a public GitHub repository URL, and get a report tied to one commit. The dashboard shows Tombstones (inactive files), Ghosts (possibly unused functions), Bus-Factor Graves (historical contribution concentration), and Cobwebs (aging TODO/FIXME markers). It explains the score and coverage, offers an evidence explorer, and exports the same report as versioned JSON.

Git history analysis applies across eligible repository languages. The proposed Ghost scope covers a narrow subset of Python, JavaScript, and TypeScript. Other languages can still receive Git findings and, where applicable, explicitly experimental text marker scans. Keep the approved target of approximately **45–55% Python authored source lines**, including eligible tests.

## Gate 0 · Approve the baseline

| Decision group | Proposed starting point |
|---|---|
| Date and competition · PH4-01 | Decide whether December 4 is a personal demo target. Resolve the competition and submission provisions in the spec separately, using the verified findings in `RESEARCH.md`. |
| Architecture and acquisition · PH4-02/03/07 | FastAPI + React/TypeScript, Git CLI in a restricted worker, Fedora/Linux first. Decide which resource limits must be hard guarantees and how to handle unverified network caps. |
| Evidence and scoring · PH4-04/05/06 | Approve current-path Git semantics, marker last-touch rules, Ghost eligibility, category denominators, candidate weights and minimum coverage. |
| Acceptance and workflow · PH4-08/09 | Confirm the authored physical code-line counting rule and the owner review gates. |

Record the approved decisions with their IDs and update the canonical `SPEC.md` before handing the work to Codex. Carry the approved spec version or commit SHA into every later milestone.

## Milestones and exit evidence

| Milestone | Reviewable result | Exit evidence |
|---|---|---|
| **1. Repository acquisition and Git evidence** | A fixture scan pins a commit and reports file inactivity and contributor concentration. The proposed worker boundary is validated on the target OS before arbitrary public URL scanning is enabled. | Full, shallow, and empty-history cases produce accurate status and evidence; limits, timeout, cleanup and access boundaries behave as declared. Review AC-01–07 and the worker portion of AC-15. |
| **2. Ghosts, Cobwebs, scoring, and JSON** | An end-to-end fixture report demonstrates all four categories. The report can also explain unsupported languages, unknown marker ages, and missing or partial scores. | Positive and counterexample fixtures cover Python, JS and TS. Frozen inputs reproduce the report and score. An independent detector failure preserves usable findings. Review AC-08–12 and AC-14. |
| **3. Dashboard and local integration** | One themed dashboard accepts a URL and shows status, evidence and coverage, with search/filter and JSON download. The display and downloaded report agree. | Test the fixture flow in Firefox and Chromium, including keyboard navigation, partial/error states and inert repository text. Take an early authored SLOC measurement when the slice includes the backend, UI, analyzers and representative tests. Review AC-13, AC-15 and progress toward AC-16. |
| **4. Release validation** | A clean local setup reproduces the demo. A release record summarizes the proved limits, benchmark, supported scope and final Python percentage. | Re-run applicable acceptance checks from the approved spec, repeat the SLOC count on the release commit, and verify setup and export. Review AC-16/17 and remaining acceptance evidence. The owner decides whether to release. |

The research estimate is **12–18 focused developer-days** after the baseline decision, assuming one supported OS, one dashboard and no public hosting. Unproved worker isolation or hard limits can extend that estimate. If the date comes first, a local fixture demo can show verified functionality while the release record keeps remote acquisition and any other unmet criteria open.

## Review and handoff

1. **ChatGPT and ChatGPT Work:** Resolve scope questions and record the approved spec revision and decision IDs. The owner reviews any change to architecture, scoring, detector scope, or acceptance criteria.
2. **Codex CLI / VS Code:** Start each approved milestone from a known branch and SHA. Use the CLI for repository-level work and repeatable checks, and VS Code for focused inspection, debugging and diff review. Review the proposed scope before edits begin.
3. **Testing and Git/GitHub:** Review the diff, changed files, test commands and results against the acceptance IDs. Carry the branch and head SHA, verified behaviors, and open items into the next handoff. The owner reviews before merge or release.

**Next decision:** Review this plan alongside `RESEARCH.md` and approve or revise the Gate 0 choices. The resulting spec revision is the input for any later Codex implementation brief.
