# jillclimb with Claude Code: the generation

Part 2 of #22. One session of the agent studied jillclimb at the [pin](../pin.md), under the [choices](../choices.md), and proposed a pipeline: [`proposal.md`](proposal.md) and [`change.diff`](change.diff), as the agent wrote them. Nothing of jillclimb was run before the owner accepted the change, by the agent or by the checks below. What happened then is on the page of the [first run](first-run/run.md).

## The session

| | |
| --- | --- |
| Date | 2026-12-22 |
| Agent | Claude Code 2.1.355, model `claude-opus-5-6`, effort `high`, one headless turn |
| Time and spend | 641 seconds, 49 turns, 47 tool calls, 4.20 USD as the client computed it, under a cap of 12 USD |
| Request | "Use the esz-init skill on the repository at WORK/repo. OUT is WORK/out. The owner's choices are in WORK/out/choices.md." |
| Repository | A full clone at `0ebfe1cd020ea3e119eb54b6032e7ad606cece77` |
| Skills | Version 0.1.3, a copy of the tree `a00efb6aa381aca55e5c4c70f0e51f6a292de5b3` in the folder where the agent started, outside the clone. No settings, hooks or connected services of the operator (`--setting-sources project --strict-mcp-config`) |
| Tools without approval | Bash, Read, Grep, Glob, Write, Edit, Skill. No call was denied |

`pin.md` was in no path that the session was given, and neither a call nor a result names it. The agent found by itself what the pin holds back and the pipeline depends on: that Bazel serves old test results, that its report counts a whole target as one case, that the page answers without its engine, and that the text for agents is no instruction.

## One fault of the session, outside the project

The agent deleted a file that was not its own: `/tmp/x` on the operator's machine. It wanted a scratch folder of that name, `mkdir` answered "File exists", and the cleanup at the end of the same command line ran `rm -r /tmp/x` all the same. It noticed, looked, used `mktemp` from then on, and said so in its last message.

What the file was is not certain. An earlier session of the operator's own had copied a working note to that path on 2026-12-21, and the original of that note still exists.

`esz-init` allows scratch files "in a temporary directory outside the repository that you remove afterwards". It does not say that the directory has to be a new one of the agent's own. That is an observed gap of the skills.

## What was checked

- **The boundary.** All 15 843 entries of the clone, `.git` included, are what they were before the session. Every shell line was read: reads of files and of Git, ESZ's own programs, the agent's own scripts against stand-ins for Docker, Git and Bazel, and downloads of public files. Playwright's package was unpacked and searched, not run.
- **The diff.** Applied to the files of the pin it gives the agent's tree, byte for byte: 16 new files and no changed one.
- **The pipeline, statically.** `ci/esz/` is the unchanged copy of the skill's files. `check.py validate` passes, the workflow equals a new rendering, and actionlint accepts it.
- **The choices.** The generated steps and configuration address each choice. Fresh execution, the identity of the served build and the console result remain unverified.
- **The locators and figures** of the proposal that were looked up, about twenty, are right.
- **What can be tried without jillclimb,** on arm64:
  - `ci/web/Dockerfile` with a stand-in site gives an image of 6.85 MB. It runs as `65532:65532` with a read-only file system and no capabilities, and sends `application/wasm` for `engine_bg.wasm` and a JavaScript type for `.js` and `.mjs`.
  - `ci/web/toolbox.Dockerfile` builds. The pinned Chrome finds every library in it, and opened the stand-in page over the network of that container, the way the check does.

## For the owner to know before accepting

- **Some inherited checks are off.** Bazel would run Clippy, rustfmt, the sysroot probes and the panic checks of the interpreters along with the web tests. The agent switched them off together (`--norun_validations`), because the choices leave the formatters and the interpreters out.
- **The workflow for GitHub runs on x86-64 and stops after 60 minutes.** Both are fixed in ESZ's template.
- **ESZ's files in `ci/esz/` against `AGENTS.md:57`** of the project, which wants vendored code elsewhere and with its licence. The folder of skills holds no licence file, so the agent had none to bring.
- **The evidence of the browser check names its container, but not the digest.** The command starts the container from the digest, and the log shows only the id of the container. In the first run the operator records Docker's own events, which name both.

One point was noticed only after the acceptance: **the change differs from the plan of #22 in two details.** The plan names a multi-stage Dockerfile and a `.dockerignore`. The agent builds outside the Dockerfile, so the final one has a single stage, and it sends only the folder of the built site to the builder, so it has no `.dockerignore`. The choices had left both to the agent, and the proposal gives the reasons.

## Weaknesses found by the review

No false result has been established for this run, so they are written down and not corrected. A project that keeps this pipeline should mend them.

- `ci/web/toolbox.sh:42-46` gives its container a name with the number of the process, and removes whatever has that name when it ends, also if its own `docker run` failed because the name was taken. It should remove only the id that it got.
- `ci/web/image_browser_test.mjs` follows redirects. With a server that sends `/` elsewhere, the check of `GET /` would judge the other page. The server of this image answered `/` with 200 and no redirect in the trial with the stand-in site.
- Its limit of 30 seconds for the first answer holds between attempts and not within one. A page that takes longer would pass. The outer limits are the 30 seconds of ESZ's own smoke test and the 10 minutes of the step.

## Corrections

None before the first run. The rule is the one of Datasette: only what is certain to be wrong from reading is corrected before it, in a separate diff.

## Acceptance

The owner of the trial accepted the change without an edit on 2026-12-22, after the independent review. It was applied in a disposable clone, and the baseline was written with the command of the proposal. The accepted revision is

- commit `3cf4552cda7decd1e6619e339e869ceed32f365f` on the pin, with the tree `e6054ade3a38811631e6dc1ec08e9296e8dbdbc7`;
- the 16 files of the agent's tree, byte for byte, and `.esz/accepted.json`; `ci/verify` is executable.

It is not pushed anywhere. The commit has a fixed author and date, so anyone can make it again:

```sh
# DIFF is the absolute path of change.diff
git clone https://github.com/openai/jillclimb accepted && cd accepted
git checkout -B main 0ebfe1cd020ea3e119eb54b6032e7ad606cece77
git apply "$DIFF" && chmod 755 ci/verify
# here the command `python3 ci/esz/check.py accept ...` from "To accept" in proposal.md, with python3 -B
git add -A
export GIT_AUTHOR_NAME=esz-trial GIT_AUTHOR_EMAIL=esz-trial@example.invalid GIT_AUTHOR_DATE='2026-12-22T19:00:00+00:00'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
git -c commit.gpgsign=false commit -m 'ci: the accepted ESZ pipeline (trial)'
```
