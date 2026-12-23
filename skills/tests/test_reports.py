"""Rules 3 to 5 of the plan's D6 on reports that the four producers really wrote."""
import json
import os
import shutil
import tempfile
import unittest

import support
from support import check

# Report files per producer. A "synthetic" zero-case file is derived from the real passing
# report: Surefire wrote no file and Gradle failed when the selection was empty.
PRODUCERS = {
    "surefire": {"pass": "surefire-pass.xml", "fail": "surefire-fail.xml", "zero": "surefire-zero.synthetic.xml",
                 "skip": "surefire-skip.xml", "rerun": "surefire-rerun.xml"},
    "gradle": {"pass": "gradle-pass.xml", "fail": "gradle-fail.xml", "zero": "gradle-zero.synthetic.xml",
               "skip": "gradle-skip.xml", "rerun": "gradle-rerun.xml"},
    "pytest": {"pass": "pytest-pass.xml", "fail": "pytest-fail.xml", "zero": "pytest-empty.xml",
               "skip": "pytest-skip.xml", "rerun": "pytest-rerun.xml"},
    "vitest": {"pass": "vitest-pass.xml", "fail": "vitest-fail.xml", "zero": "vitest-empty.xml",
               "skip": "vitest-skip.xml", "rerun": "vitest-rerun.xml"},
}


UNIT = "scope unit of check tests"


def judged(patterns, before=None, seen=None, shared=None):
    """Judge one scope on the files as they are now, which its step is taken to have just written."""
    return check.judge_scope({"name": "unit", "reports": patterns}, UNIT,
                             seen or support.seen(UNIT, patterns, before), shared)


def scope_of(*files):
    return judged([os.path.join(support.REPORTS, name) for name in files])


