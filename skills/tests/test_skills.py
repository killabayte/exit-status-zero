"""The skills as files: each SKILL.md follows the Agent Skills specification and names only what
the contract has."""
import glob
import json
import os
import re
import shutil
import tempfile
import unittest

import support
from support import check

NAMES = ["esz-checks", "esz-choices", "esz-flow-versioning", "esz-image", "esz-init", "esz-security", "esz-study"]
FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}  # of the specification


def front_matter(path):
    """The fields at the top of a SKILL.md and the text below them.

    Reads the small part of YAML that the skills use there: `key: value` lines, and one
    level of indented `key: value` lines under a key without a value.
    """
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise ValueError("%s does not start with front matter" % path)
    head, _, body = text[4:].partition("\n---\n")
    fields, group = {}, None
    for line in head.splitlines():
        key, colon, value = line.partition(":")
        if not colon or not key.strip():
            raise ValueError("%s: not a field: %r" % (path, line))
        if line.startswith("  "):
            fields[group][key.strip()] = value.strip()
        elif value.strip():
            fields[key], group = value.strip(), None
        else:
            fields[key], group = {}, key
    return fields, body


def skill(name):
    return front_matter(os.path.join(support.SKILLS, name, "SKILL.md"))


def texts(name):
    """Path and content of everything a skill says: its SKILL.md and its references."""
    folder = os.path.join(support.SKILLS, name)
    for path in [os.path.join(folder, "SKILL.md")] + sorted(glob.glob(os.path.join(folder, "references", "*.md"))):
        with open(path, encoding="utf-8") as handle:
            yield os.path.relpath(path, support.SKILLS), handle.read()


POINTER = re.compile(r"(?<![\w./-])((?:SKILL/)?(?:references|assets)/[\w./-]*\w/?|\.\./esz-[a-z-]+/[\w./-]*\w"
                     r"|ci/esz/[\w.-]*\w|skills/[\w./-]*\w/?)")


def missing(name, text):
    """The files of the skills that a text names and that are not there.

    A skill names its own files as `references/...`, `assets/...` or `SKILL/assets/...`, a
    sibling's as `../esz-x/...`, the files that esz-init copies into a repository as
    `ci/esz/...` and a file of this repository as `skills/...`, wherever the name stands:
    alone, in a sentence or inside a command.
    """
    absent = []
    for found in sorted(set(POINTER.findall(text))):
        if found.startswith("ci/esz/"):
            path = os.path.join(support.ESZ, found[len("ci/esz/"):])
        elif found.startswith("skills/"):
            path = os.path.join(os.path.dirname(support.SKILLS), found)
        else:
            path = os.path.join(support.SKILLS, name, found[len("SKILL/"):] if found.startswith("SKILL/") else found)
        if not os.path.exists(path):
            absent.append(found)
    return absent


