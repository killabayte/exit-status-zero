---
name: esz-flow-versioning
description: Propose the branching flow and the version rule of an Exit Status Zero CI pipeline - the mainline, the release lines, and semver tags or plain revisions for the Docker images - justified from the owner's delivery requirements and the observed Git history, with a worked example and the alternatives. Use after esz-choices, or when asked which branching strategy or image versioning a repository should use.
metadata:
  esz-fills: flow version
  version: 0.1.9
---

# ESZ flow and versioning

You propose how changes reach the mainline and how an image gets its identity. Argue from two things only: what the
owner said about delivery (`esz-choices`) and what the history shows (`esz-study`: default branch, tags, release
branches). Read the history with Git; run nothing of the repository.

## The flow

- **Mainline.** The branch that every change lands on. Take the default branch unless the history shows another one
  carrying the releases; quote the evidence.
- **Release lines.** Long-lived branches that still get fixes (`release/*`, `1.x`), only when they exist or the
  owner asked for them. Otherwise none.
- **Pull requests.** The pipeline verifies a pull request and publishes nothing from it. This is fixed in the
  contract (`pull_requests: verify-only`).

Prefer the simplest flow that meets the requirements: short-lived branches into one mainline. Propose release
branches only for a stated need to maintain an older version, and say what they cost.

## The version rule

An image is always identified by its digest and by the commit it was built from. The rule decides whether a run also
binds a version.

- `semver-tag`: a run whose subject is an **annotated** tag at the tested commit, made of the prefix and a version
  of Semantic Versioning 2.0.0, binds that version. That is `MAJOR.MINOR.PATCH`, and a pre-release or build
  metadata may follow: `v1.4.0` binds `1.4.0`, and `v1.0.0-rc.1+build.5` binds `1.0.0-rc.1+build.5`. So a
  pre-release tag binds a version too; if the owner wants only final releases bound, say that the rule cannot
  enforce it. A lightweight tag, a tag elsewhere or a tag of another form (`1.4`, `v01.2.3`, `1.0a3`) binds none,
  and the card says so. Choose the rule when the repository already releases by such tags or the owner wants
  versions that people read. `tag_prefix` is the text before the version (`v`, or empty).
- `revision`: no version is bound; the commit is the identity. Choose it when every mainline commit may go out and
  nobody needs a version number.

The rule also decides whether the generated workflow starts on tags: under `semver-tag` on every tag, under
`revision` on none. That is a choice of ESZ. An owner who wants runs on tags and no version from them cannot have
that yet: report it as a gap, and do not propose `semver-tag` for it. The workflow starts on every pull request,
whatever its base, and the record cannot narrow that. Say so when it matters to the owner.

Check the existing tags before you propose `semver-tag`: if they are lightweight, or follow another scheme (for
example PEP 440 `1.0a3`), say what the rule will and will not bind, and offer `revision` or a change of tagging
practice as the alternatives. Never propose rewriting existing tags.

One repository tag binds the version of every image of the run. A version per service is not available yet; say so
when a repository yields several images.

## What you return

One section of the proposal, `## Flow and versioning`:

1. the proposed mainline, release lines and rule, each with the evidence (locator or Git command) and the
   requirement it serves;
2. a worked example on this repository: a pull request, a merge to the mainline and a release, with the exact
   commands (`git tag -a v1.4.0 -m ...`, `git push origin v1.4.0`) and what each run then reports as its identity;
3. the alternatives you did not choose, one line each with the reason;
4. what is uncertain, and `Next action:`.

For the record `.esz/project.json`:

- `flow`: `mainline`, `release_lines` (a list, usually empty) and `pull_requests: "verify-only"`.
- `version`: `rule` (`semver-tag` or `revision`), and for `semver-tag` the `tag_prefix`, which may be empty.
