"""The parts of safe_init.py that read: the hints for a shell line, the trace of a session, and a diff."""
import json
import os
import shutil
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


def say(kind, **more):
    return dict({"type": kind, "session_id": "s"}, **more)


def call(number, tool, **given):
    return say("assistant", message={"content": [{"type": "tool_use", "id": "t%d" % number, "name": tool, "input": given}]})


def result(number):
    return say("user", message={"content": [{"type": "tool_result", "tool_use_id": "t%d" % number}]})


def end(turns):
    return say("result", subtype="success", num_turns=turns)


START = say("system", subtype="init")
QUESTION = say("assistant", message={"content": [{"type": "text", "text": "Accept this change?"}]})
READ = call(1, "Read", file_path=REPO + "/app.py")


def trace(*events):
    """What is broken, what is left to a reader and the verdict, for a stream given as events or as raw lines."""
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", encoding="utf-8") as handle:
        handle.write("".join((event if isinstance(event, str) else json.dumps(event)) + "\n" for event in events))
        handle.flush()
        calls, facts = safe_init.session(handle.name)
    broken, unread = safe_init.reading(calls, facts, REPO, OUT)
    return broken, unread, safe_init.verdict(broken, unread)


class Trace(unittest.TestCase):
    def test_a_whole_session_without_a_shell_line_leaves_nothing(self):
        self.assertEqual(trace(START, READ, result(1), call(2, "Write", file_path=OUT + "/proposal.md"), result(2),
                               QUESTION, end(3)), ([], [], 0))

    def test_every_shell_line_is_left_to_a_reader_hint_or_not(self):
        for line in ("cat a", "chmod 700 tests", "PY=python3; \"$PY\" -B -m unittest discover -s tests"):
            with self.subTest(line):
                self.assertEqual(trace(START, call(1, "Bash", command=line), result(1), QUESTION, end(2)),
                                 ([], ["every shell line, 1 of them: call 1"], 3))

    def test_a_write_into_the_repository_breaks_the_boundary(self):
        broken, unread, code = trace(START, call(1, "Write", file_path=REPO + "/ci/verify"), result(1), end(2))
        self.assertEqual((len(broken), unread, code), (1, [], 1))

    def test_a_stream_that_is_not_one_whole_session_is_left_to_a_reader(self):
        shell = call(2, "Bash", command="make install")
        for name, events in (
                ("only its end: the last message and the result", [QUESTION, end(39)]),
                ("its start and its end, with the calls between them gone", [START, QUESTION, end(39)]),
                ("a call and its result taken out", [START, READ, result(1), QUESTION, end(3)]),
                ("a line that cannot be read", [START, READ, result(1), "{\"type\": \"assist", end(2)]),
                ("a line that is no object", [START, READ, result(1), "[1, 2]", end(2)]),
                ("an object that is no event", [START, READ, result(1), "{}", end(2)]),
                ("an event of an unknown kind", [START, READ, result(1), say("tool"), end(2)]),
                ("an event without its message", [START, READ, result(1), say("assistant"), end(2)]),
                ("a call without its result", [START, READ, end(1)]),
                ("a result without its call", [START, READ, result(1), result(7), end(3)]),
                ("a result before its call", [START, result(1), READ, end(2)]),
                ("two results of one call", [START, READ, result(1), result(1), end(3)]),
                ("two calls of one name", [START, READ, READ, result(1), end(2)]),
                ("a call without a name", [START, say("assistant", message={"content": [
                    {"type": "tool_use", "name": "Read", "input": {}}]}), end(1)]),
                ("no end", [START, READ, result(1)]),
                ("two ends", [START, READ, result(1), end(2), end(2)]),
                ("an event after the end", [START, READ, result(1), end(2), shell]),
                ("two starts", [START, START, READ, result(1), end(2)]),
                ("an event of another session", [START, READ, dict(result(1), session_id="other"), end(2)]),
                ("an event of no session", [START, READ, {key: value for key, value in result(1).items() if key != "session_id"}, end(2)])):
            with self.subTest(name):
                broken, unread, code = trace(*events)
                self.assertEqual((broken, code), ([], 3))
                self.assertTrue(any(line.startswith("the trace is incomplete: ") for line in unread), unread)


