# Test architect: design, iteration 03 (delta)

## Closure of iteration 02

| Id | Status | Revised text |
|---|---|---|
| N1 | CLOSED | `test_apply_leaves_a_customised_structured_file`: "`plan` names both `changed since install`; `apply` leaves both byte-equal and exits 0; the new lock lists both in `left_to_merge`". The AC-4.2 row names it. Its "target's identities in `framework_entries`" matches D10 `framework_entries`. |
| N2 | CLOSED | "a stale `.bak.1` and `.bak.9` beside a matching `.bak.10`" fails a text sort, which picks `.bak.9`, and a fixed `.bak.1`. "a matching `.bak.1` and `.bak.9` beside a non-matching `.bak.10`" fails an any-match or lowest-number rule. |
| N3 | applied | the contract module loads `lock`, `ownership`, `project` with `fx.load_installer(monkeypatch=...)` (`framework_installer_fixtures.py` `load_installer`) |
| N4 | applied | "the oracle is D5's precedence and table restated as a literal" |
| N5 | applied | "a copy's entries, some of them drawn from the target's, equal or altered" |

## The new test text

- D12 stubs. `hooklib._git_bytes(args, cwd, stdin=None, timeout=...) -> Tuple[int, bytes]` raises `GitCallError` on
  `OSError` or `SubprocessError`. So `(0, bytes)`, `(1, b"")`, `(128, b"")` and a raise are the forms it really
  returns or raises. Each case fails a wrong engine:
  - `(128, b"")` and the raise fail an engine that reads the stub as the branch `.invalid`, or that takes a failure
    for a detached HEAD;
  - `(1, b"")` fails one that allows every non-zero status;
  - `(0, b"refs/heads/main\n")` fails one that takes the output as a bare name (the dropped `--short`), when its
    oracle is the branch `main` (C1).
- D4 pin. `src/hooks/hooks.py` defines `LAUNCHER` (a str) and `DISPATCHER_PATHS` (a tuple). An edit to the literal on
  either side fails the equality. The module loads `hooks` as `test/test_kiro_hook_commands.py` loads `kiro_hooks`.

No A or B finding.

### C1 - `test_reftable_head_is_asked_of_git`: the status-0 case names no observable
At exit status, a managed path on `main` gives exit 2, as a detached HEAD does. Write "`(0, b"refs/heads/main\n")`
gives the branch `main`, and `(0, b"refs/heads/framework-update-v1\n")` allows". Then an engine that keeps the
`refs/heads/` prefix fails (UB-1 in a reftable repository).

### C2 - `test_apply_keeps_project_class_and_reason`: AC-1.2's "or it is a structured file" without its deciding case
AC-1.2 and D10 keep an owned structured path `project` whatever the target carries. Nothing says the test's target
leaves `CLAUDE.md` out of `structured`. So an engine that keeps the class only for a path the target carries passes.
Append "; an owned `CLAUDE.md` that the target's `structured` member does not name keeps its class, reason and
record".

## Coverage

