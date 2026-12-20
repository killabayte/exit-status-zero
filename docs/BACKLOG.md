# Delivery backlog

Each row can become a separate issue. The sequence follows product risk. Milestone order is local MVP, two-tool pilot, team controls, then staged delivery. Estimates are rough engineering effort for a single contributor. S is up to two days, M is three to five, L needs a design breakdown before commitment. A dependency names the numeric part of an ESZ item. P0 gates its milestone, P1 improves adoption and P2 awaits evidence of demand.

## M0 · Local Go pilot

Implemented scope maps to [product requirements](PRD.md). Verification uses the repository workflow and the commands in [README](../README.md).

| ID | Priority | Status | Scope | Acceptance evidence |
| --- | --- | --- | --- | --- |
| ESZ-001 | P0 | Done | Preserve the TypeScript proof | PoC permutes a replacement submission and three old results in 24 orders. No prior approval survives. |
| ESZ-002 | P0 | Done | Task input and durable history, R01 | Create tasks, reopen a SQLite ledger and list snapshots. The same contract runs against PostgreSQL. |
| ESZ-003 | P0 | Done | Git candidates, R02 | Register a descendant and create a commit from a patch while the primary checkout remains on its original revision. |
| ESZ-004 | P0 | Done | Independent review, R03 | Reject identical actor labels and wrong heads. Block changes, major and critical findings. |
| ESZ-005 | P0 | Done | Claims and cumulative budgets, R06 | Two connections cannot claim one stage. Invalid output retains the reservation. |
| ESZ-006 | P0 | Done | Retry and cancel, R04 | Preserve costs and previous review feedback. Drop evidence on retry. Cancelled runs reject further work. |
| ESZ-007 | P0 | Done | Local verification, R05 | Exercise a failing process, tracked mutation, clean checkout and cleanup. |
| ESZ-008 | P0 | Done | Approval and source delivery, R07 | Require three actor labels and a passing check. Independently validate the archive digest. |
| ESZ-009 | P1 | Done | Local inspection, R08 | TypeScript view consumes the read-only Go API. It displays the selected run, attempt, history, budget and head. The Node snapshot remains in the baseline. |
| ESZ-010 | P0 | Done | Portable handoff, R09 | Export a report and archive without a forge account. The optional draft experiment is preserved in the original Node CLI. |
| ESZ-011 | P0 | Implemented | CI workflow | Go race tests and demo, SQLite and PostgreSQL contract, TypeScript suite and cross-runtime artifact comparison through portable Make targets. |
| ESZ-012 | P0 | Done | Document the operating model | Provide CLI examples, recovery, explicit trust boundaries and an acceptance matrix. |

### Go migration and comparison

The original IDs stay stable. The following additions track the stack decision and its validation. Completion of a correctness test is independent of performance results.

| ID | Priority | Status | Scope | Acceptance evidence |
| --- | --- | --- | --- | --- |
| ESZ-044 | P0 | Done | One Go kernel and dual SQL storage | Race two connections, reject stale evidence and approve a pinned head on SQLite and PostgreSQL. |
| ESZ-045 | P0 | Done | Physical cancellation, R10 | A delayed ordinary descendant cannot finish its work after an observed cancel or retry. Unresolved reservation survives. |
| ESZ-046 | P0 | Done | Reproducible comparison, R11 | Feed identical Git revisions and manual reviews to both CLIs and compare normalized manifests and archive bytes. |

## M1 · Two-tool pilot

Start ESZ-013 and ESZ-014 in parallel with ESZ-047. A maintainer can run the demo now. Use a disposable project for provider onboarding and set provider-side spending limits before enabling billable work.

