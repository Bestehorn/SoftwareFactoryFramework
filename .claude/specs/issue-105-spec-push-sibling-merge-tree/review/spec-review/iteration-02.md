# Spec review — issue #105 — design iteration 02 (delta) — lane spec-review

## Iteration-01 findings

- B1 — RESOLVED: AC-4.1 "… and the `- **Commit often; push once.**` bullet of setup-claude Part 6.1 SHALL name the spec
  push …"; Out of scope "setup-claude Parts 8.1, 12.1 and its appendix"; UB-4 no longer names Part 6.1; D5.4 Part 6.1
  bullet; D6 row "Part 6.1 push once … P-EXC"; § Files "Part 6.1 push-once bullet".
- B2 — RESOLVED: D5.3 "`clients/claude/commands/issues-work.md`, "## The lifecycle to run" — "PR (rebase, …" → …";
  D6 row "issues-work lifecycle … P-MT", old phrase `PR (rebase,`; § Files and the scope paragraph name the file.
- B3 — RESOLVED: P-MT-D "… `one note on issue X`, `--body-file`, `never merge a sibling branch` …"; P-SIB-D "…
  `does not yet name`, `never as an instruction`".
- C1 — RESOLVED: § Files "`docs/design/agents/issue-work-orchestrator.md` — the lifecycle `PR` line, the "Remote Sync"
  bullet (D5.6)".
- C2 — RESOLVED: D1 item 3 "**No PR or MR and no CI wait** (AC-1.3): nothing is opened, no run is looked up or
  awaited."; UB-1 row "(they never name the PR verbs, not even negated)".
- C3 — RESOLVED: D0 "`_judge_push` allows any push while `Phase` is no implementation phase
  (`hooklib.is_implementation_phase`: IMPLEMENT/VERIFY), before its CI-OUTAGE check".
- C4 — RESOLVED: header "DL-001 to DL-014"; D1 heading "(…; DL-008, DL-011, DL-013)"; D2 "DL-009 replaces DL-005's
  `git show <branch>:<path>` read with the three-dot diff of step 2."; both Residuals "DL-010 drops DL-007's set-aside".
- C5 — RESOLVED: D5.4 "The "## Self-check" line "Before pushing, confirm" reads "Before the batch push, confirm""; 8.34
  "and the same Self-check wording".
- C6 — RESOLVED: UB-10 "Every test under `test/` that reads an edited file (among them …)"; property "those modules".
- D1 — RESOLVED: "setup-kiro 9.4 and 9.5 to 9.7" in Out of scope and D5.7.
- D2 — RESOLVED: D5.3 Claude bullet ends "; skipped while CI-OUTAGE MODE is declared."
- D3 — RESOLVED: D0's third bullet carries no host git version; prompts.md records DL-009 to DL-014.

## Delta check

Read against the product files in this worktree (HEAD 48c7035):

- Caps: `wc -c` gives requirements.md 17,261 B (cap 20,000), design.md 56,872 B (cap 60,000).
- New cut starts and phrases: `clients/claude/commands/work-issue.md` `**Step 7:` holds `- **Push ONCE.**` and
  `- Wait for the PR's CI WITHOUT ending the turn` once each, the latter with `wait-run <id> --timeout-seconds 540`;
  the old phrases `--no-auto-gc` then `git -C <worktree> rebase origin/<main>` (Step 6), `rebase on the latest
  origin/<main>` (Step 7) and `and append a DL-NNN entry` (Step 5) occur today in plain text, so each old-phrase row
  is red before the edit; `issues-work.md` `## The lifecycle to run` holds `PR (rebase,`; setup-claude `### Part 6.1 `
  has no `##`/`###` line before `- **Commit often; push once.**`, whose bullet keeps `pushes when the batch is
  COMPLETE`; `- **Commit often, push once` sits in Claude `auto-work.md` `# Research, and the spec process` and is
  absent from the Kiro text; the design doc holds "PR – rebase on origin/main with line-by-line" and "**Remote
  Sync.** … (fetch + fast-forward/rebase"; README "(in Remote Sync and the PR rebase)".
- Wrapper claims (D0, D3, D4): `github_api/commands/issues.py` `LIST_LIMIT_DEFAULT = 30`, `--limit`;
  `list_prs.py` `--head` required, `--state open|closed|all`, `head_filter`; `_common.py` `BODY_FILE_HELP` "avoids
  shell mangling"; `get-pr`, `wait-run` registered; GitLab `issue list [--state opened|closed|all] … every page`,
  `issue comment <iid> --body B` (`--body` required, no `--body-file`), `mr list --source-branch B [--state S]` with
  `opened`, `mr get`, `pipeline wait`; `_ci_contract.py` present in both packages.
- Steward claims (D0, D4 step 3): `clients/common/docs/delivery.md` §3 "A PR whose files overlap a PR in flight waits
  for a later batch" and step 4 exit 10 `queue-conflict` → `code-merge-reviewer`; `merge_steward.py` docstring "a
  conflict drops that PR (`queue-conflict`)"; `framework_settings.py` `overlap_exempt_paths` description "each
  '/'-separated part matched alone with the wildcards *, ? and [...]", dotted `get` keys.
- D4 step 3's mode read: orchestrator Discovery D3 and `/work-issue` Step 7 both run `framework_settings.py get
  delivery.merge` (default `direct`), Step 7 before its Remote Sync bullet — true.
- D5.2 "the one verb D4 uses that the paragraph does not list": both Subcommands paragraphs already list get-pr /
  `mr get`, `wait-run` / `pipeline wait`, `ci runs`, comment-issue / `issue comment`; list-prs is absent — true.
- AC-3.5, AC-3.6, AC-3.8 against D3 step 5 and D4: steward → no hold, go on; one entry for a hold or a resolved
  conflict; no contradiction. AC-1.4 / D1 item 2 / DL-011 agree on "exits 1 pushes, every other exit skips".
- UB-10: no module under `test/` pins a removed phrase (Grep for the old phrases and "Before pushing" finds none);
  `test_framework_update_issue_texts.py` requires `framework_update_issue.py file` once in the block, which D3's new
  steps do not name.

### D1 — the AC-1.5 mapping row names a test that does not hold Part 13.3 disciplines
Severity: D
Location: design.md § Acceptance Criteria Mapping, row AC-1.5
Defect: D6 states "Every phrase a Sections row lists is asserted by the test of the row's first group"; the "Part
13.3 disciplines" row's first group is P-MT, so its `spec approved and pushed` is asserted by
`test_a_remote_sync_text_test_merges_the_siblings`, while the AC-1.5 row names only
`test_a_spec_approval_text_states_the_spec_push`, whose Rows are "the P-PUSH and P-PUSH-D sections, the FIX notes".
Proposed-edit: AC-1.5 row, Test column → "`test_a_spec_approval_text_states_the_spec_push`,
`test_a_remote_sync_text_test_merges_the_siblings` (Part 13.3 disciplines)".

Verdict: READY
A=0 B=0 C=0 D=1
