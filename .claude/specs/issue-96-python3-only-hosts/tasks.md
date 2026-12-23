# Tasks — issue #96: start every gate on hosts that have only python3

Tier: M. Inputs: `requirements.md`, `design.md`. A test task writes the rows of design § Test plan it names, by their
test names; expected strings (labels, remedies, the per-host marker, the launcher as the descriptors carry it) are the
tests' own literals.

Red for the right reason: a new `hooklib` or `hooks` attribute is read after an `assert hasattr(...)` naming it; a
subprocess case is red on its exit code or its output; a phrase case is red on the text. No red run fails on
collection.

The restricted PATHs (design § Test plan) are built by one helper in each test module that needs them, from
`sys.executable`: on POSIX a symlink per name; on Windows `sys.executable -m venv --without-pip` with only the
redirector kept as `python.exe` and/or copied to `python3.exe`. A child is spawned by the absolute path
`shutil.which(command, path=restricted)` returns, asserted inside the scratch directory.

## Wave 1 — the resolver and its helpers in hooklib

Capture, red then green: `python scripts/run_tests.py src/hooks/tests/test_hook_interpreter.py`; green adds
`src/hooks/tests/test_hook_state_lib.py src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_stop_gates.py`
(the module shape and the gates that call `write_json_atomic`).

