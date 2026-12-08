# Verify App

A reusable skill for coding agents that verify application behavior through real user actions.

## What it does

- Discovers project startup commands, available tools, authentication requirements, and shared resources.
- Creates a project verification procedure when one is missing, keeps plain verification checks non-mutating on repository docs by default, and audits existing procedures and feature maps against drift.
- Maintains a feature map with one file per feature, sub-feature IDs, entry points, `Sync commit` tracking, and gotchas, so later runs report coverage by ID.
- Checks browser flows, CLI commands, APIs, and other public interfaces.
- Captures tamper-checked evidence with optional git checkout provenance, sub-feature labels, blank/frozen media and scroll/pathname checks, and byte/visual identical-pair rejection, separating observed results from untested claims.
- Stops only owned test sessions and processes (confirming each exited) while preserving evidence.
- Ships a companion [verify-formal](skills/verify-formal/SKILL.md) skill for invariants that user-path driving rarely reaches (concurrency races, retries, leases, state machines, parsers, and unsafe code).

Start with [SKILL.md](SKILL.md). Project setup instructions are in [references/project-setup.md](references/project-setup.md).
The feature map layout is in [references/feature-map.md](references/feature-map.md), and the drift-audit loop is in [references/maintain-verification.md](references/maintain-verification.md).
See [the product spec](SPEC.md) for scope, current capabilities, verification limits, and proposed work.

## Example output

### Verify model selection

Real screenshots from a completed local verification run. The agent opened the model menu and selected GPT 5.6 Terra.

| Before the action | After the action |
| --- | --- |
| [![Chat application with Claude Sonnet 5 selected](docs/examples/model-selection/before.png)](docs/examples/model-selection/before.png) | [![Chat application with GPT 5.6 Terra selected](docs/examples/model-selection/after.png)](docs/examples/model-selection/after.png) |
| Claude Sonnet 5 is selected. | GPT 5.6 Terra is selected. |

**Result: PASS** — the control displayed the selected model. Reloading restored the default model, as expected for this application.

- **Checked:** model menu, selection, reload behavior, and browser errors.
- **Evidence:** original 2880 × 1800 screenshots passed a fresh file validation check. Select an image for full size.
- **Cleanup:** the test browser and owned server stopped; source checks found no application edits.
- **Not tested:** sending a message, model responses, or deployed behavior. No prompt was submitted.

These images show states before and after a user action. They do not represent a code change or a video recording.
For a visual code change, the same format can compare the original and updated versions.

## Use with a coding agent

Install `verify-app` with the [skills](https://skills.sh) CLI:

```sh
npx skills add arielconti10/verify-app
```

To install both `verify-app` and the companion `verify-formal` skill (or `verify-formal` by itself):

```sh
npx skills add arielconti10/verify-app --full-depth
# or only verify-formal:
npx skills add arielconti10/verify-app --skill verify-formal
```

Or copy this repository (or `skills/verify-formal/`) into the skill directory supported by your coding agent. Keep supporting files beside each `SKILL.md`.
For agents without skill support, provide `SKILL.md` as the task instructions and make its references available.
The optional `agents/openai.yaml` files supply Codex display metadata. Other agents can ignore them.

Example requests:

- "Set up verification for this repository."
- "Audit the project verification procedure and feature map for drift."
- "Verify the changed checkout flow without submitting an order."
- "Check this CLI command and save evidence of its output."
- "Formally verify the job lease and retry state machine so a job never runs twice at once."

The procedure uses the project's existing tools and commands. It does not require a particular editor or package manager.

## Browser capture and validation

The bundled helper requires macOS or Linux, Python 3, agent-browser 0.38.1 or later, FFmpeg, and ffprobe.
It uses a fixed desktop profile: 1440 × 900 viewport, scale 2, and 2880 × 1800 output.
Video uses H.264 at 60 fps. Supported agent-browser desktop checks must use this helper, including screenshot-only checks.
Run its validator immediately before sharing and use only returned files.
Other tools and mobile capture need a declared procedure with validation checks. Missing validation remains incomplete.

See [browser evidence](references/browser-evidence.md) for commands and limits.
File validation checks media settings, integrity, optional git checkout freshness (`--checkout`), scroll/pathname framing measurements, and visual signal (warning on blank/uniform screenshots or frozen videos; pass `--reject-blank` to fail on blank screenshots). It does not prove application correctness, sharpness, or smooth motion.

## Publish evidence with GitHub CLI

The optional [publishing guide](references/publish-evidence.md) covers `gh --attach` in version 2.99 and later.
It explains upload access, Markdown URL replacement, video placement, and recovery after partial failures.

The local formatter prepares Before/After tables, previews, and standalone videos from freshly validated captures.
It rejects byte-identical and visually identical before/after pairs unless `"expect_identical": true` is explicitly set, warns on blank screenshots, frozen videos, `change`-pair scroll/pathname mismatches, and large framing shifts, carries feature/entry and git checkout provenance into the rendered section, and validates freshness when `--checkout` is passed.
It replaces one marked evidence section while preserving unrelated PR text.
For an existing PR it reads the description itself, never prints it, and publishes only with `--publish`.
PR evidence goes in the description; comments are not used as upload storage.

## Tests

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
```

Media tests require FFmpeg and ffprobe (all 67 tests and Markdown link checks run in GitHub Actions CI with FFmpeg installed). The suite reports skipped media tests if those tools are absent.

For helper coverage, install Coverage.py in a separate tool environment, then run:

```sh
python3 -m coverage run --branch --source=scripts -m unittest discover -s scripts -p 'test_*.py'
python3 -m coverage report --include='*/evidence.py,*/format_evidence.py'
python3 -m coverage xml --include='*/evidence.py,*/format_evidence.py' -o coverage/coverage.xml
```

Coverage reports are local evaluation files. They are not part of the skill bundle.
