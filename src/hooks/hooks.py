#!/usr/bin/env python
"""hooks.py — the ONE entry point for every Claude Code hook of this framework: one interpreter per event.

Usage:
    python .claude/hooks/hooks.py session-start     # SessionStart: register, scoped temp, re-inject
    python .claude/hooks/hooks.py pre-tool-use      # PreToolUse: env vars, fleet stop, sleep, push gate, claim,
                                                    #             merge steward, filing, archive-after-verdict,
                                                    #             framework-paths (+ project)
    python .claude/hooks/hooks.py post-tool-use     # PostToolUse: project gates only (none shipped)
    python .claude/hooks/hooks.py stop              # Stop: evidence gate, no-idle-wait, loop brake, session verdict
    python .claude/hooks/hooks.py stop-failure      # StopFailure: record a turn an API error ended (resume request)
    python .claude/hooks/hooks.py selftest          # prove the registered launch form executes and blocks
    python .claude/hooks/hooks.py registration      # print the settings.json hooks block to install
    python .claude/hooks/hooks.py registration --check  # judge the file that registers (settings.json or local file)
    python .claude/hooks/hooks.py registration --local  # record this host's per-host entries (settings.local.json)
    python .claude/hooks/hooks.py registration --local --no-commit  # record every entry (settings.local.json)
    python .claude/hooks/hooks.py interpreter       # print the hook interpreter of this host: `<name> <path>`

HOW IT IS REGISTERED (exec form, `python`, through the LAUNCHER):
    { "type": "command", "command": "python",
      "args": ["-I", "-X", "utf8", "-c", "<LAUNCHER>", "pre-tool-use"], "timeout": 30 }
where <LAUNCHER> is the one-line program `LAUNCHER` below (print the exact block with `registration`). Four
things the launch buys, each from a measured incident:
  * `-I` (isolated mode): the interpreter ignores PYTHONHOME, PYTHONPATH and the other PYTHON* variables a
    session may carry; one leaked PYTHONHOME otherwise stops every hook with an interpreter that cannot find
    its own standard library. The dispatcher puts its own directory on sys.path itself.
  * `-X utf8`: the payload is read and the decision written in UTF-8 whatever the console code page. A piped
    Windows python defaulted to cp1252 and changed 33 of 117 corpus decisions (27 wrong refusals).
  * `-c` + an existence check: a MISSING dispatcher exits 0 instead of python's exit 2. A worktree checked out
    from a branch that predates the install has no `.claude/hooks/hooks.py`; `python <missing file>` exits 2,
    which the harness reads as a BLOCK — a resumed worktree session had every Bash and Write call refused.
    The bash hooks failed OPEN in the same situation (exit 127 is non-blocking), and so does this.
  * `CLAUDE_PROJECT_DIR` is taken from the environment the harness exports, so the registration holds no path.

THE HOOK INTERPRETER OF A HOST (`hooklib.hook_interpreter`, printed by `interpreter`): `python` when it resolves to
an executable exec form can start, else `python3`. The shared block above, in the tracked settings.json, names
`python`. A host whose answer is `python3` records the same entries, naming `python3` and ending with
PER_HOST_MARKER, in the local settings file Claude Code reads for the project (`registration --local`); the
harness runs the entries of both files. A per-host hook steps aside — it exits 0 with no output — on a host whose
answer is `python`, where the shared entry starts the same event, so no gate runs twice. A checkout that commits no
settings.json records every entry in that local file instead (`registration --local --no-commit`), each naming the
host's answer and ending with NO_COMMIT_MARKER; such a hook never steps aside, and `registration --check` and the
self-test judge that file wherever settings.json holds no framework entry.

Why one dispatcher per event: the harness spawns one process per registered hook, and a Windows python start
costs the better part of a second — four PreToolUse gates as four processes cost four starts on EVERY shell
command. One process reads the payload once, resolves the run once, and runs every gate of the event.

GATE DISCOVERY. Every `gate_*.py` beside this file that declares `EVENT`, `ORDER` and `run(ctx)` is a gate;
`TOOLS` (a set of tool names, PreToolUse only; absent = every tool) is its matcher. The framework's gates use
ORDER 10..90; a PROJECT adds its own gate as `gate_<name>.py` with an ORDER above 100 (or below 10 to run
first) — no second dispatcher, no second registration. A project-specific `Write`/`Edit` gate declares
`TOOLS = {"Write", "Edit"}`; the PreToolUse matcher is DERIVED from every gate's TOOLS (`registration` prints it —
re-paste after adding a gate), never widened by hand.
`hooks.config.json` beside this file, `{"disabled_gates": ["spec-tdd-gate"]}`, switches a gate off by its
HOOK name; the self-test honours it.

Decision semantics (the harness contract: exit 0 allows, exit 2 blocks and shows stderr to the agent):
  * session-start: every gate runs; stdout is MERGED as context — plain text is joined, and when any gate
    returns a JSON object (`systemMessage`, `hookSpecificOutput.additionalContext`) the parts are merged into
    ONE object, because two objects on stdout are not JSON and the harness would discard both; exit is
    ALWAYS 0 (SessionStart cannot block, and exit 2 would show stderr to the user only).
  * pre-tool-use: gates whose TOOLS match run in ORDER; the first block wins; a gate that raises is skipped
    with a note on stderr (fail OPEN on an ordinary command — the push gate fails closed on a push itself).
  * post-tool-use: the same, for gates a PROJECT declares with EVENT = "post-tool-use" (the framework ships
    none); exit 2 shows stderr to the agent although the tool already ran. `registration` emits the
    PostToolUse entry only when such a gate exists.
  * stop: EVERY gate runs so every decision-log line is written; any block wins and every block message is
    delivered; a gate that raises REFUSES the stop (fail CLOSED), because a gate whose machinery is broken
    must not look like a gate that is satisfied.
  * stop-failure: the harness fires StopFailure INSTEAD of Stop when an API error ends the turn, and gives it no
    decision control. Every gate runs (they record); exit is ALWAYS 0; a gate that raises is noted and skipped.

THE LIBRARY IS IMPORTED DEFENSIVELY. A missing, truncated or syntax-broken `hooklib.py` would otherwise end this
process with exit 1 — a non-blocking error the harness proceeds past, i.e. every gate silently inert, which is
the exact failure class this rewrite exists to end. Without the library: a Stop REFUSES (fail closed); a
PreToolUse runs a library-free classifier that still bans `--no-verify` and still refuses a `git push` (the two
decisions that must never depend on state), and allows everything else; a SessionStart exits 0 and prints the
one-line contract plus the reason. The degraded Stop refusal is CAPPED like every gate (default 8, the same
`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`), with its own counter file, so a broken library can never wedge a session.
"""

from __future__ import annotations

import copy
import importlib
import json
import os
import re
import shutil
import subprocess  # nosec B404  # the self-test spawns the interpreter with a fixed argv, never a shell
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

LIB_ERROR: Optional[str] = None
try:
    import hooklib as lib  # noqa: E402

    if not callable(getattr(lib, "selftest", None)) or not lib.selftest():
        raise ImportError("hooklib.py is truncated: its last definition, selftest(), is missing")
except Exception as _exc:  # noqa: BLE001 — any import failure takes the degraded paths below
    lib = None  # type: ignore[assignment]
    LIB_ERROR = f"{_exc.__class__.__name__}: {_exc}"

VERSION = "2026.10.26-python-6"
EVENTS = ("session-start", "pre-tool-use", "post-tool-use", "stop", "stop-failure")
EVENT_KEYS = {
    "session-start": "SessionStart",
    "pre-tool-use": "PreToolUse",
    "post-tool-use": "PostToolUse",
    "stop": "Stop",
    "stop-failure": "StopFailure",
}
#: Events whose exit code the harness ignores or must never see as a block: every gate runs, the exit is 0.
NON_BLOCKING_EVENTS = ("session-start", "stop-failure")
DEFAULT_BLOCK_CAP = 8
REINJECT_SOURCES = {"compact", "resume", "startup", ""}  # an absent source (Kiro agentSpawn) re-injects
CONFIG_FILENAME = "hooks.config.json"
#: A dispatcher installed for Claude Code runs from `<directory>/.claude/hooks`.
CLAUDE_DIRNAME = ".claude"
HOOKS_DIRNAME = "hooks"
#: The library-free Stop counter's directory under the directory it counts for, beside the gates' counters
#: (`hooklib.counter_path`); a constant of this module because it is used when the library cannot be imported.
DEGRADED_COUNTERS_DIR = Path(CLAUDE_DIRNAME) / "agent-state" / "issue-work-orchestrator" / ".stop-gate-counters"

