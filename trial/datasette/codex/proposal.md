# Datasette CI proposal

**Decision requested** — Add one verification workflow for the root application. Keep the release Dockerfile and publishing jobs intact. Require both pytest selections and an HTTP response from the image built from the same checkout. Ruff and the final image inventory provide additional evidence without blocking verification.

This is an initialisation at `1b5acfa5a98d67649432aedd8207d874181484af` (`git rev-parse HEAD`). Neither ESZ record was present at the root. The proposed files are in `tree/` and the complete patch is in `change.diff`. Nothing has been installed in the repository.

## Study

### 1. Units

| Unit and possible output | Build tool and locator |
| --- | --- |
| Root Datasette application, Python distribution and CLI image | `pyproject.toml:1-10,54-58,96-110` declares setuptools, the CLI and pytest plugin. `datasette/version.py:1` supplies 1.0a49. `MANIFEST.in:1-5` includes static files, templates and license. `Dockerfile:1-18` builds a release image. |
| Apache proxy demonstration, separate image | `demos/apache-proxy/Dockerfile:1-7,26-40,46-56` packages Apache, supervisor, a selected upstream ref, plugins and a downloaded fixture. Its own context and build command are in `demos/apache-proxy/README.md:7-16`. |
| Browser assets, packaged with the root application | Private npm project with Rollup and Prettier in `package.json:1-17` and `package-lock.json:1-18`. The manual bundle rebuild in `docs/contributing.rst:443-461` outputs `datasette/static/cm-editor-6.0.1.bundle.js`. No separate server or image found there. |
| Documentation, HTML/PDF/EPUB | Sphinx in `docs/Makefile:5-23`, `.readthedocs.yaml:1-17` and `Justfile:51-62`. No standalone image found. |

The plugin example loads into Datasette (`demos/plugins/example_js_manager_plugins.py:1-5`). A tree walk and `git ls-files` for Dockerfiles, Compose files, build manifests, package locks and Makefiles found no other application manifest, Compose stack or independently deployed module.

### 2. Toolchain prerequisites

- Python ≥3.11 is declared in `pyproject.toml:10`. Ubuntu tests span 3.11–3.15 and Windows uses 3.15 (`.github/workflows/test.yml:19-36,83-99`). The Python 3.14 job adds coverage. Setuptools, pip, uv, Node and npm have no exact runtime pins in the root manifests or Justfile. The dev group includes pytest ≥9, xdist, asyncio, timeout and Ruff ≥0.16.0 (`pyproject.toml:60-85`). No Python lockfile found at root, and `.gitignore:12` excludes uv.lock.
- The Linux Test job needs GCC and SQLite headers to build a loadable extension (`.github/workflows/test.yml:37-43`, `tests/ext.c:13`). Without the library, two real extension tests skip (`tests/test_load_extensions.py:15-21,47-48,66-67`). Optional SpatiaLite tests can skip independently (`tests/test_spatialite.py:17-20`).
- No external database service found in Test or the fixtures. SQLite runs in process and the tests start their own subprocesses and local listeners (`tests/conftest.py:95-103,222-230,309-349`, `tests/test_cli_serve_server.py:11-27`). The image needs a Linux Docker daemon. Testing the Python package does not require the deployment services.

### 3. Existing commands

