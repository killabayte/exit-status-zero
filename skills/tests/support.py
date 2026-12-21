"""Shared helpers of the tests: the assets as modules, temporary Git repositories, the fixture project."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.dont_write_bytecode = True

TESTS = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(TESTS)
ASSETS = os.path.join(SKILLS, "esz-init", "assets")
ESZ = os.path.join(ASSETS, "ci", "esz")
REPORTS = os.path.join(TESTS, "fixtures", "reports")
MINIMAL = os.path.join(TESTS, "fixtures", "minimal")
SERVICES = os.path.join(TESTS, "fixtures", "services")
# What esz-init would pass to `check.py accept` for each fixture: the files it generated beside
# the fixed ones, and the build inputs the study selected.
ACCEPT = {
    "minimal": ["--generated", "Dockerfile", "--generated", ".dockerignore", "--input", "app.py"],
    "services": ["--input", "Dockerfile", "--input", ".dockerignore", "--input", "build.sh",
                 "--input", "run_tests.py", "--input", "owners/app.py", "--input", "vets/app.py"],
}
GIT = ["git", "-c", "user.name=esz-test", "-c", "user.email=esz-test@example.invalid",
       "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "init.defaultBranch=main",
       "-c", "advice.detachedHead=false"]


def load(name):
    spec = importlib.util.spec_from_file_location("esz_" + name, os.path.join(ESZ, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load("check")


def git(cwd, *args):
    done = subprocess.run(GIT + list(args), cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          encoding="utf-8")
    if done.returncode:
        raise AssertionError("git %s: %s" % (" ".join(args), done.stderr))
    return done.stdout.strip()


def commit(cwd, name="file.txt", text="one\n", message="a commit"):
    with open(os.path.join(cwd, name), "w", encoding="utf-8") as handle:
        handle.write(text)
    git(cwd, "add", "-A")
    git(cwd, "commit", "-q", "-m", message)
    return git(cwd, "rev-parse", "HEAD")


def new_repo(path):
    os.makedirs(path)
    git(path, "init", "-q", "-b", "main", ".")
    return path


def docker_running():
    try:
        return subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def python(cwd, *args, env=None):
    """Run one of the copied scripts in a project, as ci/verify and an operator do."""
    return subprocess.run([sys.executable] + list(args), cwd=cwd, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, encoding="utf-8")


def make_project(parent, change=None, fixture="minimal"):
    """A copy of a fixture as esz-init leaves a repository: scripts copied, trigger rendered,
    baseline written, everything committed. `change(path)` edits it before acceptance."""
    path = os.path.join(parent, fixture)
    shutil.copytree(os.path.join(TESTS, "fixtures", fixture), path)
    shutil.copytree(ESZ, os.path.join(path, "ci", "esz"), ignore=shutil.ignore_patterns("__pycache__"))
    os.chmod(os.path.join(path, "ci", "verify"), 0o755)
    if change:
        change(path)
    git(path, "init", "-q", "-b", "main", ".")
    for args in (["ci/esz/trigger.py"], ["ci/esz/check.py", "accept"] + ACCEPT[fixture]):
        done = python(path, *args)
        if done.returncode:
            raise AssertionError("%s: %s" % (" ".join(args), done.stderr))
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "the fixture with its pipeline")
    return path


def clean_env(extra=None):
    """The environment of a run: nothing of ESZ or of GitHub unless a test passes it."""
    env = {name: value for name, value in os.environ.items()
           if not name.startswith(("ESZ_", "GITHUB_"))}
    env.update(extra or {})
    return env


def verify(path, env=None, timeout=900):
    """Run ci/verify. Returns (exit status, result.json or None, the card or '', the output)."""
    done = subprocess.run(["ci/verify"], cwd=path, env=clean_env(env), stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=timeout)
    return done.returncode, read_json(path, "ci-out/result.json"), read(path, "ci-out/CARD.md"), done.stdout


def read(path, name):
    try:
        with open(os.path.join(path, name), encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return ""


def read_json(path, name):
    text = read(path, name)
    return json.loads(text) if text else None


def write(path, name, text):
    target = os.path.join(path, name)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(text)


def edit(path, name, old, new):
    """Replace one occurrence of `old` in a file of the project; fail when it is not there once."""
    text = read(path, name)
    if text.count(old) != 1:
        raise AssertionError("%s: %r occurs %d times" % (name, old, text.count(old)))
    write(path, name, text.replace(old, new))


def edit_record(path, change):
    """Change .esz/project.json through a function that receives the parsed record."""
    record = read_json(path, ".esz/project.json")
    change(record)
    write(path, ".esz/project.json", json.dumps(record, indent=2) + "\n")


def by_name(items, name, key="name"):
    return next(item for item in items if item[key] == name)


REGISTRY = "127.0.0.1:5999"
PLATFORM = "linux/arm64"  # of the daemon in the tests that run none


def digest_of(text):
    """A digest for a stand-in image: stable, and different for different texts."""
    return "sha256:" + check.hashlib.sha256(text.encode()).hexdigest()


def stand_in_registry(registry=REGISTRY):
    """The state of a registry as `check.py registry` leaves it, for the tests that run no Docker."""
    return {"errors": [], "container": "esz-registry-stand-in", "registry": registry, "tag": "esz-stand-in",
            "platform": PLATFORM}


def stand_in_image(image, digest=None, passed=True, registry=REGISTRY):
    """The state of one image of a record after a push, a resolution and a passing probe."""
    digest = digest or digest_of(image["name"])
    request, wanted = check.probe_of(image["smoke"])
    name = image["name"]
    return {"name": name, "repository": name, "registry": registry, "ref": "%s/%s:esz-stand-in" % (registry, name),
            "errors": [], "local_id": digest_of("local " + name), "pushed": digest, "pushed_by": "esz_image_push",
            "index": None, "manifest": digest, "smoke_ref": "%s/%s@%s" % (registry, name, digest),
            "smoke": {"image": name, "digest": digest, "request": request, "expects": wanted, "passed": passed,
                      "reason": "stand-in"}}


def seen(claimant, patterns, before=None):
    """What the checker notes around a step for one claimant: `before` as given, `after` as the files are now."""
    return {"before": {"reports": {claimant: before or {}}, "images": {}},
            "after": {"reports": {claimant: check.observe_reports(patterns)}, "images": {}}}


def pushed_image(image, digest, registry):
    """The state of one image after its push and before anything was resolved."""
    name = image["name"]
    return {"name": name, "repository": name, "registry": registry, "ref": "%s/%s:esz-stand-in" % (registry, name),
            "errors": [], "local_id": digest_of("local " + name), "pushed": digest, "pushed_by": "esz_image_push"}


def manifest(text):
    """The bytes of an image manifest: different for different texts."""
    layer = {"mediaType": "application/vnd.oci.image.layer.v1.tar+gzip", "digest": digest_of("layer " + text),
             "size": 32}
    return json.dumps({"schemaVersion": 2, "mediaType": "application/vnd.oci.image.manifest.v1+json",
                       "config": {"mediaType": "application/vnd.oci.image.config.v1+json",
                                  "digest": digest_of(text), "size": 2},
                       "layers": [layer]}).encode()


def index(*children):
    """The bytes of an image index: (digest, platform or None for an attestation) per manifest."""
    entries = []
    for digest, platform in children:
        system, _, arch = (platform or "unknown/unknown").partition("/")
        entry = {"mediaType": "application/vnd.oci.image.manifest.v1+json", "digest": digest, "size": 400,
                 "platform": {"os": system, "architecture": arch}}
        if platform is None:
            entry["annotations"] = {"vnd.docker.reference.type": "attestation-manifest"}
        entries.append(entry)
    return json.dumps({"schemaVersion": 2, "mediaType": "application/vnd.oci.image.index.v1+json",
                       "manifests": entries}).encode()


class SimulatedRegistry:
    """A registry that the test plays itself: it returns the bytes it was given for a digest, and 404."""

    def __init__(self, case):
        served, asked = {}, []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append(self.path)
                body = served.get(self.path)
                self.send_response(200 if body is not None else 404)
                self.send_header("Content-Length", str(len(body or b"")))
                self.end_headers()
                self.wfile.write(body or b"")

            def log_message(self, *args):
                pass

        self.served, self.asked = served, asked
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        case.addCleanup(server.server_close)
        case.addCleanup(server.shutdown)
        self.address = "127.0.0.1:%d" % server.server_address[1]

    def serve(self, name, body, digest=None):
        """Offer those bytes in that repository under their digest, or under another one."""
        digest = digest or "sha256:" + check.hashlib.sha256(body).hexdigest()
        self.served["/v2/%s/manifests/%s" % (name, digest)] = body
        return digest


def spdx(name, *digests):
    """An SPDX document that describes one package per digest, as an SBOM of those images would."""
    ids = ["SPDXRef-image-%d" % index for index, _ in enumerate(digests)]
    return json.dumps({"spdxVersion": "SPDX-2.3", "SPDXID": "SPDXRef-DOCUMENT", "documentDescribes": ids,
                       "packages": [{"SPDXID": ident, "name": name, "versionInfo": digest}
                                    for ident, digest in zip(ids, digests)]})
