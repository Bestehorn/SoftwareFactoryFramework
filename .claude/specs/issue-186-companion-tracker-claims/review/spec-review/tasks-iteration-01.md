# Tasks review — iteration 01 — lane spec-review (issue #186)

Checked against `requirements.md`, design § Files / § Acceptance Criteria Mapping / § Correctness Properties, DL-017,
DL-018 and the worktree's code:

- Every AC-n and UB-n has a TEST task and an IMPL task.
- Every task file is in design § Files, and every § Files entry has an owner.
- Each wave's files are disjoint, and no task depends on a later wave.
- Each wave's red fails on an assertion. The names exist: `load_script`'s `names` and `require` in
  `test_install_mode_companion.py`, `require` in `test_install_mode_agreement.py`. Wave 3's red comes from 3.1. The
  forge modules are parsed with `ast`, never imported, by `test_forge_suite_layout.py` and `test_forge_gitlab_layout.py`.
- 2.7's red and green hold. The row asserts `is_claim_no_commit_allow` today, and `gate_claim.run` line 52 takes that
  branch. In the e2e world the companion's wrapper reads `CREDENTIAL_BYTES`. `_load_token` runs before the route in
  `main`, so the gate gets exit 2 and logs `NO_VERDICT`.
- The `forge`, `forge-gitlab` and both `installer-e2e` legs run on `pull_request` in `ci.yml`. The E2E line needs no
  human step.
- Every path and glob in the three commands matches a file.

No A or B.

### C1 — Wave commands omit modules that load or scan the files the wave edits
Severity: C
Location: tasks.md § Wave 1 command, § Wave 2 command
Defect: wave 1 edits `src/hooks/hooklib.py` and `src/payload/scripts/install_mode.py`. These modules load or scan
those files by path: `test/test_fake_claude.py`, `test/test_gate_framework_paths_contract.py`,
`test/test_gate_fleet_stop_properties.py` and `test/test_run_identity_parked.py` (`HOOKLIB_PATH`, `src/hooks/hooklib.py`);
`test/test_git_hooks.py` (`INSTALL_MODE_PATH`); and `test/test_framework_settings_readers.py` (`READERS`: hooklib and
both wrappers). None of them is in the wave 1 command. Wave 2 edits both wrappers and `gate_claim.py`, but its command
holds neither `test/test_framework_settings_readers.py` nor `test/test_worktree_install_texts.py` (`GATE_PATH`).
`test/test_forge_support.py` and `test/test_forge_gitlab_support.py` (`PRODUCT_WRAPPER_PATH`) are also missing from it.
F.1 step 3 is the union of the wave commands, so it misses them too. A break first shows in CI.
Material-because: not gating; CI's suite still runs them. The cost is one avoidable CI run
(`ci-owns-the-test-suite.md`, "One CI run per fix batch").
Proposed-edit: wave 1 command: end the line `  test/test_{no_ai_attribution_rule,agent_rule_references,instruction_corpus_budget}.py`
with ` \` and add the line
`  test/test_{fake_claude,git_hooks,gate_framework_paths_contract,gate_fleet_stop_properties,run_identity_parked}.py \`
then `  test/test_framework_settings_readers.py`. Wave 2 command: replace `  test/test_install_mode_agreement.py` with
`  test/test_install_mode_agreement.py test/test_{framework_settings_readers,worktree_install_texts}.py \` and
`  test/test_forge_{support,gitlab_support}.py`.

### C2 — The AC-6.1 isolation depends on the rewritten sentence keeping `companion issue`
Severity: C
Location: tasks.md § Every wave (the AC-6.1 line); 3.1
Defect: design § Correctness Properties AC-7.1 has every AC-7.1 site's Companion bound text hold `companion show` and
`companion issue`. At `close-session.md` the two places are Step 2 and Step 7. Step 2 is 3.5's text, and C7 gives it
"reads the companion's open issues". Step 7 is 1.6's AC-6.1 sentence. So only 1.6's sentence carries `companion issue`
at that site. If Q001's other answer is written without those words, 3.1's close-session case goes red. A second task
would then change, which contradicts "and no other task".
Material-because: not gating; it is a risk to the stated isolation and needs one sentence.
Proposed-edit: replace "AC-6.1 is provisional (Q001): the other answer rewrites 1.6's sentence and 1.3's constant, and
no other task." with "AC-6.1 is provisional (Q001): the other answer rewrites 1.6's sentence and 1.3's constant, and no
other task; the rewritten sentence keeps its `companion show` key and the words `companion issue`, which 3.1 finds at
`close-session.md` only in that sentence."

### D1 — 2.7 and F.1 step 4 still place two files outside design § Files
Severity: D
Location: tasks.md 2.7; F.1 step 4
Defect: DL-018 added `test/e2e_installer/e2e_companion.py` and `src/payload/test/test_github_wrapper_team_claims.py` to
design § Files. Yet 2.7 still says "Not in design § Files", and F.1 step 4 lists both beside § Files.
Proposed-edit: in 2.7 replace "Not in design § Files; C5 turns the row red without it." with "C5 turns the row red
without it (DL-018)."; in F.1 step 4 replace "names only design § Files, 2.2's `test_github_wrapper_team_claims.py`,
2.7's `e2e_companion.py`, this spec directory and the ledger files" with "names only design § Files, this spec
directory and the ledger files".

### D2 — Two Validates lines disagree with § Coverage
Severity: D
Location: tasks.md 2.8, 1.6, § Coverage row AC-7.1
Defect: § Coverage lists 2.8 and 2.9 as UB-2 IMPL tasks, and design C3 step 2 gives step 1's route "(UB-1, UB-2)".
Yet 2.8's Validates, which 2.9 copies "as 2.8", names UB-1 and UB-3 to UB-5 but not UB-2. DL-017 says 1.6 writes the two
AC-7.1 places whose text is the AC-6.1 sentence alone, and 3.1 searches them. Neither 1.6's Validates nor the AC-7.1
Coverage row names 1.6.
Proposed-edit: 2.8 "— Validates: AC-1.1 to AC-3.2, AC-8.1, UB-1 to UB-5"; 1.6 "— Validates: AC-6.1, AC-7.1, UB-2,
UB-6"; Coverage row "| AC-7.1, AC-7.2 | 3.1 | 3.4 (AC-7.1 also 1.6, 3.5) |".

Residuals: none proposed.

Counts: 0 A, 0 B, 2 C, 2 D.

Verdict: READY
