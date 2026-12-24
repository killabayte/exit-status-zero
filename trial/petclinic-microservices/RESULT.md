# Spring Petclinic Microservices: what came out of it

**The question.** Can the skills give one repository a CI pipeline that ends in several tested Docker images, and is a failure of one image never covered by the other?

**The answer.** Yes, for two of its eight services and with both agents. Both pipelines were accepted without an edit and passed their first run, on arm64 by hand and on x86-64 in GitHub Actions. In each planted case the run said what was missing and for which service, and nothing of the one service was credited to the other.

What this does not cover: each service was started alone with its built-in database. How the services work together is outside both pipelines, as the owner chose.

## What was done

| Step | Result | Record |
| --- | --- | --- |
| The pin and the owner's choices | `f0520b15` | [`pin.md`](pin.md), [`choices.md`](choices.md) |
| One session of each agent, side by side | Two proposals and two diffs: 478 seconds and 2.69 USD for Claude Code, 426 seconds and 2.56 USD for Codex. Both accepted without an edit | [`record.md`](record.md) |
| The first runs | Exit 0 after 93 and 64 seconds | [`record.md`](record.md#the-first-runs) |
| Clean replays and five planted cases on each pipeline | Below | [`planted/`](planted/) |
| GitHub Actions, on x86-64 | A pull request for each pipeline and one push to the mainline, all passed at the first attempt. A tag started nothing, as it should | [`github.md`](github.md) |

## The accepted pipelines, clean and with something planted

Each run used a fresh clone of the accepted revision, `92791984` or `ce951a1e`, and for a plant one commit more. Every run was made once.

| Run | What is planted | Claude Code's pipeline | Codex's pipeline |
| --- | --- | --- | --- |
| Clean replay | Nothing | exit 0, 94 s, everything established | exit 0, 92 s, everything established |
| No tests for Vets | The only test class of Vets is deleted. Maven still succeeds | **exit 1.** `vets`: "no report matches". `customers` stays established with its 8 tests, and both images are built and answer | **exit 1**, the same |
| The image of Vets is missing | It is removed after its build and before its push | **exit 1.** All three results of Vets are missing: "nothing was pushed: the build left no local image". Tests, image and SBOM of Customers stay established | **exit 1**, the same |
| One image under two names | The image of Customers gets the name of Vets before the push | **exit 1.** Both images: "one image under two names", so neither counts as built from the checkout. `GET /vets` answers 404. The smoke test of Customers stays established | **exit 1**, the same |
| The SBOMs exchanged | Each step scans the image of the other service | exit 0, and both SBOMs are **missing**: the subject of each is the other image "and not the runnable manifest". Everything else is established | the same |
| A changed text in the data of Vets | The value that the smoke test expects becomes `ESZ-CONTROL-MARKER` in `data.sql` | **exit 1.** The smoke test of Vets: 200 without the expected `dentistry`. Everything else is established, the tests of Vets among it | **exit 1**, the same without `Ortega` |

Each run is kept under [`planted/`](planted/): `result.json` as the run wrote it, `facts.txt` with the revision, the exit status and the seconds of every step, and `plant.diff`.

- **Four of the five plants fail the run. The exchanged SBOMs do not,** because the owner chose the SBOMs as advisory. The card lists them as missing.
- **One image under two names takes a result from Customers as well.** The checker sees one manifest behind two names and does not judge whose it is. So the image of Customers no longer counts as built from the checkout either, although it was.
- **In that case the SBOM of Vets is established,** because it describes the image that was pushed under that name. It is a true statement about the wrong image. The run fails for the other reasons.
- **Three of the plants change `ci/verify` itself,** to stand for a step that goes wrong: the missing image, the two names and the exchanged SBOMs. The card names the changed file. That is a note and no reason for a failure.
- **The changed text is noticed by the smoke test alone.** The one test of Vets does not read the data. The result keeps only the beginning of an answer, so that the marker itself came back was not read from it.
- **The absence of the tests is seen in the reports, and not in Maven.** Without a test class Maven ends with success in both pipelines. Claude Code's has one step and one check for both services, and still names the scope `vets` alone.

## Corrections, time and cost

- **Corrections of the generated pipelines:** none, for either agent.
- **All runs together** took 26 minutes in the virtual machine, 14 runs one after another, and needed no session of an agent.
- **Not in these figures:** the agent that ran the trial, the independent reviews by a second model, and the owner's time.

## How it was done

On 2026-12-24, in the virtual machine of the [first runs](record.md#the-first-runs), as the user `trial`. No agent and no skill was installed there. The runs followed one after another. The first runs and the planted runs came first, the clean replays and the changed text after them. The machine was deleted afterwards.

**One thing our own script did wrong.** In the first runs and in four of the five planted cases it set a new `HOME` and did not give it to Java as well, as `esz-init` has said since version 0.1.7. So Maven kept its packages in the home of the account, and every run after the first found them there. Codex's first run was one of them, which is why it was faster. The clean replays therefore had the home for Java too, and started with an empty Docker and without a Maven package. They found the same nine test cases with the same outcomes.

To repeat a planted run, apply its `plant.diff` to a fresh clone of the accepted revision ([how to make it](record.md#acceptance)), commit, and run `ci/verify`.

## Limits

- One project, one generation for each agent, two of eight services. Each planted case ran once for each pipeline, on arm64 only.
- We made the plants, and we knew the checker when we made them.
- **The tests of Vets are thin.** The project has one, with a mocked repository. That the service starts and reads its data is shown by the smoke test alone.
- **The way Compose starts the images was not tried:** with the profile `docker`, the config server and the other services.
- Not repeated here, because it is [tested on our own fixture](../../skills/tests/): a tag that moves in the registry after the push.
