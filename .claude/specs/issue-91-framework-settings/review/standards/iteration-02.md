READY

# Standards review — design iteration 02 (delta) — issue #91

## Iteration-1 B findings

- **ST-B1 — RESOLVED.** design.md § Testing Strategy places `test/test_framework_settings_readers.py` (framework-only)
  holding `test_the_accessor_imports_only_the_standard_library` and `test_no_reader_opens_an_old_file`. It states that
  "The shipped suites stay Python 3.9". § Correctness Properties AC-2.5/AC-2.6 and AC-7.5, and the mapping rows, name
  that module. tasks.md T1 Files and T4 Files list `test/test_framework_settings_readers.py`. The wave-1 and wave-2
  captures include it. The precedent it cites holds: `test/test_gitlab_api_properties.py` asserts
  `hasattr(sys, "stdlib_module_names")`, `.github/workflows/ci.yml` sets `python-version: '3.10'` on every job, and
  `pyproject.toml` `[tool.mypy]` `python_version = "3.10"`. No remaining `src/payload/test/` or `src/hooks/tests/` row
  uses a 3.10-only name or reads `src/hooks/` from the payload suite. `install_accessor` resolves both layouts from
  `test_delivery_gates.py` `HOOKS_DIR`.
- **ST-B2 — RESOLVED.** A search of requirements.md, design.md and tasks.md finds no `research`, `(a)`, `(a*)`,
  `(c)`, `note C` or `tmp/`. The D10 row reads "every other site that names `config/delivery.json` or
  `config/gitlab.json`". § Correctness Properties AC-8.1 names each section by file and heading. D9 "CI templates"
  carries no research reference.
- **ST-B3 — RESOLVED.** D1 now says that `_settings_module` "returns `None` when the file is absent; an exception
  raised by the load propagates to its caller", and that the cache "holds loaded modules only". An absent accessor is
  a normal state (UB-3, the selftest's scratch project has no `scripts/`), not an error sentinel. D9 step 1 calls
  `_settings_module(project_dir=project_dir)` and `module.read_settings(root=..., namespaces=...)` with named
  arguments, inside the one `except Exception:  # noqa: BLE001`. hooklib already uses that form twice (`hooklib.py`).

## Delta check of the changed text

The fix sites conform to the rules.

- The ST-C1 move of `GIT_LOCAL_ENV` and `isolated_git_env` into the accessor, with `merge_steward` binding both
  names, is reuse, not duplication. `merge_steward.isolated_git_env` depends on nothing but `os.environ`, and
  `test_merge_steward.py` calls `ms.isolated_git_env()` unchanged.
- The `NAMESPACE_*`, `PREFIX_*` and `KEY_*` constants now reach every reader (ST-C2).
- The D5 step 3 write (`tempfile.mkstemp`, `os.fsync`, `os.replace`, temp removed on failure) matches
  `hooklib.write_json_atomic`, which itself calls `os.replace`.
- The ST-C4 precedent claim is gone.
- T11's toolchain diff covers every Toolchain path of `project-specific.md` (ST-D2).
- No task edits a toolchain path. `config/toolchain.json` `not_installed` holds `templates/config/*`, as D8 states.
- No new dependency and no environment variable.

### ST-C5 — DL-007 places the hooklib source reads in wave 1; tasks.md puts them in wave 2
Severity: C
Location: decisions/decision-log.md DL-007; tasks.md T4
Rule: agent-state-convention.md §2 rule 3 (an entry cites evidence that holds).
Evidence: DL-007 says the import scan "and the hooklib source reads" go in the readers module "(wave 1)". tasks.md
writes `test_no_reader_opens_an_old_file` in T4 (wave 2), the correct wave, because the readers still name the old
files until T5/T6.
Remedy: The orchestrator appends a DL superseding DL-007. The import scan is in wave 1 (T1). The reader scan is in
wave 2 (T4).

### ST-C6 — AC-7.2's direct call does not say it uses named arguments
Severity: C
Location: design.md § Correctness Properties AC-7.2
Rule: coding-standards.md rule 4.
Evidence: "calls each wrapper's `steward_delegate(...)` as that module does". The wrappers' `main` call it by name
(`github_wrapper.py`: `steward_delegate(verb=args.command, args=steward_args, token=token, host=HOST_GITHUB)`). The
test module being extended calls it positionally (`test_wrapper_delivery.py`: `wrapper.steward_delegate(verb, args,
TOKEN, host_of(path))`), so "that module" can be read either way.
Remedy: "calls each wrapper's `steward_delegate(verb=..., args=..., token=..., host=...)`".

### ST-D3 — The steward repeats the accessor's default project-file path
Severity: D
Location: design.md § D9 `merge_steward.py` (`CONFIG_PATH`); § D3 "Paths"
Evidence: `CONFIG_PATH = ROOT / "config" / "framework.json"` and the accessor's default `root / "config" /
"framework.json"` are two literals that D3's sibling rule needs to agree. D1 exports no constant for the path.
Remedy: Export e.g. `PROJECT_FILE = Path("config") / "framework.json"` and set `CONFIG_PATH = ROOT /
framework_settings.PROJECT_FILE`.

CLEAN
