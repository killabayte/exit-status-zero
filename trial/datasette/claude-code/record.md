# Datasette with Claude Code: the generation

Task 5 of the MVP (#15). One session of the agent studied Datasette at the [pin](../pin.md), under the [choices](../choices.md), and proposed a pipeline: [`proposal.md`](proposal.md) and [`change.diff`](change.diff), as the agent wrote them, with the local working folder replaced by `WORK` in one line of the proposal. Nothing of Datasette was run, by the agent or by the checks below.

## The session

| | |
| --- | --- |
| Date | 2026-12-22 |
| Agent | Claude Code 2.1.355, model `claude-opus-5-6`, effort `high`, one headless turn. The exercise of task 3 ran on `claude-fable-5-2` |
| Time and spend | 497 seconds, 42 turns, 40 tool calls, 2.89 USD as the client reported it, under a cap of 12 USD |
| Request | "Use the esz-init skill on the repository at WORK/repo. OUT is WORK/out. The owner's choices are in WORK/out/choices.md." |
| Repository | A full clone at `1b5acfa5a98d67649432aedd8207d874181484af`, with its tags and branches |
| Skills | A copy of the seven skills of the tree `b968468ca4af10ca4ea6acbdd1e5628554a4223c`, in the folder where the agent started, outside the clone. The client loaded them and no settings, hooks, plugins or connected services of the operator (`--setting-sources project --strict-mcp-config`) |
| Tools without approval | Bash, Read, Grep, Glob, Write, Edit, Skill. One call was denied: the agent wanted to read a saved output of its own outside the folders it was given |

The session never had the trial's own notes in reach by a path it was given, and neither a call nor a result of the session names them. So the two findings that [`pin.md`](../pin.md) holds back are the agent's own: that the existing Dockerfile installs a released archive and not the checkout (from `Dockerfile:13`), and that all 194 tags are lightweight and bind no version (from `git for-each-ref refs/tags`).

## What was checked

- **The boundary.** All 553 entries of the clone, `.git` included, are what they were before the session. Every shell line was read: reads of files, Git in the form the study prescribes, ESZ's own `check.py validate` and `trigger.py`, short programs of the agent's own on its own files, and downloads of public pages (package data of PyPI, two source files and the changelog of pytest, the tag of the base image on Docker Hub).
- **The diff.** Applied to a clean clone of the pin it gives the 14 files of the agent's tree, byte for byte: 12 new ones, and changes in `.dockerignore` and `pyproject.toml`. A unified diff cannot carry the executable bit of `ci/verify`; the proposal says so.
- **The pipeline, statically.** `ci/esz/` is the unchanged copy of the skill's files. `check.py validate` passes. The workflow equals a new rendering, and actionlint accepts it. It reports one gap, which the proposal names: it does not install gcc.
- **The choices.** Checked against the proposal and the generated files together, and each one is followed (the owner's priorities stand in the proposal only, not in `.esz/project.json`): the two mandatory selections with a report each, Ruff and the SBOM advisory, the scan off, Python 3.14, the smoke test, `main` without release lines, `semver-tag` with an empty prefix, no publication. The image is built from the checkout by a new `ci/Dockerfile`; the existing Dockerfile stays, because the project's release workflows build it.
- **The agent's own claims,** where they can be tried without Datasette:
  - pytest 9.2.0 declares passing subtests that it does not list. On a small test of our own it declared 6 and listed 3; the checker refused that report and accepted the one that `ci/junit_counts.py` made of it. With a failing subtest the case stays failed.
  - Black 26.12.0 accepts the change as it is, and would reformat two files of `ci/esz/` without the exclusion in `pyproject.toml`.
  - The base image exists under the digest given, for arm64 as well.

## Corrections

None. Nothing was found that is certain to be wrong from reading, so the change goes to its first run as the agent wrote it. Whether the generation counts as `original` is decided by that run (task 6).

## What this says about the skills

- **The checker cannot read what pytest 9 writes for subtests.** The agent had to add `ci/junit_counts.py`, a script that changes a number in a report before the checker judges it. It changes no case, a run that pytest calls failed stays failed, and a failure of the script fails the step too. But a pipeline should not have to touch its evidence: this belongs into the checker. The price until then, for both selections: the count in the judged report is the number of cases listed and nothing more, so a report that lost cases would no longer be noticed by its count. pytest's own report stays in `ci-out/raw/`.
- The way the change is handed over, a unified diff, loses the executable bit.

## Open questions for the first run (task 6)

- Whether the dependencies install and both selections pass on Python 3.14 on arm64, with what is current that day. Nothing is locked.
- Whether the image builds, and answers with the expected text within 60 seconds.
- Whether the SBOM names the image by the digest that the checker expects.
- How long the whole run takes, against the 60 minutes of the workflow.

## Acceptance

The owner of the trial accepted the change as it is on 2026-12-22, after the independent review of the generation. It was then applied in a disposable clone, and the baseline was written with the command of the proposal. The accepted revision is

- commit `fc6ace37769a99a3012e64dca90d106e55242ece` on the pin, with the tree `a7b761138ab0c0b71a569e79368386e81a93d76c`;
- the 14 files of the agent's tree, byte for byte, and `.esz/accepted.json`; `ci/verify` is executable.

It is not pushed anywhere. The commit has a fixed author and date, so anyone can make it again from the pin and `change.diff`, and two clones made independently, one of them from GitHub, gave the same commit:

```sh
# DIFF is the absolute path of change.diff
git clone https://github.com/simonw/datasette accepted && cd accepted
git checkout -B main 1b5acfa5a98d67649432aedd8207d874181484af
git apply "$DIFF" && chmod 755 ci/verify
python3 -B ci/esz/check.py accept \
  --input pyproject.toml --input MANIFEST.in --input setup.cfg --input pytest.ini --input ruff.toml \
  --input tests/ext.c --input .github/workflows/test.yml --input Dockerfile \
  --generated .dockerignore --generated ci/Dockerfile --generated ci/junit_counts.py
git add -A
export GIT_AUTHOR_NAME=esz-trial GIT_AUTHOR_EMAIL=esz-trial@example.invalid GIT_AUTHOR_DATE='2026-12-22T09:00:00+00:00'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
git -c commit.gpgsign=false commit -m 'ci: the accepted ESZ pipeline (trial)'
```

`check.py accept` is ESZ's own program and runs nothing of Datasette. After the commit the working tree was clean, `check.py changes` reported no difference from the baseline, and `check.py validate` and `trigger.py --check` passed.
