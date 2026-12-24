# Requirements — issue #93: one framework-update issue per release across machines

Tier: M (DL-001). Design and decisions: `docs/reports/framework-self-update-coordination-2026-12-20.md` sections 2.3,
3 ("The hold"), 5, 6, 7 and 9 (answers 2, 3 and 6); the call contract of the check, `docs/framework-update-check.md`
("Writers"). Design: `design.md`. Decisions: `decisions/decision-log.md`.

## User Prompts

The run that took this issue started from the operator's message (verbatim, `prompts.md`):

> /auto-work

The issue's prompt (verbatim, from #93):

> Use the issue intake agent to file the issues for the update mechanism

The issue's ask (verbatim):

> When a machine's check reports "available `<tag>`", N machines sharing only a forge must end with ONE open issue
> `Framework update to <tag>` and ONE worker holding the branch `framework-update-<tag>`. Every step is a
> deterministic script step, on GitHub and GitLab alike.

## Overview

The check of #90 records "available `<tag>`" and exits 10, and leaves the update steps to #93. This change adds them
as one script, `scripts/framework_update_issue.py` (product: `src/payload/scripts/framework_update_issue.py`), with
four steps: `file` (look, create, reconcile, retarget, skip), `take` (the hold, the claim, the conditional push, the
takeover), `hold-check` (before a merge) and `labels`. It reaches the forge only through the project's wrapper and
git, writes the result-file records the check leaves to it, and behaves the same on GitHub and GitLab. The filing gate
accepts `Origin: framework-release`; both wrappers gain the verbs the steps need; the callers of the check run `file`
on exit 10; the orchestrator's `SELECT` takes the update issue first.

## Glossary

- **Release tag**: `vYYYY.MM.DD` or `vYYYY.MM.DD.N`, ordered by `framework_update_check.release_tag_key`.
- **Update issue**: an issue labelled `framework-update` whose title is exactly `Framework update to <tag>`, `<tag>` a
  release tag; its tag is the one in its title. An issue whose title does not match is no update issue.
- **The list**: the forge's issue list endpoint, read through the wrapper; never its search.
- **Trunk**: `refs/remotes/<delivery.remote>/<delivery.trunk>` after the step's own fetch. Its installed tag is the
  greater release tag of its `.claude/FRAMEWORK_COMMIT` and `.kiro/FRAMEWORK_COMMIT`, the rule `installed_tag` applies
  to a working tree.
- **Releases crossed**: the framework's release tags newer than the trunk's installed tag, up to and including
  `<tag>`.
- **Result file, record**: the check's `framework-update.json` in the clone's shared git directory, and the records the
  update steps write in it: `in-progress` (tag, issue, `waiting_for_approval`) and `held` with reason `skipped` or
  `hold`.
- **Live claim**: a claim the forge's claim check reports (`claim-check`, `issue claim-check`); it exits 3 for an open
  issue that has none.
- **The labels**: `framework-update` marks the update issue; `framework-update-hold`, on any open issue, stops updates
  on every machine; `framework-update-awaiting-approval` marks an update issue that waits for the operator's approval
  in `ask` mode (DL-005).
- **Update PR**: a pull request (GitHub) or merge request (GitLab) whose head branch is `framework-update-<tag>`.

## Requirements

### Requirement 1 — look and create (issue AC-1)

- AC-1.1 WHEN `python scripts/framework_update_check.py` exits 10 in one of its callers — the Remote Sync step 1c of
  both orchestrators, step 2 of both `/continue-work` texts, step 3 of both `/close-session` texts — the caller SHALL
  run `python scripts/framework_update_issue.py file` once from the project root and SHALL continue whatever it exits.
- AC-1.2 WHEN `file` runs, it SHALL take `<tag>` from the result file's `available` record; with any other record, or
  none, it SHALL change nothing and exit 0.
- AC-1.3 IF the trunk's installed tag is `<tag>` or newer, THEN `file` SHALL make no forge call, write no record and
  exit with its landed status.
- AC-1.4 WHEN the list shows an open update issue whose tag is `<tag>` or newer, `file` SHALL record `in-progress`
  with the lowest-numbered such issue and that issue's tag, and stop.
- AC-1.5 WHEN the list shows no open update issue and AC-5.4 does not apply, `file` SHALL create the issue
  `Framework update to <tag>`, labelled `framework-update`, whose body holds the tag message of every release crossed
  and the lines `Origin: framework-release`, `Subject: process` and
  `Filing-rationale: HUMAN-REQUEST — update.mode <mode> files one issue per framework release`, `<mode>` the trunk's.
