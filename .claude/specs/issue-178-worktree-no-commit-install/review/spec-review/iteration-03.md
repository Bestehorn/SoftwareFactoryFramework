# Spec review — iteration 03 (combined lens, tier M, delta d045b4b..7aa746d)

## Iteration-02 findings

- **C1 — CLOSED, replaced by the consolidated restatement (DL-020).** R8 now reads "(`_unignored`, D1, called once
  over the planned destinations only; `ignore_problems` and its probes are not used)". D1 defines `_unignored(*,
  checkout, paths, command)` as the request and parse moved out of `ignore_problems`. The bind-only `IGNORE_PROBES`
  no longer reach the worktree verb. The failure line carries `command` in place of `companion bind`, so it starts
  `worktree-install:` as § Error handling requires. `install_mode.ignore_problems` today holds exactly the part D1
  moves: `run_git` with `CHECK_IGNORE` over NUL-joined paths, the accepted codes `GIT_SUCCESS`/`GIT_ANSWER_NO`, the
  NUL-split parse, and the "cannot be judged for … : {checked.failure()}" line.
- **D1 — CLOSED.** Inputs reads "DL-001 to DL-019".

## Checked in the delta with no finding

- `_unignored`, D1 against R8. D1 says "which both verbs call", where the bind calls it through `ignore_problems`. R8
  says "`ignore_problems` and its probes are not used". These two statements agree.
- Behaviour step 2 against R4 to R9. Sources are judged by R4 to R6 before `_read_bytes`, so R5's "named and never
  read" holds. D4 names R6 for the settings file, so it is judged before it is read. R9 is the one refusal that needs
  the bytes, and it is judged after the read. Destinations come last (R7, R8). D5 ("only when no reason R4 to R9 was
  found") and R5 ("judged in `worktree_plan`") still agree with the step.
- The U5 examples reach their conditions in today's code:
  - `/scripts/../credentials`: `_named_path` keeps `scripts/../credentials`, which holds no `*?[\`. `_is_under` keeps
    it because the resolved `<main>/credentials` lies strictly below the root. `_runtime_roots` takes it
    (`startswith("scripts/")`). `CheckoutWalk.add` walks it rather than marking it `escaped`, since the resolved path is
    inside `base`. `PurePosixPath` keeps the `..` part in each found relative path, so the case lands on R5's `..`
    condition. `_tracked` with that root does not fail, because git's `prefix_path_gently` normalises the `..` inside
    the repository.
  - The `.claude/rules/` link to `credentials/`: `is_dir()` follows the link, and the target resolves under `base`, so
    it is walked, not escaped. Each found file resolves to `<main>/credentials/<f>`, not `<main>/.claude/rules/<link>/
    <f>`, which is R5's second condition. `make_directory_link(*, link, target)` exists in
    `test_install_mode_companion.py`.
  - The tracked `!` line over a hidden `scripts/` file entry: gitignore(5) ranks `.gitignore` patterns above
    `$GIT_DIR/info/exclude`. A file entry has no excluded parent, and DL-021's gitignore(5) sentence is verbatim. So
    `check-ignore` without `-v` does not print the path, which is R8's last condition. The same test already exists for
    the bind: `test_install_mode_companion.py` `team_token_unignored` uses `!/credentials/team-token.txt`.
  - "already present" is R8's first condition and "nearest existing parent is a file" its third. The out-of-worktree
    base example passed in iteration 02.
- The data-table split, the D6 and E2E re-wraps and the Residuals wording keep the same content. "owner-only on POSIX"
  only narrows the claim.
- The delta adds no acceptance-criterion id, requirement or mechanism. `_unignored` is the factoring that
  review-latest.md § C and D prescribed (standards C3 = spec-review C1). The U5 additions are test examples (B1).

## New findings

### C1 — The bind's `ignore_problems` must turn `_unignored`'s raise back into a returned reason; nothing tests it
Severity: C
Location: design.md § D1 (the `_unignored` sentences); § Testing Strategy "Regression"
Defect: `_unignored` raises on a failed `check-ignore`. Today `ignore_problems` returns that line, and two callers use
the returned list: `_companion_problems` extends it, and `write_into_companion` adds the "keeps the seeded
`.gitignore`" line to it. The phrase "keeps … its reasons" therefore needs a catch that D1 does not name, and no
`test_install_mode_companion.py` test holds "cannot be judged". The Regression line would not catch a raise that
escapes.
Proposed-edit: replace "`ignore_problems` keeps its probes and its reasons;" with "`ignore_problems` keeps its probes
and its reasons, `_unignored`'s error collected into its returned list (`_collected`);".

### D1 — The Inputs range lags again
Severity: D
Location: design.md header "Inputs"
Defect: This pass made DL-020 to DL-022, which touch design.md, but Inputs still ends at DL-019. Any range will lag
behind the next pass.
Proposed-edit: replace "`decisions/decision-log.md` DL-001 to DL-019" with "`decisions/decision-log.md`".

Verdict: CLEAN (0 A, 0 B)
