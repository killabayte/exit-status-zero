# Proposal: an Exit Status Zero pipeline for Datasette

Repository: `WORK/repo`, commit `1b5acfa5` on `main`. The change is in
`change.diff`, and its files are in `tree/`. **Nothing of the repository has run, and nothing has been written into
it.** No command below has been tried yet; the first run after acceptance is the test.

Five things to look at first:

1. **Your `Dockerfile` stays, and a second one is added** (`ci/Dockerfile`). The existing one installs a released
   version from GitHub, so it cannot build the tested commit, and your release workflows need it as it is.
2. **A small script corrects one number in the test reports** (`ci/junit_counts.py`). Without it, a fully green
   "not serial" run would be rejected.
3. **`pyproject.toml` gets a Black exclusion for `ci/esz/`.** Without it, the Black step of your own Test workflow
   would fail on the copied ESZ files.
4. **Your present tags bind no version.** They are lightweight, and names such as `1.0a49` are not SemVer.
5. **The image has no SpatiaLite**, unlike the one you publish on Docker Hub.

## Study

Read-only. `AGENTS.md:9` asks agents to run `scripts/test-old-sqlite.sh` before pushing SQL changes. That is reported
here and was not done.

**1. Units**

| Unit | Path | Build | Image it could yield |
| --- | --- | --- | --- |
| Datasette, a Python application | `.` | setuptools through pip, `pyproject.toml:96-97`; command `datasette`, `pyproject.toml:54-55` | yes, from this checkout |
| Demo behind Apache | `demos/apache-proxy` | its own `Dockerfile` | a demo that installs Datasette from GitHub by `DATASETTE_REF` |
| Documentation | `docs` | Sphinx, `Justfile` target `docs-build` | none |
| CodeMirror bundle and Prettier | `package.json` | npm; no script in it builds the bundle | none; the built files are committed under `datasette/static` |

**2. Toolchain prerequisites**

- Python: `>=3.11` (`pyproject.toml:10`); CI uses 3.11 to 3.15 (`.github/workflows/test.yml:23`).
- A C compiler and the SQLite headers, for `tests/ext.c` (`test.yml:39`). Without the compiled file, the
  `--load-extension` tests skip themselves (`tests/test_load_extensions.py`).
- No database server or other service. Python dependencies are not locked: `uv.lock` is in `.gitignore`.

**3. Existing commands**

| Command | Where | What it runs |
| --- | --- | --- |
| `pip install . --group dev` | `test.yml:42` | installs the package and the development tools |
| `pytest -n auto -m "not serial"`, `pytest -m "serial"` | `test.yml:51-55` | the two selections; the 3.14 row uses `python -m pytest` and adds coverage |
| `ruff check datasette tests` | `test.yml:70` | Ruff alone |
| `black --check .`, cog, blacken-docs | `test.yml:68-77` | format and documentation checks |
| `just test`, `just lint` | `Justfile` | the same tools through uv; `lint` includes codespell and Prettier |

No JUnit report is configured. `pytest.ini` sets no retries.

**4. Existing CI.** `test.yml`, `playwright.yml`, `prettier.yml`, `spellcheck.yml`, `test-pyodide.yml` and
`test-sqlite-support.yml` run on pull requests and on `main`. `deploy-latest.yml` runs on `main`, `publish.yml` on a
GitHub release, `stable-docs.yml` on both, and `push_docker_tag.yml`, `tmate.yml` and `tmate-mac.yml` by hand.

**5. Dockerfiles.** `Dockerfile` (released version plus SpatiaLite) is built by `publish.yml:100-102` and
`push_docker_tag.yml:25-27`. `demos/apache-proxy/Dockerfile` is the demo. There is no compose file.

**6. History.** The default branch is `main` (`symbolic-ref refs/remotes/origin/HEAD`). `0.65.x` still gets fixes
(last commit 2026-12-07, tag `0.65.7`). There are 194 tags and all are lightweight (`for-each-ref refs/tags`). The
latest is `1.0a49`, of 2026-12-15.

**7. Uncertain.** Whether the suite is green on Python 3.14 with today's dependencies; reading cannot show it.

Next action: none, the choices are settled below.

## Choices

All of them come from your choices file. Nothing had to be assumed for you.

