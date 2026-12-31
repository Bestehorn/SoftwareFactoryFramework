# Tasks — issue #209: enable the git hooks automatically and rewrite them in Python

Tier: M.

## Wave 1 — Shared stubs, the setup step, the resolver's `names` keyword

- [x] 1.1 TEST: `test/git_hook_stubs.py`, loaded by path. `recording_venv` builds a venv and installs, with
  `--no-index --no-deps`, a `zipfile`-written wheel whose console script appends the agreement test's `STUB|`, `ARG|`
  and `END|` lines to `calls.log` and exits with the row's status. `copy_tools` copies that launcher as `pre-commit`
  and `python` into a layout's venv. — Files: test/git_hook_stubs.py — Validates: UB-1, UB-2, UB-4, UB-5 (helper of
  2.1, 2.2, 3.5; no assertion of its own)
- [x] 1.2 TEST: `src/payload/test/test_setup_hooks.py` (new) loads `setup_hooks.py` by path after asserting that the
  file exists (`test_install_mode.py` `load_by_path`), so its red is an assertion. Real git in `tmp_path`,
  `GIT_CONFIG_SYSTEM`, `GIT_CONFIG_GLOBAL` and `GIT_CEILING_DIRECTORIES` (at `tmp_path.parent`) set through
  `pytest.MonkeyPatch`. `effective` pins the `-z --show-scope` entry layout, returns None on exit 1 with no output,
  else raises `SetupHooksError`. Property-based, bounded: for drawn foreign values at system or global scope
  (absolute, relative, `~/`, with spaces), `enable` leaves the effective value resolving to `.githooks`, each foreign
  value still listed (AC-1.3). A `--worktree` value exits 1 naming the value and `worktree` (AC-1.4). The local value
  is `.githooks`; a linked worktree resolves to its own (UB-6). Execute bits are set where `os.name != "nt"`, modes
  unchanged on Windows (UB-7). No `.githooks` exits 1 naming the path; the baseline and system-value notes appear
  under their conditions (UB-8). A no-commit record changes no scope and no config byte; an unreadable one raises
  `ModeRecordError` (UB-10). `--session-start` exits 3 outside a top level and on no-commit, 0 silent or with the
  repaired line, 1 with the failure line naming the setup command (AC-2.1 to AC-2.3, UB-11). Standard-library
  imports only, as `test_toolchain_manifest.py` `test_the_tool_imports_only_the_standard_library` checks (AC-3.2).
  The mode-record constants equal `install_mode`'s, the `GIT_LOCAL_ENV` copy `framework_settings`'. — Files:
  src/payload/test/test_setup_hooks.py — Validates: AC-1.3, AC-1.4, AC-2.1, AC-2.2, AC-2.3, AC-3.2, UB-6, UB-7, UB-8,
  UB-10, UB-11
- [x] 1.3 TEST: `src/hooks/tests/test_hook_interpreter.py`: `hook_interpreter(which=..., names=(...))` resolves only
  the names given and keys `HookInterpreterNotFoundError.details` by them; without `names` it resolves
  `HOOK_INTERPRETERS`. — Files: src/hooks/tests/test_hook_interpreter.py — Validates: AC-3.4, AC-3.5
- [x] 1.4 IMPL: `src/payload/scripts/setup_hooks.py` per design C2: the `SetupHooksError` family, `ScopedValue`, the
  `GitRunner` and `GitAnswer` protocols, `LocalGit`, `effective`, `resolves`, `no_commit`, `enable`, `session_start`,
  and the command line with the C2 table's lines and statuses. — Files: src/payload/scripts/setup_hooks.py —
  Validates: AC-1.3, AC-1.4, AC-2.1, AC-2.2, AC-2.3, AC-3.2, UB-6, UB-7, UB-8, UB-10, UB-11
- [x] 1.5 IMPL: `hooklib.hook_interpreter` gains the keyword `names`, default `HOOK_INTERPRETERS`; existing callers are
  unchanged. — Files: src/hooks/hooklib.py — Validates: AC-3.4, AC-3.5

## Wave 2 — The hook program, the session-start gate, the installer

