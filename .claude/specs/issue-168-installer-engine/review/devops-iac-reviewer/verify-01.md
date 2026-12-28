# DevOps / IaC review: issue #168 installer engine, VERIFY 01

Subject: head 60fb688 (PR 190) and CI run 52364002957, read through the wrapper. The change has no CDK or IaC.

Run 52364002957 completed with `failure`: 34 failures across 3 jobs, from 3 root causes (B1, B2, B3).
- installer-e2e (windows-latest): `8 passed in 33.54s`.
- installer-e2e (ubuntu-latest): `8 failed in 2.01s`.
- verify (types): `Found 1 error in 1 file`.
- verify (tests): `25 failed, 8057 passed`.
- report: `installer-e2e job: failure`, exit 1.

This run proves AC-11.4's second sentence. One red matrix leg makes `needs.installer-e2e.result` `failure` and the
verdict exits 1, and `fail-fast: false` let the Windows leg finish after the Ubuntu leg failed. There is no finding on
the other items checked:
- Least privilege holds: the workflow is `contents: read`, the new job uses `persist-credentials: false` and no secret.
- The job runs one command, and `run_tests.py` refuses `-x`.
- DL-011 holds: no CI leg runs the `e2e` group, and the tests log names neither `test/e2e` suite.
- Failures are observable: the engine logs its reasons, and `WriteError` names the paths written. `run_checks.py`
  relays framework-verify's stdout.
- Rollback works: `apply` runs only in a clean `framework-update-*` worktree, so discarding the worktree undoes it.

### B1 — The fixtures' `is_link` reads a Windows-only constant on every OS
Severity: B
Location: src/payload/test/framework_installer_fixtures.py § is_link; requirements.md AC-11.4
Defect: `is_link` evaluates `stat.IO_REPARSE_TAG_MOUNT_POINT`, which `stat` defines only on Windows. On Linux every
snapshot therefore raises `AttributeError: module 'stat' has no attribute 'IO_REPARSE_TAG_MOUNT_POINT'`. This one
cause produces three failures:
- all 8 end-to-end tests on ubuntu-latest fail;
- 23 of the 25 verify (tests) failures come from it;
- mypy reports `Module has no attribute "IO_REPARSE_TAG_MOUNT_POINT"  [attr-defined]`.
Material-because: AC-11.4 requires the end-to-end check to pass on the Ubuntu runner, and the pipeline is red there
(regression).
Proposed-edit: replace the function's last line with the narrowing that `framework_installer/paths.py` already uses
for the same test, which passes mypy in this run:
```
    if sys.platform == "win32":  # not os.name: mypy narrows on sys.platform; st_reparse_tag is Windows-only
        return path.lstat().st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
    return False
```
Also delete `ATTRIBUTE_REPARSE_TAG = "st_reparse_tag"`, whose only use is the replaced line.

### B2 — #99's runner guard fails on the new Windows leg, and no decision supersedes it
Severity: B
Location: test/cdk/test_boundaries.py § test_every_ci_job_runs_on_ubuntu_latest; issue-99-cdk-codebuild-runner
requirements.md UB-2; this spec's requirements.md AC-11.4 and decisions/decision-log.md
Defect: the rebase brought in the guard of #99's UB-2 ("every job of `.github/workflows/ci.yml` SHALL CONTINUE TO run
on `ubuntu-latest`"). It fails on `'installer-e2e': ['${{ matrix.os }}']`, a runner AC-11.4 requires. DL-011 records
the rebase's `test/e2e/` conflict but not this one.
Material-because: AC-11.4 contradicts an enforced unchanged-behaviour guard of a merged spec. `tests-must-not-fail.md`
allows changing that guard only through a spec change documented under `.claude/specs/`, so CI stays red until then.
Proposed-edit:
1. Append DL-012 to this spec's decision log: "AC-11.4's installer-e2e job runs on `${{ matrix.os }}` over the
   GitHub-hosted `ubuntu-latest` and `windows-latest`; it supersedes #99 UB-2's `ubuntu-latest` clause for that job
   only".
2. In the test, replace `expected = {job: [EXPECTED_RUNNER] for job in runners}` with
   `expected = {job: [MATRIX_RUNNERS.get(job, EXPECTED_RUNNER)] for job in runners}`.
3. Add `MATRIX_RUNNERS = {"installer-e2e": "${{ matrix.os }}"}`, citing DL-012, beside `EXPECTED_RUNNER`. Add the same
   citation to the docstring's UB-2 sentence.

The exception stays closed in two ways:
- `test/test_framework_install_ci_job.py` already pins that job's matrix to exactly
  `[ubuntu-latest, windows-latest]`;
- every other job moved to a `codebuild-…` label still fails the guard.

### B3 — The sha256sum oracle expects an unquoted name where GNU prints a quoted one
Severity: B
Location: src/payload/test/test_framework_installer_commands.py § test_sha256sum_check_reports_ok
(`SHA256SUM_OK_LINE`); requirements.md AC-2.3
Defect: on ubuntu-latest, `sha256sum --check` prints `'.claude/rules/house rules.md': OK` (verify (tests) log). The
test expects `.claude/rules/house rules.md: OK`, so it fails on the one OS where it must run `sha256sum`.
Material-because: this is a regression: the suite is red on Linux, and AC-2.3's `sha256sum` oracle cannot pass there
as written.
Proposed-edit: build each expected line as `SHA256SUM_OK_LINE.format(path=shlex.quote(path))`, with `import shlex`.
`shlex.quote` leaves the fixture's other names unquoted, since each holds only `[\w@%+=:,./-]`. It wraps
`.claude/rules/house rules.md` in single quotes, the form the log shows.

### C1 — The end-to-end check uses the same unquoted sha256sum oracle
Severity: C
Location: test/e2e_installer/e2e_installer.py § sha256sum_failures (`SHA256SUM_OK_LINE`)
Defect: it expects `{path}: OK`. It passes today only because no tracked file under `clients/`, `src/`, `templates/`
or `prompts/` has a space or a quote in its name (a Glob for those characters finds none).
Proposed-edit: in `sha256sum_failures`, use `SHA256SUM_OK_LINE.format(path=shlex.quote(path))`, as in B3.

### C2 — The entry script's usage text omits plan and apply
Severity: C
Location: src/payload/scripts/framework_install.py § module docstring
Defect: USAGE lists `install`, `verify` and `status` but not `plan` and `apply`. It also says "22 refused (install)",
yet `cli.EXIT_REFUSED` is also the refused status of `plan` and `apply` (`UpdateCommand.refusals`).
Proposed-edit: add the two USAGE entries
`python scripts/framework_install.py plan --release TAG [--source SOURCE]` and
`python scripts/framework_install.py apply --release TAG [--source SOURCE]`, each with its `summary` text. Change the
exit line to read `22 refused (install, plan, apply)`.

Verdict: FINDINGS (A=0, B=3)
