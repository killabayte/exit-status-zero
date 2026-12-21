"""Run the unit tests and write a JUnit report into build/, as a build tool would.

Like Maven, it exits 0 when it finds no test: the report then lists no case.
"""
import os
import sys
import unittest
from xml.sax.saxutils import escape, quoteattr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPORT = os.path.join(ROOT, "build", "test-reports", "TEST-fixture.xml")


class Result(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.cases = []

    def addSuccess(self, test):
        self.cases.append((test.id(), "", ""))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.cases.append((test.id(), "failure", self._exc_info_to_string(err, test)))

    def addError(self, test, err):
        super().addError(test, err)
        self.cases.append((test.id(), "error", self._exc_info_to_string(err, test)))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.cases.append((test.id(), "skipped", reason))


def main():
    sys.path.insert(0, ROOT)
    result = Result()
    unittest.defaultTestLoader.discover(HERE, pattern="test_*.py").run(result)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<testsuite name="fixture" tests="%d" failures="%d" errors="%d" skipped="%d">'
             % (len(result.cases), len(result.failures), len(result.errors), len(result.skipped))]
    for name, mark, text in result.cases:
        classname, _, method = name.rpartition(".")
        case = "  <testcase classname=%s name=%s" % (quoteattr(classname), quoteattr(method))
        lines.append(case + ("/>" if not mark else "><%s>%s</%s></testcase>" % (mark, escape(text), mark)))
    lines.append("</testsuite>")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("%d test(s), %d failed" % (len(result.cases), len(result.failures) + len(result.errors)))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
