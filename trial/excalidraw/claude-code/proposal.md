# Proposal: an Exit Status Zero CI pipeline for Excalidraw

One command, `ci/verify`, checks the code, runs the full test suite, builds the image with your `Dockerfile`, and draws on the board that this image serves. Nothing of the repository has run yet, and nothing has been written into it. Every statement below about how a tool will behave comes from reading files and is **unverified** until the first run.

Revision studied: `c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c` (`master`, 2026-12-22).

**One point needs your attention before you accept:** the generated workflow also starts when a tag is pushed, although you said that tags stay outside. See [Flow and versioning](#flow-and-versioning).

## Study

### Units

| Unit | Path | Build | Identified by | Image |
| --- | --- | --- | --- | --- |
| Web application | `excalidraw-app` | pnpm, Vite 5.4.21 | `excalidraw-app/package.json:53`, `package.json:63` | Yes, `Dockerfile` |
| 9 packages: common, element, excalidraw, fractional-indexing, history, laser-pointer, math, sloppy, utils | `packages/*` | pnpm, esbuild (`build:esm` in each manifest) | `pnpm-workspace.yaml:3` | None; the application is built from their sources (`excalidraw-app/vite.config.mts:164-168`) |
| 2 examples | `examples/*` | Next.js, Vite | `pnpm-workspace.yaml:4` | None of their own, except a `.codesandbox/Dockerfile` for a sandbox |
| Documentation site | `dev-docs` | Docusaurus, its own pnpm 10.34.9 | `dev-docs/package.json:5,9` | None |
| Firebase rules | `firebase-project` | None | `firebase-project/firebase.json` | None |

### Toolchain

| Need | Version | Pinned by |
| --- | --- | --- |
| Node, tests and analysis | 22.x | `.github/workflows/test.yml:17`, `.github/workflows/lint.yml:17`; `engines` asks for >=22.13.0 (`package.json:57`) |
| Node, image build | 24, by digest | `Dockerfile:1` |
| pnpm | 11.28.12 | `package.json:4` |
| Docker with BuildKit | Not pinned | `Dockerfile:1` (`BUILDPLATFORM`) and `Dockerfile:17` (`RUN --mount`) |

No database or other service is needed.

### Existing commands

| Command | Locator | What it runs and inherits |
| --- | --- | --- |
| `pnpm install --frozen-lockfile` | `.github/workflows/test.yml:21` | Also `prepare`, which is `husky install` (`package.json:99`) |
| `pnpm test:app` | `package.json:84` | `vitest`, the whole workspace, with `vitest.config.mts`. No lint, no type check |
| `pnpm test:other` | `package.json:86,100` | Prettier on `**/*.{css,scss,json,md,html,yml}`, with `.eslintignore` as its ignore file |
| `pnpm test:code` | `package.json:85` | ESLint on `.js`, `.ts`, `.tsx`, no warning allowed |
| `pnpm test:typecheck` | `package.json:87` | `tsc` on `packages` and `excalidraw-app` (`tsconfig.json:23`) |
| `pnpm build:app:docker` | `package.json:63` | `vite build`; the checker plugin adds a type check, and ESLint is off through `.env.production:33` (`excalidraw-app/vite.config.mts:233-243`) |
| `pnpm test:coverage` | `package.json:90` | `vitest --coverage` |

There are 188 test files. No test report location is configured.

### Existing CI

| Workflow | Starts on | Runs |
| --- | --- | --- |
| `test.yml` (Tests) | Push to `master` | Install, `pnpm test:app` |
| `lint.yml` | Pull request | Install, formatter, ESLint, type check |
| `test-coverage-pr.yml` | Pull request | Install, coverage |
| `size-limit.yml` | Pull request to `master` | Bundle size of the npm package |
| `stats.yml` | Push to `master` | Bundle size and performance |
| `build-docker.yml`, `publish-docker.yml`, `sentry-production.yml`, `autorelease-excalidraw.yml` | Push to `release` | Image build, image publication, Sentry, npm release |
| `locales-coverage.yml`, `semantic-pr-title.yml`, `cancel.yml` | Translations branch; pull request; `release` and pull request | Housekeeping |

Today no pull request builds the image, and no workflow opens it in a browser.

### Dockerfiles

- `Dockerfile`: builds the application with Node 24 and serves it with nginx.
- `docker-compose.yml`: a development setup around the same `Dockerfile`.
- `.codesandbox/Dockerfile` and `examples/with-script-in-browser/.codesandbox/Dockerfile`: sandboxes.

### History

- Default branch: `master` (`symbolic-ref HEAD`, `origin/HEAD`). 4217 commits.
- `release` starts publication; its last commit is from 2026-12-17 (`for-each-ref`).
- 21 tags of the form `vX.Y.Z`: 15 lightweight and 6 annotated. The two latest, `v0.18.1` and `v0.18.0`, are lightweight.

### Uncertain

- Whether the suite, the linters and the image build are green on this revision, and how long they take on your machine.
- Whether 8 GB is enough at the peak, which is probably the tests or the Vite build.

`CLAUDE.md` and `AGENTS.md` ask an agent to run commands (`pnpm test:update`, Crowdin uploads). They were read as data, and none of it was run.

Next action: none, the choices are settled.

## Choices

| Choice | Source | Your words, or the reason |
| --- | --- | --- |
| Unit and image | choices file | "the web application in `excalidraw-app`, with the packages of this repository that it is built from. One image, named `excalidraw`." |
| Tests mandatory | choices file | "The full suite run by the project's `Tests` workflow, in one scope with its own fresh report." |
| Formatter, ESLint, type check mandatory | choices file | "each by itself" |
| Image in a browser mandatory | choices file | "A page that returns 200 but remains blank must fail the run." |
| SBOM advisory | choices file | "It names the image by the digest that was tested." |
| Image scan off | choices file | "We do not want a scan in this pipeline." |
| Coverage and bundle size off | choices file | "The project's own workflows go on measuring them." |
| No secret | choices file | "No step needs a secret." |
| Priority | choices file | "reliable evidence comes before a short run, and a small image before an easy debugging session" |
| Repeated tests, mandatory check `no-repeated-runs` | derived from your requirement | "a test that passes only when it is repeated does not count as passed" |
| Unchanged lockfile installs, mandatory check `dependencies` | **assumed** | Without it, a failed install could leave old packages behind, and the tests would pass on them |

Left out, in your words "not part of this pipeline": the npm packages and their release, the examples, the documentation site, the performance figures, the translations, Docker Compose, and Firebase. The examples and the documentation stay covered by the formatter and ESLint, because your existing commands cover them.

Still open: the tag trigger described in the next section.

Next action: override `dependencies` if you do not want it.

## Flow and versioning

- **Mainline: `master`.** It is the default branch and your choice. A pull request is verified, and nothing is published from it.
- **Release lines: none.** `release` stays with your own workflows.
- **Rule: `revision`.** The commit is the identity. Most of your tags are lightweight, so a rule based on tags would not bind them anyway.

| Event | What you do | What the run reports |
| --- | --- | --- |
| Pull request | Open it | Subject `pull-request`, the commit under test, no version |
| Merge | Merge to `master` | Subject `mainline`, the commit, the image digest, no version |
| Release | Push `master` to `release`, as today | This pipeline does not start; your release workflows do |

**The workflow starts on tags too.** The template has a fixed `tags: '**'` trigger, and I cannot switch it off from the record. A pushed tag would therefore start a full run. That run binds no version, publishes nothing and needs no secret, so the cost is runner time only. An edit by hand would make the workflow differ from its rendering and would be lost at the next refresh. I recommend accepting it.

Alternatives not chosen: `semver-tag`, because you chose `revision`; release branches in this pipeline, because you ruled them out.

Uncertain: nothing beyond the first run. Next action: decide on the tag trigger.

## Tests and code quality

| Check | Kind | Mode, chosen by | Step and command | Inherits | Evidence |
| --- | --- | --- | --- | --- | --- |
| `dependencies` | analysis | mandatory, assumed | `install`: checks for Node 22, then `pnpm install --frozen-lockfile` | `husky install` | Exit status |
| `formatter` | analysis | mandatory, owner | `format`: `pnpm test:other` | Nothing | Exit status |
| `eslint` | analysis | mandatory, owner | `lint`: `pnpm test:code` | Prettier rules from the ESLint configuration | Exit status |
| `type-check` | analysis | mandatory, owner | `typecheck`: `pnpm test:typecheck` | Nothing | Exit status |
| `tests` | test | mandatory, owner | `tests`: see below | Nothing | Scope `full-suite`, `ci-out/reports/vitest/junit.xml` |
| `no-repeated-runs` | analysis | mandatory, owner's requirement | `tests`, shared | Nothing | `ci-out/reports/vitest/repeated-runs.txt` |
| `board-in-browser` | analysis | mandatory, owner | `browser`: `sh ci/image-browser-test.sh "$ESZ_REGISTRY/excalidraw@$ESZ_IMAGE_DIGEST"` | Nothing | Exit status and `ci-out/reports/browser/board.png` |
| `coverage`, `bundle-size` | analysis | off, owner | None | | |

The order is install, formatter, ESLint, type check, tests, image, browser, SBOM. The short checks come first. The steps run one after another, which keeps the memory peak low. A failed step does not stop the later ones, so one run shows every problem.

### The tests

```sh
CI=true pnpm test:app run --reporter=default --reporter=junit --reporter=./ci/repeated-runs-test.mjs --outputFile.junit=ci-out/reports/vitest/junit.xml
```

- **Same suite.** It is the script that the `Tests` workflow calls, with no filter. `run` stops Vitest from watching.
- **`CI=true` matters.** GitHub sets it for your workflow. Without it, Vitest writes a missing snapshot and passes, and it accepts a forgotten `.only`.
- **Fresh.** `ci-out/` is emptied at the start of a run, and the checker credits the report only if this step wrote it.

### Repeated tests

Vitest 3.0.6 writes a test that failed and then passed on a retry as a plain pass. A text search for `retry` does not help here, because your tests use the word in names and data (for example `packages/excalidraw/tests/fonts.test.ts:145`).

So a small reporter, `ci/repeated-runs-test.mjs`, looks at the tests that Vitest really ran. If any test is allowed to run more than once, the step fails, wherever that was configured. No such setting was found today. The two checks share one step, so both turn red together.

### The browser check

| Question | Decision | Why |
| --- | --- | --- |
| Where does the browser come from? | Microsoft's Playwright 1.58.2 image, pinned by digest, for amd64 and arm64 | The application image stays as it is. Your own `stats.yml:46-47` notes that Playwright 1.58 cannot install its browser on the current `ubuntu-latest` |
| What drives it? | Playwright 1.58.2 from your lockfile (`package.json:40`) | No new dependency |
| How does it recognise the board? | It waits for the welcome screen, picks the rectangle tool, drags on the canvas, and counts dark pixels on the canvas that holds finished elements | A blank page has no toolbar and no canvas. An empty board has no dark pixels, which is checked first |
| What can it reach? | Only the application container, which has no network | What it shows can come only from this image, and no analytics request leaves the run |
| Time limit | 120 seconds for the server, the browser and the drawing together | |

It relies on `.welcome-screen-center`, `toolbar-rectangle` and `canvas.excalidraw__canvas.static` (`WelcomeScreen.Center.tsx:95`, `Tools.tsx:292`, `StaticCanvas.tsx:127` under `packages/excalidraw/components`). Your performance script uses the first and the last as well (`scripts/stats/perf.mjs:283,460`). A redesign that renames them needs a change here. When you update Playwright, change the digest in `ci/image-browser-test.sh` with it.

Other time limits: 60 seconds for the smoke test and 60 minutes for the whole GitHub job, which the template fixes. The test timeouts stay as your configuration has them.

Uncertain until a run: that the drawing coordinates are clear of the side panel, and that the application starts without a network. Next action: none.

## Containerisation

**Builder:** your `Dockerfile`, unchanged, with `docker build --tag "$ESZ_REGISTRY/excalidraw:$ESZ_TAG" .`. It needs BuildKit.

| Point | Finding |
| --- | --- |
| Base | Both stages are pinned by digest (`Dockerfile:1,26`). The final stage is `nginx:stable-alpine-slim`, without Node or build tools |
| User | No `USER`, so the nginx master process starts as root |
| Layers | `COPY . .` comes before the install (`Dockerfile:10,17`), so every change installs again. The cache mount softens this |
| Size | Source maps are built and shipped (`excalidraw-app/vite.config.mts:213`), together with the fonts |
| Context | `.dockerignore` is an allow list, so `ci/`, `.esz/` and `ci-out/` are not sent. An untracked file under `packages/` or `excalidraw-app/` would be |
| Possible defect | `TARGETARCH` is used at `Dockerfile:18,24` but never declared with `ARG`, so it is empty. Probably harmless, because the result is static files |

You asked for the `Dockerfile` unchanged, so these are findings only.

**Smoke test:** `GET /` on port 80 must answer 200 with the fixed text `<title>Excalidraw Whiteboard</title>`, from `excalidraw-app/index.html:5`. The nginx default page does not contain it. It needs no environment and no other service. It shows only that the right page is served; `board-in-browser` shows that the application works.

Uncertain until a run: the build itself, its peak memory, and that the HTML minifier keeps the title as it is. Next action: none.

## Security evidence

- **SBOM, advisory (your choice).** Syft, pinned by digest for amd64 and arm64, reads the image from the registry of the run by the digest that was tested. It writes SPDX JSON to `ci-out/reports/excalidraw.spdx.json`. SPDX is a widely read format, and the checker can compare its subject with the digest. Scope: `final-image`.
- **What the SBOM does not list:** the npm packages that Vite bundled into the JavaScript files. It will show mainly nginx and the Alpine packages.
- **Image scan, off (your choice).** "We do not want a scan in this pipeline."
- **Not available:** a signature or provenance, because nothing is published, and any statement about production readiness.
- **Publication: none.** The image stays in the disposable registry of the run. No step uses a secret, and the workflow has read access to the contents only.

Uncertain until a run: what Syft finds in the slim image. Next action: none.

## The change

| File | Why |
| --- | --- |
| `ci/verify` (executable) | The pipeline |
| `ci/esz/` (8 files) | The checker and its helpers, copied unchanged from the skill |
| `.esz/project.json` | The record of your choices |
| `.github/workflows/esz-ci.yml` | Starts `ci/verify` on GitHub; rendered, not written by hand |
| `ci/repeated-runs-test.mjs` | The reporter that finds repeated tests |
| `ci/image-browser-test.sh`, `ci/image-browser-test.mjs` | The browser check |
| `.eslintignore` (3 lines added) | See below |

### Effect on your existing checks

No existing workflow file changes.

| Existing check | New files it would read | Result |
| --- | --- | --- |
| Formatter (`lint.yml:23`, `package.json:86,100`) | The JSON files in `ci/esz/`, the new workflow, `.esz/*.json`, and `ci-out/` after a run | The first two and `ci-out/` are not in Prettier's style and would turn your `Lint` workflow red. `.esz/` is written in that style and stays checked |
| ESLint (`lint.yml:24`, `package.json:85`) | None | It reads `.js`, `.ts` and `.tsx`; the new scripts are `.mjs`, like `scripts/stats/*.mjs` |
| Type check (`lint.yml:25`, `tsconfig.json:23`) | None | |
| Tests (`test.yml:22`) | None | The new file names do not match Vitest's test pattern |
| Coverage (`test-coverage-pr.yml:24`) | None | The names end in `-test`, which Vitest's coverage defaults leave out |

The three added lines are `/ci/esz/`, `/ci-out/` and `/.github/workflows/esz-ci.yml`. They are anchored to the root and match no file that exists today, so no check loses any of its scope. The results of your checks on the changed repository are **unverified**.

## Gaps

- **Nothing has run.** I read the sources of Vitest 3.0.6 and Prettier 2.6.2, and tried the reporter and the shell script with stand-ins. The browser script has had only a syntax check.
- **GitHub runs on amd64.** The template fixes `ubuntu-latest`. Your first run on Linux on arm64 is therefore `ci/verify`, started by hand on that machine. Every pinned image that I added has an arm64 version.
- **Memory.** With 4 processors, Vitest starts several workers at once. If 8 GB is not enough, `--maxWorkers=2` in the `tests` command is the first thing to change.
- **A tree with changes.** If uncommitted files are present, the card says so, but the run does not fail for it. Use a clean clone when the image must match the commit.
- **`husky install` runs with the install.** It sets `core.hooksPath` of the checkout to `.husky`, as in your own workflows.
- **Network.** A run downloads npm packages and container images. Without a network it fails.
- **Duplicate work.** On a pull request the formatter, ESLint and type check run here and in `Lint`.

## To accept

Your yes does two things. It commits nothing and pushes nothing.

1. It copies the files of `OUT/tree` to the same paths in the repository, as `OUT/change.diff` shows.
2. It writes the baseline `.esz/accepted.json`, with this command in the repository:

```sh
python3 ci/esz/check.py accept \
  --generated ci/image-browser-test.sh \
  --generated ci/image-browser-test.mjs \
  --generated ci/repeated-runs-test.mjs \
  --input package.json \
  --input pnpm-lock.yaml \
  --input pnpm-workspace.yaml \
  --input excalidraw-app/package.json \
  --input excalidraw-app/vite.config.mts \
  --input excalidraw-app/index.html \
  --input packages/common/package.json \
  --input packages/element/package.json \
  --input packages/excalidraw/package.json \
  --input packages/fractional-indexing/package.json \
  --input packages/history/package.json \
  --input packages/laser-pointer/package.json \
  --input packages/math/package.json \
  --input packages/sloppy/package.json \
  --input packages/utils/package.json \
  --input vitest.config.mts \
  --input setupTests.ts \
  --input tsconfig.json \
  --input .eslintrc.json \
  --input .eslintignore \
  --input .env.production \
  --input Dockerfile \
  --input .dockerignore \
  --input .github/workflows/test.yml \
  --input .github/workflows/lint.yml
```

The trial run is a separate decision. It runs the build and the tests of the project with the rights of the account that starts it, so that account must have no registry login, release token or key in reach.

**Accept this change?**
