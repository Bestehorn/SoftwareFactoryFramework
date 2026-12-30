# Standards review — issue #182, design iteration 01

### S1 — Five public hooklib functions gain a parameter with no stated default (unflagged breaking change)
Severity: B
Location: design.md § D5, rows `wrapper_text`, `framework_stale` / `framework_stale_cached`, `live_unparked_runs` / `framework_follow_verdict`
Defect: Each row says the function "gains" or "gain" `framework_root` or `marker_dir`, but never says whether a call written today stays valid. `hooklib.py` makes its functions a caller contract ("Callers may rely on these names and on the functions below"), and projects' own gates and tests call them (`src/hooks/MIGRATION.md` §8).
Material-because: unmaintainable-by-rule design-principles.md §3 (avoid a breaking change, or flag it). If the parameter is required, a project Stop gate that calls `lib.wrapper_text(project_dir=…)` raises, and a Stop gate that raises refuses the stop (`hooks.py` docstring, "Decision semantics").
Proposed-edit: append to the lead-in of D5's table: "Each parameter a reader gains is keyword-only and defaults to the argument it is given today (`project_dir`), so every existing call keeps today's result."

### S2 — AC-4.1 contradicts D5's library-free degraded Stop counter
Severity: C
Location: requirements.md § AC-4.1; design.md § D5 row `hooks._degraded_stop`
Defect: AC-4.1 says every reader of AC-1.2, gate counters included, takes its root from `hooklib.framework_root`. D5 has `_degraded_stop` take its root from the dispatcher's own location instead, because that path runs when hooklib cannot be imported.
Proposed-edit: AC-4.1 → "…and every reader of AC-1.2 to AC-1.4 that runs with the library loaded SHALL take its root from that function; the library-free degraded Stop takes the directory above the `.claude/hooks` it runs from."

### S3 — New `framework_settings` names break that module's own naming conventions
Severity: C
Location: design.md § D1 (`framework_settings.ROOT_RECORD_FILENAME`, `framework_settings.FIELD_ROOT`); § Testing strategy
Defect: In `framework_settings.py`, a file name is `*_FILE_NAME` (`MACHINE_FILE_NAME`, `DELIVERY_FILE_NAME`, `GITLAB_FILE_NAME`) and a member of a file it reads is `*_MEMBER` (`COMMENT_MEMBER`, `TOKEN_MEMBER`). Its `FIELD_*` constants are the members of the documents it prints (`_command_list`'s `FIELD_VALUE`, `FIELD_ORIGIN`).
Proposed-edit: rename to `framework_settings.ROOT_RECORD_FILE_NAME` and `framework_settings.ROOT_MEMBER` everywhere the design names them.

### S4 — The calls the design prescribes use positional arguments
Severity: C
Location: design.md § D4 (`Context.framework_root`), § D5 rows `Context.state_base`, `Context.contract_version`
Defect: The design writes `framework_root(self.project_dir, self.host)`, `framework_root(roots[0], host)` and `contract_version(self.framework_root, self.host)`. coding-standards.md rule 4 requires named parameters at every call site, and hooklib's newer code follows it (`_settings_module(project_dir=project_dir)`).
Proposed-edit: write them `framework_root(project_dir=self.project_dir, host=self.host)`, `framework_root(project_dir=roots[0], host=self.host)` and `contract_version(project_dir=self.framework_root, host=self.host)`.

### S5 — D4 does not say that it reuses hooklib's existing no-process git-directory walk
Severity: C
Location: design.md § D1 "Finding it without a process"; § D4
Defect: D1 restates the rule of `hooklib._git_dir_noexec` and `_git_common_dir_noexec`. D4 says only that `framework_root` "reads the record by D1", so hooklib can end up with a second copy of a walk it already has. `gate_reinject.update_record` and `refs_fingerprint` both already call `_git_common_dir_noexec` (design-principles.md §2, reuse first).
Proposed-edit: in D4, after "It reads the record by D1,", insert "finding the common directory with `_git_common_dir_noexec`,".

### S6 — The git hooks' platform test rests on an uncited claim and breaks the hooks' own convention
Severity: C
Location: design.md § D10, first bullet
Defect: "Git for Windows sets `OS=Windows_NT` in the shell it runs hooks with (inherited from Windows)" cites no source and contradicts itself about who sets the value. It would also be the only place in `templates/githooks/`, `src/` and `prompts/` that decides the platform from an environment variable. Today the hooks decide by probing `venv/Scripts` against `venv/bin` and by the form of the path (`case "$GIT_COMMON_DIR"`).
Proposed-edit: replace the sentence with "Windows defines `OS=Windows_NT` in its system environment and the bash that Git for Windows runs hooks in inherits it (<source>); the hook reads it and sets nothing", with the source named, or delete the reliance (no-guessing.md).

### S7 — The documentation list leaves out the setup prompt's description of the launcher
Severity: C
Location: design.md § Documentation to update
Defect: `prompts/setup-claude.txt`, in the paragraph that begins "`<LAUNCHER>` is a fixed one-line Python program", says the launch "locates `hooks.py` through the `CLAUDE_PROJECT_DIR` the harness exports". Once a root record exists, that is no longer the whole rule (post-activity.md items 3 and 4).
Proposed-edit: add "`prompts/setup-claude.txt`, the launcher paragraph: a root record in the clone's git common directory sends the launch to the framework root's dispatcher."

### S8 — Residual: the budget test fixes the paths that D7 splits
Severity: C
Location: requirements.md § Residuals
Defect: `src/payload/test/test_instruction_corpus_budget.py` (installed as `test/test_instruction_corpus_budget.py`) builds its own `LEDGER`, `LESSONS`, `FOR_LLM` and `CLAUDE_MD` from its `ROOT`. These are the files D7 splits between the root and the target for `memory_compile.py`. The test is not a listed script, and where it lives in a companion layout is #174's question.
Proposed-edit: add to Residuals "The budget test's paths (`test_instruction_corpus_budget.py` `LEDGER`, `CLAUDE_MD`) in a companion layout: #174."

### S9 — "Steps 6 and 8" of update.txt is ambiguous
Severity: D
Location: design.md § D6 "Registrations written with today's text"; decision-log.md DL-008 Evidence
Defect: `prompts/update.txt` has a step 6 and a step 8 under "## Task", and an item 6 and an item 8 under "## The memory compile". The re-paste and `registration --check` are the second pair.
Proposed-edit: "items 6 and 8 of `prompts/update.txt` § The memory compile".

### S10 — "Depends on no other end-to-end module" contradicts the helper module the check loads
Severity: D
Location: design.md § End-to-end check, lead paragraph
Defect: The check loads `test_framework_update_check_e2e.py`, which is an end-to-end module.
Proposed-edit: "…and loads nothing from `e2e_installer.py`."

### S11 — The installer directory's configfile describes only the installer's check
Severity: D
Location: design.md § Documentation to update
Defect: The comment in `test/e2e_installer/pytest.ini` calls the directory "The installer's end-to-end check's configfile", and the new check joins that directory.
Proposed-edit: add "`test/e2e_installer/pytest.ini` comment: the installer's and the framework root's end-to-end checks."

Verdict: NOT-READY
A=0 B=1 C=7 D=3