- AC-1.6 The filing gate SHALL allow a create call whose body carries `Origin: framework-release` with the `Subject:`
  and `Filing-rationale:` lines; the filing rule and the issue-draft template SHALL name the value as the update
  steps' own.
- AC-1.7 WHEN `file` is about to create an update issue, it SHALL first create each of the labels the forge lacks; an
  existing label SHALL count as created.

### Requirement 2 — reconcile (issue AC-2)

- AC-2.1 WHEN the list read after the create shows more than one open update issue for `<tag>`, the lowest number
  SHALL stay open, and `file` SHALL close the issue it created when its number is not the lowest, with a comment
  naming the lowest, and record the lowest.
- AC-2.2 `file` SHALL know its own issue by the number its create call returned (DL-002), and SHALL close no issue it
  did not create.

### Requirement 3 — take (issue AC-3)

- AC-3.1 WHEN a worker runs `take <N> --run-id <run id>` for the open update issue N of tag `<tag>`, the script SHALL
  claim N with the forge's claim verb and then push the trunk's tip to `framework-update-<tag>` with
  `git push --force-with-lease=refs/heads/framework-update-<tag>:`, the condition "must not exist".
- AC-3.2 IF the claim check shows a live claim on N, or the claim verb refuses, THEN `take` SHALL push nothing and exit
  not-taken, and the worker SHALL return to other work.
- AC-3.3 IF a push of `take` is refused, THEN `take` SHALL release its claim and exit not-taken, and the worker SHALL
  return to other work.
- AC-3.4 IF `framework-update-<tag>` already exists when `take` reads it and N showed no live claim before the claim,
  THEN `take` SHALL take the branch over by a push leased on the tip it read
  (`--force-with-lease=refs/heads/framework-update-<tag>:<tip>`), of the trunk's tip when the read tip is its ancestor
  and of the read tip otherwise (DL-015), instead of AC-3.1's push; it SHALL never push without a lease.
- AC-3.5 WHEN a push of `take` is accepted, the script SHALL record `in-progress` with N, `<tag>` and
  `waiting_for_approval: false`, and exit 0; the worker SHALL keep the claim and the branch (DL-006).
- AC-3.6 IF N carries `framework-update-awaiting-approval`, or `update.mode` at the trunk is `off`, or N is not an open
  update issue, or the list shows a lower-numbered open update issue of N's tag, THEN `take` SHALL claim nothing and
  push nothing.

### Requirement 4 — the hold (issue AC-4)

- AC-4.1 WHILE the list shows an open issue labelled `framework-update-hold`, `take` SHALL neither claim nor push,
  SHALL record `held` with reason `hold`, and SHALL exit held; it SHALL read the hold immediately before the claim.
- AC-4.2 WHILE such an issue is open, `hold-check` SHALL exit held, and 0 when none is; the merge of
  `prompts/update.txt` SHALL run `hold-check` immediately before it and SHALL merge only when it exits 0 or with the
  off status.

### Requirement 5 — at most one open update issue (issue AC-5)

- AC-5.1 WHEN a worker selects its next issue and the lowest-numbered open update issue of a tag has no live claim and
  no `framework-update-awaiting-approval` label, the orchestrator (Claude and Kiro) SHALL select it before every other
  issue and take it with `take` instead of the claim verb, and SHALL claim no update issue with the claim verb;
  selecting SHALL interrupt no work in flight.
- AC-5.2 WHEN the list shows open update issues of older tags only, and no update PR is open for the lowest-numbered
  one's branch `framework-update-<older tag>`, `file` SHALL retitle that issue to `Framework update to <tag>`, replace
  its body with the body AC-1.5 gives `<tag>`, and record it with `<tag>`.
- AC-5.3 WHEN such an update PR is open, `file` SHALL change nothing on the forge and SHALL record `in-progress` with
  that issue and its older tag.
- AC-5.4 WHEN the list shows no open update issue and a closed update issue for `<tag>`, while the trunk does not carry
  `<tag>` (AC-1.3), `file` SHALL create nothing and SHALL record `held` with reason `skipped` (DL-008).

### Requirement 6 — the update mode (DL-005)

- AC-6.1 WHEN `update.mode` at the trunk is `ask`, `file` SHALL label the issue it creates or retargets
  `framework-update-awaiting-approval` and record `waiting_for_approval: true`; in `auto` it SHALL add no such label and
  record whether the issue carries the label after the write.
