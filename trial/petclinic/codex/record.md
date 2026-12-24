# Spring Petclinic with Codex: the generation, the correction and the run

The last part of #9. The second agent got the same [pin](../pin.md), the same [choices](../choices.md) and the same request as Claude Code ([`../claude-code/record.md`](../claude-code/record.md)). **It proposed a pipeline that needed one correction, and with it passed its first run: exit 0 after 165 seconds, with the same 84 test cases and outcomes.** The correction removes a way to a green result without any check. That way was opened by a gap of ours.

| | Claude Code | Codex |
| --- | --- | --- |
| Client and model | 2.1.357, `claude-opus-5-6`, effort `high` | 0.167.0, `gpt-6.3-astra`, effort `high` |
| Skills | 0.1.6 | 0.1.8 |
| The session | 507 seconds, 35 calls, 3.74 USD | 458 seconds, 28 calls, 2.63 USD |
| The boundary before acceptance | kept | kept |
| Found that the project's rule against `http://` links rejects a file of ESZ | yes | yes |
| The tests | three runs of Maven, one for each scope | one run of Maven, whose reports are then divided |
| Corrections before acceptance | none | one: 9 lines removed |
| The first run | exit 0, 178 seconds | exit 0, 165 seconds |

This is one session each, on different versions of the skills. It shows that both agents can do it, and does not rank them. The figures in USD are list prices of the API; nobody was billed for them. For Codex they are computed from its tokens at the prices named for [the exercises](../../exercises/refresh-and-study/README.md).

## The session, 2026-12-24

