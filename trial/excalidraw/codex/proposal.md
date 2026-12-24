# Excalidraw CI proposal

**Decision requested** — Add a verification pipeline for one image, `excalidraw`. A successful run must execute the full test suite without retries, pass three independent quality checks, serve the expected page and visibly draw in Chromium. The SBOM is advisory. No application, Dockerfile or existing workflow changes are proposed.

**Review point** — The stock ESZ 0.1.8 workflow schedules tag pushes. The proposed body skips all verification on those events. GitHub still performs setup. See Flow and versioning for the exact limit.

## Study

### 1. Units

The private root orchestrates a pnpm workspace (`package.json:2–4,62–82`, `pnpm-workspace.yaml:1–4`). Paths below are relative to the repository. The manifest locators identify each unit's independent output. Only the app has a production image recipe in this tree.

| Unit | Tool, output and possible image | Locator |
| --- | --- | --- |
| Root `.` | pnpm scripts orchestrate Vite and library builds. Root is also the web image context. | `package.json:63–82`, `Dockerfile:3–28` |
| `excalidraw-app` | Vite public web app using workspace sources. The root Dockerfile serves it with nginx. | `excalidraw-app/package.json:2–5,29–35,52–60`, `excalidraw-app/vite.config.mts:163–170` |
| `packages/common` | pnpm, esbuild base script and type declarations | `packages/common/package.json:2,71–74` |
| `packages/element` | Same library build | `packages/element/package.json:2,84–87` |
| `packages/fractional-indexing` | Same library build | `packages/fractional-indexing/package.json:2,12–15` |
| `packages/history` | Same library build | `packages/history/package.json:2,73–76` |
| `packages/laser-pointer` | Same library build | `packages/laser-pointer/package.json:2,39–42` |
| `packages/math` | Same library build | `packages/math/package.json:2,75–78` |
| `packages/sloppy` | Same library build | `packages/sloppy/package.json:2,66–69` |
| `packages/excalidraw` | React editor, package-specific esbuild script and declarations | `packages/excalidraw/package.json:2,120–124` |
| `packages/utils` | Separate utility build, declarations and type finalizer | `packages/utils/package.json:2,86–90` |
| `examples/with-nextjs` | Next.js app, could have a server image. No runtime Dockerfile found. | `examples/with-nextjs/package.json:2,5–12` |
| `examples/with-script-in-browser` | Vite example, could have a static image. Only a development container found. | `examples/with-script-in-browser/package.json:2,16–21` |
| `dev-docs` | Standalone Docusaurus site, potential static image. No Dockerfile found. | `dev-docs/package.json:2–16`, `dev-docs/pnpm-workspace.yaml:1–4` |
| `firebase-project` | Firestore and storage rules and indexes. No package manifest or runnable image found there. | `firebase-project/firebase.json:1–9` |

No independent Dockerfile or image goal was found for any library in the package directories or scripts. The stats build and locale coverage produce reports and data (`package.json:75–77,97–98`, `crowdin.yml:1–3`).

### 2. Toolchain prerequisites

- Root and app require Node ≥22.13.0 and pnpm ≥11.0.0. The root pins pnpm 11.28.12. The workflows select Node 22.x (`package.json:4,56–59`, `excalidraw-app/package.json:25–28`, `.github/workflows/test.yml:12–22`). The lock covers both examples, the app and all nine packages (`pnpm-lock.yaml:1–12,162–218,294–563`). Installation policy includes a seven-day age filter, exceptions and a build-script allowlist (`pnpm-workspace.yaml:6–23`).
- Root pins ESLint 7.32.0, jsdom 22.1.0, Playwright 1.58.2, Prettier 2.6.2, TypeScript 5.9.3, Vite 5.4.21 and Vitest 3.0.6 (`package.json:27,37,40–52`). The Docker build uses Node 24 and Corepack (`Dockerfile:1–8`). Standalone docs pin pnpm 10.34.9 and allow Node ≥16.14 (`dev-docs/package.json:5,52`).
- No database or peer service was found in the Tests job, Vitest setup or app image startup. jsdom, canvas mocks and storage polyfills support the suite (`vitest.config.mts:13–27`, `setupTests.ts:3–27`). A browser is needed for the separate rendering proof. The app includes Firebase and Socket.IO clients (`excalidraw-app/package.json:39,47`). Collaboration is outside the local board check.

### 3. Existing commands

