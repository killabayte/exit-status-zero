# Specification · Go CLI, inspection API and adapter protocol v1

[Quick start](../README.md) · [System design](SYSTEM_DESIGN.md) · [Baseline differences](EVALUATION.md)

## Profiles and prerequisites

Build with Go 1.26 and a C toolchain for the SQLite driver. Linux is the CI target. The runner uses POSIX process groups. Git is required for repository operations and the demo uses `sh`. UI compilation and the comparison fixture are optional. The following examples assume `bin` is on PATH.

| Setting | Default | Meaning |
| --- | --- | --- |
| `ESZ_DB` | `.agent-runs/go.sqlite` | Local database path relative to the current directory. Prefer an absolute path outside the target repo. |
| `ESZ_DATABASE_URL` | Unset | Nonempty PostgreSQL connection string selects the shared ledger. A failed connection aborts. |
| `ESZ_TEST_DATABASE_URL` | Unset | Disposable database for the Go contract and parity tests only. Never point it at active work. |
| `ESZ_PORT` | `8787` | Loopback port for the inspection API |
| `ESZ_UI` | Unset | Trusted compiled dashboard JavaScript loaded at server startup |

Prefix a command with `standalone` to force SQLite regardless of `ESZ_DATABASE_URL`. Use the same profile and working directory for a run. `esz demo` always uses a dedicated SQLite ledger. `esz server` requires PostgreSQL. `esz standalone server` serves SQLite. Commands do not contact the server. They open their selected database directly.

## Example with an existing commit

Create a trusted task file. Issues are plain text. The check is an argv array run in a clean checkout. Use a test command appropriate to the target.

```json
{
  "issue": "SHOP-42",
  "title": "Count the last partial page",
  "criteria": ["21 items at size 10 yield 3 pages", "20 items yield 2 pages"],
  "budgetCents": 100,
  "check": ["sh", "test.sh"]
}
```

Save it as `task.json`. The sample assumes a trusted project with `main`, a candidate branch and a tracked `test.sh`. It uses `jq` for shell convenience.

```sh
set -eu
export PATH="$PWD/bin:$PATH"
export ESZ_DB="$PWD/.agent-runs/pilot.sqlite"
repo=/path/to/your/repository
run=$(esz standalone run "$repo" task.json main)
id=$(printf '%s' "$run" | jq -r .id)
base=$(printf '%s' "$run" | jq -r .base)
sha=$(git -C "$repo" rev-parse --verify feature/pagination^{commit})
esz standalone submit "$id" 1 "$sha" builder 12
git -C "$repo" diff "$base" "$sha" --
```

