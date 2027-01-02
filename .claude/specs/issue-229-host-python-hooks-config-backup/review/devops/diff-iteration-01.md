# DevOps review — issue #229 implemented diff, iteration 01 (head 6e6b831)

No A or B finding. What each area of the dispatch rests on:

- **The end-to-end check runs on both legs, with no human step.** Run 53238750254 (`head_sha` 250cbab, `conclusion`
  success) shows `installer-e2e (ubuntu-latest)` with `test/e2e_installer/e2e_hook_command.py ..` and
  `62 passed in 39.84s`, and `installer-e2e (windows-latest)` with `test\e2e_installer\e2e_hook_command.py ..` and
  `62 passed in 136.01s`. No skip or xfail is used in the module, `git_hook_stubs.py` or `pytest.ini`. ci.yml
  `installer-e2e` is unchanged, with `fail-fast: false` and `report` failing unless it succeeded. The judged commands
  are literals, `JUDGED_COMMIT = ("commit", "-m")` and `JUDGED_PUSH = ("push", ORIGIN, TRUNK)`, with no `-c` and no
  `--no-verify`. AC-5.2 is a scripted driver. `git diff --stat 250cbab..6e6b831` touches only spec evidence, the
  verifier report and one ledger row, so the verdict holds for the head.
- **Rollback of a setup that fails mid-way.** `enable` calls `select_command` before either mode's first write, and
  `write_record` is its last write. So no working candidate leaves `core.hooksPath` and the record untouched. A failed
  record write leaves the hooks path set, and the header then falls back to `${c:-python}`, which matches today's
  shebang. On the installer path, `write_all` raises `WriteError` naming the written paths (`naming_written`). The next
  session start then repairs the hooks path (`_repair`) and prints `SESSION_NO_COMMAND`, or records a command once one
  works (`_command_part`). A damaging write restores the file through `config.lock` and `_replace`. A failed restore
  names the copy (`MESSAGE_RESTORE_FAILED`). Rolling back to an older release is safe: its hooks and setup step never
  read `framework.gitHookCommand`, and the leftover key and copies are files git ignores.
- **Observability.** The gate hands on the child's standard output for exit 0 and 1
  (`return lib.allow(stdout=completed.stdout)`), so both `GIT HOOKS ...` lines reach the session. Its own
  timeout, start and status lines are unchanged. `test_the_gate_hands_on_both_lines_of_the_setup_child` and
  `test_the_setup_childs_probes_fit_within_its_bound` (`len(commands) * probe_bound < child_bound`) hold this. A
  command-line failure names the write, the damage, `restored` and the copy. Keys are masked (`masked_key`).
- **Promotion.** No toolchain file is in the diff. `config/toolchain.json` maps `.githooks/pre-commit` and `pre-push`
  to `templates/githooks/`. This clone runs `v2026.12.26` (`.claude/FRAMEWORK_COMMIT`), whose `.githooks/pre-commit`
  starts `#!/usr/bin/env bash` and whose toolchain holds `scripts/setup-hooks.sh` and no `scripts/setup_hooks.py`.
  So the promotion brings in the setup step, the gate and the header together. `update.txt` step 3 now says the staged
  setup step records the hook command. The removed gate names (`GIT_HOOK_INTERPRETER`, `_interpreter_line`,
  `INTERPRETER_LINE`, `which`) have no remaining reader in `src/`, `test/` or `.claude/hooks/`. Both copies are pinned
  LF (`.gitattributes`: `templates/githooks/** text eol=lf`, `.githooks/** text eol=lf`), so the `#!/bin/sh` line reaches
  git with no carriage return. `CONTRACT_VERSION` needs no bump: `src/hooks/MIGRATION.md` ties the bump to
  continuous-work contract changes, and this diff changes no registration and no gate vocabulary.

## Residuals

### C1 — The map's "once per clone" line is routed to a run that never edits it
Severity: C
Location: design.md § Residuals ("`docs/forLLMConsumption.md`'s 'once per clone' ... routed to the promotion run");
  requirements.md § Residuals
Defect: `docs/forLLMConsumption.md` (How to run) still reads "`git config core.hooksPath .githooks` (or
  `bash scripts/setup-hooks.sh`) — once per clone". The promotion removes `scripts/setup-hooks.sh` (`update.txt` step
  3, "obsolete, and the update removes it"). The map is not a `config/toolchain.json` path, so `update.txt` never
  rewrites it. No ledger row, checklist item or comment on #229 carries the item (`checklist 229` lists five items,
  none on promotion, and the four comments never mention it). The line cannot be changed now, because this clone's
  toolchain has no `scripts/setup_hooks.py` yet.
Proposed-edit: a findings-ledger row in this change:
  `python scripts/memory_compile.py ledger add --subject "map per-clone hooks line" --finding "forLLMConsumption How to
  run names git config core.hooksPath / setup-hooks.sh; after promoting #229 it is python scripts/setup_hooks.py"
  --evidence "issue-229 design.md Residuals" --why "needs the promoted setup_hooks.py; update.txt edits no map"`.

### C2 — A no-commit clone installed before #229 keeps its old hook program
Severity: C
Location: design.md C4 (`session_start`); src/payload/scripts/setup_hooks.py `_repair_no_commit`
Defect: `_repair_no_commit` copies only the mirror names the directory lacks
  (`_copy(source=hooks / HOOK_PRE_COMMIT, target=hooks / name, keep_mode=True)`) and never rewrites an existing
  `framework-hooks/pre-commit` or `pre-push`. `prompts/update.txt` names no no-commit step. So in such a clone the
  session start writes a record that the old copies (no header) never read, until `setup_hooks.py --hook-source` runs
  again. This has held for every hook-program change since #179, and the ask names no update path for no-commit.
Proposed-edit: none in this change; one findings-ledger line if the conductor routes it.

CLEAN
Verdict: READY
