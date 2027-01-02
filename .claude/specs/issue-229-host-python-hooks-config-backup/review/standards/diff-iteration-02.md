# Standards review — implemented diff, iteration 02 (delta: `e528eff`)

Lane: standards. Iteration: 02 (delta mode). Verdict: READY.

Scope: the iteration-01 B finding and the `src/` lines `e528eff` changed (`setup_hooks.py` `_drop_lock`, `_restore`,
`_parser`; `test_framework_installer_commands.py` `config_copies`; `test_setup_hooks.py` module docstring,
`UNCLOSED_REMOTE_HEADER`, `UNREADABLE_BEFORE_ERROR`, `UnparseableLineDamage`, `DamagingGit.run` and
`damaged_write_ran`, `DamageRow.unreadable`, `braces_doubled`, `assert_gives_gits_error`, the new `DAMAGE_ROWS` row,
`FailingFill.fill`, `LockFaultOs.close`), against `coding-standards.md`.

## Iteration-01 findings

### B1 — five call sites passed arguments positionally: RESOLVED
Each named site now passes a keyword, in `git show e528eff -- src/`:
- `setup_hooks.py` § `_drop_lock`: `os.close(fd=descriptor)`.
- `setup_hooks.py` § `_restore`: `config.with_name(name=f"{config.name}{LOCK_SUFFIX}")`.
- `test_setup_hooks.py` § `FailingFill.fill`: `os.close(fd=descriptor)`.
- `test_setup_hooks.py` § `LockFaultOs.close`: `os.close(fd=fd)`.
- `test_framework_installer_commands.py` § `config_copies`: `config.parent.glob(pattern=CONFIG_COPY_PATTERN)`.

A Grep of the three files for `os\.close\(|\.with_name\(|\.glob\(CONFIG_COPY_PATTERN` now finds one positional call
only, `os.close(descriptor)` in `setup_hooks.py` § `_fill`. `git grep` on `origin/main` shows `_fill` there unchanged
(`os.fsync(descriptor)`, `os.close(descriptor)`), so it stays the iteration-01 residual (C, outside the diff) and is
not raised again. `LockFaultOs.close(self, fd: int)` takes `fd=`, so the stand-in still answers `_drop_lock`'s
keyword call; the green capture `evidence/verify/review-fix-green.txt` reads `328 passed` with `exit=0` over
`test_setup_hooks.py` and `test_framework_installer_commands.py`.

## New code in `e528eff`: no A/B defect

Checked with no finding:
- Named parameters (rule 4). Every call the new code makes to a project or stdlib callable that takes a keyword
  passes one: `super().run(step=step, arguments=arguments)`, `LINE_FEED.encode(encoding=TEXT_ENCODING)`,
  `self.header.encode(encoding=TEXT_ENCODING)`, `braces_doubled(text=listed.errors)`,
  `names_paths(text=text, template=template, paths=...)`,
  `assert_gives_gits_error(text=text, listed=runner.listed_after, config=config, copy=copies[0])`,
  `DamageRow(damage=UnparseableLineDamage(), named=(), unreadable=True)`. The remaining positional calls go to
  positional-only builtins in the venv's typeshed (`mypy/typeshed/stdlib/builtins.pyi`): `bytes.endswith(suffix,
  start, end, /)` in `UnparseableLineDamage.damaged`, `str.replace(old, new, /, count)` in `braces_doubled`, and the
  `tuple(...)` constructor in `DamagingGit.run`.
- Constants for field access (rule 1). The template fields are `FIELD_CONFIG` and `FIELD_COPY`; the new texts are
  module constants (`UNCLOSED_REMOTE_HEADER`, `UNREADABLE_BEFORE_ERROR`), each with a `#:` comment as its
  neighbours carry; `DamagingGit.run` compares with `LIST_LOCAL` and `damaged_write_ran` with `GIT_SUCCESS`.
  `listed.returncode` and `listed.errors` are attributes of the `GitAnswer` protocol (`setup_hooks.py`
  § `GitAnswer`, `errors: str`), not JSON fields.
- The `_parser` description builds the record's name from `RECORD_KEY` rather than repeating the literal.
- Docstrings follow the module's convention: the new functions and `damaged_write_ran` carry one; `DamagingGit.run`
  and `UnparseableLineDamage.damaged` are overrides, and the sibling overrides (`ConfigWriteGit.run`,
  `CopyCheckingGit.write`, `DamagingGit.write`, `TruncationDamage.damaged`, `SectionRemovalDamage.damaged`) carry
  none either. `UnparseableLineDamage` derives from `Damage` and is a frozen dataclass like its siblings, so the
  hierarchy stays visible from the class names (rule 9).
- Line length (rule 7). A Grep for `^.{121,}$` in the three changed files finds nothing; `ruff check` on them prints
  `All checks passed!` (exit 0) and `ruff format --check` prints `3 files already formatted` (exit 0).
- No `print`, `os.path` or relative import added; no new import at all.

## Residuals

None new. The `_fill` residual of iteration 01 is unchanged.

Result: CLEAN.

Verdict: READY
