NOT-READY

# Spec-review lane, design iteration 01: issue #91 (caps hold; no line numbers)

### A1: The update writes the template before `migrate`, and `migrate` then deletes the old files unread
Severity: A
Location: design.md § D8 (`prompts/update.txt` item 1); requirements.md § AC-5.12
Defect: update step 5 applies the new setup prompt. Its Part 7.1 copies `framework.json.template` to the absent `config/framework.json` (Rule 1 writes a missing target). `migrate` then keeps that file (D8 step 3), and its invariant passes because old files beside a project file answer nothing (D8 step 4). It then deletes `config/delivery.json`, so `merge: steward`, `verification` and every `steward.*` value fall back to the template and the defaults.
Evidence: update.txt step 5 "Apply the setup prompt with the delta as your worklist"; setup-claude.txt Rule 1 and the Part 7.1 fenced block; D8 step 4 "Deleting them therefore changes no value".
Material-because: issue AC-5 ("the migration step SHALL write the new file from the old ones") and AC-5.7; data-loss.
Proposed-edit: D8 update item 1 and AC-5.12, after "installed by step 5 like any asset": "Where `config/delivery.json` or `config/gitlab.json` exists, step 5 copies no `config/framework.json` from the template and stubs no `credentials/gitlab-pat.txt`; `migrate` writes them."

### B1: Legacy mode refuses every `set` on a project that has no settings file
Severity: B
Location: requirements.md § AC-3.3, AC-3.5; design.md § D3 "Legacy mode", D5 "`set` in legacy mode"
Defect: by D3, legacy mode holds whenever the project file is absent. On a project with no files at all, AC-3.5 therefore refuses every project-scoped `set`, and `migrate` does nothing (AC-5.11). That contradicts AC-3.3 ("create the file"), its oracle (`set delivery.steward.batch_size 2` creates `config/` and the file), and D8's Part 5.3 row (`set gitlab.hostname` on a fresh GitLab project).
Evidence: the passages named.
Material-because: AC-3.3 is contradicted.
Proposed-edit: AC-3.5 and D5: "WHILE the project file is absent and `config/delivery.json` or `config/gitlab.json` exists, `set` of a project-scoped key SHALL name `migrate` ...".

### B2: The token-type layer depends on whether the token file exists; the token depends on what it holds
Severity: B
Location: requirements.md § AC-5.5; design.md § D7 "The token-type layer"
Defect: AC-6.1 takes the token from `config/gitlab.json` while the token file holds no token (empty or `PASTE_`). AC-5.5, though, drops that file's `token_type` as soon as the token file exists. So with the placeholder stub of AC-5.13, a `bearer` or `job` token is sent as `private`, and `migrate` refuses on its own invariant (before: `private`; after: the copied `token_type`).
Evidence: AC-6.1 and AC-5.5 wording; D7 "keeps the token type of the token it still reads from that file"; D8 steps 3 and 4.
Material-because: AC-5.6 (a run with a non-default `token_type` that succeeds today fails).
Proposed-edit: AC-5.5 and D7: "IF `config/gitlab.json` exists and the token file holds no token (AC-6.1), THEN ...".

### B3: Two steward tests that load a delivery-shaped file are in no task
Severity: B
Location: tasks.md § T4 (`test_merge_steward.py`); design.md § Testing Strategy
Defect: `test_a_closing_keyword_is_never_a_reference_keyword` and `test_a_direct_project_tick_is_green_and_lands_nothing` pass a top-level `{"steward": ...}` or `{"merge": ...}` file to `ms.load_settings`. Under AC-7.4 that path is the project file and is validated strictly (D4 steps 1 and 2), so after T6 both raise "unknown key". The first then misses its `match="closing keywords"`; the second errors.
Evidence: src/payload/test/test_merge_steward.py, both functions.
Material-because: regression; T6's green capture is red (tests-must-not-fail.md).
Proposed-edit: T4 and § Testing Strategy: "`World.__init__`, `test_a_closing_keyword_is_never_a_reference_keyword` and `test_a_direct_project_tick_is_green_and_lands_nothing` write their object as `{"delivery": {...}}` to a `framework.json`."