| ID | Priority / size | Owner | Depends | Outcome and acceptance test |
| --- | --- | --- | --- | --- |
| ESZ-013 | P0 / M | Runtime | 003, 005 | **Adapter conformance.** Ship versioned JSON schemas and a harness. Pass valid fixtures and reject wrong IDs, wrong stages, missing costs, malformed output and oversized replies. |
| ESZ-014 | P0 / M | Platform | 005 | **Execution profile.** Start each provider with a dedicated checkout, an allowlist of environment variables and a declared outbound data policy. Verify that unrelated credentials are absent. |
| ESZ-015 | P0 / M | Integrations | 013, 014 | **Claude Code adapter.** Use an operator-authenticated CLI. Translate a real response into a patch and a structured review in separate runs. Capture model ID, cost source, timeout and one failed call. Never invent a receipt. |
| ESZ-016 | P0 / M | Integrations | 013, 014 | **Independent reviewer.** Implement a second provider against the same harness. Show an accepted patch, a major finding and an abstention using real runs. |
| ESZ-017 | P0 / M | Runtime | 005, 013 | **Reconcile reserved cost.** Import provider receipts once, release only matched holds and preserve adjustment history. Replay the same receipt without double charging. |
| ESZ-018 | P0 / M | Runtime | 006, 014, 045 | **Recover after abrupt runner death.** Stop a runner mid-stage. Detect orphaned claims, branches and worktrees. Recover with an audited decision and keep unmatched cost held. Preserve unrelated work. |
| ESZ-019 | P0 / M | Product | 004, 006 | **Track findings across attempts.** Retain stable IDs and resolution notes. Demonstrate a fixed major, a reopened major and an unrelated minor. |
| ESZ-020 | P0 / M | Platform | 007, 014 | **Independent test policy.** Pin the test definition outside the candidate, record its digest and detect a candidate weakening the required checks. |
| ESZ-021 | P1 / S | Product | 009, 010 | **Preview public evidence.** Display exactly what a future publication adapter would send, with an explicit target and fields to omit. Test private paths and sensitive fixture text. |
| ESZ-022 | P1 / M | Integrations | 010, 021 | **Optional forge adapter.** In an authorized disposable repository, create one draft, detect an existing draft on retry and demonstrate refusal after either ref moves. Prove the same workflow finishes offline. |
| ESZ-023 | P0 / M | Quality | 015–020, 047 | **Evaluate handoffs.** Complete the paired trial from the PRD. Store denominators, failures, spend and review outcomes. Document a continue, change or stop decision. |
| ESZ-024 | P1 / S | Developer experience | 012 | **Onboarding.** Provide interactive task creation and sample check profiles. Two first-time maintainers complete the demo without coaching. |
| ESZ-025 | P1 / S | Platform | 011 | **Compatibility.** Build and test Go with CGO on Linux and macOS. Verify process group cancellation and standalone distribution. Run UI and baseline jobs separately with Node 24. |
| ESZ-026 | P1 / M | Product | 019 | **Selected fixes.** Let a maintainer select finding IDs and pass them to a retry. Preserve every unresolved blocker in the decision view. |
| ESZ-027 | P1 / M | Integrations | 013 | **Issue import.** Convert one issue into a proposed task through a provider adapter. Keep JSON input available. Require an operator to approve the criteria, budget and command before execution. |

### Evaluation and operations

| ID | Priority / size | Owner | Depends | Outcome and acceptance test |
| --- | --- | --- | --- | --- |
| ESZ-047 | P0 / M | Quality | 044–046 | **Controlled measurements.** Run the [evaluation plan](EVALUATION.md). Publish raw counts and charts for latency, throughput, memory, process cancellation and storage. Document limitations. |
| ESZ-048 | P0 / M | Runtime | 044 | **Schema lifecycle.** Version both schemas, upgrade a seeded ledger and verify a recovery from backup. Reject incompatible forward versions. |
| ESZ-049 | P1 / M | Product | 009, 047 | **UI evaluation.** Compare framework-free TypeScript with a React prototype only if the workflow needs richer navigation. Preserve the HTTP contract and keyboard access. |
| ESZ-050 | P0 / M | Platform | 023, 029 | **Remote inputs and artifacts.** Transfer the pinned revision and evidence between two hosts with different paths. Verify checksums and reject a mismatched input. |
| ESZ-051 | P2 / S | Integrations | 013, 047 | **Optional Rattle evaluation.** Establish the intended use case and toolchain first. Run an isolated adapter through the same conformance and cost fixtures. Document a keep or drop decision. |
| ESZ-052 | P1 / M | Runtime | 044, 047 | **Scale inspection.** Paginate run and event projections, cap log retention and measure ownership polling at each load level. |

