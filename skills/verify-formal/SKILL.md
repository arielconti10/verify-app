---
name: verify-formal
description: Formally verify high-risk invariants that tests and user-path checks rarely reach (races, retries, leases, state machines, parsers, unsafe code) and keep verification aligned as code changes. Use when creating, running, or auditing project-local formal verification checks.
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
Otherwise, pick the strongest high-harm, test-unreachable promise in the codebase, not the easiest piece to model.

## Let the question choose the tool

Read [tool selection](references/tool-selection.md) and pick the lowest-cost tool that answers the exact question:

- **Bad event ordering or concurrency interleavings:** use a model checker over a small design model. TLA+ with TLC is the default in any language.
- **Every-input code properties** (memory safety, overflow, parser bounds, data-structure invariants): use a verifier that checks the real code directly.
- **No code-level verifier exists for the language:** state that explicitly and test the real code with generated inputs (property-based or fuzz testing) rather than hand-modeling a pure function.
- **Properties that must hold at every size** (unbounded induction): use a proof assistant such as Lean 4.

Prefer a tool the repository's developers can install and rerun cleanly. Explain why you chose it.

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

Reuse an existing project formal-verification procedure when one exists.
Otherwise, create a dedicated portable procedure file in the repository's skill directory (with YAML `name` and `description` frontmatter) or in ordinary Markdown (for example, `verification/FORMAL.md`) rather than appending to the root `README.md`.
If the task is read-only, keep the procedure in the task report instead of writing repository files.

Include, grounded in real repository paths and commands with no placeholders:

- **Scope and property:** plain-language promise, harm if broken, bounds, and assumptions.
- **Coverage record:** covered files, functions, guarded state, and `Sync commit` SHA.
- **Tool and command:** exact version requirement and single command to run the check cleanly (writing scratch outputs outside tracked source).
- **Interpreting failures:** how to replay a counterexample step-by-step against real code to distinguish a real bug from a modeling error.
- **Update discipline:** update the verification from source before rerunning, re-prove ability to fail after edits, and advance `Sync commit` only after confirming fidelity at the new commit.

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
- What remains uncovered. Suggest a second target only when a close runner-up clearly warrants one.
