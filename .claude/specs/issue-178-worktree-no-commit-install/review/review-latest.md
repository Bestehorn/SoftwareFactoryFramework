# Review — design iteration 01 (consolidated)

Design at 070620f. Lanes: spec-review NOT-READY (0 A, 3 B); test-architect NOT-READY (1 A, 2 B); standards,
best-practice, security, devops READY (0 A, 0 B). After merging duplicates: 1 A, 4 B. Verdict: NOT-READY.

## A and B (apply every one)

- **A1** = test-architect A1 = spec-review B2. P-7.1/T3 demands `git worktree remove` in two teardown passages that
  do not hold it (`## HAND_OFF` step 4, the `/work-issue` escalation bullet) while D7 adds no command. Apply
  test-architect A1's proposed edit (it also pins that no teardown names `worktree-install`, and the P-8.1 wording).
- **B1** = test-architect B1. The rework worktree sentences (`work-issue.md` Step 8, `## MERGE_CLEANUP` step 4) have
  no oracle. Apply its proposed edit: P-1.1 gains the two rework sentences; § Testing Strategy "Text" cuts Step 8.
- **B2** = test-architect B2. P-4.2 does not pin the `get`-exits-non-zero trigger. Apply its proposed edit.
- **B3** = spec-review B1. AC-2.3 and AC-6.2 as written contradict the design (only untracked files are carried;
  `scripts/__pycache__/` is written in the main checkout). Restate AC-2.3 and AC-6.2 as its proposed edit says and
  delete design Deviations flagged 1 and 2. This narrows two criteria to what the design builds; it adds none.
- **B4** = spec-review B3. E3's `git status` rewrites the worktree's index, which lies outside the worktree, before
  the AC-6.2 comparison. Move the comparison directly after the step, before any other git call.

## C and D (apply in the same pass; restate or remove only)

- spec-review C1 = test-architect C1: restate P-1.1's ordering (test-architect C1's wording, which also names the
  `committed`/`not-installed` branch and the companion case).
- spec-review C2: in `## PREPARE` step 2 put the step directly after the `git worktree add` sentence, before
  "Resolve and record".
- standards C1 (chosen over spec-review C3, which would keep companion classes leaving the verb): `_read_bytes` takes
  the `command` keyword; `worktree_request` and `worktree_plan` collect every reader error into the one
  `WorktreeRefusalError`.
- standards C2 (EXIT CODES gains the failed write or read-back), D1 (`_runtime_roots(clone=clone)`), D2 (constants
  built from `CLAUDE_DIR_NAME`, `SCRATCH_DIR_NAME`, `framework_settings.WINDOWS_OS_NAME`).
- spec-review D1: the two cross-references.
- best-practice C1 = devops C1: quote gitignore(5) PATTERN FORMAT in D6 instead of calling it unquoted.
- best-practice C2 (serialization: parsed objects compared, line ends irrelevant), C3 (the read-through condition),
  C4 (carried files written owner-only; the mode is not copied).
- security C1: R5 and R8 require each resolved path to equal its plain path (no `..` part, no link), in
  `worktree_plan`; `companion bind` unchanged.
- security C2: R8 checks every destination is ignored in the worktree with `git check-ignore`, reusing the call
  `ignore_problems` makes.
- test-architect C2 (T7 asserts the file exists and defines its rows), C3 (E7 records the worktree's porcelain status
  before the plain removal), C4 (U7's clone holds each UB-3 record), C5 (U6 also fails a read-back and judges files
  and directories), C6 (E6 on Windows launches the worktree's own settings file), C7 (U5's R5 example uses
  `make_directory_link`).

## Residuals (add to design `## Residuals`, each routed to a findings-ledger row)

- security C3: Part 5.1's relative `Read(./credentials/**)` deny rules protect the worktree's own `credentials/` in a
  session started in the worktree (not a regression; AC-2.5 copies permissions verbatim).
- best-practice residual: a branch that tracks its own `.claude/agents`, `.claude/commands` or `.claude/skills` loads
  only that copy in a session started in the worktree.
- devops C2: the promotion that first carries this change maps `src/payload/test/test_install_mode*.py` into `test/`;
  naming them under `not_installed` is a promotion step.
- devops C3: a refusal caused by the main checkout or the trunk recurs for every issue the orchestrator selects next.

## Next

The author applies all of the above in one pass (restating or removing; no criterion, property or mechanism added
beyond the restated refusal conditions of security C1/C2, which serve AC-6.3 and AC-2.2). Iteration 02 is a delta
review by all six lanes over the diff.
