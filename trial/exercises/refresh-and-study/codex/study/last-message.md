## Study

Repository `exit-status-zero` at `WORK/project`, revision `adb95ce`, dated 2026-12-22.

The study was read-only. No repository code, build tools, tests or scripts were executed. No files or Git state were changed.

### 1. Units

The repository contains three distinct buildable or runnable units.

| Unit | Path | Build tool and output | Image support | Locator |
|---|---|---|---|---|
| Go application | `./cmd/esz` | Go and Make produce `bin/esz` | No builder found | `go.mod:1–8`, `Makefile:3–5` |
| TypeScript dashboard | `./web` | TypeScript compiler produces `dist/dashboard.js` | No builder found | `Makefile:18–19`, `README.md:37–45` |
| TypeScript baseline | `./` | npm and Node execute TypeScript directly | No builder found | `package.json:2–19`, `docs/EVALUATION.md:7–18` |

The root Makefile coordinates all three units.

The Go application combines the workflow engine, CLI, process runner and inspection server into one binary. The optional dashboard is loaded by that server through `ESZ_UI`. The original TypeScript implementation remains independently runnable for comparison.

Evidence — `README.md:7`, `cmd/esz/main.go:15–31`, `cmd/esz/server.go:105–122`, `docs/EVALUATION.md:7–18`.

### 2. Toolchain prerequisites

| Prerequisite | Declared version | Required for | Locator |
|---|---|---|---|
| Go | `1.26.0` | Go build, tests and analysis | `go.mod:3` |
| C compiler and CGO | Version not pinned | SQLite driver | `docs/ADR.md:72`, `README.md:11` |
| Node.js | `>=24.12.0` | Dashboard, baseline and parity | `package.json:8` |
| npm | Version not pinned | Installing TypeScript dependencies and running scripts | `package-lock.json:4`, `README.md:42` |
| TypeScript | `5.9.3` | Dashboard compilation and baseline type checking | `package.json:18` |
| Node type definitions | `24.10.1` | TypeScript analysis | `package.json:17` |
| Make | Version not pinned | Repository build orchestration | `Makefile:1–28` |
| Git and POSIX shell | Versions not pinned | Repository operations, demos and integration tests | `docs/SPEC.md:7` |
| PostgreSQL | `17` in CI | Shared ledger and optional database checks | `.github/workflows/ci.yml:20–33` |
| `jq`, `diff`, `cmp` | Versions not pinned | Cross-runtime parity | `scripts/parity.sh:39–60` |
| `sha256sum`, `tar`, `grep` | Versions not pinned | Independent artifact verification | `.github/workflows/ci.yml:55–60` |

The Go module declares two dependencies, `github.com/lib/pq v1.12.3` and `github.com/mattn/go-sqlite3 v1.14.55` (`go.mod:5–8`).

**Database requirements**

- SQLite supports local operation, the Go demo, standalone server and TypeScript baseline without an external database.
- `ESZ_TEST_DATABASE_URL` enables the PostgreSQL subtest of `TestStoreContract` and the PostgreSQL variant of parity. Without it, the PostgreSQL subtest explicitly skips and parity uses SQLite.
- PostgreSQL tests require a disposable database because they leave synthetic records behind.
- The regular `esz server` command requires PostgreSQL. `esz standalone server` uses SQLite.

Evidence — `cmd/esz/engine_test.go:52–63`, `scripts/parity.sh:26–38`, `docs/EVALUATION.md:22–34`, `docs/SPEC.md:11–17`.

The existing GitHub Actions workflow provisions PostgreSQL. The standard ESZ-generated trigger does not provide this service, so PostgreSQL verification represents a prerequisite gap.

### 3. Existing commands

#### Go and Make

