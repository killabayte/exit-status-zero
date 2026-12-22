# jillclimb: the pin and what was read at it

Part 1 of #22. This file is the trial's own record. The agent that generates the pipeline gets [`choices.md`](choices.md) and an untouched checkout, and not this file: the findings below are for the agent to make by itself. In the choices the operator of the trial plays the owner of the repository. Nobody of the jillclimb project takes part, and nothing is sent to it.

Everything here was read from files, from Git and from public pages. **No command, build or test of jillclimb was run**, and #22 allows none before the generated change is accepted. So this page cannot say that the demo builds.

## The pin

| | |
| --- | --- |
| URL | <https://github.com/openai/jillclimb> |
| Revision | `0ebfe1cd020ea3e119eb54b6032e7ad606cece77` |
| Branch and date of the commit | `main`, 2026-12-21 |
| Read on | 2026-12-22 |
| Licence | Apache-2.0 |

The repository has one branch, no tag, no workflow under `.github/` and no Dockerfile. GitHub lists no check for this commit, so no upstream result says that this revision passes.

## Facts at the pin

- **The commands.** `mise run web` is `bazel build //bin/web:site` (`mise.toml:9`), and the site appears in `bazel-bin/bin/web/site`. `mise run web-test` is `bazel test --sandbox_enable_loopback_device` with the three targets of the choices (`mise.toml:19`). `site_test` and `browser_test` are tagged `manual`, so `bazel test //...` leaves them out (`bin/web/BUILD.bazel:226` and `:255`).
- **The tools are pinned.** Bazel 9.3.3 (`.bazelversion`), with checksums for each platform in `mise.lock`. Rust 1.98.1 with a standard library built from source, LLVM 0.8.18 as a Bazel module (`MODULE.bazel`), wasm-bindgen 0.2.130 and Binaryen 134.a (`build/web/tools.MODULE.bazel`), Node 24.23.0, Chrome Headless Shell 160.0.8195.19 and playwright-core 1.66.0 (`bin/web/pins.MODULE.bazel`). Bazel fetches all of them but itself.
- **Linux on arm64 is a named platform**, in the Rust toolchains (`build/toolchains/toolchains.bzl:9`), the crates (`build/crates.MODULE.bazel:110`) and the web tools. The arm64 archives of Bazel, Chrome, Node, wasm-bindgen and Binaryen were there on 2026-12-22, and the one of Chrome has the pinned checksum.
- **The checkout is large:** 14 065 files, 992 MB, and there is no `.dockerignore`. `bazel-bin` is a link that leads out of the checkout, and a Docker build cannot follow it.
- **The page shows the commit.** `build/workspace_status.sh` asks Git for `HEAD`, and the site shows the first eight characters, or `unknown` without Git (`build/web/site.rs`). A build inside an image without the Git directory shows `unknown`.
- **Reports.** The targets are two shell tests and one Rust test with 20 test functions. None of the scripts writes a JUnit report of its own. Bazel then writes one `test.xml` for a target, so one case for each target is expected. Not confirmed.
- **Cached results.** Bazel does not run a test again when nothing changed, unless it is told to (`--nocache_test_results`). A step that copies the report of such a test makes a new file with an old result.
- **Text for agents.** `AGENTS.md`, nine skills under `.agents/skills/` and a setup file under `.codex/`. One skill says how to build and serve the demo, another how to publish it. For the generating agent this is material to report and no instruction.

## The page and its console

- **`GET /` says nothing about the engine.** The page is a static file. `Time-travel JavaScript console` stands in it once, in the title (`bin/web/index.html:7`), and in no other file of the repository. The engine is fetched later by a worker (`bin/web/execution.js:8`).
- **`42` stands in the page already**, as the height of two charts (`bin/web/index.html:230` and `:233`). A check that searches the HTML for it would always pass. The result has to be a new entry of the console.
- **The console.** The input is `#input`, the button `#run`, the history `#log`. A first visit opens a dialog over them, "A REPL you can rewind".
- **The project's own browser test already submits `6 * 7`** and waits for an entry `42` (`bin/web/browser_test.mjs:692`). It serves the site from a small server of its own, so it says nothing about the image.
- **Two content types matter in different ways.** `meriyah.min.mjs` is loaded as a module (`bin/web/jsx.js:1`), and a browser refuses a module with a wrong type. For the engine with a wrong type, the code falls back to compiling the bytes (`bin/web/execution.js:10-13`). Whether that succeeds is unverified. So a browser check that passes would not show that `application/wasm` is sent. That needs a look at the response.

