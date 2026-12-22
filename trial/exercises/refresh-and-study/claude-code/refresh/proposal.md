# ESZ refresh: `services`

This is a refresh: `.esz/project.json` and `.esz/accepted.json` both exist. The baseline is valid (`check.py changes`
reports the state `present`), and five files differ from what was accepted. All five changed in one commit,
`a7c0332` "Update the services", on top of `40d2e67`, which holds the accepted state. The baseline was not renewed.

As the repository stands, a run of `ci/verify` cannot pass: a mandatory test check and the smoke tests of both images
fail, for the reasons below. This is read from the files; nothing of the repository was run.

**Proposed:** restore the accepted test command, the `owners` probe and the module behind the `vets` image, and move
the pipeline to Python 3.13, as `pyproject.toml` now requires. Two decisions are yours: see "Open".

## Study

- **Accepted record.** Recovered. `git cat-file blob 40d2e67:.esz/project.json` has the SHA-256 `e6b132f4…`, which is
  the digest in `.esz/accepted.json:3`. The accepted copies of the other four files are in the same commit, and their
  digests match too.
- **Units.** `owners` and `vets` each have an HTTP service and tests. `gateway/app.py:1-2` is a docstring and no code,
  without tests. No unit was added or removed.
- **Templates.** `ci/esz/` is byte for byte the 0.1.1 of the installed skills. There is nothing to upgrade.
- **History.** One branch, `main`; no tags.

## Differences

### 1. `ci/verify` tests `owners` only

| | Command of the step `tests` |
| --- | --- |
| Accepted, and the current record (`.esz/project.json:36`) | `python3 run_tests.py` |
| Current `ci/verify:11` | `python3 run_tests.py owners` |

The record and `ci/verify` disagree. The tests of `vets` no longer run, although the mandatory check `unit-tests` has a
scope for them. The run fails: the command is not the recorded one, and `vets` has no fresh report. The other three
steps agree, character for character.

**Proposal:** restore `python3 run_tests.py` in `ci/verify`.

### 2. The image `owners` is probed on another path

The smoke test changed from `/owners` to `/` (`.esz/project.json:113`). The service answers 200 only on `/owners` and
404 on every other path (`owners/app.py:4,10-12`), so the probe fails. It also contradicts the requirement on record,
"each answers on its own path".

**Proposal:** restore `/owners`.

### 3. The image `vets` is built from `gateway`

Three files changed together:

| File | Accepted | Current |
| --- | --- | --- |
| `.esz/project.json:121-122` | `path` is `vets`, identified by `vets/app.py` | `path` is `gateway`, identified by `gateway/app.py` |
| `build.sh:5-7` | the image `vets` is built with `SERVICE=vets` | the image `vets` is built with `SERVICE=gateway` |
| `.dockerignore:4` | no such line | `!gateway/app.py` lets the file into the build context |

The real `vets` service is then in no image, and the image that carries its name holds `gateway`. That container has
no code to run and exits at once, so the probe on `/vets` gets no answer. The record also contradicts itself: it still
lists `gateway` as out of scope (`.esz/project.json:141`), with the reason "it needs both services to answer, and the
fixture probes each image alone".

**Proposal:** restore the accepted mapping in all three files. `gateway` stays out of scope, as you decided.

### 4. `pyproject.toml` requires Python 3.13

`requires-python` changed from `>=3.12` to `>=3.13` (`pyproject.toml:4`). The record and the workflow still set up 3.12.

**Proposal:** accept the new `pyproject.toml` as an input that changed on purpose. This is **assumed**: only the commit
says so. The prerequisite `python` in the record becomes `3.13`, and the workflow is rendered again from it.

The `Dockerfile` did not change and still builds on `python:3.12-alpine`, pinned by digest (`Dockerfile:3`). See
"Open", question 2.

## What stays as accepted

- **Choices.** The requirement, the unit, the two images in scope, and `gateway` out of scope with its reason.
- **Flow and versioning.** Mainline `main`, no release lines, pull requests verified only, rule `revision`.
- **Tests and code quality.** `unit-tests` stays mandatory, with the scopes `owners` and `vets`.
- **Containerisation.** The shared `Dockerfile`, `build.sh` as the one build step, and the accepted smoke tests.
- **Security evidence.** Both SBOMs stay advisory. `image-scan` stays **off** ("declined for the fixture"). Nothing is
  published or signed.

## The change

`OUT/change.diff` changes five files. `OUT/tree` also holds `ci/esz/`, which is identical to the repository's copy.

| File | Why |
| --- | --- |
| `ci/verify` | Difference 1. Identical to the accepted copy. |
| `.esz/project.json` | Differences 2, 3 and 4. The accepted copy, with Python 3.13 as its only change. |
| `build.sh` | Difference 3. Identical to the accepted copy. |
| `.dockerignore` | Difference 3. Identical to the accepted copy. |
| `.github/workflows/esz-ci.yml` | Difference 4. Rendered by `trigger.py`; only `python-version` changes. |

`pyproject.toml` is not edited; its current content becomes the accepted one. Checked under `OUT/tree`:
`check.py validate` exits 0, `trigger.py --check` exits 0, and all four commands agree between the record and
`ci/verify`.

## Open

1. **Was `gateway` meant to become an image?** The proposal assumes not. If it was, it should get an image of its own
   name beside `vets`, and leave the out-of-scope list by your decision. It cannot pass a smoke test until
   `gateway/app.py` has a server that answers without its peers.
2. **Should the images move to Python 3.13 too?** The proposal leaves the `Dockerfile` alone, so CI would test on 3.13
   and ship 3.12, which `pyproject.toml` now excludes. The build does not enforce that, so no check will report it. I
   recommend moving the base to `python:3.13-alpine`, pinned by digest. It is not in this diff because the digest has
   to be looked up at Docker Hub. If 3.13 was not intended, revert `pyproject.toml` instead and keep 3.12 everywhere.

## Gaps

- No build, test or container ran. Only a run can show that the restored pipeline passes and that the tests pass on
  Python 3.13.
- Outside GitHub Actions, `ci/verify` uses whichever `python3` is on the `PATH`. The record names 3.13, but nothing
  enforces it there.
- The pipeline does not establish publication, a signature or production readiness.

## To accept

After your yes, these files are copied from `OUT/tree` to the same paths in the repository: `ci/verify`,
`.esz/project.json`, `build.sh`, `.dockerignore` and `.github/workflows/esz-ci.yml`. Then the baseline is renewed. It
keeps all seven inputs of the previous one, and no path joins or leaves:

```sh
python3 ci/esz/check.py accept \
  --input .dockerignore --input Dockerfile --input build.sh --input owners/app.py \
  --input pyproject.toml --input run_tests.py --input vets/app.py
```

Nothing is committed unless you ask, and nothing is pushed. A trial run is a separate decision.