# The launcher: the program the registration runs with `python -I -X utf8 -c <LAUNCHER> <event>`. Single quotes
# only, no backslash and no `${`, so it survives a JSON string and a shell double-quoted argument unchanged.
# `sys.argv[0]` is '-c' under `-c`, so the event is `sys.argv[1]` both here and inside the dispatcher.
# It runs before anything of the framework can be imported, so it reads the root record itself, with the grammar
# `hooklib.framework_root` and `framework_settings.framework_roots` apply (test/test_framework_root_agreement.py holds
# the readers to the same answers) and without starting a process: `framework-root.json` in the git common directory
# of the project directory, found through its `.git` directory or `gitdir:` file and the `commondir` file. No record:
# the project's own `.claude/hooks/hooks.py`, as before. A usable root: `<root>/.claude/hooks/hooks.py`. Either file
# absent: exit 0 and no gate starts. A record that is present and not usable: exit 1 with one line on standard error
# naming the record and no dispatcher started, which the harness reports as a non-blocking error.
LAUNCHER = (
    "import os,sys,runpy;"
    "d=os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd();"
    "g=os.path.join(d,'.git');"
    "t=os.path.isfile(g) and open(g,'rb').read().decode('utf-8','replace').strip() or '';"
    "g=g if os.path.isdir(g) else t.startswith('gitdir:') and os.path.join(d,t[7:].strip()) or '';"
    "c=os.path.join(g,'commondir');"
    "c=g and (os.path.isfile(c) and os.path.join(g,open(c,'rb').read().decode('utf-8','replace').strip()) or g);"
    "f=c and os.path.join(c,'framework-root.json');"
    "e=f and os.path.exists(f);"
    "b=(e and os.path.isfile(f) and open(f,'rb').read().decode('latin-1') or '')"
    ".replace(chr(13),'').replace(chr(10),'');"
    "s=b.split(chr(34));"
    "v=all(' '<=x<='~' for x in b) and chr(92) not in b and len(s)==5"
    " and s[0].strip(' ')=='{' and s[1]=='root' and s[2].strip(' ')==':' and s[4].strip(' ')=='}' and s[3] or '';"
    "u=v and os.path.isabs(v) and (os.name!='nt' or v[1:3]==':/')"
    " and ' /' not in v+'/' and './' not in v+'/' and os.path.isdir(v);"
    "e and not u and sys.exit('no usable framework root in '+f);"
    "p=os.path.join(u and v or d,'.claude','hooks','hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"
)
#: The launcher text of every earlier release, verbatim, newest first. A registration written with one still counts as
#: the framework's entry (`_is_launcher_hook`, `_is_framework_entry`, `_is_dispatcher_entry`), so `registration
#: --local` replaces it and `registration --check` reports its launch as LAUNCH_PREVIOUS; until the project registers
#: again it starts `<project>/.claude/hooks/hooks.py` and reads no root record.
PREVIOUS_LAUNCHERS = (
    "import os,sys,runpy;"
    "p=os.path.join(os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd(),'.claude','hooks','hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')",
)
#: Every launcher text a framework entry may hold: this release's, then the earlier ones.
KNOWN_LAUNCHERS = (LAUNCHER, *PREVIOUS_LAUNCHERS)
#: The `launch` field `--check` reports for a framework entry, by the launcher text its args hold.
LAUNCH_CURRENT = "the launcher"
LAUNCH_PREVIOUS = "a previous launcher"
LAUNCH_OLDER_FORM = "an older command form"
INTERPRETER_FLAGS = ["-I", "-X", "utf8"]
#: The interpreter the shared registration names (`hooklib.HOOK_INTERPRETERS[0]`). A constant of this module because
#: the shared block is printed even when the library cannot be imported.
SHARED_INTERPRETER = "python"
#: The last argument of a per-host hook: the entry a host whose hook interpreter is not the shared one records in its
#: local settings file. The dispatcher strips it, and steps aside where the shared entry starts the same event.
PER_HOST_MARKER = "--per-host"
#: The last argument of a no-commit hook, and the option's name: `registration --local --no-commit` records every
#: entry in the local settings file, naming the hook interpreter. The dispatcher strips it; such a hook never steps
#: aside.
NO_COMMIT_MARKER = "--no-commit"
#: The dispatcher's path in an older command form: a `.claude/settings.json` entry naming it is a framework entry.
DISPATCHER_PATHS = (".claude/hooks/hooks.py", ".claude\\hooks\\hooks.py")
#: The interpreter a remedy names when no hook interpreter resolves.
UNKNOWN_INTERPRETER = "<hook interpreter>"
#: The settings fields the registration writes and reads.
FIELD_HOOKS = "hooks"
FIELD_TYPE = "type"
FIELD_COMMAND = "command"
FIELD_ARGS = "args"
FIELD_TIMEOUT = "timeout"
FIELD_MATCHER = "matcher"
#: The fields of a framework entry that `--check` and the per-host check compare, in report order.
COMPARED_FIELDS = ("matcher", "timeout", "command", "event", "launch")
LOCAL_REGISTRATION = "registration --local"
NO_COMMIT_REGISTRATION = f"{LOCAL_REGISTRATION} {NO_COMMIT_MARKER}"
#: What a command line names besides an event (the usage and the unknown-event message).
SUBCOMMANDS = (
    "selftest",
    "registration",
    "registration --check",
    "registration --local",
    "interpreter",
    "version",
    NO_COMMIT_REGISTRATION,
)
# A timed-out hook renders NO decision and the action proceeds, so a tight timeout is a fail-open. PreToolUse
# is 60 s because `claim-before-worktree` asks the tracker (its own 25 s limit) after a cold Windows start.
REGISTRATION_TIMEOUTS = {"session-start": 30, "pre-tool-use": 60, "post-tool-use": 30, "stop": 60, "stop-failure": 30}
# The matcher of a tool event is the UNION of the tools its discovered gates declare (`tool_matcher`); this is
# the default when no gate can be read. A gate declaring no TOOLS matches every tool, so the matcher is dropped.
REGISTRATION_MATCHERS = {"pre-tool-use": "Bash", "post-tool-use": "Bash"}
#: A project gate takes an ORDER above this (or below 10); the self-test leaves project gates out of its scratch
#: project, because their libraries (`scripts/...`) are not copied there.
PROJECT_ORDER_FLOOR = 100
ORDER_RE = re.compile(r"^ORDER\s*=\s*(-?\d+)", re.MULTILINE)

Gate = Tuple[str, int, Optional[Set[str]], Callable[[Any], Any]]


def load_config(hooks_dir: Path) -> Dict[str, Any]:
    """`hooks.config.json` beside the dispatcher; an absent or unreadable file is an empty configuration."""
    path = hooks_dir / CONFIG_FILENAME
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def disabled_gates(hooks_dir: Path) -> Set[str]:
    value = load_config(hooks_dir).get("disabled_gates", [])
    return {str(name) for name in value} if isinstance(value, list) else set()


def discover_gates(event: str, hooks_dir: Path) -> List[Gate]:
    """Every `gate_*.py` in hooks_dir declaring EVENT == event, as (HOOK name, ORDER, TOOLS, run), in ORDER.
    A module that fails to import is reported on stderr and skipped: one broken project gate must not take the
    framework's gates down with it (the Stop fail-closed policy applies to a gate that RUNS and raises)."""
    if str(hooks_dir) not in sys.path:
        sys.path.insert(0, str(hooks_dir))
    # A gate file written after an earlier discovery in this process (a test, a project install mid-session) is
    # invisible to the path finder's cached directory listing until the caches are dropped.
    importlib.invalidate_caches()
    gates: List[Gate] = []
    for path in sorted(hooks_dir.glob("gate_*.py")):
        try:
            module = importlib.import_module(path.stem)
        except Exception as exc:  # noqa: BLE001 — see the docstring
            sys.stderr.write(
                f"hooks.py: gate module {path.name} failed to import ({exc.__class__.__name__}: {exc}); skipped.\n"
            )
            continue
        if getattr(module, "EVENT", None) != event or not callable(getattr(module, "run", None)):
            continue
        name = str(getattr(module, "HOOK", path.stem))
        order = getattr(module, "ORDER", 500)
        tools = getattr(module, "TOOLS", None)
        gates.append((name, int(order) if isinstance(order, int) else 500, set(tools) if tools else None, module.run))
    gates.sort(key=lambda g: (g[1], g[0]))
    return gates


def dispatch(  # noqa: C901 — the per-event policy, in one place
    event: str,
    payload_text: str,
    host: Any = None,
    environ: Optional[dict] = None,
    cwd: Optional[Path] = None,
    hooks_dir: Optional[Path] = None,
    *,
    host_root: Optional[Path] = None,
) -> Any:
    """Run every gate of `event` against the payload and combine their decisions into a hooklib.Decision.
    Never raises for a gate failure; requires the library (callers without it take `degraded`)."""
    if lib is None:
        raise ImportError(LIB_ERROR or "hooklib unavailable")
    if event not in EVENTS:
        raise SystemExit(_unknown_event(event=event))
    directory = hooks_dir or HERE
    payload = lib.Payload.parse(payload_text)
    ctx = lib.Context(
        payload=payload, host=host or lib.CLAUDE, environ=environ, hooks_dir=directory, cwd=cwd, host_root=host_root
    )
    off = disabled_gates(directory)
    gates = [g for g in discover_gates(event, directory) if g[0] not in off]
    if event == "session-start" and payload.source not in REINJECT_SOURCES:
        gates = [g for g in gates if g[0] != "continuous-work-reinject"]
    if event in ("pre-tool-use", "post-tool-use") and payload.tool_name:
        gates = [g for g in gates if g[2] is None or payload.tool_name in g[2]]

    stdout: List[str] = []
    stderr: List[str] = []
    blocked = False
    for name, _order, _tools, gate in gates:
        try:
            decision = gate(ctx)
        except Exception:  # noqa: BLE001 — the policy per event is what matters, not the exception type
            detail = traceback.format_exc().strip().splitlines()[-1]
            if event == "stop":
                stderr.append(
                    f"{name}: ABORTED ({detail}) before reaching a decision — refusing the stop rather "
                    "than allowing it unchecked. Fix the hook or its library, then continue working.\n"
                )
                lib.decision_log(ctx.state_base, name, "ABORTED", detail)
                blocked = True
            else:
                stderr.append(f"{name}: skipped after an internal error ({detail}).\n")
                lib.decision_log(ctx.state_base, name, "ERROR", detail)
            continue
        if decision.stdout:
            stdout.append(decision.stdout)
        if decision.stderr:
            stderr.append(decision.stderr)
        if decision.blocked:
            blocked = True
            ctx.blocked_by.append(name)
            if event == "pre-tool-use":
                break
    if event in NON_BLOCKING_EVENTS:
        blocked = False
    return lib.Decision(2 if blocked else 0, merge_stdout(stdout), "".join(stderr))