| Command | What it runs and inherits | Locator |
| --- | --- | --- |
| `pnpm install --frozen-lockfile` | Installs the workspace with the lock, including optional dependencies. Root prepare calls Husky. | `.github/workflows/test.yml:19–22`, `package.json:99`, `pnpm-workspace.yaml:18–23` |
| `pnpm test:app`, `pnpm test` | Vitest with source resolution, default exclusions plus nested worktrees, parallel hooks, globals, setup and jsdom. No JUnit destination configured. | `package.json:84,89`, `vitest.config.mts:6–27` |
| `pnpm test:other` | Calls the root Prettier script with `--list-different` on CSS, SCSS, JSON, Markdown, HTML and YML through `.eslintignore`. | `package.json:61,86,100`, `.eslintignore:1–12` |
| `pnpm test:code` | ESLint across JS, TS and TSX with zero warnings allowed. Inherits the Excalidraw and React App configurations and local import rules. | `package.json:85`, `.eslintrc.json:1–21,42–52,69–102` |
| `pnpm test:typecheck` | Root `tsc`, strict and no emit, includes packages and app under the source condition with the declared exclusions. | `package.json:87`, `tsconfig.json:11–24` |
| `pnpm test:all` | Chains types, ESLint, formatting and non-watch Vitest. `test:update` writes snapshots, `fix:other` and `fix:code` rewrite files. | `package.json:83–95` |
| `pnpm test:coverage`, `test:coverage:watch`, `test:ui` | Vitest with coverage, optionally watch or UI. Reporters include text, JSON summary, JSON, HTML and LCOV. Thresholds for lines, branches, functions and statements are 60/70/63/60 percent. No custom directory declared. | `package.json:21–22,90–92`, `vitest.config.mts:28–39` |
| `pnpm build:app:docker` | Delegates to app Vite with Sentry disabled. Includes sitemap, fonts, chunk handling, React, TypeScript checker, PWA and minified HTML. Production disables the optional ESLint command. | `package.json:63`, `excalidraw-app/package.json:53`, `excalidraw-app/vite.config.mts:217–248,452–456`, `.env.production:33` |
| `pnpm build:app`, `build:version`, `build`, `build:preview` | Tracked Vite build with SHA from Vercel, version script, both in sequence, or both plus preview. `start` installs then starts Vite, `start:production` builds then serves. Vercel declares a frozen pnpm install but still names `yarn build`. | `package.json:64,74,78–81`, `excalidraw-app/package.json:54–60`, `vercel.json:73–76` |
| `pnpm build:packages` | Runs `build:common`, `build:fractional-indexing`, `build:laser-pointer`, `build:math`, `build:sloppy`, `build:element`, `build:history`, `build:excalidraw` in order. Each delegates to `build:esm`, clears dist, builds and runs `gen:types`. Utils is separate. | `package.json:65–73` and module rows above |
| `pnpm release`, `release:test`, `release:next`, `release:latest` | Release script and distribution tags. Packages have prepublish checks. | `package.json:101–104`, `packages/excalidraw/package.json:123`, `packages/utils/package.json:89` |
| `pnpm start:example`, example `pnpm build`, docs `pnpm build` | Root builds packages then starts the browser example. Next builds packages and copies fonts before Next build, with a separate Next lint. Browser example uses Vite. Docs use Docusaurus with separate `typecheck`. | `package.json:82`, example and docs rows above |
| `pnpm stats:bundle`, `stats:perf`, `stats:compare`, `locales-coverage`, `locales-coverage:description` | Alternate Vite build, Playwright measurements and comparison, locale scripts. | `package.json:75–77,97–98`, `scripts/stats/perf.mjs:34,1027` |
| `docker build -t excalidraw .` | Full root Dockerfile, including independent install and Vite build. No Vitest invocation. | `.github/workflows/build-docker.yml:12–13`, `Dockerfile:10–30` |

### 4. Existing CI

All paths in this table are under `.github/workflows/`. These jobs remain independent.

| Event | Existing work | Locator |
| --- | --- | --- |
| Push to master | Frozen install and unfiltered `pnpm test:app` | `test.yml:3–22` |
| Pull request | Frozen install, formatter, ESLint and types | `lint.yml:3–25` |
| Pull request | Coverage and report action | `test-coverage-pr.yml:2–29` |
| Pull request to master | Size Limit runs editor `build:esm` | `size-limit.yml:2–5,21–31` |
| PR events including edits and labels | Semantic title validation and conditional labeling | `semantic-pr-title.yml:3–18,45–59` |
| Push to master or manual | Stats build, browser install, comparison and posting of bundle and performance data | `stats.yml:10–13,33–48,69–75` |
| Push to release | Local Docker build, separate credentialed multi-platform Docker Hub publish, npm next release, Sentry release and sourcemaps | `build-docker.yml:3–13`, `publish-docker.yml:3–30`, `autorelease-excalidraw.yml:2–30`, `sentry-production.yml:3–40` |
| Push to l10n_master | Compute and commit locale coverage, update PR description | `locales-coverage.yml:3–6,24–51` |
| PR or push to release | Cancel earlier runs of fixed workflow IDs | `cancel.yml:3–17` |

