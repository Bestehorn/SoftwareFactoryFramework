# DevOps / IaC review — design iteration 01 (issue #182)

### O1 — Operability says "nothing is deployed", and a rollback doubles every per-host hook
Severity: B
Location: design.md § Operability; § D6 (the UB-3 paragraph); § Documentation to update (`src/hooks/MIGRATION.md` §8)
Defect: The change reaches every installed project through a release and `prompts/update.txt`, but nothing states its rollback. An older release recognises only its own `LAUNCHER` (`hooks._is_launcher_hook`: `LAUNCHER in hook[FIELD_ARGS]`). After the promotion is reverted, the gitignored `.claude/settings.local.json` keeps this release's entries. The older `per_host_check` no longer sees them, so its selftest prints the remedy `registration --local`. That command keeps the new entries (`_without_marked_hooks` removes only what `_is_marked_hook` matches) and appends its own. On a `python3` host neither copy steps aside (`_steps_aside`). Both start on every event ("matching hooks run in parallel", code.claude.com/docs/en/hooks), and the older `per_host_check` and `local_registration_check` each see one entry per event and pass.
Material-because: regression — after a rollback every gate runs twice, concurrently, on a `python3` or no-commit host, while `registration --check` and `selftest` report the install clean.
Proposed-edit: replace § Operability with "Rollout: a release, then `prompts/update.txt` (D6). Rollback: revert the promotion. An older release does not recognise this `LAUNCHER`, so before its `registration --local` runs, delete the framework's `--per-host` and `--no-commit` entries from the local settings file. An unusable record: the launcher and the hook runtime resolve as for a directory that is not configured and print nothing (AC-3.3); the listed scripts and the git hooks refuse and name the record (AC-3.1, AC-3.2). The end-to-end check runs in CI (`installer-e2e`)." Also append to the `MIGRATION.md` §8 bullet: "; after a rollback, remove this release's per-host and no-commit entries before the older `registration --local` runs".

### O2 — No CI job runs the Windows arm of D10
Severity: C
Location: design.md § Testing strategy (row `test/test_framework_root_agreement.py`); § D10
Defect: `test/` runs only in the `verify` job (`ubuntu-latest`), and the Windows leg of `installer-e2e` collects only `test/e2e_installer/e2e_*.py`. So the git hooks' `[A-Za-z]:/*` + `OS=Windows_NT` acceptance and the `/c/…` comparisons run only in a developer's local Windows run. The launcher and both resolvers do run on Windows in CI, through E2E steps 3–5.
Proposed-edit: append to the row: "CI runs it on Linux (`verify`); its Windows rows run in the local paired run on Windows, captured as evidence."

### O3 — The new hook-suite module ships into two installed trees; "no new file ships" is inaccurate
Severity: C
Location: design.md § Testing strategy (row `src/hooks/tests/test_framework_root.py`); § Documentation to update (the `templates/README.md` line)
Defect: `src/hooks/` ships whole to `.claude/hooks/` and to `.kiro/hooks-bin/` (`framework_installer/layout.json`), and `scripts/toolchain_manifest.py` `LAYOUT` maps it into this repository's toolchain at the next promotion. `src/payload/` does not exist in either tree, and the update's "Prove it" step runs that suite (`python -m pytest .claude/hooks/tests`). The row does not say where the module takes the accessor from. Separately, the `src/payload/` `LAYOUT` row maps `src/payload/test/test_memory_compile_root.py` to `test/test_memory_compile_root.py` unless the promotion adds a `not_installed` entry for it. Every other product-only payload test already has one in `config/toolchain.json`.
Proposed-edit: in the row, add "the accessor from either layout, as `test_delivery_gates.ACCESSOR_SOURCES`". Restate the `templates/README.md` line as "no new row and no new shipped script; the new hook-suite module ships with `src/hooks/`, and the next promotion gives `src/payload/test/test_memory_compile_root.py` a `not_installed` entry".

### O4 — Residual: with an unusable record, a companion target has every gate inert and no trace
Severity: C
Location: design.md § D6 (bullet "Unusable record → `d`"); requirements.md § Residuals
Defect: The launcher falls back to `<target>/.claude/hooks/hooks.py`. A companion target (#174) holds no such file, so the launcher exits 0 on every event and logs nothing. The operator learns of the problem only from a refused commit or a refused script.
Proposed-edit: in Residuals, extend the #174 line with "and how an operator learns that the record is unusable when the target holds no dispatcher".

### O5 — Residual: remedy text built on `Host.hooks_dir` names a file the target lacks
Severity: C
Location: design.md § D5 (the paragraph on what stays in the project directory)
Defect: `gate_no_sleep` tells the agent to run `python {ctx.host.hooks_dir}/wait_for.py`, a path relative to the project directory. Neither D5 table lists it, and with a usable root `wait_for.py` lives under the root.
Proposed-edit: add to D5's list of what stays: "remedy text naming `Host.hooks_dir` (`gate_no_sleep`'s `wait_for.py`) stays relative; #174".

### O6 — D6 cites update steps by number without naming the list
Severity: D
Location: design.md § D6 (the UB-3 paragraph)
Defect: "step 6" and "step 8" are items of `prompts/update.txt` § "The memory compile". Step 6 of the main list is "Run the memory compile", and its step 9 runs `registration --local`.
Proposed-edit: "items 6 and 8 of `prompts/update.txt` § The memory compile re-paste the block and require `registration --check` to exit 0; its step 9 runs `registration --local` on every machine".

## Checked, no finding
- Promotion: no new shipped script (D3, DL-007). `.claude/hooks/` and `.githooks/` change only by promotion. The agreement test and `e2e_framework_root.py` are outside `toolchain_manifest.INSTALLABLE_TREES`.
- Forward registration: `PREVIOUS_LAUNCHERS` in `_is_launcher_hook`, `_is_dispatcher_entry` and `_launch_event` lets the new `registration --local` remove old marked hooks, and the update re-pastes and re-registers. No `CONTRACT_VERSION` bump is owed: no state field or gate vocabulary changes (`MIGRATION.md` §3). The selftest's scratch projects hold no `.git`, so they are unaffected.
- Rollback with a record present: the older launcher, hooks, scripts and git hooks all ignore the record, so they still agree with each other.
- E2E in CI: `installer-e2e` runs on `pull_request` and on `push` to main, on both OSes. `pytest.ini` (`python_files = e2e_*.py`) collects the new module, so no CI file changes. In step 3 the wrapper refuses at `_load_token` (no credentials in the root) before `_detect_repo` or any network call.
- Git hooks on Linux and Git for Windows: D10 uses only `tr` and `sed -E`. Its `|| ROOT_VALUE=""` holds under `set -euo pipefail` (pre-commit) and `set -uo pipefail` (pre-push). `OUTAGE_MARKER` is unchanged (UB-5).
- IaC/CDK: none involved.

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
A=0 B=1 C=4 D=1
