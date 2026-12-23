"""The fixtures' ci/verify end to end, with Docker: each image is built, pushed into the disposable
registry, resolved, probed by its digest and described by an SBOM. Skipped when no daemon runs."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

import support
from support import check

SECTIONS = ["Result", "Identity", "Flow", "Versioning", "Containerisation", "Tests and code quality", "Security evidence",
            "Delivery readiness"]
TEST_STEP = "esz_step unit-tests 'python3 tests/run_tests.py'\n"
REPORT = "build/test-reports/TEST-fixture.xml"
BREAK_ONE_TEST = ('self.assertIn("fixture", app.GREETING)', 'self.assertIn("mixture", app.GREETING)')
REF = '"$ESZ_REGISTRY/%s:$ESZ_TAG"'
DIGEST = r"^sha256:[0-9a-f]{64}$"


def image_results(result, name="minimal"):
    found = support.by_name(result["images"], name)["results"]
    return [found[key]["established"] for key in ("built_from_checkout", "digest_resolved", "smoke_passed")]


def resolved_from(image):
    """The digest that the checker resolved: the index around the manifest, where the builder wrote one.

    Docker 29 pushes an index with the image and its provenance, Docker 20.10 the image alone.
    """
    return image["index"] or image["manifest"]


class WithDocker(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def project(self, change=None, fixture="minimal"):
        return support.make_project(self.dir, change, fixture)

    def assert_nothing_is_left(self, path):
        """Nothing of the run is left in Docker or in Git."""
        registry = support.read_json(path, "ci-out/registry.json")
        listed = subprocess.run(["docker", "ps", "--all", "--quiet", "--filter", "name=" + registry["container"]],
                                stdout=subprocess.PIPE, encoding="utf-8").stdout
        self.assertEqual(listed.strip(), "")
        for name in os.listdir(os.path.join(path, "ci-out", "images")):
            state = support.read_json(path, "ci-out/images/%s/state.json" % name)
            for ref in (state["ref"], state["smoke_ref"]):
                self.assertNotEqual(subprocess.run(["docker", "image", "inspect", ref], stdout=subprocess.DEVNULL,
                                                   stderr=subprocess.DEVNULL).returncode, 0, ref)
        self.assertEqual(support.git(path, "status", "--porcelain"), "")

    def assert_valid(self, result, card):
        errors = []
        with open(os.path.join(support.ESZ, "result.schema.json"), encoding="utf-8") as handle:
            check.check_schema(result, json.load(handle), "$", errors)
        self.assertEqual(errors, [])
        self.assertEqual([line[3:] for line in card.splitlines() if line.startswith("## ")], SECTIONS)
        lines = [line for line in card.splitlines() if line.startswith("- ")]
        for line in lines:
            self.assertRegex(line, r"^- \[(accepted|declined|observed)\] ")
        self.assertEqual({re.match(r"- \[(\w+)\]", line).group(1) for line in lines},
                         {"accepted", "declined", "observed"})


@unittest.skipUnless(support.docker_running(), "Docker is not running: the pipeline was not run")
class Pipeline(WithDocker):
    def set_mode(self, path, name, mode):
        support.edit_record(path, lambda item: support.by_name(item["checks"], name).update(mode=mode))

    def both_modes(self, path, outcome, reason):
        """Run with the test check mandatory, then advisory. Returns the two results."""
        code, mandatory, card, output = support.verify(path)
        self.assertEqual(code, 1, output)
        tests = support.by_name(mandatory["checks"], "unit-tests")
        self.assertEqual(tests["outcome"], outcome, tests["reasons"])
        self.assertIn(reason, "; ".join(tests["reasons"]))
        self.assertIn("check unit-tests: " + outcome, mandatory["verdict"]["not_established"][0])
        self.assertEqual(image_results(mandatory), [True, True, True])  # the image steps still ran
        self.assertIn("### First blocker: check `unit-tests` %s\n" % check.HOW[outcome], card)
        self.assertIn(reason.replace("`", "'"), card)
        self.set_mode(path, "unit-tests", "advisory")
        code, advisory, card, output = support.verify(path)
        self.assertEqual(code, 0, output)
        self.assertEqual(support.by_name(advisory["checks"], "unit-tests")["outcome"], outcome)
        self.assertEqual(len(advisory["verdict"]["advisory"]), 1)
        self.assertIn("check unit-tests: " + outcome, advisory["verdict"]["advisory"][0])
        self.assertIn("- [observed] `unit-tests`: " + outcome, card)
        return mandatory, advisory

    # ---------------------------------------------------------------- the passing run

    def test_the_fixture_passes_and_the_result_names_what_was_established(self):
        path = self.project()
        code, result, card, output = support.verify(path)
        self.assertEqual(code, 0, output)
        self.assert_valid(result, card)
        # the revision, the subject and its identity
        head = support.git(path, "rev-parse", "HEAD")
        self.assertEqual((result["revision"], result["clean"]), (head, True))
        self.assertEqual(result["subject"]["kind"], "other")
        self.assertEqual(result["identity"]["revision"], head)
        self.assertEqual(result["record"]["sha256"], check.sha256_file(os.path.join(path, ".esz", "project.json")))
        # the commands as they ran, each equal to the accepted one
        record = support.read_json(path, ".esz/project.json")
        self.assertEqual([(step["name"], step["command"], step["exit"], step["state"]) for step in result["steps"]],
                         [(step["name"], step["command"], 0, "as recorded") for step in record["steps"]])
        # the reports with their digests, kept in ci-out/
        report = support.by_name(result["checks"], "unit-tests")["scopes"][0]["reports"][0]
        self.assertEqual((report["path"], report["state"]), (REPORT, "fresh"))
        self.assertEqual(report["sha256"], check.sha256_file(os.path.join(path, REPORT)))
        self.assertEqual(report["sha256"], check.sha256_file(os.path.join(path, report["kept"])))
        # the image: one runnable manifest, built here, resolved from the registry, probed by digest
        self.assertEqual([image["name"] for image in result["images"]], ["minimal"])
        image = result["images"][0]
        self.assertRegex(image["manifest"], DIGEST)
        self.assertEqual(image_results(result), [True, True, True])
        self.assertEqual((image["smoke"]["digest"], image["smoke"]["status"]), (image["manifest"], 200))
        self.assertIn("hello from the esz fixture", image["smoke"]["body_start"])
        # the SBOM names that manifest and the scope of the final image
        sbom = support.by_name(result["checks"], "sbom")
        self.assertEqual((sbom["outcome"], sbom["image"], sbom["subject"], sbom["scope"]),
                         ("established", "minimal", image["manifest"], "final-image"))
        self.assertEqual(result["verdict"], {"established": True, "exit": 0, "not_established": [], "advisory": []})
        self.assertEqual(result["baseline"], {"state": "present", "changed": [], "problems": []})
        self.assertIn("- [observed] `minimal`, runnable manifest: established - the registry of this run returned "
                      + image["manifest"], card)
        self.assertIn("- [observed] Not established. This pipeline verifies one revision", card)
        self.assert_nothing_is_left(path)

    # ----------------------------------------------- false passes of the test evidence

    def test_zero_tests(self):
        path = self.project()
        os.remove(os.path.join(path, "tests", "test_app.py"))
        mandatory, _ = self.both_modes(path, "missing", "scope unit: no test case ran")
        self.assertEqual(support.by_name(mandatory["steps"], "unit-tests")["exit"], 0)  # the command was content

    def test_an_earlier_passing_report_while_the_tests_are_skipped(self):
        path = self.project()
        self.assertEqual(support.python(path, "tests/run_tests.py").returncode, 0)  # the earlier run
        support.write(path, "tests/run_tests.py", "raise SystemExit(0)  # the tests are skipped\n")
        mandatory, _ = self.both_modes(path, "missing", "scope unit: stale: each report existed before its step ran")
        report = support.by_name(mandatory["checks"], "unit-tests")["scopes"][0]["reports"][0]
        self.assertEqual((report["state"], "kept" in report), ("stale", False))

    def test_a_deleted_report(self):
        path = self.project()
        support.edit(path, "ci/verify", TEST_STEP, TEST_STEP + "rm -f %s\n" % REPORT)
        mandatory, _ = self.both_modes(path, "missing", "scope unit: %s was removed after its step ended" % REPORT)
        report = support.by_name(mandatory["checks"], "unit-tests")["scopes"][0]["reports"][0]
        self.assertEqual((report["state"], "kept" in report), ("removed", False))

    def test_a_report_that_a_later_command_writes_again(self):
        path = self.project()
        support.edit(path, "ci/verify", TEST_STEP, TEST_STEP + "sleep 1; python3 tests/run_tests.py > /dev/null 2>&1\n")
        self.both_modes(path, "missing", "scope unit: %s was changed after its step ended" % REPORT)

    def test_a_non_zero_exit_after_a_passing_report(self):
        path = self.project()
        support.edit(path, "tests/run_tests.py", "    raise SystemExit(main())", "    main()\n    raise SystemExit(3)")
        mandatory, _ = self.both_modes(path, "failed", 'step "unit-tests" exited 3')
        self.assertEqual(support.by_name(mandatory["checks"], "unit-tests")["scopes"][0]["outcome"], "established")

    def test_a_declined_check_has_no_step_and_the_result_claims_nothing(self):
        path = self.project()
        self.set_mode(path, "unit-tests", "off")
        support.edit(path, "ci/verify", TEST_STEP, "")
        support.edit(path, "tests/test_app.py", *BREAK_ONE_TEST)  # it would fail if it ran
        code, result, card, output = support.verify(path)
        self.assertEqual(code, 0, output)
        self.assertNotIn("unit-tests", [item["name"] for item in result["checks"] + result["steps"]])
        self.assertEqual(support.by_name(result["declined"], "unit-tests", "item"),
                         {"item": "unit-tests", "kind": "test", "reason": "declined", "step": "unit-tests"})
        self.assertFalse(os.path.exists(os.path.join(path, REPORT)))
        self.assertIn("- [declined] `unit-tests` (test): declined", card)
        self.assertNotIn("[observed] `unit-tests`", card)

    # ------------------------------------------- the three results of an image pipeline

    def test_a_failed_build(self):
        path = self.project()
        support.edit(path, "Dockerfile", "COPY app.py ./", "COPY missing.py ./")
        code, result, card, output = support.verify(path)
        self.assertEqual(code, 1, output)
        self.assertEqual(support.by_name(result["checks"], "unit-tests")["outcome"], "established")
        self.assertEqual(image_results(result), [False, False, False])
        self.assertRegex(result["images"][0]["results"]["built_from_checkout"]["reason"],
                         r'^step "image-build" exited [1-9]')
        self.assertIn("- [observed] `minimal`, built from this checkout: NOT established", card)

    def test_a_digest_that_cannot_be_resolved(self):
        path = self.project()
        support.edit(path, "ci/verify", "\nesz_image_digest minimal\n",
                     '\ndocker stop "$ESZ_REGISTRY_CONTAINER" > /dev/null\nesz_image_digest minimal\n')
        code, result, card, output = support.verify(path)
        self.assertEqual(code, 1, output)
        self.assertEqual(support.by_name(result["checks"], "unit-tests")["outcome"], "established")
        self.assertEqual(image_results(result), [True, False, False])
        image = result["images"][0]
        self.assertIsNone(image["manifest"])
        self.assertRegex(image["pushed"], DIGEST)  # it was pushed, and not resolved
        self.assertIn("the registry of this run did not return", image["results"]["digest_resolved"]["reason"])
        self.assertEqual(image["results"]["smoke_passed"]["reason"], "not run: no runnable manifest was resolved")
        self.assertEqual(support.by_name(result["checks"], "sbom")["outcome"], "failed")  # advisory, listed

    def test_a_failed_probe(self):
        path = self.project()
        support.edit(path, "app.py", '"hello from the esz fixture"', '"goodbye from the esz fixture"')
        support.edit_record(path, lambda item: item["images"][0]["smoke"].update(timeout_seconds=5))
        code, result, card, output = support.verify(path)
        self.assertEqual(code, 1, output)
        self.assertEqual(support.by_name(result["checks"], "unit-tests")["outcome"], "established")
        self.assertEqual(image_results(result), [True, True, False])
        image = result["images"][0]
        self.assertEqual(image["smoke"]["status"], 200)
        self.assertIn("goodbye", image["smoke"]["body_start"])
        self.assertIn('expected 200 with the text "hello from the esz fixture"',
                      image["results"]["smoke_passed"]["reason"])

    def test_the_probe_is_answered_by_the_built_digest_and_not_by_the_tag(self):
        other = os.path.join(self.dir, "other")
        shutil.copytree(support.MINIMAL, other, ignore=shutil.ignore_patterns(".esz", "ci", "tests"))
        support.edit(other, "app.py", '"hello from the esz fixture"', '"hello from an impostor"')
        note = os.path.join(self.dir, "substituted")
        path = self.project()
        ref = REF % "minimal"
        support.edit(path, "ci/verify", "\nesz_smoke minimal\n", (
            '\ndocker build --quiet --tag %s %s > /dev/null && docker push --quiet %s > /dev/null'
            ' && docker image inspect --format "{{json .RepoDigests}}" %s > %s\nesz_smoke minimal\n')
            % (ref, other, ref, ref, note))
        code, result, card, output = support.verify(path)
        self.assertEqual(code, 0, output)
        with open(note, encoding="utf-8") as handle:
            pushed_later = [item.split("@")[1] for item in json.load(handle)]
        image = result["images"][0]
        self.assertEqual(len(pushed_later), 1)  # the tag was moved to another image before the smoke test
        self.assertNotEqual(pushed_later[0], image["pushed"])
        self.assertEqual(image["smoke"]["digest"], image["manifest"])
        self.assertEqual(image["pushed"], resolved_from(image))
        self.assertIn("hello from the esz fixture", image["smoke"]["body_start"])
        self.assertNotIn("impostor", image["smoke"]["body_start"])

    def test_an_image_is_credited_to_the_step_that_built_it_and_to_no_other(self):
        def wrong_producer(path):  # the record names compile, and the real build fails after leaving its image
            command = 'docker build --tag "$ESZ_REGISTRY/minimal:$ESZ_TAG" . && exit 1'

            def change(item):
                item["images"][0]["step"] = "compile"
                support.by_name(item["steps"], "image-build")["command"] = command
            support.edit_record(path, change)
            support.edit(path, "ci/verify", '$ESZ_TAG" .\'\n', '$ESZ_TAG" . && exit 1\'\n')
        code, result, card, output = support.verify(self.project(wrong_producer))
        self.assertEqual(code, 1, output)
        self.assertEqual([(step["name"], step["exit"], step["state"]) for step in result["steps"][1:3]],
                         [("compile", 0, "as recorded"), ("image-build", 1, "as recorded")])
        image = result["images"][0]
        self.assertRegex(image["pushed"], DIGEST)  # the image exists and was pushed, resolved and probed
        self.assertEqual(image_results(result), [False, True, True])
        self.assertEqual(image["results"]["built_from_checkout"]["reason"],
                         'step "compile" exited 0 and left no new image named minimal: what was pushed under that '
                         'name did not come out of this step')

    def test_the_volume_of_the_disposable_registry_is_removed_with_it(self):
        path, note = self.project(), os.path.join(self.dir, "volumes")
        support.edit(path, "ci/verify", "\nesz_registry\n", "\nesz_registry\ndocker inspect --format "
                     "'{{range .Mounts}}{{.Name}} {{end}}' \"$ESZ_REGISTRY_CONTAINER\" > %s\n" % note)
        code, result, card, output = support.verify(path)
        self.assertEqual(code, 0, output)
        with open(note, encoding="utf-8") as handle:
            volumes = handle.read().split()
        self.assertEqual(len(volumes), 1, volumes)  # the registry image declares /var/lib/registry as a volume
        for volume in volumes:
            self.assertNotEqual(subprocess.run(["docker", "volume", "inspect", volume], stdout=subprocess.DEVNULL,
                                               stderr=subprocess.DEVNULL).returncode, 0, volume)

    # ------------------------------------------------------------------------ the SBOM

    def test_a_removed_sbom_and_the_sbom_of_another_image_are_missing_results(self):
        first = self.project()
        code, result, card, output = support.verify(first)
        self.assertEqual(code, 0, output)
        kept = os.path.join(self.dir, "first.spdx.json")
        shutil.copyfile(os.path.join(first, "ci-out", "reports", "sbom.spdx.json"), kept)
        first_manifest = result["images"][0]["manifest"]
        self.assertEqual(support.by_name(result["checks"], "sbom")["names"], [first_manifest])
        shutil.rmtree(first)

        sbom_step = "> ci-out/reports/sbom.spdx.json'\n"
        removed = self.project()
        support.edit(removed, "ci/verify", sbom_step, sbom_step + "rm -f ci-out/reports/sbom.spdx.json\n")
        code, result, card, output = support.verify(removed)
        found = support.by_name(result["checks"], "sbom")
        self.assertEqual((code, found["outcome"]), (0, "missing"), output)
        self.assertEqual(found["reasons"], ["ci-out/reports/sbom.spdx.json was removed after its step ended"])
        self.assertIn("check sbom: missing", result["verdict"]["advisory"][0])
        shutil.rmtree(removed)

        other = lambda path: support.edit(path, "Dockerfile", "EXPOSE 8080", "EXPOSE 8080\nLABEL variant=other")
        replaced = self.project(other)  # after its step, the report is replaced by the SBOM of the first image
        support.edit(replaced, "ci/verify", sbom_step, sbom_step + "cp %s ci-out/reports/sbom.spdx.json\n" % kept)
        code, result, card, output = support.verify(replaced)
        found = support.by_name(result["checks"], "sbom")
        self.assertEqual((code, found["outcome"], found["subject"]), (0, "missing", None), output)
        self.assertEqual(found["reasons"], ["ci-out/reports/sbom.spdx.json was changed after its step ended"])
        shutil.rmtree(replaced)

        def another_image(path):  # the accepted step itself writes the SBOM of the first image
            other(path)
            command = "cp %s ci-out/reports/sbom.spdx.json" % kept
            support.edit_record(path, lambda item: support.by_name(item["steps"], "sbom").update(command=command))
            body = support.read(path, "ci/verify").splitlines()
            line = next(index for index, text in enumerate(body) if text.startswith("esz_step sbom "))
            body[line] = "esz_step sbom '%s'" % command
            support.write(path, "ci/verify", "\n".join(body) + "\n")
        described = self.project(another_image)
        code, result, card, output = support.verify(described)
        found = support.by_name(result["checks"], "sbom")
        self.assertEqual((code, found["outcome"], found["subject"]), (0, "missing", None), output)
        self.assertEqual(support.by_name(result["steps"], "sbom")["state"], "as recorded")
        self.assertNotEqual(result["images"][0]["manifest"], first_manifest)
        self.assertEqual(found["reasons"], ["its subject is %s and not the runnable manifest %s"
                                            % (first_manifest, result["images"][0]["manifest"])])
        self.assertIn("- [observed] `sbom`: missing - its subject is", card)


@unittest.skipUnless(support.docker_running(), "Docker is not running: the pipeline was not run")
class SeveralImages(WithDocker):
    """The fixture with two services that one step tests and one step builds."""

    def services(self, change=None):
        return self.project(change, fixture="services")

    def run_services(self, path, expected):
        code, result, card, output = support.verify(path)
        self.assertEqual(code, expected, output)
        self.assertEqual([image["name"] for image in result["images"]], ["owners", "vets"])
        return result, card, {image["name"]: image for image in result["images"]}

    def test_both_images_are_built_probed_and_described_each_by_itself(self):
        path = self.services()
        result, card, images = self.run_services(path, 0)
        self.assert_valid(result, card)
        self.assertEqual((image_results(result, "owners"), image_results(result, "vets")), ([True] * 3, [True] * 3))
        for image in images.values():
            self.assertRegex(image["manifest"], DIGEST)
        self.assertNotEqual(images["owners"]["manifest"], images["vets"]["manifest"])
        for name, image in images.items():  # each probe was answered by its own image with its own text
            self.assertEqual((image["smoke"]["image"], image["smoke"]["digest"], image["smoke"]["status"]),
                             (name, image["manifest"], 200))
            self.assertIn("the %s service of the esz fixture" % name, image["smoke"]["body_start"])
            sbom = support.by_name(result["checks"], "sbom-" + name)  # and each SBOM names its own image
            self.assertEqual((sbom["outcome"], sbom["image"], sbom["subject"], sbom["names"]),
                             ("established", name, image["manifest"], [image["manifest"]]))
        tests = support.by_name(result["checks"], "unit-tests")
        self.assertEqual([(scope["name"], scope["outcome"], scope["reports"][0]["path"]) for scope in tests["scopes"]],
                         [("owners", "established", "owners/build/test-reports/TEST-owners.xml"),
                          ("vets", "established", "vets/build/test-reports/TEST-vets.xml")])
        self.assertEqual(result["verdict"], {"established": True, "exit": 0, "not_established": [], "advisory": []})
        self.assertEqual(result["out_of_scope"][0]["unit"], "gateway")
        self.assertIn("- [accepted] Images in scope: 2 (`owners`, `vets`); units outside the accepted scope: 1", card)
        self.assertIn("- [accepted] Outside the accepted scope: `gateway`", card)
        for name in images:
            self.assertIn("- [observed] `%s`, smoke test: established - GET :8080/%s answered 200" % (name, name), card)
        self.assert_nothing_is_left(path)

    def test_the_first_image_under_the_second_name_establishes_neither(self):
        path = self.services()
        support.edit(path, "ci/verify", "\nesz_image_push vets\n",
                     "\ndocker tag %s %s\nesz_image_push vets\n" % (REF % "owners", REF % "vets"))
        result, card, images = self.run_services(path, 1)
        self.assertEqual(images["owners"]["manifest"], images["vets"]["manifest"])  # the push delivered the wrong output
        self.assertEqual((image_results(result, "owners"), image_results(result, "vets")),
                         ([False, True, True], [False, True, False]))
        self.assertEqual(images["vets"]["results"]["built_from_checkout"]["reason"],
                         "its runnable manifest is also that of image owners: one image under two names")
        self.assertEqual(images["vets"]["smoke"]["status"], 404)  # the owners service does not know /vets
        self.assertIn("- [observed] `owners`, built from this checkout: NOT established - its runnable manifest is "
                      "also that of image vets", card)

    def test_a_tag_moved_after_a_genuine_push_changes_nothing(self):
        for moment in ("\nesz_image_digest vets\n", "\nesz_smoke vets\n"):  # before the resolution, then after it
            with self.subTest(moment.strip()):
                path = os.path.join(self.dir, "services")
                shutil.rmtree(path, ignore_errors=True)
                path, note = self.services(), os.path.join(self.dir, "moved")
                move = ('docker tag %s %s && docker push --quiet %s > /dev/null && docker image inspect --format '
                        '"{{json .RepoDigests}}" %s > %s' % (REF % "owners", REF % "vets", REF % "vets", REF % "vets",
                                                             note))
                support.edit(path, "ci/verify", moment, "\n" + move + moment)
                result, card, images = self.run_services(path, 0)
                with open(note, encoding="utf-8") as handle:
                    now_tagged = [item.split("@")[1] for item in json.load(handle) if "/vets@" in item]
                self.assertEqual(now_tagged, [images["owners"]["pushed"]])  # the tag of vets was really moved
                self.assertNotEqual(images["vets"]["manifest"], images["owners"]["manifest"])
                self.assertEqual(images["vets"]["pushed"], resolved_from(images["vets"]))
                self.assertEqual(images["vets"]["smoke"]["digest"], images["vets"]["manifest"])
                self.assertIn("the vets service of the esz fixture", images["vets"]["smoke"]["body_start"])
                self.assertEqual((image_results(result, "owners"), image_results(result, "vets")),
                                 ([True] * 3, [True] * 3))

    def test_a_probe_that_is_redirected_is_not_established(self):
        def redirect(path):
            support.edit(path, "vets/app.py", '''        found = self.path == PATH
''', '''        if self.path == PATH:  # sent on to an address that returns the expected text
            self.send_response(302)
            self.send_header("Location", "/elsewhere")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        found = self.path == "/elsewhere"
''')
            support.edit_record(path, lambda item: item["images"][1]["smoke"].update(timeout_seconds=5))
        result, card, images = self.run_services(self.services(redirect), 1)
        self.assertEqual((image_results(result, "owners"), image_results(result, "vets")),
                         ([True] * 3, [True, True, False]))
        self.assertEqual(images["vets"]["smoke"]["status"], 302)
        self.assertIn("answered 302; expected 200", images["vets"]["results"]["smoke_passed"]["reason"])

    def test_a_service_that_needs_its_peers_and_is_not_started_alone(self):
        path = self.services(lambda path: support.edit_record(
            path, lambda item: [item["images"][1]["smoke"].pop(key) for key in ("env", "note")]))
        result, card, images = self.run_services(path, 1)
        self.assertEqual((image_results(result, "owners"), image_results(result, "vets")),
                         ([True] * 3, [True, True, False]))
        self.assertIn("and the container stopped", images["vets"]["results"]["smoke_passed"]["reason"])
        self.assertIn("no discovery server answers", support.read(path, "ci-out/images/vets/smoke.log"))

    def test_a_shared_build_that_leaves_one_image_out(self):
        path = self.services(lambda path: support.edit(path, "build.sh", "for service in owners vets; do",
                                                       "for service in owners; do"))
        result, card, images = self.run_services(path, 1)
        self.assertEqual(support.by_name(result["steps"], "build")["exit"], 0)  # the build itself was content
        self.assertEqual((image_results(result, "owners"), image_results(result, "vets")), ([True] * 3, [False] * 3))
        self.assertIn("nothing was pushed: the build left no local image named",
                      images["vets"]["results"]["built_from_checkout"]["reason"])
        self.assertEqual(support.by_name(result["checks"], "sbom-owners")["outcome"], "established")
        self.assertEqual(support.by_name(result["checks"], "sbom-vets")["outcome"], "failed")  # advisory, listed
        self.assertEqual(support.by_name(result["checks"], "unit-tests")["outcome"], "established")

    def test_a_shared_build_that_fails_after_its_first_image(self):
        path = self.services(lambda path: support.edit(path, ".dockerignore", "!vets/app.py\n", ""))
        result, card, images = self.run_services(path, 1)
        self.assertNotEqual(support.by_name(result["steps"], "build")["exit"], 0)
        self.assertEqual((image_results(result, "owners"), image_results(result, "vets")),
                         ([False, True, True], [False, False, False]))  # the first exists, and the build failed
        self.assertRegex(images["owners"]["results"]["built_from_checkout"]["reason"], r'^step "build" exited [1-9]')


if __name__ == "__main__":
    unittest.main()
