# Best-practice review — issue #103 design, iteration 03 (delta 54477be..80a92a8)

Sources, read 2026-12-30: code.claude.com/docs/en/hooks ("Stop", the handler types), /agent-sdk/agent-loop ("Turns and
messages", "Message types"); docs.python.org/3.10 subprocess `TimeoutExpired`; CPython 3.14.2 `Lib/subprocess.py`
(`run`, the Windows `_communicate`, `_check_timeout`) and a venv run on win32. No documentation MCP server for these
technologies is installed in this session.

## Iteration-02 B finding

- **B1 (`-h` and `--help` bypass the overridden `error` and exit 0): CLOSED.** design.md § D1: "The parser has
  `add_help=False`, so `-h` and `--help` are refused like any other argument outside the set (by default a help action
  "prints a complete help message … and then exits", docs.python.org argparse "action"), and `allow_abbrev=False`, so
  `--verb` is not taken for `--verbose`. It overrides `ArgumentParser.error` to raise `FakeArgumentError`". § Correctness
  Properties AC-1.1: "Each of `--bare`, `-h`, `--help`, … gives exit 2, stderr naming it, no record file and no stdout
  line." In the iteration-02 venv run, a parser built with `add_help=False` refused `-h` through `error` ("unrecognized
  arguments: -h").

Iteration-02 C2 and C3 are applied as proposed:
- D6 item 3 now reads "a fresh `id` (each event one response, agent-loop "Message types")", and that section of the page
  says "the messages from one response share a message ID".
- The Residuals carry the `say` line.
- The Components paragraph has its `errors="replace"` and `ensure_ascii` clauses.

C1 is applied too, but its text needs correcting (C1 below).

The delta's AC-1.7 quote and the D3 cap sentence match today's hooks reference "Stop": "after stop hooks have continued
the turn eight times in a row, Claude Code overrides the next block and ends the turn. The count of consecutive
continuations resets each time Claude calls a tool." The AC-1.7 oracle's counts follow from that text and D3:
- An unbroken series of blocks runs Stop nine times, at `continuations` 0 to 8, which gives `CONTINUATION_CAP` + 1.
- A tool reset in between gives + 2.
- A `say` in between gives + 1.

D4's refusal of handlers whose type is not `command` leaves the clone unaffected, because `src/hooks/hooks.py` registers
only `FIELD_TYPE: "command"`.

## Findings

### C1 — On Windows a timed-out `run`'s output is text under `text=True`
Severity: C
Location: design.md § D9 item 3 ("output captured") and item 4, first bullet (the timeout problem)
Defect: The delta says that a `TimeoutExpired`'s `stdout` and `stderr` "are bytes or `None` whatever `text=True` says".
That is true on POSIX only. On Windows, `subprocess.run` kills the child and then sets
`exc.stdout, exc.stderr = process.communicate()`. The reader threads there read the `TextIOWrapper` pipes, so under
`text=True` both values are `str`.
Evidence: CPython 3.14.2 `subprocess.run`, the `if _mswindows:` branch ("communicate() _after_ kill() is required to
collect that and add it to the exception"). The POSIX `_check_timeout` raises with
`output=b''.join(stdout_seq) if stdout_seq else None`. A venv run of a child that writes and then sleeps past
`timeout=1` printed `win32 3.14.2 text= True str 'out' str 'err'` and `win32 3.14.2 text= False bytes b'out' bytes
b'err'`. My iteration-02 C1 trusted the docs' "always bytes … regardless of the text=True setting" over the code.
Consequence: On a local Windows run (Operability "Local runs"), a `.decode` on that path raises `AttributeError`. The
scenario still fails, but its one assertion, with the stream and the decision lines, is lost. CI's `ubuntu-latest`
gets bytes and is not affected.
Proposed-edit: D9 item 3: "output captured" → "output captured as bytes (no `text=True`)". Item 4, first bullet: replace
"recorded as a problem with the output it carries, decoded as UTF-8 with `errors="replace"`: its `stdout` and `stderr`
are bytes or `None` whatever `text=True` says, docs.python.org subprocess `TimeoutExpired`" with "recorded as a problem
with the output it carries. The scenario decodes stdout and stderr, a `TimeoutExpired`'s included, as UTF-8 with
`errors="replace"`, and treats `None` as empty. Without `text=True` these values are bytes or `None` on every platform;
on Windows `subprocess.run` refills a `TimeoutExpired`'s output from `communicate()` after the kill, and under
`text=True` that output is text."

### C2 — The client's Stop cap is a default that the environment can raise
Severity: C
Location: requirements.md § AC-1.7 (the `CONTINUATION_CAP` definition); design.md § D3 item 3; § Residuals ("Not
modelled")
Defect: The delta defines `CONTINUATION_CAP` as "the client's cap" and quotes the first clause of the hooks reference.
The same paragraph goes on: "To raise the cap, set `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`". The framework's Stop gates read
the same variable: `src/hooks/hooks.py`, `hooklib` `block_cap_env`, and the `gate_issue_loop.py` docstring "block
counter (default 8, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, clamped to [1, 64])". The fake hands its environment to every
hook (D4) but keeps a fixed cap. Where the variable is set, the gates and the fake therefore count to different caps.
The default suite is not affected, because its recorder reads no such variable and the oracle uses a literal.
Proposed-edit: AC-1.7: "`CONTINUATION_CAP` being the client's cap" → "`CONTINUATION_CAP` being the client's default
cap". D3 item 3: "the client's cap (AC-1.7)" → "the client's default cap (AC-1.7)". Add to the Residuals "Not modelled"
list: "the `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` override of the Stop cap (hooks reference "Stop")".

### D1 — `session_builder.DECODE_ERRORS` is a precedent, not an import
Severity: D
Location: design.md § Components, the paragraph after the table
Defect: "decoded with `errors="replace"` (`session_builder.DECODE_ERRORS`)" can be read as an instruction to use that
constant. The fake imports the standard library only (AC-1.1's AST oracle), and its copy runs under `-I` from
`<workspace>/client/`, so it cannot import `test/client_contract/session_builder.py`.
Proposed-edit: "(`session_builder.DECODE_ERRORS`)" → "(a constant of the fake's own, with the value of
`session_builder.DECODE_ERRORS`)".

A: 0, B: 0, C: 2, D: 1 — CLEAN

Verdict: READY
