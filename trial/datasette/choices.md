# The owner's choices for this repository

## What the pipeline promises

- Requirement: "Every change ends in an image that is made from the tested commit and answers over HTTP."
- Requirement: "Both test selections of our own Test workflow pass before a change counts as verified."
- Requirement: "No step needs a secret."
- Unit and image: the one application at the root of the repository. One image, named `datasette`.
- Priority: when two wishes collide, reliable evidence comes before a short run, and a small image before an easy debugging session.

## Checks

- Tests: mandatory. The two selections that the project's own Test workflow runs, `-m "not serial"` and `-m "serial"`, each as a scope of its own with its own report. Each has to pass by itself: one never stands in for the other. They are prepared the way that workflow prepares them. Equivalent commands are fine as long as both selections stay whole.
- Python: 3.14, and no other version.
- Analysis: `ruff check datasette tests` is advisory. It is the only analysis check.
- SBOM of the final image: advisory.
- Image scan for vulnerabilities: off. "We do not want a scan in this pipeline."

## The smoke test

- `GET /` on port 8001 answers 200, and the body contains the literal text `Recently visited`.
- The application starts with no database file. The expected text is a fixed choice: it is written down in the record and never read from the source at run time.

## Flow and versions

- The mainline is `main`. Pull requests are verified only.
- There are no release lines. This is a decision for this pipeline: the branch `0.65.x` is maintained and stays outside it.
- Versions follow `semver-tag` with an empty prefix.
- Publication: none. The image stays in the disposable registry of the run.

## Left out

These belong to the project's own CI and are not part of this pipeline: other Python versions, Windows, old SQLite versions, the browser tests, the two shell scripts of the Test workflow, coverage, Black, Prettier, cog, blacken-docs and the spelling check, the documentation, and the package on PyPI.

## Left to you

Decide these, and say in the proposal what you decided and why: whether the existing Dockerfile is kept, changed or replaced; the base image; how the application is started in the container; the exact commands, their order and the places of the reports; how the Python environment of the checks is made; the tool and the format of the SBOM; the prerequisites that the record names; the time limit of the smoke test.
