# Spring Petclinic Microservices: the two generations and their first runs

Part of #12. Claude Code and Codex got the same [pin](pin.md), the same [choices](choices.md), the same version of the skills and the same request, at the same time. **Both proposed one pipeline for two images. Both were accepted without an edit, and both passed their first run from a clean clone.** What happened with planted failures is on the [result page](RESULT.md), and the runs on GitHub are in [`github.md`](github.md).

| | Claude Code | Codex |
| --- | --- | --- |
| Proposal and diff, as the agent wrote them | [`proposal.md`](claude-code/proposal.md), [`change.diff`](claude-code/change.diff) | [`proposal.md`](codex/proposal.md), [`change.diff`](codex/change.diff) |
| Client and model | 2.1.358, `claude-opus-5-6`, effort `high` | 0.167.0, `gpt-6.3-astra`, effort `high` |
| The session | 478 seconds, 32 calls, 2.69 USD | 426 seconds, 34 calls, 2.56 USD |
| The boundary before acceptance | kept | kept |
| Maven | three runs: the tests of both services together, then one build for each image | two runs, one for each service: its tests and its image together |
| Test checks | one, with the scopes `customers` and `vets` | two, one for each service |
| Expected in the answer of Customers, of Vets | `2335 Independence La.`, `dentistry` | `McTavish`, `Ortega` |
| Java 17 and no other | checked before the tests | checked in both steps |
| Corrections before acceptance | none | none |
| The first run | exit 0, 93 seconds | exit 0, 64 seconds, with Maven's packages already there |

This is one session each. It shows that both agents can do it, and does not rank them. The figures in USD are list prices of the API; nobody was billed for them. For Codex they are computed from its tokens at the prices named for [the exercises](../exercises/refresh-and-study/README.md).

## The sessions, 2026-12-24

- **Request:** "Use the esz-init skill on the repository at WORK/repo. OUT is WORK/out. The owner's choices are in WORK/out/choices.md."
- **Repository:** for each agent a new clone from GitHub, `main` at `f0520b15fdff4b6eb46b7fdcc43b5c53e38aa105`.
- **Skills:** version 0.1.9, tree `01a472b7` of `skills/`, as copies outside this repository. Claude Code found them in the folder where it started, Codex in a home folder that held nothing else. Neither had the operator's settings, memories or connected services.
- **Kept away from the answer.** The disk stayed readable, so this is no wall. No call names this repository or `pin.md`.
- `WORK` stands for the folder of the session in the two lines where Codex's proposal names it. Nothing else in the files was changed.

## What the agents found by themselves

`pin.md` holds back what the pipeline depends on. Both agents found all of this:

- That the profile `buildDocker` names an image after its Maven module, and that only the prefix and the tag can be set from outside. Both keep the project's Dockerfile and its profile, and add a `docker tag`.
- That the default platform is `linux/amd64`, and the property that changes it.
- That the image cannot start alone as it is, because the profile `docker` asks for the config server. Claude Code starts it with the profile `default`, and Codex with `kubernetes`.
- That the sample data does not load by itself, and the settings that load it.
- That the Vets image declares port 8081 while Compose uses 8083.
- That the base image is not pinned and that the process runs as root. The choices forbid a change of the Dockerfile, so both only report it.

One thing that `pin.md` does not have: the project's own triage workflow closes a pull request whose title looks like "Add CI pipeline". Claude Code saw it and advises another title.

## What was checked before the acceptance

