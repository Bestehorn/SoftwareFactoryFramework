# spec-review — design iteration 03 (delta 60401ab..6b61a24; issue #99, tier M)

## Iteration-02 findings

- B1 RESOLVED: § Operability, first red cause. It now reads `call repos/list-webhook-deliveries --path hook_id=<id>`,
  takes the id from the Settings, Webhooks page and forbids the webhook list. This matches `docs/aws-runner.md`
  "Verify" ("Find the hook's id on its page under the repository's Settings, Webhooks"; "Never copy the webhook's URL
  anywhere").
- C1 RESOLVED: § Correctness Properties AC-1.3 and UB-3 name `builtins.open`, `io.open`, `os.open` and
  `pathlib.Path.open`. `test/test_forge_support.py` `OPEN_TARGETS` is `((builtins, "open"), (io, "open"),
  (os, "open"))`, as cited.
- C2 RESOLVED: AC-2.4. Every process the subject starts runs `git ls-files` or `hooks.py registration`.
- C3 RESOLVED: § The probe (`session_problem(*, run)`, which covers `run.result` raising) and AC-8.6.
- C4 RESOLVED: § Verdict lines, last paragraph.
- D1 RESOLVED: the Components rows no longer list ids. Testing Strategy now names every id the Mapping gives each
  module: layout AC-1.1 to 1.3, 2.1, 3.1 to 3.4, 4.1, 4.2, the 7.4 recipe, 8.1 to 8.8, UB-1 and UB-3; installed-clone
  AC-2.2 to 2.4; shapes AC-6.2 to 6.4.
- D2 RESOLVED: § Collection. `cdk/__init__.py` holds only a docstring. `cdk/accounts.py` imports `cdk.errors` and
  `cdk.settings`. `cdk/settings.py` imports `cdk.accounts` only under `TYPE_CHECKING`. `cdk/errors.py` imports only
  the standard library.

## Delta claims checked and holding

- The Deviations entry says `pytest`, `pytest-xdist` and `hypothesis` are in the dev extra. `pyproject.toml`
  `[project.optional-dependencies] dev` lists all three.
- There are four `contract_*.py` modules in Components, so the zero-module guard has a fixed set.
- `fleet_installed_clone`, `forge_ephemeral` and `framework_installer` are the modules the conftest chain loads. Here
  is why that list is complete:
  - `test/forge/ephemeral.py` imports only the standard library at import time. Its one `spec_from_file_location` is
    inside the lazy product-wrapper loader ("Never loaded at import").
  - `framework_installer/layout.py` imports only the standard library and `framework_installer.errors`.
- No tracked path under `src/hooks/` has a `credentials` segment (Glob `src/hooks/**/*credential*`: none). So the
  widened open guard cannot refuse an AC-2.4 copy.
- AC-3.2's process-start rule is scoped to `test/client_contract/` (requirements AC-3.2). So AC-2.4's two processes
  in `test/fleet_support/installed_clone.py` do not collide with it.
- The new AC-2.1 `with` item `fleet_installed_clone.installed_clone(...)` matches the name § Collection loads the
  module under.

## Findings on the delta

### C1 — The `settings-again` ordering rule does not say which statements it orders
Severity: C
Location: design.md § Correctness Properties AC-4.1 (last clause)
Defect: the rule is "the `settings-again` `log_verdict` precedes the `session-id` precondition's raise". The design
does not say where that raise is. § Verdict lines says only that each precondition "raises `ContractSessionError`".
`require` raises from `session_builder.py`, so a precondition raise can also live in a helper. "Precedes" could mean
source order in the module or call order in the test function. Suppose the scenario judges signals in module-level
helper functions, or raises through a shared helper. The AST then finds no raise in `contract_resume.py`, or compares
the order of `def` statements instead of the order of calls.
Proposed-edit: "in `contract_resume.py`'s test function, the `log_verdict` call for the `Verdict(...)` whose `signal`
is `settings-again` comes before the statement that raises the `session-id` precondition's `ContractSessionError`; both
are statements of that function".

### D1 — Not every `ci.yml` job installs `-e ".[dev]"`
Severity: D
Location: design.md § Deviations (last bullet)
Defect: the bullet says "not `-e ".[dev]"` as every `ci.yml` job does". `.github/workflows/ci.yml` has five jobs, and
four of them (`verify`, `forge`, `forge-gitlab`, `installer-e2e`) run `pip install -e ".[dev]"`. The fifth, `report`,
installs nothing: its steps are checkout, setup-python, download-artifact and the consolidated verdict.
Proposed-edit: "as `ci.yml`'s test jobs (`verify`, `forge`, `forge-gitlab`, `installer-e2e`) do".

### D2 — The helpers' import list leaves out `installed_clone.py`'s two by-path loads
Severity: D
Location: design.md § Components (paragraph after the table)
Defect: the delta's list "Helpers use only the standard library and the repository's `cdk` package" is incomplete.
`test/fleet_support/installed_clone.py`, listed in Components, also uses `forge_ephemeral` (`test/forge/ephemeral.py`)
and the `framework_installer` package. § The installed clone states this.
Proposed-edit: "Helpers use only the standard library, the repository's `cdk` package and, in `installed_clone.py`,
`forge_ephemeral` and `framework_installer`."

Verdict: CLEAN
