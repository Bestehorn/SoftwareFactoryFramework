# Standards review — iteration 03 (delta 23b0a64..1217470) — issue #179 (`requirements.md`, `design.md`)

## Iteration-02 items

- B1 resolved (DL-016). design.md § C4's error sentence adds `WorktreeValueError` under `SetupHooksError` ("the
  effective value before any write has the `worktree` scope, AC-1.8, AC-5.5"), which "keeps the base `stderr_line`:
  its message alone". § C4 step 3.2 and § C5 step 3.2 raise it. `NotEffectiveError` stays the read-back failure
  (§ C4 step 3.6). The class fits the hierarchy in `src/payload/scripts/setup_hooks.py`:
  - The base `SetupHooksError.__init__(message, details=None)` and `stderr_line` (returns `self.message`) are
    inherited unchanged. That meets `coding-standards.md` rules 5 and 6.
  - Only `NotEffectiveError` overrides `stderr_line` (appending `MESSAGE_OUTRANKS`), so the new class prints exactly the
    § C4 table's line `core.hooksPath is <value> from the worktree scope, which outranks any local value`.
  - The command line writes `logger.error("%s", error.stderr_line())` under `logging.basicConfig(format="%(message)s")`,
    which makes AC-1.8's "the one line" entry hold.
  - `session_start` passes `reason=error.message` to `_session_failure`, which makes the AC-5.5 entry ("one
    `SESSION_FAILED` line whose reason is AC-1.8's line") and the § C5 failure row hold.
  - The `<Thing>Error` name matches its siblings `NotAWorkTreeError`, `GitWriteError` and `NotEffectiveError`.
- C1 resolved: § C2 step 3, `hook.samefile(other_path=self.program)`.
- C2 resolved: § C4's `chained_directory` bullet and the AC-2.1 entry both name `test_both_chained_directory_rules_agree`.
  It also covers the empty value that DL-017 adds. It follows the by-path loading that `test/test_git_hooks.py` already
  uses (`importlib.util.spec_from_file_location`).
- C3 resolved: the AC-4.4 entry says "the first's `pip install` words equal those of Rule 8's Part 4 row".

Caps (`git cat-file -s` at 1217470, which is the worktree HEAD; the spec directory is clean):
- `requirements.md`: 18,237 B, under the 20,000 B cap.
- `design.md`: 57,088 B, under the 60,000 B cap.
- § Residuals: 10 lines, within `proportionality.md`'s 10.

The revision introduces no violation of a documented rule:
- The new design text names its calls with keywords (`samefile(other_path=...)`, `first_line(*, hook)`).
- No new environment variable, dependency or relative import is introduced, and no line number or measurement is
  added to the spec.
- `chained_directory` returns None for an empty value. That is an outcome, not an error, as `find_tool` returning None
  already is in the template, so `coding-standards.md` rule 5 is not engaged.
- The header DL ranges (DL-001 to DL-017) match `decisions/decision-log.md`.

## Findings

### C1 — The new status key trips `set_statuses`' existing guard as written
Severity: C
Location: design.md § Testing Strategy, **Seams** (`set_statuses` "also takes a key `python <script file name>`");
§ Test files, the `git_hook_stubs.py` entry
Defect: `test/git_hook_stubs.py` `set_statuses` first calls `refuse_unknown_programs(programs=list(statuses))`. That
function raises `StubLayoutError` for any key outside `TOOL_PROGRAMS` (`PROGRAM_PRE_COMMIT`, `PROGRAM_PYTHON`), so a
`python run_checks.py` key is refused today. Also, the module docstring ("exits with the status the row set for its
program") and `RECORDER_TEMPLATE`'s comment describe the program key only. The design changes neither.
Proposed-edit: In the `git_hook_stubs.py` entry replace "and the `python <script file name>` status key." with "and
the `python <script file name>` status key, which `refuse_unknown_programs` admits when its first word is in
`TOOL_PROGRAMS`; the module docstring and the recorder's comment name it."

CLEAN
