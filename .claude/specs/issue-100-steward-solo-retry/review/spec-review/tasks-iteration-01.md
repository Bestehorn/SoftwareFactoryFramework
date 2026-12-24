# Spec review — issue #100, tasks iteration 01, lane spec-review

### SR-T-B1 — wave 1's red capture fails unchanged settings rows on an exception
Severity: B
Location: tasks.md § Conventions ("Red on an assertion"), T-1.1, T-1.2
Defect: Once T-1.2 adds the key to `src/payload/test/test_framework_settings.py` `TODAYS_STEWARD_DEFAULTS`, three
rows call `Settings.value(key=...)` for every key of `TODAYS_DEFAULTS` before any assertion:
`test_nested_files_and_comments_are_read`, `test_migrate_keeps_every_resolved_value_and_the_token` and
`test_migrate_without_a_gitlab_token_moves_the_delivery_file`. For the new key, today's accessor raises `SettingsError`
("unknown key", `framework_settings._schema_key` through `Settings._known`). Several other rows are also red until
T-1.3, on assertions: the schema rows, `test_every_default_is_todays`, and in `test_merge_steward.py`
`test_a_legacy_delivery_json_is_read_as_today` (beside `test_the_steward_defaults_are_the_schemas`). The Conventions
say instead that "Rows pinning unchanged behaviour pass in red", and T-1.1 names only one red oracle row.
Material-because: the wave-1 red capture fails for the wrong reason. Three of its rows fail on an exception, not an
assertion (`spec-implementer.md` TEST task step 3), and they are rows the tasks declare green in red, so the capture
cannot be checked against the tasks.
Proposed-edit:
- T-1.2: after "the schema order unchanged before it", add: "The rows that resolve every key of `TODAYS_DEFAULTS`
  through `Settings.value` (`test_nested_files_and_comments_are_read`,
  `test_migrate_keeps_every_resolved_value_and_the_token`, `test_migrate_without_a_gitlab_token_moves_the_delivery_file`)
  first assert each key is in `accessor.SCHEMA`. They, the schema rows and `test_every_default_is_todays` are red on an
  assertion until T-1.3."
- T-1.1: replace "so `test_the_steward_defaults_are_the_schemas` is red until T-1.3" with "so
  `test_the_steward_defaults_are_the_schemas` and `test_a_legacy_delivery_json_is_read_as_today` are red until T-1.3".
- Conventions: replace "Rows pinning unchanged behaviour pass in red" with "Rows pinning unchanged behaviour pass in
  red, except the rows that read the literal default oracles (T-1.1, T-1.2), which are red on an assertion until
  T-1.3".

### SR-T-C1 — the neighbour lists leave out suites that load the touched files
Severity: C
Location: tasks.md § Conventions ("Neighbours"); § Wave 3, Green
Defect: Seven suites load the steward or its settings accessor and are missing from the part-1 list:
- `src/payload/test/test_github_api_claim_label.py` loads `merge_steward.py` by path (`STEWARD_FILE`,
  `_load_by_path`).
- `src/hooks/tests/test_delivery_gates.py`, `src/hooks/tests/test_session_verdict.py` and
  `src/hooks/tests/test_framework_update_line.py` load `framework_settings.py` (`ACCESSOR_NAME`).
- `src/payload/test/test_framework_update_check.py`, `src/payload/test/test_framework_update_issue.py` and
  `src/payload/test/test_framework_update_check_e2e.py` import or copy the accessor beside the check.
Wave 3 names no neighbour at all. Yet `test/test_forge_gitlab_layout.py` loads `test/test_forge_suite_layout.py` by
path (`_layout`), and it reads `docs/forge-suite.md` and `docs/forLLMConsumption.md`, both of which T-3.3 edits. None of
these suites reads a `delivery.steward.*` key, so CI's run would catch a break, but the local green captures would not.
Proposed-edit: add those seven paths to the Neighbours sentence. In Wave 3, replace "Green: the same path." with
"Green: the same path and `test/test_forge_gitlab_layout.py`."

### SR-T-C2 — T-1.4's Depends line leaves out T-1.3
Severity: C
Location: tasks.md § T-1.4
Defect: T-1.4's `_refuse_steward_shapes` and `plan` read `Settings.steward["overlap_exempt_paths"]`. `load_settings`
builds that dict with `read.under(prefix=PREFIX_STEWARD)`, which lists only schema keys, so the key exists only once
T-1.3's `_STEWARD_ROWS` row does. Both tasks are wave-1 IMPL tasks, so T-1.4 is proven only by the wave's green run
after both have landed.
Proposed-edit: "Depends: T-1.1, and T-1.3's schema row (same wave, dispatched together; the wave's green run proves
both)."

### SR-T-D1 — T-2.3 credits UB-6 to a suite that checks delivery text
Severity: D
Location: tasks.md § T-2.3, Validates
Defect: `test/test_framework_settings_texts.py` checks that sections of `delivery.md` name keys
(`test_delivery_md_names_the_keys`). It does not check UB-6's keys, types and defaults.
Proposed-edit: "Validates: the contract text of AC-1.1, AC-2.1 and AC-3.1; the `delivery.md` rows of
`test/test_framework_settings_texts.py` and `test/test_wrapper_verb_instructions.py` stay green."

NOT-CLEAN (0 A, 1 B)

A: 0, B: 1, C: 2, D: 1
Verdict: NOT-READY
