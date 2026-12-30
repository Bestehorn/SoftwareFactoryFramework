# Test-architect review — tasks, iteration 01

### B1 — T1's load rule omits the `sys.modules` entry that `install_mode.py`'s dataclass needs, so no T1 row can pass
Severity: B
Location: tasks.md § Red for the right reason (the T1 sentence); § Wave 1 T1
Defect: T1 loads the script by path with no `sys.modules` entry, the way `load_check` in design § Testing Strategy's
precedent `test_framework_update_check.py` does. But `install_mode.py` holds the frozen dataclass `Clone` (D3) under
the neighbours' `from __future__ import annotations` (D1, `framework_settings.py`), and on the venv's Python 3.14.2
such a module raises `AttributeError: 'NoneType' object has no attribute '__dict__'` in `exec_module`. A probe with the
same two-field frozen dataclass failed unregistered and loaded registered; `test_framework_update_issue.py`
`load_by_path` documents the cause.
Material-because: wrong-behaviour. Every unit row of AC-2.1, AC-2.2, AC-3.1, AC-3.2, AC-4.1, AC-5.1, AC-5.3 and UB-2
errors at load in wave 1's green run whatever T4 does, so the green capture cannot be produced as written. The red run
is not affected, because `assert path.is_file()` fails first.
Proposed-edit: in § Red for the right reason replace "T1 loads `src/payload/scripts/install_mode.py` by path inside
each test body after an `assert path.is_file()`," with "T1 loads `src/payload/scripts/install_mode.py` by path inside
each test body after an `assert path.is_file()`, under a name of its own that `sys.modules` holds until the test ends
(`Clone` is a dataclass), as `test_framework_update_issue.py` `load_by_path` does, in a `@given` body through
`pytest.MonkeyPatch.context()`,".

### C1 — "A directory outside git" is given no location that stays outside git wherever `tmp_path` lies
Severity: C
Location: tasks.md § Wave 1 T1 (AC-5.3's unit clause)
Defect: `.claude/settings.local.json` points `TMPDIR`/`TEMP`/`TMP` at `<checkout>/tmp/os-temp`, which is inside this
checkout's work tree. Under that environment, `git rev-parse --git-common-dir` run from a plain `tmp_path` directory
names this checkout's git directory, so the row exits 0 with `not-installed`. The `test_framework_settings.py` module
docstring records the same behaviour for `check-ignore`.
Proposed-edit: in T1 replace "AC-5.3 and UB-2. — Files:" with "AC-5.3 (its directory outside git is a `tmp_path`
directory with `GIT_CEILING_DIRECTORIES` set to its parent by `monkeypatch.setenv`, a variable `isolated_git_env`
passes on) and UB-2. — Files:".

### C2 — The property cites its precedent's fixture rule but not its deadline
Severity: C
Location: tasks.md § Wave 1 T1 (AC-2.2's property)
Defect: Each example of T1's property loads the script inside its body and runs git. The precedent sets
`@settings(deadline=None)` because a deadline would time the first example's load as unreliable timing (see the
comment above `test_any_json_value_becomes_the_body_member` in `test/test_github_api_call_properties.py`). T1 cites
that precedent only for the `@given` signature.
Proposed-edit: replace "(the Hypothesis property, with no function-scoped fixture in the `@given` signature, as in"
with "(the Hypothesis property, `@settings(deadline=None)` and no function-scoped fixture in the `@given` signature,
as in".

### C3 — Wave 2's green run misses one reader of the prompt, and `test/test_layout.py` reads only tracked files
Severity: C
Location: tasks.md § Wave 2, the green paragraph
Defect: `test/test_setup_prompts_gitignore.py` reads `prompts/setup-claude.txt`, namely its `## PART 3 — .gitignore`
section, which UB-1 keeps unchanged, and it is not listed. Separately, `test/test_layout.py` checks the new
`test/test_install_mode_texts.py` only once it is tracked, because `tracked()` reads `git ls-files`. Wave 1 states
this condition for its own green run; wave 2 does not.
Proposed-edit: replace "Green adds the modules that read a file this wave changes." with "The green run follows
`git add` of `test/test_install_mode_texts.py`, and adds the modules that read a file this wave changes."; replace
"`test/test_setup_prompts_{github_wrapper,gitlab_wrapper,hook_interpreter}.py`" with
"`test/test_setup_prompts_{github_wrapper,gitlab_wrapper,gitignore,hook_interpreter}.py`".

## Coverage

| Criterion | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | T6 (question block, write-nothing sentence, Rule 7 staging sentence, pin and export first) | COVERED |
| AC-1.2 | T6 (one message in Rules 6 and 7; five-line block) | COVERED |
| AC-2.1 | T1 (tracked-path refusals); T2 (status, tracked bytes, HEAD), in CI by T9 | COVERED (B1) |
| AC-2.2 | T1 (property, refusals, patched `add_excludes`); T2 (seeded line, `check-ignore -v -z` source) | COVERED (B1, C2) |
| AC-2.3 | T6 (Rule 8 table row by row, untracked-only sentence, left-out lines) | COVERED |
| AC-2.4 | T6 (Situation lines; item 16 with its delete branch) | COVERED |
| AC-3.1 | T1; T2; T6 (Part 8.1 row) | COVERED (B1) |
| AC-3.2 | T1; T2 | COVERED (B1) |
| AC-4.1 | T1 (malformed lines); T2 (`ls-files`, source check); T6 (Part 11 row) | COVERED (B1) |
| AC-5.1 | T1; T2; T6 (`set --mode` before any other write) | COVERED (B1) |
| AC-5.2 | T6 (install-state line, ask-nothing branch, "partial prior setup" gone) | COVERED |
| AC-5.3 | T1 (record over marker, extra member, malformed record, outside git); T2 (A and B, checkout and worktree) | COVERED (B1, C1) |
| UB-1 | T3 (`D6_SHARED` row); T6 (Parts 5.3, 8.1, 12.2, Rule 8 first sentence); wave 2's green readers | COVERED (C3) |
| UB-2 | T1 (`committed` from the marker); `test_the_setup_prompts_ask_the_mode_once` in wave 2's green | COVERED (B1) |

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
