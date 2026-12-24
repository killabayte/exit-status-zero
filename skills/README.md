# ESZ CI skills

Seven skills for a coding agent (Claude Code, Codex). Invoked once on a repository, they study it, settle what its
owner wants, and present one proposal and one diff: an ordinary CI pipeline that ends in a tested Docker image.
After the diff is accepted the pipeline runs with one command, `ci/verify`, with no model, no ESZ installation and
no service, and it keeps working when these skills are removed.

This is a trial, and the skills and the generated files may still change. `VERSION` holds the version of both. So far
five real projects went through it: [Datasette](../trial/datasette/RESULT.md),
[Spring Petclinic](../trial/petclinic/RESULT.md), [Excalidraw](../trial/excalidraw/RESULT.md) and
[Spring Petclinic Microservices](../trial/petclinic-microservices/RESULT.md), each with Claude Code and with Codex,
and the web demo of [jillclimb](../trial/jillclimb/RESULT.md) with Claude Code. [The report](../docs/TRIAL.md) says
what worked, what it cost and what is not known yet.

## Install

```sh
skills/install.sh
```

This links the skills for Claude Code (`~/.claude/skills`) and Codex (`~/.agents/skills`). To remove those links:

```sh
skills/install.sh --uninstall
```

The links point at this checkout, so keep it where it is: the skills are those of the branch that is checked out.
Nothing is copied, and nothing that is not such a link is touched.

## Use

In the agent, ask for the entry skill and name two places: the repository, and a directory **outside** it for the
proposal and the diff.

> Use esz-init on `~/src/my-service`. Put the proposal into `~/esz-out/my-service`.

The agent reads the repository and runs nothing of it. It asks what you want from CI (or takes a choices file you
name), then shows `proposal.md` and `change.diff`. Nothing is written into the repository until you accept. After
that it writes the files and the acceptance baseline. It commits only when you ask, and it never pushes.

On request it also runs the pipeline once in a disposable clone. **That runs the repository's own build and tests
with the rights of your account.** Do it only where no registry login, release token or key is in reach, for example
in a virtual machine or a CI job made for it.

Run it again later to **refresh**: it reports what changed since acceptance, offers a diff, keeps what you declined
and overwrites nothing silently.

| Skill | What it returns |
| --- | --- |
| `esz-init` | The entry: sequences the others, assembles the diff, handles acceptance and refresh |
| `esz-study` | What the repository is: units, build tools, prerequisites, commands, CI, Dockerfiles, history. Read-only |
| `esz-choices` | What the owner confirmed, what is in scope, what is declined |
| `esz-flow-versioning` | The mainline, the release lines and the version rule |
| `esz-checks` | Tests and analysis: the real producer of each, its scope, mode and reports |
| `esz-image` | For each image: the builder, an assessment or a proposed Dockerfile, the smoke test |
| `esz-security` | An SBOM for each image, scans, and what evidence cannot be had |

Each concern skill can be used alone, for example `esz-study` to get a read-only report on a repository.

## What gets generated

| File | Content |
| --- | --- |
| `.esz/project.json` | The accepted choices. A record, never executed |
| `.esz/accepted.json` | The acceptance baseline: digests of the generated files and of the build inputs |
| `ci/verify` | The body: one named step per producer, then the image steps, then the checker |
| `ci/esz/` | The helper, the checker with the card renderer, and the trigger renderer. Copied unchanged |
| `.github/workflows/esz-ci.yml` | The trigger for GitHub Actions, rendered from the record |
| `Dockerfile`, `.dockerignore` | Only when the project has no working builder |

A run writes `ci-out/result.json` and `ci-out/CARD.md`, also when it fails. It exits 0 only when every mandatory
check is established and every image was built from the checkout, resolved to its runnable manifest and answered
its smoke test. The image stays in a disposable local registry: nothing is published and no credential is used.

The card begins with the result: the tested revision and images, the first thing that made the run fail, what was
expected and what happened, where the evidence is, and the commands that show it again. It is made from `result.json`
and the accepted record alone. [Two real failures](../trial/exercises/ci-report/README.md) show it.

The machine that runs it needs a POSIX shell, Git, Docker, Python 3.9 or later and what the project's own build
needs.

## Develop

```sh
python3 -m unittest discover -s skills/tests
```

Python 3.9 or later, standard library only. With Docker running, the end-to-end tests build and probe real images;
without it they are skipped. GitHub Actions runs all of them on every pull request that touches `skills/`.
