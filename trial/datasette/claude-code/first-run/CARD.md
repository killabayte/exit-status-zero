# Project card: datasette

Rendered by ci/esz/check.py 0.1.0 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Identity

- [accepted] Unit: `datasette` at `.`, built with pip with setuptools, identified by pyproject.toml:1-2, with the console script datasette at pyproject.toml:54-55
- [observed] Revision: `fc6ace37769a99a3012e64dca90d106e55242ece`, clean tree
- [observed] Subject of this run: other - no subject was passed to the body
- [observed] This run: every mandatory check and the three results of every image are established

## Flow

- [accepted] Mainline: `main`
- [declined] Release lines: none
- [accepted] A pull request is verified only
- [declined] release line 0.65.x: This is a decision for this pipeline: the branch 0.65.x is maintained and stays outside it.

## Versioning

- [accepted] Rule: `semver-tag` - an annotated tag made of the prefix "" and a complete SemVer 2.0.0 version binds that version in a run whose subject is the tag
- [observed] Tags at this commit: none
- [observed] Version of this run: no version: a version is bound only in a run whose subject is a tag

## Containerisation

- [accepted] Images in scope: 1 (`datasette`); units outside the accepted scope: 3
- [accepted] Image `datasette`: from `.`, identified by ci/Dockerfile, which installs the package that pyproject.toml defines; builder: ci/Dockerfile, built with docker build from the checkout, step "image"
- [accepted] Smoke test of `datasette`: HTTP GET on port 8001, path `/`, expects 200 and the text "Recently visited" - started with no database file; the expected text is a fixed choice of the owner
- [observed] `datasette`, built from this checkout: established - step "image" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:b5793db9f6a3fd89f434276598673874bcba0fbac66bfb6513b2b972cbeb1434
- [observed] `datasette`, runnable manifest: established - the registry of this run returned sha256:009c3fff6b6c0be6e3ce48de42876249712b34c2bd4ee8e3eb98357e71bdfee5
- [observed] `datasette`, smoke test: established - GET :8001/ answered 200 with the text "Recently visited" from sha256:009c3fff6b6c0be6e3ce48de42876249712b34c2bd4ee8e3eb98357e71bdfee5
- [observed] `datasette`: the builder wrote an index, `sha256:b5793db9f6a3fd89f434276598673874bcba0fbac66bfb6513b2b972cbeb1434`; the manifest that runs on linux/arm64 is `sha256:009c3fff6b6c0be6e3ce48de42876249712b34c2bd4ee8e3eb98357e71bdfee5`
- [accepted] Outside the accepted scope: `demos/apache-proxy` - Unit and image: the one application at the root of the repository.
- [accepted] Outside the accepted scope: `docs` - The documentation belongs to the project's own CI and is not part of this pipeline.
- [accepted] Outside the accepted scope: `the package on PyPI` - It belongs to the project's own CI and is not part of this pipeline.

## Tests and code quality

- [accepted] `tests-not-serial` (test, mandatory): step "tests-not-serial", scopes not-serial - the browser tests are selected and skip themselves without --playwright; passing subtests are not counted as cases, and ci-out/raw/ keeps the report as pytest wrote it
- [observed] `tests-not-serial`: established - not-serial: 5156 ran, 0 failed, 373 skipped
- [accepted] `tests-serial` (test, mandatory): step "tests-serial", scopes serial
- [observed] `tests-serial`: established - serial: 41 ran, 0 failed, 0 skipped
- [accepted] `ruff` (analysis, advisory): step "ruff"
- [observed] `ruff`: established
- [declined] other Python versions, Windows and old SQLite versions: These belong to the project's own CI and are not part of this pipeline.
- [declined] the browser tests: These belong to the project's own CI and are not part of this pipeline.
- [declined] the two shell scripts of the Test workflow: These belong to the project's own CI and are not part of this pipeline.
- [declined] coverage, Black, Prettier, cog, blacken-docs and the spelling check: These belong to the project's own CI and are not part of this pipeline.

## Security evidence

- [accepted] `sbom-datasette` (sbom, advisory): step "sbom-datasette", image datasette, scope final-image
- [observed] `sbom-datasette`: established - names sha256:009c3fff6b6c0be6e3ce48de42876249712b34c2bd4ee8e3eb98357e71bdfee5, the runnable manifest of image datasette (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: a signature or a provenance attestation, because nothing is published
- [accepted] Not available: a statement about known vulnerabilities in the image, because the scan is declined
- [accepted] Not available: production readiness
- [accepted] Publication: none, the image stays in the disposable registry of the run

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
