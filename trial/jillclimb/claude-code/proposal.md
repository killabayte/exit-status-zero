# Proposal: an ESZ pipeline for the jillclimb browser demo

`ci/verify` runs the three web tests, builds one image named `jillclimb-web` from the site those tests checked, and then proves that image in a browser. It runs with Docker, Git and Python only, and no step needs a secret.

**Nothing of this has run yet.** The repository was only read. Every statement about what a run does is a design until the first run confirms it. The points most likely to need a correction are under "Gaps".

## Study

The repository was read at commit `0ebfe1cd` on `main`.

### 1. Units

| Unit | Path | Build tool and locator | Image it could yield |
| --- | --- | --- | --- |
| **Browser demo** (chosen) | `bin/web` | Bazel, `bin/web/BUILD.bazel:165` (`browser_site`, name `site`) | A directory of static files. No Dockerfile yet |
| Command line program | `bin` | Bazel, `bin/BUILD.bazel` | None yet |
| JavaScript interpreter | `jillclimb` | Bazel, `jillclimb/BUILD.bazel` | A library, no image |
| WebAssembly interpreter | `willclimb` | Bazel, `willclimb/BUILD.bazel` | A library, no image |
| Shared libraries, extension | `lib`, `extensions` | Bazel, `lib/BUILD.bazel`, `extensions/BUILD.bazel` | Libraries, no image |
| Conformance suites and report | `tests/conformance` | Bazel, `tests/conformance/BUILD.bazel` | None |
| Benchmarks | `tests/benchmarks` | Bazel | None |

All of them belong to one Bazel module (`MODULE.bazel:1`).

### 2. Toolchain prerequisites

| Tool | Version | Pinned in |
| --- | --- | --- |
| Bazel | 9.3.3 | `.bazelversion:1`, with digests per platform in `mise.lock` |
| Rust | 1.98.1, with the standard library built from source | `MODULE.bazel:16` |
| C/C++ toolchain | the `llvm` module 0.8.18, so no host compiler | `MODULE.bazel:7`, `.bazelrc:6` |
| wasm-bindgen, Binaryen | 0.2.130, version 134.a | `build/web/tools.MODULE.bazel` |
| Node for the tests, Linux arm64 | 24.23.0 | `bin/web/pins.MODULE.bazel:110` |
| Playwright | 1.66.0 | `bin/web/pins.MODULE.bazel:39` |
| Chrome Headless Shell, Linux arm64 | 160.0.8195.19 | `bin/web/pins.MODULE.bazel:76` |

Bazel downloads all but itself. No command needs a database or another service.

### 3. Existing commands

| Command | Locator | What it runs | What it inherits |
| --- | --- | --- | --- |
| `mise run web` | `mise.toml:9` | `bazel build //bin/web:site` | Validation actions, see below |
| `mise run web-test` | `mise.toml:19` | The three web tests in one Bazel call | The same |
| `//bin/web:web_test` | `bin/web/BUILD.bazel:21` | 20 Rust tests of the host code | The same |
| `//bin/web:site_test` | `bin/web/BUILD.bazel:211` | Checks of the packaged files, then `react_test.mjs` in Node | The same, and the WebAssembly build |
| `//bin/web:browser_test` | `bin/web/BUILD.bazel:231` | 37 scenarios in Chrome through Playwright | The same, and the WebAssembly build |
| `mise run format` | `mise.toml:33` | buildifier, rustfmt, dprint | Nothing |

- **Validation actions.** Clippy, rustfmt, the sysroot probes and the panic checks are attached to the interpreter libraries (`build/rust.bzl:119`, `jillclimb/BUILD.bazel:18`). Bazel runs them for every consumer, so the web tests would run them all.
- **Test caching.** Bazel reuses a passed test result by default. `.bazelrc` switches that off for benchmarks only.
- **Reports.** Bazel writes one JUnit file per test target, `bazel-testlogs/bin/web/NAME/test.xml`.

### 4. Existing CI

None found: no `.github`, `.gitlab-ci.yml`, `.circleci` or `Jenkinsfile`.

### 5. Dockerfiles and image builders

None found: no Dockerfile, compose file or image rule.

### 6. History

- The default branch is `main` (`refs/remotes/origin/HEAD`). It is the only branch.
- There are no tags and no release branches (`for-each-ref`).
- There are 2045 commits, 7 of them merges. Of the last 200, 76 end in a pull request number such as `(#109)`.

### 7. Uncertain

- Build time, peak memory and disk use on arm64 with 8 GB. The repository states none.
- Whether all 37 browser scenarios pass in a container. Several measure layout, which depends on fonts.

