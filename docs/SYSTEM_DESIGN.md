# System design · One issue through delivery

## Invariants

1. A run pins the issue, criteria, command, budget, operator checkout and base commit. A different task or base creates a new run.
2. Exactly one worker can own a stage for the current attempt. Every completion must match the attempt and claim key. A review, check, approval or export must also match the full head SHA.
3. A retry clears the previous evidence even when the candidate SHA repeats. Costs and unresolved reservations survive.
4. Approval requires a pass verdict, no major or critical finding, check exit zero and a third actor label. Branch publication and deployment stay explicit and external.
5. The ledger can reject a delayed result even when a remote service continues work. Cancellation of local processes and settlement of remote billing are separate concerns.

## Request lifecycle

```mermaid
sequenceDiagram
  participant O as Operator
  participant E as Go engine
  participant D as SQL store
  participant R as Go runner
  participant A as Adapter
  O->>E: Start stage for attempt
  E->>D: Lock run and reserve budget
  D-->>E: Commit claim and key
  E->>R: Start process group
  R->>A: JSON context
  alt Retry or cancellation
    O->>E: Supersede claim
    E->>D: Commit new state and retain hold
    R->>D: Check current ownership
    R->>A: Stop process group
    R->>E: Report old completion
    E->>D: Append stale event
  else Normal completion
    A-->>R: Patch or review and cost
    R->>E: Return evidence and key
    E->>D: Lock and revalidate
    D-->>O: Record outcome for inspection
  end
```

A check uses the same claim mechanism with a zero reservation. The implementation and review actors cannot choose the check program through their reply. The operator controls the check argv and must trust the candidate it executes.

## Persistence and concurrency

| Record | Key | Data and access pattern |
| --- | --- | --- |
| `esz_runs` | `id` | Current version and JSON snapshot as text. Read by UUID for status, process polling, transitions and export. |
| `esz_events` | `id, version` | Event kind, note and the resulting full snapshot. Ordered by version per run. Foreign key to the run. |

The pilot creates its two tables on first open. Provision a dedicated database and a role allowed to create the tables. The server endpoint is read-only, although startup still performs schema initialization. There is no automatic conversion from the old TypeScript SQLite schema. Never reuse the old file as an implicit migration. For comparison, create a fresh run against the same immutable Git objects.

SQLite uses WAL, immediate write transactions, a five-second busy timeout and one open connection per process. Keep the file on a local disk. PostgreSQL uses a transaction and `SELECT ... FOR UPDATE` on the current run. Different projects can write separate rows. A transaction reads current state, validates the requested change, updates the snapshot and inserts an event with the next version. The lock is released before running external programs.

Version order determines history. A stale completion increments the version while preserving the current decision. A malformed or out-of-order manual action normally rolls back. Worker failures retain unknown spend. No log or local database is tamper-proof.

## Execution and publication

- The implementation adapter receives the original base plus structured feedback on retries. Its patch applies to a temporary Git index. A successful candidate is a nonempty descendant, recorded by SHA and then pinned to a new local branch. A manual submission goes through the same ancestry checks.
- Review receives the base-to-head diff. A pass cannot override a major or critical finding. The check runs against a detached worktree and must leave HEAD and tracked files unchanged. Ignored dependencies are absent from this checkout.
- The runner checks ownership before launch and polls every 100 ms while waiting. A lost claim, timeout or operator interrupt cancels the local process group. Observation and termination take time. A stale completion is rejected independently at commit. A process that detaches, a killed runner or an external provider can outlive the group.
- Export streams Git archive to a staging directory beside the requested destination. A SHA-256 digest covers those bytes. The engine rechecks the approved version under the database lock and renames the directory. Filesystem publication and database commit are separate failure domains. No remote branch or deployment is changed.

## Failures and recovery

| Failure | Expected state | Operator action |
| --- | --- | --- |
| Two workers claim the same stage | One reservation, one loser | Inspect status. Avoid launching a replacement without a retry decision. |
| Process dies after claim | Claim and hold may remain | Inspect the local process and provider receipt. Retry with a reason or cancel. Unknown costs stay held. |
| Old worker returns after retry | Stale event, new attempt unchanged | Inspect history. Do not copy the old approval. |
| Malformed adapter response | Blocked, reservation retained | Correct the adapter and reconcile externally before retrying. |
| Database inaccessible during work | Runner attempts cancellation. Claim may survive. | Restore connectivity, inspect the latest event and check external side effects. |
| Git pin fails after acceptance | Ledger may contain an unpinned SHA | Inspect status and create a fresh local branch at the recorded commit if it exists. |
| Worktree cleanup fails | Attempt can block | Inspect `git worktree list` and remove only the known disposable checkout. |
| Crash during export | Staging files or a completed directory may remain | Compare manifest, current approval and digest. Export to a fresh path if needed. |
| New candidate or changed base after export | Existing bundle remains on disk | Revalidate before any handoff. Retry for a new candidate or start a fresh run for a changed base. |

## Capacity model and next boundary

Each active child currently issues about ten ownership queries per second under ideal conditions. With N active children the first-order load is 10N reads per second, plus status requests. This is a calculation, not a measured capacity guarantee. One stage normally adds a claim event and a completion event. Storage grows with the sum of serialized snapshot sizes, including repeated check output. Listing runs reads all snapshots. The UI projects selected fields only after reading them.

Before extending beyond a trusted host, measure query latency and retained bytes per run, add pagination, separate large output from state, and replace remote polling with renewable leases and fenced completion tokens. Use a transactional outbox and deduplicated job IDs. An isolated runner must fetch the precise input revision and publish its result to a shared artifact store. Test dispatch recovery after a crash between external execution and acknowledgement.

## Identity and trust

The pilot assumes one trusted operator. Actor labels, self-reported costs and a source digest do not establish authorship, billing accuracy or artifact provenance. Child environments are rebuilt with a small allowlist. Commands can still access host files and the network. The browser only sees a local projection. Never expose the inspection port through a public proxy. Team operation needs authenticated actors, project authorization, audited policy versions and isolated execution before it can enforce release policy.
