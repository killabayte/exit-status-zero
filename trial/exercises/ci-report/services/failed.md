# Project card: services

Rendered by ci/esz/check.py 0.1.6 from .esz/project.json and ci-out/result.json. Each line is marked: [accepted] is a choice in the record, [declined] is a choice not to do something, [observed] is what this run saw.

## Result

**FAILED**, exit 1. Mandatory results: 1 failed.

- [observed] Revision: `0393a9bfb97a97b09f9e4cdf6e1505125c020dcd`, clean tree
- [observed] Image `owners`: `sha256:4f9abab3c3bc18af730ee7eeb4e042ac9c5919eece2fa13c7e0647dda45ff3b5`, built from this checkout
- [observed] Image `vets`: `sha256:0669f5108a6a51c8c4d16cc1aea1c82c098f9c50a88cbbef9e94d5cdaeb00aa2`, built from this checkout
- [declined] Checks that are switched off: `image-scan`

### First blocker: the smoke test of image `vets` failed

- [accepted] Expected: GET `/vets` on port 8080 answers 200 with the text `the vets service of the esz fixture`
- [observed] What happened: GET :8080/vets answered nothing and the container stopped (attempts: 2, seconds: 1)
- [observed] Evidence: `ci-out/images/vets/smoke.log`

To reproduce, run `ci/verify` in a new clone of this revision. It needs Git, Docker and Python 3.9 or later; the record names: python 3.12, docker.

To repeat only this, in a checkout where `ci/verify` has just run. It builds the image again, so the digest may differ:

```sh
export ESZ_REGISTRY=localhost ESZ_TAG=esz-again
export ESZ_PLATFORM="$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}')"
sh -c 'sh build.sh' &&
  docker run --rm --pull never --publish 127.0.0.1:8080:8080 --env STANDALONE=1 localhost/vets:esz-again
```

In a second terminal, while it runs (if it stops at once, the first one shows what it said):

```sh
curl --include http://127.0.0.1:8080/vets
```

The paths are in the checkout of the run. In GitHub Actions those under `ci-out/` are in the artifact `esz-ci-out`.

## Identity

- [accepted] Unit: `services` at `.`, built with none, one Python file per service, identified by build.sh and the Dockerfile at the root, which build one image per service
- [observed] Revision: `0393a9bfb97a97b09f9e4cdf6e1505125c020dcd`, clean tree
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

- [accepted] Images in scope: 2 (`owners`, `vets`); units outside the accepted scope: 1
- [accepted] Image `owners`: from `owners`, identified by owners/app.py, which build.sh builds with SERVICE=owners; builder: the shared Dockerfile at the root, run by build.sh, step "build"
- [accepted] Smoke test of `owners`: HTTP GET on port 8080, path `/owners`, expects 200 and the text "the owners service of the esz fixture"
- [observed] `owners`, built from this checkout: established - step "build" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:4f9abab3c3bc18af730ee7eeb4e042ac9c5919eece2fa13c7e0647dda45ff3b5
- [observed] `owners`, runnable manifest: established - the registry of this run returned sha256:4f9abab3c3bc18af730ee7eeb4e042ac9c5919eece2fa13c7e0647dda45ff3b5
- [observed] `owners`, smoke test: established - GET :8080/owners answered 200 with the text "the owners service of the esz fixture" from sha256:4f9abab3c3bc18af730ee7eeb4e042ac9c5919eece2fa13c7e0647dda45ff3b5
- [accepted] Image `vets`: from `vets`, identified by vets/app.py, which build.sh builds with SERVICE=vets; builder: the shared Dockerfile at the root, run by build.sh, step "build"
- [accepted] Smoke test of `vets`: HTTP GET on port 8080, path `/vets`, expects 200 and the text "the vets service of the esz fixture"; started with the environment `STANDALONE=1` - probed alone: without a discovery server the service starts only with STANDALONE=1
- [observed] `vets`, built from this checkout: established - step "build" ran the accepted command in this checkout, exited 0 and left the image that esz_image_push pushed as sha256:0669f5108a6a51c8c4d16cc1aea1c82c098f9c50a88cbbef9e94d5cdaeb00aa2
- [observed] `vets`, runnable manifest: established - the registry of this run returned sha256:0669f5108a6a51c8c4d16cc1aea1c82c098f9c50a88cbbef9e94d5cdaeb00aa2
- [observed] `vets`, smoke test: NOT established - GET :8080/vets answered nothing and the container stopped; expected 200 with the text "the vets service of the esz fixture"
- [accepted] Outside the accepted scope: `gateway` - it needs both services to answer, and the fixture probes each image alone

## Tests and code quality

- [accepted] `unit-tests` (test, mandatory): step "tests", scopes owners, vets
- [observed] `unit-tests`: established - owners: 2 ran, 0 failed, 0 skipped; vets: 1 ran, 0 failed, 0 skipped

## Security evidence

- [accepted] `sbom-owners` (sbom, advisory): step "sbom-owners", image owners, scope final-image
- [observed] `sbom-owners`: established - names sha256:4f9abab3c3bc18af730ee7eeb4e042ac9c5919eece2fa13c7e0647dda45ff3b5, the runnable manifest of image owners (spdx)
- [accepted] `sbom-vets` (sbom, advisory): step "sbom-vets", image vets, scope final-image
- [observed] `sbom-vets`: established - names sha256:0669f5108a6a51c8c4d16cc1aea1c82c098f9c50a88cbbef9e94d5cdaeb00aa2, the runnable manifest of image vets (spdx)
- [declined] `image-scan` (scan): declined for the fixture
- [accepted] Not available: a signature, because nothing is published
- [accepted] Publication: none, the images stay in the disposable registry of the run

## Delivery readiness

- [observed] Not established. This pipeline verifies one revision and builds its images into a disposable registry; nothing is published, signed or deployed, and production is not examined
- [observed] Changed since acceptance: nothing