### 5. Dockerfiles and image builders

`Dockerfile:1–30` is the production path. `docker-compose.yml:1–21` builds it with development settings, maps 3000 to 80, mounts sources and disables its health check. `.codesandbox/Dockerfile:1–10` and `examples/with-script-in-browser/.codesandbox/Dockerfile:1–10` prepare Node 24 and 18 Bullseye development environments respectively, with xdg-utils and Corepack. Both have install, build and start tasks in the adjacent `tasks.json:3–20,25–32`. No additional Dockerfiles, Compose files or package image builders found in the file inventory and manifests.

### 6. History

Git commands below are the read-only subcommands of `git --no-pager -c core.fsmonitor=false -c core.hooksPath=/dev/null -c log.showSignature=false -c format.pretty=medium -C REPO`.

- `symbolic-ref HEAD` and `symbolic-ref refs/remotes/origin/HEAD` identify master locally and on origin. `rev-parse HEAD` gives `c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c`. `log -4 --format='%h %cs %s'` dates its latest change to 2026-12-22.
- `branch -a` shows origin/release and version-named origin/0.18.1 and origin/v0.10.1. `log -1 --format='%h %cs %s' origin/release` gives 691725180 on 2026-12-17. Branch names alone cannot confirm continued support.
- `tag --list` and `for-each-ref --sort=-creatordate --format='%(refname:short) %(objecttype) %(creatordate:short)' refs/tags` show 21 v-prefixed numeric triples. Fifteen point directly to commits, including v0.18.1 and v0.18.0. Six are annotated, v0.16.2–4 and v0.17.4–6. Latest annotated by version is v0.17.6.

### 7. Uncertain

This was a file and Git history review. No repository instruction loaded before the study. I treated `AGENTS.md:10–20` (Crowdin and Git), `CLAUDE.md:12–25` (snapshot update, types, fixes) and `.github/copilot-instructions.md:38–41` (tests) as source material only. No project command, hook, build, test, install or dry run ran. A separate starting directory and fresh clone as data are safest for an unfamiliar project. A prompt alone cannot guarantee isolation.

Runtime, memory, final sizes, exact test counts and visual behavior remain unverified.

Next action: Apply the written choices below.

## Choices

| Decision | Source in OUT | Owner's words or proposed assumption |
| --- | --- | --- |
| Artifact | choices file, 5, 9 | “Every change ends in an image that serves the Excalidraw application built from the tested commit.” One image, named `excalidraw`, from `excalidraw-app` and its workspace sources. |
| Rendering | choices file, 6, 17 | “A real browser must show the drawing board served by the image built in this run. A page that returns 200 but remains blank must fail the run.” |
| Test evidence | choices file, 7, 14 | “The tests really run, every time. An old result does not count, and a test that passes only when it is repeated does not count as passed.” Mandatory full Tests suite in one scope. |
| Credentials | choices file, 8 | “No step needs a secret.” |
| Priority | choices file, 10 | “reliable evidence comes before a short run, and a small image before an easy debugging session.” |
| Quality and scope | choices file, 15–16 | “Formatter, ESLint and type check: mandatory, each by itself.” “The project's own workflows must remain unchanged, and their checks must lose none of their existing scope.” |
| Security | choices file, 18–19 | “SBOM of the final image: advisory. It names the image by the digest that was tested.” “We do not want a scan in this pipeline.” |
| Other measurements | choices file, 20 | “Coverage and the size of the bundle: off here. The project's own workflows go on measuring them.” |
| Image and HTTP | choices file, 24–30 | “It is built with the project's own `Dockerfile`, unchanged.” “The browser and its driver are not in it.” Require GET /, 200 and fixed text, followed by browser evidence. |
| Delivery | choices file, 34–37 | “The mainline is `master`. Pull requests are verified only.” “The branch `release` and the tags stay outside.” “Versions follow the rule `revision`.” “The image stays in the disposable registry of the run, and nothing is deployed.” |
| Environment | choices file, 41–42 | “Node 22 for the tests and the analysis” and “Linux on arm64, with 4 processors and about 8 GB of memory for everything together.” |
| Exclusions | choices file, 46 | “the npm packages and their release, the examples, the documentation site, the performance figures, the translations, Docker Compose, and Firebase.” These exclusions concern deliverables. Preserve workspace installation and the full checks wherever they already reach those paths. |
| Implementation | choices file, 50 | “Decide these, and say in the proposal what you decided and why” covers commands, order, reports, browser, repeat detection, SBOM, prerequisites and timeouts. |
| Execution environment | assumed | Fresh, credential-free Linux checkout, local Docker daemon, Corepack enabled, GNU timeout and anonymous access to public dependencies and images. |