## M2 · Team controls

Begin after ESZ-023 shows measurable benefit. Keep the local CLI running against its existing storage contract during service experiments.

| ID | Priority / size | Owner | Depends | Outcome and acceptance test |
| --- | --- | --- | --- | --- |
| ESZ-028 | P0 / L | Platform | 023 | **Identity and roles.** Map signed-in users and worker identities to project roles. Reject a worker approving its own run and access across two test organizations. |
| ESZ-029 | P0 / L | Runtime | 023, 044, 048 | **Durable jobs.** Extend PostgreSQL with an outbox, lease expiry and fenced completions. Replay duplicate events, survive a restart and retain a single effective completion per claim. |
| ESZ-030 | P0 / L | Platform | 014, 028, 029, 050 | **Disposable runners.** Verify resource limits, network policy and destruction of a temporary workspace. Run a trusted fixture before opening any untrusted mode. |
| ESZ-031 | P1 / L | Integrations | 022, 028, 029 | **Optional GitHub App.** Map forge event IDs into a common reconciliation contract. A new commit or moved base revokes eligibility until fresh policy checks pass. |
| ESZ-032 | P0 / M | Runtime | 020, 028 | **Policy versions.** Store approver rules and required checks separately from candidate changes. Record the version per event and block outdated decisions. |
| ESZ-033 | P0 / M | Platform | 029 | **Restore and retention.** Back up a seeded dataset, restore it, validate counts and decisions, and remove expired logs under a documented retention policy. |
| ESZ-034 | P1 / M | SRE | 029 | **Operations.** Export queue age, attempt latency, stale-event ratio, failed checks and held cost. Trigger an alert with a stalled fixture and follow its recovery guide. |
| ESZ-035 | P1 / M | Product | 028, 029 | **Team board.** Filter runs by owner, repository and blocker. Trace one decision back to an issue and current checks without showing another team’s data. |
| ESZ-036 | P1 / M | Product | 017, 028 | **Cost allocation.** Reconcile project totals with provider receipts and separate held, disputed and settled costs. Export a period report. |
| ESZ-037 | P2 / L | Runtime | 029, 030, 036 | **Parallel epic execution.** Split a small epic into dependency-aware tasks. Bound concurrency and combined reservations. Demonstrate cancellation and conflicting patch handling. |
| ESZ-038 | P2 / S | Product | 023 | **Willingness to pay.** Interview five prospective team buyers and log evidence of recurring demand, purchase objections and a budget owner before choosing packaging. |

## M3 · Staged delivery

Production automation stays disabled until all P0 staging exercises pass. No milestone grants production credentials by default.

| ID | Priority / size | Owner | Depends | Outcome and acceptance test |
| --- | --- | --- | --- | --- |
| ESZ-039 | P0 / M | Platform | 030, 032, 050 | **Build provenance.** Bind source SHA, builder, test policy and artifact digest. Reject promotion of a modified artifact. |
| ESZ-040 | P0 / M | Platform | 039 | **Staging promotion.** Deploy the verified digest to a disposable environment. A repeat request yields one effective deployment. |
| ESZ-041 | P0 / M | SRE | 034, 040 | **Rollback drill.** Simulate a failing health check, restore the previous digest and record the time to recovery. |
| ESZ-042 | P0 / M | Platform | 028, 032, 041 | **Release decision.** Enforce independent environment approval and expiry. Reject a changed digest and an expired approval in staging. |
| ESZ-043 | P1 / M | Product | 042 | **Traceability.** Follow a staged release from issue to approved commit, artifact and rollback record using one query. |

## Definition of done

Every item needs reproducible acceptance evidence, a failure-path test, an updated contract when behavior changes and a recovery note for new side effects. An offline fixture validates the integration boundary. A live-integration item also needs a redacted result from its intended provider. Update the row when merging and link an issue or PR when one exists.
