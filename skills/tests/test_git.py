"""Rule 9 of the plan's D6: Git facts, the subject that the trigger passes, and the version."""
import os
import shutil
import tempfile
import unittest

import support
from support import check, commit, git

SEMVER = {"flow": {"mainline": "main"}, "version": {"rule": "semver-tag", "tag_prefix": "v"}}
BARE = {"flow": {"mainline": "main"}, "version": {"rule": "semver-tag", "tag_prefix": ""}}
REVISION = {"flow": {"mainline": "main"}, "version": {"rule": "revision"}}


class Rule9(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.repo = support.new_repo(os.path.join(self.dir, "repo"))
        self.head = commit(self.repo)

    def facts(self, project=SEMVER, subject="", ref="", repo=None):
        return check.git_facts(project, subject, ref, repo or self.repo)

    def tag(self, name, annotated=True):
        git(self.repo, "tag", *(["-a", "-m", "release " + name] if annotated else []), name)

    def test_a_valid_annotated_tag_binds_its_version_in_a_tag_run(self):
        self.tag("v1.2.3")
        facts = self.facts(subject="tag", ref="refs/tags/v1.2.3")
        self.assertEqual(facts["subject"]["kind"], "tag")
        self.assertEqual(facts["identity"], {"revision": self.head, "version": "1.2.3",
                                             "note": "bound by the annotated tag v1.2.3"})
        self.assertEqual(facts["tags"], [{"name": "v1.2.3", "annotated": True, "version": "1.2.3",
                                          "note": "denotes version 1.2.3"}])

    def test_prerelease_and_build_metadata_are_complete_versions(self):
        self.tag("v1.0.0-rc.1+build.5")
        self.assertEqual(self.facts(subject="tag", ref="refs/tags/v1.0.0-rc.1+build.5")["identity"]["version"],
                         "1.0.0-rc.1+build.5")

    def test_tags_that_are_no_complete_semver_bind_nothing_and_say_why(self):
        for name in ("1.0a49", "0.65", "01.2.3", "1.2.3.4"):
            with self.subTest(name):
                self.tag(name)
                facts = self.facts(BARE, subject="tag", ref="refs/tags/" + name)
                self.assertEqual(facts["subject"]["kind"], "tag")
                self.assertIsNone(facts["identity"]["version"])
                self.assertEqual(facts["identity"]["note"], 'no version: tag %s binds nothing: "%s" is not a '
                                                            "complete SemVer 2.0.0 version" % (name, name))

    def test_a_tag_without_the_recorded_prefix_binds_nothing(self):
        self.tag("1.2.3")
        facts = self.facts(subject="tag", ref="refs/tags/1.2.3")
        self.assertIsNone(facts["identity"]["version"])
        self.assertIn('does not start with the recorded prefix "v"', facts["identity"]["note"])

    def test_a_lightweight_tag_binds_nothing(self):
        self.tag("v1.2.3", annotated=False)
        facts = self.facts(subject="tag", ref="refs/tags/v1.2.3")
        self.assertEqual(facts["subject"]["kind"], "tag")
        self.assertIsNone(facts["identity"]["version"])
        self.assertEqual(facts["tags"][0]["annotated"], False)
        self.assertIn("lightweight tag", facts["identity"]["note"])

    def test_an_untagged_commit_has_the_revision_as_its_identity(self):
        facts = self.facts(subject="mainline", ref="refs/heads/main")
        self.assertEqual(facts["subject"]["kind"], "mainline")
        self.assertEqual((facts["tags"], facts["revision"], facts["identity"]["version"]), ([], self.head, None))
        self.assertTrue(facts["clean"])

    def test_a_tagged_mainline_commit_under_each_subject(self):
        self.tag("v1.2.3")
        git(self.repo, "update-ref", "refs/remotes/pull/7/merge", self.head)
        as_tag = self.facts(subject="tag", ref="refs/tags/v1.2.3")
        as_mainline = self.facts(subject="mainline", ref="refs/heads/main")
        as_pull = self.facts(subject="pull-request", ref="refs/remotes/pull/7/merge")
        as_other = self.facts()
        self.assertEqual([f["subject"]["kind"] for f in (as_tag, as_mainline, as_pull, as_other)],
                         ["tag", "mainline", "pull-request", "other"])
        self.assertEqual([f["identity"]["version"] for f in (as_tag, as_mainline, as_pull, as_other)],
                         ["1.2.3", None, None, None])
        for facts in (as_tag, as_mainline, as_pull, as_other):  # the Git facts are the same in every run
            self.assertEqual(facts["revision"], self.head)
            self.assertEqual(facts["tags"], as_tag["tags"])
        self.assertEqual(as_mainline["identity"]["note"],
                         "no version: a version is bound only in a run whose subject is a tag")

    def test_under_the_revision_rule_no_tag_is_a_version(self):
        self.tag("v1.2.3")
        facts = self.facts(REVISION, subject="tag", ref="refs/tags/v1.2.3")
        self.assertEqual(facts["subject"]["kind"], "tag")
        self.assertIsNone(facts["identity"]["version"])
        self.assertEqual(facts["tags"][0]["note"], "denotes no version: the rule is revision")

    def test_a_detached_checkout_without_a_subject_is_other(self):
        self.tag("v1.2.3")
        git(self.repo, "checkout", "-q", "--detach", self.head)
        facts = self.facts()
        self.assertEqual((facts["subject"]["kind"], facts["subject"]["reason"]),
                         ("other", "no subject was passed to the body"))
        self.assertEqual(facts["tags"][0]["version"], "1.2.3")
        self.assertIsNone(facts["identity"]["version"])

    def test_a_ref_that_does_not_point_at_the_commit_is_not_believed(self):
        self.tag("v1.2.3")
        second = commit(self.repo, text="two\n", message="a second commit")
        git(self.repo, "checkout", "-q", "--detach", second)
        for subject, ref in (("tag", "refs/tags/v1.2.3"), ("tag", "refs/tags/v9.9.9"),
                             ("pull-request", "refs/remotes/pull/7/merge")):
            with self.subTest(ref):
                facts = self.facts(subject=subject, ref=ref)
                self.assertEqual(facts["subject"]["kind"], "other")
                self.assertEqual(facts["subject"]["reason"],
                                 "Git does not confirm that %s points at the checked-out commit" % ref)
                self.assertEqual(facts["subject"]["given"], {"subject": subject, "ref": ref})
                self.assertIsNone(facts["identity"]["version"])

    def test_a_subject_needs_a_ref_of_its_kind(self):
        git(self.repo, "branch", "feature")
        cases = (("mainline", "refs/heads/feature", "the ref is not the recorded mainline refs/heads/main"),
                 ("tag", "refs/heads/main", "the ref of a tag subject is not under refs/tags/"),
                 ("mainline", "", "the subject came without a usable ref"),
                 ("mainline", "main", "the subject came without a usable ref"),
                 ("tag", "refs/tags/v1 --upload-pack=x", "the subject came without a usable ref"),
                 ("release", "refs/heads/main", '"release" is not a subject'))
        for subject, ref, reason in cases:
            with self.subTest(reason):
                found = self.facts(subject=subject, ref=ref)["subject"]
                self.assertEqual((found["kind"], found["reason"]), ("other", reason))

    def test_a_changed_tree_is_not_clean(self):
        with open(os.path.join(self.repo, "new.txt"), "w", encoding="utf-8") as handle:
            handle.write("untracked\n")
        facts = self.facts()
        self.assertEqual((facts["clean"], facts["changed_paths"]), (False, 1))

    def test_outside_a_checkout_nothing_is_established(self):
        empty = os.path.join(self.dir, "empty")
        os.makedirs(empty)
        facts = self.facts(repo=empty)
        self.assertEqual((facts["revision"], facts["subject"]["kind"], facts["clean"]), (None, "other", False))


if __name__ == "__main__":
    unittest.main()
