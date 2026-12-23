# Spring Petclinic with Claude Code: the accepted pipeline in GitHub Actions, one pull request

Part of #9. The pipeline that was accepted without an edit ([`record.md`](../record.md)) had run only on arm64, by hand. Here GitHub ran it once, for a pull request in a disposable private repository, on x86-64 and with no model. **It passed at the first attempt: every mandatory check and all three results of the image are established for the merge commit that GitHub checked out.** [`result.json`](result.json) and [`CARD.md`](CARD.md) are the files from the artifact of the run, unchanged.

## The repository

- One private repository in the owner's account, made for this run with the owner's consent. It is not linked here, because it will be deleted when the owner says so.
- It got two commits and no tag. The first is the pin `3be767b4` without anything under `.github/` and without history, as `main`. The second, on the branch, adds the accepted change.
- The second commit differs from the accepted revision `126f2ef8` only in the four files of Petclinic under `.github/`, which were left out so that no automation of the project could start: its workflows for Maven, Gradle and Kubernetes, and the settings of the sign-off check. The generated workflow was the only one. None of the four is a file that the pipeline watches, so the card says "Changed since acceptance: nothing".
- GitHub Actions was switched off until `main` was there and its tree had been compared with the local one. The push of the branch started nothing. The pull request started one run, and the repository has had no other.

## The run

| | |
| --- | --- |
| Run | 51389773041, attempt 1, event `pull_request`, conclusion `success`, on 2026-12-23 |
| Base | `8adb770e8d0f2178cda4328d4dc3ec5874139e5c`, the snapshot of the pin |
| Head | `7b902d9a154a82eeac8ed624425729e635260237`, tree `2821b95cbf6a65e9dc4f7ab472be19ec84fed76d` |
| Checked out | `d1c97710c8004e5c447a77bb50d292c40f081ba0`, the merge of these two and no other parent, with the tree of the head. The log of the checkout and `result.json` name the same commit |
| Subject | `pull-request`, `refs/remotes/pull/1/merge`; Git confirmed that this ref points at the commit |
| Machine | `ubuntu-latest`, which was Ubuntu 26.04.1, image version 20261214.36.1; Temurin 17.0.21.1, Python 3.12.16; Docker's platform `linux/amd64` |
| Time | 4 minutes and 38 seconds for the job, 4 minutes and 32 seconds of them for `ci/verify` |
| Kept | The step that writes the card into the summary succeeded; the page itself was not looked at. `ci-out/` is the artifact `esz-ci-out` of this run |

| Check | Mode | Outcome | Seconds here | Seconds in the first run |
| --- | --- | --- | --- | --- |
| Java is 17 | mandatory | established | 2 | 1 |
| The project's own rules, without the formatter | mandatory | established | 12 | 13 |
| Formatter | advisory | established, no violation | 2 | 2 |
| Tests without a database server | mandatory | established: 80 ran, none failed, none skipped | 42 | 24 |
| MySQL | mandatory | established: 2 ran, none skipped | 58 | 39 |
| PostgreSQL | mandatory | established: 2 ran, none skipped | 38 | 25 |
| Image from the checkout, digest, smoke test | mandatory | all three established | 96 for the build | 61 |
| SBOM of the final image | advisory | established, names the same digest | 4 | 5 |

**The tests** are the same as in the first run, compared by name: 84 cases, each with the same outcome.

**The databases were real.** The log shows two containers of `mysql:26.10`, and one of `postgres:19.0` under the Compose project of its own that the agent gave the step. Port 5432 was free on the machine.

**The image** is `sha256:13385b91ad4b13882fc543bafe82d6e1039d79fc0325b8e6db01d212a3ba29b4` for linux/amd64. `GET /` on port 8080 answered 200 with the title of the start page at the eighth attempt, after 8 seconds. Its SBOM lists the same 156 packages in the same versions as that of the first run on arm64, apart from the image itself.

## What this does not show

- One run of one event. The push of a tag and the push to the mainline have not run on GitHub.
- That the pipeline fails there when it should. The [planted cases](../../RESULT.md) were local runs on arm64.
- How it gets on beside the project's own workflows, which were left out. The proposal says that both would do much of the same work.
- Anything about a machine of another size or a later version of `ubuntu-latest`. The builder of the image and the databases are taken by tag.
- The run used the accepted change as it was, with the checker 0.1.6.