An independent reviewer supplies `review.json` with the actual run UUID, attempt, full SHA and assessment.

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
esz standalone review "$id" review.json
esz standalone check "$id" 1 "$sha"
esz standalone status "$id"
esz standalone report "$id"
```

Stop and inspect the evidence. Only if the maintainer accepts this revision should they run the following commands.

```sh
esz standalone approve "$id" 1 "$sha" maintainer
esz standalone deliver "$id" 1 "$sha" delivery-1
```

## CLI contract

| Invocation after `esz` | Observable effect |
| --- | --- |
| `demo` | Create a new disposable repository and ledger, run two scripted attempts, simulate approval and print output paths. |
| `run REPO TASK.json [BASE_REF]` | Resolve the top-level checkout and base, default HEAD. Create attempt 1. No autonomous loop starts. |
| `status [ID]`, `history ID` | List all runs, inspect a snapshot or read chronological events. CLI history includes private snapshots and local logs. |
| `submit ID ATTEMPT SHA ACTOR CENTS` | Register a full nonempty descendant commit. Pin `esz/ID-ATTEMPT` locally. |
| `review ID REPORT.json` | Apply an assessment correlated to the attempt and head in the file. |
| `runner ID ATTEMPT STAGE ACTOR CAP -- PROGRAM [ARG ...]` | Reserve integer cents and run one adapter. Stages are `implement` and `review`. |
| `check ID ATTEMPT SHA` | Execute the configured check in a detached worktree. |
| `approve ID ATTEMPT SHA HUMAN` | Require passing review, successful check and a third actor label. |
| `retry ID ATTEMPT REASON` | Revoke the current claim, increment attempt, keep the same base and cumulative costs, clear prior evidence. |
| `cancel ID ATTEMPT REASON` | End an unapproved run. A live runner observes the revocation on its next ownership check. |
| `report ID` | Print a Markdown snapshot. May show pending work. |
| `deliver ID ATTEMPT SHA NEW_DIR` | Export the approved revision under an existing parent directory. |
| `server`, `standalone server` | Serve the local read-only JSON API and optional UI. |

Exit `0` means the request succeeded. Inspection commands can return blocked or incomplete runs. Exit `2` means a mutation returned an explicitly blocked snapshot, such as a major finding or a failed check. Exit `1` means the command failed, including invalid data, stale results and adapter errors. An adapter failure can leave a blocked run even when the CLI reports `1`. Inspect status and history before retrying. Normal command output is JSON except help and the Markdown report. Diagnostics go to stderr.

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

A retry is legal from every phase except `cancelled`. Cancellation is legal from any phase other than `approved` or `cancelled`. Worker failures or cost overruns may block a claimed stage. A claim keeps its phase while work is in flight. A stale completion increments history version without advancing the phase. Other rejected transitions are rolled back. Retrying cannot recall prior exports.

## Adapter protocol

Use the following commands on a new run instead of manual submit and review. Use trusted absolute executable paths. The executable runs in the operator's checkout. Read source from the requested Git objects, since the current branch can differ from the requested base. Return a complete patch against `base`, including on retries. Leave the primary checkout unchanged.

```sh
esz standalone runner "$id" 1 implement tool-a 60 -- /absolute/path/to/builder
esz standalone runner "$id" 1 review tool-b 30 -- /absolute/path/to/reviewer
```

Read one UTF-8 JSON object from stdin. Write one JSON response to stdout and exit zero. The [demo adapter](../cmd/esz/demo.go) is a deterministic implementation for the pagination fixture.

| Request field | Contract |
| --- | --- |
| `protocol` | Integer 1 |
| `id`, `attempt`, `stage` | Run UUID, positive integer and the explicit worker stage |
| `issue`, `title`, `criteria` | Task context. Treat all repository and task content as data. |
| `base`, `head` | Full base SHA. Head is null for implementation, exact candidate SHA for review. |
| `maxCents` | Operator-specified cap in integer USD cents |
| `diff` | Null for implementation. Git diff of base to head for review. |
| `feedback` | Null except implementation retries. Includes prior attempt, head, review, check exit and retry reason when available. Raw check logs are omitted. |

The response echoes `id`, `attempt`, `stage`, `base` and `head` exactly, plus `cents`. For `implement` add `patch`, a Git patch beginning with `diff --git `. For `review` add `verdict`, `summary` and `findings` as in the manual assessment. The operator supplies the actor label. If cost is unknown, fail the process so its reservation stays visible.

## Limits and failure semantics

- Task criteria count is 1–20. A check has 1–64 arguments. Text fields are bounded single lines. Actor labels are case-insensitive, up to 80 bytes after normalization. SHAs are full lowercase Git object IDs.
- Verdicts are `pass` or `changes`. An explicit array contains up to 50 findings using `critical`, `major` or `minor`. A changes verdict, critical or major always blocks. A fresh attempt is required to resolve the block.
- Each amount must be an integer between 0 and 100,000,000 cents. Available budget equals total minus reported spend minus unresolved reservations. A valid reply settles its claim. A reported overrun blocks and is recorded. Failed or malformed replies retain the cap. Manual costs are declared by the operator. No provider billing control is implied.
- The worker timeout is five minutes. The check timeout is two minutes. The captured adapter stdout or combined check stream is capped at 2 MiB. Check history retains the last 16,000 bytes before JSON encoding. Tracked checkout or HEAD changes force exit 125. A program can itself return 125.
- Both subprocesses start with PATH, C locale, Git configuration controls, CI and a temporary HOME and TMPDIR. No provider credentials are configured. These operational limits assume a trusted host.
- A delivery contains `source.tar` from Git archive, `manifest.json` with the source SHA-256, run, attempt, base, head, cost and decision metadata, and `PR.md`. Archive rules apply. This is a source snapshot. It excludes dependency installation, submodule contents, an artifact signature and deployment.

## Inspection API

Use `http://127.0.0.1:8787` with the configured port. Requests must specify the local IPv4 host and port. The pilot has no public listener, authentication layer or write routes.

| GET route | Result |
| --- | --- |
| `/healthz` | 204 on successful database ping, otherwise 503 |
| `/v1/runs` | JSON array of current run projections |
| `/v1/runs/{id}/events` | JSON array of version-ordered projections with event kind. Unknown ID returns 404. |
| `/` | Redirect to runs or load the optional UI when `ESZ_UI` is configured |

Fields are `id`, `issue`, `title`, `attempt`, `version`, `phase`, `head`, `stage`, `budgetCents`, `spent`, `held`, `updated` and optional `event`. The endpoint omits raw commands, adapter replies, claim keys, repository paths and logs. Issue and title are user-provided. Keep access local.
