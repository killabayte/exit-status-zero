"""Rule 7, the digest: what `check.py digest` believes about a registry, shown with a registry that
the test plays itself. No Docker is needed: the platform of the daemon is given by the test."""
import hashlib
import json
import os
import shutil
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import support
from support import check

PLATFORM = support.PLATFORM
manifest, index = support.manifest, support.index


def digest_of(body):
    return "sha256:" + hashlib.sha256(body).hexdigest()


class Resolution(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.project = support.make_project(self.dir, fixture="services")
        self.simulated = support.SimulatedRegistry(self)
        self.served, self.asked, self.registry = self.simulated.served, self.simulated.asked, self.simulated.address
        before, platform = os.getcwd(), check.daemon_platform
        self.addCleanup(os.chdir, before)
        self.addCleanup(setattr, check, "daemon_platform", platform)
        os.chdir(self.project)
        check.daemon_platform = lambda: PLATFORM
        self.assertEqual(check.cmd_begin(), 0)  # the run keeps the record it began with
        check.write_json(check.REGISTRY, support.stand_in_registry(self.registry))
        for name in ("owners", "vets"):
            check.save_image({"name": name, "repository": name, "registry": self.registry,
                              "ref": "%s/%s:esz-stand-in" % (self.registry, name), "errors": []})

    def resolve(self, name, pushed):
        """Resolve what the push of that image reported as its digest."""
        state = self.state(name)
        state.update(pushed=pushed, pushed_by="esz_image_push")
        check.save_image(state)
        return check.cmd_digest(name)

    def serve(self, name, body, digest=None):
        return self.simulated.serve(name, body, digest)

    def state(self, name):
        return check.read_json("ci-out/images/%s/state.json" % name)

    def resolved(self, name):
        """What the verdict would say about the digest of that image."""
        project, _ = check.load_project()
        steps = {"build": {"name": "build", "command": "sh build.sh", "exit": 0, "state": "as recorded"}}
        found = support.by_name(check.judge_images(project, steps), name)
        return found["results"]["digest_resolved"]["established"], found["index"], found["manifest"]

    def test_a_manifest_is_resolved_by_its_digest_and_the_tag_is_never_asked(self):
        digest = self.serve("owners", manifest("owners"))
        self.assertEqual(self.resolve("owners", digest), 0)
        self.assertEqual(self.resolved("owners"), (True, None, digest))
        self.assertEqual(support.read(self.project, "ci-out/images/owners/manifest").strip(), digest)
        self.assertEqual(self.asked, ["/v2/owners/manifests/" + digest])

    def test_an_index_and_its_runnable_manifest_are_two_digests(self):
        child = self.serve("owners", manifest("owners on arm64"))
        other = self.serve("owners", manifest("owners on amd64"))
        top = self.serve("owners", index((other, "linux/amd64"), (child, PLATFORM), (digest_of(b"attestation"), None)))
        self.assertEqual(self.resolve("owners", top), 0)
        self.assertEqual(self.resolved("owners"), (True, top, child))
        self.assertNotEqual(top, child)
        self.assertEqual(self.state("owners")["platform"], PLATFORM)
        self.assertEqual(self.asked, ["/v2/owners/manifests/" + top, "/v2/owners/manifests/" + child])

    def test_an_index_whose_runnable_manifest_is_missing_is_not_resolved(self):
        child = digest_of(manifest("owners on arm64"))  # named by the index, and the registry does not have it
        top = self.serve("owners", index((child, PLATFORM)))
        self.assertEqual(self.resolve("owners", top), 1)
        self.assertEqual(self.resolved("owners"), (False, top, None))
        self.assertFalse(os.path.exists("ci-out/images/owners/manifest"))
        self.assertIn("the manifest of the index %s that runs on %s was not resolved: the registry of this run did "
                      "not return %s (404)" % (top, PLATFORM, child), self.state("owners")["errors"][0])

    def test_an_index_whose_runnable_manifest_has_other_bytes_is_not_resolved(self):
        child = digest_of(manifest("owners on arm64"))
        self.serve("owners", manifest("something else"), digest=child)
        top = self.serve("owners", index((child, PLATFORM)))
        self.assertEqual(self.resolve("owners", top), 1)
        self.assertEqual(self.resolved("owners"), (False, top, None))
        self.assertIn("returned other bytes for " + child, self.state("owners")["errors"][0])

    def test_an_index_without_a_manifest_for_the_daemon_is_not_resolved(self):
        other = self.serve("owners", manifest("owners on amd64"))
        top = self.serve("owners", index((other, "linux/amd64")))
        self.assertEqual(self.resolve("owners", top), 1)
        self.assertEqual(self.resolved("owners"), (False, top, None))
        self.assertEqual(self.state("owners")["errors"], ["the index %s has 0 manifests that run on %s"
                                                          % (top, PLATFORM)])

    def test_other_bytes_and_what_is_no_manifest_are_refused(self):
        digest = digest_of(manifest("owners"))
        self.serve("owners", manifest("an impostor"), digest=digest)
        self.assertEqual(self.resolve("owners", digest), 1)
        self.assertIn("returned other bytes", self.state("owners")["errors"][0])
        self.assertEqual(self.resolve("owners", self.serve("owners", b"[1, 2]")), 1)
        self.assertEqual(self.resolve("owners", "latest"), 1)
        self.assertEqual(self.resolved("owners"), (False, None, None))

    def test_what_has_the_right_digest_and_is_no_manifest_of_an_image_is_not_resolved(self):
        real = json.loads(manifest("owners"))
        artifact = dict(real, config=dict(real["config"], mediaType="application/vnd.example.config.v1+json"))
        why = " is no manifest of an image: it needs the configuration of an image and its layers"
        for document in ({}, {"schemaVersion": 2}, dict(real, layers=[]), dict(real, layers=[{"digest": "latest"}]),
                         dict(real, config=None), dict(real, schemaVersion=1), artifact,
                         dict(real, mediaType="application/vnd.oci.image.index.v1+json")):
            with self.subTest(document=sorted(document)):
                digest = self.serve("owners", json.dumps(document).encode())
                self.assertEqual(self.resolve("owners", digest), 1)
                self.assertEqual(self.resolved("owners"), (False, None, None))
                self.assertEqual(self.state("owners")["errors"][-1], digest + why)
        # the same behind an index that names it with its true digest for the platform of the daemon
        child = self.serve("owners", b"{}")
        top = self.serve("owners", index((child, PLATFORM)))
        self.assertEqual(self.resolve("owners", top), 1)
        self.assertEqual(self.resolved("owners"), (False, top, None))
        self.assertEqual(self.state("owners")["errors"][-1], child + why)
        self.assertFalse(os.path.exists("ci-out/images/owners/manifest"))

    def test_an_index_that_cannot_be_read_is_not_resolved_and_nothing_raises(self):
        entry = json.loads(index((digest_of(manifest("owners")), PLATFORM)))["manifests"][0]
        for entries in ("text", [None], [dict(entry, digest="latest")], [dict(entry, platform=PLATFORM)],
                        [dict(entry, annotations=[])], [{key: entry[key] for key in entry if key != "size"}]):
            with self.subTest(entries=entries):
                top = self.serve("owners", json.dumps({"schemaVersion": 2, "manifests": entries}).encode())
                self.assertEqual(self.resolve("owners", top), 1)
                self.assertEqual(self.resolved("owners"), (False, top, None))
                self.assertEqual(self.state("owners")["errors"][-1], top + " is no image index that can be read")

    def test_a_manifest_of_another_repository_does_not_resolve_this_image(self):
        digest = self.serve("owners", manifest("owners"))
        self.assertEqual(self.resolve("vets", digest), 1)
        self.assertEqual(self.asked, ["/v2/vets/manifests/" + digest])
        self.assertEqual(self.resolved("vets"), (False, None, None))

    def test_nothing_of_an_earlier_resolution_survives_a_failed_one(self):
        digest = self.serve("owners", manifest("owners"))
        self.assertEqual(self.resolve("owners", digest), 0)
        self.assertEqual(self.resolve("owners", digest_of(b"never pushed")), 1)
        self.assertEqual(self.resolved("owners"), (False, None, None))
        self.assertFalse(os.path.exists("ci-out/images/owners/manifest"))

    def test_a_probe_does_not_follow_a_redirect(self):
        self.served["/landed"] = b"the expected text"

        class Redirect(BaseHTTPRequestHandler):
            def do_GET(handler):
                handler.send_response(302)
                handler.send_header("Location", "http://%s/landed" % self.registry)
                handler.send_header("Content-Length", "0")
                handler.end_headers()

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Redirect)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        status, body = check.http_get("http://127.0.0.1:%d/vets" % server.server_address[1])
        self.assertEqual((status, body), (302, b""))
        self.assertNotIn("/landed", self.asked)


if __name__ == "__main__":
    unittest.main()
