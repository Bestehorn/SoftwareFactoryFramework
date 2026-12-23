# Design — issue #94: log suite-slot waits and export the slot lock primitive

Tier: M. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-001, DL-002) and the seven
decisions of the conductor's design brief, cited below as "brief 1" to "brief 7".

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — the operator
>
> `/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
> `.claude/agents/issue-work-orchestrator.md`. The run selected issue #94
> (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/94) after #96 closed. The issue body is the ask.
>
> ## 2026-12-23 — the orchestrator
>
> Selected #94 from a fresh snapshot. It has no open blocked-by edge, it unblocks K1 (#107), and it needs nothing
> from the operator, unlike #99 (the CodeBuild runner role) and #100 (a token scope). I claimed it, classified it
> tier M as its body states, and derived the spec from the issue body and the current `suite_semaphore.py`.

## Overview

`SuiteSlot.acquire` keeps its loop. It notes the monotonic time at which the first refused pass returned. When the
wait ends (a slot taken, `SuiteSlotTimeout`, or any other exception), it builds one record and passes it to
`_append_wait_record`. That function takes the log lock (`waits.lock`) with the public `try_lock`, rotates the log if
it is at or over the cap, appends one line with one `os.write`, and unlocks. Every failure on that path becomes a
logged warning. The slot is what matters, which is how `_write_info` already treats its `.info` file. The private
`_try_lock`/`_unlock` become `try_lock`/`unlock`: keyword-only, with the same behaviour. Only
`src/payload/scripts/suite_semaphore.py` changes. The new test module pins today's behaviour first.

## Design

### D1 — The lock pair (brief 1)

```python
def try_lock(*, fd: int) -> bool: ...   # one non-blocking attempt on the first byte; False when another holds it
def unlock(*, fd: int) -> None: ...     # releases that byte; an OSError is swallowed
```

- The bodies are today's `_try_lock`/`_unlock`. `fd` becomes keyword-only (`coding-standards.md` rule 4). Each call
  reads `sys.platform == "win32"` and imports `msvcrt` or `fcntl` inside its branch, as today. That is the seam the
  injection tests use. `_IS_WINDOWS` stays unused by the pair, as today.
- Windows: `msvcrt.locking` locks "from the current file position for nbytes bytes", and with `LK_NBLCK`, "If the
  bytes cannot be locked, OSError is raised" (docs.python.org/3/library/msvcrt.html). Hence the seek to 0 and the
  `False` on `OSError`. Elsewhere: `flock` with `LOCK_NB` fails with `EWOULDBLOCK` when the file is locked. The lock
  belongs to the open file description and is released "when all such file descriptors have been closed" (man7
  flock(2)), which is why a dead holder's slot frees itself (UB-4).
- On Windows the pair's lock is mandatory for other handles (DL-002). The pair therefore only locks dedicated lock
  files (`slot-<n>.lock`, `waits.lock`), never a file that another process reads. The module docstring's `USAGE` gets
  the line `from suite_semaphore import try_lock, unlock` and that sentence.
- `_try_lock` and `_unlock` are deleted. A grep of the worktree finds them only in this module, in its installed
  copy `scripts/suite_semaphore.py` (replaced at promotion), and in the dated reports
  `docs/reports/fleet-keeper-design-2026-12-04.md` and `docs/reports/fleet-implementation-plan-2026-12-20.md`. The
  reports stay as written.
- Callers: `SuiteSlot.try_acquire` (`try_lock(fd=fd)`), `SuiteSlot.release` (`unlock(fd=fd)`), `holders` (both), and
  `_append_wait_record` (both).

### D2 — Constants and the logger (brief 2, 3, 4)

```python
WAIT_LOG_FILENAME = "waits.jsonl"
WAIT_LOG_PREVIOUS_FILENAME = "waits.jsonl.1"
WAIT_LOG_LOCK_FILENAME = "waits.lock"
WAIT_LOG_MAX_BYTES = 1024 * 1024        # one MiB: at or over it, the log is rotated before an append
WAIT_LOG_LOCK_ATTEMPTS = 20             # with the poll below, a log-lock bound of about one second
WAIT_LOG_LOCK_POLL_SECONDS = 0.05
FIELD_AT, FIELD_LABEL, FIELD_WAITED_SECONDS, FIELD_OUTCOME, FIELD_PID = "at", "label", "waited_seconds", "outcome", "pid"
OUTCOME_ACQUIRED, OUTCOME_TIMEOUT, OUTCOME_INTERRUPTED = "acquired", "timeout", "interrupted"
UTC_STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
BINARY_FLAG = getattr(os, "O_BINARY", 0)
logger = logging.getLogger(name="suite_semaphore")
```

- The final code writes one assignment per constant. Functions read these constants as module globals at call time,
  so tests can patch them. Every new or edited call passes its arguments by name where the callee accepts keywords
  (`coding-standards.md` rule 4). `os.write`, `os.lseek`, `time.sleep`, `msvcrt.locking`, `fcntl.flock` and `getattr`
  take positional arguments only. `date.strftime` is positional-only in the type stubs `mypy src` checks against
  (`Unexpected keyword argument "format"`), so it is called positionally too.
- The logger has a fixed name, so it is the same whether the file is imported (`run_tests.py`) or run as `__main__`.
  `github_wrapper.py` names its logger the same way. Neither the CLI nor `run_tests.py` configures logging, so a
  warning reaches stderr through `logging.lastResort`: "a StreamHandler writing to sys.stderr with a level of
  WARNING, and is used to handle logging events in the absence of any logging configuration"
  (docs.python.org/3/library/logging.html).

### D3 — Timing a wait (`SuiteSlot.acquire`, `SuiteSlot._record_wait`; brief 2)

- Today's deadline, loop, and announce and sleep calls move unchanged, in text and order (UB-3), into
  `_poll_until_taken(self, *, wait: _Wait) -> None`, which keeps `acquire` under the mccabe bound. `_Wait` is a plain
  class with one slot, `started: float | None`. It is not a dataclass, because `@dataclass` resolves a string
  annotation through `sys.modules` and would break a loader that executes the file unregistered. The loop sets
  `wait.started` to its `now` on the first iteration, which is when the first refused pass returned. It is assigned
  right after `now = time.monotonic()`, before the deadline check, so a `--timeout 0` wait records `timeout`.
- `acquire` calls `_poll_until_taken` inside a `try`. Both handlers record, then re-raise with a bare `raise`:
  - `except SuiteSlotTimeout` records `OUTCOME_TIMEOUT`.
  - `except BaseException` records `OUTCOME_INTERRUPTED`. The expected case is a `KeyboardInterrupt` in `time.sleep`.
- After the `try` statement and today's `self.index is None` check, `acquire` records `OUTCOME_ACQUIRED`, then
  returns the index. Outside the `try`, an interrupt during the log-lock retries of that record cannot add a second
  record.
- `_record_wait(self, *, wait: _Wait, outcome: str) -> None` returns at once while `wait.started` is None. So a
  first-pass slot writes no record and no file (AC-2.1), and neither does an exception that escapes the first pass
  (AC-2.2). Otherwise it builds `{FIELD_AT: datetime.now(tz=timezone.utc).strftime(UTC_STAMP_FORMAT), FIELD_LABEL:
  self.label, FIELD_WAITED_SECONDS: time.monotonic() - wait.started, FIELD_OUTCOME: outcome, FIELD_PID:
  os.getpid()}` and calls `_append_wait_record(lock_dir=self.lock_dir, record=...)`. The log-lock retries are
  `_take_log_lock(*, fd)`.
- `try_acquire`, `release`, `__enter__` and `__exit__` write nothing new. A direct call to `try_acquire` is one pass,
  never a wait.

### D4 — Appending (`_append_wait_record`, `_rotate_wait_log`; brief 3, 4, 5)

`_append_wait_record(*, lock_dir: Path, record: Mapping[str, object]) -> None` runs these steps. `Mapping` comes from
`collections.abc`, as `test_run_checks.py` imports `Sequence`.

1. `line = (json.dumps(obj=record) + "\n").encode(encoding="utf-8")`. With its default `ensure_ascii=True`,
   `json.dumps` escapes "all incoming non-ASCII and non-printable characters", and it always escapes the control
   characters U+0000 to U+001F (docs.python.org/3/library/json.html). A label can therefore neither add a line nor
   forge a record.
2. Open `waits.lock` with `os.open(path=..., flags=O_RDWR | O_CREAT, mode=0o600)` and call `try_lock` up to
   `WAIT_LOG_LOCK_ATTEMPTS` times, with `time.sleep(WAIT_LOG_LOCK_POLL_SECONDS)` between attempts. An `OSError` while
   opening the file counts as the lock not being obtained.
3. If the log lock is held, call `_rotate_wait_log(lock_dir=...)`:
   - It runs `os.stat(path=...)` on `waits.jsonl`. At or over `WAIT_LOG_MAX_BYTES`, it calls
     `os.replace(src=..., dst=...)` from `waits.jsonl` to `waits.jsonl.1`. On POSIX this replaces an existing file
     atomically: "If dst exists and is a file, it will be replaced silently ... the renaming will be an atomic
     operation" (docs.python.org/3/library/os.html#os.replace).
   - A missing log is not rotated.
   - Any other `OSError` is logged as a warning naming `waits.jsonl` and the error, and the append continues into the
     current log. On Windows the rename fails while another handle holds either file open.
   - If the log lock is not held, there is no rotation.
4. Append: `os.open(path=..., flags=O_WRONLY | O_APPEND | O_CREAT | BINARY_FLAG, mode=0o600)` on `waits.jsonl`, one
   `os.write(fd, line)`, then `os.close(fd=...)`.
   - On POSIX, "The adjustment of the file offset and the write operation are performed as an atomic step" (man7
     write(2)) (a local filesystem; open(2) excludes NFS). On Windows the CRT seeks and then writes (DL-002), and the
     log lock is what serializes those steps.
   - `BINARY_FLAG` is needed because "on Windows adding O_BINARY is needed to open files in binary mode"
     (docs.python.org/3/library/os.html#os.open).
   - A short write is not retried. On POSIX a short write (write(2): insufficient space) leaves a fragment with no
     LF, which the next append joins, so the reader skips that next record too. The Windows CRT writes nothing when
     space is short (learn.microsoft.com `_write`).
5. In a `finally`, `unlock` the log lock if it is held and close its descriptor. An `OSError` from that close is
   logged as a warning naming `waits.lock` and the error, and is not raised: the record is already written or
   reported, and `acquire`'s result stays the same (AC-1.8).
6. An `OSError` in step 4 is logged as a warning that names `waits.jsonl` and the error. The record is lost; nothing
   is raised and nothing is printed (brief 5, following the `_write_info` precedent).

`waits.lock` and `waits.jsonl` are created with `mode=0o600`. On POSIX the umask is masked out of it (`os.open`), so
only the owner reads the persisted labels or opens the log lock. On Windows it is `_S_IREAD | _S_IWRITE`, "Reading and
writing permitted" (learn.microsoft.com `_open`). `os.replace` carries the mode to `waits.jsonl.1`. `slot-<n>.lock`
keeps `os.open`'s default mode and `slot-<n>.info` keeps `Path.write_text`'s, as today.

Rotation keeps `os.stat` and `os.replace`: the log is handled at descriptor level through the module's `os`, the seam
the tests proxy, and the `pathlib` rule (`coding-standards.md` rule 8) bans `os.path`, not `os`.

### D5 — The contract (module docstring, `WAIT LOG`; brief 6)

A new section after `WAITING` states the following:

- `<lock dir>/waits.jsonl` holds one record per wait, in the order the records were appended; `at` orders them by
  when each wait ended.
- `waits.jsonl.1` is the previous generation, and the only one kept.
- `waits.lock` is used by writers only. A reader takes no lock, because the log itself is never locked.
- Each line is one JSON object in UTF-8, ending in LF, with these fields:
  - `at`: when the wait ended, in UTC
  - `label`
  - `waited_seconds`: from the first refused pass to the end of the wait
  - `outcome`: `acquired`, `timeout` or `interrupted`
  - `pid`
- Only a wait writes a record; a slot taken on the first pass writes nothing. A wait still in progress has no record
  yet, and a waiter killed without an exception writes none.
- A reader of recent waits reads `waits.jsonl.1` and then `waits.jsonl`. It skips any line that does not parse as a
  JSON object with these fields, such as a write that failed part-way, and the record appended right after it, or two
  unserialized appends on Windows.
- A failure to write is a warning on stderr. It never fails the acquisition.

### D6 — What does not change

- `run_tests.py` is not edited. Its `with suite_slot(label=...)` now leaves a record when it waits (UB-5).
- `cmd_run`, `cmd_status`, `selftest` and `main` are not edited. The probes in `selftest` write records only into its
  own temporary lock directory.
- Prose (brief 6): several files describe `suite_semaphore`: `prompts/setup-claude.txt` and `prompts/setup-kiro.txt`
  (the runner list's `suite_semaphore.py` item and the checklist's `selftest` line), `prompts/update.txt` item 7,
  `templates/README.md`, `clients/claude/rules/ci-owns-the-test-suite.md`, `native-tools-over-shell.md`,
  `parallel-by-default.md`, `clients/claude/agents/spec-conductor.md`, `devops-iac-reviewer.md`,
  `clients/claude/commands/work-issue.md` and `src/hooks/REVISION_NOTICE.md`. They describe the cap, the release of
  the locks on exit, `run`, `status` and `selftest`. None lists the lock directory's files or names the private
  pair, so none of them changes. `docs/forLLMConsumption.md` does not describe the module.
- `config/toolchain.json` is not edited (brief 7). The setup prompts install payload tests into projects by name
  (`cp src/payload/test/test_reap_agent_temp.py test/test_reap_agent_temp.py`), so no project receives the new
  file. In this repository, `not_installed` entries arrive with promotions: the `test_run_checks.py` entry came with
  the v2026.11.10.1 promotion and the `test_github_api_*.py` pattern with v2026.11.26. See § Residuals.

## Testing Strategy

There is one test module, `src/payload/test/test_suite_semaphore.py`. It is part of the product suite (`testpaths`
in `pyproject.toml`), which CI's `verify` job runs in its `tests` leg (`run_checks.py --group tests`). The module is
mypy-clean, as `mypy src` requires (`test/test_mypy_baseline.py`).

- **Loading** follows `test_reap_agent_temp.py` `_load()`. `ROOT = Path(__file__).resolve().parents[1]` is
  `src/payload` and `SCRIPT = ROOT / "scripts" / "suite_semaphore.py"`. The module is loaded with
  `importlib.util.spec_from_file_location(name="suite_semaphore", location=SCRIPT)` and registered in `sys.modules`.
- **Isolation:** each test's lock directory lives under `tmp_path`. An autouse fixture replaces the loaded module's
  `default_lock_dir` with a function that fails the test. Every child process gets `--lock-dir` or an explicit
  `lock_dir`; `selftest` creates its own.
- **Seams:**
  - a fake clock, standing in for the module's `time`, with `monotonic` and a recording `sleep`
  - a scripted `try_acquire` on the instance: every scripted pass, refusing or raising, first creates the lock
    directory as `try_acquire` does; it refuses n passes and then defers to the real method
  - an `os` proxy installed as the module's `os`, which delegates everything and records `open` (path, flags, fd)
    and `write` calls, or raises from `replace` when armed
  - spies on `try_lock`/`unlock`
- **Platform branches:** a fake `msvcrt` or `fcntl` is placed in `sys.modules` and `sys.platform` is patched. These
  tests run on both platforms.
- **Subprocesses:** children are `sys.executable`, and each ends by itself within the test constant
  `CHILD_TIMEOUT_SECONDS`. A `_child` goes through `subprocess.run(timeout=...)`. A child that waits, for a signal
  file (the end-to-end holder's command) or for the parent's `unlock` (the AC-4.1 child), gives up after the bound.
  The end-to-end waiter runs as `run --timeout CHILD_TIMEOUT_SECONDS`. A test that starts a child with `Popen` kills
  and reaps, in a `finally` with a bounded `wait`, every child still running. A child that imports the module puts
  the scripts directory on `sys.path`, as the dying-holder program in `selftest` does. A holder is released by a
  signal file, never by a long sleep. A child's `pid` is not compared with `Popen.pid`: in a Windows venv the
  redirector starts the interpreter as its own child (CPython `PC/venvlauncher.c`).
- **No property-based test:** the only input domain is the label, and its cases are listed (line break, CR LF,
  quote, backslash, non-ASCII, empty, a lone surrogate (`'\udcff'`)). The product suite uses no Hypothesis.
- **No skips:** a behaviour that differs by platform is asserted on each platform.

## End-to-end check

E2E: `test_two_run_processes_contending_for_one_slot_leave_one_wait_record` drives `suite_semaphore.py run` as two
real processes, with `--cap 1` and a temporary `--lock-dir`:

1. The holder's command writes a started file and waits for a release file.
2. The waiter starts while the slot is held, with `run --timeout` at that bound (§ Testing Strategy, Subprocesses).
3. Once the waiter's announce line is in its stderr, the test creates the release file.
4. Both processes exit 0.
5. The log holds one record: the waiter's label, `acquired`, a positive `waited_seconds` and an integer `pid`. No
   record exists for the holder.

The test runs in CI's `verify` job (`.github/workflows/ci.yml`, ubuntu-latest) and in the local suite on Windows.

## Correctness Properties

Example tests, except where marked subprocess.

- **AC-1.1, AC-1.4:** after a scripted wait, the log holds exactly one line. Its keys are exactly the five fields and
  its `outcome` is `acquired`. `waited_seconds` equals the sum of the fake clock's recorded sleeps. `label` and `pid`
  are the slot's and the process's. With the module's `datetime` replaced by a fake whose `now` returns a fixed
  instant when given `timezone.utc` and another instant when given no zone, `at` is the fixed instant in
  `%Y-%m-%dT%H:%M:%SZ`.
- **AC-1.2:** `SuiteSlotTimeout` carries today's message, and the log holds one `timeout` record. As a subprocess
  test, a CLI `run --timeout 0` against a held slot exits 75 and leaves the child's `timeout` record.
- **AC-1.3:** parametrized over a fake `sleep` that raises `KeyboardInterrupt` and a second scripted pass that raises
  `OSError`. The same exception object propagates, and the log holds one `interrupted` record.
- **AC-1.5:** for every label case, the log has one LF-terminated line per append and no CR byte, and `json.loads`
  returns the label. The proxy sees one `write` per record, on a descriptor opened with `O_APPEND` and
  `BINARY_FLAG`. `BINARY_FLAG` is patched to a flag bit no `os.O_*` constant uses; the proxy records it and swaps it
  for the platform's own value (`O_BINARY`, or 0 off Windows) before delegating.
- **AC-1.6:**
  - every descriptor passed to `try_lock` during an append was opened on `waits.lock`, and `unlock` is called on that
    descriptor
  - with `try_lock` always refusing, it is called exactly `WAIT_LOG_LOCK_ATTEMPTS` times, with
    `WAIT_LOG_LOCK_ATTEMPTS - 1` sleeps of `WAIT_LOG_LOCK_POLL_SECONDS`; the record is still appended and an over-cap
    log is not rotated
- **AC-1.7:** with `WAIT_LOG_MAX_BYTES` patched, a log at the cap moves to `.1`, and the log then holds only the new
  line. A second rotation replaces `.1`. No `.2` appears, and a log below the cap is not rotated.
- **AC-1.8:**
  - when `waits.jsonl` is a directory, a waited `acquire` still returns slot 0 and a timed-out one still raises
    `SuiteSlotTimeout`; and, with `waits.lock` a directory, a waited `acquire` returns slot 0 and `waits.jsonl` holds
    the record
  - in each `waits.jsonl`-directory case, exactly one warning record from `suite_semaphore` names `waits.jsonl`,
    and stdout is empty
  - when `replace` raises, there is one warning naming `waits.jsonl`, and the record is in `waits.jsonl`
- **AC-1.9:** `__doc__` holds `WAIT LOG`, the three file names (`waits.jsonl` matched where `.1` does not follow it),
  the five fields, the three outcomes and the word `skip`.
- **AC-2.1:** after a first-pass `acquire`, and after a CLI `run` on a free slot (subprocess), neither `waits.jsonl`
  nor `waits.lock` exists. Then, as a positive control, a scripted wait in the same lock directory leaves
  `waits.jsonl` holding one record.
- **AC-2.2:** a scripted first pass that raises `OSError` propagates it, no file is written, and no warning record
  from `suite_semaphore` is logged. Then, as a positive control, a scripted wait in the same lock directory leaves
  `waits.jsonl` holding one record.
- **AC-3.1:** `inspect.signature` shows `fd` as keyword-only on both functions, and `_try_lock` and `_unlock` are
  absent.
- **AC-3.2:** this test uses a real descriptor positioned past its start. The fake `msvcrt` records `(fd, mode,
  nbytes, position at the call)`. `try_lock` locks with `LK_NBLCK`, 1, position 0 and returns `True`, or `False`
  when the fake raises. The test moves the descriptor past its start again before `unlock`, which uses `LK_UNLCK`,
  1, position 0 and swallows the fake's `OSError`.
- **AC-3.3:** the fake `fcntl` sees `LOCK_EX | LOCK_NB` and then `LOCK_UN`, with the same results as AC-3.2.
- **AC-3.4:**
  - the spies see `try_acquire`, `release` and `holders` each lock or unlock through the pair; the AC-1.6 row sees
    an append do the same
  - an AST scan of `SCRIPT` finds `locking` and `flock` calls only inside `try_lock` and `unlock`
- **AC-4.1 (subprocess):** while the parent holds a lock, a child times its `try_lock` with `time.monotonic`. The
  child prints `False` and a duration below the test's `NON_BLOCKING_BOUND_SECONDS`, which is shorter than the
  retry period documented for `msvcrt.LK_LOCK`. After the parent calls `unlock`, the child prints `True`.
- **AC-5.1:** the pin rows of tasks wave 1 are captured passing against the unchanged module.
- **AC-5.2 (subprocess):** `selftest` exits 0, and every check line is PASS.
- **AC-5.3 (subprocess):** see § End-to-end check.
- **AC-5.4:** the AC-3.2 and AC-3.3 rows run on every platform, and the CI run reports the module passed with no
  skip.
- **UB-1:** the signatures of `SuiteSlot.__init__`, `suite_slot`, `holders` and `acquire` are as today, and
  `SuiteSlotTimeout` is a `RuntimeError`. `with suite_slot(label=...)` takes slot 0.
- **UB-2 (subprocess, and in-process `main(argv=...)`):** the command's exit code is passed through; 2 is returned
  with "no command given after `--`"; on a busy slot the result is 75, today's stderr line, and a marker file never
  created. `status` prints today's lines for a held slot and a free slot. `main(argv=["--help"])` exits 0 with
  `{status,run,selftest}` in its usage.
- **UB-3:**
  - `default_cap` and the cap file accept 1 to `MAX_CAP` and fall back to the default otherwise
  - `POLL_SECONDS` and `ANNOUNCE_EVERY_SECONDS` keep their values
  - under the fake clock every sleep is `POLL_SECONDS`, and an announce line equal to today's template comes at the
    first refusal and again once `ANNOUNCE_EVERY_SECONDS` have passed
- **UB-4:** a held slot's `.info` holds the four keys, and `started_at` parses. Release removes the file and frees the
  slot. Death-release is proven by `selftest`.
- **UB-5 (subprocess):** with the scripts directory first on `sys.path`, `import run_tests` leaves
  `run_tests.SLOT_IMPORT_ERROR` empty and `run_tests.suite_slot` set to the module's function.

## Security Considerations

No credential, IAM grant or network path is touched. The only input is the caller's label. It is JSON-encoded (D4
step 1), so it cannot add or forge a record. The log lives in the per-user lock directory, owner-only on POSIX (D4).
It holds the label and pid that a `.info` file holds while a slot is held, and it keeps them after release
(§ Residuals).

## Operability

The change reaches projects with the next release, as `scripts/suite_semaphore.py` (`prompts/update.txt` item 7).
Logs: one warning per failed rotation or append. Disk use is bounded to two generations. Rollback is a revert,
released and promoted like the change. Until K1 (#107) or #90 imports the pair, nothing else depends on it. The
reverted module ignores `waits.jsonl`, `waits.jsonl.1` and `waits.lock`. The log files are inert, since nothing reads
them until K10 (#122).

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1, AC-1.4 | `acquire`, `_record_wait` | `test_a_wait_that_takes_the_slot_writes_one_acquired_record` |
| AC-1.2 | `acquire` | `test_a_timeout_writes_a_timeout_record_and_still_raises`, `test_a_cli_timeout_leaves_a_timeout_record` |
| AC-1.3 | `acquire` | `test_an_escaping_exception_writes_an_interrupted_record` |
| AC-1.5 | `_append_wait_record` | `test_a_record_is_one_lf_terminated_json_line` |
| AC-1.6 | `_append_wait_record` | `test_appends_lock_waits_lock_and_never_the_log`, `test_a_busy_log_lock_is_retried_then_skipped` |
| AC-1.7 | `_rotate_wait_log` | `test_a_log_at_the_cap_is_rotated_before_the_append` |
| AC-1.8 | `_append_wait_record`, `_rotate_wait_log` | `test_a_failed_append_is_a_warning_and_the_slot_is_still_taken`, `test_a_failed_rotation_is_a_warning_and_the_record_is_kept` |
| AC-1.9 | module docstring | `test_the_docstring_states_the_wait_log_contract` |
| AC-2.1 | `acquire` | `test_a_first_pass_slot_writes_nothing` |
| AC-2.2 | `acquire` | `test_an_exception_before_any_refusal_writes_nothing` |
| AC-3.1 | `try_lock`, `unlock` | `test_the_lock_pair_is_public_and_keyword_only` |
| AC-3.2 | `try_lock`, `unlock` | `test_try_lock_on_windows_uses_msvcrt_locking` |
| AC-3.3 | `try_lock`, `unlock` | `test_try_lock_elsewhere_uses_fcntl_flock` |
| AC-3.4 | `try_acquire`, `release`, `holders`, `_append_wait_record` | `test_the_slots_and_holders_lock_through_the_pair`, `test_appends_lock_waits_lock_and_never_the_log` |
| AC-4.1 | `try_lock`, `unlock` | `test_a_held_lock_refuses_another_process_at_once` |
| AC-5.1 | the pins | the wave 1 rows of `tasks.md` |
| AC-5.2 | `selftest` | `test_selftest_passes` |
| AC-5.3 | CLI `run` | `test_two_run_processes_contending_for_one_slot_leave_one_wait_record` |
| AC-5.4 | the CI `verify` job | `test_try_lock_on_windows_uses_msvcrt_locking`, `test_try_lock_elsewhere_uses_fcntl_flock`, the CI run (tasks T6) |
| UB-1 | public surface | `test_the_public_surface_keeps_its_signatures`, `test_a_slot_writes_its_info_file_and_release_removes_it` |
| UB-2 | CLI | `test_run_returns_the_command_exit_code`, `test_run_without_a_command_exits_2`, `test_a_busy_slot_exits_75_and_runs_nothing`, `test_status_names_each_holder_and_each_free_slot`, `test_help_lists_exactly_status_run_and_selftest` |
| UB-3 | cap, `acquire` | `test_the_cap_file_overrides_the_default_within_bounds`, `test_the_waiter_announces_then_polls_and_reannounces` |
| UB-4 | `try_acquire`, `release` | `test_a_slot_writes_its_info_file_and_release_removes_it`, `test_selftest_passes` |
| UB-5 | `run_tests.py` | `test_run_tests_imports_suite_slot` |

## Residuals

- A wait in progress has no record, nor does a waiter killed without an exception (SIGKILL, `os._exit`).
- `cmd_run` defaults the label to the command line, so a secret in it stays in the log after release.
- With no home directory, `default_lock_dir` falls back to shared temp, and whoever creates that directory first
  owns it. That owner can symlink the log onto a file the waiter can write, block its open or forge records, as
  with the slot and `.info` files. A reader of a fallback log reads untrusted input.
- On Windows, a reader holding either log file open makes rotation fail, and the log grows past the cap until a
  later append rotates it. An append without the log lock can, on Windows or on an NFS-mounted lock directory
  (open(2) `O_APPEND`), overwrite or interleave with another writer's line, which the reader rule skips.
- The next promotion installs the test module as `test/test_suite_semaphore.py` (`toolchain_manifest.py`) or lists it
  under `not_installed`. Both work; doing neither fails `test_an_installed_file_equals_its_source_at_the_release`.
