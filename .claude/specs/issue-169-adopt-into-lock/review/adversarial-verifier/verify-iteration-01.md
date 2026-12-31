# Adversarial verification, iteration 01: issue #169 (HEAD 932f43a)

Every run is `scripts/run_tests.py --workers 1 <paired node ids>` (e2e: `test/e2e_installer/e2e_adopt.py -o addopts=`).
Each capture is `evidence/verify/mutant-wave-<N>-m<k>.txt`: the mutant's diff, then the complete output. Each
mutation was undone with `git checkout -- <file>` in the same call, right after its run.

## 1. Whole suite

Not run, by instruction. `git branch -r --contains HEAD` lists nothing and no `origin/issue-169-adopt-into-lock`
exists, so the branch is unpushed. CI verdict PENDING.

## 2. Mutants (49: 46 killed, 3 survived)

| id | symbol | mutation | killed by |
|---|---|---|---|
| W1-M1 | lock.render_lock | `bases` never written | lock_round_trips_bases, holds_no_url_or_hex |
| W1-M2 | lock._lock_of | read bases dropped | lock_round_trips_bases |
| W1-M3 | lock._base_problems | non-merged class accepted | refuses_malformed_bases[key-class-*] |
| W1-M4 | lock._base_release_problems | `>=`→`>` | [release-equal-to-release-tag] |
| W1-M5 | lock._base_problems | marker check dropped | [marker-not-a-marker-path], [marker-with-a-backslash] |
| W1-M6 | lock.render_lock (UB-1) | empty `bases` written | renders_today, render_is_byte_stable |
| W1-M7 | release.release_file | `rewrite=()` | release_file_records_its_rewrite |
| W1-M8 | lock._base_object_problems | other members accepted | [base-with-another-member] |
| W2-M1 | git.release_tags | order filter dropped | release_tags_order_before_and_are_contained |
| W2-M2 | git.release_tags | `--merged` dropped | same (side tag listed) |
| W2-M3 | git._tree_entry | object id dropped | tree_entry_carries_…, parse_tree_keeps_… |
| W2-M4 | commands.marker_commit | `is_ancestor` dropped | marker_commit_gives_none…[side-branch], [later] |
| W2-M5 | commands.marker_commit | `MERGE_ID_RE` dropped | […upper case], [a release tag…] |
| W2-M6 | commands.with_bases | rewrite not applied | with_bases_reads_each_base |
| W2-M7 | commands.with_bases | unreadable base keeps file | same |
| W2-M8 | commands.with_bases | read at target source | same |
| W2-M9 | NewLockCommand.refuse_lock (UB-1) | no refusal | install_refuses_lock_or_no_tree |
| W3-M1 | adoption.adopted_lock | bases dropped | adopt_chooses_a_base_by_content |
| W3-M2 | adoption_candidates | oldest tag first | adopt_prefers_the_newest_tag |
| W3-M3 | adoption_candidates | marker candidate skipped | adopt_takes_the_marker_commit… |
| W3-M4 | AdoptCommand.run (UB-1) | `refuse_lock` dropped | adopt_refusals ("step 2") |
| W3-M5 | AdoptCommand.run | `refuse_old_settings` dropped | adopt_refusals ("step 4") |
| W3-M6 | adoption_candidates | step 10 refusal dropped | adopt_refusals ("step 10") |
| W3-M7 | settings_writes | `mode=True` | adopt_records_the_update_settings |
| W3-M8 | settings_writes | `source=True` | same |
| W3-M9 | classify | seeded rule skipped | adopt_records_each_class… |
| W3-M10 | classify | tolerant never left to merge | same |
| W3-M11 | classify | equal file always `managed` | same |
| W3-M12 | CandidateIndex.base_of | row source not preferred | adopt_chooses_a_base… (ties) |
| W3-M13 | chosen_groups | no group chosen | tree_combination[dual] |
| W3-M14 | CandidateIndex.read | rewrites ignored | tree_combination[kiro-only] |
| W3-M15 | AdoptCommand.run | `checked_update_tree` dropped | adopt_refusals ("step 7" ×5) |
| W3-M16 | write_adoption | writes `.claude/FRAMEWORK_COMMIT` | adopt_records_each_class… |
| W3-M17 | settings.refuse_beside_old_files | no-op | adopt_refusals ("step 4") |
| W3-M18 | adopted_lock (e2e) | `bases={}` | e2e test_adopt_records_the_lock… |
| W3-M19 | read, write_adoption, settings_writes | no-blob read as b""; no `WriteError`; `SettingsError` escapes | **SURVIVED** (`-full`) |
| W4-M1 | UpdatePlan.new_lock | merged bases carried | first_update_after_adopt…, apply_merges_… |
| W4-M2 | merge_bases | `with_bases` dropped | apply_merges_…, unreadable_base_… |
| W4-M3 | release_report | `with_bases` dropped | verify_reads_the_bases |
| W4-M4 | OwnCommand.run | base kept | own_drops_the_base |
| W4-M5 | RECURRING_PATHS | `1` | proposes_recurring_overlays, recur_and_apply |
| W4-M6 | proposed_overlays | target-holds-text dropped | recur_and_apply |
| W4-M7 | differing_words | boundaries not moved | proposes_recurring_overlays |
| W4-M8 | AdoptCommand.run | overlay lines not printed | same |
| W4-M9 | layout.json | document row removed | layout_matches_setup_prompts |
| W4-M10 | prompts/update.txt | D13 sentence removed | step_4_adopts_a_project_without_a_lock |
| W4-M11 | AdoptCommand.run | proposals put in lock | proposes_recurring_overlays |
| W4-M12 | line_pairs | unequal `replace` blocks paired | **SURVIVED** (`-full`) |
| W4-M13 | held_pairs | candidates never a reference | **SURVIVED** (`-full`) |

