# Standards review — issue #169 implementation, verify iteration 01

At 932f43a against origin/main. Counts: 0 A, 1 B, 1 C, 1 D.

All the other standards checks came back clean. `ruff check` and `ruff format --check` of the 18 changed Python files
print "All checks passed!" and "18 files already formatted". `mypy src --ignore-missing-imports` (the `types` group)
prints "Success: no issues found in 337 source files". The map `docs/forLLMConsumption.md` is 25,965 bytes. The
longest commit subject is 71 characters, and no commit carries an attribution trailer. An AST scan of every added call
that passes an argument positionally found only positional-only or varargs callees, plus B1.

### B1 — Three new test call sites pass an argument positionally to a callee that takes it by name
Severity: B
Location: `src/payload/test/test_framework_installer_lock.py` § `assert_lock_takes_bases`;
`src/payload/test/test_framework_installer_release.py` § `require_rewrite`;
`src/payload/test/test_framework_installer_adoption.py` § `load_adoption_engine`
Defect: `dataclasses.is_dataclass(lock_module.Base)`, `dataclasses.fields(release_file)` and
`inspect.isclass(command)` pass their one argument positionally. `inspect.signature` gives `is_dataclass (obj)`,
`fields (class_or_instance)` and `isclass (object)`, none of them positional-only. The same diff writes
`fields(class_or_instance=...)` twice inside `assert_lock_takes_bases` itself, and in
`test_framework_installer_adoption.py` § `tree_text_failures` and `test_framework_installer_cache.py` §
`require_fields`.
Material-because: unmaintainable-by-rule `coding-standards.md` rule 4, "Named parameters at all call sites". The
codebase passes an argument positionally only where the callee is positional-only, and comments each such site
(`# positional-only` in `test/test_gate_framework_paths_contract.py`).
Proposed-edit: `dataclasses.is_dataclass(obj=lock_module.Base)`; `dataclasses.fields(class_or_instance=release_file)`;
`inspect.isclass(object=command)`.

### C1 — `AdoptCommand.settings_writes` repeats `ReleaseCommand.recorded_source`'s read of the update settings
Severity: C
Location: `src/payload/scripts/framework_installer/adoption.py` § `AdoptCommand.settings_writes`
Defect: Its `try: framework_settings.read_settings(root=self.root, namespaces=(NAMESPACE_UPDATE,))` /
`except SettingsError: raise InstallerError(message=..., details=...) from None` is the block of
`commands.ReleaseCommand.recorded_source`, word for word. So `adopt` reads the update settings through two copies of
one conversion (`coding-standards.md` rules 9 and 10, "use inheritance to avoid duplication", "reusable units"). D7
cites that method as its pattern and the copy is five lines, so this is a C.
Proposed-edit: Move the try/except into `ReleaseCommand.update_settings(self) -> framework_settings.Settings`. In
`recorded_source`, replace the block with `value = self.update_settings().value(key=...)`. In `settings_writes`,
replace it with `settings = self.update_settings()`. This changes the structure of the code only, not its behaviour.

### D1 — `CandidateIndex` is a plain class that only holds data
Severity: D
Location: `src/payload/scripts/framework_installer/adoption.py` § `CandidateIndex`
Defect: Its `__init__` only assigns four fields, and a classmethod `read` builds it. The package already has a data
holder with a classmethod factory, `git.FrameworkSource` (with `of`), and that is a `@dataclass(frozen=True)`.
`tech-stack.md` prefers dataclasses for models.
Proposed-edit: Make it `@dataclass(frozen=True) class CandidateIndex` with the fields `candidates: Tuple[Candidate, ...]`,
`sources`, `blobs` and `matches`, and delete `__init__`. `read` passes `candidates=tuple(candidates)`.

## Residuals

None.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
