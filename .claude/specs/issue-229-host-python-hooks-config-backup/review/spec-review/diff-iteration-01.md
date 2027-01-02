# Diff review: spec-review lane, iteration 01 (issue #229, tier M, VERIFY)

Subject: `git diff origin/main...6e6b831`, checked against requirements.md AC-1.1 to AC-5.2 and UB-1 to UB-6 and
design.md C1 to C7. The changed paths are those of design § Files, plus the spec directory and
`docs/findings-ledger.md` (task F.1 step 4). No toolchain path and no `layout.json` is touched.

### D1 — the `--help` description still names only the hooks path
Severity: D
Location: `src/payload/scripts/setup_hooks.py` `_parser` (the `description` of the `ArgumentParser`)
Defect: The description reads "Point this clone's local core.hooksPath at the tracked hooks in .githooks or, in a
no-commit install, at the framework hook directory <git common dir>/framework-hooks." Since C4, every form also
selects and records the command the git hooks start with. The module docstring's first line, USAGE and the
`--session-start` help were restated to say so, but `--help` still describes the old step.
Material-because: wording. Design C4 lists the docstring, USAGE, FILES and EXIT CODES, and task 2.6 adds only the
`--session-start` help, so no criterion requires this sentence.
Proposed-edit: end the description with ", and record the Python command the git hooks start with in the local
framework.gitHookCommand."

## Residuals

None new. The verifier's O1 (on Linux no assertion sees `_drop_lock`'s close) and the nine residuals of
requirements.md and design.md already have their findings-ledger rows, or are routed to the promotion run, in this
diff (`docs/findings-ledger.md`).

## Traced without a finding

- AC-1.1, AC-1.2, AC-1.3, AC-3.1: `enable` gets the common directory. It returns `skipped` before any selection for
  a no-commit install given no hook source. Otherwise `select_command(search_path=process_search_path())` runs before
  either mode's checks and writes, and `write_record` (`--replace-all`) comes last. `probe` follows the C2 table in
  its order. `STORE_ALIAS_MARK in path` is `hooklib.is_store_alias` verbatim. `command_lines` ends with `LINE_COMMAND`.
  `NoHookCommandError`'s message joins every `<name>: <did>` (DL-017). `test_install_fails_where_no_candidate_works`
  asserts the bytes are unchanged and no copy exists.
- AC-2.1, AC-2.2, UB-4: both templates' first two lines match design § The header byte for byte, and the program
  below them is unchanged except for its two docstrings. `test_the_hooks_start_with_the_recorded_command` has a
  control (no record fails the commit) on `python3_only_path`.
- AC-3.2, AC-3.3, AC-3.4, UB-6: `session_start` returns after a failed hooks-path part. Otherwise it goes on to
  `_command_part`/`_reselect`. A recorded member that is working is silent. A value that is no member is never
  probed. The recorded member's probe is reused. `SESSION_NO_COMMAND` leaves the record alone and exits 1. A failed
  read or record write gives `SESSION_FAILED`. The gate hands on `completed.stdout` for exit 0 and 1. Exit 3 is still
  allowed with no output, and every gate failure path still allows. `len(HOOK_COMMANDS) * PROBE_TIMEOUT_SECONDS` is
  below `SETUP_TIMEOUT_SECONDS`, and a test asserts it.
- AC-4.1, AC-4.2: the writes of `setup_hooks.py` are exactly `write_local`, `set_push_default` and `write_record`,
  and all three go through `_write_config`. It checks the key (`_written_key`), copies the file (`_copy_aside`),
  lists the settings (`_listed`), writes (`_answer`), then judges the damage (`_damage`: an unreadable file comes
  first, then missing keys, then keys holding other values). `_restore` follows C3 steps 1 to 4, and
  `_restored_error` gives `MESSAGE_RESTORED` or `MESSAGE_RESTORE_FAILED`, both of which name the copy. After a
  refused write the copy is removed. The messages match design § Error handling word for word.
- AC-5.1, AC-5.2: `e2e_hook_command.py` passes `PATH` only in the children's mapping (`World.on_path`). Its judged
  commit and push are plain argument lists. It asserts the record is `python3`, one pre-commit-stage call and one
  pre-push-stage call, the remote's `main`, and no foreign marker. The driver truncates `.git/config` after the
  `core.hooksPath` write. The row then asserts exit 1, the snapshot's bytes, a `restored` line, and a new copy holding
  those bytes. CI run 53238750254 on 250cbab passed both rows on both `installer-e2e` legs (verifier-report.md
  cycle 2 § 1).
- UB-1, UB-2, UB-3, UB-5: `_repair`, `_repair_no_commit` and the chain are unchanged except that `common` is passed
  through. `plan` and `--plan-only` never reach `enable`, and `test_plan_and_plan_only_write_no_git_config` asserts
  that no `config.framework-backup-*` exists.
- C5 and C6: no reader of `GIT_HOOK_INTERPRETER`, `_interpreter_line` or `INTERPRETER_LINE` remains under `src`,
  `templates`, `test`, `clients`, `prompts` or the map. The texts of both prompts, `update.txt`, `templates/README.md`
  and the map match C6. No gate description under `prompts/` still says "one line".
- Standards: the shipped code adds only standard-library imports (`re`, `collections.Counter`) and stays
  Python 3.9-safe under `from __future__ import annotations`. Every call that takes keywords passes them; the
  positional calls (`os.close`, `os.fsync`, `getattr`, `os.environ.get`) are to positional-only or overloaded
  builtins.

CLEAN (0 A, 0 B)

Verdict: READY