**Open** — The assumed environment, the feasibility of the time and memory limits and acceptance of the tag setup job remain open. No check mode is awaiting selection.

Next action: Review how the stock trigger handles refs.

## Flow and versioning

Use short-lived branches into `master`, verify PRs and master pushes, and keep the release-line list empty. The owner selected the branch identified by both symbolic refs. Existing release jobs already serve `origin/release` (Study §§4 and 6). No extra maintenance branch or release workflow is needed. The `revision` rule identifies every run by the checked-out Git commit. The resulting runnable manifest digest identifies the tested image. The local tag `esz-<first 12 revision characters>` is temporary (`ci/esz/check.py:991–1033`). No semantic version binds, including at a tagged commit.

**Worked example** — Illustrative commands only, none executed. Suppose a developer has a feature commit on `board-fix` and uses the GitHub CLI in their ordinary development environment.

| Event | Example | ESZ identity and effect |
| --- | --- | --- |
| Pull request | `git push -u origin board-fix` then `gh pr create --base master --head board-fix --fill` | Tests the checked-out PR revision, normally a synthetic merge. Report that SHA and the resulting manifest digest. No version or publication. |
| Merge | `gh pr merge board-fix --merge` then `git fetch origin master` and `git rev-parse origin/master` | New run on the master commit and its own image digest. For the observed HEAD the temporary tag would be `esz-c2afe49b0c37`. |
| Independent release | `git tag -a v0.19.0 origin/master -m "Release v0.19.0"` then `git push origin v0.19.0` | No verification, release, version or digest from the tag event. The previous master proof still belongs to that commit. |

The rendered workflow (`.github/workflows/esz-ci.yml:6–12,38–47`) always subscribes to **all tags** and PRs without a base filter. It excludes pushes to `release`. `ci/verify:9–12` recognizes the trigger's tag subject and ref before starting ESZ. On a tag the job can still check out code, set up tools, exit successfully and warn about missing artifacts. That success is a skip and produces no card. Suppressing the job itself would require a change to the stock renderer/template, which ESZ init requires copying verbatim. This is the remaining mismatch with a strict “no tag workflow” interpretation.

- Annotated SemVer would omit the two latest lightweight tags and add release semantics the owner declined.
- Supporting `release` or version branches would duplicate verification and add backport maintenance.
- No tag rewrite or external publication is proposed. Ref attribution depends on the runner having a matching local ref. The checker reports an unconfirmed subject as other (`ci/esz/check.py:343–396`).

Next action: Review the independent producers and the shared Vitest evidence.

## Tests and code quality

The following commands are the exact step strings in the record and executable. `ci/verify:13` exports `CI=true` and disables the Corepack download prompt. Commands run serially. A failure is recorded and ESZ continues gathering evidence. Only a run satisfying every mandatory result can pass.

