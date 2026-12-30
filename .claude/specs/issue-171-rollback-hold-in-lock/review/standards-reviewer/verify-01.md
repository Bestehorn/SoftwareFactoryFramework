# Standards review — VERIFY pass 01 (issue #171, implemented diff `origin/main...HEAD` over src, clients, docs, test)

### B1 — `verifying.history_key` is a verbatim copy of `lock._release_key`, both added by this change
Severity: B
Location: `src/payload/scripts/framework_installer/verifying.py` § `history_key`, `check_history`;
`src/payload/scripts/framework_installer/lock.py` § `_release_key`
Defect: The diff adds the guarded tag-key function twice, with the same body and the same docstring: once as
`lock._release_key` (used by `_in_tag_order` and `held_after`) and once as `verifying.history_key` (used only by
`check_history`). `verifying.py` imports `framework_update_check`, `InstallerError`, `MESSAGE_NOT_RELEASE_TAG` and
`TagKey` only to feed the copy, although it already imports from `framework_installer.lock`.
Material-because: unmaintainable-by-rule `design-principles.md` (2, "reuse before adding new abstractions") and
`coding-standards.md` (10, reusable units). One rule (which tags order, and the error a non-tag raises) now lives in
two places, so changing one makes `verify`'s history half drift away from the hold order that `apply` and `rollback`
write.
Proposed-edit: In `lock.py`, rename `_release_key` to `release_key` and update its call sites in `_in_tag_order` and
`held_after`. In `verifying.py`:
- delete `history_key`;
- replace `from framework_installer.lock import MESSAGE_NOT_RELEASE_TAG, Lock, TagKey` with
  `from framework_installer.lock import Lock, release_key`;
- delete `import framework_update_check` and `from framework_installer.errors import InstallerError`;
- in `check_history`, write `if release_key(tag=lock.release_tag) >= release_key(tag=previous):`.

No test names either function: a Grep of `src/payload` for `history_key|_release_key` matches only these two modules.

### C1 — `recorded_release` repeats `lock_holds`'s guarded parse of the same lock JSON
Severity: C
Location: `framework_installer/commands.py` § `recorded_release`; `framework_update_check.py` § `lock_holds`
Defect: Both decode the installer lock's bytes, run `json.loads` under `except (ValueError, RecursionError)` and check
for a dict. The inline guarded parse follows `framework_update_check.read_record`, so it conforms. A
`framework_update_check` reader of the lock's `release_tag` next to `lock_holds` would put the lock-JSON reading in one
module. Not gating.

### C2 — the new ledger row "update check read_record" cites DL-007; the decision it records is DL-008
Severity: C
Location: `docs/findings-ledger.md` § row `update check read_record`
Defect: DL-007 makes `is_release_tag` public. DL-008 is the entry that leaves `read_record`'s `_is_release_tag`
unguarded, and its Evidence names this row. The row's pointer resolves through DL-008's back-reference.
`issue-filing-discipline.md` allows rows to be written only with `memory_compile.py ledger add`, so this is no hand
edit. Noted only.

### C3 — one positional stdlib call that takes a keyword, in a test
Severity: C
Location: `src/payload/test/test_framework_installer_verifying.py` § the `Lock` `holds` field check
(`dataclasses.fields(lock_module.Lock)`)
Defect: `dataclasses.fields` accepts `class_or_instance=`. `coding-standards.md` rule 4 wants named parameters, but the
codebase's tests already call it positionally (`test_github_api_claim_label.py`, `dataclasses.fields(claimer)`), so the
convention is ambiguous. `class_or_instance=lock_module.Lock` would be the strict form.

### D1 — two `MESSAGE_NOT_RELEASE_TAG` constants with different texts in one package
Severity: D
Location: `framework_installer/git.py` (`"{tag} is not a release tag"`, imported by `commands.py`) and
`framework_installer/lock.py` (`"{tag!r} is not a release tag"`, new)
Defect: The same name with different text makes a reader check which module's constant a call site imports. A
distinct name for the lock's (for example `MESSAGE_HOLD_NOT_RELEASE_TAG`) removes the ambiguity. If B1 is applied,
`lock.py` is its only user.

## Conformant (checked, no finding)

- JSON fields go through constants in shipped code and tests (`FIELD_HELD_RELEASES`, `FIELD_RELEASE_TAG`, `FIELD_*`
  of the e2e lock).
- Imports are absolute, and the sibling-script import (`import framework_update_check`) follows design D9.
- No `print`, `os.path`, `os.environ` or env-var fallback was added.
- Named parameters are used at every project call site. The positional calls left are positional-only builtins and
  `str`/`list`/`dict` methods, `pytest.param`, and the commented `dataclasses.replace`.
- New errors are raised as `InstallerError` kinds with `details` (`RollbackCommand.restore` passes `details=reasons`).
  No new exception class was added.
- `pathlib` is used throughout. A Grep for lines over 120 columns in every changed Python file matches none.
- No post-3.9 API (`strict=`, `pairwise`, `kw_only`, `slots=`, `match`, `X | None`) appears in the added lines.
- Shipped code imports only the standard library (`json`, `dataclasses.replace`), with no `pyproject.toml` change.
- No toolchain path is in the diff: `config/toolchain.json` lists only `.claude/specs/_workflow/` under specs, and
  none of `.claude/commands/framework-update.md`, `scripts/framework_update_check.py` or the other installed copies
  changed.
- `docs/forLLMConsumption.md` is 20,834 bytes, under its 40,000-byte cap.
- The paragraph is in both client files as design D8 decides. The `_is_release_tag`/`is_release_tag` pair is DL-007
  and DL-008. `COMMIT_TIMEOUT_SECONDS` mirrors `HOOKED_GIT_TIMEOUT_SECONDS`, following the existing
  `FETCH_TIMEOUT_SECONDS` precedent.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
A+B = 1
