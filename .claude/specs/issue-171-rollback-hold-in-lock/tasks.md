# Tasks — hold a rolled-back or skipped release in the lock (issue #171)

Tier: M. Inputs: `requirements.md`, `design.md` (approved, `review/review-latest.md`). A TEST task writes the tests
design § Testing Strategy names, with the oracles § Correctness Properties gives their criteria. Paths are relative to
the worktree root. An installer test loads the engine with `fx.load_installer(monkeypatch=...)` in its own body, as
`test_framework_installer_git.py` states, so a missing name fails it on an assertion, never on collection. A row that
passes a keyword this change adds first asserts that the keyword exists (`inspect.signature(decide).parameters`,
`dataclasses.fields(Lock)`). A TEST task marked `(pins)` writes no row: the suites it names run unchanged and are
green in both runs. Each IMPL task updates the module docstring of every product file it writes for what it adds
(design D8); the module docstring of `src/payload/scripts/framework_update_check.py` is the call contract, and only
4.4 writes it. A wave runs its modules red, then its IMPL tasks, then the same modules green, each run through
`scripts/run_tests.py`.

## Wave 1 — the check's decision and the shared git reads

```
python scripts/run_tests.py src/payload/test/test_framework_update_check.py \
  src/payload/test/test_framework_installer_git.py src/payload/test/test_framework_installer_cache.py \
  src/payload/test/test_framework_installer_commands.py test/test_framework_update_check_texts.py \
  test/test_framework_update_issue_texts.py
```

- [x] 1.1 TEST: unit rows: `lock_holds` over every document shape (no member, `[]`, an entry the guarded reading
  refuses, a member that is not a list, bytes that do not decode or parse, a nesting `RecursionError`);
  `test_decide_holds_the_locked_tag` and `test_decide_without_a_matching_hold_is_unchanged` (Hypothesis, Correctness
  Properties AC-1.1 and AC-5.1); `read_record` accepting `held` `rolled-back` and `_is_kept` refusing it; `_line`
  printing `held <tag>: rolled-back (<source>)` with no `until`. The existing `decide` rows, which pass no hold,
  unchanged. — Files: src/payload/test/test_framework_update_check.py — Validates: AC-1.1, AC-5.1, UB-4
- [x] 1.2 TEST (pins): the pins of 1.4's refactor: `test_names_only_on_stdin` and `test_every_call_is_isolated`
  (`CacheGit.read_blobs`), `test_non_ancestor_tag_refused` (`CacheGit.on_main`), the `install` rows
  (`release_commit`). — Files: src/payload/test/test_framework_installer_git.py,
  src/payload/test/test_framework_installer_cache.py, src/payload/test/test_framework_installer_commands.py —
  Validates: UB-7
- [x] 1.3 IMPL: `LOCK_RELATIVE`, `FIELD_HELD_RELEASES`, `REASON_ROLLED_BACK`; the guarded tag reading beside
  `_is_release_tag`; `lock_holds`; `decide(holds=)` in D3's order; `_held_is_valid` accepting `rolled-back`; `_line`
  through `LINE_HELD` (D2, D3). — Files: src/payload/scripts/framework_update_check.py — Validates: AC-1.1, AC-5.1,
  UB-4
- [x] 1.4 IMPL: `IsolatedGit.read_objects`, `IsolatedGit.resolve_commit` and `IsolatedGit.is_ancestor` (D4 steps 4
  and 5), called by `CacheGit.read_blobs`, `CacheGit.on_main` and `commands.release_commit`; `COMMIT_ID_RE` and
  `MESSAGE_NOT_COMMIT` move from `commands.py` to `git.py`. — Files: src/payload/scripts/framework_installer/git.py,
  src/payload/scripts/framework_installer/commands.py — Validates: UB-7

## Wave 2 — the lock member and the two hold readers

```
python scripts/run_tests.py src/payload/test/test_framework_installer_lock.py \
  src/payload/test/test_framework_update_check.py src/payload/test/test_framework_update_issue.py \
  src/payload/test/test_framework_installer_commands.py src/payload/test/test_framework_installer_verifying.py \
  test/test_framework_update_check_texts.py test/test_framework_update_issue_texts.py
```

