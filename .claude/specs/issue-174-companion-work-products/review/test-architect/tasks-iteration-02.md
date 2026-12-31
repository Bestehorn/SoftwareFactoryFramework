# Test review — issue #174 tasks, iteration 02 (delta)

## Iteration-01 findings

- B1 resolved. Every anchor 1.3 now cuts on (`**Step 3:` to `**Step 7:`, `## PREPARE`, `SPEC PUSH at spec approval`,
  `1. **Synthesize the prompt.**`, `# Conventions`, `- Commit the reviewed spec artifacts`) occurs once in today's
  files, and none of the four files holds "companion" today, so each scoped check is red before 1.7 and 1.8. D9's
  Step 5 text holds `companion commit --spec`, "nothing is added or committed in the worktree" and
  `code-merge-reviewer`, its Step 6 text `companion commit --spec`, its Step 3 text `<companion>/.claude/specs/<slug>`,
  its `auto-work.md` parenthesis "in the companion" and "`work-issue.md` Step 5", and its `spec-conductor.md` branch
  under "The spec steps" condition `companion show` and `companion commit --spec`: a D9-faithful text passes every
  scoped check. `code-merge-reviewer` occurs in `work-issue.md` only in Step 6's Remote Sync bullet and Step 7, and in
  the orchestrator in FIX's periodic-sync paragraph (before `SPEC PUSH at spec approval`), `# Merging` and `## PR`;
  neither Step 5 passage holds it, so a Step 5 or a SPEC PUSH without the merge-and-delegate path fails.
- C1, C2 and D1 applied as proposed (`install_mode.py` has `import framework_settings`; `FixtureGit` in
  `test/e2e_installer/e2e_install_mode.py` is the empty-`core.excludesFile` rule 3.2 cites). The wave commands' added
  modules exist; F.1's `ci runs --sha`, `wait-run`, `get-jobs`, `get-logs` and `comment-issue --body-file` are verbs of
  the installed `scripts/github_wrapper.py`.

## Findings

### B2 — The orchestrator's spec location and its DOCUMENT commit are not asserted
Severity: B
Location: tasks.md § Wave 1, 1.3, the orchestrator clause; design.md § D9 table, `issue-work-orchestrator.md` row
("the same four changes")
Defect: the clause asserts only `companion show` in `## PREPARE` and Step 5's phrases in SPEC PUSH, so a 1.8 that runs
`companion show` yet keeps PREPARE step 4's `CURRENT_SPEC: <worktree>/.claude/specs/<slug>` and `## DOCUMENT`'s
"Commit all worktree changes (spec + code + tests + evidence + the ledger rows ...)" with no `companion commit` passes
1.3, while the same omissions in `work-issue.md` Steps 3 and 6 fail it; D9's Step 3 text lands in PREPARE step 4, the
one place the orchestrator writes `CURRENT_SPEC`, and its Step 6 text ("followed by one `companion commit --spec`")
in DOCUMENT, so both phrases pass a D9-faithful text, and `## PREPARE` (to `## CLASSIFY`) and `## DOCUMENT` (to `## PR`)
each occur once and hold neither phrase today.
Material-because: AC-2.2 (the spec directory the issue-work orchestrator creates is under the companion) and AC-3.2
(the orchestrator commits the spec with `companion commit`) have no failing oracle for the orchestrator's Step 3 and
Step 6 counterparts, and no other TEST task reads that file's bound branch.
Proposed-edit: in 1.3 replace "in the orchestrator, `companion show` in `## PREPARE` and Step 5's three phrases from
`SPEC PUSH at spec approval` to FIX's `1. **Synthesize the prompt.**`;" with "in the orchestrator, `companion show` and
`<companion>/.claude/specs/<slug>` in `## PREPARE`, Step 5's three phrases from `SPEC PUSH at spec approval` to FIX's
`1. **Synthesize the prompt.**`, and `companion commit --spec` in `## DOCUMENT`;".

### C3 — The matching form of the scoped phrases is left open
Severity: C
Location: tasks.md § Wave 1, 1.3
Defect: the edited files wrap at 120 columns, so "nothing is added or committed in the worktree" can break across a
line, and "`work-issue.md` Step 5" spans a code span; a raw substring check fails a correct text, seen only at the
green run.
Proposed-edit: in 1.3, after "never in the whole file" insert ", each passage cut and each phrase matched as
`test/test_remote_sync_texts.py` `Cut` and `_holds` do (the start occurring once, whitespace folded, backticks dropped,
case ignored)".

## Coverage

| Criterion | TEST tasks | Mutation caught | Status |
|---|---|---|---|
| AC-1.1 | 1.3 | Rule 9 binding a non-private answer; deny rule after the bind | COVERED |
| AC-1.2 | 1.1, 3.1, 3.2 | deletes before the record (record write raising on `module.framework_settings`) | COVERED |
| AC-1.3 | 2.1, 3.2 | record read from the worktree's own git directory | COVERED |
| AC-1.4 | 3.1 | fixed-path or per-file ignore check dropped | COVERED |
| AC-2.1 | 3.2 | a row, lesson or setting written in `target` | COVERED |
| AC-2.2 | 1.2, 1.3 | `work-issue.md` Step 3 and the conductor survive no longer; orchestrator `CURRENT_SPEC` per B2 | GAP (B2) |
| AC-2.3 | 2.1, 3.2 | commit without pathspec; a staged path committed | COVERED |
| AC-2.4 | 3.2 | a work product or `__pycache__/` left visible | COVERED |
| AC-3.1 | 2.1, 3.1, 3.2 | force push; a stopped merge left in progress | COVERED |
| AC-3.2 | 1.3 | Step 5 and SPEC PUSH without merge-and-delegate now fail; orchestrator DOCUMENT per B2 | GAP (B2) |
| AC-3.3 | 3.2 | a bind dropping exclude lines | COVERED |
| AC-4.1 | 2.1, 3.1, 3.2 | URL not stripped; `target.json` missing from the commit | COVERED |
| AC-4.2 | 2.1, 3.1 | a detached, other-clone or origin-less refusal dropped | COVERED |
| AC-5.1 | 3.1, 3.2 | worktree spec not moved; the re-run refused | COVERED |
| AC-5.2 | 3.1 | a partial move on conflict | COVERED |
| AC-6.1 | 3.2 | red at step 3 (usage status); `installer-e2e` on both runners | COVERED |
| UB-1 | 3.1 | committed install bound | COVERED |
| UB-2 | 1.3, 2.1 | `show` exit 0 unbound; remote-sync texts changed | COVERED |
| UB-3 | 1.2 | candidate order changed with no record | COVERED |
| UB-4 | 2.1, 3.1, 3.2 | an exclude line removed; `test_install_mode.py` pins | COVERED |
| UB-5 | 1.2, 1.3 | Rule 8 reworded (`RULE_8_TEXT`); the record read under Kiro | COVERED |

Every AC and UB is in a TEST task's `Validates:`; each wave's TEST tasks precede its IMPL tasks and own disjoint
files; F.1 and 3.2 name `e2e_companion.py` and the `installer-e2e` job.

Counts: 0 A, 1 B, 1 C, 0 D. COVERED 19, GAP 2. With B2's edit applied, both GAPs close and the lane is READY.

Verdict: NOT-READY
