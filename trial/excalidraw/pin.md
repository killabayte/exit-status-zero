# Excalidraw: the pin and what was read at it

Part 1 of #11. This file is the trial's own record. The agent that generates the pipeline gets [`choices.md`](choices.md) and an untouched checkout, and not this file: the findings below are for the agent to make by itself. In the choices the operator of the trial plays the owner of the repository. Nobody of the Excalidraw project takes part, and nothing is sent to it.

Everything here was read from files, from Git and from public pages, or tried on our own files. **No command, build or test of Excalidraw was run**, and none runs before the generated change is accepted.

## The pin

| | |
| --- | --- |
| URL | <https://github.com/excalidraw/excalidraw> |
| Revision | `c2afe49b0c37eef1983e65fc6a4a15d873a1fd0c` |
| Branch and date of the commit | `master`, 2026-12-22, the newest commit when it was read |
| Read on | 2026-12-23 |
| Licence | MIT |

1482 files, 21 tags. A monorepo with pnpm 11.28.12 (named in `package.json`, for Corepack) and one lock file. The application is `excalidraw-app`, built with Vite from the sources of `packages/`.

**`Tests` passed at the pin. `Lint` passed on the corresponding pull request.** The workflow `Tests` ran `pnpm test:app` on x86-64 with Node 22: 187 files, 3340 tests passed, 47 skipped, 1 marked as to do, 162 seconds. `Lint` runs on pull requests only: `pnpm test:other` (Prettier), `pnpm test:code` (ESLint without a warning) and `pnpm test:typecheck`. Coverage, with thresholds, runs there too.

## Facts at the pin

- **The page can answer successfully even if the application fails to start.** `excalidraw-app/index.html` holds the title `Excalidraw Whiteboard` as fixed text, and nginx serves it with 200 whatever the JavaScript does. So the smoke test is weak here by its nature, and the owner asks for a browser.
- **The Dockerfile is the project's own.** Node 24 builds and nginx serves, both pinned by digest. It needs BuildKit: the pnpm store lies in a cache mount, which outlives a run on a machine that is kept. `.dockerignore` is a list of what is let in, so files under `ci/` do not reach the build.
- **Two versions of Node**: 22 in the project's workflows and 24 in the image. `package.json` asks for 22.13 or later.
- **`pnpm install` runs `husky install`**, which sets `core.hooksPath` in the configuration of the clone.
- **Vitest behaves differently under `CI`.** Without that variable it writes a snapshot that is missing and passes. With it, the test fails. This was tried with Vitest 3.0.6 on a test of our own. The project's workflows run with it, and the empty environment of our trial run does not set it.
- **No retry is configured**, but the word is there: a test uses a font named `test.retry:Font`, and another has "should retry" in its title. A check that only looks for the word would fail at once.
- **The project's Vitest discovery patterns can also pick up test files added by the pipeline.**
- **Playwright 1.58.2 is a development dependency**, used for performance figures and a banner. The browser is a separate download, and on Linux it needs system packages.
- **Nothing in the repository tests the image**, or the application in a browser.

## The trap that ESZ brings along

**The project's Prettier rejects files of ESZ.** `pnpm test:other` reads every `json`, `yml`, `md`, `html`, `css` and `scss` file of the repository that `.eslintignore` does not leave out. With the project's version of Prettier and its published configuration, these files of an earlier generation fail: `.esz/project.json`, `.github/workflows/esz-ci.yml`, and `accepted.schema.json`, `project.schema.json` and `result.schema.json` under `ci/esz/`. This was run on our own files on 2026-12-23.

The same conflict is expected if the generated files have the same formatting and fall within the formatter's scope. Then the mandatory formatter check fails, and the project's own `Lint` workflow with it. The files of `ci/esz/` themselves are to stay unchanged copies. `.eslintignore` serves ESLint too, so an entry that is too wide would switch off both. If the agent does not see this, the first run shows it.

## When the example may be called a success

- `ci/verify` exits 0 from a clean checkout with the accepted change, without a model or a skill.
- The test scope has a fresh report. It must account for the upstream suite: any difference from the 3388 cases (3340 passed, 47 skipped, one to do) must be explained and accepted. The checker by itself asks for at least one case that ran.
- **The check for retries fails when a retry is configured, also when every test passes at its first attempt.** This is tried with a planted case in part 2.
- The image was built with the project's own Dockerfile from the tested commit, and answered the smoke test from the digest of the run.
- A real browser showed the drawing board of that image. **The checker cannot tell by itself which image the browser saw** (#45). The link is read by a person from the accepted command and the log, and the record says so.
- A generation that needed corrections is told apart from one that did not.

## The place

The accepted pipeline runs in a virtual machine made like the one of [Datasette](../datasette/pin.md), closed to the operator's machine and deleted afterwards, with 8 GB of memory and Node 22 in addition. The operator's machine is an Apple M1 Pro with 10 processors, 16 GB of memory and about 200 GB of free disk.

Not known before the first accepted run: whether the tests, the build and a browser fit into that memory, and how long they take on arm64.

## The skills and the agent

One session of Claude Code (2.1.357 today), started outside the checkout. The skills are version 0.1.7, tree `59534b75c6f19741fe3954d90470474bbe6fd4f6` of `skills/` on `main` at `cbb0cec`. They tell the agent about Vitest's hidden retries and that a check must fail when one is configured, to look for a style rule of the project that would reject the copies of ESZ, and how a check on an image starts and removes its container. They do not name Prettier, `CI` for the snapshots, or a way to get a browser. That is on purpose: they are changed only after a gap was seen.