| Locator | Command and inherited work |
| --- | --- |
| `.github/workflows/test.yml:37-58` | `(cd tests && gcc ext.c -fPIC -shared -o ext.so)`, `pip install . --group dev`, `pip freeze`, then `pytest -n auto -m "not serial"` and `pytest -m "serial"`. On 3.14 the workflow uses `python -m pytest`, pytest-cov and an appended coverage run writing `coverage.xml`. No JUnit destination found in Test or pytest.ini. |
| `pytest.ini:1-12`, `tests/conftest.py:116-147`, `datasette/_pytest_plugin.py:1-12`, `pyproject.toml:57-58` | pytest inherits the ignored directory, filters, async fixtures and automatic cleanup. Browser tests skip without `--playwright`. No configured reruns found in these settings, the dev group or Test. |
| `.github/workflows/test.yml:57-81`, `tests/test_datasette_https_server.sh:3-26`, `tests/test-datasette-load-plugins.sh:1-22` | Separate HTTPS and plugin shell checks, Codecov, `black --check .`, `ruff check datasette tests`, `cog --check docs/*.rst` and `blacken-docs -l 60 docs/*.rst`. Ruff uses `ruff.toml:1-11`, including a py311 lint target. |
| `Justfile:1-12,30-49,64-82`, `package.json:7-10` | Default runs test and lint. Test inherits `uv sync` and runs `uv run pytest -n auto`. Lint inherits codespell and runs Black, Ruff, npm Prettier and cog. Fix, format and cog recipes can rewrite files. Serve creates a database. |
| `Justfile:14-28,51-62`, `docs/Makefile:17-23` | Playwright recipes install browsers or run browser pytest. Docs build inherits cog and blacken-docs before `make html`. Live docs also take screenshots. |
| `.github/workflows/publish.yml:44-52,86-105`, `setup.cfg:1-2` | `python -m build` uses setuptools to make distributions. The separate deployment jobs publish them and build the tagged image. The legacy test alias points to pytest. Packaging supplies no independent evidence of either selection. |
| `scripts/test-old-sqlite.sh:21-28,37-72`, `test-in-pyodide-with-shot-scraper.sh:7-42` | The old-SQLite script builds SQLite in Docker and runs the two selections by default. The Pyodide script builds a wheel, serves it locally and checks a query in a browser. |

`AGENTS.md:9-10` recommends the old-SQLite script for SQL changes. I read it as repository material and did not run it. Before reading the study restriction I issued `git status --short --branch`. It reported main tracking origin/main with no file entries. That command can invoke configured helpers or refresh the index. I used the restricted read form for subsequent Git inspection. No repository build, test, installer, script or container was started by me.

### 4. Existing CI

Workflow paths below are relative to `.github/workflows/`. “Standard” means pushes to main, pull requests and manual dispatch, as declared at lines 3–8 of each corresponding file.

| Locator | Trigger and work |
| --- | --- |
| `test.yml:3-108` | Standard. Linux matrix, extension, both pytest selections, coverage/upload on 3.14, shell checks and analysis. Windows runs both selections. |
| `test-sqlite-support.yml:3-61` | Standard. Python 3.13, SQLite 3.25 via the local composite action, extension and both selections. |
| `playwright.yml:3-32,53-60`, `test-pyodide.yml:3-39` | Standard. uv and three browser engines on 3.14, or the shot-scraper script on 3.11. |
| `prettier.yml:3-34`, `spellcheck.yml:3-36` | Standard. `npm ci` and Prettier check, or dev install and codespell. |
| `deploy-latest.yml:3-54,55-74,125-165` | Main pushes or dispatch. Credential-gated demo tests, fixtures, Cloud Run and S3. |
| `publish.yml:3-52,54-105`, `push_docker_tag.yml:3-28` | Published releases run a pytest matrix then package deployment, with stable docs and Docker Hub for non-prereleases. Dispatch can build and push a specified version separately. |
| `stable-docs.yml:3-8,25-76` | Published release or main push. Maintains the stable documentation branch. |
| `tmate.yml:3-18`, `tmate-mac.yml:3-15` | Dispatch only. Interactive Ubuntu and macOS sessions. |

### 5. Dockerfiles and image builders

The root builder fetches a GitHub tag supplied as `VERSION` (`Dockerfile:3-13`). The Apache demo uses `DATASETTE_REF` and listens on port 80 (`demos/apache-proxy/Dockerfile:26-40`). The application can also generate a Dockerfile for a user's data and plugins, run `docker build` or prepare Cloud Run deployment (`datasette/utils/__init__.py:785-846,919`, `datasette/cli.py:291-312`, `datasette/publish/cloudrun.py:253-283`). Those builders install a selected distribution or branch. None provides a default local source build for this verification job.

### 6. History

Git locators here abbreviate the prefix `git --no-pager -c core.fsmonitor=false -c core.hooksPath=/dev/null -c log.showSignature=false -c format.pretty=medium -C REPO`.

