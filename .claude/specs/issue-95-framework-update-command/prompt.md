# Issue #95: `/framework-update` and the update run, ask or automatic

- Source: https://github.com/Bestehorn/SoftwareFactoryFramework/issues/95 (Origin: human-request; Subject: product;
  Tier M).
- Depends on #91 (framework settings), #90 (the daily update check) and #93 (one update issue per release and its
  branch lock, PR #155, merge 8d26376); all closed.
- Design and decisions: `docs/reports/framework-self-update-coordination-2026-12-20.md`, sections 3, 5, 6, 7 and 9
  (answers 1, 3 and 5, and the follow-up).

## Ask (verbatim from the issue)

Add a `/framework-update` command (Claude, and the Kiro equivalent) with `status`, `mode auto|ask|off`, `approve`,
`skip`, `hold`, `release`, and the run that applies an update. In `ask` mode the update issue asks the operator; in
`auto` mode it is ordinary backlog at once. The run that applies it ends in a PR.

> Use the issue intake agent to file the issues for the update mechanism

Out of scope (from the issue): detection; issue creation and the branch lock; the fast-forward on other machines
(siblings); release signing and the installer engine (undecided).
E2E (from the issue): an automated check is owed, in an ephemeral `sff-test-*` repository: ask → approve → PR.

## Draft acceptance criteria (from the issue)

- AC-1 WHILE `update.mode` is `ask`, the update issue SHALL carry a waiting-for-approval label and a body that is the
  question in at most five lines (what the release changes; approve, skip this release, or switch to automatic), and
  no session SHALL ask it. WHILE the mode is `auto`, the issue SHALL be ordinary backlog at once.
- AC-2 WHEN the operator runs `approve` or `skip` in any session on any machine, that session SHALL write the answer
  onto the issue and remove the waiting label; an approved issue is ordinary backlog.
- AC-3 `mode` SHALL call the settings accessor's `set` and open the settings PR, taking effect when it merges. `hold`
  and `release` SHALL set and remove the `framework-update-hold` label, taking effect at once. `status` SHALL name the
  mode and the hold.
- AC-4 The worker holding the claimed update issue SHALL apply the update in its own worktree on
  `framework-update-<tag>` and end in a PR through the project's CI and, where configured, the merge steward. Before
  claiming and before merging it SHALL re-read `update.mode` from the fetched trunk and check the hold. The detecting
  worker SHALL only file the issue and continue; the run is never its sub-session or background subagent.
- AC-5 A red update PR SHALL be fixed like any red PR. IF the update cannot be finished, THEN the run SHALL release
  the claim and mark the issue as needing the operator, and no machine SHALL retry the same tag on its own.

## Unchanged behaviour (from the issue)

- UB-1 `prompts/update.txt` run by hand SHALL CONTINUE TO work, including in mode `off`.
- UB-2 Running work SHALL CONTINUE TO be uninterrupted by an update.

## Work items (the issue's checklist)

- `clients/claude/commands/framework-update.md` with the six subcommands.
- The Kiro counterpart and its README row.
- Ask mode: the label, the question body, `approve` / `skip`.
- `mode` through the accessor and the settings PR; `hold` / `release` / `status`.
- The update run: the branch by tag, the mode and the hold re-read before the claim and the merge.
- The failure path: release the claim, no retry.
- The end-to-end check, run by the pipeline.
- A paths gate shipped in `src/hooks/` that keeps issue work out of framework files outside a `framework-update-*`
  branch.
- Approval accepted by a comment from the operator's account where the project has a separate fleet account.

## Open questions (from the issue)

1. Which gate keeps issue work out of framework files in an installed project? Put to the operator at CLASSIFY
   (`qa_log.md` Q-001).
2. What does `skip` leave behind so the next check does not re-file the tag? Settled from the design and #93
   (decision log).
3. What are the waiting-for-approval and needs-operator labels called? Settled from #93 and by naming (decision log).
