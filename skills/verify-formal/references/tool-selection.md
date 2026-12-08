# Choose a formal verification tool

Match the tool to the failure mode. Do not pick a heavyweight prover when a small model check or property test answers the question faster and closer to real code.

## Decision matrix

| Question | Recommended tool | What a pass establishes | Key limits to report |
| --- | --- | --- | --- |
| Can concurrent actors, retries, crashes, or message reorderings reach a bad state? | **TLA+ with TLC** (or Apalache for symbolic bounds) | Every reachable state and interleaving within stated constants and bounds satisfies every `INVARIANT` and `PROPERTY`. | Covers the abstracted model and constant bounds, not unmodeled runtime details; bug paths must be replayed against real code. |
| Does real code satisfy safety, arithmetic, panic-freedom, or invariant rules for all inputs up to a bound? | **Code-level verifier** matching the language (e.g., Kani for Rust, CBMC/ESBMC for C, Dafny, Z3/SMT harness) | Every input within loop/input bounds obeys the checked assertions on the actual implementation. | Loop unwind bounds, stubbed externals, and unmodeled I/O stay outside the guarantee. |
| Does a parser, encoder, reducer, or pure algorithm uphold an invariant in a language without a code-level verifier? | **Property-based or fuzz testing** on the real code (e.g., Hypothesis, fast-check, proptest, go test fuzz) | Tested invariants hold across thousands of generated and shrunk inputs against real code. | Exhaustive only over finite small domains; does not prove absence of rare unreached inputs, so state generator bounds and seed/example counts. |
| Must a core invariant hold for all sizes with no finite bound? | **Proof assistant** (e.g., Lean 4, Rocq/Coq) | Machine-checked mathematical proof for arbitrary sizes under stated axioms. | Proof covers the formalized definition; flag any `sorry`, open goal, unchecked native evaluation (`native_decide`), or custom axiom as an audit finding. |

## Default stack ladder

Prefer tools already installed in the repository, or the zero-install fallback when extra runtimes are unavailable or package installation is prohibited:

| Stack or problem | Default tool | Zero-install fallback |
| --- | --- | --- |
| Python (stateful or pure) | `hypothesis` (`RuleBasedStateMachine` / `@given`) | Stdlib Python bounded BFS or randomized state explorer |
| TypeScript / JavaScript | `fast-check` (`fc.modelRun` / `fc.property`) | Zero-dependency Node.js bounded BFS state explorer |
| Rust | `kani` (bounded model checking) or `proptest` | `cargo test` bounded state explorer |
| C / C++ | `cbmc` or `esbmc` | Small C test driver over bounded states |
| Go | `go test -fuzz` or `rapid` | `go test` bounded state explorer |
| Cross-service / distributed protocol | **TLA+ with TLC** (when Java + TLC are installed) | Deterministic bounded BFS state explorer in the repo's language |
| Unbounded induction proof | **Lean 4** (or Rocq/Coq) | Bounded check above, stating finite-bound limits explicitly |

## Reproducibility rules

- Pin or record the exact tool version (for example, TLC/Java version, Kani version, Lean `lean-toolchain` version, or package lock version).
- Wrap invocation in one command that writes scratch states, build caches (such as `.lake/` or `states/`), and traces outside tracked source files.
- Keep default bounds small enough for routine reruns on relevant changes; document larger bounds separately if needed for deep sweeps.

## Human-readable evidence and diagrams

Reviewers should not need to read TLA+, SMT-LIB, or tactic scripts to act on a result:

- **Counterexamples:** rewrite every checker trace into numbered steps using the repository's real function names, state names, and external effects. Replay every model counterexample against the real code (via a test or live repro) before calling it a product bug; if a step cannot happen in real code, fix the model first.
- **Diagrams:** when drawing a Mermaid statechart or lemma/proof graph for stakeholders, generate it from checker output rather than sketching from memory. Preserve soundness:
  - Never collapse a state that always violates an invariant into one that only sometimes violates it.
  - Never hide a bug path, failing step, `sorry`, open goal, unchecked native evaluation, or custom axiom.
  - Disclose any simplified or omitted benign transitions alongside the diagram.
