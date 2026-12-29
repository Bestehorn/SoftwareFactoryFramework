# Standards review — iteration 02, delta 12a8516..60401ab (issue #99, client-contract suite)

## Iteration-01 findings

- B1 RESOLVED — design.md § Collection lists the three contexts (suite `prepend`, capture hook under `-I` loading
  `payload_shapes` by path, default tests via `_load_by_path`), and § Deviations carries the #10 DL-005 line.
- B2 RESOLVED — design.md § Sessions `dev_entry()` over `cdk.accounts.load_accounts()` (`load_accounts(*, path=...)`
  returns `AccountEntry` with `.region` and `.account_id`); § The probe uses `dev_entry().account_id` and
  `cdk.settings.role_name(env="dev")` (which exists, keyword-only); § Testing Strategy AC-8.8 says `cdk.settings`
  imported; AC-3.3 keeps its independent read. Root on `sys.path` matches `test/e2e/conftest.py` `ROOT`.
- C1 RESOLVED — design.md § Components, the paragraph after the table.
- C2 RESOLVED — `run_dir(*, session_id)`, `decision_lines(*, name, decision)`, `json_type(*, value)`,
  `kind_of(*, event)`, `final_result(events=...)`; `dev_region` is gone.
- C3 RESOLVED — `ContractSessionError` subclasses `ContractSuiteError` with `details=None`, matching
  `test/forge/ephemeral.py` `ForgeSuiteError.__init__(self, message, details=None)`.
- C4 RESOLVED — design.md § Overview and § Recording verdicts and the rule row: first wave.
- C5 RESOLVED — design.md § The workflow, installer bullet (job-scoped, ephemeral build).
- C6 RESOLVED — design.md § Collection ("only while its `__file__` resolves to the same file") and § The installed
  clone.
- C7 RESOLVED — decisions/decision-log.md DL-010 restates DL-002's evidence to durable sources.
- C8 RESOLVED — design.md § Correctness Properties UB-3 patches only a `claude` process start; the full `Popen` ban
  stays on the AC-1.3 conftest load.
- D1 RESOLVED — "command-and-arguments shape".
- D2 RESOLVED — `test/test_payload_shapes.py` throughout.

## New findings in the delta

Checked and conforming: `identity_problem`/`session_problem` returning a problem or none follow the codebase's
problem-list convention (`framework_installer/layout.py` `_row_problems`, `scripts/reap_agent_temp.py`
`scoped_problem`); preconditions and `require` now raise `ContractSessionError` (coding-standards.md rule 5); the
`project-specific.md` edit is a project file (`config/toolchain.json` lists it nowhere); the `cdk` modules the helpers
import reach only the standard library at run time (`cdk/settings.py` guards `cdk.accounts` under `TYPE_CHECKING`;
`cdk/errors.py` imports `collections.abc` and `typing`), so the narrowed `pip install` does not break the import;
`log_group_name(*, env)` and the wrapper's `call ... --path NAME=VALUE` exist as cited.

### C1 — The narrowed package install departs from every `ci.yml` job without a Deviations line
Severity: C
Location: design.md § The workflow (the `pip install pytest pytest-xdist` step and the probe bullet); § Deviations
Defect: All four `ci.yml` jobs install `pip install -e ".[dev]"`, and § Patterns followed names `ci.yml` job `forge`
as the pattern, but the job installs two packages by name. The reason is stated inline but not under § Deviations,
which is where the design flags its other departures (design-principles.md rule 4). Proposed edit: add to
§ Deviations "- The job installs `pytest` and `pytest-xdist` by name, not `-e ".[dev]"` as every `ci.yml` job does:
every package it installs runs with the role (plan §11 "The job"). Both are in the dev extra."

### D1 — Two type notations read as positional calls next to "every call names its arguments"
Severity: D
Location: design.md § Sessions (`SessionRun(plan, events, exit_code, stderr_text)`); § The installed clone
(`InstalledClone(repository, clone, state_base)`)
Defect: The new sentence in § Components says every call names its arguments. Write
`SessionRun(plan=..., events=..., exit_code=..., stderr_text=...)` and
`InstalledClone(repository=..., clone=..., state_base=...)`, or call them "a `SessionRun` holding `plan`, `events`,
`exit_code` and `stderr_text`".

### D2 — "Both `cdk` modules import only the standard library" is inexact
Severity: D
Location: design.md § Collection, last paragraph; § Components ("Helpers use only the standard library")
Defect: `cdk/accounts.py` also imports `cdk.errors` and `cdk.settings`, and `settings_writer.py` (a helper) now imports
`cdk.accounts`. Restate as "At run time `cdk.accounts`, `cdk.errors` and `cdk.settings` import only the standard
library and one another." and "Helpers use only the standard library and the repository's `cdk` package."

Verdict: CLEAN
