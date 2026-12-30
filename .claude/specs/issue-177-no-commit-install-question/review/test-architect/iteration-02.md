# Test-architect review — design, iteration 02 (delta c37e723 → a5e4ad0)

## Iteration-01 findings

| ID | Status | Fix site |
|---|---|---|
| B1 | RESOLVED | AC-1.1: Rule 7 staging sentence and Rule 6 pin-and-export-first; D6's revised Rule 7 sentence still holds every token |
| B2 | RESOLVED | AC-2.2 property: the replacement oracle, repeats included |
| B3 | RESOLVED | AC-2.2, AC-4.1: `check-ignore -v -- <path>` per path; every git call with an empty `core.excludesFile` (`e2e_installer.py` `FixtureGit`, `EXCLUDES_SETTING`; `run_bounded`, `UpdateProject.identity` present) |
| B4 | RESOLVED | AC-2.3: the **untracked only** sentence (D7 holds `does not track`, `install_mode.py exclude`, `before`); AC-2.4: item 16 |
| C1 | RESOLVED | AC-2.2 Unit: a refused entry alone and after valid ones |
| C2 | RESOLVED | UB-1: Rule 8's first sentence holds `no-commit mode` |
| C3 | RESOLVED | Testing Strategy: world built in the test bodies (`LazyScenario`, `assert_engine_present` present) |

## New findings

### B1 — Item 16's re-include branch (DL-014) has no oracle
Severity: B
Location: design.md § Correctness Properties AC-2.4; § D8 item 16
Defect: No clause reads DL-014's branch (a created file a `!` line of the target's `.gitignore` re-includes is deleted and listed under "Files preserved / merged"): AC-2.4's tokens all sit in item 16's first half, the E2E fixture's `.gitignore` holds only `__pycache__/`, and the delete is an agent step, not a script command.
Material-because: AC-2.1 — on a target whose `.gitignore` re-includes a path setup writes (security iteration-01 B1: `!.vscode/settings.json`, which Part 10 writes), an item 16 without the branch leaves `git status --porcelain` listing the file, the `exclude` re-run writes nothing, and every listed test passes.
Proposed-edit: append to AC-2.4's text clause: "; item 16 holds `.gitignore`, `re-included`, `deletes` and "Files preserved / merged""

### C1 — Rule 8's Rule 1 row and item 16 state the re-include case differently
Severity: C
Location: design.md § D7 Rule 1 row; § D8 item 16
Defect: The row says a re-included path "is not written" (a check before the write, which no Part describes); item 16 writes it, finds it still listed and deletes it.
Proposed-edit: replace the row's cell with "untracked only: a tracked path is not written, and a file the target's `.gitignore` re-includes is deleted at Part 11 item 16 (D8); "Files preserved / merged" lists both".

### C2 — The property never exercises D3's carriage-return clause, and "whole line" leaves the last line open
Severity: C
Location: design.md § D3 `exclude` row; § Correctness Properties AC-2.2 (property)
Defect: The domain "lines of printable text" holds no carriage return, so the CR clause is never exercised; and "the bytes before a line feed" leaves open whether a last line with no line feed is a whole line, a case the property generates. Git counts it (`dir.c` `add_patterns`: `buf[size++] = '\n'`; `add_patterns_from_buffer` drops `buf[i-1] == '\r'`). No AC needs the CR clause — without it a CRLF exclude file gets a duplicate LF entry that still matches and keeps every line — so testing or deleting it are both in scope; the last-line reading is the oracle's own and must be pinned.
Proposed-edit: in D3 replace "(the bytes before a line feed, one carriage return before it dropped," with "(a line's bytes, a last line with no line feed included, one carriage return at its end dropped,"; in AC-2.2 replace "lines of printable text, with or without a final line feed" with "lines of printable text, each ended by a line feed or by a carriage return and a line feed, the last with or without its ending".

