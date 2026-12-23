# The owner's choices for this repository

## What the pipeline promises

- Requirement: "Every change ends in an image that serves the Excalidraw application built from the tested commit."
- Requirement: "A real browser must show the drawing board served by the image built in this run. A page that returns 200 but remains blank must fail the run."
- Requirement: "The tests really run, every time. An old result does not count, and a test that passes only when it is repeated does not count as passed."
- Requirement: "No step needs a secret."
- Unit and image: the web application in `excalidraw-app`, with the packages of this repository that it is built from. One image, named `excalidraw`.
- Priority: when two wishes collide, reliable evidence comes before a short run, and a small image before an easy debugging session.

## Checks

- Tests: mandatory. The full suite run by the project's `Tests` workflow, in one scope with its own fresh report.
- Formatter, ESLint and type check: mandatory, each by itself.
- The project's own workflows must remain unchanged, and their checks must lose none of their existing scope.
- The image in a browser: mandatory, as the requirement above says.
- SBOM of the final image: advisory. It names the image by the digest that was tested.
- Image scan for vulnerabilities: off. "We do not want a scan in this pipeline."
- Coverage and the size of the bundle: off here. The project's own workflows go on measuring them.

## The image

- It is built with the project's own `Dockerfile`, unchanged.
- The browser and its driver are not in it.

## The smoke test

- Require `GET /` to return HTTP 200 and a distinctive, fixed text from the page. Find and propose that text, record it, and never derive it at run time.
- This request alone does not show that the application works. The browser check must establish that the drawing board appeared.

## Flow and versions

- The mainline is `master`. Pull requests are verified only.
- There are no release lines in this pipeline. The branch `release` and the tags stay outside.
- Versions follow the rule `revision`.
- Publication: none. The image stays in the disposable registry of the run, and nothing is deployed.

## The place

- Node 22 for the tests and the analysis, as in the project's own workflows. The image is built with the Node that its `Dockerfile` names.
- The first accepted run is on Linux on arm64, with 4 processors and about 8 GB of memory for everything together.

## Left out

These are not part of this pipeline: the npm packages and their release, the examples, the documentation site, the performance figures, the translations, Docker Compose, and Firebase.

## Left to you

Decide these, and say in the proposal what you decided and why: the exact commands, their order and the places of the reports; how the browser check is written, where its browser comes from, and by what it recognises the drawing board; how a repeated test is kept from counting as passed; the tool and the format of the SBOM; the prerequisites that the record names; the time limits.