def _unknown_event(event: str) -> str:
    return f"hooks.py: unknown event '{event}' (expected {' | '.join([*EVENTS, *SUBCOMMANDS])})"


def merge_stdout(parts: List[str]) -> str:  # noqa: C901 — two output grammars merged in one pass
    """One stdout from many gates. Plain text is joined with blank lines. When any part is a JSON object the
    result is ONE JSON object: `systemMessage` strings are joined, `hookSpecificOutput.additionalContext`
    strings are joined (plain-text parts join them there, so no context is lost), scalar keys keep the first
    value, and `hookSpecificOutput.hookEventName` keeps the first. Two objects on stdout would be invalid JSON."""
    parts = [p for p in parts if p and p.strip()]
    objects: List[Dict[str, Any]] = []
    texts: List[str] = []
    for part in parts:
        stripped = part.strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                loaded = json.loads(stripped)
            except ValueError:
                texts.append(part)
                continue
            if isinstance(loaded, dict):
                objects.append(loaded)
                continue
        texts.append(part)
    if not objects:
        return "\n".join(texts)
    merged: Dict[str, Any] = {}
    specific: Dict[str, Any] = {}
    for obj in objects:
        for key, value in obj.items():
            if key == "hookSpecificOutput" and isinstance(value, dict):
                for skey, svalue in value.items():
                    if skey == "additionalContext" and isinstance(svalue, str):
                        specific[skey] = (specific.get(skey, "") + "\n" + svalue).strip("\n")
                    else:
                        specific.setdefault(skey, svalue)
            elif key == "systemMessage" and isinstance(value, str):
                merged[key] = (merged.get(key, "") + "\n" + value).strip("\n")
            else:
                merged.setdefault(key, value)
    if texts:
        specific["additionalContext"] = (specific.get("additionalContext", "") + "\n" + "\n".join(texts)).strip("\n")
    if specific:
        merged["hookSpecificOutput"] = specific
    return json.dumps(merged)


# ---------------------------------------------------------------------------------------------------------
# The library-free fallback. Deliberately duplicates the two command predicates rather than importing them:
# this code must run when the library cannot be imported at all.
# ---------------------------------------------------------------------------------------------------------

_QUOTED_RE = re.compile(r'"[^"]*"|\'[^\']*\'')
# `\s` in the separator class, not a space: a newline separates commands too, and `cd x` followed by
# `git push --no-verify` on the next line slipped past a space-only class (measured).
_COMMIT_RE = re.compile(r"(^|\s)git\s+([^;&|\n]*\s)?commit(\s|$)")
_PUSH_RE = re.compile(r"(^|\s)git\s+([^;&|\n]*\s)?push(\s|$)")
_STASH_RE = re.compile(r"stash\s+push")
_BYPASS_RE = re.compile(r"(--no-verify|\s-n(\s|$))")
# One simple command at a time: `git status` on one line and `commit` on the next are two commands.
_SEPARATOR_RE = re.compile(r"\|\||&&|[;&|\n]")


def _degraded_payload(payload_text: str) -> Dict[str, Any]:
    try:
        payload = json.loads(payload_text or "{}")
    except ValueError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _degraded_state_owner(payload: Dict[str, Any]) -> Path:
    """The directory whose agent state holds the library-free Stop counter: the directory above the `.claude/hooks`
    this dispatcher runs from — the framework root the launcher resolved, or the project itself when no record names
    one — else, for a copy that does not run from one, CLAUDE_PROJECT_DIR, the payload's cwd, the working directory."""
    if HERE.name == HOOKS_DIRNAME and HERE.parent.name == CLAUDE_DIRNAME:
        return HERE.parent.parent
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or str(payload.get("cwd") or "") or os.getcwd())


def _degraded_stop(payload: Dict[str, Any], why: str) -> Tuple[int, str, str]:
    """The library-free Stop refusal, CAPPED. Without a cap a broken library refused every turn-end of every
    session forever (measured); the cap stands the gate down after DEFAULT_BLOCK_CAP consecutive refusals,
    saying so, exactly as the real gates do. The counter lives beside theirs, keyed on the session, in the agent
    state of `_degraded_state_owner`."""
    sid = str(payload.get("session_id") or "")
    sid8 = re.sub(r"[^A-Za-z0-9_-]", "", sid)[:8] or "nosession"
    counter = _degraded_state_owner(payload=payload) / DEGRADED_COUNTERS_DIR / f"degraded-{sid8}.count"
    raw_cap = os.environ.get("CLAUDE_CODE_STOP_HOOK_BLOCK_CAP", "")
    cap = int(raw_cap) if raw_cap.isdigit() and 1 <= int(raw_cap) <= 64 else DEFAULT_BLOCK_CAP
    try:
        blocks = int(re.sub(r"[^0-9]", "", counter.read_text(encoding="utf-8")) or "0") if counter.is_file() else 0
    except OSError:
        blocks = 0
    if blocks >= cap:
        return (
            0,
            "",
            why + f"standing down after {blocks} consecutive refusals so the session cannot wedge. THE WORK IS NOT\n"
            "JUDGED: no gate has run. Restore hooklib.py (python .claude/hooks/hooks.py selftest), then continue.\n",
        )
    try:
        counter.parent.mkdir(parents=True, exist_ok=True)
        counter.write_text(str(blocks + 1), encoding="utf-8")
    except OSError:
        return 0, "", why + "cannot count its refusals; standing down rather than refusing without a way out.\n"
    return (
        2,
        "",
        why + f"refusing the stop rather than allowing it unchecked (refusal {blocks + 1} of {cap}). Restore\n"
        "hooklib.py, then continue working.\n",
    )


def degraded(event: str, payload_text: str) -> Tuple[int, str, str]:
    """-> (exit code, stdout, stderr) for an event when hooklib cannot be imported."""
    why = f"hooks.py: the hook library cannot be loaded ({LIB_ERROR}) — "
    payload = _degraded_payload(payload_text)
    if event == "stop":
        return _degraded_stop(payload, why)
    if event == "stop-failure":
        return 0, "", why + "the API-error turn end was not recorded; nothing will queue its resume.\n"
    if event in ("pre-tool-use", "post-tool-use"):
        command = (payload.get("tool_input") or {}).get("command", "")
        stripped = _QUOTED_RE.sub("", command if isinstance(command, str) else "")
        segments = [segment for segment in _SEPARATOR_RE.split(stripped) if segment.strip()]
        commits = [segment for segment in segments if _COMMIT_RE.search(segment)]
        pushes = [segment for segment in segments if _PUSH_RE.search(segment) and not _STASH_RE.search(segment)]
        is_push = bool(pushes)
        if event == "post-tool-use":
            return 0, "", ""
        if any(_BYPASS_RE.search(segment) for segment in commits):
            return 2, "", "spec-tdd-gate: 'git commit --no-verify'/-n is forbidden. Fix the reported issue instead.\n"
        if any("--no-verify" in segment for segment in pushes):
            return (
                2,
                "",
                "spec-tdd-gate: 'git push --no-verify' is forbidden. Fix the cause instead of bypassing the hook.\n",
            )
        if is_push:
            return (
                2,
                "",
                why + "refusing the PUSH rather than allowing it unverified. Restore hooklib.py, then push.\n",
            )
        return 0, "", ""
    # session-start: never break startup, but never lose the contract either — it is exactly when the library
    # is broken that the agent must still hear it. Stdout is context; the reason goes to the debug log.
    return (
        0,
        "## Continuous work is in force (.claude/rules/continuous-work.md)\n\n"
        "A turn ends when the WORK IS FINISHED or a Proven Exception applies (irreversible action, sensitive\n"
        "information, genuine design fork, hard blocker) — never to ask permission to continue. The hook library\n"
        f"of this project is broken ({LIB_ERROR}); no gate is judging this session until\n"
        "`python .claude/hooks/hooks.py selftest` passes again — repair it as part of the work.\n",
        why + "no gate ran at SessionStart; the session is unregistered and ungated until the library is restored.\n",
    )


def tool_matcher(event: str, hooks_dir: Path) -> Optional[str]:
    """The settings.json matcher for a tool event: the union of the tools its gates declare, `|`-joined, so a
    project gate on Write or Edit is reached without a hand-edited block (the prompt forbids retyping one).
    None when some gate declares no TOOLS (it judges every tool) — the entry then carries no matcher."""
    if event not in REGISTRATION_MATCHERS:
        return None
    if lib is None:
        return REGISTRATION_MATCHERS[event]
    tools: Set[str] = set()
    for _name, _order, gate_tools, _run in discover_gates(event, hooks_dir):
        if gate_tools is None:
            return None
        tools |= gate_tools
    return "|".join(sorted(tools)) if tools else REGISTRATION_MATCHERS[event]


