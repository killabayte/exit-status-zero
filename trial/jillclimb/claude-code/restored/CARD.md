# Project card: jillclimb-web

Rendered by ci/esz/check.py 0.1.3 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Identity

- [accepted] Unit: `jillclimb-web` at `bin/web`, built with Bazel 9.3.3 (.bazelversion), identified by bin/web/BUILD.bazel:165, browser_site(name = "site")
- [observed] Revision: `be22ef362d0f7e378b5dd7da691a51db04744e42`, clean tree
- [observed] Subject of this run: other - no subject was passed to the body
- [observed] This run: every mandatory check and the three results of every image are established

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
- [observed] `jillclimb-web`, built from this checkout: established - step "image" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:96fe1b1db2200d176cec2ed9d0d7982c908d0807728c89bcdddd026e015209e0
- [observed] `jillclimb-web`, runnable manifest: established - the registry of this run returned sha256:96bb11cb64fdf43cdc083ce1b59be8f591131e341e90b1f9290dcd36ecefbf22
- [observed] `jillclimb-web`, smoke test: established - GET :8080/ answered 200 with the text "A REPL you can rewind" from sha256:96bb11cb64fdf43cdc083ce1b59be8f591131e341e90b1f9290dcd36ecefbf22
- [observed] `jillclimb-web`: the builder wrote an index, `sha256:96fe1b1db2200d176cec2ed9d0d7982c908d0807728c89bcdddd026e015209e0`; the manifest that runs on linux/arm64 is `sha256:96bb11cb64fdf43cdc083ce1b59be8f591131e341e90b1f9290dcd36ecefbf22`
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
- [observed] `image-browser`: established - image-browser: 3 ran, 0 failed, 0 skipped

## Security evidence

- [accepted] `sbom` (sbom, advisory): step "sbom", image jillclimb-web, scope final-image - It lists what Syft recognises in the image. The parts compiled into the engine and the bundled scripts are listed in NOTICES.txt of the site.
- [observed] `sbom`: established - names sha256:96bb11cb64fdf43cdc083ce1b59be8f591131e341e90b1f9290dcd36ecefbf22, the runnable manifest of image jillclimb-web (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: a signature and a provenance attestation, because nothing is published
- [accepted] Not available: a scan of the image for vulnerabilities, which the owner declined
- [accepted] Not available: production readiness
- [accepted] Publication: None. The image stays in the disposable registry of the run, and nothing is deployed.

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