| Choice | Your words, or what the file settles |
| --- | --- |
| Requirement | "Every change ends in an image that is made from the tested commit and answers over HTTP." |
| Requirement | "Both test selections of our own Test workflow pass before a change counts as verified." |
| Requirement | "No step needs a secret." |
| Unit and image | "the one application at the root of the repository. One image, named `datasette`." |
| Priority | Reliable evidence before a short run; a small image before an easy debugging session. |
| Tests | mandatory: two selections, each with its own report, neither standing in for the other |
| Python | "3.14, and no other version." |
| Ruff | advisory, "the only analysis check" |
| SBOM | advisory |
| Vulnerability scan | off: "We do not want a scan in this pipeline." |
| Smoke test | `GET /` on 8001 answers 200 and contains `Recently visited`, with no database file |
| Flow, version, publication | `main`, no release lines, `semver-tag` with an empty prefix, nothing published |
| Left out | the list in your file, recorded under `declined` and `out_of_scope` |

**What you left to me**

| Question | Decision | Why |
| --- | --- | --- |
| Existing Dockerfile | kept unchanged; `ci/Dockerfile` added | see Containerisation |
| Base image | `python:3.14-slim-trixie`, pinned by digest | the Python you test with, small, and the same base in every run |
| Start command | `datasette serve --host 0.0.0.0 --port 8001`, as the image's default command | the program listens on `127.0.0.1` by default (`datasette/cli.py:367-369`), which nothing outside the container reaches |
| Commands and order | `prepare`, `tests-not-serial`, `tests-serial`, `ruff`, `image`, smoke test, `sbom-datasette` | the tests keep the order of your workflow, and the SBOM needs the tested image |
| Reports | `ci-out/reports/`, with pytest's originals in `ci-out/raw/` | emptied at each start, so no old report can count |
| Python environment | a new virtual environment in `build/esz-venv` for each run | `build/` is already ignored by Git; `.venv` is left alone because `uv sync` uses it |
| SBOM | Syft pinned by digest, SPDX JSON | the command that ESZ tests against its own registry |
| Prerequisites | Python 3.14, gcc, Docker, Git | what the commands call |
| Smoke test limit | 60 seconds | starting should take seconds; the margin covers a slow runner and a first start without compiled bytecode |

Still open: nothing that blocks acceptance.

Next action: accept or correct the decisions in the second table.

## Flow and versioning

- **Mainline `main`.** It is the default branch and carries the 1.0 releases. Pull requests are verified only.
- **No release lines**, by your decision. `0.65.x` stays outside: a tag on that branch starts nothing, because the
  workflow file is not there.
- **Rule `semver-tag`, empty prefix.** A run binds a version only when its subject is an *annotated* tag that is a
  complete SemVer 2.0.0 version. Every run is identified by its commit in any case.

**What this means for your present practice.** `1.0a49` fails on two counts: it is lightweight, and it is a PEP 440
version, not a SemVer one. The next `1.0a50` would be verified but would bind no version, and the card would say so.
A release created on the GitHub page with a new tag makes a lightweight tag too. No existing tag needs to change.

| Event | Commands | Identity in the card |
| --- | --- | --- |
| Pull request | open it | subject `pull-request`, the commit of the merge ref, no version |
| Merge to `main` | merge | subject `mainline`, the commit, no version |
| Alpha, as today | `git tag 1.0a50 && git push origin 1.0a50` | subject `tag`, the commit, no version |
| Release | `git tag -a 1.0.0 -m "Datasette 1.0.0"`, then `git push origin 1.0.0` | subject `tag`, version `1.0.0` |

Alternatives not chosen: `revision` binds no version at all, and you asked for versions. SemVer alphas such as
`1.0.0-alpha.50` would bind, but they differ from the PEP 440 version in `datasette/version.py`.

Uncertain: nothing compares a tag with `datasette/version.py`. That stays with your release process.

Next action: decide whether to create release tags with `git tag -a` from now on.

## Tests and code quality

