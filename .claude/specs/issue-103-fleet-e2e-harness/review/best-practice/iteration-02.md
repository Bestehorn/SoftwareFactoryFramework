# Best-practice review — issue #103 design, iteration 02 (delta d249a04..54477be)

Sources, read 2026-12-30: code.claude.com/docs/en/cli-reference, /hooks, /agent-sdk/agent-loop; docs.python.org/3.10
argparse, subprocess, sys, json; the venv's CPython 3.14.2. No documentation MCP server for these technologies is
installed in this session.

## Iteration-01 B finding

- **B1 (SessionStart's hook events are always in the stream): CLOSED.** design.md § D6 item 1: "SessionStart's hook
  events (D4), whether or not `--include-hook-events` is given (cli-reference: "SessionStart and Setup hook events are
  always included")"; § D4 last paragraph: "Before each SessionStart entry runs, and with `--include-hook-events` before
  each PreToolUse, Stop and StopFailure entry, the fake writes a `system`/`hook_started` event"; § Correctness
  Properties AC-1.2: "With or without the flag, only SessionStart hook events come before the first `system/init`;
  without it, no other hook event appears"; requirements.md § AC-1.2: "with or without `--include-hook-events`, which
  adds the other events' hook events". The cli-reference row reads today: "`SessionStart` and `Setup` hook events are
  always included and don't need this flag."

Iteration-01 C1, C2, C3, C5, C6 and C7 are applied (D4 Matching; D1; D1 and Security "Files"; Residuals; D1 and
Residuals; Residuals). C4 is applied except for its decode-errors and stream parts (C3 below). AC-1.7's cap clause
matches the hooks reference "Stop": "after stop hooks have continued the turn eight times in a row, Claude Code
overrides the next block and ends the turn" and "The count of consecutive continuations resets each time Claude calls a
tool".

## Findings

### B1 — `-h` and `--help` bypass the overridden `error` and exit 0
Severity: B
Location: design.md § D1 (the parser sentence, and "Any other argument … raises `FakeArgumentError`"); requirements.md
§ AC-1.1, § AC-1.2
Defect: D1 sends refusals through an overridden `ArgumentParser.error` but leaves `add_help` at its default. An
argument list that holds `-h` or `--help` beside `-p <prompt>` therefore reaches argparse's help action. That action
prints usage to stdout and calls `parser.exit()` with status 0, so `error` never runs.
Evidence: docs.python.org/3.10 argparse `action`: "'help' - This prints a complete help message for all the options in
the current parser and then exits. By default a help action is automatically added to the parser." In CPython 3.14.2,
`argparse._HelpAction.__call__` is `parser.print_help()` then `parser.exit()`. A venv run of a subclass whose `error`
raises gave `['--bare', '--verbose'] Refused: unrecognized arguments: --bare`, `['-h'] SystemExit code 0` and
`['--help'] SystemExit code 0`, with the usage text on stdout each time; `['-h']` exited 0 even though a required
option was missing. With `add_help=False`, the same parser gave `['-h', '--verbose'] Refused: unrecognized arguments:
-h`. My iteration-01 C2 edit had the same gap.
Material-because: AC-1.1 ("IF it is given an argument outside that set, THEN it SHALL exit non-zero naming the
argument") is contradicted for `-h` and `--help`, and the usage text breaks AC-1.2's "one JSON object per line" on
stdout.
Proposed-edit: D1, the parser sentence → "The parser has `add_help=False`, so `-h` and `--help` are refused like any
other argument, and `allow_abbrev=False`, so `--verb` is not taken for `--verbose`. It overrides
`ArgumentParser.error` to raise `FakeArgumentError`: …" (the rest unchanged).

### C1 — A timed-out fake's output is bytes or `None`
Severity: C
Location: design.md § D9 item 4, first bullet
Defect: "recorded as a problem with the output it carries" does not say that this output is not text. The subprocess
docs on `TimeoutExpired.output` say: "This is always bytes when any output was captured regardless of the `text=True`
setting. It may remain `None` instead of `b''` when no output was observed" (`stderr` likewise). A `str.join` of the
problems raises `TypeError` on bytes, and it would do so on exactly the path R5 added. The one assertion, with its
decision lines, would then be lost.
Proposed-edit: append "…, decoded as UTF-8 with `errors='replace'` (a `TimeoutExpired`'s `stdout` and `stderr` are
bytes or `None` whatever `text=True` says)".

### C2 — The max-turns count matches the client's only while each assistant event is its own response
Severity: C
Location: requirements.md § AC-1.7 (the `--max-turns` clause); design.md § D6 item 3
Defect: The delta counts assistant events, but the client counts responses. The agent-loop page says: "A turn is one
pass through the loop: Claude produces output, and if it includes tool calls, the SDK executes them …" and "Count each
turn with tool calls, plus one for the final text-only response". Assistant messages each carry "a single content
block … and the messages from one response share a message ID" ("Turns and messages", "Message types"). D6 gives each
assistant event a `message.id` but does not say the id is fresh, and research "stream-json"'s sample line uses
`msg_1`. If events share an id, several of them form one response.
Proposed-edit: D6 item 3 → "`message` with a fresh `id`, so each assistant event is one response and their count is
the client's turn count (agent-loop "Turns and messages"), …". Residuals → add "a `say` step is a response of its own;
in the client a text-only response ends the loop, so a text before a tool call shares that call's turn."

### C3 — Decode errors and the stream's encoding are still unnamed
Severity: C
Location: design.md § Components, the paragraph after the table
Defect: "Hook stdin, stdout and stderr … are read and written as UTF-8" names no error handler. `strict` therefore
applies, and one undecodable byte on a hook's stderr raises `UnicodeDecodeError` in the fake. X1 reads the same
channel with `session_builder.DECODE_ERRORS = "replace"` ("an undecodable byte is replaced, never raised"). The stream
goes through `sys.stdout`, which on Windows uses "the system locale encoding (i.e. the ANSI codepage)" for pipes
(docs.python.org sys), while `stream_reader.py` reads it as `TEXT_ENCODING = "utf-8"`. The `json.dumps` default keeps
the stream safe ("If ensure_ascii is true (the default), the output is guaranteed to have all incoming non-ASCII
characters escaped"), but the design does not say so.
Proposed-edit: after "as UTF-8" add ", a hook's stdout and stderr decoded with `errors='replace'`
(`session_builder.DECODE_ERRORS`)"; after "one line per event" add ", each `json.dumps` with its default
`ensure_ascii`, so the stream is ASCII under any code page".

A: 0, B: 1, C: 3, D: 0 — NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
