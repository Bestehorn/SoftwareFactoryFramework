# Tasks review — iteration 02 (spec-review-agent, combined lens, delta)

Delta: `tasks.md` and `design.md`, 9fe3ee1..33d5d17, read against the trunk texts merged in b1584eb (859c318, #176)
and DL-027, DL-028.

## Iteration-01 findings

- **A1 — CLOSED.** The merged `prompts/setup-claude.txt` Rule 8 sentence reads "…not yet available: the per-issue
  worktree's install (#178), the update of this install (#183), and the work session's tracker writes and merge
  (#172)." The sentence occurs once, and the guard paragraph now sits before it. Three texts now agree: design D8's
  first bullet, P-7.2 ("names #183 and #172 and not #178"), and task 2.4, which removes exactly "the per-issue
  worktree's install (#178), " and keeps the other clauses as the base holds them. The same clause sits inside one
  literal of the merged `test/test_companion_texts.py` `RULE_8_TEXT`, so 2.1's edit and 2.4's edit give the same
  text. No other file outside the spec holds "(#178)" or "worktree's install" (grep: those two files only). None of
  design.md, requirements.md or tasks.md names #176 any longer. T4 is red before 2.4 because the sentence names #178,
  and 2.1's Red line names the "lacks capabilities" sentence.
- **A2 — CLOSED.** F.1 now runs in this order: push, `create-pr`, the run awaited (step 5), then the verifier given
  that run's id (step 6), then `evidence/REPORT.md` (step 7). This is the order of `spec-phase-implement.md`:
  "Batch boundary" steps 1 to 3, then "VERIFY" ("Invoke `adversarial-verifier` with the spec directory and the CI run
  id"), then "EVIDENCE_REPORT". Step 6's report location, `evidence/verify/`, holds that fragment's
  `evidence/verify/refutation-report.md`. A fix the verifier causes reopens its task, as "Refuted → reopen only the
  affected tasks" says.
- **C1 — CLOSED.** 2.5 now reads "Validates: none (D10; …) — Pair: none", and the § Coverage row AC-5.1 drops 2.5.
- **C2 — CLOSED.** The first line of `evidence/green/final.txt` is `# tasks: F.1`. `hooklib.capture_for_task` accepts
  a `# tasks:` line within a capture's first five lines.
- **C3 — CLOSED.** Step 7 awaits the run of the evidence push "as step 5's".
- **D1 — CLOSED.** F.1's Files list now names `evidence/green/final.txt`, `evidence/verify/` and
  `docs/archive/findings-ledger-*.md`.

## Rest of the delta

Checked and clean:
- **Cap.** `tasks.md` is 14,974 B (`wc -c`), under the 15,000 B cap.
- **U6.** The narrowing to "a planned file after the first" (DL-028) lies inside design U6's "a chosen planned file"
  and P-4.1's "at any planned file".
- **T5.** T5's "the step's command as each creation passage states it", and its Red clause, restate P-8.2.
- **Wave 1.** Its commands add `test/test_layout.py`, an existing module that the "Every wave" bullet already names.
- **Removed text.** Task 1.1 no longer carries the U5 `make_directory_link` clause or the `hypothesis`/`PropertyClone`
  sentence. Both stay in design § Testing Strategy "Unit", which 1.1 cites "with its fixtures". Step 4 dropped the
  `ledger add` flags, which the tool requires anyway.
- **No added scope.** The delta adds no AC, UB, property, mechanism or file outside design § Files.
- **The merge.** It changed `setup_hooks.py`, `test_setup_hooks.py`, `test_git_hooks.py` and
  `e2e_no_commit_git_hooks.py`, and added no test module. Wave 1's commands already run all four. Part 13's paragraph
  and item 3 keep their anchor phrases.

## New findings

### C1 — Step 7's "verified head" is ambiguous after a fix push caused by the verifier
Severity: C
Location: tasks.md § Final, F.1 steps 6 and 7
Defect: When step 6's fix goes out in one more push, the newest run is on a head the verifier did not see, so "the
  verified head's run id and SHA" names the earlier run. `spec-phase-implement.md` "EVIDENCE_REPORT" wants the CI run
  id and SHA of the batch's result.
Proposed-edit: in step 7, replace "the verified head's run id and SHA" with "the last run's id and SHA".

Verdict: CLEAN (0 A, 0 B)