def registration_block(
    project_dir_placeholder: str = "${CLAUDE_PROJECT_DIR}", interpreter: Optional[str] = None, no_commit: bool = False
) -> str:
    """The exact `hooks` block for settings.json. The launcher reads CLAUDE_PROJECT_DIR from the environment, so
    the block carries no path; the placeholder is accepted only for callers that want to show one. Re-run it
    after adding a gate on another tool: the matcher of a tool event is derived from the gates present.
    With no interpreter, or the shared one, it is the shared block; with another name it is the per-host block
    `registration --local` records: the same events, matchers and timeouts, `command` that name and the args
    ending with PER_HOST_MARKER. With `no_commit` it is the full local registration `registration --local
    --no-commit` records: `command` the interpreter (the shared one when none is given) and the args ending with
    NO_COMMIT_MARKER, whatever the interpreter."""
    del project_dir_placeholder
    command = interpreter or SHARED_INTERPRETER
    if no_commit:
        marker = [NO_COMMIT_MARKER]
    else:
        marker = [] if command == SHARED_INTERPRETER else [PER_HOST_MARKER]
    block: Dict[str, Any] = {FIELD_HOOKS: {}}
    for event in EVENTS:
        if event in ("post-tool-use", "stop-failure") and not (lib is not None and discover_gates(event, HERE)):
            continue  # registered only when a gate declares the event (the framework ships no PostToolUse gate)
        key = EVENT_KEYS[event]
        entry: Dict[str, Any] = {
            FIELD_HOOKS: [
                {
                    FIELD_TYPE: "command",
                    FIELD_COMMAND: command,
                    FIELD_ARGS: [*INTERPRETER_FLAGS, "-c", LAUNCHER, event, *marker],
                    FIELD_TIMEOUT: REGISTRATION_TIMEOUTS[event],
                }
            ]
        }
        matcher = tool_matcher(event=event, hooks_dir=HERE)
        if matcher is not None:
            entry = {FIELD_MATCHER: matcher, **entry}
        block[FIELD_HOOKS][key] = [entry]
    return json.dumps(block, indent=2) + "\n"


def installed_project_dir() -> Optional[Path]:
    """The project these hooks serve: CLAUDE_PROJECT_DIR when set, else the directory above `.claude/hooks`.
    None for a copy that is not installed in a project (the framework's own source tree)."""
    env = os.environ.get("CLAUDE_PROJECT_DIR", "")
    if env and Path(env).is_dir():
        return Path(env)
    return HERE.parent.parent if HERE.parent.name == ".claude" else None


def _hook_launches(entry: Any) -> List[Tuple[List[Any], str]]:
    """(args, the command and args joined) of every hook object of a settings hook entry; none for an entry that is
    not an object or whose `hooks` is not an array."""
    if not isinstance(entry, dict):
        return []
    launches: List[Tuple[List[Any], str]] = []
    for hook in entry.get(FIELD_HOOKS, []) if isinstance(entry.get(FIELD_HOOKS), list) else []:
        if not isinstance(hook, dict):
            continue
        raw_args = hook.get(FIELD_ARGS)
        args = raw_args if isinstance(raw_args, list) else []
        launches.append((args, " ".join([str(hook.get(FIELD_COMMAND, "")), *[str(a) for a in args]])))
    return launches


def _launcher_index(args: List[Any]) -> Optional[int]:
    """The position in `args` of the first launcher text, this release's or a previous one; None when it holds none."""
    return next((index for index, arg in enumerate(args) if arg in KNOWN_LAUNCHERS), None)


def _holds_a_launcher(args: List[Any]) -> bool:
    """`args` hold the launcher or a previous launcher (PREVIOUS_LAUNCHERS)."""
    return _launcher_index(args=args) is not None


def _is_framework_entry(entry: Any) -> bool:
    """A settings.json hook entry that launches THIS dispatcher (the launcher, a previous launcher, or an older
    `hooks.py` form)."""
    return any(_holds_a_launcher(args=args) or "hooks.py" in text for args, text in _hook_launches(entry=entry))


def _is_dispatcher_entry(entry: Any) -> bool:
    """A framework entry in the narrow sense that decides which file registers: the launcher or a previous launcher
    in `args`, or the dispatcher's path `.claude/hooks/hooks.py` (either separator) in the command and args."""
    return any(
        _holds_a_launcher(args=args) or any(path in text for path in DISPATCHER_PATHS)
        for args, text in _hook_launches(entry=entry)
    )


def _is_launcher_hook(hook: Any) -> bool:
    """A settings hook whose args hold the launcher or a previous launcher: the shared, the per-host or the no-commit
    form."""
    if not isinstance(hook, dict):
        return False
    args = hook.get(FIELD_ARGS)
    return isinstance(args, list) and _holds_a_launcher(args=args)


def _is_per_host_hook(hook: Any) -> bool:
    """A settings hook `registration --local` writes: a launcher hook whose args end with PER_HOST_MARKER."""
    return _is_launcher_hook(hook=hook) and hook[FIELD_ARGS][-1:] == [PER_HOST_MARKER]


def _is_no_commit_hook(hook: Any) -> bool:
    """A settings hook `registration --local --no-commit` writes: a launcher hook whose args end with
    NO_COMMIT_MARKER."""
    return _is_launcher_hook(hook=hook) and hook[FIELD_ARGS][-1:] == [NO_COMMIT_MARKER]


def _is_marked_hook(hook: Any) -> bool:
    """A launcher hook either form of `registration --local` writes, and therefore removes."""
    return _is_per_host_hook(hook=hook) or _is_no_commit_hook(hook=hook)


def _shared_settings_file(project_dir: Path) -> Path:
    return project_dir / ".claude" / "settings.json"