`AGENTS.md:42` tells an agent to run `mise install --locked`. It was read as material and not run.

Next action: settle the choices.

## Choices

Every choice comes from the choices file. Nothing was assumed in the owner's name.

| Choice | Owner's words |
| --- | --- |
| Requirement | "Every change ends in an image that serves the browser demo built from the tested commit." |
| Requirement | "The console in that image works. A page that answers 200 while its engine is broken fails the pipeline." |
| Requirement | "The tests really run, every time. A result from a cache does not count." |
| Requirement | "No step needs a secret." |
| Unit and image | "the browser demo under `bin/web`, and nothing else of the repository. One image, named `jillclimb-web`." |
| Priority | "reliable evidence comes before a short run, and a small image before an easy debugging session" |
| Three web tests | Mandatory. "Each has to pass by itself and to leave its own fresh evidence" |
| The image in a browser | Mandatory |
| SBOM | Advisory |
| Vulnerability scan | Off. "We do not want a scan in this pipeline." |
| Flow | `main`, no release lines, pull requests verified only |
| Publication | "none" |
| Place | Linux on arm64, "about 8 GB of memory for everything together" |
| Left out | The interpreters, the command line program, conformance, benchmarks, coverage, the formatters and the public demo |

### What was left to me

| Question | Decision | Why |
| --- | --- | --- |
| Version rule | `revision` | There are no tags and nothing is published |
| Where Bazel runs | In a toolbox container that `ci/verify` builds, with the checkout read-only | The host needs neither Bazel nor Chrome's libraries, and the tests cannot change the checkout |
| Bazel's outputs | One Docker volume, emptied at the start and removed at the end | Evidence before speed: no result of an earlier run is in reach. Each run builds everything again |
| Web server and port | Static Web Server 2.44.4 on port 8080 | One static program without a shell, about 3.6 MB compressed on arm64 |
| What the builder receives | Only `ci-out/image`, which holds the built site | No source, no Git directory and no secret can reach it |
| The browser of the image check | The Chrome, Playwright and Node that `browser_test` already uses | One set of pins, and no second browser download |
| SBOM | Syft 1.58.0, pinned by digest, as SPDX JSON | It reads the image from the run's registry by digest and needs no login |
| Prerequisites in the record | `docker`, `git`, `python` 3.12 | Everything else is inside the toolbox. Python serves `ci/esz` only |
| Parallelism | Two jobs, 2 GB for Bazel itself, a 7 GB limit on the container | See "Tests and code quality" |
| Time limits | 90 minutes per Bazel step, 15 per test target, 10 for the image check, 30 seconds for the smoke test | They stop a hung step. They are not estimates |

Still open: nothing that blocks the change.

Next action: confirm the flow and the version rule.

## Flow and versioning

| Item | Proposal | Evidence |
| --- | --- | --- |
| Mainline | `main` | The default and only branch |
| Release lines | None | The owner's choice, and none exist |
| Pull requests | Verified only | The owner's choice |
| Version rule | `revision` | `tag --list` is empty, and nothing is published |

**Worked example**

1. **A pull request.** `git push origin my-change`, then open it. The run tests the merge commit that GitHub prepares and reports that commit. No version is bound.
2. **A merge to `main`.** The push starts a run whose identity is the new commit, for example `0ebfe1cd020e…`. The page in the image shows `0ebfe1cd` under "Engine comparison".
3. **A release.** There is none today. If someone runs `git tag -a v1.0.0 -m "1.0.0"` and `git push origin v1.0.0`, the tag starts a run, but the card still says that it binds no version.

**Not chosen**

- `semver-tag`: the right rule once you tag releases. It would bind nothing today.
- Release branches: they cost a second line of fixes, and nothing asks for one.

Next action: settle the checks.

## Tests and code quality

| Check | Kind, mode (owner) | Step and command | Report |
| --- | --- | --- | --- |
| `web-test` | test, mandatory | `web-test`: `sh ci/web/toolbox.sh test web_test` | `ci-out/reports/web_test.xml` |
| `site-test` | test, mandatory | `site-test`: `sh ci/web/toolbox.sh test site_test` | `ci-out/reports/site_test.xml` |
| `browser-test` | test, mandatory | `browser-test`: `sh ci/web/toolbox.sh test browser_test` | `ci-out/reports/browser_test.xml` |
| `image-browser` | test, mandatory | `image-browser`: `sh ci/web/toolbox.sh browser` | `ci-out/reports/image-browser.xml` |

Each check has one scope with its own report. The first three steps each run `bazel test //bin/web:NAME`.