Each survivor's `-full` capture is the whole `test_framework_installer_adoption.py` (16 passed) and `e2e_adopt.py`
(5 passed).

## 3. Vacuity scan

FAILED-TO-REFUTE. The added test lines hold no skip, skipif, xfail, `importorskip`, deselect, `assume` or `reject`,
and no commented-out test (`grep` exit 1). Each of the 32 added test functions fails on an `AssertionError` in a red
capture (waves 1 to 4: 4, 7, 12, 9), so none of them lacks an assertion.

## 4. Red captures

FAILED-TO-REFUTE. Every `E` line of `evidence/wave-{1..4}-red.txt` is an `AssertionError`, with no collection or
import error. Waves 1 to 3 fail on the existence assertions tasks.md prescribes (`lock defines no Base`, `adoption.py
is not a file`), plus the e2e's `invalid choice: 'adopt'`. Wave 4 fails on behaviour (`release differs`,
`conflict scripts/tool.py`). The mutants supply the behavioural half of waves 1 to 3.

## 5. Criteria

| AC | mutants | result |
|---|---|---|
| AC-1 | W1-M1..8, W3-M9..11, 16, 18 | FAILED-TO-REFUTE |
| AC-2 | W2-M1..5, W3-M1..3, 12, 14 | REFUTED (R3) |
| AC-3 | W3-M7, 8 | REFUTED (R3) |
| AC-4 | W3-M13, 14, W4-M5..8, 11 | REFUTED (R1, R2) |
| AC-5 | W2-M6..8, W4-M1..4, 9, 10 | FAILED-TO-REFUTE |
| UB-1 | W1-M6, W2-M9, W3-M4 | FAILED-TO-REFUTE |
| UB-2 | e2e test_repositories_in_tmp_checkout_unchanged, green in every e2e run | FAILED-TO-REFUTE |

## Findings

- **R1 (AC-4, W4-M12).** No test exercises the equal-line-count guard of `line_pairs`. requirements § Residuals and
  D10 step 2 say a difference that changes the number of lines is not proposed. The property generator only yields
  one-to-one `replace` blocks, and the example row replaces one line.
- **R2 (AC-4, W4-M13).** No row's best reference is a candidate (D10 step 1), so using the target's content alone
  changes no result. An input that tells them apart, for two `project` paths: candidate `A,B,C`, file `A,B',C`,
  target `A,D,B,C`.
- **R3 (AC-2, AC-3, W3-M19).** No test exercises these error paths: `MESSAGE_NO_BLOB` (`CandidateIndex.read`), the
  `WriteError` naming the paths written (`write_adoption`, D7 "Errors"), and `SettingsError` and `UpdateCheckError`
  re-raised as `InstallerError` (`settings_writes`, `record_source`, `record_mode`).
- F1. `e2e_adopt.py` passes under W4-M1, and its plan, apply and verify rows pass under W3-M18. Its based file is not
  edited and is `managed` after apply (`APPLIED_CLASSES`). The unit rows kill both mutants.
- F2. `test_proposed_overlays_recur_and_apply` passes under W4-M7. The comment on `SHARED_SHEBANG_FILES` ("whatever
  D10 step 2's boundaries do") is wrong: `mutant-wave-4-m7.txt` shows the pair becoming `bin/` → `usr/bin/env ba`.

## Tree restored

`git diff --stat -- src templates prompts test` prints nothing, `git status --porcelain -- src templates prompts test
docs` prints nothing, and the mutated files are `i/lf w/crlf`, as checked out. Nothing was committed.

Verdict: REFUTED R1 R2 R3
