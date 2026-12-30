# Spec review, iteration 01: issue 209 (completeness and internal consistency)

### A1: Deleting the template while three live files still name it turns `test/test_layout.py` red
Severity: A
Location: design.md § C6 Removal ("Two things stay as they are until the promotion run")
Defect: `test_every_framework_path_named_in_a_live_file_exists` requires every `templates/...` path that a tracked, non-historical, non-toolchain file names to exist (`live_text_files`, `FRAMEWORK_PATH`, `resolves`). After the deletion, `config/toolchain.json` (`files` entry `scripts/setup-hooks.sh`), the `scripts/toolchain_manifest.py` `LAYOUT` row and the `test/test_toolchain_manifest.py` `MAPPING` row still name `templates/setup-hooks.sh.template`. C6 and DL-012 keep all three until the promotion run.
Material-because: regression. The change cannot be green as written, and removing the rows instead fails `test_regenerating_the_committed_manifest_reproduces_it` (DL-012).
Proposed-edit: add to § Testing Strategy "Existing tests that change": "`test/test_layout.py` `resolves`: a token that `config/toolchain.json` `files` maps as a source also resolves. The pinned release holds it, which `test_toolchain_integrity.py` checks, so the manifest, the `LAYOUT` row and the `MAPPING` row may name the template until the promotion run drops them." End the C6 "Two things stay" paragraph with: "`test/test_layout.py` accepts their references (§ Testing Strategy)."

### B1: The lock-project migration runs the previous release's engine, so the AC-4.3 example tests a path the update does not take
Severity: B
Location: design.md § Operability "Release and promotion", first bullet; § Correctness Properties AC-4.3
Defect: Steps 4 and 5 of `prompts/update.txt` run the project's installed `python scripts/framework_install.py plan` and `apply`, and C5 leaves them unchanged. On the migrating update that is the pre-#209 engine, so "Then it runs the setup step" is false: the value resolves only through step 3's run from `<staging>`. The AC-4.3 example runs this checkout's `apply`, and that `apply` calls `enable` itself, so the example passes no matter what step 3 does.
Material-because: AC-4.3 is not tested along the path an update run takes.
Proposed-edit: Operability bullet 1: "In a lock project, the update's `plan` and `apply` are the project's installed engine of the previous release, which runs no setup step. `apply` replaces `.githooks/*`, adds `scripts/setup_hooks.py` and the gate, and removes `scripts/setup-hooks.sh` (`remove`, or `changed since install` when edited, for the merge in step 5). The value resolves because step 3 ran the setup step from `<staging>`. From the next update on, `apply` runs it itself (C3)." AC-4.3 property: "A fixture release with bash hooks and a `scripts/setup-hooks.sh` row is installed and committed, and its local value is unset. In the update worktree the test runs `python <checkout>/src/payload/scripts/setup_hooks.py`, as step 3 does, and the listing then ends with `local .githooks`. `apply` of a release with the checkout's hooks then leaves the template bytes in `.githooks/` and no `scripts/setup-hooks.sh`."

### C1: The gate judges a directory that lies below another tree's top
Severity: C
Location: design.md § C4 `run` steps 1 and 2
Defect: Step 1 accepts any directory inside a work tree. `hooks.py selftest` builds its scratch project under `tempfile`'s directory. The scoped temp of `no-environment-vars.md` places that directory in `<tree>/tmp/os-temp`, so `rev-parse --show-toplevel` answers with the enclosing tree. `framework_root` (no `.git` in the scratch project) is then the scratch project itself, and step 2 prints the failure line before any judgement. That breaks AC-2.3 where the enclosing value resolves, and it breaks UB-11's premise.
Proposed-edit: step 1: "When `lib._git(["rev-parse", "--show-toplevel"], ctx.project_dir)` is None or names a directory other than `ctx.project_dir`, it returns `lib.allow()` (UB-11)." (`install` already refuses a root that is not the top level.)

### C2: UB-7 and UB-8 bind "the setup step", but the design limits the bit and the notes to some of its callers
Severity: C
Location: requirements.md § UB-7, § UB-8; design.md § C2 `session_start`, § C3 "Output"
Defect: `install` and `apply` print no note, and `--session-start` sets no bit (AC-2.2). Read literally, UB-7 and UB-8 are contradicted by two of the step's four callers.
Proposed-edit: UB-7, last sentence: "The setup step SHALL CONTINUE TO set their executable bit on a POSIX file system, except when the session-start gate runs it (AC-2.2)." UB-8, second and third sentences: "...its command line SHALL CONTINUE TO note..."

### C3: The setup step's mode reader accepts a mode that `install_mode` refuses
Severity: C
Location: design.md § C2 `no_commit`
Defect: Any text `mode` reads as "not no-commit", while `install_mode._recorded_mode` refuses a mode outside `MODES`. DL-008 records the two readers as held equal.
Proposed-edit: "For a JSON object whose `mode` is one of `install_mode.MODES`, it is `mode == "no-commit"`. Anything else raises `ModeRecordError`, naming the record."

### C4: The AC-4.2 oracle forbids the string that the AC-4.3 fixture must hold
Severity: C
Location: design.md § Correctness Properties AC-4.2 and AC-4.3; § Acceptance Criteria Mapping AC-4.3
Defect: "No file under ... `src/` holds `scripts/setup-hooks.sh`" also covers `src/payload/test/test_framework_installer_commands.py`, which holds the AC-4.3 fixture's `scripts/setup-hooks.sh` row. AC-4.2 itself names only messages that programs under `src/` print.
Proposed-edit: "No file under `prompts/`, `clients/` or `templates/`, and none under `src/` outside `src/hooks/tests/` and `src/payload/test/`, holds `scripts/setup-hooks.sh`, except `update.txt`, where only the obsolete-file sentence holds it."

### C5: The AC-1.5 oracle fails on the Part 11 text that C5 plans
Severity: C
Location: design.md § Correctness Properties AC-1.5; § C5 row "Part 11 item 3"
Defect: "Every sentence that names it also names who runs it" fails on the planned sentence "`python scripts/setup_hooks.py` exited 0".
Proposed-edit: C5 row "Part 11 item 3": "the setup agent's run of `python scripts/setup_hooks.py` in Part 2.3 exited 0".

### D1: DL-004 cites the wrong unchanged-behaviour id
Severity: D
Location: decisions/decision-log.md § DL-004 Driver
Defect: DL-004 cites UB-2 for the relative `.githooks`, but requirements.md numbers that clause UB-6.
Proposed-edit: the log is append-only, so the next entry that cites DL-004 names UB-6.

Residuals: none.

Verdict: NOT-READY, A 1, B 1, C 5, D 1
NOT-CLEAN (1 A, 1 B)
