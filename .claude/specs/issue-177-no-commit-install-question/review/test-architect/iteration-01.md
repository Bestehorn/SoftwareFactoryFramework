# Test-architect review — design, iteration 01

### B1 — AC-1.1's oracle leaves Rule 7's staging placement unpinned
Severity: B
Location: design.md § Correctness Properties AC-1.1 (D6)
Defect: The AC-1.1 property reads only Rule 6. But the write that D6 moves out of the way before the question is Rule 7's export, and no test reads either of the two sentences that move it: the new Rule 7 sentence (the staging directory lies outside the target's working tree and git directory) and Rule 6's "Rule 7's pin and export come first".
Material-because: AC-1.1. If Rule 7 is written without that sentence, the export can land inside the target (its `tmp/`) before the question is asked, and every listed test still passes.
Proposed-edit: append to AC-1.1's property: "Text: one sentence of Rule 7 holds `staging directory` and `outside` and names the target's working tree and its git directory; Rule 6's discovery states that Rule 7's pin and export come first."

### B2 — AC-2.2's property oracle fails a correct `exclude`
Severity: B
Location: design.md § Correctness Properties AC-2.2 (property)
Defect: The oracle is wrong in three places:
- "holds each entry exactly once as a line" is false when the prior content already holds an entry line twice, because D3 keeps every byte the file held.
- "plus one line feed where the last line had none" is false when every entry is already present, because D3 then writes nothing.
- It does not say what a repeated ENTRY argument produces.
Hypothesis generates all three cases.
Material-because: AC-2.2 ("keeping every line the file held"). The oracle requires a held line to be dropped, so a correct implementation fails, and the oracle gets rewritten during IMPL.
Proposed-edit: replace "the file afterwards starts with the prior bytes (plus one line feed where the last line had none), holds each entry exactly once as a line, and a second identical call writes nothing" with "the file afterwards equals the prior bytes, then — only where some entry is not already a whole line of them — one line feed where they are non-empty and end without one, then each such entry once, in first-given order, each ending in a line feed; a second identical call leaves the file byte-identical".

### B3 — `git check-ignore -q` cannot show that the match comes from the clone's exclude file
Severity: B
Location: design.md § Correctness Properties AC-2.2 (E2E), AC-4.1 (E2E), AC-2.1 (E2E); § Testing Strategy "End to end"
Defect: `-q` exits 0 when a path matches in any ignore source. The oracle git calls (`status --porcelain`, `check-ignore`) also leave the global `core.excludesFile` active, and `test/e2e_installer/e2e_installer.py` turns it off for exactly this reason (`FixtureGit`, `EXCLUDES_SETTING`: "so a global ignore list cannot keep a framework file out of a commit").
Material-because: AC-4.1 ("matched by the clone's exclude file") and AC-2.2. On a machine whose global ignore file lists `CLAUDE.local.md` or `.claude/`, the check-ignore check and AC-2.1's status check both pass even when `marker` or `instructions` writes no entry.
Proposed-edit:
- In the E2E clauses of AC-2.2 and AC-4.1, replace "`git check-ignore -q` exits 0 / matches" with "`git check-ignore -v` names the clone's exclude file as the matching source for every path the sequence wrote (the `.claude/` file, the two scripts, the marker, `CLAUDE.local.md`)".
- In Testing Strategy "End to end", add: "every oracle git call reads an empty `core.excludesFile`, as `e2e_installer.py` `FixtureGit` does for `add`".

### B4 — no text oracle reads the prompt's instruction to exclude each created path
Severity: B
Location: design.md § Correctness Properties AC-2.3, AC-2.4 (D4, D7, D8)
Defect: The text tests miss both places where the prompt tells the agent to run `exclude`:
- AC-2.3's test reads only the branch prefix of each row, so Rule 8's definition of **untracked only** ("excluded per D4", before the write) can be missing and the test still passes.
- AC-2.4's test reads only `git status --porcelain` / "prints nothing", so item 16's `install_mode.py exclude` re-check can be missing too.
The E2E does not cover this, because it calls `exclude` itself.
Material-because: AC-2.2 and AC-2.1. If Rule 8 never tells the agent to run `exclude`, a real no-commit install leaves `.claude/`, `venv/` and the copies showing in `git status`.
Proposed-edit: append to AC-2.3's property: "Rule 8's sentence defining **untracked only** holds `does not track`, `install_mode.py exclude` and `before`"; append to AC-2.4's: "item 16 holds `install_mode.py exclude`".

