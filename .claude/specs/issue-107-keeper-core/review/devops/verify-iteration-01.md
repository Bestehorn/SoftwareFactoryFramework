# DevOps / IaC verify — issue #107 implementation, iteration 01

Lens: what the implemented diff (`git diff origin/main...HEAD` at 44324e3) does to CI, the end-to-end check and the
operation of a running keeper. IaC/CDK: nothing under `cdk/` changes. Rollback: `fleet.py` and `fleet_keeper/` are in
neither `config/toolchain.json` nor `framework_installer/layout.json` (UB-3), so removing the files is the rollback.

Checked, no finding:
- AC-5.8 / UB-6: `client-contract.yml` changes only `on.pull_request.paths`, which gain `src/payload/scripts/fleet.py`
  and `src/payload/scripts/fleet_keeper/**`; jobs, schedule, `if:` and concurrency are byte-identical.
  `SUITE_PATHS` matches them. The workflow is a project file: no `config/toolchain.json` row, no `templates/` copy.
- UB-4: the diff touches no `ci.yml`, `conftest.py`, `pytest.ini`, `installed_clone.py`, `ephemeral.py` or
  `e2e_session_hooks.py`.
- Collection: `test/e2e/pytest.ini` (`python_files = e2e_*.py`) collects `e2e_keeper.py`. Evidence: in
  `evidence/green/wave-5.txt`, `rootdir: ...\test\e2e`, `configfile: pytest.ini` and `1 passed`, and
  `test_the_e2e_group_collects_one_test_per_entry` is green in the same capture. The `e2e` job runs
  `run_checks.py --group e2e`, which is `run_tests.py test/e2e -o addopts=`, and `report` gates the job's result.
- Bounded: each subprocess has a timeout (git 60 s, `status` 60 s), the step-3 read has a deadline of 420 s, each pause
  is `Popen.wait(timeout=0.5)`, the stop wait is 360 s and the kill wait 60 s. The worst case is about 16 minutes,
  well under the job's default limit.
- Clean-up: the host root, `keeper.log` and the copied scripts all lie in the fixture's workspace.
  `provision`'s `finally` runs `delete_ephemeral` and then `remove_tree(workspace)`. The single assertion reads
  the log inside the test body, before teardown, and after the `with` has closed the log.
- POSIX stop path, checked by reading the code because the only capture is win32 and the branch is not pushed:
  `start_new_session=True` makes the keeper its own group leader. `send_signal(SIGTERM)` reaches `request_stop`, which
  `install_stop_handlers` registered. Between ticks `run()` reads the flag after every 0.5 s `Event.wait` slice.
  `shut_down` removes the heartbeat and writes `mode: stopped`. `ExitStack` then leaves the `fcntl.flock` lock, and
  the process exits 0 with no non-daemon thread left. The `finally` uses `os.killpg(pid, SIGKILL)` and
  `CREATE_NEW_PROCESS_GROUP`/`CTRL_BREAK_EVENT` only in their own platform branches. `--host-root` puts every keeper
  path under the workspace (`paths.HostPaths`), so nothing reaches `~/.sff` on the runner. The e2e job of the first
  CI run on the pushed SHA is the POSIX evidence.
- No Python 3.11+ API in `fleet_keeper/` or its tests (Grep: `fromisoformat`, `tomllib`, `ExceptionGroup`,
  `process_group=`, `onexc=` and similar find nothing). CI runs 3.10.
- `run_checks.py --group lint --group types --group security` in this worktree: `CHECK SUMMARY - 5 passed, 0
  failed`.
- Operability as § Operability states it: `fleet.py` sets `logging` to INFO on standard error. Start and stop are
  logged at INFO with `keeper_id`. These events are logged at WARNING:
  - failing ticks (with their errors, among them the wrapper's exit code and standard error), with `keeper_id`;
  - safe-mode entry and exit, with `keeper_id`;
  - discovery failures, the busy lock (naming the lock file, exit 75) and delegation;
  - per-project stage failures and a failed snapshot write.

  An escaped exception goes to `logger.exception` and exits 1. A `KeeperError` at start (config, directories, lock
  open, registry write) is logged detail by detail and exits 1. Exit codes are 0/1/2/75 as D14 says; `tick` exits 0
  only for a healthy tick. `status` takes no lock, exits 0 (1 with no host root) and reports
  `running`/`stale`/`stopped`/`absent` by the gates' heartbeat rule. A killed keeper's flock is released by the
  kernel.

## Findings

### C1 — A stop request during a tick is not read until the tick ends or reaches its deadline
Severity: C
Location: `src/payload/scripts/fleet_keeper/loop.py` § `WAIT_SLICE_SECONDS`, `Keeper._join_tick`; design.md § D14 step 9
Defect: The comment on `WAIT_SLICE_SECONDS` says "a stop request is read ... at least this often". But `_join_tick`
loops on `thread.is_alive()` and `tick.deadline_at` only and never reads `stop_requested`. So a SIGTERM during a tick
reaches the stop path only after the stage ends or the deadline passes (up to 300 s during a hung wrapper call), and
`shut_down` sets `expired` only on a thread that was already abandoned. AC-2.8 still holds: the tick thread starts no
further stage once the flag is set. The bound also matches D14's "at most the tick's remaining deadline", because K1's
one stage hands `tick.remaining()` to the forge call. Only the text overstates.
Proposed-edit: comment → "The longest single wait of the loop and the longest single join of the tick thread: between
ticks a stop request is read, and during a tick its deadline checked, at least this often; a tick running at a stop
request runs to its end or its deadline first, and the tick thread starts no further stage (design D14 step 9)."
D14 step 9 → "the stop path, once the running tick has ended or been abandoned: ...".

### C2 — The new trigger paths send keeper PRs into a shared concurrency group that cancels a pending run
Severity: C
Location: `.github/workflows/client-contract.yml` § `on.pull_request.paths` (design D16); design.md § Residuals
Defect: The job's `concurrency: {group: client-contract, cancel-in-progress: false}` is shared by every pull request.
GitHub's docs say: "By default, any existing `pending` job or workflow in the same concurrency group will be canceled
and the new queued job or workflow will take its place" (docs.github.com, "Control the concurrency of workflows and
jobs"). Once keeper PRs trigger the job (AC-5.8), take three keeper PRs pushed while one run is in progress: the second
PR's pending run is cancelled by the third, and its check reads `cancelled` until someone re-runs it. UB-6 freezes the
job, so the fix is not this change's.
Proposed-edit: design.md § Residuals add "client-contract's shared concurrency group cancels a pending keeper PR run
when another is queued; the job is frozen by UB-6: a findings-ledger row."

## Verdict

CLEAN

Findings: 0A, 0B, 2C, 0D
Verdict: READY
