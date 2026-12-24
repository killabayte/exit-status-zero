# Excalidraw: what came out of it

**The question.** Can the skills give a React front end a CI pipeline that ends in a tested Docker image, and does that pipeline notice when the page is broken although the server answers?

**The answer.** Yes, with both agents, after one correction each. Claude Code's pipeline passed its first run. It stopped each of the five failures that were planted, a page that stays blank among them, which the smoke test alone lets through. The correction was needed: on a page that nobody can see, the check as the agent wrote it passes. One thing disturbs it: in 2 of 9 runs on our machine some of Excalidraw's own tests failed as well, and did not fail when the same revision ran again. The cause is not known.

Codex's pipeline passed its first run too, with the same 3388 test cases and outcomes, and its browser check stops a blank and an invisible page as generated. Its correction was another one: without it, the pipeline would have been green on a tag without any check.

Both accepted pipelines then passed in GitHub Actions at the first attempt, on x86-64.

## What was done

| Step | Result | Record |
| --- | --- | --- |
| The pin and the owner's choices | `c2afe49b` | [`pin.md`](pin.md), [`choices.md`](choices.md) |
| One session of Claude Code | A proposal and a diff, 492 seconds, 3.76 USD, accepted with one correction | [`record.md`](claude-code/record.md) |
| The first run | Exit 0 after 360 seconds on an empty machine | [`run.md`](claude-code/first-run/run.md) |
| A replay and five planted failures | Below | [`planted/`](planted/) |
| The same choices with Codex | A proposal and a diff, 567 seconds, 3.02 USD, accepted with one correction. Its first run: exit 0 after 438 seconds. Two broken pages, both stopped | [`record.md`](codex/record.md) |
| One pull request for each pipeline in GitHub Actions, on x86-64 | Both passed at the first attempt, `ci/verify` took 16 and 13 minutes. The same 3388 test cases with the same outcomes | [`github.md`](github.md) |

Everything below the table is about Claude Code's pipeline, unless it names Codex.

## The accepted pipeline, clean and with something planted

Each run used a fresh clone of the accepted revision `8012e251`, and for a plant one commit more. The pipeline itself was never changed.

| Run | What is planted | `ci/verify` | What the run says |
| --- | --- | --- | --- |
| [Clean](planted/clean/) | Nothing | **exit 0**, 376 s | Everything established. The 3388 test cases have the names and outcomes of the first run |
| [A defect in the code](planted/defect/) | Two ranges that touch at one point no longer intersect ([diff](planted/defect/plant.diff)) | **exit 1**, twice | `tests`: failed, with the name of the one case about that edge. The image is built, and the board works in the browser. The first of the two runs had four more failed tests, see below |
| [Retries switched on](planted/retry/) | `retry: 1` in the configuration of Vitest ([diff](planted/retry/plant.diff)) | **exit 1**, 283 s | All 3388 cases have the outcomes of the clean run, and still the run does not pass: [3388 tests may run more than once](planted/retry/repeated-runs.txt) |
| [The application does not start](planted/blank/) | It asks for an element of the page that does not exist ([diff](planted/blank/plant.diff)) | **exit 1**, twice | The smoke test passes: 200, with the right title. `board-in-browser` fails: [the browser waits 120 seconds for a board](planted/blank/2/browser.txt) that never comes. The first of the two runs had two failed tests as well, see below |
| [The page is invisible](planted/invisible/) | `opacity: 0` for the whole application ([diff](planted/invisible/plant.diff)) | **exit 1**, 435 s | All tests pass and the smoke test passes. `board-in-browser` alone fails: "the page does not show the drawn rectangle" |
| [Wrong formatting](planted/formatting/) | Two spaces too many in a style sheet ([diff](planted/formatting/plant.diff)) | **exit 1**, 351 s | `formatter` alone fails, and its log names the file |

- **The correction, tried on the real application.** The script as the agent wrote it was run against the image of the invisible page, the same manifest `sha256:fa190186…`. It exits 0 and says "[the board shows the drawn rectangle](planted/invisible/original.txt)". [This is the page](planted/invisible/original.png) it saw: all white. The corrected script exits 1 on it.
- **Two checks share one step.** The tests and the check for retries turn red together, whichever of them is the cause. In the run with the defect the card says that both failed, although no retry was set. The names of failed cases and the file `repeated-runs.txt` tell them apart. The proposal said this before.
- **What the plant with retries shows, and what not.** The pipeline refuses a configuration that allows a repeated run. No test was made to fail first and pass then.

