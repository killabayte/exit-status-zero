# Architecture and technology stack

Version 0.1 runs on a developer machine. Each command opens the same local database, applies one operation and exits. Long-running worker and CI calls occur outside SQLite write transactions. Another process can inspect, supersede or cancel the attempt while work is in flight.

## Data flow

```mermaid
flowchart TD
  Operator["Maintainer"] --> CLI["esz CLI"]
  CLI --> Core["Run rules"]
  Core <--> DB[("SQLite events")]
  CLI --> Delivery["Delivery operations"]
  Delivery --> Core
  Delivery <-->|"JSON"| Tools["Operator-selected adapter"]
  Delivery <-->|"index and worktree"| Git["Local Git repository"]
  Delivery --> Check["Local check process"]
  Delivery --> Bundle["Source and evidence"]
  Delivery -->|"explicit draft"| GH["GitHub CLI"]
  CLI --> Snapshot["Offline HTML"]
```

| Component | Choice | Responsibility and constraint |
| --- | --- | --- |
| [Entry point](../esz.ts) | Node.js 24.12+ on Linux or macOS, TypeScript 5.9 | Direct execution with erasable types. CLI arguments and exit codes form the public surface. |
| [Domain and storage](../src/core.ts) | Pure transition function plus built-in SQLite | Validate transitions and persist full snapshots with a unique run/version key. One local writer at a time. |
| [Delivery](../src/delivery.ts) | Git CLI, Node child processes, SHA-256, optional gh | Apply a patch to a temporary index, check a detached worktree, package a pinned commit and optionally request a draft. |
| [Read model](../src/dashboard.ts) | Escaped HTML, CSS and native disclosure controls | Local, static view of one run. No script, external assets or listener. |
| [Exercise](../src/demo.ts) | Disposable Git repo and two deterministic worker roles | Verify the actual protocol and delivery path without credentials. |
| [CI](../.github/workflows/ci.yml) | GitHub Actions, npm lockfile, TypeScript and node:test | Reproduce checks on Linux. No deployment job or model account. |

There are no runtime npm packages. Node and Git are runtime prerequisites. The optional GitHub draft requires a configured GitHub CLI. Only Linux is targeted by the automated workflow. Validate macOS separately before declaring support.

## State, ownership and recovery

A run fixes the issue, criteria, budget, check, repository and base SHA. Every successful write inserts an event with the resulting snapshot. The latest version is the current view. Acceptance is scoped to the run, attempt and candidate. An active worker also needs a fresh claim key.

1. A writer obtains a SQLite immediate transaction, reads the latest state, validates the requested stage and reserves the declared amount. It commits before spawning a process.
2. A worker runs synchronously in its own OS process. The implementation adapter returns a patch against the base. The runner constructs a commit without checking out the proposed files in the main worktree. A reviewer gets the actual diff.
3. The writer reacquires the lock. A mismatched attempt or claim produces a stale event against the current snapshot and an error. A valid completion settles costs and may block the run.
4. The check uses a fresh detached checkout. After successful review and CI a human explicitly approves that revision. Export rechecks the recorded version under a writer lock. Draft creation preflights both remote refs, then asks GitHub to create a draft.

The database is the authority for local state. SQLite cannot atomically commit Git refs, files and remote effects. A failure after a commit may leave unreachable Git objects or an accepted SHA without a local branch. Verify the SHA from `show` and use `git branch <new-name> <sha>` if needed. Never overwrite an existing branch as part of recovery. A process killed during a check can leave a temporary worktree. Inspect `git worktree list` before cleaning it up. A crash during export can leave incomplete output. Verify the manifest and rerun into a fresh directory.

If an adapter disappears, inspect its provider activity before retrying. Unknown reservations stay held, including across retries. A retry prevents use of the old result but cannot terminate external work. A timed-out draft request might have succeeded. Check the target repository for an existing PR before repeating.

## Trust boundaries

- The operator controls the database and actor labels. This is a local audit trail with no tamper resistance or identity verification.
- Trust every executable, candidate, Git configuration and task file before execution. A detached worktree shares the Git object store and the host. A check can modify other files, access the network or leave children running. A test in a candidate can also change its own assertions. Keep independent required checks on the host platform.
- Adapters run in the target repository with most of the caller's environment. They can read more than the protocol payload. Use a dedicated checkout with minimal credentials, read the diff before executing it, and treat review text as data. No adapter is invoked by a plain `new` or `show`.
- Local logs, events, HTML and archives can contain sensitive data. Use a private database path outside any target repository. Check the exact report before requesting a draft. Public reports omit raw commands, check output and repository paths, but include user text and costs.
- The report and archive digest help compare bytes. They do not authenticate a builder. Branches may move between preflight, draft creation and merge. Recheck both SHAs on the hosting platform.

## Path to team operation

Keep the transition rules independent of the delivery process. A future service would accept authenticated events, store idempotency keys alongside state transitions and publish jobs through a transactional outbox. Disposable workers would receive bounded, role-specific capabilities. A GitHub App would reconcile current refs and required checks on every change. Promote only verified artifacts through staging with a separate approval and a tested rollback. These components are tracked in the [backlog](BACKLOG.md).
