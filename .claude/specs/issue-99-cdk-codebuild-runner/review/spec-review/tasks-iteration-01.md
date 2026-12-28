# Spec review: issue #99, tasks iteration 01, lane spec-review (completeness and consistency)

Checked with no finding: every Created and Edited path of design.md § Files is in the `Files:` of one task (the five
`cdk/` stubs are also in their IMPL partner's `Files:`, as the preamble sanctions), no task writes outside that list
or writes a `config/toolchain.json` path (`.claude/rules/file-organization.md` is not listed); AC-1.1 to AC-8.6 and
UB-1 to UB-6 each appear in a TEST task's `Validates:`; every IMPL task depends on its TEST partner and no task on a
later wave; User Prompts equal requirements.md's byte for byte; F.1's two commands equal Operability "Deploy.".

## Findings

### B1 — F.1 runs the deploy and the e2e group through whatever `python` the shell resolves
Severity: B
Location: tasks.md § Verification F.1
Defect: F.1, run in a linked worktree, invokes `python scripts/suite_semaphore.py run -- python -m cdk.deploy deploy`
and `python scripts/run_checks.py --group e2e` by a bare `python`, while design.md § D1 says an agent runs
`python -m cdk.deploy` "using the venv's absolute interpreter (`per-worktree-venv.md` rule 2)" and every other task
names the absolute interpreter.
Material-because: unmaintainable-by-rule `.claude/rules/per-worktree-venv.md` (rule 2: "never by relying on an
activated environment"); and wrong-behaviour: D7's `--app` is `sys.executable -m cdk.app`, so a PATH interpreter
without aws-cdk-lib (this host's base `C:\Program Files\Python314`, the venv's `home`, holds `boto3` and no `aws_cdk`)
passes the deploy command's own imports and fails every entry by its `token-stack` step.
Proposed-edit: F.1's prose becomes "after the merge, in a linked worktree of merged main, each `python` below being
its venv's absolute interpreter (D1), once the operator has saved the token (DL-011): the deploy, then
`test/e2e/e2e_runner_deployed.py` through the e2e group (DL-007); CI holds no AWS access." The commands stay as
written, so F.1 still matches Operability "Deploy." ("in the venv"). Net -13 bytes.

### C1 — Four wave-2 reds are a `KeyError` or `FileNotFoundError`, not an assertion
Severity: C
Location: tasks.md § preamble; § Wave 2 T2.1, T2.2, T2.3; § Wave 3 T3.2
Defect: Only T2.1's stack tests and T3.2 first assert that what they read exists. T2.2's tests index the fixture's
`Template`s by stack id, which T2.1's stub app leaves empty; T2.1's AC-8.2 test reads `cdk.json` (T2.6); T2.3's AC-8.6
test reads the template (T2.7). Their Done-when says "red on assertions".
Material-because: not material: `red_for_right_reason.py` `RIGHT_REASON_RE` accepts any `FAILED ...::` line, so the
run is not refused; the tests miss their own Done-when.
Proposed-edit: the preamble's "A TEST task's stub holds only the names its tests import." becomes "A TEST task's stub
holds only the names its tests import; a test first asserts that what it reads exists."; delete T2.1's ", each first
asserting that the stacks it reads exist" and T3.2's ", each first asserting that `test/e2e/pytest.ini` exists".
Net -61 bytes.

### C2 — T3.1's stub lacks the two names its `main` tests replace
Severity: C
Location: tasks.md § Wave 3 T3.1
Defect: The `main` tests replace `cdk.deploy.load_accounts` and `cdk.deploy.find_token_file` (design.md § Testing
Strategy "Fakes", Correctness Properties AC-6.6); a stub holding only `app_command`, `run` and `main` has neither, so
`monkeypatch.setattr` raises `AttributeError` before any assertion.
Material-because: not material (the test still fails); it misses the Done-when "red on assertions".
Proposed-edit: "Stub `cdk/deploy.py`: `app_command`" becomes "Stub `cdk/deploy.py`: both replaced `cdk.deploy` names
imported, `app_command`". +43 bytes, inside C1's cut.

### C3 — T4.1's `Depends:` contradicts its own "after T4.2 to T4.5"
Severity: C
Location: tasks.md § Wave 4 T4.1
Defect: T4.1 is wave 4's TEST task and the preamble runs TEST tasks first. Its text says it runs "after T4.2 to T4.5",
but its `Depends:` names T1.4, T2.6, T2.7, and no wave-4 IMPL task depends on it. A dispatch by `Depends:` would
inspect documents that do not exist yet.
Material-because: not material (the verifier reports the missing documents and the inspection runs again).
Proposed-edit: delete " — after T4.2 to T4.5"; "Depends: T1.4, T2.6, T2.7." becomes "Depends: T4.2, T4.3, T4.4,
T4.5." (the earlier waves are done before wave 4 starts). Net -17 bytes.

### C4 — Wave 2's red run needs aws-cdk-lib before T2.6 declares it
Severity: C
Location: tasks.md § Wave 2 (its opening line), T2.6
Defect: T2.1's stub and T2.2's tests import `aws_cdk` in the red run, which comes before T2.6's extra and install.
This works today only because the worktree venv already holds `venv/Lib/site-packages/aws_cdk`. A venv rebuilt from
`.[dev]` before T2.6 would make the red a collection `ModuleNotFoundError`, which `red_for_right_reason.py` refuses.
Material-because: not material today; a risk for a rebuilt venv.
Proposed-edit: append ", and the venv's aws-cdk-lib" to the wave-2 line "The red run needs T2.1's `cdk/app.py` stub,
which wave 1's fixture imports". +28 bytes, inside C1's cut.

### C5 — T1.1 writes five files
Severity: C
Location: tasks.md § Wave 1 T1.1
Defect: T1.1 writes `test/cdk/conftest.py`, `test/cdk/test_accounts.py` and three stubs, but
`.claude/specs/_workflow/phases/spec-phase-tasks.md` "Size" allows one to three files per task.
Material-because: not material (three of the five are stubs).
Proposed-edit: move `test/cdk/conftest.py` with its clause, and the `cdk/__init__.py` stub, into T1.2's text and
`Files:`. T1.1 and T1.2 are wave 1's TEST tasks and are dispatched together. Byte-neutral.

### D1 — T4.5's Done-when reads as if the template must still be listed
Severity: D
Location: tasks.md § Wave 4 T4.5
Defect: Wave 2's commit tracks the template, so in wave 4 `git status --porcelain -- credentials/` lists only
`credentials/README.md`.
Material-because: not material (wording).
Proposed-edit: "the status lists nothing under `credentials/` but `credentials/README.md`:". Net -10 bytes.

### D2 — T1.2's "beside it" reads as a file to write
Severity: D
Location: tasks.md § Wave 1 T1.2
Defect: "`test/test_toolchain_integrity.py` beside it (UB-5)" names an existing test that T1.2 runs. It does not
write that file.
Material-because: not material (wording).
Proposed-edit: "the unchanged `test/test_toolchain_integrity.py` (UB-5)". +4 bytes.

All edits together: -26 bytes, so tasks.md stays under its 15,000-byte cap.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
