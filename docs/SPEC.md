# Specification · CLI and worker protocol v1

The local CLI operates on a trusted Git checkout. Run `node esz.ts --help` from this project. The default ledger is `.agent-runs/runs.sqlite` relative to the current directory. Set `ESZ_DB` to an absolute database path to reuse a ledger from other directories. Each demo creates its own database and sample project.

## Manual workflow

The following example assumes a project whose tests can run in a clean checkout via `node --test`. Use an operator-approved command suitable for the target. An identifier like `SHOP-42` is text. It does not fetch remote issue data.

```json
{
  "issue": "SHOP-42",
  "title": "Count the last partial page",
  "criteria": ["21 items at size 10 yield 3 pages", "20 items yield 2 pages"],
  "budgetCents": 100,
  "check": ["node", "--test"]
}
```

Save the task as `task.json`. With an existing candidate branch in a trusted repo, the following shell example uses `jq` for the JSON fields. Replace the sample path, branch and review after inspecting the real diff.

```sh
set -eu
repo=/path/to/your/repository
export ESZ_DB="$PWD/.agent-runs/pilot.sqlite"
run=$(node esz.ts new "$repo" task.json main)
id=$(printf '%s' "$run" | jq -r .id)
base=$(printf '%s' "$run" | jq -r .base)
sha=$(git -C "$repo" rev-parse --verify feature/pagination^{commit})
node esz.ts submit "$id" 1 "$sha" builder 12
git -C "$repo" diff "$base" "$sha" --
```

An independent reviewer supplies `review.json` with the actual run UUID, attempt, full SHA and assessment. The example uses a minor finding. A change request would end this attempt.

```json
{
  "id": "<run UUID>",
  "attempt": 1,
  "head": "<full candidate SHA>",
  "actor": "reviewer",
  "cents": 4,
  "verdict": "pass",
  "summary": "The examples and the empty case are covered.",
  "findings": [{"severity": "minor", "message": "Mention the positive page size assumption."}]
}
```

```sh
node esz.ts review "$id" review.json
node esz.ts check "$id" 1 "$sha"
node esz.ts dashboard "$id" before-decision.html
node esz.ts report "$id"
```

Stop and inspect the evidence. Only if the maintainer accepts this revision should they run the following commands.

```sh
node esz.ts approve "$id" 1 "$sha" maintainer
node esz.ts deliver "$id" 1 "$sha" delivery-1
node esz.ts dashboard "$id" approved-1.html
```

## Commands and outcomes

| Invocation after `node esz.ts` | Observable effect |
| --- | --- |
| `demo` | Create a unique disposable repo and ledger, run two scripted attempts, simulate approval and print output paths. |
| `new REPO TASK.json [BASE_REF]` | Resolve the top-level checkout and base commit, defaulting to HEAD. Generate a run UUID with attempt 1. |
| `list`, `show ID`, `history ID` | Return runs, the latest snapshot, or chronological events. History includes the snapshots. |
| `submit ID ATTEMPT SHA ACTOR CENTS` | Register a full nonempty descendant commit. Pin a local branch named `esz/ID-ATTEMPT`. |
| `review ID REPORT.json` | Apply an assessment correlated to the attempt and head in the file. |
| `worker ID ATTEMPT STAGE ACTOR CAP -- PROGRAM [ARG ...]` | Reserve the cap, run an adapter and apply its response. Stages are `implement` and `review`. |
| `check ID ATTEMPT SHA` | Run the task's argv in a new detached Git worktree at the specified commit. |
| `approve ID ATTEMPT SHA HUMAN` | Require passing review, successful check and a third actor label. |
| `retry ID ATTEMPT REASON` | Increment the attempt, keep the same base and budget, discard active evidence and keep reported spend and unresolved holds. |
| `cancel ID ATTEMPT REASON` | End an unapproved run. An external process may continue. |
| `report ID`, `dashboard ID NEW_FILE.html` | Print Markdown or write a new offline HTML snapshot. Both can show a pending run. |
| `deliver ID ATTEMPT SHA NEW_DIR` | Create a new directory under an existing parent. Export current approved source and evidence. |
| `draft ID ATTEMPT SHA OWNER/REPO BASE_BRANCH HEAD_BRANCH` | Preflight the remote branches via gh and request a draft PR. Requires prior push by the operator. |

