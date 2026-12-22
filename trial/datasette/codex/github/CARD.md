# Project card: datasette

Rendered by ci/esz/check.py 0.1.2 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Identity

- [accepted] Unit: `datasette` at `.`, built with pip and setuptools.build_meta, identified by pyproject.toml:1-5,54-58,96-107
- [observed] Revision: `08199947dc35776b09f6b75f0ec0573807c3a6b5`, clean tree
- [observed] Subject of this run: pull-request `refs/remotes/pull/2/merge` - Git confirms that refs/remotes/pull/2/merge points at the checked-out commit
- [observed] This run: every mandatory check and the three results of every image are established

## Flow

- [accepted] Mainline: `main`
- [declined] Release lines: none
- [accepted] A pull request is verified only
- [declined] Release lines including 0.65.x: The branch 0.65.x is maintained and stays outside this pipeline.

## Versioning

- [accepted] Rule: `semver-tag` - an annotated tag made of the prefix "" and a complete SemVer 2.0.0 version binds that version in a run whose subject is the tag
- [observed] Tags at this commit: none
- [observed] Version of this run: no version: a version is bound only in a run whose subject is a tag

## Containerisation

- [accepted] Images in scope: 1 (`datasette`); units outside the accepted scope: 3
- [accepted] Image `datasette`: from `.`, identified by pyproject.toml:54-55 and ci/Dockerfile:9-19; builder: Docker builds ci/Dockerfile from the root checkout and installs the local project with pip., step "build"
- [accepted] Smoke test of `datasette`: HTTP GET on port 8001, path `/`, expects 200 and the text "Recently visited" - Use the image default command with no database file or supplied secret.
- [observed] `datasette`, built from this checkout: established - step "build" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:7b202dc11784ed680c79cca70506277b97a97d243ca2ebcd8f7a109d115b31b3
- [observed] `datasette`, runnable manifest: established - the registry of this run returned sha256:8ff9ecd12949eaae95482074152a564c6f0fa136f83123d3ffd870bd15e8c540
- [observed] `datasette`, smoke test: established - GET :8001/ answered 200 with the text "Recently visited" from sha256:8ff9ecd12949eaae95482074152a564c6f0fa136f83123d3ffd870bd15e8c540
- [observed] `datasette`: the builder wrote an index, `sha256:7b202dc11784ed680c79cca70506277b97a97d243ca2ebcd8f7a109d115b31b3`; the manifest that runs on linux/amd64 is `sha256:8ff9ecd12949eaae95482074152a564c6f0fa136f83123d3ffd870bd15e8c540`
- [accepted] Outside the accepted scope: `demos/apache-proxy` - The owner chose only the application at the repository root.
- [accepted] Outside the accepted scope: `docs` - The documentation belongs to the project’s own CI.
- [accepted] Outside the accepted scope: `CodeMirror bundle (package.json)` - Only the root application is in scope. It packages the checked-in browser assets.

## Tests and code quality

- [accepted] `test-not-serial` (test, mandatory): step "test-not-serial", scopes not-serial
- [observed] `test-not-serial`: established - not-serial: 5156 ran, 0 failed, 373 skipped, and 161 more counted than listed by pytest, as with subtests (surplus per report, added up)
- [accepted] `test-serial` (test, mandatory): step "test-serial", scopes serial
- [observed] `test-serial`: established - serial: 41 ran, 0 failed, 0 skipped
- [accepted] `ruff` (analysis, advisory): step "ruff"
- [observed] `ruff`: established
- [declined] Other Python versions, Windows, old SQLite versions, the browser tests, the two shell scripts of the Test workflow, coverage, Black, Prettier, cog, blacken-docs and the spelling check: These belong to the project's own CI and are not part of this pipeline.

## Security evidence

- [accepted] `sbom-datasette` (sbom, advisory): step "sbom-datasette", image datasette, scope final-image
- [observed] `sbom-datasette`: established - names sha256:8ff9ecd12949eaae95482074152a564c6f0fa136f83123d3ffd870bd15e8c540, the runnable manifest of image datasette (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: No signature or build-service provenance attestation is produced.
- [accepted] Not available: No vulnerability or secret scan is performed.
- [accepted] Not available: Production readiness is not established.
- [accepted] Publication: None. The image stays in the disposable registry of the run.

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: `.github/workflows/test.yml` (input, missing)
- [declined] The package on PyPI: This belongs to the project's own CI and is not part of this pipeline.
