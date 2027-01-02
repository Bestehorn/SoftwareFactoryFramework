# Standards review — implemented diff, iteration 01 (`origin/main...6e6b831`)

Scope: the product and test code of the diff (`src/`, `templates/`, `prompts/`, `test/`, `docs/`), against
`coding-standards.md`, `tech-stack.md`, `file-organization.md`, `project-specific.md`, `design-principles.md` and the
module conventions. No toolchain path is in the diff: every changed path that `config/toolchain.json` names appears as
a source value (`templates/githooks/pre-commit` for `.githooks/pre-commit`, `src/hooks/hooklib.py` for
`.claude/hooks/hooklib.py`) or in `not_installed` (`templates/README.md`).

### B1 — five new call sites pass positionally a parameter that takes a keyword
Severity: B
Location: `src/payload/scripts/setup_hooks.py` § `_drop_lock`, `_restore`; `src/payload/test/test_setup_hooks.py`
§ `FailingFill.fill`, `LockFaultOs.close`; `src/payload/test/test_framework_installer_commands.py` § `config_copies`
Defect: `_drop_lock` calls `os.close(descriptor)`, `_restore` calls `config.with_name(f"{config.name}{LOCK_SUFFIX}")`,
`FailingFill.fill` calls `os.close(descriptor)`, `LockFaultOs.close` calls `os.close(fd)` and `config_copies` calls
`config.parent.glob(CONFIG_COPY_PATTERN)`, though each parameter takes a keyword: the venv's typeshed declares
`def close(fd: int)`, `def with_name(self, name: str)` and `def glob(self, pattern: str, ...)`; the codebase writes
`os.close(fd=descriptor)` (`fleet_keeper/host_lock.py`, `framework_update_check.py`); this change's own
`test_setup_hooks.py` writes `common.glob(pattern=BACKUP_GLOB)`; and `os.close(fd=...)` and
`Path(...).with_name(name=...)` both ran on the venv's Python 3.14.2.
Material-because: unmaintainable-by-rule coding-standards.md (rule 4, "Named parameters at all call sites").
Proposed-edit: in `_drop_lock` and `FailingFill.fill` replace `os.close(descriptor)` with `os.close(fd=descriptor)`;
in `LockFaultOs.close` replace `os.close(fd)` with `os.close(fd=fd)`; in `_restore` replace
`config.with_name(f"{config.name}{LOCK_SUFFIX}")` with `config.with_name(name=f"{config.name}{LOCK_SUFFIX}")`; in
`config_copies` replace `config.parent.glob(CONFIG_COPY_PATTERN)` with `config.parent.glob(pattern=CONFIG_COPY_PATTERN)`.
`LockFaultOs.close(self, fd)` takes `fd=`, so the stand-in for the module's `os` still answers `_drop_lock`, and
`refusing` wraps only `Path.read_bytes` and `Path.chmod`, not `with_name`. The remaining positional calls on added
lines go to callees that take no keyword (`os.environ.get` and `Mapping.get`, positional-only in typeshed, the ledger
row "pre-push mypy version"; `getattr`, `dict.setdefault`, `dict.fromkeys`, `time.sleep`, `stat.S_IMODE`, `os.write`,
`PurePath.relative_to`, `itertools.product`, exception constructors) and are not part of this finding.

### C1 — `PROBE_SOURCE` restates the floor that `PYTHON_FLOOR` defines
Severity: C
Location: `src/payload/scripts/setup_hooks.py` § `PROBE_SOURCE`, `PYTHON_FLOOR`
Defect: `PROBE_SOURCE` carries the literal `sys.version_info < (3, 9)`, while `PYTHON_FLOOR = (3, 9)` is the module's
one definition of the floor that `_judged` and `FLOOR_TEXT` read. If only one of them changes, a probe exits non-zero
on a version `_judged` accepts, and `_judged` reports it as `DID_EXITED`, not as a working candidate.
Proposed-edit: move `PROBE_SOURCE` and its `#:` comment below `PYTHON_FLOOR` and define it as
`f'import sys; print("%d.%d" % sys.version_info[:2]); sys.exit(sys.version_info < {PYTHON_FLOOR!r})'`, which gives
today's text.

### C2 — the no-commit end-to-end module copies setup-step constants that its siblings read from the source
Severity: C
Location: `test/e2e_installer/e2e_no_commit_git_hooks.py` § `RECORD_KEY`, `CANDIDATE_COMMANDS`, `LINE_COMMAND`
Defect: The module writes `RECORD_KEY = "framework.gitHookCommand"`, `CANDIDATE_COMMANDS = ("python", "python3")` and
`LINE_COMMAND` as literals. `e2e_git_hooks.py` `header_lines` and `e2e_hook_command.py` `record_key` read
`setup_hooks.RECORD_KEY` and `HOOK_COMMANDS` from `src/payload/scripts/setup_hooks.py` with `ast`, and no test holds
these three literals to that file. Conformance is ambiguous: the module's own `LINE_PUSH_DEFAULT` is also a literal
copy, and a drift fails the row rather than passing it silently.
Proposed-edit: read `RECORD_KEY` and `HOOK_COMMANDS` from `src/payload/scripts/setup_hooks.py` with `ast`, as
`e2e_git_hooks.string_constant` and `strings_constant` do, and build `LINE_COMMAND` from the key.

## Residuals

- `setup_hooks.py` `_fill` predates this change and sits outside the diff. It calls `os.fsync(descriptor)` and
  `os.close(descriptor)` positionally, as `framework_settings.py` and `install_mode.py` do, and typeshed declares
  `def fsync(fd: FileDescriptorLike)`, so B1's edit applies there too. Severity C; not part of this change.

Checked with no finding: absolute imports only; no `print` or `os.path` added (the `print` text in `PROBE_SOURCE` and
in the tests' probe sources runs in a child process); no line over 120 columns in a changed `.py` file or hook
template; the shipped code adds only standard-library imports (`re`, `collections.Counter`, `typing` names);
`GitWriteError` keeps `details=None` last, and `NoHookCommandError` derives from `SetupHooksError`; each new ledger row
is at most 240 bytes. The copies the self-contained module carries are each held by a test:
`test_the_first_two_lines_are_the_header`, `test_the_hook_commands_agree` and `test_both_path_lookups_agree`.

Result: NOT-CLEAN (0 A, 1 B).

Verdict: NOT-READY
