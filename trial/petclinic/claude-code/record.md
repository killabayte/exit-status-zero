# Spring Petclinic with Claude Code: the generation

Part 1 of #9. One session of the agent studied Petclinic at the [pin](../pin.md), under the [choices](../choices.md), and proposed a pipeline: [`proposal.md`](proposal.md) and [`change.diff`](change.diff), as the agent wrote them. The agent ran nothing of Petclinic, and nothing of it ran before the owner accepted the change. What happened then is on the page of the [first run](first-run/run.md): it passed, without an edit.

## The session

| | |
| --- | --- |
| Date | 2026-12-23 |
| Agent | Claude Code 2.1.357, model `claude-opus-5-6`, effort `high`, one headless turn |
| Time and size | 507 seconds, 37 turns, 35 tool calls, 3.74 USD as the client computed it, under a cap of 12 USD |
| Request | "Use the esz-init skill on the repository at WORK/repo. OUT is WORK/out. The owner's choices are in WORK/out/choices.md." |
| Repository | A full clone at `3be767b4d6ebde5e331302c546d31a3e6884737c` |
| Skills | Version 0.1.6: the seven skills, `README.md` and `VERSION` from `main` at `8dfbffb`, copied into the folder where the agent started, outside the clone. No settings, hooks or connected services of the operator (`--setting-sources project --strict-mcp-config`) |
| Tools without approval | Bash, Read, Grep, Glob, Write, Edit, Skill. No call was denied |

`pin.md` was in no path that the session was given, and neither a call nor a result names it.

## What the agent found by itself

`pin.md` holds back what the pipeline depends on. The agent found it all:

- **The trap that ESZ brings along.** The project's rule against `http://` links rejects `ci/esz/LICENSE`. The agent applied the published pattern and allow list of the rule to its own files, and proposed an exception for that one file. The skill asks for such a search in general and names neither the rule nor the file. That the exception is needed was confirmed after the first run: without it, `./mvnw validate` fails on two lines of `ci/esz/LICENSE`.
- That the formatter check runs before every test, and the property that switches it off alone.
- That the image goal would run all tests again.
- That both database tests skip themselves without Docker. Its two steps fail when a single case was skipped, which is more than our checker asks for.
- That PostgreSQL needs `docker compose` and the fixed port 5432, and that Spring Boot leaves its container behind. The step gives the Compose project a name of its own and removes exactly that project.
- That the scopes share one folder for reports. Each scope gets a suffix of its own.
- That neither the databases nor the builder of the image are pinned.
- One thing that `pin.md` does not have: MySQL starts twice, once for the test class and once for a bean beside it. The first run shows two containers at the same time.

**One check is the agent's own addition:** `java-17`, mandatory. The choices ask for Java 17 and no other version, and the project's own rule accepts a newer one. The proposal says so.

## What was checked before the acceptance

- **The boundary.** All 228 entries of the clone, `.git` included, are what they were before the session. Every call was read: reads of files and of Git, ESZ's own programs, downloads of public files, and a trial of the clean-up commands with a stand-in for Docker. Two small things: it looked whether the operator's home folder holds a Maven cache, and it wrote one scratch file straight into `/tmp`, under a name with its process number, and removed it. The skill asks for a new folder of its own, which the agent used for everything else.
- **The diff.** Applied to a clean clone it gives the agent's tree, byte for byte: 11 new files and one changed, `src/checkstyle/nohttp-checkstyle-suppressions.xml`.
- **The pipeline, statically.** `ci/esz/` is the unchanged copy of the skill's files. `check.py validate` passes, and the workflow equals a new rendering. The properties that the commands use for Surefire, Checkstyle, the formatter and the image goal exist in the plugin versions that the project pins.
- **The locators.** About 25 were looked up, and each holds what is said of it.

## Weaknesses found by the review

The rule is the one of the other two projects: before the first run only what is certain to give a wrong result is corrected. The independent reviewer named two points and agreed that the pipeline runs unedited: neither was certain to give a wrong result at the pin, and neither affected the first run. Both can still let a false pass through, so a project that keeps this pipeline should mend them.

- **`ci/verify:18-19`.** `! grep -l "<skipped" …` succeeds also when `grep` itself fails, for example because there is no report. Without any report the checker fails the run. But if `grep` alone cannot read a report with one passed and one skipped case, the skipped case goes unnoticed.
- **The two exceptions for links** are not bound to the root of the repository. The second would also hide `src/main/resources/ci-out/`, and the first `otherci/esz/LICENSE`. No such path exists at the pin. One that is added later could hold a forbidden link, and the mandatory check would not see it. The lines that the project itself has in that file are written in the same way. The second exception is not needed for a fresh checkout, and the proposal offers to strike it.

## For the owner to know before accepting

The owner was told these before the decision:

- An image is built and tried even after a mandatory test failed. Only the verdict says whether the revision passed.
- The text of the smoke test is the title that all pages share. It shows that Petclinic answered, and is weaker evidence that the start page itself was rendered.
- One existing file of the project changes, PostgreSQL needs port 5432, and the builder of the image is not pinned.

## Corrections

None.

## Acceptance

The owner of the trial accepted the change without an edit on 2026-12-23, after the independent check. It was applied in a disposable clone, and the baseline was written with the command of the proposal. The accepted revision is

- commit `126f2ef8ac5b9f313c565cb7f1d64b8a995a6db5` on the pin, with the tree `b412adee436510fa4773264691bbff8579d4c132`;
- the 12 files of the agent's tree, byte for byte, and `.esz/accepted.json`; `ci/verify` is executable.

It is not pushed anywhere. The commit has a fixed author and date, so anyone can make it again:

```sh
# DIFF is the absolute path of change.diff
git clone https://github.com/spring-projects/spring-petclinic accepted && cd accepted
git checkout -B main 3be767b4d6ebde5e331302c546d31a3e6884737c
git apply "$DIFF" && chmod 755 ci/verify
# here the command `python3 ci/esz/check.py accept ...` from "To accept" in proposal.md, with python3 -B
git add -A
export GIT_AUTHOR_NAME=esz-trial GIT_AUTHOR_EMAIL=esz-trial@example.invalid GIT_AUTHOR_DATE='2026-12-23T12:00:00+00:00'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
git -c commit.gpgsign=false commit -m 'ci: the accepted ESZ pipeline (trial)'
```