- [x] 2.1 TEST: `test/test_git_hooks.py` (new): real `git commit` and `git push` with
  `-c core.hooksPath=<copy of templates/githooks>`, tools from `git_hook_stubs.copy_tools`. Both templates are
  byte-identical, parse with `feature_version=(3, 9)` and import only the standard library; a copy under another name
  exits 1 naming itself (AC-3.1). Their first line equals `#!/usr/bin/env ` plus `GIT_HOOK_INTERPRETER`, read by path
  from `src/hooks/gate_git_hooks.py` after asserting that it exists (AC-3.4). The call is `run --hook-stage pre-commit --config <config>` from
  `venv/Scripts/pre-commit.exe` when it exists, else `venv/bin/pre-commit` (UB-1). A standard input larger than a pipe
  buffer, written through `Popen.stdin`, raises no `OSError` and the hook exits 0; a failed mypy stage fails the push;
  no runner call without the outage marker; with it `run_tests.py` runs, and a missing runner or a failing run exits 1
  (UB-2). No venv `pre-commit` fails the commit, no venv `python` the push; `python` alone warns, exits 0, records no
  stage call (UB-4). A linked worktree with no record runs the main checkout's venv (UB-6). — Files:
  test/test_git_hooks.py — Validates: AC-3.1, AC-3.4, UB-1, UB-2, UB-4, UB-6
- [x] 2.2 TEST: `test/test_framework_root_agreement.py`: stubs from `git_hook_stubs.copy_tools` replace the `#!/bin/sh`
  stubs, and `hook_record_forms` drops the shell's `pwd` form; its rows and bounded Hypothesis property still hold the
  hooks to the launcher's and both resolvers' root, the work-tree config before the root's. — Files:
  test/test_framework_root_agreement.py — Validates: UB-3, UB-5
- [x] 2.3 TEST: `src/hooks/tests/test_gate_git_hooks.py` (new): a temp project holding, as `scripts/setup_hooks.py`,
  a copy of the first file that exists of `HOOKS_DIR.parent / "payload" / "scripts" / "setup_hooks.py"` and
  `HOOKS_DIR.parents[1] / "scripts" / "setup_hooks.py"`, as `test_delivery_gates.py` `ACCESSOR_SOURCES` picks its
  source; `which` patched; 1.2's git environment, the ceiling at `tmp_path.parent`. It loads `gate_git_hooks.py`, and
  `session_start` from the copy, by path after asserting that each file exists, as 1.2 does. An unset, a global and a
  system value give the repaired line, the listing ending `local .githooks` (AC-2.1). `config.lock` gives the setup
  command and git's error; a worktree value the command, the value and `worktree`; bytes and listing unchanged
  (AC-2.2). `.githooks`, `./.githooks`, `.githooks/`, the absolute path, on Windows in another letter case, and a
  linked worktree give no output, `<common>/config` unchanged (AC-2.3). The gate looks up `GIT_HOOK_INTERPRETER`
  (AC-3.4). `which` giving None, then a `WindowsApps` path, prints the interpreter message; a usable path prints none
  (AC-3.5, AC-3.6). No `.githooks` with a global value prints the command and the path, bytes unchanged (UB-8). A
  no-commit record with `which` giving None prints and changes nothing (UB-10). Outside git, and in a subdirectory of
  a work tree whose value is unset: no output, bytes unchanged, `session_start(cwd=<that subdirectory>)` returns 3,
  `hooks.py selftest` passes (UB-11). `SETUP_TIMEOUT_SECONDS` is below the session-start registration's timeout. —
  Files: src/hooks/tests/test_gate_git_hooks.py — Validates: AC-2.1, AC-2.2, AC-2.3, AC-3.4, AC-3.5, AC-3.6, UB-8,
  UB-10, UB-11
- [x] 2.4 TEST: `src/hooks/tests/test_dispatcher.py`: `_present_in_order("session-start", ...)` lists
  `git-hooks-path` after `continuous-work-reinject`. — Files: src/hooks/tests/test_dispatcher.py — Validates: AC-2.1
- [x] 2.5 TEST: `src/hooks/tests/test_bypass_spellings.py`: `python scripts/setup_hooks.py` joins the allowed commands;
  every refused spelling stays refused. — Files: src/hooks/tests/test_bypass_spellings.py — Validates: UB-9
