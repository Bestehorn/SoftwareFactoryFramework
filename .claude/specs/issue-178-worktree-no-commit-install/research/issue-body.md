Origin: human-request
Subject: product
Filing-rationale: HUMAN-REQUEST — child N6 of #166, split at the operator's request on 2026-12-27
Tier: M — a step in two worktree flows plus its teardown, with a design choice (copy or link)
Parent: #166
Plan-key: N6

## Ask

In the no-commit mode the framework files are untracked. A linked worktree is a fresh checkout, so the per-issue worktree the framework creates off `origin/<main>` holds no `.claude/hooks`, `.claude/rules`, `scripts/` or local settings file. In that mode a worktree the framework creates must carry a working install, placed by a copy or link step after `git worktree add` and removed with the worktree. Claude Code only (Kiro is undecided on #166).

> Split 166 into child issues using the issue intake agent

## Where

- `clients/claude/commands/work-issue.md` — "Step 3: Worktree off freshly-fetched `origin/<main>`", the close-out
- `clients/claude/agents/issue-work-orchestrator.md` — `## PREPARE`, `## MERGE_CLEANUP`
- `prompts/setup-claude.txt` — the per-issue worktree paragraphs
- `src/hooks/hooks.py` — `LAUNCHER`, `installed_project_dir`
- `src/hooks/hooklib.py` — `local_settings_file`

## Constraints to record, not to solve (report sections 4.1, 4.4)

- Claude Code refuses to create a worktree when `.claude` or `.claude/worktrees` is a symlink.
- Claude Code reads untracked `.claude/agents`, `.claude/commands` and `.claude/skills` through from the main checkout; `CLAUDE.md` and `.claude/rules/` load from the worktree.
- On Windows the local settings file stays with the worktree; on macOS and Linux a worktree reads the main checkout's.

## The code against the report of 2026-12-19

- `LAUNCHER` exits 0 when `.claude/hooks/hooks.py` is absent: the gates of a worktree without the install are inert, not blocking.
- `hooklib.local_settings_file` already encodes the Windows difference (#96); the report states it as an inference.

## Acceptance criteria (draft)

- AC-1 WHILE the no-commit mode is active, WHEN the framework creates a per-issue worktree, the framework SHALL place a working install in it before any other command runs there.
- AC-2 WHEN that step has run, `python .claude/hooks/hooks.py selftest` run in the worktree SHALL pass and `git -C <worktree> status --porcelain` SHALL print nothing.
- AC-3 WHEN the framework removes the worktree, the carried install SHALL be gone with it and the main checkout's install SHALL be unchanged.
- AC-4 IF the step fails, THEN the framework SHALL not work in that worktree and SHALL name the failing path.
- AC-5 An automated end-to-end check, run by CI, SHALL build a temporary repository with a hidden install, create a worktree through the step, run the launcher in it and remove it.

## Unchanged behaviour (draft)

- UB-1 WHILE the committed install is in use, worktree creation and removal SHALL CONTINUE TO run as today, with no added step.
- UB-2 `LAUNCHER` SHALL CONTINUE TO exit 0 when the dispatcher is absent.

## Work items

- [ ] Decide what the worktree carries, by copy or by link, within the constraints
- [ ] Add the step after `git worktree add` in `work-issue.md` and PREPARE, conditional on the mode
- [ ] Remove the carried install in both teardown paths and in `close-session.md`
- [ ] Describe the step in `prompts/setup-claude.txt`
- [ ] Tests for the step, the end-to-end check of AC-5, docs

Depends on: N1 (Install question and the no-commit install path in the Claude setup prompt), N2 (Hook registration and selftest from the local settings file).

## Open questions

- Which paths must a worktree carry, given that the session runs its commands as `git -C <worktree>` or `cd <worktree>`?
- Is an untracked `.worktreeinclude` honoured, and for a plain `git worktree add`?
- Do the worktrees of `framework-update.md` and `framework_update_issue.py` belong here, or to N8 (Update a no-commit install)?

## Source

- `docs/reports/no-commit-install-research-2026-12-19.md`, sections 3.4 (blocker 3), 4.4, 7 (item 7)