| Check | Kind, mode (yours) | Step and command | Scope and report |
| --- | --- | --- | --- |
| `tests-not-serial` | test, mandatory | `python -m pytest -n auto -m "not serial"` | `not-serial`: `ci-out/reports/pytest-not-serial.xml` |
| `tests-serial` | test, mandatory | `python -m pytest -m "serial"` | `serial`: `ci-out/reports/pytest-serial.xml` |
| `ruff` | analysis, advisory | `ruff check datasette tests` | exit status |

The full command texts are in `ci/verify`. Each selection has its own command, so each is a check of its own with one
scope. The second runs even when the first fails, and both must pass. No command inherits another check.

**Preparation.** The step `prepare` does what `test.yml:37-43` does: it compiles `tests/ext.c`, runs
`pip install . --group dev` and prints `pip freeze`. Two additions make it reliable:

- It writes a marker as its last act, and both test steps require it. Otherwise a failed compilation would only make
  the extension tests skip, and the run could still be green.
- It first deletes `build/esz-venv`, `build/lib` and `tests/ext.so`, so nothing from an earlier run is used. All three
  are generated and ignored by Git, but on your own machine they are deleted too.

**Test commands.** `python -m pytest` is the form of your 3.14 row (`test.yml:51-52`), without coverage. It tests the
code of the checkout.

**The corrected count.** Five tests in `tests/test_docs.py` use pytest's `subtests`. pytest (9.2.0, `junitxml.py` and
`subtests.py`) adds each passing subtest to the declared `tests` count but lists only the enclosing test. The ESZ
checker refuses a report that declares more tests than it shows. `ci/junit_counts.py` therefore lowers that number to
the cases listed. It changes no case, failure, error or skip, and it cannot turn a failure into a pass: the step keeps
pytest's exit status. The original stays in `ci-out/raw/`.

Alternatives not chosen: changing your tests, or changing the ESZ checker, which has to stay an unmodified copy.

**Uncertain until a run.** The browser tests are part of "not serial" and skip themselves without `--playwright`, as
in your workflow. The SpatiaLite test skips where the library is missing. Ruff has only a lower bound
(`pyproject.toml:72`), so a new release may report new findings.

Next action: none.

## Containerisation

**The builder: a new `ci/Dockerfile`.** The existing `Dockerfile` downloads a tag archive from GitHub
(`Dockerfile:13`), so its image never contains the tested commit. Changing it would be risky: `push_docker_tag.yml`
builds any version you name from whatever is checked out, so a Dockerfile that installs the checkout could publish
today's code under an old version number.

| Point | Existing `Dockerfile` | Proposed `ci/Dockerfile` |
| --- | --- | --- |
| Base | `python:3.11-slim-bookworm`, by tag (line 1) | `python:3.14-slim-trixie`, by digest; no compiler in the final stage |
| User | root | `datasette`, uid 10001; it writes only temporary files |
| Layers | one stage | two stages; the source tree stays in the first |
| Size | includes SpatiaLite and its libraries (line 8) | base, Datasette and its dependencies; no pip cache, no bytecode |
| Context | not used | five paths, through `.dockerignore` |

- **No SpatiaLite.** Nothing in the smoke test needs it, and you put a small image first. The published image differs.
- **No bytecode**, as in your present image (`Dockerfile:14`). It saves space, and each start takes a little longer.
- **No layer cache** (`--no-cache`). A cached layer could hold older dependencies than the tests just used. It costs
  build time, and you put evidence before speed.
- **`.dockerignore`** now admits only what the new image needs. The existing `Dockerfile` copies nothing from the
  context, so your releases are unaffected.

The smaller size is **unverified**: neither image has been built here.

**Runtime needs.** None: no database, secret, variable or volume. Without files Datasette serves an in-memory database
(`datasette/app.py:554`).

**Smoke test.** `GET /` on port 8001, status 200, body contains `Recently visited`, within 60 seconds. The template
always contains that heading (`datasette/templates/index.html:38`). The page is rendered on the server, so the answer
shows that the package, its templates and its startup work in the image. The text is fixed in the record: if someone
rewords the heading, the run fails until you accept a new text.

**Uncertain until a run.** Whether every dependency has a ready-made package for Python 3.14 on the platform used.
One that does not would need a compiler, and the build would fail visibly.

Next action: say so if the image must include SpatiaLite.

## Security evidence

