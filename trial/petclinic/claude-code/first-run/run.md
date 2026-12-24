# Spring Petclinic with Claude Code: the first run of the accepted pipeline

The owner of the trial accepted the generated change as it is on 2026-12-23. It was run once, by hand, with no model and no skill. **It passed: `ci/verify` exited 0 after 178 seconds, on a machine without any cache.** [`result.json`](result.json) and [`CARD.md`](CARD.md) are the files as the run wrote them.

## Where and how

| | |
| --- | --- |
| Date | 2026-12-23, from 11:51:32 to 11:54:30 UTC |
| Revision | A fresh clone, from a Git bundle, of the accepted commit `126f2ef8ac5b9f313c565cb7f1d64b8a995a6db5`, tree `b412adee436510fa4773264691bbff8579d4c132`. No changed or untracked file before or after the run, ignored files aside |
| Place | A virtual machine made for it as in [Datasette's pin](../../../datasette/pin.md), with 8 GB of memory and 60 GB of disk: Ubuntu 26.04.1 on arm64, 4 processors, Docker 29.1.3, Compose 2.40.3, Python 3.14.4, OpenJDK 17.0.21.1 from Ubuntu. Four ports tried at the operator's address were closed |
| Account | The user `trial`, without `sudo`; `env -i` with `PATH`, a new empty `HOME`, the placeholder Docker configuration of `esz-init` and the guest's own `DOCKER_HOST` |
| Before the run | No Docker image, no volume and no Maven cache in the machine |

## What the run established

| Step | Outcome | Seconds |
| --- | --- | --- |
| Java is 17 | established | 1 |
| The project's own rules, without the formatter | established | 13 |
| Formatter, advisory | established, no violation | 2 |
| Tests without a database server | established: 80 ran, none failed, none skipped | 24 |
| MySQL | established: 2 ran, none skipped | 39 |
| PostgreSQL | established: 2 ran, none skipped | 25 |
| Image from the checkout, digest, smoke test | all three established | 61 for the build, 4 until the page answered |
| SBOM, advisory | established, names the tested digest | 5 |

The seconds hold the downloads of Maven, the packages and the images.

- **The same tests as upstream.** 80, 2 and 2 make the 84 that the project's own workflow ran at this revision. The numbers were read from the reports, 18 files, one for each test class.
- **The databases were real.** Docker's own events, recorded by the operator, show two containers of `mysql:26.10` and one of `postgres:19.0` during their steps, and all three removed afterwards.
- **One image all along.** The runnable manifest is `sha256:20e96379534eb09f139da9f729ad805dc620d64e444e528a353e33e96bb47670`. The container of the smoke test was started from that digest, as Docker's events show, and the SBOM names it. The SBOM lists 156 packages, with Spring Boot 4.2.0 and OpenJDK 17.0.21.1.
- **Nothing was published by the image goal.** It left the image in the Docker of the machine, and ESZ pushed it into the registry of the run, which is gone.
- **Memory and disk.** At the lowest, 5234 MiB were still available. At most 10 834 MiB of the disk were in use, the system included.
- **What stays behind:** the downloaded images, the largest being the builder with 4.4 GB, and two cache volumes of the image build. No container and no network. On a machine that is kept, the two volumes add up with every run, as the proposal says.

The tags pointed to these images on that day, all for arm64:

```text
mysql:26.10                                       sha256:fc2e8fbc84d4faa389a761fa6033df1b4a40b21b4dc50b69eb5c2a8b0ac8adc3
postgres:19.0                                     sha256:a3b48114862b375a73475637947e96ac529f8833eb805f85e9b3c7257e5f03e8
paketobuildpacks/ubuntu-resolute-builder:latest   sha256:668a3b90add63ac8b83ee009332aa6eee5b1a196f82260f7c7e0d3edd1a45ca4
paketobuildpacks/ubuntu-resolute-run-tiny:latest  sha256:9e66358de41c121fb8abc8d9f9d5f5ade1392f0ddd629ba842d6ebabe092f3f2
```

## The exception for the licence file is needed

After the run, a second clone in the same machine got the project's own list of exceptions back, and nothing else changed. `./mvnw -B -ntp validate` then failed:

```text
ci/esz/LICENSE:[4,26] (extension) NoHttp: http:// URLs are not allowed but got 'http://www.apache.org/licenses/'. Use https:// instead.
ci/esz/LICENSE:[196,9] (extension) NoHttp: http:// URLs are not allowed but got 'http://www.apache.org/licenses/LICENSE-2.0'. Use https:// instead.
```

So without the agent's change, adding ESZ would have broken the project's own Maven build.

## What this says

**The generation is `original`** in the words of the Datasette trial: accepted and run without an edit, and its first run passed.

## What this does not show

- That the pipeline refuses what it should: a formatter violation that stops nothing, missing tests, an old report, a result from a cache. What of this was tried later is on the page of the [result](../../RESULT.md).
- Anything about Codex, which has [its own page](../../codex/record.md), or about the workflow on GitHub, which runs on x86-64 and has [its own page](../github/run.md).
- That a later run gives the same image. The builder and the databases are taken by tag.
- That no database case can ever be skipped unseen. The checker by itself asks for one case that ran in each scope; here the commands of the agent and the numbers above say more.
