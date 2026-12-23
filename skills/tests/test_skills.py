"""The skills as files: each SKILL.md follows the Agent Skills specification and names only what
the contract has."""
import contextlib
import glob
import io
import json
import os
import re
import shlex
import shutil
import subprocess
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

    def test_the_rule_about_git_survives_a_shortened_description(self):
        # Codex showed the model 280 characters of a description: trial/exercises/refresh-and-study
        rule = ("Read this skill in full before running any command against the target repository, "
                "including `git -C REPO status`. Fetch the skill separately. "
                "Git can run programs configured by the repository.")
        for name in ("esz-init", "esz-study"):
            with self.subTest(name):
                self.assertIn(rule, skill(name)[0]["description"][:280])

    def test_the_boundary_asks_for_a_temporary_directory_of_its_own(self):
        # an agent took a fixed name in the shared place and removed a file there that was not its own: trial/jillclimb
        text = " ".join(skill("esz-init")[1].split())
        boundary = text[text.index("## The boundary"):text.index("## Initialise")]
        self.assertIn("a new temporary directory outside the repository that `mktemp -d` gave you", boundary)
        self.assertIn("change and remove only what you created", boundary)

    def trial_run(self, verify):
        """Run the command block of the trial run as SKILL.md has it, from a caller with a variable of its own.
        VERIFY is the text of ci/verify, and docker and mktemp have stand-ins. Returns the directory it ran in, and in
        it the directory of the trial, which has a space in its name."""
        blocks = [block for block in re.findall(r"```sh\n(.*?)```", skill("esz-init")[1], re.S) if "ci/verify" in block]
        self.assertEqual(len(blocks), 1)
        folder = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        for name, text in (("bin/docker", 'echo "unix:///stand-in.sock"'), ("ci/verify", verify),
                           ("bin/mktemp", 'mkdir "$PWD/a trial" && echo "$PWD/a trial"')):
            path = os.path.join(folder, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("#!/bin/sh\n" + text + "\n")
            os.chmod(path, 0o755)
        subprocess.run(["sh", "-c", blocks[0]], cwd=folder, check=True, env=dict(
            os.environ, PATH=os.path.join(folder, "bin") + os.pathsep + os.environ["PATH"],
            ESZ_CALLER="a token of the caller"))
        return folder, os.path.join(folder, "a trial")

    def test_the_trial_run_has_the_homes_and_the_docker_configuration_it_says(self):
        folder, trial = self.trial_run("env > seen")
        with open(os.path.join(folder, "seen"), encoding="utf-8") as handle:
            seen = dict(line.rstrip("\n").split("=", 1) for line in handle if "=" in line)
        self.assertEqual(seen["HOME"], os.path.join(trial, "home"))
        self.assertEqual(seen["JAVA_TOOL_OPTIONS"], '-Duser.home="%s/home"' % trial)
        self.assertEqual(seen["DOCKER_CONFIG"], os.path.join(trial, "docker"))
        self.assertEqual(seen["DOCKER_HOST"], "unix:///stand-in.sock")
        self.assertEqual(seen["PATH"].split(os.pathsep)[0], os.path.join(folder, "bin"))
        self.assertNotIn("ESZ_CALLER", seen)
        with open(os.path.join(trial, "docker", "config.json"), encoding="utf-8") as handle:
            self.assertEqual(json.load(handle), {"auths": {"esz.invalid": {}}})

    @unittest.skipUnless(shutil.which("java") and not subprocess.run(["java", "-version"], capture_output=True).returncode,
                         "needs Java")
    def test_java_takes_the_home_of_the_trial_run(self):
        # with HOME alone, Maven read the settings of the account: trial/petclinic
        folder, trial = self.trial_run("java -XshowSettings:properties -version > seen 2>&1")
        with open(os.path.join(folder, "seen"), encoding="utf-8") as handle:
            self.assertIn("user.home = %s/home\n" % trial, handle.read())

    def test_the_copied_files_carry_the_license(self):
        with open(os.path.join(support.ESZ, "LICENSE"), "rb") as copy:
            with open(os.path.join(support.ESZ, *[os.pardir] * 5, "LICENSE"), "rb") as original:
                self.assertEqual(copy.read(), original.read())
        for name in ("check.py", "lib.sh", "trigger.py"):
            with open(os.path.join(support.ESZ, name), encoding="utf-8") as handle:
                head = handle.read(700)
            self.assertIn("# SPDX-License-Identifier: Apache-2.0\n", head, name)
            self.assertIn("The license is in ci/esz/LICENSE.\n", head, name)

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

    def test_changes_says_when_the_record_is_gone_and_when_nothing_could_be_compared(self):
        # What a refresh relies on: a deleted record is a difference, and a baseline that cannot be read is
        # reported as such, so that its empty list is not read as "nothing changed".
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        project = support.make_project(folder)
        checker = os.path.join(support.ESZ, "check.py")
        os.remove(os.path.join(project, ".esz", "project.json"))
        found = json.loads(support.python(project, checker, "changes").stdout)
        self.assertEqual((found["state"], found["changed"]),
                         ("present", [{"path": ".esz/project.json", "group": "generated", "state": "missing"}]))
        baseline = support.read_json(project, ".esz/accepted.json")
        baseline["note"] = "a field that the baseline does not have"
        support.write(project, ".esz/accepted.json", json.dumps(baseline))
        support.write(project, "app.py", support.read(project, "app.py") + "# edited\n")
        done = support.python(project, checker, "changes")
        found = json.loads(done.stdout)
        self.assertEqual((done.returncode, found["state"], found["changed"]), (0, "invalid", []), done.stderr)
        self.assertTrue(found["problems"])

    def test_changes_names_a_file_that_cannot_be_read_instead_of_failing(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        project = support.make_project(folder)
        os.remove(os.path.join(project, ".esz", "project.json"))  # a difference that is met before the file
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(project)
        digest = check.sha256_file
        self.addCleanup(setattr, check, "sha256_file", digest)

        def refuse(path):  # as an input that this account may not read, also where the tests run as root
            if path == "app.py":
                raise PermissionError(13, "Permission denied", path)
            return digest(path)

        check.sha256_file = refuse
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = check.cmd_changes()
        self.assertEqual((code, json.loads(printed.getvalue())),
                         (0, {"state": "unreadable", "changed": [], "problems": ["app.py: Permission denied"]}))

    def test_the_git_form_of_the_study_starts_no_program_that_the_configuration_names(self):
        with open(os.path.join(support.SKILLS, "esz-study", "SKILL.md"), encoding="utf-8") as handle:
            forms = re.findall(r"```sh\n\s*(git --no-pager [^`]*? -C REPO COMMAND)\n", handle.read())
        self.assertEqual(len(forms), 1)
        form = shlex.split(forms[0].replace("\\\n", " "))[:-3]  # without "-C REPO COMMAND"
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        repo, trap, fired = os.path.join(folder, "repo"), os.path.join(folder, "trap"), os.path.join(folder, "fired")
        support.new_repo(repo)
        support.write(repo, ".gitattributes", "*.txt diff=trap\n")
        support.commit(repo, "a.txt", "one\n")
        support.commit(repo, "a.txt", "two\n")
        # the last commit carries a signature, so that whatever asks for one has something to check
        header, _, message = support.git(repo, "cat-file", "commit", "HEAD").partition("\n\n")
        signed = subprocess.run(["git", "hash-object", "-t", "commit", "-w", "--stdin"], cwd=repo, encoding="utf-8",
                                stdout=subprocess.PIPE, check=True, input=header + "\ngpgsig -----BEGIN PGP SIGNATURE"
                                "-----\n \n fake\n -----END PGP SIGNATURE-----\n\n" + message + "\n").stdout.strip()
        support.git(repo, "update-ref", "HEAD", signed)
        support.git(repo, "tag", "-a", "-m", "a tag", "v1.0.0")
        with open(trap, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\necho \"$*\" >> '%s'\nexit 1\n" % fired)
        os.chmod(trap, 0o755)
        for key, value in (("core.fsmonitor", trap), ("core.hooksPath", folder), ("core.pager", trap),
                           ("diff.external", trap), ("diff.trap.textconv", trap), ("gpg.program", trap),
                           ("format.pretty", "%G? %s"), ("pretty.ours", "%G? %s"), ("log.showSignature", "true")):
            support.git(repo, "config", key, value)

        def run(prefix, *command):
            if os.path.exists(fired):
                os.remove(fired)
            done = subprocess.run(list(prefix) + ["-C", repo] + list(command), stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, encoding="utf-8")
            return done.returncode, os.path.exists(fired)

        self.assertEqual(run(["git"], "log", "-1"), (0, True))  # the trap works: plain Git starts it
        self.assertEqual(run(["git"], "status"), (0, True))
        for command in (["log", "-3"], ["log", "-3", "-p", "--no-textconv", "--no-ext-diff"], ["log", "-1", "--oneline"],
                        ["log", "-1", "--format=%H %an %s"], ["show", "--no-textconv", "--no-ext-diff", "HEAD"],
                        ["show", "HEAD:a.txt"], ["show", "--no-textconv", "--no-ext-diff", "v1.0.0"],
                        ["cat-file", "-p", "HEAD"], ["ls-files"], ["ls-tree", "HEAD"], ["for-each-ref"],
                        ["tag", "--list"], ["branch", "-a"], ["symbolic-ref", "HEAD"], ["rev-parse", "HEAD"]):
            with self.subTest(" ".join(command)):
                self.assertEqual(run(form, *command), (0, False))
        for command in (["log", "-1", "--show-signature"], ["log", "-1", "--format=%G?"], ["log", "-1", "--format=ours"]):
            with self.subTest(" ".join(command)):  # what the skill forbids starts the program in this form too
                self.assertEqual(run(form, *command), (0, True))



class Install(unittest.TestCase):
    """install.sh in a home of its own."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home)
        self.targets = [os.path.join(self.home, ".claude", "skills"), os.path.join(self.home, ".agents", "skills")]

    def install(self, *args, script=os.path.join(support.SKILLS, "install.sh"), **env):
        given = {name: value for name, value in os.environ.items() if not name.startswith("ESZ_")}
        return subprocess.run(["sh", script] + list(args), env=dict(given, HOME=self.home, **env),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")

    def checkout(self, *path, skills=("esz-init",)):
        """A checkout of its own with the given skills: the path of its script."""
        folder = os.path.join(self.home, *path)
        for name in skills:
            os.makedirs(os.path.join(folder, name))
            support.write(os.path.join(folder, name), "SKILL.md", "a skill\n")
        return shutil.copy(os.path.join(support.SKILLS, "install.sh"), folder)

    def tools(self, **scripts):
        """A PATH on which each named program is first the given shell script."""
        folder = tempfile.mkdtemp(dir=self.home)
        for name, script in scripts.items():
            support.write(folder, name, "#!/bin/sh\n%s\n" % script)
            os.chmod(os.path.join(folder, name), 0o755)
        return folder + os.pathsep + os.environ["PATH"]

    def test_it_links_every_skill_for_both_agents_and_takes_the_links_away_again(self):
        done = self.install()
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        for target in self.targets:
            self.assertEqual(sorted(os.listdir(target)), NAMES)
            for name in NAMES:
                self.assertTrue(os.path.islink(os.path.join(target, name)))
                self.assertEqual(front_matter(os.path.join(target, name, "SKILL.md"))[0]["name"], name)
        again = self.install()
        self.assertEqual((again.returncode, again.stdout.count("kept"), again.stdout.count("linked")), (0, 14, 0))
        self.assertEqual(self.install("--uninstall").returncode, 0)
        for target in self.targets:
            self.assertEqual(os.listdir(target), [])
        for args in (("--force",), ("--uninstall", "--force")):
            self.assertEqual(self.install(*args).returncode, 2)

    @unittest.skipIf(os.geteuid() == 0, "root removes it from a read-only directory all the same")
    def test_a_link_that_cannot_be_removed_is_a_failure(self):
        self.assertEqual(self.install().returncode, 0)
        os.chmod(self.targets[0], 0o555)
        self.addCleanup(os.chmod, self.targets[0], 0o755)
        self.assertEqual(self.install("--uninstall").returncode, 1)
        self.assertEqual((sorted(os.listdir(self.targets[0])), os.listdir(self.targets[1])), (NAMES, []))

    def test_a_name_that_is_taken_while_it_runs_is_not_linked_into(self):
        # The look finds nothing, and the name is a folder when ln starts.
        taken = 'case $2 in */esz-checks) mkdir esz-checks;; esac; exec %s "$@"' % shutil.which("ln")
        done = self.install(PATH=self.tools(ln=taken))
        self.assertEqual((done.returncode, done.stdout.count("linked")), (1, 12))
        for target in self.targets:
            self.assertEqual(os.listdir(os.path.join(target, "esz-checks")), [])

    def test_the_checkout_is_the_one_that_holds_the_script(self):
        # a/to is a link to b/sub, so a/to/../skills is b/skills, and the shell alone would read it as a/skills
        script = self.checkout("a", "skills")
        self.checkout("b", "skills")
        os.mkdir(os.path.join(self.home, "b", "sub"))
        os.symlink(os.path.join(self.home, "b", "sub"), os.path.join(self.home, "a", "to"))
        self.assertEqual(self.install(script=script).returncode, 0)
        # and a newline at the end of its name is part of it
        for other in (os.path.join(self.home, "a", "to", "..", "skills", "install.sh"), self.checkout("a", "skills\n")):
            done = self.install("--uninstall", script=other)
            self.assertEqual((done.returncode, [os.listdir(target) for target in self.targets]),
                             (1, [["esz-init"]] * 2))

    @unittest.skipIf(os.geteuid() == 0, "root reads every directory")
    def test_skills_that_cannot_be_listed_are_not_installed(self):
        script = self.checkout("checkout", skills=("esz-init", "esz-closed"))
        checkout = os.path.dirname(script)
        for path, mode in ((checkout, 0o111), (os.path.join(checkout, "esz-closed"), 0)):
            self.addCleanup(os.chmod, path, 0o755)
            os.chmod(path, mode)
            done = self.install(script=script)
            os.chmod(path, 0o755)
            self.assertIn("read", done.stderr)
            if path == checkout:
                self.assertEqual((done.returncode, os.path.exists(self.targets[0])), (2, False))
            else:
                self.assertEqual((done.returncode, os.listdir(self.targets[0])), (1, ["esz-init"]))

    def test_a_link_that_cannot_be_read_is_a_failure(self):
        script = self.checkout("checkout", skills=("esz-old",))
        os.makedirs(self.targets[0])
        os.symlink(os.path.join(os.path.realpath(os.path.dirname(script)), "esz-old"),
                   os.path.join(self.targets[0], "esz-old"))
        shutil.rmtree(os.path.join(os.path.dirname(script), "esz-old"))
        done = self.install("--uninstall", script=script, PATH=self.tools(readlink="exit 1"))
        self.assertEqual((done.returncode, os.listdir(self.targets[0])), (1, ["esz-old"]))
        self.assertIn("esz-old cannot be read", done.stderr)

    @unittest.skipIf(os.geteuid() == 0, "root reads every directory")
    def test_a_link_to_a_directory_that_cannot_be_reached_is_a_failure(self):
        closed = os.path.join(self.home, "closed")
        os.makedirs(os.path.join(closed, "skills"))
        os.mkdir(os.path.dirname(self.targets[0]))
        os.symlink(os.path.join(closed, "skills"), self.targets[0])
        self.assertEqual(self.install().returncode, 0)
        os.chmod(closed, 0)
        self.addCleanup(os.chmod, closed, 0o755)
        for end in ("", "/", "//", "/."):
            done = self.install("--uninstall", ESZ_CLAUDE_SKILLS=self.targets[0] + end)
            self.assertEqual(done.returncode, 1, end)
            self.assertIn("cannot be read", done.stderr)

    # A stand-in for mv: what the script looked at is replaced right before it is moved.
    REPLACE = 'case $1:$(pwd -P) in esz-checks:*/%s) rm "$1"; %s;; esac; ' + '%s "$@"' % shutil.which("mv")

    def replaced(self, by, **tools):
        """Uninstall, while the link of esz-checks is replaced after the script looked at it."""
        shutil.rmtree(self.targets[0], ignore_errors=True)
        self.assertEqual(self.install().returncode, 0)
        link = os.path.join(self.targets[0], "esz-checks")
        done = self.install("--uninstall", PATH=self.tools(mv=self.REPLACE % (".claude/skills", by), **tools))
        self.assertEqual((done.returncode, os.listdir(self.targets[1])), (1, []))
        return link, done.stderr

    def content(self, path):
        """What stands at a path: the target of a link, the names in a folder, or the text of a file."""
        if os.path.islink(path):
            return os.readlink(path)
        return os.listdir(path) if os.path.isdir(path) else support.read(*os.path.split(path))

    REPLACED = (('echo mine > "$1"', "mine\n"), ('ln -s /elsewhere "$1"', "/elsewhere"))

    def set_aside(self, link, said):
        """Where the message says that what was there is now."""
        return re.search("esz: %s was replaced meanwhile, and what was there could not go back: it is (.+)\n"
                         % re.escape(link), said).group(1)

    def test_what_replaces_a_link_while_it_is_removed_goes_back_to_its_place(self):
        for by, content in self.REPLACED:
            with self.subTest(by):
                link, said = self.replaced(by)
                self.assertEqual(said, "esz: %s was replaced meanwhile and is not a link to this checkout: left alone\n"
                                 % link)
                self.assertEqual((os.listdir(self.targets[0]), self.content(link)), (["esz-checks"], content))

    def test_what_cannot_go_back_is_kept_and_named(self):
        link = os.path.join(self.targets[0], "esz-checks")
        # its name is taken again, by an empty folder, right before the way back
        again = 'case $1 in -P) mkdir esz-checks;; esac; exec %s "$@"' % shutil.which("ln")
        for by, content in self.REPLACED:
            with self.subTest(by):
                _, said = self.replaced(by, ln=again)
                self.assertEqual((self.content(link), self.content(self.set_aside(link, said))), ([], content))

    def test_a_folder_that_replaces_a_link_is_kept_and_named(self):
        # It never goes back, so that it can replace nothing. A newline at the end of a path is named too.
        agent = os.path.join(os.path.realpath(self.home), "agent\n")
        os.mkdir(agent)
        os.mkdir(os.path.dirname(self.targets[0]))
        os.symlink(agent, self.targets[0])
        self.assertEqual(self.install().returncode, 0)
        done = self.install("--uninstall", PATH=self.tools(
            mv=self.REPLACE % ("agent", 'mkdir "$1" "$1/mine"')))
        aside, = os.listdir(agent)
        self.assertEqual(os.listdir(os.path.join(agent, aside, "esz-checks")), ["mine"])
        self.assertEqual((done.returncode, done.stderr), (1, "esz: %s/esz-checks was replaced meanwhile, and what was "
                         "there could not go back: it is %s/%s/esz-checks\n" % (self.targets[0], agent, aside)))

    def test_a_directory_whose_path_changes_meanwhile_hides_nothing(self):
        first, second = os.path.join(self.home, "first"), os.path.join(self.home, "second")
        for path in (first, second, os.path.dirname(self.targets[0])):
            os.mkdir(path)
        os.symlink(first, self.targets[0])
        self.assertEqual(self.install().returncode, 0)
        done = self.install("--uninstall", PATH=self.tools(
            mv=self.REPLACE % ("first", 'echo mine > "$1"') + '; ln -sfn "%s" "%s"' % (second, self.targets[0])))
        self.assertEqual((done.returncode, os.listdir(first), os.listdir(second)), (1, ["esz-checks"], []))
        self.assertEqual(self.content(os.path.join(first, "esz-checks")), "mine\n")

    @unittest.skipIf(os.geteuid() == 0, "root reads every directory")
    def test_a_directory_that_cannot_be_read_is_a_failure_and_a_missing_one_is_not(self):
        self.assertEqual(self.install("--uninstall").returncode, 0)  # neither is there
        parent = os.path.dirname(self.targets[0])
        for path, mode in ((self.targets[0], 0o000), (self.targets[0], 0o300), (self.targets[0], 0o600),
                           (parent, 0o000), (parent, 0o600)):
            with self.subTest("%s %o" % (os.path.basename(path), mode)):
                self.assertEqual(self.install().returncode, 0)
                os.chmod(path, mode)
                try:
                    done = self.install("--uninstall")
                finally:
                    os.chmod(path, 0o755)
                self.assertEqual((done.returncode, os.listdir(self.targets[1])), (1, []))
                self.assertIn(self.targets[0] + " cannot be read", done.stderr)
                self.assertEqual(sorted(os.listdir(self.targets[0])), NAMES)

    @unittest.skipIf(os.geteuid() == 0, "root reads every directory")
    def test_a_directory_that_is_closed_meanwhile_is_a_failure(self):
        for mode in ("600", "300"):
            with self.subTest(mode):
                self.assertEqual(self.install().returncode, 0)
                try:  # right after the first link is gone
                    done = self.install("--uninstall", PATH=self.tools(
                        rmdir='%s "$@"; chmod %s .' % (shutil.which("rmdir"), mode)))
                finally:
                    for target in self.targets:
                        os.chmod(target, 0o755)
                self.assertEqual(done.returncode, 1)
                for target in self.targets:
                    self.assertIn(target + " cannot be read", done.stderr)

    def test_a_link_with_another_spelling_is_the_same_where_the_file_system_says_so(self):
        if not os.path.exists(os.path.join(self.home, "..", os.path.basename(self.home).swapcase())):
            self.skipTest("this file system tells upper from lower case")
        self.assertEqual(self.install().returncode, 0)
        for old, new in (("esz-checks", "esz-Checks"), ("esz-image", "ESZ-image")):
            os.rename(os.path.join(self.targets[0], old), os.path.join(self.targets[0], new))
        self.assertEqual(self.install().stdout.count("kept"), 14)
        self.assertEqual(self.install("--uninstall").returncode, 0)
        self.assertEqual([os.listdir(target) for target in self.targets], [[], []])

    def test_a_foreign_link_with_almost_our_target_is_left_alone(self):
        foreign = {"esz-image": os.path.join(os.path.realpath(support.SKILLS), "ESZ-image"),
                   "esz-checks": "/elsewhere/ESZ-Checks", "esz-init": "/elsewhere/esz-init"}
        os.makedirs(self.targets[0])
        for name, target in foreign.items():
            os.symlink(target, os.path.join(self.targets[0], name))
        for args, count in (((), 7), (("--uninstall",), 3)):
            done = self.install(*args)
            self.assertEqual((done.returncode, len(os.listdir(self.targets[0]))), (1, count))
            for name, target in foreign.items():
                path = os.path.join(self.targets[0], name)
                self.assertEqual(os.readlink(path), target)
                self.assertIn(path + " exists and is not a link to this checkout: left alone", done.stderr)

    def test_a_link_to_a_skill_that_left_the_checkout_is_removed_too(self):
        script = self.checkout("checkout", skills=("esz-init", "esz-old"))
        checkout = os.path.dirname(script)
        self.assertEqual(self.install(script=script).returncode, 0)
        self.assertEqual(sorted(os.listdir(self.targets[0])), ["esz-init", "esz-old"])
        shutil.rmtree(os.path.join(checkout, "esz-old"))
        os.remove(os.path.join(checkout, "esz-init", "SKILL.md"))
        self.assertEqual(self.install("--uninstall", script=script).returncode, 0)
        self.assertEqual([os.listdir(target) for target in self.targets], [[], []])
        self.assertEqual(self.install(script=script).returncode, 2)  # and nothing to install is no success

    def test_a_signal_in_the_middle_of_a_removal_leaves_nothing_half_done(self):
        self.assertEqual(self.install().returncode, 0)
        done = self.install("--uninstall", PATH=self.tools(mv='kill -TERM "$PPID"; exec %s "$@"' % shutil.which("mv")))
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual([os.listdir(target) for target in self.targets], [[], []])

    def test_it_leaves_alone_what_is_not_its_own_link(self):
        other = os.path.join(self.home, "other-checkout", "esz-image")
        folder, link, dangling, newline = [os.path.join(self.targets[0], name) for name in (
            "esz-study", "esz-image", "esz-init", "esz-checks")]
        for path in (folder, other):
            os.makedirs(path)
            support.write(path, "SKILL.md", "someone else's\n")
        os.symlink(other, link)
        os.symlink(os.path.join(self.home, "gone"), dangling)
        os.symlink(os.path.join(os.path.realpath(support.SKILLS), "esz-checks\n"), newline)  # almost ours
        for args, left in (((), NAMES), (("--uninstall",), ["esz-checks", "esz-image", "esz-init", "esz-study"])):
            done = self.install(*args)
            self.assertEqual(done.returncode, 1)
            for path in (folder, link, dangling, newline):
                self.assertIn(path + " exists and is not a link to this checkout: left alone", done.stderr)
            self.assertEqual(sorted(os.listdir(self.targets[0])), left)
            self.assertEqual((os.readlink(link), os.readlink(dangling)), (other, os.path.join(self.home, "gone")))
            for path in (folder, other):
                self.assertEqual(os.listdir(path), ["SKILL.md"])
                self.assertEqual(support.read(path, "SKILL.md"), "someone else's\n")
        self.assertFalse(os.path.exists(os.path.join(self.home, "gone")))


if __name__ == "__main__":
    unittest.main()
