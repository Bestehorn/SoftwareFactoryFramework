# Standards review — VERIFY verify-01 (implemented diff, issue #170, tier L)

Scope: `git diff origin/main...HEAD -- src clients prompts templates test docs` at `a8f6016`, against `.claude/rules/`,
the approved design and DL-001..DL-035. The diff changes no toolchain path. Nothing outside the product and test trees
changes except the spec directory.

## Findings

### B1 — `commands.structured_in_trees` duplicates `release.structured_is_read`
Severity: B
Location: `src/payload/scripts/framework_installer/commands.py` § `structured_in_trees`, `judged_paths`;
`src/payload/scripts/framework_installer/release.py` § `structured_is_read`
Defect: The change writes design D3's "Trees" rule twice, with the same body in both places
(`tree = format_of(path=...).tree` / `return tree == TREE_SHARED or tree in trees`). `release.structured_is_read`
filters the target's `structured` items in `read_target`. `commands.structured_in_trees` filters the lock's
`framework_entries` paths in `judged_paths`.
Material-because: unmaintainable-by-rule `design-principles.md` (rule 2, "reuse before adding new abstractions"; also
`coding-standards.md` rule 10). The two halves of D4 "Paths judged", the paths the target names and the paths the lock
records, must use one tree rule. If one copy changes, a path the lock records is judged for a tree whose target source
`read_target` does not read, or the other way round. DL-030 removed a duplicate of the same kind, the three install
paths.
Proposed-edit: In `release.py`, define `structured_in_trees(*, path: str, trees: Collection[str]) -> bool` and give it
the body that is now in `commands.py`. Make `structured_is_read` return
`structured_in_trees(path=item.target, trees=trees)`. In `commands.py`, delete `structured_in_trees` and import it from
`framework_installer.release` with `ReleaseFile, StructuredSource, read_release, read_target`. Then drop `TREE_SHARED`
from the `framework_installer.layout` import, because `commands.py` uses it nowhere else. No test calls either name.

### C1 — the gate calls private `hooklib` helpers without the `SLF001` marker
Severity: C
Location: `src/hooks/gate_framework_paths.py` § `_reftable_branch` (`lib._git_bytes`), § `branch_of`
(`lib._git_dir_noexec`)
Defect: Design § "Existing patterns followed" says: "Private library helpers are called with
`# noqa: SLF001 — library helper`". Every other such call in `src/hooks/gate_*.py` has the marker:
`gate_merge_steward` `_git`, `gate_reinject` `_git_common_dir_noexec` and `_git`, `gate_tdd` `_git`. These two calls
do not. No lint fails, because neither `src/hooks/ruff.toml` nor the `prompts/setup-kiro.txt` profile selects `SLF`.
Proposed-edit: Append `  # noqa: SLF001 — library helper` to both call lines. Both stay under 120 columns.

### C2 — `lock.IDENTITY_SHAPES` restates the formats' identity rules
Severity: C
Location: `src/payload/scripts/framework_installer/lock.py` § `_settings_identity`, `_section_identity`,
`_line_identity`, `IDENTITY_SHAPES`, `PERMISSION_IDENTITY_LENGTH`, `HOOK_IDENTITY_LENGTHS`, `TEXT_IDENTITY_LENGTH`
Defect: `IDENTITY_SHAPES` is a second map keyed by D3's three paths, beside `structured.FORMATS`. It encodes again the
identity shapes that each format's `identity` produces (D4). `coding-standards.md` rule 9 keeps per-format behaviour in
the format classes. No rule says where a shape check lives, so this is graded C.
Proposed-edit: Move the three predicates into `SettingsEntriesFormat`, `SectionFormat` and `LineFormat` as
`is_identity(*, identity)`. Have `lock._entry_problems` call `FORMATS[path].is_identity(identity=...)`, and delete
`IDENTITY_SHAPES` and the three length constants. The test helper `_line_identity` in
`test_framework_installer_lock.py` is the test's own function and is not affected.

### D1 — `framework_install.py` USAGE leaves out one `own` refusal
Severity: D
Location: `src/payload/scripts/framework_install.py` § module docstring, "Exit status"
Defect: The list of exit-22 cases for `own` leaves out a PATH that the path rule refuses. `paths.checked_path` raises
`RefusedError` for such a PATH (DL-034).
Proposed-edit: Replace "own, for no lock, a PATH the lock does not record, an empty or blank TEXT" with "own, for no
lock, a PATH the path rule refuses or the lock does not record, an empty or blank TEXT".

## Checked, no finding

- Shipped code (`src/hooks/`, `src/payload/scripts/`) imports only the standard library. The shipped
  `src/hooks/tests/test_gate_framework_paths.py` imports only pytest and the standard library (DL-023). Hypothesis is
  used only in suites that already use it, and `pyproject.toml` declares it.
- Every new JSON member is read through a `FIELD_*` constant. The new code has no `print`, no `os.path.join` and no
  relative import. Calls use keyword arguments, and each positional-only builtin carries the codebase's comment.
  Filesystem access goes through `pathlib`.
- The new exceptions take `details=None`. They are grouped under a base class (`FrameworkPathsError` and its two
  subclasses) or under `InstallerError` (`EntriesError`).
- Each new module has a test module beside it. `templates/framework-entries/*.template` hold no Python and follow the
  `.template` convention.
- `docs/forLLMConsumption.md` is under its 40,000-byte cap. The ledger row has the subject `update paths gate` and the
  status `promoted #170` (AC-9.1).
- The rows of `clients/kiro/agents/*.json`, `kiro_hooks.py` and `prompts/setup-kiro.txt` PART 8A.2 agree with D13.
- The `prompts/update.txt` step 4 and 5 text agrees with D14. The pinned tests changed without being weakened:
  `test_dispatcher.py` still asserts the exact set, and `test_framework_install_texts.py` keeps every #168 row.

NOT-CLEAN (0 A, 1 B)
Verdict: NOT-READY
A+B = 1
