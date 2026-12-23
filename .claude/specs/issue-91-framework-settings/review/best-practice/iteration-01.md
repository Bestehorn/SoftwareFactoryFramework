NOT-READY

# Best-practice lane, design iteration 1 (issue #91)

No MCP documentation server covers docs.python.org or git-scm.com; sources are the official pages, fetched 2026-12-23.
"Measured" means Python 3.13.12 and 3.14.2 under `python -I`, git 2.53.0, on this Windows host.

### BP-A1 — The stdlib-import scan uses an attribute Python 3.9 lacks, in a suite held to 3.9
Severity: A
Location: design.md § Correctness Properties, AC-2.5/AC-2.6, third bullet; tasks.md T1
`test_the_module_loads_by_path_unregistered_and_imports_from_its_directory`
Defect: The row checks imports against `sys.stdlib_module_names`, which is "Added in version 3.10"
(https://docs.python.org/3/library/sys.html#sys.stdlib_module_names). It sits in `src/payload/test/test_framework_settings.py`,
and everything under `src/payload/` is held to Python 3.9 (`tech-stack.md`; `pyproject.toml` `requires-python = ">=3.9"`).
Material-because: wrong-behaviour. On a 3.9 interpreter the row raises `AttributeError`. Cross-wrapper decision X1
(the issue 13 and issue 17 decision logs) moved this same scan to framework-only `test/` for this reason.
Proposed-edit: in AC-2.5/AC-2.6, replace "an AST scan finds no import outside `sys.stdlib_module_names` and no
`dataclass` or `NamedTuple`" with "an AST scan finds no `dataclass` or `NamedTuple`. The stdlib-only import scan
(`sys.stdlib_module_names`, Python 3.10+) is in `test/test_framework_settings_texts.py`, which only this repository
runs, on CI's Python 3.10, as X1 placed `test/test_gitlab_api_properties.py`'s". Move that half of the row from T1
to T7.

### BP-B1 — The token file's `os.open` flags leave Windows in text mode, so "the token and LF" is written as CRLF
Severity: B
Location: design.md § D8 `migrate` step 5; § Correctness Properties AC-5.7 and AC-5.10
Defect: D8 creates the temporary token file with `flags=O_WRONLY | O_CREAT | O_EXCL` and no `O_BINARY`. Two sources
cover this:
- docs.python.org `os.open`: "In particular, on Windows adding O_BINARY is needed to open files in binary mode";
- Microsoft Learn `_fmode`: "The default setting of `_fmode` is `_O_TEXT`"
  (https://learn.microsoft.com/en-us/cpp/c-runtime-library/fmode).

Measured: `os.write(fd, b"glpat-x\n")` on such a descriptor stores `b'glpat-x\r\n'`. With `O_BINARY` it stores
`b'glpat-x\n'`.
Material-because: wrong-behaviour. On Windows, the development platform (`tech-stack.md`), the AC-5.7 oracle "the
token file holds the token and LF" fails, and the file's bytes depend on the OS. `src/payload/scripts/suite_semaphore.py`
`BINARY_FLAG` ("without it the CRT writes the record's LF as CRLF") already fixed this once.
Proposed-edit: in D8 step 5, replace "`os.open(path, flags=O_WRONLY | O_CREAT | O_EXCL, mode=0o600)`" with
"`os.open(path, flags=O_WRONLY | O_CREAT | O_EXCL | BINARY_FLAG, mode=0o600)`, where `BINARY_FLAG =
getattr(os, "O_BINARY", 0)` as in `suite_semaphore.py`". In AC-5.10, replace "sees `O_CREAT | O_EXCL` and mode
`0o600`" with "sees `O_CREAT | O_EXCL`, `BINARY_FLAG` and mode `0o600`".

### BP-C1 — `tempfile.mkstemp` is the documented primitive that D5 step 3 and D8 step 5 rebuild
Severity: C
Location: design.md § D5 "`set` writes as follows" step 3; § D8 step 5
Source: docs.python.org `tempfile.mkstemp` says:
- "There are no race conditions in the file's creation, assuming that the platform properly implements the os.O_EXCL flag";
- "readable and writable only by the creating user ID";
- "(the default) the file is opened in binary mode";
- "the user of mkstemp() is responsible for ... deleting the temporary file".

Neither step names the temporary file or says it is removed when a write fails. With a fixed name, a file a crash
leaves behind fails every later `O_EXCL`. A file left in `config/` shows up untracked.
Remedy: in both steps, name `tempfile.mkstemp(dir=<the target's directory>)` as the temporary file, which also closes
BP-B1, and add "removed when the write or `os.replace` fails".

### BP-C2 — `os.replace` makes the switch atomic, not durable
Severity: C
Location: design.md § D5 step 3; § D8 steps 5 and 6
Sources (docs.python.org):
- `os.replace`: "If successful, the renaming will be an atomic operation (this is a POSIX requirement)";
- `os.fsync`: "Force write of file with filedescriptor fd to disk".

`migrate` deletes `config/gitlab.json`, the only other copy of the token, after writes that may still be in the OS
cache.
Remedy: in D5 step 3, write "... written, flushed with `os.fsync`, then moved over the target with `os.replace`".

### BP-C3 — A repeated member silently resolves to its last value
Severity: C
Location: requirements.md AC-3.1; design.md § D4, § Residuals
Source: docs.python.org `json`: "By default, this module does not raise an exception; instead, it ignores all but the
last name-value pair for a given name ... The object_pairs_hook parameter can be used to alter this behavior."
Measured: `{"merge": "steward", "merge": "direct"}` loads as `{'merge': 'direct'}`. `check` therefore passes such a
file, and `set` drops the earlier member. Refusing a repeat would add a rule to the frozen AC-3.1.
Remedy: add one line to § Residuals: "A repeated member resolves to its last value (`json.loads`); `check` does not
report it."

### BP-C4 — The trunk-name check lets git revision syntax through
Severity: C
Location: design.md § D6 step 2; § Security Considerations "`--trunk`"
Sources (git-scm.com):
- `git-cat-file` BATCH OUTPUT: "the whole line is considered as an object, as if it were fed to git-rev-parse";
- `gitrevisions`: `<rev>~<n>`, `<rev>^` and `<refname>@{<n>}` name other commits.

A `delivery.trunk` of `main~1` or `main@{1}` passes step 2, and the settings are then read from another commit.
`git-check-ref-format` rules 3, 4, 5, 8 and 10 forbid these characters in a ref name.
Remedy: restate step 2's set as "whitespace, a control character, any of `: ~ ^ ? * [ \`, or the sequences `..` and
`@{`".

### BP-C5 — `git check-ignore` uses an enclosing repository when the directory has none
Severity: C
Location: design.md § Testing Strategy, `test_gitlab_wrapper_compat.py` bullet ("in a `tmp_path` that is no git
repository. Under AC-6.2 that file's token is refused")
Source: git-scm.com `git-check-ignore` EXIT STATUS: 0 means ignored, 1 not ignored, 128 a fatal error.
On this host, `.claude/settings.local.json` points `TMPDIR` at the main checkout's gitignored `tmp/os-temp`, so
`tmp_path` lies inside that repository. Measured: `git check-ignore -q config/gitlab.json`, run in a directory under
`tmp/` that is not a repository of its own, exits 0. So the token is accepted here and refused in CI (exit 128).
Remedy: restate the premise as "a row that needs the refusal runs in a git-initialised `tmp_path`, as
`test_a_token_is_never_read_from_a_tracked_file` does". The AC-6.2 rows already do this.

### BP-C6 — Strict UTF-8 changes how the hooks read a legacy file
Severity: C
Location: design.md § D4 ("not UTF-8 text"); § D7; requirements.md AC-5.6
Source: `hooklib.read_text` decodes with `errors="replace"`. docs.python.org `codecs`: `'replace'` means "Replace
with a replacement marker".
Today a `config/delivery.json` with one non-UTF-8 byte in `_comment` still gives the hooks `merge: steward`. Under
D4 the read raises and the hooks fail open to `direct`. The wrappers and steward decode strictly today.
Remedy: add one line to § Residuals naming this difference.

Checked, no finding:
- D1's unregistered load. Measured: a `__slots__` module loads and runs unregistered under `-I`; an `@dataclass`
  raises `AttributeError`. D1 names no pickling, `get_type_hints` or relative import.
- The `cat-file --batch` and `missing` formats; the `check-ignore` exit codes; `JSONDecodeError`
  `msg`/`lineno`/`colno`; argparse's exit 2.
- Windows modes. Measured: `st_mode` is `0o100666` for `0o600`.
- No deprecated API. The `__future__` docs say `annotations` "will eventually be deprecated"; it is not yet.

NOT-CLEAN (1 A, 1 B)
