READY (0 A, 0 B)

# Standards review — issue #94, iteration 02 (delta 7f9263f..26e9111)

## Iteration-1 findings

- B1 — CLOSED. Every spelling the finding named is now in the design:
  - § D3: `datetime.now(tz=timezone.utc).strftime(format=UTC_STAMP_FORMAT)`.
  - § D4 step 1: `json.dumps(obj=record)` and `.encode(encoding="utf-8")`.
  - § D4 steps 2 and 4: `os.open(path=..., flags=..., mode=0o600)`.
  - § D4 step 3: `os.stat(path=...)` and `os.replace(src=..., dst=...)`.
  - § D4 step 4: `os.close(fd=...)`.
  - § D2 carries the rule-4 sentence and the positional-only list.

  The author is right about `os.close`. My iteration-1 list was wrong to call it positional-only. No Python 3.9 interpreter
  is installed on this host (`py -0p` lists 3.14 and 3.13.12; uv holds 3.11 to 3.13). So the check is against the CPython
  `3.9` branch source, where `Include/patchlevel.h` defines `PY_VERSION "3.9.25"`:
  - `os.close` accepts `fd=`. In `Modules/clinic/posixmodule.c.h`, `os_close__doc__` is `"close($module, /, fd)"` and
    `os_close` parses `_keywords[] = {"fd", NULL}`.
  - These also accept their arguments by name on 3.9:
    - `os.open`: `"open($module, /, path, flags, mode=511, *, dir_fd=None)"`
    - `os.stat`: `path`
    - `os.replace`: `src`, `dst`
    - `datetime.now`: `_keywords[] = {"tz", NULL}`
    - `datetime.strftime`: inherited `date_strftime`, `keywords[] = {"format", NULL}`, `METH_VARARGS | METH_KEYWORDS`
    - `str.encode`: `{"encoding", "errors", NULL}`
    - `json.dumps(obj, *, ...)`
    - `importlib.util.spec_from_file_location(name, location=None, *, ...)`
    - `logging.getLogger(name=None)`
  - These are positional-only on 3.9, exactly as § D2 lists them:
    - `os.write`: `"write($module, fd, data, /)"`
    - `os.lseek`: `"lseek($module, fd, position, how, /)"`
    - `time.sleep`: `METH_O`
    - `msvcrt.locking`: `"locking($module, fd, mode, nbytes, /)"`
    - `fcntl.flock`: `"flock($module, fd, operation, /)"`
    - `getattr`: `METH_FASTCALL`
  - The `_try_lock`/`_unlock` bodies that move into the public pair call only `os.lseek`, `msvcrt.locking` and
    `fcntl.flock` (`src/payload/scripts/suite_semaphore.py`). The sentence therefore covers every call this change moves.
- C1 — RULED. The consolidation keeps `os.*`, and § D4 now carries the one-sentence reason.
- C2 — CLOSED. § Testing Strategy (Loading) spells `spec_from_file_location(name="suite_semaphore", location=SCRIPT)`.
- C3 — RULED. The consolidation leaves `_write_info` untouched. The `_write_info` bullet is gone from § D2 and from T5,
  and every remaining mention of `_write_info` in the spec cites it as a precedent.
- C4 — CLOSED. § Residuals is now ten lines in five bullets. The two Windows bullets are merged and the promotion bullet
  is cut.
- C5 — CLOSED. Both probe-observation clauses are deleted from § D4 steps 3 and 4.
- C6 — RULED. The consolidation rejected it as non-material.
- C7 — CLOSED.
  - § D3 assigns `waited_from` "right after `now = time.monotonic()`, before the deadline check".
  - Both handlers record under `if waited_from is not None`, which narrows the type for `_record_wait`.
  - This matches `SuiteSlot.acquire`, where `now = time.monotonic()` is the first statement of the
    `while not self.try_acquire()` body, ahead of `if deadline is not None and now >= deadline`.
- D1 — CLOSED. § D4 names `collections.abc`. `src/payload/test/test_run_checks.py` has
  `from collections.abc import Sequence`.

## New material defects in the changed text

None.

The changed text conforms, so no finding:
- `mode=0o600` is a keyword of `os.open` on 3.9 (above). `slot-<n>.lock` and `slot-<n>.info` keep today's modes, as
  § D4 states.
- The AC-1.5 and AC-1.8 edits restate the existing criteria in EARS form and add no AC id. The AC-1.8 edit also removes
  a conflict with § D4's "A missing log is not rotated".
- tasks.md adds one test row for UB-2, drops one test row, and adds no requirement (proportionality.md § Scope freeze).
- The new citations exist:
  - `test/test_toolchain_integrity.py` `test_an_installed_file_equals_its_source_at_the_release`
  - `.github/workflows/ci.yml`, which has `name: ci` and the job `verify` (T6)
- The changed text adds no line number and no measurement to the spec.
- Sizes are within the tier-M caps: requirements 9,428 B, design 27,394 B, tasks 8,329 B.
- No dependency is added; the standard library only (`dependencies.md`, `tech-stack.md`).

CLEAN
