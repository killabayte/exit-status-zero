"""The skills as files: each SKILL.md follows the Agent Skills specification and names only what
the contract has."""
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
            folder = os.path.join(support.SKILLS, name)
            _, body = skill(name)
            for path in re.findall(r"`(?:SKILL/)?((?:references|assets|\.\./esz-[a-z-]+)/[A-Za-z0-9_./-]*)`", body):
                with self.subTest(skill=name, path=path):
                    self.assertTrue(os.path.exists(os.path.join(folder, path)), path)
            for other in re.findall(r"`(esz-[a-z-]+)`", body):
                self.assertIn(other, NAMES, name)

    def test_the_example_record_is_the_tested_one(self):
        with open(os.path.join(support.SKILLS, "esz-init", "references", "record.md"), encoding="utf-8") as handle:
            blocks = re.findall(r"```json\n(.*?)\n```", handle.read(), re.S)
        self.assertEqual(len(blocks), 1)
        with open(os.path.join(support.SERVICES, ".esz", "project.json"), encoding="utf-8") as handle:
            self.assertEqual(json.loads(blocks[0]), json.load(handle))
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "project.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(blocks[0])
        self.assertEqual(check.load_project(path)[1], [])

    def test_the_commands_the_entry_skill_runs_exist(self):
        _, body = skill("esz-init")
        for command in ("check.py validate", "check.py changes", "check.py accept", "trigger.py"):
            self.assertIn(command, body)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        project = support.make_project(folder)
        self.assertEqual(support.python(project, "ci/esz/check.py", "validate").returncode, 0)
        done = support.python(project, os.path.join(support.ESZ, "check.py"), "changes")  # the skill's own copy
        self.assertEqual((done.returncode, json.loads(done.stdout)["changed"]), (0, []), done.stderr)
        support.write(project, "app.py", support.read(project, "app.py") + "# edited\n")
        support.edit(project, "ci/verify", "python3 tests/run_tests.py", "python3 tests/run_tests.py --quick")
        done = support.python(project, os.path.join(support.ESZ, "check.py"), "changes")
        self.assertEqual((done.returncode, [(item["path"], item["group"], item["state"])
                                            for item in json.loads(done.stdout)["changed"]]),
                         (0, [("ci/verify", "generated", "changed"), ("app.py", "inputs", "changed")]), done.stderr)
        self.assertEqual(support.git(project, "status", "--porcelain").split(), ["M", "app.py", "M", "ci/verify"])


if __name__ == "__main__":
    unittest.main()