- [x] 2.6 TEST: `src/payload/test/test_framework_installer_commands.py`; `framework_installer_fixtures.py`
  `SIBLING_MODULES` adds `setup_hooks`. `install` with a foreign global value exits 0, the listing ending
  `local .githooks`; with `<common>/config.lock` it exits 1 naming every written path (AC-1.1). The same for `apply`
  in an update worktree (AC-1.2). A fixture release with bash hooks and a `scripts/setup-hooks.sh` row, whose source
  `templates/setup-hooks.sh.template` is joined from parts as `framework_installer_fixtures.py` joins its names, is
  installed, committed and its local value unset, the listing then holding no `local` entry;
  `python <checkout>/src/payload/scripts/setup_hooks.py` in the update worktree ends the listing with
  `local .githooks`, and `apply` of a release with the checkout's hooks leaves the template bytes in `.githooks/` and
  no `scripts/setup-hooks.sh` (AC-4.3). `plan` and `install --plan-only` leave `<common>/config` unchanged with no
  recorded `config` write (UB-12); `test_install_git_calls_are_isolated` and `test_apply_commits_nothing` hold
  unchanged. — Files: src/payload/test/test_framework_installer_commands.py,
  src/payload/test/framework_installer_fixtures.py — Validates: AC-1.1, AC-1.2, AC-4.3, UB-12
- [x] 2.7 IMPL: the hook program of design C1 in both templates, `#!/usr/bin/env python` and LF. — Files:
  templates/githooks/pre-commit, templates/githooks/pre-push — Validates: AC-3.1, UB-1, UB-2, UB-3, UB-4, UB-5, UB-6
- [x] 2.8 IMPL: `src/hooks/gate_git_hooks.py` per design C4: `HOOK`, `EVENT`, `ORDER`, `GIT_HOOK_INTERPRETER`,
  `SETUP_TIMEOUT_SECONDS`, the module-level `which`; `run(ctx)` checks the top level, runs
  `<framework root>/scripts/setup_hooks.py --session-start` under `-I -X utf8`, maps its statuses, and adds the
  interpreter line from `lib.hook_interpreter(which=which, names=(GIT_HOOK_INTERPRETER,))`. — Files:
  src/hooks/gate_git_hooks.py — Validates: AC-2.1, AC-2.2, AC-2.3, AC-3.4, AC-3.5, AC-3.6, UB-8, UB-10, UB-11
- [x] 2.9 IMPL: `framework_installer/commands.py` `write_all` and `apply_changes` call `enable_tracked_hooks(root=root)`
  after their last write inside `naming_written`; it calls `setup_hooks.enable(root=root, git=ProjectGit(root=root))`
  and re-raises a `SetupHooksError` as `InstallerError`. The `framework_install.py` docstring names `setup_hooks`. —
  Files: src/payload/scripts/framework_installer/commands.py, src/payload/scripts/framework_install.py — Validates:
  AC-1.1, AC-1.2, AC-4.3, UB-12

## Wave 3 — Retire the bash files, restate the texts, the end-to-end module

- [ ] 3.1 TEST: `test/test_git_hooks_texts.py` (new). Both prompts' Part 2.3 names `python scripts/setup_hooks.py`;
  every Part 2.2 and 2.3 sentence naming it names who runs it (the setup agent, `framework_install.py`, the
  session-start gate); no prose sentence affirms running `setup-hooks.sh` (`test_install_mode_texts.py` `_affirms`)
  (AC-1.5). `update.txt` step 3 names `python <staging>/src/payload/scripts/setup_hooks.py` (AC-1.6). The
  `templates/githooks/` and `setup_hooks.py` rows are `shared` (AC-3.1, AC-3.2); no row targeting `.githooks/` or
  `scripts/setup_hooks.py` has a source whose first line names `sh` or `bash` (AC-3.3). No
  `templates/githooks/` first line names `bash` or `sh`, no `templates/setup-hooks.sh.template` exists, no row targets
  `scripts/setup-hooks.sh` (AC-4.1). No file under `prompts/`, `clients/`, `templates/`, or `src/` outside
  `src/hooks/tests/` and `src/payload/test/`, holds `scripts/setup-hooks.sh`, except `update.txt`'s obsolete-file
  sentence (AC-4.2). The `.githooks/` row keeps `"executable": true`; Part 2.2 of both prompts names `--chmod=+x`
  (UB-7). — Files: test/test_git_hooks_texts.py — Validates: AC-1.5, AC-1.6, AC-3.1, AC-3.2, AC-3.3, AC-4.1,
  AC-4.2, UB-7
