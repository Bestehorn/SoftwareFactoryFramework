READY — CLEAN (0 A, 0 B)

# DevOps / IaC review — issue #94, iteration 2 (delta)

Scope: the changes in `git diff 7f9263f 26e9111` to `requirements.md`, `design.md` and `tasks.md`. Unchanged text is
not reviewed again. Not applicable still holds: no CDK, IAM, account, region or deploy stage is touched.

## Iteration-1 findings

### B1 — CLOSED
The proposed edit is in place at all three places:
- design § Testing Strategy, Subprocesses: each child "ends by itself within the test constant
  `CHILD_TIMEOUT_SECONDS`". A `_child` goes through `subprocess.run(timeout=...)`. The end-to-end holder's command
  and the AC-4.1 child "give up after the bound". The waiter runs as `run --timeout CHILD_TIMEOUT_SECONDS`. A test
  that starts a `Popen` child "kills and reaps, in a `finally` with a bounded `wait`, every child still running".
- design § End-to-end check, step 2: "with `run --timeout` at that bound".
- tasks.md T4, end-to-end bullet: "Every child is bounded and reaped as design § Testing Strategy states."

`_wait_until` is "a bounded poll in test code" (tasks.md conventions, unchanged), so every wait in the end-to-end row
is bounded. The holder's command is a grandchild of `suite_semaphore.py run`, which a kill of `run` does not reach.
It now ends by its own bound, so it cannot outlive a failed test. AC-5.3 is unchanged: on the success path the
release file is created once the announce line appears, so the waiter still exits 0 with `acquired`.

### C1 — CLOSED
T6 now reads "Push and open the PR. The PR's `ci` run for the head SHA is green in every job." In
`.github/workflows/ci.yml`, `name: ci`, and `on:` has `push: branches: [main]` and `pull_request:`, so the PR's
`pull_request` run is the one that carries the end-to-end row.

### C2 — CLOSED
design § Operability now says: "Rollback is a revert, released and promoted like the change. Until K1 (#107) or #90
imports the pair, nothing else depends on it. The reverted module ignores `waits.jsonl`, `waits.jsonl.1` and
`waits.lock`."

### C3 — CLOSED
The last bullet of design § Residuals now says: "Both work; doing neither fails
`test_an_installed_file_equals_its_source_at_the_release`." I checked the claim again:
- `scripts/toolchain_manifest.py` `LAYOUT` has the row `("src/payload/", "")`. `installed_files` maps every release
  source that no `not_installed` entry names.
- `config/toolchain.json` `not_installed` has no exact entry or pattern that matches
  `src/payload/test/test_suite_semaphore.py`. The `test_github_*`/`test_gitlab_*` patterns do not match it.
- So if the promotion does neither, `test/test_toolchain_integrity.py`
  `test_an_installed_file_equals_its_source_at_the_release` fails on `assert path.is_file()`.

## Changed text checked, no new A or B

- `--timeout 0` records `timeout` (D3): in `SuiteSlot.acquire`, `deadline` is `time.monotonic() + max(timeout, 0.0)`,
  and `now = time.monotonic()` runs after the first refused pass, before the `now >= deadline` raise. Setting
  `waited_from` right after `now` therefore comes before the raise. The CLI maps `SuiteSlotTimeout` to
  `EXIT_BUSY = 75`, so the AC-1.2 subprocess row asserts behaviour the code produces. CI will not go red because of a
  spec-to-code mismatch.
- The `acquired` record now sits outside the `try` (D3). An interrupt during the log-lock retries of that record
  (`WAIT_LOG_LOCK_ATTEMPTS = 20` × `WAIT_LOG_LOCK_POLL_SECONDS = 0.05`) leaves `acquire` with the slot taken and
  `__exit__` not run. The callers that exist today are `cmd_run` and `run_tests.py`, and in both of them the
  interrupt ends the process. The module already relies on the OS dropping a dead process's lock: `selftest` runs a
  dying-holder child that calls `os._exit(3)` while holding the slot. This changes nothing about operation.
- The log files are created with `mode=0o600` (D4). The default lock directory belongs to one user, so the writers
  are always the owner. On the shared-temp fallback, another user who opens `waits.lock` gets an `OSError`, which
  counts as the lock not being obtained. Opening `waits.jsonl` then fails too. The result is one warning and a lost
  record, while the slot is still taken (AC-1.8). This is the same failure mode § Operability already describes as
  "one warning per failed rotation or append".
- `test_concurrent_appenders_lose_no_record` was removed (AC-1.6 mapping, T4). That leaves one subprocess fan-out
  fewer for the runner and does not change what runs in CI. The AC-1.6 oracle belongs to the test-architect lane.
- The `_write_info` edit was dropped from D2 and T5. The `.info` text was already unchanged, so this has no deploy or
  runtime effect.
- The T6 checks are unchanged apart from the C1 wording, and they still require that every
  `test_suite_semaphore.py` row is reported passed with none skipped in the `verify` job's `tests` leg.

READY — CLEAN (0 A, 0 B)
