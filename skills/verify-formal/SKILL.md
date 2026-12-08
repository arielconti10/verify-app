---
name: verify-formal
description: Formally verify high-risk invariants and unbounded formal proofs using machine-checked tools (TLA+/TLC, Z3, Kani, CBMC, Lean 4, Rocq), discover which flows in a codebase warrant formal checks, and keep verification aligned as code changes. Use for any formal verification, model checking, or unbounded proof request — including when choosing targets, checking missing tools, or handling declined installs.
---

# Formally verify a codebase invariant

Tests and user-path checks prove only the cases exercised.
Formal verification checks every case within a stated scope: every interleaving of steps in a model, every input up to a bound, or every input in a proof.

Use this skill for promises where a break harms users and ordinary tests rarely reach the failure: concurrent writes, overlapping retries, lock or lease expiry, state machines, protocol transitions, parsers, serialization boundaries, or unsafe memory code.
For end-to-end UI, CLI, or API behavior, use `verify-app`.
If the repository already has formal verification checks and covered code changed since `Sync commit`, read [maintain formal verification](references/maintain-formal.md) first.

Write generated project verification instructions for a cold reader who has never seen this work.
The report must let a reviewer trust and act on the result without learning the verification tool's language.

## Choose the target from the code

Inspect the repository first. Ask the user only for facts you cannot observe.
If the user named a subsystem, invariant, or bug, start there.
Otherwise, read [discover targets](references/discover-targets.md) first to scan for high-risk coordination hot spots, filter out easy CRUD/UI decoys, rank the top 1–3 candidates, and either recommend them (for discovery requests) or start with #1 (for setup requests).

## Let the question choose the tool

Read [tool selection](references/tool-selection.md) and pick the lowest-cost **exhaustive or mathematical** verification tool that answers the exact question:

- **Bad event ordering, retries, leases, or concurrency interleavings (any language — TypeScript, Python, Go, Rust, etc.):** use **TLA+ with TLC** (or Apalache/SPIN) over a small design model mapped line-for-line to real code, or a **100% exhaustive bounded BFS state-space explorer** directly over the real code when verifying a small finite state machine without extra runtimes.
- **Every-input code safety, arithmetic, or symbolic constraints:** use a code-level formal verifier (**Kani** for Rust, **CBMC/ESBMC** for C/C++, **Dafny**) or an SMT solver (**Z3**).
- **Properties that must hold at every size (unbounded induction):** use a proof assistant (**Lean 4**, Rocq/Coq).

Do not substitute randomized property-based testing or fuzzing (such as `Hypothesis`, `fast-check`, or `proptest`) **or a hand-written prose/manual proof** (such as writing a manual `PROOF.md`) and present it as formal verification — neither random sampling nor an unverified English proof is machine-checked formal verification.
Check which formal tools are installed first. If the required tool is missing, show the user the minimal install command and offer to install it (asking before installing unless already authorized). If the user declines installation (or installs are prohibited) and neither an already-installed formal solver nor a 100% exhaustive bounded state-space check can genuinely answer the question, **stop cleanly as `blocked` without writing a manual proof file**: state clearly that machine-checked formal verification is not possible without installing the required tool, and give the exact install command so the user can enable it later. Explain why you chose your tool or why the check is blocked.

## Quality bar

Hold every check to seven rules:

1. **True to the code.** Map every model action, state variable, or proof assumption to concrete `file:line` code a reviewer can open. One indivisible step in the verification must correspond to one indivisible step in the code. Use the repository's own nouns.
2. **Able to fail.** A check you have never seen fail proves nothing. Demonstrate every property failing on an isolated broken variant outside tracked product source (such as a broken model variant, wrapper, or temporary copy in `/tmp` with a removed guard or skipped lock check), or on an existing real bug in the code it guards. Never edit tracked product source files to inject a break.
3. **Findings stay findings.** When current code violates the property, report the counterexample in the code's words. Never weaken the property or model to obtain a pass, and never edit product code unless authorized.
4. **Honest about scope.** State what is checked, exact bounds and assumptions, and what is excluded. A pass covers only the stated model or bound, never the whole system.
5. **Readable without the tool.** Express the property in one plain sentence and the harm in one plain sentence. Tell each counterexample as a short sequence of steps in the code's words. If you include a Mermaid statechart or proof diagram, derive it directly from checker output and never hide broken states, unproven gaps (`sorry`), unchecked native code, or custom axioms.
6. **Cheap and reproducible to rerun.** Provide one rerun command with a pinned or recorded tool version, fast enough (seconds, not minutes) to run on every relevant change; shrink bounds immediately if a run stalls.
7. **Kept in step with the code.** Record covered files, functions, guarded shared state, and the `Sync commit` SHA where fidelity was last confirmed.

## Save the project verification procedure

Reuse an existing project formal-verification layout when one exists.
Otherwise, save two artifacts under `verification/` (or a repository skill directory with YAML `name` and `description` frontmatter) rather than appending to the root `README.md`:

1. **A standalone runnable checker** (for example, `verification/check_<target>.py`, `verification/check_<target>.mjs`, or `verification/<target>.tla`) that exits nonzero on an invariant violation. Do not leave verification only in one-off inline shell commands.
2. **A dedicated procedure doc** (default `verification/FORMAL.md`) with these five H2 sections in order, grounded in real repository paths and commands with no placeholders:
   - `Property and harm`: plain-language promise and one-sentence harm if broken.
   - `Coverage and sync commit`: covered files, functions (`file:line`), guarded shared state, and `Sync commit: <sha>`.
   - `Tool and command`: exact tool version and single rerun command executing the standalone checker cleanly (writing scratch outputs outside tracked source).
   - `Bounds and assumptions`: exact bounds, assumptions, and what remains uncovered.
   - `Interpreting failures`: how to replay a counterexample step-by-step against real code, update from source before rerunning, re-prove ability to fail on an isolated variant, and advance `Sync commit` only after confirming fidelity at the new commit.

If the task is read-only, keep the checker design and procedure in the task report instead of writing repository files.

## Prove before handoff

Follow the generated procedure once as a cold reader would:

1. When current code passes, run the check against an isolated broken variant outside tracked product source (a broken model variant, wrapper, or temporary copy in `/tmp`) that violates the guarded property and confirm the check catches it. Never edit tracked product source files to test a break.
2. Remove the temporary broken variant completely.
3. Rerun the command against the untouched codebase and confirm it returns to baseline (passing, or failing only on findings you will report).

If the procedure misses the break or a step fails to run, fix the procedure or verification, not product source.
Confirm no scratch files or tool caches remain in tracked source.

## Maintain after code changes

A formal check that keeps passing on stale code looks like proof while checking code that no longer exists.
When covered code changes outside this procedure (merges, refactors, or accumulated commits), follow [maintain formal verification](references/maintain-formal.md) to diff from `Sync commit`, update from code rather than results, re-prove failure detection, and classify each failure as verification drift or a real bug.

## Report

State clearly:

- What invariant was verified, why it matters, and which files/functions it covers.
- Which tool and version you used, why it fits the question, and the exact bounds and assumptions.
- The single rerun command and the `Sync commit` SHA.
- The mutation break used to prove the check can fail.
- Any findings in plain words: counterexample steps in code terms, real-code replay result, and 1-sentence harm.
- What remains uncovered. Suggest 1–2 high-harm runner-up targets when warranted, and when you chose the target via discovery, briefly note which low-risk categories (such as CRUD, UI, or pure utilities) were skipped.
