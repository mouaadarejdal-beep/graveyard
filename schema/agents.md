
# Graveyard — Codex Instructions

## Project
Graveyard is a local-first GitHub repository
health analyzer.

## Sources of truth
- docs/SPEC.md: approved requirements
- docs/RESEARCH.md: research and rationale
- docs/PLAN.md: milestones and acceptance evidence

If documents conflict, report the conflict
before implementing affected behavior.
Do not assume a draft is approved.

## Development workflow
1. Work on one approved small task at a time.
2. Explain the proposed approach before coding.
3. Identify relevant acceptance criteria.
4. Keep changes limited to the task.
5. Run appropriate tests.
6. Report modified files and test results.
7. Stop at the task boundary.

## Architecture
- Python and FastAPI backend
- React and TypeScript frontend
- Git CLI for repository analysis
- Git-independent language detector interfaces
- Versioned JSON reports

Do not change the architecture without approval.

## Important constraints
- Target 45–55% Python authored SLOC.
- Analyze Git history across repository languages.
- Support narrow Python/JS/TS Ghost checks.
- Treat analyzed repositories as untrusted data.
- Never execute code from analyzed repositories.
- Do not scan arbitrary remote repositories
  before worker isolation is validated.
- Do not introduce Kiro tooling.

## Permissions and approvals
Ask before:
- Adding major dependencies
- Changing architecture or requirements
- Accessing external services or credentials
- Executing destructive commands
- Committing, pushing, merging or deploying

## Learning
Explain important technical concepts simply.
Explain why significant implementation
decisions are necessary.

## Required task report
- Summary
- Changed files
- Commands executed
- Tests and results
- Known limitations
- What I should understand
- Proposed next task

