# Project card: excalidraw-app

Rendered by ci/esz/check.py 0.1.8 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**PASSED**, exit 0. Every mandatory check is established. Every image was built from this checkout and answered its smoke test.

- [observed] Revision: `a3f2efcc052a157bec1986d044f66dc3b3f2cd00`, clean tree
- [observed] Image `excalidraw`: `sha256:2dd44e2e501fe201efa2c7f9a38748a1ed902931dfb0c675a20c4229822b0a02`, built from this checkout
- [declined] Checks that are switched off: `coverage`, `bundle-size`, `image-vulnerabilities`

## Identity

- [accepted] Unit: `excalidraw-app` at `excalidraw-app`, built with pnpm workspace and Vite, identified by pnpm-workspace.yaml:1-4, package.json:63, excalidraw-app/package.json:29-35,53 and Dockerfile:24-28
- [observed] Revision: `a3f2efcc052a157bec1986d044f66dc3b3f2cd00`, clean tree
- [observed] Subject of this run: other - no subject was passed to the body
- [observed] This run: every mandatory check and the three results of every image are established

## Flow

- [accepted] Mainline: `master`
- [declined] Release lines: none
- [accepted] A pull request is verified only
- [declined] Release lines and tag versions: The branch 'release' and the tags stay outside.

## Versioning

- [accepted] Rule: `revision` - the commit is the only identity, and there is no version
- [observed] Tags at this commit: none
- [observed] Version of this run: no version: the rule is revision, and the commit is the identity

## Containerisation

- [accepted] Images in scope: 1 (`excalidraw`); units outside the accepted scope: 8
- [accepted] Image `excalidraw`: from `.`, identified by Dockerfile:1-30 and excalidraw-app/package.json:53; builder: The unchanged root Dockerfile builds workspace sources with Node 24 and Vite, then copies the app into nginx., step "build"
- [accepted] Smoke test of `excalidraw`: HTTP GET on port 80, path `/`, expects 200 and the text "Excalidraw Whiteboard" - Fixed title from excalidraw-app/index.html:5. Rendering is checked separately by Chromium.
- [observed] `excalidraw`, built from this checkout: established - step "build" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:2495e2b41d4f90a33bbda720c469878615ea7cbd6f8b3fae330cd9fca340b6fd
- [observed] `excalidraw`, runnable manifest: established - the registry of this run returned sha256:2dd44e2e501fe201efa2c7f9a38748a1ed902931dfb0c675a20c4229822b0a02
- [observed] `excalidraw`, smoke test: established - GET :80/ answered 200 with the text "Excalidraw Whiteboard" from sha256:2dd44e2e501fe201efa2c7f9a38748a1ed902931dfb0c675a20c4229822b0a02
- [observed] `excalidraw`: the builder wrote an index, `sha256:2495e2b41d4f90a33bbda720c469878615ea7cbd6f8b3fae330cd9fca340b6fd`; the manifest that runs on linux/arm64 is `sha256:2dd44e2e501fe201efa2c7f9a38748a1ed902931dfb0c675a20c4229822b0a02`
- [accepted] Outside the accepted scope: `packages/* (standalone artifacts)` - The owner excludes the npm packages and their release from this pipeline.
- [accepted] Outside the accepted scope: `examples/with-nextjs` - The owner excludes the examples from this pipeline.
- [accepted] Outside the accepted scope: `examples/with-script-in-browser` - The owner excludes the examples from this pipeline.
- [accepted] Outside the accepted scope: `dev-docs` - The owner excludes the documentation site from this pipeline.
- [accepted] Outside the accepted scope: `scripts/stats` - The owner excludes the performance figures from this pipeline.
- [accepted] Outside the accepted scope: `crowdin.yml and locale maintenance` - The owner excludes the translations from this pipeline.
- [accepted] Outside the accepted scope: `docker-compose.yml` - The owner excludes Docker Compose from this pipeline.
- [accepted] Outside the accepted scope: `firebase-project` - The owner excludes Firebase from this pipeline.
- [declined] Dockerfile changes: It is built with the project's own 'Dockerfile', unchanged.
- [declined] Browser in the application image: The browser and its driver are not in it.

## Tests and code quality

- [accepted] `workspace` (analysis, mandatory): step "install" - Node 22, pinned pnpm and a frozen install are prerequisites for all workspace checks.
- [observed] `workspace`: established
- [accepted] `formatter` (analysis, mandatory): step "format"
- [observed] `formatter`: established
- [accepted] `eslint` (analysis, mandatory): step "eslint"
- [observed] `eslint`: established
- [accepted] `typecheck` (analysis, mandatory): step "typecheck"
- [observed] `typecheck`: established
- [accepted] `vitest` (test, mandatory): step "tests", scopes full-suite - Vitest JUnit can hide a passed retry. The mandatory single-attempt reporter checks the same run.
- [observed] `vitest`: established - full-suite: 3340 ran, 0 failed, 48 skipped
- [accepted] `single-attempt` (analysis, mandatory): step "tests" - Reject configured retries or repeats and observed reruns in the full Vitest invocation.
- [observed] `single-attempt`: established
- [accepted] `drawing-board` (analysis, mandatory): step "browser" - Chromium must draw a rectangle and show new ink on all four sides in the composited viewport of the tested digest.
- [observed] `drawing-board`: established
- [declined] `coverage` (analysis): The project's own workflows go on measuring them.
- [declined] `bundle-size` (analysis): The project's own workflows go on measuring them.

## Security evidence

- [accepted] `sbom-excalidraw` (sbom, advisory): step "sbom-excalidraw", image excalidraw, scope final-image
- [observed] `sbom-excalidraw`: established - names sha256:2dd44e2e501fe201efa2c7f9a38748a1ed902931dfb0c675a20c4229822b0a02, the runnable manifest of image excalidraw (spdx)
- [declined] `image-vulnerabilities` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: There is no release signature or independent build-service provenance.
- [accepted] Not available: The final-image inventory excludes build stages and may miss bundled JavaScript dependencies.
- [accepted] Not available: No vulnerability or secret scan runs. Production readiness is unproven.
- [accepted] Publication: The image stays in the disposable registry of the run, and nothing is deployed.

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
- [declined] Publication and deployment: The image stays in the disposable registry of the run, and nothing is deployed.
