# Best-practice review — issue #103 design, iteration 01

Sources: the venv's pytest 9.2.0, pluggy 1.7.0, pytest-xdist 3.9.0 and CPython 3.14.2; code.claude.com/docs/en/hooks,
/headless, /cli-reference; docs.github.com "Using secrets"; read 2026-12-30. No documentation MCP server for these
technologies is installed in this session.

### B1 — SessionStart's hook events are tied to `--include-hook-events`, but the client always writes them
Severity: B
Location: design.md § D6 item 1, § D4 last paragraph, § Correctness Properties AC-1.2; requirements.md § AC-1.2
Defect: D6 and the AC-1.2 oracle ("without it, `system/init` is first") write SessionStart's `hook_started` and
`hook_response` events only under the flag. The documented client writes them whether or not the flag is given.
Evidence: cli-reference `--include-hook-events`: "`SessionStart` and `Setup` hook events are always included and don't
need this flag." headless "Read session metadata": `system/init` "is the first event in the stream unless startup
events precede it: … `hook_started`, `hook_progress`, and `hook_response` events, while a configured `SessionStart` …
hook runs". The spec's own research "stream-json" says the same and names no flag.
Material-because: wrong-behaviour. The installed clone always registers SessionStart, and most of X1's plans run
without the flag (`include_hook_events=False` in `contract_resume.py`, `contract_cold_resume.py`, `runner_probe.py`).
Each such leg gets a stream that opens with `system/init`, which the client never writes, so a keeper's stream handling
gets tested against input that real legs never produce.
Proposed-edit: D6 item 1 → "SessionStart's hook events (D4), whether or not `--include-hook-events` is given
(cli-reference: they 'are always included')." D4 last paragraph, first words → "Before each SessionStart entry runs,
and with `--include-hook-events` before each PreToolUse, Stop and StopFailure entry, the fake writes …". CP AC-1.2 →
"With or without the flag, only SessionStart hook events come before the first `system/init`; without the flag, no other
hook event appears." requirements.md AC-1.2: delete "when `--include-hook-events` is given". This restates the AC to match
the research it already cites.

### C1 — A list matcher keeps the white space around each name
Severity: C
Location: design.md § D4 Matching
Defect: "a list of exact names split on `|` or `,`" does not strip the names. The hooks reference reads "list of exact
strings separated by `|` or `,` with optional surrounding whitespace", so as written `Bash, Write` would not match
`Write`.
Proposed-edit: "… split on `|` or `,`, each name stripped of surrounding white space."

### C2 — Say how argparse raises `FakeArgumentError`
Severity: C
Location: design.md § D1
Defect: CI runs Python 3.10 (`ci.yml` `python-version: '3.10'`). There, `ArgumentParser(exit_on_error=False)` still
calls `error()` and exits for unrecognized arguments and for a missing required argument or group. The fix
(gh-121019, gh-121056) was backported only to the 3.12 and 3.13 branches. `ArgumentParser.error` "prints a usage
message … and terminates the program with a status code of 2" (docs.python.org argparse).
Evidence: github.com/python/cpython/issues/121018.
Proposed-edit: append to D1: "`parse_arguments` uses an `ArgumentParser` subclass whose `error(message)` raises
`FakeArgumentError`; `exit_on_error` is not used."

### C3 — A value that parses as a UUID is not always a safe file name
Severity: C
Location: design.md § D1 (`--session-id`, `--resume`), § Security Considerations "Files"
Defect: `uuid.UUID` also accepts curly braces, 32 bare hex digits and a `urn:uuid:` prefix ("Curly braces, hyphens, and
a URN prefix are all optional", docs.python.org uuid `UUID`). A `:` in `scripts/<id>.json` is NTFS stream syntax on
Windows, and the id would differ from the canonical `session_id` that hooks receive.
Proposed-edit: D1 → "Each value must equal `str(uuid.UUID(value))`, its canonical form, so it is a safe file name."

### C4 — Name UTF-8 wherever the fake turns text into bytes or back
Severity: C
Location: design.md § D4 "Running one entry", § D5, § D3 (`park`, `ask` appends)
Defect: The design names no encoding. `subprocess` text mode and `open()` default to the locale encoding (cp1252 on a
Windows host), while the hooks run under `-X utf8` and `hooklib` reads files as UTF-8. This exact mismatch is the
measured incident recorded in `src/hooks/hooks.py`'s module docstring (the `-X utf8` bullet).
Proposed-edit: append to D4: "The payload goes to stdin as UTF-8 bytes, and stdout and stderr are decoded as UTF-8 with
`errors='replace'`." Append to D5: "The transcript and D3's appends are written with `encoding='utf-8'`, and stream lines
are `json.dumps` with the default `ensure_ascii`, so standard output is ASCII under any code page."

### C5 — Residuals leave out two documented client rules that the fake does not model
Severity: C
Location: design.md § Residuals, second bullet
Defect: (a) For Stop, the client treats exit 2 as a non-blocking error "when stdout is blank and stderr contains
`No such file` or `can't open`", but D4's table always blocks. (b) The client also merges user and local settings
("user, project, and local settings add their own hooks"), but D4 reads only `.claude/settings.json` and `--settings`.
Both quotes are from the hooks reference.
Proposed-edit: add to the "Not modelled" list: "the Stop missing-script rule (blank stdout with `No such file` or
`can't open` on stderr), and the user and local settings sources".

### C6 — In the client, `-p` is a flag and the prompt is a positional argument
Severity: C
Location: design.md § D1, first bullet
Defect: cli-reference lists `--print`, `-p` as "Print response without interactive mode", with examples such as
`claude -p --max-turns 3 "query"`. Because D1 makes the prompt "the option's value", the fake accepts only
`session_builder`'s order and refuses the order the docs show.
Proposed-edit: append "This is `session_builder.arguments`' order; the client takes the prompt positionally" to D1, and
the same difference to Residuals.

### C7 — Residual: the new job pins Node 20 actions
Severity: C
Location: design.md § D11
Defect: `actions/checkout@v4` and `actions/setup-python@v5` declare `using: node20` (their `action.yml` at those tags).
GitHub moved runners to Node 24 by default from 2026-06-16 and removed Node 20 on 2026-09-23 (blog.github.com changelog
2025-09-19). The four unchanged jobs carry the same pins (UB-2), so updating them is a change to every job, not part of
this one.
Proposed-edit: none in this change. Record it as a findings-ledger row (`issue-filing-discipline.md`).

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)

A: 0, B: 1, C: 7, D: 0