- [ ] 3.2 TEST: `test/test_framework_install_layout.py` `D6_SHARED`: `("src/payload/scripts/setup_hooks.py",
  "scripts/setup_hooks.py", None, False)` replaces the template row. — Files: test/test_framework_install_layout.py —
  Validates: AC-3.2, AC-3.3, UB-7
- [ ] 3.3 TEST: `test/test_install_mode_texts.py`: the `DivergingStep` "Part 2.2 items 1, 2, 4, 5" becomes items 1, 2,
  4 without `scripts/setup-hooks.sh`; the Rule 8 Part 2.3 row holds. — Files: test/test_install_mode_texts.py —
  Validates: UB-10
- [ ] 3.4 TEST: `test/test_layout.py` `resolves`: a token that `config/toolchain.json` `files` maps as a source
  resolves, so the toolchain rows may name the deleted template until promotion. — Files: test/test_layout.py —
  Validates: AC-4.1 (keeps `test_layout.py` green after 3.6; no red of its own)
- [ ] 3.5 TEST: `test/e2e_installer/e2e_git_hooks.py` (new), collected by its `pytest.ini`; a lazy per-module world: a
  framework built as `e2e_installer.py` builds it, keeping the shipped `layout.json`; `foreign.gitconfig`, given only
  to the children as `GIT_CONFIG_GLOBAL`, names the absolute path, in forward slashes, of a marker-writing
  `foreign-hooks/` outside both clones; a bare `remote.git`; a `git_hook_stubs.recording_venv` per clone.
  `framework_install.py install` sets up clone A; a session-start dispatcher run, started as `hooks.py selftest`
  `spawn` does, repairs clone B. Each commits and pushes with literal argument lists free of `-c core.hooksPath` and
  `--no-verify`, the listing read before each showing the global value. `calls.log` holds one pre-commit-stage and
  one pre-push-stage call per clone, no foreign marker exists, the remote's `main` equals HEAD, and clone B's
  dispatcher output holds the repaired line naming `global`. — Files: test/e2e_installer/e2e_git_hooks.py —
  Validates: AC-5.1, AC-5.2, AC-5.3, AC-1.1, AC-2.1
- [ ] 3.6 IMPL: `layout.json`'s `src/payload/scripts/setup_hooks.py` → `scripts/setup_hooks.py` row replaces the
  template row, and `templates/setup-hooks.sh.template` is deleted. — Files:
  src/payload/scripts/framework_installer/layout.json, templates/setup-hooks.sh.template — Validates: AC-3.2, AC-3.3,
  AC-4.1
- [ ] 3.7 IMPL: `prompts/setup-claude.txt`, every row of the design C5 table's `setup-claude.txt` column (Part 2.3:
  the setup agent runs `python scripts/setup_hooks.py`). — Files: prompts/setup-claude.txt — Validates: AC-1.5,
  AC-4.2, UB-7, UB-10
- [ ] 3.8 IMPL: `prompts/setup-kiro.txt`, every row of the design C5 table's `setup-kiro.txt` column. — Files:
  prompts/setup-kiro.txt — Validates: AC-1.5, AC-4.2, UB-7
- [ ] 3.9 IMPL: `prompts/update.txt` step 3 runs `python <staging>/src/payload/scripts/setup_hooks.py` from the
  worktree root and names an earlier release's `scripts/setup-hooks.sh` as obsolete, removed by step 4's inventory or
  `apply`'s `remove`. — Files: prompts/update.txt — Validates: AC-1.6, AC-4.2, AC-4.3
- [ ] 3.10 IMPL: `templates/README.md` and `.gitattributes` per design C6. — Files: templates/README.md,
  .gitattributes — Validates: AC-4.1, AC-4.2

## Final

- [ ] F.1 E2E: `test/e2e_installer/e2e_git_hooks.py` runs in the CI job `installer-e2e` of `.github/workflows/ci.yml`
  on `ubuntu-latest` and `windows-latest`, the workflow unchanged; the PR head's verdict on both runners, read through
  `scripts/github_wrapper.py`, is the merge condition. — Files: test/e2e_installer/e2e_git_hooks.py — Validates:
  AC-5.1, AC-5.2, AC-5.3, AC-4.1

## Notes

- `gate_git_hooks.GIT_HOOK_INTERPRETER`, and with it the templates' first line, is provisional (`python`) until Q001 in
  `qa_log.md` is answered; an answer changes both, and 2.1 holds them equal.
- What design C6 leaves to the promotion run is named by no task.