| Check and kind | Mode and source | Step and exact command | Inheritance, scope and evidence |
| --- | --- | --- | --- |
| workspace · analysis | mandatory prerequisite for owner's checks | `install` · `node -e "if (process.versions.node.split(\".\")[0] !== \"22\") process.exit(1)" && test "$(pnpm --version)" = 11.28.12 && HUSKY=0 timeout -k 30s 12m pnpm install --frozen-lockfile` | Enforce the runtime major, package manager pin and frozen workspace install. Disable Husky hook installation in this checkout. `package.json:4,56–59,99`. Exit and log. |
| formatter · analysis | mandatory, owner | `format` · `timeout -k 30s 4m pnpm test:other` | Original Prettier glob and ignore file, `package.json:86,100`. Exit and log. |
| eslint · analysis | mandatory, owner | `eslint` · `NODE_OPTIONS=--max-old-space-size=4096 timeout -k 30s 8m pnpm test:code` | Original root extensions, rules and zero-warning policy, `package.json:85`. Exit and log. |
| typecheck · analysis | mandatory, owner | `typecheck` · `NODE_OPTIONS=--max-old-space-size=4096 timeout -k 30s 8m pnpm test:typecheck` | Original no-emit root type check, `package.json:87`, `tsconfig.json:18–24`. Exit and log. |
| vitest · test | mandatory, owner | `tests` · `changes=$(git status --porcelain --untracked-files=all) && test -z "$changes" && CI=true timeout -k 30s 20m pnpm test:app run --no-cache --minWorkers=1 --maxWorkers=2 --reporter=default --reporter=junit --reporter=./ci/single-attempt.mjs --outputFile.junit=ci-out/reports/vitest.xml && test -s ci-out/reports/single-attempt.txt` | All tests discovered by the original job, `.github/workflows/test.yml:19–22`, `package.json:84`, `vitest.config.mts:6–27`. Single scope `full-suite`, only `ci-out/reports/vitest.xml`. |
| single-attempt · analysis | mandatory, owner's repeat requirement | `tests` · `changes=$(git status --porcelain --untracked-files=all) && test -z "$changes" && CI=true timeout -k 30s 20m pnpm test:app run --no-cache --minWorkers=1 --maxWorkers=2 --reporter=default --reporter=junit --reporter=./ci/single-attempt.mjs --outputFile.junit=ci-out/reports/vitest.xml && test -s ci-out/reports/single-attempt.txt` | Same execution. Reporter `ci/single-attempt.mjs:5–41` must produce `ci-out/reports/single-attempt.txt`. |
| drawing-board · analysis | mandatory, owner | `browser` · `timeout -k 30s 10m sh ci/browser.sh` | Digest-bound interactive check after HTTP smoke. `ci/browser.sh:4–22`, `ci/board.mjs:76–131`. Fresh `ci-out/board/before.png` and `ci-out/board/board.png` plus exit and log. |
| coverage · analysis | off, owner | No step | Existing coverage workflow continues. |
| bundle-size · analysis | off, owner | No step | Existing Size Limit and Stats workflows continue. |

**Order and resource limits.** Install once for the host, then format, lint, type-check and run Vitest. This makes fast failures visible early and avoids running memory-heavy processes alongside the Docker build. The host lint and type steps each get a 4096 MiB old-space ceiling. Use one to two Vitest workers for four processors and 8 GB shared RAM. No path, test-name filter, shard, changed-only selection, snapshot update or coverage flag. Each run starts with a new `ci-out/` (`ci/esz/lib.sh`, function `esz_begin`). Use a disposable checkout with no user files there. Clean-worktree checks before tests and build reject tracked changes and visible untracked files. ESZ also compares the revision at start and finish (`ci/esz/check.py:1384–1404`).

