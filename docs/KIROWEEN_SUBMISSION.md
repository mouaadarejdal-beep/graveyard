# Graveyard at Kiroween 2026

The [official rules](https://kiroween.devpost.com/rules) give a deadline of **December 4, 2026 at 22:00 UTC**, also **22:00 in Casablanca**.

## Submission status

| Requirement | Status |
|---|---|
| New project built in the submission window | Available Git history starts November 15, after the October 30 opening. Confirm when work began and disclose any incorporated pre-existing work outside standard frameworks, libraries, or templates. |
| Working application URL | The static showcase is ready to host from `frontend/dist-showcase`. Use a public URL for the actual interactive demo. The local FastAPI edition supports live analysis. |
| Public GitHub repository with complete source, assets, setup, and detectable license | The checkout includes source, instructions and an MIT license. Verify that the [public repository](https://github.com/mouaadarejdal-beep/graveyard) shows the intended revision and displays its license. |
| Substantive use of Kiro, root `.kiro/` evidence, and a Kiro usage write-up | Open. This checkout documents a no-Kiro development workflow and has no root `.kiro/`. Use actual project work done with Kiro and preserve the original artifacts. Judges determine whether the use is sufficient. |
| Demo video | Publish the walkthrough on YouTube with **Public** visibility and supply its link. Keep it under three minutes and use only materials you have permission to publish. |
| Category and project description | The project spec chose **Frankenstein**. **Costume Contest** is a recommended alternative because the cemetery design drives how users explore the evidence. Confirm your choice in Devpost. |

Confirm personal and team eligibility in the official rules and complete the required Devpost fields. The showcase needs no account. The hosted demo presents precomputed evidence and the local installation provides live scans, so describe both explicitly.

## Project description

When you inherit a codebase, the directory tree tells you where files live. It takes more work to see which files have been untouched for years and where the commit history runs out.

Graveyard maps a repository’s tracked files as a cemetery. Chapels open directories and headstones open file records. A copper marker points to a Tombstone, a file with a last observed change older than the configured inactivity threshold. Open a finding to inspect its evidence at a pinned commit. The coverage panel shows which checks ran, which scopes were skipped, and where Git history was incomplete.

The interactive showcase includes two analyzer-generated reports from the same synthetic repository. Compare a full history and a shallow history, inspect historical contributor counts, and download either report as JSON. The local edition runs the supplied fixtures live and supports opt-in public GitHub analysis on the documented Fedora setup. Ghosts, Cobwebs, Bus-Factor classifications, and the aggregate Haunting Score are unimplemented.

## Demo walkthrough

- **0:00–0:15** · Introduce the maintenance problem and open the mixed-language case.
- **0:15–0:50** · Walk through the `archive/` chapel and open `old.py`. Show the finding’s last observed commit, threshold, and the JSON download.
- **0:50–1:20** · Return to Case files and open Incomplete history. Compare the number of files dated against the previous case, then use the coverage panel to explain what a shallow clone hides.
- **1:20–1:40** · Show the local version or its launch instructions. Identify the showcase as a saved-report demo and explain how a judge can reproduce the live fixture scans.
- **1:40–2:10** · Describe the actual Kiro workflow, if verified. Show the real artifacts and the concrete product change or validation they enabled.

## Kiro write-up prompts

Record which Kiro product and features you used, the actual development task, the repo artifacts that show it, and how you checked the resulting behavior. Include any limitations or manual corrections you encountered. Match the claims to the evidence that will be present on the public branch.