### C3 — The exclude-before-write order (DL-018) changes no outcome a listed test reads
Severity: C
Location: design.md § Correctness Properties AC-2.2 (Unit); § D3 `marker`, `instructions` rows
Defect: Both orders leave the same files when both writes succeed; the order shows only when the exclude step fails, where the reversed order leaves a created path with no entry (AC-2.2). In the E2E the marker is already under the earlier `/.claude` entry.
Proposed-edit: append to AC-2.2's Unit: "With `add_excludes` patched to raise `LocalWriteError`, `write_marker` and `write_local_instructions` raise it and leave `.claude/FRAMEWORK_COMMIT` and `CLAUDE.local.md` absent."

### C4 — No clause reads which Part 3 lines D4 leaves out (DL-015)
Severity: C
Location: design.md § Correctness Properties AC-2.3; § D4 Part 3 bullet
Defect: `exclude` itself refuses the `!` lines (unit-tested), but `build/`, `/lib/` and the `cdk/` lines are left out only by prompt text, and Rule 8's row says only "the lines D4 keeps"; a Rule 8 without that sentence writes Part 3's lines as Part 3 gives them and every listed test passes. No AC breaks (extra entries still match every created path); the harm is best-practice iteration-01 B1's hidden target files.
Proposed-edit: append to AC-2.3's text clause: "; Rule 8 names `build/` and `/lib/` in a sentence that holds `left out`".

### C5 — The malformed-line test names no line only a whole match refuses
Severity: C
Location: design.md § Correctness Properties AC-4.1 (Unit); § D3 `marker` refusal
Defect: `framework_update_check.RELEASE_TAG_RE` has no anchors, so an implementation using `re.match` accepts `v2026.12.29x`, a 41-character sha or a date with a trailing character while "a malformed line exits 1" still passes on, say, a missing field; and "writes nothing" does not name the exclude file, which DL-018 now writes first.
Proposed-edit: replace "Unit: a malformed line exits 1 and writes nothing" with "Unit: each malformed line — the sha, the date and the tag each with one trailing character, two spaces between fields, a fourth field — exits 1 and leaves the marker absent and the exclude file byte-identical".

### C6 — No clause reads the merge `instructions` now relies on
Severity: C
Location: design.md § Correctness Properties AC-3.1 (Text); § D3 `instructions` row; § D7 Part 8.1 row
Defect: D3 now states `instructions` replaces an untracked `CLAUDE.local.md` because Rule 8's Part 8.1 row merged it into FILE; AC-3.1's text clause reads only `CLAUDE.local.md` and `instructions --from`, so a row without "merging an existing" passes while the operator's own ignored `CLAUDE.local.md` is replaced unread.
Proposed-edit: append to AC-3.1's Text clause: "and `merging an existing`".

## Coverage

| Criterion | Test(s) named in the design | Status |
|---|---|---|
| AC-1.1 | `test_install_mode_texts.py` (question, write-nothing sentence, Rule 7 staging sentence, pin and export first) | COVERED |
| AC-1.2 | texts (one message in Rules 6 and 7; five-line block) | COVERED |
| AC-2.1 | `e2e_install_mode.py` (status, tracked bytes, HEAD); `test_install_mode.py` (tracked-path refusal) | COVERED (B1) |
| AC-2.2 | unit (Hypothesis property, mixed-entry refusals); E2E (seeded line, `check-ignore -v` per path) | COVERED (C2, C3) |
| AC-2.3 | texts (row prefixes, issue set, untracked-only sentence) | COVERED (C4) |
| AC-2.4 | texts (Situation lines, item 16) | COVERED (B1) |
| AC-3.1 | E2E; unit (tracked `CLAUDE.md` byte-identical); texts (Part 8.1 row) | COVERED (C6) |
| AC-3.2 | E2E (`@AGENTS.md` line); unit | COVERED |
| AC-4.1 | E2E (`check-ignore -v`); unit (malformed line); texts | COVERED (C5) |
| AC-5.1 | unit (`set`/`get`); texts; E2E | COVERED |
| AC-5.2 | texts (install-state line, ask-nothing branch) | COVERED |
| AC-5.3 | E2E (A and B, checkout and worktree); unit | COVERED |
| UB-1 | existing text tests; `D6_SHARED`; texts (Parts 5.3, 8.1, 12.2, Rule 8 first sentence) | COVERED |
| UB-2 | `test_the_setup_prompts_ask_the_mode_once`; unit (`committed` from the marker) | COVERED |

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
