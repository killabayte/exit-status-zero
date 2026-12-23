# The report of a CI run: before and after

For #42. A maintainer who reads the card of a run, `ci-out/CARD.md`, should be able to say which revision and image it tested, what prevents a successful result, and how to see the failure on their own machine. The card said the first two in one long line among fifty others, and the third nowhere. Since version 0.1.6 of the skills it begins with a part called "Result".

**Only the card changed.** `ci-out/result.json`, its schema, the exit status and the seven sections below stay as they were. One line of the section "Identity" is shorter: it repeated the reasons, and for a failed smoke test it began with the words "smoke passed".

## Three failures

| Failure | Before | After |
| --- | --- | --- |
| Datasette answers 200 without the expected text | [card](../../datasette/claude-code/control/CARD.md) of the control of 2026-12-22 | [card](datasette/failed.md), [`result.json`](datasette/failed.json) of a new run |
| The image of jillclimb lacks its engine, beside an advisory failure | [card](../../jillclimb/claude-code/control/CARD.md) of the control | [card](jillclimb/failed.md), rendered again from the kept files of the same run |
| One of two services stops at its start | none | [card](services/failed.md) of a run of our own test fixture |

## Reproduced from the card alone

On 2026-12-23, in a new virtual machine (Ubuntu 26.04 on arm64, no agent in it), with the accepted Datasette pipeline of Claude Code, its files under `ci/esz/` replaced by those of 0.1.6, and the [planted change](../../datasette/claude-code/control/control.diff) of the control. Each run was made in a new clone.

1. **Found.** `ci/verify` exits 1. The card names the smoke test as the first blocker: expected 200 with the text `Recently visited`, and "it answered 200, and that text is not in the answer".
2. **Repeated as a whole**, the first way that the card gives: `ci/verify` in a new clone of the named revision. Exit 1, and the same first part but for the digest of the newly built image and the number of attempts.
3. **Repeated in short**, the second way: the two blocks of commands were taken out of the card by a script and run unchanged. The page answered `HTTP/1.1 200 OK`. The heading that should read "Recently visited" read "ESZ-CONTROL-MARKER-20261222", which is the planted change.
4. **Fixed.** The change was reverted. `ci/verify` exits 0, and the [card](datasette/fixed.md) begins with "PASSED" ([`result.json`](datasette/fixed.json)).

The runs took 172, 160 and 92 seconds.

## Read by someone who did not know the failure

The third failure was planted by us: a service reads a variable that nobody sets. A second model got the card of that run and nothing else. It named the revision, both images, the blocker, what was expected and what happened, the way to repeat it and the file to open first. It said rightly that the report does not tell the cause. Its remarks led to three changes: the contradicting words "smoke passed" are gone, the expected answer is no longer said twice, and the instruction for the second terminal covers a container that stops at once. The card kept here is rendered with these changes. The commands of the card then showed the cause, `KeyError: 'CLINIC_NAME'`.

## What the card does not do

- It names no cause. "First" means first in the order of the run, and later ones may follow from it. A problem of the run as a whole stands last, because nothing says when it happened.
- The card includes counts and failed case names, but no raw logs or failure bodies, because such text may hold a secret. It gives the path.
- The short way does not always work. A step may need a value that only a run has, and the card says so.
- It cannot count what a tool does not tell. Bazel reports the browser test of jillclimb as one case, so the card says "1 failed" where 6 of 37 scenarios failed.
- The new card was not shown in GitHub Actions yet. The workflow puts the same file into the job summary as before.

## Tests

```sh
python3 -m unittest discover -s skills/tests
```

`TheResultComesFirst` in `skills/tests/test_judge.py` holds the cases of #42. Replay uses the accepted record and `result.json`. Tests compare the rendered card, exit status, blocker presence and finding counts.
