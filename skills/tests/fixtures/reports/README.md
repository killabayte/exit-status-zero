# Report fixtures

Reports that real tools wrote on 2026-12-21 from tiny sample projects, each run in a container.
The checker's tests read them, so that what the checker believes about a producer is what that
producer writes. The sample projects were mounted at `/work`, so the paths in the reports are
paths inside those containers.

| Files | Producer |
| --- | --- |
| `pytest-*.xml` | pytest 9.2.0 with pytest-rerunfailures 16.7 on Python 3.12 (`--junitxml`, and `--reruns 2` for the rerun) |
| `pytest-subtests-*.xml` | The same versions on 2026-12-22, for tests with subtests (`--reruns 2` for the rerun) |
| `pytest-7-subtests-pass.xml` | pytest 7.4.4 with pytest-subtests 0.13.1 on Python 3.12, on 2026-12-22 |
| `surefire-*.xml`, `failsafe-*.xml` | Maven 3.9.16 with maven-surefire-plugin and maven-failsafe-plugin 3.5.2, JUnit Jupiter 5.11.4, Java 17 (`-Dsurefire.rerunFailingTestsCount=2` for the rerun) |
| `gradle-*.xml` | Gradle 8.11.1 with the plugin `org.gradle.test-retry` 1.6.2, JUnit Jupiter 5.11.4, Java 17 (`maxRetries = 2` for the reruns, and `mergeReruns = true` for `gradle-rerun-merged.xml`) |
| `vitest-*.xml` | Vitest 3.2.7 on Node 22 (`--reporter=junit`, and `--retry=2` for the rerun) |

In every family `pass` is a suite that passed, `fail` one with a failing case, `skip` one whose
cases were all skipped and `rerun` one where a case failed first and passed when it was run again.

What the tools do with an empty selection differs, and the fixtures keep what each really left:

- pytest exits 5 and writes a report with `tests="0"` (`pytest-empty.xml`).
- Vitest exits 1 and writes a report with `tests="0"` (`vitest-empty.xml`).
- Maven exits 0 with `-Dsurefire.failIfNoSpecifiedTests=false` and writes no report at all.
- Gradle exits 1 and writes no report.

For the last two there is nothing real to keep. `surefire-zero.synthetic.xml` and
`gradle-zero.synthetic.xml` are derived by hand from the passing reports of the same tool, with the
cases removed and the counts set to zero. They stand for a report with no case that another
configuration could leave, and no tool wrote them.

Three things the reports show that the checker depends on:

- A rerun looks different in each producer: Surefire and a merged Gradle report add a
  `flakyFailure` element to the case; Gradle without merging and pytest list the case once per
  run; and pytest counts it once in the `tests` attribute of the suite, so without subtests the
  attribute is lower than the number of cases.
- `vitest-rerun.xml` shows nothing. A case that failed and then passed on a retry is written as one
  passing case, in Vitest 3.0.6 and 3.2.7 alike, and neither the JSON report nor the console says
  more. No reader of that report can find the retry, which is why a project that tests with Vitest
  gets a separate check that fails when a retry is configured.
- `vitest-same-names.xml` lists three pairs of different tests that share a name, and no rerun.
- pytest counts every subtest in the `tests` attribute and lists only the case that ran it. A failed or
  skipped subtest is one more mark in that case, a passed one leaves no trace. In
  `pytest-subtests-rerun.xml` one passed subtest makes up for the rerun that is missing in the count,
  so the count looks as if nothing had been run again.

`failsafe-summary.xml` is the summary file that Failsafe writes beside its reports. Its root is
`failsafe-summary`, which is no test report, and the checker refuses it as one.
