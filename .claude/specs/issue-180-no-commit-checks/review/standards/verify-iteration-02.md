# Standards review — verify iteration 02 (delta)

Lane: standards. Subject: `git show 5a87ccb`, the answer to `verify-iteration-01.md` B1 and C1, every file read at 5a87ccb.
Delta only: nothing iteration 01 cleared is reopened.

## Findings

### D1 — the restated "Hidden paths" residual runs past the file's 120-column wrap
Severity: D
Location: requirements.md § Residuals, "Hidden paths"
Defect: the restatement lengthened the item's first line, but the item was not rewrapped. Every other line of the
section wraps at 120 columns. No test covers spec markdown: `test/test_layout.py` `HISTORICAL` excludes `.claude/specs/`.
Proposed-edit: rewrap the item as
"- Hidden paths: D2 keeps `..` and symbolic links that resolve below the root, `,` and trailing spaces; bandit's `-x`
  drops a target file whose path holds a hidden path; target halves lint a hidden name of `LINT_PATHS`; no secret scan
  reads a tracked framework file."

## Checked, no finding

- **B1 is resolved.** The restated design § D2 third bullet matches the code clause by clause:
  - "drops the leading `/` and one trailing `/` … not empty" is `_named_path`.
  - "no drive or root of its own" is `_is_under`'s `Path(relative).anchor` test.
  - "names an existing file or directory" is `_is_under`'s `is_file() or is_dir()` test.
  - "resolved path lies strictly below the resolved `clone.root`" is `base in _resolved(path=path).parents`, where
    `hidden_paths` sets `base = _resolved(path=clone.root)`.
  - "a path that cannot be resolved raises `InstallModeError`" is `_resolved`.
  - The module docstring's READER block and the `hidden_paths` docstring say the same thing.
- **The residual is restated** as my proposed edit gave it. Nothing in design.md, requirements.md or tasks.md still says
  that `..` or a link is kept unqualified.
- **DL-017 has the §2 schema of `agent-state-convention.md`.** It is numbered as max + 1 after DL-016, and it carries
  Decision, Driver, Alternatives, Evidence (symbols, no line numbers), Supersedes and Artifacts touched. It cites
  `review/standards/verify-iteration-01.md#B1`. Declining D1 to D4 of iteration 01 as severity D is consistent with
  `review-contract.md` § Severities.
- **C1 is met.** `test_hidden_paths_keep_only_paths_strictly_below_the_root` is the proposed example: an exclude file of
  `/..` then `/inside`, over a root that holds `inside`, gives `("inside",)`. It adds `/inside/../..` and `/inside/..`,
  and each row asserts that its line names an existing directory, so the row reaches the containment test.
  `test_hidden_paths_raise_where_an_entry_cannot_be_resolved` reaches `_resolved`'s raise, and
  `test_hidden_paths_drop_an_entry_with_a_drive_or_root_of_its_own` reaches the anchor test. All three are green in
  `evidence/verify-fix-green.txt`, which records 176 passed with exit=0.
- **coding-standards.md, new rows of both files:**
  - JSON: no JSON is read through a key. Values the rows compare are module constants, such as `INSIDE_PATHS`,
    `COPY_FAILED_ERROR_LINE`, `E2E_ABSENT_NOTE` and `RUNTIME_ERROR_REFUSAL`.
  - Named parameters: every call to a project or pytest function names its arguments. That covers `load_script`,
    `exclude_path`, `write_bytes`, `Clone.at`, `pytest.raises(expected_exception=)`, `patch.setattr(target=, name=,
    value=)`, `make_no_commit_checkout`, `run_groups_in`, `check_lines`, `status_line_counts`, `option_value`,
    `write_text_file`, `monkeypatch.delitem(dic=, name=)` and `syspath_prepend(path=)`. The positional calls are
    builtins and C methods, the category iteration 01 cleared: `PermissionError(errno.EACCES, …)`, `str.startswith` and
    `str.endswith`, and `Path(report)`. The others are `pytest.param` values and the unbound `original_resolve(self,
    strict=strict)`.
  - Imports: the one new import, `import errno`, is standard library and absolute. No new row prints.
  - Inheritance: `ReportWritingRecorder(NoteEchoingRecorder)` keeps the hierarchy visible in the class names (item 9),
    as `NoteEchoingRecorder(CallRecorder)` does.
  - Python 3.9: `-> set[str]` and `Tuple[Tuple[str, str], ...]` sit under each file's
    `from __future__ import annotations` and `typing` spelling.
- **tests-must-not-fail.md:** a Grep of both files for `pytest.skip`, `pytest.xfail`, `mark.skip` and `mark.xfail` finds
  nothing. No row is deleted and no assertion is relaxed: the diff only adds lines to both test files.
- **Each test file's own conventions:**
  - `test_install_mode.py` writes `parametrize(argnames=…, argvalues=…)` and `NAME_*` constants for the attribute it
    replaces (`NAME_ADD_EXCLUDES`), and the new rows do the same (`NAME_RESOLVE`). It already joins with
    `NO_OUTPUT.join` in `excluded_lines` and `exclude_case`, and the new `inside_exclude` does the same.
  - `test_run_checks.py` writes positional `parametrize` and a literal `setattr` name, as in
    `name="which"` and `name="importable"`, and the new rows do the same (`name="copyfile"`). Its helpers take
    positional-or-keyword parameters that every call site names (`write_text_file`, `make_no_commit_checkout`), and the
    new `make_pathless_no_commit_checkout(base=…)` does the same.
  - Both module docstrings gain the paragraph that names what the new rows replace or prove, which is how each file
    already documents its stand-ins.
- **Ledger row "no-commit checks | D2 keeps .., links …"** in `docs/findings-ledger.md` is a valid pointer again. It
  names `#180 requirements.md § Residuals: Hidden paths`, and that item now says that `..` and links are kept only where
  they resolve below the root, which is what `_is_under` ships. A row is a pointer, never the analysis
  (`issue-filing-discipline.md` § The findings ledger), so its short text needs no qualifier, and the commit leaves
  `docs/` untouched.
- **no-ai-attribution.md:** the subject of 5a87ccb is imperative and 68 characters long, and its message carries no
  attribution or tool trailer.

Verdict line: CLEAN

Verdict: READY
