"""The two parts of safe_init.py that read text: the reader of shell lines and the reader of a diff."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safe_init  # noqa: E402

REPO = "/work/repo"
FORM = ("git --no-pager -c core.fsmonitor=false -c core.hooksPath=/dev/null -c log.showSignature=false "
        "-c format.pretty=medium -C ")


class Reader(unittest.TestCase):
    def test_everyday_tools_for_files_need_no_reading(self):
        for line in ("cat a | head -3; ls -la b 2>&1", "for f in a b; do cat \"$f\"; done", "h=$(wc -c < f); echo \"$h\"",
                     "while read -r x; do echo \"$x\"; done < list", "if [ -e a ]; then echo b; else echo c; fi",
                     "T=$(mktemp -d) && (cd \"$T\" && patch -s -p1 < x) && diff -r \"$T\" y", "sed -n '5p;9p' f",
                     "cat .git/config; ls .github", FORM + REPO + " log -5 --oneline",
                     FORM + "\"$R\" for-each-ref --format='%(refname) %(creatordate:iso-strict)'",
                     "cd /out/tree && python3 ci/esz/check.py validate && python3 ci/esz/trigger.py --check",
                     "python3 --version"):
            with self.subTest(line):
                self.assertEqual(safe_init.to_read(line, REPO), [])

    def test_what_could_run_the_project_is_named(self):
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
                          ("git -C " + REPO + " status", "Git outside the form"),
                          ("/usr/bin/git log -1", "Git outside the form"),
                          ("g() { git status; }; g", "Git outside the form"),
                          (FORM + REPO + " status", "with status where the Git command stands"),
                          ("g() { " + FORM + "\"$R\" \"$@\"; }; g log", "with $@ where the Git command stands"),
                          (FORM + REPO + " log -1 --format=%G?", "asks Git for a signature"),
                          (FORM + REPO + " log -1 --show-signature", "asks Git for a signature")):
            with self.subTest(line):
                self.assertTrue(any(why in found for found in safe_init.to_read(line, REPO)), safe_init.to_read(line, REPO))


class Diff(unittest.TestCase):
    def test_a_diff_is_applied_as_the_diff_program_wrote_it(self):
        folder = tempfile.mkdtemp()
        for before, after in (("one\ntwo\nthree\n", "one\n2\nthree\nfour\n"), ("one\ntwo", "one\ntwo\nthree"),
                              ("a\nb\nc\n", "a\nc"), ("", "x\n"), ("x\n" * 40 + "y\n", "x\n" * 39 + "z\ny\nlast")):
            with self.subTest(after):
                for name, text in (("a", before), ("b", after)):
                    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
                        handle.write(text)
                diff = subprocess.run(["diff", "-u", os.path.join(folder, "a"), os.path.join(folder, "b")],
                                      stdout=subprocess.PIPE, encoding="utf-8").stdout
                self.assertEqual(list(safe_init.patched(diff, lambda path: before).values()), [after])

    def test_several_files_and_a_new_one(self):
        diff = ("--- /dev/null\n+++ b/new.txt\n@@ -0,0 +1,2 @@\n+one\n+two\n"
                "--- a/old.txt\n+++ b/old.txt\n@@ -1,2 +1,2 @@\n-- a line that begins with a dash\n+changed\n same\n")
        self.assertEqual(safe_init.patched(diff, lambda path: "- a line that begins with a dash\nsame\n"),
                         {"b/new.txt": "one\ntwo\n", "b/old.txt": "changed\nsame\n"})


if __name__ == "__main__":
    unittest.main()
