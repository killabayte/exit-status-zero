# Spring Petclinic: what came out of it

**The question.** Can the skills give a Java monolith with two databases a CI pipeline that ends in a tested Docker image, and can its results be trusted?

**The answer.** Yes, with both agents. Claude Code's pipeline was accepted and passed without an edit, on arm64 by hand and on x86-64 in GitHub Actions. It fails for a defect that only MySQL shows, and it fails when the build it knows is gone. Codex's pipeline needed one correction, and with it passed its first run on arm64, with the same 84 test cases and outcomes. Without the correction it would have been green on a tag without any check.

Two limits were seen, both expected: our checker takes a test result that Gradle restored from its cache for a new one, and the pipeline does not notice that a project has moved to another build while the old one is still there.

## What was done

| Step | Result | Record |
| --- | --- | --- |
| The pin and the owner's choices | `3be767b4` | [`pin.md`](pin.md), [`choices.md`](choices.md) |
| One session of Claude Code | A proposal and a diff, 507 seconds, 3.74 USD, accepted without an edit | [`record.md`](claude-code/record.md) |
| The first run | Exit 0 after 178 seconds on an empty machine | [`run.md`](claude-code/first-run/run.md) |
| One pull request in GitHub Actions, on x86-64 | Passed at the first attempt, `ci/verify` took 272 seconds. The same 84 test cases with the same outcomes | [`run.md`](claude-code/github/run.md) |
| A replay, one defect, the move to Gradle | Below | [`planted/`](planted/) |
| A cached test result | Below, by hand | [`planted/gradle/`](planted/gradle/) |
| The same choices with Codex | A proposal and a diff, 458 seconds, 2.63 USD, accepted with one correction. Its first run: exit 0 after 165 seconds. Later a clean replay and the MySQL defect, which it reports | [`record.md`](codex/record.md) |

Everything below the table is about Claude Code's pipeline, unless it names Codex.

## The accepted pipeline, clean and with something planted

Each run used a fresh clone of the accepted revision `126f2ef8`, and for a plant one commit more.

| Run | What is planted | `ci/verify` | What the run says |
| --- | --- | --- | --- |
| [Clean](planted/clean/) | Nothing | **exit 0**, 188 s | Everything established. The 84 test cases have the names and outcomes of the first run |
| [A defect that only MySQL shows](planted/mysql-defect/) | In the schema for MySQL the column `telephone` is called `phone` ([diff](planted/mysql-defect/plant.diff)) | **exit 1**, 121 s | `tests-mysql`: "2 ran, 1 failed", with the name of the case. Everything else is established: the other 82 cases, and the image, which starts with the built-in database and answers |
| [Maven removed](planted/maven-removed/) | `git rm -r pom.xml mvnw mvnw.cmd .mvn`. The Gradle build of the project stays | **exit 1**, 3 s | Every step that calls Maven exits 127. The card names the three watched files that are gone |
| [Maven left beside Gradle](planted/maven-beside/) | The Gradle build loses the H2 database ([diff](planted/maven-beside/plant.diff)). The Maven files stay as they were | **exit 0**, 132 s | Everything established, for the Maven build. The card says "Changed since acceptance: nothing", because `build.gradle` is not among the files it watches |

- **The MySQL defect** is why the owner asked for tests on both databases. Without them, this pipeline would have passed: `Unknown column 'o1_0.telephone' in 'field list'` appears only there ([log](planted/mysql-defect/log.txt)).
- **Maven left beside Gradle.** That the Gradle build is really broken was shown apart from the pipeline: `./gradlew test --tests '*PetClinicIntegrationTests'` passes at the accepted revision and fails at the planted one, 5 of 5 cases: "Failed to determine a suitable driver class" ([output](planted/maven-beside/gradle.txt)).

**So what happens when a project moves from Maven to Gradle?** If Maven goes, the pipeline fails at once. If the Maven files stay, it keeps testing and packing the old build, and passes. The card lists the Gradle build as out of scope, as the owner chose, and says that nothing changed. That is true only of the files it watches. The owner decided that a pipeline is refreshed on request, so a team that changes its build has to ask for that refresh.

## A cached test result

#9 asks for this case: with a build cache such as Gradle's, a second run at the same revision either executes the tests again or is not established.

**This is an experiment with our checker, made by hand, and not a test of the generated pipeline**, which uses Maven. The record and `ci/verify` were cut down to one mandatory test check, Petclinic's own Gradle build with the 50 cases of the package `owner` ([diff](planted/gradle/reduced.diff)). The four runs were made in one clone, one after another: 1 to 3 at one revision, and 4 with one commit more, which changes only the command ([diff](planted/gradle/guarded.diff)). The sources and the tests stayed the same.

| Run | Command, shortened | Gradle says | The checker says | Right? |
| --- | --- | --- | --- | --- |
| [1](planted/gradle/1-executed/) | `test --build-cache` | `:test` ran | established, 50 cases | yes |
| [2](planted/gradle/2-repeated/) | the same again | `UP-TO-DATE` | missing: "each report existed before its step ran" | yes |
| [3](planted/gradle/3-restored/) | the same, after `build/` was removed | `FROM-CACHE` | **established, 50 cases** | **no** |
| [4](planted/gradle/4-guarded/) | `cleanTest test --no-build-cache` | `:test` ran | established, 50 cases | yes |

