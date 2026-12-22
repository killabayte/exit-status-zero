---
name: esz-security
description: Propose the security evidence of an Exit Status Zero CI pipeline - a software bill of materials (SBOM) for each Docker image and its scope, vulnerability or secret scans, what evidence cannot be had, and the limits on publication - each as a check the owner can make mandatory, advisory or switch off. Use after esz-image, or when asked about SBOMs, image scanning or supply-chain evidence in CI.
metadata:
  esz-fills: checks security
  version: 0.1.1
---

# ESZ security

You propose the security evidence of the pipeline and say plainly what it does not prove. Every item is the owner's
choice (`esz-choices`): mandatory, advisory or off. Read only: nothing runs before the owner accepted the diff.

## The SBOM

One SBOM check per image in scope. An SBOM that the owner declined stays in the record: the `sbom` check of that
image with `mode: off`, its `image` and the owner's `reason`, and no step, no scope and no report. The card then
shows the decision, and a refresh keeps it.

- **Subject.** The SBOM must describe the image that the run tested: the runnable manifest that the registry of the
  run returned. Generate it from that registry by digest, in a step after the smoke test of its image, with
  `"$ESZ_IMAGE_DIGEST"` in the command. An SBOM of the source tree, of a tag, or of another image of the same run
  is a missing result, and so is one that names two subjects.
- **Scope.** `final-image` by default: what is in the image that runs. `build-stages-included` only when the owner
  wants the build stages described too; say what that adds and what it costs.
- **Format.** An SPDX 2 or a CycloneDX 1 JSON document, written to a report location of its own (one file per
  check, for example `ci-out/reports/NAME.spdx.json`). An attestation envelope around an SBOM is not read.
- **Tool.** Pin the tool by digest and let it read the image from the disposable registry; it needs no credential.
  `references/sbom.md` has a command that works with the helper.

## Scans

Propose a scan (vulnerabilities in the image, secrets in the repository) only as a check with a mode. Say what the
scanner needs: a vulnerability scanner downloads a database, which makes a run depend on the network and on the day
it runs, so `advisory` is the honest default. A scan check is established by the exit status of its step; name a
report only when the tool writes one the owner wants kept. A declined scan is recorded as that check with
`mode: off` and the owner's reason, with no step, and it stays off at a refresh.

## What cannot be had

State what this pipeline does not establish, so that nobody reads more into the card:

- **Publication.** The image exists only in the disposable registry of a run. Nothing is pushed to an outside
  registry, no credential is used, and there is no release job.
- **Signature and provenance.** None: there is nothing published to sign. An attestation that a build service
  would issue is not available.
- **Production readiness.** Not established. The card says so.
- Anything else the owner asked for that the pipeline cannot show.

## What you return

One section of the proposal, `## Security evidence`: per image the SBOM check (scope, tool with its pin, command,
report location, mode and who chose it), the scans (proposed or declined, with the reason), the evidence that is
unavailable, the limits on publication, what is uncertain until the first run, and `Next action:`.

For the record `.esz/project.json`:

- `checks`: for each SBOM an entry with `kind: "sbom"`, `mode`, `step`, `image` (the image's name), `scope`, and
  exactly one location in `reports`, or, when it is `off`, with `image` and a `reason` only; for each scan an entry
  with `kind: "scan"`, `mode`, and `step` or, when it is `off`, a `reason`.
- `security`: `unavailable` (a list of sentences) and `publication` (one sentence).

Give `esz-init` each step: its name and the exact command text.
