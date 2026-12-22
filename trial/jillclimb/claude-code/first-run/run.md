# jillclimb with Claude Code: the first run of the accepted pipeline

The owner of the trial accepted the generated change as it is on 2026-12-22. It was run once, by hand, with no model and no skill. **It did not pass: `ci/verify` exited 1 after 824 seconds, because one mandatory check failed, the project's own browser test.** Everything else was established. [`result.json`](result.json) and [`CARD.md`](CARD.md) are the files as the run wrote them.

## Where and how

| | |
| --- | --- |
| Date | 2026-12-22, from 19:02:16 to 19:16:00 UTC |
| Revision | A fresh clone, from a Git bundle, of the accepted commit `3cf4552cda7decd1e6619e339e869ceed32f365f`, tree `e6054ade3a38811631e6dc1ec08e9296e8dbdbc7`. Two clones made independently, one of them from GitHub, gave the same commit. No changed or untracked file before or after the run |
| Place | A virtual machine made for it as in [Datasette's pin](../../../datasette/pin.md), with 8 GB of memory and 80 GB of disk: Ubuntu 26.04 on arm64, 4 processors, Docker 29.1.3, Python 3.14.4. Four ports tried at the operator's address were closed |
| Account | The user `trial`, without `sudo`; `env -i` with `PATH`, a new empty `HOME`, the placeholder Docker configuration of `esz-init` and the guest's own `DOCKER_HOST` |
| Before the run | No Docker image, no volume and no cache in the machine |

## What the run established

| Step | Outcome | Seconds |
| --- | --- | --- |
| Toolbox | exit 0 | 34 |
| `web_test` | established, 20 cases in its log | 235 |
| `site_test` | established | 349 |
| `browser_test` | **failed**: 31 of 37 scenarios passed, 6 failed | 155 |
| Image from the checkout, digest, smoke test | all three established | 35 for the build |
| The image in a browser | established, 3 cases | 2 |
| SBOM, advisory | established, names the tested digest | 4 |

- **The console in the image works.** Chrome typed `6 * 7` into the page of the packaged image, and the new entry showed `42`. `engine_bg.wasm` came as `application/wasm`.
- **The same image all along.** The runnable manifest is `sha256:8f9f63e6efd1fa4777c696025a622fb5a4d22b0fd00e1aad2b3d4f1d22f5f07c`. The log of the browser check names container `eb960b9d9cb1`, and Docker's own events, recorded by the operator, show that this container was started from that digest. The checker does not verify this link, and the log does not name the digest.
- **Tests from a cache.** None: the volume was new, and Bazel ran each of the three.
- **Memory and disk.** At the lowest, 4062 MiB were still available. At most 14.3 GB of the disk were in use, the system included.
- **Bazel's sandbox.** It fell back to the weaker one (`processwrapper-sandbox`), as the proposal expected. The tests are not cut off from the network there.
- **The SBOM is nearly empty.** It lists the image itself and no other package. The proposal said that it would be short.

The link between the check and the image, from Docker's events (shortened):

```text
create  eb960b9d9cb1  esz-jillclimb-web-check-52850  127.0.0.1:38039/jillclimb-web@sha256:8f9f63e6efd1fa4777c696025a622fb5a4d22b0fd00e1aad2b3d4f1d22f5f07c
start   eb960b9d9cb1  esz-jillclimb-web-check-52850  the same image
```

## Why the project's browser test failed

The six scenarios are `timeline`, `foldedTimeline`, `firstDifference`, `diagnostics`, `fieldHistory` and `recovery`. To narrow down the cause, the operator ran the project's own command, `bazel test --sandbox_enable_loopback_device //bin/web:browser_test`, on untouched checkouts of jillclimb. It ran in the same machine and in the toolbox image of the pipeline, without the pipeline's options and its limits. Repeats had cached results switched off.

| Revision | Runs | Result |
| --- | --- | --- |
| The pin, `0ebfe1cd` (#109) | 3 | 31 passed and the same 6 failed, each time |
| `497d2e9f` (#108) | 1 | the same 6 failed |
| `e3bb40ea` (#105) | 1 | the same 6 failed |
| `0e1bcd5f`, the parent of #105 | 2 | passed |

The first failing revision we found was jillclimb's change #105 of 2026-12-20. Its parent passed twice. The same six failures reproduced without the pipeline’s changes or test options. All comparisons used the pipeline’s toolbox image on Linux arm64, so an interaction with that environment remains possible. For example, `diagnostics` expects a message once on the page, and the page shows it twice. Whether the six also fail on macOS or on x86-64 is not known. The project publishes no result of its own. Nothing was reported to it.

## What this says

- **The pipeline refused rightly.** An image was built, it answered, and its console worked, and the run was still not established, because a mandatory check was red.
- **The generation is neither `original` nor `corrected`** in the words of the Datasette trial. The change was accepted and run without an edit, but its first run did not pass.
- **#22 is not met by this run.** It asks for a run in which `ci/verify` succeeds. At this pin, in this environment, the mandatory browser test failed in the pipeline and in all three independent runs of the project’s own command. What to do about it is the owner's decision and a separate change.

## What this does not show

- That the pipeline passes, or that it fails when the engine is missing from the image. That is part 3 of #22.
- Anything about the workflow on GitHub, which runs on x86-64 under a limit of 60 minutes. It was not started.