## Tests that fail now and then

The plan was one run for each plant. In two of the runs other tests failed too, which the plant was not expected to touch: [four beside the defect](planted/defect/1/failed-tests.txt) and [two beside the application that does not start](planted/blank/1/failed-tests.txt). Both plants were run once more, and only the expected failures were left. Both attempts are kept.

Five of the six say "still loading". They wait in a helper of the project for the board to be ready, and that helper gives up after one second. The sixth compares numbers that are counted up within its file, and came after one of the five.

- **How often:** in 2 of the 9 runs of the whole suite on our machine, the first run included, and in neither of the two runs on GitHub. In the project's own workflow 99 of the last 100 runs on `master` passed, read on 2026-12-24. The one that failed did so in another place.
- **Why:** not established. The virtual machine shared a laptop with other work, and one second may be too little on a busy machine. A race in the application or in the tests would look the same. Neither was examined, and a second run that passes excludes neither.
- **What it means.** The pipeline does what the owner asked: a test that passes only when it is repeated does not count as passed. So it can also stop a change that is not at fault. If the machine is the cause, a longer wait in the project's helper or a quieter machine may help. Retries would only hide such failures, whatever their cause.

## The exceptions for the formatter are needed

The change adds three lines to `.eslintignore`. They were taken back in one more commit, and only the project's own `pnpm test:other` was run there. It [fails and lists five files](planted/no-exceptions/format.txt): the generated workflow, three schemas in `ci/esz/`, and a result of an earlier run in `ci-out/`. With the lines it passes. So without them, adding ESZ would turn the project's own `Lint` workflow red. Whether each of the lines is needed was not tried one by one, but each covers a file of that list.

## What the skills learned

Version 0.1.8 holds three things from this project. They were not used here, the pipeline is of version 0.1.7.

- The checker counted several tests with one name as one, so the cards of these runs say 3320 ran where Vitest says 3340 passed. The other 48 of the 3388 are skipped or marked as to do. [No failure can hide behind it](claude-code/first-run/run.md#our-checker-counts-20-tests-too-few).
- The advice for Vitest now asks the tests that ran whether they may be repeated, as this agent did, and no longer searches the text for `retry`.
- A check of what the user sees examines the rendered page.

## Corrections, time and cost

- **Corrections of the generated pipelines:** one for [Claude Code](claude-code/record.md#the-correction) and one for [Codex](codex/record.md#the-correction), both found by reading before the first run.
- **The planted runs needed no session of an agent under test.** Eight full runs took 50 minutes in all. The check of the exceptions is not in that figure.
- **Not in these figures:** the agent that ran the trial, the independent reviews by a second model, and the owner's time.

## How it was done

On 2026-12-24, in a new virtual machine made like that of the first run (Ubuntu 26.04 on arm64, 4 processors, 8 GB of memory, Docker 29.1.3, Python 3.14.4, Node 22.24.0), as the user `trial`, with the empty environment of `esz-init`. No agent and no skill was installed there. The runs followed one after another, the clean one first. Later runs found the images and the build cache of the earlier ones. The machine was deleted afterwards.

To repeat a planted run, apply its `plant.diff` to a fresh clone of the accepted revision ([how to make it](claude-code/record.md#acceptance)), commit, and run `ci/verify`.

## Limits

- One project, one generation for each agent. Four of Claude Code's runs were made once, two twice, all on arm64. Codex's pipeline ran once in full there. On GitHub each ran once, clean.
- We made the plants, and we knew the checks when we made them.
- **That the browser saw the image of the run is read by a person** from the log and from Docker's events (#45). The checker does not establish it.
- **A suite that shrinks is not noticed.** The checker asks for one case that ran. If part of the tests were excluded, the run would stay green. The number of 3388 was compared by us and not by the pipeline.
- Not tried: a wrong title that only the smoke test sees, an old report, a swapped image. Datasette's pages show some of these for [another pipeline](../datasette/planted.md).
- The image of the clean replay has another digest than that of the first run, made from the same commit. The reason was not looked for.