### C1 — no test names the all-or-nothing refusal
Severity: C
Location: design.md § Correctness Properties AC-2.2 (Unit)
Defect: "each refused entry exits 1 and writes no entry" names no call that mixes valid entries with one refused entry. D3 says "one bad entry writes none", and a `!` entry is the refusal the Security section relies on.
Proposed-edit: "Unit: each refused entry, alone and after valid entries in one call, exits 1 and leaves the exclude file byte-identical."

### C2 — no test pins Rule 8's limit to the no-commit mode
Severity: C
Location: design.md § Correctness Properties UB-1, AC-2.3
Defect: No test reads that Rule 8 applies only in the no-commit mode (AC-2.3's WHILE). Only the heading says so, and the text test finds the section by the prefix `### Rule 8:` alone.
Proposed-edit: append to UB-1's text clause: "Rule 8's first sentence holds `no-commit mode`."

### C3 — the design does not say how the E2E fails before the script exists
Severity: C
Location: design.md § Testing Strategy "End to end"
Defect: `e2e_installer.py` builds its world lazily inside test bodies (`LazyScenario`), and the first assertion of each test names the missing script. The design says neither, so the red capture can show as fixture setup errors rather than one assertion failure per test.
Proposed-edit: append: "The world is built lazily in test bodies and each test's first assertion names the missing `src/payload/scripts/install_mode.py`, as `e2e_installer.py` does."

## Coverage

| Criterion | Test(s) named in the design | Status |
|---|---|---|
| AC-1.1 | `test_install_mode_texts.py` (Rule 6 question, two options, write-nothing sentence) | COVERED (B1) |
| AC-1.2 | `test_install_mode_texts.py` (one message, Rules 6 and 7; five-line block) | COVERED |
| AC-2.1 | `e2e_install_mode.py` (status, tracked bytes, HEAD); `test_install_mode.py` (tracked-path refusal) | COVERED (B3) |
| AC-2.2 | `test_install_mode.py` (Hypothesis property, refusals); `e2e_install_mode.py` (seeded line, ignore check) | COVERED (B2, B3, B4, C1) |
| AC-2.3 | `test_install_mode_texts.py` (Rule 8 table rows, branch prefixes, issue set) | COVERED (B4) |
| AC-2.4 | `test_install_mode_texts.py` (Situation lines, item 16) | COVERED (B4) |
| AC-3.1 | `e2e_install_mode.py`; `test_install_mode.py` (tracked `CLAUDE.md` byte-identical); texts | COVERED |
| AC-3.2 | `e2e_install_mode.py` (`@AGENTS.md` line); `test_install_mode.py` (absent root file, no second line) | COVERED |
| AC-4.1 | `e2e_install_mode.py`; `test_install_mode.py` (malformed line, `RELEASE_TAG_RE`); texts | COVERED (B3) |
| AC-5.1 | `test_install_mode.py` (`set`/`get`); texts (`set --mode` first); `e2e_install_mode.py` | COVERED |
| AC-5.2 | `test_install_mode_texts.py` (install-state line, ask-nothing branch, old phrase gone) | COVERED |
| AC-5.3 | `e2e_install_mode.py` (A and B, checkout and linked worktree); `test_install_mode.py` (record wins, extra member, malformed, outside git) | COVERED |
| UB-1 | existing text tests unchanged; `test_framework_install_layout.py` `D6_SHARED`; texts (Part 5.3, 8.1, 12.2) | COVERED (C2) |
| UB-2 | `test_framework_update_check_texts.py` `test_the_setup_prompts_ask_the_mode_once`; `test_install_mode.py` (`committed` from the marker) | COVERED |

Verdict: NOT-READY — NOT-CLEAN (0 A, 4 B)
