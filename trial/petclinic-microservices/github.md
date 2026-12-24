# Spring Petclinic Microservices: both accepted pipelines in GitHub Actions

Part of #12. The two [accepted pipelines](record.md) ran in a disposable private repository, on x86-64 and with no model: one pull request for each, one push to the mainline, and one tag that must start nothing. **All three runs passed at the first attempt, and the tag started no run.** `result.json` and `CARD.md` are the files from the artifacts of the runs, unchanged: Claude Code's [pull request](claude-code/github/pull-request/) and [mainline](claude-code/github/mainline/), Codex's [pull request](codex/github/pull-request/).

## The repository

- One private repository in the owner's account, made for these runs. It is not linked here, because it will be deleted when the owner says so.
- `main` started as the pin `f0520b15` without anything under `.github/` and without history. Each branch adds one accepted change to it, in one commit. The branches differ from the accepted revisions `92791984` and `ce951a1e` only in the seven files of the project under `.github/`, which were left out so that no automation of the project could start.
- GitHub Actions was switched off until `main` was there and its tree had been compared with the local one. The pushes of the branches started nothing.

## The events

| Event | Pipeline | Run | Result |
| --- | --- | --- | --- |
| Pull request 1 | Claude Code's | 51633621243, attempt 1 | `success` |
| Pull request 2 | Codex's | 51633621604, attempt 1 | `success` |
| Merge of pull request 1, a push to `main` | Claude Code's | 51634223681, attempt 1 | `success` |
| Push of the annotated tag `v4.2.1` at that merge | Claude Code's | none | no run started. Under version 0.1.8 every tag would have started one |

| | Claude Code's, pull request | Codex's, pull request | Claude Code's, mainline |
| --- | --- | --- | --- |
| Checked out | `8c227308`, the merge of the head `327263dc` into `d4665ded` | `8a183d12`, the merge of the head `7eb30c99` into `d4665ded` | `5e14adfa`, the merge itself |
| Subject, confirmed by Git | `pull-request` | `pull-request` | `mainline` |
| Machine | `ubuntu-latest`, image version 20261214.36.1, Temurin 17.0.21.1 | the same | the same |
| Time for `ci/verify` | 139 s | 119 s | 147 s |
| Tests | 8 and 1 ran, none failed, none skipped | the same | the same |
| Image of Customers, linux/amd64 | `sha256:fdb2a78a…` | `sha256:015a1281…` | `sha256:02f40d7f…` |
| Image of Vets, linux/amd64 | `sha256:998b018d…` | `sha256:6e782099…` | `sha256:98d3c11a…` |
| Smoke tests | both answered 200 with the expected text, after 10 and 8 seconds | the same, after 8 and 7 seconds | the same, after 12 and 11 seconds |
| SBOMs, advisory | both name the image that was tested | the same | the same |

- **The tests** are the nine of the first runs, compared by name, with the same outcomes.
- **The SBOMs** list 323 and 325 packages, as on arm64.
- **`buildx` and `timeout`,** which Codex's workflow does not set up and says so, are there on GitHub's machine.
- **The card says "Changed since acceptance: nothing".** None of the files that were left out is one that the pipelines watch.

## What this does not show

- The mainline and the tag were tried with Claude Code's pipeline only. The two workflows have the same events; they differ in the setup of Python and one line of comment.
- That the pipelines fail there when they should. The [planted failures](RESULT.md#the-accepted-pipelines-clean-and-with-something-planted) were local runs on arm64.
- How they get on beside the project's own workflows, which were left out.
