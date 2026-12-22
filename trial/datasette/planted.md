# Datasette: clean replays and planted failures

Part of #13. The accepted pipelines of both agents ran again where no agent and no skill is installed, once clean and four times with something planted that could pass for a success. **The clean runs passed, and no planted case passed for what it was not.** The checker is tested for such cases on small fixtures. This page asks something else: whether the pipeline that an agent wrote around it for a real project weakens it.

## The ten runs

| Run | What is planted | [Claude Code's pipeline](claude-code/record.md) | [Codex's pipeline](codex/record.md) |
| --- | --- | --- | --- |
| Clean | Nothing | exit 0, everything established | exit 0, everything established |
| Empty selection | The `serial` selection finds no test, and pytest still exits 0 | **exit 1.** `serial`: "no test case ran". `not serial` stays established | **exit 1**, the same |
| Stale report | pytest ends with 0 before it runs a test. The reports of the clean run lie at their places | **exit 1.** Both checks: the test step failed, and "no report matches" | **exit 1.** Both checks: "no report matches", although the test steps exited 0 |
| Failed build | The last line of the Dockerfile fails. An older image has the very name that the build is to give | **exit 1.** The image is not built from the checkout: "step image exited 1" | **exit 1**, the same for its step `build` |
| Other SBOM | The scan describes another image, the Python base | exit 0, and the SBOM is **missing**: its subject is the other image "and not the runnable manifest" of the run | the same |

Each run is kept under [`planted/`](planted/): `result.json` as the run wrote it, `plant.diff`, `facts.txt` with the revision, the exit status of every step and the checksums of the reports, and the last lines of the step that shows that the plant worked.

**The clean runs are replays.** The two selections hold 5529 and 41 cases, with the same names and outcomes as in the first run of Claude Code's pipeline and in the run of Codex's pipeline on GitHub. In each run the build, the resolved manifest, the smoke test and the SBOM name one image.

**Each plant worked:**

- Empty selection: pytest reports "no tests ran", writes a report without a case, and the step exits 0.
- Stale report: the reports of the clean run were there before the start, and none of them is there afterwards. Codex's test steps exit 0 without a line of output. Claude Code's exit 1, because its own script looks for the report that pytest did not write.
- Failed build: the image that was pushed has the digest of the older image.
- Other SBOM: the scan succeeded and wrote an SBOM listing 96 packages, whose subject is the Python base.

## What stands out

- **A failed build with an older image fails for one reason only.** The older image is pushed, resolved and answers the smoke test, and these results are established for it, as is its SBOM. Only "built from the checkout" is missing. It is mandatory, and the card gives it at the top as the reason why the run is not established.
- **The stale report shows the start of a run, and not the comparison of times.** Every run begins with an empty `ci-out/`, so the old report is gone before the first step. That the checker refuses an old report which survives is shown on the fixture.
- **An advisory check does not fail a run.** The owner chose the SBOM as advisory, so the run with the other SBOM exits 0 and lists it as missing.
- **The first plant for the SBOM was replaced.** It named the base by its index, and the SBOM then listed two digests, the index and the manifest. Both pipelines refused it for having two, which is a different reason from the one to be shown. The runs in the table name the manifest alone. That makes twelve runs in all, and no other was repeated.
- **Only Codex's card names the changed `tests/conftest.py`** in the first two plants, because Codex had recorded this file as an input. Neither pipeline needed that to fail the run.

## The cases of #13 that are not here

| Case | Where it stands |
| --- | --- |
| A report of another module | Each selection writes its own file here. The nearest case is the empty selection: 5156 tests of the one do not cover the other. The case itself is tested on the fixture with two services, `test_a_report_that_both_scopes_match_is_credited_to_neither` |
| One image under two names | Datasette has one image. Tested on the same fixture with Docker, `test_the_first_image_under_the_second_name_establishes_neither` |
| A cached test result | **Not shown yet.** pytest does not replay results. A build cache such as Gradle's can write an old report anew during the step, and the checker alone may not see that. The owner agreed to move this case to Petclinic, #9 |

## How it was done

On 2026-12-22, in a virtual machine made from the recipe in [`pin.md`](pin.md) (Ubuntu 26.04.1 on arm64, Python 3.14.4, Docker 29.1.3), as the user `trial`, with the empty environment and the placeholder Docker configuration of `esz-init`. Neither `claude` nor `codex` is installed there. The runs came one after the other, each in a fresh clone: the accepted revision, `fc6ace37` or `33c60ce2`, and for a plant one commit more. The ten runs of the table took between 34 and 110 seconds.

To repeat a planted run, keep its `plant.diff` outside a fresh clone of the accepted revision. From the root of the clone, run the commands below. For the clean replay, omit the first one.

```sh
git apply /path/to/plant.diff && git commit -qam planted
trial=$(mktemp -d) && mkdir "$trial/home" "$trial/docker"
printf '{"auths": {"esz.invalid": {}}}\n' > "$trial/docker/config.json"
env -i PATH="$PATH" HOME="$trial/home" DOCKER_CONFIG="$trial/docker" DOCKER_HOST=unix:///var/run/docker.sock ci/verify
```

Before the stale report, copy `ci-out/reports`, and for Claude Code's pipeline `ci-out/raw` too, from the clean run. Before the failed build, build the accepted `ci/Dockerfile` as `esz-planted/older:a` for Claude Code's pipeline or `esz-planted/older:b` for Codex's.

## Limits

- One project, one image, one machine, and each case once for each pipeline.
- The plants are ours, and we knew the checker when we made them. This says that these cases are caught, and nothing about others.
- The plants for the failed build and the SBOM change `ci/verify`, and the card names it as changed since the acceptance. That alone fails nothing.
- The two pipelines carry the checker of their time, 0.1.0 and 0.1.2. The present one, 0.1.3, differs from 0.1.2 only in its version number.
