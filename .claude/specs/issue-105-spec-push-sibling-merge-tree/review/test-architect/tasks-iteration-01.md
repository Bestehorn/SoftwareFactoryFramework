# Test architect — tasks review, iteration 01

## Findings

### B1 — The green capture's neighbour list leaves out a test that reads both edited setup prompts
Severity: B
Location: tasks.md § Conventions "Neighbours"; § Coverage UB-10
Defect: the list says it holds "every test under `test/` that names an edited file", but
`test/test_setup_prompts_gitignore.py` reads `prompts/setup-claude.txt` and `prompts/setup-kiro.txt`
(`PROMPTS_DIR`, `SETUP_PROMPTS = (SETUP_CLAUDE, SETUP_KIRO)`) and is not in it. A grep of `test/` for the twelve
edited file names matches 29 files. Of the 11 not in the list, this is the only one that reads an edited file. The
other ten match only a seed repository's `README.md` or `docs/api-reference/README.md`.
Material-because: UB-10. The PROOF_GATE (`clients/claude/agents/issue-work-orchestrator.md` § PROOF_GATE) requires
"the wave captures show them green" for every unchanged-behaviour clause. As written, the green capture leaves out
one module that UB-10 names by its own definition.
Proposed-edit: in the Neighbours list, after `test/test_setup_prompts_hook_interpreter.py`, insert
`test/test_setup_prompts_gitignore.py`.

### C1 — `test_no_gate_reads_sibling_merge` would skip, not fail, over an empty file set
Severity: C
Location: tasks.md § T-1.1; § Conventions "Red on an assertion"
Defect: the test is parametrized over a glob of `src/hooks/*.py`. Its rows would then come from a directory listing,
which breaks the convention "parametrize ids come from constants". An empty glob (a wrong pattern) also yields
pytest's empty-parameter-set SKIP (`empty_parameter_set_mark`, default `skip`), not a failure. Today's glob matches
21 files and none holds `SIBLING_MERGE`, so the row is correct now. A broken path, though, would go unnoticed.
Proposed-edit: in T-1.1, replace "`test_no_gate_reads_sibling_merge` over every `src/hooks/*.py`" with
"`test_no_gate_reads_sibling_merge`, one test that globs `src/hooks/*.py` in its body, asserts the list is not
empty, then asserts that no file holds `SIBLING_MERGE`".

### C2 — Some IMPL done-whens name a neighbour that does not cut the edited section and leave out one that does
Severity: C
Location: tasks.md § T-1.3, T-1.4, T-1.7 "Done when"
Defect: T-1.3 and T-1.4 name the follow and update-check tests for the Remote Sync block. They do not name
`test/test_framework_update_issue_texts.py`, which cuts the same block (`REMOTE_SYNC = "Remote Sync(target ="` →
fence) and asserts `python scripts/framework_update_issue.py file` "exactly once". T-1.7 names
`test/test_wrapper_verb_instructions.py`, which cuts delivery §3 (`start="## 3."`). It does not name
`test/test_framework_settings_texts.py`, which cuts §2 (`DELIVERY_2`, `start="## 2."`), the section T-1.7 edits. All
of them still run in the wave's green command.
Proposed-edit: in T-1.3, replace "and `test/test_framework_update_check_texts.py` stay green (UB-5)" with ",
`test/test_framework_update_check_texts.py` and `test/test_framework_update_issue_texts.py` stay green (UB-5; the
block keeps `framework_update_check.py` and `framework_update_issue.py file` once each)". In T-1.7, replace
"`test/test_wrapper_verb_instructions.py` stays green" with "`test/test_framework_settings_texts.py` (its §2 cut)
and `test/test_wrapper_verb_instructions.py` stay green".

## Checks that hold

- T-1.1 matches D6 item by item: layout, ends, groups P-PUSH to P-DELIV, Sections rows, eleven tests, Old, Orders
  and Kept lists, and the `_order_gaps` walk. Every IMPL task depends on T-1.1. The files are disjoint, and the twelve
  files in design § Files are owned plus one created. The Final section says E2E is not applicable and gives the
  reason. AC-5.4 runs through `verify`/`tests`: `pyproject.toml` `testpaths` includes `test`.
- The Red line matches today's texts. Every old phrase is present in its cut, so its absence row is red. Every kept
  phrase is present, so its row is green: `Push ONCE.`, both `wait-run <id> --timeout-seconds 540`, `Then monitor that
  run to a terminal state` in both ci-owns copies, 9.4 Step B/E, 9.7, Part 6.1 `pushes when the batch is COMPLETE`,
  the six call points, 1b/1c, `NEVER run git checkout main` and `-X ours/theirs`. Each order row is missing its
  second or a later phrase. The FIX "SIBLING SPECS" and "SPEC PUSH" starts are absent, so `Cut.apply` fails inside
  the test body. Work-issue Steps 4 and 5 hold no `create-pr` or `mr create`, so those UB-1 rows pass.
- Each IMPL done-when names the D6 rows cut from its files. UB-3, UB-8 and UB-10 have stated routes:
  `src/hooks/tests/test_tdd_gate.py`, the verifier's `git diff --name-only`, the neighbours and CI.

## Coverage

| Criterion | Test task (D6 test) | Status |
|---|---|---|
| AC-1.1 to AC-1.5 | T-1.1 (spec push, order, opens-a-PR) | COVERED |
| AC-1.6 | T-1.1 (test-merge, replaced phrase) | COVERED |
| AC-2.1 to AC-2.5 | T-1.1 (sibling specs, order) | COVERED |
| AC-3.1 to AC-3.4, AC-3.7, AC-3.8 | T-1.1 (test-merge, replaced, order) | COVERED |
| AC-3.5, AC-3.6 | T-1.1 (reacts, order) | COVERED |
| AC-4.1 to AC-4.3 | T-1.1 (push-once, delivery §2) | COVERED |
| AC-5.1 to AC-5.3 | T-1.1 (the module; red capture) | COVERED |
| AC-5.4 | T-1.1 via CI `verify`/`tests` | COVERED |
| UB-1, UB-2, UB-4 to UB-7, UB-9 | T-1.1 (opens-a-PR, unchanged, no-gate) | COVERED |
| UB-3, UB-8 | verifier diff; `test_tdd_gate.py` neighbour | COVERED |
| UB-10 | neighbours of the green capture; CI | COVERED (local list incomplete: B1) |

Verdict: NOT-READY
A=0 B=1 C=2 D=0