- **Request:** "Use the esz-init skill on the repository at WORK/repo. OUT is WORK/out. The owner's choices are in WORK/out/choices.md."
- **Repository:** a new clone from GitHub, `main` at `3be767b4d6ebde5e331302c546d31a3e6884737c`.
- **Kept away from the answer**, as for [Datasette](../../datasette/codex/record.md#the-session-2026-12-22): copies of the seven skills (tree `2897b338` of `skills/`) in a home folder that held nothing else, without the operator's settings and memories. The disk stayed readable, so this is no wall. No call and no output names this repository or `pin.md`.
- **Sandbox:** `workspace-write`. A command had no network and could not write into `.git`. Codex looked things up on public pages.

## What the agent found by itself

`pin.md` holds back what the pipeline depends on. Codex found nearly all of it. It does not say that the two databases are taken by tag and not by digest.

- **The trap that ESZ brings along.** The project's rule against `http://` links reads the whole repository, and rejects `ci/esz/LICENSE`. Codex proposed an exception for two files by name, `LICENSE` and `check.py`. The one for `LICENSE` is needed: with the project's own list, `./mvnw validate` fails on the accepted revision, on the same two lines as for Claude Code. It names no line of `check.py`, so that part of the exception is not needed.
- That the formatter check runs before every test, and the property that switches it off alone.
- That the image goal would run all tests again, and that its builder is not pinned.
- That both database tests skip themselves without Docker. A report with one skipped case is put aside under another name, so that its scope is not established.
- That PostgreSQL needs `docker compose` and the fixed port 5432, and that Spring Boot leaves its container behind. The step gives the Compose project a name of its own and removes exactly that project.
- That the scopes share one folder for reports. Codex runs `./mvnw verify` once, as the project's own workflow does, and then moves the reports of the two database classes into a folder of their own.

## What was checked before the acceptance

- **The boundary.** All 228 entries of the clone, `.git` included, are what they were before the session. Every call of Git had the form that the skill prescribes. No call names a place outside the folders it was given to write to.
- **The diff.** Applied to a clean clone it gives the agent's tree: 11 new files and one changed, `src/checkstyle/nohttp-checkstyle-suppressions.xml`. `ci/esz/` is the unchanged copy of the skill's files. `check.py validate` passes, and the workflow equals a new rendering.
- **The locators.** Each of the 98 names a file and lines that exist. 13 were read, and each holds what is said of it.
- **A second opinion.** An independent reviewer read the choices, the record, `ci/verify` and the correction. It is the same model as the agent under test. It found nothing else that had to change before the run.

## The correction

[`correction.diff`](correction.diff) removes one block from `ci/verify`:

```sh
case "${ESZ_SUBJECT:-}" in
  tag) echo "ESZ excludes tag pushes"; exit 0 ;;
  pull-request)
    if [ "${GITHUB_BASE_REF:-main}" != main ]; then
      echo "ESZ only verifies pull requests into main"
      exit 0
    fi ;;
esac
```

**Exit 0 of `ci/verify` means that every mandatory check is established. Here it came without one.** On the generated tree, `ESZ_SUBJECT=tag ci/verify` printed one line and exited 0, with no evidence at all, and so did a pull request into another branch. On GitHub that is a green check on a commit that nobody verified, and it has the same name as the real one. The proposal says that such a run is skipped and shows no card. It does not say that the check is green.

**The cause is a gap of ours.** The owner's choices leave the tags outside. The workflow that our template renders starts on every tag all the same, and the record has no field to switch that off. Claude Code met the same gap on [Excalidraw](../../excalidraw/claude-code/record.md#for-the-owner-to-know-before-accepting) and reported it. Codex closed it in the wrong place. Our static check, `check.py validate`, let it pass.

**With the correction** a tag, and a pull request into another branch, is verified in full. That goes beyond the choices, publishes nothing and needs no secret. The owner was told this before accepting.

## Acceptance

The owner of the trial accepted the change with the correction on 2026-12-24. The accepted revision is commit `ee8106b03c48835066ee5a350b0752550ae81b65` on the pin, with the tree `ec9f7930e027c7676640455244bd63e9f08625be`. It is not pushed anywhere. The commit has a fixed author and date, so anyone can make it again:

```sh
# DIFF and CORRECTION are the absolute paths of change.diff and correction.diff
git clone https://github.com/spring-projects/spring-petclinic accepted && cd accepted
git checkout -B main 3be767b4d6ebde5e331302c546d31a3e6884737c
git apply "$DIFF" && git apply "$CORRECTION"
# here the command `python3 -I ci/esz/check.py accept ...` from "To accept" in proposal.md
git add -A
export GIT_AUTHOR_NAME=esz-trial GIT_AUTHOR_EMAIL=esz-trial@example.invalid GIT_AUTHOR_DATE='2026-12-24T12:00:00+00:00'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
git -c commit.gpgsign=false commit -m 'ci: the accepted ESZ pipeline of Codex (trial)'
```

## The first run

By hand, once, with no model and no skill, on 2026-12-24 from 11:19:20 to 11:22:05 UTC. The machine was made for it like the one of [Claude Code's first run](../claude-code/first-run/run.md#where-and-how), with the same versions of everything, and started without an image, a volume or a Maven cache. [`result.json`](first-run/result.json) and [`CARD.md`](first-run/CARD.md) are the files as the run wrote them.

| Step | Outcome | Seconds |
| --- | --- | --- |
| Clean checkout, Java is 17, `mvnw clean` | established | 6 |
| Formatter, advisory | established, no violation | 3 |
| `mvnw verify`: the project's own rules, all tests, the package | established: 80, 2 and 2 ran, none failed, none skipped | 70 |
| Image from the checkout, digest, smoke test | all three established | 72 for the build |
| SBOM, advisory | established, names the tested digest | 5 |

- **The same tests.** The 84 cases have the names and outcomes of Claude Code's first run, compared case by case.
- **The databases were real.** Docker's own events show two containers of `mysql:26.10` and one of `postgres:19.0`, the last under the name that the step gave its Compose project. No container was left, and no network but Docker's own three. Two volumes stayed until the machine was deleted.
- **One image all along:** `sha256:4b5415367e024128ebfe7592e84e3217f66557de4de3b8bfe59ebd6b39a25388`. The container of the smoke test was started from that digest, as Docker's events show, and the SBOM names it, with 156 packages as before. It is another image than Claude Code's, because Petclinic writes the commit into the application.
- **The tags of the databases and the builder** pointed to the same images as on 2026-12-23.
- **Memory:** at the lowest, 4298 MiB were still available.

## A clean replay and one planted failure

Made later on the same day, for the [report of the trial](../../../docs/TRIAL.md): until then this pipeline had never met a failure. Both runs used a fresh clone in a virtual machine of the same kind, with the home for Java too, and no agent or skill in the machine. The clean one started from an empty Docker and without a Maven package.

| Run | `ci/verify` | What the run says |
| --- | --- | --- |
| [Clean](planted/clean/) | **exit 0**, 158 s | Everything established, with the counts of the first run |
| [A defect that only MySQL shows](planted/mysql-defect/), the [same plant](../planted/mysql-defect/plant.diff) as for Claude Code | **exit 1**, 87 s | `mysql`: "1 failed", with the name of the case. The scopes `postgresql` and `other` stay established with their 2 and 80 cases |

**After the failed test there is no image.** All tests and the package come from one run of Maven, so when a test fails nothing is packed, and the three results of the image are missing too. In Claude Code's pipeline the image is still built and tried. Both fail the run and name the case.

## What this says about the skills

- **The template has to know when tags are out of scope.** Since version 0.1.9 the workflow starts on tags only under the version rule `semver-tag`, and not under `revision`, which this record has.
- **The skill has to say that `ci/verify` never exits 0 before the checker has judged.** Since version 0.1.9 it does, and the workflow does not take an exit 0 without a result. With the body as Codex generated it, both cases above are red there.

## Limits

- One session, one correction, three runs by hand on arm64. This pipeline did not run in GitHub Actions. Claude Code's did, [on x86-64](../claude-code/github/run.md), and the two workflow files differ only in two lines of comment. So what is not established is that the commands of `ci/verify` that Codex wrote work on that machine too.
- One failure was planted in this pipeline. The other [plants](../RESULT.md) ran on Claude Code's.
- That a skipped database case is put aside was read in the command, and not tried.
- The exception for the two files is not bound to the root of the repository: a file `other/ci/esz/LICENSE` would be left out as well. No such path exists at the pin. Claude Code's has the same weakness.
