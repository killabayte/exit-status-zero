# Project card: excalidraw-app

Rendered by ci/esz/check.py 0.1.7 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**PASSED**, exit 0. Every mandatory check is established. Every image was built from this checkout and answered its smoke test.

- [observed] Revision: `36b14a84c6b20012bb97144807cc0d788ea93b9c`, clean tree
- [observed] Image `excalidraw`: `sha256:6d465c22b33dec18c24bb64a17852ecb6d76abb7906078fda6b0c8bd5bbb2eb1`, built from this checkout
- [observed] Changed since acceptance: `.github/workflows/lint.yml`, `.github/workflows/test.yml`
- [declined] Checks that are switched off: `coverage`, `bundle-size`, `image-scan`

## Identity

- [accepted] Unit: `excalidraw-app` at `excalidraw-app`, built with pnpm 11.28.12 workspace, Vite 5.4.21, identified by excalidraw-app/package.json, which build:app:docker at package.json:63 builds with the workspace packages
- [observed] Revision: `36b14a84c6b20012bb97144807cc0d788ea93b9c`, clean tree
- [observed] Subject of this run: pull-request `refs/remotes/pull/1/merge` - Git confirms that refs/remotes/pull/1/merge points at the checked-out commit
- [observed] This run: every mandatory check and the three results of every image are established

## Flow

- [accepted] Mainline: `master`
- [declined] Release lines: none
- [accepted] A pull request is verified only
- [declined] release lines, the branch release and the tags: There are no release lines in this pipeline. The branch release and the tags stay outside.

## Versioning

- [accepted] Rule: `revision` - the commit is the only identity, and there is no version
- [observed] Tags at this commit: none
- [observed] Version of this run: no version: the rule is revision, and the commit is the identity

## Containerisation

- [accepted] Images in scope: 1 (`excalidraw`); units outside the accepted scope: 7
- [accepted] Image `excalidraw`: from `.`, identified by Dockerfile, which copies excalidraw-app/build into nginx; builder: the project's own Dockerfile, unchanged, step "build"
- [accepted] Smoke test of `excalidraw`: HTTP GET on port 80, path `/`, expects 200 and the text "&lt;title>Excalidraw Whiteboard&lt;/title>" - It shows that the image serves the page of the application. That the board appears is shown by the check board-in-browser.
- [observed] `excalidraw`, built from this checkout: established - step "build" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:409ca178b9ced2252bfcb41a8419c4a938a5c440d1b703e132a3b942413d3102
- [observed] `excalidraw`, runnable manifest: established - the registry of this run returned sha256:6d465c22b33dec18c24bb64a17852ecb6d76abb7906078fda6b0c8bd5bbb2eb1
- [observed] `excalidraw`, smoke test: established - GET :80/ answered 200 with the text "&lt;title>Excalidraw Whiteboard&lt;/title>" from sha256:6d465c22b33dec18c24bb64a17852ecb6d76abb7906078fda6b0c8bd5bbb2eb1
- [observed] `excalidraw`: the builder wrote an index, `sha256:409ca178b9ced2252bfcb41a8419c4a938a5c440d1b703e132a3b942413d3102`; the manifest that runs on linux/amd64 is `sha256:6d465c22b33dec18c24bb64a17852ecb6d76abb7906078fda6b0c8bd5bbb2eb1`
- [accepted] Outside the accepted scope: `the npm packages and their release` - These are not part of this pipeline.
- [accepted] Outside the accepted scope: `the examples` - These are not part of this pipeline.
- [accepted] Outside the accepted scope: `the documentation site` - These are not part of this pipeline.
- [accepted] Outside the accepted scope: `the performance figures` - These are not part of this pipeline.
- [accepted] Outside the accepted scope: `the translations` - These are not part of this pipeline.
- [accepted] Outside the accepted scope: `Docker Compose` - These are not part of this pipeline.
- [accepted] Outside the accepted scope: `Firebase` - These are not part of this pipeline.
- [declined] a change to the Dockerfile: It is built with the project's own Dockerfile, unchanged.

## Tests and code quality

- [accepted] `dependencies` (analysis, mandatory): step "install"
- [observed] `dependencies`: established
- [accepted] `formatter` (analysis, mandatory): step "format"
- [observed] `formatter`: established
- [accepted] `eslint` (analysis, mandatory): step "lint"
- [observed] `eslint`: established
- [accepted] `type-check` (analysis, mandatory): step "typecheck"
- [observed] `type-check`: established
- [accepted] `tests` (test, mandatory): step "tests", scopes full-suite - The report of Vitest does not show a passed retry; the check no-repeated-runs looks for that.
- [observed] `tests`: established - full-suite: 3320 ran, 0 failed, 48 skipped
- [accepted] `no-repeated-runs` (analysis, mandatory): step "tests" - It fails, and the step with it, when any test is allowed to run more than once.
- [observed] `no-repeated-runs`: established
- [accepted] `board-in-browser` (analysis, mandatory): step "browser" - Chromium draws a rectangle on the board that the tested digest serves, without a network, and finds it on the canvas.
- [observed] `board-in-browser`: established
- [declined] `coverage` (analysis): Off here. The project's own workflows go on measuring them.
- [declined] `bundle-size` (analysis): Off here. The project's own workflows go on measuring them.

## Security evidence

- [accepted] `sbom-excalidraw` (sbom, advisory): step "sbom-excalidraw", image excalidraw, scope final-image - It lists the packages of the final image. The npm packages that Vite bundled into the JavaScript files are not in it.
- [observed] `sbom-excalidraw`: established - names sha256:6d465c22b33dec18c24bb64a17852ecb6d76abb7906078fda6b0c8bd5bbb2eb1, the runnable manifest of image excalidraw (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: a signature or a provenance attestation, because nothing is published
- [accepted] Not available: a list of the npm packages that are bundled into the JavaScript files of the image
- [accepted] Not available: known vulnerabilities of the image, because the scan is declined
- [accepted] Publication: None. The image stays in the disposable registry of the run, and nothing is deployed.

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: `.github/workflows/lint.yml` (input, missing), `.github/workflows/test.yml` (input, missing)
