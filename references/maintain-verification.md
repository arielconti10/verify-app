# Maintain project verification

A project verification procedure and feature map go stale as the application changes.
Use this pass to audit an existing procedure, its helpers, and its feature map against both current source and a live run.

## Outcomes

Choose exactly one outcome and state it in the report:

- **clean:** every mapped feature received source and live coverage, with no edits needed.
- **changed:** every mapped feature received live coverage, and proven fixes to the verification procedure, helpers, or feature map are complete and re-verified live.
- **blocked:** coverage could not finish (including when any mapped feature cannot be driven live due to an unmet seed precondition, secret, entitlement, or `verified-unreachable` prerequisite) or a proven fix could not be verified safely. Name the exact blocker.

## Edit scope

Edit only the verification files: the project procedure, `features/`, and verification helper scripts.
Never edit product code during a maintenance pass unless the user explicitly asks for a product fix.
If the application no longer behaves as the map describes, distinguish doc drift from a product regression. Never rewrite verification docs to hide broken application behavior.

## Pass

### 0. Locate the target and sync commit

Find the project verification procedure and its feature map index (`features/README.md`).
If multiple candidates exist, ask which one to maintain. If none exists, stop and follow [project setup](project-setup.md).

Read the recorded `Sync commit` in `features/README.md` (and any per-feature override).
If no sync commit is recorded, use the last commit that modified the verification files and state that fallback in the report.

### 1. Check index hygiene

Read `features/README.md` and list its sibling feature files.
Fix missing, extra, duplicate, or dead links before auditing content.

### 2. Run a source drift wave

Inspect every feature file against current source, diffing `sync commit..HEAD` across covered paths when available.
When the agent supports concurrent read-only subagents, assign one read-only reader per feature file.
Readers never edit files and never drive the application.

For each feature, collect:

- Current user-visible behavior and real entry points from source.
- Likely drift between source and the feature file, cited with `file:line`.
- One concise live-verification recipe covering its sub-features.

### 3. Reconcile and sweep recent churn

Merge overlapping live recipes into as few application states as practical.
Spot-check cited drift in source; do not re-prove clean claims by reading unrelated files.
Sweep commits since `sync commit` for new user-facing routes, commands, endpoints, or controls missing from the map.
Require a concrete source path before reporting a missing surface.

### 4. Run a mandatory live pass

Execute the live pass even when source reads look clean.
Follow the procedure's own launch model: one long-lived instance driven serially for servers and UIs, or a fresh isolated session per drive for short-lived CLIs.
Exercise every mapped feature at least once while holding three invariants:

1. **Health check discipline:** never drive an instance that has not passed the procedure's health check since its last unexpected failure. Run the health check before the first drive, on each fresh CLI session, and after any failed drive. When the process is healthy but UI state is wedged, reset to a known state or relaunch instead of continuing.
2. **Evidence survival:** confirm captured evidence remains intact at its named path after every cleanup.
3. **Zero residue:** remove temporary state and owned processes after every failed or completed iteration. On a shared instance, remove only test residue, never the shared service.

If a health check fails because of verification drift, fix the verification within edit scope and retry once (restarting only what the fix invalidated) before marking the pass `blocked`.

Mark a feature or entry point `verified-unreachable` only when you record both the concrete unmet prerequisite (authentication, entitlement, OS, external service) and the attempted route or command.
If the feature map omitted that prerequisite, treat the omission as doc drift.

### 5. Triage findings

- **Doc drift:** wrong or outdated user-POV steps, selectors, flags, or missing prerequisites. Fix the feature file or procedure.
- **Harness gap:** working application behavior that the procedure or helper cannot drive. Fix the helper or procedure, keep helper scripts executable with documented invocations, and re-drive the affected feature live before finishing.
- **Product regression:** broken application behavior. Record the repro steps, observed failure, and evidence for the user; keep product fixes out of the maintenance change.

Never weaken a mapped journey to make it pass when seed data or setup lacks a required precondition. Record the unmet precondition in that feature's `Gotchas` and report the failure.

### 6. Update sync commit and report

Run final cleanup after the last drive, including any re-drives of harness fixes, and confirm evidence survives cleanup.
If the pass outcome is `blocked` — or if any mapped feature could not be driven live (including `verified-unreachable`) — leave `Sync commit` unchanged in `features/README.md`. Advance `Sync commit` to the verified commit SHA only when every mapped feature received live coverage (outcome `clean` or `changed`).
Re-read every edited verification file before finishing. Keep scratch run notes outside tracked source files.

Report:

- The outcome (`clean`, `changed`, or `blocked`) and the commit range audited.
- Feature coverage by sub-feature ID (passed, failed, `verified-unreachable`, not run).
- Confirmed doc drift and harness fixes applied, with the live re-proof for each harness fix.
- Product regressions and newly discovered unmapped surfaces, citing a concrete source path (for example, `file:line`) in the report for each.
