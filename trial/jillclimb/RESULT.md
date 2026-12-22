# jillclimb: what came out of it

**The question of #22.** Can the skills give a project in Rust, Bazel and WebAssembly a CI pipeline that ends in a Docker image with a working JavaScript console, and that fails when the console is broken although the page still answers?

**The answer.** The pipeline passed after one owner-approved policy change. The original, unmodified generation correctly failed on six upstream browser scenarios. Those scenarios remain unresolved.

With that change the pipeline passes, fails when the engine is missing from the image, and passes again when the engine is back.

## What was done

| Step | Result | Record |
| --- | --- | --- |
| The pin and the owner's choices | `0ebfe1cd` of 2026-12-21 | [`pin.md`](pin.md), [`choices.md`](choices.md) |
| One session of Claude Code | A proposal and a diff of 16 new files, accepted without an edit | [`record.md`](claude-code/record.md) |
| The first run | **Exit 1**: the project's own browser test fails in 6 of 37 scenarios | [`run.md`](claude-code/first-run/run.md) |
| The owner's decision | That one check becomes advisory at this pin | below, [`advisory.diff`](claude-code/passing/advisory.diff) |
| A passing run, the control, a restored run | Exit 0, exit 1, exit 0 | below |

## The owner's decision

After the first run, the owner changed `browser_test` from mandatory to advisory at this pin. Six failures reproduced independently on arm64 Linux in the upstream checkout. The exception applies to the entire target, including any additional failures. The packaged-image browser check remains mandatory.

This loosens a check after it had failed, and it is the reason why this example is no successful first generation. The page of the owner's [choices](choices.md) stays as the agent got it. The other way was a pin before the project's change #105, where the test passes. It would have shown an older page and taken a second session.

## Passing and broken

All three runs were made on 2026-12-22, one after another and once each, in one new virtual machine like that of the first run, each in a fresh clone, by hand, with no model and no skill in the machine. The Bazel volume was empty at the start of each.

| | Passing | Control: no engine in the image | Restored |
| --- | --- | --- | --- |
| Revision | `6e9dd513` | `4d8d409a`: the same and one changed line | `be22ef36`: the files of the passing one |
| `web_test`, `site_test` (mandatory) | established | established | established |
| `browser_test` (advisory) | 31 passed, 6 failed | 31 passed, the same 6 failed | 31 passed, the same 6 failed |
| Image, runnable manifest | `sha256:68e78213…` | `sha256:c0782dab…` | `sha256:96bb11cb…` |
| `GET /` | 200 with the expected text | **200 with the expected text** | 200 with the expected text |
| `engine_bg.wasm` | 200, `application/wasm`, the built bytes | **404** | 200, `application/wasm`, the built bytes |
| `6 * 7` in the console of the page | `42` | **not reached**: the browser timed out waiting for "Got it" | `42` |
| SBOM (advisory) | names the tested digest | names the tested digest | names the tested digest |
| `ci/verify` | **exit 0**, 744 seconds | **exit 1**, 764 seconds | **exit 0**, 822 seconds |
| Evidence | [`CARD.md`](claude-code/passing/CARD.md), [`result.json`](claude-code/passing/result.json) | [`CARD.md`](claude-code/control/CARD.md), [`result.json`](claude-code/control/result.json), [log of the check](claude-code/control/image-browser.txt) | [`CARD.md`](claude-code/restored/CARD.md), [`result.json`](claude-code/restored/result.json) |

**The control.** In the Dockerfile of the image, `COPY site/ /site/` became `COPY --exclude=engine_bg.wasm site/ /site/` ([`control.diff`](claude-code/control/control.diff)). The sources of the page, the tests, the checks and the record stayed as they were, and the baseline named the changed file. Both images were built again afterwards from the kept inputs and compared file by file. They differ in the missing `engine_bg.wasm` and in `index.html`, and there in one line, the commit that the page shows.

**Why it failed.** The only mandatory check that was not established is the browser check on the image, for two of its three cases. The page reported "Unavailable". The browser timed out waiting for "Got it" before it could enter `6 * 7`. The separate file check received 404 for `engine_bg.wasm`. What Chrome itself asked for was not recorded. The smoke test, which asks for `GET /` alone, passed.

## The acceptance of #22

| Asked | State |
| --- | --- |
| `ci/verify` succeeds from a clean checkout with the accepted diff, without a model, skills or a service of ESZ | `ci/verify` succeeded from a clean checkout with the revised, accepted diff. The initially accepted diff exited 1. Both runs are retained |
| The run records the revision, the digest, the test results, the browser outcome and the identity of the SBOM | Yes, in `result.json` and `CARD.md`. Which image the browser check ran against is not in them, see the gaps |
| The control: the engine omitted from the final image only, HTML and checks unchanged, `GET /` is 200, the browser check fails for the missing engine, exit not zero, and restored it passes | The control caught the missing engine. The HTML differed only in the displayed commit. The checks were unchanged. The file comparison was made on images rebuilt from the retained inputs. The difference in the HTML is named in the pull request for the owner to accept |
| Instructions, the change, the comparison, corrections, time, tokens and cost | This page and the pages it links to |

## Corrections, time and cost

- **No script corrections. One owner-approved policy change after the failed run.** Three [weaknesses](claude-code/record.md) of the generated scripts were found by the review and left in.
- **The session:** 641 seconds and 4.20 USD at the list price of the API, as the client computed it. 74 544 tokens of output, 259 767 written to the cache, 3 158 121 read from it. It ran on a subscription, and nobody was billed.
- **The runs** take 12 to 14 minutes each and need no model. At the lowest, about 4 GB of the 8 GB of memory were available.
- **Not in these figures:** the agent that ran the trial, the independent reviews by a second model, and the owner's time.

## Gaps of the checker

- **It does not know which image a test check ran against.** For these runs a person read the link: the accepted command starts the container from the digest, the log names the container, and Docker's own events, recorded outside the pipeline, show that container and that digest. In each of the three runs they agree. The follow-up is #45.
- **It cannot tell a test result that Bazel took from its cache.** Here the pipeline switches the cache off and starts with an empty volume, and Bazel's log marks no result as cached. The follow-up is a point of #9.
- **Bazel reports a whole target as one case.** The card says "1 ran, 1 failed" where 6 of 37 scenarios failed. The numbers stand only in the log of the step. Making results easier to read is #42.

## Limits

- One project, one agent, one session, one machine: Linux on arm64. The workflow for GitHub runs on x86-64 under a limit of 60 minutes, and it was not started.
- Why the six scenarios fail is not known in full. All comparisons used the pipeline's toolbox image, so an interaction with that environment remains possible. Nothing was reported to the project.
- The control shows that one defect is caught, the missing engine. Other defects of the console were not tried.
- The SBOM lists the image and no package in it.
- This example does not count for the four repositories of #14.

## To make the revisions again

The commit `3cf4552c` is made as [`record.md`](claude-code/record.md) says. On top of it, with the same author and committer:

1. `git apply` [`advisory.diff`](claude-code/passing/advisory.diff), run the `check.py accept` command of the proposal again, `git add -A`, and commit at `2026-12-22T20:00:00+00:00` with the message `ci: the browser test of the project is advisory at this revision (trial)`. That is `6e9dd513`.
2. `git apply` [`control.diff`](claude-code/control/control.diff) and commit at `2026-12-22T20:10:00+00:00` with `CONTROL: the engine is left out of the image`. That is `4d8d409a`.
3. `git revert --no-edit HEAD` at `2026-12-22T20:20:00+00:00`. That is `be22ef36`.

Then `ci/verify`, in a fresh clone, in a place that holds no login, token or key.
