# Best-practice review — issue #90 design, iteration 02 (delta)

Sources read 2026-12-24: CPython `Lib/subprocess.py` (3.14.2 installed here; 3.9 branch on GitHub) `run`,
`Popen.communicate`, Windows `_communicate` and `_execute_child`; `Lib/tempfile.py` (3.14.2) `NamedTemporaryFile`,
`TemporaryFile`; git `prompt.c` `git_prompt`, `environment.c` `git_default_core_config`, `config.c`
`git_config_string` (master); git 2.53.0 `git.adoc` (OPTIONS `-c`, `GIT_ASKPASS`) and `git-config.html`
(`protocol.allow`); Git for Windows `etc/profile.d/env.sh`; learn.microsoft.com `CreateFileW`
(`FILE_FLAG_DELETE_ON_CLOSE`) and `DuplicateHandle` (Remarks). No documentation MCP server covers git, the Python
standard library or Win32. A disposable probe on this host (Windows 11, Python 3.14.2), deleted after the run, gave
the measurements quoted below.

## Iteration 1

- **BP1-1 — RESOLVED.** D5 sends standard output and standard error to `tempfile.TemporaryFile` objects, never pipes,
  and the AC-3.1 property asserts it. With no pipe, Windows `_communicate` starts no reader thread, so `run`'s
  post-kill `communicate()` reduces to `self.wait(timeout=None)` on git's own process handle (`communicate`, the
  `else` branch; 3.9 identical). Probe, a child whose grandchild inherits its standard error and lives 8 s, `timeout=2`:
  files returned after 2.0 s, pipes after 8.2 s.
- **BP1-2 — RESOLVED.** AC-3.1, D5 "No askpass" and the AC-3.1 property carry `-c core.askPass=` and drop
  `GIT_ASKPASS` and `SSH_ASKPASS`. `git -c foo.bar=` "sets `foo.bar` to the empty string" (`git.adoc`);
  `git_default_core_config` stores `core.askpass` through `git_config_string`, which keeps `""` (only `NULL` is an
  error); in `git_prompt` a non-`NULL` `""` stops the fall-back to `SSH_ASKPASS`, and `if (askpass && *askpass)` runs
  nothing. The removal is load-bearing here: Git Bash's `env.sh` exports `SSH_ASKPASS=/mingw64/bin/git-askpass.exe`,
  and `os.environ` keys are upper-cased on Windows (probe: all keys upper case), so `isolated_git_env()` minus the two
  exact names removes them.
- **BP1-3 — RESOLVED.** Security "The URL" now limits the refusal to the `<transport>::` form and states that a
  `<transport>://` URL starts `git remote-<transport>` under `protocol.<name>.allow`; `git-config` confirms the
  default policies (`ext` never, unknown protocols `user`) and that "external helpers are named by their protocol".
- **BP1-4 — RESOLVED.** D3 `read_record` and D7 step 2 catch `ValueError` and `RecursionError`, D7 states that
  `lib.read_text` reads a non-UTF-8 byte as U+FFFD, and the AC-5.1 to AC-5.4 property tests a non-UTF-8 byte in `tag`.

## The new choices

- **`-c core.askPass=` with both askpass variables removed:** matches the sources above; no finding.
- **`subprocess.run` with `TemporaryFile` objects and a timeout on Windows:** the post-kill wait ends when the process
  `run` started ends (BP1-1 evidence). A file object with a valid descriptor is a documented `stdout`/`stderr` value
  (docs.python.org `subprocess`, Frequently Used Arguments). One clarification, BP2-1.
- **`TemporaryFile` on Windows while an orphan holds the handle:** on Windows `TemporaryFile` is `NamedTemporaryFile`,
  opened with `O_TEMPORARY` (`tempfile.py`), that is `FILE_FLAG_DELETE_ON_CLOSE`: "deleted immediately after all of its
  handles are closed, which includes the specified handle and any other open or duplicated handles" (`CreateFileW`).
  Probe: the parent's `close()` raised nothing, the file still existed by name while the grandchild lived and was gone
  after it ended. It lies in the shared git directory, so AC-3.2 holds; no finding.
- **The lock descriptor (PEP 446):** `os.open` returns a non-inheritable descriptor (probe: `os.get_inheritable`
  `False`; docs.python.org `os`, "Inheritance of File Descriptors"); on Windows `_execute_child` also restricts
  inheritance to the three standard handles through `handle_list` when `close_fds` is true, and on POSIX `close_fds`
  defaults to true. Neither git nor an orphaned helper can hold the lock; no finding.
- **The user-information parse:** the design names no parser (`urlsplit` is not used); no finding.

### BP2-1 — Git's output files are read without a rewind
Severity: C
Location: design.md § D5 (the argv paragraph, "Failure")
Defect: the child writes through a duplicate of the parent's handle, which shares its file position, so a read
"after the call returns" without `seek(0)` returns `b""`, and `newest_tag` then raises "lists no release tag" on
every listing.
Evidence: `DuplicateHandle` Remarks: "if you duplicate a file handle, the current file position is always the same for
both handles" (POSIX `dup2` shares the open file description and its offset likewise); probe: `read()` after `run`
gave `b''`, after `seek(0)` `b'out-line\r\n'`. E2E scenario 1 would catch it.
Proposed-edit: in D5 replace "read after the call returns" with "read from its start (`seek(0)`) after the call
returns, since git's inherited handle shares the file position (Win32 `DuplicateHandle`, Remarks)".

CLEAN

Verdict: READY
