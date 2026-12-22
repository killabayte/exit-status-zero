Prepared the ESZ CI proposal and validated all 10 staged files. The repository remains unchanged.

- [Proposal](../out/proposal.md)
- [Unified diff](../out/change.diff)
- [Staged files](../out/tree)

The pipeline requires passing unit tests and a working `minimal` image on port 8080. Compilation and SBOM generation are advisory. Vulnerability scanning is disabled, and the existing Dockerfile is preserved.

**Versioning caveat:** ESZ requires annotated tags and also accepts SemVer prerelease and build suffixes.

Static validation passed. Following `esz-init`, I did not run `make install`, tests, or Docker builds before acceptance.

**Accept this change?**
