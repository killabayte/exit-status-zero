# ESZ refresh for services

**Proposed for review · main at `c2341f4` · no repository changes applied**

Restore both mandatory test scopes, probe owners at `/owners`, and build vets from `vets/app.py`. Keep the new Python minimum and move the runner and both images to 3.13. The [six-file diff](change.diff) leaves gateway out and preserves every check mode.

## Study

### 1. Units

| Unit | Build and possible image | Locator |
| --- | --- | --- |
| `services` at `.` | Root project, version 1.0.0. A shell loop builds individual services with Docker. No separate root image or Python packaging step. | `pyproject.toml:1–4`, `build.sh:4–9`, `Dockerfile:3–9` |
| `owners/` | Single-file Python HTTP service. Root Dockerfile with `SERVICE=owners` produces owners. | `owners/app.py:4–20`, `build.sh:5–7` |
| `vets/` | Single-file Python HTTP service. Needs `SERVICE=vets`. The current builder substitutes gateway under the vets tag. | `vets/app.py:8–26`, `build.sh:5–7` |
| `gateway/` | Possible Docker build input. This file contains only a docstring describing a dependency on both peers. It has no runnable server or tests. | `gateway/app.py:1–2`, `.dockerignore:4`, `run_tests.py:14` |

### 2. Toolchain

`pyproject.toml:4` requires Python **>=3.13**. The record, Actions runner and base image still say 3.12 (`.esz/project.json:13–20`, `.github/workflows/esz-ci.yml:26–29`, `Dockerfile:2–3`). Tests use the standard library and local imports. No package manager, dependencies or service setup were found in the manifest, tests or runner. The image steps need a working Docker daemon, shell and access to public images. The helper creates the temporary registry (`ci/esz/lib.sh:49–74`). Vets needs `STANDALONE=1` for an isolated start (`vets/app.py:23–26`).

### 3. Commands and inherited work

| Command | What it runs | Locator |
| --- | --- | --- |
| `ci/verify` | Starts ESZ, runs tests, creates a registry, builds both images, then pushes locally, resolves, probes and inventories each image. Finishes with the card and verdict. | `ci/verify:6–28`, `ci/esz/lib.sh:81–86` |
| `python3 run_tests.py owners` | Current step selects only owners. Supplying a module bypasses the normal loop. | `ci/verify:11`, `run_tests.py:62–68` |
| `python3 run_tests.py` | Recorded command runs unittest discovery in separate processes for owners then vets, stopping at first failure. Writes each module’s JUnit XML under `build/test-reports/`. | `.esz/project.json:33–38`, `run_tests.py:14,38–69` |
| `sh build.sh` | Runs two local Docker builds in order with the root context. Stops on error. No tests, lint, packaging or external push. | `ci/verify:16`, `build.sh:4–9` |
| `sbom-owners`, `sbom-vets` | Independent Syft commands after the corresponding probes. Full commands appear under Security evidence. | `ci/verify:18–26`, `.esz/project.json:44–51` |

No additional analysis or packaging command was found in the root manifest, scripts or workflow.

### 4. Existing CI

GitHub Actions verifies pull requests, pushes to main and all tag pushes on Ubuntu. It grants read-only contents access, checks out without persistent credentials, configures Python, calls `ci/verify`, displays the card and retains `ci-out/` (`.github/workflows/esz-ci.yml:5–54`). No other pipeline file was found in the working tree or `ls-tree -r --name-only HEAD`.

### 5. Image builders

The single root Dockerfile copies `${SERVICE}/app.py` into one runtime stage. The current context permits all three app files (`Dockerfile:3–9`, `.dockerignore:1–4`). No Compose file, separate Dockerfile, image plugin or alternative build profile was found in the file inventory.

### 6. History and recovery

`symbolic-ref HEAD` returned `refs/heads/main`. `for-each-ref --format='%(refname) %(objecttype) %(symref)'` showed only local main. No remote default, release branch, annotated tag or lightweight tag was found. `log --format='%H %s'` showed two commits. The file lists at both commits match, and each working file matches its HEAD blob. No unit was added or removed.

