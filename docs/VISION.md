# Product vision

**A maintainer should be able to trace a change from the original requirement to the tested revision without replaying several agent conversations.**

A developer hands an issue to a coding agent, copies a plan to a second tool, pastes back a review and runs tests. A late response arrives after a retry. The maintainer needs to know which change was reviewed, what was checked on that revision, what the retries cost and who authorized the handoff.

Exit Status Zero coordinates those decisions in the team's own environment. The user chooses where code lives, which agents work on it and where checks execute. A Git checkout and trusted commands are enough to try the workflow locally. An organization can later add shared policy, remote execution and promotion controls.

## Who should try it first

The first user is a maintainer who already runs an implementer and a separate reviewer in a Git repository. The likely buyer of a team edition is the engineering lead responsible for quality, model spend and release policy. Both are hypotheses. Start with small, reversible changes in trusted projects with fast local tests.

## Product principles

- **Own the workflow.** Issue trackers, model providers, Git forges and hosted CI systems connect through optional adapters. No vendor account is required to exercise the core.
- **Carry evidence forward carefully.** Every attempt has a pinned base and candidate, recorded costs and a decision. A new attempt needs fresh review and verification.
- **Operate locally first.** A single Go binary supports local state, CLI operations, execution and inspection. The optional TypeScript UI reads the same status projection.
- **Keep the human in charge.** The pilot requires an explicit approval to export. CI, merge and deployment policies must remain visible and independently enforceable.
- **Measure before expanding.** Compare the Go pilot with the preserved TypeScript implementation before claiming lower cost, better throughput or easier operations.

## Product sequence

| Horizon | Primary decision | Evidence required to continue |
| --- | --- | --- |
| Offline proof | Can one operator inspect an entire change with no cloud services? | Reproducible demo, comparison fixtures, correct cancellation and local evidence |
| Two-tool pilot | Does a real independent review reduce manual handoff work? | Real receipts, paired tasks, failure review and a controlled runtime comparison |
| Team controls | Can a platform team trust distributed work? | Authenticated identities, isolated executors, durable dispatch, policy ownership and restoration drills |
| Delivery | Can a team promote exactly the tested artifact and recover? | Staging drill, provenance, independent environment approval and verified rollback |

## Business hypothesis

Keep the local workflow easy to evaluate under the repository license. Test demand for shared policy, managed runners, retention and cost allocation. Start with interviews and a time-boxed pilot. Track operator minutes saved, incremental inference and runner costs, and the number of teams willing to repeat a pilot with their own budget.

The long-term measure is the share of accepted changes traceable from issue through review to a deployed revision without missing evidence. The first pilot stops at a human decision on one commit and a local source bundle. The [PRD](PRD.md) defines the acceptance criteria.
