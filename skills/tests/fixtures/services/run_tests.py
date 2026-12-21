"""Test every module and write one JUnit report per module, as a build of several modules does.

`python3 run_tests.py` runs the modules in order and stops at the first that fails, like a Maven
reactor. `python3 run_tests.py MODULE` tests one module. A module without a test still gets a
report, which then lists no case, and the exit status stays 0.
"""
import os
import subprocess
import sys
import unittest
from xml.sax.saxutils import escape, quoteattr

ROOT = os.path.dirname(os.path.abspath(__file__))
MODULES = ("owners", "vets")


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


def test_module(module):
    folder = os.path.join(ROOT, module)
    sys.path.insert(0, folder)
    result = Result()
    tests = os.path.join(folder, "tests")
    if os.path.isdir(tests):
        unittest.defaultTestLoader.discover(tests, pattern="test_*.py", top_level_dir=tests).run(result)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<testsuite name=%s tests="%d" failures="%d" errors="%d" skipped="%d">'
             % (quoteattr(module), len(result.cases), len(result.failures), len(result.errors),
                len(result.skipped))]
    for name, mark, text in result.cases:
        classname, _, method = name.rpartition(".")
        case = "  <testcase classname=%s name=%s" % (quoteattr(module + "." + classname), quoteattr(method))
        lines.append(case + ("/>" if not mark else "><%s>%s</%s></testcase>" % (mark, escape(text), mark)))
    lines.append("</testsuite>")
    report = os.path.join(folder, "build", "test-reports", "TEST-%s.xml" % module)
    os.makedirs(os.path.dirname(report), exist_ok=True)
    with open(report, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("%s: %d test(s), %d failed" % (module, len(result.cases), len(result.failures) + len(result.errors)))
    return 0 if result.wasSuccessful() else 1


def main(args):
    if args:
        return test_module(args[0])
    for module in MODULES:
        status = subprocess.run([sys.executable, os.path.abspath(__file__), module]).returncode
        if status:
            return status
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
