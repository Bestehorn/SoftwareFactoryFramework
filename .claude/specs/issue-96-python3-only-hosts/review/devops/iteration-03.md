# Design review — devops lane — iteration 03 — issue #96 (delta)

## Iteration-02 findings

- B1: RESOLVED. D7 now runs `registration --local` at update.txt step 9, in the main checkout after the fast-forward,
  never in the update worktree. The step-8 checks are still not reconciled with that placement (new B1).
- C1: RESOLVED on the fast-forward path: step 9 starts the new `hooks.py`. Where step 9 does not fast-forward, the
  previous `hooks.py` still answers `registration --local` (new B2).

## Delta checked

- CI: CLEAN. `test_hook_interpreter.py` lives in `src/hooks/tests`, which is in pyproject `testpaths`. The `verify`
  job's `tests` leg (ubuntu-latest) collects it through `run_checks.py --group tests`, so no workflow edit is needed.
  `local_settings_file` builds on `_git_common_dir_noexec`, which reads `.git`, `gitdir:` and `commondir` without
  starting a process, so the restricted PATH (no `git`) cannot break it.
- setup-claude.txt Part 6.2 and Part 12.2: CLEAN for a setup run in the project's own checkout.
- Observability: a failed write exits 2 naming the file (D3 step 4). The step-aside's silent exit 0 is the designed
  outcome (AC-2.3).

### B1 — Step 8 still requires `registration --check` to exit 0 in the worktree, and its remedy is the step-9 command
Severity: B
Location: design.md § D7 (`prompts/update.txt`, the item 8 sentence), § D5 (`--check` branch)
Defect: D7's item 8 sentence covers only the self-test's per-host line. Step 8 runs checks "in this worktree": item 8,
and the setup prompt's final checklist item 7, still require `registration --check` to exit 0. On a host without
`python`, D5's per-host half exits 1 whenever the record differs from the new release's block. At the first promotion
there is no record, so it always exits 1. The remedy it names is `registration --local`. Step 5 also applies
setup-claude.txt in the worktree, and that file's new Part 6.2 and Part 12.2 text says to run `registration --local`
right after the paste.
Material-because: AC-4.1 places the command in "the step that brings the main checkout forward", and the step-5 and
step-8 texts contradict that. It is also wrong-behaviour: on macOS or Linux, following the remedy in the worktree is
the iteration-02 B1 failure. The main checkout's sessions reload the new block while running the previous dispatcher,
and that dispatcher's `main` returns 2 for an event it does not know (`src/hooks/hooks.py` `main`).
Proposed-edit: in D7's update.txt bullet, replace "Item 8 ("Prove it.") adds that on a host without `python` the
self-test's per-host line judges the main checkout's record against the new release, and step 9 brings it current."
with "Item 8 ("Prove it.") adds that on a host without `python` the self-test's per-host line and the per-host half of
`registration --check`, there and in the setup prompt's checklist, judge the local settings file's record (on macOS
and Linux the main checkout's) against the new release. In this worktree that line's FAIL, and an exit 1 from the
per-host half alone, are expected. Their `registration --local` remedy, like the command of setup-claude.txt Part 6.2
and Part 12.2, waits for step 9, which brings the record current."

### B2 — update.txt's step 9 no longer says "on every machine" and skips the deferred fast-forward
Severity: B
Location: design.md § D7 (`prompts/update.txt`, step 9), § Test plan (AC-4.1..AC-4.3 row)
Defect: The iteration-02 D7 text said "on every machine" for both prompts. The rewritten update.txt bullet drops it.
`--local` now runs only after THIS machine's step-9 fast-forward. Two paths name no `--local`:
- every other machine, whose first fast-forward is done by hand ("Reaching the sessions already running");
- this checkout when it holds work, where step 9 records the fast-forward as the PR's single post-merge step.
At the first promotion, the previous `selftest` in an un-forwarded checkout passes by falling back to `python3`
(requirements § Overview). So the gap shows no red line.
Material-because: AC-4.1 requires update.txt to "tell the operator to run `registration --local` on every machine
before `selftest`". It is also wrong-behaviour: a python3-only machine reached by a hand or deferred fast-forward keeps
a missing or stale per-host record.
Proposed-edit: in D7, replace "Step 9 runs it in the main checkout after the fast-forward and before that step's
`selftest`, never in the update worktree:" with "Step 9 runs it in the main checkout after the fast-forward and before
that step's `selftest`. On every machine it runs after that machine's fast-forward, including the PR's single
post-merge step. It never runs in the update worktree:". In the Test plan's AC-4.1..AC-4.3 row, after "precedes that
part's `selftest`", add "and step 9 names `every machine`".

### C1 — The shared-record residual names only the check failure
Severity: C
Location: design.md § Residuals (the "every checkout of a clone shares one per-host record" line)
Defect: On macOS and Linux, step 9 writes the new block, and two things follow:
- Sessions in linked worktrees whose branch predates the release reload the block. This is the same "reload it at
  once" reason D7 gives for keeping the command out of the worktree. Those sessions start their own dispatcher (the
  launcher reads `CLAUDE_PROJECT_DIR`), and it returns 2 from `main`'s unknown-event branch for any event the release
  added. Releases do add events: 5a18930 added `stop-failure`.
- A worktree's `per_host_check` names `registration --local` as the remedy. Run in that worktree, it rewrites the
  record every checkout of the clone loads.
A guard against both (a per-host hook that exits 0 on an event its dispatcher lacks) would be a new mechanism, outside
the frozen scope.
Proposed-edit: in that residual, replace "; a worktree whose gates or release differ fails `per_host_check`." with ".
A worktree whose gates or release differ fails `per_host_check`, and its `registration --local` remedy, run there,
rewrites the record for every checkout. A checkout whose dispatcher lacks an event the record holds exits 2 on it
(`main`'s unknown-event branch), and so does one rolled back to such a release."

Verdict: NOT-READY (0 A, 2 B)
NOT-CLEAN (0 A, 2 B)
