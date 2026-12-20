# Architecture · Go delivery pilot

[System design](SYSTEM_DESIGN.md) · [Decision records](ADR.md) · [CLI and protocol](SPEC.md) · [Comparison plan](EVALUATION.md)

Exit Status Zero coordinates one change across tools. The **Go binary** owns transitions, reservations, Git operations, process execution and a local inspection API. It runs with Git on a trusted host. The optional **TypeScript** view consumes the API. No GitHub account, hosted runner or cloud service is required.

## Running today

```mermaid
flowchart TD
  Maintainer["Operator"] --> CLI["esz CLI"]
  CLI --> Engine["Go workflow rules"]
  Engine --> Store["Transactional store"]
  Store --> Local[("SQLite")]
  Store --> Shared[("PostgreSQL")]
  CLI --> Runner["Go runner"]
  Runner -->|"claim and completion"| Engine
  Runner -->|"JSON v1"| Adapter["Selected adapter"]
  Runner --> Git["Commit and worktree"]
  Git --> Check["Local check"]
  CLI -->|"approved SHA"| Export["Source and evidence"]
  Browser["Optional TypeScript UI"] --> API["Read-only Go API"]
  API --> Store
```

The database boxes represent alternatives. There is no replication or automatic failover between them. The program opens one store at a time. A run belongs to that store. The developer supplies the repository path on the execution host.

| Mode | Entry | State | Execution |
| --- | --- | --- | --- |
| Local | `esz standalone run` and subsequent commands with the same prefix | SQLite WAL, one file | Operator launches each stage on the same host |
| Shared ledger pilot | `esz run` and subsequent commands with `ESZ_DATABASE_URL` | PostgreSQL, per-run row locks | Trusted CLI processes share the DB and require the same checkout path |
| Observation | `esz server` or `esz standalone server` | PostgreSQL or SQLite respectively | Loopback GET routes only. No job dispatch or approval over HTTP. |
| Demonstration | `esz demo` | New private SQLite file | Synthetic workers, real Git, check and export, simulated approval |

The current architecture is a modular monolith. Commands and server run as separate processes of one binary. The CLI writes state directly. The server does not need to be running to execute tasks. The PostgreSQL mode demonstrates shared state. Distributed execution still needs artifact transport, leases and authenticated dispatch.

## Source boundaries

| Responsibility | Code | Contract |
| --- | --- | --- |
| Workflow | [engine.go](../cmd/esz/engine.go) | Apply legal transitions to a private snapshot. Check phase, attempt, actor, cost and revision. |
| Persistence | [store.go](../cmd/esz/store.go) | One transaction for the current snapshot and append-only application history. |
| Runner | [runner.go](../cmd/esz/runner.go) | Execute explicit argv, feed protocol v1, monitor claim ownership and stop superseded processes. |
| Git and export | [git.go](../cmd/esz/git.go) | Separate index, immutable candidate, isolated checkout, source archive and digest. |
| CLI and demo | [main.go](../cmd/esz/main.go), [demo.go](../cmd/esz/demo.go) | Parse inputs, select mode and exercise a disposable repository. |
| Inspection | [server.go](../cmd/esz/server.go), [dashboard.ts](../web/dashboard.ts) | Project status for a same-origin browser. No raw database snapshots. |

## Technology choices

| Layer | Current choice | Revisit when |
| --- | --- | --- |
| Backend, workflow, CLI, runner | Go 1.26, standard library and two SQL drivers | Controlled comparison exposes material operating cost or maintenance issues |
| Local store | SQLite through go-sqlite3 with CGO | Concurrent writers or multi-host access become necessary |
| Shared state | PostgreSQL through database/sql and lib/pq | Repeatable contention or recovery tests demand a change |
| UI | TypeScript, DOM APIs, no browser framework | Routing, multi-user interactions or component complexity justify a React trial |
| Agent boundary | JSON over stdin and stdout | Remote execution or streaming has a measured requirement |
| CI for this repository | Make targets, with optional GitHub Actions | Any host with Go, Git and build tools can invoke the same targets |
| Experimental tools | Separate adapter or fixture, including a possible Rattle trial | A candidate passes the same protocol and workload tests |

A C compiler is required to build the SQLite driver. The Go demo requires Git and a POSIX shell at runtime. The UI build and the frozen comparison implementation use Node. No framework, external queue, Kubernetes cluster or model credential is required by the Go core.

## Intended team deployment

```mermaid
flowchart TD
  Client["CLI or browser"] --> API["Authenticated Go API"]
  API --> Workflow["Workflow and policy"]
  Workflow --> DB[("PostgreSQL and outbox")]
  DB --> Dispatch["Lease dispatcher"]
  Dispatch --> Pool["Go runner pool"]
  Pool --> Isolated["Disposable workspace"]
  Isolated --> Adapters["Agent and check adapters"]
  Isolated --> Artifacts[("Artifact storage")]
  Pool -->|"fenced results"| API
  API --> Reconcile["Optional forge integrations"]
```

This diagram is a target. The pilot has no scheduler, distributed runner pool or tenant boundary. Start with PostgreSQL-backed durable work records. Evaluate a broker or external workflow engine only after replay, latency and operator-cost measurements. Provider-specific events terminate at adapters. Human release policy belongs to the engine.

## Operational boundaries

Use trusted repositories and reviewed executables. A Git worktree shares the host and object database. A process group is a useful cancellation mechanism, with no containment guarantee for detached processes or provider-side work. Local actor strings cannot establish identity. Keep the loopback API private and inspect the report before sharing. Merge and production promotion remain outside this pilot.

The original Node CLI and SQLite implementation stay in the repository as a runnable [baseline](EVALUATION.md). They have a separate schema and do not participate in Go execution.
