# Spec review — issue #100, tasks iteration 02 (delta), lane spec-review

Iteration-01 findings, judged against the new text and the HEAD copies of the two wave-1 test files:

- SR-T-B1 — resolved. T-1.2 names the three rows that call `Settings.value` for every key of `TODAYS_DEFAULTS` and
  has them assert the key is in `accessor.SCHEMA` first. T-1.1 names `test_a_legacy_delivery_json_is_read_as_today`,
  and the Conventions carry the oracle exception. At HEAD no other row of `test_framework_settings.py` reaches the
  accessor's unknown-key error before an assertion. `test_a_later_layer_wins_for_every_key` already asserts SCHEMA
  membership first. `test_list_json_maps_every_key_to_value_and_origin` fails on its `list(listing)` assertion, and the
  Conventions exception covers it. The module-level `_kind_of` and `alternatives` already handle a list default
  (`reference_keywords`), so the new key causes no collection error.
- SR-T-C1 — resolved. All seven paths are in the Neighbours sentence and exist in the worktree. Wave 3's green run
  names `test/test_forge_gitlab_layout.py`.
- SR-T-C2 — resolved. T-1.4 depends on T-1.3's schema row, with the same-wave note.
- SR-T-D1 — resolved. T-2.3 credits only the contract text and the `delivery.md` rows.

Checked the test-architect edits and found them correct. The wave-2 red line's AC-2.4 claim matches HEAD
`Steward.plan`, `eligibility`, `reject` and `build`. Red PR CI is rejected and both queue labels are removed. The hold
label waits. A conflict is refused with `conflict_label`. `ahead` holds PR 1, so the `Depends-on` case joins the batch
and fails. `solo_branch()` reads the commit trailer, a test literal, so it needs no `hasattr`.

### SR-T2-C1 — T-2.1's restated oracles drop two qualifiers that Correctness Properties gives
Severity: C
Location: tasks.md § Wave 2, T-2.1 (the waits row and `test_a_failed_solo_retry_drops_the_pr_whatever_its_labels`)
Defect: The waits row patches `ms.utcnow` "past `dispatch_grace_minutes`". Design § Correctness Properties (AC-2.5,
UB-8) says "past `dispatch_grace_minutes` and short of twice it". In today's `Steward.finish` state loop, which D6
keeps as `_train_states`, a `missing` run older than twice the grace becomes `error` and is not dispatched again. A
patch past twice the grace therefore fails the `missing` case's second `("ci", <solo branch>)` call even on a correct
steward. The AC-3.1 row says "the trunk moved by `push_main`" but leaves out the design's "while the solo train ran". If
the trunk moves before the build, the solo train is built on the moved trunk, and the row tests `land`'s path instead of
D6's moved-trunk branch.
Material-because: none. The preamble ("with the cases Correctness Properties gives the same ids") binds the full design
text, so this edit only makes the restatement precise.
Proposed-edit: replace "(`ms.utcnow` patched past `dispatch_grace_minutes`;" with "(`ms.utcnow` patched past
`dispatch_grace_minutes` and short of twice it;". Replace "the trunk moved by `push_main` and `queue-retried` removed by
hand" with "the trunk moved by `push_main` while the solo train ran and `queue-retried` removed by hand".

CLEAN

A: 0, B: 0, C: 1, D: 0
Verdict: READY
