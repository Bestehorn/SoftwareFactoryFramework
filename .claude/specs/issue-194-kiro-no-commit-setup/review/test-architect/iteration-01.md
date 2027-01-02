# Test architect — design review, iteration 01

### B1 — The "write no" and "SHALL NOT check" clauses of AC-2.6 and AC-2.9 have no test that fails on the opposite text
Severity: B
Location: design.md § Testing Strategy (TXT-8, TXT-15, TXT-18) and § Correctness Properties P-2.6, P-2.9
Defect: TXT-8 requires R5, R6, R11 and R23 to start with their branch and to name their code spans, and TXT-15 requires
item 14 to name its phrases. Neither test reads polarity, so every planned test passes a branch cell that says
"`.pre-commit-config.yaml`, `.githooks/`, `.gitattributes` line and `.secrets.baseline` are written" or "`pyproject.toml`
is written", and it also passes an R25 or item 14 that checks a tracked file. No E2E step runs Parts 2, 4, 12 or 13.
Material-because: AC-2.6 ("No `.pre-commit-config.yaml`, `.githooks/`, `.gitattributes` line or `.secrets.baseline`
SHALL be written"; Parts 2.1 and 4 "SHALL write no `pyproject.toml`") and AC-2.9 ("It SHALL NOT check that a file is
tracked or committed") are not tested.
Proposed-edit: Replace the TXT-18 row with
`| TXT-18 | test_rules_7_8_and_item_14_keep_their_reviewed_text | AC-1.1 to AC-1.3, AC-2.6, AC-2.9 | verify (tests) |`.
Replace its oracle bullet with "TXT-18 holds the folded text of Rule 7, Rule 8 and PART 13 item 14 equal to
`RULE_7_TEXT` (D4), `RULE_8_TEXT` (D5: its prose, rows R1 to R27 and its fenced blocks) and `ITEM_14_TEXT` (D7). It
names the first sentence that differs, as `test_rules_6_and_7_keep_their_reviewed_text` does." P-2.6 and P-2.9 each
end with "; the reviewed text holds (TXT-18)".

### C1 — Parts of E2E-5 assert files the fixture writes from its own literals
Severity: C
Location: design.md § Testing Strategy "The end-to-end check", step 5 and E2E-5
Defect: Step 5 does not say whether 8.37's block, 9.4's block, D5's search bullet and the Step A remedy come from
`prompts/setup-kiro.txt` or from module literals. If they come from literals, the steering assertions (front matter,
`inclusion: always`, `git grep --untracked --no-exclude-standard`) cannot fail. The parse check of
`.kiro/settings/mcp.json`, an empty `mcpServers` the fixture writes, cannot fail in either case.
Proposed-edit: Step 5 reads "... taken from `prompts/setup-kiro.txt`: 8.37's and 9.4's fenced blocks, and Rule 8's
search bullet and Step A remedy (the sections TXT-11, TXT-12 and TXT-17 cut)". E2E-5 drops the parse check for any
file built from a module literal (Part 0.1's `mcp.json`).

### C2 — P-1.4 does not fix which questions each one-message sentence names
Severity: C
Location: design.md § Correctness Properties P-1.4 (TXT-5)
Defect: If TXT-5 reads "name the other questions" as both other questions, it fails D3's Rule 6 sentence, which names
Rule 7 only.
Proposed-edit: P-1.4 reads "Rule 6's one-message sentence names Rule 7; Rule 7's names Rule 6 and Rule 8's disclosure
question; Rule 8's names Rule 7 and Rule 6 (TXT-5)".

### C3 — UNIT-2, UNIT-5 and TXT-17 pass on today's code
Severity: C
Location: design.md § Testing Strategy, Unit rows
Defect: `read_mode` already returns the record's mode ahead of any marker. `main`'s `parse_args` already exits 2 on
the unrecognised `--client`. TXT-17 pins today's text. A TEST task that holds only these tests is therefore green in
its red capture and is re-dispatched (`clients/common/phases/spec-phase-implement.md` step 1).
Proposed-edit: After the Unit rows, add "UNIT-2, UNIT-5 and TXT-17 are guards that pass before the change; tasks.md
places each in a TEST task together with a test that is red today (UNIT-1, UNIT-3, TXT-1)."

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | TXT-1, TXT-2, TXT-3, TXT-18 | COVERED |
| AC-1.2 | TXT-3, TXT-18, E2E-6 | COVERED |
| AC-1.3 | TXT-4, TXT-18 | COVERED |
| AC-1.4 | TXT-5 | COVERED |
| AC-1.5 | TXT-16 | COVERED |
| AC-2.1 | E2E-1, TXT-15 | COVERED |
| AC-2.2 | TXT-6, E2E-2 | COVERED |
| AC-2.3 | TXT-6 | COVERED |
| AC-2.4 | TXT-7, TXT-8 | COVERED |
| AC-2.5 | TXT-8 (R1), TXT-15 | COVERED |
| AC-2.6 | TXT-8 (R5, R6, R9, R11, R23) | GAP (B1: the "no ... written" clauses) |
| AC-2.7 | TXT-12, TXT-13, E2E-6 | COVERED |
| AC-2.8 | TXT-7, TXT-8 (R14, R16, R17, R27) | COVERED |
| AC-2.9 | TXT-9, TXT-15, TXT-16 | GAP (B1: "SHALL NOT check that a file is tracked or committed") |
| AC-3.1 | UNIT-3, UNIT-4, TXT-8 (R24), TXT-14, E2E-3 | COVERED |
| AC-4.1 | TXT-8 (R2, R18 to R22), E2E-5 | COVERED |
| AC-4.2 | TXT-11, E2E-5 | COVERED |
| AC-5.1 | TXT-6, E2E-4 | COVERED |
| AC-6.1 | TXT-10 | COVERED |
| AC-6.2 | TXT-10, TXT-16, E2E-6 | COVERED |
| UB-1 | TXT-13, TXT-17; existing `test/test_git_hooks_texts.py`, `test/test_setup_prompts_gitignore.py`, `test/test_framework_install_layout.py` | COVERED |
| UB-2 | UNIT-1, UNIT-2, TXT-4; existing `test_the_setup_prompts_ask_the_mode_once` (`SKIP_CONDITION`) | COVERED |
| UB-3 | existing `test_the_setup_prompts_ask_the_mode_once` (`RULE_6_KIRO`), TXT-1 | COVERED |
| UB-4 | existing `test_get_prints_not_installed_without_a_record_or_a_marker`, `test_get_prints_committed_for_a_marker_and_no_record`, `test_marker_writes_its_line_after_its_entry`, `test/test_install_mode_texts.py` | COVERED |
| UB-5 | existing `test/test_git_hooks.py`, `src/payload/test/test_setup_hooks.py`, `test_run_checks.py`, `test_run_tests.py` | COVERED |

Verdict: NOT-CLEAN (0 A, 1 B); NOT-READY (23 COVERED, 2 GAP)
