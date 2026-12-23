# Project card: datasette

Rendered by ci/esz/check.py 0.1.6 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**FAILED**, exit 1. Mandatory results: 1 failed.

- [observed] Revision: `9054809ea70de3fe3493497edc389e5d1b76f8a3`, clean tree
- [observed] Image `datasette`: `sha256:4a4714962179001baa4fa9a10e6cd957706ed1913b6b24850cd5c441061a3671`, built from this checkout
- [declined] Checks that are switched off: `image-scan`

### First blocker: the smoke test of image `datasette` failed

- [accepted] Expected: GET `/` on port 8001 answers 200 with the text `Recently visited`
- [observed] What happened: it answered 200, and that text is not in the answer (attempts: 59, seconds: 61)
- [observed] Evidence: `ci-out/images/datasette/smoke.log`

To reproduce, run `ci/verify` in a new clone of this revision. It needs Git, Docker and Python 3.9 or later; the record names: python 3.14, gcc, docker, git.

To repeat only this, in a checkout where `ci/verify` has just run. It builds the image again, so the digest may differ:

```sh
export ESZ_REGISTRY=localhost ESZ_TAG=esz-again
export ESZ_PLATFORM="$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}')"
sh -c 'docker build --no-cache --file ci/Dockerfile --tag "$ESZ_REGISTRY/datasette:$ESZ_TAG" .' &&
  docker run --rm --pull never --publish 127.0.0.1:8001:8001 localhost/datasette:esz-again
```

In a second terminal, while it runs (if it stops at once, the first one shows what it said):

```sh
curl --include http://127.0.0.1:8001/
```

The paths are in the checkout of the run. In GitHub Actions those under `ci-out/` are in the artifact `esz-ci-out`.

## Identity

- [accepted] Unit: `datasette` at `.`, built with pip with setuptools, identified by pyproject.toml:1-2, with the console script datasette at pyproject.toml:54-55
- [observed] Revision: `9054809ea70de3fe3493497edc389e5d1b76f8a3`, clean tree
- [observed] Subject of this run: other - no subject was passed to the body
- [observed] This run: NOT established - 1 mandatory result(s), listed under Result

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
- [observed] `datasette`, built from this checkout: established - step "image" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:b14e61fcfe212ea91311a785aab0b966151bc5a2b19377c395202e53f4fd109f
- [observed] `datasette`, runnable manifest: established - the registry of this run returned sha256:4a4714962179001baa4fa9a10e6cd957706ed1913b6b24850cd5c441061a3671
- [observed] `datasette`, smoke test: NOT established - GET :8001/ answered 200; expected 200 with the text "Recently visited"
- [observed] `datasette`: the builder wrote an index, `sha256:b14e61fcfe212ea91311a785aab0b966151bc5a2b19377c395202e53f4fd109f`; the manifest that runs on linux/arm64 is `sha256:4a4714962179001baa4fa9a10e6cd957706ed1913b6b24850cd5c441061a3671`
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
- [observed] `sbom-datasette`: established - names sha256:4a4714962179001baa4fa9a10e6cd957706ed1913b6b24850cd5c441061a3671, the runnable manifest of image datasette (spdx)
- [declined] `image-scan` (scan): We do not want a scan in this pipeline.
- [accepted] Not available: a signature or a provenance attestation, because nothing is published
- [accepted] Not available: a statement about known vulnerabilities in the image, because the scan is declined
- [accepted] Not available: production readiness
- [accepted] Publication: none, the image stays in the disposable registry of the run

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its image into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
