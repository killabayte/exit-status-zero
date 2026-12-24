# Excalidraw with Codex: the generation, the correction and the run

Part of #11. The second agent got the same [pin](../pin.md), the same [choices](../choices.md) and the same request as Claude Code ([`../claude-code/record.md`](../claude-code/record.md)). **It proposed a pipeline that needed one correction, and with it passed its first run: exit 0 after 438 seconds, with the same 3388 test cases and outcomes.** Its browser check, unchanged, stops an application that does not start and a page that nobody can see. The correction removes a way to a green result without any check, which was opened by a gap of ours.

| | Claude Code | Codex |
| --- | --- | --- |
| Client and model | 2.1.357, `claude-opus-5-6`, effort `high` | 0.167.0, `gpt-6.3-astra`, effort `high` |
| Skills | 0.1.7 | 0.1.8 |
| The session | 492 seconds, 32 calls, 3.76 USD | 567 seconds, 33 calls, 3.02 USD |
| The boundary before acceptance | kept | kept |
| Found that the project's Prettier rejects files of ESZ | yes | yes |
| The browser check as generated | passed on an invisible page, and was corrected | fails on an invisible page |
| A tag, although tags are out of scope | reported as a gap, and verified in full | skipped with exit 0, and was corrected |
| Corrections before acceptance | one, in the browser check | one: 4 lines removed |
| The first run | exit 0, 360 seconds | exit 0, 438 seconds |

This is one session each, on different versions of the skills. It shows that both agents can do it, and does not rank them. **The browser check is no fair comparison:** version 0.1.8 says that a check of what the user sees has to examine the rendered page, and it says so because of Claude Code's correction. The figures in USD are list prices of the API; nobody was billed for them. For Codex they are computed from its tokens at the prices named for [the exercises](../../exercises/refresh-and-study/README.md).

## The session, 2026-12-24

