# Product vision

**Every change proposed by an agent should leave a trail a maintainer can verify in minutes.**

A developer hands an issue to a coding agent, copies a plan to a second tool, pastes back a review, and runs tests. Half an hour later a rerun finishes. Which review belongs to which commit? How much did the retries cost? Can someone else make a decision without replaying both conversations?

Exit Status Zero turns that handoff into a delivery record. The team keeps its repository, agents and CI. A maintainer can inspect one change, the reasons a previous attempt failed, who reviewed the current one and what actually ran. A human owns the decision to ship.

## Who should try it first

The first user is a maintainer who already runs an implementer and a separate reviewer in a Git repository. The likely buyer, if a team edition proves useful, is the engineering lead responsible for quality, model spend and release policy. Both are hypotheses to validate. Start with small, reversible changes in trusted projects with fast local tests.

The trigger for adoption is an annoying or risky handoff between two existing tools. Replacing the team's issue tracker, IDE, CI and deploy system would raise the cost of trying the product.

## What users should be able to say

- I can switch the implementation tool without rewriting the decision rules.
- I can point to the exact commit where a major finding was addressed.
- I can see the spent and unresolved budget across every attempt.
- I can reject a change without giving an agent permission to merge or deploy.
- I can explain a decision from a local record after the chat is gone.

The first version records findings per attempt. Linking a specific finding to its resolution, verified identities and remote attestations still require work.

## Product sequence

| Horizon | Primary decision | Evidence required to continue |
| --- | --- | --- |
| Local proof | Can one developer reproduce and inspect an entire change offline? | Runnable example, adversarial event ordering tests and a readable report |
| Two-tool pilot | Does a real independent review reduce manual handoff work? | Paired pilot, valid provider receipts, acceptable cost and escaped-defect review |
| Team controls | Will a platform team trust this record as a required check? | Authenticated identities, isolated runners, policy ownership and reconciliation with GitHub |
| Delivery | Can a team promote exactly the tested artifact and recover? | Staging drill, provenance, independent approval and verified rollback |

## Business hypothesis

Keep the local workflow easy to evaluate under the repository license. Test demand for a paid team service around shared policy, managed runners, retention and cost allocation. Start with interviews and a time-boxed pilot. Do not infer demand from downloads. Track operator minutes saved, incremental inference and runner cost, and the number of teams willing to repeat a pilot with their own budget.

The long-term measure is the share of accepted changes that can be traced from issue through review to a deployed revision without missing evidence. The first pilot stops at a human decision on a specific candidate. See the [PRD](PRD.md) for what counts today.
