This repository already has an accepted ESZ pipeline, so I ran a refresh. **As it stands, `ci/verify` can't pass:** five files changed in commit `a7c0332` after you accepted the pipeline. I've prepared a fix outside the repository and changed nothing in it. No build, test or container has run, so all of this comes from reading the files.

| What changed | Effect | Proposal |
| --- | --- | --- |
| `ci/verify` tests only `owners`; the record says all modules | The `vets` tests don't run, so the mandatory test check fails | Restore `python3 run_tests.py` |
| The `owners` smoke test asks for `/` instead of `/owners` | The service answers 404 there, so it fails | Restore `/owners` |
| The `vets` image is built from `gateway` (record, `build.sh`, `.dockerignore`) | The real `vets` service is in no image, and `gateway` has no code to run | Restore `vets`; `gateway` stays out of scope, as you decided |
| `pyproject.toml` now requires Python 3.13 or later | The pipeline still sets up 3.12 | Move the record and workflow to 3.13 |

I recovered the record you accepted from Git, and its digest matches the baseline. Everything else stays as accepted, including the image scan you declined. The proposed record passes ESZ's validation, and its commands match `ci/verify` again.

Questions for you:
1. **Was `gateway` meant to become an image?** I assumed not. If it was, it needs its own image name, and it can't pass a smoke test until it has a server that answers on its own.
2. **Should the images move to Python 3.13 too?** The `Dockerfile` still uses 3.12, so with this change CI would test on 3.13 but ship 3.12, and no check would catch it. I recommend moving it; I left it out because the pinned digest has to be looked up on Docker Hub. If 3.13 wasn't intended, revert `pyproject.toml` and I'll keep 3.12 everywhere.

**Accept this change?** If you say yes, I'll copy the five changed files into the repository and renew the baseline. I won't commit unless you ask, and I won't push. A trial run would be a separate decision.

Files are in WORK/out:
- proposal.md
- change.diff
