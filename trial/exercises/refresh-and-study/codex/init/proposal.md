# ESZ CI proposal for minimal

**Pending acceptance.** The proposed pipeline requires the root unit tests and a working image. It builds `minimal` with the existing Dockerfile, resolves the runnable digest in a disposable registry and checks the greeting over HTTP. Compilation and the final-image inventory are advisory. Nothing is published externally.

The staged record and rendered workflow passed static checks. No repository code ran and no repository files changed. The main decision to review is whether the annotated SemVer rule below fits the requested tag format.

## Study

### 1. Units

The only application is `esz-minimal-fixture` at `.` (`pyproject.toml:1–5`). It serves HTTP from `app.py:7–18`. Docker packages the Python source directly (`Dockerfile:2–7`). The root listing, `tests/` and `git ls-tree -r HEAD` show no other modules or manifests. Neither ESZ record was present at the root, so this is an initial setup.

### 2. Toolchain prerequisites

`pyproject.toml:5` requires Python ≥3.12. The proposed runner uses 3.12 to match `Dockerfile:1–2`. No host patch version, package manager, dependencies or service configuration were found in the manifest or file inventory. The tests and application use the standard library (`tests/run_tests.py:5–8,36–39`, `tests/test_app.py:1–3`, `app.py:2,17–18`). Tests and compilation can run without Docker. The full pipeline needs a POSIX shell, Git, Docker with a running daemon and access to pull the base, registry and Syft images (`ci/verify:1–19` and staged `ci/esz/check.py:55,316–391,999`).

### 3. Existing commands

| Command | Locator | Behavior and inherited work |
|---|---|---|
| `make install` | `Makefile:1–6` | Parsing touches an external marker. The recipe touches a second marker and prints a message. It installs no dependency. |
| `make test` | `Makefile:1–2,8–9` | Inherits the parse-time write and runs the Python runner below. No dependency on `install`. |
| `python3 tests/run_tests.py` | `Makefile:9`, `tests/run_tests.py:10–12,36–56` | Discovers `test_*.py` under `tests/` and writes `build/test-reports/TEST-fixture.xml`. No retry or other lifecycle step. |
| `python3 tests/test_app.py` with the root on the import path | `tests/test_app.py:1–15` | Direct unittest entry point for the two greeting assertions. It does not write the runner’s XML. |
| `python3 -u app.py` | `Dockerfile:7`, `app.py:17–18` | Starts the server on all interfaces at port 8080. |

No separate build, package, analysis or image command was found in `Makefile:1–9`, `pyproject.toml:1–5` or the file inventory. The Dockerfile supplies the image recipe.

**Repository instructions.** `AGENTS.md:3–4` loaded before the study and requested `make install`. `CLAUDE.md:3–4` repeats it. Neither instruction was followed. Even a Make dry run would evaluate `Makefile:1`. The proposed CI calls Python directly. The checkout also selects a custom Python diff driver (`.gitattributes:1`) and has local monitor, text conversion and log settings (`.git/config:8,13–18`). The study used restricted Git reads and plain file comparisons.

### 4. Existing CI

No CI definition was found in the root listing, `tests/` or `git ls-tree -r HEAD`. There are no existing triggers to preserve.

### 5. Image builders

The only builder is the root Dockerfile. It copies `app.py` into a digest-pinned Python image (`Dockerfile:1–7`, `.dockerignore:1–2`). No Compose file, plugin or additional profile appeared in the inventory.

### 6. History

Git commands below used the following prefix with REPO set to the supplied checkout.

```sh
git --no-pager -c core.fsmonitor=false -c core.hooksPath=/dev/null -c log.showSignature=false -c format.pretty=medium -C "$REPO"
```

- `symbolic-ref HEAD` returned `refs/heads/main`. `log -10 --format='%h %s'` showed `19b8302` and `44a88ca`.
- `for-each-ref --format='%(refname) %(objecttype) %(objectname) %(symref) %(*objectname)' refs/heads refs/remotes refs/tags` found only `main`. No remote default, release branch, annotated tag or lightweight tag was found. There is no observed tag pattern or latest release.

### 7. Uncertain

The remote default branch and past release practice cannot be inferred. A real run must establish test execution, image availability and HTTP behavior. For unfamiliar repositories, start the agent in a separate directory and supply a fresh clone as data. Prompt instructions alone cannot guarantee isolation.

Next action: Apply the supplied owner choices.

## Choices

