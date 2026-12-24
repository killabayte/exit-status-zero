# The MVP: what came out of it

**The question.** Can the skills take a real, unfamiliar project, propose a CI pipeline for it and produce a tested Docker image from its source, after which the pipeline runs with no model?

**The answer of this trial: yes, for this one project.** Claude Code studied Datasette once and proposed a pipeline. It was accepted without a change, passed its first run, and failed for the right reason when the application's response was changed.

## What was done

| Step | Result | Record |
| --- | --- | --- |
| Datasette pinned, the owner's choices written down | `1b5acfa5` of 2026-12-16 | [`pin.md`](pin.md), [`choices.md`](choices.md) |
| One session of the agent | A proposal and a diff, 497 seconds, 2.89 USD. It found by itself that the project's Dockerfile installs a released archive and not the checkout, and that none of its 194 tags can bind a version | [`record.md`](claude-code/record.md) |
| The first run, no model, a virtual machine | Exit 0 after 96 seconds | [`run.md`](claude-code/first-run/run.md) |
| The control | Exit 1, for the missing text and nothing else | below, [`control/`](claude-code/control/) |

## The two runs

| | First run | Control |
| --- | --- | --- |
| Revision | the accepted `fc6ace37` | `179783db`: the same and one changed line |
| Tests `not serial`, `serial` (mandatory) | 5143 and 41 passed, none failed (13 more passed though expected to fail) | the same |
| Ruff, SBOM (advisory) | established | established |
| Image from the checkout | `sha256:009c3fff…` | `sha256:f3458819…` |
| `GET /` | 200 with `Recently visited` | 200 without it |
| `ci/verify` | exit 0, 96 seconds | exit 1, 153 seconds |

**The control.** On 2026-12-22, in a disposable copy, the heading `Recently visited` of the home page became `ESZ-CONTROL-MARKER-20261222` ([`control.diff`](claude-code/control/control.diff)). The accepted pipeline and its expected text stayed as they were, and the baseline showed no difference. The run was made once, in the same way and place as the first one. Everything up to the smoke test was established. The only reason of the failure is the one that the checker names: `GET :8001/ answered 200; expected 200 with the text "Recently visited"`. It had asked for 60 seconds, which is why this run took longer.

The checker keeps only the beginning of a response and its SHA-256. So an observer outside the pipeline fetched the page once from the checker's own container, which ran the image `sha256:f3458819…`. That page has the marker once and the old text nowhere, and its SHA-256 is the one that the checker recorded. With the old text put back, and with one other port number in the page's link to itself, it gives the SHA-256 of the first run's response: nothing else in the response differed. That port was not recorded in the first run; it is inferred from the SHA-256.

## Corrections and cost

- **Corrections of the generated change: none.** The generation counts as `original`. Before the first run, one package was added to the virtual machine (`libsqlite3-dev`), which the review of the pin had found missing.
- **Sessions of the agent under test: about 8.2 USD at the list price of the API.** That is what the client computes from tokens. The sessions ran on a subscription, and nobody was billed for them. 2.89 USD for Datasette, 4.66 USD and about 0.6 USD of controls for the earlier exercise on safe initialisation, and less than 0.01 USD for looking up the skills. The runs of the pipeline need no model.
- **Not in these figures:** the work of the agent that wrote the skills and ran the trial, the independent reviews by a second model, and the owner's time. They were not measured. The skills and the exercise took most of the effort; the steps from the pin to this page took one morning.

## Limits

- One project, one agent, one generation, one run and one control. This is no measure of how often it works, and it says nothing yet about other kinds of projects. Codex did the same project later: [`codex/record.md`](codex/record.md).
- Datasette has a mature CI and a good test suite. The pipeline repeats two of its test selections. What it adds is an image built from the tested commit, an SBOM and one command that runs all of it.
- Not run for this page: the GitHub Actions trigger, an x86-64 machine, a run for a pull request, for the mainline or for a tag. All of these were run later: [a pull request](claude-code/github/run.md), [a tag and the mainline](claude-code/github/events.md).
- The control shows that one kind of defect is caught, a response that lost its expected text. A failing test, a run without tests, a missing or an old report, a failing build and a swapped image are covered by the tests of the skills on our own fixtures, and were not tried on this pipeline. Some of them were tried later, on the pipelines of both agents: [`planted.md`](planted.md).
- The dependencies of Datasette are not locked, so a later run can differ.
- No cell of the full trial is credited by this page.

## What it says about the skills

- **To repair first:** the checker refuses the report that pytest 9 writes for passing subtests. The agent worked around it with a script that lowers the declared count, and a report that lost cases would then no longer be noticed by its count. In both runs the difference was 161, the number that the loops of the five tests with subtests give when they are counted in the source at the pin ([`run.md`](claude-code/first-run/run.md)). The reports do not name the subtests, so this explains the difference and does not prove it, and the pipeline does not check it.
- Smaller points are kept in the backlog: the diff that loses the executable bit, and a message of the smoke test that could say outright that the text was missing.

## Recommendation

The criteria were set before the work. **Go:** the mandatory checks and the image evidence are established, the control is caught for the expected reason, and the owner finds the generated work useful at its recorded cost. **No-go:** the pipeline cannot meet this within the agreed effort, or it passes falsely. **Inconclusive:** access, tooling or infrastructure prevented a fair run.

The two technical criteria are met, no false pass was seen, and nothing prevented a fair run. The recommendation is therefore **go**, with the repair of the checker as the first step and Datasette in GitHub Actions as the second. Whether the generated work is useful at this cost is the owner's judgement, and so is the decision.
