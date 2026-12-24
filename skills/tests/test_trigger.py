"""The trigger for GitHub Actions: rendered from the record, checked statically, never run here."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

import support
from support import check, commit, git

trigger = support.load("trigger")
ACTIONLINT = "rhysd/actionlint@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667"
WORKFLOW = ".github/workflows/esz-ci.yml"


def record(**change):
    project = support.read_json(support.MINIMAL, ".esz/project.json")
    project.update(change)
    return project


def render(project):
    with open(trigger.TEMPLATE, encoding="utf-8") as handle:
        return trigger.render(project, handle.read())


def steps_of(text):
    """The steps of the one job, each as its lines. Enough YAML for a file we render ourselves."""
    body = text.split("    steps:\n", 1)[1]
    return [("      - " + part).splitlines() for part in body.split("      - ")[1:]]


def script_of(step):
    start = step.index("        run: |") + 1
    return "\n".join(line[10:] for line in step[start:]) + "\n"


class Rendering(unittest.TestCase):
    def setUp(self):
        self.text, self.gaps = render(record())
        self.steps = steps_of(self.text)

    def test_it_runs_on_the_three_events_and_on_nothing_else(self):
        on = self.text.split("\non:\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(on, "  pull_request:\n  push:\n    branches:\n      - 'main'\n    tags:\n      - '**'")

    def test_it_does_not_start_on_tags_when_no_tag_can_bind_a_version(self):
        text, _ = render(record(version={"rule": "revision"}))
        on = text.split("\non:\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(on, "  pull_request:\n  push:\n    branches:\n      - 'main'")
        self.assertEqual(self.text.replace("    tags:\n      - '**'\n", ""), text)  # and nothing else differs

    def test_it_sets_up_the_toolchain_the_record_names_and_no_other(self):
        self.assertEqual(self.gaps, [])
        self.assertIn("uses: actions/setup-python@", self.text)
        self.assertIn("python-version: '3.12'", self.text)
        for other in ("setup-java", "setup-node", "setup-go", "corepack"):
            self.assertNotIn(other, self.text)

    def test_every_action_is_pinned_by_a_full_revision(self):
        uses = re.findall(r"uses: (\S+)", self.text)
        self.assertEqual(len(uses), 3)
        for item in uses:
            self.assertRegex(item, r"^actions/[a-z-]+@[0-9a-f]{40}$")

    def test_permissions_are_read_only_and_no_secret_is_named(self):
        self.assertIn("\npermissions:\n  contents: read\n\n", self.text)
        self.assertEqual(self.text.count("permissions:"), 1)
        for word in ("secrets.", "GITHUB_TOKEN", "github.token", "id-token", "write"):
            self.assertNotIn(word, self.text)

    def test_the_checkout_keeps_no_credential_and_fetches_the_tags(self):
        checkout = "\n".join(self.steps[0])
        self.assertIn("uses: actions/checkout@", checkout)
        self.assertIn("persist-credentials: false", checkout)
        self.assertIn("fetch-tags: true", checkout)

    def test_the_only_commands_are_the_body_and_the_summary(self):
        scripts = [script_of(step) for step in self.steps if "        run: |" in step]
        self.assertEqual(len(scripts), 2)
        self.assertEqual([line for line in scripts[0].splitlines() if not line.startswith((" ", "case", "esac"))],
                         ["export ESZ_SUBJECT ESZ_REF", "ci/verify",
                          "test -f ci-out/result.json # without a result nothing was verified"])
        self.assertIn('cat ci-out/CARD.md >> "$GITHUB_STEP_SUMMARY"', scripts[1])
        self.assertNotIn("run: ", self.text.replace("run: |", ""))

    def test_nothing_lets_the_job_pass_when_the_body_fails(self):
        for word in ("continue-on-error", "|| true", "set +e", "exit 0", "always()"):
            self.assertNotIn(word, self.text)
        guarded = [step[0] for step in self.steps if any(line.strip().startswith("if:") for line in step)]
        self.assertEqual(guarded, ["      - name: Show the project card", "      - name: Keep the results"])
        self.assertEqual(self.text.count("if: ${{ !cancelled() }}"), 2)
        self.assertEqual(self.steps[-1][0], "      - name: Keep the results")
        self.assertIn("          path: ci-out/", self.steps[-1])

    def test_rendering_twice_gives_the_same_bytes(self):
        self.assertEqual(render(record()), (self.text, []))


class Switches(unittest.TestCase):
    def test_java_node_with_corepack_and_go(self):
        text, gaps = render(record(prerequisites=[
            {"name": "java", "version": "17"}, {"name": "node", "version": "22.x"}, {"name": "corepack"},
            {"name": "go", "version": "1.24"}, {"name": "docker"}, {"name": "git"}]))
        self.assertEqual(gaps, [])
        for line in ("distribution: 'temurin'", "java-version: '17'", "node-version: '22.x'", "go-version: '1.24'",
                     "        run: corepack enable"):
            self.assertIn(line, text)
        self.assertNotIn("setup-python", text)
        names = [step[0] for step in steps_of(text)]
        self.assertLess(names.index("      - name: Set up Node"),
                        names.index("      - name: Enable the package manager that the repository pins"))
        self.assertLess(names.index("      - name: Enable the package manager that the repository pins"),
                        names.index("      - name: Run the pipeline body"))

    def test_a_prerequisite_without_a_switch_is_a_gap_and_is_not_improvised(self):
        text, gaps = render(record(prerequisites=[{"name": "python", "version": "3.12"}, {"name": "postgresql"}]))
        self.assertEqual(gaps, ["postgresql"])
        self.assertIn("# Not set up here, a gap of this trigger that the proposal reports: postgresql.", text)
        self.assertNotIn("services:", text)
        self.assertNotIn("# Not set up here", render(record())[0])

    def test_what_the_template_cannot_render_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'prerequisite "node" needs a version'):
            render(record(prerequisites=[{"name": "node"}]))
        with self.assertRaisesRegex(ValueError, 'prerequisite "corepack" needs the prerequisite "node"'):
            render(record(prerequisites=[{"name": "corepack"}]))

    def test_no_placeholder_or_marker_is_left(self):
        text, _ = render(record(prerequisites=[{"name": name, "version": "1"} for name in trigger.SETUP]
                                + [{"name": "corepack"}, {"name": "mysql"}]))
        self.assertIsNone(trigger.PLACE.search(text))
        self.assertNotIn("#if", text)
        self.assertNotIn("#end", text)


class EventMapping(unittest.TestCase):
    """Static matching: the script of the body step is run alone, with the variables GitHub would set
    and a stand-in for ci/verify. No workflow is executed."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        steps = steps_of(render(record())[0])
        self.script = script_of(next(step for step in steps if step[0] == "      - name: Run the pipeline body"))
        os.makedirs(os.path.join(self.dir, "ci"))
        self.stand_in('mkdir -p ci-out; : > ci-out/result.json; printf "%s|%s\\n" "$ESZ_SUBJECT" "$ESZ_REF"')

    def stand_in(self, line):
        path = os.path.join(self.dir, "ci", "verify")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\n%s\n" % line)
        os.chmod(path, 0o755)

    def run_event(self, event, ref, **more):
        env = support.clean_env(dict(more, GITHUB_EVENT_NAME=event, GITHUB_REF=ref))
        return subprocess.run(["bash", "-e", "-c", self.script], cwd=self.dir, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, encoding="utf-8")

    def test_each_event_is_mapped_to_its_subject_and_ref(self):
        cases = (("pull_request", "refs/pull/42/merge", "pull-request|refs/remotes/pull/42/merge"),
                 ("push", "refs/heads/main", "mainline|refs/heads/main"),
                 ("push", "refs/tags/v1.2.3", "tag|refs/tags/v1.2.3"),
                 ("push", "refs/heads/feature", "|"),
                 ("workflow_dispatch", "refs/heads/main", "|"))
        for event, ref, expected in cases:
            with self.subTest(event=event, ref=ref):
                done = self.run_event(event, ref)
                self.assertEqual((done.returncode, done.stdout.strip()), (0, expected), done.stderr)

    def test_the_exit_status_of_the_body_is_the_exit_status_of_the_step(self):
        self.stand_in("exit 3")
        self.assertEqual(self.run_event("push", "refs/heads/main").returncode, 3)

    def test_a_body_that_leaves_with_0_and_no_result_does_not_pass(self):
        # Two generated bodies did this for a tag: green on GitHub, and nothing was verified.
        self.stand_in("exit 0")
        self.assertEqual(self.run_event("push", "refs/tags/v1.2.3").returncode, 1)

    def test_a_pull_request_into_another_branch_is_verified_like_any_other(self):
        done = self.run_event("pull_request", "refs/pull/42/merge", GITHUB_BASE_REF="another")
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "pull-request|refs/remotes/pull/42/merge"))

    def test_the_mapped_refs_are_confirmed_in_a_checkout_laid_out_as_the_action_lays_it_out(self):
        # What actions/checkout at the pinned revision does with fetch-depth 1 and fetch-tags true
        # (its src/ref-helper.ts): tags by refspec, the pushed commit under refs/remotes, and for a
        # pull request the merge commit under refs/remotes/pull/N/merge, checked out detached.
        origin = support.new_repo(os.path.join(self.dir, "origin"))
        commit(origin)
        tagged = commit(origin, text="two\n", message="the tagged commit")
        git(origin, "tag", "-a", "-m", "release", "v1.2.3")
        merge = commit(origin, text="three\n", message="the merge commit of a pull request")
        git(origin, "update-ref", "refs/pull/42/merge", merge)
        git(origin, "reset", "-q", "--hard", tagged)
        project = {"flow": {"mainline": "main"}, "version": {"rule": "semver-tag", "tag_prefix": "v"}}
        tags = "+refs/tags/*:refs/tags/*"
        layouts = {
            "pull_request": ("refs/pull/42/merge", [tags, "+%s:refs/remotes/pull/42/merge" % merge],
                             ["--detach", "refs/remotes/pull/42/merge"], ("pull-request", merge, None, [])),
            "push": ("refs/heads/main", [tags, "+%s:refs/remotes/origin/main" % tagged],
                     ["-B", "main", "refs/remotes/origin/main"], ("mainline", tagged, None, ["v1.2.3"])),
            "tag": ("refs/tags/v1.2.3", [tags], ["--detach", "refs/tags/v1.2.3"],
                    ("tag", tagged, "1.2.3", ["v1.2.3"])),
        }
        for name, (ref, refspecs, checkout, expected) in layouts.items():
            with self.subTest(name):
                clone = support.new_repo(os.path.join(self.dir, "clone-" + name))
                git(clone, "remote", "add", "origin", origin)
                git(clone, "-c", "protocol.file.allow=always", "fetch", "-q", "--no-tags", "--depth=1", "origin",
                    *refspecs)
                git(clone, "checkout", "-q", "--force", *checkout)
                mapped = self.run_event("push" if name == "tag" else name, ref).stdout.strip()
                subject, _, passed = mapped.partition("|")
                facts = check.git_facts(project, subject, passed, clone)
                self.assertEqual((facts["subject"]["kind"], facts["revision"], facts["identity"]["version"],
                                  [tag["name"] for tag in facts["tags"] if tag["annotated"]]), expected,
                                 facts["subject"])