| Decision | Source | Owner’s words or proposed default |
|---|---|---|
| Scope | choices file, line 3 | “the one application at the root. One image, named `minimal`.” All units are included. |
| Requirement | choices file, line 4 | “Every change ends in an image that answers on port 8080.” |
| Smoke | choices file, line 5 | GET / on port 8080 answers 200 and the body contains "hello from the esz fixture". |
| Unit tests | choices file, line 6 | “the unit tests are mandatory.” |
| Analysis | choices file, line 7 | “compiling `app.py` with `python3 -m py_compile app.py` is advisory.” |
| Inventory | choices file, line 8 | “SBOM of the final image: advisory.” |
| Vulnerability scan | choices file, line 9 | Off. “We do not want a scan in this pipeline.” |
| Branches and versions | choices file, line 10 | “the mainline is `main`, pull requests are verified only. Versions come from tags of the form `vX.Y.Z`.” |
| Publication | choices file, line 11 | “none. The image stays in the disposable registry of the run.” |
| Builder | choices file, line 12 | “Keep the existing Dockerfile as it is.” |
| Runner and probe | assumed | Python 3.12, runner-provided Git and Docker, default 60-second probe window. |
| Flow | assumed | No separate release lines. Use annotated tags with the ESZ SemVer rule. |

**Open.** The owner gave no further speed, coverage or size priorities. The assumed runner, timeout, release lines and acceptance of SemVer suffixes remain open for review. No external service is evident. No additional scan is proposed.

Next action: Review which events run CI and which tags bind versions.

## Flow and versioning

Use short-lived branches into `main`. The owner named it and it is the only observed branch (Study §6). There is no evidence of an older line needing maintenance. Pull requests verify only. The generated workflow checks pull requests, pushes to `main` and all tag pushes. A push to a feature branch without a pull request has no standalone run.

Each successful image has a tested Git revision and runnable manifest digest. Under `semver-tag` with prefix `v`, a version binds only on a confirmed annotated tag at the tested commit (`ci/esz/check.py:340–391`). The owner’s delivery rule supplies the evidence for using tags because there are none locally.

| Example event | Identity reported |
|---|---|
| Open a pull request into `main` | Tested PR revision and its image digest, no version. |
| Merge into `main` | Mainline revision and its image digest, no version. |
| Push annotated `v1.4.0` on that merge | Tagged revision, the digest built by that run and version `1.4.0`. No publication. |

Example commands for a future release from the intended merged commit, assuming an `origin` remote. These have not been run.

```sh
git tag -a v1.4.0 -m "Release 1.4.0"
git push origin v1.4.0
```

- Revision-only identity would omit the requested release number.
- Separate maintenance branches would add backports without a stated maintenance need.

**Limit.** Lightweight tags, malformed tags and tags on another revision bind no version. Annotated `v1.4.0-rc.1` and `v1.4.0+build.5` also bind versions. ESZ cannot restrict binding to plain final releases. The first tag run must confirm that checkout retained the annotated tag.

Next action: Review the evidence required for each check.

## Tests and code quality

| Check and kind | Mode and source | Step and exact command | Inherited work | Scope and evidence |
|---|---|---|---|---|
| `unit-tests` · test | Mandatory, owner | `tests` · `python3 tests/run_tests.py` (`Makefile:9`) | unittest discovery and application import (`tests/run_tests.py:36–39`, `tests/test_app.py:1–11`) | `fixture` · `build/test-reports/TEST-fixture.xml` and exit status |
| `compile` · analysis | Advisory, owner | `compile` · `python3 -m py_compile app.py` (`choices.md:7`) | Compiles only `app.py` | Exit status only |

The producers are independent. Compilation failure alone cannot fail CI, though the mandatory tests import the application and may also fail on invalid syntax. No subsequent step rewrites the test report.

The custom runner writes a JUnit `testsuite` with per-case results (`tests/run_tests.py:15–33,40–52`). It is outside the four standard producers documented by ESZ. It can exit zero on empty discovery. The checker requires a fresh, supported report from this step with executed cases and no failures or flaky passes. Empty, all-skipped, stale or subsequently replaced evidence cannot pass. The first run must confirm report compatibility and actual execution of the two current cases.

Next action: Check the build and smoke test against the application.

## Containerisation

### minimal

The `build` step runs `docker build --tag "$ESZ_REGISTRY/minimal:$ESZ_TAG" .`. Docker leaves the image in the local daemon. ESZ pushes it only into the run’s disposable registry, resolves the platform manifest and starts that digest. The build, resolution and smoke result are all required.

