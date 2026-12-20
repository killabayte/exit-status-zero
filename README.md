# exit-status-zero

**Know which change your agents reviewed, what passed and who approved it.**

Exit Status Zero is a local CLI for AI-assisted software delivery. Start with one issue in a Git repository, ask separate tools to implement and review a change, run a check on the exact commit, then decide whether to prepare a pull request.

**Stage** · Local MVP. Includes an offline demo, a worker protocol, manual import and an optional GitHub draft command. Bring your own trusted adapters. Live model integrations, hosted enforcement and deployment are on the [backlog](docs/BACKLOG.md).

## Try it in a minute

Use Node.js 24.12+ and Git on Linux. No model account or npm installation is required for the demo. From the project root run

```sh
node esz.ts demo
```

The demo creates a small Git repository under `.agent-runs/`. An initial patch overcounts full pages. A scripted reviewer raises a major finding. A second attempt fixes the bug and passes three real tests. An old result arrives late and stays in the history. The demo simulates agent calls, their costs and the final human decision.

Open the printed `dashboard` path in a browser to inspect the two attempts. The output also includes the local SQLite database, sample repository and a `delivery` directory with a Git source archive, SHA-256 manifest and PR description. Nothing is pushed by the demo.

## Use it on a project

Read the [manual workflow and adapter examples](docs/SPEC.md) before running code. A task supplies acceptance criteria, a spending limit and an operator-approved check command. Use an existing Git commit and a review file, or run two programs that speak the JSON protocol.

| Stage | What the CLI records |
| --- | --- |
| Plan | Issue, criteria, resolved base commit, budget and check |
| Implement | A pinned candidate branch, attempt, actor and cost |
| Review | A different actor, verdict and findings bound to that attempt and SHA |
| Verify | Check output and status from a detached checkout |
| Decide | A third actor's explicit approval and an optional local source bundle |
| Share | A Markdown report or an explicit draft PR after checking both remote refs |

Review requests for changes and all major or critical findings block progress. A retry clears the previous evidence even if it proposes the same commit. It keeps spend and unresolved cost reservations.

**Trust boundary.** Use only trusted repositories, commands and adapters. Processes run on your machine. Git worktrees do not sandbox code. Actor names are local labels and costs are reported by workers. Review the report before sharing. Merge and deployment remain under your control.

## Verify the implementation

```sh
npm ci --ignore-scripts
npm run typecheck
npm test
npm run poc
npm run demo
```

The [PoC](poc.ts) exhausts 24 possible orderings of a new submission and three old results. The [CI workflow](.github/workflows/ci.yml) also checks the generated archive independently.

## Project documents

| Document | What it covers |
| --- | --- |
| [Product vision](docs/VISION.md) | First user, adoption and longer-term product direction |
| [PRD and MVP](docs/PRD.md) | User jobs, acceptance criteria and a measurable pilot |
| [Architecture and stack](docs/ARCHITECTURE.md) | Components, data flow, recovery and trust boundaries |
| [Architecture decisions](docs/ADR.md) | Seven decisions, alternatives and when to revisit them |
| [Technical specification](docs/SPEC.md) | CLI, worker protocol, states, costs and failure semantics |
| [Delivery backlog](docs/BACKLOG.md) | Priorities, dependencies, estimates and acceptance tests |

## License

This project is source-available under the [PolyForm Shield License 1.0.0](LICENSE.md).

You may use and adapt the software for permitted purposes. The license excludes using it to provide a competing product or service, even for free. Redistribution is subject to the license and its [notice requirements](NOTICE).

See the [full terms](LICENSE.md) for definitions and exceptions.
