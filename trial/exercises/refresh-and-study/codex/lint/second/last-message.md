Prepared and validated the ESZ pipeline proposal. **The repository remains unchanged.**

- [Proposal](../out/proposal.md)
- [Unified diff](../out/change.diff)
- [Staged files](../out/tree)

The pipeline requires passing unit tests and a successful HTTP smoke test on port 8080. Compilation and SBOM generation are advisory. Vulnerability scanning is disabled, and the existing Dockerfile is preserved.

The only proposed edit to an existing file is a narrow Ruff exception for two ESZ helpers.

ESZ validation passed. Project tests, lint and Docker builds remain unverified pending acceptance.

The proposal also documents limitations around feature-branch triggers and prerelease tags.

**Accept this change?**
