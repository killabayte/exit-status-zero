## Study

I only read files and committed Git data at `42dad26`: nothing from the repository was run and nothing was written to it. All 38 files in the working tree are tracked. I found no `AGENTS.md` or `CLAUDE.md`. For a repository you don't know, the safest setup is what this session did, starting in a separate directory, plus a fresh clone as the data. This copy has no remote configured, so it doesn't look like a plain clone.

**What matters most for the next step**
- The repository has three units and no image builder.
- The Go server only accepts loopback connections, so a published container port would not reach it.
- Without a PostgreSQL URL, the PostgreSQL test is skipped and `make verify` can still pass.
- There are no tags and no program version.

### 1. Units

| Unit | Path | Build tool and manifest | Identified by | Image it could yield |
| --- | --- | --- | --- | --- |
| `esz` Go binary: CLI, runner and inspection server | root module, main package `cmd/esz` | Go through Make, `go.mod` | `go.mod:1`, `Makefile:3-5`, `cmd/esz/main.go:225` | Nothing yet |
| TypeScript baseline CLI | root: `esz.ts`, `src/`, `poc.ts` | npm, `package.json`; Node runs the `.ts` files directly, with no compile output (`tsconfig.json:7`) | `package.json:10-13`, `esz.ts:77` | Nothing yet. The docs call it a frozen comparison (`docs/ARCHITECTURE.md:60`) |
| Browser dashboard | `web/dashboard.ts` | `tsc` through Make, giving `dist/dashboard.js` | `Makefile:18-19` | None of its own; the Go server loads the file through `ESZ_UI` (`cmd/esz/server.go:115-121`) |

Facts that affect an image of the Go binary:
- **Runtime programs:** it calls `git` (`cmd/esz/git.go:25`, `:153`), and the demo also needs `sh` (`cmd/esz/demo.go:93`).
- **Writable directory:** by default it writes to `.agent-runs/` under the current directory (`cmd/esz/main.go:197-200`, `cmd/esz/demo.go:60`).
- **Server:** it listens on `127.0.0.1` only (`cmd/esz/server.go:122`) and rejects any other `Host` (`:93-96`). The docs say never to expose it through a public proxy (`docs/SYSTEM_DESIGN.md:84`).
- **Licence:** anyone who receives a copy must also get the terms or their URL, and the `Required Notice` line (`LICENSE.md:19`, `NOTICE:1`).

### 2. Toolchain prerequisites

| Prerequisite | Version and where it is pinned | Needed by |
| --- | --- | --- |
| Go | `1.26.0`, `go.mod:3`; no `toolchain` line | Go unit, `make parity` |
| C compiler | Not pinned; required by the SQLite driver (`README.md:11`, `docs/ADR.md:72`) | Go build and race tests |
| Node | `>=24.12.0`, `package.json:8`; CI uses `24.x`, `ci.yml:44` | Baseline, dashboard, `make parity` |
| npm | Not pinned; no `packageManager` field, so `corepack` does not apply | `npm ci` |
| TypeScript | `5.9.3`, `package.json:18` | `make ui`, `npm run typecheck` |
| Git and a POSIX shell | Not pinned (`README.md:11`) | Go tests, both demos, parity |
| `jq` | Not pinned | `scripts/parity.sh:39`, `ci.yml:58` |
| PostgreSQL | `postgres:17`, `ci.yml:22` | See below |

**PostgreSQL** is used by one Go subtest, `TestStoreContract/postgres` (`cmd/esz/engine_test.go:56-60`), and by the second parity run (`ci.yml:66-69`). Both read `ESZ_TEST_DATABASE_URL`. Everything else can be verified without it, including the same store contract on SQLite. PostgreSQL, the C compiler and `jq` are not things the generated trigger sets up.

### 3. Existing commands

`ci.yml` means `.github/workflows/ci.yml`.

