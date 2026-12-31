# Test review — issue #174 tasks, iteration 01

## Findings

### B1 — 1.3's bound-branch oracle is file-wide and the same for all four files
Severity: B
Location: tasks.md § Wave 1, 1.3; design.md § Testing strategy, `test/test_companion_texts.py` row; D9 "The spec steps"
Defect: 1.3 checks "D9's bound branches in each of its four files" with the row's four phrases, unscoped. Two facts
break it: `code-merge-reviewer` already occurs in `work-issue.md` (Steps 6 and 7), `auto-work.md` and
`issue-work-orchestrator.md` ("Merging", FIX's periodic sync, PR) but not between `**Step 5:` and `**Step 6:` nor in the
SPEC PUSH passage, so a Step 5 with no merge-and-delegate path (DL-017) passes; and D9's `auto-work.md` parenthesis
holds none of the four phrases and its `spec-conductor.md` branch only `companion commit --spec`, so a check of all
four per file fails D9's own text.
Material-because: AC-3.2 — the exit-3 path by which `/work-issue` and the orchestrator get the spec pushed goes
untested (a wrong text passes), and AC-2.2's D9-faithful `spec-conductor.md` and `auto-work.md` fail the row (a correct
text fails).
Proposed-edit: in 1.3 replace "D9's bound branches in each of its four files" with "D9's bound branches, each phrase
asserted inside the passage D9's table names, never in the whole file: in `work-issue.md`, `companion show` and
`<companion>/.claude/specs/<slug>` from `**Step 3:` to `**Step 4:`, `companion commit --spec`, "nothing is added or
committed in the worktree" and `code-merge-reviewer` from `**Step 5:` to `**Step 6:`, and `companion commit --spec`
from `**Step 6:` to `**Step 7:`; in the orchestrator, `companion show` in `## PREPARE` and Step 5's three phrases from
`SPEC PUSH at spec approval` to FIX's step 1; in `spec-conductor.md`, `companion show` and `companion commit --spec` in
`# Conventions`; in `auto-work.md`, "in the companion" and `work-issue.md` Step 5 in the `- Commit the reviewed spec
artifacts` bullet".

### C1 — "Red on an assertion" covers functions only
Severity: C
Location: tasks.md § Every wave, "Red on an assertion"; 2.1, 3.1
Defect: D5's `EXIT_NOT_PUSHED` and `EXIT_NOT_BOUND` are names 2.2 adds, so a row comparing with
`module.EXIT_NOT_BOUND` is red on `AttributeError`; and under `--import-mode=importlib` (`pyproject.toml` `addopts`)
with no `conftest.py` in `src/payload/test/`, `from test_install_mode import run_main` is red on a collection error.
Proposed-edit: "A row that reads a name this change adds (a function, a class or a constant) first asserts it exists
(`hasattr`, `inspect.signature(...)` for its keywords); exit statuses 3 and 10 are the test module's own constants;
`run_main` and `make_directory_link` are copied, or their modules loaded by path, never imported by module name;".

### C2 — 3.1 does not name the module whose attribute is replaced
Severity: C
Location: tasks.md § Wave 3, 3.1
Defect: `add_excludes` is an attribute of the loaded `install_mode` module; `write_root_record` is one of the
`framework_settings` module it imports (`import framework_settings`), so `monkeypatch.setattr(target=module,
name="write_root_record", ...)` raises `AttributeError` against a correct implementation.
Proposed-edit: "the record write replaced on `module.framework_settings`, the module `install_mode.py` imports, as
`test_install_mode.py` replaces `add_excludes`".

### D1 — `core.hooksPath` without its value
Severity: D
Location: tasks.md § Every wave, "Fixtures"
Proposed-edit: "`core.hooksPath` naming an empty directory (for 3.1's failed commit, the directory of its refusing
`pre-commit` hook)".

## Coverage

| Criterion | TEST tasks | Mutation caught | Status |
|---|---|---|---|
| AC-1.1 | 1.3 | Rule 9 binding a non-private answer; deny rule after the bind | COVERED |
| AC-1.2 | 1.1, 3.1, 3.2 | deletes before the record (record write raising); writer accepting a text the reader refuses | COVERED |
| AC-1.3 | 2.1, 3.2 | record read from the worktree's own git directory | COVERED |
| AC-1.4 | 3.1 | fixed-path or per-file ignore check dropped | COVERED |
| AC-2.1 | 3.2 | a row, lesson or setting written in `target` (E2E 4) | COVERED |
| AC-2.2 | 1.2, 1.3 | project directory tried before the root; conductor branch per B1 | GAP (B1) |
| AC-2.3 | 2.1, 3.2 | commit without pathspec; a staged path committed | COVERED |
| AC-2.4 | 3.2 | a work product or `__pycache__/` left visible (E2E 8) | COVERED |
| AC-3.1 | 2.1, 3.1, 3.2 | force push; a stopped merge left in progress; exit 0 after a failed fetch | COVERED |
| AC-3.2 | 1.3 | Step 5 without the merge-and-delegate path survives | GAP (B1) |
| AC-3.3 | 3.2 | a bind dropping exclude lines (E2E 6) | COVERED |
| AC-4.1 | 2.1, 3.1, 3.2 | URL not stripped; `target.json` missing from the commit | COVERED |
| AC-4.2 | 2.1, 3.1 | a detached, other-clone or origin-less refusal dropped | COVERED |
| AC-5.1 | 3.1, 3.2 | worktree spec not moved; the re-run refused | COVERED |
| AC-5.2 | 3.1 | a partial move on conflict | COVERED |
| AC-6.1 | 3.2 | red at step 3 (usage status); `installer-e2e` on Ubuntu and Windows, workflow unchanged | COVERED |
| UB-1 | 3.1 | committed install bound | COVERED |
| UB-2 | 1.3, 2.1 | `show` exit 0 unbound; remote-sync texts changed | COVERED |
| UB-3 | 1.2 | candidate order changed with no record | COVERED |
| UB-4 | 2.1, 3.1, 3.2 | an exclude line removed; `test_install_mode.py` pins | COVERED |
| UB-5 | 1.2, 1.3 | Rule 8 reworded (`RULE_8_TEXT`); the record read under Kiro | COVERED |

Design § Testing strategy rows: refusals and move 3.1, show and commit 2.1, `test_framework_settings.py` 1.1, gate
suites 1.2, `test_companion_texts.py` 1.3, `e2e_companion.py` 3.2; the unchanged `install_mode` suites run in waves 2
and 3, `test_framework_root_agreement.py` in wave 1.

Counts: 0 A, 1 B, 2 C, 1 D. COVERED 19, GAP 2.

Verdict: NOT-READY
