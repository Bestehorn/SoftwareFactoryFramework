# Best-practice review — issue #173 design, iteration 03 (delta 7f81659..83a3cca)

Sources: official web documentation fetched 2026-12-29 (docs.python.org 3.14 `sys` and `pathlib`, the CPython 3.10
`Lib/pathlib.py` source, docs.github.com "Events that trigger workflows"). No MCP documentation server covers Python,
git or GitHub Actions.

## Iteration-02 findings

- **P5 — RESOLVED.** D4 now reads: "`notes` writes the draft's `TEXT_ENCODING` bytes to `sys.stdout.buffer`, as
  `framework_update_issue._body_file` writes a body's to its file, so the file a Git Bash redirect creates (D11) holds
  UTF-8 with `\n` line ends whatever the interpreter's locale." DL-020 records it and supersedes DL-017's encoding
  claim. Python's documentation backs this. `sys.stdout`: "Non-character devices such as disk files and pipes use the
  system locale encoding (i.e. the ANSI codepage)". The same page: "To write or read binary data from/to the standard
  streams, use the underlying binary `buffer` object. For example, to write bytes to `stdout`, use
  `sys.stdout.buffer.write(b'abc')`." I measured it on this host with the venv's Python 3.14.2 under Git Bash 5.2.37
  (MINGW64), using a `>` redirect to a disk file:
  - `sys.stdout.buffer.write('a \u2014 b \u4e2d\nc\n'.encode('utf-8'))` wrote exactly
    `b'a \xe2\x80\x94 b \xe4\xb8\xad\nc\n'`. That is UTF-8 with `\n`, and a character outside cp1252 included.
  - `print('a \u2014 b')` wrote `b'a \x97 b\r\n'`.
  - The redirected `sys.stdout` reported encoding `cp1252`, `isatty()` False and `sys.flags.utf8_mode` 0.

  So the Testing Strategy line's stand-in, "a `cp1252` text stream with `\r\n` line ends over a byte buffer (the stream
  Windows Python gives a redirect)", matches the real stream, and it tells the two write paths apart. DL-021 explains
  why `capsysbinary` would not: its UTF-8, `newline=""` layer lets a text write pass. The named call
  `release_tags(listing=listing)` matches `framework_update_check.release_tags(*, listing: bytes)`.
- **P6 — RESOLVED.** D9 "Checkout" now reads: "the dispatched ref's for a dispatch, `main`'s for D11 step 7's
  `-f ref=main`". It cites the page's `GITHUB_REF` value for `workflow_dispatch`, "Branch or tag that received
  dispatch", which I re-fetched verbatim today.

## Checked in the delta with no defect

- **D8's `Path.touch(mode=0o600, exist_ok=False)` is an exclusive create.** docs.python.org `Path.touch`: "If *mode*
  is given, it is combined with the process's `umask` value to determine the file mode and access flags. If the file
  already exists, the function succeeds when *exist_ok* is true …, otherwise `FileExistsError` is raised." The
  implementation opens with `os.O_CREAT | os.O_WRONLY | os.O_EXCL`. That holds in the 3.14.2 installation's
  `pathlib.Path.touch`, read through `inspect.getsource`, and in CPython 3.10's `_NormalAccessor.touch`, the runner's
  `python-version: '3.10'`.
- **The `write_bytes` after the touch reopens the created file.** docs.python.org: "An existing file of the same name
  is overwritten", and the mode bits are already set. This is the same sequence as `test/forge/ephemeral.py`
  `_write_clone_credential`. `FileExistsError` maps to D4's `ReleaseStepError` row ("its file could not be created
  (D8)").
- **`token_file(...) -> Iterator[None]` on a `contextlib.contextmanager` generator** is the generator annotation that
  typing documents. It is Python 3.9-compatible.
- **"a trunk run not yet `completed`"** uses the runs listing's terminal `status` value, which D6 step 7 already
  reports.

## New findings

None.

CLEAN
Verdict: READY
A=0 B=0 C=0 D=0
