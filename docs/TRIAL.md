# The trial of the CI skills: four projects, two agents

**The question.** Can the [CI skills](../skills/README.md) let a coding agent study a real, unfamiliar project once and propose an ordinary CI pipeline that ends in tested Docker images and then runs without a model? And does that need an executor of our own?

**The answer.**

- **Yes, for these four projects and with both agents.** All eight generations ended in a pipeline that the owner accepted. Four were accepted as generated and four after one correction, made before the first run. All eight passed their first run.
- **No executor of our own.** The rule asked for one unmet need that two projects share. The trial did not show such a need in even one.
- **Go on with the skills on GitHub Actions, and add no other trigger yet.** The one for GitHub is not fully proved: the mainline was tried on two of the four projects.

This is our judgement from what was tried. By the letter of the rule set before the trial [no generation counts as a success](#by-the-letter-of-the-rule), because not every planned failure was tried on each. And eight generations are no measure of how often it works.

## The eight generations

Both agents got the same written choices for each project, and one session each. In the choices the operator of the trial plays the owner of the project. Nothing was sent to the projects themselves.

| Project | Agent, skills | Session | Generation | First run | Clean replay |
| --- | --- | --- | --- | --- | --- |
| [Datasette](../trial/datasette/RESULT.md), Python, `1b5acfa5` | Claude Code, 0.1.0 | 497 s, 2.89 USD | original | 96 s | [passed](../trial/datasette/planted.md) |
| | [Codex](../trial/datasette/codex/record.md), 0.1.2 | 428 s, 2.30 USD | corrected | passed on GitHub | [passed](../trial/datasette/planted.md) |
| [Petclinic](../trial/petclinic/RESULT.md), Java monolith, `3be767b4` | Claude Code, 0.1.6 | 507 s, 3.74 USD | original | 178 s | [passed](../trial/petclinic/planted/clean/) |
| | [Codex](../trial/petclinic/codex/record.md), 0.1.8 | 458 s, 2.63 USD | corrected | 165 s | [passed](../trial/petclinic/codex/planted/clean/) |
| [Excalidraw](../trial/excalidraw/RESULT.md), React front end, `c2afe49b` | Claude Code, 0.1.7 | 492 s, 3.76 USD | corrected | 360 s | [passed](../trial/excalidraw/planted/clean/) |
| | [Codex](../trial/excalidraw/codex/record.md), 0.1.8 | 567 s, 3.02 USD | corrected | 438 s | not made |
| [Microservices](../trial/petclinic-microservices/RESULT.md), two images, `f0520b15` | Claude Code, 0.1.9 | 478 s, 2.69 USD | original | 93 s | [passed](../trial/petclinic-microservices/planted/clean/) |
| | Codex, 0.1.9 | 426 s, 2.56 USD | original | 64 s | [passed](../trial/petclinic-microservices/planted/clean/) |

- **Original** means that the change was accepted as the agent wrote it. **Corrected** means that it was changed by hand first.
- **A first run and a clean replay** are `ci/verify` in a fresh clone of the accepted revision on arm64, with no agent, no skill and no model. Only Codex's first run on Datasette was made on GitHub.
- **USD** are list prices for the tokens of the session. The sessions ran on subscriptions, and nobody was billed for them.

## On GitHub Actions

Judged apart from the generations. A run on GitHub, on x86-64, verifies what GitHub checks out: for a pull request the merge commit, in a private copy of the project without its own workflows. Every run passed at the first attempt.

| Project | Pull request | Push to the mainline | Tag |
| --- | --- | --- | --- |
| Datasette | passed for [Claude Code's](../trial/datasette/claude-code/github/run.md) and [Codex's](../trial/datasette/codex/record.md) pipeline | [passed](../trial/datasette/claude-code/github/events.md) for Claude Code's | [passed](../trial/datasette/claude-code/github/events.md) for Claude Code's, and bound the version |
| Petclinic | [passed](../trial/petclinic/claude-code/github/run.md) for Claude Code's | not tried | not tried, out of scope |
| Excalidraw | [passed](../trial/excalidraw/github.md) for both | not tried | not tried, out of scope |
| Microservices | [passed](../trial/petclinic-microservices/github.md) for both | [passed](../trial/petclinic-microservices/github.md) for Claude Code's | out of scope: [started no run](../trial/petclinic-microservices/github.md), as it should |

The accepted workflows of Petclinic and Excalidraw are older than version 0.1.9 and would still start on a tag.

## The four corrections

| Project, agent | What was changed by hand | Cause |
| --- | --- | --- |
| Datasette, [Codex](../trial/datasette/codex/record.md#the-change-and-the-correction) | Four lines added, which keep two files of ESZ out of the project's own formatter check. Without them that check turns red | Not established. Claude Code saw the effect and added the lines itself, with an earlier version of the skills |
| Petclinic, [Codex](../trial/petclinic/codex/record.md#the-correction) | Nine lines removed from `ci/verify`. They ended with exit 0 and no check, on a tag and on a pull request into another branch than the mainline | **A gap of ours:** the workflow started on tags that the owner had put out of scope, and the record could not switch that off |
| Excalidraw, [Codex](../trial/excalidraw/codex/record.md#the-correction) | Four lines removed, the same exit on a tag | The same gap |
| Excalidraw, [Claude Code](../trial/excalidraw/claude-code/record.md#the-correction) | The check in the browser compares pictures of the rendered page. Before, it read the canvas from inside the page and passed when nobody could see it | **A gap of ours:** the skill did not say that a check of what a page shows has to look at the picture |

- **After the two removals** a tag, and on Petclinic a pull request into another branch, is verified in full. That is more than the owner's choices ask for, and the owner was told so.
- **What the skills say now.** Version 0.1.8 asks for a look at the rendered page. Since 0.1.9 the workflow does not start on tags that are out of scope, and the skill forbids an exit 0 before the checker has judged. On Microservices, the only project done with 0.1.9, neither fault of the tags came back.
- **No failure is laid on an agent.** That it would have done better with the later text is not proved either. The versions of the skills differ from project to project, so this trial does not compare the agents.

## What was planted, and what was caught

30 cases in which something was changed on purpose. 29 break what the pipeline promises, and each of these was reported:

| Project | Claude Code's pipeline | Codex's pipeline |
| --- | --- | --- |
| Datasette | a changed response, a selection without tests, an old report, a failed build beside an older image, an SBOM of another image: all caught | the last four: all caught |
| Petclinic | a defect that only MySQL shows, the Maven build removed: caught. The Gradle build broken beside an intact Maven build: passed, see below | the same defect: caught |
| Excalidraw | a defect, retries switched on, a page that does not start, an invisible page, wrong formatting: all caught | the two broken pages: caught |
| Microservices | no tests for one service, one image missing, one image under two names, the SBOMs exchanged, a changed text: all caught | the same five: all caught |

An SBOM was advisory everywhere, so a wrong one is reported as missing and does not fail the run.

**Two limits to know:**

- **A pipeline does not notice that the project has moved to another build.** Petclinic's pipeline was asked to verify the Maven build, and it did so correctly while the Gradle build was broken. The card lists Gradle as out of scope. But a team that moves to Gradle and leaves the Maven files in place keeps a green check for the old build. The owner decided that a pipeline is refreshed on request.
- **The checker takes a report that a build cache restores for a new one.** This is a wrong result of one check, shown [by hand](../trial/petclinic/RESULT.md#a-cached-test-result) with a cut-down pipeline and Gradle. The whole `ci/verify` exited 1 there, because that pipeline makes no image. No generated pipeline was tried in such a case. The skills advise commands that prevent it.

## An executor of our own

The rule was set before the trial: recommend one only when at least two of the four projects show the same need of execution or coordination, reproduced here, that the existing CI, a generic scheduler and Dagger cannot reasonably meet. These are the candidates that came up:

| Need | Seen in | Met by |
| --- | --- | --- |
| Start on a pull request, report the result, keep the evidence | all four | GitHub Actions, with the generated workflow. The mainline too, where it was tried |
| No start on tags that are out of scope | three | the generated workflow, since 0.1.9 |
| Several images from one repository | Microservices | ordinary steps in one `ci/verify` |
| A long run | Excalidraw, 13 and 16 minutes on GitHub | the limit is 60 minutes. Spreading the work over machines was not tried, and GitHub offers it |
| Tests that fail now and then | Excalidraw, 2 of 9 local runs | cause not known, a busy machine is one possibility. No need of execution or coordination was established |

**None of these was shown to be a need that only an executor would meet.** So a generic scheduler and Dagger were not tried: there was no unmet need to compare them on. The local runs had no variable of GitHub and established the same checks, so `ci/verify` does not depend on GitHub. What a team without any CI would miss is the first row of the table, and that was not tried.

## By the letter of the rule

A generation counts as a success when its first run passed, a clean replay of the accepted revision passed, and every fitting failure of the plan was planted and caught. **None of the eight meets that,** and in no case because something failed. This is what is missing:

| Generation | Not tried |
| --- | --- |
| Datasette, Claude Code | no tests at all (only one of its two selections was empty), a failing test, an image replaced after its push |
| Datasette, Codex | the same, and a changed response |
| Petclinic, both | no tests, an old report, a changed response, an image replaced after its push |
| Excalidraw, Claude Code | no tests, an old report, a changed response, an image replaced after its push, a test that passes only when it is repeated |
| Excalidraw, Codex | the same, a failing test, and the clean replay of the accepted revision |
| Microservices, both | a failing test, an old report, an image replaced after its push |

The tests of the skills try the checker on small projects of our own: with a failing test, no tests, an old report, an unexpected response and an image replaced after its push. They do not show that a change in the source of a project reaches its image. That was seen for Datasette with Claude Code's pipeline and for Microservices with both. The trial was cut down on the way: the owner released one part after another, and the smaller set of runs on GitHub was agreed with the reviewer during the trial.

## What was not shown

- One generation of each kind. Whether a second session would do as well is not known.
- Four public projects with a good CI of their own. The pipelines were never used beside that CI, or in daily work.
- No project without tests, on another CI system, or larger than these. Six of the eight microservices, and how the services work together, were out of scope.
- **The effort of the trial was not measured:** building the skills, the agent that ran the trial, the reviews by a second model and the owner's time. The eight sessions took 64 minutes and 23.59 USD together, and none of this is in it.
- A fifth project, [jillclimb](../trial/jillclimb/RESULT.md) in Rust, Bazel and WebAssembly, was no part of the decision. Its pipeline passed after the owner had made one check advisory, because the project's own browser test fails at the pin.

## Recommendation

1. **Keep the skills as the direction,** for both agents and for GitHub Actions. The rule would recommend this without reserve only for eight proved generations. We recommend it because every accepted pipeline passed on a clean checkout, and because every planted failure of what they promise was reported.
2. **Build no executor.** Look again when two projects show the same unmet need.
3. **Recommend no other trigger before the one for GitHub is proved.** Missing are the mainline on Petclinic and on Excalidraw. Their tags are out of scope, so there the proof would be that a workflow of version 0.1.9 starts nothing.
4. **Use the skills on a project in daily work next.** This trial cannot show whether the pipelines are worth their upkeep.
5. **Smaller work on the checker, when wanted:** let a test name the image that it tested (#45), and compare the time inside a report with the time of its step.