- `symbolic-ref refs/remotes/origin/HEAD` gives `refs/remotes/origin/main`. `rev-parse HEAD` and `for-each-ref --format='%(refname:short) %(committerdate:short) %(objectname:short)' refs/heads refs/remotes` put main and origin/main at `1b5acfa5`, dated 2026-12-16.
- `branch -a` and the same ref listing show 0.52.x, 0.54.x, 0.56.x, 0.60.x, 0.63.x, 0.64.x, 0.65.x and 1.0a.x. `log -3 --format='%h %cs %s' origin/0.65.x` shows fixes on 2026-12-07. That tip, stable and 0.65.7 point to `f6311732`. A historical branch name alone does not establish active maintenance.
- `for-each-ref --sort=-creatordate --format='%(refname:short) %(objecttype) %(creatordate:short)' refs/tags` shows 1.0a49 (Dec 15), 1.0a48 (Dec 8) and 0.65.7 (Dec 7, 2026). Counting `for-each-ref --format='%(objecttype)' refs/tags` gives 194 commit objects, all lightweight, zero annotated tags.

### 7. Uncertain

Reading cannot establish dependency availability, runner headers, executed case counts, image size or the actual response. The study covers the supplied checkout and local refs. For unfamiliar sources, start outside a fresh clone and treat it as data. Prompt instructions cannot ensure isolation.

Next action: Apply the written choices below.

## Choices

| Decision | Source | Owner's words or direction |
| --- | --- | --- |
| Scope | choices file, line 8 | “the one application at the root of the repository. One image, named `datasette`.” |
| Requirements | choices file, lines 5–7 | “Every change ends in an image that is made from the tested commit and answers over HTTP.” “Both test selections of our own Test workflow pass before a change counts as verified.” “No step needs a secret.” |
| Priorities | choices file, line 9 | “reliable evidence comes before a short run, and a small image before an easy debugging session.” |
| Tests | choices file, lines 13–14 | Mandatory, whole `-m "not serial"` and `-m "serial"` selections. “Each has to pass by itself: one never stands in for the other.” Python 3.14 only. |
| Analysis and security | choices file, lines 15–17 | Only `ruff check datasette tests` and the final-image SBOM are advisory. Vulnerability scanning is off. “We do not want a scan in this pipeline.” |
| Smoke | choices file, lines 21–22 | `GET /`, port 8001, status 200, literal `Recently visited`, no database file. The expected text stays fixed in the record. |
| Delivery | choices file, lines 26–29 | Mainline `main`, verify-only PRs, no release lines including maintained `0.65.x`, `semver-tag` with empty prefix. “The image stays in the disposable registry of the run.” |
| Exclusions | choices file, line 33 | Other Python versions, Windows, old SQLite versions, browser tests, both Test shell scripts, coverage, Black, Prettier, cog, blacken-docs, spelling, docs and the PyPI package stay with existing CI. |
| Implementation | choices file, line 37 | The owner delegated the builder, base, startup, commands, order, reports, Python environment, SBOM tool and format, prerequisites and timeout. |

The Apache demo and independent JS rebuild fall outside the single root image. Its installed assets still include the checked-in bundle. No owner decision is missing. **Assumed and open for verification** — The runner provides the native tools below and starts with a clean checkout. The delegated implementation choices are proposals pending acceptance.

Next action: Review how this rule treats existing releases.

## Flow and versioning

Use short-lived branches into `main`, the default confirmed by `symbolic-ref refs/remotes/origin/HEAD`. Verify PRs only. Despite the recent `origin/0.65.x` fixes, the owner excludes maintenance lines (`choices.md:26-29`). The rendered trigger handles all PRs, pushes to main and **all tag pushes** (`.github/workflows/esz-ci.yml:6-12`). A direct branch push to 0.65.x has no ESZ job. A PR targeting it or a tag on it can still trigger verification if that ref has the workflow. The renderer cannot limit those events by ancestral branch.

Each successful run identifies its tested commit and runnable image digest. The owner's empty-prefix `semver-tag` rule adds a version only for an annotated tag that is the verified subject of the run and resolves to that commit (`ci/esz/check.py:321-391`). **None of the 194 observed tags would bind.** Even 0.65.7 is lightweight. The alpha spelling 1.0a49 also lacks a complete SemVer version. An annotated `1.0.0-alpha.50` would qualify, as would a complete version with build metadata. A leading `v` would not qualify.

