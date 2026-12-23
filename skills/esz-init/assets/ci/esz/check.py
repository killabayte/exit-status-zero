#!/usr/bin/env python3
# ESZ assets 0.1.8 - the checker and the card renderer of a generated pipeline.
# Copied into ci/esz/ by esz-init. Python 3.9 or later, standard library only.
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Jaroslav Konstanntine Kostiannicus. The license is in ci/esz/LICENSE.
"""Judge one run of ci/verify and render its card.

ci/esz/lib.sh calls these subcommands, in this order:

  begin      validate .esz/project.json and keep the record the run begins with
  observe before|after STEP
             note, around a step, the reports and the local images it is the producer of
  registry   start the disposable local registry and name the images of this run
  push NAME  push that image from the local daemon and read the pushed digest
  digest NAME
             resolve the runnable manifest of that image from the registry
  smoke NAME run that manifest and probe it as the record declares
  finish     write ci-out/result.json and ci-out/CARD.md, and exit 0 only when every
             mandatory check and the three results of every image are established

NAME is the name of an image in the record. A record has one image or several, and
each has its own state under ci-out/images/NAME/.

By hand: `validate [FILE]` checks a record, `changes` prints what differs from the
acceptance baseline, and `accept` writes .esz/accepted.json.
The record is never executed: the commands live in ci/verify.
"""
import datetime
import fnmatch
import glob
import hashlib
import http.client
import json
import os
import re
import secrets
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

VERSION = "0.1.8"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "ci-out"
PROJECT = ".esz/project.json"
BEGUN = OUT + "/project.json"  # the record as the run began with it: every command of the run reads this copy
ACCEPTED = ".esz/accepted.json"
WORKFLOW = ".github/workflows/esz-ci.yml"
REGISTRY = OUT + "/registry.json"
IMAGES = OUT + "/images"
# registry:2 as Docker Hub served it on 2026-12-21 (a multi-platform index).
REGISTRY_IMAGE = "registry@sha256:a3d8aaa63ed8681a604f1dea0aa03f100d5895b6a58ace528858a7b332415373"
INDEXES = ("application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json")
MANIFESTS = ("application/vnd.oci.image.manifest.v1+json", "application/vnd.docker.distribution.manifest.v2+json")
MAX_REPORT = 64 << 20
SECTIONS = ("Result", "Identity", "Flow", "Versioning", "Containerisation", "Tests and code quality",
            "Security evidence", "Delivery readiness")
