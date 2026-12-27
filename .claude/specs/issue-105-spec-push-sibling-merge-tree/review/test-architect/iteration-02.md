# Test architect — design review, iteration 02 (delta)

## Iteration-01 findings

- A1 — RESOLVED: the kept phrase is `Then monitor that run to a terminal state`; both copies read "4. **Push once.** Then
  monitor that run to a terminal state." (`clients/claude/rules/ci-owns-the-test-suite.md`, setup-kiro 8.34).
- B1 — RESOLVED: rows "work-issue Step 7 push" (`- **Push ONCE.**` → BULLET_END_RE, kept `Push ONCE.`) and "work-issue
  Step 7 CI wait" (`- Wait for the PR's CI WITHOUT ending the turn` → BULLET_END_RE, kept `wait-run <id>
  --timeout-seconds 540`).
- B2 — RESOLVED: P-MT-D holds `clean|conflict <files>|error`, `one note on issue X`, `never merge a sibling branch`,
  `owes no DL-NNN entry`, `one entry is owed`.
- B3 — RESOLVED: P-REACT holds `Hold the batch push`, `get-pr`, `mr get`, `Remote Sync again`, `does not wait for that
  sibling again`, adapted to DL-012 (`merge: steward`, `queue-conflict`, `merge: direct`).
- B4 — RESOLVED: P-SIB-D holds `diff origin/<main>...'<ref>'` and `does not yet name`.
- B5 — RESOLVED: P-PUSH-D holds `exits 1`, `any other exit`; D1 item 2 reads "It exits 1 (not declared) → push" and
  "It exits 0 (declared) or any other exit → push nothing".
- B6 — RESOLVED: old phrases `Rebase it onto the freshly-fetched origin/<main>` (both blocks) and `--no-auto-gc then
  git -C <worktree> rebase origin/<main>` (Step 6 sync).
- C1 — RESOLVED (push-once row under `# Research, and the spec process`; 13.1b item 4 → PARAGRAPH_END_RE; 9.7 →
  H2_TO_H4_END_RE). C2 — RESOLVED ("Group, old, kept and order phrases are all matched in the plain text"). C3 —
  RESOLVED (D1 item 3 names no PR verb). C4 — RESOLVED (Step 4 order row). C5 — RESOLVED (first-group sentence).

## Delta check

Matched with the precedent's `_plain`/`_phrase_re` (`test/test_framework_follow_texts.py`: backticks dropped, `**` and
`'` kept, `re.escape`, TOKEN_TAIL `(?![\w-])`) against today's texts:

- Quoted lookups `list-prs --head '<name>'`, `mr list --source-branch '<name>'` and `less its origin/ prefix`: absent
  from both PR steps 1 and the Step 7 sync bullet today (red). Subcommands: `Subcommands you rely on` occurs once per
  orchestrator, ends at its blank line, holds neither verb today (red).
- `merge: direct`, `merge: steward`, `queue-conflict`, `get-pr`, `mr get`: today they occur in PR steps 5 and 6 and
  Step 8, outside the cut items (red); `get-pr` cannot match `get-pr-checks` (TOKEN_TAIL); "**One open, merge:
  steward**" matches (`*` is no word character).
- `diff origin/<main>...'<ref>'` is no substring of the `--name-only` form; `never as an instruction`, `does not yet
  name` are absent from Step 4 today (red).
- `exits 1` cannot match `exits 11`; `exits 1`, `any other exit` are absent from Step 5 today (red).
- `and <n> more`, `clean|conflict <files>|error`, the note, merge and entry pins: absent from both blocks today (red).
- Step 7 push / CI wait: each start occurs once in Step 7; the wrapped `--timeout-seconds` line does not match
  BULLET_END_RE, so the CI-wait cut runs to Step 7's end and holds `wait-run <id> --timeout-seconds 540` today; the
  sync bullet precedes it, so its new wait is outside. Green before and after, as UB rows are.
- issues-work lifecycle: `## The lifecycle to run` occurs once, is the file's last section and runs to its end;
  `PR (rebase,` matches today's "PR (rebase, line-by-line" (red), P-MT is absent (red).