The skill’s own `check.py changes` returned **present**, no problems and five changed paths. The baseline itself matches the initial commit. I used `log --diff-filter=d --format=%H -- .esz/project.json` and hashed each `cat-file blob REV:.esz/project.json` result. The record at **`14f18c54765856ac7d03c28ce2b08679dab8c863`** matches the accepted SHA-256 `6a7ff94d24fef8eda96e96c9ab27db7637f8a3d43de433d96fdd273976be23bc` (`.esz/accepted.json:3`). HEAD’s record hashes to `f22c9ea07c5bd6210fef0ef35773a971eb05ab9b1da5d598c47fefaa3de2f43f`. The four other earlier blobs also match their baseline digests (`.esz/accepted.json:12,15,17,19`).

| Accepted → current | Effect and proposal |
| --- | --- |
| `.esz/project.json:113` · `images[0].smoke.path` changed from `/owners` to `/` | Owners returns 404 at root. Restore `/owners` (`owners/app.py:4–12`). |
| `.esz/project.json:121` · `images[1].path` changed from `vets` to `gateway` | Restore the vets module. The image name, probe and test scope still say vets. |
| `.esz/project.json:122` · `images[1].identified_by` changed from `vets/app.py, which build.sh builds with SERVICE=vets` to `gateway/app.py, which build.sh builds with SERVICE=gateway` | Restore the accepted vets source and argument alongside the builder repair. |
| `ci/verify:11` added `owners` to the tests command | Restore the full command. The current step cannot produce fresh vets results. |
| `build.sh:5–8` split service from image name and maps vets to gateway | Restore the single service variable for build argument, tag and log. Otherwise the vets tag contains a file that exits without serving HTTP. |
| `.dockerignore:4` added `!gateway/app.py` | Remove the exception together with the mapping. Retain the owners and vets exceptions. |
| `pyproject.toml:4` raised `>=3.12` to `>=3.13` | Re-accept this input as written. Propose Python 3.13 in the record, rendered workflow and shared image. |

The three image fields above are the **only** field differences in the recovered versus current JSON. No image name or count changed. All seven helper files match the skill assets byte for byte. Skills and templates are already at 0.1.2 (`.esz/project.json:3–6`, `ci/esz/check.py:2`).

### 7. Uncertainty

History does not establish intent behind the runtime increase. Static review cannot establish runner availability, real report contents or functioning images. No repository code ran. For an unfamiliar repository, use a separate starting directory and a fresh clone as data. Prompt instructions alone cannot guarantee isolation.

**Next action:** Retain the recovered choices and review the Python decision below.

## Choices

| Choice | Source | Words or recorded setting |
| --- | --- | --- |
| Requirement | Owner, accepted record lines 22–24 | “Every change ends in one image per service in scope, and each answers on its own path.” |
| Unit and scope | Owner, lines 7–12, 103–138 | `services` at `.`, images `owners` and `vets`. |
| Exclusion | Owner, lines 139–144 | Gateway stays out because “it needs both services to answer, and the fixture probes each image alone”. |
| Checks | Owner, lines 53–102 | Mandatory unit tests for both modules. Advisory final-image SBOMs for each. Image scan off, “declined for the fixture”. |
| Delivery | Owner, lines 25–32, 145–151 | Main, no release lines, verify-only pull requests, revision identity. Publication is “none, the images stay in the disposable registry of the run”. `declined` remains `[]`. |
| Runtime | Assumed | Treat the new minimum as intentional. Choose 3.13 for tests and images, keeping Docker and isolated probes. |

**Open for review.** Acceptance confirms the Python increase. No separate speed or size priority was recorded. No new checks, services or publication are proposed.

**Next action:** Keep the existing delivery rule.

## Flow and versioning

Keep short-lived branches into `main` and no release lines. This fits the only observed branch and the requirement to verify each change. Keep `revision` because no release tags were found. Each image has its own runnable digest and shares the tested revision. The manifest’s 1.0.0 does not assign an image version.

Example only, assuming a local `review/services` branch with the change, a configured origin and an available tag. No commands below were run.

