# Standards review — iteration 01 (issue #170, tier L)

Artefacts checked: requirements.md 20,548 B (cap 40,000), design.md 57,526 B (cap 120,000), decision-log.md 15,828 B. Every
edited path is a product path (`src/`, `clients/`, `templates/`, `prompts/`, product tests, `docs/`); `config/toolchain.json`
lists none of them, and UB-5 / D12 leave `.claude/hooks/gate_toolchain_paths.py` alone. No line number, byte count or
duration in either spec.

### B1 — Requirements Residuals exceed the 10-line bound
Severity: B
Location: requirements.md § Residuals
Defect: The section runs to 12 lines, and `proportionality.md` § Scope freeze bounds `## Residuals` at 10 lines; its Q-001 bullet repeats what AC-8.3 ("Depends on Q-001") and `qa_log.md` already say.
Material-because: unmaintainable-by-rule proportionality.md — a hard bound of the tier contract is exceeded.
Proposed-edit: delete `- Q-001 (refuse or warn) is pending. A different answer changes AC-8.3 alone.`; replace the two-line shell bullet with `- The gate judges write tools only, not a shell command that writes a managed file.` (design § Security Considerations still resolves "requirements Residuals").

### B2 — The gate's branch-prefix constant duplicates the engine's and is not pinned
Severity: B
Location: design.md § D12 "The lock"; § Testing Strategy "The gate" `test_gate_names_the_lock_fields_the_engine_writes`
Defect: D12 says a test pins all five of the gate's own constants to the engine's. But `UPDATE_BRANCH_PREFIX` copies `framework_installer/project.py` `BRANCH_PREFIX`, and the named test checks only `lock` and `ownership`.
Material-because: unmaintainable-by-rule design-principles.md (rule 2, reuse) — a duplicated engine value left unpinned, against the design's own claim.
Proposed-edit: Testing Strategy → "`test_gate_names_the_lock_fields_the_engine_writes`: the constants against the engine's `lock`, `ownership` and `project` (`BRANCH_PREFIX`), loaded by path;"

### B3 — release.py's new reading has no test in its own test module
Severity: B
Location: design.md § Testing Strategy (Unit / Integration); § Components row `framework_installer/release.py`
Defect: `release.py` gains `read_target`, `ReleaseTarget`, `StructuredSource` and `ReleaseFile.file_class`, and the refusal of a CR LF structured source. Yet `src/payload/test/test_framework_installer_release.py` gains no test, and that refusal is tested nowhere.
Material-because: unmaintainable-by-rule testing.md rule 3 ("A test module covers its source module").
Proposed-edit: add under Integration → "`test_framework_installer_release.py`: `test_read_target_reads_structured_sources` (the three sources read with the files' blobs, a CR LF source refused as `read_contents` refuses it, a prefix row's class on each `ReleaseFile` it maps); `read_release` still returns `read_target(...).files`."

### C1 — Decision-log evidence points at locations that are deleted
Severity: C
Location: decision-log.md DL-001, DL-004 (`tmp/issue-170.md`); DL-009 (`.claude/worktrees/issue-171/...`)
Defect: `tmp/` is emptied at task end (`file-organization.md` rule 4, `post-activity.md` step 5), and the #171 worktree is ephemeral and gitignored (`keep-git-clean.md`). So the durable record cites evidence that will be gone.
Proposed-edit: none to the entries (append-only, `agent-state-convention.md` §2 rule 1). Later entries cite "issue #170 body" or `prompt.md`, and #171's spec by its branch path.

### C2 — "choice N" and "the brief" cite a dispatch brief no file holds
Severity: C
Location: design.md headings of D1–D15 ("(choice 1)" … "(choice 9, DL-008)"); § D6 "(the brief's case)"; decision-log.md DL-009–DL-017 Drivers ("Brief choice N")
Defect: `prompt.md` has no numbered choices, so a later reader cannot resolve these references. `proportionality.md` has a spec cite symbols, paths and criterion ids.
Proposed-edit: delete each "(choice N)" and "(choice N, …)" from the D headings, keeping "(DL-008)" on D15, and delete "(the brief's case)" from D6. Leave the log entries as they are (append-only).

### C3 — Decision log is long for one spec
Severity: C
Location: decision-log.md (whole file); DL-001, DL-002 and DL-006 `Decision` fields
Defect: `agent-state-convention.md` §2 rule 4 says a spec's log should fit in a few kilobytes, and this one is 15,828 B. The schema's `Decision` is one sentence, but three entries hold two.
Proposed-edit: none to existing entries (append-only). Write the next entries with one sentence per field.

### C4 — The entry script's USAGE is not in Components
Severity: C
Location: design.md § Components
Defect: `src/payload/scripts/framework_install.py`'s module docstring lists every verb, the per-verb refused status and `plan`'s categories ("replaces, adds, removes or leaves to the merge"). No row updates it for `own`, `merge` or `conflict`, so the docs drift from the code (`post-activity.md` step 4).
Proposed-edit: add the row "`src/payload/scripts/framework_install.py` | D5, D6, D9 | the USAGE docstring: `own PATH --reason TEXT`, the `merge` category, `apply`'s `conflict` line, 22 for `own`".

### C5 — D15 does not say the class fixture files stay out of this checkout
Severity: C
Location: design.md § D15 "The framework"
Defect: `templates/installer-classes/*` and `clients/kiro/agents/installer-classes-agent.json` read as checkout paths. A tracked `clients/kiro/agents/*.json` would ship as an agent, and `e2e_installer.fixture_releases` refuses a collision with checkout files.
Proposed-edit: after "It adds one exact row per class file" insert "; the class files are the module's own release additions, as `e2e_installer.OLDER_ADDITIONS`, never tracked in this checkout".

### C6 — A merge conflict is signalled by None
Severity: C
Location: design.md § D6 "The call"; § Testing Strategy `test_merge_file_clean_and_conflict` ("a conflict gives None")
Defect: `coding-standards.md` rule 5 bars sentinel signalling of errors. A conflict is an expected outcome, not an error, so whether the rule applies is unclear.
Proposed-edit: state in D6 "a conflict is an outcome, not an error: `merge_file` returns `Optional[bytes]`, None for a conflict, as `planning.locked_category` returns None for an unnamed path."

### D1 — Keyword call notation
Severity: D
Location: design.md § D12 "The branch"
Defect: `lib._git_dir_noexec(root)` is positional. Every existing call passes `project_dir=` (`hooklib._git_common_dir_noexec`), as `coding-standards.md` rule 4 requires. (`lib._git([...], root)` follows `gate_merge_steward._current_branch`'s precedent.)
Proposed-edit: `lib._git_dir_noexec(project_dir=root)`.

### D2 — Unnamed JSON-key constants in D4
Severity: D
Location: design.md § D4 `SettingsEntriesFormat`; § Components row `structured.py`
Defect: The `permissions` and `hooks` keys get no named constants (`coding-standards.md` rule 1), and `StructuredRow` does not say it reuses `layout.FIELD_TARGET` / `FIELD_SOURCE`.
Proposed-edit: Components `structured.py` symbols gain `FIELD_PERMISSIONS`, `FIELD_HOOKS`; D3 "Each item is `{FIELD_TARGET: …, FIELD_SOURCE: …}`".

Verdict: NOT-READY
A+B = 3
NOT-CLEAN (0 A, 3 B)