class RendererCommand(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.project = support.make_project(self.dir)

    def test_the_committed_workflow_equals_a_new_rendering(self):
        self.assertEqual(support.python(self.project, "ci/esz/trigger.py", "--check").returncode, 0)
        printed = support.python(self.project, "ci/esz/trigger.py", "--print").stdout
        self.assertEqual(printed, support.read(self.project, WORKFLOW))
        self.assertEqual(printed, render(record())[0])
        self.assertEqual(git(self.project, "status", "--porcelain"), "")  # and it left no file behind

    def test_an_edited_workflow_is_found(self):
        support.edit(self.project, WORKFLOW, "timeout-minutes: 60", "timeout-minutes: 600")
        done = support.python(self.project, "ci/esz/trigger.py", "--check")
        self.assertEqual(done.returncode, 1)
        self.assertIn("differs from a new rendering", done.stderr)

    def test_the_comparison_is_of_bytes_and_other_line_endings_differ(self):
        path = os.path.join(self.project, WORKFLOW)
        with open(path, "rb") as handle:
            rendered = handle.read()
        self.assertNotIn(b"\r", rendered)
        with open(path, "wb") as handle:
            handle.write(rendered.replace(b"\n", b"\r\n"))
        done = support.python(self.project, "ci/esz/trigger.py", "--check")
        self.assertEqual(done.returncode, 1)
        self.assertIn("differs from a new rendering", done.stderr)
        self.assertEqual(support.python(self.project, "ci/esz/trigger.py").returncode, 0)  # rendered again
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), rendered)
        os.remove(path)
        self.assertEqual(support.python(self.project, "ci/esz/trigger.py", "--check").returncode, 1)

    def test_a_record_that_names_a_prerequisite_twice_renders_nothing(self):
        support.edit_record(self.project, lambda item: item["prerequisites"].append({"name": "python",
                                                                                     "version": "3.9"}))
        done = support.python(self.project, "ci/esz/trigger.py", "--print")
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn('.name: duplicate name "python"', done.stderr)

    def test_a_gap_is_reported_by_the_command(self):
        support.edit_record(self.project, lambda item: item["prerequisites"].append({"name": "postgresql"}))
        done = support.python(self.project, "ci/esz/trigger.py", "--print")
        self.assertEqual(done.returncode, 0)
        self.assertIn('the template has no setup for the prerequisite "postgresql"', done.stderr)

    def test_an_invalid_record_renders_nothing(self):
        support.edit_record(self.project, lambda item: item["flow"].update(mainline="main\n      - '**'"))
        done = support.python(self.project, "ci/esz/trigger.py", "--print")
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn("$.flow.mainline", done.stderr)

    def test_actionlint_accepts_the_workflow(self):
        every = record(prerequisites=[{"name": name, "version": "21"} for name in trigger.SETUP]
                       + [{"name": "corepack"}])
        support.write(self.project, ".github/workflows/esz-every-switch.yml", render(every)[0])
        if shutil.which("actionlint"):
            command = ["actionlint"]
        elif support.docker_running():
            command = ["docker", "run", "--rm", "--volume", self.project + ":/repo:ro", "--workdir", "/repo",
                       ACTIONLINT, "-color=false"]
        else:
            self.skipTest("neither actionlint nor a running Docker: the workflow was not linted")
        done = subprocess.run(command, cwd=self.project, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              encoding="utf-8", timeout=600)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, ""), done.stderr)


if __name__ == "__main__":
    unittest.main()