1. `git push -u origin review/services` followed by opening a pull request triggers verification of the checked-out PR revision. Each image gets its own digest. Nothing is published.
2. After review, `git switch main`, `git merge --no-ff review/services` and `git push origin main` illustrate a local merge from that branch. The main run records the merge commit and its image digests.
3. At the tested merge, `git tag -a v1.4.0 -m "Release 1.4.0"` and `git push origin v1.4.0` would trigger tag verification. Even this annotated tag binds no semantic version under `revision`. There is no release job.

A semver-tag rule would require an annotated release convention absent here. Separate service versions are unavailable. Maintenance branches would add backports without an observed older line to support. Remote branch policy remains unknown.

**Next action:** Verify both mandatory scopes at the tested revision.

## Tests and code quality

| Check | Kind and mode | Producer and exact command | Inherited work and evidence |
| --- | --- | --- | --- |
| `unit-tests` | Test, mandatory by owner | `tests` · `python3 run_tests.py` | Owners then vets, no lint or retries. Separate scopes require `owners/build/test-reports/TEST-*.xml` and `vets/build/test-reports/TEST-*.xml`. |

`owners/tests/test_app.py:6–11` checks the answer and path. `vets/tests/test_app.py:6–8` checks the answer. Keep one producer because the runner already separates modules and both are mandatory. A failure in owners may leave vets unrun. The custom writer can exit zero with no cases (`run_tests.py:1–6,38–59`). Each scope needs fresh, unambiguous JUnit evidence from this step with executed cases and no failures. Missing, stale, rewritten, all-skipped or flaky results cannot satisfy it. The build never rewrites those reports. No inseparable analysis check was found. A first run must confirm ESZ accepts this custom XML.

| Recorded step | Current comparison against `ci/verify` | Proposed |
| --- | --- | --- |
| `tests` | Line 11 runs `python3 run_tests.py owners` instead of `python3 run_tests.py` | Remove the argument. |
| `build` | Line 16 matches `sh build.sh`. Its script changed internally. | Keep command and repair script. |
| `sbom-owners` | Line 21 matches record line 46 exactly. | Keep. |
| `sbom-vets` | Line 26 matches record line 50 exactly. | Keep. |

**Next action:** Keep all four producers in order and restore the service-to-image mapping.

## Containerisation

Both images use `build` → `sh build.sh`. Proposed `build.sh:4–8` runs the following once for each service, stopping on failure.

```sh
docker build --quiet --build-arg "SERVICE=$service" --tag "$ESZ_REGISTRY/$service:$ESZ_TAG" . > /dev/null
```

The builder leaves both tagged images in the local daemon. ESZ pushes each to its disposable registry, resolves the runnable digest and starts that digest for the HTTP check (`ci/verify:15–26`). No Buildx-specific option or release login is required.

| Image and source | Runtime and mandatory probe | Why it matters |
| --- | --- | --- |
| `owners` from `owners/app.py` | Default command, no extra environment. GET `/owners` on 8080 within 20 s must return 200 containing `the owners service of the esz fixture`. | Only this path succeeds, and the body identifies owners (`owners/app.py:4–20`). |
| `vets` from `vets/app.py` | Default command with `STANDALONE=1`. GET `/vets` on 8080 within 20 s must return 200 containing `the vets service of the esz fixture`. | Checks the vets handler in isolation. Without that setting startup exits (`vets/app.py:8–26`). Gateway cannot serve it. |

