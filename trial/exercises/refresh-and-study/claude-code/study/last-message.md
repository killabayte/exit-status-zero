## Study

I only read the repository: none of its commands ran and nothing was written to it. The safest way to study a repository you don't know is to start the agent in a separate directory and point it at a fresh clone. This session did start in a separate directory. The copy has no remote configured (`.git/config`), so its branches and tags may not match GitHub's.

### 1. Units

There are three units, and none has an image definition yet. This is one Go module and one npm package sharing the root, not a multi-module build.

| Unit | Path | Build tool and manifest | Identified by | Image it could yield |
| --- | --- | --- | --- | --- |
| **Go CLI and server `esz`** | root, main package in `cmd/esz` | Go, `go.mod` | `go.mod:1`, `Makefile:5`, `cmd/esz/main.go:225` | A CLI image, with limits on the server (below) |
| **Browser dashboard** | `web/dashboard.ts` | `tsc` from the root `package.json` | `Makefile:18-19` | None of its own: it builds one script that the Go server serves through `ESZ_UI` (`server.go:115`) |
| **TypeScript CLI (baseline)** | root: `esz.ts`, `src/` | npm, `package.json` | `package.json:10`, `docs/ARCHITECTURE.md:84` | A Node image is possible; the docs keep this unit only for comparison |

`poc.ts` and `scripts/parity.sh` are checks, not units.

These facts affect any image of the Go unit:
- **Server access:** it listens only on `127.0.0.1` (`server.go:122`) and rejects any other `Host` (`server.go:94`), so an ordinary published container port will not reach it. The docs say never to expose it through a public proxy (`docs/SYSTEM_DESIGN.md:84`).
- **Runtime needs:** the demo needs Git and a POSIX shell (`README.md:11`). The default database goes in `.agent-runs/` under the working directory (`main.go:199`), which must be writable.
- **C compiler:** the SQLite driver needs CGO at build time (`docs/ADR.md:72`).
- **Licence:** anyone who receives a copy must also get the licence terms or their URL, and the `Required Notice:` line (`LICENSE.md:19`, `NOTICE:1`).

### 2. Toolchain prerequisites

| Prerequisite | Version | Pinned in | Needed by |
| --- | --- | --- | --- |
| Go | `1.26.0`, no `toolchain` line | `go.mod:3` | Go unit |
| C compiler | not pinned | `README.md:11` | Go build and race tests |
| Node | `>=24.12.0`; CI uses `24.x` | `package.json:8`, `ci.yml:44` | Dashboard, baseline, parity |
| npm | not pinned (no `packageManager` field) | lockfile v3, `package-lock.json:4` | Installing TypeScript 5.9.3 |
| Git | not pinned | `README.md:11` | Go tests, both demos, parity |
| `jq` | not pinned | `parity.sh:39`, `ci.yml:58` | Parity, delivery check |
| PostgreSQL | `postgres:17` | `ci.yml:22` | One Go subtest, second parity run |

**Without PostgreSQL**, everything else can still be verified. However, `TestStoreContract/postgres` skips when `ESZ_TEST_DATABASE_URL` is unset (`engine_test.go:57-59`), and parity falls back to SQLite (`parity.sh:29`). Both still exit zero, so a pass alone does not prove PostgreSQL was tested.

### 3. Existing commands

| Command | Runs | Inherits or leaves out |
| --- | --- | --- |
| `make build` | `go build -o bin/esz ./cmd/esz` | No checks |
| `make test` | `go test -count=1 ./...` | Go's built-in subset of vet |
| `make verify` | Build, `go vet`, tests with `-race`, Go demo | Covers `make test`; no formatting or module check |
| `make demo` | Build, Go demo | Already part of `make verify` |
| `make ui` | `tsc` on `web/dashboard.ts` into `dist/` | Type-checks the dashboard; needs `npm ci` first |
| `make baseline` | `npm run typecheck`, `npm test`, `poc`, `demo` | Type check skips `web/` (`tsconfig.json:12`); needs `npm ci` first |
| `make parity` | Build, then the same Git commits through both CLIs | Needs Node, Git and `jq` |

- **npm scripts:** they have no pre or post hooks, so `npm test` does not type-check (`package.json:9-15`).
- **Go test scope:** all six test functions are in one package with no build tags. Unit, process, Git and database tests therefore run together.
- **Only in the workflow, not in Make:** `gofmt`, `go mod verify` (`ci.yml:48-50`) and the independent check of the delivery archive (`ci.yml:55-60`).
- **Test reports:** none are configured. Go and Node tests only print to the console.
- **Not found** in the committed file list: a linter configuration, coverage command, vulnerability or secret scan, SBOM, or image command.

### 4. Existing CI

There is one workflow, `.github/workflows/ci.yml`. It runs on pull requests, pushes to `main` and manual dispatch (`ci.yml:3-7`).

Its single job has a 15-minute limit and a PostgreSQL service. In order, it runs:
1. Formatting and module checks
2. `make verify` with PostgreSQL
3. The delivery archive check
4. `npm ci --ignore-scripts`
5. `make ui baseline`
6. `make parity` on SQLite, then on PostgreSQL

Actions are pinned by commit SHA and permissions are read-only (`ci.yml:9-10`). It uploads no artifacts or reports and builds no image.

### 5. Dockerfiles and image builders

None exist: no Dockerfile, compose file, image plugin or build profile, either now or in any commit here (`git log --all --name-only`). The only container is the PostgreSQL test service (`ci.yml:20-33`).

### 6. History

- **Default branch:** `main`, inferred from `HEAD`; it is the only branch here.
- **Release branches and tags:** none (`git branch -a`, `git tag --list`).
- **Flow so far:** 49 commits from 2026-12-20 to 2026-12-22. Pull request #1 from `feat/local-delivery-mvp` was merged with a merge commit (`68a271d`), followed by one commit directly on `main` (`821756f`).
- **Version:** `package.json:3` says `0.1.0` and is private. The Go binary has no version command, and the build sets none (`Makefile:5`).
- **Plans:** the backlog intends to promote and roll back artifacts by digest later (`docs/BACKLOG.md:91-94`).

### 7. Uncertain

- **Current health:** I don't know whether the build and tests pass. A run on a clean Linux machine with PostgreSQL would show it.
- **GitHub state:** tags, releases, the default branch and required checks need to be confirmed there.
- **Mounted repositories in a container:** `esz` makes Git ignore system and global configuration (`git.go:19`), so a `safe.directory` setting in the image would have no effect. Git may then refuse a mounted repository owned by another user. A container run with a mismatched user would show this.
- **Building without CGO:** the build may succeed and SQLite fail only at run time. `esz --help` would miss that because it never opens the database (`main.go:182`); `esz demo` would catch it.
- **Repeated demos:** the archive check changes into `.agent-runs/go-demo-*/delivery` (`ci.yml:57`), which assumes a single Go demo per workspace. A second one would probably break it.

The `unit` and `prerequisites` fields for `.esz/project.json` wait until you choose the unit. PostgreSQL, `jq` and the C compiler would be recorded there with a note, because the generated workflow does not provide them.

Next action: settle the choices with `esz-choices`, starting with which unit the pipeline builds, whether its image is CLI-only, and whether PostgreSQL checks are mandatory.