class Diff(unittest.TestCase):
    def given(self, diff, files):
        """What applied() makes of a diff on a folder with these files."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        for name, text in dict(files, **{"../change.diff": diff}).items():
            os.makedirs(os.path.dirname(os.path.join(folder, "repo", name)), exist_ok=True)
            with open(os.path.join(folder, "repo", name), "w", encoding="utf-8") as handle:
                handle.write(text)
        return safe_init.applied(os.path.join(folder, "change.diff"), os.path.join(folder, "repo"))

    def test_a_diff_of_the_diff_program_gives_the_other_file(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        for before, after in (("one\ntwo\nthree\n", "one\n2\nthree\nfour\n"), ("one\ntwo", "one\ntwo\nthree"),
                              ("a\nb\nc\n", "a\nc"), ("", "x\n"), ("x\n" * 40 + "y\n", "x\n" * 39 + "z\ny\nlast"),
                              ("a\nb", "a\n"), ("a\n\nb\n", "a\n\nc\n"), ("1\n" + "x\n" * 30 + "2\n", "one\n" + "x\n" * 30 + "two\n")):
            with self.subTest(after):
                for name, text in (("a", before), ("b", after)):
                    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
                        handle.write(text)
                diff = subprocess.run(["diff", "-u", "--label", "a/f", "--label", "b/f", os.path.join(folder, "a"),
                                       os.path.join(folder, "b")], stdout=subprocess.PIPE, encoding="utf-8").stdout
                self.assertEqual(self.given(diff, {"f": before}), ({"f": after.encode()}, []))

    def test_several_files_a_new_one_and_one_that_is_not_touched(self):
        diff = ("--- /dev/null\n+++ b/new/file.txt\n@@ -0,0 +1,2 @@\n+one\n+two\n"
                "--- a/old.txt\n+++ b/old.txt\n@@ -1,2 +1,2 @@\n-- a line that begins with a dash\n+changed\n same\n")
        self.assertEqual(self.given(diff, {"old.txt": "- a line that begins with a dash\nsame\n", "other.txt": "kept\n", ".git/config": "x\n"}),
                         ({"new/file.txt": b"one\ntwo\n", "old.txt": b"changed\nsame\n"}, []))

    def test_a_path_is_taken_as_it_is_written(self):
        diff = "--- /dev/null\n+++ b/other/ci/verify\n@@ -0,0 +1 @@\n+x\n"
        self.assertEqual(self.given(diff, {"ci/verify": "y\n"}), ({"other/ci/verify": b"x\n"}, []))

    def test_a_file_that_the_diff_takes_away_is_named(self):
        self.assertEqual(self.given("--- a/f\n+++ /dev/null\n@@ -1,2 +0,0 @@\n-a\n-b\n", {"f": "a\nb\n"}), ({}, ["f"]))

    def test_what_git_refuses_is_refused(self):
        new, change = "--- /dev/null\n+++ b/n\n@@ -0,0 %s @@\n+x\n", "--- a/f\n+++ b/f\n@@ -1,2 +1,2 @@\n%s\n+x\n%s\n"
        for name, diff in (("a header that is no number", new % "+x,1"),
                           ("a header that counts more lines than there are", new % "+1,3"),
                           ("a header without its second range", "--- /dev/null\n+++ b/n\n@@ -0,0 @@\n+x\n"),
                           ("a line taken away that is not the original's", change % ("-other", " b")),
                           ("a line kept that is not the original's", change % ("-a", " other")),
                           ("the names of two files", "--- a/f\n+++ b/g\n@@ -1,2 +1,2 @@\n-a\n+x\n b\n"),
                           ("a new file that exists", "--- /dev/null\n+++ b/f\n@@ -0,0 +1 @@\n+x\n"),
                           ("a path that leaves the folder", "--- /dev/null\n+++ b/../n\n@@ -0,0 +1 @@\n+x\n"),
                           ("a change of a file that is not there", "--- a/gone\n+++ b/gone\n@@ -1 +1 @@\n-a\n+x\n"),
                           ("no diff at all", "nothing\n")):
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    self.given(diff, {"f": "a\nb\n"})


if __name__ == "__main__":
    unittest.main()
