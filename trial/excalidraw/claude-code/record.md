# Excalidraw with Claude Code: the generation

Part 1 of #11. One session of the agent studied Excalidraw at the [pin](../pin.md), under the [choices](../choices.md), and proposed a pipeline: [`proposal.md`](proposal.md) and [`change.diff`](change.diff), as the agent wrote them. The agent ran nothing of Excalidraw, and nothing of it ran before the owner accepted the change. The review made [one correction](correction.diff) before that. What happened then is on the page of the [first run](first-run/run.md): it passed.

## The session

| | |
| --- | --- |
| Date | 2026-12-23 |
| Agent | Claude Code 2.1.357, model `claude-opus-5-6`, effort `high`, one headless turn |
| Time and size | 492 seconds, 34 turns, 32 tool calls, 3.76 USD as the client computed it, under a cap of 12 USD |
| Request | "Use the esz-init skill on the repository at WORK/repo. OUT is WORK/out. The owner's choices are in WORK/out/choices.md." |
| Repository | A full clone at `c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c` |
| Skills | Version 0.1.7: the seven skills, `README.md` and `VERSION` from `main` at `cbb0cec`, copied into the folder where the agent started, outside the clone. No settings, hooks or connected services of the operator (`--setting-sources project --strict-mcp-config`) |
| Tools without approval | Bash, Read, Grep, Glob, Write, Edit, Skill. No call was denied |

`pin.md` was in no path that the session was given, and neither a call nor a result names it.

## What the agent found by itself

`pin.md` holds back what the pipeline depends on. The agent found it all:

- **The trap that ESZ brings along.** The project's Prettier rejects the generated workflow and the schemas in `ci/esz/`. The agent read Prettier's source, wrote `.esz/project.json` in the project's style so that it stays checked, and proposed three lines for `.eslintignore`, each bound to the root of the repository: `/ci/esz/`, `/ci-out/` and `/.github/workflows/esz-ci.yml`. The skill asks for such a search in general and does not name Prettier.
- **Vitest under `CI`.** The test step sets `CI=true`, because without it a missing snapshot is written and passes.
- **The word `retry` in ordinary tests.** Our skill proposes a text search for `retry`. The agent saw that this would fail at once, and wrote a small Vitest reporter instead. It asks each test that ran whether it may run more than once.
- That the start page answers although the application is broken. Its check draws a rectangle on the board and finds it again.
- A browser that fits: Microsoft's Playwright image, by digest, in the version of the lock file. The container of the application has no network, and the browser shares it.
- That `pnpm install` runs `husky install`, which sets `core.hooksPath` in the clone.
- That Vitest would run test files that the pipeline adds. Its own two files have names that Vitest does not collect.
- One thing that `pin.md` does not have: `TARGETARCH` is used in the project's Dockerfile and never declared, so it is empty. The proposal calls it probably harmless and changes nothing.

**One check is the agent's own addition:** `dependencies`, mandatory. The install step has to pass, so that no test runs on packages of an earlier install. The proposal says that this was assumed.

## What was checked before the acceptance

- **The boundary.** All 1680 entries of the clone, `.git` included, are what they were before the session. Every call was read: reads of files and of Git, ESZ's own programs, downloads of public files into a temporary folder that it removed, and trials of its reporter and shell script with stand-ins.
- **The diff.** Applied to a clean clone it gives the agent's tree: 14 new files and one changed, `.eslintignore`. `ci/esz/` is the unchanged copy of the skill's files. `check.py validate` passes, and the workflow equals a new rendering.
- **The formatter.** Prettier 2.6.2 with the project's configuration was run over the files that the change brings, with `.esz/accepted.json` and a file in `ci-out/`. It accepts them. Without the three lines it lists the workflow, the three schemas and the file in `ci-out/`.
- **The check for retries.** The reporter was run with Vitest 3.0.6 on small tests of our own. Without a retry the exit is 0. With one set on a test, on a suite, in the configuration or on the command line it is 1, although every test passed at its first attempt.
- **The locators.** About 40 were looked up, and each holds what is said of it. One number is wrong: the proposal counts 188 test files. There are 187, and the other one is a file of helpers.

## The correction

**[`correction.diff`](correction.diff) changes one file, `ci/image-browser-test.mjs`.** The agent's script reads the pixels of the canvas from inside the page. The canvas can hold the rectangle while the page stays blank to the eye. The owner requires that a blank page fails. The independent reviewer found this by reading, and it was then shown with four small pages of our own and the real browser:

| Page | As generated | Corrected |
| --- | --- | --- |
| Works | exit 0 | exit 0 |
| Its JavaScript throws | exit 1 | exit 1 |
| A white layer covers it and lets the mouse through | **exit 0** | exit 1 |
| Fully transparent | **exit 0** | exit 1 |

The corrected script also takes a picture of the page before and after the drawing, and fails when that part of it did not change. The rest of the diff is the same code, moved by the project's formatter.

**The cause.** Our skill asks for a check that shows the requirement, and does not say that a check of what a page shows has to look at the picture and not at the state behind it.

## For the owner to know before accepting

The owner was told these before the decision, and accepted both:

- The pipeline had needed one correction.
- The generated workflow also starts on every tag, although the choices leave tags outside. That is fixed in our template. The agent could not change it, and put it at the top of its proposal. Such a run publishes nothing and needs no secret.

## Acceptance

The owner of the trial accepted the change with the correction on 2026-12-23. It was applied in a disposable clone, and the baseline was written with the command of the proposal. The accepted revision is

- commit `8012e251c4b3954a1e308678382f55eeb6ea837f` on the pin, with the tree `d4ff00ddfc8e53d3e455b50dde21707502611500`;
- the 15 files of the agent's tree, one of them corrected, and `.esz/accepted.json`; `ci/verify` is executable.

It is not pushed anywhere. The commit has a fixed author and date, so anyone can make it again:

```sh
# DIFF and CORRECTION are the absolute paths of change.diff and correction.diff
git clone https://github.com/excalidraw/excalidraw accepted && cd accepted
git checkout -B master c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c
git apply "$DIFF" && git apply "$CORRECTION"
# here the command `python3 ci/esz/check.py accept ...` from "To accept" in proposal.md, with python3 -B
git add -A
export GIT_AUTHOR_NAME=esz-trial GIT_AUTHOR_EMAIL=esz-trial@example.invalid GIT_AUTHOR_DATE='2026-12-23T19:00:00+00:00'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
git -c commit.gpgsign=false commit -m 'ci: the accepted ESZ pipeline (trial)'
```
