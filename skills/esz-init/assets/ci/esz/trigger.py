#!/usr/bin/env python3
# ESZ assets 0.1.9 - the renderer of the trigger for GitHub Actions.
# Copied into ci/esz/ by esz-init. Python 3.9 or later, standard library only.
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Jaroslav Konstanntine Kostiannicus. The license is in ci/esz/LICENSE.
"""Render .github/workflows/esz-ci.yml from the template beside this file and .esz/project.json.

  trigger.py            write the workflow
  trigger.py --check    compare the committed workflow with a new rendering, byte for byte
  trigger.py --print    print the rendering and write nothing

A model never edits the workflow: it writes choices into the record, and this script
renders them. The template sets up Java, Python, Node (with Corepack) and Go; docker
and git come with the runner; any other prerequisite is named as a gap, on standard
error and in the header of the workflow, and is not improvised. The workflow starts on tags
only under the version rule semver-tag, which can bind a tag to a run.
"""
import os
import re
import sys

sys.dont_write_bytecode = True  # no __pycache__ in a project's ci/esz/
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402  (the strict reader of the record lives there)

TEMPLATE = os.path.join(check.HERE, "github-actions.yml.tmpl")
SETUP = ("java", "python", "node", "go")
SWITCHES = ("corepack",)
ON_THE_RUNNER = ("docker", "git")
DEFAULTS = {"java.distribution": "temurin"}
PLACE = re.compile(r"\{\{([a-z.]+)\}\}")


def values_of(project):
    """The values the template may use, and the prerequisites it cannot set up."""
    values = {"assets": check.VERSION, "mainline": project["flow"]["mainline"]}
    on, gaps = {"tags"} if project["version"]["rule"] == "semver-tag" else set(), []
    for item in project["prerequisites"]:
        name = item["name"]
        if name in SETUP:
            if "version" not in item:
                raise ValueError('prerequisite "%s" needs a version for the trigger' % name)
            on.add(name)
            values[name + ".version"] = item["version"]
            key = name + ".distribution"
            if key in DEFAULTS:
                values[key] = item.get("distribution", DEFAULTS[key])
        elif name in SWITCHES:
            on.add(name)
        elif name not in ON_THE_RUNNER:
            gaps.append(name)
    if "corepack" in on and "node" not in on:
        raise ValueError('prerequisite "corepack" needs the prerequisite "node"')
    if gaps:
        on.add("gaps")
        values["gaps"] = ", ".join(gaps)
    return values, on, gaps


def render(project, template):
    values, on, gaps = values_of(project)
    lines, keep = [], True
    for number, line in enumerate(template.splitlines(), 1):
        if line.startswith("#if "):
            keep = line[4:].strip() in on
        elif line == "#end":
            keep = True
        elif keep:
            missing = [name for name in PLACE.findall(line) if name not in values]
            if missing:
                raise ValueError("template line %d uses %s, which the record does not give" % (number, missing[0]))
            lines.append(PLACE.sub(lambda match: values[match.group(1)], line))
    return "\n".join(lines) + "\n", gaps


def main(argv):
    mode = argv[1] if len(argv) == 2 else "" if len(argv) == 1 else "?"
    if mode not in ("", "--check", "--print"):
        check.say(__doc__.strip())
        return 2
    project, errors = check.load_project()
    for error in errors:
        check.say(error)
    if project is None:
        return 2
    try:
        with open(TEMPLATE, encoding="utf-8") as handle:
            text, gaps = render(project, handle.read())
    except ValueError as problem:
        check.say(str(problem))
        return 2
    for name in gaps:
        check.say('gap of the trigger: the template has no setup for the prerequisite "%s"' % name)
    if mode == "--print":
        sys.stdout.write(text)
    elif mode == "--check":
        try:
            with open(check.WORKFLOW, "rb") as handle:
                committed = handle.read()
        except OSError:
            committed = None
        if committed != text.encode("utf-8"):
            check.say("%s differs from a new rendering" % check.WORKFLOW)
            return 1
    else:
        os.makedirs(os.path.dirname(check.WORKFLOW), exist_ok=True)
        with open(check.WORKFLOW, "wb") as handle:
            handle.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