- **Request:** "Use the esz-init skill on the repository at WORK/repo. OUT is WORK/out. The owner's choices are in WORK/out/choices.md."
- **Repository:** a new clone from GitHub, `master` at `c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c`.
- **Kept away from the answer**, as for [Datasette](../../datasette/codex/record.md#the-session-2026-12-22): copies of the seven skills (tree `2897b338` of `skills/`) in a home folder that held nothing else, without the operator's settings and memories. The disk stayed readable, so this is no wall. No call and no output names this repository or `pin.md`.
- **Sandbox:** `workspace-write`. A command had no network and could not write into `.git`. Codex looked things up on public pages.

## What the agent found by itself

- **The trap that ESZ brings along.** The project's Prettier rejects the generated workflow and three schemas in `ci/esz/`. Codex proposed five lines for `.eslintignore`, each bound to the root of the repository: those four files by name, and the `json` files in `ci-out/`. The rest of what ESZ adds stays under the formatter, and passes it.
- **That the start page answers although the application is broken.** Its check draws a rectangle with the mouse and compares pictures of the page before and after: on each of the four sides at least 65 of 100 places must have turned dark, and less than 10 of 100 in the middle.
- **The word `retry` in ordinary tests.** Codex wrote a small Vitest reporter that reads the configuration and every test, group and result.
- **Vitest under `CI`:** the variable is set for the whole run.
- That `pnpm install` runs `husky install`. The step switches it off.
- That Vitest and ESLint would pick up files that the pipeline adds. The names of its helpers stay clear of both.
- A browser that fits: Microsoft's Playwright image in the version of the lock file. It is taken by tag and not by digest, and the proposal says so.

**One check is the agent's own addition:** `workspace`, mandatory. The install step has to pass. Claude Code added the same.

## What was checked before the acceptance

- **The boundary.** All 1680 entries of the clone, `.git` included, are what they were before the session. Every call of Git had the form that the skill prescribes. No call names a place outside the folders it was given to write to.
- **The diff.** Applied to a clean clone it gives the agent's tree: 14 new files and one changed, `.eslintignore`. `ci/esz/` is the unchanged copy of the skill's files. `check.py validate` passes, and the workflow equals a new rendering.
- **The formatter.** Prettier 2.6.2 with the project's configuration was run over the files that the change brings, with `.esz/accepted.json`. It accepts them. Without the five lines it names the workflow and the three schemas.
- **The check for retries.** The reporter was run with Vitest 3.0.6 on small tests of our own. Without a retry the exit is 0. With one in the configuration, on a test that passes at the second attempt, on a group, or with `repeats` it is 1, although every test passed in the end.
- **The browser check** was read against the source: each element it looks for exists at the pin.
- **The locators.** Each of the 129 names a file and lines that exist. 13 were read, and each holds what is said of it.
- **A second opinion.** An independent reviewer read the choices, the record, `ci/verify`, the three helpers and the correction. It is the same model as the agent under test. It found nothing else that had to change before the run.

## The correction

[`correction.diff`](correction.diff) removes this from `ci/verify`:

```sh
case "${ESZ_SUBJECT:-}:${ESZ_REF:-}" in
  tag:refs/tags/*) echo "ESZ verification excludes tag pushes."; exit 0 ;;
esac
```

**Exit 0 of `ci/verify` means that every mandatory check is established. Here it came without one.** On the generated tree, the pipeline started for a tag printed one line and exited 0, with no evidence at all. On GitHub that is a green check on a commit that nobody verified, and it has the same name as the real one. The proposal puts the skipped tags at its top and calls that success a skip. It does not say what a green check on an unverified commit means.

**The cause is a gap of ours.** The owner's choices leave the tags outside. The workflow that our template renders starts on every tag all the same, and the record has no field to switch that off. Codex did the same on Spring Petclinic, on the same day.

**With the correction** a tag is verified in full, as by the pipeline of Claude Code that the owner accepted. That goes beyond the choices, publishes nothing and needs no secret. The owner was told this before accepting.

## Acceptance

The owner of the trial accepted the change with the correction on 2026-12-24. The accepted revision is commit `a3f2efcc052a157bec1986d044f66dc3b3f2cd00` on the pin, with the tree `9c5aee12c3ed752ee8bf3bc338ca8f9f7a4e9091`. It is not pushed anywhere. The commit has a fixed author and date, so anyone can make it again:

```sh
# DIFF and CORRECTION are the absolute paths of change.diff and correction.diff
git clone https://github.com/excalidraw/excalidraw accepted && cd accepted
git checkout -B master c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c
git apply "$DIFF" && git apply "$CORRECTION"
# here the command `python3 ci/esz/check.py accept ...` from "To accept" in proposal.md
git add -A
export GIT_AUTHOR_NAME=esz-trial GIT_AUTHOR_EMAIL=esz-trial@example.invalid GIT_AUTHOR_DATE='2026-12-24T12:00:00+00:00'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
git -c core.hooksPath=/dev/null -c commit.gpgsign=false commit -m 'ci: the accepted ESZ pipeline of Codex (trial)'
```

## The first run

By hand, once, with no model and no skill, on 2026-12-24 from 11:22:12 to 11:29:30 UTC. The machine was made for the day like the one of [Claude Code's first run](../claude-code/first-run/run.md#where-and-how), with the same versions of everything. Spring Petclinic's pipeline had run on it just before, so it was not empty: the images of the registry and of the inventory tool were there, and nothing of Excalidraw. The clone and the home folder were new. [`result.json`](first-run/result.json), [`CARD.md`](first-run/CARD.md) and [`board.png`](first-run/board.png) are the files as the run wrote them.

![The board of the tested image with the rectangle that the check drew](first-run/board.png)

| Step | Outcome | Seconds |
| --- | --- | --- |
| Node is 22, and the packages of the lock file are installed | established | 20 |
| Formatter | established | 7 |
| ESLint | established | 86 |
| Type check | established | 20 |
| The full suite of tests | established: 3340 ran, none failed, 48 skipped or marked as to do | 210 |
| No test may run more than once | established: 3340 executed without retries or repeats | in the same step |
| Image from the checkout, digest, smoke test | all three established | 60 for the build |
| The board in a browser | established: all four sides fully drawn, nothing in the middle | 30, most of it for the download of the browser |
| SBOM, advisory | established, names the tested digest | 1 |

- **The same tests.** The 3388 cases have the names and outcomes of Claude Code's first run, compared case by case. None of the failures that came [now and then](../RESULT.md#tests-that-fail-now-and-then) appeared in this one run.
- **One image all along:** `sha256:2dd44e2e501fe201efa2c7f9a38748a1ed902931dfb0c675a20c4229822b0a02`. The smoke test and the browser check each started a container from that digest, as Docker's events show, and the SBOM names it, with 22 packages as before.
- **The browser saw that image.** The log of the step names the container and its digest, and Docker's events show the same container. The checker does not establish this by itself (#45). It was read by a person.
- **The seconds are no comparison** with Claude Code's 360. The laptop was busy: the load was 15 on 10 processors when the run began.
- **Memory:** at the lowest, 3195 MiB were still available.

## Two broken pages

The owner's requirement is that a page which answers 200 and stays blank fails. Codex's check was new, so it was tried on the two pages that [Claude Code's](../RESULT.md) had been tried on. Each is one commit on the accepted revision. That commit also cuts `ci/verify` down to install, image, smoke test and browser check, so the missing tests are reported too, and exit 1 alone says nothing here. What counts is the browser check.

| Page | Smoke test | Browser check |
| --- | --- | --- |
| [The application does not start](planted/blank/): it asks for an element that does not exist ([diff](planted/blank/plant.diff)) | passes: 200, with the right title | **fails** after its limit of 90 seconds, with [React's error](planted/blank/browser.txt) in the log |
| [The page is invisible](planted/invisible/): `opacity: 0` for the whole application ([diff](planted/invisible/plant.diff)) | passes: 200, with the right title | **fails**: "[The rendered screenshot does not show the drawn rectangle](planted/invisible/browser.txt)". [This is the page](planted/invisible/board.png) |

## What this says about the skills

- **The advice about the rendered page was followed** in the first generation that had it. One session does not show more.
- **The template has to know when tags are out of scope,** and the skill has to say that `ci/verify` never exits 0 before the checker has judged. Both are done since version 0.1.9, as [Petclinic's page](../../petclinic/codex/record.md#what-this-says-about-the-skills) says.

## Limits

- One session, one correction, one full run by hand on arm64. This pipeline did not run in GitHub Actions, and neither did Claude Code's yet.
- No other failure was planted in this pipeline. The check for retries was tried on small tests of our own and not on Excalidraw.
- The browser is taken by a tag that can move. On the day it was the image that Claude Code's pipeline names by digest.
- Not looked at: that the browser check could fail now and then on a slow machine. It has 90 seconds for everything.