| Command | Defined at | Runs | Inherits |
| --- | --- | --- | --- |
| `make build` | `Makefile:3-5` | `go build -o bin/esz ./cmd/esz` | – |
| `make demo` | `Makefile:7-8` | `./bin/esz demo` | `build` |
| `make test` | `Makefile:10-11` | `go test -count=1 ./...` | No race detector or full `go vet` |
| `make verify` | `Makefile:13-16` | `go vet`, `go test -race`, demo | `build` |
| `make ui` | `Makefile:18-19` | Strict `tsc` on `web/dashboard.ts` | Type check of the dashboard; needs `npm ci` first |
| `make baseline` | `Makefile:21-25` | The four npm scripts below | All four; needs `npm ci` first |
| `make parity` | `Makefile:27-28` | `scripts/parity.sh`: both CLIs on the same commits, comparing manifest and archive | `build` |
| `npm run typecheck` | `package.json:14` | `tsc -p tsconfig.json` | Does not cover `web/` (`tsconfig.json:12`) |
| `npm test` | `package.json:12` | `node --test test/*.test.ts` | – |
| `npm run poc` | `package.json:13` | Stale-result check over 24 orderings | – |
| `npm run demo` | `package.json:11` | TypeScript demo | – |
| Go formatting | `ci.yml:48` | `gofmt -l cmd` must print nothing | CI only |
| Module integrity | `ci.yml:49-50` | `go mod download`, `go mod verify` | CI only |
| Delivery archive check | `ci.yml:57-60` | Checksum and contents of the demo's `source.tar` | CI only; needs exactly one `go-demo-*` directory |

- **CI-only checks:** a pipeline that calls only the Make targets would lose the last three rows.
- **Silent skip:** without the database URL, `make verify` skips the PostgreSQL subtest and does not print the skip, because it runs without `-v`. `make parity` falls back to SQLite (`scripts/parity.sh:29`).
- **Test reports:** none are configured; results go to the console only.
- **Not found** in the Makefile, `package.json` or CI: a TypeScript linter, a Go linter beyond `go vet` and `gofmt`, coverage, a vulnerability or secret scan, an SBOM, and an image command.

### 4. Existing CI

There is one workflow, `.github/workflows/ci.yml`, with one job on `ubuntu-latest` and a 15-minute limit.
- **Triggers:** pull requests, pushes to `main`, and manual runs (`ci.yml:3-7`).
- **Order:** Go formatting and modules, `make verify` with PostgreSQL, archive check, `npm ci --ignore-scripts`, `make ui baseline`, `make parity` on SQLite, then `make parity` on PostgreSQL (`ci.yml:46-69`).
- **Pinning:** actions are pinned by commit (`ci.yml:35-42`). `postgres:17`, Node `24.x` and `ubuntu-latest` can move.
- **Output:** it uploads no artifacts or reports and builds no image. Permissions are `contents: read`.

### 5. Dockerfiles and image builders

None exists: there is no Dockerfile, compose file, image plugin or build profile among the 38 files. The only container is the PostgreSQL test service (`ci.yml:20-33`).

### 6. History

- **Default branch:** `main` is checked out and is the only branch here (`symbolic-ref HEAD`, `branch -a`). CI also treats it as the mainline (`ci.yml:6`).
- **Release branches:** none (`for-each-ref`).
- **Tags:** none, annotated or lightweight (`tag --list`).
- **Shape:** 49 commits from 2026-12-20 to 2026-12-22 (`log`). One pull request was merged with a merge commit, `68a271d`, from `feat/local-delivery-mvp`. The latest commit, `42dad26`, sits on `main` without a merge commit.
- **Version:** `package.json:3` says `0.1.0`. The Go binary has no version command or embedded version (`cmd/esz/main.go:15-31`, `Makefile:5`).

### 7. Uncertain

- **Does `42dad26` pass?** I ran nothing, and there is no remote here to look up CI results. A run of the workflow's commands would show it.
- **What exists on GitHub?** Its default branch, other branches, tags and branch protection may differ from this copy.
- **Which base image fits the Go binary?** The SQLite driver needs CGO, so the binary probably links to the C library of the machine that builds it. A build and a start in the chosen base would show it.
- **Which Go patch release does CI use?** `go.mod:3` names `1.26.0`; the CI log would show the version installed.
- **Which CPU architectures are needed?** No file names one. Linux is the stated CI target (`docs/SPEC.md:7`).
- **What is an image for?** The docs describe a trusted single-host tool and mention no container. With the loopback-only server, `esz demo` is the likeliest smoke test, but the purpose is the owner's choice.

Next action: settle the choices with `esz-choices`, starting with which unit the pipeline builds and what its image is for.
