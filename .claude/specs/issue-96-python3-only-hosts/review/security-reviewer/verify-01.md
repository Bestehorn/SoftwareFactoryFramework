# Security review — VERIFY iteration 01 — issue #96 (diff f975a98..dce489d, specs excluded)

Affected tests in the worktree: `python scripts/run_tests.py src/hooks/tests/test_hook_interpreter.py
src/hooks/tests/test_dispatcher.py test/test_kiro_hook_commands.py` -> `30 passed in 20.10s`, exit 0.

## Findings

### C1 — `registration --local` in the ownership case rewrites another user's file, readable only by the runner
Severity: C
Location: src/hooks/hooklib.py § `write_json_atomic`, `_local_settings_root`; design.md § Residuals (the Claude Code
before v2.1.211 / home-directory / file-ownership item)
Defect: The Residual says that in the file-ownership case `selftest` and `--check` judge another user's file. It
leaves out that `registration --local` run in that linked worktree on macOS or Linux also writes that file, if the
runner can write to the other user's `<main>/.claude/`. `write_json_atomic` writes a `tempfile.NamedTemporaryFile`,
which mkstemp creates readable and writable by its creator only, and `os.replace` puts it in place. The other
user's `settings.local.json` then belongs to the runner with mode 0600, so its owner can no longer read their own
local permissions and env block.
Material-because: data-loss — that user loses their local settings. There is no privilege escalation: the layout
already gives the runner write access to that repository's `.git`.
Proposed-edit: In § Residuals, after "in the ownership case another user's", append: ", and `registration --local`
run there replaces that user's file with one only the runner can read (`write_json_atomic` writes a mkstemp file)".

## Lens answers (no finding)

- Gate skip by the step-aside or the marker. The shared block is byte-identical to the base: `registration_block()`
  with no interpreter sets `marker = []` and `command = "python"`. `main` strips `--per-host` only when it is
  `argv[-1]` with `len(argv) > 2`, which a shared launch (`[p, event]`) never is. The step-aside returns 0 only for
  a hook that carries the marker, while `hook_interpreter()` answers `python`, and the shared entry starts on
  exactly that host. Per host shape:
  - python-only: the shared entry runs the gates.
  - python3-only: the per-host entry dispatches, because the resolver answers `python3`.
  - both: the shared entry runs the gates and the per-host entry steps aside.
  - The resolver raises, or there is no library: the per-host entry dispatches.

  The per-host entry only adds to what starts today and never suppresses the shared one. So no host shape runs fewer
  gates than at the base. The subprocess tests `test_a_python3_only_path_starts_the_per_host_entry`,
  `test_a_python_only_path_starts_the_shared_entry` and `test_a_per_host_entry_steps_aside_on_a_both_path` exercise
  all three shapes. A `python` that resolves but does not run is an accepted Residual. The base already lets anyone
  who can edit settings append the marker to a shared entry or remove the entry, and `registration --check` reports
  either as drift.
- `local_settings_file` / `_git_dir_noexec`. A `gitdir:` or `commondir` that points outside the checkout names
  `<parent of the resolved common dir>/.claude/settings.local.json`, and only on POSIX, only when that common dir is
  an existing directory named `.git` that is not the git dir itself. Otherwise the file is `project_dir`'s, and on
  Windows it always is. Both pointer files come from git and never from tracked content. Changing them already
  requires write access to the repository's git dir. The write merges fixed per-host entries into a fixed filename
  and keeps every other key, so it cannot overwrite a file an attacker chooses.
- Atomic write. The temp file sits beside the target and is removed on any `BaseException` before the outer
  `except OSError`. `test_write_json_atomic_removes_its_temp_file_when_the_replace_fails` passes. The 0600 mode
  matches `gate_scoped_temp`'s existing write of the same file. The callers that use the `sort_keys` default are
  unchanged.
- The existing JSON and the other keys. `_read_local_settings` rejects JSON that will not parse and a wrong type at
  the top level, at `hooks` or at an event value, with exit 2 and the file untouched (`_check_rejections`). Removal
  matches only hooks that carry both the exact `LAUNCHER` and the trailing marker. Key order and project hooks
  survive (`_check_writes_then_removes`). A failed write leaves the bytes unchanged (`_check_failed_write`).
- `kiro_command`. Its only inputs are module constants (`SHARED_INTERPRETER`, `INTERPRETER_FLAGS`, event keys).
  `KIRO_LAUNCHER` contains no `"`, `$`, backtick, backslash, `%` or `!`, so it passes unchanged through a JSON string
  and a double-quoted argument in POSIX shells, cmd and PowerShell. The descriptors are unchanged from the base
  (`test/test_kiro_hook_commands.py` pins their equality), so the change adds no new behaviour, including on a
  missing file.
- Interpreter resolution and PATH. `hook_interpreter` only looks names up through `shutil.which` and never starts a
  process. The per-host `python3` is resolved by the harness exactly as `python` is today. The self-test spawns the
  resolved path as before, but now looks up only `<name>.exe` on Windows and excludes the Store alias, which is
  narrower than the base's `shutil.which("python") or shutil.which("python3")`. No new trust is placed in PATH.
- stdin. The step-aside drains stdin under the same `isatty` guard that the dispatch path uses.
- Logging. The messages carry paths, interpreter names and paths, JSON decoder positions, and per-host hook fields
  (matcher, timeout, command, event). No value of another settings key is printed or logged, and the step-aside
  writes nothing.

Verdict: CLEAN
