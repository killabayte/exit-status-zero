# Product requirements · Go pilot

[Vision](VISION.md) · [Design](SYSTEM_DESIGN.md) · [Contracts](SPEC.md) · [Backlog](BACKLOG.md)

**Decision requested** — Can a maintainer use two independent tools, spend less time moving context between them and still know precisely which commit is safe to consider for merge?

## Users and constraints

| Role | Job | Failure that matters |
| --- | --- | --- |
| Developer | Start from an issue, a base commit, criteria and a budget | A worker overwrites the developer's checkout or runs up a surprise bill |
| Reviewer | Inspect the actual change and return actionable findings | A late approval blesses an unrelated revision |
| Maintainer | Inspect evidence, accept or request another attempt | A green check hides a blocker or a changed base |
| Platform engineer | Reproduce the workflow in CI and choose an execution profile | A provider integration becomes mandatory or a job survives cancellation silently |

The pilot assumes one trusted operator, a trusted Git repository and explicitly selected executables. Actor names provide separation of labels. They cannot prove that different people or providers participated. Approval authorizes exporting evidence. The maintainer still owns merge and deployment on the hosting platform.

## First use

A developer enters SHOP-42 and three examples of correct pagination. The first patch fixes a partial last page but adds a page to every exact multiple. The reviewer returns a major finding. The maintainer retries with a reason. The next implementation receives the previous review and returns a replacement patch relative to the original base. The runner records a late response from attempt 1, checks attempt 2, then waits for a decision. A maintainer reviews the commit and exports a bundle. The offline demo simulates that last decision in a separate disposable repository.

## Pilot acceptance

| ID | Priority | Observable requirement | Proof |
| --- | --- | --- | --- |
| R01 | P0 | A local run works without a forge, hosted CI, Node runtime or model account once built. | `make demo` on a trusted host |
| R02 | P0 | Pin the resolved base and a nonempty descendant supplied manually or as an adapter patch. Keep the primary checkout untouched by patch application. | Go demo and Git tests |
| R03 | P0 | Reject self-review, wrong heads and duplicate completions. A changes verdict or any major or critical finding blocks. | Engine tests and comparison |
| R04 | P0 | Retry clears old evidence, keeps spend, passes prior findings to the next implementer and rejects stale results even at the same SHA. | Store contract and demo |
| R05 | P0 | Only a check on the selected commit can advance. Nonzero exit or tracked changes block approval. | Detached verification tests |
| R06 | P0 | One outstanding claim per run, on either database. Reserve a cap before invoking a process. Display unknown cost after failure. | SQLite and PostgreSQL contract tests |
| R07 | P0 | A third actor must approve. Only a current approved revision can produce a new source bundle. | Approval, export and digest tests |
| R08 | P1 | View status and event history through a local read-only API, with an optional TypeScript UI. Omit raw logs, paths and claim keys. | HTTP tests, UI build and API smoke test |
| R09 | P0 | Keep the local handoff independent of a provider. Preserve the earlier GitHub draft experiment as part of the baseline. | Report and bundle parity on the same Git objects |
| R10 | P0 | On cancellation or retry the live runner stops ordinary child processes and rejects their late results. Preserve uncertain reservations. | Cancellation tests with a delayed descendant |
| R11 | P0 | Exercise identical inputs with independent backends and keep results comparable. | [Comparison plan](EVALUATION.md) and `make parity` |

## What remains outside the pilot

The Go CLI coordinates one requested stage at a time. Operators initiate retries. The HTTP server is an observer. Autonomous scheduling, authenticated roles, untrusted forks, provider billing guarantees, shared artifact transport, auto-merge and production deployment are separate milestones. A new task or different base starts a new run. Claude Code and other live providers go through explicit adapter evaluation before use.

## Measurement plan


These are proposed thresholds. No user study or live-provider results are claimed.

1. Recruit three maintainers with two small trusted projects collectively. Select 12 comparable pairs of bounded changes in advance. Exclude secrets, production operations and migrations. Give each maintainer four pairs. Alternate which workflow goes first within each pair.
2. Run one task per pair with the team's existing copy-and-paste process and its counterpart with ESZ. Keep models, limits, CI configuration and review policy fixed. Record failures and abandoned runs in their assigned arm. Have a second maintainer inspect the evidence without reading agent chats.
3. Record issue, workflow, timestamps, manual handoff minutes, attempts, billable cost, unresolved cost, decision, blocker count, reviewer disagreement and any revert within seven days. Keep source and logs on the pilot machine. Record the time spent waiting for CI separately.
4. Compute the median paired change in operator minutes, the acceptance rate, total spend per accepted change including failures, and the number of incorrect approvals. Publish denominators, missing receipts and outliers. With 12 pairs interpret direction and failure modes only.

| Gate | Continue to a larger pilot when | Stop or investigate when |
| --- | --- | --- |
| Integrity | Every acceptance matches its checked SHA, review and attempt | Any wrong-revision approval, unintended remote write or leaked private data |
| Handoff | Median paired operator time drops at least 30% from nonzero baselines | Time increases or missing timings make comparison impossible |
| Usability | At least 10 of 12 ESZ tasks reach an explicit decision without database repair | More than two need intervention outside documented recovery |
| Cost and quality | All model costs reconcile and cost per accepted change stays within 20% of baseline with no additional severe regressions | Unknown costs, zero accepted changes, zero-cost baseline or a severe regression require manual review |

Before promoting to team use, resolve [P0 pilot work](BACKLOG.md) and review all stopped runs. If time improves but reviewers still read both chats, revise the evidence view before adding more agents.
