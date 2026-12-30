# Standards review — issue #182, design iteration 02 (delta)

## Iteration-01 findings

- S1 — RESOLVED. D5's lead-in: "Each parameter a reader gains is keyword-only and defaults to `None`, which means the
  `project_dir` it is given today, so every existing call keeps today's result". `gate_reinject.update_record(project_dir)`
  gains no parameter (`update_report` passes it the root).
- S2 — RESOLVED. AC-4.1: "…that runs with the library loaded SHALL take its root from that function; the library-free
  degraded Stop counter SHALL take the directory above the `.claude/hooks` it runs from"; D4 says the same.
- S3 — RESOLVED. D1 and the testing table name `framework_settings.ROOT_RECORD_FILE_NAME` and
  `framework_settings.ROOT_MEMBER`; neither spec file still uses `FIELD_ROOT` or a `framework_settings.ROOT_RECORD_FILENAME`.
- S4 — RESOLVED. D4 `framework_root(project_dir=self.project_dir, host=self.host)`; D5
  `framework_root(project_dir=roots[0], host=self.host)` and `contract_version(project_dir=self.framework_root,
  host=self.host)`, which matches `hooklib.contract_version(project_dir: Path, host: Host = CLAUDE)`.
- S5 — RESOLVED. D4: "finding the common directory with `_git_common_dir_noexec`".
- S6 — RESOLVED. D10's second bullet cites both sources; DL-017 records keeping the reliance.
- S7 — RESOLVED. Documentation to update: "`prompts/setup-claude.txt`, the paragraph on `<LAUNCHER>`…".
- S8 — RESOLVED. Residuals: "The budget test's paths (`test_instruction_corpus_budget.py` `LEDGER`, `CLAUDE_MD`) in a
  companion layout: #174."
- S9 — RESOLVED in design.md D6: "items 6 and 8 of its § The memory compile … and its step 9 runs
  `registration --local` on every machine"; `prompts/update.txt` step 9 holds "On every machine it runs after that
  machine's fast-forward". DL-008's Evidence keeps the old wording because the log is append-only; DL-016 cites the right
  items.
- S10 — RESOLVED. "…and loads nothing from `e2e_installer.py`". The new names exist: `CHILD_TIMEOUT_SECONDS`,
  `CHILD_ENVIRONMENT_REMOVED` (holds `CLAUDE_PROJECT_DIR`), and `run_bounded` takes only `argv`, `cwd`, `stdin_text`
  and `timeout_seconds` as keywords, with no environment.
- S11 — RESOLVED. "`test/e2e_installer/pytest.ini` comment: the installer's and the framework root's end-to-end checks."

## The author's new choices, weighed against the project's rules

- Printable-ASCII grammar (DL-014): no rule broken. The refusal is stated in D1 and DL-014 and is loud in every reader
  (AC-3.1 to AC-3.3); no install holds a record today (D2), so nothing existing breaks (design-principles.md §3). The
  writer's side is a residual: S13.
- `LC_ALL=C` on one `sed`: conforms to no-environment-vars.md. Rule 1 forbids `set`, `setx`, `export` and `$env:`, and
  Clarification 2 forbids "the global form"; a command prefix lives for that one child. Shipped precedent:
  `framework_update_check.listing_env` ("a mapping for the one child, never a shell variable") and
  `framework_settings.isolated_git_env`. The security section states it. No finding.
- `OS`: read, never set, with both sources cited (S6). The stated limitation is S12.
- Launcher exit 1: no rule broken. With no record, `e` is false and the launch is today's (UB-1). No gate blocks: the
  exit is non-blocking per the cited hooks documentation, and no `onFailure` is set (DL-015). The rest fails open, as the
  `gate_claim` docstring says. `sys.exit(<text>)` writes to the hook's standard error from a one-liner that loads no
  library, so the logging rule (coding-standards.md rule 3) does not apply. No finding.
- Also checked, conforming: `hypothesis` is in `[project.optional-dependencies] dev` and is used only in `test/`, which
  does not ship (dependencies.md rule 1). The test plan's "Windows rows" wording matches the convention of branching on
  `sys.platform` inside a test (`test_dispatcher.py`), not skipping. The `not_installed` sentence matches
  `config/toolchain.json`, where every product-suite-only payload test (`test_run_checks.py`,
  `test_framework_settings.py`) has an entry written at promotion, never by hand (CLAUDE.md). `PER_HOST_MARKER` is
  `"--per-host"`.

## New findings

### S12 — D10's stated `OS` limitation is a case where AC-4.3's agreement fails
Severity: C
Location: design.md § D10, second bullet; requirements.md § AC-4.3
Defect: "a hook started with an environment that lacks it refuses a drive-letter record" describes a Windows run where
the launcher, `hooklib.framework_root` and `framework_settings.framework_roots` (which decide by `os.name`) accept a
record the git hooks refuse. AC-4.3 requires the same root "or all find it not usable". The design states the limit
openly, but neither DL-017 nor the Residuals records it as a known exception. It needs Windows with a default system
variable removed from the environment, hence C.
Proposed-edit: add to requirements.md § Residuals: "A git hook started on Windows with an environment that lacks `OS`
refuses a drive-letter record the Python readers accept (design D10)." No criterion changes.

### S13 — Residual: a root path outside printable ASCII cannot be configured, and #174 writes the record
Severity: C
Location: requirements.md § Residuals; design.md § D1 "Grammar"
Defect: D1 refuses every byte outside printable ASCII, and `json.dumps` (the form D2 names) writes a `\u` escape for a
non-ASCII path, which D1 also refuses. A root under a profile such as `C:/Users/Jürgen/` is therefore refused at every
hook event and every commit. The Residuals do not tell #174, which writes the record, about this limit.
Proposed-edit: add to requirements.md § Residuals: "A framework root whose path is not printable ASCII cannot be
configured (design D1); the record's writer refuses it: #174."

Verdict: READY
A=0 B=0 C=2 D=0
