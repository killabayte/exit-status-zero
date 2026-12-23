"""The verdict of a run, without Docker: the steps run for real, and what the image commands would
leave in ci-out/ is written by the test.

test_pipeline.py establishes the same rules end to end with Docker. These tests keep the logic
covered where no daemon runs, and they reach states of a run that are hard to produce for real.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import support
from support import check

SECTIONS = ["Result", "Identity", "Flow", "Versioning", "Containerisation", "Tests and code quality", "Security evidence",
            "Delivery readiness"]
BREAK_ONE_TEST = ('self.assertIn("fixture", app.GREETING)', 'self.assertIn("mixture", app.GREETING)')


def shell_quote(text):
    return "'" + text.replace("'", "'\\''") + "'"


class Body(unittest.TestCase):
    """A project made from a fixture, and a stand-in for its ci/verify."""
    fixture = "minimal"
    # The steps that need Docker. The test plays them: it writes what the step and the image
    # commands would leave, and the shipped checker observes the step and judges the run.
    played = {"minimal": ("image-build", "sbom"), "services": ("build", "sbom-owners", "sbom-vets")}

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.project = support.make_project(self.dir, fixture=self.fixture)
        self.env = support.clean_env()
        self.record = support.read_json(self.project, ".esz/project.json")  # what ci/verify runs
        self.images = {image["name"]: image for image in self.record["images"]}

    def digest(self, name):
        return support.digest_of(name)

    def observe(self, when, step, local):
        """The shipped observation of a step, with the local daemon played by the test."""
        code = ("import json, sys; sys.path.insert(0, 'ci/esz'); import check; local = json.loads(%r); "
                "check.local_image = lambda ref, strict=False: local.get(ref); sys.exit(check.cmd_observe(%r, %r))"
                % (json.dumps(local), when, step))
        return "python3 -c " + shell_quote(code)

    def run_body(self, states=None, sboms=None, skip=(), exits=None, registry=True, extra=(), env=None,
                 was=None, left=None, unobserved=()):
        """What ci/verify does, with a stand-in for every step that needs Docker.

        states: image name -> the state of that image, or None for no state (default: pushed,
        resolved and probed). sboms: SBOM check name -> the document its step writes, or None
        for no report (default: an SBOM of its image). exits: step name -> exit status of a
        played step. was, left: image name -> the local image there was before its producing
        step and after it (default: none before, and after it the one that was pushed).
        unobserved: (when, step) for an observation of a played step that fails.
        extra: shell lines to run just before esz_finish.
        """
        states = dict({name: support.stand_in_image(image) for name, image in self.images.items()}, **(states or {}))
        address = support.REGISTRY if registry is True else registry
        stage, written = os.path.join(self.dir, "stage"), os.path.join(self.dir, "written")
        for folder in (stage, written):
            shutil.rmtree(folder, ignore_errors=True)
            os.makedirs(folder)
        if registry:
            support.write(stage, "registry.json", json.dumps(support.stand_in_registry(address)))
        for name, state in states.items():
            if state is not None:
                support.write(stage, "images/%s/state.json" % name, json.dumps(state))

        def local(given, default):
            """Image name -> identifier, as the references that the daemon is asked about."""
            found = dict(default, **(given or {}))
            return {"%s/%s:esz-stand-in" % (address, name): ident for name, ident in found.items() if ident}

        pushed = {name: state.get("local_id") for name, state in states.items() if state}
        script = [". ci/esz/lib.sh", "esz_begin", "cp -R %s/. ci-out/" % shell_quote(stage)]
        for step in self.record["steps"]:
            if step["name"] in skip:
                continue
            if step["name"] not in self.played[self.fixture]:
                script.append("esz_step %s %s" % (step["name"], shell_quote(step["command"])))
                continue
            folder = "ci-out/steps/" + step["name"]
            script += ["mkdir -p %s && echo %s >> ci-out/steps/order" % (folder, step["name"]),
                       "printf '%%s' %s > %s/command" % (shell_quote(step["command"]), folder),
                       self.observe("before", step["name"], local(was, {}))
                       if ("before", step["name"]) not in unobserved else ":"]
            for item in self.record["checks"]:
                if item["kind"] == "sbom" and item["mode"] != "off" and item["step"] == step["name"]:
                    text = (sboms or {}).get(item["name"], support.spdx(item["image"], self.digest(item["image"])))
                    if text is not None:
                        support.write(written, item["name"], text)
                        script.append("cp %s %s" % (shell_quote(os.path.join(written, item["name"])),
                                                    shell_quote(item["reports"][0])))
            script += ["echo %d > %s/exit" % ((exits or {}).get(step["name"], 0), folder),
                       self.observe("after", step["name"], local(left, pushed))
                       if ("after", step["name"]) not in unobserved else ":"]
        script += list(extra) + ["esz_finish"]
        done = subprocess.run(["sh", "-c", "\n".join(script)], cwd=self.project, env=dict(self.env, **(env or {})),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        result, card = (support.read_json(self.project, "ci-out/result.json"),
                        support.read(self.project, "ci-out/CARD.md"))
        self.assert_the_card_follows_from_the_result(result, card)
        return done.returncode, result, card, done.stdout

    def assert_the_card_follows_from_the_result(self, result, card):
        """After every run of these tests: the same files give the same card, and its first part agrees
        with the verdict in the exit status, in whether there is a blocker and in the number of findings."""
        record = support.read_json(self.project, "ci-out/project.json")
        self.assertEqual(check.render_card(record, result), card)
        found, verdict = check.findings(record, result), result["verdict"]
        self.assertEqual(sum(item["mandatory"] for item in found), len(verdict["not_established"]), found)
        self.assertEqual(sum(not item["mandatory"] for item in found), len(verdict["advisory"]), found)
        self.assertIn("\n**%s**, exit %d. " % ("PASSED" if verdict["exit"] == 0 else "FAILED", verdict["exit"]), card)
        self.assertEqual("### First blocker" in card, verdict["exit"] != 0)

    def mode(self, name, mode):
        support.edit_record(self.project, lambda item: support.by_name(item["checks"], name).update(mode=mode))
        self.record = support.read_json(self.project, ".esz/project.json")

    def change_record(self, change):
        support.edit_record(self.project, change)
        self.record = support.read_json(self.project, ".esz/project.json")

    def results(self, result, name):
        found = support.by_name(result["images"], name)["results"]
        return [found[key]["established"] for key in ("built_from_checkout", "digest_resolved", "smoke_passed")]

    def assert_valid_result_and_card(self, result, card):
        errors = []
        with open(os.path.join(support.ESZ, "result.schema.json"), encoding="utf-8") as handle:
            check.check_schema(result, json.load(handle), "$", errors)
        self.assertEqual(errors, [])
        self.assertEqual([line[3:] for line in card.splitlines() if line.startswith("## ")], SECTIONS)
        for line in card.splitlines():
            if line.startswith("- "):
                self.assertRegex(line, r"^- \[(accepted|declined|observed)\] ")


def first_part(card):
    return card[card.index("## Result\n"):card.index("## Identity\n")]


class TheResultComesFirst(Body):
    """What a reader learns from the first part of the card, without the rest and without a log."""

    def test_a_success_names_the_revision_and_the_image(self):
        code, result, card, output = self.run_body()
        text = first_part(card)
        self.assertIn("**PASSED**, exit 0.", text)
        self.assertIn("- [observed] Revision: `%s`, clean tree\n" % result["revision"], text)
        self.assertIn("- [observed] Image `minimal`: `%s`, built from this checkout\n" % self.digest("minimal"), text)
        self.assertIn("- [declined] Checks that are switched off: `image-scan`\n", text)
        self.assertNotIn("To reproduce", text)

    def test_a_failed_smoke_test_says_what_was_expected_and_seen_and_how_to_repeat_it(self):
        def ask_more(item):
            item["images"][0]["smoke"].update(contains="it's `here`", env=["A=b c"], command=["serve", "--now"])
        self.change_record(ask_more)
        state = support.stand_in_image(self.record["images"][0], passed=False)
        state["smoke"].update(status=200, attempts=7, seconds=60, reason="GET :8080/ answered 500; expected " + state["smoke"]["expects"])
        code, result, card, output = self.run_body(states={"minimal": state})
        text = first_part(card)
        self.assertEqual(code, 1)
        self.assertIn("Mandatory results: 1 failed.", text)
        self.assertIn("### First blocker: the smoke test of image `minimal` failed\n", text)
        self.assertIn("- [accepted] Expected: GET `/` on port 8080 answers 200 with the text `` it's `here` ``\n", text)
        self.assertIn("- [observed] What happened: it answered 200, and that text is not in the answer "
                      "(attempts: 7, seconds: 60)\n", text)
        self.assertIn("`ci-out/images/minimal/smoke.log`", text)
        self.assertIn("docker run --rm --pull never --publish 127.0.0.1:8080:8080 --env 'A=b c' "
                      "localhost/minimal:esz-again serve --now\n", text)
        self.assertIn("curl --include http://127.0.0.1:8080/\n", text)
        state["smoke"].update(status=500)  # another status: nothing is said about the text
        text = first_part(self.run_body(states={"minimal": state})[2])
        self.assertNotIn("not in the answer", text)
        self.assertIn("What happened: GET :8080/ answered 500 (attempts: 7, seconds: 60)\n", text)

    def test_a_failed_test_is_named_and_its_command_repeats_the_failure(self):
        support.edit(self.project, "tests/test_app.py", *BREAK_ONE_TEST)
        code, result, card, output = self.run_body()
        text = first_part(card)
        self.assertIn("the tree had 1 changed or untracked path(s) that are not part of it", text)
        self.assertIn("The changed or untracked paths are not in a clone, so it may behave differently.", text)
        self.assertIn("### First blocker: check `unit-tests` failed\n", text)
        self.assertIn("1 failed, 0 skipped: `test_app.GreetingTest.test_greeting_names_the_fixture`\n", text)
        self.assertIn("`ci-out/steps/unit-tests/log.txt`", text)
        command = text.split("```sh\n")[1].split("```")[0]
        again = subprocess.run(["sh", "-c", command], cwd=self.project, env=self.env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, encoding="utf-8")
        self.assertEqual((again.returncode, again.stdout), (1, "2 test(s), 1 failed\n"))

    def test_a_result_that_is_missing_is_not_called_failed(self):
        self.change_record(lambda item: support.by_name(item["steps"], "unit-tests").update(command="true"))
        text = first_part(self.run_body()[2])
        self.assertIn("Mandatory results: 1 could not be established.", text)
        self.assertIn("### First blocker: check `unit-tests` could not be established\n", text)
        self.assertIn("What happened: unit: no report matches", text)

    def test_an_advisory_failure_is_never_the_blocker(self):
        self.mode("unit-tests", "advisory")
        support.edit(self.project, "tests/test_app.py", *BREAK_ONE_TEST)
        text = first_part(self.run_body()[2])
        self.assertIn("**PASSED**", text)
        self.assertIn("### Advisory: these do not fail the run\n\n- [observed] Check `unit-tests` failed: ", text)
        failed = support.stand_in_image(self.images["minimal"], passed=False)
        failed["smoke"].update(status=404, attempts=2, seconds=60)
        text = first_part(self.run_body(states={"minimal": failed})[2])  # its step ran after that check
        self.assertIn("### First blocker: the smoke test of image `minimal` failed\n", text)
        self.assertLess(text.index("### First blocker"), text.index("### Advisory"))

    def test_an_image_without_a_digest_or_of_another_build_is_not_shown_as_the_image_of_this_run(self):
        text = first_part(self.run_body(states={"minimal": None})[2])
        self.assertIn("- [observed] Image `minimal`: this run has no digest of it\n", text)
        self.assertNotIn("sha256:", text)
        text = first_part(self.run_body(exits={"image-build": 1})[2])  # an image of an earlier build is there
        self.assertIn("`%s` was pushed under this name, and it is NOT established that this checkout built it\n"
                      % self.digest("minimal"), text)
        self.assertIn("### First blocker: the build of image `minimal` failed\n", text)

    def test_the_first_blocker_is_the_first_of_the_run(self):
        support.edit(self.project, "tests/test_app.py", *BREAK_ONE_TEST)
        text = first_part(self.run_body(states={"minimal": None}, exits={"image-build": 1})[2])
        self.assertIn("Mandatory results: 2 failed, 2 could not be established.", text)
        said = ["### First blocker: check `unit-tests` failed", "- [observed] The build of image `minimal` failed: ",
                "- [observed] The digest of image `minimal` could not be established: ",
                "- [observed] The smoke test of image `minimal` could not be established: ",
                "A later one may follow from an earlier one."]
        self.assertEqual(sorted(said, key=text.index), said)
        text = first_part(self.run_body(skip=("unit-tests",), states={"minimal": None})[2])  # in its place all the same
        self.assertIn("### First blocker: check `unit-tests` could not be established\n", text)
        problem = ["esz_problem 'a planted problem of the run'"]
        text = first_part(self.run_body(extra=problem)[2])  # a test fails too, and nothing says which came first
        self.assertIn("### First blocker: check `unit-tests` failed\n", text)
        self.assertIn("- [observed] The run as a whole could not be established: a planted problem of the run\n", text)
        support.edit(self.project, "tests/test_app.py", *reversed(BREAK_ONE_TEST))
        text = first_part(self.run_body(extra=problem)[2])
        self.assertIn("### First blocker: the run as a whole could not be established\n", text)
        self.assertIn("- [observed] What happened: a planted problem of the run\n", text)

    def test_the_short_way_starts_no_older_image_after_a_failed_build(self):
        state = support.stand_in_image(self.images["minimal"], passed=False)
        state["smoke"].update(status=404, attempts=2, seconds=60)
        block = first_part(self.run_body(states={"minimal": state})[2]).split("```sh\n")[1].split("```")[0]
        tools = os.path.join(self.dir, "tools")
        os.makedirs(tools)
        for build, called in ((0, ["version", "build", "run"]), (1, ["version", "build"])):
            support.write(tools, "docker", '#!/bin/sh\necho "$1" >> %s\n[ "$1" != build ] || exit %d\n'
                          % (shell_quote(os.path.join(tools, "called-%d" % build)), build))
            os.chmod(os.path.join(tools, "docker"), 0o755)
            subprocess.run(["sh", "-c", block], cwd=self.project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env=dict(self.env, PATH=tools + os.pathsep + self.env["PATH"]))
            self.assertEqual(support.read(tools, "called-%d" % build).split(), called)

    def test_a_text_is_shown_exactly(self):
        for text, shown in (("plain <b>", "`plain <b>`"), ("a `b` c", "``a `b` c``"), ("`b`", "`` `b` ``"),
                            ("two\nlines", '(as a JSON string) `"two\\nlines"`'),
                            ("two  spaces", '(as a JSON string) `"two  spaces"`')):
            self.assertEqual(check.exact(text), shown)

    def test_a_command_stands_in_the_card_as_it_is(self):
        command = "printf '%s\\n' '```' \"`echo '<b>'`\" && exit 3"
        self.change_record(lambda item: support.by_name(item["steps"], "unit-tests").update(command=command))
        text = first_part(self.run_body()[2])
        block = text.split("````sh\n")[1].split("\n````\n")[0]
        done = subprocess.run(["sh", "-c", block], stdout=subprocess.PIPE, encoding="utf-8")
        self.assertEqual((done.returncode, done.stdout), (3, "```\n<b>\n"))


class Verdict(Body):
    def test_everything_established(self):
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual(result["verdict"], {"established": True, "exit": 0, "not_established": [], "advisory": []})
        self.assertEqual([check_["outcome"] for check_ in result["checks"]], ["established"] * 3)
        self.assertEqual(self.results(result, "minimal"), [True, True, True])
        self.assert_valid_result_and_card(result, card)
        self.assertIn("- [observed] Not established. This pipeline verifies one revision", card)
        self.assertIn("- [declined] `image-scan` (scan): declined for the fixture", card)
        self.assertNotIn("image-scan", json.dumps(result["checks"]))
        self.assertNotIn("Images in scope", card)  # one image and nothing left out: no line about the scope

    def test_a_failed_mandatory_check_fails_the_run_and_the_card_says_why(self):
        support.edit(self.project, "tests/test_app.py", *BREAK_ONE_TEST)
        code, result, card, output = self.run_body()
        self.assertEqual(code, 1, output)
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual(tests["outcome"], "failed")
        self.assertEqual(tests["scopes"][0]["failed_cases"], ["test_app.GreetingTest.test_greeting_names_the_fixture"])
        self.assertIn("check unit-tests: failed", result["verdict"]["not_established"][0])
        self.assertIn("- [observed] This run: NOT established - 1 mandatory result(s), listed under Result", card)

    def test_the_card_tells_what_pytest_counted_and_did_not_list(self):
        report = os.path.join(support.REPORTS, "pytest-subtests-pass.xml")
        self.change_record(lambda item: support.by_name(item["steps"], "unit-tests").update(
            command="mkdir -p build/test-reports && cp %s build/test-reports/TEST-pytest.xml" % shell_quote(report)))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assert_valid_result_and_card(result, card)
        scope = support.by_name(result["checks"], "unit-tests")["scopes"][0]
        self.assertEqual((scope["cases"]["executed"], scope["reports"][0]["unlisted"]), (3, 6))
        self.assertIn("- [observed] `unit-tests`: established - unit: 3 ran, 0 failed, 0 skipped, and 6 more counted "
                      "than listed by pytest, as with subtests (surplus per report, added up)", card)

    def test_an_advisory_failure_is_listed_and_does_not_fail_the_run(self):
        self.mode("unit-tests", "advisory")
        support.edit(self.project, "tests/test_app.py", *BREAK_ONE_TEST)
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual(len(result["verdict"]["advisory"]), 1)
        self.assertIn("check unit-tests: failed", result["verdict"]["advisory"][0])
        self.assertIn("- [observed] `unit-tests`: failed", card)

    def test_a_declined_check_has_no_step_and_no_claim(self):
        self.mode("unit-tests", "off")
        code, result, card, output = self.run_body(skip=("unit-tests",))
        self.assertEqual(code, 0, output)
        self.assertEqual([item["name"] for item in result["checks"]], ["compile", "sbom"])
        self.assertEqual([step["name"] for step in result["steps"]], ["compile", "image-build", "sbom"])
        self.assertEqual(support.by_name(result["declined"], "unit-tests", "item").get("ran"), None)
        self.assertEqual(result["notes"], [])
        self.assertIn("- [declined] `unit-tests` (test): declined", card)

    def test_a_declined_check_whose_step_still_ran_is_disclosed_and_not_read(self):
        self.mode("unit-tests", "off")
        support.edit(self.project, "tests/test_app.py", *BREAK_ONE_TEST)
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual(support.by_name(result["declined"], "unit-tests", "item")["ran"], "alone")
        self.assertIn('step "unit-tests" ran although every check it produces is declined', result["notes"])
        self.assertIn('step "unit-tests" ran all the same, and its result is not read', card)

    def test_a_shared_producer_runs_for_the_check_that_is_on(self):
        def share(item):
            item["checks"].append({"name": "style", "kind": "analysis", "mode": "off", "step": "unit-tests",
                                   "reason": "declined by the owner"})
        support.edit_record(self.project, share)
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual(support.by_name(result["declined"], "style", "item")["ran"], "shared")
        self.assertEqual(result["notes"], [])
        self.assertIn('- [declined] `style` (analysis): declined by the owner; it ran as part of the shared step '
                      '"unit-tests", and its result is not read', card)

    def test_a_command_that_differs_from_the_record_is_not_established(self):
        support.edit_record(self.project, lambda item: item["steps"][1].update(command="python3 -m py_compile  *.py"))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)  # the changed check is advisory
        compiled = support.by_name(result["checks"], "compile")
        self.assertEqual((compiled["outcome"], compiled["reasons"]),
                         ("changed", ['step "compile" ran a command that differs from the accepted one']))
        self.assertEqual(support.by_name(result["steps"], "compile")["accepted_command"], "python3 -m py_compile  *.py")
        self.assertIn("The record and the run disagree", card)
        support.edit_record(self.project, lambda item: item["steps"][0].update(
            command="python3 tests/run_tests.py --all"))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 1)  # and this one is mandatory: its tests passed, and it is not established
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual((tests["outcome"], tests["scopes"][0]["outcome"]), ("changed", "established"))

    def test_a_changed_build_command_establishes_no_image(self):
        support.edit_record(self.project, lambda item: item["steps"][2].update(command="docker build ."))
        code, result, card, output = self.run_body()
        self.assertEqual((code, self.results(result, "minimal")), (1, [False, True, True]))

    def test_a_step_outside_the_record_is_disclosed(self):
        support.edit_record(self.project, lambda item: item["steps"].append({"name": "extra", "command": "true"}))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual(result["notes"], ['step "extra" is in the record and did not run'])

    def test_each_missing_image_result_fails_the_run_although_the_tests_passed(self):
        code, result, card, output = self.run_body(states={"minimal": None})
        self.assertEqual(code, 1)
        self.assertEqual(support.by_name(result["checks"], "unit-tests")["outcome"], "established")
        self.assertEqual(self.results(result, "minimal"), [False, False, False])
        self.assertIn("- [observed] `minimal`, runnable manifest: NOT established - no digest was resolved", card)
        self.assertIn('exited 0, and no image named minimal came out of it into the registry of this run',
                      support.by_name(result["images"], "minimal")["results"]["built_from_checkout"]["reason"])
        code, result, card, output = self.run_body(skip=("image-build",))
        self.assertEqual(code, 1)
        self.assertEqual(support.by_name(result["images"], "minimal")["results"]["built_from_checkout"],
                         {"established": False, "reason": 'step "image-build" did not run'})
        code, result, card, output = self.run_body(exits={"image-build": 1})  # an image of an earlier build is there
        self.assertEqual((code, self.results(result, "minimal")), (1, [False, True, True]))
        failed = dict(support.stand_in_image(self.images["minimal"], passed=False))
        code, result, card, output = self.run_body(states={"minimal": failed})
        self.assertEqual((code, self.results(result, "minimal")), (1, [True, True, False]))

    def test_a_probe_counts_only_for_the_accepted_smoke_test_and_the_resolved_digest(self):
        for change in ({"request": "GET :8080/other"}, {"expects": "200"}, {"digest": self.digest("another")},
                       {"image": "another"}):
            with self.subTest(change):
                state = support.stand_in_image(self.images["minimal"])
                state["smoke"].update(change)
                code, result, card, output = self.run_body(states={"minimal": state})
                self.assertEqual((code, self.results(result, "minimal")), (1, [True, True, False]))
                self.assertEqual(support.by_name(result["images"], "minimal")["results"]["smoke_passed"]["reason"],
                                 "the recorded probe was not made for this image, this digest and the accepted "
                                 "smoke test")
        state = support.stand_in_image(self.images["minimal"])
        state["smoke_ref"] = "%s/other@%s" % (support.REGISTRY, state["manifest"])
        self.assertEqual(self.run_body(states={"minimal": state})[0], 1)

    def test_an_sbom_of_another_image_is_a_missing_result(self):
        other = self.digest("another image")
        code, result, card, output = self.run_body(sboms={"sbom": support.spdx("another", other)})
        found = support.by_name(result["checks"], "sbom")
        self.assertEqual((code, found["outcome"], found["subject"]), (0, "missing", None))
        self.assertEqual(found["reasons"], ["its subject is %s and not the runnable manifest %s"
                                            % (other, self.digest("minimal"))])
        code, result, card, output = self.run_body(sboms={"sbom": None})
        self.assertEqual(support.by_name(result["checks"], "sbom")["reasons"],
                         ["no fresh SBOM at ci-out/reports/sbom.spdx.json"])
        code, result, card, output = self.run_body()
        found = support.by_name(result["checks"], "sbom")
        self.assertEqual((found["outcome"], found["subject"], found["image"], found["scope"], found["format"]),
                         ("established", self.digest("minimal"), "minimal", "final-image", "spdx"))
        self.mode("sbom", "mandatory")
        code, result, card, output = self.run_body(sboms={"sbom": support.spdx("another", other)})
        self.assertEqual(code, 1)

    def test_a_report_that_a_later_step_writes_is_not_credited_to_the_check(self):
        def swap(item):  # the step of the test check writes no report, and a later command does
            item["steps"][0]["command"], item["steps"][1]["command"] = (item["steps"][1]["command"],
                                                                        item["steps"][0]["command"])
        self.change_record(swap)
        code, result, card, output = self.run_body()
        self.assertEqual(code, 1, output)
        self.assertEqual([(step["name"], step["exit"], step["state"]) for step in result["steps"][:2]],
                         [("unit-tests", 0, "as recorded"), ("compile", 0, "as recorded")])
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual((tests["outcome"], tests["scopes"][0]["cases"]["executed"]), ("missing", 0))
        self.assertEqual(tests["reasons"], ["scope unit: build/test-reports/TEST-fixture.xml was written after its "
                                            "step ended"])
        self.assertEqual(tests["scopes"][0]["reports"][0]["state"], "late")
        self.assertIn("- [observed] `unit-tests`: missing - unit: 0 ran, 0 failed, 0 skipped; scope unit: "
                      "build/test-reports/TEST-fixture.xml was written after its step ended", card)

    def test_a_report_changed_or_removed_after_its_step_is_no_evidence(self):
        report = "build/test-reports/TEST-fixture.xml"
        for line, state, what in (("sleep 1; touch " + report, "replaced", "changed"),
                                  ("rm " + report, "removed", "removed")):
            with self.subTest(state):
                code, result, card, output = self.run_body(extra=[line])
                tests = support.by_name(result["checks"], "unit-tests")
                self.assertEqual((code, tests["outcome"]), (1, "missing"), output)
                self.assertEqual(tests["reasons"], ["scope unit: %s was %s after its step ended" % (report, what)])
                self.assertEqual(tests["scopes"][0]["reports"][0]["state"], state)
                self.assert_valid_result_and_card(result, card)

    def test_an_image_counts_for_the_step_that_left_it_and_for_no_other(self):
        # The record names the wrong producer: compile exits 0, and the build fails after leaving an image.
        self.change_record(lambda item: item["images"][0].update(step="compile"))
        # compile is a real step, so the shipped helper asks the daemon about the image: one that holds none
        tools = os.path.join(self.dir, "tools")
        os.makedirs(tools)
        with open(os.path.join(tools, "docker"), "w", encoding="utf-8") as handle:
            handle.write('#!/bin/sh\necho "Error: No such image: $*" >&2\nexit 1\n')
        os.chmod(os.path.join(tools, "docker"), 0o755)
        code, result, card, output = self.run_body(exits={"image-build": 1},
                                                   env={"PATH": tools + os.pathsep + self.env["PATH"]})
        self.assertEqual((code, self.results(result, "minimal")), (1, [False, True, True]), output)
        self.assertEqual(support.by_name(result["steps"], "compile")["exit"], 0)
        self.assertEqual(result["images"][0]["results"]["built_from_checkout"]["reason"],
                         'step "compile" exited 0 and left no new image named minimal: what was pushed under that '
                         'name did not come out of this step')
        self.assertIn("- [observed] `minimal`, built from this checkout: NOT established - step \"compile\" exited 0 "
                      "and left no new image named minimal", card)

    def test_the_image_that_was_pushed_is_the_one_that_its_step_left(self):
        code, result, card, output = self.run_body(left={"minimal": self.digest("another local image")})
        self.assertEqual((code, self.results(result, "minimal")), (1, [False, True, True]), output)
        self.assertEqual(result["images"][0]["results"]["built_from_checkout"]["reason"],
                         'the image that was pushed as minimal is not the one that step "image-build" left')
        # an image that was there before the step and that the step did not replace is no output of it
        there = support.stand_in_image(self.images["minimal"])["local_id"]
        code, result, card, output = self.run_body(was={"minimal": there})
        self.assertEqual((code, self.results(result, "minimal")), (1, [False, True, True]), output)
        self.assertIn("left no new image named minimal", result["images"][0]["results"]["built_from_checkout"]["reason"])
        code, result, card, output = self.run_body(left={"minimal": None})
        self.assertEqual((code, self.results(result, "minimal")), (1, [False, True, True]), output)

    def test_evidence_that_cannot_be_read_is_a_missing_result_and_the_result_is_still_written(self):
        broken = json.loads(support.spdx("minimal", self.digest("minimal")))
        broken["relationships"] = [None]
        code, result, card, output = self.run_body(sboms={"sbom": json.dumps(broken)})
        self.assertEqual(code, 0, output)  # the SBOM is advisory: listed, and the run passes
        found = support.by_name(result["checks"], "sbom")
        self.assertEqual((found["outcome"], found["reasons"]),
                         ("missing", ["ci-out/reports/sbom.spdx.json is no SBOM that can be read: its relationships "
                                      "is not a list of objects"]))
        self.assertEqual(result["verdict"]["advisory"], ["check sbom: missing (%s)" % found["reasons"][0]])
        self.assertEqual(support.by_name(result["checks"], "unit-tests")["outcome"], "established")
        self.assert_valid_result_and_card(result, card)
        # a JUnit report in an encoding that Python does not know: mandatory, so the run fails, with its artifacts
        self.change_record(lambda item: item["steps"][0].update(
            command="mkdir -p build/test-reports && printf '%s' '<?xml version=\"1.0\" encoding=\"x-no-such\"?>"
                    "<testsuite/>' > build/test-reports/TEST-fixture.xml"))
        code, result, card, output = self.run_body()
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual((code, tests["outcome"]), (1, "missing"), output)
        self.assertIn("scope unit: build/test-reports/TEST-fixture.xml: malformed XML", tests["reasons"][0])
        self.assertEqual(self.results(result, "minimal"), [True, True, True])  # unrelated outcomes are kept
        self.assert_valid_result_and_card(result, card)

    def test_a_statement_about_the_image_does_not_satisfy_a_mandatory_sbom_check(self):
        self.mode("sbom", "mandatory")
        statement = {"_type": "https://in-toto.io/Statement/v1", "predicateType": "https://spdx.dev/Document",
                     "subject": [{"digest": {"sha256": self.digest("minimal")[len("sha256:"):]}}]}
        # the envelope names the image, and what it wraps is nothing, nonsense, or the SBOM of two images
        for predicate in (None, {"spdxVersion": "nonsense"},
                          json.loads(support.spdx("pair", self.digest("minimal"), self.digest("another")))):
            with self.subTest(predicate=predicate):
                text = json.dumps(dict(statement, predicate=predicate))
                code, result, card, output = self.run_body(sboms={"sbom": text})
                found = support.by_name(result["checks"], "sbom")
                self.assertEqual((code, found["outcome"], found["subject"]), (1, "missing", None), output)
                self.assertIn("- [observed] `sbom`: missing - ci-out/reports/sbom.spdx.json is neither an SPDX nor "
                              "a CycloneDX document", card)
        ghost = json.loads(support.spdx("minimal", self.digest("minimal")))
        ghost["documentDescribes"].append("SPDXRef-ghost")  # a second subject that the document does not describe
        code, result, card, output = self.run_body(sboms={"sbom": json.dumps(ghost)})
        self.assertEqual((code, support.by_name(result["checks"], "sbom")["outcome"]), (1, "missing"), output)
        second = json.loads(support.spdx("minimal", self.digest("minimal")))
        second["packages"].append({"SPDXID": "SPDXRef-second", "versionInfo": self.digest("another")})
        second["relationships"] = [{"spdxElementId": "SPDXRef-second", "relationshipType": "DESCRIBED_BY",
                                    "relatedSpdxElement": "SPDXRef-DOCUMENT"}]  # a second subject, from its own end
        code, result, card, output = self.run_body(sboms={"sbom": json.dumps(second)})
        found = support.by_name(result["checks"], "sbom")
        self.assertEqual((code, found["outcome"], found["reasons"]),
                         (1, "missing", ["it names 2 subjects, and an SBOM here describes the one image minimal"]),
                         output)

    def test_a_step_that_was_not_observed_before_it_ran_is_credited_with_nothing(self):
        # The observation before the test step fails: a report that was there all along could pass for its output.
        tools = os.path.join(self.dir, "tools")
        os.makedirs(tools)
        with open(os.path.join(tools, "python3"), "w", encoding="utf-8") as handle:
            handle.write('#!/bin/sh\n[ "$2 $3 $4" = "observe before unit-tests" ] && exit 1\nexec %s "$@"\n'
                         % shell_quote(sys.executable))
        os.chmod(os.path.join(tools, "python3"), 0o755)
        code, result, card, output = self.run_body(env={"PATH": tools + os.pathsep + self.env["PATH"]})
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual((code, tests["outcome"], tests["scopes"][0]["cases"]["executed"]), (1, "missing", 0), output)
        self.assertEqual(tests["scopes"][0]["reports"][0]["state"], "unobserved")
        self.assertIn("cannot be credited: its step was not observed before and after it ran", tests["reasons"][0])
        self.assertIn("esz: step unit-tests is credited with nothing", output)
        self.assertEqual(len(result["verdict"]["not_established"]), 1)  # the mandatory check, and nothing else
        self.assertTrue(result["verdict"]["not_established"][0].startswith("check unit-tests: missing ("))
        self.assertFalse(os.path.exists(os.path.join(self.project, "ci-out/steps/unit-tests/before.json")))
        self.assertEqual(self.results(result, "minimal"), [True, True, True])  # the other steps were observed
        self.assert_valid_result_and_card(result, card)

    def test_a_failed_observation_of_an_advisory_check_does_not_fail_the_run(self):
        # Rule 1: what an advisory check cannot show is reported and never blocks.
        for when in ("before", "after"):
            with self.subTest(when=when):
                code, result, card, output = self.run_body(unobserved=[(when, "sbom")])
                found = support.by_name(result["checks"], "sbom")
                self.assertEqual((code, found["mode"], found["outcome"]), (0, "advisory", "missing"), output)
                self.assertEqual(result["verdict"]["not_established"], [])
                self.assertEqual(len(result["verdict"]["advisory"]), 1)
                self.assertIn("cannot be credited: its step was not observed before and after it ran",
                              result["verdict"]["advisory"][0])
        self.mode("sbom", "mandatory")
        self.assertEqual(self.run_body(unobserved=[("after", "sbom")])[0], 1)

    def test_an_observation_that_fails_writes_nothing_and_says_why(self):
        self.assertEqual(self.run_body()[0], 0)  # a run whose steps this process observes again
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.project)
        real_scan, real_docker = os.scandir, check.docker
        self.addCleanup(setattr, os, "scandir", real_scan)
        self.addCleanup(setattr, check, "docker", real_docker)
        for step in ("unit-tests", "image-build"):
            for when in ("before", "after"):
                os.remove("ci-out/steps/%s/%s.json" % (step, when))

        def refused(path="."):
            raise PermissionError(13, "Permission denied", str(path))

        os.scandir = refused  # the directory of the reports cannot be listed
        self.assertEqual(check.cmd_observe("before", "unit-tests"), 1)
        os.scandir = real_scan
        check.docker = lambda args, timeout=900: (1, "", "Cannot connect to the Docker daemon")
        self.assertEqual(check.cmd_observe("before", "image-build"), 1)
        check.docker = real_docker
        self.assertEqual(check.cmd_observe("after", "unit-tests"), 0)
        self.assertFalse(os.path.exists("ci-out/steps/unit-tests/before.json"))
        self.assertFalse(os.path.exists("ci-out/steps/image-build/before.json"))
        # the report is there, unchanged, and only one side saw it: no credit
        project, _ = check.load_project(check.BEGUN)
        result = check.judge(project, [], check.BEGUN)
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual((tests["outcome"], tests["scopes"][0]["reports"][0]["state"]), ("missing", "unobserved"))
        self.assertFalse(result["images"][0]["results"]["built_from_checkout"]["established"])
        self.assertEqual(result["verdict"]["exit"], 1)

    def test_an_image_of_a_step_that_was_not_observed_on_both_sides_is_not_credited_to_it(self):
        for when in ("before", "after"):
            with self.subTest(when=when):
                code, result, card, output = self.run_body(unobserved=[(when, "image-build")])
                self.assertEqual((code, self.results(result, "minimal")), (1, [False, True, True]), output)
                self.assertEqual(result["images"][0]["results"]["built_from_checkout"]["reason"],
                                 'step "image-build" was not observed before and after it ran, so no image named '
                                 'minimal is credited to it')
                self.assert_valid_result_and_card(result, card)

    def test_a_checker_that_fails_while_judging_still_leaves_a_result_and_a_card(self):
        self.assertEqual(self.run_body()[0], 0)  # a run to judge again, in this process
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.project)
        project, _ = check.load_project(check.BEGUN)
        shipped = check.judge_check

        def one_fails(item, *rest):
            if item["name"] == "compile":
                raise KeyError("planted")
            return shipped(item, *rest)

        self.addCleanup(setattr, check, "judge_check", shipped)
        check.judge_check = one_fails
        result = check.judge(project, [], check.BEGUN)  # one check cannot be judged: it alone is missing
        self.assertEqual([(item["name"], item["outcome"]) for item in result["checks"]],
                         [("unit-tests", "established"), ("compile", "missing"), ("sbom", "established")])
        self.assertEqual(support.by_name(result["checks"], "compile")["reasons"],
                         ["its evidence could not be read: KeyError: 'planted'"])
        self.assertEqual(result["verdict"]["exit"], 0)  # that check is advisory
        self.assertEqual(result["verdict"]["advisory"], ["check compile: missing (its evidence could not be read: "
                                                         "KeyError: 'planted')"])
        shipped_judge = check.judge
        self.addCleanup(setattr, check, "judge", shipped_judge)
        check.judge = lambda *args: [][1]  # the verdict as a whole fails
        for name in ("result.json", "CARD.md"):
            os.remove(os.path.join("ci-out", name))
        self.assertEqual(check.cmd_finish(False), 1)
        result, card = support.read_json(self.project, "ci-out/result.json"), support.read(self.project, "ci-out/CARD.md")
        self.assertEqual(result["verdict"]["not_established"],
                         ["the checker could not judge the run (IndexError: list index out of range)"])
        self.assertEqual(result["record"], {"valid": True, "errors": []})
        self.assert_valid_result_and_card(result, card)

    def test_a_body_that_ends_early_is_judged_and_never_passes(self):
        done = subprocess.run(["sh", "-c", ". ci/esz/lib.sh\nesz_begin\nexit 0\n"], cwd=self.project, env=self.env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        result = support.read_json(self.project, "ci-out/result.json")
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("ci/verify ended before esz_finish", result["verdict"]["not_established"])
        self.assertEqual(self.results(result, "minimal"), [False, False, False])  # judged, and in the result
        self.assertTrue(os.path.isfile(os.path.join(self.project, "ci-out", "CARD.md")))

    def test_an_invalid_record_establishes_nothing_and_still_leaves_a_result_and_a_card(self):
        support.edit(self.project, ".esz/project.json", '"mode": "mandatory"', '"mode": "blocking"')
        done = subprocess.run(["ci/verify"], cwd=self.project, env=self.env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, encoding="utf-8")
        result = support.read_json(self.project, "ci-out/result.json")
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertEqual(result["record"]["valid"], False)
        self.assertIn("$.checks[0].mode", result["record"]["errors"][0])
        card = support.read(self.project, "ci-out/CARD.md")
        self.assertEqual([line[3:] for line in card.splitlines() if line.startswith("## ")], SECTIONS)
        self.assertIn("## Result\n\n**FAILED**. Nothing is established: the record is invalid.\n", card)
        self.assertIn("- [observed] First error: .esz/project.json: $.checks[0].mode", card)
        self.assertIn("python3 ci/esz/check.py validate\n", card)
        self.assertNotIn("esz step", done.stdout)  # nothing ran

    def test_a_record_that_changes_during_the_run_establishes_nothing(self):
        change = ("python3 -c \"import json; p='.esz/project.json'; r=json.load(open(p)); "
                  "r['images'][0]['smoke']['contains']='hello'; json.dump(r, open(p, 'w'))\"")
        code, result, card, output = self.run_body(extra=[change])
        self.assertEqual(code, 1, output)
        begun = check.sha256_file(os.path.join(self.project, "ci-out", "project.json"))
        self.assertEqual(result["record"], {"valid": True, "errors": [], "sha256": begun, "changed": True})
        self.assertNotEqual(begun, check.sha256_file(os.path.join(self.project, ".esz", "project.json")))
        self.assertIn(".esz/project.json changed during the run", result["verdict"]["not_established"])
        # the run is judged by the record it began with, and nothing of it is established
        self.assertEqual({item["outcome"] for item in result["checks"]}, {"changed"})
        self.assertEqual([found.get("subject", "") for found in result["checks"] if found["kind"] == "sbom"], [None])
        self.assertEqual(self.results(result, "minimal"), [False, False, False])
        self.assertIn('expects 200 and the text "hello from the esz fixture"', card)
        self.assertNotIn("established - ", card.replace("NOT established - ", ""))
        self.assert_valid_result_and_card(result, card)
        code, result, card, output = self.run_body(extra=["rm .esz/project.json"])
        self.assertEqual((code, result["record"]["changed"]), (1, True), output)

    def test_the_body_cannot_name_an_image_that_the_record_does_not_have(self):
        for command in ("esz_image_push ghost", "esz_image_digest ghost", "esz_smoke ghost", "esz_smoke"):
            with self.subTest(command):
                code, result, card, output = self.run_body(extra=[command])
                self.assertEqual(code, 1, output)
                name = command.partition(" ")[2]
                self.assertIn('ci/verify named the image "%s", and .esz/project.json has no image of that name' % name,
                              result["verdict"]["not_established"])
                self.assertFalse(os.path.exists(os.path.join(self.project, "ci-out", "images", "ghost")))
        code, result, card, output = self.run_body(extra=["mkdir -p ci-out/images/ghost"])
        self.assertEqual(code, 1)
        self.assertIn("ci-out/images/ghost holds observations of an image that the record does not name",
                      result["verdict"]["not_established"])

    def test_what_the_helper_sets_is_never_inherited(self):
        env = dict(self.env, ESZ_IMAGE_DIGEST="sha256:" + "ab" * 32, ESZ_REGISTRY="registry.example", ESZ_TAG="old")
        done = subprocess.run(["sh", "-c", '. ci/esz/lib.sh\nprintf "[%s|%s|%s]" "$ESZ_IMAGE_DIGEST" "$ESZ_REGISTRY" '
                                           '"$ESZ_TAG"\nsh -c \'printf "[%s]" "$ESZ_IMAGE_DIGEST"\''],
                              cwd=self.project, env=env, stdout=subprocess.PIPE, encoding="utf-8")
        self.assertEqual(done.stdout, "[||][]")

    def test_a_step_that_runs_twice_is_a_problem_of_the_run(self):
        done = subprocess.run(["sh", "-c", ". ci/esz/lib.sh\nesz_begin\nesz_step a true\nesz_step a true\nesz_finish\n"],
                              cwd=self.project, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              encoding="utf-8")
        self.assertEqual(done.returncode, 1)
        self.assertIn("step a ran twice", support.read_json(self.project, "ci-out/result.json")["verdict"]["not_established"])

    def test_the_baseline_discloses_changes_and_does_not_fail_the_run(self):
        support.edit(self.project, "app.py", "one line of text", "a line of text")
        support.edit(self.project, "ci/verify", "\nesz_finish", "\n# a comment added after acceptance\nesz_finish")
        os.remove(os.path.join(self.project, ".dockerignore"))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual(result["baseline"]["changed"], [
            {"path": ".dockerignore", "group": "generated", "state": "missing"},
            {"path": "ci/verify", "group": "generated", "state": "changed"},
            {"path": "app.py", "group": "inputs", "state": "changed"}])
        self.assertEqual((result["clean"], result["changed_paths"]), (False, 3))
        self.assertIn("- [observed] Changed since acceptance: `.dockerignore` (generated, missing), `ci/verify` "
                      "(generated, changed), `app.py` (input, changed)", card)
        os.remove(os.path.join(self.project, ".esz", "accepted.json"))
        code, result, card, output = self.run_body()
        self.assertEqual((code, result["baseline"]["state"]), (0, "absent"))

    def test_accepting_again_keeps_the_lists_and_never_lists_itself(self):
        before = support.read_json(self.project, ".esz/accepted.json")
        self.assertEqual(sorted(before["inputs"]), ["app.py"])
        self.assertIn("Dockerfile", before["generated"])
        self.assertNotIn(".esz/accepted.json", before["generated"])
        self.assertEqual(sorted(name for name in before["generated"] if name.startswith("ci/esz/")),
                         ["ci/esz/" + name for name in sorted(os.listdir(support.ESZ))])
        support.edit(self.project, "app.py", "one line of text", "a line of text")
        self.assertEqual(support.python(self.project, "ci/esz/check.py", "accept").returncode, 0)
        after = support.read_json(self.project, ".esz/accepted.json")
        self.assertEqual((sorted(after["generated"]), sorted(after["inputs"])),
                         (sorted(before["generated"]), sorted(before["inputs"])))
        self.assertNotEqual(after["inputs"]["app.py"], before["inputs"]["app.py"])
        done = support.python(self.project, "ci/esz/check.py", "accept", "--input", "absent.txt")
        self.assertEqual(done.returncode, 2)

    def test_the_subject_of_the_trigger_reaches_the_result_and_the_card(self):
        support.git(self.project, "tag", "-a", "-m", "release", "v2.0.0")
        code, result, card, output = self.run_body(env={"ESZ_SUBJECT": "tag", "ESZ_REF": "refs/tags/v2.0.0"})
        self.assertEqual(code, 0, output)
        self.assertEqual((result["subject"]["kind"], result["identity"]["version"]), ("tag", "2.0.0"))
        self.assertTrue(result["clean"])
        self.assertIn("- [observed] Version of this run: `2.0.0`, bound by the annotated tag v2.0.0", card)
        code, result, card, output = self.run_body(env={"ESZ_SUBJECT": "mainline", "ESZ_REF": "refs/heads/main"})
        self.assertEqual((result["subject"]["kind"], result["identity"]["version"]), ("mainline", None))
        self.assertIn("`v2.0.0` (annotated) denotes version 2.0.0", card)


class SeveralImages(Body):
    """Rule 7 with two images that one step builds: nothing observed for one counts for the other."""
    fixture = "services"

    def test_everything_established_for_both(self):
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual([image["name"] for image in result["images"]], ["owners", "vets"])
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")), ([True] * 3, [True] * 3))
        self.assertNotEqual(result["images"][0]["manifest"], result["images"][1]["manifest"])
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual([(scope["name"], scope["outcome"], scope["cases"]["executed"]) for scope in tests["scopes"]],
                         [("owners", "established", 2), ("vets", "established", 1)])
        for name in ("owners", "vets"):
            found = support.by_name(result["checks"], "sbom-" + name)
            self.assertEqual((found["outcome"], found["image"], found["subject"]),
                             ("established", name, self.digest(name)))
        self.assertEqual(result["out_of_scope"], self.record["out_of_scope"])
        self.assert_valid_result_and_card(result, card)
        self.assertIn("- [accepted] Images in scope: 2 (`owners`, `vets`); units outside the accepted scope: 1", card)
        self.assertIn("- [accepted] Outside the accepted scope: `gateway` - it needs both services to answer", card)
        self.assertIn("started with the environment `STANDALONE=1` - probed alone: without a discovery server", card)
        for name in ("owners", "vets"):
            for label in ("built from this checkout", "runnable manifest", "smoke test"):
                self.assertIn("- [observed] `%s`, %s: established - " % (name, label), card)

    def test_a_report_that_both_scopes_match_is_credited_to_neither(self):
        support.edit_record(self.project, lambda item: item["checks"][0]["scopes"][1].update(
            reports=["*/build/test-reports/TEST-*.xml"]))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 1, output)
        owners, vets = support.by_name(result["checks"], "unit-tests")["scopes"]
        self.assertEqual((owners["outcome"], owners["cases"]["executed"]), ("missing", 0))
        self.assertIn("is claimed by scope owners of check unit-tests and scope vets of check unit-tests",
                      owners["reasons"][0])
        self.assertEqual((vets["outcome"], vets["cases"]["executed"]), ("established", 1))  # by its own report
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")), ([True] * 3, [True] * 3))

    def test_a_failure_in_a_report_that_both_scopes_match_fails_the_run(self):
        # Each scope has its own passing report. A third report, with a failed case, is matched by both.
        fail, good = (os.path.join(support.REPORTS, name) for name in ("pytest-fail.xml", "pytest-pass.xml"))

        def overlap(item, writes):
            item["checks"][0]["scopes"][0]["reports"].append("shared/TEST-*.xml")
            item["checks"][0]["scopes"][1]["reports"].append("shared/TEST-b*.xml")
            if writes:  # the producer of the tests writes the report that both scopes match
                support.by_name(item["steps"], "tests")["command"] += (
                    " && mkdir -p shared && cp %s shared/TEST-both.xml" % shell_quote(fail))

        def scopes(result):
            return [(scope["outcome"], scope["cases"]["executed"], scope["cases"]["failed"],
                     [item["state"] for item in scope["reports"] if item["path"] == "shared/TEST-both.xml"])
                    for scope in support.by_name(result["checks"], "unit-tests")["scopes"]]

        self.change_record(lambda item: overlap(item, True))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 1, output)
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual(tests["outcome"], "failed")
        # its own cases are counted as they ran, and the failure of the shared report blocks both
        self.assertEqual(scopes(result), [("failed", 2, 0, ["shared"]), ("failed", 1, 0, ["shared"])])
        for scope in tests["scopes"]:
            self.assertEqual(scope["reasons"], ["failed in a report that another scope claims too: "
                                                "t_fail.test_bad.test_breaks in shared/TEST-both.xml"])
        self.assertIn("- [observed] `unit-tests`: failed - owners: 2 ran, 0 failed, 0 skipped; vets: 1 ran, 0 failed, "
                      "0 skipped; scope owners: failed in a report that another scope claims too: "
                      "t_fail.test_bad.test_breaks in shared/TEST-both.xml", card)
        self.assert_valid_result_and_card(result, card)
        # a later command writes a passing report over the failure: what stands there is not what the tests wrote
        code, result, card, output = self.run_body(extra=["cp %s shared/TEST-both.xml" % shell_quote(good)])
        self.assertEqual(code, 1, output)
        self.assertEqual(scopes(result), [("missing", 2, 0, ["replaced"]), ("missing", 1, 0, ["replaced"])])
        self.assertIn("scope owners: shared/TEST-both.xml was changed after its step ended",
                      result["verdict"]["not_established"][0])
        self.assert_valid_result_and_card(result, card)
        # a failure that lies there from an earlier run, and that the tests do not write, is none of this run
        self.change_record(lambda item: support.by_name(item["steps"], "tests").update(
            command="python3 run_tests.py"))
        shutil.copyfile(fail, os.path.join(self.project, "shared", "TEST-both.xml"))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual(scopes(result), [("established", 2, 0, ["stale"]), ("established", 1, 0, ["stale"])])

    def test_a_declined_sbom_stays_in_the_record_and_on_the_card(self):
        # As esz-security records it: the check of that image, switched off, with the reason and no step.
        def decline(item):
            sbom = support.by_name(item["checks"], "sbom-vets")
            sbom.clear()
            sbom.update({"name": "sbom-vets", "kind": "sbom", "mode": "off", "image": "vets",
                         "reason": "The owner wants no SBOM for vets."})
            item["steps"] = [step for step in item["steps"] if step["name"] != "sbom-vets"]

        self.change_record(decline)
        code, result, card, output = self.run_body()
        self.assertEqual(code, 0, output)
        self.assertEqual([found["name"] for found in result["checks"]], ["unit-tests", "sbom-owners"])
        self.assertIn("- [declined] `sbom-vets` (sbom): The owner wants no SBOM for vets.", card)
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")), ([True] * 3, [True] * 3))
        self.assert_valid_result_and_card(result, card)

    def test_one_module_without_tests_is_not_covered_by_the_other(self):
        os.remove(os.path.join(self.project, "vets", "tests", "test_app.py"))
        code, result, card, output = self.run_body()
        self.assertEqual(code, 1, output)
        owners, vets = support.by_name(result["checks"], "unit-tests")["scopes"]
        self.assertEqual((owners["outcome"], vets["outcome"], vets["reasons"]),
                         ("established", "missing", ["no test case ran"]))
        self.assertEqual(support.by_name(result["steps"], "tests")["exit"], 0)  # the command was content

    def test_a_shared_build_that_left_one_image_out(self):
        absent = {"name": "vets", "repository": "vets", "registry": support.REGISTRY,
                  "ref": support.REGISTRY + "/vets:esz-stand-in",
                  "errors": ["nothing was pushed: the build left no local image named %s/vets:esz-stand-in"
                             % support.REGISTRY]}
        code, result, card, output = self.run_body(states={"vets": absent}, sboms={"sbom-vets": None})
        self.assertEqual(code, 1, output)
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")), ([True] * 3, [False] * 3))
        self.assertEqual([image["name"] for image in result["images"]], ["owners", "vets"])  # never absent
        self.assertIn('step "build" exited 0, and no image named vets came out of it into the registry of this run: '
                      "nothing was pushed: the build left no local image named",
                      support.by_name(result["images"], "vets")["results"]["built_from_checkout"]["reason"])
        self.assertEqual(len([line for line in result["verdict"]["not_established"] if line.startswith("image vets")]), 3)
        self.assertFalse([line for line in result["verdict"]["not_established"] if line.startswith("image owners")])
        self.assertIn("- [observed] `vets`, built from this checkout: NOT established", card)
        self.assertEqual(support.by_name(result["checks"], "sbom-owners")["outcome"], "established")
        # and an image that the run never reached at all is in the result just the same
        code, result, card, output = self.run_body(states={"vets": None}, sboms={"sbom-vets": None})
        self.assertEqual((code, self.results(result, "vets")), (1, [False] * 3))

    def test_a_shared_build_that_failed_after_its_first_image(self):
        code, result, card, output = self.run_body(exits={"build": 1}, states={"vets": None},
                                                   sboms={"sbom-vets": None})
        self.assertEqual(code, 1, output)
        self.assertEqual(self.results(result, "owners"), [False, True, True])  # it exists, and the build failed
        self.assertEqual(self.results(result, "vets"), [False, False, False])
        for name in ("owners", "vets"):
            self.assertEqual(support.by_name(result["images"], name)["results"]["built_from_checkout"]["reason"],
                             'step "build" exited 1')

    def test_the_state_of_one_image_filed_under_the_other(self):
        code, result, card, output = self.run_body(states={"vets": support.stand_in_image(self.images["owners"])})
        self.assertEqual(code, 1, output)
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")), ([True] * 3, [False] * 3))
        vets = support.by_name(result["images"], "vets")
        self.assertEqual(vets["errors"], ["the state under ci-out/images/vets was not written for this image in "
                                          "this run, and is not read"])
        self.assertIsNone(vets["manifest"])
        # the same with a state of the right name from another registry, which is another run
        elsewhere = dict(support.stand_in_image(self.images["vets"]), registry="127.0.0.1:1")
        code, result, card, output = self.run_body(states={"vets": elsewhere})
        self.assertEqual((code, self.results(result, "vets")), (1, [False] * 3))

    def test_the_probe_of_one_image_offered_for_the_other(self):
        state = support.stand_in_image(self.images["vets"])
        state["smoke"] = support.stand_in_image(self.images["owners"])["smoke"]  # it passed, for owners
        code, result, card, output = self.run_body(states={"vets": state})
        self.assertEqual((code, self.results(result, "owners"), self.results(result, "vets")),
                         (1, [True] * 3, [True, True, False]))

    def test_one_runnable_manifest_under_both_names(self):
        same = support.stand_in_image(self.images["vets"], digest=self.digest("owners"))
        code, result, card, output = self.run_body(states={"vets": same})
        self.assertEqual(code, 1, output)
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")),
                         ([False, True, True], [False, True, True]))
        self.assertEqual(support.by_name(result["images"], "owners")["results"]["built_from_checkout"]["reason"],
                         "its runnable manifest is also that of image vets: one image under two names")
        self.assertIn("- [observed] `vets`, built from this checkout: NOT established - its runnable manifest is also "
                      "that of image owners: one image under two names", card)

    def test_an_sbom_that_names_both_images_and_two_sboms_exchanged(self):
        both = support.spdx("pair", self.digest("owners"), self.digest("vets"))
        code, result, card, output = self.run_body(sboms={"sbom-owners": both, "sbom-vets": both})
        self.assertEqual(code, 0, output)  # advisory in the fixture: listed, and the run passes
        for name in ("owners", "vets"):
            found = support.by_name(result["checks"], "sbom-" + name)
            self.assertEqual((found["outcome"], found["subject"]), ("missing", None))
            self.assertEqual(found["reasons"], ["it names 2 subjects, and an SBOM here describes the one image " + name])
        self.assertEqual(len(result["verdict"]["advisory"]), 2)
        # one package that names the manifest of owners in one field and that of vets in another
        mixed = json.loads(support.spdx("owners", self.digest("owners")))
        mixed["packages"][0]["externalRefs"] = [{"referenceCategory": "PACKAGE-MANAGER", "referenceType": "purl",
                                                 "referenceLocator": "pkg:oci/vets@" + self.digest("vets")}]
        self.mode("sbom-owners", "mandatory")
        self.mode("sbom-vets", "mandatory")
        code, result, card, output = self.run_body(sboms={"sbom-owners": json.dumps(mixed),
                                                          "sbom-vets": json.dumps(mixed)})
        self.assertEqual(code, 1, output)
        for name in ("owners", "vets"):
            found = support.by_name(result["checks"], "sbom-" + name)
            self.assertEqual((found["outcome"], found["subject"]), ("missing", None))
            self.assertIn("its subject names 2 image digests", found["reasons"][0])
        self.mode("sbom-owners", "advisory")
        self.mode("sbom-vets", "advisory")
        exchanged = {"sbom-owners": support.spdx("vets", self.digest("vets")),
                     "sbom-vets": support.spdx("owners", self.digest("owners"))}
        code, result, card, output = self.run_body(sboms=exchanged)
        self.assertEqual(code, 0, output)
        self.assertEqual([support.by_name(result["checks"], "sbom-" + name)["outcome"] for name in ("owners", "vets")],
                         ["missing", "missing"])
        self.assertIn("- [observed] `sbom-vets`: missing - its subject is %s and not the runnable manifest %s"
                      % (self.digest("owners"), self.digest("vets")), card)
        self.mode("sbom-vets", "mandatory")
        self.assertEqual(self.run_body(sboms=exchanged)[0], 1)

    def test_a_failure_of_the_first_image_is_not_cleared_by_the_second(self):
        failed = support.stand_in_image(self.images["owners"], passed=False)
        code, result, card, output = self.run_body(states={"owners": failed})
        self.assertEqual(code, 1, output)
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")),
                         ([True, True, False], [True] * 3))
        self.assertEqual([line.split(":")[0] for line in result["verdict"]["not_established"]],
                         ["image owners, smoke passed"])

    def test_without_a_registry_every_image_of_the_record_is_still_judged(self):
        code, result, card, output = self.run_body(registry=False, states={"owners": None, "vets": None},
                                                   sboms={"sbom-owners": None, "sbom-vets": None})
        self.assertEqual(code, 1, output)
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")), ([False] * 3, [False] * 3))
        self.assert_valid_result_and_card(result, card)

    def index_in_a_run(self, serve_child):
        """A whole run in which the registry answers the digest that owners pushed with an index."""
        registry = support.SimulatedRegistry(self)
        child_bytes = support.manifest("owners for the daemon")
        child = "sha256:" + check.hashlib.sha256(child_bytes).hexdigest()
        other = registry.serve("owners", support.manifest("owners for another platform"))
        top = registry.serve("owners", support.index((other, "linux/amd64"), (child, support.PLATFORM)))
        if serve_child:
            registry.serve("owners", serve_child(child_bytes), digest=child)
        owners = support.pushed_image(self.images["owners"], top, registry.address)
        probed = support.stand_in_image(self.images["owners"], digest=child, registry=registry.address)
        owners.update(smoke_ref=probed["smoke_ref"], smoke=probed["smoke"])  # what a probe of the child would leave
        vets = support.stand_in_image(self.images["vets"], registry=registry.address)
        resolve = ("python3 -c \"import sys; sys.path.insert(0, 'ci/esz'); import check; "
                   "check.daemon_platform = lambda: '%s'; check.cmd_digest('owners')\"" % support.PLATFORM)
        code, result, card, output = self.run_body(
            states={"owners": owners, "vets": vets}, registry=registry.address, extra=[resolve],
            sboms={"sbom-owners": support.spdx("owners", child)})
        self.assertEqual(self.results(result, "vets"), [True] * 3, output)  # the other image keeps its outcome
        return code, result, card, top, child

    def test_an_index_whose_runnable_manifest_is_missing_or_mismatched_fails_the_run(self):
        for serve_child, reason in ((None, "did not return"), (lambda body: body + b" ", "returned other bytes for")):
            with self.subTest(reason):
                code, result, card, top, child = self.index_in_a_run(serve_child)
                owners = support.by_name(result["images"], "owners")
                self.assertEqual((code, self.results(result, "owners")), (1, [True, False, False]))
                self.assertEqual((owners["index"], owners["manifest"]), (top, None))
                self.assertIn("the manifest of the index %s that runs on %s was not resolved: the registry of this "
                              "run %s %s" % (top, support.PLATFORM, reason, child),
                              owners["results"]["digest_resolved"]["reason"])
                self.assertEqual([line.split(":")[0] for line in result["verdict"]["not_established"]],
                                 ["image owners, digest resolved", "image owners, smoke passed"])
                self.assertIn("- [observed] `owners`, runnable manifest: NOT established - the manifest of the index",
                              card)

    def test_an_index_and_its_runnable_manifest_are_recorded_as_two_digests(self):
        code, result, card, top, child = self.index_in_a_run(lambda body: body)
        owners = support.by_name(result["images"], "owners")
        self.assertEqual((code, self.results(result, "owners")), (0, [True] * 3))
        self.assertEqual((owners["index"], owners["manifest"], owners["platform"]), (top, child, support.PLATFORM))
        self.assertNotEqual(top, child)
        self.assertEqual(support.by_name(result["checks"], "sbom-owners")["subject"], child)  # and not the index
        self.assertIn("- [observed] `owners`, runnable manifest: established - the registry of this run returned "
                      + child, card)

    def test_a_record_that_drops_an_image_during_the_run(self):
        drop = ("python3 -c \"import json; p='.esz/project.json'; r=json.load(open(p)); r['images'].pop(); "
                "r['checks'].pop(2); json.dump(r, open(p, 'w'))\"")
        code, result, card, output = self.run_body(extra=[drop])
        self.assertEqual(code, 1, output)
        self.assertIn(".esz/project.json changed during the run", result["verdict"]["not_established"])
        # every image that the run promised when it began is in the result and on the card, and none is established
        self.assertEqual([image["name"] for image in result["images"]], ["owners", "vets"])
        self.assertEqual((self.results(result, "owners"), self.results(result, "vets")), ([False] * 3, [False] * 3))
        self.assertEqual([item["name"] for item in result["checks"]], ["unit-tests", "sbom-owners", "sbom-vets"])
        self.assertEqual({item["outcome"] for item in result["checks"]}, {"changed"})
        why = ".esz/project.json changed during the run, and such a run establishes nothing"
        # nor is anything inside a check: each scope keeps what was counted and loses its claim
        scopes = support.by_name(result["checks"], "unit-tests")["scopes"]
        self.assertEqual([(scope["name"], scope["outcome"], scope["reasons"]) for scope in scopes],
                         [("owners", "changed", [why]), ("vets", "changed", [why])])
        self.assertTrue(all(scope["cases"]["executed"] > 0 for scope in scopes), scopes)
        self.assertNotIn("established", json.dumps(result["checks"]))
        for name in ("owners", "vets"):
            for label in ("built from this checkout", "runnable manifest", "smoke test"):
                self.assertIn("- [observed] `%s`, %s: NOT established - %s" % (name, label, why), card)
        line = next(line for line in card.splitlines() if line.startswith("- [observed] `unit-tests`: "))
        self.assertTrue(line.startswith("- [observed] `unit-tests`: changed - ") and line.endswith(why), line)
        self.assertNotIn("established - ", card.replace("NOT established - ", ""))
        self.assert_valid_result_and_card(result, card)


if __name__ == "__main__":
    unittest.main()
