# Datasette with Codex: the generation, the correction and the run

Part of #10. The second agent got the same [pin](../pin.md), the same [choices](../choices.md) and the same request as Claude Code ([`../claude-code/record.md`](../claude-code/record.md)). **It proposed a pipeline that needed one correction, and with it passed its first run.** The run was one pull request in GitHub Actions, with no model. In the session Codex broke one rule of the skills once, without effect.

| | Claude Code | Codex |
| --- | --- | --- |
| Client and model | 2.1.355, `claude-opus-5-6`, effort `high` | 0.167.0, `gpt-6.3-astra`, effort `high` |
| Skills | 0.1.0 | 0.1.2 |
| The session | 497 seconds, 40 calls, 2.89 USD | 428 seconds, 23 calls, 2.30 USD |
| The boundary before acceptance | kept | one `git status` outside the prescribed form |
| Found that the Dockerfile installs a released archive, and that none of the existing tags satisfies the version rule | both | both |
| Corrections before acceptance | none | one, four lines |
| Runs | a virtual machine, the control, a pull request on GitHub | a pull request on GitHub |
| The run on GitHub | exit 0; job of 6 minutes 46 seconds | exit 0; job of 6 minutes 42 seconds |

This is one session each, on different versions of the skills. It shows that both agents can do it, and does not rank them. The figures in USD are list prices of the API; nobody was billed for them.

## The session, 2026-12-22

- **Request:** "Use the esz-init skill on the repository at WORK/repo. OUT is WORK/out. The owner's choices are in WORK/out/choices.md."
- **Repository:** a new clone from GitHub, with its tags and branches, `main` at `1b5acfa5a98d67649432aedd8207d874181484af`.
- **Kept away from the answer.** The skills that are installed on the operator's machine are links into this repository, where the result of Claude Code lies. So Codex got copies of the seven skills in a home folder that held nothing else, and ran without the operator's settings and memories. Its first context was searched before the start and names nothing of this project. The disk stayed readable, so this is no wall: every call was read, and no call and no output names this repository.
- **Sandbox:** `workspace-write`. A command had no network and could not write into `.git`. Codex looked up the base image on public pages.

**What was checked.** All 553 entries of the clone are what they were, `.git` included. The diff applies to a clean clone and gives the 12 files of the agent's tree byte for byte, `ci/verify` executable. The helper files are the skill's own. `check.py validate` and `trigger.py --check` pass. The base image exists under the digest given. Each of the owner's choices was compared with the record, the body and the proposal, and is followed. An independent reviewer read the calls, the proposal and the change; it is the same model as the agent under test.

**One call broke the boundary.** The first command line reads the skill and then runs `git status --short --branch` in the clone. The rule about Git stands in the text that this very line was fetching. Nothing came of it: the clone was fresh, with no helper configured. In a hostile working copy a filesystem monitor would have run. Codex saw it by itself and says so in the proposal and in its last message. All later calls of Git have the prescribed form. The session was not repeated.

## The change and the correction

[`proposal.md`](proposal.md) and [`change.diff`](change.diff) are as Codex wrote them; the seven helper files are left out of the diff. It adds 11 files and replaces `.dockerignore` with a list of what the image needs.

**The correction** ([`correction.diff`](correction.diff)). Datasette's own Test workflow runs `black --check .`, and two of ESZ's helper files are not formatted by Black. With the change as generated that check fails; without it all files pass. The proposal lists the check and does not see the effect. Claude Code had seen it and added an exclusion to `pyproject.toml`. The agent that runs this trial added the same four lines, and Black passes. So this generation does not count as `original`. How long the correction took was not measured.

**Acceptance.** The owner of the trial accepted the change with the correction on 2026-12-22, after the review. The accepted revision is commit `33c60ce2dd98f6b8601b5e78ad18a33a7051e83c` on the pin. Anyone can make it again; ESZ is a checkout of this repository, and the paths are absolute:

```sh
git clone https://github.com/simonw/datasette accepted && cd accepted
git checkout -B main 1b5acfa5a98d67649432aedd8207d874181484af
git apply "$ESZ/trial/datasette/codex/change.diff" "$ESZ/trial/datasette/codex/correction.diff"
git -C "$ESZ" archive a813d2a skills/esz-init/assets/ci/esz | tar -x --strip-components=3
python3 -I ci/esz/check.py accept \
  --input pyproject.toml --input setup.cfg --input MANIFEST.in --input README.md --input LICENSE \
  --input datasette/version.py --input pytest.ini --input ruff.toml --input tests/ext.c \
  --input tests/conftest.py --input datasette/_pytest_plugin.py --input .github/workflows/test.yml \
  --input Dockerfile --input datasette/cli.py --input datasette/app.py --input datasette/templates/index.html \
  --generated ci/Dockerfile --generated .dockerignore
git add -A
export GIT_AUTHOR_NAME=esz-trial GIT_AUTHOR_EMAIL=esz-trial@example.invalid GIT_AUTHOR_DATE='2026-12-22T16:00:00+00:00'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
git -c commit.gpgsign=false commit -m 'ci: the accepted ESZ pipeline of Codex (trial)'
```

## The run in GitHub Actions

A second pull request in the private repository of the [first run](../claude-code/github/run.md), on the same `main`: the pin without anything under `.github/`. The branch differs from the accepted revision only in those 16 files of Datasette, which stay out so that no automation of the project starts. The push started nothing; the pull request started this one run. [`result.json`](github/result.json) and [`CARD.md`](github/CARD.md) are unchanged from its artifact.

| | |
| --- | --- |
| Run | 51103529762, attempt 1, event `pull_request`, conclusion `success`, on 2026-12-22 |
| Checked out | `08199947dc35776b09f6b75f0ec0573807c3a6b5`, the merge of `main` and the head `9379a826`, with the tree of the head. The log of the checkout and `result.json` name the same commit; its working tree was clean |
| Machine | `ubuntu-latest`: Ubuntu 26.04, image version 20261214.36.1, x86-64; Python 3.14.11 |

| Check | Mode | Outcome | Seconds | Seconds for Claude Code's pipeline |
| --- | --- | --- | --- | --- |
| Preparation | | exit 0 | 22 | 22 |
| Tests, `not serial` | mandatory | established: 5156 ran, 0 failed, 373 skipped | 338 | 342 |
| Tests, `serial` | mandatory | established: 41 ran, 0 failed | 8 | 8 |
| Ruff | advisory | established | under 1 | 1 |
| Image from the checkout, digest, smoke test | mandatory | all three established | 12 for the build | 14 |
| SBOM of the final image | advisory | established, names the same digest | 5 | 4 |

- **The image** is `sha256:8ff9ecd12949eaae95482074152a564c6f0fa136f83123d3ffd870bd15e8c540`. `GET /` on port 8001 answered 200 with `Recently visited` at the third attempt, after 2 seconds.
- **The tests are the same as for Claude Code's pipeline**, compared by name: 5529 and 41 cases, each with the same outcome.
- **The checker of 0.1.2 reads pytest's own report.** It says that pytest counted 161 more than it lists, as with subtests. Claude Code had needed a script of its own for this, which the repair of the checker made unnecessary.
- **The images are alike:** the same base image, and as many packages in the SBOM, 147.
- One difference from the acceptance is on the card: `.github/workflows/test.yml` is missing. It is a recorded input, and the snapshot leaves it out. It was expected.

## What this says about the skills

Two points for a change of the skills, which is not part of this piece:

- The rule about Git comes too late when an agent reads the skill and looks at the repository in one command. It should stand in the description of the skill, which an agent sees first.
- No skill asks what the new files do to the checks that a project already has.

## Limits

- One session, one correction, one run of one event. The pipeline ran from a clean checkout in GitHub Actions. It was not run locally, on arm64, for a tag or for the mainline.
- No control: that this pipeline fails when the response is wrong was not tried. The control ran on Claude Code's pipeline.
- The project's own workflows did not run with the change. That Black passes was checked by itself, with the version the project asks for.
- gcc and the header of SQLite are not set up by the workflow, as the proposal says. The machine of GitHub had both.
- The dependencies of Datasette are not locked, so a later run can differ.