Names drop `test_`. T = `category_table_per_class`; S = `apply_skips_seeded_and_project_files`; O =
`allows_every_other_call`; R = `lock_round_trips_class_records`; P = `union_holds_unowned_and_target_entries` (the
AC-4.1/4.2 property); K = `test/test_gate_framework_paths_contract.py`; E = `e2e_ownership_classes.py` in
`installer-e2e`, both runners.

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | R; `install_records_a_class_per_file`, `plan_acts_by_locked_class`; E | COVERED |
| AC-1.2 | `install_records_…`, `plan_acts_by_locked_class`, `apply_keeps_project_class_and_reason` (C2), `read_target_reads_structured_sources` | COVERED |
| AC-1.3 | T; `plan_acts_by_locked_class` | COVERED |
| AC-1.4 | `layout_matches_setup_prompts` | COVERED |
| AC-1.5 | `read_lock_refuses_unknown_class_or_kind`; the AC-1.5 property | COVERED |
| AC-2.1 | T; `apply_follows_plan`; E | COVERED |
| AC-2.2 | T; `apply_follows_plan` | COVERED |
| AC-3.1 | T; `merge_prints_after_remove_before_changed` | COVERED |
| AC-3.2 | `merge_file_clean_and_conflict`, `apply_merges_a_merged_file`; E | COVERED |
| AC-3.3 | `apply_leaves_a_conflict`, `apply_conflict_when_base_is_not_recorded` | COVERED |
| AC-3.4 | T | COVERED |
| AC-3.5 | `STEP_4_TABLE_ROWS`, `STEP_5_MERGE_WRITTEN`, `STEP_5_CONFLICT_MERGED` | COVERED |
| AC-4.1 | P; `union_keeps_project_text_in_place`, `project_hook_group_is_kept`, `read_target_…`, `apply_unions_structured_files`, `dispatcher_recognition_is_the_hooks_one`; E | COVERED |
| AC-4.2 | P; `missing_copy_…`, `formatting_alone_…`, `customised_framework_entry_…`, `unparsable_copy_…`, `apply_leaves_a_customised_structured_file` | COVERED |
| AC-4.3 | `apply_unions_structured_files`, `apply_keeps_project_class_and_reason` | COVERED |
| AC-5.1 | `install_keeps_an_existing_seeded_file`; S; T; E | COVERED |
| AC-5.2 | S; T; E | COVERED |
| AC-5.3 | `own_records_project_and_reason` | COVERED |
| AC-5.4 | `own_refusals` | COVERED |
| AC-6.1 | `apply_restores_a_kiro_rewrite` (matching `.bak.10`); T; E | COVERED |
| AC-6.2 | `tolerant_without_matching_backup_is_managed` (non-matching `.bak.10`); T | COVERED |
| AC-7.1 | R | COVERED |
| AC-7.2 | the overlays module tests; `apply_applies_overlays` with `verify` | COVERED |
| AC-7.3 | `overlay_that_does_not_apply`, `…_leaves_the_path`; T | COVERED |
| AC-8.1 | the matcher and discovery pins; `every_descriptor_runs_pre_tool_use_for_fs_write` | COVERED |
| AC-8.2 | `judges_by_the_containing_worktree`, `reftable_head_is_asked_of_git` (C1); E | COVERED |
| AC-8.3 | `refuses_a_managed_path_off_an_update_branch`, `judged_decision_blocks`; E | COVERED |
| AC-8.4 | `message_names_the_path_and_both_routes`; E | COVERED |
| AC-8.5 | O; K; E | COVERED |
| AC-9.1 | the verifier's quoted `search update paths gate` row | COVERED |
| AC-10.1 | E: D15 "The framework", "The project" | COVERED |
| AC-10.2 | E: D15 steps 1 to 4 | COVERED |
| AC-10.3 | E: step 5; the plan, bytes and `verify --offline` oracles | COVERED |
| AC-10.4 | E: step 6, exit 2 then exit 0 | COVERED |
| AC-10.5 | `installer-e2e` on both runners; `checkout_status` unchanged | COVERED |
| UB-1 | O (update branch); E | COVERED |
| UB-2 | `project_gates_and_hooks_config_survive`; O (project gate file) | COVERED |
| UB-3 | T; `plan_acts_by_locked_class`; existing planning and commands tests | COVERED |
| UB-4 | `install_records_a_class_per_file`, `lock_without_class_records_renders_today` | COVERED |
| UB-5 | existing `test/test_gate_toolchain_paths.py` | COVERED |
| UB-6 | `verify_skips_merged_structured_seeded_project`, `verify_offline_no_process_no_socket` | COVERED |
| UB-7 | `tolerant_without_matching_backup_is_managed`; `STEP_5_VERBATIM_DESCRIPTORS` | COVERED |
| UB-8 | `merge_git_calls_are_isolated`, `apply_commits_nothing` | COVERED |
| UB-9 | `status_prints_tag_and_paths`, `status_reads_only_lock` | COVERED |
| UB-10 | the pins of "Pins that change"; K; CI `verify` `tests` leg, `installer-e2e` | COVERED |

There are 45 criteria: 45 COVERED, 0 GAP. The lane is TEST-READY.

Verdict: READY
A+B = 0