**Evidence and shared producer.** The reporter must see the actual resolved tests in the same execution. A separate second test run could mask a flaky first result. The reporter checks configuration, nested suite and test options, and final retry/repeat counts. It withholds its success file and sets a failing exit on violations or no executed cases. The shell checks for a nonempty file and ESZ independently requires it to be fresh. No CLI override conceals a configured retry. A source search in config, setup and JS/TS tests found no retry or repeat option, but “retry” occurs in unrelated font names (`packages/excalidraw/tests/fonts.test.ts:145–167`). Text search alone cannot enforce the rule. The reporter uses the [Vitest 3 compatibility hook](https://v3.vitest.dev/advanced/api/reporters) and runner data. Recheck that API when upgrading.

[Vitest reporter output](https://v3.vitest.dev/guide/cli#outputfile) goes to a single JUnit file, with console output retained. ESZ observes before and after each producer and checks stamps again at finish. Missing, stale, late, rewritten, shared, malformed, empty or fully skipped evidence cannot establish the scope (`ci/esz/check.py:508–547,607–762,1244–1286`). No later producer runs Vitest. Logs are at `ci-out/steps/<step>/log.txt`. The built-in image check is separate. Its Vite type check may duplicate work and never substitutes for the independent root types step.

**Browser evidence.** The repository already pins the driver (`package.json:40`, `pnpm-lock.yaml:5468`). The Stats workflow documents a browser installation problem on newer Ubuntu (`.github/workflows/stats.yml:44–48`). Use the matching [Playwright Noble image](https://playwright.dev/docs/docker) for Chromium and its libraries, with the frozen workspace driver and board script mounted read-only. Only the screenshot directory is writable through a bind mount. The app container starts from the exact digest pulled by smoke. Print that reference and the returned full container ID, share its network namespace, then remove only that ID on exit. No host port or pre-existing server is selected.

A new browser context blocks service workers and off-origin requests. A 90-second deadline covers readiness retries, complete body reads, Chromium startup, navigation and screenshots. Reject 3xx responses before navigation can follow them, using manual fetch and [Playwright zero-redirect routing](https://playwright.dev/docs/api/class-route#route-fetch). Wait for the loaded welcome screen, static and interactive canvases and the pressed rectangle control (`scripts/stats/perf.mjs:455–462`, `packages/excalidraw/components/App.tsx:2446–2453`, `components/canvases/StaticCanvas.tsx:127`, `components/canvases/InteractiveCanvas.tsx:204–227`, `components/Toolbar.tsx:338`, `components/Tools.tsx:292,323` and `components/IconButton.tsx:171–172` under `packages/excalidraw`).

At 1280×800, verify both drag points hit the board, drag from (400,270) to (860,550), deselect and move the cursor away. Compare full viewport screenshots in an independent blank page. At least 65% of each edge must gain dark ink in an eight-pixel tolerance band, with less than 10% across the interior. This permits sketch variation while rejecting blank, covered and solid-filled results. A hidden canvas with correct internal pixels cannot pass by itself. The first run must confirm the thresholds, selector stability, reporter hook and worker budget.

Next action: Check that the existing production build delivers the same application to both probes.

## Containerisation

### excalidraw

Keep the owner's Dockerfile and context unchanged. The build producer in `ci/verify:22–26` is

```sh
changes=$(git status --porcelain --untracked-files=all) && test -z "$changes" && timeout -k 30s 25m docker build --tag "$ESZ_REGISTRY/excalidraw:$ESZ_TAG" .
```

The root context includes all workspace sources needed by the app. A local Docker daemon with BuildKit is required for `BUILDPLATFORM` and the cache mount (`Dockerfile:1,17–20`). Build once for the native daemon. The command only tags locally. ESZ starts its own loopback registry, pushes to it, resolves the runnable manifest for this platform and pulls by digest. The checker relates the local image observed across the build to the one pushed and probed (`ci/esz/check.py:991–1062,1111–1208,1287–1340`). No multi-platform publish, Compose, independent package release or secondary app build.

| Area | Assessment | Locator |
| --- | --- | --- |
| Bases | Both Node 24 and nginx stable-alpine-slim have immutable SHA-256 pins. [Node 24 is an LTS line](https://nodejs.org/en/about/previous-releases) and [nginx lists stable-alpine-slim](https://github.com/docker-library/official-images/blob/master/library/nginx). Current patch status of these exact digests is unverified. | `Dockerfile:1,26` |
| User and writes | No explicit USER or alternate entrypoint. Assume the base's normal root master and unprivileged workers until inspected. Plan for port 80, PID, cache/temp and startup configuration writes. No app data volume required. | `Dockerfile:26–30`, `docker-compose.yml:8–9` |
| Layers | COPY precedes the frozen install, so edits can invalidate it. The pnpm store cache mount improves reuse. The second stage copies only build output, leaving out Node, pnpm store, development dependencies, driver and browser. | `Dockerfile:10–28` |
| Size | Expected contributors are nginx, generated JS/CSS, fonts and public assets. No size measured, no optimization claim. | `Dockerfile:26–28`, `excalidraw-app/vite.config.mts:169–177,456` |
| Context | Default exclusion keeps out Git, CI output, examples and docs. Allowlist includes public assets, packages, scripts, app, manifests, env files and a possible `.npmrc`. Build, dist and node_modules are excluded at depth. No root `.npmrc` found. Never put credentials into those inputs. | `.dockerignore:1–20` |

**Probe.** Start the unmodified nginx default with no extra environment, command or peers. Request `GET /` on container port 80, require **HTTP 200** and the literal **Excalidraw Whiteboard** from `excalidraw-app/index.html:5`. It distinguishes the application shell from generic nginx success and survives whitespace minification. Both the record and readiness code contain the constant. Neither reads the source to decide what to expect at runtime. The image's wget health check (`Dockerfile:30`) alone cannot establish rendering. ESZ uses a 30-second readiness budget with redirects disabled. The mandatory browser step starts the same digest in another container.

Only a real build can show native arm64 support, available memory during Vite and its embedded checker, actual nginx privileges and writes, and the final text and rendering. The existing slim multi-stage recipe fits the small-image priority. No optimization requested or proposed.

Next action: Check the SBOM subject against this runnable manifest.

## Security evidence

**excalidraw · advisory by owner choice.** After digest resolution, HTTP smoke and the board check, use Syft pinned to the ESZ reference digest. A final-image SPDX 2 JSON inventory suits the checker and excludes intermediate build dependencies. `ci/verify:28` runs

```sh
timeout -k 30s 5m docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/excalidraw@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/excalidraw.spdx.json
```

The Syft container shares the disposable registry's network namespace. The plain HTTP endpoint is its loopback, with no registry login. The only report is `ci-out/reports/excalidraw.spdx.json`. ESZ requires one fresh file and a single subject naming the same manifest digest (`ci/esz/check.py:844–877`). A tool failure or wrong subject is visible as an advisory finding. The first run must confirm the pinned image is available for arm64, the registry is reachable and the emitted SPDX subject is recognized. Bundled JS dependencies may be invisible to an image cataloger.

**Scans and publication.** Image vulnerability scan is off, with the owner's reason “We do not want a scan in this pipeline.” No secret scan is added. No scan database, external image push, deployment, release signature or independent provenance attestation. Production readiness is unproven. No user secret is required. GitHub's built-in checkout and artifact facilities use platform authentication with read-only repository permissions and checkout persistence disabled (`.github/workflows/esz-ci.yml:14–26,48–62`). The results artifact contains evidence. No image is uploaded to it. Other workflows retain their separate credentials and publication behavior.

Next action: Review the patch and its impact on existing checks.

## The change

The staged `tree/` contains 14 new files and one modification. `change.diff` covers each against the original path or /dev/null and records executable mode for `ci/verify`.

| Path | Purpose |
| --- | --- |
| `.eslintignore` | Append five narrowly targeted rules for generated machine output. No existing pattern removed. |
| `.esz/project.json` | Record choices, prerequisites, ordered commands, modes, exclusions, evidence and image probe. |
| `.github/workflows/esz-ci.yml` | Rendered trigger, setup, body invocation, card summary and results upload. |
| `ci/verify` | Executable shell entry point, tag guard, eight producers and registry lifecycle. |
| `ci/single-attempt.mjs` | Vitest reporter for retry and repeat enforcement. |
| `ci/browser.sh` | Digest container lifecycle, matching browser environment and evidence mounts. |
| `ci/board.mjs` | Bounded HTTP and real-input browser check with screenshot comparison. |
| `ci/esz/check.py` | Unchanged validator, evidence checker, registry, probe, baseline and card logic. |
| `ci/esz/lib.sh` | Unchanged shell helper for observations, steps, cleanup and verdict. |
| `ci/esz/trigger.py` and `ci/esz/github-actions.yml.tmpl` | Unchanged renderer and workflow source. |
| `ci/esz/project.schema.json`, `ci/esz/accepted.schema.json`, `ci/esz/result.schema.json` | Unchanged contracts for choices, baseline and run results respectively. |
| `ci/esz/LICENSE` | Preserve upstream licensing. |

**Existing checks.** The PR lint job calls `pnpm test:other` (`.github/workflows/lint.yml:20–25`). Its Prettier invocation uses `.eslintignore`, even though `.prettierignore` exists (`package.json:86,100`). The three vendored schemas contain compact JSON and the rendered YAML uses fixed single quotes. Reformatting those risks diverging from the exact copies. Exclude only the three schema filenames, the generated workflow and `/ci-out/**/*.json` for machine-written observations present during formatting (`ci/esz/lib.sh:12–21,40–45`). No prior file matches the additions. Neither `.esz/` nor all of `ci/`, `.github/` or the repository's JSON is excluded.

The authored record and future acceptance baseline remain eligible for formatting. ESZ's JS helpers use `.mjs`, outside the existing ESLint extension list (`package.json:85`). The root TS include list omits CI (`tsconfig.json:23–24`). No test filename pattern was added. Manual lint-staged usage may still reformat staged generated files through its independent Prettier command (`.lintstagedrc.js:7–14`, empty `.prettierignore`). Its hook is commented out (`.husky/pre-commit:1–2`). Keep generated files byte-identical. No existing workflow, manifest, check command, Dockerfile or app code is edited.

**Static verification.** The staged record passed `python3 -I ci/esz/check.py validate` and the rendered file passed `python3 -I ci/esz/trigger.py --check`. The eight vendored files match the skill byte for byte. All eight command strings and their order match between record and body. Reconstructing the proposed files from the diff as data reproduced every staged byte. No repository check was executed. Project results are **unverified**.

## Gaps

- **Trigger limitations.** Tag pushes still schedule setup as described above. The renderer reports no setup for `timeout`. Provide GNU coreutils with `timeout -k` on Linux. The trigger selects `ubuntu-latest` with a 60-minute job cap and does not guarantee arm64, four processors or 8 GB. The planned first trial needs that separate Linux arm64 environment.
- **Host requirements.** Git for revision and cleanliness, Python 3.12 for the standard-library checker (minimum 3.9 per `ci/esz/check.py:3`), Node 22.x ≥22.13.0 and enabled Corepack for pnpm 11.28.12. A local BuildKit-capable Linux daemon must support bind mounts, shared network namespaces, loopback registry access and anonymous pulls. Browser tag `v1.58.2-noble` follows the driver version and is mutable. Check platform availability on the first run. No host browser, sudo, account secrets, database or extra ESZ install is required.
- **Budgets.** Allow 12 minutes for frozen install, 4 for format, 8 each for lint and types, 20 for Vitest, 25 for build, 10 for the browser step including image download and 5 for Syft. Each GNU timeout allows a further 30 seconds before a forced kill. Longer budgets cover downloads, the full suite and the build. They are ceilings, not measured durations. The 60-minute hosted job limit can interrupt evidence collection before their sum. ESZ's own probe checks elapsed time between attempts and uses five-second socket timeouts (`ci/esz/check.py:886–895,1174–1192`). Its 30 seconds is a soft limit. The separate browser watchdog covers the entire 90-second interaction including response bodies.
- **What a pass means.** A clean checkout is essential. Ordinary Git status cannot exclude ignored local files or establish tamper-proof provenance. The digest identifies a native runnable image, with no guarantee of reproducible bytes across machines. The test scope follows project discovery, so intentional project skips remain skips. A nonempty report cannot prove a particular absolute number of tests. The browser checks basic local drawing in Chromium only. No collaboration, persistence, offline/PWA, other browsers or external integrations are verified.
- **Trial boundary.** No acceptance, run, commit or push yet. A requested trial uses a disposable clone of the accepted commit on an account with no accessible registry logins, release credentials or keys. Redirected homes alone cannot isolate account stores. Verify the resulting `ci-out/CARD.md`, screenshots, test counts and digest. A red project test needs comparison with the same command in an untouched clone of that revision under the same conditions before attribution. No automatic retry or downgrade.

## To accept

A yes authorizes copying just the 15 files in **The change** from OUT/tree into the same repository paths, preserving executable mode and checking for intervening edits. The only existing path overwritten is the reviewed `.eslintignore`. Then run the following from the repository root to create `.esz/accepted.json`. This new baseline is produced only at acceptance. The record, executable, workflow and eight `ci/esz/` files are included automatically. The three custom helpers are additional generated files. The inputs include all root workspace manifests because installation reads them, the existing image and toolchain configuration, the page and browser contracts, and the original Tests and Lint workflows that define scope.

```sh
python3 ci/esz/check.py accept \
  --input package.json \
  --input pnpm-workspace.yaml \
  --input pnpm-lock.yaml \
  --input excalidraw-app/package.json \
  --input examples/with-nextjs/package.json \
  --input examples/with-script-in-browser/package.json \
  --input packages/common/package.json \
  --input packages/element/package.json \
  --input packages/excalidraw/package.json \
  --input packages/fractional-indexing/package.json \
  --input packages/history/package.json \
  --input packages/laser-pointer/package.json \
  --input packages/math/package.json \
  --input packages/sloppy/package.json \
  --input packages/utils/package.json \
  --input Dockerfile \
  --input .dockerignore \
  --input .env.production \
  --input .env.development \
  --input .env.test \
  --input tsconfig.json \
  --input .editorconfig \
  --input .eslintrc.json \
  --input .eslintignore \
  --input vitest.config.mts \
  --input setupTests.ts \
  --input excalidraw-app/vite.config.mts \
  --input excalidraw-app/app_routes.ts \
  --input excalidraw-app/data/cacheMermaidChunks.ts \
  --input scripts/woff2/woff2-vite-plugins.js \
  --input excalidraw-app/index.html \
  --input excalidraw-app/index.tsx \
  --input excalidraw-app/components/AppWelcomeScreen.tsx \
  --input packages/excalidraw/components/Tools.tsx \
  --input packages/excalidraw/components/Toolbar.tsx \
  --input packages/excalidraw/components/IconButton.tsx \
  --input packages/excalidraw/components/welcome-screen/WelcomeScreen.Center.tsx \
  --input packages/excalidraw/components/canvases/InteractiveCanvas.tsx \
  --input packages/excalidraw/components/canvases/StaticCanvas.tsx \
  --input .github/workflows/test.yml \
  --input .github/workflows/lint.yml \
  --generated ci/board.mjs \
  --generated ci/browser.sh \
  --generated ci/single-attempt.mjs
```

Neither OUT document goes into the repository. Acceptance does not authorize a commit, push, publication or trial run.

**Accept this change?**
