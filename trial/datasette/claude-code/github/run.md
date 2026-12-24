# Datasette with Claude Code: the accepted pipeline in GitHub Actions, one pull request

Part of #10. The pipeline that was accepted as it was generated ([`record.md`](../record.md)) had run only on arm64, by hand. Here GitHub ran it once, for a pull request in a disposable private repository, on x86-64 and with no model. **It passed, and the evidence carries it: every mandatory check and all three results of the image are established for the merge commit that GitHub checked out.** [`result.json`](result.json) and [`CARD.md`](CARD.md) are the files from the artifact of the run, unchanged.

## The repository

- One private repository in the owner's account, made for this run. It is not linked here, because it will be deleted when the owner says so.
- It got two commits and no tag. The first is the pin `1b5acfa5` without anything under `.github/` and without history, as `main`. The second, on the branch, adds the accepted change.
- The second commit differs from the accepted revision `fc6ace37` only in the 16 files of Datasette under `.github/`, which were left out so that no automation of the project could start: 12 workflows, one action with its script, Dependabot's settings and the funding file. The generated workflow was the only one.
- GitHub Actions was switched off until `main` was there and its tree had been compared with the local one. The push of the branch started nothing. The pull request started one run, and the repository has had no other.

## The run

| | |
| --- | --- |
| Run | 51037399325, attempt 1, event `pull_request`, conclusion `success`, on 2026-12-22 |
| Base | `5d7c95a75cd8a4c5931f1b5487d1b9e75aab6638`, the snapshot of the pin |
| Head | `bec0455d955b86912eca6c3aee79fa42d0fd4583`, tree `b922b9c08ed1d02984df02c898bfa82624aa972c` |
| Checked out | `17d9d05b4f5ded7307c2c5a251ae7c4ba75d3578`, the merge of these two and no other parent, with the tree of the head. The log of the checkout and `result.json` name the same commit |
| Subject | `pull-request`, `refs/remotes/pull/1/merge`; Git confirmed that this ref points at the commit |
| Machine | `ubuntu-latest`, which was Ubuntu 26.04, image version 20261214.36.1; Python 3.14.11 |
| Time | 6 minutes and 46 seconds for the job, 6 minutes and 40 seconds of them for `ci/verify` |
| Kept | The step that writes the card into the summary succeeded; the page itself was not looked at. `ci-out/` is the artifact `esz-ci-out` of this run |

| Check | Mode | Outcome | Seconds here | Seconds in the first run |
| --- | --- | --- | --- | --- |
| Preparation | | exit 0 | 22 | 24 |
| Tests, `not serial` | mandatory | established: 5156 ran, 0 failed, 373 skipped | 342 | 49 |
| Tests, `serial` | mandatory | established: 41 ran, 0 failed | 8 | 5 |
| Ruff | advisory | established | 1 | under 1 |
| Image from the checkout, digest, smoke test | mandatory | all three established | 14 for the build | 12 |
| SBOM of the final image | advisory | established, names the same digest | 4 | 2 |

**The tests** are the same as in the first run, compared by name: 5529 and 41 cases, each with the same outcome. pytest again declared 161 more than it lists.

**The image** is `sha256:b855259506582b73c67d29791d424bcda7a2df28237f48489ecc9a5f932ddf42` for linux/amd64. `GET /` on port 8001 answered 200 with `Recently visited` at the third attempt, after 2 seconds.

## What stands out

- **One difference from the acceptance is on the card:** `.github/workflows/test.yml` is missing. The agent had read the preparation of the tests from that file, so it is a recorded input, and the snapshot left it out with the other workflows. It was expected, it is the only one, and by the contract it is told and fails nothing.
- **The `not serial` tests took seven times as long.** pytest started one worker here and four in the virtual machine (`-n auto`), and the times of the single tests add up to about twice as much. How much each of the two contributes was not measured. In Datasette's own CI the test step for Python 3.14 took 3 minutes and 28 seconds at the pin.
- **gcc stays a gap of the trigger.** The workflow does not set it up, as the proposal says. The machine of GitHub had it, and nothing in the pipeline makes sure of that.

## What this does not show

- One run of one event. The push of a tag and the push to the mainline ran on GitHub two days later: [`events.md`](events.md).
- That the pipeline fails there when it should. The control was a local run.
- Anything about a machine of another size or a later version of `ubuntu-latest`. The dependencies are not locked either.
- The run used the accepted change as it was, with the checker 0.1.0 and the agent's script for the counts, not the repaired checker 0.1.1.
