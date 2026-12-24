# Best-practice review — issue #90 design, iteration 01

Sources read 2026-12-24: git-scm.com/docs (git, git-ls-remote, gitcredentials, gitremote-helpers, git-rev-parse); git
source `prompt.c` `git_prompt` and `transport-helper.c` `get_helper`; CPython `Lib/subprocess.py` `run` (3.9, main),
bugs.python.org 43346 and 44527; docs.python.org/3.9 (msvcrt, fcntl, os); learn.microsoft.com "Terminating a
Process"; code.visualstudio.com/docs/terminal/advanced; code.claude.com/docs/en/hooks; kiro.dev/docs/hooks/types. No
documentation MCP server covers git or the Python standard library. Host: git 2.53.0.windows.1 (`credential.helper`
`manager` in the system gitconfig), Python 3.14.2. Matching the documentation, no finding: `-c credential.helper=`,
`--tags --refs`, the tail-matched pattern and the output format, `--git-common-dir` from `cwd=root`, `LK_NBLCK` and
`LOCK_EX | LOCK_NB` as single attempts, `os.replace` within one directory with the retry, SHA-256 of the host name
over `hash()`, SessionStart plain stdout reaching the context, Kiro `agentSpawn` accepted for SessionStart.

### BP1-1 — On Windows the listing's timeout does not bound the call
Severity: B
Location: requirements.md § AC-3.1, AC-3.4; design.md § D5 (the argv paragraph, "Failure"), § Security
Considerations ("the timeout bounds a passphrase prompt")
Defect: with `capture_output=True`, `subprocess.run` on Windows kills git at the timeout and then calls
`communicate()` with no timeout, which waits until every holder of the pipes closes them; the helper git starts for
an `https://` URL inherits git's standard error and outlives the kill.
Evidence: CPython `run`, `except TimeoutExpired` (3.9 and main): `process.kill()`, then `if _mswindows: ...
exc.stdout, exc.stderr = process.communicate()`; bpo-43346 "subprocess.run() sometimes ignores timeout in Windows"
(open); bpo-44527, closed as its duplicate: "if the created subprocess created other processes that hold the pipes,
they are not closed and this line blocks indefinitely"; gitremote-helpers: git "automatically invokes git
remote-<transport>", the curl family includes "git-remote-https"; `transport-helper.c` `get_helper`:
`helper->err = 0` (inherited); Microsoft: "it does not terminate any child processes that the process has created".
Material-because: AC-3.1 (bounded by `GIT_TIMEOUT_SECONDS`) and AC-3.4 (a listing that does not finish within its
bound exits `EXIT_ERROR`) fail on Windows, where this repository is developed: a stalled transfer or a prompt in the
helper holds the calling Remote Sync, `/continue-work` or `/close-session` step past the bound.
Proposed-edit: in D5 replace "`capture_output=True`," with "standard output and standard error each to a
`tempfile.TemporaryFile(dir=<common>)`, read after the call (with no pipe, `run`'s wait after the kill ends when git
ends; with pipes, Windows waits for every process holding them, bpo-43346),"; in "Failure" read "git's standard
error, read from its file,".

### BP1-2 — `GIT_TERMINAL_PROMPT=0` leaves git's askpass programs in force
Severity: B
Location: requirements.md § AC-3.1; design.md § D5 (second bullet), § Security Considerations ("git never prompts"),
§ Correctness Properties AC-3.1
Defect: git runs `GIT_ASKPASS`, else `core.askPass`, else `SSH_ASKPASS` before it consults `GIT_TERMINAL_PROMPT`,
and `isolated_git_env()` passes both variables through, so with the helper list emptied a remote that wants a
credential starts the askpass program instead of failing.
Evidence: gitcredentials "REQUESTING CREDENTIALS": "1. If the GIT_ASKPASS environment variable is set, the program
specified by the variable is invoked ... 2. Otherwise, if the core.askPass configuration variable is set ... 3.
Otherwise, if the SSH_ASKPASS environment variable is set ... 4. Otherwise, the user is prompted on the terminal";
`prompt.c` `git_prompt`: `GIT_TERMINAL_PROMPT` is read only when no askpass answered, and `if (askpass && *askpass)`
skips an empty value; VS Code: "the built-in Git extension injects the GIT_ASKPASS environment variable";
`framework_settings.isolated_git_env` removes only `GIT_LOCAL_ENV` and `GIT_CONFIG_KEY_`/`GIT_CONFIG_VALUE_`.
Material-because: wrong-behaviour — in a session started from a VS Code terminal, a framework remote that needs a
credential opens VS Code's credential prompt and the step waits on it to the timeout, at every call because a failed
listing writes no stamp (AC-3.4), and a typed credential is sent, against the ask's credential-free listing (AC-3).
Proposed-edit: AC-3.1 and D5 read "`git -c credential.helper= -c core.askPass= ls-remote --tags --refs
<update.source_url> refs/tags/v*`" and "its environment SHALL be `framework_settings.isolated_git_env()` without
`GIT_ASKPASS` and `SSH_ASKPASS`, with `GIT_TERMINAL_PROMPT` set to `0`"; D5's second bullet adds "With no askpass
variable and an empty `core.askPass`, git has no program to ask (gitcredentials, REQUESTING CREDENTIALS), so
`GIT_TERMINAL_PROMPT` decides"; the AC-3.1 property asserts that neither variable is in `env`.

### BP1-3 — "nor start a remote helper" holds only for the `::` form
Severity: C
Location: design.md § Security Considerations ("The URL"), § D5 "The URL"
Defect: refusing `::` stops `<transport>::<address>`, but a `<scheme>://` URL whose scheme git does not handle
natively still runs `git remote-<scheme>`, and `https://` itself runs `git-remote-https`.
Evidence: gitremote-helpers: "When Git encounters a URL of the form <transport>://<address>, where <transport> is a
protocol that it cannot handle natively, it automatically invokes git remote-<transport>".
Proposed-edit: in Security "The URL" replace "so the value can neither become an option nor start a remote helper such
as `ext::`" with "so the value can neither become an option nor name a `<transport>::` helper such as `ext::`; a
`<scheme>://` URL runs the helper git has for that scheme (gitremote-helpers)".

### BP1-4 — A deeply nested result file escapes `update_report`'s catch
Severity: C
Location: design.md § D7 step 2, § D3 (`read_record`); § Correctness Properties AC-5.1 to AC-5.4
Defect: `json.loads` raises `RecursionError`, not a `ValueError`, on deep nesting, so `update_report` raises and
`hooks.dispatch` skips the whole `continuous-work-reinject` gate, the contract and the recorded place with it, against
AC-5.4's "a file it cannot read or parse SHALL read as no line"; and `lib.read_text` decodes with `errors="replace"`,
so "a decode error included" never occurs and a stray byte outside `tag` still parses.
Evidence: here `json.loads("[" * 200000 + "]" * 200000)` raised `RecursionError` ("while decoding a JSON array from a
unicode string"), `isinstance(error, ValueError)` False; `src/hooks/hooks.py` `dispatch` ("skipped after an internal
error"); `src/hooks/hooklib.py` `read_text`.
Proposed-edit: D7 step 2 reads "`ValueError` or `RecursionError` gives `""`, and so does a value that is not an
object; `lib.read_text` replaces bytes that are not UTF-8"; `read_record` catches the same two; in the AC-5.1 to
AC-5.4 property replace "not UTF-8" with "with a byte that is not UTF-8 in its `tag`".

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY
