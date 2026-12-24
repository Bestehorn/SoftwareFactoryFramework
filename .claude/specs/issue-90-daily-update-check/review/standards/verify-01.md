# Standards review — issue #90 implementation, verify 01

Scope: `git diff 189a43d..fe66359`, against `.claude/rules/`, `CLAUDE.md` and the payload and hook conventions.

## Checked, conforming

- **Toolchain paths.** `--name-only` lists no `scripts/`, `.claude/` outside the spec directory, `.github/`, `.kiro/`,
  `CLAUDE.md` or `config/toolchain.json` (`project-specific.md`).
- **Files table.** Every changed path is a row of design § Files, plus the spec directory and the ledger tool's
  retention (`docs/findings-ledger.md` one row added and 64 rolled into `docs/archive/findings-ledger-2026-11.md`;
  `docs/lessons-learned.md` 17 lines into `docs/archive/lessons-learned-2026-11.md`).
- **Lint, 120 columns, py39.** `python scripts/run_checks.py --group lint`: ruff-check "All checks passed!",
  ruff-format "427 files already formatted" (`target-version = "py39"`, `src/hooks/ruff.toml`). No `match`,
  `strict=`, `slots=`, `kw_only=` or runtime `X | Y` in the new modules.
- **Stdlib only, imports.** `framework_update_check.py` imports only the standard library and its siblings
  `framework_settings` and `suite_semaphore`, through the `sys.path.insert` + flat `import` that `github_wrapper.py`
  and `merge_steward.py` use. No relative import anywhere in the diff.
- **Logging, output.** No `print(`. Errors go through `logger.error("%s", detail)`, one per line, the same as
  `framework_settings.main`. The one stdout line goes through `sys.stdout.write`, as `framework_settings._emit`
  does. `logging.basicConfig(level=logging.INFO, format="%(message)s")` matches `framework_settings.py`.
- **Constants for JSON fields.** Every record member is a `FIELD_*`/`STATE_*`/`REASON_*` constant in the check, a
  `lib.UPDATE_*` constant in `gate_reinject` and a module constant in every test. No string-literal subscript or
  `.get("...")` in the new code.
- **Named parameters.** Every function of the check is keyword-only (`*`). Its calls are by keyword, except
  positional-only builtins, and `datetime.strptime` and `seek`, which carry an explanatory comment. The hooks test
  defines its helpers without `*` but calls each by keyword (no positional call of `marker_text`, `prepared`,
  `session_context` and the others). `monkeypatch`, `parametrize`, `hypothesis.given` and `st.*` are called by keyword.
- **Exceptions.** `UpdateCheckError(message, details=None)` has the shape of `SettingsError`. The module's one error
  class is its own base. `main` catches it next to `framework_settings.SettingsError`, as the wrappers do.
- **pathlib.** No `os.path` call. `os.open`/`os.close` are used only for the lock descriptor, as the design specifies.
- **Hook conventions.** `gate_reinject` adds functions and string constants only, with no dataclass; its records stay
  `NamedTuple` (`FrameworkReport`). `hooklib` gains constants only. `lib._git_common_dir_noexec` carries the same
  `# noqa: SLF001 — library helper` as the existing `lib._git` call. The check defines no dataclass and no
  `NamedTuple`; `_Clone` is a plain `__slots__` class (design D2).
- **Rename.** `_write_atomically` → `write_atomically` leaves no reference to the old name in `src/`, `test/` or
  `docs/`. Its three accessor callers are renamed.
- **Test layout.** No skip or xfail. The new modules sit in the suite beside what they cover, with the naming
  precedents `test_framework_settings_e2e.py`, `test_framework_settings_texts.py` and `test_framework_follow.py` (a
  hooks module that covers `gate_reinject` by feature). `dataclass` in `test/test_framework_update_check_texts.py`
  is that suite's convention (36 modules in `test/`).
- **Twin parity.** The Remote Sync `1c.`, `continue-work` step 2 and `close-session` Step 3 texts carry C1 word for
  word in each Claude/Kiro pair. The two setup prompts match in the question, the copy step, the checklist item,
  the report line and the Shipped Python entry, each under its own section names (Rule 7 / Rule 6, Part 5.3 /
  Part 6.2, Part 11 / PART 13).
- **Attribution.** The five commit messages of `git log 189a43d..fe66359` carry no tool trailer or attribution.
  Their subjects are imperative and under 72 characters. The new texts hold no such words.

## Findings

### STV-1 — Three `pytest.raises` calls pass the exception positionally
Severity: C
Location: `src/payload/test/test_framework_update_check.py` § the `RecursionError` row of the read-record cases and
the two `check.UpdateCheckError` rows (the newest-tag and the decision-overflow rows)
Defect: `pytest.raises(RecursionError)` and `pytest.raises(check.UpdateCheckError)` take their argument positionally.
`coding-standards.md` rule 4 asks for named parameters, and this change's own hooks module writes
`pytest.raises(expected_exception=...)`. The positional form is the codebase's dominant one, though (93 sites in 18
modules, 18 of them in `test_framework_settings.py`, against 15 keyword sites), so whether this conforms is unclear.
Proposed-edit: Replace each `pytest.raises(<exception>)` with `pytest.raises(expected_exception=<exception>)`.

### STV-2 — `_run_listing` returns its failure as a value
Severity: C
Location: `src/payload/scripts/framework_update_check.py` § `_run_listing`, `_listing`
Defect: `_run_listing` returns `None` on success, or a text naming the failure, and `_listing` raises
`UpdateCheckError` from it once git's standard error has been read. Rule 5 says errors are exceptions. The text never
leaves the module, though, and the accessor uses the same pattern (`_value_problems`/`_problems` return problem texts,
and `_raise_if_any` raises them), so this is not a violation.
Proposed-edit: none required. Optionally, have `_run_listing` raise `UpdateCheckError` and let `_listing` append git's
folded standard error in an `except UpdateCheckError` handler.

### STV-3 — `PREFIX_UPDATE` is defined and never read
Severity: D
Location: `src/payload/scripts/framework_settings.py` § Namespaces, prefixes and keys
Defect: Design D1 names `PREFIX_UPDATE`, but no module reads it. `PREFIX_DELIVERY`, `PREFIX_GITLAB` and
`PREFIX_STEWARD` each have readers.
Proposed-edit: none required. It is part of the accessor's public set as D1 specifies.

CLEAN

Verdict: READY (0 A, 0 B)
