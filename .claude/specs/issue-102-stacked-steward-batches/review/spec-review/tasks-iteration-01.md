# Spec review — issue #102, tasks iteration 01, lane spec-review

### SR-T-C1 — T-1.2's list of red settings rows leaves out three rows that are red
Severity: C
Location: tasks.md § T-1.2
Defect: T-1.2 adds the key to `TODAYS_STEWARD_DEFAULTS`. After that, three more rows of
`src/payload/test/test_framework_settings.py` stay red on an assertion until T-1.3:
- `test_only_the_token_type_is_machine_scoped`, which checks `set(TODAYS_DEFAULTS) - MACHINE_KEYS`;
- `test_schema_json_prints_one_object_per_key`, which checks `keys == list(TODAYS_DEFAULTS)`;
- `test_list_json_maps_every_key_to_value_and_origin`, which checks `list(listing) == list(TODAYS_DEFAULTS)`.

T-1.2 names four rows and reads as if they were the whole list. The wave-1 Red line ("the rows reading a literal
default oracle, the schema or every key") does cover all of them.
Evidence: in `test_framework_settings.py`, each of the three rows compares against `TODAYS_DEFAULTS`, and no call before
that comparison can raise for an unknown key.
Proposed-edit: replace "`test_the_schema_holds_exactly_the_delivery_gitlab_and_update_keys`,
`test_every_default_is_todays`, `test_a_later_layer_wins_for_every_key` and the rows guarded by
`assert_every_key_in_schema` are red on an assertion until T-1.3." with "Every row that reads the schema, the literal
defaults or every key of `TODAYS_DEFAULTS` is red on an assertion until T-1.3 (the `assert_every_key_in_schema` rows
on that guard)."

### SR-T-C2 — wave 3's Red line says every stacked case of T-3.1 fails, but one passes on today's code
Severity: C
Location: tasks.md § Wave 3, Red
Defect: Correctness Properties gives AC-2.7 this setting-2 case: "Two batches pending, PR 5 queued and eligible:
`wait_landed` for PR 5 dispatches no tick". For a PR that is in no train, today's `Steward._landing_due` returns
`not batches and self.check(number)[0]`. With two batches in flight, PR 5 is not due, no tick is sent, and the case
passes in the red run. The test-architect's design iteration-03 table marks AC-2.7 "A, G" for this reason. Wave 2's
Red line allows for such cases ("the cases today's steward meets ... pass"). Wave 3's Red line does not, so the wave-3
red capture does not match what the tasks predict for this case.
Evidence: `src/payload/scripts/merge_steward.py` `Steward._landing_due`; design.md § Correctness Properties, the
AC-2.7, AC-4.4, UB-8 row; review/test-architect/iteration-03.md § Coverage.
Proposed-edit: replace "T-3.1's stacked cases fail on an assertion (a tick nudged or not nudged, `base` missing), its
setting-1 cases pass" with "T-3.1's rows fail on an assertion (a tick nudged or not nudged, `base` missing); the cases
today's steward meets pass".

Both edits are restatements. Together they make tasks.md shorter, which matters because the file is at its tier-M cap.

CLEAN
Verdict: READY
A=0 B=0 C=2 D=0
