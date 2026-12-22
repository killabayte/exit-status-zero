# The record: `.esz/project.json`

The record holds the choices that were accepted for one repository. It is strict JSON and it is never executed: the
commands live in `ci/verify`. `ci/esz/project.schema.json` is the authority on its fields, and
`python3 ci/esz/check.py validate` refuses an unknown field, a name used twice and an unknown mode, with the path of
the field.

| Field | Filled by | What it holds |
| --- | --- | --- |
| `schema`, `generated_by` | `esz-init` | The format, and the versions of the skills and of the copied templates |
| `unit` | `esz-study` | The unit the pipeline builds: an application, or the root of a build of several modules |
| `prerequisites` | `esz-study` | What must exist where the body runs, each name once |
| `requirements` | `esz-choices` | What the owner confirmed, in the owner's words |
| `flow`, `version` | `esz-flow-versioning` | The mainline, the release lines and the version rule |
| `steps` | `esz-init` | One entry per producer, in the order of `ci/verify`, with the exact command text |
| `checks` | `esz-checks`, `esz-security` | Tests and analysis; SBOMs and scans. Each with its mode |
| `images` | `esz-image` | The images the pipeline promises, at least one, each with its step and smoke test |
| `out_of_scope` | `esz-choices` | Units the owner left out, with the reason. Optional |
| `security` | `esz-security` | The evidence that cannot be had, and the limits on publication |
| `declined` | `esz-choices` | What the owner declined that is not a check |

Rules that tie the fields together:

- A step name is unique, and every `step` that a check or an image names exists in `steps`.
- A check that is not `off` names its step. A check that is `off` has a `reason`.
- A test check has `scopes`, each with report locations of its own, and no `reports` beside them. A report location
  is named once in the whole record, and it is a path inside the repository.
- An SBOM check names its `image`. One that is not `off` also names its `scope` and has exactly one report; one
  that is `off` has neither. No other kind of check names them.
- An image name is unique and is the repository of that image in the registry of a run. Several images may name one
  step, which then builds them all.
- The rule `semver-tag` has a `tag_prefix`, which may be empty.

## An example

A repository with two services that one command tests and one command builds. A third unit was left out by the
owner, the SBOMs are advisory and the scan is declined. This record is the one the tests of the skills run
(`skills/tests/fixtures/services`).

```json
{
  "schema": "esz.project/1",
  "generated_by": {
    "skills": "0.1.3",
    "templates": "0.1.3"
  },
  "unit": {
    "name": "services",
    "path": ".",
    "build_tool": "none, one Python file per service",
    "identified_by": "build.sh and the Dockerfile at the root, which build one image per service"
  },
  "prerequisites": [
    {
      "name": "python",
      "version": "3.12"
    },
    {
      "name": "docker"
    }
  ],
  "requirements": [
    "Every change ends in one image per service in scope, and each answers on its own path."
  ],
  "flow": {
    "mainline": "main",
    "release_lines": [],
    "pull_requests": "verify-only"
  },
  "version": {
    "rule": "revision"
  },
  "steps": [
    {
      "name": "tests",
      "command": "python3 run_tests.py",
      "note": "One command tests every module and stops at the first module that fails."
    },
    {
      "name": "build",
      "command": "sh build.sh",
      "note": "One command builds the image of every service in scope."
    },
    {
      "name": "sbom-owners",
      "command": "docker run --rm --network \"container:$ESZ_REGISTRY_CONTAINER\" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan \"registry:localhost:5000/owners@$ESZ_IMAGE_DIGEST\" --quiet --output spdx-json > ci-out/reports/owners.spdx.json"
    },
    {
      "name": "sbom-vets",
      "command": "docker run --rm --network \"container:$ESZ_REGISTRY_CONTAINER\" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan \"registry:localhost:5000/vets@$ESZ_IMAGE_DIGEST\" --quiet --output spdx-json > ci-out/reports/vets.spdx.json"
    }
  ],
  "checks": [
    {
      "name": "unit-tests",
      "kind": "test",
      "mode": "mandatory",
      "step": "tests",
      "scopes": [
        {
          "name": "owners",
          "reports": [
            "owners/build/test-reports/TEST-*.xml"
          ]
        },
        {
          "name": "vets",
          "reports": [
            "vets/build/test-reports/TEST-*.xml"
          ]
        }
      ]
    },
    {
      "name": "sbom-owners",
      "kind": "sbom",
      "mode": "advisory",
      "step": "sbom-owners",
      "image": "owners",
      "reports": [
        "ci-out/reports/owners.spdx.json"
      ],
      "scope": "final-image"
    },
    {
      "name": "sbom-vets",
      "kind": "sbom",
      "mode": "advisory",
      "step": "sbom-vets",
      "image": "vets",
      "reports": [
        "ci-out/reports/vets.spdx.json"
      ],
      "scope": "final-image"
    },
    {
      "name": "image-scan",
      "kind": "scan",
      "mode": "off",
      "reason": "declined for the fixture"
    }
  ],
  "images": [
    {
      "name": "owners",
      "path": "owners",
      "identified_by": "owners/app.py, which build.sh builds with SERVICE=owners",
      "builder": "the shared Dockerfile at the root, run by build.sh",
      "step": "build",
      "smoke": {
        "kind": "http",
        "port": 8080,
        "path": "/owners",
        "status": 200,
        "contains": "the owners service of the esz fixture",
        "timeout_seconds": 20
      }
    },
    {
      "name": "vets",
      "path": "vets",
      "identified_by": "vets/app.py, which build.sh builds with SERVICE=vets",
      "builder": "the shared Dockerfile at the root, run by build.sh",
      "step": "build",
      "smoke": {
        "kind": "http",
        "port": 8080,
        "path": "/vets",
        "status": 200,
        "contains": "the vets service of the esz fixture",
        "timeout_seconds": 20,
        "env": [
          "STANDALONE=1"
        ],
        "note": "probed alone: without a discovery server the service starts only with STANDALONE=1"
      }
    }
  ],
  "out_of_scope": [
    {
      "unit": "gateway",
      "reason": "it needs both services to answer, and the fixture probes each image alone"
    }
  ],
  "security": {
    "unavailable": [
      "a signature, because nothing is published"
    ],
    "publication": "none, the images stay in the disposable registry of the run"
  },
  "declined": []
}
```

The body that belongs to it, `ci/verify`, has the same commands, character for character:

```sh
esz_begin

esz_step tests 'python3 run_tests.py'

esz_registry
esz_step build 'sh build.sh'

esz_image_push owners
esz_image_digest owners
esz_smoke owners
esz_step sbom-owners 'docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/owners@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/owners.spdx.json'

esz_image_push vets
esz_image_digest vets
esz_smoke vets
esz_step sbom-vets 'docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/vets@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/vets.spdx.json'

esz_finish
```

For each image the order is fixed: push, digest, smoke, and then the steps that need `$ESZ_IMAGE_DIGEST`, which
always belongs to the image that was resolved last.