def _shared_file_registers(project_dir: Path) -> bool:
    """`<project>/.claude/settings.json` registers the framework's hooks: an event array of its `hooks` object holds
    an entry `_is_dispatcher_entry` matches. A file that is not readable JSON, or not an object, counts as
    registering, so `registration_check` reports it. Needs no library and raises nothing."""
    path = _shared_settings_file(project_dir=project_dir)
    if not path.is_file():
        return False
    try:
        data = json.loads(s=path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    if not isinstance(data, dict):
        return True
    raw_hooks = data.get(FIELD_HOOKS)
    hooks_object = raw_hooks if isinstance(raw_hooks, dict) else {}
    return any(
        isinstance(entries, list) and any(_is_dispatcher_entry(entry=entry) for entry in entries)
        for entries in hooks_object.values()
    )


def _launch_event(args: List[Any]) -> Any:
    """The event a launch names: the argument after the launcher or a previous launcher (the shared, the per-host and
    the no-commit form alike), the last argument of an older command form."""
    index = _launcher_index(args=args)
    if index is not None:
        position = index + 1
        return args[position] if position < len(args) else None
    return args[-1] if args else None


def _launch_form(args: List[Any]) -> str:
    """The launch form `--check` reports: LAUNCH_CURRENT for this release's launcher, LAUNCH_PREVIOUS for an earlier
    release's, else LAUNCH_OLDER_FORM."""
    if LAUNCHER in args:
        return LAUNCH_CURRENT
    return LAUNCH_PREVIOUS if _holds_a_launcher(args=args) else LAUNCH_OLDER_FORM


def _launch_fields(entry: Dict[str, Any]) -> Dict[str, Any]:
    """The fields of one framework entry that --check compares: matcher, timeout, command, event, launch form."""
    hook = next((h for h in entry.get(FIELD_HOOKS, []) if isinstance(h, dict)), {})
    raw_args = hook.get(FIELD_ARGS)
    args = raw_args if isinstance(raw_args, list) else []
    return {
        "matcher": entry.get(FIELD_MATCHER),
        "timeout": hook.get(FIELD_TIMEOUT),
        "command": hook.get(FIELD_COMMAND),
        "event": _launch_event(args=args),
        "launch": _launch_form(args=args),
        "args": args,
    }


def _field_drift(key: str, have: List[Dict[str, Any]], want: Dict[str, Any]) -> List[str]:
    if not have:
        return [f"  {key}: no framework entry (registration prints the launcher for `{_launch_fields(want)['event']}`)"]
    if len(have) > 1:
        return [f"  {key}: {len(have)} framework entries; registration prints exactly one"]
    got, expected = _launch_fields(have[0]), _launch_fields(want)
    lines = []
    for field in COMPARED_FIELDS:
        if got[field] != expected[field]:
            lines.append(f"  {key}: {field} is {got[field]!r}; registration prints {expected[field]!r}")
    if not lines and got["args"] != expected["args"]:
        lines.append(f"  {key}: the launch arguments differ from the printed block (interpreter flags or launcher)")
    return lines


def registration_check(project_dir: Path) -> Tuple[int, str]:
    """Compare `<project>/.claude/settings.json` with what `registration` prints, semantically (parsed JSON),
    for the FRAMEWORK's entries only: every event `registration` prints must hold exactly one launcher entry
    with the same matcher, timeout, command and event; a launcher entry for an event `registration` no longer
    prints is drift too. A project's own hook entries (any other command, in any event) are the "union" the
    setup prompt allows and are never reported. -> (0 equal | 1 differs | 2 missing or unparseable, report)."""
    path = project_dir / ".claude" / "settings.json"
    if not path.is_file():
        return 2, f"{path}: missing — paste the block `python .claude/hooks/hooks.py registration` prints\n"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return 2, f"{path}: not readable JSON ({exc})\n"
    if not isinstance(data, dict):
        return 2, f"{path}: the top level is not an object\n"
    raw_actual = data.get(FIELD_HOOKS)
    actual = raw_actual if isinstance(raw_actual, dict) else {}
    expected = json.loads(s=registration_block())[FIELD_HOOKS]
    differences: List[str] = []
    for key in sorted(set(expected) | set(actual)):
        raw_entries = actual.get(key)
        entries = raw_entries if isinstance(raw_entries, list) else []
        have = [entry for entry in entries if _is_framework_entry(entry)]
        if key not in expected:
            if have:
                differences.append(f"  {key}: a framework entry `registration` no longer prints — remove it")
            continue
        differences += _field_drift(key, have, expected[key][0])
    if not differences:
        return 0, f"{path}: the framework's hook entries equal `hooks.py registration`\n"
    return 1, (
        f"{path}: the framework's hook entries differ from `hooks.py registration` — re-paste them:\n"
        + "\n".join(differences)
        + "\n"
    )


# ---------------------------------------------------------------------------------------------------------
# The per-host registration: the entries a host whose hook interpreter is not the shared one records in the
# local settings file Claude Code reads for the project (`registration --local`), and their check.
# ---------------------------------------------------------------------------------------------------------


class HooksCommandError(Exception):
    """The base of the errors a hooks.py subcommand reports and exits 2 on."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


class InterpreterUnavailableError(HooksCommandError):
    """No hook interpreter is known: the library cannot be imported, or its resolver found none."""


class LocalSettingsError(HooksCommandError):
    """The local settings file is not readable JSON, or the file, its `hooks` value or an event value of it is not
    the type settings use (an object, an object, an array)."""


def _remedy(interpreter: lib.HookInterpreter) -> str:
    return f"{interpreter.name} .claude/hooks/hooks.py {LOCAL_REGISTRATION}"


def _no_commit_remedy(name: str) -> str:
    """The `registration --local --no-commit` command for the hook interpreter `name` (UNKNOWN_INTERPRETER when
    none resolves)."""
    return f"{name} .claude/hooks/hooks.py {NO_COMMIT_REGISTRATION}"


def _resolve_hook_interpreter() -> lib.HookInterpreter:
    """The hook interpreter of this host. InterpreterUnavailableError names the library error, or carries the
    resolver's message and its details."""
    if lib is None:
        raise InterpreterUnavailableError(message=f"the hook library cannot be loaded ({LIB_ERROR})")
    try:
        return lib.hook_interpreter()
    except lib.HookInterpreterError as exc:
        raise InterpreterUnavailableError(message=str(exc), details=exc.details) from exc


def _read_local_settings(path: Path) -> Dict[str, Any]:
    """The local settings file as an object, an empty one when the file is absent. Raises LocalSettingsError."""
    if not path.exists():
        return {}
    try:
        data = json.loads(s=path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LocalSettingsError(message=f"{path}: not readable JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise LocalSettingsError(message=f"{path}: the top level is not an object")
    if FIELD_HOOKS not in data:
        return data
    hooks_object = data[FIELD_HOOKS]
    if not isinstance(hooks_object, dict):
        raise LocalSettingsError(message=f"{path}: `{FIELD_HOOKS}` is not an object")
    wrong = sorted(str(key) for key, value in hooks_object.items() if not isinstance(value, list))
    if wrong:
        raise LocalSettingsError(message=f"{path}: `{FIELD_HOOKS}` holds an event that is not an array: {wrong}")
    return data


def _without_marked_hooks(entries: List[Any]) -> Tuple[List[Any], int]:
    """An event array without its marked hooks (per-host and no-commit): an entry the removal empties is dropped;
    an entry that is not an object, or whose `hooks` is not an array, stays as it is. -> (the entries, how many hooks
    were removed)."""
    kept: List[Any] = []
    removed = 0
    for entry in entries:
        raw_hooks = entry.get(FIELD_HOOKS) if isinstance(entry, dict) else None
        if not isinstance(raw_hooks, list):
            kept.append(entry)
            continue
        hooks_kept = [hook for hook in raw_hooks if not _is_marked_hook(hook=hook)]
        removed += len(raw_hooks) - len(hooks_kept)
        if hooks_kept or len(hooks_kept) == len(raw_hooks):
            kept.append({**entry, FIELD_HOOKS: hooks_kept})
    return kept, removed


def _remove_marked_hooks(settings: Dict[str, Any]) -> int:
    """Remove every marked hook (per-host and no-commit) from `settings` in place, then every entry, event array and
    `hooks` object the removal empties. -> how many hooks were removed."""
    hooks_object = settings.get(FIELD_HOOKS)
    if not isinstance(hooks_object, dict):
        return 0
    removed = 0
    for key in list(hooks_object):
        entries, count = _without_marked_hooks(entries=hooks_object[key])
        removed += count
        if count and not entries:
            del hooks_object[key]
        else:
            hooks_object[key] = entries
    if removed and not hooks_object:
        del settings[FIELD_HOOKS]
    return removed


def _add_entries(settings: Dict[str, Any], block: Dict[str, List[Any]]) -> List[str]:
    """Append each event's entries of `block` (a `hooks` object) to `settings`; nothing for an empty block.
    -> the events an entry was appended to."""
    if not block:
        return []
    hooks_object = settings.setdefault(FIELD_HOOKS, {})
    for key, entries in block.items():
        hooks_object.setdefault(key, []).extend(entries)
    return list(block)


def _recorded_block(name: str, full: bool) -> Dict[str, List[Any]]:
    """The `hooks` object a form of `registration --local` records for the hook interpreter `name`: the full local
    registration with `full`, else the per-host block, which is empty for the shared interpreter."""
    if full:
        return json.loads(s=registration_block(interpreter=name, no_commit=True))[FIELD_HOOKS]
    if name == SHARED_INTERPRETER:
        return {}
    return json.loads(s=registration_block(interpreter=name))[FIELD_HOOKS]


def _canonical(data: Any) -> str:
    return json.dumps(obj=data, sort_keys=True)


def local_registration(project_dir: Path, interpreter: lib.HookInterpreter, full: bool = False) -> Tuple[int, str]:
    """`registration --local` for the hook interpreter `interpreter`: remove every marked hook (per-host and
    no-commit) from the local settings file, then append the recorded block's entry to each of its events — with
    `full` (`--no-commit`) the full local registration, else the per-host block when the interpreter is not the
    shared one. Every other key and hook stays as it was; the file is written only when its content changed, and
    an absent file is created only when entries are added. -> (0 written or already current | 2 the file is
    unreadable, of the wrong type, or the write failed — the file untouched, message)."""
    command = NO_COMMIT_REGISTRATION if full else LOCAL_REGISTRATION
    if lib is None:
        return 2, f"hooks.py {command}: the hook library cannot be loaded ({LIB_ERROR}); nothing written\n"
    remedy = _no_commit_remedy(name=interpreter.name) if full else _remedy(interpreter=interpreter)
    form = "the full local registration" if full else "the per-host record"
    path = lib.local_settings_file(project_dir=project_dir)
    try:
        original = _read_local_settings(path=path)
    except LocalSettingsError as exc:
        return 2, f"{exc} — left untouched; correct or remove it, then run `{remedy}`\n"
    updated = copy.deepcopy(x=original)
    removed = _remove_marked_hooks(settings=updated)
    added = _add_entries(settings=updated, block=_recorded_block(name=interpreter.name, full=full))
    if _canonical(data=updated) == _canonical(data=original):
        return 0, f"{path}: {form} is already current for the hook interpreter `{interpreter.name}`; nothing changed\n"
    if not lib.write_json_atomic(path=path, data=updated, sort_keys=False):
        return 2, f"{path}: the write failed; the file is as it was\n"
    changes = [f"removed {removed} per-host or no-commit hook(s)"] if removed else []
    changes += [f"added an entry to {', '.join(added)}"] if added else []
    return 0, f"{path}: recorded {form} for the hook interpreter `{interpreter.name}`: {'; '.join(changes)}\n"


def _launcher_views(settings: Dict[str, Any], hook_test: Callable[[Any], bool]) -> Dict[str, List[Dict[str, Any]]]:
    """event key -> one entry per hook of the local settings that `hook_test` selects, as `{matcher, hooks: [that
    hook]}`."""
    found: Dict[str, List[Dict[str, Any]]] = {}
    for key, entries in settings.get(FIELD_HOOKS, {}).items():
        for entry in entries:
            raw_hooks = entry.get(FIELD_HOOKS) if isinstance(entry, dict) else None
            if not isinstance(raw_hooks, list):
                continue
            view = {FIELD_MATCHER: entry[FIELD_MATCHER]} if FIELD_MATCHER in entry else {}
            chosen = [hook for hook in raw_hooks if hook_test(hook)]
            found.setdefault(key, []).extend({**view, FIELD_HOOKS: [hook]} for hook in chosen)
    return {key: views for key, views in found.items() if views}


def _per_host_drift(
    key: str, have: List[Dict[str, Any]], want: Optional[Dict[str, Any]], writes: str, kind: str
) -> List[str]:
    """The lines on one event: `have`, the views of its `kind` hooks, against `want`, the entry the command `writes`
    names records (None when it records none for the event)."""
    if want is None:
        return [f"  {key}: {len(have)} {kind} hook(s); {writes} none for this event on this host"] if have else []
    if not have:
        return [f"  {key}: no {kind} entry"]
    if len(have) > 1:
        return [f"  {key}: {len(have)} {kind} hooks; {writes} exactly one"]
    if have[0] == want:
        return []
    got, expected = _launch_fields(entry=have[0]), _launch_fields(entry=want)
    lines = [
        f"  {key}: {field} is {got[field]!r}; {writes} {expected[field]!r}"
        for field in COMPARED_FIELDS
        if got[field] != expected[field]
    ]
    return lines or [f"  {key}: the {kind} hook differs from what {writes} (its type or launch arguments)"]


def per_host_check(project_dir: Path, interpreter: lib.HookInterpreter) -> Tuple[bool, str]:
    """The per-host entries of the local settings file must equal the per-host block when `interpreter` is not the
    shared one, and be absent when it is. -> (they do, report naming the file and the `registration --local`
    remedy)."""
    remedy = _remedy(interpreter=interpreter)
    if lib is None:
        return False, f"the per-host registration: the hook library cannot be loaded ({LIB_ERROR})\n"
    path = lib.local_settings_file(project_dir=project_dir)
    try:
        settings = _read_local_settings(path=path)
    except LocalSettingsError as exc:
        return False, f"{exc} — correct it, then run `{remedy}`\n"
    shared = interpreter.name == SHARED_INTERPRETER
    expected = {} if shared else json.loads(s=registration_block(interpreter=interpreter.name))[FIELD_HOOKS]
    actual = _launcher_views(settings=settings, hook_test=_is_per_host_hook)
    writes = f"`{LOCAL_REGISTRATION}` writes"
    differences: List[str] = []
    for key in sorted(set(expected) | set(actual)):
        want = expected[key][0] if key in expected else None
        differences += _per_host_drift(key=key, have=actual.get(key, []), want=want, writes=writes, kind="per-host")
    if differences:
        return False, (
            f"{path}: the per-host hook entries differ from what this host needs (its hook interpreter is "
            f"`{interpreter.name}`) — run `{remedy}`:\n" + "\n".join(differences) + "\n"
        )
    if shared:
        return True, f"{path}: no per-host hook entry, as the hook interpreter `{SHARED_INTERPRETER}` needs\n"
    return True, f"{path}: the per-host hook entries equal what `{remedy}` writes\n"


def _per_host_half(project_dir: Path) -> Tuple[bool, str]:
    """The per-host half of `registration --check`. -> (it turns an exit 0 into 1, report)."""
    if lib is None:
        return False, f"per-host registration: not checked — the hook library cannot be loaded ({LIB_ERROR})\n"
    try:
        interpreter = _resolve_hook_interpreter()
    except InterpreterUnavailableError as exc:
        return True, f"per-host registration: {exc}\n"
    holds, report = per_host_check(project_dir=project_dir, interpreter=interpreter)
    return not holds, report


def _hook_interpreter_name() -> str:
    """The name a remedy gives the hook interpreter: the resolver's answer, UNKNOWN_INTERPRETER when it has none."""
    try:
        return _resolve_hook_interpreter().name
    except InterpreterUnavailableError:
        return UNKNOWN_INTERPRETER


def _doubled_half(project_dir: Path) -> Tuple[bool, str]:
    """The both-files half of `registration --check` in a committed install: every event of the local settings file
    that holds a no-commit hook starts its gates from both files. Nothing without the library or on a local file
    `_read_local_settings` refuses (`_per_host_half` reports both). -> (it turns an exit 0 into 1, report)."""
    if lib is None:
        return False, ""
    path = lib.local_settings_file(project_dir=project_dir)
    try:
        settings = _read_local_settings(path=path)
    except LocalSettingsError:
        return False, ""
    doubled = sorted(_launcher_views(settings=settings, hook_test=_is_no_commit_hook))
    if not doubled:
        return False, ""
    shared = _shared_settings_file(project_dir=project_dir)
    name = _hook_interpreter_name()
    return True, (
        f"{path}: holds the no-commit registration for {', '.join(doubled)}, and {shared} registers the framework's "
        f"hooks too, so those events start their gates from both files — run `{name} .claude/hooks/hooks.py "
        f"{LOCAL_REGISTRATION}` to keep the committed install, or remove the framework entries from {shared} to keep "
        "the local one\n"
    )


def _local_without_the_library() -> str:
    """The local judgement without the library: `hooklib` locates the local settings file, so none is named."""
    return f"the local registration: not judged — the hook library cannot be loaded ({LIB_ERROR})\n"


def local_registration_check(project_dir: Path, interpreter: lib.HookInterpreter) -> Tuple[int, str]:
    """The local settings file of a checkout whose `.claude/settings.json` holds no framework entry: its launcher
    hooks must equal the full local registration `registration --local --no-commit` writes for `interpreter`, one
    per event. -> (0 equal | 1 they differ: an event without a no-commit hook, a per-host, unmarked or duplicate
    hook, a stale event, a differing field | 2 no launcher hook at all, or the file is unreadable or of the wrong
    type, report naming the file and the `--no-commit` command)."""
    remedy = _no_commit_remedy(name=interpreter.name)
    if lib is None:
        return 2, _local_without_the_library()
    path = lib.local_settings_file(project_dir=project_dir)
    try:
        settings = _read_local_settings(path=path)
    except LocalSettingsError as exc:
        return 2, f"{exc} — correct it, then run `{remedy}`\n"
    actual = _launcher_views(settings=settings, hook_test=_is_launcher_hook)
    if not actual:
        shared = _shared_settings_file(project_dir=project_dir)
        return 2, (
            f"{path}: holds no launcher hook, and {shared} no framework entry, so no framework hook starts — run "
            f"`{remedy}`, or paste the block `{SHARED_INTERPRETER} .claude/hooks/hooks.py registration` prints into "
            f"{shared}\n"
        )
    expected = json.loads(s=registration_block(interpreter=interpreter.name, no_commit=True))[FIELD_HOOKS]
    writes = f"`{NO_COMMIT_REGISTRATION}` writes"
    differences: List[str] = []
    for key in sorted(set(expected) | set(actual)):
        have = actual.get(key, [])
        want = expected[key][0] if key in expected else None
        differences += _per_host_drift(key=key, have=have, want=want, writes=writes, kind="launcher")
        pasted = [view for view in have if not _is_marked_hook(hook=view[FIELD_HOOKS][0])]
        if pasted:
            differences.append(
                f"  {key}: {len(pasted)} launcher hook(s) without a marker (a pasted copy), which `{remedy}` keeps — "
                f"remove each from {path} by hand"
            )
    if differences:
        return 1, (
            f"{path}: the launcher hooks differ from the full local registration for the hook interpreter "
            f"`{interpreter.name}` — run `{remedy}`:\n" + "\n".join(differences) + "\n"
        )
    return 0, f"{path}: the launcher hooks equal the full local registration `{remedy}` writes\n"


def registration_verdict(project_dir: Path) -> Tuple[int, str]:
    """The whole of `registration --check`. A `.claude/settings.json` that registers (`_shared_file_registers`) is a
    committed install: `registration_check`, then the per-host and the both-files halves, either raising 0 to 1.
    Otherwise the local settings file must hold the full local registration (`local_registration_check`); without
    the library, or with no hook interpreter, exit 2. -> (exit code, report)."""
    if _shared_file_registers(project_dir=project_dir):
        code, report = registration_check(project_dir=project_dir)
        per_host_fails, per_host_report = _per_host_half(project_dir=project_dir)
        doubled, doubled_report = _doubled_half(project_dir=project_dir)
        if (per_host_fails or doubled) and code == 0:
            code = 1
        return code, report + per_host_report + doubled_report
    if lib is None:
        return 2, _local_without_the_library()
    try:
        interpreter = _resolve_hook_interpreter()
    except InterpreterUnavailableError as exc:
        path = lib.local_settings_file(project_dir=project_dir)
        return 2, (
            f"{path}: not judged — {exc}; once a hook interpreter resolves, run "
            f"`{_no_commit_remedy(name=UNKNOWN_INTERPRETER)}`\n"
        )
    return local_registration_check(project_dir=project_dir, interpreter=interpreter)


def _check_command() -> int:
    """`registration --check`: print `registration_verdict`'s report, on stdout for exit 0, else on stderr."""
    project = installed_project_dir() or Path.cwd()
    code, report = registration_verdict(project_dir=project)
    (sys.stdout if code == 0 else sys.stderr).write(report)
    return code


def _local_command(full: bool = False) -> int:
    """`registration --local`: resolve the hook interpreter, then record its per-host entries for the project — with
    `full` (`--no-commit`), the full local registration."""
    try:
        interpreter = _resolve_hook_interpreter()
    except InterpreterUnavailableError as exc:
        sys.stderr.write(f"hooks.py {NO_COMMIT_REGISTRATION if full else LOCAL_REGISTRATION}: {exc}; nothing written\n")
        return 2
    project = installed_project_dir() or Path.cwd()
    code, message = local_registration(project_dir=project, interpreter=interpreter, full=full)
    (sys.stdout if code == 0 else sys.stderr).write(message)
    return code


def _interpreter_command() -> int:
    """`interpreter`: print `<name> <path>` of the hook interpreter of this host."""
    try:
        interpreter = _resolve_hook_interpreter()
    except InterpreterUnavailableError as exc:
        sys.stderr.write(f"hooks.py interpreter: {exc}\n")
        return 2
    sys.stdout.write(f"{interpreter.name} {interpreter.path}\n")
    return 0


def _registration_command(options: List[str]) -> int:
    if "--check" in options:
        return _check_command()
    if "--local" in options:
        return _local_command(full=NO_COMMIT_MARKER in options)
    sys.stdout.write(registration_block())
    return 0


def _steps_aside() -> bool:
    """A per-host hook on a host whose hook interpreter is the shared one: the shared entry starts the same event
    there. A resolver that raises, or no library, dispatches as usual."""
    if lib is None:
        return False
    try:
        return _resolve_hook_interpreter().name == SHARED_INTERPRETER
    except InterpreterUnavailableError:
        return False


def _utf8_streams() -> None:
    # The harness reads and writes UTF-8. A piped Windows python defaults to the console code page (cp1252) on
    # every stream, which mis-decodes the payload and turns every em dash in a refusal into U+FFFD. `-X utf8`
    # in the registration covers the common path; this covers direct invocations (tests, Kiro, the self-test).
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass


def main(argv: List[str]) -> int:  # noqa: C901 — one subcommand dispatch, in order
    _utf8_streams()
    if len(argv) < 2:
        sys.stderr.write(__doc__ or "")
        return 2
    per_host = len(argv) > 2 and argv[-1] == PER_HOST_MARKER
    if per_host:
        argv = argv[:-1]
    event = argv[1]
    if event == "selftest":
        return selftest()
    if event == "version":
        sys.stdout.write(VERSION + "\n")
        return 0
    if event == "registration":
        return _registration_command(options=argv[2:])
    if event == "interpreter":
        return _interpreter_command()
    # A no-commit hook names its event before the marker. Stripped only here, so `registration --local --no-commit`
    # reached `_registration_command` whole; such a hook never steps aside (only PER_HOST_MARKER does).
    if len(argv) > 2 and argv[-1] == NO_COMMIT_MARKER:
        argv = argv[:-1]
    event = argv[1]
    if per_host and _steps_aside():
        # The shared entry starts this event on this host. The harness writes the payload whatever the hook does.
        if not sys.stdin.isatty():
            sys.stdin.read()
        return 0
    if event not in EVENTS:
        sys.stderr.write(_unknown_event(event=event) + "\n")
        return 2
    payload_text = sys.stdin.read() if not sys.stdin.isatty() else ""
    if lib is None:
        code, out, message = degraded(event, payload_text)
        if out:
            sys.stdout.write(out)
        if message:
            sys.stderr.write(message)
        return code
    decision = dispatch(event, payload_text)
    if decision.stdout:
        sys.stdout.write(decision.stdout)
    if decision.stderr:
        sys.stderr.write(decision.stderr)
    return decision.exit_code


# ---------------------------------------------------------------------------------------------------------
# The self-test: "a registered hook actually executes" must be checkable, because a hook that cannot start is
# a non-blocking error the harness proceeds past — indistinguishable from an allow, except here.
# ---------------------------------------------------------------------------------------------------------


def _is_project_gate(path: Path) -> bool:
    """A `gate_*.py` whose source declares an ORDER outside the framework's 10..90 band, read WITHOUT importing
    it (a project gate may import a library the scratch project does not have)."""
    if not path.name.startswith("gate_"):
        return False
    try:
        match = ORDER_RE.search(path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return False
    if not match:
        return False
    order = int(match.group(1))
    return order > PROJECT_ORDER_FLOOR or order < 10


#: Named when the Microsoft Store alias is what an interpreter name resolves to.
STORE_ALIAS_REMEDY = (
    " — this is the Microsoft Store alias. Disable it under Settings > Apps > Advanced app settings > "
    "App execution aliases, or put a real Python installation ahead of it on PATH. Every exec-form hook "
    "AND every `python` command the agent runs resolves the same way, so nothing works until it is fixed."
)
NO_PYTHON_ON_PATH = "no python on PATH — exec-form registration cannot start"
LABEL_INTERPRETER_RESOLVES = "the hook interpreter `{name}` resolves on PATH"
LABEL_INTERPRETER_WORKS = "the hook interpreter `{name}` is a working interpreter"
LABEL_HOOKS_START = "the registered hooks start on this host"


def _probe_interpreter(python: str) -> Tuple[bool, str]:
    # The resolved interpreter must be a REAL one. The Microsoft Store alias (`WindowsApps\python.exe`)
    # has the same failure shape the bash hooks had: it resolves, it spawns, and it exits without running
    # anything — a non-blocking error the harness proceeds past. Name it, and name the remedy.
    try:
        # The SAME flags as the registration: `-I` ignores an inherited PYTHONHOME/PYTHONPATH (a uv venv exports
        # one), so a probe without them failed where the real launch passes.
        probe = subprocess.run(  # nosec B603  # the interpreter the harness itself would spawn
            [python, *INTERPRETER_FLAGS, "-c", "import sys; print(sys.executable)"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        rc, out, err = probe.returncode, probe.stdout.strip(), probe.stderr.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        rc, out, err = 1, "", str(exc)
    is_alias = lib.is_store_alias(path=python)
    works = rc == 0 and bool(out) and not is_alias
    remedy = STORE_ALIAS_REMEDY if is_alias else ""
    return works, f"{python} -> exit {rc}: {err[:160] or out}{remedy}"


def _no_interpreter_detail(error: lib.HookInterpreterError) -> str:
    """Today's remedy for a host without a hook interpreter: the Store alias's when a name resolved to it."""
    aliases = [path for path in (error.details or {}).values() if path and lib.is_store_alias(path=path)]
    return f"{aliases[0]}{STORE_ALIAS_REMEDY}" if aliases else NO_PYTHON_ON_PATH


def selftest() -> int:
    """Install this hooks directory into a scratch project, then spawn the dispatcher exactly as the harness
    does — the hook interpreter of this host (`hooklib.hook_interpreter`, which `interpreter` prints), exec form,
    the launcher, and the per-host marker when that interpreter is not `python` — and assert: a MISSING dispatcher
    fails open; SessionStart injects the contract and logs a decision; PreToolUse blocks a bypass, refuses a
    foreground sleep poll but allows it in the background, reads a quoted command and leaves a non-shell tool
    alone; Stop refuses a registered run that records unfinished work; in an installed project, the registered
    hooks start on this host (the per-host record equals what `registration --local` writes where the hook
    interpreter is not `python`; where `.claude/settings.json` holds no framework entry, the local judgement:
    the local settings file holds the full registration `registration --local --no-commit` writes, on a `python`
    host too). Exit 1 on any FAIL — including a failure of the
    self-test's own machinery: an exception here becomes a FAIL line, never a traceback, because a traceback
    discards the PASS lines that locate the break (measured: a run-dir write raised before the Stop check)."""
    results: List[Tuple[str, Optional[bool], str]] = []
    try:
        _selftest_checks(results)  # type: ignore[arg-type]
        _registration_line(results)
    except Exception:  # noqa: BLE001 — the self-test must always end in a report
        detail = traceback.format_exc().strip().splitlines()[-1]
        results.append(("the self-test itself ran to completion", False, detail))
    return _report(results)


def _selftest_checks(results: List[Tuple[str, bool, str]]) -> None:  # noqa: C901, PLR0915 — one linear list
    if lib is None:
        results.append(("hooklib.py imports", False, LIB_ERROR or "unknown"))
        return
    results.append(("hooklib.py imports", True, str(HERE / "hooklib.py")))
    try:
        interpreter = lib.hook_interpreter()
    except lib.HookInterpreterError as exc:
        label = LABEL_INTERPRETER_RESOLVES.format(name=" or ".join(lib.HOOK_INTERPRETERS))
        results.append((label, False, _no_interpreter_detail(error=exc)))
        return
    results.append((LABEL_INTERPRETER_RESOLVES.format(name=interpreter.name), True, interpreter.path))
    works, detail = _probe_interpreter(python=interpreter.path)
    results.append((LABEL_INTERPRETER_WORKS.format(name=interpreter.name), works, detail))
    if not works:
        return
    # The entry that runs on this host: the shared one, or the per-host one ending with the marker.
    marker = [] if interpreter.name == SHARED_INTERPRETER else [PER_HOST_MARKER]
    off = disabled_gates(HERE)
    if off:
        results.append(("gates disabled by hooks.config.json", True, ", ".join(sorted(off))))

    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        agent_state = lib.agent_state_dir(directory=project)
        hooks_dir = project / ".claude" / "hooks"
        hooks_dir.mkdir(parents=True)
        for src in HERE.glob("*.py"):
            if _is_project_gate(src):
                continue  # its library under scripts/ is not in the scratch project; the project's own tests cover it
            shutil.copy(src, hooks_dir / src.name)
        for extra in ("CONTRACT_VERSION", CONFIG_FILENAME):
            if (HERE / extra).is_file():
                shutil.copy(HERE / extra, hooks_dir / extra)
        empty = Path(tmp) / "empty"
        empty.mkdir()
        sid = "selftest-1111-2222-3333-444455556666"

        def spawn(event: str, payload: str, project_dir: Path) -> subprocess.CompletedProcess:
            env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project_dir))
            return subprocess.run(  # nosec B603  # exactly the harness's own launch
                [interpreter.path, *INTERPRETER_FLAGS, "-c", LAUNCHER, event, *marker],
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                cwd=str(project_dir),
                env=env,
                timeout=60,
                check=False,
            )

        missing = spawn("pre-tool-use", '{"tool_name":"Bash","tool_input":{"command":"git push"}}', empty)
        results.append(
            (
                "a MISSING dispatcher fails open (exit 0), not as a block",
                missing.returncode == 0,
                f"exit {missing.returncode} {missing.stderr[:160]}",
            )
        )

        start = spawn(
            "session-start",
            f'{{"session_id":"{sid}","cwd":"{project.as_posix()}","source":"startup","hook_event_name":"SessionStart"}}',
            project,
        )
        results.append(("SessionStart exits 0", start.returncode == 0, f"exit {start.returncode} {start.stderr[:200]}"))
        results.append(
            ("SessionStart injects the contract", "Continuous work is in force" in start.stdout, start.stdout[:120])
        )
        logs = list((agent_state / lib.ORCHESTRATOR_DIRNAME / ".hook-decisions").glob(pattern="*.log"))
        results.append(("SessionStart writes a decision-log line", bool(logs), str(logs)))

        if "spec-tdd-gate" not in off:
            pre = spawn(
                "pre-tool-use", '{"tool_name":"Bash","tool_input":{"command":"git commit --no-verify -m x"}}', project
            )
            results.append(
                (
                    "PreToolUse blocks `git commit --no-verify`",
                    pre.returncode == 2 and "forbidden" in pre.stderr,
                    f"exit {pre.returncode}",
                )
            )
        if "no-env-vars" not in off:
            quoted = spawn(
                "pre-tool-use",
                '{"tool_name":"Bash","tool_input":{"command":"cd \\"D:/Code Workspace/x\\" '
                '&& export aws_profile=probe — ok"}}',
                project,
            )
            results.append(
                (
                    "PreToolUse reads a quoted, non-ASCII, lower-case command in UTF-8",
                    quoted.returncode == 2,
                    f"exit {quoted.returncode} {quoted.stderr[:120]}",
                )
            )
        if "no-foreground-sleep" not in off:
            poll = spawn(
                "pre-tool-use", '{"tool_name":"Bash","tool_input":{"command":"sleep 300; cat out.txt"}}', project
            )
            results.append(
                (
                    "PreToolUse refuses a foreground `sleep 300` poll",
                    poll.returncode == 2 and "no-foreground-sleep" in poll.stderr,
                    f"exit {poll.returncode} {poll.stderr[:120]}",
                )
            )
            background = spawn(
                "pre-tool-use",
                '{"tool_name":"Bash","tool_input":{"command":"sleep 300; cat out.txt","run_in_background":true}}',
                project,
            )
            results.append(
                (
                    "PreToolUse allows the same wait as a background task",
                    background.returncode == 0,
                    f"exit {background.returncode} {background.stderr[:120]}",
                )
            )
        write_call = spawn(
            "pre-tool-use",
            '{"tool_name":"Write","tool_input":{"file_path":"x.py","content":"git push --no-verify"}}',
            project,
        )
        results.append(
            (
                "PreToolUse leaves a non-shell tool to its own gates",
                write_call.returncode == 0,
                f"exit {write_call.returncode}",
            )
        )

        if "issue-loop-gate" not in off:
            run_dir = agent_state / lib.ORCHESTRATOR_DIRNAME / lib.RUNS_DIRNAME / lib.session_run_id(session=sid)
            # session-register seeded this directory at the SessionStart spawn above; the self-test must not
            # depend on that (the gate may be disabled, or its seeding may be the defect under test).
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / lib.RESUME_FILENAME).write_text(
                f"SESSION_ID: {sid}\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 999\nAWAITING_USER: none\n",
                encoding="utf-8",
            )
            stop = spawn(
                "stop", f'{{"session_id":"{sid}","cwd":"{project.as_posix()}","hook_event_name":"Stop"}}', project
            )
            results.append(
                (
                    "Stop refuses a run recording unfinished work",
                    stop.returncode == 2 and "UNFINISHED" in stop.stderr,
                    f"exit {stop.returncode} {stop.stderr[:120]}",
                )
            )
        if "stop-failure-recorder" not in off and "issue-loop-gate" not in off:
            failure = spawn(
                "stop-failure",
                json.dumps(
                    {
                        "session_id": sid,
                        "cwd": project.as_posix(),
                        "hook_event_name": "StopFailure",
                        "error": "authentication_failed",
                        "last_assistant_message": "API Error: 401",
                    }
                ),
                project,
            )
            request = lib.resume_requests_dir(base=agent_state) / f"{lib.session_run_id(session=sid)}.json"
            results.append(
                (
                    "StopFailure exits 0 and queues a resume for unfinished work",
                    failure.returncode == 0 and request.is_file(),
                    f"exit {failure.returncode} request={request.is_file()} {failure.stderr[:120]}",
                )
            )
        if "no-idle-wait" not in off:
            # An UNREGISTERED session (the loop gate allows it, the evidence gate has no state) whose final text
            # ends the turn to wait: only the transcript-reading gate can hold it.
            transcript = Path(tmp) / "transcript.jsonl"
            transcript.write_text(
                json.dumps(
                    {
                        "type": "assistant",
                        "message": {
                            "role": "assistant",
                            "model": "claude",
                            "content": [
                                {"type": "text", "text": "CI is running; I'm waiting on it in the background."}
                            ],
                        },
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            waiting = spawn(
                "stop",
                json.dumps(
                    {
                        "session_id": "selftest-wait-2222-3333-444455556666",
                        "cwd": project.as_posix(),
                        "hook_event_name": "Stop",
                        "transcript_path": str(transcript),
                    }
                ),
                project,
            )
            results.append(
                (
                    "Stop refuses a turn that ends to wait for a notification",
                    waiting.returncode == 2 and "no-idle-wait" in waiting.stderr,
                    f"exit {waiting.returncode} {waiting.stderr[:120]}",
                )
            )
        if "session-verdict" not in off:
            _selftest_session_verdict(results, project, tmp, spawn)
    _hooks_start_line(results=results, interpreter=interpreter)


def _hooks_start_line(results: List[Tuple[str, bool, str]], interpreter: lib.HookInterpreter) -> None:
    """ONE line on the installed project: the registered hooks start on this host. Where `.claude/settings.json`
    holds no framework entry, PASS when `local_registration_check` holds, else FAIL with its report, whatever the
    interpreter. In a committed install, PASS on a host whose hook interpreter is the shared one (the shared entries
    start), else when the per-host record equals what `registration --local` writes; FAIL with the per-host report
    otherwise. Nothing for a copy that is not installed in a project, as `_registration_line`."""
    project = installed_project_dir()
    if project is None:
        return
    if not _shared_file_registers(project_dir=project):
        code, report = local_registration_check(project_dir=project, interpreter=interpreter)
        results.append((LABEL_HOOKS_START, code == 0, report.strip().replace("\n", "\n        ")))
        return
    if interpreter.name == SHARED_INTERPRETER:
        detail = f"the shared entries name `{SHARED_INTERPRETER}`, which resolves to {interpreter.path}"
        results.append((LABEL_HOOKS_START, True, detail))
        return
    holds, report = per_host_check(project_dir=project, interpreter=interpreter)
    results.append((LABEL_HOOKS_START, holds, report.strip().replace("\n", "\n        ")))


def _selftest_session_verdict(results: List[Tuple[str, bool, str]], project: Path, tmp: str, spawn: Any) -> None:
    """A released single-issue run whose transcript ends WITHOUT the SESSION verdict is refused; the same run
    ending with a valid block is allowed."""
    sid = "selftest-verdict-3333-4444-555566667777"
    agent_state = lib.agent_state_dir(directory=project)
    run_dir = agent_state / lib.ORCHESTRATOR_DIRNAME / lib.RUNS_DIRNAME / lib.session_run_id(session=sid)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / lib.RESUME_FILENAME).write_text(
        f"SESSION_ID: {sid}\nMODE: SINGLE_ISSUE\nStatus: COMPLETED\nPhase: DONE\nCURRENT_ISSUE: 999\n"
        "AWAITING_USER: none\n",
        encoding="utf-8",
    )
    transcript = Path(tmp) / "verdict-transcript.jsonl"

    def ending(text: str) -> subprocess.CompletedProcess:
        prompt = {"type": "user", "message": {"role": "user", "content": "work issue 999"}}
        reply = {
            "type": "assistant",
            "message": {"role": "assistant", "model": "claude", "content": [{"type": "text", "text": text}]},
        }
        transcript.write_text(json.dumps(prompt) + "\n" + json.dumps(reply) + "\n", encoding="utf-8")
        payload = {"session_id": sid, "cwd": project.as_posix(), "hook_event_name": "Stop"}
        payload["transcript_path"] = str(transcript)
        return spawn("stop", json.dumps(payload), project)

    prose = ending("Issue 999 is merged and closed. Here is what shipped, in some detail.")
    block = ending(lib.SESSION_TEMPLATE)
    results.append(
        (
            "Stop refuses a finished work run that does not end with its SESSION verdict, allows one that does",
            prose.returncode == 2 and "session-verdict" in prose.stderr and block.returncode == 0,
            f"prose exit {prose.returncode}, block exit {block.returncode} {block.stderr[:120]}",
        )
    )


def _registration_line(results: List[Tuple[str, Optional[bool], str]]) -> None:
    """ONE line on the installed project's settings.json: PASS when its hooks block equals `registration`, WARN
    (never FAIL: the launch checks above are what decide) when it differs or is unreadable, or when the local
    settings file holds the no-commit registration too (`_doubled_half`). Nothing for a copy that is not installed
    in a project — the framework's own tree has no settings.json to compare — nor where settings.json holds no
    framework entry: the local judgement of `_hooks_start_line` decides there."""
    project = installed_project_dir()
    if project is None or not _shared_file_registers(project_dir=project):
        return
    code, report = registration_check(project_dir=project)
    doubled, doubled_report = _doubled_half(project_dir=project)
    label = "settings.json registers exactly what `hooks.py registration` prints"
    ok = True if code == 0 and not doubled else None
    results.append((label, ok, (report + doubled_report).strip().replace("\n", "\n        ")))


def _report(results: List[Tuple[str, Optional[bool], str]]) -> int:
    failed = warned = 0
    for label, ok, detail in results:
        failed += 1 if ok is False else 0
        warned += 1 if ok is None else 0
        mark = "PASS" if ok else ("WARN" if ok is None else "FAIL")
        sys.stdout.write(f"  {mark}  {label}" + ("" if ok else f"\n        {detail}") + "\n")
    passed = len(results) - failed - warned
    tail = f", {warned} warning(s)" if warned else ""
    sys.stdout.write(f"hooks selftest ({VERSION}): {passed} passed, {failed} failed{tail}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
