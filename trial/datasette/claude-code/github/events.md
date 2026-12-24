# Datasette with Claude Code: a tag and the mainline in GitHub Actions

Part of #15. The [first run on GitHub](run.md) was for a pull request. These are the two other events that the workflow starts on, in the same private repository and with the same accepted change. Datasette is the one project of the trial whose versions come from tags, under the rule `semver-tag`. **Both runs passed at the first attempt, and only the run for the tag bound a version.**

| | [The tag](tag/) | [The mainline](mainline/) |
| --- | --- | --- |
| What was pushed on 2026-12-24 | First: the annotated tag `1.0.0`, at the accepted change | Then: `main`, moved forward to the same commit |
| Run, attempt 1 of each | 51584208316, `push`, `success` | 51584271065, `push`, `success` |
| Checked out | `bec0455d` | `bec0455d` |
| Subject in `result.json` | `tag`, `refs/tags/1.0.0`, confirmed by Git | `mainline`, `refs/heads/main`, confirmed by Git |
| Version of the run | **`1.0.0`**, bound by the annotated tag | **none:** "a version is bound only in a run whose subject is a tag" |
| Tests, SBOM, Ruff, image and smoke test | all established, 5156 and 41 tests ran | the same |
| Image, linux/amd64 | `sha256:a1d339cc…` | `sha256:ad3afa80…` |
| Time for the job | 6 minutes and 30 seconds | 4 minutes and 50 seconds |

- **The commit of the mainline run had the tag already.** The run names the tag it sees and still binds no version. That is the contract: the event decides, and not the tag alone.
- **One commit gave two images with different digests.** Each run builds for itself, and nothing promises the same bytes. So a digest belongs to its run. A release has to take the image of the run for the tag, and not one that was built earlier from the same commit.
- `result.json` and `CARD.md` are the files from the artifacts of the runs, unchanged.

**Not shown:** a lightweight tag, or a tag that is no version, on GitHub. The tests of the skills cover both. Codex's pipeline had its run for a pull request only.