- [x] 2.1 TEST: `render_lock` and `read_lock` with holds as D1 states them (sorted, each once, absent when empty; a
  member that is not a list of release tags refused in `read_lock`'s one `InstallerError`; a hold the guarded reading
  refuses refused by `render_lock`); `test_held_after`; `test_lock_with_holds_keeps_format_and_checksums`. The
  existing `test_lock_holds_no_url_or_hex` and `test_render_is_byte_stable` unchanged. — Files:
  src/payload/test/test_framework_installer_lock.py — Validates: AC-5.2, UB-5
- [x] 2.2 TEST: integration rows: `test_check_answers_held_from_the_working_tree_lock` (listed and throttled,
  `run_check` run as `test_a_fresh_stamp_and_a_valid_record_answer_without_listing` runs it);
  `test_listing_records_rolled_back`; `test_hold_read_starts_no_process` (Correctness Properties AC-1.3). The existing
  `run_check` rows, with no lock, unchanged. — Files: src/payload/test/test_framework_update_check.py — Validates:
  AC-1.1, AC-1.2, AC-1.3, UB-4
- [x] 2.3 TEST: `WorldSpec` gains a trunk lock and a working-tree lock, set apart as its markers are;
  `test_file_records_rolled_back_for_trunk_hold`, parametrized as `test_file_exits_landed_when_trunk_carries_tag`
  over § Testing Strategy's four worlds. The existing `test_file_records_skipped_for_closed_issue_of_tag` and the
  `take`, `hold-check`, `hold` and `release` rows unchanged. — Files: src/payload/test/test_framework_update_issue.py
  — Validates: AC-2.1, UB-1, UB-2, UB-4
- [x] 2.4 IMPL: `LOCK_PATH` and `FIELD_HELD_RELEASES` from the check; `Lock.holds`; `render_lock`, `read_lock` and
  `_lock_problems` with the guarded reading; `lock_from_bytes` factored out of `read_lock`; `held_after` (D1, D2, D4
  step 5, D6). — Files: src/payload/scripts/framework_installer/lock.py — Validates: AC-5.2, UB-5
- [x] 2.5 IMPL: `working_tree_holds(root)`, passed to `decide` by `_answer_from_record` and `_listed_answer` (D2). —
  Files: src/payload/scripts/framework_update_check.py — Validates: AC-1.1, AC-1.2, AC-1.3, UB-4
- [x] 2.6 IMPL: `REASON_ROLLED_BACK`; `trunk_holds` and the listed-file helper factored out of `trunk_installed_tag`;
  `file_step`'s held branch before `make_forge` (D2, D3); the docstring's THE STEPS `file`, EXIT STATUS 11, OUTPUT and
  RECORDS. — Files: src/payload/scripts/framework_update_issue.py — Validates: AC-2.1, UB-1, UB-4

## Wave 3 — the history report and `--rollback`

```
python scripts/run_tests.py src/payload/test/test_framework_installer_verifying.py \
  src/payload/test/test_framework_installer_commands.py
```

- [x] 3.1 TEST: `test_check_history`: `unheld rollback` and the newer tag, the tag in the entry's `path`, exactly when
  the lock's tag orders before the previous one and the lock does not hold it; the word is in `DRIFT_WORDS`. — Files:
  src/payload/test/test_framework_installer_verifying.py — Validates: AC-4.1
- [x] 3.2 TEST: `test_plan_rollback_names_hold`, `test_apply_rollback_writes_hold`,
  `test_rollback_option_refuses_a_tag_not_older` and `test_apply_keeps_newer_holds_only` (Correctness Properties
  AC-3.2, AC-3.4, AC-5.2). The existing `test_plan_refuses_older_tag` unchanged. — Files:
  src/payload/test/test_framework_installer_commands.py — Validates: AC-3.2, AC-3.4, AC-5.2, UB-4
- [x] 3.3 IMPL: `check_history(lock, previous)`; `WORD_UNHELD_ROLLBACK` joins `DRIFT_WORDS` (D7). — Files:
  src/payload/scripts/framework_installer/verifying.py — Validates: AC-4.1
- [x] 3.4 IMPL: `--rollback` on `plan` and `apply`; `UpdateCommand.check_order` with it; `UpdatePlan.rollback`,
  `new_lock` through `held_after`, `lines` with the `hold` line (D5). — Files:
  src/payload/scripts/framework_installer/commands.py, src/payload/scripts/framework_installer/cli.py — Validates:
  AC-3.2, AC-3.4, AC-5.2, UB-4

