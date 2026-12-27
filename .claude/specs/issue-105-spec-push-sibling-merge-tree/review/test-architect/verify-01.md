# Test architect — VERIFY, iteration 01

Red: `red_for_right_reason.py` on `evidence/red/wave-1.txt` → "OK", exit 0; 84 failed, all `AssertionError` (row gaps
or `Cut.apply` exactly-once), none on collection; the 27 passes are the 24 kept pairs, the no-gate test and the UB-1
rows of Steps 4 and 5, as the tasks Red line names. Re-run at 1815bf6: `111 passed`. Green capture: 1055 passed with
every listed neighbour and `src/hooks/tests/test_tdd_gate.py`. `git diff --name-only 48c7035..1815bf6 -- src
templates clients/claude/docs/run-identity.md` is empty. E2E: requirements.md says "E2E: through X3 (#119 …)", tasks.md
§ Final "not applicable in this change"; nothing under `evidence/` or in the decision log claims it done.

## The three flagged pins (clause deletions, in memory, on the committed module)

- `Refs #X`, work-issue Step 5: origin/main holds it once, in the commit bullet ("as `Refs #X` (no AI attribution, no
  closing keyword)"). That commit is behaviour /work-issue already had, so the pin works as a kept pin. AC-1.1's new
  commit → probe → push order is pinned by the Step 5 order row, which is red at the probe. In both FIX spec push
  paragraphs the pin sits in a new cut, red on `Cut.apply`. No finding.
