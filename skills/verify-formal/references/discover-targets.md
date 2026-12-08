# Discover formal verification targets

Use this guide when the repository has no formal verification yet and the user did not name a specific subsystem, invariant, or bug.
Do not read the entire codebase or pick the easiest utility function to model. Find the smallest set of shared-state invariants where a rare ordering or input sequence causes serious harm.

## 1. Scan for high-risk coordination signals

Search the repository structure and code for concrete hot spots rather than walking files at random:

| Signal | What to look for in code | Typical invariant at risk |
| --- | --- | --- |
| **State machines and retries** | Status enums (`pending`, `processing`, `succeeded`, `failed`, `cancelled`), idempotency keys, webhook deduplication, retry loops | Terminal states never revert; side effects run at most once |
| **Locks, leases, and concurrency** | Leases, TTL expiry, fencing tokens, optimistic locking (`version`, `etag`), worker claim queries, leader election | At most one active owner; stale owners cannot commit |
| **Money, quotas, and inventory** | Balances, ledgers, holds/captures/releases, coupon/credit redemption, seat or rate-limit counters, reservation expiry | No overdraft, no double-spend, conservation of funds or capacity |
| **Auth and tenant boundaries** | Token refresh/revocation races, permission or ACL evaluators, invite/reset replay, tenant-scoping guards | Revoked credentials fail; one tenant never reads or mutates another |
| **Queues, batches, and recovery** | Bounded queues, outbox/inbox delivery, partial batch failures, crash-replay or checkpointing | Capacity bounds hold; items are neither silently dropped nor duplicated |
| **Parsers and unsafe boundaries** | Custom wire formats, protocol decoders, schema migrations, `unsafe` blocks (Rust/C) | No out-of-bounds access, panics, or silent truncation on arbitrary inputs |

If the repository already has a `verify-app` feature map (`features/`), scan its high-stakes features (checkout, billing, auth, background jobs) and `Gotchas` for user-facing promises, then trace into the backend code those features share. Do not treat the feature map as a 1-to-1 checklist; many critical invariants live in shared internal modules without a dedicated UI screen.

## 2. Filter every candidate with three gates

Keep a candidate for formal verification only when **all three** gates pass:

1. **High harm:** Breaking the promise loses money, corrupts or leaks data across users/tenants, double-executes a consequential side effect, deadlocks, or bypasses auth.
2. **Hard for ordinary tests to hit:** Failure depends on an interleaving, retry/timeout race, crash boundary, or rare input sequence rather than a normal single-user path.
3. **Clear invariant and bounded surface:** The promise fits in one plain sentence and maps to concrete `file:line` writers of shared state.

Route everything else out of formal verification:
- UI layout, CRUD screens, forms, and happy-path API/CLI flows belong in `verify-app` or integration tests.
- Pure formatting, string helpers, and simple input validation belong in ordinary unit tests.

## 3. Rank a short top-3 shortlist

Select at most **1–3 candidates**, ranked by **(harm if broken) × (likelihood normal tests miss it)**.
For each candidate, note in plain English (no formal-methods jargon):

- **Promise and harm:** one sentence for the invariant, one sentence for what goes wrong if it breaks.
- **Code surface:** exact `file:line` paths, including every function or caller that mutates the shared state.
- **Why normal tests miss it:** the specific race, timeout, retry, or state sequence ordinary tests rarely exercise.
- **Recommended tool:** pick from [tool selection](tool-selection.md) (preferring tools already installed or zero-install fallbacks).

Also note briefly which categories you intentionally skipped (for example, CRUD routes, UI helpers, or simple formatters) so the user sees why they were excluded.

## 4. Recommend or start with #1

- **If the user asked what to verify** (discovery/triage only): present the ranked shortlist, recommend starting with #1, and stop before writing verification files.
- **If the user asked to set up formal verification now:** verify **#1 only** end-to-end (standalone checker under `verification/check_<target>.*` + `verification/FORMAL.md`, following [verify-formal](../SKILL.md)), and list #2–#3 in the report as optional next targets.