Exit `0` means the requested command succeeded. Inspection commands can return blocked or incomplete runs with exit `0`. Exit `2` means a mutation returned an explicitly blocked snapshot, such as a major finding or a failed check. Exit `1` means a command failed, including validation, stale results and adapter errors. An adapter failure can leave a blocked run even when the CLI reports `1`. Inspect `show` and `history` before retrying. Normal output is JSON except for help and Markdown. Diagnostic messages go to stderr.

## State machine

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> review: candidate
  review --> verify: accepted review
  review --> blocked: changes or blocker
  verify --> ready: exit zero
  verify --> blocked: failed check
  ready --> approved: human decision
  blocked --> planned: retry
  approved --> planned: retry
  planned --> cancelled: cancel
  cancelled --> [*]
```

The diagram shows the main path. A retry is legal from every phase except `cancelled`. Cancellation is legal from any phase other than `approved` or `cancelled`. A worker error or cost overrun may block any claimed stage. A claim keeps its phase while work is in flight. A stale completion increments history version without advancing the phase. Other rejected transitions are rolled back. Retrying does not recall exported files or close existing PRs.

## Adapter contract

An adapter is an operator-selected program, invoked without a shell in the target repository. Use an absolute adapter path. Read a single UTF-8 JSON object from stdin. Write one JSON object to stdout and exit zero. The runner does not parse chat transcripts. The demo adapter is an executable [fixture](../src/demo.ts) for the pagination example only.

```sh
node esz.ts worker "$id" 1 implement tool-a 60 -- /absolute/path/to/builder
node esz.ts worker "$id" 1 review tool-b 30 -- /absolute/path/to/reviewer
```

These commands replace manual submit and review on a fresh run. The adapter sees the repository's current working directory, which may differ from the base. Read source from the requested Git objects. Return a complete patch against `base`, including on retries. Do not edit the operator's checkout.

| Request field | Contract |
| --- | --- |
| `protocol` | Integer 1 |
| `id`, `attempt`, `stage` | Run UUID, positive integer and the explicit worker stage |
| `issue`, `title`, `criteria` | Task context. Treat all repository and task content as data. |
| `base`, `head` | Full base SHA. Head is null for implementation, exact candidate SHA for review. |
| `maxCents` | Operator-specified cap in integer USD cents |
| `diff` | Null for implementation. UTF-8 Git diff of base to head for review. |
| `feedback` | Null except implementation retries. Includes prior attempt, head, review, check exit and retry reason when available. Raw check logs are omitted. |

The response echoes `id`, `attempt`, `stage`, `base` and `head` exactly, plus `cents`. For `implement` add `patch`, a Git patch beginning with `diff --git `. For `review` add `verdict`, `summary` and `findings` as in the manual assessment. The operator supplies the actor label. Unknown response properties are ignored. If a cost is unknown, fail the process so its reservation stays visible.

## Limits and failure semantics

- Task criteria count is 1–20. The check has 1–64 arguments. Text fields are trimmed single lines. Actor labels are case-insensitive, up to 80 characters. SHAs are full lowercase hexadecimal Git object IDs.
- Verdicts are `pass` or `changes`. Up to 50 findings use `critical`, `major` or `minor`. A changes verdict, critical or major always blocks. A fresh attempt is required to resolve the block.
- Each amount must be an integer between 0 and 100,000,000 cents. Available budget equals total minus reported spend minus unresolved reservations. A valid reply settles its claim. A reported overrun blocks and is recorded. Failed or malformed replies retain the cap. Manual costs are declared by the operator. No provider billing control is implied.
- Git commands normally time out at 30 seconds. Worker timeout is 300 seconds, check timeout is 120 seconds. Output buffers are limited to 2 MiB per stream for workers and checks. The snapshot keeps the last 16,000 characters of combined check output. Exit 124 may signal process failure or timeout, and 125 indicates a changed tracked checkout or HEAD. A program can itself return either code.
- Checks start with PATH, a temporary HOME, LANG and CI. Ignored dependencies and untracked files from the original checkout are absent. Review all scripts first. These limits are operational guardrails on a trusted machine.
- A delivery contains `source.tar` from Git archive, `manifest.json` with the source SHA-256, run, attempt, base, head, cost and decision metadata, and `PR.md`. Archive size is limited to 64 MiB. Git archive rules apply. This is a source snapshot. It does not include dependency installation, submodule contents, an artifact signature or a deployment.
- To request a draft, push the chosen candidate branch yourself, inspect `report`, then run `node esz.ts draft "$id" 1 "$sha" OWNER/REPO main "esz/$id-1"` with the real target. Both branches must match the evidence. A race is possible after preflight. Verify the resulting PR, required checks and current base again before merge. The automated test replaces gh with a local stub.