- [ ] T1 TEST: the D1 rows — `test_the_resolver_prefers_python_then_python3` (a fake `which` that records the names
  it is asked: both → `python`; only `python3` → `python3`; a `…\WindowsApps\python.exe` alias and a real `python3` →
  `python3`; neither, or only aliases → `HookInterpreterNotFoundError`, a `HookInterpreterError`, whose message names
  both names and whose `details` maps each to what it resolved to; on Windows the names asked are `python.exe` and
  `python3.exe`, elsewhere `python` and `python3`; `HOOK_INTERPRETERS == ("python", "python3")`; an error built
  without `details` holds `None`; `is_store_alias` on an alias and a real path),
  `test_the_local_settings_file_of_a_linked_worktree` (`git init`, one commit, `git worktree add`: the main checkout's
  own file; for the worktree the main checkout's on POSIX, its own on Windows; a `.git` file holding garbage, a
  missing `commondir`, a common dir not named `.git` and a `--separate-git-dir` checkout whose git dir is named
  `.git` fall back to the project's own file; `refs_fingerprint` unchanged on the same layouts),
  `test_python_interpreter_is_unchanged`; plus `write_json_atomic(path=…, data=…, sort_keys=False)` keeps insertion
  order, the default still sorts, and with `os.replace` raising it returns `False` and leaves no temp file — Files:
  `src/hooks/tests/test_hook_interpreter.py` — Depends: none — Validates: AC-3.1, AC-3.2, UB-3, UB-4, D1
- [ ] T2 IMPL: `hooklib.py` per D1: `HOOK_INTERPRETERS`, `HookInterpreter`, `HookInterpreterError`,
  `HookInterpreterNotFoundError`, `is_store_alias`, `hook_interpreter`, `_git_dir_noexec` (split out of
  `_git_common_dir_noexec`), `local_settings_file` on both; `write_json_atomic` gains `sort_keys: bool = True` and
  removes its temp file on failure;
  the module docstring drops "resolves on PATH on every machine"; all before `selftest()`, which stays last — Files:
  `src/hooks/hooklib.py` — Depends: T1 — Validates: AC-3.1, AC-3.2, AC-4.3, UB-3, UB-4

## Wave 2 — the registration, the per-host record, the step-aside, the self-test, the Kiro builder

Capture, red then green: `python scripts/run_tests.py src/hooks/tests/test_dispatcher.py
test/test_kiro_hook_commands.py`; green adds `src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_tdd_gate.py
src/hooks/tests/test_round3.py test/test_layout.py` (the registration's other readers, the degraded install and the
Kiro descriptors' layout).

- [ ] T3 TEST: every dispatcher row of design § Test plan, in `test_dispatcher.py`:
  `test_only_the_resolver_looks_an_interpreter_up`, `test_the_per_host_block_differs_only_by_command_and_marker`,
  `test_local_registration_writes_removes_and_preserves`, `test_registration_check_reports_per_host_drift`,
  `test_a_host_without_an_interpreter_is_reported`, `test_without_the_library_the_per_host_commands_refuse`,
  `test_a_python3_only_path_starts_the_per_host_entry`, `test_a_python_only_path_starts_the_shared_entry`,
  `test_a_per_host_entry_steps_aside_on_a_both_path`, the per-host spawn added to the existing fail-open test, and
  `test_the_selftest_judges_the_per_host_record`; the existing command-line `--check` test's child gets the
  python-only PATH. `PER_HOST_MARKER == "--per-host"`; a second `local_registration` run changes nothing; each
  rejected file is byte-identical afterwards — Files: `src/hooks/tests/test_dispatcher.py` — Depends: T2 —
  Validates: AC-1.1..AC-1.5, AC-2.1..AC-2.4, AC-3.1..AC-3.3, AC-3.5, AC-5.1..AC-5.3, UB-1, UB-2, UB-5
- [ ] T4 TEST: every hook command of every `clients/kiro/agents/*.json` equals `kiro_hooks.kiro_command(<its last
  word>)`, `kiro_hooks` loaded by path from `src/hooks/` with that directory on `sys.path`; `KIRO_LAUNCHER` equals
  the literal one-line program — Files: `test/test_kiro_hook_commands.py` — Depends: none — Validates: AC-3.4
- [ ] T5 IMPL: `hooks.py` per D2–D5: the constants, `registration_block(…, interpreter=None)`, `_is_per_host_hook`,
  `_launch_fields` reading the event after the launcher, `local_registration` (per-hook removal, a failed write →
  exit 2), `per_host_check`, the step-aside in `main()`, the `--check` branch, the `interpreter` subcommand,
  `_selftest_checks` with the named labels and its new line, `_probe_interpreter` calling `lib.is_store_alias`, the
  docstring and the unknown-event message — Files: `src/hooks/hooks.py` — Depends: T3 — Validates: as T3
- [ ] T6 IMPL: `kiro_hooks.py` per D6: `KIRO_LAUNCHER`, `kiro_command`, the docstring without "`python` resolves on
  PATH" — Files: `src/hooks/kiro_hooks.py` — Depends: T4 — Validates: AC-3.4, AC-4.3

## Wave 3 — the setup prompts and the docs

Capture, red then green: `python scripts/run_tests.py test/test_setup_prompts_hook_interpreter.py`; green adds
`test/test_layout.py test/test_release_install_instructions.py test/test_toolchain_manifest.py` (the prompts' other
guards).

- [ ] T7 TEST: the text row of design § Test plan — in `prompts/setup-claude.txt` Part 6.2 and Part 12.1 and in
  `prompts/update.txt` step 9, `python3 .claude/hooks/hooks.py registration --local` appears before that part's
  `selftest`, Part 12.2 and step 9 hold it, step 9 names `every machine`; in `prompts/setup-kiro.txt` the paragraph
  holding `hooks.py interpreter` names `macOS` and `Linux` and gives the stop and the remedy, and appears before
  8A.1's `mkdir -p .kiro/agents`; no prompt, and neither the `hooklib.py` nor the
  `kiro_hooks.py` docstring, contains "resolves on PATH on every machine" or "`python` resolves on PATH" — Files:
  `test/test_setup_prompts_hook_interpreter.py` — Depends: none — Validates: AC-4.1..AC-4.3
- [ ] T8 IMPL: `prompts/setup-claude.txt` Part 6.2, 12.1 and 12.2, and `prompts/update.txt` item 6, item 8 and step 9,
  per D7 — Files: `prompts/setup-claude.txt`, `prompts/update.txt` — Depends: T7 — Validates: AC-4.1, AC-4.3
- [ ] T9 IMPL: `prompts/setup-kiro.txt` per D7 — Files: `prompts/setup-kiro.txt` — Depends: T7 — Validates: AC-4.2,
  AC-4.3
- [ ] T10 DOC: `docs/forLLMConsumption.md` (the shared registration names `python`; a host without it records
  per-host entries with `registration --local`), `src/hooks/MIGRATION.md` and `src/hooks/REVISION_NOTICE.md` where a
  statement about the registration command becomes false; the findings-ledger row for the Kiro residual through
  `python scripts/memory_compile.py ledger add` — Files: `docs/forLLMConsumption.md`, `src/hooks/MIGRATION.md`,
  `src/hooks/REVISION_NOTICE.md`, `docs/findings-ledger.md` — Depends: T5, T6, T8, T9 — Validates: none (docs)

## Verify

- [ ] T11 VERIFY: push; the CI run on the head SHA green in every job; `adversarial-verifier` plus the five lanes on
  the diff; `evidence/REPORT.md` — Depends: T1–T10