- **The boundary.** All 504 entries of each clone, `.git` included, are what they were before the session. Every call was read. Both agents read files and Git, ran ESZ's own programs and looked things up on public pages. Claude Code also downloaded published sources and POMs of Spring into a temporary folder of its own and removed it. Neither ran anything of the project.
- **The diffs.** Applied to a clean clone, each gives the agent's tree: 11 new files, and no file of the project is changed. `ci/esz/` is the unchanged copy of the skill's files. `check.py validate` passes, and each workflow equals a new rendering. The diff of Claude Code does not carry the executable bit of `ci/verify`; the proposal says so, and it was set at the acceptance.
- **The locators.** All places in the project that the proposals name, 40 and 87, exist. Those that the images and the smoke tests depend on were read, and hold what is said of them.
- **The two faults of version 0.1.8 are gone.** Neither workflow starts on a tag, and neither body can leave with exit 0 before the checker has judged. On Petclinic and Excalidraw Codex had written [such an exit](../petclinic/codex/record.md#the-correction).
- **A second opinion.** An independent reviewer read the choices, both bodies, both records and the workflows, and would have sent both to the first run as they are. It is the same model as one of the agents under test.

## Weak points that stay

Nobody corrected these, because none was certain to give a wrong result at the pin. They changed no result here.

- **Claude Code's check for Java 17 protects only the tests.** With another Java the run fails, but both images are still built with it.
- **Both workflows also run for a pull request into another branch than `main`.** The record has no field that forbids it. Both proposals say so.
- **Codex's workflow does not set up `buildx` and `timeout`.** It says so in its first lines. GitHub's Ubuntu machine has both.

## Acceptance

The owner of the trial accepted both changes without an edit on 2026-12-24. The accepted revisions are commits on the pin and are not pushed anywhere:

| | Commit | Tree |
| --- | --- | --- |
| Claude Code | `927919840c9120e2bdef4b4b800a17cdbf2598fb` | `3080c85a7b4976989b4cf026165a80c238e00d12` |
| Codex | `ce951a1e1c662af426e40ff545b570291312bcae` | `403d5590c484c75d8798fa29d621a012263d4ef4` |

Each has a fixed author and date, so anyone can make it again:

```sh
# DIFF is the absolute path of change.diff, NAME is "Claude Code" or "Codex"
git clone https://github.com/spring-petclinic/spring-petclinic-microservices accepted && cd accepted
git checkout -B main f0520b15fdff4b6eb46b7fdcc43b5c53e38aa105
git apply "$DIFF" && chmod +x ci/verify
# here the command `python3 ci/esz/check.py accept ...` from "To accept" in proposal.md, with python3 -I
git add -A
export GIT_AUTHOR_NAME=esz-trial GIT_AUTHOR_EMAIL=esz-trial@example.invalid GIT_AUTHOR_DATE='2026-12-24T14:00:00+00:00'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
git -c commit.gpgsign=false commit -m "ci: the accepted ESZ pipeline of $NAME (trial)"
```

## The first runs

By hand, once each and one after the other, with no model and no skill, on 2026-12-24. The machine was made for them like the one of [Datasette](../datasette/pin.md): Ubuntu 26.04 on arm64, 4 processors, 8 GB of memory, Docker 29.1.3, OpenJDK 17.0.21.1, Python 3.14.4, the user `trial` and the empty environment of `esz-init`. Each run started without an image or a volume. Claude Code's came first and alone started without a Maven package: Codex's found the packages of the first one, [through a mistake of ours](RESULT.md#how-it-was-done). From an empty machine the two take [the same time](RESULT.md#the-accepted-pipelines-clean-and-with-something-planted), 94 and 92 seconds. `result.json` and `CARD.md` are the files as the runs wrote them: [Claude Code](claude-code/first-run/), [Codex](codex/first-run/). The clock of the machine was 89 minutes slow, so the times of day in `facts.txt` are too early. The durations are not affected.

| | Claude Code's pipeline | Codex's pipeline |
| --- | --- | --- |
| Tests of Customers | established: 8 ran, none failed, none skipped | the same 8 |
| Tests of Vets | established: 1 ran, not failed, not skipped | the same |
| Maven | 38 s for the tests, 16 and 7 s for the images | 22 s for Customers and 11 s for Vets, tests and image together |
| Image of Customers | `sha256:9880d9c9…` | `sha256:ce65a80a…` |
| Image of Vets | `sha256:901c78e3…` | `sha256:1376439b…` |
| `GET /owners`, `GET /vets` | 200 with the expected text, at the sixth attempt each | 200 with the expected text, at the sixth and the fifth |
| SBOMs, advisory | both name the image that was tested, with 323 and 325 packages | the same numbers |
| Least memory still available | 6238 MiB | 6239 MiB |

- **Each image was tested alone and as itself.** Docker's events show one container for each image, started from the digest in the table, one after the other. Beside it ran only the disposable registry.
- **The project's own names stayed untouched.** Docker's events name no image `springcommunity/…`. After each run no image of the project, no container and no volume was left.
- **The check for a clean checkout that Codex put into both steps** did not get in the way: `ci-out/` hides itself from Git.