WORST_FIRST = ("failed", "changed", "flaky", "missing", "established")
# https://semver.org/spec/v2.0.0.html, the expression the specification suggests.
SEMVER = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-((?:0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
HEX64 = re.compile(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])")
REF = re.compile(r"^refs/[A-Za-z0-9][A-Za-z0-9._/+@-]*$")
RERUN_MARKS = {"flakyFailure", "flakyError", "rerunFailure", "rerunError"}
ARCH = {"aarch64": "arm64", "x86_64": "amd64"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A probe is answered by the address it asked, so a redirect is an answer and is not followed."""

    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


# ---------------------------------------------------------------- small tools

def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_text(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return default


def read_json(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def write_json(path, value):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write("\n")


def run(args, cwd=None, timeout=900):
    try:
        done = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              encoding="utf-8", errors="replace", timeout=timeout)
        return done.returncode, done.stdout.strip(), done.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as problem:
        return 127, "", str(problem)


def last_line(text):
    lines = [line for line in text.splitlines() if line.strip()]
    return lines[-1].strip() if lines else "no message"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def say(text):
    print("esz: " + text, file=sys.stderr)


def problem(text):
    """A problem of the run itself: it is said, kept in ci-out/errors.txt, and fails the verdict."""
    say(text)
    os.makedirs(OUT, exist_ok=True)
    with open(OUT + "/errors.txt", "a", encoding="utf-8") as handle:
        handle.write(text + "\n")


# ------------------------------------------------------- strict JSON, schemas

class Obj(dict):
    """A JSON object that remembers the names it was given twice."""
    dups = ()


def _pairs(pairs):
    obj, dups = Obj(), []
    for name, value in pairs:
        if name in obj:
            dups.append(name)
        obj[name] = value
    obj.dups = dups
    return obj


def _constant(name):
    raise ValueError("%s is not JSON" % name)


def load_strict(path):
    with open(path, encoding="utf-8") as handle:
        return json.loads(handle.read(), object_pairs_hook=_pairs, parse_constant=_constant)


TYPES = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool, "null": type(None)}


def check_schema(value, schema, path, errors):
    """The part of JSON Schema that the three schemas beside this file use."""
    for name in getattr(value, "dups", ()):
        errors.append("%s.%s: duplicate name" % (path, name))
    kinds = schema.get("type") or []
    kinds = [kinds] if isinstance(kinds, str) else kinds
    if kinds and not any(isinstance(value, TYPES[kind]) and not (kind == "integer" and isinstance(value, bool))
                         for kind in kinds):
        errors.append("%s: expected %s" % (path, " or ".join(kinds)))
        return
    if "const" in schema and value != schema["const"]:
        errors.append("%s: expected %s" % (path, json.dumps(schema["const"])))
        return
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: %s is not one of %s" % (path, json.dumps(value), ", ".join(schema["enum"])))
        return
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append("%s: empty" % path)
        elif "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append("%s: %s does not match %s" % (path, json.dumps(value), schema["pattern"]))
    elif isinstance(value, int) and not isinstance(value, bool) and value < schema.get("minimum", value):
        errors.append("%s: less than %d" % (path, schema["minimum"]))
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append("%s: needs at least %d" % (path, schema["minItems"]))
        for index, item in enumerate(value):
            check_schema(item, schema.get("items", {}), "%s[%d]" % (path, index), errors)
    elif isinstance(value, dict):
        known, extra = schema.get("properties", {}), schema.get("additionalProperties", True)
        for name in schema.get("required", ()):
            if name not in value:
                errors.append("%s.%s: missing" % (path, name))
        for name, item in value.items():
            if name in known:
                check_schema(item, known[name], "%s.%s" % (path, name), errors)
            elif extra is False:
                errors.append("%s.%s: unknown field" % (path, name))
            elif isinstance(extra, dict):
                check_schema(item, extra, "%s.%s" % (path, name), errors)


def load_record(path, schema_file):
    """Returns (value, errors). The value is None when the file cannot be parsed."""
    try:
        value = load_strict(path)
    except OSError as problem:
        return None, ["cannot be read: %s" % problem.strerror]
    except ValueError as problem:
        return None, ["not strict JSON: %s" % problem]
    errors = []
    with open(os.path.join(HERE, schema_file), encoding="utf-8") as handle:
        check_schema(value, json.load(handle), "$", errors)
    return value, errors


def cross_rules(project, errors):
    """The rules of .esz/project.json that tie one field to another."""
    steps = set()
    for index, step in enumerate(project["steps"]):
        if step["name"] in steps:
            errors.append('$.steps[%d].name: duplicate name "%s"' % (index, step["name"]))
        steps.add(step["name"])
    needed = set()
    for index, item in enumerate(project["prerequisites"]):
        if item["name"] in needed:
            errors.append('$.prerequisites[%d].name: duplicate name "%s"' % (index, item["name"]))
        needed.add(item["name"])
    images = {image["name"] for image in project["images"]}
    names, claimed = set(), {}
    for index, check in enumerate(project["checks"]):
        at = "$.checks[%d]" % index
        if check["name"] in names:
            errors.append('%s.name: duplicate name "%s"' % (at, check["name"]))
        names.add(check["name"])
        if check["mode"] != "off" and "step" not in check:
            errors.append("%s.step: missing, and only a check that is off has no step" % at)
        if "step" in check and check["step"] not in steps:
            errors.append('%s.step: no step is named "%s"' % (at, check["step"]))
        scopes = set()
        for position, scope in enumerate(check.get("scopes", ())):
            if scope["name"] in scopes:
                errors.append('%s.scopes[%d].name: duplicate name "%s"' % (at, position, scope["name"]))
            scopes.add(scope["name"])
        if check["kind"] == "test" and not scopes:
            errors.append("%s.scopes: a test check names at least one scope" % at)
        if check["kind"] != "test" and "scopes" in check:
            errors.append("%s.scopes: only a test check has scopes" % at)
        if check["kind"] == "test" and "reports" in check:
            errors.append("%s.reports: a test check names its reports in its scopes" % at)
        if check["kind"] == "sbom" and check["mode"] != "off":
            if len(check.get("reports", ())) != 1:
                errors.append("%s.reports: an SBOM check names exactly one report" % at)
            if "scope" not in check:
                errors.append("%s.scope: missing for an SBOM check" % at)
            if "image" not in check:
                errors.append("%s.image: missing, an SBOM check names the image it describes" % at)
        if "scope" in check and check["kind"] != "sbom":
            errors.append("%s.scope: only an SBOM check names a scope" % at)
        if "image" in check and check["kind"] != "sbom":
            errors.append("%s.image: only an SBOM check names an image" % at)
        elif "image" in check and check["image"] not in images:
            errors.append('%s.image: no image is named "%s"' % (at, check["image"]))
        for where, pattern in report_patterns(check, at):
            if pattern.startswith(("/", "~")) or ".." in pattern.split("/"):
                errors.append("%s: a report is a path inside the repository" % where)
            elif check["mode"] != "off":  # rule 5: a report location belongs to one scope or check
                place = os.path.normpath(pattern)
                if place in claimed:
                    errors.append("%s: this report location is also named at %s" % (where, claimed[place]))
                claimed.setdefault(place, where)
    images = set()
    for index, image in enumerate(project["images"]):
        if image["name"] in images:
            errors.append('$.images[%d].name: duplicate name "%s"' % (index, image["name"]))
        images.add(image["name"])
        if image["step"] not in steps:
            errors.append('$.images[%d].step: no step is named "%s"' % (index, image["step"]))
    if project["version"]["rule"] == "semver-tag" and "tag_prefix" not in project["version"]:
        errors.append("$.version.tag_prefix: missing for the semver-tag rule (it may be empty)")


def report_patterns(check, at=""):
    for position, scope in enumerate(check.get("scopes", ())):
        for index, pattern in enumerate(scope["reports"]):
            yield "%s.scopes[%d].reports[%d]" % (at, position, index), pattern
    for index, pattern in enumerate(check.get("reports", ())):
        yield "%s.reports[%d]" % (at, index), pattern


def load_project(path=PROJECT):
    """Returns (project, errors). The project is None unless the record is valid."""
    project, errors = load_record(path, "project.schema.json")
    if project is not None and not errors:
        cross_rules(project, errors)
    return (None if errors else project), ["%s: %s" % (path, error) for error in errors]


# ------------------------------------------------------------------ Git facts

def git(args, cwd="."):
    code, out, _ = run(["git"] + args, cwd=cwd)
    return code, out


def describe_tag(name, annotated, version):
    """What one tag at the commit denotes under the recorded version rule."""
    fact = {"name": name, "annotated": annotated, "version": None}
    prefix = version.get("tag_prefix", "")
    rest = name[len(prefix):]
    if version["rule"] == "revision":
        fact["note"] = "denotes no version: the rule is revision"
    elif not annotated:
        fact["note"] = "binds nothing: it is a lightweight tag, and a version tag is annotated"
    elif not name.startswith(prefix):
        fact["note"] = 'binds nothing: it does not start with the recorded prefix "%s"' % prefix
    elif not SEMVER.match(rest):
        fact["note"] = 'binds nothing: "%s" is not a complete SemVer 2.0.0 version' % rest
    else:
        fact["version"] = rest
        fact["note"] = "denotes version %s" % rest
    return fact


def read_subject(revision, mainline, subject, ref, cwd):
    """The subject comes from the trigger and counts only when Git confirms its ref."""
    given = {"subject": subject or None, "ref": ref or None}

    def other(reason):
        return {"kind": "other", "ref": None, "given": given, "reason": reason}

    if not subject:
        return other("no subject was passed to the body")
    if subject not in ("pull-request", "mainline", "tag"):
        return other('"%s" is not a subject' % subject)
    if not ref or not REF.match(ref) or ".." in ref:
        return other("the subject came without a usable ref")
    if subject == "tag" and not ref.startswith("refs/tags/"):
        return other("the ref of a tag subject is not under refs/tags/")
    if subject == "mainline" and ref != "refs/heads/" + mainline:
        return other("the ref is not the recorded mainline refs/heads/%s" % mainline)
    code, target = git(["rev-parse", "--verify", "--quiet", ref + "^{commit}"], cwd)
    if code or target != revision:
        return other("Git does not confirm that %s points at the checked-out commit" % ref)
    return {"kind": subject, "ref": ref, "given": given,
            "reason": "Git confirms that %s points at the checked-out commit" % ref}


def git_facts(project, subject, ref, cwd="."):
    """The commit, its tags, the confirmed subject and the identity of the run."""
    code, revision = git(["rev-parse", "--verify", "--quiet", "HEAD^{commit}"], cwd)
    if code or not revision:
        nothing = "this is not a Git checkout with a commit"
        return {"revision": None, "clean": False, "changed_paths": 0, "tags": [],
                "subject": {"kind": "other", "ref": None, "reason": nothing,
                            "given": {"subject": subject or None, "ref": ref or None}},
                "identity": {"revision": None, "version": None, "note": nothing}}
    changed = git(["status", "--porcelain"], cwd)[1].splitlines()
    listed = git(["for-each-ref", "--points-at", revision, "--format=%(refname:strip=2)%09%(objecttype)",
                  "refs/tags"], cwd)[1]
    tags = [describe_tag(name, kind == "tag", project["version"])
            for name, _, kind in (line.partition("\t") for line in sorted(listed.splitlines()))]
    found = read_subject(revision, project["flow"]["mainline"], subject, ref, cwd)
    version = None
    if project["version"]["rule"] == "revision":
        note = "no version: the rule is revision, and the commit is the identity"
    elif found["kind"] != "tag":
        note = "no version: a version is bound only in a run whose subject is a tag"
    else:
        name = found["ref"][len("refs/tags/"):]
        fact = next((tag for tag in tags if tag["name"] == name), None)
        version = fact["version"] if fact else None
        note = ("bound by the annotated tag %s" % name) if version else (
            "no version: tag %s %s" % (name, fact["note"] if fact else "is not at this commit"))
    return {"revision": revision, "clean": not changed, "changed_paths": len(changed), "tags": tags,
            "subject": found, "identity": {"revision": revision, "version": version, "note": note}}


# -------------------------------------------------------------------- reports

def stamp(path):
    info = os.stat(path)
    return [info.st_mtime_ns, info.st_size, sha256_file(path)]


def inspect(path, strict, link=False):
    """The mode of a path, or None when nothing is there. Another failure is raised when strict."""
    try:
        return (os.lstat(path) if link else os.stat(path)).st_mode
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        if strict:
            raise
        return None


def listing(folder, strict):
    """The names in a directory, and none when it is not there. Another failure is raised when strict."""
    try:
        with os.scandir(folder or ".") as entries:
            return sorted(entry.name for entry in entries)
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError:
        if strict:
            raise
        return []


def select(base, parts, strict):
    """The paths below base that the parts of a pattern select, as a shell would select them."""
    if not parts:
        yield base
        return
    part, rest = parts[0], parts[1:]
    if part == "**":  # no directory, or any number of them; links are not followed
        yield from select(base, rest, strict)
        for name in listing(base, strict):
            child = os.path.join(base, name)
            if name.startswith("."):
                continue
            if stat.S_ISDIR(inspect(child, strict, link=True) or 0):
                yield from select(child, parts, strict)
            elif not rest:  # a pattern that ends in ** selects every file below
                yield child
    elif glob.has_magic(part):
        for name in listing(base, strict):
            if fnmatch.fnmatchcase(name, part) and (part.startswith(".") or not name.startswith(".")):
                yield from select(os.path.join(base, name), rest, strict)
    else:
        yield from select(os.path.join(base, part), rest, strict)


def matches(patterns, strict=False):
    """The files that the patterns select, each once however its path is spelled.

    strict: a directory that cannot be listed or a file that cannot be inspected is an
    error. An observation needs that, to tell a report that is absent from one that it
    could not look for; the verdict reads such a file as absent, which never credits it.
    """
    found = {}
    for pattern in patterns:
        parts = [part for part in pattern.split("/") if part not in ("", ".")]
        for path in select("/" if pattern.startswith("/") else "", parts, strict):
            if stat.S_ISREG(inspect(path, strict) or 0):
                found.setdefault(os.path.realpath(path), os.path.normpath(path))
    return sorted(found.values())


def claims(project, step=None):
    """Who expects which reports: (claimant, patterns) for every scope and check that is on."""
    for check in project["checks"]:
        if check["mode"] == "off" or (step is not None and check["step"] != step):
            continue
        for scope in check.get("scopes", ()):
            yield "scope %s of check %s" % (scope["name"], check["name"]), scope["reports"]
        if check.get("reports"):
            yield "check %s" % check["name"], check["reports"]


def observe_reports(patterns):
    return {os.path.realpath(path): {"path": path, "stamp": stamp(path)} for path in matches(patterns, strict=True)}


def observe(project, step):
    """Rule 2: what a step can be credited with, as it is at this moment."""
    registry = read_json(REGISTRY) or {}
    return {"reports": {claimant: observe_reports(patterns) for claimant, patterns in claims(project, step)},
            "images": {image["name"]: local_image(image_ref(registry, image["name"]), strict=True)
                       for image in project["images"] if image["step"] == step}}


def sides(seen, kind, name):
    """Rule 2: what was observed of one claimant or of one image before its step and after it.

    None unless both observations were made and both speak of it: a step that was not
    observed on both sides is credited with nothing.
    """
    found = []
    for when in ("before", "after"):
        group = seen.get(when) if isinstance(seen, dict) else None
        group = group.get(kind) if isinstance(group, dict) else None
        if not isinstance(group, dict) or name not in group:
            return None
        found.append(group[name])
    return found


def reports_of(claimant, patterns, seen, shared=None):
    """The reports of one claimant, each with what its producing step did to it (rules 2 and 4).

    seen is what was observed before and after that step. Fresh is a file that the step
    wrote and that nothing touched since. A file that was there before the step is stale,
    one that appeared after it is late, and one that the step wrote and that was changed
    or removed afterwards is no evidence of the step any more. Without both observations
    nothing is known of the step, and every file is unobserved. Shared is a fresh file
    that another claimant selects too: what the step did to a file is settled first, so a
    file that two claim is stale, late or replaced like any other.
    """
    both = sides(seen, "reports", claimant)
    if both is not None and not all(isinstance(side, dict) for side in both):
        both = None
    before, after = both or ({}, {})
    wrote = {key: item for key, item in after.items() if item["stamp"] != (before.get(key) or {}).get("stamp")}
    present = {os.path.realpath(path): path for path in matches(patterns)}
    found = []
    for key in set(present) | set(wrote):
        if key not in present:
            found.append({"path": wrote[key]["path"], "sha256": wrote[key]["stamp"][2], "state": "removed",
                          "problem": "was removed after its step ended"})
            continue
        now = stamp(present[key])
        item = {"path": present[key], "sha256": now[2], "state": "fresh"}
        if both is None:
            item.update(state="unobserved", problem="cannot be credited: its step was not observed before and after "
                                                    "it ran")
        elif key in before and key not in wrote:
            item["state"] = "stale"
        elif key not in wrote:
            item.update(state="late", problem="was written after its step ended")
        elif wrote[key]["stamp"] != now:
            item.update(state="replaced", problem="was changed after its step ended")
        elif key in (shared or {}):
            item.update(state="shared", problem="is claimed by " + " and ".join(shared[key]))
        found.append(item)
    return sorted(found, key=lambda item: item["path"])


def count_of(text):
    """A count that a report declares, or None when it is no plain number."""
    return int(text) if text and text.isascii() and text.isdigit() else None


def written_by_pytest(root):
    """Whether this report has the shape that pytest writes: the exact root, and one suite in it.

    pytest names the root and leaves the name of the suite to the project. Its older versions
    (seen up to 8.0) name only the suite. Only the shape is known: what another tool wrote or
    merged into the same shape is read as a report of pytest.
    """
    return root.tag == "testsuites" and len(root) == 1 and (
        root.attrib == {"name": "pytest tests"} or not root.attrib and root[0].get("name") == "pytest")


def contradiction(group, elements, pytest=False):
    """What a suite declares against the cases it shows: the reason it is no evidence, or None.

    A count is a plain number, it is never larger than what the suite shows, and without a
    rerun it is never smaller than the number of cases. Reruns are where the producers differ
    from a plain count: Gradle counts a rerun that it merged into its case and shows it as a
    mark, pytest-rerunfailures lists a rerun again and counts the case once, and Surefire
    declares only the tests of its last rerun beside the marks of the earlier runs.

    pytest counts every subtest as a test and shows them all in the one case that ran them: a
    skipped one as a mark, a passed one not at all. So its count of tests has no upper bound
    where cases are shown, and each mark of a skip was counted for itself. It writes no mark
    of a rerun, so such a mark loosens nothing there.
    """
    declared = {}
    for name in ("tests", "failures", "errors", "skipped"):
        value = group.get(name)
        declared[name] = count_of(value)
        if value is not None and declared[name] is None:
            return "<%s> declares %s as %s, which is no number" % (group.tag, name, " ".join(value.split())[:20])
    marks = [child.tag for element in elements for child in element]
    reruns = 0 if pytest else sum(1 for mark in marks if mark in RERUN_MARKS)
    skips = {}
    for element in elements:
        case = (element.get("classname"), element.get("name"))
        skips[case] = skips.get(case, 0) + len(element.findall("skipped"))
    cases = sum(max(1, count) for count in skips.values()) if pytest else len(skips)
    most = {"tests": len(elements) + reruns,
            "failures and errors": sum(1 for mark in marks if mark in ("failure", "error")) + reruns,
            "skipped": sum(skips.values()) if pytest else
            sum(1 for element in elements if element.find("skipped") is not None)}
    claims = {"tests": declared["tests"] or 0,
              "failures and errors": (declared["failures"] or 0) + (declared["errors"] or 0),
              "skipped": declared["skipped"] or 0}
    for what in ("tests", "failures and errors", "skipped"):
        if claims[what] > most[what] and not (pytest and what == "tests" and elements):
            return "<%s> declares %d %s and shows %d" % (group.tag, claims[what], what, most[what])
    least = min(cases, 1) if reruns else cases
    if declared["tests"] is not None and declared["tests"] < least:
        return "<%s> declares %d tests and shows %d" % (group.tag, declared["tests"], cases)
    return None


def read_junit(path, report=None):
    """The cases of one report in the shape that Surefire, Failsafe, Gradle, pytest and Vitest write.

    Returns ([(case, state)], None) or (None, reason). The shape is one <testsuite>, or
    a <testsuites> with suites directly in it, and cases directly in their suite: a suite
    inside a suite is an unsupported report. A state is passed, failed, skipped or flaky.
    A case that is listed more than once ran more than once: its last run decides, a
    failure is kept when a later listing is only skipped, and a pass after another run is
    flaky (Gradle lists the failed run first; pytest-rerunfailures lists it without a
    failure and counts it out of the suite's tests attribute; Surefire marks the case
    with flakyFailure). In a report of pytest a second listing is taken for a rerun whatever
    the counts say, because a subtest can fill the gap that the rerun left in them. In a report
    of Vitest it is another test with the same name: Vitest never lists a rerun.

    What pytest counts beyond the cases it lists is written to report["unlisted"], the entry
    of this report in the result. It is the difference of two numbers: the report does not
    say what was counted. A case with a skipped subtest reads as skipped, although the test
    around it may have passed: the report does not tell the two apart.
    """
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_REPORT + 1)
    except OSError as problem:
        return None, "cannot be read: %s" % problem.strerror
    if len(data) > MAX_REPORT:
        return None, "larger than %d bytes" % MAX_REPORT
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        return None, "unsupported report: it declares a DTD"
    try:
        root = ET.fromstring(data)
    except Exception as problem:  # a ParseError, or a LookupError for an encoding that Python does not know
        return None, "malformed XML: %s" % problem
    if root.tag not in ("testsuite", "testsuites"):
        return None, "unsupported report: its root element is <%s>" % root.tag
    for parent in root.iter():
        for child in parent:
            inside = "<%s> inside a <%s>" % (child.tag, parent.tag)
            if child.tag == "testsuites" or child.tag == "testsuite" and parent is not root:
                return None, "unsupported report: a " + inside
            if child.tag == "testsuite" and root.tag != "testsuites" or child.tag == "testcase" \
                    and parent.tag != "testsuite":
                return None, "unsupported report: a " + inside
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    listed = [suite.findall("testcase") for suite in suites]
    groups = list(zip(suites, listed))
    pytest = written_by_pytest(root)
    vitest = root.get("name") == "vitest tests"  # the reporter's default, which its suiteName replaces
    if root.tag == "testsuites":
        groups.append((root, [element for elements in listed for element in elements]))
    for group, elements in groups:
        trouble = contradiction(group, elements, pytest)
        if trouble:
            return None, "malformed report: " + trouble
    cases = []
    for suite, elements in zip(suites, listed):
        runs = {}
        for place, element in enumerate(elements):
            marks = {child.tag for child in element}
            state = ("failed" if marks & {"failure", "error"} else "skipped" if "skipped" in marks
                     else "flaky" if marks & RERUN_MARKS else "passed")
            case = (element.get("classname"), element.get("name"))
            name = ".".join(part for part in case if part)
            # Two cases of pytest can read the same once their class and name are joined, and are no rerun.
            runs.setdefault((name, case if pytest else place if vitest else None), []).append(state)
        declared = count_of(suite.get("tests"))
        rerun = pytest or declared is not None and declared < len(elements)
        if report is not None and pytest and declared is not None and declared > len(elements):
            report["unlisted"] = declared - len(elements)
        for (name, _), states in runs.items():
            final = states[-1]
            if final == "passed" and len(states) > 1 and (rerun or set(states[:-1]) & {"failed", "flaky"}):
                final = "flaky"
            elif final == "skipped":
                # A listing that was skipped never hides a run of the same case. Where a second listing
                # is a rerun, an earlier listing without a mark is the run that was repeated and no pass.
                earlier = ("failed", "flaky") if rerun else ("failed", "flaky", "passed")
                final = next((state for state in earlier if state in states), final)
            cases.append((name, final))
    return cases, None


def shared_reports(project):
    """Rule 5: the report files that two claimants select, however each spells the path."""
    files = {}
    for claimant, patterns in claims(project):
        for path in matches(patterns):
            info = os.stat(path)
            paths, claimants = files.setdefault((info.st_dev, info.st_ino), (set(), []))
            paths.add(os.path.realpath(path))
            if claimant not in claimants:
                claimants.append(claimant)
    return {path: claimants for paths, claimants in files.values() if len(claimants) > 1 for path in paths}


def judge_scope(scope, claimant, seen, shared=None):
    """Rule 5: at least one case of the scope ran in a fresh report of its own and none failed."""
    files = reports_of(claimant, scope["reports"], seen, shared)
    count = {"passed": 0, "failed": 0, "skipped": 0, "flaky": 0}
    named = {"failed": [], "flaky": []}
    unusable, others, disputed = [], [], {"failed": [], "flaky": []}
    for item in files:
        if item["state"] in ("replaced", "removed"):  # the step's own evidence did not last until the verdict
            unusable.append("%s %s" % (item["path"], item["problem"]))
        elif item["state"] in ("shared", "late", "unobserved"):
            others.append("%s %s%s" % (item["path"], item["problem"], ", and a report is credited to one scope "
                                       "only" if item["state"] == "shared" else ""))
        if item["state"] == "shared":
            # The step wrote it and nothing touched it since. Its cases are counted for no scope, and one
            # that did not pass is still a case that did not pass.
            cases, problem = read_junit(item["path"])
            if problem:
                unusable.append("%s %s, and it cannot be read: %s" % (item["path"], item["problem"], problem))
            for name, state in cases or ():
                if state in disputed:
                    disputed[state].append("%s in %s" % (name, item["path"]))
        if item["state"] != "fresh":
            continue
        cases, problem = read_junit(item["path"], item)
        if problem:
            item["state"], item["problem"] = "unreadable", problem
            unusable.append("%s: %s" % (item["path"], problem))
            continue
        for name, state in cases:
            count[state] += 1
            if state in named:
                named[state].append(name)
    fresh = [item for item in files if item["state"] == "fresh"]
    executed = count["passed"] + count["failed"] + count["flaky"]
    if count["failed"] or disputed["failed"]:
        outcome = "failed"
        reasons = ["%d failed: %s" % (count["failed"], ", ".join(named["failed"][:5]))] if count["failed"] else []
        if disputed["failed"]:
            reasons.append("failed in a report that another scope claims too: %s" % ", ".join(disputed["failed"][:5]))
    elif count["flaky"] or disputed["flaky"]:
        outcome, reasons = "flaky", ["failed and then passed on a rerun: %s"
                                     % ", ".join((named["flaky"] + disputed["flaky"])[:5])]
    elif unusable:
        outcome, reasons = "missing", unusable
    elif not files:
        outcome, reasons = "missing", ["no report matches %s" % ", ".join(scope["reports"])]
    elif not fresh:
        outcome, reasons = "missing", others or ["stale: each report existed before its step ran, and the step "
                                                 "did not rewrite it"]
    elif not executed:
        outcome, reasons = "missing", ["every case was skipped" if count["skipped"] else "no test case ran"]
    else:
        outcome, reasons = "established", []
    return {"name": scope["name"], "outcome": outcome, "reasons": reasons, "reports": files,
            "cases": {"executed": executed, "failed": count["failed"], "skipped": count["skipped"],
                      "flaky": count["flaky"]},
            "failed_cases": named["failed"][:20], "flaky_cases": named["flaky"][:20]}


class Unsupported(ValueError):
    """Evidence that is not what it has to be. The text is the reason, and the result is missing."""


def objects(value, what):
    """A list of JSON objects, which may be absent."""
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise Unsupported("its %s is not a list of objects" % what)
    return value


def sbom_format(document):
    if isinstance(document, dict) and document.get("bomFormat") == "CycloneDX":
        return "cyclonedx"
    if isinstance(document, dict) and "spdxVersion" in document:
        return "spdx"
    return None


def sbom_subjects(document):
    """The format of an SBOM and its subjects: for each thing it describes, the image digests it gives.

    (None, []) is a document in no supported format. The supported ones are SPDX 2 and
    CycloneDX 1 as JSON documents; a statement that wraps one, such as an in-toto
    attestation, is not read. Every subject that the document declares is counted, in
    either direction of the relationship, and a document that cannot be read as its
    format says raises Unsupported.
    """
    kind, described = sbom_format(document), []
    if kind == "cyclonedx":
        if not re.fullmatch(r"1\.[0-9]+", str(document.get("specVersion"))):
            raise Unsupported("its specVersion is not a version of CycloneDX 1")
        metadata = document.get("metadata")
        component = metadata.get("component") if isinstance(metadata, dict) else None
        if not isinstance(component, dict):
            raise Unsupported("it names no component as its subject")
        described = [[component.get("version"), component.get("bom-ref"), component.get("purl")]
                     + [item.get("content") for item in objects(component.get("hashes"), "hashes")]]
    elif kind == "spdx":
        if not re.fullmatch(r"SPDX-2\.[0-9]+", str(document.get("spdxVersion"))):
            raise Unsupported("its spdxVersion is not a version of SPDX 2")
        if document.get("SPDXID") != "SPDXRef-DOCUMENT":
            raise Unsupported("its SPDXID is not SPDXRef-DOCUMENT")
        roots = document.get("documentDescribes") or []
        if not isinstance(roots, list):
            raise Unsupported("its documentDescribes is not a list")
        roots = list(roots)
        for relation in objects(document.get("relationships"), "relationships"):
            ends = [relation.get(key) for key in ("spdxElementId", "relationshipType", "relatedSpdxElement")]
            if not all(isinstance(end, str) for end in ends):
                raise Unsupported("one of its relationships does not name two elements and a type")
            kind_of = ends[1].upper().replace("-", "_")
            if (ends[0], kind_of) == ("SPDXRef-DOCUMENT", "DESCRIBES"):
                roots.append(ends[2])
            elif (kind_of, ends[2]) == ("DESCRIBED_BY", "SPDXRef-DOCUMENT"):
                roots.append(ends[0])
        packages = {}
        for package in objects(document.get("packages"), "packages"):
            if not isinstance(package.get("SPDXID"), str) or package["SPDXID"] in packages:
                raise Unsupported("its packages do not each have an SPDXID of their own")
            packages[package["SPDXID"]] = package
        for root in dict.fromkeys(str(root) for root in roots):
            if root not in packages:
                raise Unsupported("it describes %s, which is no package of the document" % root)
            package = packages[root]
            described.append(
                [package.get("versionInfo")]
                + [item.get("checksumValue") for item in objects(package.get("checksums"), "checksums")]
                + [item.get("referenceLocator") for item in objects(package.get("externalRefs"), "externalRefs")])
    else:
        return None, []
    subjects = []
    for texts in described:
        found = []
        for text in texts:
            for digest in HEX64.findall(text if isinstance(text, str) else ""):
                if "sha256:" + digest not in found:
                    found.append("sha256:" + digest)
        subjects.append(found)
    return kind, subjects


def judge_sbom(check, seen, manifest, shared=None):
    """Rule 8: the SBOM is fresh, describes one thing, and that is the runnable manifest of its image."""
    files = reports_of("check " + check["name"], check["reports"], seen, shared)
    extra = {"image": check["image"], "scope": check["scope"], "reports": files, "subject": None}
    fresh = [item for item in files if item["state"] == "fresh"]
    if len(files) != 1 or not fresh:  # one report of its own: a second file, or one that did not last, is no SBOM
        reasons = ["%s %s" % (item["path"], item["problem"]) for item in files if "problem" in item]
        if len(files) > 1:
            reasons.append("%d files were found for %s, and an SBOM check has one report"
                           % (len(files), check["reports"][0]))
        return "missing", reasons or ["no fresh SBOM at %s" % check["reports"][0]], extra
    try:
        kind, subjects = sbom_subjects(read_json(fresh[0]["path"]))
    except Unsupported as problem:
        fresh[0]["state"], fresh[0]["problem"] = "unreadable", str(problem)
        return "missing", ["%s is no SBOM that can be read: %s" % (fresh[0]["path"], problem)], extra
    names = [digest for found in subjects for digest in found]
    extra["format"], extra["names"] = kind, names[:5]
    if kind is None:
        return "missing", ["%s is neither an SPDX nor a CycloneDX document" % fresh[0]["path"]], extra
    if not manifest:
        return "missing", ["no runnable manifest of image %s was resolved to compare the subject with"
                           % check["image"]], extra
    if len(subjects) > 1:
        return "missing", ["it names %d subjects, and an SBOM here describes the one image %s"
                           % (len(subjects), check["image"])], extra
    if subjects and len(subjects[0]) > 1:
        return "missing", ["its subject names %d image digests (%s), and it has to name the one manifest that runs"
                           % (len(subjects[0]), ", ".join(names[:5]))], extra
    if not subjects or manifest not in subjects[0]:
        return "missing", ["its subject is %s and not the runnable manifest %s"
                           % (", ".join(names[:5]) or "no image digest", manifest)], extra
    extra["subject"] = manifest
    return "established", [], extra


# --------------------------------------------------------------------- Docker

def docker(args, timeout=900):
    return run(["docker"] + args, timeout=timeout)


def http_get(url, accept=None):
    request = urllib.request.Request(url, headers={"Accept": accept} if accept else {})
    try:
        with OPENER.open(request, timeout=5) as answer:
            return answer.status, answer.read(4 << 20)
    except urllib.error.HTTPError as problem:
        return problem.code, problem.read(1 << 16)
    except (OSError, http.client.HTTPException):
        return None, b""


def start_container(kind, inner, image, options=(), command=()):
    """Start a detached container with one port published on a loopback port chosen here.

    Docker Desktop forwards a port that Docker picks only to the host, so its own daemon
    cannot push to it; a port named in the command is reachable from both sides.
    Returns (name, port, "") or (None, None, reason).
    """
    for _ in range(3):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        name = "esz-%s-%s" % (kind, secrets.token_hex(6))
        code, _, err = docker(["run", "--detach", "--name", name, "--label", "esz.disposable=" + kind,
                               "--publish", "127.0.0.1:%d:%d" % (port, inner)] + list(options) + [image]
                              + list(command))
        if not code:
            return name, port, ""
        docker(["rm", "--force", "--volumes", name])
        if "already" not in err:  # anything but a port that was taken meanwhile
            break
    return None, None, last_line(err)


def image_dir(name):
    return "%s/%s" % (IMAGES, name)


def save_image(state):
    write_json(image_dir(state["name"]) + "/state.json", state)


def image_error(state, text):
    say("image %s: %s" % (state["name"], text))
    state.setdefault("errors", []).append(text)
    save_image(state)
    return 1


def publish(folder, values):
    """The few values the shell needs, one small file each, beside the JSON state."""
    os.makedirs(folder, exist_ok=True)
    for name, value in values.items():
        with open("%s/%s" % (folder, name), "w", encoding="utf-8") as handle:
            handle.write(str(value) + "\n")


def image_ref(registry, name):
    """The name that belongs to this run for one image of the record, once the registry runs."""
    if registry.get("registry") and registry.get("tag"):
        return "%s/%s:%s" % (registry["registry"], name, registry["tag"])
    return None


def local_image(ref, strict=False):
    """The identifier of the image that the local daemon holds under that name, or None.

    strict: a daemon that does not say whether the image exists is an error and no absence.
    """
    code, found, err = docker(["image", "inspect", "--format", "{{.Id}}", ref]) if ref else (1, "", "no such image")
    if code == 0 and found:
        return found
    if strict and "no such image" not in err.lower():
        raise RuntimeError("the daemon did not say whether the image %s exists: %s" % (ref, last_line(err)))
    return None


def selected(name):
    """The record's image of that name with its state, as (image, state, 0), or (None, None, status).

    The body selects an image by its name for every push, resolution and probe. A name the
    record does not have is a problem of the run: the body and the record disagree.
    """
    project, errors = load_project(BEGUN)
    if project is None:
        return None, None, 2
    for image in project["images"]:
        if image["name"] == name:
            return image, read_json(image_dir(name) + "/state.json") or {"name": name, "errors": []}, 0
    problem('ci/verify named the image "%s", and %s has no image of that name' % (name, PROJECT))
    return None, None, 2


def probe_of(smoke):
    """The request and the expected answer of a smoke test, as the record declares them."""
    return ("GET :%d%s" % (smoke["port"], smoke["path"]),
            "%d%s" % (smoke["status"], ' with the text "%s"' % smoke["contains"] if "contains" in smoke else ""))


def daemon_platform():
    """The platform of the Docker daemon that builds and runs the images, as os/architecture."""
    system, _, arch = docker(["version", "--format", "{{.Server.Os}}/{{.Server.Arch}}"])[1].partition("/")
    return "%s/%s" % (system, ARCH.get(arch, arch))


def cmd_registry():
    """Start the registry of this run and give every image of the record a name that belongs to it."""
    project, errors = load_project(BEGUN)
    if project is None:
        return 2
    state = {"errors": []}

    def failed(text):
        say(text)
        state["errors"].append(text)
        write_json(REGISTRY, state)
        return 1

    name, port, trouble = start_container("registry", 5000, REGISTRY_IMAGE)
    if name is None:
        return failed("the disposable registry did not start: " + trouble)
    state["container"] = name
    write_json(REGISTRY, state)
    registry = "127.0.0.1:%d" % port
    deadline = time.monotonic() + 30
    while http_get("http://%s/v2/" % registry)[0] != 200:
        if time.monotonic() > deadline:
            return failed("the disposable registry did not answer at " + registry)
        time.sleep(0.3)
    revision = git(["rev-parse", "--verify", "--quiet", "HEAD^{commit}"])[1]
    state.update(registry=registry, tag="esz-" + (revision[:12] or "worktree"), platform=daemon_platform())
    write_json(REGISTRY, state)
    for image in project["images"]:
        ref = image_ref(state, image["name"])
        mine = {"name": image["name"], "repository": image["name"], "registry": registry, "ref": ref, "errors": []}
        if local_image(ref):
            # Rule 7: an image that existed before the run is no output of it.
            docker(["image", "rm", "--force", ref])
            mine["removed_before_the_build"] = True
            if local_image(ref):
                mine["blocked"] = "an image named %s existed before the run and could not be removed" % ref
                mine["errors"].append(mine["blocked"])
        save_image(mine)
    publish(OUT + "/registry", {"container": name, "address": registry, "tag": state["tag"],
                                "platform": state["platform"]})
    return 0


def cmd_push(name):
    image, state, status = selected(name)
    if image is None:
        return status
    if not state.get("ref"):
        return image_error(state, "nothing was pushed: the disposable registry did not start")
    if state.get("blocked"):
        return image_error(state, "nothing was pushed: " + state["blocked"])
    local = local_image(state["ref"])
    if not local:
        return image_error(state, "nothing was pushed: the build left no local image named %s" % state["ref"])
    code, out, err = docker(["push", state["ref"]])
    if code:
        return image_error(state, "docker push failed: " + last_line(err or out))
    prefix = "%s/%s@" % (state["registry"], state["repository"])
    listed = docker(["image", "inspect", "--format", "{{json .RepoDigests}}", state["ref"]])[1]
    try:
        found = [item[len(prefix):] for item in json.loads(listed) if item.startswith(prefix)]
    except (ValueError, TypeError):
        found = []
    if len(found) != 1:
        found = re.findall(r"digest: (sha256:[0-9a-f]{64})", out)[-1:]
    if len(found) != 1:
        return image_error(state, "the daemon did not report the digest it pushed")
    state.update(local_id=local, pushed=found[0], pushed_by="esz_image_push")
    save_image(state)
    return 0


def fetch_manifest(state, digest):
    """One manifest of this image from the registry of this run, verified against its digest."""
    url = "http://%s/v2/%s/manifests/%s" % (state["registry"], state["repository"], digest)
    status, body = http_get(url, ", ".join(INDEXES + MANIFESTS))
    if status != 200:
        return None, "the registry of this run did not return %s (%s)" % (digest, status or "no answer")
    if "sha256:" + hashlib.sha256(body).hexdigest() != digest:
        return None, "the registry of this run returned other bytes for " + digest
    try:
        document = json.loads(body)
    except ValueError:
        document = None
    if not isinstance(document, dict):
        return None, "%s is not a manifest" % digest
    return document, ""


CONFIGS = ("application/vnd.oci.image.config.v1+json", "application/vnd.docker.container.image.v1+json")


def descriptor(value):
    return (isinstance(value, dict) and isinstance(value.get("mediaType"), str)
            and isinstance(value.get("digest"), str) and bool(DIGEST.match(value["digest"]))
            and type(value.get("size")) is int and value["size"] >= 0)


def index_entries(document):
    """The entries of an image index, or None when the document is no index that can be read."""
    entries = document.get("manifests")
    if document.get("schemaVersion") != 2 or document.get("mediaType", INDEXES[0]) not in INDEXES \
            or not isinstance(entries, list):
        return None
    for item in entries:
        if not descriptor(item) or not isinstance(item.get("platform", {}), dict) \
                or not isinstance(item.get("annotations", {}), dict):
            return None
    return entries


def image_manifest(document):
    """Whether a document is the manifest of an image: a configuration of an image and its layers."""
    layers = document.get("layers")
    return (document.get("schemaVersion") == 2 and "manifests" not in document
            and document.get("mediaType", MANIFESTS[0]) in MANIFESTS
            and descriptor(document.get("config")) and document["config"]["mediaType"] in CONFIGS
            and isinstance(layers, list) and bool(layers) and all(descriptor(layer) for layer in layers))


def cmd_digest(name):
    """Rule 7: fetch what was pushed by its digest and find the manifest that runs here."""
    image, state, status = selected(name)
    if image is None:
        return status
    state.update(index=None, manifest=None)  # nothing of an earlier resolution survives a new one
    if os.path.exists(image_dir(name) + "/manifest"):
        os.remove(image_dir(name) + "/manifest")
    digest = state.get("pushed")
    if not state.get("registry"):
        return image_error(state, "no digest: the disposable registry did not start")
    if not digest or not DIGEST.match(digest):
        return image_error(state, "no digest: nothing was pushed in this run")
    document, trouble = fetch_manifest(state, digest)
    if document is None:
        return image_error(state, trouble)
    state["media_type"] = document.get("mediaType") if isinstance(document.get("mediaType"), str) else None
    if "manifests" in document:
        platform, entries = daemon_platform(), index_entries(document)
        state.update(index=digest, platform=platform)
        if entries is None:
            return image_error(state, "%s is no image index that can be read" % digest)
        runnable = [item["digest"] for item in entries
                    if "%s/%s" % (item.get("platform", {}).get("os"),
                                  item.get("platform", {}).get("architecture")) == platform
                    and item.get("annotations", {}).get("vnd.docker.reference.type") != "attestation-manifest"]
        if len(runnable) != 1:
            return image_error(state, "the index %s has %d manifests that run on %s"
                               % (digest, len(runnable), platform))
        document, trouble = fetch_manifest(state, runnable[0])
        if document is None or "manifests" in document:
            return image_error(state, "the manifest of the index %s that runs on %s was not resolved: %s"
                               % (digest, platform, trouble or "it is another index"))
        digest = runnable[0]
    if not image_manifest(document):
        return image_error(state, "%s is no manifest of an image: it needs the configuration of an image and its "
                                  "layers" % digest)
    state["manifest"] = digest
    save_image(state)
    publish(image_dir(name), {"manifest": state["manifest"]})
    return 0


def cmd_smoke(name):
    """Rule 7: the declared probe is answered by the resolved digest of this image and by nothing else."""
    image, state, status = selected(name)
    if image is None:
        return status
    smoke, manifest = image["smoke"], state.get("manifest")
    request, wanted = probe_of(smoke)
    record = {"image": name, "digest": manifest, "request": request, "expects": wanted, "passed": False}
    state["smoke"] = record
    state.pop("smoke_ref", None)
    if not manifest:
        record["reason"] = "not run: no runnable manifest was resolved"
        save_image(state)
        return 1
    target = "%s/%s@%s" % (state["registry"], state["repository"], manifest)
    code, _, err = docker(["pull", "--quiet", target])
    if code:
        record["reason"] = "not run: the registry of this run did not serve %s: %s" % (manifest, last_line(err))
        save_image(state)
        return 1
    state["smoke_ref"] = target
    options = [part for item in smoke.get("env", ()) for part in ("--env", item)]
    container, port, trouble = start_container("smoke", smoke["port"], target, options, smoke.get("command", ()))
    try:
        if container is None:
            record["reason"] = "the container did not start: " + trouble
        else:
            url = "http://127.0.0.1:%d%s" % (port, smoke["path"])
            started, attempts, stopped = time.monotonic(), 0, False
            while True:
                attempts += 1
                status, body = http_get(url)
                text = body.decode("utf-8", "replace")
                record["passed"] = status == smoke["status"] and smoke.get("contains", "") in text
                stopped = docker(["inspect", "--format", "{{.State.Running}}", container])[1] != "true"
                if record["passed"] or stopped or time.monotonic() - started > smoke.get("timeout_seconds", 60):
                    break
                time.sleep(1)
            record.update(status=status, attempts=attempts, seconds=round(time.monotonic() - started),
                          body_sha256=hashlib.sha256(body).hexdigest(), body_start=text[:200])
            if record["passed"]:
                record["reason"] = "%s answered %s from %s" % (request, wanted, manifest)
            else:
                record["reason"] = "%s answered %s%s; expected %s" % (
                    request, status or "nothing", " and the container stopped" if stopped else "", wanted)
    finally:
        if container:
            code, out, err = docker(["logs", "--tail", "200", container])
            with open(image_dir(name) + "/smoke.log", "w", encoding="utf-8") as handle:
                handle.write(out + "\n" + err + "\n")
            docker(["rm", "--force", "--volumes", container])
    save_image(state)
    return 0 if record["passed"] else 1


def clean_up():
    """Remove the disposable registry and the names this run gave to its images."""
    registry = read_json(REGISTRY) or {}
    if registry.get("container"):  # with the anonymous volume in which the registry kept the images
        docker(["rm", "--force", "--volumes", registry["container"]])
    for path in sorted(glob.glob(IMAGES + "/*/state.json")):
        state = read_json(path) or {}
        for name in (state.get("ref"), state.get("smoke_ref")):
            if name:
                docker(["image", "rm", name])


# ---------------------------------------------------------------- the verdict

def read_steps(project):
    """What ci/verify ran, in order, each compared with the accepted command (rule 11)."""
    accepted = {step["name"]: step["command"] for step in project["steps"]}
    steps = {}
    for name in read_text(OUT + "/steps/order").split():
        folder = "%s/steps/%s/" % (OUT, name)
        status = read_text(folder + "exit").strip()
        times = [read_text(folder + mark).strip() for mark in ("started", "finished")]
        step = {"name": name, "command": read_text(folder + "command"),
                "exit": int(status) if status.isdigit() else None,
                "seconds": int(times[1]) - int(times[0]) if all(t.isdigit() for t in times) else None}
        if name not in accepted:
            step["state"] = "unrecorded"
        elif accepted[name].strip() != step["command"].strip():
            step["state"], step["accepted_command"] = "changed", accepted[name]
        else:
            step["state"] = "as recorded"
        steps[name] = step
    return steps


def judge_check(check, steps, observed, manifests=None, shared=None):
    step, seen = steps.get(check["step"]), (observed or {}).get(check["step"])
    result = {"name": check["name"], "kind": check["kind"], "mode": check["mode"], "step": check["step"]}
    outcomes, reasons = [], []
    if step is None:
        outcomes.append("missing")
        reasons.append('step "%s" did not run' % check["step"])
    else:
        if step["exit"] != 0:  # rule 3: the exit status counts, whatever the report says
            outcomes.append("failed")
            reasons.append('step "%s" exited %s' % (step["name"], "without a status" if step["exit"] is None
                                                    else step["exit"]))
        if step["state"] != "as recorded":
            outcomes.append("changed")
            reasons.append('step "%s" ran a command that differs from the accepted one' % step["name"])
    if check["kind"] == "test":
        result["scopes"] = [judge_scope(scope, "scope %s of check %s" % (scope["name"], check["name"]), seen, shared)
                            for scope in check["scopes"]]
        for scope in result["scopes"]:
            outcomes.append(scope["outcome"])
            reasons += ["scope %s: %s" % (scope["name"], reason) for reason in scope["reasons"]]
    elif check["kind"] == "sbom":
        outcome, why, extra = judge_sbom(check, seen, (manifests or {}).get(check["image"]), shared)
        outcomes.append(outcome)
        reasons += why
        result.update(extra)
    else:
        result["reports"] = reports_of("check " + check["name"], check.get("reports", ()), seen, shared)
        for item in result["reports"]:
            if item["state"] in ("replaced", "removed", "unobserved"):
                outcomes.append("missing")
                reasons.append("%s %s" % (item["path"], item["problem"]))
        for pattern in check.get("reports", ()):
            wanted = {os.path.realpath(path) for path in matches([pattern])}
            if not any(item["state"] == "fresh" and os.path.realpath(item["path"]) in wanted
                       for item in result["reports"]):
                outcomes.append("missing")
                reasons.append('step "%s" wrote no report that matches %s' % (check["step"], pattern))
    result["outcome"] = min(outcomes + ["established"], key=WORST_FIRST.index)
    result["reasons"] = reasons
    return result


def judge_image(image, steps, registry, state, seen=None):
    """Rule 7: the three results of one image, from what was observed for that image and for no other.

    seen is what was observed before and after the producing step: the image counts as
    built by that step only when the step left it and it is the one that was pushed.
    """
    name, errors = image["name"], list(registry.get("errors") or [])
    if state and (state.get("name") != name or state.get("repository") != name
                  or state.get("registry") != registry.get("registry")):
        errors.append("the state under %s was not written for this image in this run, and is not read"
                      % image_dir(name))
        state = {}
    errors += state.get("errors") or []
    step, manifest, smoke = steps.get(image["step"]), state.get("manifest"), state.get("smoke") or {}
    both = sides(seen, "images", name)
    was, left = both or (None, None)
    if step is None:
        built = (False, 'step "%s" did not run' % image["step"])
    elif step["state"] != "as recorded":
        built = (False, 'step "%s" ran a command that differs from the accepted one' % image["step"])
    elif step["exit"] != 0:
        built = (False, 'step "%s" exited %s' % (image["step"], step["exit"]))
    elif not state.get("pushed"):
        built = (False, 'step "%s" exited 0, and no image named %s came out of it into the registry of this run%s'
                 % (image["step"], name, ": " + errors[0] if errors else ""))
    elif both is None:
        built = (False, 'step "%s" was not observed before and after it ran, so no image named %s is credited to it'
                 % (image["step"], name))
    elif not left or left == was:
        built = (False, 'step "%s" exited 0 and left no new image named %s: what was pushed under that name did '
                        'not come out of this step' % (image["step"], name))
    elif state.get("local_id") != left:
        built = (False, 'the image that was pushed as %s is not the one that step "%s" left' % (name, image["step"]))
    else:
        built = (True, 'step "%s" ran the accepted command in this checkout, exited 0 and left the image that %s '
                       'pushed as %s' % (image["step"], state.get("pushed_by", "the run"), state["pushed"]))
    resolved = (bool(manifest), "the registry of this run returned %s" % manifest if manifest
                else (errors[0] if errors else "no digest was resolved"))
    request, wanted = probe_of(image["smoke"])
    bound = (smoke.get("image") == name and smoke.get("digest") == manifest and smoke.get("request") == request
             and smoke.get("expects") == wanted
             and state.get("smoke_ref") == "%s/%s@%s" % (registry.get("registry"), name, manifest))
    if smoke.get("passed") is True and not bound:
        probed = (False, "the recorded probe was not made for this image, this digest and the accepted smoke test")
    else:
        probed = (bool(manifest) and smoke.get("passed") is True, smoke.get("reason") or "the smoke test did not run")
    results = {key: {"established": ok, "reason": reason} for key, (ok, reason) in
               (("built_from_checkout", built), ("digest_resolved", resolved), ("smoke_passed", probed))}
    return {"name": name, "path": image["path"], "builder": image["builder"], "step": image["step"],
            "repository": state.get("repository"), "pushed": state.get("pushed"), "index": state.get("index"),
            "manifest": manifest, "platform": state.get("platform"), "smoke": smoke, "errors": errors,
            "results": results}


def judge_images(project, steps, observed=None):
    """Rule 7 for the whole record: every image it names is judged, whether or not the run reached it."""
    registry = read_json(REGISTRY) or {}
    images = [judge_image(image, steps, registry, read_json(image_dir(image["name"]) + "/state.json") or {},
                          (observed or {}).get(image["step"])) for image in project["images"]]
    for item in images:
        same = [other["name"] for other in images if other is not item and item["manifest"]
                and other["manifest"] == item["manifest"]]
        if same:  # a deliberate limit of this version of the contract
            item["results"]["built_from_checkout"] = {
                "established": False,
                "reason": "its runnable manifest is also that of image %s: one image under two names"
                          % ", ".join(same)}
    return images


def baseline():
    """Rule 11: what differs from the acceptance baseline. A disclosure, never a failure."""
    accepted, errors = load_record(ACCEPTED, "accepted.schema.json")
    if accepted is None or errors:
        state = "absent" if not os.path.exists(ACCEPTED) else "invalid"
        return {"state": state, "changed": [], "problems": errors if state == "invalid" else []}
    changed = []
    for group in ("generated", "inputs"):
        for path, digest in sorted(accepted[group].items()):
            if not os.path.isfile(path):
                changed.append({"path": path, "group": group, "state": "missing"})
            elif sha256_file(path) != digest:
                changed.append({"path": path, "group": group, "state": "changed"})
    return {"state": "present", "changed": changed, "problems": []}


def keep_reports(checks):
    """Copy the fresh reports into ci-out/, so that one directory holds the evidence."""
    for check in checks:
        for item in [i for scope in check.get("scopes", ()) for i in scope["reports"]] + check.get("reports", []):
            if item["state"] not in ("fresh", "shared", "unreadable") or item["path"].startswith(OUT + "/"):
                continue
            item["kept"] = "%s/reports/%s/%s" % (OUT, check["name"], item["path"].replace("/", "__"))
            os.makedirs(os.path.dirname(item["kept"]), exist_ok=True)
            shutil.copyfile(item["path"], item["kept"])


def judge(project, problems, source=PROJECT):
    begin, changed = read_json(OUT + "/begin.json"), False
    facts = git_facts(project, os.environ.get("ESZ_SUBJECT", ""), os.environ.get("ESZ_REF", ""))
    if facts["revision"] is None:
        problems.append("no Git revision: the identity of the run is not established")
    if begin is None:
        problems.append("the run did not begin: there is no %s/begin.json" % OUT)
        begin = {}
    else:
        if begin["revision"] != facts["revision"]:
            problems.append("the checked-out commit changed during the run")
        # Rule 11: the record is fixed for a run. The run is judged by the record it began with.
        changed = not os.path.isfile(PROJECT) or begin.get("record") != sha256_file(PROJECT)
        if changed:
            problems.append("%s changed during the run" % PROJECT)
        facts["clean"], facts["changed_paths"] = begin["clean"], begin["changed_paths"]
    steps = read_steps(project)
    observed = {name: {when: read_json("%s/steps/%s/%s.json" % (OUT, name, when)) for when in ("before", "after")}
                for name in steps}
    images = judge_images(project, steps, observed)
    named = {image["name"] for image in project["images"]}
    for folder in sorted(glob.glob(IMAGES + "/*/")):
        if os.path.basename(folder.rstrip("/")) not in named:
            problems.append("%s holds observations of an image that the record does not name" % folder.rstrip("/"))
    manifests, shared = {item["name"]: item["manifest"] for item in images}, shared_reports(project)
    checks, declined, used, unused = [], [], {image["step"] for image in project["images"]}, set()
    for check in project["checks"]:
        if check["mode"] != "off":
            used.add(check["step"])
            try:
                checks.append(judge_check(check, steps, observed, manifests, shared))
            except Exception as error:  # evidence that cannot be read is a missing result of this check alone
                checks.append({"name": check["name"], "kind": check["kind"], "mode": check["mode"],
                               "step": check["step"], "outcome": "missing",
                               "reasons": ["its evidence could not be read: %s: %s" % (type(error).__name__, error)]})
            continue
        item = {"item": check["name"], "kind": check["kind"], "reason": check.get("reason", "declined")}
        if check.get("step"):
            unused.add(check["step"])
            item["step"] = check["step"]
        declined.append(item)
    for item in declined:
        if item.get("step") in steps:  # rule 2: it ran, and its result is not read
            item["ran"] = "shared" if item["step"] in used else "alone"
    declined += [dict(item) for item in project["declined"]]
    notes = []
    for step in steps.values():
        if step["state"] == "unrecorded":
            notes.append('step "%s" ran and is not in the record' % step["name"])
        elif step["state"] == "changed":
            notes.append('step "%s" ran a command that differs from the accepted one' % step["name"])
        if step["name"] in unused - used:
            notes.append('step "%s" ran although every check it produces is declined' % step["name"])
    for step in project["steps"]:
        if step["name"] not in steps and step["name"] not in unused - used:
            notes.append('step "%s" is in the record and did not run' % step["name"])
    if changed:  # rule 11: a run that ends with another record establishes nothing
        why = "%s changed during the run, and such a run establishes nothing" % PROJECT
        for check in checks:
            for claim in [check] + check.get("scopes", []):
                if claim["outcome"] == "established":
                    claim["outcome"], claim["reasons"] = "changed", [why]
            if check.get("subject"):
                check["subject"] = None
        for image in images:
            for item in image["results"].values():
                if item["established"]:
                    item.update(established=False, reason=why)
    keep_reports(checks)
    failed = ["check %s: %s (%s)" % (check["name"], check["outcome"], "; ".join(check["reasons"]))
              for check in checks if check["mode"] == "mandatory" and check["outcome"] != "established"]
    failed += ["image %s, %s: %s" % (image["name"], key.replace("_", " "), item["reason"])
               for image in images for key, item in image["results"].items() if not item["established"]]
    failed += problems
    advisory = ["check %s: %s (%s)" % (check["name"], check["outcome"], "; ".join(check["reasons"]))
                for check in checks if check["mode"] == "advisory" and check["outcome"] != "established"]
    return {
        "schema": "esz.result/1", "checker": VERSION, "written": now(),
        "record": {"valid": True, "errors": [], "sha256": sha256_file(source), "changed": changed},
        "revision": facts["revision"], "clean": facts["clean"], "changed_paths": facts["changed_paths"],
        "subject": facts["subject"], "tags": facts["tags"], "identity": facts["identity"],
        "steps": list(steps.values()), "checks": checks, "declined": declined, "images": images,
        "out_of_scope": [dict(item) for item in project.get("out_of_scope", ())],
        "baseline": baseline(), "notes": notes,
        "verdict": {"established": not failed, "exit": 1 if failed else 0, "not_established": failed,
                    "advisory": advisory},
    }


# ------------------------------------------------------------------- the card

def md(value):
    """A value from the record or from a report, made safe for one line of Markdown."""
    text = " ".join(str(value).split()).replace("`", "'").replace("<", "&lt;")
    return text if len(text) <= 300 else text[:297] + "..."


def scope_facts(scope):
    """What the card says of the cases of one scope. The surplus of each report is added up: a report
    that counts less than it lists, because of reruns, takes nothing off the others."""
    cases, unlisted = scope["cases"], sum(item.get("unlisted", 0) for item in scope["reports"])
    return "%s: %d ran, %d failed, %d skipped%s" % (
        scope["name"], cases["executed"], cases["failed"], cases["skipped"],
        ", and %d more counted than listed by pytest, as with subtests (surplus per report, added up)" % unlisted
        if unlisted else "")


# ------------------------------------------------- the first part of the card

HOW = {"failed": "failed", "flaky": "passed only on a rerun", "changed": "did not run as accepted",
       "missing": "could not be established"}


def fenced(lines):
    """A block of commands to copy, unchanged, with a fence that no line of it can close."""
    text = "\n".join(lines)
    fence = "`" * max([3] + [len(run) + 1 for run in re.findall("`+", text)])
    return ["", fence + "sh"] + text.split("\n") + [fence]


def exact(text):
    """The text as it is, in a code span that no character of it can close. What a line cannot show, such as
    a line break or two spaces, is shown as a JSON string, and the words say so."""
    plain = text == " ".join(text.split()) and text.isprintable()
    shown = text if plain else json.dumps(text)
    fence = "`" * max([1] + [len(run) + 1 for run in re.findall("`+", shown)])
    pad = " " if "`" in (shown[:1], shown[-1:]) else ""
    return ("" if plain else "(as a JSON string) ") + fence + pad + shown + pad + fence


def names_of(items, most=5):
    """Names or paths in one line, and how many were left out."""
    more = len(items) - most
    return ", ".join(exact(item if len(item) <= 300 else item[:297] + "...") for item in items[:most]) \
        + (" and %d more" % more if more > 0 else "")


def finding(state, title, expected, observed, evidence=(), again=(), mandatory=True):
    """One thing that is not established. Its texts are Markdown: what comes from outside went through md."""
    return {"state": state, "title": title, "expected": expected, "observed": observed,
            "evidence": list(evidence), "again": list(again), "mandatory": mandatory}


def check_finding(check, seen, steps, commands):
    """What one check that is not established was to show, and what the run saw."""
    name = check["step"]
    expected, observed = 'step "%s" exits 0' % name, [md(reason) for reason in seen["reasons"]]
    evidence = ["%s/steps/%s/log.txt" % (OUT, name)] if name in steps else []
    reports = seen.get("reports", [])
    if check["kind"] == "test":
        expected += ", and in %s at least one test runs and none fails" % names_of([s["name"] for s in check["scopes"]])
        observed = [reason for reason in observed if not reason.startswith("scope ")]
        for scope in seen.get("scopes", ()):
            if scope["outcome"] == "established":
                continue
            reports = reports + scope["reports"]
            reasons = scope["reasons"]
            if scope["failed_cases"]:  # the first reason holds the same names in one long line
                observed.append("%s: %s" % (scope_facts(scope), names_of(scope["failed_cases"])))
                reasons = reasons[1:]
            observed += ["%s: %s" % (scope["name"], md(reason)) for reason in reasons]
    elif check["kind"] == "sbom":
        expected += ", and its SBOM names the runnable manifest of image `%s`" % check["image"]
    elif check.get("reports"):
        expected += " and writes %s" % names_of(check["reports"])
    evidence += [item["path"] for item in reports if item["state"] != "removed"]
    return finding(seen["outcome"], "check `%s`" % check["name"], expected, observed, evidence,
                   step_again(name, commands), check["mode"] == "mandatory")


def step_again(name, commands):
    return ['To repeat only step "%s", in a checkout where `ci/verify` has just run. It may need a value that only a '
            "run has, such as `ESZ_IMAGE_DIGEST`, and then the whole run is the way:" % name] \
        + fenced(["sh -c %s" % shlex.quote(commands[name])])


def smoke_again(image, commands):
    """The smoke test by hand. The name is under localhost, so that nothing is ever pulled in its place."""
    smoke, ref = image["smoke"], "localhost/%s:esz-again" % image["name"]
    run = ["docker", "run", "--rm", "--pull", "never", "--publish", "127.0.0.1:%d:%d" % (smoke["port"], smoke["port"])]
    run += [part for item in smoke.get("env", ()) for part in ("--env", item)] + [ref] + list(smoke.get("command", ()))
    return ["To repeat only this, in a checkout where `ci/verify` has just run. It builds the image again, so the "
            "digest may differ:"] + fenced([
                "export ESZ_REGISTRY=localhost ESZ_TAG=esz-again",
                "export ESZ_PLATFORM=\"$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}')\"",
                "sh -c %s &&" % shlex.quote(commands[image["step"]]),  # never an older image after a failed build
                "  " + " ".join(shlex.quote(part) for part in run)]) \
        + ["", "In a second terminal, while it runs (if it stops at once, the first one shows what it said):"] \
        + fenced(["curl --include %s" % shlex.quote("http://127.0.0.1:%d%s" % (smoke["port"], smoke["path"]))])


def image_findings(image, seen, steps, commands):
    """The results of one image that are not established, in the order in which the run comes to them."""
    name, step, smoke, found = image["name"], steps.get(image["step"]), seen["smoke"], []
    log = ["%s/steps/%s/log.txt" % (OUT, image["step"])] if step else []
    built, resolved, probed = (seen["results"][key] for key in ("built_from_checkout", "digest_resolved",
                                                                "smoke_passed"))
    if not built["established"]:
        state = "missing" if step is None else "changed" if step["state"] != "as recorded" \
            else "failed" if step["exit"] != 0 else "missing"
        found.append(finding(state, "the build of image `%s`" % name,
                             'step "%s" exits 0 and leaves this image, built from this checkout' % image["step"],
                             [md(built["reason"])], log, step_again(image["step"], commands)))
    if not resolved["established"]:
        found.append(finding("missing", "the digest of image `%s`" % name,
                             "the registry of this run returns the manifest of the image that was pushed",
                             [md(resolved["reason"])], log))
    if not probed["established"]:
        wanted, text = probe_of(image["smoke"])[1], image["smoke"].get("contains", "")
        answered = "attempts" in smoke and smoke.get("passed") is False
        reason, repeated = probed["reason"], "; expected " + wanted
        if reason.endswith(repeated):  # the line above it says so
            reason = reason[:-len(repeated)]
        if answered and smoke.get("status") == image["smoke"]["status"]:
            reason = "it answered %d, and that text is not in the answer" % smoke["status"]
        if answered:
            reason += " (attempts: %s, seconds: %s)" % (smoke["attempts"], smoke.get("seconds"))
        started = answered or reason.startswith("the container did not start")
        found.append(finding("failed" if started else "missing", "the smoke test of image `%s`" % name,
                             "GET %s on port %d answers %d%s" % (
                                 exact(image["smoke"]["path"]), image["smoke"]["port"], image["smoke"]["status"],
                                 " with the text " + exact(text) if text else ""), [md(reason)],
                             ["%s/%s/smoke.log" % (IMAGES, name)] if started else [],
                             smoke_again(image, commands) if started else []))
    return found


def findings(project, result):
    """Everything that is not established, in the order of the run.

    It is made from result.json and the record alone, so the same files give the same text. It
    names no cause. What is wrong with the run as a whole stands last: nothing says when it happened.
    """
    steps = {step["name"]: step for step in result["steps"]}
    commands = {step["name"]: step["command"] for step in project["steps"]}
    order, before = list(steps), None
    for name in commands:  # one that did not run stands after the one before it in the record
        if name not in order:
            order.insert(order.index(before) + 1 if before else 0, name)
        before = name
    groups = {name: [] for name in order}
    for check in project["checks"]:
        seen = next((item for item in result["checks"] if item["name"] == check["name"]), None)
        if seen and seen["outcome"] != "established":
            groups[check["step"]].append(check_finding(check, seen, steps, commands))
    for image in project["images"]:
        seen = next(item for item in result["images"] if item["name"] == image["name"])
        groups[image["step"]] += image_findings(image, seen, steps, commands)
    found = [item for name in order for item in groups[name]]
    # The verdict lists the checks, then the images, then what is wrong with the run as a whole.
    whole = result["verdict"]["not_established"][sum(item["mandatory"] for item in found):]
    return found + [finding("missing", "the run as a whole", "one commit, one record and one complete run of "
                            "`ci/verify`", [md(text)]) for text in whole]


def image_line(seen):
    """What a reader may call the image of this run: never one that this run did not build."""
    if not seen["manifest"]:
        return "Image `%s`: this run has no digest of it" % seen["name"]
    if not seen["results"]["built_from_checkout"]["established"]:
        return "Image `%s`: `%s` was pushed under this name, and it is NOT established that this checkout built it" % (
            seen["name"], seen["manifest"])
    return "Image `%s`: `%s`, built from this checkout" % (seen["name"], seen["manifest"])


def render_result(project, result):
    """The first part of the card: what was tested, what stands in the way, and how to see it again."""
    found = findings(project, result)
    blockers = [item for item in found if item["mandatory"]]
    advisory = [item for item in found if not item["mandatory"]]
    if blockers:
        counts = [(sum(item["state"] == state for item in blockers), how) for state, how in HOW.items()]
        lines = ["**FAILED**, exit %d. Mandatory results: %s." % (
            result["verdict"]["exit"], ", ".join("%d %s" % pair for pair in counts if pair[0])), ""]
    else:
        lines = ["**PASSED**, exit %d. Every mandatory check is established. Every image was built from this "
                 "checkout and answered its smoke test." % result["verdict"]["exit"], ""]
    tree = "clean tree" if result["clean"] else \
        "the tree had %d changed or untracked path(s) that are not part of it" % result["changed_paths"]
    lines.append("- [observed] Revision: `%s`, %s" % (result["revision"], tree))
    lines += ["- [observed] " + image_line(seen) for seen in result["images"]]
    changed = [item["path"] for item in result["baseline"].get("changed", ())]
    if changed:
        lines.append("- [observed] Changed since acceptance: %s" % names_of(changed))
    off = [item["item"] for item in result["declined"] if "kind" in item]
    if off:
        lines.append("- [declined] Checks that are switched off: %s" % names_of(off))

    def listed(title, items):
        if items:
            lines.extend(["", "### " + title, ""])
        for item in items:
            lines.append("- [observed] %s %s: %s%s" % (
                item["title"][0].upper() + item["title"][1:], HOW[item["state"]], "; ".join(item["observed"]),
                ". See %s" % names_of(item["evidence"], 2) if item["evidence"] else ""))

    if blockers:
        first = blockers[0]
        lines += ["", "### First blocker: %s %s" % (first["title"], HOW[first["state"]]), "",
                  "- [accepted] Expected: %s" % first["expected"]]
        lines += ["- [observed] What happened: %s" % text for text in first["observed"]]
        if first["evidence"]:
            lines.append("- [observed] Evidence: %s" % names_of(first["evidence"]))
        needs = ", ".join((item["name"] + " " + item.get("version", "")).strip() for item in project["prerequisites"])
        lines += ["", "To reproduce, run `ci/verify` in a new clone of this revision. It needs Git, Docker and Python "
                      "3.9 or later%s." % ("; the record names: %s" % md(needs) if needs else "")]
        if not result["clean"]:
            lines += ["", "The changed or untracked paths are not in a clone, so it may behave differently."]
        if first["again"]:
            lines += [""] + first["again"]
        listed("Other mandatory results that are not established", blockers[1:])
        if blockers[1:]:
            lines += ["", "The order is that of the run, and what concerns the run as a whole stands last. A later one "
                          "may follow from an earlier one."]
    listed("Advisory: these do not fail the run", advisory)
    if any(item["evidence"] for item in found):
        lines += ["", "The paths are in the checkout of the run. In GitHub Actions those under `ci-out/` are in the "
                      "artifact `esz-ci-out`."]
    return lines


def render_card(project, result):
    """Rule 12: fixed sections, and every line of a list says accepted, declined or observed."""
    lines, section = [], [None]

    def head(title):
        section[0] = title.lower()
        lines.extend(["", "## " + title, ""])

    def put(label, text):
        lines.append("- [%s] %s" % (label, text))

    def declined_here():
        for item in result["declined"]:
            if "kind" not in item and item.get("section", "delivery readiness") == section[0]:
                put("declined", "%s: %s" % (md(item["item"]), md(item["reason"])))

    def checks_here(kinds):
        for check in project["checks"]:
            if check["kind"] not in kinds:
                continue
            if check["mode"] == "off":
                seen = next(item for item in result["declined"] if item["item"] == check["name"] and "kind" in item)
                ran = {"shared": '; it ran as part of the shared step "%s", and its result is not read',
                       "alone": '; step "%s" ran all the same, and its result is not read'}.get(seen.get("ran"))
                put("declined", "`%s` (%s): %s%s" % (check["name"], check["kind"], md(seen["reason"]),
                                                     ran % check["step"] if ran else ""))
                continue
            detail = ", scopes %s" % ", ".join(scope["name"] for scope in check["scopes"]) if "scopes" in check \
                else ", image %s, scope %s" % (check.get("image"), check["scope"]) if "scope" in check else ""
            put("accepted", '`%s` (%s, %s): step "%s"%s%s' % (
                check["name"], check["kind"], check["mode"], check["step"], detail,
                " - " + md(check["note"]) if "note" in check else ""))
            seen = next(item for item in result["checks"] if item["name"] == check["name"])
            facts = [scope_facts(scope) for scope in seen.get("scopes", ())]
            if seen.get("subject"):
                facts.append("names %s, the runnable manifest of image %s (%s)"
                             % (seen["subject"], seen["image"], seen["format"]))
            facts += seen["reasons"]
            put("observed", "`%s`: %s%s" % (check["name"], seen["outcome"],
                                            " - " + md("; ".join(facts)) if facts else ""))

    unit, flow, version = project["unit"], project["flow"], project["version"]
    verdict, subject = result["verdict"], result["subject"]
    lines.append("# Project card: %s" % md(unit["name"]))
    lines.append("")
    lines.append("Rendered by ci/esz/check.py %s from %s and %s/result.json. Each line is marked: "
                 "[accepted] is a choice in the record, [declined] is a choice not to do something, "
                 "[observed] is what this run saw." % (VERSION, PROJECT, OUT))

    head(SECTIONS[0])
    lines += render_result(project, result)

    head(SECTIONS[1])
    put("accepted", "Unit: `%s` at `%s`%s, identified by %s" % (
        md(unit["name"]), md(unit["path"]), ", built with %s" % md(unit["build_tool"]) if "build_tool" in unit else "",
        md(unit["identified_by"])))
    put("observed", "Revision: `%s`, %s" % (result["revision"], "clean tree" if result["clean"] else
                                           "the tree had %d changed or untracked path(s) when the run began"
                                           % result["changed_paths"]))
    put("observed", "Subject of this run: %s%s - %s" % (subject["kind"], " `%s`" % subject["ref"] if subject["ref"]
                                                       else "", md(subject["reason"])))
    put("observed", "This run: %s" % ("every mandatory check and the three results of every image are established"
                                      if verdict["established"] else "NOT established - %d mandatory result(s), "
                                      "listed under Result" % len(verdict["not_established"])))
    declined_here()

    head(SECTIONS[2])
    put("accepted", "Mainline: `%s`" % md(flow["mainline"]))
    if flow["release_lines"]:
        put("accepted", "Release lines: %s" % ", ".join("`%s`" % md(line) for line in flow["release_lines"]))
    else:
        put("declined", "Release lines: none")
    put("accepted", "A pull request is verified only")
    declined_here()

    head(SECTIONS[3])
    if version["rule"] == "semver-tag":
        put("accepted", 'Rule: `semver-tag` - an annotated tag made of the prefix "%s" and a complete '
                        "SemVer 2.0.0 version binds that version in a run whose subject is the tag"
            % md(version["tag_prefix"]))
    else:
        put("accepted", "Rule: `revision` - the commit is the only identity, and there is no version")
    put("observed", "Tags at this commit: %s" % (
        "; ".join("`%s` (%s) %s" % (md(tag["name"]), "annotated" if tag["annotated"] else "lightweight",
                                    md(tag["note"])) for tag in result["tags"]) or "none"))
    put("observed", "Version of this run: %s" % ("`%s`, %s" % (result["identity"]["version"],
                                                              md(result["identity"]["note"]))
                                                 if result["identity"]["version"] else md(result["identity"]["note"])))
    declined_here()

    head(SECTIONS[4])
    left_out = result["out_of_scope"]
    if len(project["images"]) > 1 or left_out:
        put("accepted", "Images in scope: %d (%s); units outside the accepted scope: %s" % (
            len(project["images"]), ", ".join("`%s`" % image["name"] for image in project["images"]),
            len(left_out) or "none"))
    for image in project["images"]:
        seen = next(item for item in result["images"] if item["name"] == image["name"])
        smoke = image["smoke"]
        put("accepted", 'Image `%s`: from `%s`, identified by %s; builder: %s, step "%s"' % (
            image["name"], md(image["path"]), md(image["identified_by"]), md(image["builder"]), image["step"]))
        put("accepted", "Smoke test of `%s`: HTTP GET on port %d, path `%s`, expects %d%s%s%s%s" % (
            image["name"], smoke["port"], md(smoke["path"]), smoke["status"],
            ' and the text "%s"' % md(smoke["contains"]) if "contains" in smoke else "",
            "; started with the environment %s" % ", ".join("`%s`" % md(item) for item in smoke["env"])
            if smoke.get("env") else "",
            "; started with the command %s" % " ".join("`%s`" % md(item) for item in smoke["command"])
            if smoke.get("command") else "",
            " - " + md(smoke["note"]) if "note" in smoke else ""))
        for key, label in (("built_from_checkout", "built from this checkout"),
                           ("digest_resolved", "runnable manifest"), ("smoke_passed", "smoke test")):
            item = seen["results"][key]
            put("observed", "`%s`, %s: %s - %s" % (image["name"], label, "established" if item["established"]
                                                  else "NOT established", md(item["reason"])))
        if seen["index"]:
            put("observed", "`%s`: the builder wrote an index, `%s`; the manifest that runs on %s is `%s`"
                % (image["name"], seen["index"], md(seen["platform"]), seen["manifest"]))
    for item in left_out:
        put("accepted", "Outside the accepted scope: `%s` - %s" % (md(item["unit"]), md(item["reason"])))
    declined_here()

    head(SECTIONS[5])
    checks_here(("test", "analysis"))
    declined_here()

    head(SECTIONS[6])
    checks_here(("sbom", "scan"))
    for item in project["security"]["unavailable"]:
        put("accepted", "Not available: %s" % md(item))
    put("accepted", "Publication: %s" % md(project["security"]["publication"]))
    declined_here()

    head(SECTIONS[7])
    put("observed", "Not established. This pipeline verifies one revision and builds %s into a "
                    "disposable registry; nothing is published, signed or deployed, and production is not examined"
        % ("its image" if len(project["images"]) == 1 else "its images"))
    base = result["baseline"]
    if base["state"] != "present":
        put("observed", "Acceptance baseline: %s, so changes since acceptance cannot be listed" % base["state"])
    elif base["changed"]:
        put("observed", "Changed since acceptance: %s" % ", ".join(
            "`%s` (%s, %s)" % (md(item["path"]), item["group"].rstrip("s"), item["state"]) for item in base["changed"]))
    else:
        put("observed", "Changed since acceptance: nothing")
    for note in result["notes"]:
        put("observed", "The record and the run disagree: %s" % md(note))
    declined_here()
    return "\n".join(lines) + "\n"


def render_bare_card(why, errors):
    """The card of a run that could not be judged: the same sections, and nothing established."""
    lines = ["# Project card", "", "Rendered by ci/esz/check.py %s. This run establishes nothing: %s." % (VERSION, why)]
    lines += ["", "## " + SECTIONS[0], "", "**FAILED**. Nothing is established: %s." % why]
    if errors:
        lines += ["", "- [observed] First error: %s" % md(errors[0]), "",
                  "To see every error again without a run:"] + fenced(["python3 ci/esz/check.py validate"])
    for title in SECTIONS[1:]:
        lines += ["", "## " + title, "", "- [observed] Not established: " + why]
        if title == SECTIONS[1]:
            lines += ["- [observed] %s" % md(error) for error in errors]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- subcommands

def cmd_validate(path):
    project, errors = load_project(path)
    for error in errors:
        say(error)
    return 2 if errors else 0


def cmd_begin():
    project, errors = load_project()
    for error in errors:
        say(error)
    if project is None:
        return 2
    os.makedirs(OUT, exist_ok=True)
    shutil.copyfile(PROJECT, BEGUN)  # rule 11: the run reads this copy, and the verdict compares the two
    facts = git_facts(project, "", "")
    write_json(OUT + "/begin.json", {"revision": facts["revision"], "clean": facts["clean"],
                                     "changed_paths": facts["changed_paths"], "started": now(),
                                     "record": sha256_file(BEGUN)})
    return 0


def cmd_observe(when, step):
    """Rule 2: note what a step is the producer of, before it runs and after it."""
    project, _ = load_project(BEGUN)
    if project is None or when not in ("before", "after") or not re.fullmatch(r"[a-z0-9-]+", step):
        return 2
    try:
        seen = observe(project, step)
    except Exception as error:  # without the observation the step is credited with nothing
        say('step "%s" could not be observed %s it ran: %s: %s' % (step, when, type(error).__name__, error))
        return 1
    write_json("%s/steps/%s/%s.json" % (OUT, step, when), seen)
    return 0


def cmd_finish(aborted):
    os.makedirs(OUT, exist_ok=True)
    problems = [line.strip() for line in read_text(OUT + "/errors.txt").splitlines() if line.strip()]
    if aborted:
        problems.append("ci/verify ended before esz_finish")
    source = BEGUN if os.path.isfile(BEGUN) else PROJECT

    def bare(valid, errors, status, why):  # rule 10: on every failure the result and the card are still written
        return ({"schema": "esz.result/1", "checker": VERSION, "written": now(),
                 "record": {"valid": valid, "errors": errors},
                 "verdict": {"established": False, "exit": status, "advisory": [],
                             "not_established": [why] + problems}}, render_bare_card(why, errors))

    try:
        project, errors = load_project(source)
        if project is None:
            result, card = bare(False, errors, 2, "the record is invalid")
        else:
            try:
                result = judge(project, problems, source)
                card = render_card(project, result)
            except Exception as error:
                result, card = bare(True, [], 1, "the checker could not judge the run (%s: %s)"
                                    % (type(error).__name__, error))
        write_json(OUT + "/result.json", result)
        with open(OUT + "/CARD.md", "w", encoding="utf-8") as handle:
            handle.write(card)
    finally:
        clean_up()
    verdict = result["verdict"]
    for line in verdict["advisory"]:
        say("advisory, not failing the run: " + line)
    for line in verdict["not_established"]:
        say("not established: " + line)
    say("%s; see %s/CARD.md and %s/result.json" % ("established" if verdict["established"]
                                                 else "NOT established", OUT, OUT))
    return verdict["exit"]


def cmd_changes():
    """Print what differs from the acceptance baseline, as JSON. It reads and writes nothing else."""
    try:
        found = baseline()
    except OSError as problem:  # a file that is there and cannot be read: nothing was compared
        found = {"state": "unreadable", "changed": [],
                 "problems": ["%s: %s" % (problem.filename or "a file", problem.strerror or problem)]}
    print(json.dumps(found, indent=2, sort_keys=True))
    return 0


def cmd_accept(args):
    """Write the baseline: accept [--generated PATH]... [--input PATH]... (none: keep the lists)."""
    chosen = {"--generated": [], "--input": []}
    if len(args) % 2 or any(flag not in chosen for flag in args[::2]):
        say("usage: check.py accept [--generated PATH]... [--input PATH]...")
        return 2
    for flag, path in zip(args[::2], args[1::2]):
        chosen[flag].append(os.path.normpath(path).replace(os.sep, "/"))
    previous, errors = load_record(ACCEPTED, "accepted.schema.json")
    if not args and previous is not None and not errors:
        chosen = {"--generated": list(previous["generated"]), "--input": list(previous["inputs"])}
    fixed = [PROJECT, "ci/verify", WORKFLOW] + ["ci/esz/" + name for name in sorted(os.listdir("ci/esz"))
                                                 if os.path.isfile("ci/esz/" + name)]
    generated = sorted(set(chosen["--generated"]) | {path for path in fixed if os.path.isfile(path)})
    missing = [path for path in generated + chosen["--input"] if not os.path.isfile(path)]
    if missing or ACCEPTED in generated + chosen["--input"]:
        say("cannot accept: %s" % (", ".join(missing) + " missing" if missing else "the baseline does not list itself"))
        return 2
    write_json(ACCEPTED, {"schema": "esz.accepted/1",
                          "generated": {path: sha256_file(path) for path in generated},
                          "inputs": {path: sha256_file(path) for path in sorted(set(chosen["--input"]))}})
    return 0


def main(argv):
    command, args = (argv[1], argv[2:]) if len(argv) > 1 else ("", [])
    if command == "validate" and len(args) <= 1:
        return cmd_validate(args[0] if args else PROJECT)
    if command == "accept":
        return cmd_accept(args)
    if command == "observe" and len(args) == 2:
        return cmd_observe(args[0], args[1])
    if command in ("push", "digest", "smoke") and len(args) == 1:
        return {"push": cmd_push, "digest": cmd_digest, "smoke": cmd_smoke}[command](args[0])
    if command == "finish" and args in ([], ["--aborted"]):
        return cmd_finish(bool(args))
    simple = {"begin": cmd_begin, "registry": cmd_registry, "changes": cmd_changes}
    if command in simple and not args:
        return simple[command]()
    say(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
