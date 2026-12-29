# Design — issue #181: register and check the hook gates from the local settings file

Requirements: `requirements.md` (AC-1.1..AC-4.2, UB-1, UB-2). Decisions: DL-001..DL-006.

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-27 — the operator (the ask of parent #166, which issue #181 carries)
>
> Split 166 into child issues using the issue intake agent

> ## 2026-12-27 — the operator (starting this run)
>
> /auto-work

## Overview

One component changes: `src/hooks/hooks.py`. `hooklib.local_settings_file` is reused as it is.

- `registration --local --no-commit` records the full local registration. Its entries are the shared block's entries
  with `command` set to the hook interpreter's name and the trailing marker `--no-commit` (DL-004). `main` strips that
  marker, and a hook carrying it never steps aside. Plain `registration --local` keeps recording the per-host record.
  Each form removes only the hooks either marker identifies, so one run switches the file from one form to the other,
  and an unmarked copy of the shared block pasted into the file stays (UB-2).
- `registration --check` and `selftest` first decide which file registers (DL-002). A `.claude/settings.json` holding
  a framework entry is a committed install, judged as today (UB-1), plus the both-files check (AC-3.2, DL-003).
  Otherwise the local settings file must hold the full local registration (AC-2, AC-4).

Claude Code facts relied on:

- An exec-form hook is spawned as `command` resolved on `PATH`, with `args` as the argument vector.
- The same handler defined in more than one settings file "runs once" (code.claude.com/docs/en/hooks).
- From a worktree, Claude Code reads the local file at the main checkout's root, except on Windows.
- Claude Code keeps that file out of git only when Claude Code itself creates it (code.claude.com/docs/en/settings,
  "Where Claude Code keeps the local file in a git repository", "Keep personal settings out of a repository").

## Design

### D1 — The forms in the local settings file

A full local entry (one per event key `registration_block()` holds, with a matcher only where `tool_matcher` returns
one):

```json
{"matcher": "<tool_matcher(event)>",
 "hooks": [{"type": "command", "command": "<hook interpreter name>",
            "args": ["-I", "-X", "utf8", "-c", "<LAUNCHER>", "<event>", "--no-commit"],
            "timeout": "<REGISTRATION_TIMEOUTS[event]>"}]}
```

The per-host form is today's: the same entry ending with `--per-host`, written only where the interpreter is not
`python`.

New constants: `NO_COMMIT_MARKER = "--no-commit"` (the marker, also the option's name) and
`NO_COMMIT_REGISTRATION = "registration --local --no-commit"`, appended to `SUBCOMMANDS`.

Hook predicates:

- `_is_launcher_hook(hook)`: a dict whose `args` is a list holding `LAUNCHER`.
- `_is_per_host_hook(hook)`: today's test, restated as a launcher hook whose `args` end with `PER_HOST_MARKER`.
- `_is_no_commit_hook(hook)`: a launcher hook whose `args` end with `NO_COMMIT_MARKER`.
- `_is_marked_hook(hook)`: either of the two.

`registration_block(project_dir_placeholder, interpreter=None, no_commit=False)` gains `no_commit`. With `True`,
`command` is `interpreter or SHARED_INTERPRETER` and the args end with `NO_COMMIT_MARKER`, whatever the interpreter. The
default gives every caller today's block.

`main` strips a trailing `NO_COMMIT_MARKER` from an event's argv, as it strips `PER_HOST_MARKER`. The strip happens only
after the `selftest`, `version`, `registration` and `interpreter` branches, so `registration --local --no-commit`
reaches `_registration_command` whole. Only `PER_HOST_MARKER` leads to `_steps_aside`, so a no-commit hook always
dispatches.

### D2 — Recording: `local_registration(project_dir, interpreter, full=False)`

1. Read the file `lib.local_settings_file(project_dir)` names, with `_read_local_settings` (unchanged).
2. Remove every marked hook. `_without_per_host_hooks` and `_remove_per_host_hooks` become `_without_marked_hooks` and
   `_remove_marked_hooks`, using the predicate `_is_marked_hook`. Today's rule for containers the removal empties
   stays: an emptied entry, event array or `hooks` object is dropped, and an entry that is not an object, or whose
   `hooks` is not an array, is kept as it is. Plain `--local` thus removes no-commit hooks as well as its own;
   `--no-commit` removes per-host hooks as well as its own. Unmarked launcher hooks stay.
3. Add entries. `_add_per_host_entries(settings, name)` becomes `_add_entries(settings, block)`, which appends each
   event's entry of `block`. With `full`, `block` is `registration_block(interpreter=name, no_commit=True)` (AC-1.1).
   Without it, `block` is today's per-host block, or nothing where `name` is `python`.
4. Write with `lib.write_json_atomic` only when `_canonical` of the result differs (unchanged). With `full`, an entry is
   always added, so an absent file is created.

The function writes no other file (AC-1.2) and keeps every key and every unmarked hook (UB-2). Its report names the
file, the form and the interpreter.

CLI: `_registration_command(options)` passes `full=NO_COMMIT_MARKER in options` to `_local_command` when `--local` is
present. Without `--local`, `--no-commit` stays an ignored option, as every unknown option of `registration` is today.
The module docstring gains one usage line,
`python .claude/hooks/hooks.py registration --local --no-commit  # record the whole registration (settings.local.json)`.
Its "THE HOOK INTERPRETER OF A HOST" paragraph gains one sentence naming the no-commit form.

### D3 — Which file registers, and `registration --check`

`_shared_file_registers(project_dir) -> bool` reads `<project>/.claude/settings.json` and needs no library:

- absent → `False`;
- not readable JSON, or not an object → `True`, so `registration_check` keeps reporting it with exit 2 (UB-1);
- an object → `True` exactly when an event array of its `hooks` object holds an entry that `_is_framework_entry`
  matches.

`registration_verdict(project_dir) -> Tuple[int, str]` is the whole of `--check`. `_check_command` prints its report
(stdout on 0, stderr otherwise) and returns its code.

- **Committed** (`_shared_file_registers` is `True`): today's `_check_command` body runs, `registration_check` then
  `_per_host_half`, which raises 0 to 1. It is followed by `_doubled_half(project_dir) -> Tuple[bool, str]`, which
  reports every event of the local file that holds a no-commit hook and also raises 0 to 1 (AC-3.2). Its report names
  both files and two remedies: plain `registration --local`, or removing the framework entries from
  `.claude/settings.json`. An unmarked pasted copy of the shared block is not a no-commit hook: it is ignored here, as
  `per_host_check` ignores it today. Without the library, or on a local file `_read_local_settings` refuses,
  `_doubled_half` reports nothing; `_per_host_half` reports both cases.
- **Local** (otherwise): `lib is None` → 2, naming `LIB_ERROR`. A resolver error → 2, carrying its message. Otherwise
  the verdict is `local_registration_check(project_dir, interpreter)`.

`local_registration_check(project_dir, interpreter) -> Tuple[int, str]` compares the local file with
`registration_block(interpreter=interpreter.name, no_commit=True)`. It reuses `per_host_check`'s machinery, one view per
launcher hook (DL-005):

- `_per_host_entries(settings)` becomes `_launcher_views(settings, hook_test)`. `per_host_check` passes
  `_is_per_host_hook`, `_doubled_half` passes `_is_no_commit_hook`, and `local_registration_check` passes
  `_is_launcher_hook`. A per-host or unmarked launcher hook in the local file is therefore a view that differs from,
  or duplicates, the expected one.
- `_per_host_drift(key, have, want)` gains `writes`, the command its lines name. `per_host_check` passes today's text
  and `local_registration_check` the `--no-commit` command.

Every local report starts with the path `lib.local_settings_file` returned and names
`<interpreter.name> .claude/hooks/hooks.py registration --local --no-commit`. The "Nothing registers" report also names
the committed alternative: paste the block `registration` prints into `<project>/.claude/settings.json`.
`registration_check` is unchanged.

| Case | `.claude/settings.json` | Local settings file | Exit | Report |
|---|---|---|---|---|
| Committed, current | framework entries equal `registration` | per-host record as the host needs, no no-commit hook | 0 | unchanged |
| Committed, shared drift | framework entries differ, or an event has none | no no-commit hook | 1 | unchanged |
| Committed, per-host drift | equal | per-host record missing, stale, or present on a `python` host; unreadable; or no interpreter | 1 | unchanged |
| Committed, no library | framework entries | not read | `registration_check`'s | unchanged, per-host "not checked" |
| Shared file broken | not JSON, or not an object | any | 2 | unchanged |
| Both (AC-3.2) | framework entries | a no-commit hook | 1 | both files, the events, the remedies |
| Full local, current (AC-2.1) | absent, or no framework entry | the full local registration, no other launcher hook | 0 | the local file |
| Local drift (AC-4.1) | absent, or no framework entry | launcher hooks, but an event without a no-commit hook, a per-host, unmarked or duplicate hook, a stale event, or a differing field | 1 | the local file, the `--no-commit` command |
| Nothing registers (AC-4.1) | absent, or no framework entry | absent, or no launcher hook | 2 | the local file, the `--no-commit` command, the paste |
| Local file broken | absent, or no framework entry | not JSON, or of the wrong type | 2 | the file, the `--no-commit` command |
| Local, no interpreter or library | absent, or no framework entry | not read | 2 | the resolver's or the library's error |

### D4 — The self-test

`_registration_line(results)` (label "settings.json registers exactly what `hooks.py registration` prints") and
`_hooks_start_line(results, interpreter)` (`LABEL_HOOKS_START`) each call `_shared_file_registers` for
`installed_project_dir()`:

- In a committed install, both lines are exactly as today (UB-1).
- Otherwise `_registration_line` adds no line. `_hooks_start_line` adds `LABEL_HOOKS_START`: PASS when
  `local_registration_check` returns 0, else FAIL carrying its report (AC-2.2, AC-4.2). This holds on a `python` host
  too, where today the line passes without reading a file.

| Case (D3 rows) | `_registration_line` | `_hooks_start_line` | `selftest` exit |
|---|---|---|---|
| Committed rows, Both, Shared file broken | today: PASS on `registration_check` 0, else WARN | today: PASS on a `python` host, else `per_host_check` | as today |
| Full local, current | no line | PASS | 0 when the launch checks pass |
| Local drift, Nothing registers, Local file broken | no line | FAIL with the local report | 1 |
| Not installed in a project | no line | no line | as today |

With no library, no interpreter, or an interpreter that does not work, `_selftest_checks` FAILs before it reaches
`_hooks_start_line`, as today. The `selftest` docstring names the local judgement.

### D5 — Documentation

The `hooks.py selftest` item of `docs/forLLMConsumption.md` gains one sentence: a no-commit install records the whole
registration with `registration --local --no-commit`, and the checks judge it where `.claude/settings.json` holds no
framework entry.

### Error handling

No new exception class. Recording keeps `local_registration`'s contract:

- a `LocalSettingsError` or a failed write: exit 2, file untouched;
- a missing library or a resolver error: exit 2, nothing written (`_local_command`).

When checking, every condition that prevents a judgement exits 2 with a report naming its cause (D3 table).
`_shared_file_registers` raises nothing: an unreadable `settings.json` goes to the committed judgement.

## Testing Strategy

Every row lives in `src/hooks/tests/test_dispatcher.py`, where `pyproject.toml` `testpaths` collects it. CI's
`verify (tests)` job runs them (`.github/workflows/ci.yml`, `scripts/run_checks.py --group tests`), and an installed
project runs them through its `hook-suite` check.

- Unit rows run in process: fixed resolver answers come through `_answering`/`_raising` on
  `hooks.lib.hook_interpreter`, and `CLAUDE_PROJECT_DIR` is set with `monkeypatch`.
- Subprocess rows spawn the installed copy on the module's restricted PATHs (`restricted_paths`, `_run_hooks_py`,
  `_spawn_entry`, `_selftest`).

New rows:

- `test_the_no_commit_registration_records_the_full_form` (unit). Fixed answers `python3` and `python`, starting from
  an absent file and from `_local_settings_before`'s content with a per-host record added. Also covers: a second run;
  `REJECTED_LOCAL_SETTINGS`; a refused write; `main` with `registration --local --no-commit` under a resolver error;
  plain `local_registration` over the full form; and the constants and usage text.
- `test_the_check_judges_the_full_local_registration` (unit). `_main(CHECK_ARGV)` on every Local row of the D3 table,
  for both answers, with `.claude/settings.json` absent and with one holding only a project hook
  (`scripts/project_guard.py`). Also run with `hooks.lib.local_settings_file` patched to return a worktree's own file.
- `test_the_check_reports_a_registration_in_both_files` (unit). The printed block pasted into `.claude/settings.json`
  beside a file `--no-commit` wrote, then plain `local_registration`.
- `test_the_selftest_lines_follow_the_file_that_registers` (unit). `_registration_line` and `_hooks_start_line` with a
  fixed interpreter, for a committed project, a current full local registration and a project where nothing registers.
- `test_a_no_commit_install_runs_its_gates_from_the_local_file` (subprocess). The end-to-end check below.

Changed row: `test_the_selftest_judges_the_per_host_record`. Both of its scratch projects first get a
`.claude/settings.json` holding the block that the installed copy's `registration` prints: they model the committed
install issue #96 specified. Without it, the `python` project falls in "Nothing registers" (AC-4.2) and the `python3`
project in "Local drift". Its assertions are unchanged.

Unchanged rows that pin UB-1 and UB-2:

- `test_registration_check_compares_the_pasted_block`;
- `test_registration_check_tolerates_the_projects_own_hooks`;
- `test_registration_check_runs_from_the_command_line` (its exit 2 with nothing registered is the "Nothing registers"
  row);
- `test_registration_check_reports_per_host_drift`;
- `test_without_the_library_the_per_host_commands_refuse`;
- `test_local_registration_writes_removes_and_preserves`.

### End-to-end check

The end-to-end check is `test_a_no_commit_install_runs_its_gates_from_the_local_file`, run by CI's `verify (tests)`
job. It has no human step:

1. Setup. A scratch git repository `main` gets an empty `core.hooksPath` and a fixed identity, as
   `test_hook_interpreter._git` does, and the hooks installed with `_install`. A README and `.claude/hooks/*.py` are
   committed, and `.claude/settings.json` is never created. A linked worktree `linked`, made with
   `git worktree add --detach`, holds the committed hooks.
2. Nothing recorded yet, on the python-only PATH:
   - `--check` in `main` and in `linked` exits non-zero, each report naming `lib.local_settings_file` of that checkout
     and `registration --local --no-commit`;
   - `selftest` in `main` FAILs `LABEL_HOOKS_START` with the same naming and exits 1.
3. Recording, first on the python3-only PATH, then on the python-only PATH. `registration --local --no-commit` runs in
   `main` with that PATH's interpreter and exits 0. Then:
   - around the call, `git status --porcelain --untracked-files=no` stays empty, and no path but the local settings
     file appears in `_file_list(main)`;
   - the file's PreToolUse event holds exactly one launcher hook, which names that interpreter and ends with
     `--no-commit`;
   - spawning every PreToolUse hook with `_spawn_entry` and `BYPASS_PAYLOAD` yields exactly one exit 2 with
     `forbidden`. On the python-only PATH this also proves the hook does not step aside;
   - `--check` exits 0;
   - `selftest` exits 0 with no WARN and no FAIL line, and `LABEL_HOOKS_START` is PASS.
4. The linked worktree, after recording:
   - where `lib.local_settings_file(linked)` is the file of `main` (macOS, Linux), `--check` in `linked` exits 0;
   - elsewhere (Windows, where it is the worktree's own file), `--check` exits non-zero, and both `--check` and
     `selftest` name that file and `registration --local --no-commit`.

## Correctness Properties

All rows are example tests: no criterion ranges over an input domain beyond the two interpreter names, which the
tests enumerate.

- **AC-1.1** — `test_the_no_commit_registration_records_the_full_form`:
  - for each answer, the launcher views of every event equal the entry of
    `registration_block(interpreter=name, no_commit=True)`, one per event, each ending with `--no-commit`;
  - a second run makes no `write_json_atomic` call (`_WriteSpy`).

  Also E2E step 3, with the real resolver.
- **AC-1.2** — E2E step 3: no tracked file changes, and the only added path is the local settings file.
- **AC-2.1** — `test_the_check_judges_the_full_local_registration`: exit 0 on a current full local registration, both
  with `.claude/settings.json` absent and with one holding no framework entry. Also E2E step 3.
- **AC-2.2** — `test_the_selftest_lines_follow_the_file_that_registers`: `LABEL_HOOKS_START` is PASS and
  `_registration_line` adds no line. Also E2E step 3: exit 0, no WARN, no FAIL.
- **AC-3.1** — E2E step 3: exactly one launcher hook for PreToolUse across both files, and exactly one blocking spawn,
  on both PATHs.
- **AC-3.2** — `test_the_check_reports_a_registration_in_both_files`, for both answers:
  - exit 1, with both paths and `registration --local` in the report;
  - exit 0 after plain `local_registration`;
  - with the answer `python`, exit 0 when the local file holds only an unmarked copy of the shared block (judged as
    today).
- **AC-4.1** — `test_the_check_judges_the_full_local_registration`:
  - each failing Local row exits with its table code;
  - "Local drift" is reached by removing one event, by a per-host record alone, by a pasted copy beside the full form,
    and by the form recorded for `python3` judged with `python`;
  - each report holds `str(lib.local_settings_file(project))`, or the patched worktree file, and
    `registration --local --no-commit`.

  Also E2E steps 2 and 4.
- **AC-4.2** — `test_the_selftest_lines_follow_the_file_that_registers`: with nothing recorded, `LABEL_HOOKS_START`
  FAILs naming the file and the command, for `python` and for `python3`. Also E2E step 2, on the python-only PATH.
- **UB-1** — the unchanged rows listed above, and `test_the_selftest_judges_the_per_host_record` with the paste, which
  keeps today's marks. In the committed case of `test_the_selftest_lines_follow_the_file_that_registers`, both lines
  are decided as `registration_check` and `per_host_check` decide them.
- **UB-2** — `test_local_registration_writes_removes_and_preserves`, unchanged, and the preserving half of
  `test_the_no_commit_registration_records_the_full_form`, which asserts:
  - every item of `_local_settings_before` survives both forms. This includes the pasted copy of the shared entry, the
    project hook ending with the marker but holding no launcher, the malformed entries, and a project hook added beside
    a marked hook;
  - refused files stay byte for byte.

## Security Considerations

The change writes hook entries that the harness executes, so their content is the security question.

- Every field comes from constants of `hooks.py` (`LAUNCHER`, `INTERPRETER_FLAGS`, `REGISTRATION_TIMEOUTS`,
  `NO_COMMIT_MARKER`, the gates' `TOOLS`) and from the resolver's answer, which is one of `hooklib.HOOK_INTERPRETERS`.
- Nothing from the local file or the payload enters an entry; the existing `_read_local_settings` reads the local file.
- The checks now FAIL an ungated checkout that they pass today (AC-4.2), which strengthens the control.

## Operability

The change ships through a release and its promotion (`project-specific.md`). It logs nothing new, and its reports go
to stdout/stderr as today.

- The one verdict that changes for an existing install: a checkout that no file registers now FAILs `selftest` on a
  `python` host too.
- Rollback: plain `registration --local` removes the no-commit form.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `local_registration(full=True)`, `registration_block(no_commit=True)`, `_registration_command` | `test_the_no_commit_registration_records_the_full_form`; E2E |
| AC-1.2 | `local_registration` | E2E |
| AC-2.1 | `registration_verdict`, `local_registration_check` | `test_the_check_judges_the_full_local_registration`; E2E |
| AC-2.2 | `_hooks_start_line`, `_registration_line` | `test_the_selftest_lines_follow_the_file_that_registers`; E2E |
| AC-3.1 | `local_registration_check`, `main`'s marker strip | E2E |
| AC-3.2 | `_doubled_half` | `test_the_check_reports_a_registration_in_both_files` |
| AC-4.1 | `local_registration_check`, `registration_verdict` | `test_the_check_judges_the_full_local_registration`; E2E |
| AC-4.2 | `_hooks_start_line` | `test_the_selftest_lines_follow_the_file_that_registers`; E2E |
| UB-1 | `_shared_file_registers`, `registration_check`, `_per_host_half` | unchanged rows; `test_the_selftest_judges_the_per_host_record` |
| UB-2 | `_remove_marked_hooks`, `_add_entries` | `test_local_registration_writes_removes_and_preserves`; `test_the_no_commit_registration_records_the_full_form` |

## Residuals

- `gate_scoped_temp.run` writes `<project>/.claude/settings.local.json` directly, not through `local_settings_file`. In
  a macOS or Linux linked worktree its `env` block and the registration therefore land in different files. Not the
  ask: a findings-ledger row.
- `prompts/setup-claude.txt` and `prompts/update.txt` do not name `--no-commit`; the no-commit setup path is #177 (N1).
- A local settings file that `hooks.py` creates is untracked but not ignored, because Claude Code adds its exclude only
  for a file it creates itself. Excluding it is #177's install step.
- CI's `verify (tests)` job runs on Ubuntu only, so the Windows branch of E2E step 4 runs only where the hook suite
  runs on Windows (developer hosts, an installed project's `hook-suite`).
- A Windows worktree stays unregistered until its own local file is recorded (AC-4 reports it); the copy step is N6.

## Decisions needed

None open: DL-004 to DL-006 settle every choice this design makes.