**The tests really run.** Three things ensure it:

- `--nocache_test_results` makes Bazel run every test.
- The Bazel volume starts empty, and the old result directory of a test is deleted before it runs.
- Bazel's report counts a whole target as one case. So the steps for `web_test` and `browser_test` also fail unless the log counts at least one passed case. `site_test` prints no count, so for it the exit status decides.

Failed tests are not retried.

**The image in a browser.** The step starts one container from the pushed digest and checks that it does not run as root. That one container then has to pass three cases:

1. `GET /` answers 200 with the fixed text, and the page names the tested commit.
2. Every file of the built site comes back unchanged and with its type. `engine_bg.wasm` must be exactly `application/wasm`.
3. Chrome opens the page and closes the intro. The console must not show `42` yet. The script types `6 * 7` and presses Run. The new entry must read `6 * 7` with the result `42`.

The script never evaluates JavaScript in the page. It only types, clicks and reads, so the `42` has to come from the page's own engine.

**Order and memory.** The three tests run one after another, so the native build and the WebAssembly build do not compete. Bazel runs at most two actions at a time. The build container is limited to 7 GB, which leaves about 1 GB for the rest of the machine.

**What does not run.** `--norun_validations` switches off the inherited Clippy, rustfmt, sysroot and panic checks. You left out the formatters and the interpreters by themselves, and those checks cost memory and time. Bazel can only switch them off together. If you want them back, delete that line in `ci/web/bazelrc`: a finding would then fail the web tests.

Next action: settle the image.

## Containerisation

### `jillclimb-web`

**Builder.** The project has none, so this proposes `ci/web/Dockerfile`. The build has two parts:

1. The toolbox builds `//bin/web:site` and copies it to `ci-out/image/site`. After the tests this output is already up to date, so it is the site they checked.
2. `docker build` copies that directory onto the web server.

The final Dockerfile has one stage, because the build happens outside it. A multi-stage Dockerfile would have to compile everything a second time, and the tests would then have checked another build.

The step is `image`:

```sh
sh ci/web/toolbox.sh site && docker build --file ci/web/Dockerfile --tag "$ESZ_REGISTRY/jillclimb-web:$ESZ_TAG" ci-out/image
```

**Assessment of the proposed Dockerfile** (all unverified until the first run)

| Point | Finding |
| --- | --- |
| Base | `joseluisq/static-web-server:2.44.4`, pinned by digest, published 2026-12-15. A runtime only, with no shell and no package manager |
| User | `65532:65532`. It writes nothing. The browser check runs the container with a read-only file system |
| Layers | One layer for the server and one for the site |
| Size | The engine and the two pictures should dominate. Not measured |
| Context | Only `ci-out/image`. No `.dockerignore` is needed, because nothing else is in that directory |
| Content | Scripts, engine, pictures and `NOTICES.txt`: all files of the site, compared one by one in the image check |

The toolbox, `ci/web/toolbox.Dockerfile`, uses Ubuntu 24.04 by digest, the userspace that `build/sandbox.bzl:3` also pins. Its Ubuntu packages are not pinned by version, so they can change between runs. They reach the tests and never the image.

**Considered and not chosen:** unprivileged nginx works too, but is about 8.9 MB compressed on arm64 and brings a shell and a package manager. That is easier to debug, and you ranked small above that.

**Smoke test.** `GET :8080/` must return 200 and contain `A REPL you can rewind` within 30 seconds. That is the heading of the intro (`bin/web/index.html:253`), and the project's own browser test looks for it as well. It shows that the server delivers this page, not that the engine works.

Next action: settle the security evidence.

## Security evidence

| Item | Proposal |
| --- | --- |
| SBOM | Advisory (owner). SPDX JSON at `ci-out/reports/jillclimb-web.spdx.json`, scope `final-image`, made from the tested digest after the browser check |
| Vulnerability scan | Off (owner): "We do not want a scan in this pipeline." It is recorded as declined and has no step |

The command of the step `sbom`:

```sh
docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/jillclimb-web@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/jillclimb-web.spdx.json
```

**The SBOM will be short.** Syft recognises packages, and this image has almost none. The Rust crates inside the engine and the bundled React, scheduler and Meriyah are listed in the site's `NOTICES.txt`, not in the SBOM.

**Not available:** a signature, provenance and any statement about production readiness. Nothing is published, and the image disappears with the run's registry.

Next action: review the change.

## The change

`change.diff` adds 16 files and changes none.