## Wave 4 — the rollback verb and the call contract

```
python scripts/run_tests.py src/payload/test/test_framework_installer_commands.py \
  src/payload/test/test_framework_installer_git.py src/payload/test/test_framework_installer_cache.py \
  test/test_framework_update_check_texts.py test/test_framework_update_command_texts.py \
  test/test_framework_update_issue_texts.py
```

- [x] 4.1 TEST: `test_rollback_commits_revert_and_hold`, `test_rollback_after_rollback_keeps_both_holds` (a framework
  of `OLDER_TAG`, `NEWER_TAG` and `v2000.01.03.1`), `test_rollback_refusals_leave_the_tree` (its refusals include an
  upper-case hexadecimal `--merge` value), `test_rollback_conflict_restores`,
  `test_rollback_failure_after_revert_restores` (the `subprocess.run` stand-in of Correctness Properties AC-3.3) and
  `test_rollback_moves_no_tag` (`rollback` and `apply --rollback`, each asserted to exit 0 before the tag lists are
  compared); each project's config takes the values of `fx.GitFixture.identity`, `core.hooksPath` naming the test's
  own hooks directory. — Files: src/payload/test/test_framework_installer_commands.py,
  src/payload/test/framework_installer_fixtures.py (a third `Release` constant beside `FIXTURE_RELEASES`;
  `FIXTURE_RELEASES` and `INSTALLED` unchanged) — Validates: AC-3.1, AC-3.3, UB-3
- [x] 4.2 TEST: `CONTRACT_PHRASES` gains `rolled-back`, held in both `CONTRACT_TEXTS`; `test_docs_name_the_verbs` and
  `test_docs_name_the_script` unchanged. — Files: test/test_framework_update_check_texts.py — Validates: AC-1.1,
  AC-1.2, AC-2.1
- [x] 4.3 IMPL: the verb: `ProjectGit.revert_merge`, `unmerged_paths`, `restore_head`, `add`, `commit` and
  `COMMIT_TIMEOUT_SECONDS`; `RollbackCommand` (D4 steps 1 to 10, the restore to `H`, the message);
  `checked_project_git` moved to `Command`; `ApplyCommand.check_tree`'s checks in the shared helper, with each verb's
  text; `cli.build_parser` registers `rollback --merge COMMIT`. — Files:
  src/payload/scripts/framework_installer/git.py, src/payload/scripts/framework_installer/commands.py,
  src/payload/scripts/framework_installer/cli.py — Validates: AC-3.1, AC-3.3, UB-3
- [x] 4.4 IMPL: the call contract: the update steps' `held` row gains `rolled-back`, with the reasons sentence and
  Writers as D8 states them, in the contract doc and the call-contract docstring. — Files:
  docs/framework-update-check.md, src/payload/scripts/framework_update_check.py — Validates: AC-1.1, AC-1.2, AC-2.1

## Wave 5 — `verify`'s history and the operator texts

```
python scripts/run_tests.py src/payload/test/test_framework_installer_commands.py \
  test/test_framework_update_command_texts.py test/test_framework_update_check_texts.py \
  test/test_framework_update_issue_texts.py test/test_wrapper_verb_instructions.py \
  test/test_instruction_corpus_budget.py
```

- [x] 5.1 TEST: `test_verify_names_unheld_rollback` (a hand `git revert -m 1` commit; the rollback verb's commit; the
  hand revert with `--source` naming `(tmp_path / MISSING_SOURCE_NAME).as_uri()`);
  `test_verify_history_without_parent_or_lock` (each case exits 0 with no line on an untouched install);
  `test_verify_history_is_isolated`; `test_verify_offline_reads_no_history` (Correctness Properties AC-4.1 to AC-4.3,
  UB-6). The existing `test_verify_offline_no_process_no_socket` unchanged. — Files:
  src/payload/test/test_framework_installer_commands.py — Validates: AC-4.1, AC-4.2, AC-4.3, UB-6
