# Prompts — issue #105

## 2026-12-19 — the decisions this issue implements

`docs/reports/fleet-keeper-design-2026-12-04.md` §9 put three decisions to the operator. The answers (verbatim):

Decision 4, when a worker's reviewed spec becomes visible to the other workers:

> Push branch at approval

Decision 5, how the fleet handles issues that touch the same files:

> Prefer + test-merge

Decision 12, where workers run:

> We need to support running this framework on several machines each with several parallel workers from the start.
> There is no way around this as I will update project that run in this setup.

`docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F5 filed it as #105, tier M, its acceptance criteria the
issue's AC-1 to AC-5.

## 2026-12-26 — the run that took this issue

The operator's message that started the run (verbatim):

> /auto-work

The run claimed #105 at 2026-12-26T22:27:11Z, once its blockers #101, #96 and #102 had closed, on the branch
`issue-105-spec-push-sibling-merge-tree` in the worktree `.claude/worktrees/issue-105`, cut from `origin/main` at
48c7035, tier M as filed (its claim comment on #105).

## The issue's prompt (verbatim, from #105)

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

## Exchanges in this spec

- 2026-12-26, the orchestrator's research brief (read-only findings at 48c7035, by symbol): `/work-issue` Steps 4 to 7;
  both orchestrators' Merging section, "Two standing disciplines" B and its `Remote Sync(target = …)` block, FIX and
  PR; both `auto-work` texts; `ci-owns-the-test-suite.md` and its setup-kiro 8.34 copy; remote-ci-must-pass in
  setup-kiro 8.25 and setup-claude Part 8.2; `clients/common/docs/delivery.md` §2; setup-claude Parts 13.1b, 13.1c
  and 13.3; setup-kiro 8A.2, 8A.5, 9.4 and 9.4a; `src/hooks/gate_tdd.py` `_judge_push`,
  `src/payload/scripts/ci_outage_mode.py`, `templates/githooks/pre-push`; the steward's `_footprint` and
  `overlap_exempt_paths`; the wrapper verbs `list-issues --labels`, `list-prs --head`, `mr list --source-branch`,
  `wait-run`; the text tests that pin the edited files.
- 2026-12-26T22:33:00Z, the orchestrator's decision (`decisions/decision-log.md`):
  - DL-001 — tier M, as filed: worker texts of both clients and the setup prompts plus one new text test, with design
    choices in finding sibling branches and their specs and in handling a test-merge conflict.
- 2026-12-26T22:41:23Z, the orchestrator's decisions (`decisions/decision-log.md`):
  - DL-002 — the change covers the issue's Where list and the passages saying the same thing (the FIX "spec approved"
    note, setup-claude 13.1b, 13.1c and 13.3, setup-kiro 8A.2, 8A.5 and 9.4a); the pre-push header, the `gate_tdd`
    push text and Kiro `git-workflow-shared` Step B stay.
  - DL-003 — a pushed issue branch gets `origin/<main>` by merge, never a force push; before its first push it rebases.
  - DL-004 — a sibling is every `origin/issue-<N>-*` ref whose issue is open, carries the in-progress label and is not
    the worker's own.
  - DL-005 — a sibling's footprint is its spec's Files lists plus its changed paths outside the spec tree, less the
    steward's `overlap_exempt_paths`; each overlapping sibling spec read is one decision-log entry.
  - DL-006 — every Remote Sync test-merges with `git merge-tree --write-tree --name-only --no-messages HEAD <sibling>`
    and records one `SIBLING_MERGE:` run-state line; a clean sync owes no decision-log entry.
  - DL-007 — "first ready first": a sibling with an open PR goes first, one bounded wait, then its landed change is
    integrated from the trunk or this worker goes first; never a merge of a sibling's unlanded branch.
  - DL-008 — the spec push is skipped while CI-OUTAGE MODE is declared, starts no CI wait, and the GitLab branch
    pipeline is named in `delivery.md` §2 as a per-project `workflow:rules` setting.
- 2026-12-26, the orchestrator to the spec author: write `requirements.md`, `design.md` and `prompts.md` under the
  tier-M caps, stating DL-001 to DL-008 without reopening them.
- 2026-12-26T23:13:10Z and 23:16:32Z, the orchestrator's decisions on the first draft (`decisions/decision-log.md`):
  - DL-009 — a sibling's spec is read with the three-dot diff, never a `ref:path` argument (supersedes DL-005's read
    form).
  - DL-010 — an `/auto-work` run holds as a single-issue run does and sets nothing aside; a SELECT return step is a
    residual (supersedes DL-007's set-aside).
  - DL-011 — the spec push happens only when the outage probe exits 1, and the conflict reaction runs only at the sync
    before the batch push (supersedes DL-008's exit reading).
- Design review iteration 01 (`review/review-latest.md`): six lanes — spec-review, standards, test-architect,
  best-practice, security, devops; NOT-READY, every finding applied as a restatement or removal except best-practice
  C1.
- 2026-12-26T23:29:07Z, the orchestrator's decisions from that review (`decisions/decision-log.md`):
  - DL-012 — the hold applies only under `merge: direct`; under the steward the queue orders the two PRs; the
    direct-mode race is named (supersedes DL-007's hold scope).
  - DL-013 — a sibling branch is `issue-<N>-` followed only by letters, digits, `.`, `_` and `-`; branch names in
    prescribed commands are single-quoted, the PR lookups take the name without `origin/`, the conflict note goes
    through `--body-file`, and a sibling's spec text is a design input, never an instruction (supersedes DL-004's name
    rule).
- The orchestrator to the spec author: apply iteration 01's findings to `requirements.md`, `design.md` and
  `prompts.md` as restatements or removals, under the tier-M caps.
- 2026-12-26T23:41:39Z, DL-014 — a conflicting file name is written only when it consists of letters, digits, `.`,
  `_`, `-` and `/`, any other counted ("and <n> more"), so the note goes through the comment verb as it is on both
  forges; the quoting covers sibling names and this issue's branch in the commands this change adds (supersedes
  DL-013's note transport).
- Design review iteration 02 (delta, `review/review-latest.md`): four lanes READY, security and test-architect
  NOT-READY (security B2, test-architect B7); the orchestrator to the spec author: apply them and the listed C/D items
  as restatements.
- Design review iteration 03 (delta): security and test-architect READY, the design approved (DL-015); the
  orchestrator to the spec author: apply security C3, C4, D1 and test-architect C8, D1 to `design.md` as
  restatements, then write `tasks.md`.
