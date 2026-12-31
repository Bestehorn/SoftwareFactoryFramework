# Standards review — VERIFY verify-02 (delta, issue #170, tier L)

Scope: `git diff a8f6016..HEAD -- src prompts` at `76b1942` (debf17d, the verify-01 fixes; 76b1942, the gap tests in
seven test files), against `.claude/rules/` (`coding-standards.md`, `design-principles.md`, `testing.md`).

## Prior findings

- verify-01 B1 is resolved. `release.structured_in_trees(*, path, trees)` now holds the one copy of the tree rule.
  `release.structured_is_read` delegates to it. `commands.py` imports it from `framework_installer.release`, no longer
  defines it, and has dropped `TREE_SHARED` from its `framework_installer.layout` import. `format_of` and
  `Collection` are still used in `commands.py` (`judged_paths`, the other signatures).
- verify-01 C1 is resolved. Both calls in `gate_framework_paths._reftable_branch` and `branch_of` carry
  `# noqa: SLF001 — library helper` and stay under 120 columns.
- verify-01 D1 is resolved. The exit-22 text in the `framework_install.py` USAGE is the proposed text, word for word.
- verify-01 C2 was declined (DL-037) and is not raised again.
- The new texts agree with the code. The `verify` USAGE matches `verifying.OFFLINE_SKIPPED_CLASSES` (merged, seeded,
  project) and `RELEASE_SKIPPED_CLASSES` (project). In `setup-claude.txt`, "asks git only for a reftable HEAD"
  matches `gate_framework_paths._reftable_branch`.

## Findings

### C1 — positional first arguments where the callee takes a keyword, beside the keyword form in the same delta
Severity: C
Location: `src/payload/test/test_framework_installer_structured.py` § `test_unparsable_copy_raises_entries_error`,
`test_unparsable_target_source_is_a_release_error`; `src/hooks/tests/test_gate_framework_paths.py` §
`test_reftable_head_named_not_in_utf_8_is_unreadable`
Defect: These five calls pass their first argument positionally, although `coding-standards.md` rule 4 asks for named
parameters: `pytest.raises(engine.errors.EntriesError, match=re.escape(copy.refusal))`, the `re.escape(f"...")`
that builds `refusal`, `pytest.raises(engine.errors.ReleaseError, match=refusal)` (twice) and
`pytest.raises(UnicodeDecodeError)`. The same commit's `test_overlay_shape_is_refused` uses
`pytest.raises(expected_exception=...)`. This is graded C because the codebase uses both forms. `test_gitlab_api_registry.py` passes
them positionally. `test_merge_steward.py` uses `expected_exception=`, and `test_framework_update_issue.py` uses
`re.escape(pattern=...)`. The positional `pytest.raises(engine.errors.EntriesError)` that was already in this file
passed verify-01.
Proposed-edit: At those five sites, write `pytest.raises(expected_exception=<the class>, match=...)` and
`re.escape(pattern=...)`.

### C2 — `refusal_problems` is a third copy of the `read_lock` outcome ladder
Severity: C
Location: `src/payload/test/test_framework_installer_lock.py` § `refusal_problems`, `lock_refusal`,
`test_read_lock_refuses_each_rule`
Defect: `refusal_problems` repeats the four `except` arms of `lock_refusal` (added in this issue, commit 0dd51ee):
`NoLockError`, `RefusedError`, `InstallerError` and `Exception`, mapped to `NO_LOCK`, `REFUSED_ERROR`,
`INSTALLER_ERROR` and `RAISED`. Its docstring opens the same way. The only difference is the second element of the
result, the `details` tuple instead of the message. This is graded C, not B like verify-01 B1. The two helpers do not
implement one design rule that must stay in agreement. The module's pattern is one outcome projection per test
family: `read_outcome` sits beside `lock_refusal`, and verify-01 passed both (`design-principles.md` rule 2 still
prefers reuse).
Proposed-edit: Make `lock_refusal` return `(kind, message, details)`, where `details` is `tuple(error.details)` for
any `InstallerError` and `()` otherwise. Unpack the third element at its existing callers. Delete `refusal_problems`
and call `lock_refusal` in `test_read_lock_refuses_each_rule`.

### D1 — the edited `framework-paths` paragraph of `setup-claude.txt` is left unreflowed
Severity: D
Location: `prompts/setup-claude.txt` § the hook list, entry `gate_framework_paths.py` (`framework-paths`)
Defect: The debf17d edit ends a line at "it refuse. The registration's" and puts "PreToolUse matcher therefore also
names the write tools" alone on the next line.
Proposed-edit: Replace the last two lines of the entry with
"    it refuse. The registration's PreToolUse matcher therefore also names the write tools (derived —" and
"    re-paste it)." (100 columns, the width of the lines above).

## Checked, no finding (the 76b1942 tests)

- Every literal a test compares or matches is a module constant: `NO_TARGET_*`, `CASE_*`, `SHAPE_*`, `*_MARK`,
  `*_WORDS`, `NON_UTF8_ANSWER`, `FIRST_ITEM_NOT_AN_OBJECT`, `TARGET_REFUSAL`. Lock and layout members are read
  through the `JSON_*`, `FIELD_*` and `fx.FIELD_*` constants. Inline strings are only case ids and fixture data.
- The new helpers (`decide_input`, `no_target_input`, `with_entries`, `rule_cases`, `structured_source_refusals`,
  `read_target_outcome`, `latin_1_bytes`) are called by keyword. Absolute imports only. No `print`. The only new
  import is the standard-library `re`, in a test. `NamedTuple` and `dataclass` follow each file's existing models.
- `read_target_outcome` is extracted from `cr_lf_outcome`, which now delegates to it, so it is reused, not copied.
  The new `classed_variant(removed=...)` defaults to today's behaviour.
- The hooks test calls `lib._git_dir_noexec` without the SLF001 marker, as `test_framework_follow.py` calls
  `lib._git_bytes`. The marker is a convention of the gate modules, not of the tests.
- The module docstrings list each new row (the `testing.md` rule that a test module covers its source module holds).
  Each test sits in the module of the source it covers.
- Results: `ruff check` on the eleven Python files of the delta printed "All checks passed!", and `ruff format
  --check` printed "11 files already formatted". `run_tests.py --workers 1` on the six named files, filtered to the
  delta's tests, gave "75 passed, 128 deselected". `test_framework_installer_commands.py`, filtered to the new test and
  its structured neighbours, gave "4 passed, 45 deselected".

CLEAN (0 A, 0 B)
Verdict: READY
A+B = 0