class ProducerReports(unittest.TestCase):
    def test_a_passing_report_establishes_the_scope(self):
        for producer, files in PRODUCERS.items():
            with self.subTest(producer):
                scope = scope_of(files["pass"])
                self.assertEqual(scope["outcome"], "established", scope["reasons"])
                self.assertEqual(scope["cases"], {"executed": 2, "failed": 0, "skipped": 0, "flaky": 0})

    def test_a_failing_case_fails_the_scope_and_is_named(self):
        for producer, files in PRODUCERS.items():
            with self.subTest(producer):
                scope = scope_of(files["fail"])
                self.assertEqual(scope["outcome"], "failed")
                self.assertEqual(scope["cases"]["failed"], 1)
                self.assertTrue(any("breaks" in name for name in scope["failed_cases"]), scope["failed_cases"])

    def test_zero_cases_are_a_missing_result(self):
        for producer, files in PRODUCERS.items():
            with self.subTest(producer):
                scope = scope_of(files["zero"])
                self.assertEqual(scope["outcome"], "missing")
                self.assertEqual(scope["reasons"], ["no test case ran"])

    def test_all_cases_skipped_are_a_missing_result(self):
        for producer, files in PRODUCERS.items():
            with self.subTest(producer):
                scope = scope_of(files["skip"])
                self.assertEqual(scope["outcome"], "missing")
                self.assertEqual(scope["reasons"], ["every case was skipped"])
                self.assertEqual(scope["cases"]["skipped"], 2)

    def test_a_rerun_that_passed_is_flaky_where_the_report_records_it(self):
        for producer in ("surefire", "gradle", "pytest"):
            with self.subTest(producer):
                scope = scope_of(PRODUCERS[producer]["rerun"])
                self.assertEqual(scope["outcome"], "flaky")
                self.assertEqual(scope["cases"]["flaky"], 1)
                self.assertEqual(scope["cases"]["failed"], 0)
                self.assertTrue(any("flaky" in name.lower() for name in scope["flaky_cases"]), scope["flaky_cases"])

    def test_gradle_reruns_merged_into_one_case_are_flaky_too(self):
        self.assertEqual(scope_of("gradle-rerun-merged.xml")["outcome"], "flaky")

    def test_vitest_report_does_not_show_a_rerun(self):
        # A limit, not a feature: this is the report Vitest 3.2.7 wrote for a test that failed
        # once and passed on its retry. Nothing in it tells, so the checker cannot either, and
        # a generated pipeline guards against retries with a check of its own.
        with open(os.path.join(support.REPORTS, "vitest-rerun.xml"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(text.count('name="flaky"'), 1)
        self.assertNotIn("<failure", text)
        scope = scope_of("vitest-rerun.xml")
        self.assertEqual(scope["outcome"], "established")
        self.assertEqual(scope["cases"]["flaky"], 0)

    def test_failsafe_writes_the_surefire_shape(self):
        self.assertEqual(scope_of("failsafe-pass.xml")["outcome"], "established")

    def test_a_passing_report_never_covers_a_failing_one(self):
        scope = scope_of("pytest-pass.xml", "pytest-fail.xml")
        self.assertEqual(scope["outcome"], "failed")
        self.assertEqual(scope["cases"]["executed"], 4)


class ReadJUnit(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def report(self, text, name="report.xml"):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_an_unsupported_root_is_refused(self):
        cases, problem = check.read_junit(os.path.join(support.REPORTS, "failsafe-summary.xml"))
        self.assertIsNone(cases)
        self.assertEqual(problem, "unsupported report: its root element is <failsafe-summary>")
        scope = scope_of("failsafe-summary.xml")
        self.assertEqual(scope["outcome"], "missing")
        self.assertEqual(scope["reports"][0]["state"], "unreadable")

    def test_malformed_xml_is_a_missing_result(self):
        path = self.report("<testsuite><testcase name='a'></testsuite>")
        self.assertIn("malformed XML", check.read_junit(path)[1])
        self.assertEqual(judged([path])["outcome"], "missing")

    def test_an_encoding_that_python_does_not_know_is_malformed_and_no_crash(self):
        path = self.report('<?xml version="1.0" encoding="x-no-such-encoding"?><testsuite><testcase name="a"/>'
                           '</testsuite>')
        self.assertIn("malformed XML", check.read_junit(path)[1])
        scope = judged([path])
        self.assertEqual((scope["outcome"], scope["reports"][0]["state"]), ("missing", "unreadable"))

    def test_a_failure_is_kept_when_a_later_listing_of_the_case_is_skipped(self):
        path = self.report('<testsuite tests="3" failures="1"><testcase classname="c" name="t"><failure/></testcase>'
                           '<testcase classname="c" name="t"><skipped/></testcase>'
                           '<testcase classname="c" name="other"/></testsuite>')
        self.assertEqual(sorted(check.read_junit(path)[0]), [("c.other", "passed"), ("c.t", "failed")])
        scope = judged([path])
        self.assertEqual((scope["outcome"], scope["failed_cases"]), ("failed", ["c.t"]))
        path = self.report('<testsuite><testcase classname="c" name="t"/>'
                           '<testcase classname="c" name="t"><skipped/></testcase></testsuite>', "passed.xml")
        self.assertEqual(check.read_junit(path)[0], [("c.t", "passed")])

    def test_tests_of_vitest_with_one_name_are_tests_of_their_own(self):
        both = lambda name, *states: [("t_names/names.test.js." + name, state) for state in states]
        self.assertEqual(check.read_junit(os.path.join(support.REPORTS, "vitest-same-names.xml")),
                         (both("failed and passed", "failed", "passed") + both("both passed", "passed", "passed")
                          + both("skipped and passed", "skipped", "passed"), None))
        scope = scope_of("vitest-same-names.xml")
        self.assertEqual((scope["outcome"], scope["cases"]),
                         ("failed", {"executed": 5, "failed": 1, "skipped": 1, "flaky": 0}))
        # under another name of the report a second listing stays a rerun, as Gradle writes one
        with open(os.path.join(support.REPORTS, "vitest-same-names.xml"), encoding="utf-8") as handle:
            path = self.report(handle.read().replace('name="vitest tests"', 'name="another"'))
        self.assertEqual(check.read_junit(path)[0], both("failed and passed", "flaky")
                         + both("both passed", "passed") + both("skipped and passed", "passed"))
        self.assertEqual(judged([path])["outcome"], "flaky")

    def test_a_rerun_that_ended_skipped_is_no_passing_case(self):
        # pytest lists a rerun again and counts the case once: the listing without a mark is the run that
        # was repeated, and the skip is how the case ended.
        rerun = '<testcase classname="c" name="t"/><testcase classname="c" name="t"><skipped/></testcase>'
        path = self.report('<testsuite tests="1" skipped="1" failures="0" errors="0">%s</testsuite>' % rerun)
        self.assertEqual(check.read_junit(path), ([("c.t", "skipped")], None))
        scope = judged([path])
        self.assertEqual((scope["outcome"], scope["reasons"], scope["cases"]["executed"]),
                         ("missing", ["every case was skipped"], 0))
        path = self.report('<testsuite tests="2" skipped="1">%s<testcase classname="c" name="u"/></testsuite>' % rerun,
                           "beside.xml")
        self.assertEqual(sorted(check.read_junit(path)[0]), [("c.t", "skipped"), ("c.u", "passed")])
        # two cases of one name that the suite counts as two are two cases, and the one that passed ran
        path = self.report('<testsuite tests="2" skipped="1">%s</testsuite>' % rerun, "two.xml")
        self.assertEqual(check.read_junit(path)[0], [("c.t", "passed")])

    def test_a_suite_that_declares_more_than_it_shows_is_malformed(self):
        path = self.report('<testsuite tests="2" failures="1"><testcase classname="c" name="t"/></testsuite>')
        self.assertEqual(check.read_junit(path), (None, "malformed report: <testsuite> declares 2 tests and shows 1"))
        self.assertEqual(judged([path])["outcome"], "missing")
        path = self.report('<testsuite tests="1" errors="1"><testcase classname="c" name="t"/></testsuite>')
        self.assertEqual(check.read_junit(path)[1],
                         "malformed report: <testsuite> declares 1 failures and errors and shows 0")
        path = self.report('<testsuites tests="3"><testsuite tests="1"><testcase classname="c" name="t"/></testsuite>'
                           '</testsuites>')
        self.assertEqual(check.read_junit(path)[1], "malformed report: <testsuites> declares 3 tests and shows 1")

    def test_a_suite_that_declares_less_than_it_shows_is_malformed(self):
        # nothing ran, says the suite, and a passing case is listed all the same
        path = self.report('<testsuite tests="0"><testcase classname="c" name="t"/></testsuite>')
        self.assertEqual(check.read_junit(path), (None, "malformed report: <testsuite> declares 0 tests and shows 1"))
        scope = judged([path])
        self.assertEqual((scope["outcome"], scope["cases"]["executed"], scope["reports"][0]["state"]),
                         ("missing", 0, "unreadable"))
        path = self.report('<testsuites tests="1"><testsuite tests="1"><testcase classname="c" name="a"/></testsuite>'
                           '<testsuite tests="1"><testcase classname="c" name="b"/></testsuite></testsuites>')
        self.assertEqual(check.read_junit(path)[1], "malformed report: <testsuites> declares 1 tests and shows 2")

    def test_a_case_that_the_suite_counts_as_skipped_is_not_read_as_one_that_ran(self):
        path = self.report('<testsuite tests="1" skipped="1"><testcase classname="c" name="t"/></testsuite>')
        self.assertEqual(check.read_junit(path), (None, "malformed report: <testsuite> declares 1 skipped and shows 0"))
        self.assertEqual(judged([path])["outcome"], "missing")

    def test_a_count_that_is_no_plain_number_is_malformed(self):
        for counts, reason in (('tests="\u00b2"', "<testsuite> declares tests as \u00b2, which is no number"),
                               ('tests="1" failures="-1"', "<testsuite> declares failures as -1, which is no number"),
                               ('tests="1" errors="1e3"', "<testsuite> declares errors as 1e3, which is no number"),
                               ('tests="1" skipped=""', "<testsuite> declares skipped as , which is no number")):
            with self.subTest(counts):
                path = self.report('<testsuite %s><testcase classname="c" name="t"/></testsuite>' % counts)
                self.assertEqual(check.read_junit(path), (None, "malformed report: " + reason))
        # a suite that declares nothing claims nothing, and its cases are read
        path = self.report('<testsuite><testcase classname="c" name="t"/></testsuite>')
        self.assertEqual(check.read_junit(path), ([("c.t", "passed")], None))

    def test_what_the_real_producers_declare_is_never_called_malformed(self):
        # Gradle counts a merged rerun in the suite and shows it as a mark in its case: 3 tests, 2 cases.
        for name in sorted(os.listdir(support.REPORTS)):
            if name.endswith(".xml") and name != "failsafe-summary.xml":
                self.assertIsNone(check.read_junit(os.path.join(support.REPORTS, name))[1], name)

    def test_a_dtd_is_refused(self):
        path = self.report('<!DOCTYPE testsuite [<!ENTITY a "b">]><testsuite><testcase name="a"/></testsuite>')
        self.assertEqual(check.read_junit(path)[1], "unsupported report: it declares a DTD")

    def test_a_final_failure_after_reruns_is_failed_and_not_flaky(self):
        path = self.report('<testsuite tests="2"><testcase classname="c" name="t"><failure/></testcase>'
                           '<testcase classname="c" name="t"><failure/></testcase></testsuite>')
        self.assertEqual(check.read_junit(path)[0], [("c.t", "failed")])

    def test_cases_with_one_name_that_all_passed_are_not_called_flaky(self):
        # Dynamic tests may share a display name; without a failure or a surplus case nothing reran.
        path = self.report('<testsuite tests="2"><testcase classname="c" name="t"/>'
                           '<testcase classname="c" name="t"/></testsuite>')
        self.assertEqual(check.read_junit(path)[0], [("c.t", "passed")])

    def test_a_suite_inside_a_suite_is_an_unsupported_report(self):
        # A failure in a nested suite must never be lost, and no supported producer nests suites.
        path = self.report('<testsuite tests="2" failures="1"><testcase classname="c" name="a"/><testsuite>'
                           '<testcase classname="c" name="b"><failure/></testcase></testsuite></testsuite>')
        self.assertEqual(check.read_junit(path), (None, "unsupported report: a <testsuite> inside a <testsuite>"))
        scope = judged([path])
        self.assertEqual((scope["outcome"], scope["reports"][0]["state"]), ("missing", "unreadable"))
        for text, reason in (
                ('<testsuites><testsuite><testsuite><testcase classname="c" name="a"><failure/></testcase>'
                 '</testsuite><testcase classname="c" name="b"/></testsuite></testsuites>',
                 "a <testsuite> inside a <testsuite>"),
                ('<testsuites><testsuites><testsuite><testcase name="a"/></testsuite></testsuites></testsuites>',
                 "a <testsuites> inside a <testsuites>"),
                ('<testsuites><testcase name="a"/></testsuites>', "a <testcase> inside a <testsuites>"),
                ('<testsuite><properties><testcase name="a"><failure/></testcase></properties>'
                 '<testcase name="b"/></testsuite>', "a <testcase> inside a <properties>")):
            with self.subTest(reason):
                self.assertEqual(check.read_junit(self.report(text)), (None, "unsupported report: " + reason))


class PytestSubtests(unittest.TestCase):
    """pytest counts every subtest and lists only the case that ran it."""
    PASS = "pytest-subtests-pass.xml"

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def changed(self, name, *pairs):
        """A copy of a real report with some of its text replaced."""
        path = os.path.join(self.dir, name)
        with open(os.path.join(support.REPORTS, name), encoding="utf-8") as handle:
            text = handle.read()
        for old, new in pairs:
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_each_real_report_is_read_and_the_difference_is_told(self):
        for name, outcome, cases, unlisted in (
                (self.PASS, "established", (3, 0, 0, 0), 6),  # two of the cases share the name test_loop
                ("pytest-7-subtests-pass.xml", "established", (3, 0, 0, 0), 3),
                ("pytest-subtests-fail.xml", "failed", (2, 1, 0, 0), 3),
                ("pytest-subtests-skip.xml", "established", (1, 0, 1, 0), 3),
                ("pytest-subtests-rerun.xml", "flaky", (2, 0, 0, 1), None),
                ("pytest-pass.xml", "established", (2, 0, 0, 0), None)):
            with self.subTest(name):
                scope = scope_of(name)
                self.assertEqual(scope["outcome"], outcome, scope["reasons"])
                self.assertEqual(scope["cases"], dict(zip(("executed", "failed", "skipped", "flaky"), cases)))
                self.assertEqual(scope["reports"][0].get("unlisted"), unlisted)
        self.assertEqual(scope_of("pytest-subtests-fail.xml")["failed_cases"], ["test_breaks.test_breaks"])

    def test_a_rerun_is_flaky_whatever_the_subtests_do_to_the_count(self):
        for count in ("2", "3", "7"):  # less than the three listings, as many, and more
            path = self.changed("pytest-subtests-rerun.xml", ('tests="3"', 'tests="%s"' % count))
            self.assertEqual(dict(check.read_junit(path)[0]),
                             {"test_flaky.test_flaky": "flaky", "test_flaky.test_loop": "passed"}, count)
            self.assertEqual(judged([path])["outcome"], "flaky", count)

    def test_two_cases_that_read_the_same_are_no_rerun(self):
        path = os.path.join(self.dir, "names.xml")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write('<testsuites name="pytest tests"><testsuite name="pytest" tests="2">'
                         '<testcase classname="test_api" name="TestUser.test_ok"/>'
                         '<testcase classname="test_api.TestUser" name="test_ok"/></testsuite></testsuites>')
        self.assertEqual(check.read_junit(path), ([("test_api.TestUser.test_ok", "passed")] * 2, None))

    def test_the_other_bounds_of_the_counts_stay(self):
        skip = "pytest-subtests-skip.xml"  # two cases, one of them with two skipped subtests
        self.assertIsNone(check.read_junit(self.changed(skip, ('tests="5"', 'tests="3"')))[1])
        for pairs, reason in (([('tests="5"', 'tests="2"')], "declares 2 tests and shows 3"),
                              ([('skipped="2"', 'skipped="3"')], "declares 3 skipped and shows 2"),
                              ([('failures="0"', 'failures="1"')], "declares 1 failures and errors and shows 0")):
            self.assertEqual(check.read_junit(self.changed(skip, *pairs)),
                             (None, "malformed report: <testsuite> " + reason))
        # a mark of a rerun, which pytest does not write, does not loosen them
        path = self.changed(skip, ('tests="5"', 'tests="2"'), ('name="test_loop" time="0.005">',
                                                               'name="test_loop" time="0.005"><flakyFailure/>'))
        self.assertEqual(check.read_junit(path)[1], "malformed report: <testsuite> declares 2 tests and shows 3")
        path = self.changed("pytest-empty.xml", ('tests="0"', 'tests="3"'))
        self.assertEqual(check.read_junit(path)[1], "malformed report: <testsuite> declares 3 tests and shows 0")

    def test_only_a_report_in_the_shape_of_pytest_may_count_more_than_it_lists(self):
        named, suite, end = '<testsuites name="pytest tests">', '<testsuite name="pytest" ', "</testsuites>"
        # the name of the suite is the project's choice, where the root has the name that pytest gives it
        path = self.changed(self.PASS, (suite, '<testsuite name="unit" '))
        self.assertEqual(judged([path])["outcome"], "established")
        other = '<testsuite name="other" tests="1"><testcase classname="o" name="t"/></testsuite>'
        for title, pairs in (
                ("another root name", [(named, '<testsuites name="all tests">')]),
                ("a root with counts of its own", [(named, '<testsuites name="pytest tests" tests="9">')]),
                ("a second suite", [(end, other + end)]),
                ("no root name and another suite name", [(named, "<testsuites>"), (suite, '<testsuite name="unit" ')]),
                ("no root above the suite", [(named, ""), (end, "")])):
            with self.subTest(title):
                path = self.changed(self.PASS, *pairs)
                self.assertEqual(check.read_junit(path)[1],
                                 "malformed report: <testsuite> declares 9 tests and shows 3")
                self.assertEqual(judged([path])["outcome"], "missing")


class Freshness(unittest.TestCase):
    """Rules 2 and 4: a report counts for the step that wrote it, and only while it stays as that step left it."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.path = os.path.join(self.dir, "TEST-unit.xml")
        shutil.copyfile(os.path.join(support.REPORTS, "surefire-pass.xml"), self.path)
        self.patterns = [os.path.join(self.dir, "TEST-*.xml")]

    def touch(self, path):
        info = os.stat(path)
        os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns + 1_000_000_000))

    def test_a_report_that_its_step_did_not_rewrite_is_stale(self):
        scope = judged(self.patterns, before=check.observe_reports(self.patterns))
        self.assertEqual(scope["outcome"], "missing")
        self.assertEqual(scope["reasons"], ["stale: each report existed before its step ran, and the step did not "
                                            "rewrite it"])
        self.assertEqual(scope["reports"][0]["state"], "stale")

    def test_the_same_bytes_written_again_are_fresh(self):
        before = check.observe_reports(self.patterns)
        self.touch(self.path)
        self.assertEqual(judged(self.patterns, before=before)["outcome"], "established")

    def test_a_missing_report_is_a_missing_result(self):
        os.remove(self.path)
        scope = judged(self.patterns)
        self.assertEqual(scope["outcome"], "missing")
        self.assertIn("no report matches", scope["reasons"][0])

    def test_a_stale_report_beside_a_fresh_one_is_left_out(self):
        other = os.path.join(self.dir, "TEST-other.xml")
        shutil.copyfile(os.path.join(support.REPORTS, "surefire-fail.xml"), other)
        scope = judged(self.patterns, before=check.observe_reports([other]))
        self.assertEqual(scope["outcome"], "established")
        self.assertEqual(sorted(item["state"] for item in scope["reports"]), ["fresh", "stale"])

    def test_a_step_that_was_not_observed_is_credited_with_nothing(self):
        why = [self.path + " cannot be credited: its step was not observed before and after it ran"]
        after = support.seen(UNIT, self.patterns)["after"]
        for seen in (None, {}, {"after": after},  # the observation before the step failed, and the file was there
                     {"before": after}, {"before": None, "after": after}, {"before": {"reports": []}, "after": after},
                     {"before": {"reports": {"scope other of check tests": {}}}, "after": after}):
            with self.subTest(seen=sorted(seen or ())):
                scope = check.judge_scope({"name": "unit", "reports": self.patterns}, UNIT, seen)
                self.assertEqual((scope["outcome"], scope["reports"][0]["state"]), ("missing", "unobserved"))
                self.assertEqual((scope["reasons"], scope["cases"]["executed"]), (why, 0))

    def test_a_directory_that_could_not_be_listed_is_no_observed_absence(self):
        real = os.scandir

        def refused(path="."):
            raise PermissionError(13, "Permission denied", str(path))

        self.addCleanup(setattr, os, "scandir", real)
        os.scandir = refused
        self.assertEqual(check.matches(self.patterns), [])  # glob reads such a directory as an empty one
        with self.assertRaises(PermissionError):
            check.observe_reports(self.patterns)
        with self.assertRaises(PermissionError):
            check.observe_reports([os.path.join(os.path.dirname(self.dir), "*", "TEST-*.xml")])
        os.scandir = real
        self.assertEqual(len(check.observe_reports(self.patterns)), 1)
        # a directory or a file that is not there is an absence, and no error
        self.assertEqual(check.observe_reports([os.path.join(self.dir, "none", "TEST-*.xml"),
                                                os.path.join(self.dir, "none.xml"),
                                                os.path.join(self.path, "TEST-*.xml")]), {})

    def test_a_report_that_could_not_be_inspected_is_no_observed_absence(self):
        real = os.stat

        def refused(path, *args, **more):
            if os.path.basename(str(path)) == "TEST-unit.xml":
                raise PermissionError(13, "Permission denied", str(path))
            return real(path, *args, **more)

        self.addCleanup(setattr, os, "stat", real)
        os.stat = refused  # the directory can be listed, and the file in it cannot be looked at
        self.assertEqual(check.matches(self.patterns), [])
        with self.assertRaises(PermissionError):
            check.observe_reports(self.patterns)
        with self.assertRaises(PermissionError):
            check.observe_reports([self.path])  # named without a pattern
        os.stat = real
        before = {}  # what an observation that swallowed the error would have noted
        self.assertEqual(judged(self.patterns, before=before)["outcome"], "established")  # hence the error
        seen = {"after": support.seen(UNIT, self.patterns)["after"]}  # and what is noted now: one side only
        scope = judged(self.patterns, seen=seen)
        self.assertEqual((scope["outcome"], scope["cases"]["executed"]), ("missing", 0))

    def test_patterns_select_what_a_shell_would(self):
        for name in ("a/TEST-one.xml", "a/b/TEST-two.xml", "a/.hidden/TEST-three.xml", "a/notes.txt", "c/TEST-four.xml"):
            os.makedirs(os.path.join(self.dir, os.path.dirname(name)), exist_ok=True)
            with open(os.path.join(self.dir, name), "w", encoding="utf-8") as handle:
                handle.write("<testsuite/>")

        def found(pattern):
            return [os.path.relpath(path, self.dir) for path in check.matches([os.path.join(self.dir, pattern)], True)]

        self.assertEqual(found("a/TEST-*.xml"), ["a/TEST-one.xml"])
        self.assertEqual(found("*/TEST-*.xml"), ["a/TEST-one.xml", "c/TEST-four.xml"])
        self.assertEqual(found("**/TEST-*.xml"), ["TEST-unit.xml", "a/TEST-one.xml", "a/b/TEST-two.xml",
                                                  "c/TEST-four.xml"])
        self.assertEqual(found("a/**/TEST-t[vw]o.xml"), ["a/b/TEST-two.xml"])
        self.assertEqual(found("a/.hidden/TEST-?????.xml"), ["a/.hidden/TEST-three.xml"])
        self.assertEqual(found("./a//b/../b/TEST-two.xml"), ["a/b/TEST-two.xml"])
        self.assertEqual(found("a/**"), ["a/TEST-one.xml", "a/b/TEST-two.xml", "a/notes.txt"])
        self.assertEqual(found("a"), [])  # a directory is no report
        self.assertEqual(found("none/*.xml") + found("a/TEST-one.xml/x") + found("a/none.xml"), [])
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.dir)
        self.assertEqual(check.matches(["a/TEST-*.xml", "./a/TEST-one.xml"], True), ["a/TEST-one.xml"])

    def test_a_daemon_that_does_not_answer_is_no_observed_absence_of_an_image(self):
        answers = {"gone": (1, "", "Error: No such image: gone"), "there": (0, "sha256:" + "ab" * 32, ""),
                   "down": (1, "", "Cannot connect to the Docker daemon at unix:///var/run/docker.sock.")}
        real = check.docker
        self.addCleanup(setattr, check, "docker", real)
        check.docker = lambda args, timeout=900: answers[args[-1]]
        self.assertEqual([check.local_image(ref, strict=True) for ref in ("gone", "there", None)],
                         [None, "sha256:" + "ab" * 32, None])
        self.assertIsNone(check.local_image("down"))  # a push finds nothing to push, which is safe
        with self.assertRaises(RuntimeError) as refused:
            check.local_image("down", strict=True)
        self.assertIn("the daemon did not say whether the image down exists", str(refused.exception))

    def test_a_report_that_another_command_wrote_later_is_not_credited_to_the_step(self):
        os.remove(self.path)
        seen = support.seen(UNIT, self.patterns)  # the step ended, and it had written nothing
        shutil.copyfile(os.path.join(support.REPORTS, "surefire-pass.xml"), self.path)
        scope = judged(self.patterns, seen=seen)
        self.assertEqual((scope["outcome"], scope["reports"][0]["state"]), ("missing", "late"))
        self.assertEqual(scope["reasons"], [self.path + " was written after its step ended"])
        # beside a report of the step itself it is left out, as a stale one is
        own = os.path.join(self.dir, "TEST-own.xml")
        shutil.copyfile(os.path.join(support.REPORTS, "surefire-pass.xml"), own)
        os.remove(self.path)
        seen = support.seen(UNIT, self.patterns)
        shutil.copyfile(os.path.join(support.REPORTS, "surefire-fail.xml"), self.path)
        scope = judged(self.patterns, seen=seen)
        self.assertEqual((scope["outcome"], sorted(item["state"] for item in scope["reports"])),
                         ("established", ["fresh", "late"]))

    def test_a_report_that_was_changed_after_its_step_is_no_evidence_of_it(self):
        own = os.path.join(self.dir, "TEST-own.xml")
        shutil.copyfile(os.path.join(support.REPORTS, "surefire-pass.xml"), own)
        seen = support.seen(UNIT, self.patterns)
        shutil.copyfile(os.path.join(support.REPORTS, "surefire-fail.xml"), self.path)  # other bytes
        scope = judged(self.patterns, seen=seen)
        self.assertEqual(scope["outcome"], "missing")  # although the other report of the step is intact
        self.assertEqual(scope["reasons"], [self.path + " was changed after its step ended"])
        self.assertEqual(sorted(item["state"] for item in scope["reports"]), ["fresh", "replaced"])
        seen = support.seen(UNIT, self.patterns)
        self.touch(self.path)  # the same bytes, written again by something else
        self.assertEqual(judged(self.patterns, seen=seen)["reports"][1]["state"], "replaced")

    def test_a_report_that_was_removed_after_its_step_is_no_evidence_of_it(self):
        own = os.path.join(self.dir, "TEST-own.xml")
        shutil.copyfile(os.path.join(support.REPORTS, "surefire-pass.xml"), own)
        seen = support.seen(UNIT, self.patterns)
        os.remove(self.path)
        scope = judged(self.patterns, seen=seen)
        self.assertEqual(scope["outcome"], "missing")
        self.assertEqual(scope["reasons"], [self.path + " was removed after its step ended"])
        self.assertEqual([(item["path"], item["state"]) for item in scope["reports"]],
                         [(own, "fresh"), (self.path, "removed")])


class JudgeCheck(unittest.TestCase):
    """A check as a whole: the step's exit status, its command and every scope."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.good = os.path.join(support.REPORTS, "pytest-pass.xml")
        self.check = {"name": "tests", "kind": "test", "mode": "mandatory", "step": "tests",
                      "scopes": [{"name": "unit", "reports": [self.good]}]}

    def step(self, **change):
        step = {"name": "tests", "command": "run", "exit": 0, "seconds": 1, "state": "as recorded"}
        step.update(change)
        return {"tests": step}

    def observed(self, item=None):
        """Around the step: nothing before it, and after it every report that its check expects."""
        after = {claimant: check.observe_reports(patterns)
                 for claimant, patterns in check.claims({"checks": [item or self.check]})}
        return {"tests": {"before": {"reports": {claimant: {} for claimant in after}, "images": {}},
                          "after": {"reports": after, "images": {}}}}

    def judge(self, steps, item=None, shared=None):
        return check.judge_check(item or self.check, steps, self.observed(item), None, shared)

    def test_established(self):
        result = self.judge(self.step())
        self.assertEqual((result["outcome"], result["reasons"]), ("established", []))

    def test_one_scope_passes_and_the_other_has_no_report(self):
        self.check["scopes"].append({"name": "serial", "reports": [os.path.join(support.REPORTS, "none-*.xml")]})
        result = self.judge(self.step())
        self.assertEqual(result["outcome"], "missing")
        self.assertEqual([scope["outcome"] for scope in result["scopes"]], ["established", "missing"])
        self.assertTrue(result["reasons"][0].startswith("scope serial: no report matches"))

    def test_a_non_zero_exit_fails_whatever_the_report_says(self):
        result = self.judge(self.step(exit=3))
        self.assertEqual(result["outcome"], "failed")
        self.assertEqual(result["reasons"], ['step "tests" exited 3'])

    def test_a_step_without_an_exit_status_failed(self):
        self.assertEqual(self.judge(self.step(exit=None))["outcome"], "failed")

    def test_a_changed_command_is_not_counted_as_established(self):
        self.assertEqual(self.judge(self.step(state="changed"))["outcome"], "changed")

    def test_a_step_that_did_not_run_is_a_missing_result(self):
        result = check.judge_check(self.check, {}, {}, None)  # the report is there, and no step wrote it
        self.assertEqual(result["outcome"], "missing")
        self.assertEqual(result["reasons"][0], 'step "tests" did not run')
        self.assertEqual(result["scopes"][0]["reports"][0]["state"], "unobserved")

    def test_a_report_that_two_scopes_claim_is_credited_to_neither(self):
        other = os.path.join(support.REPORTS, "surefire-pass.xml")
        self.check["scopes"] = [{"name": "customers", "reports": [self.good]},
                                {"name": "vets", "reports": [self.good, other]}]
        shared = check.shared_reports({"checks": [self.check]})
        self.assertEqual(shared, {os.path.realpath(self.good): ["scope customers of check tests",
                                                                "scope vets of check tests"]})
        result = self.judge(self.step(), shared=shared)
        customers, vets = result["scopes"]
        self.assertEqual((customers["outcome"], customers["cases"]["executed"]), ("missing", 0))
        self.assertEqual(customers["reasons"], [
            "%s is claimed by scope customers of check tests and scope vets of check tests, and a report is "
            "credited to one scope only" % self.good])
        self.assertEqual([item["state"] for item in vets["reports"]], ["shared", "fresh"])
        self.assertEqual(vets["outcome"], "established")  # on its own report alone
        self.assertEqual(result["outcome"], "missing")
        self.assertEqual(check.shared_reports({"checks": [dict(self.check, mode="off")]}), {})

    def test_a_failure_in_a_report_that_two_scopes_claim_is_lost_by_neither(self):
        # Each scope has a passing report of its own, and both patterns also match a report with a failed case.
        for name, source in (("TEST-owners-only.xml", "pytest-pass.xml"), ("TEST-only-vets.xml", "surefire-pass.xml"),
                             ("TEST-owners-vets.xml", "pytest-fail.xml")):
            shutil.copyfile(os.path.join(support.REPORTS, source), os.path.join(self.dir, name))
        both = os.path.join(self.dir, "TEST-owners-vets.xml")
        self.check["scopes"] = [{"name": "owners", "reports": [os.path.join(self.dir, "TEST-owners-*.xml")]},
                                {"name": "vets", "reports": [os.path.join(self.dir, "TEST-only-vets.xml")]}]
        result = self.judge(self.step(), shared=check.shared_reports({"checks": [self.check]}))
        self.assertEqual([scope["outcome"] for scope in result["scopes"]], ["failed", "established"])  # one claimant
        self.check["scopes"][1]["reports"] = [os.path.join(self.dir, "TEST-*-vets.xml")]
        shared = check.shared_reports({"checks": [self.check]})
        self.assertEqual(list(shared), [os.path.realpath(both)])
        result = self.judge(self.step(), shared=shared)
        self.assertEqual(result["outcome"], "failed")
        for scope in result["scopes"]:
            self.assertEqual((scope["outcome"], scope["cases"]), ("failed", {"executed": 2, "failed": 0, "skipped": 0,
                                                                             "flaky": 0}), scope["name"])
            self.assertEqual(scope["reasons"], ["failed in a report that another scope claims too: "
                                                "t_fail.test_bad.test_breaks in " + both])
        # a shared report whose cases all passed still counts for neither, and blocks neither
        shutil.copyfile(os.path.join(support.REPORTS, "pytest-pass.xml"), both)
        result = self.judge(self.step(), shared=shared)
        self.assertEqual([(scope["outcome"], scope["cases"]["executed"]) for scope in result["scopes"]],
                         [("established", 2), ("established", 2)])
        # and one that cannot be read tells nothing: neither scope is established
        with open(both, "w", encoding="utf-8") as handle:
            handle.write("<testsuite>")
        result = self.judge(self.step(), shared=shared)
        self.assertEqual([scope["outcome"] for scope in result["scopes"]], ["missing", "missing"])

    def test_what_the_step_did_to_a_report_counts_before_who_claims_it(self):
        for name, source in (("TEST-owners-only.xml", "pytest-pass.xml"), ("TEST-only-vets.xml", "surefire-pass.xml"),
                             ("TEST-owners-vets.xml", "pytest-fail.xml")):
            shutil.copyfile(os.path.join(support.REPORTS, source), os.path.join(self.dir, name))
        both = os.path.join(self.dir, "TEST-owners-vets.xml")
        self.check["scopes"] = [{"name": "owners", "reports": [os.path.join(self.dir, "TEST-owners-*.xml")]},
                                {"name": "vets", "reports": [os.path.join(self.dir, "TEST-*-vets.xml")]}]
        shared = check.shared_reports({"checks": [self.check]})

        def states(result):
            return [(scope["outcome"], [item["state"] for item in scope["reports"]
                                        if item["path"] == both]) for scope in result["scopes"]]

        # the step wrote the failure, and a later command wrote a passing report over it: the failure is
        # gone and what stands there is no evidence of the step
        observed = self.observed()
        shutil.copyfile(os.path.join(support.REPORTS, "pytest-pass.xml"), both)
        result = check.judge_check(self.check, self.step(), observed, None, shared)
        self.assertEqual(states(result), [("missing", ["replaced"]), ("missing", ["replaced"])])
        self.assertEqual(result["scopes"][0]["reasons"], [both + " was changed after its step ended"])
        os.remove(both)
        result = check.judge_check(self.check, self.step(), observed, None, shared)
        self.assertEqual([scope["outcome"] for scope in result["scopes"]], ["missing", "missing"])
        self.assertEqual(result["scopes"][1]["reasons"], [both + " was removed after its step ended"])
        # a failure that was there before the step and that the step did not rewrite is no failure of this run
        shutil.copyfile(os.path.join(support.REPORTS, "pytest-fail.xml"), both)
        observed = self.observed()
        for claimant, after in observed["tests"]["after"]["reports"].items():
            observed["tests"]["before"]["reports"][claimant] = {os.path.realpath(both): after[os.path.realpath(both)]}
        result = check.judge_check(self.check, self.step(), observed, None, shared)
        self.assertEqual(states(result), [("established", ["stale"]), ("established", ["stale"])])
        self.assertEqual([scope["cases"]["executed"] for scope in result["scopes"]], [2, 2])
        # and one that appeared after the step ended is not the step's either
        for claimant, after in observed["tests"]["after"]["reports"].items():
            observed["tests"]["before"]["reports"][claimant] = {}
            del after[os.path.realpath(both)]
        result = check.judge_check(self.check, self.step(), observed, None, shared)
        self.assertEqual(states(result), [("established", ["late"]), ("established", ["late"])])

    def test_one_file_under_two_spellings_of_its_path_is_shared_all_the_same(self):
        linked = os.path.join(self.dir, "linked")
        os.symlink(support.REPORTS, linked)
        spellings = {"plain": self.good,
                     "dotted": os.path.join(support.REPORTS, ".", "pytest-pas?.xml"),
                     "symlinked": os.path.join(linked, "pytest-pass.xml")}
        for name, pattern in list(spellings.items())[1:]:
            with self.subTest(name):
                self.check["scopes"] = [{"name": "plain", "reports": [self.good]},
                                        {"name": name, "reports": [pattern]}]
                self.assertTrue(os.path.samefile(self.good, check.matches([pattern])[0]))
                shared = check.shared_reports({"checks": [self.check]})
                self.assertEqual(list(shared), [os.path.realpath(self.good)])
                result = self.judge(self.step(), shared=shared)
                self.assertEqual([(scope["outcome"], scope["cases"]["executed"]) for scope in result["scopes"]],
                                 [("missing", 0), ("missing", 0)])
        # one scope that names its file twice reads it once, and shares it with nobody
        self.check["scopes"] = [{"name": "unit", "reports": list(spellings.values())}]
        self.assertEqual(check.shared_reports({"checks": [self.check]}), {})
        self.assertEqual(self.judge(self.step())["scopes"][0]["cases"]["executed"], 2)
        # two names of one file (a hard link) are one file
        first, second = os.path.join(self.dir, "TEST-a.xml"), os.path.join(self.dir, "TEST-b.xml")
        shutil.copyfile(self.good, first)
        os.link(first, second)
        self.check["scopes"] = [{"name": "a", "reports": [first]}, {"name": "b", "reports": [second]}]
        shared = check.shared_reports({"checks": [self.check]})
        self.assertEqual(sorted(shared), sorted(os.path.realpath(path) for path in (first, second)))
        self.assertEqual([scope["outcome"] for scope in self.judge(self.step(), shared=shared)["scopes"]],
                         ["missing", "missing"])

    def test_an_analysis_check_needs_its_expected_report(self):
        analysis = {"name": "lint", "kind": "analysis", "mode": "advisory", "step": "tests",
                    "reports": [os.path.join(support.REPORTS, "none.txt")]}
        result = self.judge(self.step(), analysis)
        self.assertEqual((result["outcome"], result["reasons"]),
                         ("missing", ['step "tests" wrote no report that matches ' + analysis["reports"][0]]))
        analysis["reports"] = [self.good]
        self.assertEqual(self.judge(self.step(), analysis)["outcome"], "established")
        self.assertEqual(check.judge_check(analysis, self.step(), {}, None)["outcome"], "missing")  # not its step's
        del analysis["reports"]
        self.assertEqual(self.judge(self.step(), analysis)["outcome"], "established")

    def test_an_analysis_report_that_did_not_last_is_not_made_good_by_another(self):
        kept, lost = os.path.join(self.dir, "lint-a.txt"), os.path.join(self.dir, "lint-b.txt")
        for path in (kept, lost):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("clean\n")
        analysis = {"name": "lint", "kind": "analysis", "mode": "mandatory", "step": "tests",
                    "reports": [os.path.join(self.dir, "lint-*.txt")]}
        observed = self.observed(analysis)
        self.assertEqual(check.judge_check(analysis, self.step(), observed, None)["outcome"], "established")
        os.remove(lost)
        result = check.judge_check(analysis, self.step(), observed, None)
        self.assertEqual((result["outcome"], result["reasons"]),
                         ("missing", [lost + " was removed after its step ended"]))


class SbomSubjects(unittest.TestCase):
    DIGEST = "sha256:" + "ab" * 32
    OTHER = "sha256:" + "cd" * 32

    def test_spdx_names_the_described_package(self):
        document = {"spdxVersion": "SPDX-2.3", "SPDXID": "SPDXRef-DOCUMENT", "packages": [
            {"SPDXID": "SPDXRef-image", "versionInfo": self.DIGEST},
            {"SPDXID": "SPDXRef-other", "versionInfo": "sha256:" + "cd" * 32}],
            "relationships": [{"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES",
                               "relatedSpdxElement": "SPDXRef-image"}]}
        self.assertEqual(check.sbom_subjects(document), ("spdx", [[self.DIGEST]]))

    def test_a_package_that_says_the_document_describes_it_is_a_subject_too(self):
        # the same relationship, written from the other end
        document = json.loads(support.spdx("pair", self.DIGEST))
        document["packages"].append({"SPDXID": "SPDXRef-second", "versionInfo": self.OTHER})
        for kind in ("DESCRIBED_BY", "described-by"):
            document["relationships"] = [{"spdxElementId": "SPDXRef-second", "relationshipType": kind,
                                          "relatedSpdxElement": "SPDXRef-DOCUMENT"}]
            self.assertEqual(check.sbom_subjects(document), ("spdx", [[self.DIGEST], [self.OTHER]]))

    def test_cyclonedx_names_its_component(self):
        document = {"bomFormat": "CycloneDX", "specVersion": "1.6",
                    "metadata": {"component": {"version": self.DIGEST}}}
        self.assertEqual(check.sbom_subjects(document), ("cyclonedx", [[self.DIGEST]]))

    def test_a_statement_that_wraps_an_sbom_is_not_read(self):
        # Its subject would come from the envelope and not from the SBOM inside, which nothing here checks.
        document = {"_type": "https://in-toto.io/Statement/v1", "predicateType": "https://spdx.dev/Document",
                    "predicate": json.loads(support.spdx("image", self.DIGEST)),
                    "subject": [{"digest": {"sha256": "ab" * 32}}]}
        self.assertEqual(check.sbom_subjects(document), (None, []))

    def test_each_described_package_is_a_subject_of_its_own(self):
        document = json.loads(support.spdx("pair", self.DIGEST, self.OTHER))
        self.assertEqual(check.sbom_subjects(document), ("spdx", [[self.DIGEST], [self.OTHER]]))

    def test_a_subject_that_the_document_declares_and_does_not_describe_is_refused(self):
        document = json.loads(support.spdx("image", self.DIGEST))
        document["documentDescribes"].append("SPDXRef-ghost")
        with self.assertRaises(check.Unsupported) as refused:
            check.sbom_subjects(document)
        self.assertEqual(str(refused.exception), "it describes SPDXRef-ghost, which is no package of the document")

    def test_malformed_parts_are_refused_and_never_raise_anything_else(self):
        spdx = json.loads(support.spdx("image", self.DIGEST))
        for document, reason in (
                (dict(spdx, relationships=[None]), "its relationships is not a list of objects"),
                (dict(spdx, relationships={"a": 1}), "its relationships is not a list of objects"),
                (dict(spdx, packages=[None]), "its packages is not a list of objects"),
                (dict(spdx, packages=[dict(spdx["packages"][0], SPDXID=["SPDXRef-image-0"])]),
                 "its packages do not each have an SPDXID of their own"),
                (dict(spdx, documentDescribes="SPDXRef-image-0"), "its documentDescribes is not a list"),
                (dict(spdx, packages=[dict(spdx["packages"][0], checksums=[1])]),
                 "its checksums is not a list of objects"),
                (dict(spdx, spdxVersion="nonsense"), "its spdxVersion is not a version of SPDX 2"),
                ({"spdxVersion": 2}, "its spdxVersion is not a version of SPDX 2"),
                ({"spdxVersion": "SPDX-2.3"}, "its SPDXID is not SPDXRef-DOCUMENT"),
                (dict(spdx, relationships=[{"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES"}]),
                 "one of its relationships does not name two elements and a type"),
                (dict(spdx, packages=spdx["packages"] * 2), "its packages do not each have an SPDXID of their own"),
                ({"bomFormat": "CycloneDX"}, "its specVersion is not a version of CycloneDX 1"),
                ({"bomFormat": "CycloneDX", "specVersion": "1.5"}, "it names no component as its subject"),
                ({"bomFormat": "CycloneDX", "specVersion": "1.5", "metadata": {"component": "image"}},
                 "it names no component as its subject"),
                ({"bomFormat": "CycloneDX", "specVersion": "1.5", "metadata": {"component": {"hashes": [None]}}},
                 "its hashes is not a list of objects")):
            with self.subTest(reason=reason):
                with self.assertRaises(check.Unsupported) as refused:
                    check.sbom_subjects(document)
                self.assertEqual(str(refused.exception), reason)

    def test_another_document_has_no_format(self):
        self.assertEqual(check.sbom_subjects({"packages": []}), (None, []))
        self.assertEqual(check.sbom_subjects(None), (None, []))
        self.assertEqual(check.sbom_subjects([]), (None, []))


class JudgeSbom(unittest.TestCase):
    """Rule 8: an SBOM describes one thing, and that is the runnable manifest of the image it names."""
    MINE, OTHER = "sha256:" + "ab" * 32, "sha256:" + "cd" * 32

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.report = os.path.join(self.dir, "vets.spdx.json")
        self.check = {"name": "sbom-vets", "kind": "sbom", "mode": "advisory", "step": "sbom-vets",
                      "image": "vets", "scope": "final-image", "reports": [self.report]}

    def judge(self, text, manifest=MINE):
        with open(self.report, "w", encoding="utf-8") as handle:
            handle.write(text)
        return check.judge_sbom(self.check, support.seen("check sbom-vets", [self.report]), manifest)

    def test_the_sbom_of_its_own_image_is_established(self):
        outcome, reasons, extra = self.judge(support.spdx("vets", self.MINE))
        self.assertEqual((outcome, reasons), ("established", []))
        self.assertEqual((extra["image"], extra["subject"], extra["scope"], extra["format"]),
                         ("vets", self.MINE, "final-image", "spdx"))

    def test_the_sbom_of_another_image_is_a_missing_result(self):
        outcome, reasons, extra = self.judge(support.spdx("customers", self.OTHER))
        self.assertEqual((outcome, extra["subject"]), ("missing", None))
        self.assertEqual(reasons, ["its subject is %s and not the runnable manifest %s" % (self.OTHER, self.MINE)])

    def test_an_sbom_that_names_both_images_is_credited_to_neither(self):
        for manifest in (self.MINE, self.OTHER):
            outcome, reasons, extra = self.judge(support.spdx("pair", self.MINE, self.OTHER), manifest)
            self.assertEqual((outcome, extra["subject"]), ("missing", None))
            self.assertEqual(reasons, ["it names 2 subjects, and an SBOM here describes the one image vets"])

    def test_a_second_subject_without_a_package_is_not_dropped(self):
        document = json.loads(support.spdx("vets", self.MINE))
        document["documentDescribes"].append("SPDXRef-ghost")
        outcome, reasons, extra = self.judge(json.dumps(document))
        self.assertEqual((outcome, extra["subject"]), ("missing", None))
        self.assertEqual(reasons, [self.report + " is no SBOM that can be read: it describes SPDXRef-ghost, which is "
                                                 "no package of the document"])
        self.assertEqual(extra["reports"][0]["state"], "unreadable")

    def test_a_statement_with_the_expected_subject_is_a_missing_result_whatever_it_wraps(self):
        statement = {"_type": "https://in-toto.io/Statement/v1", "predicateType": "https://spdx.dev/Document",
                     "subject": [{"digest": {"sha256": "ab" * 32}}]}
        for predicate in (None, {"spdxVersion": "nonsense"}, json.loads(support.spdx("pair", self.MINE, self.OTHER)),
                          json.loads(support.spdx("vets", self.MINE))):
            with self.subTest(predicate=predicate):
                outcome, reasons, extra = self.judge(json.dumps(dict(statement, predicate=predicate)))
                self.assertEqual((outcome, extra["subject"]), ("missing", None))
                self.assertEqual(reasons, [self.report + " is neither an SPDX nor a CycloneDX document"])

    def test_a_second_subject_declared_from_the_other_end_is_counted(self):
        document = json.loads(support.spdx("vets", self.MINE))
        document["packages"].append({"SPDXID": "SPDXRef-second", "versionInfo": self.OTHER})
        document["relationships"] = [{"spdxElementId": "SPDXRef-second", "relationshipType": "DESCRIBED_BY",
                                      "relatedSpdxElement": "SPDXRef-DOCUMENT"}]
        outcome, reasons, extra = self.judge(json.dumps(document))
        self.assertEqual((outcome, extra["subject"]), ("missing", None))
        self.assertEqual(reasons, ["it names 2 subjects, and an SBOM here describes the one image vets"])

    def test_a_subject_that_names_two_images_is_credited_to_neither(self):
        spdx = json.loads(support.spdx("pair", self.MINE))
        spdx["packages"][0]["externalRefs"] = [{"referenceCategory": "PACKAGE-MANAGER", "referenceType": "purl",
                                                "referenceLocator": "pkg:oci/customers@sha256%3A" + "cd" * 32}]
        cyclonedx = {"bomFormat": "CycloneDX", "specVersion": "1.6", "metadata": {"component": {
            "version": self.MINE, "purl": "pkg:oci/customers@" + self.OTHER}}}
        for document in (spdx, cyclonedx):
            for manifest in (self.MINE, self.OTHER):
                with self.subTest(format=sorted(document)[0], manifest=manifest):
                    outcome, reasons, extra = self.judge(json.dumps(document), manifest)
                    self.assertEqual((outcome, extra["subject"]), ("missing", None))
                    self.assertEqual(reasons, ["its subject names 2 image digests (%s, %s), and it has to name the "
                                               "one manifest that runs" % (self.MINE, self.OTHER)])
        # the same digest in every field is one identity, as the SBOM tool of the trial writes it
        spdx["packages"][0]["externalRefs"][0]["referenceLocator"] = "pkg:oci/vets@sha256%3A" + "ab" * 32
        spdx["packages"][0]["checksums"] = [{"algorithm": "SHA256", "checksumValue": "ab" * 32}]
        self.assertEqual(self.judge(json.dumps(spdx))[0], "established")

    def test_a_second_file_is_never_made_good_by_losing_it(self):
        # One accepted location, and the step left two files there: no SBOM, also after one of them is gone.
        self.check["reports"] = [os.path.join(self.dir, "*.spdx.json")]
        second = os.path.join(self.dir, "other.spdx.json")
        for path, name in ((self.report, "vets"), (second, "other")):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(support.spdx(name, self.MINE))
        seen = support.seen("check sbom-vets", self.check["reports"])
        many = "2 files were found for %s, and an SBOM check has one report" % self.check["reports"][0]
        self.assertEqual(check.judge_sbom(self.check, seen, self.MINE)[:2], ("missing", [many]))
        with open(second, "w", encoding="utf-8") as handle:
            handle.write(support.spdx("another", self.OTHER))
        self.assertEqual(check.judge_sbom(self.check, seen, self.MINE)[:2],
                         ("missing", [second + " was changed after its step ended", many]))
        os.remove(second)
        self.assertEqual(check.judge_sbom(self.check, seen, self.MINE)[:2],
                         ("missing", [second + " was removed after its step ended", many]))

    def test_what_is_malformed_or_no_json_is_a_missing_result_with_its_reason(self):
        document = json.loads(support.spdx("vets", self.MINE))
        document["relationships"] = [None]
        outcome, reasons, _ = self.judge(json.dumps(document))
        self.assertEqual((outcome, reasons), ("missing", [self.report + " is no SBOM that can be read: its "
                                                          "relationships is not a list of objects"]))
        for text in ("{", "[1, 2]", "\"text\"", ""):
            self.assertEqual(self.judge(text)[0], "missing", text)

    def test_without_a_resolved_manifest_nothing_is_established(self):
        self.assertEqual(self.judge(support.spdx("vets", self.MINE), None)[1],
                         ["no runnable manifest of image vets was resolved to compare the subject with"])

    def test_an_sbom_that_its_step_did_not_leave_is_not_read(self):
        with open(self.report, "w", encoding="utf-8") as handle:
            handle.write(support.spdx("vets", self.MINE))
        seen = support.seen("check sbom-vets", [self.report])
        self.assertEqual(check.judge_sbom(self.check, seen, self.MINE)[0], "established")
        with open(self.report, "w", encoding="utf-8") as handle:
            handle.write(support.spdx("vets ", self.MINE))  # the right subject, written by something else
        outcome, reasons, _ = check.judge_sbom(self.check, seen, self.MINE)
        self.assertEqual((outcome, reasons), ("missing", [self.report + " was changed after its step ended"]))
        os.remove(self.report)
        self.assertEqual(check.judge_sbom(self.check, seen, self.MINE)[1],
                         [self.report + " was removed after its step ended"])
        self.assertEqual(check.judge_sbom(self.check, None, self.MINE)[1], ["no fresh SBOM at " + self.report])


if __name__ == "__main__":
    unittest.main()