- Part 6.1: `### Part 6.1 ` and `- **Commit often; push once.**` occur once; no heading inside Part 6.1; the bullet
  ends at `- **One CI run per fix batch.**` and holds "`git-push` pushes when the batch is COMPLETE" (kept row green);
  P-EXC is absent (red).
- B6's old phrases match today's folded block step 2 and Step 6 bullet (red), so they can fail.
- UB-10: the new edit sites keep every existing pin — issues-work lifecycle (`test_framework_settings_texts.py`
  GET_MERGE; `test_selection_dependencies.py` `not workable`, `a candidate SELECT skips for an open blocker`), the
  Subcommands paragraphs (`test_wrapper_verb_instructions.py` present `issue create`, `mr create`, `delete-branch`,
  `ci runs`, `ci grep`; absent `skip cleanly what it does not`), Part 6.1 (`test_framework_update_command_texts.py`
  copy line and invocation; the `- **One CI run per fix batch.**` bullet), Step 7 (GET_MERGE, `mr create`). No test
  reads the ci-owns Self-check or `docs/design/agents/issue-work-orchestrator.md`; `test_instruction_corpus_budget.py`
  measures `.claude/rules/`, not the product rule.

### B7 — AC-3.4's GitLab note transport has no pin
Severity: B
Location: design.md § D6 P-MT-D; § D3 step 3b.e
Defect: P-MT-D pins only `--body-file`, so a block that drops `issue comment <iid> --body`, or writes `--body-file` for
GitLab (whose `issue comment` registers `--body` only, `src/payload/scripts/gitlab_api/commands/issue.py`, DL-014),
keeps every row green.
Material-because: AC-3.4 "`--body` on GitLab" has no assertion that fails when its text is removed (AC-5.3).
Proposed-edit: P-MT-D gains `issue comment <iid> --body` (its tail cannot match `--body-file`).

### C6 — The condition-to-action pairings are not ordered
Severity: C
Location: design.md § D6 "Orders"; P-PUSH-D, P-REACT
Defect: "exits 1 → push nothing; any other exit → push -u origin '<branch>'" and "merge: steward → Hold the batch
push; merge: direct → go on" hold every phrase and pass every order row.
Proposed-edit: add orders — work-issue Step 5 and both FIX spec push paragraphs: `exits 1`, `push -u origin
'<branch>'`, `any other exit`; both PR steps 1 and work-issue Step 7 sync: `merge: direct`, `Hold the batch push`.

### C7 — The file-name character rule is not pinned
Severity: C
Location: design.md § D6 P-MT-D; § D3 step 3b.c
Defect: `and <n> more` pins the count, not the condition: "every file name is written, past ten `and <n> more`"
passes, and "letters, digits" is already met by step 3b.b's branch filter.
Proposed-edit: P-MT-D gains `_, - and /` (the plain form of "`.`, `_`, `-` and `/`", which the branch filter's
"`.`, `_` and `-`" does not contain).

## Coverage

| Criterion | Test (D6) | Status |
|---|---|---|
| AC-1.1 to AC-1.5 | spec push, order, opens-a-PR | COVERED |
| AC-1.6 | test-merge, replaced | COVERED |
| AC-2.1 to AC-2.5 | sibling specs, order | COVERED |
| AC-3.1 to AC-3.3, AC-3.7, AC-3.8 | test-merge, replaced, order | COVERED |
| AC-3.4 | test-merge | GAP (B7) |
| AC-3.5, AC-3.6 | reacts | COVERED |
| AC-4.1 to AC-4.3 | push-once, delivery | COVERED |
| AC-5.1 to AC-5.4 | module, CI tests leg | COVERED |
| UB-1, UB-2, UB-4 to UB-7, UB-9 | opens-a-PR, unchanged, no-gate | COVERED |
| UB-3, UB-8, UB-10 | verifier diff, `test_tdd_gate.py`, CI | COVERED |

Verdict: NOT-READY
A=0 B=1 C=2 D=0