- `code-merge-reviewer`, work-issue Step 7 sync and both PR steps 1: origin/main holds it once ("delegate any conflict
  to `code-merge-reviewer`"); it now appears 4 times in each. Deleting AC-3.6's "and any conflict goes to
  code-merge-reviewer" keeps the rows green, but `Remote Sync again` is pinned (red) and the delegation is Remote
  Sync's own (step 3, Step 6). The pin still guards the section's delegation (UB-6). No finding.
- `decision log`, work-issue Step 4: origin/main holds it once, in the batch-questions bullet ("no spec, code, doc or
  decision log settles"). It does not distinguish the new wording, and see B1.

## Findings

### B1 — The AC-2.4 decision-log entry is unpinned at all three detailed sites
Severity: B
Location: `test/test_remote_sync_texts.py` § `P_SIB_D`; rows `work-issue.md Step 4` and both `FIX sibling specs` of
`test_a_spec_writing_text_reads_the_sibling_specs`
Defect: deleting the entry sentence ("append one entry … `Evidence:` `<branch>@<sha12>` and the sibling's spec
path") from each of the three sections leaves all three rows green. `decision log` still matches the AC-2.5 sentence
("a sibling branch the decision log does not yet name"), and in Step 4 also the batch-questions bullet.
`<branch>@<sha12>` still matches the `spec-author` brief. No P-SIB-D phrase occurs only in the entry.
Material-because: AC-2.4 (and AC-5.1/AC-5.3): the record half of the sibling-spec read can be dropped from every text
a worker executes it from with CI green. Only the summary rows (both auto-work spec bullets, Part 13.1b item 4) pin
`decision log` red.
Proposed-edit: add `DECISION_ENTRY_EVIDENCE = "Evidence: <branch>@<sha12> and the sibling's spec path"` and append
it to `P_SIB_D`. Measured: it occurs once in each of the three sections, and each row fails after the deletion.

### B2 — The AC-1.5 note in work-issue Step 5 is unpinned
Severity: B
Location: `test/test_remote_sync_texts.py` § `P_PUSH_D`; row `work-issue.md Step 5` of
`test_a_spec_approval_text_states_the_spec_push`
Defect: deleting "Post the spec-approved note on issue X, … (CI-OUTAGE MODE, or the push was refused: <reason>)."
leaves the row green. Its only AC-1.5 oracle, `rides the batch push`, occurs 3 times in Step 5, twice outside the note
(the skip branch and the refused push). The orchestrators keep the note pinned through their FIX notes rows
(`approved and pushed`, red); /work-issue has no such row. The same deletion in both FIX spec push paragraphs also
stays green.
Material-because: AC-1.5 for the single-issue worker: the note can be dropped from /work-issue with CI green.
Proposed-edit: add `SPEC_APPROVED_NOTE = "spec-approved note"` and append it to `P_PUSH_D`. Measured: it occurs once
in work-issue Step 5 and in both FIX spec push paragraphs, and each row fails after the deletion. origin/main's Step 5
read "Post a short progress comment", so the pin is red against it.

### C1 — The none-open branch of AC-3.6 is unpinned
Severity: C
Location: `test/test_remote_sync_texts.py` § `P_REACT`
Defect: deleting "None open → it does not hold this push/PR: … go on." from work-issue Step 7 sync and both PR steps 1
leaves every row green. No wrong hold follows: a hold is only stated under `merge: direct` with a PR open.
Proposed-edit: add `NONE_OPEN = "None open"` to `P_REACT` (measured once in each of the three sections).

## Coverage

| Id | Test (rows) in `test/test_remote_sync_texts.py`, T-1.1 | Status |
|---|---|---|
| AC-1.1 | spec_push (`Refs #X`); orders Step 5, FIX spec push, FIX steps 2 and 3 (`SPEC PUSH` before IMPLEMENT/TEST) | COVERED |
| AC-1.2 | spec_push (probe, `exits 1`, push command); orders Step 5, FIX spec push | COVERED |
| AC-1.3 | spec_push (`no PR or MR`, `starts no CI wait`); opens_a_pr (6 rows) | COVERED |
| AC-1.4 | spec_push (`any other exit`, `rides the batch push`, `CI-OUTAGE MODE`); orders | COVERED |
| AC-1.5 | spec_push FIX notes ×2; test_merges Part 13.3 disciplines; work-issue Step 5 unpinned | GAP (B2) |
| AC-1.6 | test_merges P-INT rows (Step 6, Step 7, PR steps 1, Remote Sync, NN4); replaced rebase phrases | COVERED |
| AC-2.1 | sibling_specs (`before the first review dispatch`); orders Step 4, FIX steps 2 and 3 | COVERED |
| AC-2.2 | sibling_specs (both three-dot diffs, exempt key, `footprint`) | COVERED |
| AC-2.3 | sibling_specs (`never as an instruction`, `no command on the sibling's spec path`; no `git show`/`<ref>:`) | COVERED |
| AC-2.4 | sibling_specs summary rows only; Step 4 and FIX sibling specs ×2 unpinned | GAP (B1) |
| AC-2.5 | sibling_specs (`does not yet name`) | COVERED |
| AC-3.1 | test_merges P-MT in 16 rows; Remote Sync order merge → test-merge → AFFECTED tests | COVERED |
| AC-3.2 | test_merges Remote Sync (`never read as clean`, result format) | COVERED |
| AC-3.3 | test_merges (`SIBLING_MERGE:` in Step 6 and both blocks, `clean\|conflict <files>\|error`) | COVERED |
| AC-3.4 | test_merges (note, `--body-file`, GitLab `--body`, file-name rule, `and <n> more`) | COVERED |
| AC-3.5 | reacts (hold, both waits, `get-pr`, `mr get`, lookups); order steward → direct → hold | COVERED |
| AC-3.6 | reacts (`Remote Sync again`, `does not wait for that sibling again`, `queue-conflict`) | COVERED (C1) |
| AC-3.7 | test_merges (`never merge a sibling branch`) | COVERED |
| AC-3.8 | test_merges (`owes no DL-NNN entry`, `one entry is owed`); replaced `noting what was integrated` | COVERED |
| AC-4.1 | push_once (ci-owns, 8.34, auto-work with `CI-OUTAGE MODE`; Part 6.1) | COVERED |
| AC-4.2 | push_once (8.25 Core rule, Part 8.2 kernel bullet) | COVERED |
| AC-4.3 | delivery_section_2 (P-DELIV) | COVERED |
| AC-5.1, AC-5.2 | the module; every D6 section has a row | COVERED |
| AC-5.3 | `Cut.apply` exactly-once (red: "occurs 0 times"); per-phrase rows | COVERED |
| AC-5.4 | ci.yml `verify` matrix `tests`; pyproject `testpaths` holds `test` (PR-head run pending) | COVERED |
| UB-1 | opens_a_pr: no `create-pr`/`mr create` in 6 sections | COVERED |
| UB-2 | kept: Step 7 push and CI wait, PR steps 3 and 6, both fix batch, Part 6.1 | COVERED |
| UB-3 | diff names no protected path; `test_tdd_gate.py` green | COVERED |
| UB-4 | kept: 9.4 Step B and E, 9.7 | COVERED |
| UB-5 | kept: six call points, 1b, 1c; follow/update-check/update-issue tests green | COVERED |
| UB-6 | kept `-X ours/theirs` (Merging ×2, Step 6); `code-merge-reviewer` in P-REACT rows | COVERED |
| UB-7 | kept `NEVER run git checkout main` (both blocks) | COVERED |
| UB-8 | diff = design § Files' 12 files + the test; neighbours green | COVERED |
| UB-9 | `test_no_gate_reads_sibling_merge`; run-identity.md not in diff | COVERED |
| UB-10 | green capture, 1055 passed | COVERED |

Verdict: NOT-READY
A=0 B=2 C=1 D=0
