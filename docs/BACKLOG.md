# Delivery backlog

Each row can become a separate issue. The sequence follows product risk. Milestone order is local MVP, two-tool pilot, team controls, then staged delivery. Estimates are rough engineering effort for a single contributor. S is up to two days, M is three to five, L needs a design breakdown before commitment. A dependency names the numeric part of an ESZ item. P0 gates its milestone, P1 improves adoption and P2 awaits evidence of demand.

## M0 · Local MVP

Implemented scope maps to [product requirements](PRD.md). Verification uses the repository workflow and the commands in [README](../README.md).

| ID | Priority | Status | Scope | Acceptance evidence |
| --- | --- | --- | --- | --- |
| ESZ-001 | P0 | Done | Correlate results to a run and attempt | PoC permutes a replacement submission and three old results in 24 orders. No prior approval survives. |
| ESZ-002 | P0 | Done | Task input and durable history, R01 | Reject invalid tasks, reopen a SQLite ledger, list and inspect snapshots. |
| ESZ-003 | P0 | Done | Git candidates, R02 | Register a descendant and create a commit from a patch while the primary checkout remains on its original revision. |
| ESZ-004 | P0 | Done | Independent review, R03 | Reject identical actor labels and wrong heads. Block changes, major and critical findings. |
| ESZ-005 | P0 | Done | Claims and cumulative budgets, R06 | Two connections cannot claim one stage. Invalid output retains the reservation. |
| ESZ-006 | P0 | Done | Retry and cancel, R04 | Preserve costs and previous review feedback. Drop evidence on retry. Cancelled runs reject further work. |
| ESZ-007 | P0 | Done | Local verification, R05 | Exercise a failing process, tracked mutation, clean checkout and cleanup. |
| ESZ-008 | P0 | Done | Approval and source delivery, R07 | Require three actor labels and a passing check. Independently validate the archive digest. |
| ESZ-009 | P1 | Done | Offline dashboard, R08 | Render current gates, history, spend, escaped check output and revision IDs. |
| ESZ-010 | P1 | Done locally | GitHub draft preflight, R09 | Stub CLI verifies both refs and captures one draft request. Real provider exercise is ESZ-022. |
| ESZ-011 | P0 | Implemented | CI workflow | Clean install, typecheck, unit and Git tests, PoC, demo and separate archive verification on PRs. |
| ESZ-012 | P0 | Done | Document the operating model | Provide CLI examples, recovery, explicit trust boundaries and an acceptance matrix. |

## M1 · Two-tool pilot

The next build starts with ESZ-013 and ESZ-014. A maintainer can run the demo now. Use a disposable project for provider onboarding and set provider-side spending limits before enabling billable work.

| ID | Priority / size | Owner | Depends | Outcome and acceptance test |
| --- | --- | --- | --- | --- |
| ESZ-013 | P0 / M | Runtime | 003, 005 | **Adapter conformance.** Ship versioned JSON schemas and a harness. Pass valid fixtures and reject wrong IDs, wrong stages, missing costs, malformed output and oversized replies. |
| ESZ-014 | P0 / M | Platform | 005 | **Execution profile.** Start each provider with a dedicated checkout, an allowlist of environment variables and a declared outbound data policy. Verify that unrelated credentials are absent. |
| ESZ-015 | P0 / M | Integrations | 013, 014 | **Claude Code adapter.** Use an operator-authenticated CLI. Translate a real response into a patch and a structured review in separate runs. Capture model ID, cost source, timeout and one failed call. Never invent a receipt. |
| ESZ-016 | P0 / M | Integrations | 013, 014 | **Independent reviewer.** Implement a second provider against the same harness. Show an accepted patch, a major finding and an abstention using real runs. |
| ESZ-017 | P0 / M | Runtime | 005, 013 | **Reconcile reserved cost.** Import provider receipts once, release only matched holds and preserve adjustment history. Replay the same receipt without double charging. |
| ESZ-018 | P0 / M | Runtime | 006, 014 | **Stop and recover.** Kill a worker mid-run and recover its claim with an operator reason. Detect orphaned branches and worktrees. Never delete unrelated work. |
| ESZ-019 | P0 / M | Product | 004, 006 | **Track findings across attempts.** Retain stable IDs and resolution notes. Demonstrate a fixed major, a reopened major and an unrelated minor. |
| ESZ-020 | P0 / M | Platform | 007, 014 | **Independent test policy.** Pin the test definition outside the candidate, record its digest and detect a candidate weakening the required checks. |
| ESZ-021 | P0 / S | Product | 009, 010 | **Preview public evidence.** Display exactly what a draft would send, with an explicit target and fields to omit. Test a private path and sensitive fixture text. |
| ESZ-022 | P0 / S | Integrations | 010, 021 | **Live draft pilot.** In an authorized disposable repository, create one draft, detect an existing draft on retry and demonstrate refusal after either ref moves. |
| ESZ-023 | P0 / M | Quality | 015–020, 022 | **Evaluate handoffs.** Complete the paired trial from the PRD. Store denominators, failures, spend and review outcomes. Document a continue, change or stop decision. |
| ESZ-024 | P1 / S | Developer experience | 012 | **Onboarding.** Provide interactive task creation and sample check profiles. Two first-time maintainers complete the demo without coaching. |
| ESZ-025 | P1 / S | Platform | 011 | **Compatibility.** Run the suite on macOS and Linux with the minimum Node release and selected stable runtime. Report any unsupported Git or filesystem behavior. |
| ESZ-026 | P1 / M | Product | 019 | **Selected fixes.** Let a maintainer select finding IDs and pass them to a retry. Preserve every unresolved blocker in the decision view. |
| ESZ-027 | P1 / M | Integrations | 013 | **Issue import.** Convert one GitHub issue into a proposed task. Require an operator to approve the criteria, budget and command before execution. |

