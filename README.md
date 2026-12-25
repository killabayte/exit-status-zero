# Exit Status Zero

**A coding agent studies your repository once and proposes its CI. From then on the pipeline runs without a model, and green means that every mandatory check has its evidence.**

[Website](https://killabayte.github.io/exit-status-zero/) · [How it works](https://killabayte.github.io/exit-status-zero/how-it-works.html) · [Guide](https://killabayte.github.io/exit-status-zero/guide.html)

## CI skills

Seven skills for Claude Code and Codex. The agent reads the repository, settles with you what CI has to promise, and shows one proposal and one diff. After your yes, `ci/verify` runs the project checks you selected, builds the Docker images from the checkout, starts them and asks each over HTTP. It exits 0 only when every mandatory check is established and every image passed its smoke test.

```sh
git clone https://github.com/killabayte/exit-status-zero.git &&
cd exit-status-zero &&
skills/install.sh
```

Then ask your agent:

> Use esz-init on `~/src/my-service`. Put the proposal into `~/esz-out/my-service`.

This is an early version. [What the skills do in detail](skills/README.md), and [what the trial on four projects showed](docs/TRIAL.md), with its limits.

## The Go pilot

The repository also holds an older and separate part: a program that coordinates a change from one issue to an approved Git source bundle. An operator chooses the implementation and review programs, supplies a check, and decides whether to approve the exact revision. Retrying clears old evidence while keeping spend and unresolved reservations visible.

One binary contains the workflow engine, CLI, process runner and local inspection server. SQLite works offline. PostgreSQL enables a shared ledger. GitHub Actions runs this repository's tests. It works with local Git and has no mandatory forge, hosted CI system or model account.

### Start with the offline demo

Build on Linux with Go 1.26, a C compiler for the SQLite driver, Git and a POSIX shell. The first build downloads the two Go modules. After building, the demo needs the binary, Git and a shell. No Node installation or database server is required.

```sh
go build -o bin/esz ./cmd/esz
./bin/esz demo
```

The demo creates a sample repository and an independent SQLite ledger under `.agent-runs/`. The first patch fixes partial pages but overcounts exact multiples. A major review finding blocks it. The next attempt receives that feedback, a delayed result is rejected and the corrected commit passes three real shell checks. The demo simulates both workers, their costs and the final human decision.

The printed `delivery` directory contains `source.tar`, a SHA-256 manifest and a Markdown report. No branch is pushed or merged. To see the recorded events, use the database and ID from the same demo.

```sh
ESZ_DB=/path/to/demo.sqlite ./bin/esz standalone history RUN_ID
```

### Choose a profile

| Need | Entry point | What runs |
| --- | --- | --- |
| Local work | `./bin/esz standalone run REPO TASK.json` | Start an issue in SQLite. Use the same prefix for later commands. |
| Shared ledger | `./bin/esz run REPO TASK.json` with `ESZ_DATABASE_URL` | Store the run in PostgreSQL. The CLI and target checkout still run on a trusted host. |
| Implementation or review | `./bin/esz runner ID ATTEMPT STAGE ACTOR CAP -- PROGRAM` | Claim one stage, reserve integer cents and run a JSON adapter. |
| Inspection | `./bin/esz server` or `./bin/esz standalone server` | Serve the PostgreSQL or SQLite read-only API on `127.0.0.1:8787`. |

Start with the [manual workflow](docs/SPEC.md) to use an existing Git commit and a review file. You can later replace both imports with compatible adapters. Explicit commands cover verification, approval, cancellation, retries and delivery. A live runner observes lost claims and stops its local process group. A remote provider may continue billing.

#### Optional TypeScript dashboard

Install Node.js 24.12+ and npm for this build or the legacy comparison. Use the demo database path from above. The dashboard lists runs and shows the selected attempt's budget, commit and event history.

```sh
npm ci --ignore-scripts
make ui
ESZ_DB=/path/to/demo.sqlite ESZ_UI=dist/dashboard.js ./bin/esz standalone server
```

Open [the local dashboard](http://127.0.0.1:8787/). React and Rattle remain possible experiments. Neither is required by the pilot.

### Verify the implementation

```sh
make verify          # Go vet, race tests and demo
make ui baseline     # TypeScript UI and original Node test suite after npm ci
make parity          # Same Git inputs, decision, cost and archive across runtimes
```

Set `ESZ_TEST_DATABASE_URL` to a disposable PostgreSQL database to repeat the contract and parity tests against PostgreSQL. [GitHub Actions](.github/workflows/ci.yml) supplies a temporary service for these checks. Any CI system can use the same Make targets.

The [TypeScript baseline](https://github.com/killabayte/exit-status-zero/tree/9fbe0d602ab31f1f17860af4bcd2afd2b5e947d3) remains runnable with `npm run demo` and `npm run poc`. Its SQLite file and command names differ from the Go pilot. The [comparison plan](docs/EVALUATION.md) separates correctness from future performance measurements.

### Trust boundary

Use only trusted repositories, checks and adapters. A detached worktree and process group still share host access. Actor names are local labels. Costs are reported by workers. The server provides local visibility only. Remote dispatch, authenticated identities, live model connectors, automated merge and production deployment are future work.

## Project documents

| Document | What it covers |
| --- | --- |
| [Product vision](docs/VISION.md) | Users, outcomes and adoption |
| [PRD and MVP](docs/PRD.md) | Acceptance criteria and paired pilot |
| [Architecture and stack](docs/ARCHITECTURE.md) | Running components and team deployment target |
| [System design](docs/SYSTEM_DESIGN.md) | Data model, cancellation, concurrency and recovery |
| [Architecture decisions](docs/ADR.md) | Current and superseded choices |
| [Technical specification](docs/SPEC.md) | Commands, JSON protocol, HTTP API and failure semantics |
| [Evaluation plan](docs/EVALUATION.md) | Reproducible comparisons, workload and chart definitions |
| [Trial of the CI skills](docs/TRIAL.md) | Four projects with two agents, and why an executor of our own is not recommended |
| [Delivery backlog](docs/BACKLOG.md) | Milestones, dependencies and acceptance tests |

## License

Exit Status Zero is open source under the [Apache License 2.0](LICENSE).

The files that the CI skills copy into a project's `ci/esz/` are under the same license, and a copy of it goes with them. It covers those files only and changes nothing about the license of the project.