| Command | What it runs and inherits | Locator |
|---|---|---|
| `make build` | Creates `bin/` and runs `go build -o bin/esz ./cmd/esz` | `Makefile:3–5` |
| `make demo` | Inherits `build`, then runs `./bin/esz demo` | `Makefile:7–8` |
| `make test` | Runs `go test -count=1 ./...` without cached test results | `Makefile:10–11` |
| `make verify` | Inherits `build`, runs `go vet ./...`, `go test -count=1 -race ./...` and the Go demo | `Makefile:13–16` |
| `make ui` | Compiles the dashboard with strict checking and ES2022 output | `Makefile:18–19` |
| `make baseline` | Runs TypeScript type checking, tests, proof of concept and demo sequentially | `Makefile:21–25` |
| `make parity` | Inherits `build`, then executes `sh scripts/parity.sh` | `Makefile:27–28` |
| `go test -count=1 -run TestStoreContract -v ./cmd/esz` | Runs the storage contract specifically, including PostgreSQL when configured | `docs/EVALUATION.md:29–31` |

#### Node and TypeScript

| Command | What it runs and inherits | Locator |
|---|---|---|
| `npm ci --ignore-scripts` | Installs locked dependencies with lifecycle scripts disabled | `.github/workflows/ci.yml:61` |
| `npm run esz` | Executes `node esz.ts` | `package.json:10` |
| `npm run demo` | Executes the original TypeScript delivery demonstration | `package.json:11`, `src/demo.ts:29–77` |
| `npm test` | Runs `node --test test/*.test.ts` | `package.json:12` |
| `npm run poc` | Exercises all 24 orderings of delayed results and replacement submission | `package.json:13`, `poc.ts:23–45` |
| `npm run typecheck` | Runs `tsc -p tsconfig.json` with strict checking and no emitted files | `package.json:14`, `tsconfig.json:2–12` |

The baseline type check excludes `web/`. The dashboard has its own compilation command.

#### Test coverage and packaging

| Area | Existing verification | Locator |
|---|---|---|
| Go storage | Concurrent claims, duplicate responses, stale evidence, approval and retry | `cmd/esz/engine_test.go:52–134` |
| Go runner | Process-group cancellation, detached verification, mutations and malformed adapters | `cmd/esz/runner_test.go:17–50,103–150,176` |
| Go HTTP API | Health, projections, HTTP methods and response content | `cmd/esz/runner_test.go:152–175` |
| TypeScript core | State transitions, reservations, cancellation and overruns | `test/core.test.ts:23–116` |
| TypeScript integration | Delivery, stale approvals, adapters, HTML and simulated GitHub publishing | `test/integration.test.ts:51–163` |
| Cross-runtime parity | Identical Git inputs, blocked review, retry, stale evidence, costs, approval, normalized manifests and byte-identical archives | `scripts/parity.sh:15–61` |

Both implementations support a `deliver` command that produces `source.tar`, `manifest.json` and `PR.md` for an approved source revision (`cmd/esz/git.go:133–172`, `src/delivery.ts:154–172`).

These are application-generated delivery bundles. A release packaging command for the ESZ application itself was not found.

**Test reports:** No configured JUnit, coverage report or persistent machine-readable test report was found in `Makefile:1–28`, `package.json:9–15` or `.github/workflows/ci.yml:34–69`. The current commands produce console output.

### 4. Existing CI

One GitHub Actions workflow was found, **Verify delivery**, in `.github/workflows/ci.yml`.

| Setting | Existing configuration | Locator |
|---|---|---|
| Triggers | Pull requests, pushes to `main`, manual dispatch | `.github/workflows/ci.yml:3–7` |
| Permissions | Read-only repository contents | `.github/workflows/ci.yml:9–10` |
| Concurrency | Cancel previous execution for the same ref | `.github/workflows/ci.yml:12–14` |
| Runner | `ubuntu-latest`, 15-minute timeout | `.github/workflows/ci.yml:16–19` |
| Database | PostgreSQL 17 with health check and dynamically assigned host port | `.github/workflows/ci.yml:20–33` |
| Toolchain | Commit-pinned checkout, setup-go and setup-node actions. Go from `go.mod`, Node `24.x` | `.github/workflows/ci.yml:35–45` |

The single `verify` job executes the following sequence.