class Structure(unittest.TestCase):
    def test_there_are_the_seven_skills_and_no_other(self):
        found = sorted(name for name in os.listdir(support.SKILLS)
                       if os.path.isfile(os.path.join(support.SKILLS, name, "SKILL.md")))
        self.assertEqual(found, NAMES)

    def test_each_follows_the_specification(self):
        for name in NAMES:
            with self.subTest(name):
                fields, body = skill(name)
                self.assertLessEqual(set(fields), FIELDS)
                self.assertEqual(fields["name"], name)  # the name of its directory
                self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertLessEqual(len(name), 64)
                description = fields["description"]
                self.assertTrue(1 <= len(description) <= 1024, len(description))
                # a plain YAML scalar on one line, which every parser reads the same way
                self.assertNotRegex(description, r": | #|^[\"'\[\]{}>|*&!%@`#-]|<[a-zA-Z/]")
                self.assertIn("Use ", description)  # it says when to use the skill, not only what it does
                self.assertTrue(all(isinstance(value, str) and value for value in fields["metadata"].values()))
                self.assertTrue(body.strip())
                self.assertLessEqual(len(body.splitlines()), 500)

    def test_each_carries_the_version_of_the_skills(self):
        versions = {skill(name)[0]["metadata"]["version"] for name in NAMES}
        self.assertEqual(len(versions), 1, versions)  # the skills are released together
        self.assertRegex(versions.pop(), r"^[0-9]+\.[0-9]+\.[0-9]+$")

    def test_the_fields_a_skill_says_it_fills_exist_in_the_schema(self):
        with open(os.path.join(support.ESZ, "project.schema.json"), encoding="utf-8") as handle:
            properties = json.load(handle)["properties"]
        fills = {name: skill(name)[0]["metadata"]["esz-fills"].split() for name in NAMES}
        for name, fields in fills.items():
            self.assertTrue(fields, name)
            self.assertLessEqual(set(fields), set(properties), name)
        for field, schema in properties.items():
            with self.subTest(field):
                # the schema names who fills a field, and where it names nobody the entry skill does
                said = schema.get("description", "")
                expected = sorted(set(re.findall(r"esz-[a-z-]+", said))) if said.startswith("Filled by") else []
                self.assertEqual(sorted(name for name in NAMES if field in fills[name]), expected or ["esz-init"])

    def test_what_a_skill_points_at_exists(self):
        for name in NAMES:
            for path, text in texts(name):
                with self.subTest(path):
                    self.assertEqual(missing(name, text), [])
                    for other in re.findall(r"`(esz-[a-z-]+)`", text):
                        self.assertIn(other, NAMES)

    def test_a_path_that_is_not_there_is_found_wherever_it_stands(self):
        text = ("Run `python3 SKILL/assets/ci/esz/chek.py changes`, then `cd OUT/tree && python3 ci/esz/triger.py`.\n"
                "`ci/esz/project.schema.jsn` decides. See `references/recrd.md` and ../esz-study/SKIL.md.\n"
                "The reports are in `skills/tests/fixtures/reprts/`.\n"
                "Not files of the skills: `ci/verify`, `.esz/project.json`, `ci-out/reports/NAME.spdx.json`, `OUT/tree`.\n"
                "There: `SKILL/assets/ci/esz/check.py`, `ci/esz/lib.sh`, `references/record.md`, `SKILL/assets/ci/esz/`,\n"
                "`../esz-study/SKILL.md` and `skills/tests/fixtures/reports/`.\n")
        self.assertEqual(missing("esz-init", text), [
            "../esz-study/SKIL.md", "SKILL/assets/ci/esz/chek.py", "ci/esz/project.schema.jsn", "ci/esz/triger.py",
            "references/recrd.md", "skills/tests/fixtures/reprts/"])

    def test_the_helper_functions_and_variables_a_skill_names_exist(self):
        with open(os.path.join(support.ESZ, "lib.sh"), encoding="utf-8") as handle:
            helper = handle.read()
        with open(os.path.join(support.ESZ, "check.py"), encoding="utf-8") as handle:
            checker = handle.read()
        functions = set(re.findall(r"^(esz_[a-z_]+)\(\)", helper, re.M))
        seen = set()
        for name in NAMES:
            for path, text in texts(name):
                for function in set(re.findall(r"\besz_[a-z_]+\b", text)):
                    self.assertIn(function, functions, path)
                    seen.add(function)
                for variable in set(re.findall(r"\bESZ_[A-Z_]+\b", text)):
                    self.assertRegex(helper + checker, r"\b%s\b" % variable, path)
        self.assertLessEqual({"esz_begin", "esz_step", "esz_registry", "esz_image_push", "esz_image_digest",
                              "esz_smoke", "esz_finish"}, seen)  # the template's functions are all explained

    def test_the_example_record_is_the_tested_one(self):
        with open(os.path.join(support.SKILLS, "esz-init", "references", "record.md"), encoding="utf-8") as handle:
            reference = handle.read()
        blocks = re.findall(r"```json\n(.*?)\n```", reference, re.S)
        self.assertEqual(len(blocks), 1)
        with open(os.path.join(support.SERVICES, ".esz", "project.json"), encoding="utf-8") as handle:
            self.assertEqual(json.loads(blocks[0]), json.load(handle))
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "project.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(blocks[0])
        self.assertEqual(check.load_project(path)[1], [])
        # and the body beside it is the fixture's own, without its comments
        with open(os.path.join(support.SERVICES, "ci", "verify"), encoding="utf-8") as handle:
            body = handle.read().splitlines()
        body = [line for line in body[body.index("esz_begin"):] if not line.startswith("#")]
        self.assertEqual(re.findall(r"```sh\n(.*?)\n```", reference, re.S), ["\n".join(body)])

    def test_the_commands_the_skills_name_are_commands_of_the_checker(self):
        named = set()
        for name in NAMES:
            for _, text in texts(name):
                named |= set(re.findall(r"check\.py ([a-z]+)\b", text))
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        project = support.make_project(folder)
        checker = os.path.join(support.ESZ, "check.py")  # the skill's own copy, as a refresh uses it
        runs = {"validate": ["validate"], "changes": ["changes"], "accept": ["accept"]}
        self.assertEqual(named, set(runs))  # a command that a skill names and that is not run here fails this test
        for command in sorted(named):
            done = support.python(project, checker, *runs[command])
            self.assertEqual(done.returncode, 0, command + ": " + done.stderr)
        self.assertEqual(support.python(project, checker, "chnges").returncode, 2)  # a word that is no command
        self.assertEqual(support.python(project, os.path.join(support.ESZ, "trigger.py"), "--check").returncode, 0)
        self.assertEqual(support.git(project, "status", "--porcelain"), "")  # none of them changed a file

    def test_changes_lists_what_differs_from_the_baseline_and_writes_nothing(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        project = support.make_project(folder)
        checker = os.path.join(support.ESZ, "check.py")
        done = support.python(project, checker, "changes")
        self.assertEqual((done.returncode, json.loads(done.stdout)), (0, {"state": "present", "changed": [],
                                                                         "problems": []}), done.stderr)
        support.write(project, "app.py", support.read(project, "app.py") + "# edited\n")
        support.edit(project, "ci/verify", "python3 tests/run_tests.py", "python3 tests/run_tests.py --quick")
        os.remove(os.path.join(project, ".dockerignore"))
        done = support.python(project, checker, "changes")
        self.assertEqual((done.returncode, [(item["path"], item["group"], item["state"])
                                            for item in json.loads(done.stdout)["changed"]]),
                         (0, [(".dockerignore", "generated", "missing"), ("ci/verify", "generated", "changed"),
                              ("app.py", "inputs", "changed")]), done.stderr)
        self.assertEqual(support.git(project, "status", "--porcelain").split(),
                         ["D", ".dockerignore", "M", "app.py", "M", "ci/verify"])
        os.remove(os.path.join(project, ".esz", "accepted.json"))
        done = support.python(project, checker, "changes")
        self.assertEqual((done.returncode, json.loads(done.stdout)["state"]), (0, "absent"))


if __name__ == "__main__":
    unittest.main()