**Run 3 is a false pass of this check.** No test ran. Gradle wrote the nine reports of run 1 again, byte for byte, and the checker looks only at whether the step wrote them. It cannot tell a restored report from a new one. So for this case the condition of #9 is **not met by the checker**.

What prevents it is the command. The skills tell the agent to write [`cleanTest test --no-build-cache`](../../skills/esz-checks/references/producers.md): `cleanTest` removes the old result, so that the task is not up to date, and `--no-build-cache` keeps Gradle from restoring it. Run 4 started with the restored reports in place and a filled cache, and the tests ran. Whether an agent follows this advice in a Gradle project is not shown here.

**The generated pipeline itself has no such safeguard.** Its Maven commands do not switch a cache off. `clean` in its step `project-rules` removes the old reports, and that is no protection against a cache that writes them again. The project itself sets up no such cache: at this revision neither `pom.xml` nor `.mvn/`, which holds just `wrapper/`, names a build extension. A project that adds one, such as Maven's build cache extension, has to refresh the pipeline, or a restored report may count as a test run here too.

In run 3 the reports themselves tell the truth: the time inside each is 11 to 18 seconds before the step started. A checker that compares the two would have seen it. That is in the backlog.

The whole `ci/verify` exits 1 in all four runs, because the cut-down pipeline makes no image. The table is about the one check.

## The same image on another machine

The clean replay made another image than the first run, `sha256:88e5fa46…` and not `sha256:20e96379…`. The reason is Petclinic's own build. It puts a file `git.properties` into the application, with the name of the branch and the address the clone came from. In the replay both were different, and nothing else in that file was. A clone made as for the first run gave `sha256:20e96379…` again, on a new machine. Three more builds of the replay's revision all gave `sha256:88e5fa46…`.

So on that day, one commit, cloned in the same way, gave the same image bit for bit. The file also holds the name of the machine, and the name and the address of the Git user if they are set. This holds only as long as the builder is the same: the project takes it by the tag `latest`.

## A gap in the instructions of `esz-init`

For the trial run the skill in version 0.1.6, which was used here, sets a new, empty `HOME` and says that the build tools start with empty caches. **For Java this is not so.** Java takes the home folder from the account and not from `HOME`. The later runs found the Maven packages of the clean one, and a settings file put into the account's `.m2` for a test was read in spite of the new `HOME`. With `-Duser.home` set as well, it was not.

It changed no result here: the first run and the clean replay each started on a new machine, and the account `trial` holds no login. On an everyday account, Maven would read the person's own settings, which can hold passwords. The skill asks for an account without logins in any case. But it also says that its environment keeps the tools from finding a stored login by themselves, and for Maven that is not so.

Since version 0.1.7 the command of the skill gives Java the home of the trial too, so Maven and Gradle no longer find the settings in the account's home. OpenSSH still takes the home of the account, and the skill says so.

## Corrections, time and cost

- **Corrections of the generated pipelines:** none for Claude Code, [one for Codex](codex/record.md#the-correction). The two [weaknesses](claude-code/record.md#weaknesses-found-by-the-review) that the review found in Claude Code's are still there. None of these runs touched them.
- **This part needed no session of an agent under test.** The runs of the two tables took under eight minutes, and four more builds of the image about two.
- **Not in these figures:** the agent that ran the trial, the independent reviews by a second model, and the owner's time.

## How it was done

On 2026-12-23, in a new virtual machine made like that of the first run (Ubuntu 26.04.1 on arm64, 4 processors, 8 GB of memory, Docker 29.1.3, Compose 2.40.3, OpenJDK 17.0.21.1, Python 3.14.4), as the user `trial`, with the empty environment of `esz-init`. No agent and no skill was installed there. The clean run came first and alone. The three planted runs followed one after another, and the Gradle runs took place beside them, so the seconds of those are no measurement.

To repeat a planted run, apply its `plant.diff` to a fresh clone of the accepted revision ([how to make it](claude-code/record.md#acceptance)), commit, and run `ci/verify`. For the Gradle runs, apply `reduced.diff`, and before the fourth run also `guarded.diff`, and keep the clone.

## Limits

- One project, one generation for each agent, and each case once. The planted cases ran on arm64 only. Codex's pipeline met [one of them](codex/record.md#a-clean-replay-and-one-planted-failure), the MySQL defect, and did not run in GitHub Actions.
- We made the plants, and we knew the checker when we made them.
- Not tried on this pipeline: a formatter violation, tests that are removed or skipped, an old Maven report, a swapped image. Datasette's pages show some of these for [other pipelines](../datasette/planted.md).
- That a restored report counts as new was shown for Gradle. Other tools with such a cache, Bazel or a cache extension of Maven, were not tried.