## M2 · Team controls

Begin after ESZ-023 shows measurable benefit. Keep the local CLI running against its existing storage contract during service experiments.

| ID | Priority / size | Owner | Depends | Outcome and acceptance test |
| --- | --- | --- | --- | --- |
| ESZ-028 | P0 / L | Platform | 023 | **Identity and roles.** Map signed-in users and worker identities to project roles. Reject a worker approving its own run and access across two test organizations. |
| ESZ-029 | P0 / L | Runtime | 023 | **Durable jobs.** Move shared transitions to a transactional store and outbox. Replay duplicate events, survive a restart and retain a single effective completion per claim. |
| ESZ-030 | P0 / L | Platform | 014, 028, 029 | **Disposable runners.** Verify resource limits, network policy and destruction of a temporary workspace. Run a trusted fixture before opening any untrusted mode. |
| ESZ-031 | P0 / L | Integrations | 022, 028, 029 | **GitHub App and checks.** Reconcile deliveries by event ID. A force push or moved base revokes eligibility until fresh policy checks pass. |
| ESZ-032 | P0 / M | Runtime | 020, 028 | **Policy versions.** Store approver rules and required checks separately from candidate changes. Record the version per event and block outdated decisions. |
| ESZ-033 | P0 / M | Platform | 029 | **Restore and retention.** Back up a seeded dataset, restore it, validate counts and decisions, and remove expired logs under a documented retention policy. |
| ESZ-034 | P1 / M | SRE | 029 | **Operations.** Export queue age, attempt latency, stale-event ratio, failed checks and held cost. Trigger an alert with a stalled fixture and follow its recovery guide. |
| ESZ-035 | P1 / M | Product | 028, 031 | **Team board.** Filter runs by owner, repository and blocker. Trace one decision back to an issue and current checks without showing another team's data. |
| ESZ-036 | P1 / M | Product | 017, 028 | **Cost allocation.** Reconcile project totals with provider receipts and separate held, disputed and settled costs. Export a period report. |
| ESZ-037 | P2 / L | Runtime | 029, 030, 036 | **Parallel epic execution.** Split a small epic into dependency-aware tasks. Bound concurrency and combined reservations. Demonstrate cancellation and conflicting patch handling. |
| ESZ-038 | P2 / S | Product | 023 | **Willingness to pay.** Interview five prospective team buyers and log evidence of recurring demand, purchase objections and a budget owner before choosing packaging. |

## M3 · Staged delivery

Production automation stays disabled until all P0 staging exercises pass. No milestone grants production credentials by default.

| ID | Priority / size | Owner | Depends | Outcome and acceptance test |
| --- | --- | --- | --- | --- |
| ESZ-039 | P0 / M | Platform | 030–032 | **Build provenance.** Bind source SHA, builder, test policy and artifact digest. Reject promotion of a modified artifact. |
| ESZ-040 | P0 / M | Platform | 039 | **Staging promotion.** Deploy the verified digest to a disposable environment. A repeat request yields one effective deployment. |
| ESZ-041 | P0 / M | SRE | 034, 040 | **Rollback drill.** Simulate a failing health check, restore the previous digest and record the time to recovery. |
| ESZ-042 | P0 / M | Platform | 028, 032, 041 | **Release decision.** Enforce independent environment approval and expiry. Reject a changed digest and an expired approval in staging. |
| ESZ-043 | P1 / M | Product | 042 | **Traceability.** Follow a staged release from issue to approved commit, artifact and rollback record using one query. |

## Definition of done

Every item needs reproducible acceptance evidence, a failure-path test, an updated contract when behavior changes and a recovery note for new side effects. An offline fixture validates the integration boundary. A live-integration item also needs a redacted result from its intended provider. Update the row when merging and link an issue or PR when one exists.