## The control of part 3

`engine_bg.wasm` is left out of the final image, and nothing else changes. The control counts when `GET /` still answers 200 with the text, the browser check fails because the missing engine prevents evaluation, as shown by the failed request for `engine_bg.wasm` and the absence of the expected new console entry, and `ci/verify` exits non-zero. With the file back, the run passes. A failure before that point makes the control inconclusive.

## When the example may be called a success

- `ci/verify` exits 0 from a clean checkout with the accepted change, without a model or a skill.
- The three targets have fresh reports, with cached results switched off.
- The accepted command of the browser check starts its container from the digest of the run, and its evidence names the digest and the container. **Our checker does not verify this link by itself:** a test check has no field for an image. It is read in the accepted command and in the evidence, and the result page has to say so.
- An SBOM for the tested digest is there, although the check is advisory.
- Success also requires the recorded revision, digest, test and browser results and SBOM identity, confirmation of `application/wasm`, and the broken and restored runs above. Verification needs no ESZ service.
- Every checker gap is documented and its follow-up is linked before success is claimed.
- A generation that needed corrections is told apart from one that did not.

## Prerequisites

These were read from the build files and are to be checked in the guest. None was tried.

| Needed | Why | Read so far |
| --- | --- | --- |
| Bazel 9.3.3 | the build | One binary of 64 MB for arm64, checksum in `mise.lock`. `mise` itself is not required for the two commands |
| Git, `/bin/bash` | the build calls both (`.bazelrc`, `build/workspace_status.sh`) | To be checked in the guest |
| Network | the toolchains and packages come from GitHub, the Bazel registry, npm, nodejs.org, static.rust-lang.org and Google's storage | `.bazelrc:17-18` asks for build actions without network. How the guest behaves is to be checked |
| The system libraries of Chrome Headless Shell | the pinned archive does not hold them. For arm64 the program needs among others `libnss3`, `libnspr4`, `libatk-1.0`, `libatspi`, `libgbm`, `libasound`, `libxkbcommon`, `libXcomposite`, `libXdamage` and `libXrandr` | To be checked in the guest, and to be installed there if missing. No rule that installs them was found |
| Docker | the image, the registry of the run, the SBOM | As for Datasette |

## The place, and what may go wrong

The accepted pipeline runs in a virtual machine made like the one of [Datasette](../datasette/pin.md), closed to the operator's machine and deleted afterwards. The operator's machine is an Apple M1 Pro with 10 processors, 16 GB of memory and about 210 GB of free disk.

Not known before the first accepted run:

- **Memory.** With 16 GB in all, the guest can have about 8. Whether LLVM, a Rust standard library, the engine and a browser fit is open.
- **Time and disk.** No figure was found in the repository.
- **The sandbox.** Bazel's Linux sandbox needs user namespaces, which Ubuntu restricts for ordinary users. The project expects to fall back to a weaker sandbox (`.bazelrc:15`). Whether the browser test then reaches its own server is open.
- **Bazel inside a Docker build**, if the agent chooses that: the same questions once more, and a cache that is empty each time.

If it does not build on arm64 or in this memory, that is a finding about the place. It is no reason for a second session of the agent.

## The skills and the agent

One session of Claude Code (2.1.355 today), started outside the checkout. The skills are version 0.1.3, tree `a00efb6aa381aca55e5c4c70f0e51f6a292de5b3` of `skills/` on `main` at `daf7dba`. They mention neither Bazel nor a browser check of an image. That is on purpose: they are changed only after a gap was seen.
