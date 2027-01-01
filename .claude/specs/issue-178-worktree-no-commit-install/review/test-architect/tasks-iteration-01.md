# Test architect — tasks review, iteration 01 (tasks.md at 9fe3ee1, issue #178)

Against the approved requirements.md and design.md (d6c2bce) and DL-024 to DL-026. Every AC and UB is in a TEST
task's `Validates:`, and every property from P-1.1 to P-8.3 is in a TEST task. Each TEST task comes before its IMPL
in its wave. The tasks of each wave own disjoint files, and wave 2 depends only on wave 1 (T7 reads the file 1.2
writes). Both TEST tasks of wave 1 go red on an assertion:
- each `worktree-install` row asserts exit 0 first and gets argparse's usage status;
- `require` fails before `LOCAL_SETTINGS_PER_WORKTREE` is patched and before `local_settings_bytes` is called;
- every end-to-end row asserts E3's exit 0 first (DL-025), so the E1/E7 row cannot pass on an empty worktree.

2.1 is red on T1 to T4 and on the updated `RULE_8_TEXT` (`test/test_companion_texts.py` holds the #178 clause). T6
and T7 are declared pins.

The wave 2 command holds every `test/` module that reads an edited text or the map: every module that opens
`work-issue.md`, the orchestrator, `close-session.md`, `setup-claude.txt` or the map, and every glob scanner of
`clients/claude/commands` and `clients/claude/agents`, is in it. The `src/` hits of those names are fixture strings.
`src/payload/test/test_instruction_corpus_budget.py` reads `src/payload/docs/`.

The wave 1 e2e command is the job's own command. Running the whole directory is justified: `run_tests.py`,
`run_checks.py` and `setup_hooks.py` read `install_mode` as well.

F.1 does three things:
- it captures waves 1 and 2 green on the head;
- it reads the PR run through `ci runs --sha`, `wait-run`, `get-jobs` and `get-logs`, covering both `installer-e2e`
  legs with every row passed and none skipped;
- it names the `ci.yml` job on `ubuntu-latest` and `windows-latest`.

## Findings

### C1 — U6 does not fix the failing file after the first, so the undo of earlier writes can go unexercised
Severity: C
Location: tasks.md § Wave 1, task 1.1 (U6)
Defect: "at a chosen planned file" lets the test author choose the first planned file. If the failure hits the
first file, no earlier file was written, so an `_undo` that deletes no files passes the listing oracle. P-4.1 asks
for the failure "at any planned file".
Proposed-edit: replace "raise `SettingsError` at a chosen planned file, then to write other bytes there" with "raise
`SettingsError` at a planned file after the first, then to write other bytes at that file".

### C2 — T5 is neither declared red nor declared a pin
Severity: C
Location: tasks.md § Wave 2, task 2.1 (T5, Red)
Defect: The "Every wave" bullet treats an unmarked row as red. Task 2.1's Red line does not name T5. If T5 holds
the step's command as a literal, it is green before 2.2 and 2.3.
Proposed-edit: replace "T5 P-8.2 with `src/hooks/gate_claim.py` loaded by path" with "T5 P-8.2, the step's command as
each creation passage states it, with `src/hooks/gate_claim.py` loaded by path". Add to the Red line: "T5 finds no
step command in either passage;".

### C3 — wave 1's commands omit the guard the "Every wave" bullet names
Severity: C
Location: tasks.md § Every wave ("No live file names a path …") and § Wave 1 (command)
Defect: `test/test_layout.py` reads every live text file as text (`live_text_files`), including
`src/payload/scripts/install_mode.py` and wave 1's two new test files. Wave 1's commands do not run it, so the
first run of it over wave 1's files is wave 2's red capture.
Proposed-edit: in wave 1's second command, replace "test/test_framework_install_ci_job.py" with
"test/test_framework_install_ci_job.py test/test_layout.py".

### D1 — task 2.5's `Validates:` names criteria that do not require the map
Severity: D
Location: tasks.md § Wave 2, task 2.5 and § Coverage row AC-5.1
Defect: AC-1.3 names Step 3 and `## PREPARE` step 2. AC-5.1 names the check file. Neither mentions the map, and no
test fails if D10 is left out.
Proposed-edit: replace "Validates: AC-1.3, AC-5.1 (the step and the check named)" with "Validates: none — D10, the
map duty of `post-activity.md` step 3". In the Coverage row for AC-5.1, replace "1.2 is the check; 2.5" with "1.2
is the check".

## Coverage

| Criterion | Property | TEST task (rows) | State |
|---|---|---|---|
| AC-1.1 | P-1.1 | 2.1 (T1) | COVERED |
| AC-1.2 | P-1.1, P-1.2 | 1.1 (U3), 2.1 (T1) | COVERED |
| AC-1.3 | P-1.1 | 1.2 (E3), 2.1 (T1) | COVERED |
| AC-2.1 | P-2.1 | 1.2 (E5) | COVERED |
| AC-2.2 | P-2.2 | 1.1 (U2), 1.2 (E3) | COVERED |
| AC-2.3 | P-2.3 | 1.1 (U1, property) | COVERED |
| AC-2.4 | P-2.4 | 1.2 (E2, E6) | COVERED |
| AC-2.5 | P-2.5 | 1.1 (U4, property; both constants), 1.2 (E4, Windows leg) | COVERED |
| AC-3.1 | P-3.1 | 1.2 (E7) | COVERED |
| AC-3.2 | P-3.1 | 1.2 (E7, plain remove) | COVERED |
| AC-3.3 | P-3.2 | 1.1 (U7), 1.2 (E1, E7, both legs) | COVERED |
| AC-4.1 | P-4.1 | 1.1 (U5 every R and condition, U6) | COVERED |
| AC-4.2 | P-4.2 | 2.1 (T2) | COVERED |
| AC-5.1 | P-5.1 | 1.2 (the check), 2.1 (T7, pin) | COVERED |
| AC-5.2 | P-5.1 | 2.1 (T7, pin; `E2E_COMMAND`), F.1 step 7 | COVERED |
| AC-6.1 | P-6.1 | 1.1 (U8), 1.2 (E3) | COVERED |
| AC-6.2 | P-6.2 | 1.1 (U5 R7, R8), 1.2 (E3) | COVERED |
| AC-6.3 | P-2.3 | 1.1 (U1; U5 R5) | COVERED |
| AC-6.4 | P-2.3 | 1.1 (U1) | COVERED |
| AC-7.1 | P-1.1, P-4.2, P-7.1 | 2.1 (T1, T2, T3) | COVERED |
| AC-7.2 | P-7.2 | 2.1 (T4; `RULE_8_TEXT`) | COVERED |
| UB-1 | P-1.1, P-7.1, P-8.1 | 1.1 (U5 R2), 2.1 (T1, T3) | COVERED |
| UB-2 | P-2.4 | 1.2 (E2), F.1 step 3 | COVERED |
| UB-3 | P-3.2 | 1.1 (U7), 1.2 (E1, E7) | COVERED |
| UB-4 | P-8.2 | 2.1 (T5) | COVERED |
| UB-5 | P-8.3 | 2.1 (T6, pin), F.1 step 3 | COVERED |

Verdict: TEST-READY (0 A, 0 B; 26 COVERED, 0 GAP)
