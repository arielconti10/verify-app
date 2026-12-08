# Choose a formal verification tool

Match the tool to the failure mode using **machine-checked exhaustive or mathematical** verification only.
Do not substitute randomized property-based testing or fuzzing (`Hypothesis`, `fast-check`, `proptest`, `go test -fuzz`) **or a hand-written prose/manual proof** under the name of formal verification — sampling random runs does not prove bugs are absent, and a hand-written proof is not machine-checked.

## Decision matrix

| Question | Formal tool | What a pass establishes | Key limits to report |
| --- | --- | --- | --- |
| Can concurrent actors, retries, leases, crashes, or message reorderings reach a bad state? (Works for **any** language, including TypeScript, Python, Go, Rust, Java) | **TLA+ with TLC** (or Apalache / SPIN / Alloy) | Every reachable state and interleaving within stated constants and bounds satisfies every `INVARIANT` and `PROPERTY`. | Covers the abstracted model and constant bounds, not unmodeled runtime details; replay every counterexample against real code. |
| Can a small finite in-memory state machine reach a bad state in real code (without needing a separate modeling language)? | **Exhaustive bounded BFS/DFS explorer** in the repo's language (zero random sampling) | 100% of reachable states and action sequences up to the exact stated depth and domain bounds satisfy every invariant directly on the real code. | Exhaustive only within the stated finite depth, actors, and values; larger domains stay uncovered. |
| Does real code or a constraint system obey safety, arithmetic, panic-freedom, or policy invariants for all inputs up to a bound? | **Kani** (Rust), **CBMC / ESBMC** (C/C++), **Dafny**, or **Z3 / SMT-LIB** (any language) | Every input within loop, bitwidth, or symbolic bounds obeys every assertion. | Loop unwind bounds, stubbed externals, and unmodeled I/O stay outside the guarantee. |
| Must a core invariant hold for all sizes with no finite bound? | **Lean 4** (or Rocq/Coq) | Machine-checked mathematical proof for arbitrary sizes under stated axioms. | Covers the formalized definition; flag any `sorry`, open goal, unchecked native evaluation (`native_decide`), or custom axiom as an audit finding. |

## Missing tools and installation

Check what is already installed (`tlc` or `java` + `tla2tools.jar`, `z3`, `kani`, `cbmc`, `lean`) before choosing.

| Tool | Typical install command (macOS / Linux) |
| --- | --- |
| **TLA+ / TLC** (any language) | Java (`mise use -g java@temurin-21` or `brew install openjdk`) + `tla2tools.jar` from `tlaplus/tlaplus` releases |
| **Z3** (SMT solver, any language) | `brew install z3` or `apt-get install z3` (and optionally `z3-solver` for Python bindings) |
| **Kani** (Rust) | `cargo install --locked kani-verifier && cargo kani setup` |
| **CBMC** (C/C++) | `brew install cbmc` or `apt-get install cbmc` |
| **Lean 4** (unbounded proofs) | Install `elan` (`curl https://elan.lean-lang.org/elan-init.sh -sSf \| sh`) |

Follow this rule whenever the required tool is missing:

1. **Offer to install:** tell the user which formal tool fits the invariant, why it is needed, and the exact install command. Ask before installing unless installation is already authorized.
2. **If the user declines (or installation is prohibited):**
   - If an already-installed formal solver (such as `z3`) or a **100% exhaustive** bounded BFS/DFS state-space check (visiting every reachable state within a stated finite bound — zero random sampling) genuinely answers the exact question, you may run that and state its exact finite bound.
   - Otherwise, **stop cleanly as `blocked` without writing a manual proof file (such as `PROOF.md`), state clearly that machine-checked formal verification is not possible without installing the required tool, and include the exact install command** (for example, `elan` for Lean 4). You may note in one sentence that randomized property-based testing is a separate, non-formal testing option if they want fuzzing instead, without running or labeling it as formal verification.

## Reproducibility rules

- Pin or record the exact tool version (for example, TLC/Java version, Z3 version, Kani version, Lean `lean-toolchain`, or runtime version).
- Wrap invocation in one command that writes scratch states, build caches (such as `.lake/` or `states/`), and traces outside tracked source files.
- Keep default bounds small enough for routine reruns on relevant changes (seconds, not minutes); document larger bounds separately if needed for deep sweeps.

## Human-readable evidence and diagrams

Reviewers should not need to read TLA+, SMT-LIB, or tactic scripts to act on a result:

- **Counterexamples:** rewrite every checker trace into numbered steps using the repository's real function names, state names, and external effects. Replay every model counterexample against the real code (via a test or live repro) before calling it a product bug; if a step cannot happen in real code, fix the model first.
- **Diagrams:** when drawing a Mermaid statechart or lemma/proof graph for stakeholders, generate it from checker output rather than sketching from memory. Preserve soundness:
  - Never collapse a state that always violates an invariant into one that only sometimes violates it.
  - Never hide a bug path, failing step, `sorry`, open goal, unchecked native evaluation, or custom axiom.
  - Disclose any simplified or omitted benign transitions alongside the diagram.
