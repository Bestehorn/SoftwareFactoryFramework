# Design — issue #181: register and check the hook gates from the local settings file

Requirements: `requirements.md` (AC-1.1..AC-4.2, UB-1, UB-2). Decisions: DL-001..DL-012.

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-27 — the operator (the ask of parent #166, which issue #181 carries)
>
> Split 166 into child issues using the issue intake agent

> ## 2026-12-27 — the operator (starting this run)
>
> /auto-work

## Overview

One component changes: `src/hooks/hooks.py`, with its tests in `src/hooks/tests/test_dispatcher.py`; § D5 also
restates text in `docs/forLLMConsumption.md` and `prompts/setup-claude.txt`. `hooklib.local_settings_file` is reused as
it is.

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
- From a linked worktree, Claude Code (v2.1.211 or later) reads the local file at the main checkout's root. The
  exceptions are Windows, a checkout outside a git repository, a repository root that is the home directory, and a
  root, `.git` or `.claude` not owned by the user. `hooklib.local_settings_file` covers the first two
  (code.claude.com/docs/en/settings, "Where Claude Code keeps the local file in a git repository").
- The first time Claude Code writes the local file in a repository that does not already ignore it, it adds
  `**/.claude/settings.local.json` to the user's global git excludes file, which covers every repository; a file
  another tool creates is ignored only once that exclude exists (same page, "Keep personal settings out of a
  repository").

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
   event's entry of `block`. With `full`, `block` is the `hooks` object of
   `registration_block(interpreter=name, no_commit=True)` (AC-1.1). Without it, `block` is that object of today's
   per-host block, or nothing where `name` is `python`.
4. Write with `lib.write_json_atomic` only when `_canonical` of the result differs (unchanged). With `full`, an entry is
   always added, so an absent file is created.

The function writes no other file (AC-1.2) and keeps every key and every unmarked hook (UB-2). Its report names the
file, the form and the interpreter.

CLI: `_registration_command(options)` passes `full=NO_COMMIT_MARKER in options` to `_local_command` when `--local` is
present. Without `--local`, `--no-commit` stays an ignored option, as every unknown option of `registration` is today.
The module docstring gains one usage line,
`python .claude/hooks/hooks.py registration --local --no-commit  # record every entry (settings.local.json)`.
Its "THE HOOK INTERPRETER OF A HOST" paragraph gains one sentence naming the no-commit form.

### D3 — Which file registers, and `registration --check`

`_shared_file_registers(project_dir) -> bool` reads `<project>/.claude/settings.json` and needs no library:

- not a file (`path.is_file()`, as `registration_check` tests it) → `False`;
- not readable JSON, or not an object → `True`, so `registration_check` keeps reporting it with exit 2 (UB-1);
- an object → `True` exactly when an event array of its `hooks` object holds an entry `_is_dispatcher_entry` matches,
  the Glossary's framework entry: the walk of `_is_framework_entry`, with `LAUNCHER` in `args`, or
  `.claude/hooks/hooks.py` or `.claude\hooks\hooks.py` in the joined text, in place of `hooks.py`.
  `_is_framework_entry`'s wider test does not decide which file registers; it still selects the entries
  `registration_check` compares. A block pasted under an earlier `LAUNCHER` text matches neither clause, so a release
  that changes `LAUNCHER` changes which file registers for such a checkout.

`registration_verdict(project_dir) -> Tuple[int, str]` is the whole of `--check`. `_check_command` prints its report
(stdout on 0, stderr otherwise) and returns its code.

- **Committed** (`_shared_file_registers` is `True`): today's `_check_command` body runs, `registration_check` then
  `_per_host_half`, which raises 0 to 1. It is followed by `_doubled_half(project_dir) -> Tuple[bool, str]`, which
  reports every event of the local file that holds a no-commit hook and also raises 0 to 1 (AC-3.2). Its report names
  both files and two remedies: plain `registration --local`, or removing the framework entries from
  `.claude/settings.json`. An unmarked pasted copy of the shared block is not a no-commit hook: it is ignored here, as
  `per_host_check` ignores it today. Without the library, or on a local file `_read_local_settings` refuses,
  `_doubled_half` reports nothing; `_per_host_half` reports both cases.
- **Local** (otherwise): `lib is None` → 2, naming `LIB_ERROR`. A resolver error → 2, carrying its message, the local
  settings file and `<hook interpreter> .claude/hooks/hooks.py registration --local --no-commit` (DL-010). Otherwise
  the verdict is `local_registration_check(project_dir, interpreter)`.

`local_registration_check(project_dir, interpreter) -> Tuple[int, str]` compares the local file with the `hooks` object
of `registration_block(interpreter=interpreter.name, no_commit=True)`. It reuses `per_host_check`'s machinery, one view
per launcher hook (DL-005):

- `_per_host_entries(settings)` becomes `_launcher_views(settings, hook_test)`. `per_host_check` passes
  `_is_per_host_hook`, `_doubled_half` passes `_is_no_commit_hook`, and `local_registration_check` passes
  `_is_launcher_hook`. A per-host or unmarked launcher hook in the local file is therefore a view that differs from,
  or duplicates, the expected one.
- `_per_host_drift(key, have, want)` gains `writes`, the command its lines name. `per_host_check` passes today's text
  and `local_registration_check` the `--no-commit` command.

Every local report starts with the path `lib.local_settings_file` returned and names
`<interpreter.name> .claude/hooks/hooks.py registration --local --no-commit`. The "Nothing registers" report also names
the committed alternative: paste the block `registration` prints into `<project>/.claude/settings.json`. An unmarked
launcher hook beside the full form (a pasted copy) is AC-3.1's drift, which `--no-commit` keeps (UB-2), so its line
names removing that hook from the local file by hand. `registration_check` is unchanged.

| Case | `.claude/settings.json` | Local settings file | Exit | Report |
|---|---|---|---|---|
| Committed, current | framework entries equal `registration` | per-host record as the host needs, no no-commit hook | 0 | unchanged |
| Committed, shared drift | framework entries differ, or an event has none | no no-commit hook | 1 | unchanged |
| Committed, per-host drift | equal | per-host record missing, stale, or present on a `python` host; unreadable; or no interpreter | 1 | unchanged |
| Committed, no library | framework entries | not read | `registration_check`'s | unchanged, per-host "not checked" |
| Shared file broken | not JSON, or not an object | any | 2 | unchanged |
| Both (AC-3.2) | framework entries | a no-commit hook | 1 | both files, the events, the remedies |
| Full local, current (AC-2.1) | absent, or no framework entry | the full local registration, no other launcher hook | 0 | the local file |
| Local drift (AC-3.1, AC-4.1) | absent, or no framework entry | launcher hooks, but an event without a no-commit hook, a per-host, unmarked or duplicate hook, a stale event, or a differing field | 1 | the local file, the `--no-commit` command |
| Nothing registers (AC-4.1) | absent, or no framework entry | absent, or no launcher hook | 2 | the local file, the `--no-commit` command, the paste |
| Local file broken | absent, or no framework entry | not JSON, or of the wrong type | 2 | the file, the `--no-commit` command |
| Local, no interpreter (AC-4.1) | absent, or no framework entry | not read | 2 | the resolver's error, the local file, the `--no-commit` command spelled `<hook interpreter>` |
| Local, no library | absent, or no framework entry | not located | 2 | the library's error (the file is `hooklib`'s to locate) |

### D4 — The self-test

`_registration_line(results)` (label "settings.json registers exactly what `hooks.py registration` prints") and
`_hooks_start_line(results, interpreter)` (`LABEL_HOOKS_START`) each call `_shared_file_registers` for
`installed_project_dir()`:

- In a committed install, both lines are as today (UB-1), except that in the Both case `_registration_line` WARNs
  carrying `_doubled_half`'s report (AC-3.2).
- Otherwise `_registration_line` adds no line. `_hooks_start_line` adds `LABEL_HOOKS_START`: PASS when
  `local_registration_check` returns 0, else FAIL carrying its report (AC-2.2, AC-4.2). This holds on a `python` host
  too, where today the line passes without reading a file.

| Case (D3 rows) | `_registration_line` | `_hooks_start_line` | `selftest` exit |
|---|---|---|---|
| Committed rows, Both, Shared file broken | today, except the Both case: WARN carrying `_doubled_half`'s report (AC-3.2) | today: PASS on a `python` host, else `per_host_check` | as today |
| Full local, current | no line | PASS | 0 when the launch checks pass |
| Local drift, Nothing registers, Local file broken | no line | FAIL with the local report | 1 |
| Not installed in a project | no line | no line | as today |

With no library, no interpreter, or an interpreter that does not work, `_selftest_checks` FAILs before it reaches
`_hooks_start_line`, as today. The `selftest` docstring names the local judgement.

### D5 — Documentation

The `hooks.py selftest` item of `docs/forLLMConsumption.md` gains one sentence: a no-commit install records the whole
registration with `registration --local --no-commit`, and the checks judge it where `.claude/settings.json` holds no
framework entry.

`prompts/setup-claude.txt` Part 12.1, its two zero-failure sentences (DL-012): "The suite and the self-test must both
report zero failures." becomes "The suite must report zero failures, and the self-test does once Part 12.2's block is
pasted."; "Zero failures across every module AND the self-test is the acceptance criterion for this Part" becomes
"Zero failures across every module, and across the self-test once Part 12.2's block is pasted, is the acceptance
criterion for this Part".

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
  for both answers, with `.claude/settings.json` absent, with one holding only a project hook
  (`scripts/project_guard.py`), and with one holding only `python .claude/hooks/format_hooks.py`, which is no
  framework entry. Also run with `hooks.lib.local_settings_file` patched to return a path outside `<project>/.claude/`,
  with `.claude/settings.json` of `{not json` and of `[]`, and with one holding only an older dispatcher-path entry
  (both spellings of UB-1).
- `test_the_check_reports_a_registration_in_both_files` (unit). The printed block pasted into `.claude/settings.json`
  beside a file `--no-commit` wrote, then plain `local_registration`.
- `test_the_selftest_lines_follow_the_file_that_registers` (unit). `_registration_line` and `_hooks_start_line` with a
  fixed interpreter, for a committed project, the Both case, a current full local registration, a project where
  nothing registers (`.claude/settings.json` absent, or holding only `python .claude/hooks/format_hooks.py`), a
  `.claude/settings.json` of `{not json` and of `[]`, and one holding only an older dispatcher-path entry (both
  spellings of UB-1).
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
     file appears in `_file_list(main)`, which leaves out `__pycache__`;
   - each event key `registration` prints holds exactly one launcher hook in the file, which names that interpreter
     and ends with `--no-commit`;
   - spawning every PreToolUse hook with `_spawn_entry` and `BYPASS_PAYLOAD` yields exactly one exit 2 with
     `forbidden`. On the python-only PATH this also proves the hook does not step aside;
   - `--check` exits 0;
   - `selftest` exits 0 with no WARN and no FAIL line, and `LABEL_HOOKS_START` is PASS.
4. The linked worktree, after recording, on the python-only PATH (the last recording's):
   - where `lib.local_settings_file(linked)` is the file of `main` (macOS, Linux), `--check` in `linked` exits 0;
   - elsewhere (Windows, where it is the worktree's own file), `--check` exits non-zero, and both `--check` and
     `selftest` name that file and `registration --local --no-commit`.

## Correctness Properties

All rows are example tests: no criterion ranges over an input domain beyond the two interpreter names, which the
tests enumerate.

- **AC-1.1** — `test_the_no_commit_registration_records_the_full_form`:
  - for each answer, the no-commit block equals the shared block `registration_block()` with each hook's `command` set
    to the answer and `--no-commit` appended to its `args` (an `_as_no_commit` helper beside `_as_per_host`, asserted
    as `test_the_per_host_block_differs_only_by_command_and_marker` asserts the per-host block);
  - from an absent file, the file's `hooks` object equals that derived block; from `_local_settings_before` plus a
    per-host record, the written file equals `_local_settings_before`'s content with the derived block's entry
    appended to each event (the `written == expected` oracle of `_check_writes_then_removes`);
  - a second run makes no `write_json_atomic` call (`_WriteSpy`).

  Also E2E step 3, with the real resolver.
- **AC-1.2** — E2E step 3: no tracked file changes, and the only path `_file_list` adds, `__pycache__` left out, is
  the local settings file.
- **AC-2.1** — `test_the_check_judges_the_full_local_registration`: exit 0 on a current full local registration, with
  `.claude/settings.json` absent and with each variant holding no framework entry, and on a local file that also holds
  `_local_settings_before` without its pasted copy (`env`, `permissions`, non-launcher project hooks, malformed
  entries). Also E2E step 3.
- **AC-2.2** — `test_the_selftest_lines_follow_the_file_that_registers`: `LABEL_HOOKS_START` is PASS and
  `_registration_line` adds no line. Also E2E step 3: exit 0, no WARN, no FAIL.
- **AC-3.1** — E2E step 3: exactly one launcher hook for each event across both files, and exactly one blocking
  PreToolUse spawn, on both PATHs. `test_the_check_judges_the_full_local_registration`: a pasted copy beside the full
  form is "Local drift", its report naming that hook's removal by hand.
- **AC-3.2** — `test_the_check_reports_a_registration_in_both_files`, for both answers:
  - exit 1, and the report holds both paths and `_doubled_half`'s own remedy, removing the framework entries from
    `.claude/settings.json`;
  - exit 0 after plain `local_registration`;
  - with the answer `python`, exit 0 when the local file holds only an unmarked copy of the shared block (judged as
    today).

  Also `test_the_selftest_lines_follow_the_file_that_registers`: in the Both case `_registration_line` WARNs carrying
  that report.
- **AC-4.1** — `test_the_check_judges_the_full_local_registration`:
  - each failing Local row exits with its table code, including where `.claude/settings.json` holds only
    `python .claude/hooks/format_hooks.py`;
  - "Local drift" is reached by removing one event, by a per-host record alone, and by the form recorded for `python3`
    judged with `python`;
  - each report of the Local drift, Nothing registers and Local file broken rows holds
    `str(lib.local_settings_file(project))`, or the patched path, and `registration --local --no-commit`;
  - with `.claude/settings.json` absent, the "Local, no interpreter" row exits 2 under `_raising`, its report holding
    `NOT_FOUND`, the local file and `registration --local --no-commit`; the "Local, no library" row exits 2 with
    `LIB_ERROR_TEXT` with `hooks.lib` set to `None`.

  Also E2E steps 2 and 4.
- **AC-4.2** — `test_the_selftest_lines_follow_the_file_that_registers`: with nothing recorded, and
  `.claude/settings.json` absent or holding only `python .claude/hooks/format_hooks.py`, `LABEL_HOOKS_START` FAILs
  naming the file and the command, for `python` and for `python3`. Also E2E step 2, on the python-only PATH.
- **UB-1** — the unchanged rows listed above, and `test_the_selftest_judges_the_per_host_record` with the paste, which
  keeps today's marks. In the committed case of `test_the_selftest_lines_follow_the_file_that_registers`, both lines
  are decided as `registration_check` and `per_host_check` decide them. With `.claude/settings.json` of `{not json`
  and of `[]`, `_registration_line` WARNs naming `settings.json`, `_hooks_start_line` reports as today (PASS for
  `python`), and `_main(CHECK_ARGV)` exits 2 with a report naming `settings.json` and not `--no-commit`. With
  `.claude/settings.json` holding only an older dispatcher-path PreToolUse entry, once as `command`
  `python .claude/hooks/hooks.py pre-tool-use` and once as `command` `python` with `args`
  `[".claude\\hooks\\hooks.py", "pre-tool-use"]`, `_registration_line` WARNs and `_main(CHECK_ARGV)` exits 1, each
  report holding `an older command form` and not `--no-commit`; both spellings are cases of
  `test_the_check_judges_the_full_local_registration` and `test_the_selftest_lines_follow_the_file_that_registers`.
- **UB-2** — `test_local_registration_writes_removes_and_preserves`, unchanged, and the preserving half of
  `test_the_no_commit_registration_records_the_full_form`, which asserts:
  - every item of `_local_settings_before` survives both forms. This includes the pasted copy of the shared entry, the
    project hooks whose `args` end with `MARKER` or with `NO_COMMIT_MARKER` but hold no launcher (the second added to
    `_local_settings_before` beside the first), the malformed entries, and a project hook added beside a marked hook;
  - with the shared block pasted into `.claude/settings.json` and `_local_settings_before` as the local file,
    `--check` for the answer `python` exits 0;
  - refused files stay byte for byte.

## Security Considerations

The change writes hook entries that the harness executes, so their content is the security question.

- Every field comes from constants of `hooks.py` (`LAUNCHER`, `INTERPRETER_FLAGS`, `REGISTRATION_TIMEOUTS`,
  `NO_COMMIT_MARKER`, the gates' `TOOLS`) and from the resolver's answer, which is one of `hooklib.HOOK_INTERPRETERS`.
- Nothing from the local file or the payload enters an entry; the existing `_read_local_settings` reads the local file.
- The checks now FAIL a checkout whose `.claude/settings.json` holds no framework entry and whose local settings file
  leaves an event without a launcher hook (AC-4.2), on a `python` host too. They judge the `hooks` value only; a
  `disableAllHooks` setting is not judged (code.claude.com/docs/en/hooks, `disableAllHooks`).

## Operability

The change ships through a release and its promotion (`project-specific.md`). It logs nothing new, and its reports go
to stdout/stderr as today.

- Verdicts that change for a checkout whose `.claude/settings.json` holds no framework entry, until
  `registration --local --no-commit` runs: `selftest` FAILs `LABEL_HOOKS_START` where nothing registers on a `python`
  host and where the local file holds only the per-host record on a `python3` host (today both PASS with one WARN).
  `--check` exits as the Local rows of the D3 table: 2 where `.claude/settings.json` holds no framework entry and
  nothing registers (today 1), and 1 where it is absent and the local file holds only the per-host record (today 2).
  `prompts/setup-claude.txt` Part 12.1 runs the self-test before Part 12.2's paste, so § D5 restates its two
  zero-failure sentences.
- Rollback: run plain `registration --local` with this release before an older one is installed; it removes the
  no-commit form. An older release's `registration --local` keeps no-commit hooks, its checks do not read them and its
  dispatcher still runs them, so after a downgrade they are removed from the local settings file by hand.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `local_registration(full=True)`, `registration_block(no_commit=True)`, `_registration_command` | `test_the_no_commit_registration_records_the_full_form`; E2E |
| AC-1.2 | `local_registration` | E2E |
| AC-2.1 | `registration_verdict`, `local_registration_check` | `test_the_check_judges_the_full_local_registration`; E2E |
| AC-2.2 | `_hooks_start_line`, `_registration_line` | `test_the_selftest_lines_follow_the_file_that_registers`; E2E |
| AC-3.1 | `local_registration_check`, `main`'s marker strip | `test_the_check_judges_the_full_local_registration`; E2E |
| AC-3.2 | `_doubled_half`, `_registration_line` | `test_the_check_reports_a_registration_in_both_files`; `test_the_selftest_lines_follow_the_file_that_registers` |
| AC-4.1 | `local_registration_check`, `registration_verdict` | `test_the_check_judges_the_full_local_registration`; E2E |
| AC-4.2 | `_hooks_start_line` | `test_the_selftest_lines_follow_the_file_that_registers`; E2E |
| UB-1 | `_shared_file_registers`, `registration_check`, `_per_host_half` | unchanged rows; `test_the_selftest_judges_the_per_host_record` |
| UB-2 | `_remove_marked_hooks`, `_add_entries` | `test_local_registration_writes_removes_and_preserves`; `test_the_no_commit_registration_records_the_full_form` |

## Residuals

- Findings-ledger rows: `gate_scoped_temp.run` writes `<project>/.claude/settings.local.json`, not the file
  `local_settings_file` names; `local_settings_file` misses the home-directory and ownership exceptions (§ Overview).
- #177 (N1): `--no-commit` in the prompts (update step 9 then `--check`, exit 2 under an older release); update.txt's
  memory-compile item 6 exit codes (a missing `settings.json` now takes the Local rows); git-excluding the local file.
- CI changes only by promotion: `verify (tests)` is Ubuntu-only and `installer-e2e` runs only `test/e2e_installer`, so
  a Windows `python.exe` launch and E2E step 4's Windows branch run only on Windows hook-suite hosts; in CI, AC-4.1's
  Windows clause rests on the patched `local_settings_file` row.
- N6: a Windows worktree stays unregistered until its own file is recorded; a macOS or Linux one reads the full
  registration but holds no `hooks.py`, so no gate runs (E2E step 1 commits the hooks, so step 4 does not model it).
- The checks do not judge `disableAllHooks`, which turns every registered hook off.

## Decisions needed

None open: DL-004 to DL-012 settle every choice this design makes.
