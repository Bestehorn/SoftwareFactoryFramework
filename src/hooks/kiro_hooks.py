#!/usr/bin/env python
r"""kiro_hooks.py — the ONE entry point for every Kiro CLI hook of this framework: one interpreter per event.

Usage (wired in an agent's JSON `hooks` as a command string, no bash involved). Every `clients/kiro/agents/*.json`
descriptor carries the string `kiro_command(<event>)` builds; `<KIRO_LAUNCHER>` stands for the one-line program of
`KIRO_LAUNCHER`, which runs `.kiro/hooks-bin/kiro_hooks.py` under the current directory and exits 0 without it:
    "agentSpawn": [ { "command": "python -I -X utf8 -c \"<KIRO_LAUNCHER>\" agentSpawn" } ]
    "preToolUse": [ { "command": "python -I -X utf8 -c \"<KIRO_LAUNCHER>\" preToolUse", "matcher": "execute_bash" },
                    { "command": "python -I -X utf8 -c \"<KIRO_LAUNCHER>\" preToolUse", "matcher": "fs_write" } ]
    "stop":       [ { "command": "python -I -X utf8 -c \"<KIRO_LAUNCHER>\" stop" } ]
Every descriptor carries the `fs_write` entry, beside the `execute_bash` entry where it has one, so a call of the
write tool (`fs_write`, which the descriptors' `tools` lists also name `write`) reaches the gates whose `TOOLS` name
it, the `framework-paths` gate among them, as a shell call reaches the shell gates.
The descriptors name the shared interpreter, `python`, so the host must resolve `python`: Kiro has no per-host layer
for an agent's hooks, so on a host where only `python3` resolves no gate would start. `prompts/setup-kiro.txt` checks
the host with `hooks.py interpreter` on macOS and Linux before it installs the descriptors.

The gates are the Claude Code gates (`hooklib.py`, `hooks.py`, `gate_*.py` — install them beside this file) run
with the Kiro host: state under `.kiro/agent-state/`, rules under `.kiro/steering/`, hooks under
`.kiro/hooks-bin/`. Only the block conventions differ, and they are applied here:
  * agentSpawn: stdout is added to the agent's context; exit 0.
  * preToolUse: exit 2 blocks, stderr is returned to the model (identical to Claude Code).
  * stop: a block is `{"decision":"block","reason":"..."}` on STDOUT with exit 0; Kiro feeds the reason back
    as a new user message. Exit 0 with no JSON lets the agent stop.
Kiro CLI 3.1.0 and later fire a `PostCompact` hook after a V3 session compacts (kiro.dev/docs/hooks/types); `EVENTS`
does not register it, so the re-inject runs at every agentSpawn (launch and relaunch). Without the library (missing
or truncated beside this file) a stop still blocks and a push is still refused, as in hooks.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import hooks  # noqa: E402

EVENTS = {
    "agentSpawn": "session-start",
    "preToolUse": "pre-tool-use",
    "postToolUse": "post-tool-use",
    "stop": "stop",
}

# The launcher: the program every Kiro agent descriptor runs with `python -I -X utf8 -c "<KIRO_LAUNCHER>" <event>`
# (`kiro_command`). Single quotes only, so it survives a JSON string and a shell double-quoted argument unchanged; it
# runs `.kiro/hooks-bin/kiro_hooks.py` under the current directory with the event, and exits 0 when that file is absent.
KIRO_LAUNCHER = (
    "import os,sys,runpy;"
    "p=os.path.join(os.getcwd(),'.kiro','hooks-bin','kiro_hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"
)


def kiro_command(event: str, interpreter: str = hooks.SHARED_INTERPRETER) -> str:
    """The hook command a Kiro agent descriptor carries for `event`: the interpreter, the interpreter flags of
    `hooks.py`, `-c`, the launcher in double quotes, and the event."""
    return f'{interpreter} {" ".join(hooks.INTERPRETER_FLAGS)} -c "{KIRO_LAUNCHER}" {event}'


def main(argv: "list[str]") -> int:  # noqa: C901 — Kiro's block conventions per event, in one place
    if len(argv) < 2 or argv[1] not in EVENTS:
        sys.stderr.write(__doc__ or "")
        return 2
    event = EVENTS[argv[1]]
    payload_text = sys.stdin.read() if not sys.stdin.isatty() else ""
    if hooks.lib is None:
        code, out, message = hooks.degraded(event, payload_text)
        if event == "stop" and code == 2:
            sys.stdout.write(json.dumps({"decision": "block", "reason": message}) + "\n")
            return 0
        if out:
            sys.stdout.write(out)
        if message:
            sys.stderr.write(message)
        return code
    decision = hooks.dispatch(event, payload_text, host=hooks.lib.KIRO, hooks_dir=HERE)
    if event == "stop":
        if decision.blocked:
            sys.stdout.write(json.dumps({"decision": "block", "reason": decision.stderr}) + "\n")
            return 0
        if decision.stderr:
            sys.stderr.write(decision.stderr)
        return 0
    if decision.stdout:
        sys.stdout.write(decision.stdout)
    if decision.stderr:
        sys.stderr.write(decision.stderr)
    return decision.exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
