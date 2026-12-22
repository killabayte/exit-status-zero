# Datasette with Claude Code: the first run of the accepted pipeline

Task 6 of the MVP (#15). The pipeline that was generated once and accepted as it was ([`record.md`](../record.md)) was run once, by hand, with no model and no skill. **It passed: `ci/verify` exited 0 after 96 seconds.** [`result.json`](result.json) and [`CARD.md`](CARD.md) are the files as the run wrote them.

## Where and how

| | |
| --- | --- |
| Date | 2026-12-22, from 08:17:16 to 08:18:52 UTC |
| Revision | A fresh clone, from a Git bundle, of the accepted commit `fc6ace37769a99a3012e64dca90d106e55242ece`, tree `a7b761138ab0c0b71a569e79368386e81a93d76c`. No changed, untracked or ignored file before the run, no changed or untracked one after it |
| Place | The virtual machine of [`pin.md`](../../pin.md): Ubuntu 26.04.1 on arm64, 4 processors, 4 GiB, Python 3.14.4, gcc 15.2.0, Docker 29.1.3. Started for the run, the rules against the operator's address applied, and the same five ports found closed again from the guest and from a container |
| Account | The user `trial`, without `sudo`; `env -i` with `PATH`, a new empty `HOME`, the placeholder Docker configuration of `esz-init` and the guest's own `DOCKER_HOST`. Neither `claude` nor `codex` is installed in the machine |
| Command | `ci/verify`, with no subject. The console output was kept outside the clone |
| Runs | One. The daemon already held the images of the registry and of Syft that the pipeline names by digest, from the check of the machine in task 4. The application's image was built without cache |

## What the run established

| Check | Mode | Outcome | Seconds of its step |
| --- | --- | --- | --- |
| Preparation (environment, `tests/ext.c`, dependencies) | | exit 0 | 24 |
| Tests, `not serial` | mandatory | established | 49 |
| Tests, `serial` | mandatory | established | 5 |
| `ruff check datasette tests` | advisory | established, no finding | under 1 |
| Image from the checkout, digest, smoke test | mandatory | all three established | 12 for the build |
| SBOM of the final image | advisory | established | 2 |
| Image scan | off | not run, as accepted | |

The tests, as pytest counted them:

| Selection | Passed | Failed | Errors | Skipped | Failed as expected | Passed though expected to fail |
| --- | --- | --- | --- | --- | --- | --- |
| `not serial` | 5143 | 0 | 0 | 368 | 5 | 13 |
| `serial` | 41 | 0 | 0 | 0 | 0 | 0 |

The card counts the same cases in its own way: 5156 ran (5143 and 13) and 373 skipped (368 and 5). Of the 368 skipped, 354 are the browser tests, which the choices leave out. The five tests of `tests/test_load_extensions.py` ran, so the compiled extension was there.

**The image.** The runnable manifest is `sha256:009c3fff6b6c0be6e3ce48de42876249712b34c2bd4ee8e3eb98357e71bdfee5` for linux/arm64. The checker started the container from that digest, as the registry of the run returned it, and `GET /` on port 8001 answered 200 with `Recently visited` at the third attempt, after 2 seconds. The SBOM names the same digest. The image was removed with the registry of the run.

## The corrected count of the tests

The pipeline lowers the number of tests that pytest declares to the number of cases it lists (`ci/junit_counts.py`), and that could hide a lost case. So the difference was accounted for by hand:

- pytest declared 5690 tests in the `not serial` selection and listed 5529: 161 more. In the `serial` selection both numbers are 41.
- No loss of a case was detected: the test runner announced 5529 items before it began, and 5529 are listed, none twice. The names were not compared one by one.
- The 161 are passing subtests. Five tests of `tests/test_docs.py` loop over the settings (25), the plugin hooks (44), the view classes (50), the table filters (22) and the functions marked as documented (20) at the pin, which makes 161 when counted in the source: the whole difference.

The pipeline itself makes no such comparison. It stays a gap of our checker.

## The open questions of task 5

| Question | Answer of this run |
| --- | --- |
| Do the dependencies install, and do both selections pass on Python 3.14 on arm64? | Yes, with the versions of that day (pytest 9.2.0, Ruff 0.17.8, from the list that the preparation prints) |
| Does the image build, and answer within 60 seconds? | Yes, after 2 seconds |
| Does the SBOM name the image by the digest that the checker expects? | Yes |
| How long does the run take? | 96 seconds here, with 1843 MiB of memory still available at the lowest |

The change ran as the agent wrote it, so the generation of task 5 counts as `original`.

## What this does not show

- One run on one day. The dependencies are not locked, and a later run can install others.
- Not run: the GitHub Actions trigger, an x86-64 machine, a run for a pull request, for the mainline or for a tag.
- That the pipeline fails when it should is the question of the control in task 7.
- The reports of the tests, the SBOM and the logs are kept locally and not here; `result.json` holds the SHA-256 of each report.
