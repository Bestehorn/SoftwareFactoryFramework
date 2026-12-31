# Review — design iteration 02 (delta, consolidated)

Delta 070620f..d045b4b. Every iteration-01 finding is CLOSED in every lane. Lanes: test-architect NOT-READY (0 A,
1 B); spec-review, standards, best-practice, security, devops READY (0 A, 0 B). Verdict: NOT-READY, A+B = 1.

## B (apply)

- **B1** = test-architect B3 = security C4. U5 tests none of the conditions DL-016 added: R5's `..` part and a link
  that stays inside the main checkout (into `credentials/` or `.claude/agent-state/`), and R8's destination that
  `git check-ignore` does not report as ignored (a tracked `.gitignore` negation). Apply test-architect B3's proposed
  edit: U5's example list covers each condition of R5 and R8. Test examples only; no requirement.

## C and D (apply in the same pass; restate or remove only)

- standards C3 = spec-review C1: R8 must not call `ignore_problems` as it stands (its three bind-only probe paths,
  its `companion bind:` prefix). Restate R8: the request-and-parse part of `ignore_problems` becomes a shared helper
  (standards' `_unignored`) that `ignore_problems` and R8 both call, R8 over the planned destinations only, each
  reason line starting `worktree-install:`.
- standards D3 = spec-review D1: the Inputs line cites DL-001 to DL-019.
- security D1: Behaviour step 2 reads the sources before R5 judges them while R5 says a refused source is never
  read; restate so the two agree (a refused source's bytes are never placed).
- best-practice D: D5 "written owner-only" becomes "written owner-only on POSIX".

## Next

The author applies these in one pass; iteration 03 is a delta review by all six lanes over that diff (cap 4).
