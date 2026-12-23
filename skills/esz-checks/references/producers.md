# The four report producers

What the checker reads was taken from reports that these tools really wrote (see `skills/tests/fixtures/reports/`).
A version pinned by the repository decides; verify every command by the first run after acceptance.

## Maven: Surefire and Failsafe

- Reports: one file per test class, `target/surefire-reports/TEST-*.xml` in each module, and
  `target/failsafe-reports/TEST-*.xml` for integration tests. Use the `TEST-*.xml` pattern: `failsafe-summary.xml`
  in the same directory is a summary and no test report.
- A multi-module build writes the reports under each module. Give each required module a scope with its own
  pattern (`customers/target/surefire-reports/TEST-*.xml`), never one pattern across modules.
- Surefire exits 0 when a module has no tests (`failIfNoTests` is false by default), and writes no report. The
  scope is then missing, which is the truth.
- Lifecycle: `mvn verify` runs every plugin bound to the phases before it. List those executions as inherited
  checks. A plugin can run alone by its goal, and many have a skip property; check the plugin's documentation at the
  pinned version before you rely on one.
- A later `mvn` invocation that reaches the `test` phase rewrites the reports. Give it `-DskipTests`, or make it the
  one producer of the test check.
- Reruns (`surefire.rerunFailingTestsCount`) mark the case with `flakyFailure`.

## Gradle

- Reports: `build/test-results/<task>/TEST-*.xml` per project, one directory per test task. A repository can move
  them; quote the configuration.
- The `Test` task is skipped when it is up to date and can be restored from the build cache, so a new process can
  leave an old result. Make it execute: run it with `--no-build-cache` and force the task, for example
  `./gradlew cleanTest test --no-build-cache`.
- An empty selection fails the build and writes no report.
- Reruns (the `org.gradle.test-retry` plugin) list the case once per run, or with `mergeReruns` mark it with
  `flakyFailure`.

## pytest

- Report: one file where `--junitxml=PATH` says. Put it under a directory of the scope, such as
  `build/test-reports/pytest.xml`.
- Exit status 5 means no test was collected; the report then has `tests="0"` and the scope is missing.
- Reruns (`pytest-rerunfailures`) list the case once per run.
- Subtests (pytest 9, or the plugin `pytest-subtests`) are counted in the `tests` attribute and not listed as cases.
  The checker reads this as it is, so do not rewrite the counts. The card says how many more pytest counted than it
  lists. The report does not say what they were, and a case with a skipped subtest reads as skipped.

## Vitest

- Report: `vitest run --reporter=junit --outputFile=PATH` (add `--reporter=default` to keep the console output).
  Use `run`, so that it does not watch.
- An empty selection exits 1 with `tests="0"`.
- Set `CI=true` for the test command. Otherwise Vitest can write a missing snapshot and pass.
- Several tests of one file can have the same name. The checker reads each as a test of its own when the report has
  the default name `vitest tests`. Where the project sets the reporter's `suiteName`, it takes them for reruns of one.
- **Limit.** Vitest (observed with 3.0.6 and 3.2.7) records a retry nowhere: a case that failed and passed on a
  retry is written as one passing case, in the JUnit report, the JSON report and the console. A retry set on a
  single test applies even under `--retry=0`. So for a Vitest project:
  1. add an analysis check, mandatory when the test check is. Use a small reporter alongside the JUnit reporter to
     check the tests that ran. Fail the check if any test has retries or repeats enabled, including settings
     inherited from a suite or the configuration. A text search suffices only where the words searched for have no
     other use;
  2. give the test check a `note` that a passed retry cannot be seen in its report;
  3. where retries are set and the owner keeps them, say in the proposal that a rerun is not excluded.

## Another tool

A tool that writes the same shape (a `testsuite`, or suites directly in a `testsuites`, with counts that agree with
the cases) is read. Say in the proposal that it is not one of the four, and that the first run decides.
