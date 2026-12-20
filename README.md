# exit-status-zero

An AI-native SDLC and CI/CD platform for teams that use coding agents.

A successful process exit tells you that a command finished. Before merging an agent's work, you also need to know what it was asked to do, which revision was reviewed and which checks passed on that revision.

**Status** · Early design. There is no release to install yet.

## First milestone

Take one issue in an existing Git repository through implementation, independent review and CI. A human decides what to merge.

| Stage | What the developer sees |
| --- | --- |
| Plan | The issue, acceptance criteria and run budget |
| Implement | A proposed patch with a commit ID and an attempt number |
| Review | Findings tied to the exact revision under review |
| Verify | CI results for that revision, with links to the logs |
| Decide | A pull request with outstanding findings, approvals and run costs |

A new commit needs fresh checks. If an earlier attempt finishes late, its result belongs in the run history and cannot complete the current attempt.

## License

This project is source-available under the [PolyForm Shield License 1.0.0](LICENSE.md).

You may use and adapt the software for permitted purposes. The license excludes using it to provide a competing product or service, even for free. Redistribution is subject to the license and its [notice requirements](NOTICE).

See the [full terms](LICENSE.md) for definitions and exceptions.