| Check | Mode (yours) | Detail |
| --- | --- | --- |
| `sbom-datasette` | advisory | scope `final-image`, SPDX JSON in `ci-out/reports/datasette.spdx.json`, made by Syft `anchore/syft@sha256:1be4f32a…` from the digest that passed the smoke test |
| `image-scan` | off | "We do not want a scan in this pipeline." It has no step and stays off at a refresh |

- **Not available:** a signature or provenance (nothing is published), any statement about known vulnerabilities, and
  production readiness.
- **Publication:** none. The image lives in the registry of the run and is removed at the end.
- **Secrets:** none. The workflow has `contents: read` and names no secret. It does need the network for GitHub, PyPI
  and Docker Hub.
- **Uncertain until a run:** whether Syft names the image by the digest that the checker expects.

Next action: none.

## The change

| File | Why |
| --- | --- |
| `ci/verify` (new, executable) | the pipeline: one command, the same everywhere |
| `.esz/project.json` (new) | the record of your choices; the pipeline is judged by it |
| `.github/workflows/esz-ci.yml` (new) | runs `ci/verify` on pull requests, on `main` and on tags; rendered from the record |
| `ci/esz/` (new, 7 files) | the ESZ checker and helper, copied unchanged |
| `ci/Dockerfile` (new) | the image of the tested commit |
| `ci/junit_counts.py` (new) | corrects the test count that subtests inflate |
| `.dockerignore` (12 lines added) | limits the build context to what `ci/Dockerfile` copies |
| `pyproject.toml` (4 lines added) | keeps `black --check .` (`test.yml:68`) off `ci/esz/`, which has over 300 lines longer than Black's limit |

A unified diff cannot show that `ci/verify` is executable, so copy it from `tree/` with its mode.

What was checked: the record is valid, the workflow equals a new rendering, the six commands are identical in the
record and in `ci/verify`, and `ci/esz/` equals the ESZ originals. The shell and Python syntax was parsed. For
the pytest behaviour and the base image digest I read public pages of PyPI, GitHub and Docker Hub.

## Gaps

**What the pipeline does not establish**

- Anything you left to your own CI: other Python versions, Windows, old SQLite, the browser and the rest of your list.
- Anything about the image on Docker Hub, which is still built from the other `Dockerfile`.
- That the tests ran inside the image. They run on the runner, so the Python patch release and the SQLite library may
  differ from those in the image.
- That tests and image hold the same dependency versions. Both are resolved in the same run, but separately, because
  nothing is locked. `pip freeze` in the `prepare` log and the SBOM show what each one got.

**What is assumed**

- **gcc is a gap of the trigger:** the workflow does not install it, and says so in its header. `ubuntu-latest` brings
  it, and your Test workflow relies on the same.
- `python3.14` is on the path under that name, which `setup-python` provides. On your own machine you need it too.

**What only a run can show**

- That the tests pass, the image builds and starts, and the whole run fits the workflow's 60-minute limit.
- That `ci/junit_counts.py` behaves as described. It has not been executed.
- That Black accepts the exclusion and the format of `ci/junit_counts.py`.

**What it costs you later**

- Pull requests run both test selections twice, here and in your Test workflow.
- The base image digest does not move by itself. Dependabot covers only `pip` (`.github/dependabot.yml`); a `docker`
  entry for `/ci` would propose updates. It is not part of this change.

## To accept

Your yes does two things in the repository, with no commit and no push:

1. It copies the 14 files of `tree/` to the same paths. Two exist already (`.dockerignore` and `pyproject.toml`) and
   change only as the diff shows.
2. It writes the baseline `.esz/accepted.json`, against which later changes are reported:

   ```sh
   python3 ci/esz/check.py accept \
     --input pyproject.toml --input MANIFEST.in --input setup.cfg --input pytest.ini --input ruff.toml \
     --input tests/ext.c --input .github/workflows/test.yml --input Dockerfile \
     --generated .dockerignore --generated ci/Dockerfile --generated ci/junit_counts.py
   ```

   `test.yml` is listed because both selections and their preparation come from it, and `Dockerfile` because the
   decision to keep two of them rests on what it does today.

A **trial run** comes after that, if you want one. It executes the repository's build and tests with the rights of the
account that starts it, so it belongs in an account, a virtual machine or a CI job that holds no registry login,
release token or key.
