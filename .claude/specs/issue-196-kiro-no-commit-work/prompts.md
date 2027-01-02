# Prompts — issue #196

The conversation that drives this spec, in order.

## 2027-01-01 — operator

> /auto-work

## 2027-01-01 — orchestrator

The backlog run selected #196 once its dependencies K1 (#194), N6 (#178), N7 (#172) and N14 (#191) were closed, worked
it in `.claude/worktrees/issue-196`, and classified it tier M as the issue proposes (DL-001).

The issue's own ask (verbatim, from #196): "The Kiro twin of N6 (#178) and N7 (#172), stage 1. In the no-commit mode
`.kiro/` is untracked, so the per-issue worktree the Kiro orchestrator cuts off `origin/<main>` holds no install; it
must carry a working one, removed with the worktree. A Kiro work session on such a target writes nothing to the
target's tracker, keeps spec, ledger and lessons out of the pushed branch, and ends at "pull request open"; the
maintainers merge."

Two research bursts followed (`research/r1-kiro-worktree-carry.md`, `research/r2-kiro-texts-and-twin.md`). The facts
no source settles were decided from precedent (DL-002, DL-003), and `requirements.md` was written from the issue's
draft criteria and work items (DL-004 to DL-007).

The design was dispatched to `spec-author` against the frozen requirements, and `design.md` was written from them, the
two research bursts and the product files it changes (DL-008 to DL-015).

Design review iteration 01 came back NOT-READY. Its findings were applied in one pass by restating text:
`requirements.md` AC-2.5's exception in AC-2.8, the no-commit `/goal` in AC-5.8 and UB-1, and AC-5.2's other exit and
AC-5.7's escalated row; `design.md` throughout (DL-016 to DL-019).

Design review iteration 02 (delta) came back NOT-READY. `design.md` was restated in one pass: the FIX row's batch
boundary awaits no run (DL-020), the keep rows' exception keeps the lock, and the KT phrase groups follow their
statements' order.

The design was approved at iteration 03 (DL-021); its two last non-material edits were applied, and `tasks.md` was
written in two waves, the step and then the texts (DL-022).