| File | Why |
| --- | --- |
| `ci/verify` | The pipeline: one line per step |
| `ci/web/toolbox.sh` | Starts the containers for each step |
| `ci/web/in-toolbox.sh` | What runs inside: the Bazel calls and the copy of the reports |
| `ci/web/toolbox.Dockerfile` | Bazel, Git and Chrome's libraries |
| `ci/web/bazelrc` | Memory bound, no cached results, no validation actions |
| `ci/web/image_browser_test.mjs` | The three cases against the running image |
| `ci/web/Dockerfile` | The image |
| `ci/esz/` (7 files) | The ESZ helper and checker, copied unchanged |
| `.esz/project.json` | The record of these choices |
| `.github/workflows/esz-ci.yml` | The GitHub Actions trigger, rendered from the record |

**Effect on the checks you already have**

- **Formatting:** `mise run format` covers Bazel files, Rust, `*.md`, `*.js` and `*.wat` (`mise.toml:46-51`). The change adds none of these, so no exclusion is needed.
- **Bazel:** the change adds no `BUILD` file, so `bazel test //...` sees no new target.
- **Conflict to decide:** `AGENTS.md:57` wants vendored code in `vendor/` or `external/`, with its license beside it and an entry in `NOTICE`. ESZ needs `ci/esz/` at that path, and the skill package I used has no license file. Clarify the license with its author, or accept this as an exception.
- **Preference not followed:** `AGENTS.md:44-47` prefers Bazel actions over scripts. These steps start containers around Bazel, so they are scripts.

No project check was run. Their results with this change are unverified.

## Gaps

**What only the first run can show**

- **Memory.** Two jobs and a 7 GB limit are a judgement, not a measurement. If a compiler is killed, set `--jobs=1` in `ci/web/bazelrc`.
- **Time and disk.** Not measured. Every run downloads all toolchains and compiles from nothing.
- **Browser scenarios in a container.** The toolbox installs Playwright's library list for Ubuntu 24.04 and four font families. A layout scenario could still fail over fonts, or a slow machine could reach the 15-minute limit.
- **Bazel's sandbox.** Docker usually blocks the namespaces of Bazel's Linux sandbox. Bazel then falls back to a weaker one, as `.bazelrc:15` allows. In that case the tests are not cut off from the network.

**What the workflow does not cover**

- **It runs on x86-64, not arm64.** The ESZ template fixes `ubuntu-latest`. Your first run on arm64 is `ci/verify` started on such a machine. The pins for x86-64 exist too.
- **It stops after 60 minutes,** also fixed by the template. If a full build takes longer there, the job ends without a card.

**What was tested so far**

- The record validates, and the workflow matches a fresh rendering.
- My scripts ran against stand-ins for Docker and Bazel, under `dash` and `bash`. That found and fixed one step that would have reported success without an image digest.
- The HTTP cases of the image check ran against a small local server.
- The console case has only been compared with the page's source. It has not run in a browser.

**Limits you should know**

- Two runs on one Docker daemon at the same time disturb each other: the volume has a fixed name.
- An interrupted run leaves the volume `esz-jillclimb-web-bazel` behind until the next run. The image `esz-jillclimb-web-toolbox` always stays, to save its packages.
- The run depends on public downloads from GitHub, npm, Google, nodejs.org, crates.io, Ubuntu and Docker Hub.
- The page shows the commit, not whether the checkout was clean. The card says whether it was.

## To accept

On your yes I will:

1. Copy the files of `tree/` to the same paths in the repository, with `ci/verify` executable.
2. Write the baseline `.esz/accepted.json` with this command, run in the repository:

```sh
python3 ci/esz/check.py accept \
  --generated ci/web/Dockerfile \
  --generated ci/web/toolbox.Dockerfile \
  --generated ci/web/toolbox.sh \
  --generated ci/web/in-toolbox.sh \
  --generated ci/web/bazelrc \
  --generated ci/web/image_browser_test.mjs \
  --input .bazelrc \
  --input .bazelversion \
  --input MODULE.bazel \
  --input MODULE.bazel.lock \
  --input mise.lock \
  --input bin/web/BUILD.bazel \
  --input bin/web/pins.MODULE.bazel \
  --input bin/web/index.html \
  --input build/web/BUILD.bazel \
  --input build/web/web.bzl \
  --input build/web/licenses.bzl \
  --input build/web/tools.MODULE.bazel \
  --input build/crates.MODULE.bazel \
  --input build/Cargo.lock \
  --input build/rust.bzl \
  --input build/toolchains/BUILD.bazel \
  --input build/workspace_status.sh
```

I will not commit unless you ask, and I will never push. The trial run is a separate decision. It runs the repository's own build, so it belongs on a machine or account that holds no registry login, release token or key.
