# Standards review — issue #105 design, iteration 02 (delta)

## Iteration-01 findings

- B1 — RESOLVED. D3 step 3b.b: "(GitLab `issue list --state opened --labels <label>`)"; D0: "GitLab `issue list` sends
  no state unless given …, so its spelling names `--state opened`"; D6 P-MT-D: `issue list --state opened --labels`.
- B2 — RESOLVED. D5.3: "`clients/claude/commands/issues-work.md`, "## The lifecycle to run" — "PR (rebase, …" →
  "PR (Remote Sync: `origin/<main>` merged into the pushed branch, rebased only before its first push …"; § Files lists
  the file; D6 has the "issues-work lifecycle" row and the old phrase `PR (rebase,`.
- B3 — RESOLVED. D5.1 Step 5: "… and drops "and append a `DL-NNN` entry" (`agent-state-convention.md` §2 rule 4: a
  phase transition owes none)"; D6 old phrase `and append a DL-NNN entry`.
- C1 — RESOLVED. Header "DL-001 to DL-014"; D2: "DL-009 replaces DL-005's `git show <branch>:<path>` read with the
  three-dot diff of step 2."; D4: "A loop run waits the same way (DL-010)"; requirements Residuals: "DL-010 drops
  DL-007's set-aside"; prompts.md records DL-009 to DL-014 and review iteration 01.
- C2 — RESOLVED as proposed: "`list-issues --labels <label> --limit <n>`, `<n>` above the number of claimed issues"
  (the wording I proposed is refined by C6 below).
- C3 — RESOLVED. D1 item 3: "a refusal for a lapsed credential is asked once, in that rule's five-line shape, naming
  the command the operator must run."
- C4 — RESOLVED. D5.4: "The "## Self-check" line "Before pushing, confirm" reads "Before the batch push, confirm"";
  the 8.34 bullet: "and the same Self-check wording".

## Delta check

Every wrapper verb and flag the revision names exists in the product wrappers: GitHub `list-issues --labels --limit`
(`issues.py` `OPTION_LABELS`, `OPTION_LIMIT`, state default open), `list-prs --head --state open` (`list_prs.py`),
`get-pr <pr_number>` (`pulls.py` `CMD_GET_PR`), `comment-issue --body-file` (`_common.py` `OPTION_BODY_FILE`);
GitLab `issue list --state opened --labels` (every page), `issue comment <iid> --body` (required; no `--body-file`, as
DL-014 states), `mr list --source-branch --state opened`, `mr get <iid>`, `pipeline wait --timeout-seconds`; `ci runs
--sha` on both. Both "Subcommands you rely on" paragraphs already list list-issues, comment-issue, get-pr/`mr get`,
`wait-run`/`pipeline wait` and `ci runs`, so `list-prs`/`mr list` is the one addition D5.2 claims. `merge: direct` /
`merge: steward` and `queue-conflict` → `code-merge-reviewer` match the orchestrator's QUEUE heading and
`delivery.md` §3 step 4. The SHA read then `ci runs --sha` follows `framework-update.md` CI step 2. `SIBLING_MERGE:` is
a plain appended line no hook reads; the waits are foreground, bounded, re-issued on 11; no environment variable
(DL-009 rejects `MSYS_NO_PATHCONV` under `no-environment-vars.md`); `merge --no-edit` takes git's message, so no
attribution; `gate_tdd.run` lets a commit through with no evidence check, so the merge commit is not refused. No test
under `test/` or `src/` pins a phrase the design removes. The edited product rule stays under the rule-file cap, and
the spec artefacts are within the tier-M caps.

### C5 — The conflict note's body file has no location
Severity: C
Location: design.md § D3 step 3b.e
Defect: "the body written with the Write tool" names no path. `file-organization.md` rule 4 puts temporary files only
under `tmp/`. A body file written anywhere else in the worktree would be picked up by DOCUMENT's "Commit all worktree
changes (spec + code + …)", which D5.2 keeps.
Proposed-edit: "(the body written with the Write tool)" → "(the body written with the Write tool to a file under the
worktree's `tmp/`)".

### C6 — "`<n>` above the number of claimed issues" depends on the listing it bounds
Severity: C
Location: design.md § D3 step 3b.b
Defect: The worker only learns how many issues are claimed from this listing. `cmd_list_issues` also stops at
`--limit` without saying so. So the condition cannot be checked before the call, and a listing that was cut off looks
complete.
Proposed-edit: "`<n>` above the number of claimed issues" → "`<n>` above any number of issues the fleet claims at once
(the verb stops at `<n>` without notice)".

### C7 — keep-git-clean's "Stay up-to-date" still names only fast-forward/rebase
Severity: C
Location: design.md § D5.7; § D5.6 (the design doc's "Remote Sync" bullet)
Defect: D5.6 replaces "(fetch + fast-forward/rebase" in the design doc because it describes the integration.
`clients/claude/rules/keep-git-clean.md` "Stay up-to-date" keeps the same clause ("Integrate remote changes regularly
(fetch + fast-forward/rebase)"), and D5.7 does not list it. So the always-loaded rule names rebase and no merge for a
branch that AC-1.6 says is never rebased once pushed. The rule is not a Where location, so it stays unedited.
Proposed-edit: add to D5.7: "`clients/claude/rules/keep-git-clean.md` "Stay up-to-date" (its "fetch +
fast-forward/rebase" is the general integration; an issue branch is integrated as Remote Sync step 2 states)".

Verdict: READY — CLEAN
A=0 B=0 C=3 D=0