### B4: UB-4 promises a refusal that D9 removes
Severity: B
Location: requirements.md § UB-4; design.md § D9 `load_settings` step 3
Defect: today `{"host": ""}` (or `null`) is refused, because `str(raw.get("host", "github"))` is not in `HOSTS`. D9 reads `str(value or "github")`, which accepts it, while UB-4 says the steward goes on refusing everything it refuses today.
Evidence: merge_steward.py `load_settings`.
Material-because: UB-4 is contradicted.
Proposed-edit: UB-4: "... to refuse what `load_settings` refuses today, apart from an empty or null `host`, which it now reads as github (UB-2)."

### B5: The accessor is installed only with a wrapper, but the steward needs it as well
Severity: B
Location: design.md § D8, setup table row Part 5.3; requirements.md § AC-5.13
Defect: D8 copies `framework_settings.py` "with either wrapper". setup-claude.txt Part 5.3 lets a project skip the wrappers ("MAY ... skip the wrappers"), while Part 7.1 still installs `merge_steward.py`, whose top-level `import framework_settings` (D1, D9) then fails. AC-5.13 and the README row "Always" say the accessor is always installed.
Evidence: setup-claude.txt Part 5.3 NOTE on `gh`/`glab`; D1 "Scripts".
Material-because: AC-5.13 is contradicted on that path (wrong-behaviour: the steward cannot start).
Proposed-edit: D8 Part 5.3 row: "copy `src/payload/scripts/framework_settings.py` to `scripts/framework_settings.py`, whether or not a wrapper is installed".

### C1: E2E step 10 fails on step 9's file
Severity: C
Location: design.md § End-to-end check, steps 9 and 10
Defect: the refused machine file from step 9 is still present in step 10. Both files are validated whole (D3), and `set` refuses while the other file has a problem (AC-3.4), so step 10 fails on `delivery.merge`, not on the ref.
Proposed-edit: step 9 ends "; the machine file is then deleted."

### C2: The wave 2 red list is wrong about one row
Severity: C
Location: tasks.md § Wave 2 red list, "the `World` rows"
Defect: today's `load_settings` reads `{"delivery": {...}}` as an empty delivery file and does not refuse it, so `test_the_deploy_guard_admits_only_the_trunk_tip` (which needs only `main` and `origin`) passes in the red run.
Proposed-edit: "the `World` rows that read a configured merge, verification or steward value".

### C3: D9's site list leaves stale texts
Severity: C
Location: design.md § D9 (transport.py, CI templates)
Defect: the module docstring of `gitlab_api/transport.py` ("It comes from `config/gitlab.json` through `Transport.from_config`") and the `TokenType` and `from_config` docstrings stay as they are. The second comment of `gitlab-delivery.gitlab-ci.yml.template` ("and config/delivery.json") is not listed either; the AC-8.3 test catches only the template.
Proposed-edit: D9 names those three docstrings and both comments of the GitLab template.

### C4: D7 does not say what a git that cannot start does
Severity: C
Location: design.md § D7 "The token", step 2
Defect: only exit codes are covered. D6 says what happens when git cannot be started; D7 does not, so the wrapper's `SettingsError` conversion does not cover it.
Proposed-edit: append "A git that cannot be started raises the same settings error."

### D1: Mapping table omits two tests
Severity: D
Location: design.md § Acceptance Criteria Mapping
Defect: tasks T3 and T4 name `test_the_queue_hosts_wrapper_answers` and `test_a_legacy_delivery_json_is_read_as_today`, but the mapping table has no row for either.
Proposed-edit: add them under UB-2 and AC-5.6.

## Residuals
- R1 (C): running a setup prompt on an existing project that already holds the old files (a Kiro project adding Claude) copies the template beside them and never migrates. AC-8.3 bars the setup prompts from naming the old files. Out of the ask; to be routed per issue-filing-discipline.md.

NOT-CLEAN (1 A, 5 B)