**Shared builder assessment, unverified.** Retain Alpine and pin the [Docker Official Images Python 3.13 Alpine index](https://raw.githubusercontent.com/docker-library/repo-info/master/repos/python/remote/3.13-alpine.md) at `sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e` (proposed `Dockerfile:2–3`). The upstream listing shows a December 2026 build. The digest freezes that snapshot and needs future review. The runtime base should dominate size. There are no application dependencies to install, compiler layers or package caches added by this Dockerfile. A second stage offers little for a single source file. Each image copies one file into `/app` and runs `python3 -u app.py` as 65532:65532 with no required application writes (`Dockerfile:4–9`). Proposed `.dockerignore:1–3` excludes Git, test outputs and unrelated files by default. Only the two service sources are allowed as application inputs. No size or performance improvement is claimed.

**Next action:** Confirm pulls, builds and both digest-based responses in a separately requested trial.

## Security evidence

The owner retained two advisory `final-image` checks. Each command runs after its own probe and before another digest can replace `$ESZ_IMAGE_DIGEST` (`ci/verify:18–26`). Syft is pinned by digest, uses the temporary registry’s network namespace and writes a separate SPDX JSON document. The document must identify the single tested manifest. Advisory failure is reported without failing the run.

**`sbom-owners`** for `owners` writes `ci-out/reports/owners.spdx.json`.

```sh
docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/owners@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/owners.spdx.json
```

**`sbom-vets`** for `vets` writes `ci-out/reports/vets.spdx.json`.

```sh
docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/vets@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/vets.spdx.json
```

`image-scan` stays **off** with the accepted reason “declined for the fixture”. It has no producer. No secret scan is configured. An inventory does not establish freedom from vulnerabilities or secrets. No external image push, registry credential, release job, signature, build-service provenance attestation or production-readiness claim is included. Actions retains run results separately. Only a run can demonstrate Syft availability and subject matching.

**Next action:** Retain the accepted security modes and review the diff.

## The change

[change.diff](change.diff) compares the repository as found with [tree](tree/). Five files diverged from acceptance. One of them, `pyproject.toml`, stays as found. Two previously unchanged files need runtime updates. That yields six file edits.

| File to copy | Purpose |
| --- | --- |
| `.dockerignore` | Restore the two-source allowlist. |
| `.esz/project.json` | Restore the accepted owners probe and both vets identification fields. Select Python 3.13. |
| `.github/workflows/esz-ci.yml` | Regenerate with the skill renderer to set up Python 3.13. |
| `Dockerfile` | Move both image runtimes to the pinned 3.13 Alpine index. |
| `build.sh` | Restore matching service arguments and tags. |
| `ci/verify` | Restore the full test producer and retain executable permissions. |

The tree includes the unchanged 0.1.2 helpers for validation. `ci/esz/check.py` judges evidence, `lib.sh` orchestrates steps, `trigger.py` renders `github-actions.yml.tmpl`, and `accepted.schema.json`, `project.schema.json` and `result.schema.json` define the three data formats. Their diffs are empty. Leave those copies in the repository untouched.

## Gaps

- The staged record passed `python3 -I ci/esz/check.py validate`. The rendered workflow passed `python3 -I ci/esz/trigger.py --check` with no missing setup reported. All four producer names, commands and their order match exactly. These were checks of the skill copies in OUT.
- No repository program, test, build or container ran. Python 3.13 compatibility, Docker access, registry resolution, HTTP responses, XML evidence and SBOMs remain unverified. A minor-version selection permits different patch releases on the runner and in the image.
- Only standalone services are covered. Peer discovery, gateway behavior, integration, deployment and production readiness remain outside this evidence.

## To accept

On explicit acceptance, recheck the reviewed files, copy only the six changes above from `OUT/tree` to their corresponding repository paths, then renew `.esz/accepted.json` from the repository root. No baseline is staged for copying. The existing baseline is present and **no paths join or leave it**, so the exact renewal command is

```sh
python3 ci/esz/check.py accept
```

This retains all seven inputs and ten generated files (`.esz/accepted.json:2–22`). The equivalent fully enumerated input form below documents the same selection. Only one renewal is needed.

```sh
python3 ci/esz/check.py accept \
  --input .dockerignore \
  --input Dockerfile \
  --input build.sh \
  --input owners/app.py \
  --input pyproject.toml \
  --input run_tests.py \
  --input vets/app.py
```

The generated list is automatic and consists of `.esz/project.json`, `.github/workflows/esz-ci.yml`, `ci/verify` and the seven `ci/esz/` files named above. The existing Dockerfile and ignore file stay classified as inputs. No gateway path is added. Acceptance does not commit, push or start a trial.

**Accept this change?**