**Worked example** — These are illustrative operator commands only. They were not run. Assume an approved PR 123 and an unused future version 1.0.0.

1. `git switch -c example-check main`, then after committing a change, `git push -u origin example-check` and `gh pr create --base main --head example-check --fill`. The PR job reports the checked-out PR revision and its image digest, with no version or publication.
2. `gh pr merge 123 --merge`, then `git switch main` and `git pull --ff-only origin main`. The main job reports the merged revision and its own digest with no bound version.
3. At that verified merge, `git tag -a 1.0.0 -m "Release 1.0.0"` and `git push origin 1.0.0`. The tag job reports the same revision, the digest built in that run and version 1.0.0. A tag push does not instruct ESZ to publish. Digests may vary between rebuilds.

Alternatives include revision-only identity, which loses the owner's requested version binding, and adding a maintenance line, which adds runs outside the requested scope. Future annotated SemVer tags can opt in without rewriting history. Whether the project adopts them and whether Git confirms the expected trigger ref remain open operational questions.

Next action: Check the independent evidence required for each selection.

## Tests and code quality

Use Python 3.14 with venv, pip supporting `--group` and SQLite extension loading, Git for identity, Docker for the registry, builder and probe, plus GCC and `libsqlite3-dev` for `sqlite3ext.h`. The workflow installs Python, assumes Git and Docker are on the runner and **does not install GCC or SQLite development headers**. Both appear in the renderer's gap report. No external database, Node, uv or Just installation is needed for this path.

First, `prepare` in `ci/verify:11` follows `.github/workflows/test.yml:37-43` in a fresh, run-local environment. pip installs the project so its pytest entry point and subprocess imports work. The freeze output stays in `ci-out/steps/prepare/log.txt`.

```sh
python3 -c "import sys; sys.exit(sys.version_info[:2] != (3, 14))" && python3 -m venv ci-out/.venv && . ci-out/.venv/bin/activate && (cd tests && gcc ext.c -fPIC -shared -o ext.so) && python -m pip install . --group dev && python -m pip freeze && touch ci-out/.prepared
```

The helper recreates `ci-out/` at the start (`ci/esz/lib.sh:10-20`). Only successful setup writes the marker. Both pytest processes require that marker and a nonempty extension. This makes setup failure decisive even though the helper continues collecting evidence. Each shell activates its own view of the same environment.

| Check and kind | Mode and source | Producer and exact command | Inherited work and evidence |
| --- | --- | --- | --- |
| not-serial, test | Mandatory, owner | `test-not-serial`, `ci/verify:12` — `test -f ci-out/.prepared && test -s tests/ext.so && . ci-out/.venv/bin/activate && python -m pytest -n auto -m "not serial" --junitxml=ci-out/reports/not-serial.xml` | Test workflow lines 47–55, pytest settings and plugin above, xdist auto workers. Scope `not-serial` owns `ci-out/reports/not-serial.xml`. |
| serial, test | Mandatory, owner | `test-serial`, `ci/verify:13` — `test -f ci-out/.prepared && test -s tests/ext.so && . ci-out/.venv/bin/activate && python -m pytest -m "serial" --junitxml=ci-out/reports/serial.xml` | Same pytest configuration and plugin, one process without xdist workers. Scope `serial` owns `ci-out/reports/serial.xml`. |
| Ruff, analysis | Advisory, owner | `ruff`, `ci/verify:14` — `. ci-out/.venv/bin/activate && ruff check datasette tests` | Test workflow lines 69–70 and `ruff.toml:1-11`. Exit status and `ci-out/steps/ruff/log.txt`, no required file report. |

Each selection gets its own check, process, exit status and JUnit XML file. Neither invocation narrows the paths, enables retries or reuses cached results. A failed first selection leaves the second free to run. Missing, stale, shared, overwritten, malformed, empty, all-skipped or flaky evidence cannot pass (`ci/esz/check.py:683-746,1240-1259`). Individual skips remain visible. There is no shared check producer. Installing the full dev group includes excluded tools but invokes none of their checks. A Ruff finding cannot stop the image build. Only a run will show the actual counts, skips and XML compatibility.