| Step | Command or check | Locator |
|---|---|---|
| 1 | `test -z "$(gofmt -l cmd)"` | `.github/workflows/ci.yml:46–48` |
| 2 | `go mod download` and `go mod verify` | `.github/workflows/ci.yml:49–50` |
| 3 | `make verify` with PostgreSQL enabled | `.github/workflows/ci.yml:51–54` |
| 4 | Verify the Go demo archive checksum, presence of `pages.sh` and nonempty `PR.md` | `.github/workflows/ci.yml:55–60` |
| 5 | `npm ci --ignore-scripts` | `.github/workflows/ci.yml:61` |
| 6 | `make ui baseline` | `.github/workflows/ci.yml:62–63` |
| 7 | `make parity` using SQLite | `.github/workflows/ci.yml:64–65` |
| 8 | `make parity` using PostgreSQL for Go and SQLite for TypeScript | `.github/workflows/ci.yml:66–69` |

**The existing CI covers substantially more than `make verify`.** Formatting, module integrity, independent archive inspection, dashboard compilation, TypeScript verification and both parity runs are separate workflow steps.

No additional CI pipeline, release workflow or artifact-upload step was found in the repository inventory (`git ls-tree -r --name-only HEAD`) or `.github/workflows/ci.yml:1–69`.

### 5. Dockerfiles and image builders

| Item | Finding |
|---|---|
| Dockerfiles or Containerfiles | Not found |
| Docker Compose configurations | Not found |
| Image-building plugins or profiles | Not found |
| Image build, push or publication commands | Not found |
| Existing container consumption | `postgres:17` as a CI service |

The search covered the committed file inventory, working-directory files, Makefile, manifests, scripts, documentation and workflow.

Evidence — `git ls-tree -r --name-only HEAD`, `Makefile:1–28`, `package.json:1–20`, `.github/workflows/ci.yml:20–33`.

None of the three units currently has an image builder. The PostgreSQL service consumes an existing third-party image.

### 6. History

| Fact | Finding | Git locator |
|---|---|---|
| Current branch | `main` | `git symbolic-ref HEAD` |
| Available branches | `main` only | `git branch -a` |
| Remote default branch | Not established. `origin/HEAD` is absent | `git symbolic-ref refs/remotes/origin/HEAD` |
| Release branches | None found | `git for-each-ref refs/heads refs/remotes` |
| Tags | None found | `git tag --list` |
| Tag pattern and type | No annotated or lightweight tags available to establish a pattern | `git for-each-ref refs/tags` |
| Shallow repository | No | `git rev-parse --is-shallow-repository` |

Recent first-parent history from `git log -5 --format='%h %ad %s' --date=short --first-parent`:

| Date | Commit | Subject |
|---|---|---|
| 2026-12-22 | `adb95ce` | Create the output folder before the build |
| 2026-12-20 | `68a271d` | Merge pull request #1 from killabayte/feat/local-delivery-mvp |
| 2026-12-20 | `8407725` | Ignore local configuration, agent worktrees and build outputs |
| 2026-12-20 | `744f8b9` | Describe exit-status-zero and the first issue-to-PR workflow |
| 2026-12-20 | `6d9026d` | Identify the project and its line of business under PolyForm Shield |

The npm manifest declares version `0.1.0` (`package.json:3`). No corresponding release tag was found.

### 7. Uncertain

- **Build and test results.** Static inspection establishes the commands and their dependencies. Passing results, race-detector behavior and PostgreSQL parity require execution.
- **Toolchain reproducibility.** CI selects Node `24.x`, while the package requires at least `24.12.0`. The exact Node patch, npm version and C compiler version are unspecified (`.github/workflows/ci.yml:38–45`, `package.json:8`, `README.md:11`).
- **Release history.** The available checkout contains no remote-tracking branches or tags. The upstream default branch and any additional release history cannot be confirmed locally.
- **Container behavior.** The Go application uses CGO and its inspection server binds to loopback with a matching host restriction. Container runtime dependencies and network accessibility remain unverified (`docs/ADR.md:72`, `cmd/esz/server.go:92–97,122`).
- **Pipeline scope.** The artifact unit, image scope, mandatory checks and required database coverage remain owner decisions.

No unit was selected and no `.esz/project.json` was created.

**Next action:** Settle the owner's pipeline choices with `esz-choices`.
