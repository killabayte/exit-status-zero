# Architecture decision records

All decisions below are accepted for the local MVP. A later change should add a superseding record and link it to the old one.

## ADR-001 · A local CLI owns orchestration

**Context.** The first user already has a Git checkout and separate tools. Installing a server, a queue and a cluster would make an offline trial expensive.

**Decision.** Use one Node.js 24.12+ process per command, erasable TypeScript, built-in SQLite and Git. Keep a static dashboard separate from command execution. We considered a Go binary, a Python package and a hosted service. The current runtime can run typed sources, tests, child processes and the store without application packages.

**Consequences.** Users must install Node and Git. Synchronous commands occupy a terminal and a static snapshot can become stale. Revisit packaging if installation blocks pilots, and hosting when two operators need shared state.

## ADR-002 · Append events with complete snapshots

**Context.** A lost or late process must be diagnosable after restart. A single mutable JSON file makes concurrent replacement and history hard to reason about.

**Decision.** SQLite serializes writes. Each event stores the resulting snapshot, kind and note. Reads choose the highest version. We considered event replay and a separate materialized state table. For a small number of attempts full snapshots keep recovery and inspection simple.

**Consequences.** Logs are duplicated, local editors can change history and schema migration needs explicit design. Measure size after 1,000 runs. Revisit when retention, cross-host writers or replay costs justify a separate store.

## ADR-003 · Bind evidence to attempts and immutable Git objects

**Context.** A branch can move, and a retry can intentionally repeat the same commit.

**Decision.** Require the current attempt, full SHA and an active claim key for process completions. A retry removes the old review, CI and approval. A late response produces a recorded stale event. Considered branch-only and SHA-only correlation. The [PoC](../poc.ts) demonstrates the identical-SHA case.

**Consequences.** Even repeating the same patch requires new evidence. Old local branches are retained for inspection. Revisit when a provider offers independently verifiable evidence with an explicit reuse policy.

## ADR-004 · Agents exchange data through subprocesses

**Context.** A builder and a reviewer may use different providers. Copying conversational context makes it hard to reproduce exactly what they saw.

**Decision.** Send a versioned JSON request over stdin. Accept one JSON response with the same identity and structured results. The operator chooses the executable and actor. The orchestrator owns the Git commit. Provider SDKs belong behind adapters. Manual import supports a pilot before a live integration.

**Consequences.** Each adapter must translate the provider's outputs and cost semantics. Local processes remain trusted and can ignore their instructions. Add isolation and an adapter conformance suite before untrusted execution. Revisit transport for remote streaming workers.

## ADR-005 · Reserve cost before invoking work

**Context.** Retrying a failed process can hide billable activity.

**Decision.** Store nonnegative integer USD cents. Reserve the declared maximum before launching. Settle a valid reply against the reservation. Retain the reservation if the outcome is unknown. Block a reported overrun. A simple total recorded only on success would overlook failed calls.

**Consequences.** A lost receipt can exhaust the local budget. Manual imports and provider invoices may disagree. Provider-side limits and audited reconciliation are required before promising financial enforcement.

## ADR-006 · Keep approval and publication explicit

**Context.** A passing command cannot determine whether a change meets the product intent. A generator may also change its own tests.

**Decision.** Require a distinct reviewer label, reject major and critical findings, run the local check against the candidate and require a third label to approve. Generate a source bundle locally. Only an explicit `draft` command can create a remote PR. Leave push, merge, deployment and rollback to the operator.

**Consequences.** The MVP incurs extra handoffs. Label equality detects accidental self-review only. Evaluate authenticated approvals and server-side invalidation before team enforcement.

## ADR-007 · Use an isolated index and a detached checkout

**Context.** A developer may have local changes. Checking out an agent patch over the active tree can destroy work. Full clones increase disk use.

**Decision.** Build a commit using a separate Git index, then check its exact SHA in a disposable worktree. Use an argv array with a small environment. Never derive an executable from a worker reply.

**Consequences.** The checkout starts without ignored dependencies and shares host access. Use a trusted bootstrap command if dependencies must be installed. Disposable, network-restricted runners become mandatory for a future untrusted mode.
