# Standards review — iteration 01 (issue #99, client-contract suite)

### B1 — Helper loading is stated for one of the three contexts the modules run in
Severity: B
Location: design.md § Collection; § The capture hook and the shapes; § Testing Strategy (`test_client_contract_layout.py`); § Deviations
Defect: Only the suite path's by-name import is stated. `capture_hook.py` is started with `-I`, which drops the script's directory from `sys.path` (why `src/hooks/hooks.py` puts `HERE` first: "The dispatcher puts its own directory on sys.path itself"), yet it calls `payload_shapes.shape_of`. The default test reads `PLANS` and `PROBE_PLAN` from modules whose by-name helper imports do not resolve under `--import-mode=importlib` (`test/forge/conftest.py` docstring: "a test directory's utility module is not importable by name"). And the move away from the forge trees' convention (by path under a fixed `sys.modules` key, #10 DL-005; `test/forge_gitlab/forge_subcommands.py` "never imported by name") is missing from § Deviations.
Material-because: AC-3.2 and AC-5.2 depend on module loads that the design does not state and the existing pattern does not provide; unmaintainable-by-rule design-principles.md (rule 4 established patterns, rule 3 flag the deviation).
Proposed-edit: In § Collection, after "Scenarios and `runner_probe.py` therefore import the helpers by module name.", insert: "`capture_hook.py`, started with `-I`, loads `payload_shapes.py` by path from its own directory under the key `payload_shapes`. The default tests load each helper by path under its module name (`_load_by_path`, as `test/test_framework_install_ci_job.py`), so a scenario's by-name import resolves from `sys.modules`, and then load each `contract_*.py` and `runner_probe.py` by path." In § Deviations add: "Suite modules import their siblings by name under the suite's `prepend` mode; the forge trees read theirs from `sys.modules` (#10 DL-005)."

### B2 — The accounts file and the runner settings are read again instead of reused
Severity: B
Location: design.md § Sessions (`dev_region`); § The probe; § Testing Strategy (AC-8.8)
Defect: `dev_region` reads `accounts.dev.region` again, and the probe reads `accounts.dev.account_id` of `config/aws_accounts.json` again, through new field constants, and `cdk/settings.py` is loaded by path. Meanwhile `cdk/accounts.py` `load_accounts` already returns `AccountEntry.region` and `.account_id`: it is standard library only, validates every field and raises `AccountsFileError` with `details`. `cdk/settings.py` already holds `ACCOUNTS_KEY`, `REGION_KEY` and `ACCOUNT_ID_KEY`. The repository imports `cdk` by absolute name with the root on `sys.path` (`test/e2e/conftest.py`, `test/cdk/conftest.py`).
Material-because: unmaintainable-by-rule design-principles.md (rule 2, reuse before new abstractions) and coding-standards.md (rule 2, absolute imports): a second reader of the accounts file skips `load_accounts`' checks and can drift from it.
Proposed-edit: Replace "`AWS_REGION` comes from `dev_region(checkout)`, which reads `accounts.dev.region` of `config/aws_accounts.json` through field-name constants." with "`AWS_REGION` is the `region` of the `cdk.accounts.load_accounts()` entry named `dev`." In § The probe, replace "`cdk/settings.py` is loaded by path; it imports only `re` and `pathlib`." with "The account id is that entry's `account_id`, and `role_name` comes from `cdk.settings`. The suite's `conftest.py`, the default test and `runner_probe.py` import the `cdk` package by absolute name with the repository root first on `sys.path`, as `test/e2e/conftest.py` does." In § Testing Strategy, replace "`cdk/settings.py` loaded by path" with "`cdk.settings` imported". Keep AC-3.3's independent JSON read as its oracle.

### C1 — JSON keys as constants are stated for one reader only
Severity: C
Location: design.md § Sessions; § The capture hook and the shapes; § Verdict lines
Defect: Field-name constants are stated only for `dev_region`. State that every key a helper reads or writes is a named constant defined once and imported by the modules that share it (coding-standards.md rule 1). This covers the event and result keys, the settings keys `env`/`hooks`/`permissions`/`allow`, the capture record keys (written by `capture_hook.py`, read by scenarios) and the fixture keys `type`/`required`.

### C2 — Positional call sites and non-keyword-only signatures
Severity: C
Location: design.md § The installed clone; § Scenario: `contract_resume.py`; § Scenario: `contract_stop_gate.py`
Defect: `decision_lines("session-register", "SEEDED")`, `decision_lines("issue-loop-gate", "BLOCK")`, `run_dir(S)`, `dev_region(checkout)`, `json_type(value)` and `kind_of(event)` are written positional, and their signatures lack the `*` that `hook_files(*, checkout)` carries. Write them keyword-only, with named calls (coding-standards.md rule 4).

### C3 — `ContractSessionError` has no base class and no `details`
Severity: C
Location: design.md § Components; § Sessions
Defect: State "a subclass of one suite base error taking `details=None`, as `test/forge/ephemeral.py` `ForgeSuiteError`" (coding-standards.md rules 5 and 6).

### C4 — The rule correction comes after the edit it licenses
Severity: C
Location: design.md § Overview; § Recording verdicts (AC-10.1)
Defect: `.claude/rules/project-specific.md` is corrected only in the final wave. That is after `.github/workflows/client-contract.yml` has been written and run, while the always-loaded rule 1 still calls `.github/workflows/` toolchain, "changed by promotion only". The correction depends on no verdict, so move it to the first wave.

### C5 — The job edits PATH
Severity: C
Location: design.md § The workflow (installer step)
Defect: `echo "$HOME/.local/bin" >> "$GITHUB_PATH"` changes PATH for the job's later steps (no-environment-vars.md rule 1). Either state that the change is scoped to one job on an ephemeral build, or start `~/.local/bin/claude` by path.

### C6 — `sys.modules` entries are reused without the file check
Severity: C
Location: design.md § The installed clone
Defect: The design says "the existing one is reused" with no condition. Make it "reused while its `__file__` resolves to the same file", as `test/forge/conftest.py` `_load_ephemeral` does.

### C7 — A decision-log entry cites evidence that tmp/ cleanup deletes
Severity: C
Location: decisions/decision-log.md § DL-002 Evidence
Defect: "`tmp`-held research (headless-stream Q5 …)" is deleted by post-activity.md step 5 (file-organization.md rule 4). Cite code.claude.com/docs/en/permission-modes, as DL-003 does. The conductor writes this log.

### C8 — The default-test guard blocks the subjects it guards (outside the standards lens)
Severity: C
Location: design.md § Correctness Properties AC-1.3, AC-2.4, UB-3
Defect: The guard patches `subprocess.Popen.__init__` to raise "around every new default test's subject". But AC-2.4's subject runs `git ls-files` and `hooks.py registration`, and AC-1.2 runs `collect_only`, all as subprocesses, so as written they cannot pass. To match UB-3, make the patch raise only for an argv that starts `claude`. Routed for the test-architect lane.

### D1 — The capture hook does not use the full `registration_block` form
Severity: D
Location: design.md § Sessions (`capture`)
Defect: Its `args` omit `-X utf8`, which `hooks.py` `INTERPRETER_FLAGS` carries. Either add it or say "the command-and-args shape".

### D2 — A test module is not named after its source
Severity: D
Location: design.md § Components (`test/test_contract_shapes.py`)
Defect: It covers `payload_shapes.py`. testing.md rule 3 names a test after its source (`test_payload_shapes.py`), as `test_installed_clone.py` is.

NOT-CLEAN (0 A, 2 B)
