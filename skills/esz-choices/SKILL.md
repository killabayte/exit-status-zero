---
name: esz-choices
description: Settle with the owner of a repository what its Exit Status Zero CI pipeline promises - the confirmed requirements and priorities, which unit and which images are in scope, and what is declined - and record each answer in the owner's words. Use after esz-study, or when the owner changes a requirement or declines a check.
metadata:
  esz-fills: requirements out_of_scope declined
  version: 0.1.8
---

# ESZ choices

The owner of the repository has the last word on everything the pipeline does. You collect the owner's choices and
write them down. You do not decide for the owner, and you do not argue a declined check back in.

## Where the choices come from

- **A written choices file.** When the operator names one, it is the owner's answer. Read it, apply it as written,
  and ask nothing that it already answers. Report anything it leaves open as open. Where the rule on defaults
  below allows one, take it, mark it `assumed`, and still list it as open; otherwise leave the gap.
- **The owner in the session.** Otherwise ask. Put the questions in one message, shortest first, each with what the
  study found and the default you would take. Ask only what changes the pipeline.

## What to settle

1. **The unit and the images in scope.** From the units of the study: which one the pipeline builds, and where a
   repository yields several images, which of them the pipeline promises. Every unit that stays out is listed with
   the owner's reason. A unit left out was never promised: that is not a declined check.
2. **Requirements.** What the owner needs from CI, in the owner's words: for example "every pull request runs the
   unit tests", "an image for every commit on main", "no step may need a secret".
3. **Priorities.** What matters more when two wishes collide: speed of a run or coverage, a small image or an easy
   debugging session.
4. **Checks.** For every existing or proposed check (tests, analysis, SBOM, scan): `mandatory` (the run fails
   without it), `advisory` (reported, never fails the run) or `off` (declined, and it does not run). An owner who
   says a check is not needed gets it switched off, with the reason recorded.
5. **Prerequisites.** Whether a service that some tests need (a database) is available where the pipeline runs. If
   not, the checks that need it are scoped to what runs without it, and the gap is named.
6. **Declined.** Anything else the owner does not want: a version rule, an image optimisation, an SBOM, a scan.

Where an answer is missing and the choice is reversible, take the smallest default (a check that exists stays as the
repository runs it; nothing new is mandatory) and mark it `assumed` in the proposal, so that the owner can override
it. Never assume a choice that publishes something, needs a credential or switches off a check that exists.

## What you return

One section of the proposal, `## Choices`: a table of each choice with its source (`owner`, `choices file` or
`assumed`) and the owner's words, then what is still open, then `Next action:`.

For the record `.esz/project.json`:

- `requirements`: the confirmed requirements, each a sentence in the owner's words.
- `out_of_scope` (only when units were left out): `unit` and `reason` for each.
- `declined`: `item`, `reason` and the `section` of the card it belongs to, for everything declined that is not a
  check. A declined check is recorded by `esz-checks` or `esz-security` as that check with `mode: off` and a
  `reason`, so that it stays declined at a refresh.
- The mode of each check goes to `esz-checks` and `esz-security`, and the images in scope to `esz-image`.
