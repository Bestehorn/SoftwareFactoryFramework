# Evidence report — issue #182: a configurable framework root

Tier M.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the root record and its four readers | T1–T8 | `red/wave-1.txt`: 76 failed, every failure an `AssertionError`; 158 passed | `green/wave-1.txt`: 6738 passed (the wave plus the regression readers) |
| 2 — the readers move under the root | T9–T23 | `red/wave-2-hooks.txt`: 25 failed, 260 passed; `red/wave-2-e2e.txt`: 2 failed, 10 passed; `red/wave-2-payload.txt`: 30 failed, 1229 passed — every failure an `AssertionError` in a row of T9 to T17 | `green/wave-2.txt`: 7541 passed; `green/wave-2-e2e.txt`: 12 passed |
| 3 — the docs | T24 | none (a doc task) | `green/wave-3.txt`: 1044 passed (every `test/test_*.py` naming the map, `MIGRATION.md`, `setup-claude.txt` or the ledger, `test_layout.py`, the corpus budget) |

Rows that hold on today's code passed in every red capture: the not-configured (UB-1), `KIRO` (UB-4) and fail-open
(UB-2) rows, and the rows of `e2e_installer.py`.

## T25 verify

- `run_checks.py --group lint --group types --group security`: `CHECK SUMMARY - 5 passed, 0 failed, 0 skipped`.
- Findings-ledger rows, open: a Windows git hook without `OS` in its environment refuses a drive-letter root the
  Python readers accept (D10); a root ending `::$INDEX_ALLOCATION` is a directory to Python, not to Git Bash's
  `[ -d ]` (security iteration 03, DL-021).
- Docs: the map's `## Layout` bullet (20,581 bytes, under its cap), `src/hooks/MIGRATION.md` §8, and the
  `<LAUNCHER>` paragraph of `prompts/setup-claude.txt` state what `hooks.LAUNCHER`, `framework_settings.framework_roots`
  and `hooklib.framework_root` do; their readers are wave 3's green run.

## Implementation notes the design leaves open

- Both wrappers rebind `FRAMEWORK_ROOT`, `STEWARD_SCRIPT` and, on GitHub, `CREDENTIALS_FILE` in `_bind_framework_root`,
  because `steward_delegate`'s signature is pinned by `test_github_wrapper_compat.py`; `merge_steward.configure_references`
  rebinds a module constant the same way.
- `merge_steward.main` rebinds `ROOT` and `CONFIG_PATH` as D7 states and does not restore them after it returns; no
  test calls an unconfigured `main` after a configured one.
- `memory_compile._rel` names a path relative to whichever root holds it; when one root sits inside the other, the
  deeper one wins, so the messages keep today's text (D7).
- `run_checks`' `framework-verify` row starts `<root>/scripts/framework_install.py verify --offline` from the
  checkout, whose `framework_installer` CLI reads `Path.cwd()`: under a configured root it verifies the checkout's
  lock. `framework_installer` is not in the ask (D11); installing into and verifying a companion layout is #174's.
