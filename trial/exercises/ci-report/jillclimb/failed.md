# Project card: jillclimb-web

Rendered by ci/esz/check.py 0.1.6 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**FAILED**, exit 1. Mandatory results: 1 failed.

- [observed] Revision: `4d8d409ae38a69dec0798c9632fa04ec69c652db`, clean tree
- [observed] Image `jillclimb-web`: `sha256:c0782dabad793d93022f49ff611879c582434b74d2c177a7d889da6e06c468ef`, built from this checkout
- [observed] Changed since acceptance: `ci/web/Dockerfile`
- [declined] Checks that are switched off: `image-scan`

### First blocker: check `image-browser` failed

- [accepted] Expected: step "image-browser" exits 0, and in `image-browser` at least one test runs and none fails
- [observed] What happened: step "image-browser" exited 1
- [observed] What happened: image-browser: 3 ran, 2 failed, 0 skipped: `image-browser.every file of the built site is served unchanged and with its type`, `image-browser.the console of the page computes 6 * 7`
- [observed] Evidence: `ci-out/steps/image-browser/log.txt`, `ci-out/reports/image-browser.xml`

To reproduce, run `ci/verify` in a new clone of this revision. It needs Git, Docker and Python 3.9 or later; the record names: docker, git, python 3.12.

To repeat only step "image-browser", in a checkout where `ci/verify` has just run. It may need a value that only a run has, such as `ESZ_IMAGE_DIGEST`, and then the whole run is the way:

```sh
sh -c 'sh ci/web/toolbox.sh browser'
```

### Advisory: these do not fail the run

- [observed] Check `browser-test` failed: step "browser-test" exited 3; browser-test: 1 ran, 1 failed, 0 skipped: `bin/web/browser_test`. See `ci-out/steps/browser-test/log.txt`, `ci-out/reports/browser_test.xml`

The paths are in the checkout of the run. In GitHub Actions those under `ci-out/` are in the artifact `esz-ci-out`.

## Identity

- [accepted] Unit: `jillclimb-web` at `bin/web`, built with Bazel 9.3.3 (.bazelversion), identified by bin/web/BUILD.bazel:165, browser_site(name = "site")
- [observed] Revision: `4d8d409ae38a69dec0798c9632fa04ec69c652db`, clean tree
- [observed] Subject of this run: other - no subject was passed to the body
- [observed] This run: NOT established - 1 mandatory result(s), listed under Result

## Flow

- [accepted] Mainline: `main`
- [declined] Release lines: none
- [accepted] A pull request is verified only

## Versioning

- [accepted] Rule: `revision` - the commit is the only identity, and there is no version
- [observed] Tags at this commit: none
- [observed] Version of this run: no version: the rule is revision, and the commit is the identity

## Containerisation

- [accepted] Images in scope: 1 (`jillclimb-web`); units outside the accepted scope: 7
- [accepted] Image `jillclimb-web`: from `ci-out/image`, identified by bin/web/BUILD.bazel:165, the site that ci/web/toolbox.sh exports for ci/web/Dockerfile; builder: ci/web/Dockerfile, which copies the site that Bazel built onto a pinned static web server, step "image"
- [accepted] Smoke test of `jillclimb-web`: HTTP GET on port 8080, path `/`, expects 200 and the text "A REPL you can rewind" - The heading of the intro, bin/web/index.html:253. It does not show that the engine works: the check image-browser does.
- [observed] `jillclimb-web`, built from this checkout: established - step "image" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:ffa42844a6f71a9fdb787bde7f955768f8086aae34ef99dff623924ced759860
- [observed] `jillclimb-web`, runnable manifest: established - the registry of this run returned sha256:c0782dabad793d93022f49ff611879c582434b74d2c177a7d889da6e06c468ef
- [observed] `jillclimb-web`, smoke test: established - GET :8080/ answered 200 with the text "A REPL you can rewind" from sha256:c0782dabad793d93022f49ff611879c582434b74d2c177a7d889da6e06c468ef
- [observed] `jillclimb-web`: the builder wrote an index, `sha256:ffa42844a6f71a9fdb787bde7f955768f8086aae34ef99dff623924ced759860`; the manifest that runs on linux/arm64 is `sha256:c0782dabad793d93022f49ff611879c582434b74d2c177a7d889da6e06c468ef`
- [accepted] Outside the accepted scope: `the interpreters by themselves (//jillclimb, //willclimb, //lib, //extensions)` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `the command line program (//bin)` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `the conformance suites and their report (//tests/conformance)` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `the benchmarks (//tests/benchmarks)` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `coverage (//build/coverage)` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `the formatters (mise run format, and the rustfmt and Clippy checks)` - the owner: "These are not part of this pipeline"
- [accepted] Outside the accepted scope: `the public demo (.agents/skills/public-demo)` - the owner: "These are not part of this pipeline"

## Tests and code quality

- [accepted] `web-test` (test, mandatory): step "web-test", scopes web-test - Bazel reports the target as one case. The step also fails unless the log of the test counts at least one passed case.
- [observed] `web-test`: established - web-test: 1 ran, 0 failed, 0 skipped
- [accepted] `site-test` (test, mandatory): step "site-test", scopes site-test - Bazel reports the target as one case. The script prints no count of its own.
- [observed] `site-test`: established - site-test: 1 ran, 0 failed, 0 skipped
- [accepted] `browser-test` (test, advisory): step "browser-test", scopes browser-test - Bazel reports the target as one case. The step also fails unless the log of the test counts at least one passed case. After the first run, the owner changed browser_test from mandatory to advisory at this pin. Six failures reproduced independently on arm64 Linux in the upstream checkout. The exce...
- [observed] `browser-test`: failed - browser-test: 1 ran, 1 failed, 0 skipped; step "browser-test" exited 3; scope browser-test: 1 failed: bin/web/browser_test
- [accepted] `image-browser` (test, mandatory): step "image-browser", scopes image-browser - One container of the tested digest: GET /, every file of the site, then 6 * 7 through the console of the page.
- [observed] `image-browser`: failed - image-browser: 3 ran, 2 failed, 0 skipped; step "image-browser" exited 1; scope image-browser: 2 failed: image-browser.every file of the built site is served unchanged and with its type, image-browser.the console of the page computes 6 * 7

## Security evidence

- [accepted] `sbom` (sbom, advisory): step "sbom", image jillclimb-web, scope final-image - It lists what Syft recognises in the image. The parts compiled into the engine and the bundled scripts are listed in NOTICES.txt of the site.
- [observed] `sbom`: established - names sha256:c0782dabad793d93022f49ff611879c582434b74d2c177a7d889da6e06c468ef, the runnable manifest of image jillclimb-web (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: a signature and a provenance attestation, because nothing is published
- [accepted] Not available: a scan of the image for vulnerabilities, which the owner declined
- [accepted] Not available: production readiness
- [accepted] Publication: None. The image stays in the disposable registry of the run, and nothing is deployed.

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: `ci/web/Dockerfile` (generated, changed)
