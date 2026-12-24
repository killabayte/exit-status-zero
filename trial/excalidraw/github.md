# Excalidraw: both accepted pipelines in GitHub Actions

The last part of #11. The pipelines that were accepted from [Claude Code](claude-code/record.md) and from [Codex](codex/record.md) had run only on arm64, by hand. Here GitHub ran each of them once, for a pull request in a disposable private repository, on x86-64 and with no model. **Both passed at the first attempt.** Every mandatory check, all three results of the image and the SBOM are established for the merge commit that GitHub checked out. `result.json`, `CARD.md` and `board.png` are the files from the artifacts of the runs, unchanged: [Claude Code](claude-code/github/), [Codex](codex/github/).

## The repository

- One private repository in the owner's account, made for these runs. It is not linked here, because it will be deleted when the owner says so.
- `master` is the pin `c2afe49b` without anything under `.github/` and without history. Each branch adds one accepted change to it, in one commit. The branches differ from the accepted revisions `8012e251` and `a3f2efcc` only in the 26 files of Excalidraw under `.github/`, which were left out so that no automation of the project could start.
- GitHub Actions was switched off until `master` was there and its tree had been compared with the local one. The pushes of the branches started nothing. Each pull request started one run, and there has been no other.
- **The card names two files as missing since the acceptance,** `lint.yml` and `test.yml` of the project. Both agents had recorded them as inputs, and the snapshot left them out. It was expected, and it fails nothing.

## The runs

| | Claude Code's pipeline | Codex's pipeline |
| --- | --- | --- |
| Run, attempt 1 of each | 51583137973, `pull_request`, `success` | 51583138279, `pull_request`, `success` |
| Head | `8b5d2fb8` | `97cf0899` |
| Checked out | `36b14a84`, the merge of the head into `c26457c4` | `f12af880`, the merge of the head into `c26457c4` |
| Machine | `ubuntu-latest`, image version 20261214.36.1, Node 22.24.0 | the same |
| Time for `ci/verify` | 15 minutes and 55 seconds | 13 minutes |
| Install, formatter, ESLint, type check | 32, 6, 103 and 29 s | 37, 5, 89 and 24 s |
| The full suite of tests | 633 s | 442 s |
| Build of the image | 112 s | 127 s |
| The board in a browser | established, 26 s ([the page](claude-code/github/board.png)) | established, 41 s ([the page](codex/github/board.png)) |
| Image, linux/amd64 | `sha256:6d465c22…` | `sha256:58db7531…` |

- **The tests.** Each run has the 3388 cases of upstream, 3340 passed and 48 skipped or marked as to do. The two runs agree case by case. Claude Code's card says 3320, because the checker 0.1.7 counted [20 tests too few](claude-code/first-run/run.md#our-checker-counts-20-tests-too-few).
- **The tests that failed [now and then](RESULT.md#tests-that-fail-now-and-then) on our machine did not fail here,** although the suite took two to four times as long as in the first runs. Two runs say little about how often it happens.
- **The time limit of the job is 60 minutes.** The longer run used 16 of them.

## What this does not show

- One run of one event for each pipeline.
- That the pipelines fail there when they should. The [planted failures](RESULT.md#the-accepted-pipeline-clean-and-with-something-planted) were local runs on arm64.
- How they get on beside the project's own workflows, which were left out.
- That the browser saw the image of the run. That was read from the logs on arm64 (#45), and was not looked at again here.
- Both pipelines are older than version 0.1.9, so a tag would start them. No tag was pushed.