Next action: Build once and probe the resolved manifest.

## Containerisation

### datasette

**Keep the root Dockerfile for releases and add `ci/Dockerfile` for verification.** The current builder uses a floating Python 3.11 slim Bookworm tag, installs SpatiaLite and downloads a version archive in a single stage with no user switch (`Dockerfile:1-18`). It clears caches but combines a release install with the runtime. Its bare CLI defaults to loopback (`datasette/cli.py:127,365-380`). Using that builder would require a tag even for a PR. Replacing it would risk publishing a different version from the one requested by `push_docker_tag.yml:21-28` and `publish.yml:97-105`.

After Ruff, `esz_registry` creates a disposable registry. The exact build step is `docker build --tag "$ESZ_REGISTRY/datasette:$ESZ_TAG" --file ci/Dockerfile .`. The file selector keeps the release path intact. Docker leaves a local image, then `esz_image_push datasette`, `esz_image_digest datasette` and `esz_smoke datasette` push locally, resolve the daemon's runnable manifest and pull it by digest (`ci/verify:16-20`, `ci/esz/check.py:1106-1171`).

| Aspect | Assessment of the proposed image |
| --- | --- |
| Base | `ci/Dockerfile:2-4,13` reuses the same digest-pinned official Python 3.14 slim image in both stages. The [Docker Official Images index](https://raw.githubusercontent.com/docker-library/repo-info/master/repos/python/remote/3.14-slim.md) lists the multi-platform digest `sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76`. The [maintained slim recipe](https://github.com/docker-library/python/blob/master/3.14/slim-trixie/Dockerfile) includes SQLite support. The pin needs deliberate updates. |
| Layers and size | `ci/Dockerfile:5-14` reads runtime dependencies from `pyproject.toml:25-43` into a separate cached layer, then installs the checkout with `--no-deps`. Only the installed prefix reaches the final base. Python, libraries and bundled assets should dominate. No dev group, compiler addition, build tree, pip cache or optional SpatiaLite layer. pip and setuptools are declared runtime requirements. Size and speed improvements are **unverified**. |
| User and writes | `ci/Dockerfile:15-19` runs as 10001:10001 in /app, with temporary home under /tmp, bytecode writes disabled and no persistent database. No need to write package files. |
| Context | Old `.dockerignore:1-13` omitted Git, dot-env files and CI output from its exclusions. Proposed `.dockerignore:1-18` admits only packaging inputs, Python modules, templates and static assets. Git metadata, local keys, databases, virtual environments, tests and reports stay out. The existing release Dockerfile copies no context files. Review the allowlist when adding package directories or asset types. |

The default command is `datasette serve --host 0.0.0.0 --port 8001`. Binding all interfaces lets Docker forward the probe. No arguments name a database, no peers or supplied secrets are needed, and Datasette creates an in-memory database and transient secret (`datasette/app.py:508,554-557`). Allow **30 seconds** for startup and polling after container launch, enough margin for a small in-memory server without a prolonged wait on a bad command.

Require **HTTP GET / on port 8001, status 200 and literal body text `Recently visited`**. The heading in `datasette/templates/index.html:36-42` is part of the rendered page, even while hidden. Only the record supplies the expectation at runtime. The probe exercises startup, routing and template packaging. It establishes neither browser behavior nor database persistence. A run must confirm wheel availability, packaged assets, write permissions and timing.

Next action: Inventory this same manifest after the probe.

## Security evidence

The owner selected an **advisory final-image SBOM**. Use digest-pinned Syft from the ESZ security reference, writing SPDX 2 JSON to `ci-out/reports/datasette.spdx.json`. This format lets the checker match one image subject. The `sbom-datasette` step follows smoke and shares the disposable registry's network namespace. The HTTP setting is for its local registry connection.

```sh
docker run --rm --network "container:$ESZ_REGISTRY_CONTAINER" --env SYFT_REGISTRY_INSECURE_USE_HTTP=true --env SYFT_CHECK_FOR_APP_UPDATE=false anchore/syft@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 scan "registry:localhost:5000/datasette@$ESZ_IMAGE_DIGEST" --quiet --output spdx-json > ci-out/reports/datasette.spdx.json
```

The runnable digest is the subject, excluding the build stage. The first run must confirm Syft can read that digest and produce usable metadata. Failure or missing evidence stays advisory. The image vulnerability scan is **off**, with no step or database download. The owner's reason is “We do not want a scan in this pipeline.” No secret scan is added. A package inventory provides no vulnerability clearance.

ESZ needs no supplied secret, registry login or release token. Checkout has read permission and disables persisted credentials. The only image push goes to the run's disposable registry. GitHub retains run evidence separately. There is no ESZ release job, signature, build-service provenance attestation or production-readiness claim. Existing publication workflows remain independent.

Next action: Review the exact files and gaps before accepting.

## The change

| Staged path | Purpose |
| --- | --- |
| `.esz/project.json` | Store the choices, prerequisites, commands, evidence rules, exclusions and fixed probe. |
| `ci/verify` (0755) | Run the six producers in order and call the registry, image and verdict helpers. |
| `ci/Dockerfile` | Install the local application in the Python 3.14 runtime. |
| `.dockerignore` | Replace the root context exclusions with a package allowlist. This is the only existing file changed. |
| `.github/workflows/esz-ci.yml` | Render the Actions trigger, call the body, show the card and retain `ci-out/`. |
| `ci/esz/lib.sh` | Run and observe each step, handle registry operations and finish on exit. |
| `ci/esz/check.py` | Validate the record, evaluate evidence, manage the baseline and write `ci-out/result.json` and `ci-out/CARD.md`. |
| `ci/esz/project.schema.json` | Define valid project choices. |
| `ci/esz/accepted.schema.json` | Define baseline paths and hashes. |
| `ci/esz/result.schema.json` | Define the machine-readable result. |
| `ci/esz/github-actions.yml.tmpl` | Keep the workflow template for repeatable rendering. |
| `ci/esz/trigger.py` | Render or check the workflow from the record. |

All seven helper files are unchanged ESZ 0.1.2 assets. The body requires no model, ESZ installation or remote ESZ service. The staged record passed `python3 -I ci/esz/check.py validate` and the renderer's `--check` comparison.

## Gaps

- The generator reports `gcc` and `libsqlite3-dev` as unprovided. A missing compiler, header, compatible pip or loadable SQLite support can block the checks. The host needs usable local sockets, Docker and access to public packages and container images. The Actions job has a 60-minute limit.
- Use a fresh checkout. ESZ reports initial dirtiness and checks that HEAD stays fixed. It cannot prove the absence of local changes to the build context or changes made by build scripts. Baseline drift is disclosed, not a blocking test. Dependency ranges can resolve differently between the host and image. The installed package and the HTTP response are unverified until a trial.
- Existing tags will yield revision and digest only. The broad PR and tag triggers described above remain. Excluded platforms, release activities and checks remain the responsibility of the existing workflows.
- No trial was made. A requested trial after acceptance needs a disposable checkout of an accepted commit and an account without access to registry credentials, release tokens or keys. The build runs with that account's permissions.

## To accept

A yes authorizes copying exactly the 12 files above from `OUT/tree` to matching paths under `REPO`, preserving executable mode on `ci/verify`. The only overwrite is the reviewed `.dockerignore` change. Then, from the repository root, write `.esz/accepted.json` with this command.

```sh
python3 -I ci/esz/check.py accept \
  --input pyproject.toml --input setup.cfg --input MANIFEST.in \
  --input README.md --input LICENSE --input datasette/version.py \
  --input pytest.ini --input ruff.toml --input tests/ext.c \
  --input tests/conftest.py --input datasette/_pytest_plugin.py \
  --input .github/workflows/test.yml --input Dockerfile \
  --input datasette/cli.py --input datasette/app.py \
  --input datasette/templates/index.html \
  --generated ci/Dockerfile --generated .dockerignore
```

This tracks packaging metadata, test preparation and configuration, the reference Test workflow, the release builder kept alongside CI and the startup and page inputs used to justify the probe. Hashing the template does not derive or change the expected literal. The checker automatically includes the project record, body, rendered workflow and seven helpers. The baseline is created only on acceptance. The proposal, choices and patch remain outside the repository. No commit, push, trial or publication is authorized by this acceptance.
