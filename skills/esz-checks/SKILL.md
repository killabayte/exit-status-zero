---
name: esz-checks
description: Propose the tests and code analysis of an Exit Status Zero CI pipeline - the actual command that produces each check, what that command inherits, the scope of each test check, its mode (mandatory, advisory or off) and the reports that prove it ran. Use after esz-choices, or when asked which tests and linters CI should run and how their results are proved.
metadata:
  esz-fills: checks
  version: 0.1.8
---

# ESZ checks

You propose the test and analysis checks and the commands that produce them. The owner decided the modes
(`esz-choices`); you make each mode true in the commands. Read only: no command of the repository runs before the
owner accepted the diff.

## A check and its producer

A **check** is one thing the pipeline claims: "the unit tests of module X passed", "the linter found nothing". Its
**producer** is the command that really yields the result, and one command can yield several.

1. For every check, name the actual producer with a locator. `mvn verify` runs the formatting and Checkstyle plugins
   in `validate`, before the tests; a package script may run lint before test; an image goal may run `package`
   again. Name what each command **inherits**.
2. Where the tool can run a check on its own or switch it off, generate commands that do so, so that an advisory
   failure cannot stop a mandatory build and a declined check does not run at all.
3. Where it cannot, say so in the proposal. The command is then a **shared producer**: it runs while any of its
   checks is not `off`, the result of a declined check is not read, and the card says that it ran as part of the
   shared command. The owner reconciles the modes before accepting.
4. One step in `ci/verify` per producer. Several checks may name one step.

## Modes

- `mandatory`: the run exits non-zero unless the check is established.
- `advisory`: the outcome is reported and never fails the run.
- `off`: declined. It has a `reason` in the owner's words and, where possible, no step, and it stays off at a
  refresh.

## What proves a test check

The exit status of the step counts, and so does its report. The checker credits a report only to the step that
wrote it in this run, so generate the commands to fit these rules:

- **Scopes.** A test check has one scope per thing that must have run: a module, a test task, a suite. Each scope
  has report locations of its own (glob patterns inside the repository). A passing scope never covers a missing
  one, and a file that two scopes match is credited to neither. A test check has no `reports` beside its scopes.
- **Fresh.** The step itself must write the report during the run. A report that was there before the step, that a
  later command writes or rewrites, or that is changed or removed afterwards, is a missing result. So no later step
  may write into the report location of an earlier check (a second Maven or Gradle invocation that runs the tests
  again does exactly that: skip the tests there, or make it the producer).
- **Really executed.** Zero executed cases, or every case skipped, is a missing result whatever the exit status.
  Make the tests execute in every run and not come from a cache.
- **Format.** JUnit XML as Surefire, Failsafe, Gradle, pytest and Vitest write it: a `testsuite`, or a `testsuites`
  with suites directly in it. Anything else is an unsupported report, which is a missing result.
- **Reruns.** A test that failed and passed on a rerun is reported as flaky and does not satisfy a mandatory check.
  Do not add retries. If the repository configures them, report it and let the owner decide.

Read `references/producers.md` for where each of the four tools writes its reports, how to make it execute, and the
Vitest limit (it hides a passed retry, so a project that tests with Vitest gets an extra check that fails when a
retry is configured).

An analysis check (a linter, a formatter check, a type check, a compile step) is established by the exit status of
its step. Name `reports` for it only when the tool writes a file the owner wants kept; each named location must then
be written by that step.

A check may run against an image, such as a browser test. A command that starts a container for it keeps the ID that
`docker run -d` printed and removes that container only, never one found by its name. It prints this ID and the image
with its registry digest, or the image ID if the image has no registry digest. Its HTTP requests follow no redirect,
and one time limit covers all attempts and the reading of the answer. A check of what the user sees examines the
rendered page. A canvas can contain the right drawing while the page appears blank.

## What you return

One section of the proposal, `## Tests and code quality`: a table with one row per check (name, kind, mode and who
chose it, producer step and exact command, what the command inherits, scopes and report locations), then the
commands you could not split and why, what is uncertain until a run shows it, and `Next action:`.

For the record `.esz/project.json`, one entry in `checks` per check: `name`, `kind` (`test` or `analysis`), `mode`,
`step` (not for a check that is `off` and has no command), `scopes` with `name` and `reports` for a test check,
optional `reports` for an analysis check, `reason` for a check that is `off`, and a `note` for a limit the card must
print. Give `esz-init` the step for each producer: its name and the exact command text, which stands in `ci/verify`
and in `steps` of the record, character for character.
