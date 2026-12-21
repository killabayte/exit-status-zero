"""The strict records: .esz/project.json and .esz/accepted.json are refused with the field path."""
import json
import os
import shutil
import tempfile
import unittest

import support
from support import check

RECORD = os.path.join(support.MINIMAL, ".esz", "project.json")


class StrictRecord(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        with open(RECORD, encoding="utf-8") as handle:
            self.text = handle.read()
        self.record = json.loads(self.text)

    def errors(self, record=None, text=None):
        path = os.path.join(self.dir, "project.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text if text is not None else json.dumps(record))
        project, errors = check.load_project(path)
        self.assertEqual(project is None, bool(errors))
        return [error[len(path) + 2:] for error in errors]

    def test_the_fixture_record_is_valid(self):
        project, errors = check.load_project(RECORD)
        self.assertEqual(errors, [])
        self.assertEqual(project["unit"]["name"], "minimal")

    def test_an_unknown_field_is_refused_with_its_path(self):
        self.record["checks"][0]["colour"] = "green"
        self.assertEqual(self.errors(self.record), ["$.checks[0].colour: unknown field"])
        self.record["checks"][0].pop("colour")
        self.record["pipeline"] = []
        self.assertEqual(self.errors(self.record), ["$.pipeline: unknown field"])

    def test_a_name_given_twice_in_one_object_is_refused_with_its_path(self):
        text = self.text.replace('"mode": "mandatory",', '"mode": "advisory", "mode": "mandatory",')
        self.assertNotEqual(text, self.text)
        self.assertEqual(self.errors(text=text), ["$.checks[0].mode: duplicate name"])

    def test_two_checks_or_steps_of_one_name_are_refused_with_the_path(self):
        self.record["checks"].append(dict(self.record["checks"][1]))
        self.assertEqual(self.errors(self.record), ['$.checks[4].name: duplicate name "compile"'])
        self.record["checks"].pop()
        self.record["steps"].append(dict(self.record["steps"][0]))
        self.assertEqual(self.errors(self.record), ['$.steps[4].name: duplicate name "unit-tests"'])

    def test_an_unknown_mode_is_refused_with_its_path(self):
        self.record["checks"][1]["mode"] = "blocking"
        self.assertEqual(self.errors(self.record),
                         ['$.checks[1].mode: "blocking" is not one of mandatory, advisory, off'])

    def test_what_is_not_json_is_refused(self):
        self.assertIn("not strict JSON", self.errors(text=self.text.rstrip()[:-1] + ", }")[0])
        self.assertIn("not strict JSON", self.errors(text=self.text.replace('"port": 8080', '"port": NaN'))[0])

    def test_wrong_types_and_missing_fields_are_named(self):
        self.record["images"][0]["smoke"]["port"] = "8080"
        del self.record["flow"]["mainline"]
        self.record["images"][0]["smoke"]["status"] = True
        self.assertEqual(sorted(self.errors(self.record)),
                         ["$.flow.mainline: missing", "$.images[0].smoke.port: expected integer",
                          "$.images[0].smoke.status: expected integer"])

    def test_a_check_names_a_step_that_exists(self):
        self.record["checks"][0]["step"] = "tests"
        self.record["images"][0]["step"] = "build"
        self.assertEqual(self.errors(self.record), ['$.checks[0].step: no step is named "tests"',
                                                    '$.images[0].step: no step is named "build"'])

    def test_only_a_declined_check_may_lack_a_step(self):
        del self.record["checks"][1]["step"]
        self.assertEqual(self.errors(self.record),
                         ["$.checks[1].step: missing, and only a check that is off has no step"])

    def test_a_test_check_has_scopes_and_an_sbom_one_report(self):
        del self.record["checks"][0]["scopes"]
        self.record["checks"][2]["reports"].append("ci-out/reports/other.json")
        self.assertEqual(self.errors(self.record), ["$.checks[0].scopes: a test check names at least one scope",
                                                    "$.checks[2].reports: an SBOM check names exactly one report"])

    def test_a_record_names_at_least_one_image_and_each_name_once(self):
        first = self.record["images"][0]
        self.record["images"] = []
        self.assertEqual(self.errors(self.record)[0], "$.images: needs at least 1")
        del self.record["images"]
        self.assertEqual(self.errors(self.record), ["$.images: missing"])
        self.record["images"] = [first, dict(first)]
        self.assertEqual(self.errors(self.record), ['$.images[1].name: duplicate name "minimal"'])
        self.record["images"] = [first, dict(first, name="Second Image")]
        self.assertEqual([error.split(":")[0] for error in self.errors(self.record)], ["$.images[1].name"])

    def test_an_sbom_check_names_an_image_of_the_record(self):
        self.record["checks"][2]["image"] = "vets"
        self.assertEqual(self.errors(self.record), ['$.checks[2].image: no image is named "vets"'])
        del self.record["checks"][2]["image"]
        self.assertEqual(self.errors(self.record),
                         ["$.checks[2].image: missing, an SBOM check names the image it describes"])
        self.record["checks"][2]["image"] = "minimal"
        self.record["checks"][1]["image"] = "minimal"
        self.assertEqual(self.errors(self.record), ["$.checks[1].image: only an SBOM check names an image"])

    def test_only_an_sbom_check_names_a_scope(self):
        self.record["checks"][1]["scope"] = "final-image"  # an analysis check that is on
        self.assertEqual(self.errors(self.record), ["$.checks[1].scope: only an SBOM check names a scope"])
        del self.record["checks"][1]["scope"]
        self.record["checks"][3]["scope"] = "final-image"  # a scan, declined
        self.assertEqual(self.errors(self.record), ["$.checks[3].scope: only an SBOM check names a scope"])

    def test_a_prerequisite_is_named_once(self):
        self.record["prerequisites"].append({"name": "python", "version": "3.9"})  # beside the python it has
        at = len(self.record["prerequisites"]) - 1
        self.assertEqual(self.errors(self.record), ['$.prerequisites[%d].name: duplicate name "python"' % at])

    def test_a_test_check_names_its_reports_in_its_scopes_only(self):
        # A location beside the scopes would be expected by the record and judged by nothing.
        self.record["checks"][0]["reports"] = ["ci-out/reports/required.xml"]
        self.assertEqual(self.record["checks"][0]["kind"], "test")
        self.assertEqual(self.errors(self.record), ["$.checks[0].reports: a test check names its reports in its "
                                                    "scopes"])

    def test_a_report_location_is_named_once(self):
        with open(os.path.join(support.SERVICES, ".esz", "project.json"), encoding="utf-8") as handle:
            record = json.load(handle)
        self.assertEqual(self.errors(record), [])
        record["checks"][0]["scopes"][1]["reports"] = ["./owners/build/test-reports/TEST-*.xml"]
        self.assertEqual(self.errors(record), [
            "$.checks[0].scopes[1].reports[0]: this report location is also named at $.checks[0].scopes[0].reports[0]"])
        record["checks"][0]["scopes"][1]["reports"] = ["vets/build/test-reports/TEST-*.xml"]
        record["checks"][2]["reports"] = ["ci-out/reports/owners.spdx.json"]
        self.assertEqual(self.errors(record), [
            "$.checks[2].reports[0]: this report location is also named at $.checks[1].reports[0]"])
        record["checks"][2]["mode"] = "off"  # a declined check claims nothing
        self.assertEqual(self.errors(record), [])

    def test_units_left_out_of_the_scope_need_a_reason(self):
        self.record["out_of_scope"] = [{"unit": "gateway"}]
        self.assertEqual(self.errors(self.record), ["$.out_of_scope[0].reason: missing"])
        self.record["out_of_scope"] = [{"unit": "gateway", "reason": "needs its peers"}]
        self.assertEqual(self.errors(self.record), [])

    def test_a_report_stays_inside_the_repository(self):
        self.record["checks"][0]["scopes"][0]["reports"] = ["../elsewhere/*.xml", "/tmp/report.xml"]
        self.assertEqual(self.errors(self.record),
                         ["$.checks[0].scopes[0].reports[0]: a report is a path inside the repository",
                          "$.checks[0].scopes[0].reports[1]: a report is a path inside the repository"])

    def test_semver_tag_needs_a_prefix_which_may_be_empty(self):
        del self.record["version"]["tag_prefix"]
        self.assertEqual(self.errors(self.record),
                         ["$.version.tag_prefix: missing for the semver-tag rule (it may be empty)"])
        self.record["version"]["tag_prefix"] = ""
        self.assertEqual(self.errors(self.record), [])

    def test_names_that_reach_a_shell_or_a_workflow_are_restricted(self):
        self.record["flow"]["mainline"] = "main'; echo"
        self.record["unit"]["name"] = "Minimal App"
        self.record["steps"][0]["name"] = "unit tests"
        self.assertEqual([error.split(":")[0] for error in self.errors(self.record)],
                         ["$.unit.name", "$.flow.mainline", "$.steps[0].name"])

    def test_the_validate_command_reports_and_exits_2(self):
        project = os.path.join(self.dir, "p")
        shutil.copytree(support.MINIMAL, project)
        self.assertEqual(support.python(project, os.path.join(support.ESZ, "check.py"), "validate").returncode, 0)
        support.edit(project, ".esz/project.json", '"mode": "mandatory"', '"mode": "blocking"')
        done = support.python(project, os.path.join(support.ESZ, "check.py"), "validate")
        self.assertEqual(done.returncode, 2)
        self.assertIn('.esz/project.json: $.checks[0].mode: "blocking" is not one of mandatory, advisory, off',
                      done.stderr)


class Schemas(unittest.TestCase):
    def test_every_schema_uses_only_the_keywords_the_checker_reads(self):
        known = {"$schema", "title", "description", "type", "const", "enum", "pattern", "minLength", "minItems",
                 "minimum", "required", "properties", "additionalProperties", "items"}

        def walk(schema, where):
            self.assertLessEqual(set(schema) - known, set(), where)
            for name, item in schema.get("properties", {}).items():
                walk(item, "%s.%s" % (where, name))
            for key in ("items", "additionalProperties"):
                if isinstance(schema.get(key), dict):
                    walk(schema[key], "%s.%s" % (where, key))

        for name in ("project", "accepted", "result"):
            with open(os.path.join(support.ESZ, name + ".schema.json"), encoding="utf-8") as handle:
                walk(json.load(handle), name)

    def test_the_baseline_is_strict_too(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "accepted.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"schema": "esz.accepted/1", "generated": {"ci/verify": "abc"}, "inputs": {}, "note": 1}, handle)
        self.assertEqual(check.load_record(path, "accepted.schema.json")[1],
                         ['$.generated.ci/verify: "abc" does not match ^[0-9a-f]{64}$', "$.note: unknown field"])


class Versions(unittest.TestCase):
    def test_every_asset_carries_the_version_of_the_skills(self):
        with open(os.path.join(support.SKILLS, "VERSION"), encoding="utf-8") as handle:
            version = handle.read().strip()
        self.assertEqual(check.VERSION, version)
        for name in ("ci/esz/check.py", "ci/esz/trigger.py", "ci/esz/lib.sh", "ci/verify.template"):
            with open(os.path.join(support.ASSETS, name), encoding="utf-8") as handle:
                self.assertIn("# ESZ assets %s - " % version, "".join(handle.readlines()[:2]), name)
        for fixture in (support.MINIMAL, support.SERVICES):
            record = support.read_json(fixture, ".esz/project.json")
            self.assertEqual(record["generated_by"], {"skills": version, "templates": version})
            self.assertIn("# ESZ assets %s - " % version, support.read(fixture, "ci/verify").splitlines()[1])

    def test_the_fixture_body_is_the_template_with_its_steps_filled_in(self):
        def fixed(text):
            return [line for line in text.splitlines()
                    if line and not line.startswith(("#", "esz_step", "esz_image_", "esz_smoke"))]

        with open(os.path.join(support.ASSETS, "ci", "verify.template"), encoding="utf-8") as handle:
            template = handle.read()
        for fixture in (support.MINIMAL, support.SERVICES):
            body = support.read(fixture, "ci/verify")
            self.assertEqual(fixed(body), fixed(template), fixture)
            self.assertTrue(os.access(os.path.join(fixture, "ci", "verify"), os.X_OK))
            # every step and every image of the record is in the body, the three image calls in order
            record = support.read_json(fixture, ".esz/project.json")
            calls = [line.split()[:2] for line in body.splitlines() if line.startswith("esz_")]
            self.assertEqual([call[1] for call in calls if call[0] == "esz_step"],
                             [step["name"] for step in record["steps"]])
            for image in record["images"]:
                order = [call[0] for call in calls if call[1:] == [image["name"]]]
                self.assertEqual(order, ["esz_image_push", "esz_image_digest", "esz_smoke"], image["name"])


if __name__ == "__main__":
    unittest.main()