- [x] 5.2 TEST (pins): no text test pins the rollback paragraph (design § Residuals); the suites that read both
  `framework-update` texts and the map run unchanged (`FRONTMATTER_LINES`, `SCRIPT_VERBS`, `KNOWN_LIMITS_CLAUDE`,
  `KNOWN_LIMITS_KIRO`, `FOR_LLM_CAP_BYTES`, the map rows, which the check and issue text suites also read). — Files:
  test/test_framework_update_command_texts.py, test/test_wrapper_verb_instructions.py,
  test/test_instruction_corpus_budget.py — Validates: UB-7
- [x] 5.3 IMPL: `VerifyCommand.previous_release`; `VerifyCommand.run` runs the offline report, then (without
  `--offline`) `previous_release` → `check_history`, then the release report (D7). — Files:
  src/payload/scripts/framework_installer/commands.py — Validates: AC-4.1, AC-4.2, AC-4.3, UB-6
- [x] 5.4 IMPL: **Rolling back an applied release.** in both texts, before **What this command never does.** (Kiro:
  **What this prompt never does.**), as D8 states it; frontmatter, subcommand list and usage line unchanged. — Files:
  clients/claude/commands/framework-update.md, clients/kiro/prompts/framework-update.md — Validates: AC-3.1, AC-3.2,
  AC-5.1, AC-5.2
- [x] 5.5 IMPL: the map's installer bullet names `rollback --merge <commit>`, `--rollback` and the hold, the map under
  its cap; the USAGE of `src/payload/scripts/framework_install.py` names `rollback --merge COMMIT` and `--rollback`
  on `plan` and `apply`, and its Exit status line names `rollback` under 22. — Files: docs/forLLMConsumption.md,
  src/payload/scripts/framework_install.py — Validates: AC-3.1, AC-3.2

## Final

- [x] F.1 E2E: `test_a_reverted_merge_held_by_the_lock_files_no_issue` (design § Testing Strategy, End-to-end check:
  the `UpdateProject` fixture and steps 1 to 4), beside the unchanged `test_a_record_of_the_update_steps_is_kept`; run
  by the `tests` leg of the `ci.yml` `verify` job, whose run with the `installer-e2e` job also runs every suite UB-7
  names; locally `python scripts/run_tests.py src/payload/test/test_framework_update_check_e2e.py`. — Files:
  src/payload/test/test_framework_update_check_e2e.py — Validates: AC-1.1, AC-1.2, AC-2.1, UB-1, UB-7

## Rework (VERIFY panel, `review/review-latest.md`)

- [x] R.1 IMPL: `lock._release_key` becomes the public `lock.release_key`, `verifying.check_history` calls it and
  `verifying.history_key` is deleted; `commands.MESSAGE_OTHER_RELEASE` formats the tag with `!r`; both
  `framework-update.md` texts say "merged by squash or by rebase" and name the merge of the `changed since install`
  paths on that route, and the Claude text names the Bash timeout the verb's commit needs. No behaviour of a
  criterion changes, so the paired tests stay green. — Files: src/payload/scripts/framework_installer/lock.py,
  src/payload/scripts/framework_installer/verifying.py, src/payload/scripts/framework_installer/commands.py,
  clients/claude/commands/framework-update.md, clients/kiro/prompts/framework-update.md — Green: 2.1, 3.1, 3.2, 4.1,
  5.1, 5.2 — Validates: AC-3.3, AC-3.4, AC-4.1

## Coverage

| Criterion | TEST tasks |
|---|---|
| AC-1.1 | 1.1, 2.2, 4.2, F.1 |
| AC-1.2 | 2.2, 4.2, F.1 |
| AC-1.3 | 2.2 |
| AC-2.1 | 2.3, 4.2, F.1 |
| AC-3.1, AC-3.3 | 4.1 |
| AC-3.2, AC-3.4 | 3.2 |
| AC-4.1 | 3.1, 5.1 |
| AC-4.2, AC-4.3 | 5.1 |
| AC-5.1 | 1.1 |
| AC-5.2 | 2.1, 3.2 |
| UB-1, UB-2 | 2.3 (UB-1 also F.1) |
| UB-3 | 4.1 |
| UB-4 | 1.1, 2.2, 2.3, 3.2 |
| UB-5 | 2.1 |
| UB-6 | 5.1 |
| UB-7 | 1.2, 5.2, F.1 |
