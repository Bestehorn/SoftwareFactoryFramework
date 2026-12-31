# Spec review — iteration 02 (combined lens, tier M, delta 070620f..d045b4b)

## Iteration-01 findings

- **B1 — CLOSED.** AC-2.3 now reads "each file of the hidden install under `.claude/hooks/` and `.claude/rules/` (a
  file there the main checkout does not track)", and AC-6.2 ends with "Python caches (`__pycache__/`) excepted".
  Deviations flagged 1 and 2 are deleted. P-2.3 ("the untracked files under the worktree … `.claude/hooks/`,
  `.claude/rules/` and the hidden `scripts/` entries, `__pycache__/` excepted") and P-6.2 match the restated criteria.
  "Hidden install" is already a Glossary term (requirements § Glossary, "Main checkout"). DL-017 keeps the numbers 3
  and 4 deliberately.
- **B2 — CLOSED.** P-7.1 now asks the two passages for the phrases they hold today.
  `issue-work-orchestrator.md` `## HAND_OFF` step 4 reads "Clean up as MERGE_CLEANUP step 2 (…)". The first bullet of
  `work-issue.md` "Escalation and the ambiguous-issue path" reads "tear down the worktree venv and remove the worktree".
  "Close out — every mode" holds `git worktree remove .claude/worktrees/issue-<X>`, as does `## MERGE_CLEANUP` step 2.
  `close-session.md` "Step 6 — Your worktree, branch, lock AND claim markers are gone" holds `git worktree remove`.
  D7's teardown clause names no `worktree-install`, so T3 can pass with no command added.
- **B3 — CLOSED.** E3 now makes the AC-6.2 comparison "directly after it, before any other git call", and only then
  checks the AC-2.2 status. The step's one new git call is R8's `git check-ignore`. It reads the index and never
  writes it. Evidence: git/git `builtin/check-ignore.c` holds `repo_read_index` and no `write_locked_index`,
  `refresh_index` or `repo_update_index_if_able` (DL-018). The B3 premise therefore still holds for the step.
- **C1 — CLOSED.** P-1.1: "the `get` condition, then the step's command, lie after the `git worktree add` command and
  before every command the passage names after it". The D7 step text it pins already names `committed`/`not-installed`
  → no step and "whether or not a companion is bound", so the added clauses have text to match.
- **C2 — CLOSED.** The `## PREPARE` step 2 site sits "directly after the `git worktree add …` command sentence, before
  'Resolve and record'". `issue-work-orchestrator.md` PREPARE step 2 holds "(not off the local `main`). Resolve and
  record the ABSOLUTE worktree …", so the position exists.
- **C3 — CLOSED (superseded by standards C1, DL-015).** D1 now says that `worktree_request` and `worktree_plan` collect
  every reader error into `WorktreeRefusalError`. `install_mode._collected` catches `InstallModeError` and extends
  `problems` with `details`. `CompanionBindError`, which `_read_bytes` raises, and `CompanionBindRefusalError`, which
  `CheckoutWalk._names` raises, both derive from `InstallModeError` (`CompanionError(InstallModeError)`), so the
  statement can be implemented.
- **D1 — CLOSED.** D1 step 1 now reads "(Error handling, refusals R1 to R3)", and Inputs reads "DL-001 to DL-014".

## Checked in the delta with no finding

- R5, restated per security C1. `CheckoutWalk.add` already puts a path that resolves out of the main checkout into
  `escaped` and does not descend into it, so U5's `make_directory_link` example reaches R5 (`test_install_mode_companion.py`
  `make_directory_link` exists). `install_mode.py` creates no link (no `symlink`/junction call), so a bound companion
  does not trip R5 and AC-1.2 / P-1.2 stay satisfiable.
- R8 and D5, restated per security C2. They agree with each other: the nearest existing parent equals its own path
  under the resolved worktree, and `check-ignore` reports every planned destination ignored. D6's new gitignore(5)
  quote is verbatim from git-scm.com/docs/gitignore: "Patterns read from exclude sources that are outside the working
  tree, such as $GIT_COMMON_DIR/info/exclude … are treated as if they are specified at the root of the working tree,
  i.e. a leading "/" in such patterns anchors the match at the root of the repository".
- D5's owner-only claim. `framework_settings.write_atomically` writes through `tempfile.mkstemp` and calls no `chmod`.
- Symbols the delta names that exist: `framework_settings.WINDOWS_OS_NAME = "nt"`, `CLAUDE_DIR_NAME`,
  `SCRATCH_DIR_NAME`, `_runtime_roots(*, clone)`, `_read_bytes(*, path)`, `CHECK_IGNORE`, and the EXIT CODES block of
  the module docstring.
- No acceptance-criterion id, requirement or mechanism is added beyond the R5/R8 restatements that
  review-latest.md accepts. The four new Residuals lines are the consolidated residuals.

## New findings

### C1 — R8 names `ignore_problems` as the model; calling that function would add the bind's probes
Severity: C
Location: design.md § Error handling R8; § D5
Defect: R8 says "the call `ignore_problems` makes for `companion bind`". `ignore_problems` itself always adds
`IGNORE_PROBES` (`credentials/`, `.claude/settings.local.json`, `.claude/agent-state/` probes) to the paths it
asks about, and its lines start `companion bind:`. A worktree-install that called the function itself would refuse
on probes it does not carry, and its lines would not start `worktree-install:`, which § Error handling requires.
Proposed-edit: replace "(the call `ignore_problems` makes for `companion bind`)" with "(`run_git` with `CHECK_IGNORE`
over the planned destinations only, as `ignore_problems` runs it; `ignore_problems` itself is not called)".

### D1 — Inputs omit the decisions of this pass
Severity: D
Location: design.md header "Inputs"
Defect: The design applies DL-015 to DL-019, but its Inputs line still ends at DL-014.
Proposed-edit: "DL-001 to DL-019".

Verdict: READY (0 A, 0 B) — CLEAN
