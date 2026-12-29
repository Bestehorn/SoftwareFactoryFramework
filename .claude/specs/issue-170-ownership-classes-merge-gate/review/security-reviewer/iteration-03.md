# Security review — iteration 03 (delta) — issue-170-ownership-classes-merge-gate

## Closure of earlier findings (this lane)

| ID | Status | Evidence |
|---|---|---|
| it01 B1 | CLOSED, strengthened | D4 now recognises the dispatcher "through `structured.LAUNCHER` and `structured.DISPATCHER_PATHS`, the engine's pinned copies", and `test_dispatcher_recognition_is_the_hooks_one` pins them to `hooks.LAUNCHER` / `hooks.DISPATCHER_PATHS`. Those are the operands of `src/hooks/hooks.py` `_is_dispatcher_entry` (`LAUNCHER in args or any(path in text for path in DISPATCHER_PATHS)`). So the engine copy cannot drift back to a loose `hooks.py` match. |
| it01 B2 | CLOSED | Unchanged text. Not contradicted by the delta. |
| it01 C3 | OPEN (C, not re-raised) | Not applied. Does not gate. |
| it02 N-C1 | OPEN (C, not applied per brief) | Not re-raised. The D12 change does not contradict it: the git call still runs only for the reftable stub. |
| it02 N-C2 | OPEN (C, not applied per brief) | Not re-raised. The delta leaves AC-4.2's byte-for-byte rule and Security Considerations "Permission entries" unchanged. |

## Delta questions

- **D12, injection.** The call is `lib._git_bytes(args=["symbolic-ref", "--quiet", "HEAD"], cwd=root)`. In
  `src/hooks/hooklib.py`, `_git_bytes` runs `subprocess.run(args=[GIT_EXECUTABLE, *args], cwd=str(cwd), ...)` with no
  shell and `check=False`. Every argv element is a literal. The only project-derived value, `root`, is passed as the
  working directory and is never parsed as an option. This is the same exposure iteration 02 passed for the gate's own
  `subprocess.run`, and dropping `--short` removes no guard. No injection is introduced.
- **D12, fail-open.** `_git_bytes` raises `GitCallError` for `OSError` and `subprocess.SubprocessError`. That class
  includes `TimeoutExpired`, and the default bound is `GIT_TIMEOUT_SECONDS = 10.0`, under the 60 s PreToolUse
  registration timeout in `hooks.py` `REGISTRATION_TIMEOUTS`. D12 allows on any status other than 0 or 1, and on
  `GitCallError`. Suppose the gate lets the exception, or a decode error on stdout, propagate. `hooks.dispatch` then
  catches it for `pre-tool-use` and writes "skipped after an internal error" (the `except Exception` branch, which
  only `stop` turns into a block). So every unreadable outcome allows the call. The only refusing outcomes are status
  1 (a detached HEAD, as AC-8.3 requires) and status 0 with a refname outside `refs/heads/`. Both refuse only a
  `managed` or unclassed `files` key, in the direction AC-8.3 asks for. The fail-open policy is kept.
- **D12, path and logging.** No new path is read. `root` is the directory the file-system walk found, and git
  resolves its `.git` itself, as before. A propagated `GitCallError` reaches `lib.decision_log` as its message, which
  holds the fixed argv and the OS error. It contains no credential or project content.
- **Rollback restatement, revert route.** "reverting its merge, which restores the lock and the engine of the state
  before it" is safe. A revert restores every file the update changed, including the structured files. So a removed
  `deny` rule or `credentials/*` line comes back exactly as it was.
- **Rollback restatement, squash route.** This route goes to #171's `apply --release <previous> --rollback`. With a
  target that has no `structured` member, D4 "Paths judged" removes every recorded framework entry ("A path only the
  lock records has no target entries, so its own entries are removed"). AC-4.1 requires that removal ("remove an entry
  only when the lock records it as the framework's own and the target release does not carry it"), and the
  acceptance criteria are frozen. The #171 Residual records it and routes it with #171. The removals show in `plan`,
  which names each path `merge`, and in the rollback PR's diff (Security Considerations "Permission entries"). That
  makes the route documented and visible, not a defect of this change. What the Residual does not name is that the
  removed entries are security controls: see N3-C1.

## New findings

### N3-C1 — The #171 Residual does not name the security controls a rollback across this release removes
Severity: C
Location: design.md § Residuals, first bullet (#171); § Operability "Rollback"
Defect: The Residual says #171's route "removes every entry the lock records as the framework's own". By D3 these
  entries include:
  - the Part 5.1 `deny` rules, among them `Read(./credentials/**)` (`prompts/setup-claude.txt` Part 5.1);
  - the PART 3 `.gitignore` lines `credentials/*`, `!credentials/*.template` and `!credentials/README.md`;
  - the dispatcher hook groups.

  After such a rollback, the agent may read `credentials/`, a PAT file is no longer ignored, and no gate runs,
  `framework-paths` included. The Residual's routing to #171 does not carry that weight.
Proposed-edit: append to the #171 Residual: "These include the `Read(./credentials/**)` deny rule, the
  `credentials/*` lines of `.gitignore` and the dispatcher hook groups, so after such a rollback no gate runs and
  `credentials/` is neither denied nor ignored."

### N3-C2 — The stubbed reftable test does not pin the fixed argument list or the worktree it runs in
Severity: C
Location: design.md § Testing Strategy, `test_reftable_head_is_asked_of_git`
Defect: The test replaces `lib._git_bytes` and checks only how its result is read. Security Considerations' "The
  gate's one git call (reftable only) takes fixed arguments" and AC-8.2's "the branch is the one that worktree's HEAD
  names" are therefore untested on this path. An implementation that put a project-derived value into `args`, or ran
  the call in `ctx.project_dir`, would pass.
Proposed-edit: in `test_reftable_head_is_asked_of_git`, after "a `HEAD` stub with `lib._git_bytes` replaced", insert
  "that records each call and asserts `args=["symbolic-ref", "--quiet", "HEAD"]` and `cwd` the containing worktree's
  root".

CLEAN
Verdict: READY
A+B = 0
