# DevOps / IaC verify: issue 209, implemented diff 678a13c..fee74db (PR 218)

Checked and clean, one line each:

- IaC: no CDK app, AWS resource or deploy stage is touched.
- E2E is automated. `test/e2e_installer/e2e_git_hooks.py` runs only children: `framework_install.py install`, the
  dispatcher started as `hooks.py selftest` `spawn` starts it, and plain `git`. It uses local paths and
  `pip --no-index`, and has no operator step. `.github/` has no diff in `678a13c..fee74db`.
- Verdict. `get-run 52954935867` gives `head_sha` fee74db5f154a8ff315d9a73e94da9c66c54ce22, base 678a13c0, `conclusion`
  success. `ci grep` shows `e2e_git_hooks.py ....` and `28 passed` in both `installer-e2e (ubuntu-latest)` and
  `installer-e2e (windows-latest)`, under the unchanged step `run_tests.py --workers 1 test/e2e_installer -o addopts=`.
  `report` needs `installer-e2e`, so the PR verdict carries it.
- Rollback. `framework_installer/commands.py` imports `setup_hooks` at module load. So an `apply` of a revert release
  that deletes `scripts/setup_hooks.py` still reaches `enable_tracked_hooks`. `enable` needs only `.githooks` to be a
  directory, which the bash files satisfy. The local value `.githooks` serves both implementations.
- `OwnCommand` now calls `FileWriter.write` directly instead of `write_all`. Its failure is unchanged:
  `naming_written` re-raises as-is when nothing was written, and `own` makes one write.
- Failure lines and remedy:
  - The setup step exits 1 and names the value and scope on standard error (`MESSAGE_STILL`, `MESSAGE_OUTRANKS`).
  - The installer turns that into a `WriteError`: `<reason>; the paths written before it follow`.
  - The gate prints `GIT HOOKS NOT ENABLED: <reason>. Run: <command>`, plus the `GIT HOOKS CANNOT RUN` interpreter
    line, into the session context. `SETUP_TIMEOUT_SECONDS` (15) is below the session-start
    `REGISTRATION_TIMEOUTS` (30).
  - The hook program keeps the bash texts, and maps a signal exit to 128+N.
- Promotion here:
  - The diff touches no `config/toolchain.json` path. `.githooks/*` and `scripts/setup-hooks.sh` are absent from the
    stat; `.gitattributes` and `docs/forLLMConsumption.md` are not in the manifest.
  - `scripts/toolchain_manifest.py` `LAYOUT` maps `src/payload/scripts/setup_hooks.py` through its `src/payload/`
    prefix row. The template's exact row matches nothing in the next release, so `files` drops
    `scripts/setup-hooks.sh`.
  - The map's `bash scripts/setup-hooks.sh` line stays true until then, because C6 keeps the script.

### C1 — The Q001 operator note has no carrier to the release step
Severity: C
Location: design.md § Operability "Q001"; PR 218 body
Defect: `framework_release.py notes` drafts the operator block as `- none` from first-parent commit titles
  (`docs/releasing.md` § The procedure, step 4). § Operability assigns the interpreter note to that block. Neither PR
  218's body nor issue 209's checklist names it: 4 of 6 items are ticked, and the two open items are the e2e check and
  the bash retirement.
Proposed-edit: Add to PR 218's body: "Operator action needed, for the release notes until Q001 is answered: the hooks
  start on `python`. A host where `python` is not a usable Python 3.9 or later cannot commit or push after the
  update, and the `git-hooks-path` session-start gate says so."

### Residuals (C, not this change)
- R1: Design C4 step 5 and `gate_git_hooks.run` hand on only the child's standard output for status 1. A setup child
  that dies on an exception other than `SetupHooksError` exits 1 (`python -c "raise ValueError('probe')"` gives
  `exit=1`), and its traceback goes to standard error, so the session context gets no line. Nothing has been observed;
  this is a ledger-row candidate.

Counts: 0 A, 0 B, 2 C (one a residual), 0 D.

CLEAN
