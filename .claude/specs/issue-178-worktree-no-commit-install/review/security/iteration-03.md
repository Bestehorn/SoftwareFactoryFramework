# Security review — issue #178 design, iteration 03 (delta d045b4b..7aa746d)

## Iteration-02 findings

- C4 — CLOSED. U5 now has one example per condition of R5: the exclude line `/scripts/../credentials` over a
  `credentials/` file (the `..` clause), a directory link inside `.claude/rules/` to the main checkout's `credentials/`
  (the in-checkout link clause), and a directory link inside `.claude/hooks/` pointing out of the main checkout (the
  `escaped` case), each made with `make_directory_link`. `.claude/rules/` is a carried root (`RULES_RELATIVE`, D3) just
  as `.claude/hooks/` is, so the second example exercises the same clause my proposed edit named. U5's R8 list adds the
  tracked-negation example (a hidden `scripts/` file entry re-included by a `!` line of a tracked `.gitignore`), which
  tests the refusal C2 closed. Per gitignore(5) a `.gitignore` in the tree outranks `$GIT_DIR/info/exclude`, and a
  file entry leaves its parent `scripts/` not excluded, so the negation takes effect and the example can be built
  (DL-021).
- D1 — CLOSED. Behaviour step 2 now "judges each source (R4 to R6), reads the bytes of each source it keeps into
  memory (`_read_bytes`; the Windows settings file then judged by R9), and judges each destination under the worktree
  (R7, R8)", which agrees with R5's "named and never read". DL-022 puts R9 after the read instead of among the
  destination checks I proposed. That is right: R9 judges the settings file's content, so it needs the bytes. The
  settings file is a carried source (D3, D4), so R5 and R6 judge it before it is read.

## Checks the dispatch asked for

- `_unignored` over the planned destinations refuses a tracked negation. It is the request and parse of
  `ignore_problems` (`src/payload/scripts/install_mode.py`), moved into a helper. The request is
  `CHECK_IGNORE = ("check-ignore", "--stdin", "-z")`, with no `--verbose` and no `--no-index`. The parse is
  `relative not in ignored` over the NUL-split output. Per git-check-ignore(1), a path is printed only when an exclude
  pattern excludes it, and a tracked path is never printed. So a destination that a tracked `.gitignore` negation
  re-includes, or that the worktree tracks, is returned and R8 refuses it.
- No option injection. The paths reach git NUL-separated on standard input, so none can be read as an option. The
  worktree is the value of `-C` in `run_git`'s fixed argv, with no shell. `command` appears only in message text.
- The helper fails closed. A failed or timed-out run raises an `InstallModeError`, and `worktree_plan` collects it
  with `_collected` (which catches `InstallModeError`), so it becomes a refusal reason. D5 plans nothing while any
  reason stands. If git printed a path in a form other than the one it was given, the path would count as not ignored
  and be refused, never passed.
- Dropping `IGNORE_PROBES` for R8 removes no control this step needs. The probes are `credentials/`, the machine
  settings file and `.claude/agent-state/`. The step writes nothing to `credentials/` or `.claude/agent-state/` (D3,
  AC-6.3, AC-6.4). On Windows the settings file is a planned destination, so `_unignored` judges it anyway.
- The re-ordered step 2 never places a refused source's bytes. R4 to R6 run before `_read_bytes`, so a refused source
  is never read. D5 returns a `WorktreePlan` only when no reason R4 to R9 was found, so nothing refused is written.

## New findings

None.

The rest of the delta adds no risk:
- D5's "owner-only on POSIX" narrows a claim to what `mkstemp` gives and changes no write.
- The Data and records table rows are split with the same paths and the same "never" cells (UB-3).
- The end-to-end paragraph is re-wrapped with no change to its words.
- The Inputs range and the Residuals wording cross no trust boundary.

Judging a source before reading it leaves a window in which a link swapped into a carried path is followed by
`_read_bytes`. The old read-then-judge order had the same window. Only a process of the same user that can already
write the main checkout can do this, and that process can already read the target, so it is not a finding.

Verdict: READY — CLEAN (0 A, 0 B)
