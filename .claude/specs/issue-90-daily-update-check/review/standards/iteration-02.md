# Standards review — issue #90 design, iteration 02 (delta)

## Iteration-01 findings

- **ST1-1 (B) — RESOLVED.** design.md § D3 "Writes" uses `framework_settings.write_atomically(path=..., data=..., name=...)`, the accessor's `_write_atomically` made public with its callers renamed. The § Files `framework_settings.py` row and the § Acceptance Criteria Mapping AC-3.5 row say the same. Correctness Properties AC-3.5 expects `.framework-settings-*.tmp`, which is `TEMPORARY_PREFIX` + `TEMPORARY_SUFFIX` in `src/payload/scripts/framework_settings.py`. DL-011 supersedes DL-007's writer part.
- **ST1-2 (C) — RESOLVED.** § D6: "written with `sys.stdout.write` as `framework_settings._emit` writes, never with `print` and never through the logger".
- **ST1-3 (C) — RESOLVED.** § D4's formula passes `encoding=`, `bytes=` and `byteorder=`. § D3 has `os.open(path=..., flags=..., mode=LOCK_FILE_MODE)`. § D2's constants gain `TEXT_ENCODING`, `OFFSET_BYTE_ORDER` and `LOCK_FILE_MODE`. § D6 step 1 builds its record from `FIELD_*` and `STATE_*`, and steps 3 and 4 do it "as step 1 does".
- **ST1-4 (C) — RESOLVED.** § D7 step 2 says that `lib.read_text` reads a byte that is not UTF-8 as U+FFFD (`hooklib.read_text`, `errors="replace"`). The AC-5.1 to AC-5.4 property now says "a record whose `tag` holds a byte that is not UTF-8".
- **ST1-5 (D) — RESOLVED.** § D2 adds `MARKER_FILENAME`, and `MARKER_PATHS` is built from it.

## The three checks asked for (no violation found)

- **The rename to `write_atomically`.** `_write_atomically` has exactly three call sites, all in `framework_settings.py`: `set_value`, `_MigrationPlan.write` and `_MigrationPlan._write_document`. Grep found no other reference to the name in `src/`, `test/` or `docs/`, and none in the hooks, which load the accessor by path. `test_framework_settings.py` tests the writer through its `os.replace` and `tempfile.mkstemp` spies and `refusing_replace`, and none of them names the function. There is no test of the accessor's public names. The old name is private and nothing outside the module calls it, so this is no breaking change (`design-principles.md` 3). The check is installed from the same release as the accessor (§ D8 Part 5.3 row), so the two names never meet across versions.
- **The child's environment and `no-environment-vars.md`.** Rule 1 forbids the shell forms `set`, `setx`, `export` and `$env:`. § D5 builds a new mapping from `isolated_git_env()`, which is a dict comprehension over `os.environ` and does not change it. It removes `GIT_ASKPASS` and `SSH_ASKPASS`, adds `GIT_TERMINAL_PROMPT`, and passes the mapping as `env=` to this one child. `framework_settings._refuse_unless_ignored` and `merge_steward` (`isolated_git_env`) already pass a child mapping the same way. The check reads its configuration from `config/framework.json` (`update.*`) and none from the environment. The E2E and AC-2.1 children (`GIT_*` removed, `PYTHONHASHSEED`) are also mappings scoped to one child.
- **Temporary files in the shared git directory and `file-organization.md`.** Rule 4 covers the repository's working tree. The git directory is not part of that tree, and nothing written there shows in `git status`. `write_atomically` creates its `mkstemp` file beside the target because `os.replace` needs both on one filesystem. That is the established pattern: the accessor writes beside `config/framework.json` and in `credentials/`, `gate_scoped_temp` beside `settings.local.json`, and `hooklib` uses `NamedTemporaryFile(dir=str(path.parent))`. § D5's `tempfile.TemporaryFile` has no directory entry on POSIX ("either not created at all or is removed immediately after the file is created") and is "deleted as soon as it is closed" elsewhere (docs.python.org, `tempfile`). AC-3.2 (frozen) forbids any write outside the shared git directory, and a temporary file in the default directory would break that rule.

## Findings

### ST2-1 — D5's stderr fold names a private accessor function
Severity: C
Location: design.md § D5 "Failure"
Defect: The phrase "whitespace folded as `framework_settings._stderr_text` folds it" does not say whether the check calls the accessor's private `_stderr_text(*, data: bytes)` or copies it. No payload script calls a private accessor name, and ST1-1 made the writer public for exactly that reason.
Evidence: `framework_settings._stderr_text`. A Grep of `framework_settings\.\w+` over `src/payload/scripts/` finds public names only: `read_settings`, `isolated_git_env`, `GIT_LOCAL_ENV`, `SettingsError`, the `KEY_*` names and others.
Proposed-edit: Replace "whitespace folded as `framework_settings._stderr_text` folds it" with "its whitespace folded to single spaces by the check itself, as `framework_settings._stderr_text` folds it; the check calls no private name of the accessor".

CLEAN

Verdict: READY
