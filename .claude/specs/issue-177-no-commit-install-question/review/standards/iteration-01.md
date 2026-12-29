# Standards review — issue #177, design iteration 01

### B1 — The mode script re-implements `framework_update_check.common_git_dir` and copies `RELEASE_TAG_RE`, both importable from beside it
Severity: B
Location: design.md § D1 (the "Reuse, by import" paragraph); § D3 (the `marker` refusal); § Correctness Properties AC-4.1; § Testing Strategy (the end-to-end sequence on A)
Defect: D1 imports only from `framework_settings` and derives the git common directory again "as `framework_update_check.common_git_dir` does", and D3 makes `RELEASE_TAG_RE` "a constant of this module, equal to that one". Both are public names (`common_git_dir(*, root)`, `RELEASE_TAG_RE`) of a module that sits beside `install_mode.py` in the staging export and in every install's `scripts/`: Part 5.3 copies `framework_update_check.py` "for every project too", and Part 2.2 copies `suite_semaphore.py`, which it imports. `framework_update_issue.py` already imports that module from its own directory (Part 5.3).
Material-because: unmaintainable-by-rule `design-principles.md` (2. "reuse before adding new abstractions"): it adds a second copy of the rev-parse call, with its timeout and error handling, and of the release-tag pattern, kept equal only by a pinning test.
Proposed-edit: D1: replace "The git common directory is resolved as `framework_update_check.common_git_dir` does: `git rev-parse --git-common-dir` from the root, a relative answer joined to the root, never to `--show-toplevel` (`ci_outage_mode.git_common_dir`)." with "By import from `framework_update_check`, which lies beside the script with `suite_semaphore.py` in the export and in `scripts/` (Parts 2.2, 5.3), as `framework_update_issue.py` imports it: `common_git_dir(root=...)` (its `UpdateCheckError` raised as `NotAGitRepositoryError`) and `RELEASE_TAG_RE`." D3: replace "a release tag of the pattern `framework_update_check.RELEASE_TAG_RE` reads (`RELEASE_TAG_RE` is a constant of this module, equal to that one)" with "a release tag `framework_update_check.RELEASE_TAG_RE` fully matches". Correctness Properties AC-4.1: delete "; `RELEASE_TAG_RE.pattern` equals `framework_update_check.RELEASE_TAG_RE.pattern`". Testing Strategy, the sequence on A: place `framework_update_check.py` and `suite_semaphore.py` in `A/scripts/` beside the two files already named, and add `/scripts/framework_update_check.py /scripts/suite_semaphore.py` to that `exclude` call.

### C1 — `_emit` reads as an import of a private name
Severity: C
Location: design.md § D3 (the exit-codes paragraph)
Defect: "through one `_emit` (`framework_settings._emit`)" can be read as calling `framework_settings._emit`. No module under `src/` uses a private `framework_settings._` name (Grep `framework_settings\._\w+` over `src/`: no match), and the design's other imports are all public (`write_atomically`, `isolated_git_env`, `GIT_TIMEOUT_SECONDS`).
Proposed-edit: replace "through one `_emit` (`framework_settings._emit`)" with "through the module's own `_emit`, written as `framework_settings._emit` is".

### C2 — The `shared` layout row also reaches Kiro projects, and the design does not say so
Severity: C
Location: design.md § D1 (the installer-engine bullet); § D9 (the Kiro bullet)
Defect: A `shared` row with no `group` is read for every install (`src/payload/scripts/framework_installer/release.py` `row_is_read`: `row.tree == TREE_SHARED`), and a `scripts/` target cannot be a client-tree row (`framework_installer/layout.py` `_tree_problems`). So `framework_install.py install`/`apply` also places `scripts/install_mode.py` in a Kiro-only project, and D9 leaves that project's prompt list ("Shipped Python referenced by this prompt" in `prompts/setup-kiro.txt`) unchanged. Nothing there calls the script, but the design states "Claude Code only" without naming this.
Proposed-edit: append to D1's installer-engine bullet: "A `shared` row is read for every project the engine installs (`release.py` `row_is_read`), a Kiro-only one included; nothing there calls the script, and the Kiro prompt and its list stay unchanged (D9)."

### C3 — Cross-lane pointer: Part 11 checklist items that verify files the no-commit mode never writes
Severity: C
Location: design.md § D7 (Rule 8's table, the "Part 11 checklist items" row); § D8
Defect: Part 11 of `prompts/setup-claude.txt` has three checks that cannot pass in the no-commit mode:
- item 6 checks "`CLAUDE.md` exists", but D7's Part 8.1 row writes `CLAUDE.local.md` instead;
- item 7 checks that "`.claude/settings.json` parses" and that its `hooks` object is the union of Parts 6.2 and 12.2, but D5 never writes that file;
- item 5a ends "the pre-push hook must report that CI owns the suite", but `.githooks/` is skipped (#179).
Rule 8's table skips only items 3, 4, 5, 5b and 14, and D7 says "no Part's own text changes for it". This breaks no project rule, so the lane that owns AC-2.3 and AC-2.4 should grade it.
Proposed-edit: in D7's table, extend the Part 11 checklist row to read "items 6, 7: untracked only — `CLAUDE.local.md` and `.claude/settings.local.json` are checked in their place; items 3, 4, 5, 5b, 14 and the pre-push sentence of 5a: skipped: #179 (3, 5a), #180 (4, 5), #172 (5b, 14)".

Verdict: NOT-CLEAN (0 A, 1 B)
