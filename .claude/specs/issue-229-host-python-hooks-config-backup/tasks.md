# Tasks — issue #229: start the git hooks with the host's Python and back up `.git/config`

Tier: M. Inputs: `requirements.md` (AC-1.1 to AC-5.2, UB-1 to UB-6, frozen) and the approved `design.md` (DL-011). A
TEST task writes the rows that design § Testing Strategy and § Correctness Properties name, with their oracles; an
IMPL task builds the design sections it names, with their symbols and texts. Wave split: DL-012.

## Every wave

- Product files only: no task edits `CLAUDE.md`, `.claude/` outside this spec directory, `.githooks/`, the installed
  `scripts/`, `.github/workflows/` or `config/toolchain.json`.
- TEST tasks together, then the wave's commands once (red); IMPL tasks together, then the commands once (green); one
  commit per wave. Captures per `spec-phase-implement.md`: `evidence/red/wave-<n>.txt`, `evidence/green/wave-<n>.txt`.
- Red on an assertion, never on import or collection: a name, keyword or seam of `setup_hooks.py` is asserted before
  it is used or patched (`test_setup_hooks.py` `load_script`'s `names`, `require_keyword`; an `ast` read elsewhere).
  A row marked "passes before" is a guard, as is every module of a command that no TEST task of the wave edits.
- An IMPL task restates the docstring of each product file it changes; shipped code stays Python 3.9 standard library.

## Wave 1 — the guarded config write (C3)

The commands of waves 1 and 2, started together:

```
python scripts/run_tests.py src/payload/test/test_setup_hooks.py src/payload/test/test_framework_installer_*.py \
  src/hooks/tests/test_gate_git_hooks.py test/test_git_hooks*.py test/test_{install_mode,framework_root}_agreement.py \
  test/test_framework_install_layout.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [x] 1.1 TEST: design § Testing Strategy AC-4.1 and AC-4.2 and P1, over the writes `core.hooksPath` (each mode) and
  `push.default` and over the three forms; P1 drives `_write_config(git=, common=, arguments=)` with a `DamagingGit`,
  the step C3 defines, never a form. Red: every row that expects a copy or a restore (no write makes a copy today).
  Passes before: the planted-`config.lock` case and `test_an_undamaged_write_leaves_no_copy`. — Files:
  `src/payload/test/test_setup_hooks.py` — Validates: AC-4.1, AC-4.2 — Pair: 1.3
- [x] 1.2 TEST: `test_plan_and_plan_only_write_no_git_config` also asserts that no `config.framework-backup-*` exists
  in the common directory. Passes before. — Files: `src/payload/test/test_framework_installer_commands.py`
  — Validates: UB-5 — Pair: 1.3
- [x] 1.3 IMPL: C3 with § Data "The copy" and "Prior settings": `_write_config(*, git, common, arguments)` steps 1 to
  6, `common` through its callers, `_restore` steps 1 to 4, the messages of § Error handling for a write,
  `GitWriteError`'s `restored` and `copy`; the docstrings of `GitWriteError` and FILES. — Files:
  `src/payload/scripts/setup_hooks.py` — Validates: AC-4.1, AC-4.2, UB-5 — Pair: 1.1, 1.2

## Wave 2 — selection, the record and the forms (C2, C4)

Commands: those of wave 1.

- [x] 2.1 TEST: design § Testing Strategy AC-1.1 to AC-3.4 and P2, with fake `lookup_command` and `run_probe`;
  AC-4.2's row and P1 gain the record write, and so does AC-4.1's row (its `CopyCheckingGit` counts `--replace-all
  framework.gitHookCommand` as a write); `World.project()` writes the record `host_command()` (this module's) first;
  `host_command()` and every `setup_hooks` name these rows add are read inside a row, never at import
  (`test/test_git_hooks.py` loads this module at import). Red: the new rows, and every row whose world writes the
  record, on the assertion that `select_command` is defined. — Files: `src/payload/test/test_setup_hooks.py`
  — Validates: AC-1.1 to AC-1.3, AC-2.2, AC-3.1 to AC-3.4, AC-4.2, UB-1 — Pair: 2.6
- [x] 2.2 TEST: `test_install_fails_where_no_candidate_works` (design AC-3.1). Red: on the assertion that
  `setup_hooks` defines `lookup_command` and `run_probe`. — Files:
  `src/payload/test/test_framework_installer_commands.py` — Validates: AC-3.1 — Pair: 2.6
- [x] 2.3 TEST: the gate module's project fixtures write the record `host_command()` first (AC-3.4), the gate
  module's own `host_command()`, built on `setup_hooks.select_command` loaded by path, not `test_setup_hooks.py`'s;
  `test_the_setup_childs_probes_fit_within_its_bound`. Red: that row and the rows whose fixture writes the record, on
  the assertion that `setup_hooks` defines `select_command` and `PROBE_TIMEOUT_SECONDS`. — Files:
  `src/hooks/tests/test_gate_git_hooks.py` — Validates: AC-3.4, UB-1, UB-6 — Pair: 2.6
- [x] 2.4 TEST: design "C2's copies" (`test_the_hook_commands_agree`, `test_both_path_lookups_agree`) and "The PATH
  with one working candidate" (`python3_only_path`, `test_the_one_candidate_path_runs_only_python3`). Red: the two
  agreement rows. Passes before: the one-candidate row. — Files: `test/test_git_hooks.py`, `test/git_hook_stubs.py`
  — Validates: AC-1.1, AC-1.2; the PATH of AC-2.1 and AC-5.1 — Pair: 2.6
- [x] 2.5 TEST: the setup lines after the set line are the `push.default` line, then `LINE_COMMAND`. Red: nothing
  follows the `push.default` line today. — Files: `test/e2e_installer/e2e_no_commit_git_hooks.py` — Validates:
  AC-1.3, UB-3 — Pair: 2.6
- [x] 2.6 IMPL: C2 (`HOOK_COMMANDS` to `write_record`, the seams read at call time) and C4 (`enable` selecting before
  any check or write and recording last, `EnableResult.command`, `LINE_COMMAND`, `session_start`'s `_reselect` and
  exit codes), the messages of § Error handling for the selection and the record, the module docstring, USAGE, FILES,
  EXIT CODES and `_parser`'s `--session-start` help. — Files: `src/payload/scripts/setup_hooks.py` — Validates:
  AC-1.1 to AC-3.4, AC-4.2, UB-1, UB-6 — Pair: 2.1 to 2.5

## Wave 3 — the header, the gate, the end-to-end module and the texts (C1, C5, C6, C7)

The first command holds wave 1's modules and the text, layout and hook-runtime suites, as guards:

```
python scripts/run_tests.py src/hooks/tests src/payload/test/test_setup_hooks.py \
  src/payload/test/test_framework_installer_*.py src/payload/test/test_{install_mode_companion,framework_settings}.py \
  src/payload/test/test_instruction_corpus_budget.py test/test_git_hooks*.py test/test_*_texts.py \
  test/test_setup_prompts_*.py test/test_*_{contract,layout,agreement,instructions,budget}.py test/test_layout.py \
  test/test_{post_activity_prompts,no_ai_attribution_rule,agent_rule_references,toolchain_manifest}.py \
  test/test_{framework_entries,session_title}.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [x] 3.1 TEST: design "Pins this change restates or removes" for `test_git_hooks.py`, and AC-2.1's
  `test_the_hooks_start_with_the_recorded_command`. Red: that row and `test_the_first_two_lines_are_the_header` (line
  one is `#!/usr/bin/env python`). Passes before: the byte-identical, parse and standard-library rows, and the UB-2
  and UB-3 hook rows, which run through the header once 3.5 lands. — Files: `test/test_git_hooks.py` — Validates:
  AC-2.1, UB-2, UB-3, UB-4 — Pair: 3.5
- [x] 3.2 TEST: the same section for `test_git_hooks_texts.py`. Red:
  `test_each_githooks_template_starts_with_the_header`. Passes before: the restated shell-script row and
  `test_the_row_ships_in_the_shared_tree`. — Files: `test/test_git_hooks_texts.py` — Validates: AC-2.1, UB-4
  — Pair: 3.5
- [x] 3.3 TEST: the same section for the gate module (`test_the_gate_hands_on_both_lines_of_the_setup_child`, one row
  per mode, in place of the interpreter rows, naming 2.3's `host_command()`), and `test_hook_interpreter.py`'s
  docstring and `names` section comment. `test_the_gate_hands_on_both_lines_of_the_setup_child` runs with the gate's
  `lib.hook_interpreter` replaced, through `monkeypatch`, by a fake that raises `HookInterpreterNotFoundError` naming
  `python` as not found, so a gate that still judges an interpreter prints a third line. Red: that row (today's `run`
  appends `INTERPRETER_LINE`). Passes before: every other row. — Files:
  `src/hooks/tests/test_gate_git_hooks.py`, `src/hooks/tests/test_hook_interpreter.py` — Validates: AC-3.2, AC-3.4,
  UB-1, UB-6 — Pair: 3.6
- [x] 3.4 TEST: `test/e2e_installer/e2e_hook_command.py` (new), design "The end-to-end module", each step's exit
  status recorded and asserted by its row; `e2e_git_hooks.py` as "Pins this change restates or removes" states (the
  foreign hooks' two lines built from `setup_hooks.RECORD_KEY` and `HOOK_COMMANDS[0]`, as
  `test_the_first_two_lines_are_the_header` builds them). Red: the AC-5.1 row (its commit fails: the hook starts
  `python`). Passes before: the AC-5.2 row (waves 1 and 2 built the restore) and `e2e_git_hooks.py`'s rows (no
  foreign hook runs). — Files: `test/e2e_installer/e2e_hook_command.py`, `test/e2e_installer/e2e_git_hooks.py`,
  `test/git_hook_stubs.py` (`python3_only_path`, DL-019) — Validates: AC-5.1, AC-5.2, AC-2.1, UB-2 — Pair: 3.5
- [x] 3.5 IMPL: C1 and § The header: lines one and two exactly as quoted, "HOW GIT STARTS IT", `path_lookup`'s
  docstring naming its copy; nothing else changes, no `MSYS2_ARG_CONV_EXCL`, both files byte-identical, their modes
  kept. — Files: `templates/githooks/pre-commit`, `templates/githooks/pre-push` — Validates: AC-2.1, AC-5.1, UB-2,
  UB-3, UB-4 — Pair: 3.1, 3.2, 3.4
- [x] 3.6 IMPL: C5 (the interpreter names and the imports only they used go; `run` hands on the child's standard
  output for its exit 0 and 1; `SETUP_TIMEOUT_SECONDS` stays; the docstring restated) and C2's `hooklib.py` comment
  line and `hook_interpreter` docstring. — Files: `src/hooks/gate_git_hooks.py`, `src/hooks/hooklib.py` — Validates:
  AC-3.2, AC-3.3, AC-3.4, UB-6 — Pair: 3.3
- [x] 3.7 IMPL: C6 for the prompts: Part 2.2's clause and Part 2.3's paragraph in both setup prompts, no added
  Part 2.3 sentence naming `python scripts/setup_hooks.py`; the gate descriptions' "its lines"; `update.txt` step 3's
  clause. — Files: `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt` — Validates: AC-1.3,
  UB-1 — Pair: none; the wave's text modules are its guards
- [x] 3.8 IMPL: C6 for `templates/README.md` (its row and its Git hooks pattern paragraph) and the map's git-hooks
  passage (the one that begins "The no-commit git hooks (issue #179)"; the once-per-clone bullet stays for the
  promotion run), the map under its cap. — Files: `docs/forLLMConsumption.md`, `templates/README.md` — Validates:
  AC-1.3, UB-1 — Pair: none; guards as 3.7

## Final

E2E: `test/e2e_installer/e2e_hook_command.py` (3.4), collected by `test/e2e_installer/pytest.ini` and run by the
`installer-e2e` job of `.github/workflows/ci.yml` on `ubuntu-latest` and `windows-latest` through
`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`; its verdict on the pushed head is the E2E
evidence. No human step.

- [ ] F.1 VERIFY: the conductor, after wave 3's commit:
  1. `git fetch origin --prune --no-auto-gc`, then `git merge origin/main`, each conflict resolved line by line
     (`keep-git-clean.md`).
  2. `python scripts/run_checks.py --group lint --group types --group security`, every failure fixed in one pass.
  3. On the merged head, green with no skip or xfail, in `evidence/green/final.txt`, first line `# tasks: F.1`: the
     wave commands (wave 3's unit command holds every module of the one of waves 1 and 2, so it runs once), then the
     installer end-to-end suite. The map stays under its cap (both `test_instruction_corpus_budget.py` modules).
  4. `git diff --name-only origin/main...HEAD` names only the paths of design § Files, this spec directory and the
     ledger files: no `layout.json` (UB-4) and no toolchain file.
  5. Each § Residuals line of `requirements.md` and `design.md` routed to a findings-ledger row gets one
     `python scripts/memory_compile.py ledger add` where `python scripts/memory_compile.py search <terms>` finds
     none; the lines routed to the promotion run are named in the pull request body; the rows committed before the
     push; `tmp/` emptied.
  6. One push; `create-pr`; the PR's `ci` run (`python scripts/github_wrapper.py ci runs --sha <head SHA>`) awaited
     with `wait-run <id> --timeout-seconds 540` in the foreground, re-issued while it exits 11. `get-jobs <id>` shows
     every job `success`; `get-logs <id>` shows both rows of `e2e_hook_command.py` passed, none skipped, in both
     `installer-e2e` legs. A red run is read whole, its failures grouped by root cause and all fixed before one push.
  7. `adversarial-verifier` on the pushed head with the run id, then one delta-mode pass of the review panel over the
     implemented diff, an A/B finding on the code reopening its tasks (`spec-phase-implement.md` § VERIFY).
  8. `evidence/REPORT.md`, citing step 6's verdict captured to `evidence/regress/ci-<run id>-<sha>.txt`.

  — Files: `evidence/`, `docs/findings-ledger.md` (by the tool) — Validates: AC-2.1, AC-5.1, AC-5.2 in CI on both
  legs; UB-4 (step 4) — Pair: 1.1 to 3.8

## Coverage

| Id | TEST | IMPL |
|---|---|---|
| AC-1.1, AC-1.2 | 2.1 (P2), 2.4 | 2.6 |
| AC-1.3 | 2.1, 2.5 | 2.6, 3.7, 3.8 |
| AC-2.1 | 3.1, 3.2, 3.4, F.1 | 3.5 |
| AC-2.2, AC-3.3 | 2.1 | 2.6 (AC-3.3: 3.6) |
| AC-3.1 | 2.1 (P2), 2.2 | 2.6 |
| AC-3.2 | 2.1, 3.3 | 2.6, 3.6 |
| AC-3.4 | 2.1, 2.3, 3.3 | 2.6, 3.6 |
| AC-4.1 | 1.1 | 1.3 |
| AC-4.2 | 1.1 (P1), 2.1 (the record write) | 1.3, 2.6 |
| AC-5.1, AC-5.2 | 3.4, F.1 | 3.5 (AC-5.2: 1.3, 2.6) |
| UB-1 | 2.1, 2.3, 3.3, and the unchanged `core.hooksPath` rows | 2.6, 3.7, 3.8 |
| UB-2 | 3.1, 3.4 | 3.5 |
| UB-3 | 2.5, 3.1, and the unchanged chain rows of `e2e_no_commit_git_hooks.py` | 3.5 |
| UB-4 | 3.1, 3.2, F.1 step 4 | 3.5 |
| UB-5 | 1.2 | 1.3 |
| UB-6 | 2.3, 3.3 | 2.6, 3.6 |
