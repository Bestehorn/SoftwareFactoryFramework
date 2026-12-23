NOT-READY — NOT-CLEAN (0 A, 1 B)

# DevOps / IaC review — issue #94, iteration 1

Not applicable: no CDK, IAM, account, region or deploy stage is touched.

## Checked and clean

- E2E in CI: CLEAN. `pyproject.toml` `testpaths` includes `src/payload/test`. The `verify` matrix has `tests`, and `run_checks.py` `CHECKS` (`tests`/`pytest`) runs `scripts/run_tests.py --workers auto --coverage --junit reports/junit.xml` with no path, so the whole testpaths set runs. `-ra` lists skips, and the junit file is uploaded as `checks-tests`.
- No queueing behind the runner's own slot: CLEAN. The whole-suite run holds a slot in the default lock directory (`run_tests.py` `needs_slot`). Every child gets `--lock-dir`, and the autouse fixture guards `default_lock_dir`, so no child can wait on that slot.
- Reaching projects: CLEAN. Setup copies `src/payload/scripts/suite_semaphore.py` to `scripts/`, and `prompts/update.txt` item 7 installs it. The manifest maps `scripts/suite_semaphore.py` to it. Only this module and its installed copy use `_try_lock`/`_unlock`; the other hits are two dated reports and the spec. `test/test_toolchain_manifest.py` lists the release tag with `git ls-tree`, never the working tree, so the new test file cannot turn this PR red.
- Failed log write is observable: CLEAN. Nothing configures logging (`src/payload/scripts/run_tests.py` has no `logging` import), so `lastResort` writes the warning to stderr.
- Disk use: CLEAN. Two generations at `WAIT_LOG_MAX_BYTES`. § Residuals already states the Windows growth past the cap while a reader holds the file open.

## Findings

### B1 — Concurrent subprocess children are neither bounded nor cleaned up when a test fails
Severity: B
Location: design.md § Testing Strategy (Subprocesses) and § End-to-end check; tasks.md T2 (`test_a_held_lock_refuses_another_process_at_once`) and T4 (the end-to-end row)
Defect: Only `_child`, a `subprocess.run` with a timeout, is bounded. The rest is not:
- The end-to-end holder's command "waits for a release file" with no bound.
- The waiter starts without `--timeout`, so its `acquire` has `deadline = None` and polls every `POLL_SECONDS` forever.
- The AC-4.1 child waits for the parent's `unlock` with no bound.
- No text kills a `Popen` child that is still running when the test ends.

If the test fails before it creates the release file, these processes outlive the test:
- `Popen.wait`/`communicate` with a timeout leave the child running: "The child process is not killed if the timeout expires" (docs.python.org/3/library/subprocess.html).
- Killing `suite_semaphore.py run` does not reach the command that `cmd_run` started with `subprocess.call`: "Any children of the process are inherited by init" (man7 _exit(2)).

Material-because: wrong-behaviour. A failing run of the end-to-end row, on the CI runner or in the Windows local suite that design § End-to-end check names, leaves a holder command and a waiter running with no bound. Nothing in the pipeline catches them: the dev extra has no pytest-timeout, and the `verify` job has no `timeout-minutes`.
Proposed-edit: in design.md § Testing Strategy, replace the Subprocesses bullet's first sentence with: "Children are `sys.executable` and each ends by itself within the test constant `CHILD_TIMEOUT_SECONDS`. A `_child` goes through `subprocess.run(timeout=...)`. A child that waits for a signal file (the end-to-end holder's command, the AC-4.1 child) gives up after the bound. The end-to-end waiter runs as `run --timeout CHILD_TIMEOUT_SECONDS`. A test that starts a child with `Popen` kills and reaps, in a `finally` with a bounded `wait`, every child still running." In § End-to-end check step 2, write "The waiter starts while the slot is held, with `run --timeout` at that bound." In tasks.md T4, end the end-to-end bullet with "every child is bounded and reaped as design § Testing Strategy states." AC-5.3 is unchanged: the waiter still exits 0 with outcome `acquired`.

### C1 — T6 "Push" names no run that would start
Severity: C
Location: tasks.md T6
Defect: `ci.yml` `on:` runs on `push` to `main` and on `pull_request` only. A branch push starts no run. The `verify` run that carries the end-to-end row is the PR's `pull_request` run, which checks out the PR merge ref.
Proposed-edit: "Push and open the PR. The PR's `ci` run for the head SHA is green in every job."

### C2 — The rollback statement leaves out how a revert takes effect and what it leaves behind
Severity: C
Location: design.md § Operability
Defect: "Rollback is a revert" does not say two things:
- A revert reaches the installed `scripts/suite_semaphore.py` and projects only through a release and promotion (`config/toolchain.json` `files`).
- Files the change leaves behind do not matter: the current module reads only `cap`, `slot-<n>.lock` and `slot-<n>.info` (`configured_cap`, `SuiteSlot._lock_path`/`_info_path`, `holders`).
Proposed-edit: "Rollback is a revert, released and promoted like the change. Until K1 (#107) or #90 imports the pair, nothing else depends on it. The reverted module ignores `waits.jsonl`, `waits.jsonl.1` and `waits.lock`."

### C3 — The promotion residual leaves out that both choices work and what catches an omission
Severity: C
Location: design.md § Residuals (last bullet)
Defect: `toolchain_manifest.py` lives at `scripts/toolchain_manifest.py`, a repository tool, and its `LAYOUT` row `("src/payload/", "")` maps the module to `test/test_suite_semaphore.py`. Both choices work:
- If it is installed there, `ROOT = parents[1]` resolves to the repository root, so `SCRIPT` is the installed `scripts/suite_semaphore.py` and the UB-5 child finds `scripts/run_tests.py`.
- If the promotion neither lists nor installs it, `test/test_toolchain_integrity.py` `test_an_installed_file_equals_its_source_at_the_release` fails on the promotion PR.
Proposed-edit: append "Either choice works, since `ROOT` resolves the installed `scripts/` at `test/`. A promotion that does neither fails `test_an_installed_file_equals_its_source_at_the_release`."

NOT-CLEAN (0 A, 1 B)