- AC-6.2 WHEN `file` records an issue it found or waits on, `waiting_for_approval` SHALL be whether that issue carries
  `framework-update-awaiting-approval`.
- AC-6.3 WHEN `update.mode` at the trunk is `off`, `file`, `take` and `hold-check` SHALL make no forge call, write no
  record and exit with the off status.

### Requirement 7 — the wrapper verbs (issue work items)

- AC-7.1 The GitHub wrapper SHALL offer `issue list` with `--state open|closed|all` (default `open`) and `--labels`,
  printing one JSON list of the issues of every page, pull requests left out.
- AC-7.2 The GitHub wrapper SHALL offer `list-prs --head <branch>` with `--state open|closed|all` (default `open`),
  printing one JSON list of every page's pull requests whose head is `<branch>` of the origin's owner; the GitLab
  wrapper SHALL offer `mr list --source-branch <branch>` with `--state opened|closed|locked|merged|all` (default
  `opened`), printing one JSON list of every page.
- AC-7.3 The GitHub wrapper SHALL offer `label create --name <name> --color <colour> [--description <text>]`; on both
  forges `label create` SHALL exit 0 and print the label when a label of that name exists afterwards, whether it
  created it or found it.

### Requirement 8 — records, lock and output

- AC-8.1 Every record a step writes SHALL replace the result file atomically while the step holds the lock file, in the
  check's record shapes (`IN_PROGRESS_MEMBERS`, `UPDATE_STEPS_HELD_MEMBERS`).
- AC-8.2 Each step that writes a record (`file`, `take`) SHALL make one non-blocking attempt on the lock file and, IF
  another holder has it, SHALL do nothing and exit busy; `hold-check` and `labels` SHALL take no lock.
- AC-8.3 Each step SHALL print one line on standard output naming its outcome and exit with that outcome's status;
  the script's docstring SHALL state every status.

### Requirement 9 — install, setup and docs (issue work items)

- AC-9.1 Both setup prompts SHALL copy the script with the check and, once a real token is pasted, run
  `python scripts/framework_update_issue.py labels`; their checklists and shipped-Python lists SHALL name the script,
  and their required-wrapper-subcommand lists SHALL name the verbs of Requirement 7.
- AC-9.2 `docs/framework-update-check.md` "Writers" SHALL name the script as the update steps, and
  `docs/forLLMConsumption.md` SHALL name the script.

### Requirement 10 — the end-to-end proof

- AC-10.1 A forge-facing check on each forge, in an ephemeral `sff-test-*` repository, SHALL run two machines' `file`
  together and then their `take` together, and SHALL pass only when exactly one open update issue for the tag remains,
  both result files name it, and exactly one `take` holds the claim and the branch; CI's `forge` and `forge-gitlab`
  jobs SHALL run it.
- AC-10.2 The same suites SHALL show, on each forge, that a create push of another commit onto an existing branch with
  the empty lease is refused, that an issue a create call returned is in a list of its label within a bounded re-list
  (DL-024), and that `label create` of an existing label exits 0.

## Unchanged behaviour

- UB-1 The filing gate SHALL CONTINUE TO refuse a create call lacking the provenance lines.
- UB-2 The filing gate SHALL CONTINUE TO accept the four other `Origin` values, and only the four `Filing-rationale`
  values it accepts today.
- UB-3 The check SHALL CONTINUE TO behave as #90 specifies — its command, exit statuses, output line, files and record
  shapes; its callers' texts change only by the `file` step after exit 10.
- UB-4 The claim verbs, the release verbs and the claim check SHALL CONTINUE TO behave as today on both forges, and
  `SELECT` SHALL CONTINUE TO rank every other issue as today.
- UB-5 Every existing wrapper verb SHALL CONTINUE TO take the arguments and print the output it does today
  (`list-issues` its lines), except that GitLab `label create` exits 0 for a label that exists; it SHALL CONTINUE TO
  create an absent label as today.
- UB-6 Filing through the issue-intake agent SHALL CONTINUE TO use the four other `Origin` values; only the update
  steps write `framework-release`.

## Out of scope

- The check that detects a release (#90).
- Everything after a successful `take` (#95): the update run that applies the release on `framework-update-<tag>`,
  its PR and its later pushes; the `/framework-update` command (hold, release, approve, skip); the ask-mode question
  body and the approve and skip flow; marking a failed update; naming the branch of `prompts/update.txt` by tag.
- A checkout that has not followed its trunk (#92).
- The fleet keeper's tick, which the check's docstring names as a caller.

## Residuals

Listed in `design.md`, section Residuals.