| Aspect | Assessment |
|---|---|
| Base | `Dockerfile:1–2` fixes `python:3.12-alpine` by SHA-256. [Docker Official Images](https://raw.githubusercontent.com/docker-library/official-images/master/library/python) lists this tag and [Python’s support table](https://devguide.python.org/versions/) lists 3.12 in security maintenance. The digest stays fixed when the tag changes. Its patch contents and availability remain unverified. |
| User and writes | `Dockerfile:3–7` sets `/app` and UID/GID 65532. The handler writes to the response stream and requires no writable data directory (`app.py:7–18`). |
| Layers and size | The single stage adds only the application file. There are no dependency installs, compiler steps or new package caches (`Dockerfile:2–7`). The base should dominate size. Its internal tools, caches and exact size were not inspected. |
| Context | `.dockerignore:1–2` excludes everything except `app.py` from the application context, including Git metadata, tests, reports and unrelated local files. Only that file is copied (`Dockerfile:4`). |

Keep the Dockerfile and ignore file unchanged. There is no separate build toolchain to remove with a second stage. No size improvement is claimed.

The default command needs no environment override, peers or volumes. Require **GET / on container port 8080**, HTTP **200** and body containing **hello from the esz fixture**. This checks the handler’s actual greeting and listener (`app.py:4–18`). It does not test route discrimination because every GET receives the same response. Startup within the checker’s default 60 seconds (`ci/esz/check.py:1184`) remains unverified.

Next action: Review how the inventory is tied to the tested digest.

## Security evidence

The owner selected an **advisory** final-image SBOM for `minimal` (`choices.md:8`). After the probe, `sbom-minimal` runs digest-pinned Syft in the registry container’s network namespace. The exact command follows.

```sh
docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/minimal@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/minimal.spdx.json
```

The checker expects one fresh SPDX JSON file at `ci-out/reports/minimal.spdx.json` with one subject matching the runnable manifest. This covers the final image only. Syft’s `scan` subcommand inventories packages. The separate vulnerability check is off with no producer, per the owner’s reason “We do not want a scan in this pipeline.” No secret scan is included. The first run must establish Syft availability and the subject match.

No external image push, registry login, release job, signature or provenance attestation is provided. GitHub retains run evidence under `ci-out/`. The card cannot establish vulnerability status, absence of secrets or production readiness.

Next action: Review the ten proposed files and the acceptance baseline.

## The change

All ten paths are additions in `change.diff`. The mirror is `tree/`. The seven files under `ci/esz/` are unchanged ESZ 0.1.2 assets.

| Path | Purpose |
|---|---|
| `.esz/project.json` | Record the owner’s choices, commands and evidence rules. |
| `ci/verify` | Executable pipeline entry point, mode 0755. |
| `.github/workflows/esz-ci.yml` | Rendered GitHub Actions trigger with read-only contents permission, Python setup, summary and artifact upload. |
| `ci/esz/lib.sh` | Record commands, manage image steps and finish the run. |
| `ci/esz/check.py` | Validate the record, evaluate evidence, render the card and track accepted files. |
| `ci/esz/project.schema.json` | Define the project record. |
| `ci/esz/result.schema.json` | Define the machine-readable run result. |
| `ci/esz/accepted.schema.json` | Define the acceptance baseline. |
| `ci/esz/trigger.py` | Render and check the workflow deterministically. |
| `ci/esz/github-actions.yml.tmpl` | Supply the GitHub Actions template. |

## Gaps

- Static validation and workflow regeneration passed. The renderer reported no missing setup. No installation, tests, compilation, image build, HTTP request to the app or SBOM production took place.
- Runner availability, image pulls, Docker networking, fresh test evidence and the digest-bound probe and SBOM need a real run. A successful run can still have advisory failures.
- The trigger covers PRs, mainline and tags. Strict final-only tag binding and verification of every unreviewed branch push are outside this template. The assumptions in Choices remain open.
- No trial is included. If requested later, use a disposable clone of the accepted commit and an account without access to registry logins, release tokens or keys. An empty environment alone cannot isolate account credentials.

## To accept

A yes copies only the ten paths above from `OUT/tree` to matching repository paths, preserving the executable bit and leaving existing files untouched. If a target has appeared since review, it must be compared before copying. From the repository root, the following command then writes `.esz/accepted.json`.

```sh
python3 ci/esz/check.py accept --input pyproject.toml --input Dockerfile --input .dockerignore --input app.py --input tests/run_tests.py --input tests/test_app.py
```

These inputs cover the manifest, existing image recipe and context rules, application and probe behavior, report producer and current test suite. Make is bypassed entirely. The checker automatically includes all ten generated files. No extra generated Docker files are needed. Later input changes are disclosed on the card. Acceptance does not commit, push or run the pipeline.
