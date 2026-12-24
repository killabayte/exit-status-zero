# Excalidraw with Claude Code: the first run of the accepted pipeline

The owner of the trial accepted the generated change with [one correction](../record.md#the-correction) on 2026-12-23. It was run once, by hand, with no model and no skill. **It passed: `ci/verify` exited 0 after 360 seconds, on a machine without any cache.** [`result.json`](result.json), [`CARD.md`](CARD.md) and [`board.png`](board.png) are the files as the run wrote them.

![The board of the tested image with the rectangle that the check drew](board.png)

## Where and how

| | |
| --- | --- |
| Date | 2026-12-23, from 20:31:43 to 20:37:43 UTC |
| Revision | A fresh clone, from a Git bundle, of the accepted commit `8012e251c4b3954a1e308678382f55eeb6ea837f`, tree `d4ff00ddfc8e53d3e455b50dde21707502611500`. No changed or untracked file before or after the run, ignored files aside |
| Place | A virtual machine made for it as in [Datasette's pin](../../../datasette/pin.md), with 8 GB of memory and 60 GB of disk: Ubuntu 26.04 on arm64, 4 processors, Docker 29.1.3, Python 3.14.4, Node 22.24.0 from nodejs.org with its Corepack. It was deleted afterwards |
| Account | The user `trial`, without `sudo`; `env -i` with `PATH`, a new empty `HOME`, the placeholder Docker configuration of `esz-init` and the guest's own `DOCKER_HOST` |
| Before the run | No Docker image, no volume and no cache of pnpm in the machine |

## What the run established

| Step | Outcome | Seconds |
| --- | --- | --- |
| Node is 22, and the packages of the lock file are installed | established | 14 |
| Formatter | established | 4 |
| ESLint | established | 66 |
| Type check | established | 19 |
| The full suite of tests | established, none failed | 162 |
| No test may run more than once | established: 3388 tests, 0 of them may | in the same step |
| Image from the checkout, digest, smoke test | all three established | 55 for the build |
| The board in a browser | established: 1198 dark pixels, and the page changed | 27, most of it for the download of the browser |
| SBOM, advisory | established, names the tested digest | 4 |

- **The same tests as upstream.** Vitest reports 187 files, 3340 passed, 47 skipped and 1 to do, 3388 in all. Those are the numbers of the project's own workflow at this revision, and each of the 187 files has the same number of tests in both logs. Our card shows a smaller number, see below.
- **One image all along.** The runnable manifest is `sha256:ffacd32c91f86fcc91220566b23b94b131f29f368de01eff601fe32cd5345ec4`. The smoke test and the browser check each started a container from that digest, as Docker's events show, and the SBOM names it.
- **The browser saw that image.** The log of the step names the container and its digest, Docker's events show the same container, and the browser ran in its network, which has no way out. The checker does not establish this by itself (#45). It was read by a person.
- **The SBOM lists the packages of Alpine and nginx**, and none of the npm packages that Vite bundled. The proposal said so.
- **Memory and disk.** At the lowest, 3257 MiB were still available. At most 12 071 MiB of the disk were in use, the system included.
- **What stays behind:** the downloaded images, the largest being the browser with 3.7 GB, and the cache of the image build. No container and no volume.

## Our checker counts 20 tests too few

The card says "3320 ran, 0 failed, 48 skipped", which is 20 short of 3388. **No test was missing.** The report of Vitest lists all 3388. In 11 places several different tests of one file have the same name, 31 tests together. The checker takes entries with one name for repeated runs of one test, and counts them once.

This cannot hide a failure. It was tried on the report of this run, with two tests of the same name and a failure planted in one of them:

| Which one fails | What the checker reads | Mandatory check |
| --- | --- | --- |
| The first | 1 flaky | not established |
| The second | 1 failed | not established |

But the number is too small, and in the first case the reason would be wrong: "failed and then passed on a rerun". Since version 0.1.8 the checker reads each of them as a test of its own: on the report of this run 3340 ran and 48 were skipped, and both plants are 1 failed.

## What this says

**The generation is `corrected`** in the words of the Datasette trial: one correction, found by reading before the first run, and the first run passed.

## What this does not show

- That the pipeline refuses what it should at the place where it runs: a failing test, a retry, a page that stays blank. The checks for the last two were tried before the acceptance, on small examples of our own and not on Excalidraw. What was tried later on Excalidraw itself is on the page of the [result](../../RESULT.md).
- Anything about Codex, which has [its own page](../../codex/record.md), or about the workflow on GitHub, which runs on x86-64.
- That a later run gives the same image.
