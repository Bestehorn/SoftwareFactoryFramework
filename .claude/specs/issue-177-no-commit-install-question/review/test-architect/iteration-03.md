# Test-architect review — design, iteration 03 (delta a5e4ad0 → a85338a)

## Iteration-02 findings

| ID | Status | Fix site |
|---|---|---|
| B1 | RESOLVED | AC-2.4 reads item 16's delete branch (`.gitignore`, `re-included`, `deletes`, "Files preserved / merged"); D8 item 16 holds all four |
| C1 | RESOLVED | D7 Rule 1 row restated as proposed; the cell still starts "untracked only", so AC-2.3's prefix check holds |
| C2 | RESOLVED | D3 `exclude` row and AC-2.2's property domain restated as proposed |
| C3 | RESOLVED | AC-2.2 Unit: the patched-`add_excludes` clause; `add_excludes`, `write_marker`, `write_local_instructions` and `LocalWriteError` are the module's names (design § module layout) |
| C4 | RESOLVED | AC-2.3: `build/`, `/lib/`, `left out`; D4 names both lines as left out |
| C5 | RESOLVED | AC-4.1 Unit restated as proposed; D3 `marker` now `fullmatch`es `framework_update_check.CALENDAR_DATE_RE`, which exists and is unanchored, so the whole match is what refuses the trailing character |
| C6 | RESOLVED | AC-3.1 Text: `merging an existing`; D7 Part 8.1 row holds it |

## The flagged point: AC-2.1's plain `git status --porcelain`

Graded C (C1), not material. The vacuity is real: the E2E's git options (`UpdateProject.identity` in
`src/payload/test/test_framework_update_check_e2e.py`, plus the empty `core.excludesFile`) set no
`status.showUntrackedFiles`, and `framework_settings.isolated_git_env` strips only the variables that point git at
another repository, so the host's global or system value applies. A host set to `no` makes plain
`git status --porcelain` list no untracked path. It is not a test that cannot fail, though. Under git's default
(`normal`, git-scm.com/docs/git-status) the plain output is empty exactly when the `--untracked-files=all` output is
empty, because a directory holding a non-ignored untracked file is listed. AC-2.2's per-path `check-ignore -v -z`
source check fails for every enumerated created path that lacks its entry, whatever the setting. So on such a host the
only thing that escapes is a created path outside that list. The restatement costs one flag and makes the oracle
independent of the host.

## New findings

### C1 — AC-2.1's status oracle depends on the host's `status.showUntrackedFiles`, and its precondition no longer matches item 16's check
Severity: C
Location: design.md § Correctness Properties AC-2.1; requirements.md § AC-2.1
Defect: Under a host setting of `no`, the E2E's plain `git status --porcelain` clause cannot fail on an untracked
path. Since DL-020, AC-2.1's precondition (plain status) also admits a target that hides an untracked file of its own,
and item 16's `--untracked-files=all` then lists that file with no branch for a path setup did not create.
Proposed-edit: in design.md AC-2.1 replace "E2E: after the sequence on A, `git status --porcelain` prints nothing," with
"E2E: after the sequence on A, `git status --porcelain --untracked-files=all` prints nothing,"; in requirements.md
replace AC-2.1 with "- **AC-2.1** WHEN the no-commit mode is chosen for a target whose
`git status --porcelain --untracked-files=all` prints nothing, THE install SHALL change no tracked file and create no
commit, and `git status --porcelain --untracked-files=all` SHALL print nothing afterwards."

### C2 — No clause reads DL-021's `dir` for `tempfile.mkdtemp`
Severity: C
Location: design.md § Correctness Properties AC-1.1; § D6 Rule 7 sentence
Defect: AC-1.1's Rule 7 clause reads `staging directory`, `outside`, the working tree and the git directory, which
DL-017's sentence already held. A Rule 7 without DL-021's clause (a `dir` outside the target where
`tempfile.gettempdir()` lies inside it) therefore passes every listed test. This is not material: a target where the
framework is not installed has no scoped temp of its own, because `src/hooks/gate_scoped_temp.py` writes
`<project>/tmp/os-temp` only for the project whose session runs it.
Proposed-edit: in AC-1.1's text clause replace "names the target's working tree and its git directory;" with "names
the target's working tree and its git directory, `tempfile.mkdtemp` and `gettempdir`;".

## Coverage

| Criterion | Test(s) named in the design | Status |
|---|---|---|
| AC-1.1 | `test_install_mode_texts.py` (question block, write-nothing sentence, Rule 7 staging sentence, pin and export first) | COVERED (C2) |
| AC-1.2 | texts (one message in Rules 6 and 7; five-line block) | COVERED |
| AC-2.1 | `e2e_install_mode.py` (status, tracked bytes, HEAD); `test_install_mode.py` (tracked-path refusal) | COVERED (C1) |
| AC-2.2 | unit (Hypothesis property over LF and CRLF lines, refusals, exclude-before-write); E2E (seeded line, `check-ignore -v -z` source per path) | COVERED |
| AC-2.3 | texts (row prefixes, issue set, untracked-only sentence, left-out lines) | COVERED |
| AC-2.4 | texts (Situation lines; item 16 with `--untracked-files=all` and the delete branch) | COVERED |
| AC-3.1 | E2E; unit (tracked `CLAUDE.md` byte-identical); texts (Part 8.1 row with the merge) | COVERED |
| AC-3.2 | E2E (`@AGENTS.md` line); unit | COVERED |
| AC-4.1 | E2E (`ls-files`, source check); unit (each malformed line, exclude file untouched); texts | COVERED |
| AC-5.1 | unit (`set`/`get`); texts; E2E | COVERED |
| AC-5.2 | texts (install-state line, ask-nothing branch) | COVERED |
| AC-5.3 | E2E (A and B, checkout and worktree); unit | COVERED |
| UB-1 | existing text tests; `D6_SHARED`; texts (Parts 5.3, 8.1, 12.2, Rule 8 first sentence) | COVERED |
| UB-2 | `test_the_setup_prompts_ask_the_mode_once`; unit (`committed` from the marker) | COVERED |

Verdict: TEST-READY — CLEAN (0 A, 0 B)
