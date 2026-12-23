# Standards review — issue #96 design, iteration 03 (delta)

## Iteration-02 findings

- B1 (`local_settings_file` re-implemented the common-dir reader) — RESOLVED. design.md § D1 now builds on
  `_git_common_dir_noexec(project_dir)`. What it says about the helper matches `src/hooks/hooklib.py`
  `_git_common_dir_noexec`: a relative `gitdir:` joins `project_dir`, a relative `commondir` joins the worktree's git
  dir, and an unreadable `.git` file gives `None` (`read_text` returns `""` on `OSError`), so it falls back.
- C1 (no outcome for a `False` return of `write_json_atomic`) — RESOLVED. § D3 step 4 exits 2 naming the file, which
  stays as it was. AC-1.5's added clause repeats the existing "leave the file as it was" outcome for the write path
  and adds no criterion id. The `test_local_registration_writes_removes_and_preserves` row asserts it.
- C2 (the subclass name did not show its base) — RESOLVED. `HookInterpreterError` / `HookInterpreterNotFoundError` are
  used in § D1, § D3, § D5 and the test plan. Neither artefact still contains `HookSetupError` or a bare
  `InterpreterNotFoundError`.
- D1 (a line over 120 columns) — RESOLVED. Neither requirements.md nor design.md has a line over 120 columns.
- D2 ("rejects not") — RESOLVED. It now reads "a path for which `is_store_alias` is false".

## Findings in the changed text

### D1 — a broken wrap in the `local_settings_file` paragraph
Severity: D
Location: design.md § D1 (the `local_settings_file` paragraph, "That helper already reads, without starting a process")
Defect: The phrase "reads, without starting a" sits alone on a short line, and the sentence continues on the next line.
Proposed-edit: rewrap the paragraph so the sentence "That helper already reads, without starting a process, the
`gitdir:` line ..." fills its lines like the rest of the spec.

The other changed text matches the project's rules and conventions:
- The exception pair takes `details=None` and groups under one base (`coding-standards.md` rules 5, 6, 9).
- `write_json_atomic` is called with named arguments, and its default keeps the four existing callers unchanged.
- `_is_per_host_hook` follows the naming of `_is_framework_entry`.
- `hooks._is_project_gate` and the `_install` it cites both exist (`src/hooks/tests/test_dispatcher.py` `_install`).
- The new `src/hooks/tests/test_hook_interpreter.py` follows the topic-named precedent `test_hook_state_lib.py` for
  hooklib tests.
- `tool_matcher(event, HERE)` mirrors the existing call in `hooks.registration_block`.
- The cited prompt anchors exist: setup-claude Part 6.2, Part 12.2 and "run it after installing, on every machine";
  update.txt item 6 "The hooks are Python.", item 8 "Prove it." and step 9; setup-kiro 8A.1 `mkdir -p .kiro/agents`.
- The only `shutil.which` call in a top-level hooks module is `hooks._selftest_checks`, which § D5 replaces.
  So the AST-scan row can pass.

Verdict: READY
CLEAN
