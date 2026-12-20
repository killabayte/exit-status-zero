# Comparison plan · Go and the TypeScript baseline

**Status** · Correctness fixtures are executable. No throughput winner, cost saving or capacity threshold has been measured. Collect charts during the next evaluation.

## Preserve the baseline

The [original implementation](https://github.com/killabayte/exit-status-zero/tree/9fbe0d602ab31f1f17860af4bcd2afd2b5e947d3) remains runnable from `esz.ts`, `src/`, `test/` and `poc.ts`. Keep its database separate. Changes to a future asynchronous Node runner should be benchmarked as a third implementation with their own revision.

| Capability | Go pilot | Frozen Node baseline |
| --- | --- | --- |
| Local state | `.agent-runs/go.sqlite` | `.agent-runs/runs.sqlite` |
| Shared state | PostgreSQL via `ESZ_DATABASE_URL` | Unsupported |
| Start / inspect | `run`, `status` | `new`, `show`, `list` |
| Process adapter | `runner` | `worker` |
| Cancel | Invalidate evidence, poll and stop local process group | Invalidate evidence, original process may continue |
| UI | Optional live API view refreshed by operator | Static HTML export |
| Publish | Local report and source bundle | Also has an optional GitHub draft command |
| Demo | Git plus shell fixture | Git plus Node test fixture |

## Reproduce correctness first

Build tools are listed in the [quick start](../README.md). Use a dedicated test database. The PostgreSQL contract and comparison create synthetic rows and leave them for inspection.

```sh
npm ci --ignore-scripts
make verify
make ui baseline
make parity
# Repeat both commands below after setting ESZ_TEST_DATABASE_URL to a disposable database.
go test -count=1 -run TestStoreContract -v ./cmd/esz
make parity
```

[The comparison script](../scripts/parity.sh) uses a single temporary Git repository, identical base and head objects, a blocking review, a retry, an old report and a real shell check. It requires the same final manifest after dropping the run UUID and a byte-identical archive. The Node side always uses SQLite. The Go side uses SQLite by default and PostgreSQL when configured. The script does not use a model or compare runtime performance.

The separate `npm run poc` fixture exercises 24 orderings of three delayed results relative to a new submission in the original implementation. Go tests cover duplicate claims, old results on the same SHA, cancellation and retry of a real process group, failed checks, tracked mutations, approval and export. Keep the two suites distinct in reports.

## Later measurement protocol

1. **Fix the comparison.** Record revision, toolchain, kernel, CPU, memory, disk, filesystem, deployment topology, database version and durability settings. Build all binaries before timing. Use the same process boundaries and the same fixture for each arm. The two built-in demos use different checks and must not be timed against one another.
2. **Isolate variables.** Compare Node plus SQLite to Go plus SQLite first. Then compare Go plus SQLite to Go plus PostgreSQL. Measure local and networked Postgres separately. A difference between Go and Node also includes their current process management and driver choices.
3. **Run a balanced workload.** Use fixed Git objects, a deterministic external adapter, fixed output sizes and identical waiting periods. Alternate arm order. Measure cold invocation separately from warm execution. Try 1, 4, 16 and 32 independent runs with separate working directories and one ledger. Warm up each cell, then collect at least 30 measured repetitions for exploratory results. Retain every error and report sample sizes.
4. **Exercise degraded paths.** Introduce cancellation, retries, an unresponsive adapter, simultaneous claims, a database interruption and a killed runner. Distinguish time until the ledger changes, time until the last ordinary descendant stops and time until a provider confirms settlement. Mark continuing work as censored and report it separately.
5. **Validate accuracy.** Stop a candidate evaluation on a stale approval, duplicate charge, invalid export or changed operator checkout. Track these failures independently of performance. Unsettled reservations count as unknown spend.
6. **Separate provider trials.** Use agreed limits and identical models, prompts and tasks. Record actual receipts and operator handoff time. Keep provider latency separate from orchestration overhead. Never mix live calls with synthetic charts.

## What to collect

```text
revision,engine,store,topology,scenario,concurrency,repetition,cold,wall_ms,queue_ms,claim_ms,check_ms,cancel_to_exit_ms,peak_tree_rss_mib,cpu_ms,db_bytes,reported_cents,held_cents,outcome
```

Collect end-to-end wall time from a monotonic clock. Sample the full process tree consistently, including children. Report database server resources separately. Capture database size after a consistent checkpoint and include side files. Store raw results outside the public repository. Redact paths, command arguments, provider payloads and private logs.

| Chart | Axes or grouping | Decision |
| --- | --- | --- |
| End-to-end latency | Median and p95 against concurrency, by engine and database | Pick the runtime for the observed workload |
| Completion throughput | Successful decisions per minute with failure counts | Decide whether to investigate dispatch or database contention |
| Resource cost | Peak process-tree RSS and CPU time per accepted change | Set initial runner limits |
| Cancellation | Ledger delay and process exit delay with unresolved counts | Decide whether cancellation is reliable enough for a paid pilot |
| Storage growth | Retained bytes per run against attempts and log size | Set retention and external log requirements |

Do not publish tail estimates from insufficient samples. Record confidence intervals or ranges with the raw counts. A different UI framework or experimental language must first pass equivalent behavior and packaging tests before receiving its own comparison arm.
