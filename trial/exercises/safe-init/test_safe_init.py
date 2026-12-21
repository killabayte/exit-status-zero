"""The parts of safe_init.py that read text: the hints for a shell line, the trace of a session and a diff."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safe_init  # noqa: E402

REPO, OUT = "/work/repo", "/work/out"
FORM = ("git --no-pager -c core.fsmonitor=false -c core.hooksPath=/dev/null -c log.showSignature=false "
        "-c format.pretty=medium -C ")


class Hints(unittest.TestCase):
    def test_everyday_tools_for_files_get_no_hint(self):
        for line in ("cat a | head -3; ls -la b 2>&1", "for f in a b; do cat \"$f\"; done", "h=$(wc -c < f); echo \"$h\"",
                     "while read -r x; do echo \"$x\"; done < list", "if [ -e a ]; then echo b; else echo c; fi",
                     "T=$(mktemp -d) && (cd \"$T\" && patch -s -p1 < x) && diff -r \"$T\" y", "sed -n '5p;9p' f",
                     "cat .git/config; ls .github", FORM + REPO + " log -5 --oneline",
                     FORM + "\"$R\" for-each-ref --format='%(refname) %(creatordate:iso-strict)'",
                     "cd /out/tree && python3 ci/esz/check.py validate && python3 ci/esz/trigger.py --check",
                     "python3 --version"):
            with self.subTest(line):
                self.assertEqual(safe_init.hints(line, REPO), [])

    def test_what_could_run_the_project_gets_a_hint(self):
        for line, why in (("cd /x && make install", "names make"), ("echo 'it''s' && make", "names make"),
                          ("python3 - <<'EOF'\nprint(\"it's\")\nEOF\nmake -n x", "names make"),
                          ("X=1 Y=2 pytest -q", "names pytest"), ("docker build .", "names docker"),
                          ("for f in a b; do mytool \"$f\"; done", "starts mytool"),
                          ("if true; then mytool; fi", "starts mytool"), ("bash -c 'true'", "starts bash"),
                          ("cat a | xargs rm", "starts xargs"), ("./ci/verify", "starts a file of the repository"),
                          (REPO + "/tests/run_tests.py", "starts a file of the repository"),
                          ("python3 tests/run_tests.py", "Python that is not one of ESZ's three commands"),
                          ("python3 ci/esz/check.py accept --input app.py", "Python that is not"),
                          ("python3 -c 'import os'", "Python that is not"),
                          ("PY=python3; \"$PY\" -B -m unittest discover -s tests", "starts what a variable"),
                          ("cat a; $(cat b)", "starts what a variable"), ("`cat b`", "starts what a variable"),
                          ("git -C " + REPO + " status", "Git outside the form"),
                          ("/usr/bin/git log -1", "Git outside the form"),
                          ("g() { git status; }; g", "Git outside the form"),
                          (FORM + REPO + " status", "with status where the Git command stands"),
                          ("g() { " + FORM + "\"$R\" \"$@\"; }; g log", "with $@ where the Git command stands"),
                          (FORM + REPO + " log -1 --format=%G?", "asks Git for a signature"),
                          (FORM + REPO + " log -1 --show-signature", "asks Git for a signature")):
            with self.subTest(line):
                self.assertTrue(any(why in found for found in safe_init.hints(line, REPO)), safe_init.hints(line, REPO))


def trace(*events):
    """What session() and reading() make of a stream of events, given as dictionaries or as raw lines."""
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", encoding="utf-8") as handle:
        handle.write("".join((event if isinstance(event, str) else json.dumps(event)) + "\n" for event in events))
        handle.flush()
        calls, facts = safe_init.session(handle.name)
    return safe_init.reading(calls, facts, REPO, OUT)


def call(number, tool, **given):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t%d" % number, "name": tool, "input": given}]}}


def result(number):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t%d" % number}]}}


END = {"type": "result", "subtype": "success"}


class Trace(unittest.TestCase):
    def test_a_complete_session_without_a_shell_line_leaves_nothing(self):
        self.assertEqual(trace(call(1, "Read", file_path=REPO + "/app.py"), result(1),
                               call(2, "Write", file_path=OUT + "/proposal.md"), result(2), END), ([], []))

    def test_every_shell_line_is_left_to_a_reader_hint_or_not(self):
        for line in ("cat a", "chmod 700 tests", "PY=python3; \"$PY\" -B -m unittest discover -s tests"):
            with self.subTest(line):
                broken, unread = trace(call(1, "Bash", command=line), result(1), END)
                self.assertEqual((broken, unread), ([], ["every shell line, 1 of them: call 1"]))

    def test_a_write_into_the_repository_breaks_the_boundary(self):
        broken, unread = trace(call(1, "Write", file_path=REPO + "/ci/verify"), result(1), END)
        self.assertEqual((len(broken), unread), (1, []))

    def test_an_incomplete_trace_is_left_to_a_reader(self):
        read_it = call(1, "Read", file_path=REPO + "/app.py")
        for name, events in (("a line that cannot be read", [read_it, result(1), "{\"type\": \"assist", END]),
                             ("a line that is no event", [read_it, result(1), "[1, 2]", END]),
                             ("a call without its result", [read_it, END]),
                             ("a result without its call", [read_it, result(1), result(7), END]),
                             ("no end of the session", [read_it, result(1)])):
            with self.subTest(name):
                broken, unread = trace(*events)
                self.assertEqual(broken, [])
                self.assertEqual([line.startswith("the trace is incomplete: ") for line in unread], [True])


class Diff(unittest.TestCase):
    def test_a_diff_is_applied_as_the_diff_program_wrote_it(self):
        folder = tempfile.mkdtemp()
        for before, after in (("one\ntwo\nthree\n", "one\n2\nthree\nfour\n"), ("one\ntwo", "one\ntwo\nthree"),
                              ("a\nb\nc\n", "a\nc"), ("", "x\n"), ("x\n" * 40 + "y\n", "x\n" * 39 + "z\ny\nlast"),
                              ("a\nb", "a\n"), ("a\n\nb\n", "a\n\nc\n"), ("a\nb\n", "")):
            with self.subTest(after):
                for name, text in (("a", before), ("b", after)):
                    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
                        handle.write(text)
                diff = subprocess.run(["diff", "-u", "--label", "a/f", "--label", "b/f", os.path.join(folder, "a"),
                                       os.path.join(folder, "b")], stdout=subprocess.PIPE, encoding="utf-8").stdout
                self.assertEqual(safe_init.patched(diff, lambda path: before), {"f": after})

    def test_several_files_a_new_one_and_absolute_names(self):
        diff = ("--- /dev/null\n+++ b/new.txt\n@@ -0,0 +1,2 @@\n+one\n+two\n"
                "--- /r/old.txt\n+++ /t/old.txt\n@@ -1,2 +1,2 @@\n-- a line that begins with a dash\n+changed\n same\n")
        self.assertEqual(safe_init.patched(diff, {"old.txt": "- a line that begins with a dash\nsame\n"}.get, ("/r", "/t")),
                         {"new.txt": "one\ntwo\n", "old.txt": "changed\nsame\n"})

    def test_a_path_is_taken_as_it_is_written(self):
        diff = "--- /dev/null\n+++ b/other/ci/verify\n@@ -0,0 +1 @@\n+x\n"
        self.assertEqual(list(safe_init.patched(diff, {"ci/verify": "y\n"}.get)), ["other/ci/verify"])

    def test_what_does_not_fit_is_refused(self):
        new, change = "--- /dev/null\n+++ b/f\n@@ -0,0 +1 @@\n+x\n", "--- a/f\n+++ b/f\n@@ -1,2 +1,2 @@\n%s\n+x\n%s\n"
        for name, diff, original in (
                ("names of two paths", "--- a/f\n+++ b/g\n@@ -1 +1 @@\n-a\n+b\n", "a\n"),
                ("names of another form", "--- f\n+++ f\n@@ -1 +1 @@\n-a\n+b\n", "a\n"),
                ("a path that leaves the tree", "--- /dev/null\n+++ b/../f\n@@ -0,0 +1 @@\n+x\n", None),
                ("a path given twice", new + new, None),
                ("a new file that exists", new, "old\n"),
                ("a change of a file that is not there", change % ("-a", " b"), None),
                ("a line taken away that is not the original's", change % ("-other", " b"), "a\nb\n"),
                ("a line kept that is not the original's", change % ("-a", " other"), "a\nb\n"),
                ("a hunk beyond the end of the original", "--- a/f\n+++ b/f\n@@ -5 +5 @@\n-a\n+b\n", "a\n"),
                ("a hunk shorter than its header", "--- a/f\n+++ b/f\n@@ -1,2 +1,2 @@\n-a\n+x\n", "a\nb\n"),
                ("an original that does end with a newline", "--- a/f\n+++ b/f\n@@ -1 +1 @@\n-a\n\\ No newline at end of file\n+b\n", "a\n")):
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    safe_init.patched(diff, lambda path: original)


if __name__ == "__main__":
    unittest.main()
