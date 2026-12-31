"""The fake client's argument list, its script hand-over, its imports and its session, offline (issue #103, design.md D1
to D7, Testing Strategy, Correctness Properties AC-1.1 to AC-1.8, AC-2.1 to AC-2.7).

The subjects are loaded by path inside each test body, after an assertion that the file exists, in the order of design
Testing Strategy: ``test/e2e/fake_claude.py`` under ``fake_claude``, then ``test/client_contract/stream_reader.py`` and
``session_builder.py`` under their module names (``session_builder`` imports ``stream_reader`` by name), then
``src/hooks/hooklib.py`` under ``fake_claude_hooklib``, a name of its own. L, ``test/test_forge_suite_layout.py``, is
loaded by path in the AST bodies for its import and string-constant walkers, as
``test/test_framework_install_ci_job.py`` ``_layout`` does. A ``sys.modules`` entry is reused only while its
``__file__`` resolves to the same file.

A test that runs the fake builds a project in ``tmp_path``. Its ``.claude/settings.json`` registers ``recorder.py``, a
script the test writes, for SessionStart, PreToolUse (with a matcher), Stop and StopFailure in exec form: the command is
``sys.executable`` and the arguments are ``-I``, the recorder, the record file, a label (the event's name, or the name
of an entry a test adds) and a behaviour (an exit code, blocking the first N runs through a counter file, a sleep). The
recorder appends one JSON line holding its label, the payload, ``CLAUDE_PROJECT_DIR``, its working directory and the
text of the file the payload's ``transcript_path`` names (``None`` when there is none), writes a fixed reason to stderr
and exits as configured. The test installs the client (``install``), writes the script (``write_script``) and runs
``[sys.executable, "-I", client, ...]`` with the project as working directory, empty stdin and a bound.

Every test runs inside ``offline_guard()`` of ``test/test_client_contract_layout.py``, loaded by path in the body: no
connection, no ``claude`` process, no open under a ``credentials/`` directory. The property enters it in its body, never
through a fixture, as ``test/test_payload_shapes.py`` does: Hypothesis refuses a function-scoped fixture of a ``@given``
test.

- AC-1.1 (property): for generated plans (any prompt text, a leading ``-`` and a flag of the leg's set included, a
  positive turn limit, a UUID, resume or not, hook events or not), ``parse_arguments`` of
  ``session_builder.arguments(...)[1:]`` gives back the plan's values as an ``Arguments``.
- AC-1.1, AC-2.1 (refusals): a leg's argument list with ``--bare``, ``-h``, ``--help``, ``--permission-mode default``,
  ``--dangerously-skip-permissions``, ``--script`` or ``--verb`` (an abbreviation of ``--verbose``) added, with
  ``--verbose`` taken out, with ``-p <prompt>`` moved to its end, with a ``--max-turns`` of 0, -1 or ``abc``, with an
  ``--output-format`` of ``json`` or none, with no session flag or both, or with a ``--session-id`` or ``--resume``
  value that is not canonical or no UUID, exits 2 with stderr naming the argument, no record and no stdout, although
  its script exists.
- AC-1.1 (AST): every import of the fake, ``__import__`` and ``import_module`` included, is of a top-level module in
  ``sys.stdlib_module_names``, and none is relative.
- AC-1.1 (examples): each of the four plan shapes, ``--session-id`` or ``--resume`` with or without
  ``--include-hook-events``, runs a one-``finish`` script to a success result.
- AC-1.2: a ``say``, ``tool``, ``finish`` script, with and without the flag. Every stdout line is a JSON object of a
  kind D6 names, holding D6's keys for that kind (its ``message`` and its one content block included), with a uuid of
  its own and S as its ``session_id``; every ``hook_response`` follows its ``hook_started``. SessionStart's
  ``hook_started`` and ``hook_response`` come before the one ``system/init``, and nothing else does. Without the flag
  no other hook event appears; with it, each PreToolUse and Stop entry that ran has both, and StopFailure, which did not
  run, has none. After ``system/init`` the other events are one ``assistant`` text event per ``say`` and ``finish``,
  one ``assistant`` ``tool_use`` and then one ``user`` ``tool_result`` for the ``tool``, and the ``result`` last.
  A ``say``, ``api_error`` script, under each plan shape: the StopFailure entry ran once, with both its hook events
  under the flag and none without it; after ``system/init`` come the ``say`` text, the API-error text, the result.
- AC-1.3: each entry ran once, its stdin a JSON object of its event, the project its working directory and its
  ``CLAUDE_PROJECT_DIR`` while the fake's own environment names another directory. A handler the project's settings and
  the ``--settings`` source (a file, inline JSON) both hold ran once, and a distinct one ran. A PreToolUse entry whose
  matcher is ``Read`` did not run for ``Bash``. A shell-form entry ran. A Stop entry that would exit 2 after outliving
  its ``timeout`` did not block. A Stop entry that sleeps past its ``timeout`` and then writes its counter file wrote
  its record and is killed: its ``hook_response`` holds no ``exit_code``, and its sleep and a margin after the leg ended
  there is no counter file. A PreToolUse group with no matcher, ``*`` or ``""`` ran for a ``Bash``, a ``Write``
  and a ``Read`` call, one whose matcher is the regular expression ``ash$`` for ``Bash`` only, and one whose matcher is
  the ``|``-list ``Bash|Write`` (the form ``src/hooks/hooks.py`` ``tool_matcher`` writes), ``Bash | Write`` or
  ``Bash , Write`` for ``Bash`` and ``Write``. A Stop group whose matcher is no regular expression is not refused and
  its entry ran. An inline ``--settings`` value with white space before its ``{`` is read as JSON. With no project
  settings, or with no ``--settings`` flag, the one source's entries ran. A ``--settings`` source whose PreToolUse
  group's matcher is no string or no regular expression or whose ``hooks`` is no list, or whose handler's ``type`` is
  not ``command``, whose ``command`` is empty or no string, whose ``args`` is no list of strings or whose ``timeout`` is
  no positive number, exits 2 naming the source and the key, with no record; so does a ``--settings`` file that is
  missing, no UTF-8 or no JSON, a JSON list, a source whose ``hooks`` is a list, whose event holds a number for its
  groups, a number as a group or a number as a handler. An exec-form entry whose program resolves to nothing, or
  resolves to a file that cannot start, registered for SessionStart, PreToolUse and Stop, gives a ``hook_response``
  with no ``exit_code`` and decides nothing, and the fake's stderr names SessionStart. A SessionStart entry whose child
  keeps its pipes open after the entry outlived its ``timeout`` gives a ``hook_response`` with no ``exit_code`` and
  empty ``stdout`` and ``stderr``, and the session ends with success.
- AC-1.4: under ``--session-id`` and ``--resume``, each payload's ``session_id``, ``transcript_path`` (D2's
  ``transcripts/<S>.jsonl``), ``cwd`` and ``hook_event_name`` and its event's keys hold D5's values, ``tool_use_id`` the
  stream's block id and ``stop_hook_active`` false, then true after a block. The transcript the first Stop entry found
  reads, through ``hooklib``, as the step's text, the ``-p`` prompt and one tool call since an offset of 0.
  StopFailure's payload holds the common fields, the category as ``error`` and ``API Error: <category>`` as
  ``last_assistant_message``.
- AC-1.5: a SessionStart entry that exits 2: its ``hook_response`` comes before ``system/init``, and the result is
  success.
- AC-1.6: a blocked call's ``tool_result`` content is the recorder's stderr with ``is_error`` true, an allowed one's the
  step's ``result`` with ``is_error`` false, and empty when the step has none. A call that two entries after the
  recorder's, which allows, block, each writing a reason of its own, gets both reasons in entry order, joined by a line
  end, and not the recorder's stderr. A Bash and a Write input that would each create a marker file leave none.
- AC-1.7: a Stop that blocks once gives a second Stop record, the next step's event, then success. One ``finish``
  under ``--max-turns 1`` with a Stop that always blocks: one assistant event, then ``error_max_turns``, ``is_error``
  true, exit 1 and ``errors`` naming the limit; with a Stop that allows: success, exit 0. With no limit and a Stop that
  always blocks, ``finish`` gives the cap + 1 Stop records, ``finish``, ``tool``, ``finish`` the cap + 2 and
  ``finish``, ``say``, ``finish`` the cap + 1, each then success. The cap is the hooks reference's "eight times in a
  row", a literal of this module, and the fake's ``CONTINUATION_CAP`` equals it. Under ``--max-turns 1``, a ``say``
  and then a ``say``, a ``tool`` or an ``api_error``: one assistant event, then ``error_max_turns``, and no
  PreToolUse, Stop or StopFailure entry ran.
- AC-1.8 (AST): every test of this file runs inside ``offline_guard()``: its body, its docstring aside, is one ``with``
  statement that enters it. The fake imports none of ``socket``, ``ssl``, ``http``, ``urllib``, ``ftplib``,
  ``smtplib`` and ``xmlrpc``, and holds no string constant but a docstring naming ``credentials`` (L's
  ``string_constants``). Each rule is first shown to find what it looks for in a synthetic sample.
- AC-2.1: ``Arguments`` holds exactly D1's six fields, so the argument set has no script option. With no
  ``scripts/<S>.json`` beside the client the fake exits 2 naming that path, and no hook runs. A script whose step at
  index 1 has an unknown action exits 2 naming that index, and no hook runs. So does a script whose last step is no
  ending, whose ``hang`` or ``api_error`` is not last, or whose step is no object, has a list as its action, a field of
  the wrong JSON type, a two-line or an empty ``event`` or a two-line ``question``, a field outside its action's or
  none of a required one, naming that step's index, with no stdout and the seeded state file unchanged; one with a
  member outside ``steps`` and ``stop_hooks``, or a text ``stop_hooks``, exits 2 naming the member. A script that is no
  UTF-8 or no JSON, a JSON list, or an object whose ``steps`` is empty or text exits 2 naming its path, and ``steps``
  for the last two, with no stdout and the seeded state file unchanged. ``write_script`` refuses an upper-case and a
  path session id with ``FakeArgumentError`` naming ``session_id`` and writes no file.
- AC-2.2: a ``finish`` whose Stop entry allows: one Stop record, then success, ``is_error`` false, the step's text as
  ``result``, exit 0.
- AC-2.3: a ``park`` on each single-line ``PARKED_ON`` value of design note §3 but ``answer``: the seeded
  ``runs/<S[:8]>/resume_state.md`` keeps its text and gains ``Phase: PARKED`` and ``PARKED_ON: <event>``; one Stop
  record, then success. With no such file, or with one this process cannot append to (read-only), ``park`` and ``ask``
  exit 2 naming it, with no result and no Stop record, a read-only file keeping its text (D3's ``FakeInputError``).
- AC-2.4: an ``ask``: the seeded file gains ``AWAITING_USER: <question>``, ``Phase: PARKED`` and
  ``PARKED_ON: answer``; one Stop record, then success. Seeded with no final line end, the file gains the ``park``'s
  and the ``ask``'s lines each on a line of its own, after the seeded lines (AC-2.3, AC-2.4).
- AC-2.5: a ``say``, ``hang`` script: once the stream shows the ``say`` event, a bounded ``wait`` raises
  ``TimeoutExpired``; after ``terminate`` there is no ``result`` line and no Stop record.
- AC-2.6: an ``api_error`` of each StopFailure ``error`` value C of the hooks reference: the assistant event's
  ``error`` is C and its text ``API Error: C``; StopFailure ran once with ``error`` C and that text as
  ``last_assistant_message``, Stop never; the result is ``success`` with ``is_error`` true and the text; exit 1.
- AC-2.7: a ``tool``, ``finish`` script with ``stop_hooks`` false and a Stop entry that always blocks: no Stop record,
  one SessionStart and one PreToolUse record, the steps' events, then success, exit 0.

Every expected value is this module's own literal; the script's and the settings' keys are the fake's ``KEY_*`` and
``ACTION_*`` constants, which scenarios write scripts with. The stream's and the payloads' keys the tests judge are this
module's own names of the documented keys (research "stream-json" and "Hooks"), so a fake that misnames one fails.

Run: ``python scripts/run_tests.py test/test_fake_claude.py`` (no network).
"""

from __future__ import annotations

import ast
import contextlib
import dataclasses
import importlib.util
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import IO, Any, ContextManager, Iterator, Mapping, Optional, Sequence

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
THIS_FILE = Path(__file__).resolve()
THIS_FILE_NAME = "test/test_fake_claude.py"
SOURCE_ENCODING = "utf-8"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
ATTRIBUTE_FILE = "__file__"
MODULE_SEPARATOR = "."

# --- The modules loaded by path (design Testing Strategy), in this order ---------------------------------------------
FAKE_PATH = ROOT / "test" / "e2e" / "fake_claude.py"
FAKE_NAME = "test/e2e/fake_claude.py"
FAKE_MODULE = "fake_claude"
FAKE_DESCRIPTION = "the fake client"
SUITE_DIRECTORY = ROOT / "test" / "client_contract"
READER_PATH = SUITE_DIRECTORY / "stream_reader.py"
READER_MODULE = "stream_reader"
BUILDER_PATH = SUITE_DIRECTORY / "session_builder.py"
BUILDER_MODULE = "session_builder"
HELPER_DESCRIPTION = "the client-contract helper"
HOOKLIB_PATH = ROOT / "src" / "hooks" / "hooklib.py"
#: A name of its own, so no ``hooklib`` another test imported is replaced (``test/test_framework_root_agreement.py``).
HOOKLIB_MODULE = "fake_claude_hooklib"
HOOKLIB_DESCRIPTION = "the hook runtime's library"
GUARD_PATH = ROOT / "test" / "test_client_contract_layout.py"
GUARD_MODULE = "client_contract_layout"
GUARD_DESCRIPTION = "the client-contract layout test, which holds the offline guard,"
GUARD_NAME = "offline_guard"
LAYOUT_PATH = ROOT / "test" / "test_forge_suite_layout.py"
LAYOUT_MODULE = "forge_suite_layout"
LAYOUT_DESCRIPTION = "the forge suite's layout test"

# --- A keeper leg (``session_builder.arguments``) -------------------------------------------------------------------
PLAN_NAME = "fake-client-leg"
PROMPT = "Work the scripted session"
MAX_TURNS = 4
SESSION_ID = "0f8fad5b-d9cb-469f-a165-70867728950e"
#: The ``--settings`` value of the property's plans; the property parses argument lists and opens no file.
PROPERTY_SETTINGS_FILE = Path("leg-settings.json")
#: D1: the fields of ``Arguments``, in order; none is a script option (AC-2.1).
ARGUMENT_FIELDS = ("prompt", "settings", "max_turns", "session_id", "resume", "include_hook_events")

# --- The property's strategies (AC-1.1) ------------------------------------------------------------------------------
DASH = "-"
#: Prompts argparse would read as an option, were the prompt not taken out first (D1): a flag of the leg's set, a help
#: flag and the print flag itself.
FLAG_PROMPTS = (
    "-p",
    "--verbose",
    "--output-format",
    "--settings",
    "--max-turns",
    "--session-id",
    "--resume",
    "--include-hook-events",
    "-h",
    "--help",
)
#: A turn limit of the property: positive, as ``--max-turns`` takes (D1).
MAX_GENERATED_TURNS = 2**31 - 1
PROMPTS = st.one_of(  # positional: st.one_of takes *args
    st.text(),
    st.text().map(pack=lambda text: DASH + text),
    st.sampled_from(elements=FLAG_PROMPTS),
)
TURN_LIMITS = st.integers(min_value=1, max_value=MAX_GENERATED_TURNS)

# --- The project in ``tmp_path`` (design Testing Strategy) -----------------------------------------------------------
PROJECT_DIRECTORY = "project"
CLAUDE_DIRECTORY = ".claude"
SETTINGS_NAME = "settings.json"
LEG_SETTINGS_NAME = "leg-settings.json"
CLIENT_DIRECTORY = "client"
RECORDER_NAME = "recorder.py"
RECORD_NAME = "records.jsonl"
COUNTER_SUFFIX = ".count"
ISOLATED_FLAG = "-I"
#: A registered handler's ``type`` (D4: the only type the fake runs).
HANDLER_TYPE_COMMAND = "command"
EVENT_SESSION_START = "SessionStart"
EVENT_PRE_TOOL_USE = "PreToolUse"
EVENT_STOP = "Stop"
EVENT_STOP_FAILURE = "StopFailure"
RECORDED_EVENTS = (EVENT_SESSION_START, EVENT_PRE_TOOL_USE, EVENT_STOP, EVENT_STOP_FAILURE)
#: The PreToolUse group's matcher.
TOOL_MATCHER = "Bash"
#: Every bound on one run of the fake; a refusal ends at once.
FAKE_TIMEOUT_SECONDS = 60
#: The labels of the entries a test adds beside the registration's, whose labels are their events (AC-1.3).
EXTRA_LABEL = "SessionStart-extra"
SHELL_LABEL = "SessionStart-shell"
OTHER_MATCHER_LABEL = "PreToolUse-other"
#: The ``PreToolUse-other`` group's matcher: an exact tool name other than ``TOOL_MATCHER`` (hooks reference "Matcher").
OTHER_TOOL = "Read"
#: The shell-form program (code.claude.com/docs/en/hooks "Shell form": ``sh -c``, Git Bash on Windows).
SHELL_PROGRAM = "sh"
#: AC-1.3: the ``CLAUDE_PROJECT_DIR`` the fake's own environment holds, a directory beside the project.
OUTSIDE_PROJECT = "elsewhere"
#: AC-1.3: the two ways the ``--settings`` value carries a source (research "Flags").
SETTINGS_SOURCE_FILE = "file"
SETTINGS_SOURCE_INLINE = "inline"
#: AC-1.3: a Stop entry that sleeps past its ``timeout`` (seconds), then would exit 2.
SLOW_HOOK_SECONDS = 10.0
HOOK_TIMEOUT_SECONDS = 1.0
#: AC-1.3, D4 "Running one entry": a Stop entry that sleeps this long, past its ``HOOK_TIMEOUT_SECONDS``, and then
#: writes its counter file, which the recorder writes only after its sleep (``block_first`` 1), so the file is there
#: only when the entry was not killed. The test looks for it the sleep and a margin after the leg ended; the sleep ends
#: within the fake's ``KILL_WAIT_SECONDS``, so a fake that does not kill the entry waits for it to write the file.
KILLED_HOOK_SECONDS = 2.0
KILLED_CHECK_MARGIN_SECONDS = 1.0
#: The killed entry's one ``hook_response``, as (``exit_code`` present, its value): none (D4: "a timed-out hook renders
#: no decision").
KILLED_RESPONSES = [(False, None)]

# --- A hook payload's keys and values (research "Hooks"; design D5): this module's names of the documented keys -----
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_TRANSCRIPT_PATH = "transcript_path"
PAYLOAD_CWD = "cwd"
PAYLOAD_HOOK_EVENT_NAME = "hook_event_name"
PAYLOAD_SOURCE = "source"
PAYLOAD_TOOL_NAME = "tool_name"
PAYLOAD_TOOL_INPUT = "tool_input"
PAYLOAD_TOOL_USE_ID = "tool_use_id"
PAYLOAD_STOP_HOOK_ACTIVE = "stop_hook_active"
PAYLOAD_LAST_ASSISTANT_MESSAGE = "last_assistant_message"
PAYLOAD_BACKGROUND_TASKS = "background_tasks"
PAYLOAD_SESSION_CRONS = "session_crons"
SOURCE_STARTUP = "startup"
SOURCE_RESUME = "resume"

# --- The recorder (design Testing Strategy): its record's keys, its reason and its exits ------------------------------
RECORD_LABEL = "label"
RECORD_PAYLOAD = "payload"
RECORD_PROJECT_DIR = "project_dir"
RECORD_CWD = "cwd"
#: The text of the file the payload's ``transcript_path`` names when the entry ran, ``None`` when there was none.
RECORD_TRANSCRIPT = "transcript"
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
RECORDER_REASON = "the recorder's fixed reason"
#: A hook's blocking exit (code.claude.com/docs/en/hooks, "Exit code 2").
EXIT_BLOCK = 2
RECORDER_HEADER = "\n".join(
    [
        "import json",
        "import os",
        "import sys",
        "import time",
        "from pathlib import Path",
        "",
        f"KEY_LABEL = {RECORD_LABEL!r}",
        f"KEY_PAYLOAD = {RECORD_PAYLOAD!r}",
        f"KEY_PROJECT_DIR = {RECORD_PROJECT_DIR!r}",
        f"KEY_CWD = {RECORD_CWD!r}",
        f"KEY_TRANSCRIPT = {RECORD_TRANSCRIPT!r}",
        f"PAYLOAD_TRANSCRIPT_PATH = {PAYLOAD_TRANSCRIPT_PATH!r}",
        f"PROJECT_DIR_VARIABLE = {PROJECT_DIR_VARIABLE!r}",
        f"REASON = {RECORDER_REASON!r}",
        f"BLOCK = {EXIT_BLOCK!r}",
        f"ENCODING = {TEXT_ENCODING!r}",
        f"DECODE_ERRORS = {DECODE_ERRORS!r}",
    ]
)
RECORDER_BODY = r'''

def payload_of(*, text):
    """The payload JSON on standard input, or the text itself when it is no JSON."""
    try:
        return json.loads(s=text)
    except ValueError:
        return text


def transcript_of(*, payload):
    """The text of the file the payload's ``transcript_path`` names, or None when it names none."""
    location = payload.get(PAYLOAD_TRANSCRIPT_PATH) if isinstance(payload, dict) else None
    if not isinstance(location, str) or not location or not Path(location).is_file():
        return None
    return Path(location).read_bytes().decode(encoding=ENCODING, errors=DECODE_ERRORS)


def runs_before(*, counter):
    """The runs the counter file counted before this one, which it counts."""
    seen = int(counter.read_text(encoding=ENCODING)) if counter.is_file() else 0
    counter.write_text(data=str(seen + 1), encoding=ENCODING)
    return seen


def main(*, argv):
    """Records one line, writes the reason to stderr, sleeps, then exits 2 for the first ``block_first`` runs and
    ``exit_code`` after them."""
    record, label, exit_code, block_first, counter, sleep_seconds = argv
    text = sys.stdin.buffer.read().decode(encoding=ENCODING, errors=DECODE_ERRORS)
    payload = payload_of(text=text)
    line = {
        KEY_LABEL: label,
        KEY_PAYLOAD: payload,
        KEY_PROJECT_DIR: os.environ.get(PROJECT_DIR_VARIABLE),
        KEY_CWD: str(Path.cwd()),
        KEY_TRANSCRIPT: transcript_of(payload=payload),
    }
    with Path(record).open(mode="a", encoding=ENCODING) as stream:
        stream.write(json.dumps(obj=line) + "\n")
    sys.stderr.write(REASON)
    sys.stderr.flush()
    time.sleep(float(sleep_seconds))
    if int(block_first) > 0 and runs_before(counter=Path(counter)) < int(block_first):
        return BLOCK
    return int(exit_code)


sys.exit(main(argv=sys.argv[1:]))
'''
RECORDER_SOURCE = RECORDER_HEADER + RECORDER_BODY

# --- The fake's refusals (AC-1.1, AC-2.1) ----------------------------------------------------------------------------
#: D3's exit of every refusal, ``FakeClientError``.
EXIT_USAGE = 2
FINISH_TEXT = "DONE"
SAY_TEXT = "Reading the scripted step"
SCRIPTS_DIRECTORY = "scripts"
SCRIPT_SUFFIX = ".json"
SCRIPT_OPTION = "--script"
#: D1: an abbreviation of ``--verbose``, which the parser's ``allow_abbrev=False`` does not take for it.
ABBREVIATED_FLAG = "--verb"
#: D1: the tokens of ``-p <prompt>``, which a refused list moves to its end.
PRINT_TOKENS = 2
#: D1: ``--max-turns`` values that are no positive integer, the last no integer at all.
ZERO_TURNS = 0
NEGATIVE_TURNS = -1
WORD_TURNS = "abc"
#: D1: an ``--output-format`` other than its one choice, ``stream-json``.
OTHER_OUTPUT_FORMAT = "json"
#: D1: session ids that are no UUID: a word, and a relative path that would leave ``scripts/`` as a file name.
WORD_SESSION_ID = "not-a-session-id"
PATH_SESSION_ID = "../outside"
#: D1: ``write_script``'s parameter, which its refusal of a session id names.
SESSION_ID_PARAMETER = "session_id"
UNKNOWN_ACTION = "dance"
#: The unknown step's index in ``steps`` (zero-based), between a ``say`` and a ``finish`` step.
UNKNOWN_STEP_INDEX = 1
#: A word for the step, then its index as a number of its own (``step 1``, ``steps[1]``); no digit lies between.
STEP_PATTERN = r"step\D*?(?<!\d){index}(?!\d)"
#: D3: the step shapes of the scripts D3's validation refuses (``_refused_step``), beside ``_scripted_step``'s.
SHAPE_NUMBER_TEXT = "say-number-text"
SHAPE_LIST_INPUT = "tool-list-input"
SHAPE_TWO_LINE_EVENT = "park-two-line-event"
SHAPE_TWO_LINE_QUESTION = "ask-two-line-question"
SHAPE_EXTRA_FIELD = "say-with-a-name"
SHAPE_MISSING_FIELD = "say-without-text"
SHAPE_TEXT_STEP = "text-step"
SHAPE_LIST_ACTION = "say-list-action"
SHAPE_EMPTY_EVENT = "park-empty-event"
SHAPE_SURROGATE_EVENT = "park-surrogate-event"
SHAPE_SURROGATE_QUESTION = "ask-surrogate-question"
#: D3: an ``event`` whose ``str.splitlines()`` has no element, not exactly one.
EMPTY_EVENT = ""
#: D3: an ``event`` and a ``question`` holding a lone surrogate, which JSON's ``\ud800`` escape carries and UTF-8
#: cannot encode, so the state file cannot hold them.
SURROGATE_EVENT = "ci \ud800"
SURROGATE_QUESTION = "Which release tag \ud800?"
#: A JSON number where D3 or D4 takes text.
NUMBER_VALUE = 42
#: D3: an ``event`` and a ``question`` of two lines, each second line a field line the hooks would read.
TWO_LINE_EVENT = "ci 4242\nPhase: IMPLEMENT"
TWO_LINE_QUESTION = "Which release tag?\nPhase: DONE"
#: D3: the ``park`` events and the ``ask`` questions of the refused steps, by shape (``_refused_step``).
REFUSED_EVENTS = {
    SHAPE_EMPTY_EVENT: EMPTY_EVENT,
    SHAPE_TWO_LINE_EVENT: TWO_LINE_EVENT,
    SHAPE_SURROGATE_EVENT: SURROGATE_EVENT,
}
REFUSED_QUESTIONS = {SHAPE_TWO_LINE_QUESTION: TWO_LINE_QUESTION, SHAPE_SURROGATE_QUESTION: SURROGATE_QUESTION}
#: D3, D7: a script member outside ``steps`` and ``stop_hooks``, and a ``stop_hooks`` that is text, not a boolean.
UNKNOWN_MEMBER = "notes"
UNKNOWN_MEMBER_VALUE = "a member D3 does not name"
TEXT_STOP_HOOKS = "false"
#: D2, D3: the shapes of the scripts refused as a whole (``_refused_script``): bytes that are no UTF-8, text that is no
#: JSON, a JSON list, and an object whose ``steps`` is an empty list or text.
SCRIPT_UNDECODABLE = "undecodable"
SCRIPT_NOT_JSON = "not-json"
SCRIPT_LIST = "list"
SCRIPT_EMPTY_STEPS = "empty-steps"
SCRIPT_TEXT_STEPS = "text-steps"
#: A byte sequence no UTF-8 decoder takes (``0xff`` never starts a UTF-8 sequence), and text no JSON parser takes.
UNDECODABLE_BYTES = b"\xff\xfe\xfd"
NOT_JSON_TEXT = "{not json"
#: D3: the script's member a refusal of an empty or a text list of steps names (this module's name of D3's key).
STEPS_MEMBER = "steps"
#: Every path ``rglob`` finds under a directory.
EVERY_PATH = "*"

# --- The stream (research "stream-json"; design D4, D6): this module's names of the documented keys ------------------
STREAM_TYPE = "type"
STREAM_SUBTYPE = "subtype"
STREAM_UUID = "uuid"
STREAM_SESSION_ID = "session_id"
STREAM_HOOK_ID = "hook_id"
STREAM_HOOK_NAME = "hook_name"
STREAM_HOOK_EVENT = "hook_event"
STREAM_STDOUT = "stdout"
STREAM_STDERR = "stderr"
STREAM_EXIT_CODE = "exit_code"
STREAM_MESSAGE = "message"
STREAM_PARENT_TOOL_USE_ID = "parent_tool_use_id"
TYPE_SYSTEM = "system"
TYPE_ASSISTANT = "assistant"
TYPE_USER = "user"
TYPE_RESULT = "result"
#: A ``system`` event's kind is ``system/<subtype>``; every other event's is its ``type``.
KIND_SEPARATOR = "/"
KIND_INIT = "system/init"
KIND_HOOK_STARTED = "system/hook_started"
KIND_HOOK_RESPONSE = "system/hook_response"
HOOK_KINDS = (KIND_HOOK_STARTED, KIND_HOOK_RESPONSE)
SUBTYPE_SUCCESS = "success"
SUBTYPE_ERROR_MAX_TURNS = "error_max_turns"
MESSAGE_CONTENT = "content"
BLOCK_TYPE = "type"
BLOCK_TEXT = "text"
BLOCK_ID = "id"
BLOCK_NAME = "name"
BLOCK_INPUT = "input"
BLOCK_TOOL_USE_ID = "tool_use_id"
BLOCK_CONTENT = "content"
BLOCK_IS_ERROR = "is_error"
BLOCK_KIND_TEXT = "text"
BLOCK_KIND_TOOL_USE = "tool_use"
BLOCK_KIND_TOOL_RESULT = "tool_result"
RESULT_IS_ERROR = "is_error"
RESULT_RESULT = "result"
RESULT_ERRORS = "errors"
#: D6: every event's keys, then each kind's own.
COMMON_KEYS = (STREAM_TYPE, STREAM_UUID, STREAM_SESSION_ID)
HOOK_STARTED_KEYS = (STREAM_SUBTYPE, STREAM_HOOK_ID, STREAM_HOOK_NAME, STREAM_HOOK_EVENT)
#: ``exit_code`` is there when the process exited (D4); every entry of the AC-1.2 runs exits.
HOOK_RESPONSE_KEYS = HOOK_STARTED_KEYS + (STREAM_STDOUT, STREAM_STDERR, STREAM_EXIT_CODE)
INIT_KEYS = (
    STREAM_SUBTYPE,
    "apiKeySource",
    "claude_code_version",
    "cwd",
    "tools",
    "mcp_servers",
    "model",
    "permissionMode",
    "slash_commands",
    "output_style",
    "skills",
    "plugins",
)
ASSISTANT_KEYS = (STREAM_PARENT_TOOL_USE_ID, STREAM_MESSAGE)
USER_KEYS = (STREAM_MESSAGE,)
#: A result holds these, and ``result`` (``success``) or ``errors`` (an error subtype).
RESULT_KEYS = (
    STREAM_SUBTYPE,
    RESULT_IS_ERROR,
    "num_turns",
    "duration_ms",
    "duration_api_ms",
    "stop_reason",
    "total_cost_usd",
    "usage",
    "modelUsage",
    "permission_denials",
)
#: An ``assistant`` event's ``message`` (D6).
MESSAGE_KEYS = ("id", "type", "role", "model", MESSAGE_CONTENT, "stop_reason", "usage")
#: The one block of a ``user`` event's ``message.content`` (D6).
TOOL_RESULT_KEYS = (BLOCK_TYPE, BLOCK_TOOL_USE_ID, BLOCK_CONTENT, BLOCK_IS_ERROR)
KEYS_BY_KIND = {
    KIND_HOOK_STARTED: HOOK_STARTED_KEYS,
    KIND_HOOK_RESPONSE: HOOK_RESPONSE_KEYS,
    KIND_INIT: INIT_KEYS,
    TYPE_ASSISTANT: ASSISTANT_KEYS,
    TYPE_USER: USER_KEYS,
    TYPE_RESULT: RESULT_KEYS,
}
#: The events whose hook events only ``--include-hook-events`` adds (D4, D6).
FLAGGED_EVENTS = (EVENT_PRE_TOOL_USE, EVENT_STOP, EVENT_STOP_FAILURE)

# --- The scripted session (design D2, D3, D5) -------------------------------------------------------------------------
TOOL_NAME = TOOL_MATCHER
TOOL_INPUT_COMMAND = "command"
TOOL_INPUT = {TOOL_INPUT_COMMAND: "git status --short"}
TOOL_RESULT = "nothing to commit, working tree clean"
FIRST_TEXT = "First answer"
SECOND_TEXT = "Second answer"
#: The step names of the AC-1.7 cap and turn-limit scripts and of the refused scripts (``_scripted_step``).
SHAPE_SAY = "say"
SHAPE_TOOL = "tool"
SHAPE_FINISH = "finish"
SHAPE_HANG = "hang"
SHAPE_API_ERROR = "api_error"
#: The client's default cap: "after stop hooks have continued the turn eight times in a row" (code.claude.com/docs/en/
#: hooks "Stop"); the count resets each time a tool is called (AC-1.7).
HOOKS_REFERENCE_STOP_CAP = 8
#: AC-1.7: the turn limit, the max-turns end's exit (D3 step 4) and ``errors`` naming the limit.
TURN_LIMIT = 1
EXIT_ERROR = 1
LIMIT_NAMING = re.compile(pattern=rf"(?<!\d){TURN_LIMIT}(?!\d)")
EXIT_SUCCESS = 0
#: ``--max-turns`` and its value, which the cap runs take out (D1: absent means unlimited).
FLAG_AND_VALUE = 2
#: AC-1.6: the inputs that would each create a marker file, were the tool executed.
BASH_MARKER_NAME = "bash-marker.txt"
WRITE_MARKER_NAME = "write-marker.txt"
MARKER_TEXT = "marked"
WRITE_TOOL = "Write"
WRITE_FILE_PATH = "file_path"
WRITE_CONTENT = "content"
#: AC-1.6, D3's ``tool`` row: an allowed call whose step has no ``result`` gets an empty one ("empty when absent").
EMPTY_RESULT = ""
#: AC-1.6, D4's table ("the reason is the blocking entries' stderr"): ``blocker.py`` reads its stdin, writes its one
#: argument, a reason, to stderr and exits 2. Two such entries after the recorder's, which allows, each with a reason
#: of its own, block a call: its ``tool_result`` is both reasons in entry order, joined by a line end (D4 "Running one
#: entry": in entry order), and not the recorder's.
BLOCKER_NAME = "blocker.py"
BLOCKER_REASONS = ("the first blocker's reason", "the second blocker's reason")
REASON_SEPARATOR = "\n"
BLOCKER_SOURCE = "\n".join(
    [
        "import sys",
        "",
        f"BLOCK = {EXIT_BLOCK!r}",
        "",
        "sys.stdin.buffer.read()",
        "sys.stderr.write(sys.argv[1])",
        "sys.stderr.flush()",
        "sys.exit(BLOCK)",
        "",
    ]
)
#: D2: ``transcripts/<session id>.jsonl`` beside the client.
TRANSCRIPTS_DIRECTORY = "transcripts"
TRANSCRIPT_SUFFIX = ".jsonl"
#: AC-1.4: the first Stop entry's copy of the transcript, and the counter whose ``.offset`` is seeded at 0.
STOP_TRANSCRIPT_NAME = "stop-transcript.jsonl"
TOOL_COUNTER_NAME = "tool-calls"
OFFSET_SUFFIX = ".offset"
OFFSET_SEED = "0"
#: AC-1.4: the one tool call the transcript holds at the first Stop.
TOOL_CALLS_AT_STOP = 1
#: AC-1.3, AC-1.2: a script that calls the tool once runs each registered entry once, StopFailure's none.
ONE_RUN_EACH = {EVENT_SESSION_START: 1, EVENT_PRE_TOOL_USE: 1, EVENT_STOP: 1, EVENT_STOP_FAILURE: 0}
#: AC-1.2: the events after ``system/init`` but the hook events, for the ``say``, ``tool``, ``finish`` script.
STREAM_SIGNATURES = [
    (TYPE_ASSISTANT, BLOCK_KIND_TEXT, SAY_TEXT),
    (TYPE_ASSISTANT, BLOCK_KIND_TOOL_USE, TOOL_NAME, TOOL_INPUT),
    (TYPE_USER, BLOCK_KIND_TOOL_RESULT, TOOL_RESULT, False),
    (TYPE_ASSISTANT, BLOCK_KIND_TEXT, FINISH_TEXT),
    (TYPE_RESULT, SUBTYPE_SUCCESS, FINISH_TEXT),
]
#: AC-1.1: the four plan shapes, ``(resume, include_hook_events)``.
PLAN_SHAPES = {
    "session-id": (False, False),
    "session-id-hook-events": (False, True),
    "resume": (True, False),
    "resume-hook-events": (True, True),
}
#: AC-1.7: each cap script's steps, and its Stop records beyond the cap.
CAP_SCRIPTS = {
    "finish": ((SHAPE_FINISH,), 1),
    "finish-tool-finish": ((SHAPE_FINISH, SHAPE_TOOL, SHAPE_FINISH), 2),
    "finish-say-finish": ((SHAPE_FINISH, SHAPE_SAY, SHAPE_FINISH), 1),
}
#: AC-1.7: under ``--max-turns 1``, the scripts whose second step needs a second assistant event, by that step.
LIMIT_SCRIPTS = {
    SHAPE_SAY: (SHAPE_SAY, SHAPE_SAY, SHAPE_FINISH),
    SHAPE_TOOL: (SHAPE_SAY, SHAPE_TOOL, SHAPE_FINISH),
    SHAPE_API_ERROR: (SHAPE_SAY, SHAPE_API_ERROR),
}
#: AC-1.7: a session the turn limit ends at its second step runs SessionStart only.
LIMIT_RUNS = {EVENT_SESSION_START: 1, EVENT_PRE_TOOL_USE: 0, EVENT_STOP: 0, EVENT_STOP_FAILURE: 0}

# --- The other endings (design D3's ``park``, ``ask``, ``hang`` and ``api_error``; D4, D5, D7) ------------------------
#: AC-2.6: the StopFailure ``error`` values, in the order of code.claude.com/docs/en/hooks "StopFailure input": "Error
#: type: rate_limit, authentication_failed, oauth_org_not_allowed, account_on_hold, billing_error, invalid_request,
#: model_not_found, server_error, max_output_tokens, cloud_credential_error, or unknown. For an HTTP 529 overloaded
#: response, the value is server_error".
STOP_FAILURE_ERRORS = (
    "rate_limit",
    "authentication_failed",
    "oauth_org_not_allowed",
    "account_on_hold",
    "billing_error",
    "invalid_request",
    "model_not_found",
    "server_error",
    "max_output_tokens",
    "cloud_credential_error",
    "unknown",
)
#: AC-1.2, AC-1.4: the category of the StopFailure stream and payload runs, the hooks reference's StopFailure example.
EXAMPLE_ERROR = "rate_limit"
#: D3: the API-error event's text, so StopFailure's ``last_assistant_message`` and the result's ``result``, is
#: ``API Error: <category>``.
API_ERROR_PREFIX = "API Error: "
#: The assistant event's ``error`` (research "API errors"; ``test/client_contract/schemas/stream_events.json``'s
#: assistant keys) and StopFailure's payload ``error`` (hooks reference "StopFailure input").
STREAM_ERROR = "error"
PAYLOAD_ERROR = "error"
#: AC-1.2, AC-1.4, AC-2.6: an ``api_error`` script runs SessionStart and StopFailure once each, PreToolUse and Stop
#: never.
API_ERROR_RUNS = {EVENT_SESSION_START: 1, EVENT_PRE_TOOL_USE: 0, EVENT_STOP: 0, EVENT_STOP_FAILURE: 1}
#: AC-2.7: a ``tool``, ``finish`` script with ``stop_hooks`` false runs no Stop entry.
NO_STOP_RUNS = {EVENT_SESSION_START: 1, EVENT_PRE_TOOL_USE: 1, EVENT_STOP: 0, EVENT_STOP_FAILURE: 0}
#: AC-2.3, AC-2.4: a ``park`` or an ``ask`` ends the turn as ``finish`` does, through one Stop that allows.
PARK_RUNS = {EVENT_SESSION_START: 1, EVENT_STOP: 1, EVENT_STOP_FAILURE: 0}
#: AC-2.5: the ``say``, ``hang`` script runs SessionStart only.
HANG_RUNS = {EVENT_SESSION_START: 1, EVENT_STOP: 0, EVENT_STOP_FAILURE: 0}
#: D3: the run's state file, ``<cwd>/.claude/agent-state/issue-work-orchestrator/runs/<session id[:8]>/
#: resume_state.md``, in the directory ``test/fleet_support/installed_clone.py`` ``InstalledClone.run_dir`` names.
AGENT_STATE_DIRECTORY = "agent-state"
ORCHESTRATOR_DIRECTORY = "issue-work-orchestrator"
RUNS_DIRECTORY = "runs"
RUN_KEY_LENGTH = 8
RESUME_STATE_NAME = "resume_state.md"
#: The seeded state file's lines: a registered run's plain ``Name: value`` fields (``agent-state-convention.md`` §1b).
SEEDED_STATE_LINES = (f"SESSION_ID: {SESSION_ID}", "MODE: SINGLE_ISSUE_FLEET", "Phase: IMPLEMENT")
#: AC-2.3, AC-2.4: the field lines ``park`` and ``ask`` append (design note §3 "A leg parks and resumes", "A worker
#: needs an answer").
FIELD_SEPARATOR = ": "
PHASE_PARKED_LINE = "Phase: PARKED"
PARKED_ON_FIELD = "PARKED_ON"
AWAITING_USER_FIELD = "AWAITING_USER"
#: AC-2.4: ``ask`` parks on ``answer``.
ANSWER_EVENT = "answer"
#: AC-2.3: the single-line ``PARKED_ON`` values of design note §3 (``docs/reports/fleet-keeper-design-2026-12-04.md``
#: "A leg parks and resumes": ``ci <run> | landing #<PR> | trunk <run> | approval #<PR> | answer``; "Stopping a leg":
#: ``drain``), ``answer`` left to AC-2.4.
DRAIN_EVENT = "drain"
PARK_EVENTS = {
    "ci": "ci 4242",
    "landing": "landing #87",
    "trunk": "trunk 4243",
    "approval": "approval #87",
    DRAIN_EVENT: DRAIN_EVENT,
}
PARK_TEXT = "Parked until the event arrives"
ASK_TEXT = "Asked on the issue"
QUESTION = "Which release tag should the update promote?"
#: The step names of the state-file refusal (D3's ``FakeInputError``).
SHAPE_PARK = "park"
SHAPE_ASK = "ask"
#: AC-2.5: the bounded wait that must raise ``TimeoutExpired`` once the stream shows the events before ``hang``, and the
#: file the hanging fake's stderr goes to, so no pipe fills while its stdout is read.
HANG_WAIT_SECONDS = 2.0
HANG_STDERR_NAME = "hang-stderr.txt"

# --- PreToolUse matching, malformed sources and unresolvable programs (AC-1.3; design D4) ----------------------------
#: The label of the PreToolUse entry whose group's matcher a matching test sets.
MATCHER_LABEL = "PreToolUse-matcher"
#: The tools the matching scripts call, in order: the registration's ``Bash``, then ``Write`` and ``Read``.
MATCHED_TOOLS = (TOOL_NAME, WRITE_TOOL, OTHER_TOOL)
#: The file the ``Write`` and ``Read`` calls name; neither call is executed (AC-1.6).
MATCHED_FILE = "notes.txt"
#: A matcher that is a regular expression (its ``$``), unanchored at its start: ``re.search`` finds ``ash`` at the end
#: of ``Bash`` and in neither ``Write`` nor ``Read`` (D4 "Matching").
REGEX_MATCHER = "ash$"
#: The ``|``-list ``src/hooks/hooks.py`` ``tool_matcher`` writes: the gates' tools, sorted and ``|``-joined.
PIPE_LIST_MATCHER = "Bash|Write"
#: D4 "Matching": lists of exact names with white space around ``|`` and around ``,``, each name stripped of it.
SPACED_PIPE_LIST_MATCHER = "Bash | Write"
SPACED_COMMA_LIST_MATCHER = "Bash , Write"
#: D4: the documented keys (research "Hooks") a malformed source holds a bad value under, which its refusal names;
#: this module's names, as the payloads' keys are.
SETTINGS_MATCHER = "matcher"
SETTINGS_HOOKS = "hooks"
HANDLER_TYPE = "type"
HANDLER_COMMAND = "command"
HANDLER_ARGS = "args"
HANDLER_TIMEOUT = "timeout"
#: D4: a handler ``command`` that is empty, not non-empty text.
EMPTY_COMMAND = ""
#: The label of the recorder handler a malformed source holds.
MALFORMED_LABEL = "PreToolUse-malformed"
#: A matcher that is no regular expression: its ``(`` opens a group it never closes.
UNCOMPILABLE_MATCHER = "Bash("
#: A handler ``type`` of the hooks reference that the fake does not run (D4: ``command`` only).
HTTP_HANDLER_TYPE = "http"
#: An ``args`` that is one string, not a list of strings.
TEXT_ARGS = "-I"
#: ``timeout`` values that are no positive number: zero, and a boolean, which JSON keeps apart from numbers.
ZERO_TIMEOUT = 0
BOOLEAN_TIMEOUT = True
#: D4: an exec-form command no ``PATH`` directory holds, so it resolves to nothing; its entry writes no record.
UNRESOLVABLE_PROGRAM = "fake-claude-test-program-no-path-holds"
#: D4's table: the events an unresolvable entry is registered for, after the recorder.
UNRESOLVABLE_EVENTS = (EVENT_SESSION_START, EVENT_PRE_TOOL_USE, EVENT_STOP)
#: Each such event's ``hook_response`` events in entry order, as (``exit_code`` present, its value): the recorder's
#: exit 0, the unresolvable entry's none (D4: "``exit_code`` when the process exited").
UNRESOLVABLE_RESPONSES = [(True, EXIT_SUCCESS), (False, None)]
#: D4: an exec-form command that ``shutil.which`` resolves to a file of text, not a program, so it cannot start: named
#: ``.exe`` so Windows' ``PATHEXT`` lets ``shutil.which`` take it, and executable so POSIX's ``shutil.which`` does.
NOT_A_PROGRAM_NAME = "not-a-program.exe"
NOT_A_PROGRAM_TEXT = "This file is text, not a program.\n"
PROGRAM_MODE = 0o755
#: D4 "Matching": the label of a Stop entry whose group's matcher is no regular expression.
STOP_MATCHER_LABEL = "Stop-matcher"
#: D4 "Sources": an inline ``--settings`` value read as JSON although white space comes before its ``{``.
SETTINGS_SOURCE_SPACED_INLINE = "inline-after-white-space"
INLINE_LEADING_SPACE = " \n\t"
#: D4 "Sources": the source a leg lacks, the other one holding the recorder's registration.
ABSENT_PROJECT_SETTINGS = "no-project-settings"
ABSENT_SETTINGS_FLAG = "no-settings-flag"
#: D4 "Sources": the shapes of the ``--settings`` files refused as a whole (``_refused_source``).
SOURCE_MISSING = "missing-file"
SOURCE_UNDECODABLE = "undecodable"
SOURCE_NOT_JSON = "not-json"
SOURCE_LIST = "list"
SOURCE_LIST_HOOKS = "list-hooks"
SOURCE_NUMBER_GROUPS = "number-groups"
SOURCE_NUMBER_GROUP = "number-group"
SOURCE_NUMBER_HANDLER = "number-handler"
#: D4: a SessionStart entry that starts a child holding its stdout and stderr, notes that child in a marker file, writes
#: to both and then outlives its ``timeout``; the child sleeps past the fake's wait for the killed entry's pipes.
HOLDER_NAME = "holder.py"
HOLDER_MARKER_NAME = "holder-child-started.txt"
HOLDER_TIMEOUT_SECONDS = 3.0
#: How much longer than the entry's ``timeout`` and the fake's ``KILL_WAIT_SECONDS`` the child holds the pipes.
HOLDER_MARGIN_SECONDS = 3.0
HOLDER_OUTPUT = "the holder's output"
HOLDER_HEADER = "\n".join(
    [
        "import subprocess",
        "import sys",
        "import time",
        "from pathlib import Path",
        "",
        f"OUTPUT = {HOLDER_OUTPUT!r}",
        f"ISOLATED = {ISOLATED_FLAG!r}",
        f"ENCODING = {TEXT_ENCODING!r}",
    ]
)
HOLDER_BODY = r'''

SLEEPER = "import sys, time; time.sleep(float(sys.argv[1]))"


def main(*, argv):
    """Starts a child that sleeps ``seconds`` holding this process's stdout and stderr, notes it in ``marker``, writes
    ``OUTPUT`` to both, then sleeps as long itself."""
    marker, seconds = argv
    sleeper = [sys.executable, ISOLATED, "-c", SLEEPER, seconds]
    subprocess.Popen(args=sleeper, stdin=subprocess.DEVNULL, stdout=sys.stdout, stderr=sys.stderr)
    Path(marker).write_text(data=seconds, encoding=ENCODING)
    for stream in (sys.stdout, sys.stderr):
        stream.write(OUTPUT)
        stream.flush()
    time.sleep(float(seconds))
    return 0


sys.exit(main(argv=sys.argv[1:]))
'''
HOLDER_SOURCE = HOLDER_HEADER + HOLDER_BODY
#: The SessionStart ``hook_response`` events in entry order, as (``exit_code`` present, its value, ``stdout``,
#: ``stderr``): the recorder's, then the killed holder's, with no exit code and both outputs empty (D4).
HOLDER_RESPONSES = [(True, EXIT_SUCCESS, "", RECORDER_REASON), (False, None, "", "")]

# --- The import and string rules (AC-1.1, AC-1.8) --------------------------------------------------------------------
#: The interpreter's standard-library top-level modules (Python 3.10+; CI runs 3.10).
STDLIB_MODULE_NAMES = "stdlib_module_names"
NETWORK_MODULES = ("socket", "ssl", "http", "urllib", "ftplib", "smtplib", "xmlrpc")
CREDENTIALS_WORD = "credentials"
#: Lines 3 to 6 each load a module outside the standard library: by name, from it, relatively and dynamically.
FOREIGN_SAMPLE = (
    '"""Imports the standard library on line 2 only."""\n'
    "import json\n"
    "import requests\n"
    "from yaml import safe_load\n"
    "from . import sibling\n"
    'LOADED = __import__("attrs")\n'
)
FOREIGN_SAMPLE_LINES = [3, 4, 5, 6]
#: Lines 3 to 6 each load a network module; line 7 names ``credentials`` in a string, the docstring does too.
NETWORK_SAMPLE = (
    '"""Names credentials in its docstring, which the rule leaves alone."""\n'
    "import json\n"
    "import socket\n"
    "from urllib import request\n"
    "import http.client\n"
    'SSL = __import__("ssl")\n'
    'TOKEN = "credentials/github-pat.txt"\n'
)
NETWORK_SAMPLE_LINES = [3, 4, 5, 6]
CREDENTIAL_SAMPLE_LINES = [7]
GUARD_FUNCTION = "_offline_guard"
TEST_PREFIX = "test_"
#: Two tests of the sample run outside the guard: one entirely, one in part.
GUARD_SAMPLE = (
    "def test_guarded():\n"
    '    """Its docstring is left aside."""\n'
    "    with _offline_guard():\n"
    "        assert True\n"
    "def test_unguarded():\n"
    "    assert True\n"
    "def test_partly_guarded():\n"
    "    with _offline_guard():\n"
    "        pass\n"
    "    assert True\n"
    "def helper():\n"
    "    pass\n"
)
GUARD_SAMPLE_UNGUARDED = ["test_unguarded", "test_partly_guarded"]


@dataclass(frozen=True)
class Subjects:
    """The modules loaded by path, in design Testing Strategy's order."""

    fake: ModuleType
    reader: ModuleType
    builder: ModuleType
    hooklib: ModuleType


@dataclass(frozen=True)
class Behaviour:
    """How a recorder entry ends (design Testing Strategy): it sleeps ``sleep_seconds``, then exits 2 for its first
    ``block_first`` runs, counted in a file, and ``exit_code`` after them; ``timeout`` is the entry's ``timeout`` in
    seconds, left out when ``None``."""

    exit_code: int = 0
    block_first: int = 0
    sleep_seconds: float = 0.0
    timeout: Optional[float] = None


DEFAULT_BEHAVIOUR = Behaviour()
#: A Stop or PreToolUse entry that always blocks.
BLOCKING = Behaviour(exit_code=EXIT_BLOCK)


@dataclass(frozen=True)
class ToolCase:
    """AC-1.6: the PreToolUse entry's behaviour, the step's ``result`` (``None``: the step has none), and the
    ``content`` and ``is_error`` of the ``tool_result`` block the call then gets (D3's ``tool`` row)."""

    behaviour: Behaviour
    content: str
    is_error: bool
    result: Optional[str] = TOOL_RESULT


TOOL_CASES = {
    "blocked": ToolCase(behaviour=BLOCKING, content=RECORDER_REASON, is_error=True),
    "allowed": ToolCase(behaviour=DEFAULT_BEHAVIOUR, content=TOOL_RESULT, is_error=False),
    "allowed-without-result": ToolCase(behaviour=DEFAULT_BEHAVIOUR, content=EMPTY_RESULT, is_error=False, result=None),
}


@dataclass(frozen=True)
class Project:
    """The project in ``tmp_path``: its directory (the fake's working directory), the installed client, the leg's
    ``--settings`` file, the recorder's record file, and ``root``, the ``tmp_path`` that holds the recorder and its
    counter files."""

    directory: Path
    client: Path
    settings_file: Path
    record: Path
    root: Path


@dataclass(frozen=True)
class FakeRun:
    """One finished run of the fake: its exit code, and its stdout and stderr decoded as UTF-8."""

    exit_code: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class Refusal:
    """A leg's argument list outside the set (AC-1.1, AC-2.1): the list for ``session_id`` and ``max_turns``, resumed
    or not, with ``removed`` taken out, ``dropped`` taken out with its value, the value after ``replaced``'s flag set
    to its second element, ``added`` appended, then its first ``rotated`` tokens moved to its end (``_refused_list``);
    ``named`` is the argument stderr must name."""

    named: str
    added: tuple[str, ...] = ()
    removed: Optional[str] = None
    dropped: Optional[str] = None
    replaced: Optional[tuple[str, str]] = None
    session_id: str = SESSION_ID
    resume: bool = False
    max_turns: int = MAX_TURNS
    rotated: int = 0


REFUSALS = {
    "bare": Refusal(named="--bare", added=("--bare",)),
    "short-help": Refusal(named="-h", added=("-h",)),
    "help": Refusal(named="--help", added=("--help",)),
    "permission-mode": Refusal(named="--permission-mode", added=("--permission-mode", "default")),
    "skip-permissions": Refusal(named="--dangerously-skip-permissions", added=("--dangerously-skip-permissions",)),
    "missing-verbose": Refusal(named="--verbose", removed="--verbose"),
    "upper-case-session-id": Refusal(named="--session-id", session_id=SESSION_ID.upper()),
    "hex-resume-id": Refusal(named="--resume", session_id=uuid.UUID(hex=SESSION_ID).hex, resume=True),
    "script-option": Refusal(named=SCRIPT_OPTION, added=(SCRIPT_OPTION, f"{SESSION_ID}{SCRIPT_SUFFIX}")),
    "abbreviated-flag": Refusal(named=ABBREVIATED_FLAG, added=(ABBREVIATED_FLAG,)),
    "print-not-first": Refusal(named="-p", rotated=PRINT_TOKENS),
    "zero-max-turns": Refusal(named="--max-turns", max_turns=ZERO_TURNS),
    "negative-max-turns": Refusal(named="--max-turns", max_turns=NEGATIVE_TURNS),
    "word-max-turns": Refusal(named="--max-turns", replaced=("--max-turns", WORD_TURNS)),
    "other-output-format": Refusal(named="--output-format", replaced=("--output-format", OTHER_OUTPUT_FORMAT)),
    "missing-output-format": Refusal(named="--output-format", dropped="--output-format"),
    "missing-session-flag": Refusal(named="--session-id", dropped="--session-id"),
    "both-session-flags": Refusal(named="--resume", added=("--resume", SESSION_ID)),
    "word-session-id": Refusal(named="--session-id", session_id=WORD_SESSION_ID),
    "path-resume-id": Refusal(named="--resume", session_id=PATH_SESSION_ID, resume=True),
}
#: D1, D2: session ids ``write_script`` refuses, so no script lands outside ``scripts/``.
WRITE_REFUSED_IDS = {"upper-case": SESSION_ID.upper(), "path": PATH_SESSION_ID}


@dataclass(frozen=True)
class StepRefusal:
    """A script D3's validation refuses at a step (AC-2.1): its steps, by shape (``_refused_step``), and the zero-based
    index of the step stderr must name."""

    shapes: tuple[str, ...]
    index: int


STEP_REFUSALS = {
    "tool-last": StepRefusal(shapes=(SHAPE_SAY, SHAPE_TOOL), index=1),
    "hang-not-last": StepRefusal(shapes=(SHAPE_FINISH, SHAPE_HANG, SHAPE_FINISH), index=1),
    "api-error-not-last": StepRefusal(shapes=(SHAPE_FINISH, SHAPE_API_ERROR, SHAPE_FINISH), index=1),
    "text-step": StepRefusal(shapes=(SHAPE_SAY, SHAPE_TEXT_STEP, SHAPE_FINISH), index=1),
    "list-action": StepRefusal(shapes=(SHAPE_SAY, SHAPE_LIST_ACTION, SHAPE_FINISH), index=1),
    "number-text": StepRefusal(shapes=(SHAPE_NUMBER_TEXT, SHAPE_FINISH), index=0),
    "list-input": StepRefusal(shapes=(SHAPE_SAY, SHAPE_LIST_INPUT, SHAPE_FINISH), index=1),
    "two-line-event": StepRefusal(shapes=(SHAPE_TWO_LINE_EVENT,), index=0),
    "empty-event": StepRefusal(shapes=(SHAPE_SAY, SHAPE_EMPTY_EVENT), index=1),
    "two-line-question": StepRefusal(shapes=(SHAPE_SAY, SHAPE_TWO_LINE_QUESTION), index=1),
    "surrogate-event": StepRefusal(shapes=(SHAPE_SAY, SHAPE_SURROGATE_EVENT), index=1),
    "surrogate-question": StepRefusal(shapes=(SHAPE_SAY, SHAPE_SURROGATE_QUESTION), index=1),
    "field-outside-the-action": StepRefusal(shapes=(SHAPE_EXTRA_FIELD, SHAPE_FINISH), index=0),
    "missing-field": StepRefusal(shapes=(SHAPE_SAY, SHAPE_MISSING_FIELD, SHAPE_FINISH), index=1),
}


@dataclass(frozen=True)
class ScriptRefusal:
    """A script D2 or D3 refuses as a whole (AC-2.1): its bytes by shape (``_refused_script``), and the member stderr
    must name beside the script's path, if any."""

    shape: str
    member: Optional[str] = None


SCRIPT_REFUSALS = {
    SCRIPT_UNDECODABLE: ScriptRefusal(shape=SCRIPT_UNDECODABLE),
    SCRIPT_NOT_JSON: ScriptRefusal(shape=SCRIPT_NOT_JSON),
    SCRIPT_LIST: ScriptRefusal(shape=SCRIPT_LIST),
    SCRIPT_EMPTY_STEPS: ScriptRefusal(shape=SCRIPT_EMPTY_STEPS, member=STEPS_MEMBER),
    SCRIPT_TEXT_STEPS: ScriptRefusal(shape=SCRIPT_TEXT_STEPS, member=STEPS_MEMBER),
}


@dataclass(frozen=True)
class MemberRefusal:
    """A one-``finish`` script with one more member, which D3 and D7 refuse (AC-2.1): ``value`` under ``name``, or under
    D7's ``stop_hooks`` (the fake's ``KEY_STOP_HOOKS``) when ``name`` is ``None``; stderr must name the member."""

    value: Any
    name: Optional[str] = None


MEMBER_REFUSALS = {
    "unknown-member": MemberRefusal(value=UNKNOWN_MEMBER_VALUE, name=UNKNOWN_MEMBER),
    "text-stop-hooks": MemberRefusal(value=TEXT_STOP_HOOKS),
}


@dataclass(frozen=True)
class MatcherCase:
    """AC-1.3: a PreToolUse group's matcher (``None``: the group has none) and the tools of ``MATCHED_TOOLS`` its entry
    runs for, in call order (D4 "Matching")."""

    matcher: Optional[str]
    tools: tuple[str, ...]


MATCHER_CASES = {
    "no-matcher": MatcherCase(matcher=None, tools=MATCHED_TOOLS),
    "star": MatcherCase(matcher="*", tools=MATCHED_TOOLS),
    "empty": MatcherCase(matcher="", tools=MATCHED_TOOLS),
    "regex": MatcherCase(matcher=REGEX_MATCHER, tools=(TOOL_NAME,)),
    "pipe-list": MatcherCase(matcher=PIPE_LIST_MATCHER, tools=(TOOL_NAME, WRITE_TOOL)),
    "spaced-pipe-list": MatcherCase(matcher=SPACED_PIPE_LIST_MATCHER, tools=(TOOL_NAME, WRITE_TOOL)),
    "spaced-comma-list": MatcherCase(matcher=SPACED_COMMA_LIST_MATCHER, tools=(TOOL_NAME, WRITE_TOOL)),
}


@dataclass(frozen=True)
class MalformedSettings:
    """D4 "Sources": the leg's ``--settings`` source holding one PreToolUse group of one recorder handler, with ``key``
    set to ``value`` on the group when ``on_group`` and on the handler otherwise; its refusal names the source and
    ``key``."""

    key: str
    value: Any
    on_group: bool = False


MALFORMED_SETTINGS = {
    "number-matcher": MalformedSettings(key=SETTINGS_MATCHER, value=NUMBER_VALUE, on_group=True),
    "uncompilable-matcher": MalformedSettings(key=SETTINGS_MATCHER, value=UNCOMPILABLE_MATCHER, on_group=True),
    "number-hooks": MalformedSettings(key=SETTINGS_HOOKS, value=NUMBER_VALUE, on_group=True),
    "http-handler": MalformedSettings(key=HANDLER_TYPE, value=HTTP_HANDLER_TYPE),
    "empty-command": MalformedSettings(key=HANDLER_COMMAND, value=EMPTY_COMMAND),
    "number-command": MalformedSettings(key=HANDLER_COMMAND, value=NUMBER_VALUE),
    "text-args": MalformedSettings(key=HANDLER_ARGS, value=TEXT_ARGS),
    "number-in-args": MalformedSettings(key=HANDLER_ARGS, value=[NUMBER_VALUE]),
    "zero-timeout": MalformedSettings(key=HANDLER_TIMEOUT, value=ZERO_TIMEOUT),
    "boolean-timeout": MalformedSettings(key=HANDLER_TIMEOUT, value=BOOLEAN_TIMEOUT),
}


@dataclass(frozen=True)
class SourceRefusal:
    """D4 "Sources": the leg's ``--settings`` file as ``_refused_source`` writes it for ``shape``, or no file at all,
    and the token stderr must name beside the source, if any."""

    shape: str
    named: Optional[str] = None


SOURCE_REFUSALS = {
    SOURCE_MISSING: SourceRefusal(shape=SOURCE_MISSING),
    SOURCE_UNDECODABLE: SourceRefusal(shape=SOURCE_UNDECODABLE),
    SOURCE_NOT_JSON: SourceRefusal(shape=SOURCE_NOT_JSON),
    SOURCE_LIST: SourceRefusal(shape=SOURCE_LIST),
    SOURCE_LIST_HOOKS: SourceRefusal(shape=SOURCE_LIST_HOOKS, named=SETTINGS_HOOKS),
    SOURCE_NUMBER_GROUPS: SourceRefusal(shape=SOURCE_NUMBER_GROUPS, named=EVENT_PRE_TOOL_USE),
    SOURCE_NUMBER_GROUP: SourceRefusal(shape=SOURCE_NUMBER_GROUP, named=EVENT_PRE_TOOL_USE),
    SOURCE_NUMBER_HANDLER: SourceRefusal(shape=SOURCE_NUMBER_HANDLER, named=SETTINGS_HOOKS),
}


def _relative(*, path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, after an assertion that it exists, loaded by path as the module ``name`` and reused while
    ``sys.modules`` holds an entry whose ``__file__`` resolves to it; it is registered there before it runs, so its
    dataclasses resolve their module, and taken off again when it raises (``test/test_payload_shapes.py``)."""
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"
    loaded = sys.modules.get(name)
    if loaded is not None and _is_loaded_from(module=loaded, path=path):
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {_relative(path=path)}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _offline_guard() -> ContextManager[Any]:
    """A fresh ``offline_guard()`` of ``test/test_client_contract_layout.py``, loaded by path."""
    module = _load_by_path(path=GUARD_PATH, name=GUARD_MODULE, description=GUARD_DESCRIPTION)
    guard = getattr(module, GUARD_NAME, None)
    assert callable(guard), f"{_relative(path=GUARD_PATH)} defines no {GUARD_NAME}"
    return guard()


def _subjects() -> Subjects:
    """The fake, then ``stream_reader.py`` and ``session_builder.py``, then ``hooklib.py``, each loaded by path."""
    fake = _load_by_path(path=FAKE_PATH, name=FAKE_MODULE, description=FAKE_DESCRIPTION)
    reader = _load_by_path(path=READER_PATH, name=READER_MODULE, description=HELPER_DESCRIPTION)
    builder = _load_by_path(path=BUILDER_PATH, name=BUILDER_MODULE, description=HELPER_DESCRIPTION)
    hooklib = _load_by_path(path=HOOKLIB_PATH, name=HOOKLIB_MODULE, description=HOOKLIB_DESCRIPTION)
    return Subjects(fake=fake, reader=reader, builder=builder, hooklib=hooklib)


def _layout() -> ModuleType:
    """L, ``test/test_forge_suite_layout.py``, loaded by path (``test/test_framework_install_ci_job.py``
    ``_layout``)."""
    return _load_by_path(path=LAYOUT_PATH, name=LAYOUT_MODULE, description=LAYOUT_DESCRIPTION)


def _parsed(*, path: Path, description: str) -> ast.Module:
    """The AST of ``path``, after an assertion that the file exists."""
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"
    return ast.parse(source=path.read_text(encoding=SOURCE_ENCODING), filename=str(path))


# --- The project, the client and the run -----------------------------------------------------------------------------


def _recorder_arguments(*, root: Path, label: str, behaviour: Behaviour) -> list[str]:
    """The recorder's arguments after the interpreter: ``-I``, the recorder and the record file in ``root``, ``label``
    and ``behaviour``, its counter file ``<label>.count`` in ``root``."""
    return [
        ISOLATED_FLAG,
        str(root / RECORDER_NAME),
        str(root / RECORD_NAME),
        label,
        str(behaviour.exit_code),
        str(behaviour.block_first),
        str(root / f"{label}{COUNTER_SUFFIX}"),
        str(behaviour.sleep_seconds),
    ]


def _handler(*, fake: ModuleType, root: Path, label: str, behaviour: Behaviour) -> dict[str, Any]:
    """One exec-form handler running the recorder as ``label`` with ``behaviour``."""
    handler: dict[str, Any] = {
        fake.KEY_TYPE: HANDLER_TYPE_COMMAND,
        fake.KEY_COMMAND: sys.executable,
        fake.KEY_ARGS: _recorder_arguments(root=root, label=label, behaviour=behaviour),
    }
    if behaviour.timeout is not None:
        handler[fake.KEY_TIMEOUT] = behaviour.timeout
    return handler


def _shell_handler(*, fake: ModuleType, root: Path, label: str) -> dict[str, Any]:
    """One shell-form handler (no ``args``) running the recorder as ``label``: one command line, each part quoted for
    ``sh``, the interpreter written with forward slashes."""
    parts = [Path(sys.executable).as_posix(), *_recorder_arguments(root=root, label=label, behaviour=DEFAULT_BEHAVIOUR)]
    return {fake.KEY_TYPE: HANDLER_TYPE_COMMAND, fake.KEY_COMMAND: shlex.join(split_command=parts)}


def _holder_handler(*, fake: ModuleType, root: Path, marker: Path) -> dict[str, Any]:
    """One exec-form handler running ``holder.py``, written to ``root``, with ``HOLDER_TIMEOUT_SECONDS`` as its
    ``timeout``: its child holds the pipes past that timeout and the fake's ``KILL_WAIT_SECONDS`` by
    ``HOLDER_MARGIN_SECONDS``, and it notes that child in ``marker``."""
    holder = root / HOLDER_NAME
    holder.write_text(data=HOLDER_SOURCE, encoding=TEXT_ENCODING)
    seconds = HOLDER_TIMEOUT_SECONDS + fake.KILL_WAIT_SECONDS + HOLDER_MARGIN_SECONDS
    return {
        fake.KEY_TYPE: HANDLER_TYPE_COMMAND,
        fake.KEY_COMMAND: sys.executable,
        fake.KEY_ARGS: [ISOLATED_FLAG, str(holder), str(marker), str(seconds)],
        fake.KEY_TIMEOUT: HOLDER_TIMEOUT_SECONDS,
    }


def _blocker_handler(*, fake: ModuleType, root: Path, reason: str) -> dict[str, Any]:
    """One exec-form handler running ``blocker.py``, written to ``root``, which writes ``reason`` to stderr and exits 2;
    it writes no record."""
    blocker = root / BLOCKER_NAME
    blocker.write_text(data=BLOCKER_SOURCE, encoding=TEXT_ENCODING)
    return {
        fake.KEY_TYPE: HANDLER_TYPE_COMMAND,
        fake.KEY_COMMAND: sys.executable,
        fake.KEY_ARGS: [ISOLATED_FLAG, str(blocker), reason],
    }


def _not_a_program(*, root: Path) -> Path:
    """A file of text in ``root``, executable and named ``.exe``, which ``shutil.which`` resolves and no process can
    start (D4)."""
    path = root / NOT_A_PROGRAM_NAME
    path.write_text(data=NOT_A_PROGRAM_TEXT, encoding=TEXT_ENCODING)
    path.chmod(mode=PROGRAM_MODE)
    return path


def _group(*, fake: ModuleType, event: str, handler: Mapping[str, Any]) -> dict[str, Any]:
    """The event's one group holding ``handler``; PreToolUse's carries ``TOOL_MATCHER``."""
    group: dict[str, Any] = {fake.KEY_HOOKS: [dict(handler)]}
    if event == EVENT_PRE_TOOL_USE:
        group[fake.KEY_MATCHER] = TOOL_MATCHER
    return group


def _registration(*, fake: ModuleType, root: Path, behaviours: Mapping[str, Behaviour]) -> dict[str, Any]:
    """The project's ``.claude/settings.json``: the recorder for each of ``RECORDED_EVENTS``, labelled with the
    event."""
    hooks: dict[str, Any] = {}
    for event in RECORDED_EVENTS:
        behaviour = behaviours.get(event, DEFAULT_BEHAVIOUR)
        handler = _handler(fake=fake, root=root, label=event, behaviour=behaviour)
        hooks[event] = [_group(fake=fake, event=event, handler=handler)]
    return {fake.KEY_HOOKS: hooks}


def _installed(*, fake: ModuleType, directory: Path) -> Path:
    """The client ``install(directory=...)`` gives, after an assertion that it is a copy of the fake in ``directory``
    (D2)."""
    client = Path(fake.install(directory=directory))
    expected = directory / FAKE_PATH.name
    is_copy = client.resolve() == expected.resolve() and client.is_file()
    assert is_copy and client.read_bytes() == FAKE_PATH.read_bytes(), (
        f"install(directory={directory}) gave {client}, not a copy of {FAKE_NAME} at {expected} (D2)"
    )
    return client


def _project(*, fake: ModuleType, root: Path, behaviours: Optional[Mapping[str, Behaviour]] = None) -> Project:
    """A project in ``root`` whose ``.claude/settings.json`` registers the recorder for every event of
    ``RECORDED_EVENTS``, an empty leg ``--settings`` file, and the client installed beside the project."""
    directory = root / PROJECT_DIRECTORY
    (directory / CLAUDE_DIRECTORY).mkdir(parents=True)
    (root / RECORDER_NAME).write_text(data=RECORDER_SOURCE, encoding=TEXT_ENCODING)
    registration = _registration(fake=fake, root=root, behaviours=behaviours or {})
    settings_path = directory / CLAUDE_DIRECTORY / SETTINGS_NAME
    settings_path.write_text(data=json.dumps(obj=registration, indent=2), encoding=TEXT_ENCODING)
    settings_file = root / LEG_SETTINGS_NAME
    settings_file.write_text(data=json.dumps(obj={fake.KEY_HOOKS: {}}), encoding=TEXT_ENCODING)
    client = _installed(fake=fake, directory=root / CLIENT_DIRECTORY)
    return Project(
        directory=directory, client=client, settings_file=settings_file, record=root / RECORD_NAME, root=root
    )


def _add_group(*, fake: ModuleType, project: Project, event: str, group: Mapping[str, Any]) -> None:
    """Appends ``group`` to the project's ``.claude/settings.json`` groups of ``event``."""
    path = project.directory / CLAUDE_DIRECTORY / SETTINGS_NAME
    registration = json.loads(s=path.read_text(encoding=TEXT_ENCODING))
    registration[fake.KEY_HOOKS].setdefault(event, []).append(dict(group))
    path.write_text(data=json.dumps(obj=registration, indent=2), encoding=TEXT_ENCODING)


def _settings_text(*, fake: ModuleType, hooks: Mapping[str, Any]) -> str:
    """A ``--settings`` source registering ``hooks``, as JSON text."""
    return json.dumps(obj={fake.KEY_HOOKS: dict(hooks)})


def _script_path(*, client: Path, session_id: str) -> Path:
    """D2: ``scripts/<session id>.json`` beside the client."""
    return client.resolve().parent / SCRIPTS_DIRECTORY / f"{session_id}{SCRIPT_SUFFIX}"


def _write_script(*, fake: ModuleType, client: Path, session_id: str, script: Mapping[str, Any]) -> Path:
    """The path ``write_script`` gives, after an assertion that it is ``scripts/<session_id>.json`` beside ``client``
    and holds ``script`` (D2)."""
    written = Path(fake.write_script(client=client, session_id=session_id, script=script))
    expected = _script_path(client=client, session_id=session_id)
    holds = written.resolve() == expected and expected.is_file()
    assert holds and json.loads(s=expected.read_text(encoding=TEXT_ENCODING)) == script, (
        f"write_script(session_id={session_id}) gave {written}, not {expected} holding {script!r} (D2)"
    )
    return expected


def _step(*, fake: ModuleType, action: str, text: str) -> dict[str, Any]:
    return {fake.KEY_ACTION: action, fake.KEY_TEXT: text}


def _finish_script(*, fake: ModuleType) -> dict[str, Any]:
    """A script of one ``finish`` step."""
    return {fake.KEY_STEPS: [_step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT)]}


def _tool_step(
    *, fake: ModuleType, name: str, tool_input: Mapping[str, Any], result: Optional[str] = None
) -> dict[str, Any]:
    """A ``tool`` step calling ``name`` with ``tool_input``, and ``result`` when it is given."""
    step: dict[str, Any] = {fake.KEY_ACTION: fake.ACTION_TOOL, fake.KEY_NAME: name, fake.KEY_INPUT: dict(tool_input)}
    if result is not None:
        step[fake.KEY_RESULT] = result
    return step


def _scripted_step(*, fake: ModuleType, shape: str) -> dict[str, Any]:
    """The step a script's shape names: a ``say`` of ``SAY_TEXT``, the ``tool`` call, an ``api_error`` of
    ``EXAMPLE_ERROR``, a ``hang`` or a ``finish`` of ``FINISH_TEXT``."""
    if shape == SHAPE_SAY:
        return _step(fake=fake, action=fake.ACTION_SAY, text=SAY_TEXT)
    if shape == SHAPE_TOOL:
        return _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=TOOL_RESULT)
    if shape == SHAPE_API_ERROR:
        return _api_error_step(fake=fake, category=EXAMPLE_ERROR)
    if shape == SHAPE_HANG:
        return {fake.KEY_ACTION: fake.ACTION_HANG}
    return _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT)


def _refused_step(*, fake: ModuleType, shape: str) -> Any:
    """A step of a refused script (AC-2.1): one D3 refuses for its form (text, not an object; a ``say`` whose action is
    a list) or its fields (a ``say`` whose text is a number or which holds a ``name`` or no ``text``, a ``tool`` whose
    input is a list, a two-line, empty or unencodable ``park`` event, a two-line or unencodable ``ask`` question), or a
    well-formed one of ``_scripted_step``."""
    if shape == SHAPE_TEXT_STEP:
        return SAY_TEXT
    if shape == SHAPE_LIST_ACTION:
        return {fake.KEY_ACTION: [fake.ACTION_SAY], fake.KEY_TEXT: SAY_TEXT}
    if shape in REFUSED_EVENTS:
        return _park_step(fake=fake, event=REFUSED_EVENTS[shape])
    if shape in REFUSED_QUESTIONS:
        return {fake.KEY_ACTION: fake.ACTION_ASK, fake.KEY_QUESTION: REFUSED_QUESTIONS[shape], fake.KEY_TEXT: ASK_TEXT}
    if shape == SHAPE_NUMBER_TEXT:
        return {fake.KEY_ACTION: fake.ACTION_SAY, fake.KEY_TEXT: NUMBER_VALUE}
    if shape == SHAPE_LIST_INPUT:
        return {fake.KEY_ACTION: fake.ACTION_TOOL, fake.KEY_NAME: TOOL_NAME, fake.KEY_INPUT: list(TOOL_INPUT.values())}
    if shape == SHAPE_EXTRA_FIELD:
        return {**_step(fake=fake, action=fake.ACTION_SAY, text=SAY_TEXT), fake.KEY_NAME: TOOL_NAME}
    if shape == SHAPE_MISSING_FIELD:
        return {fake.KEY_ACTION: fake.ACTION_SAY}
    return _scripted_step(fake=fake, shape=shape)


def _refused_script(*, fake: ModuleType, shape: str) -> bytes:
    """The bytes of a script refused as a whole (AC-2.1, D2, D3): no UTF-8, no JSON, a JSON list holding one ``finish``
    step, or an object whose ``steps`` is an empty list or text."""
    if shape == SCRIPT_UNDECODABLE:
        return UNDECODABLE_BYTES
    if shape == SCRIPT_NOT_JSON:
        return NOT_JSON_TEXT.encode(encoding=TEXT_ENCODING)
    documents: dict[str, Any] = {
        SCRIPT_LIST: [_scripted_step(fake=fake, shape=SHAPE_FINISH)],
        SCRIPT_EMPTY_STEPS: {fake.KEY_STEPS: []},
        SCRIPT_TEXT_STEPS: {fake.KEY_STEPS: FINISH_TEXT},
    }
    return json.dumps(obj=documents[shape]).encode(encoding=TEXT_ENCODING)


def _refused_source(*, fake: ModuleType, shape: str) -> Optional[bytes]:
    """The bytes of a ``--settings`` file refused as a whole (D4 "Sources"), ``None`` for no file: no UTF-8, no JSON, a
    JSON list, or an object whose ``hooks`` is a list, whose PreToolUse holds a number for its groups, a number as its
    group, or a group whose handlers hold a number."""
    if shape == SOURCE_MISSING:
        return None
    if shape == SOURCE_UNDECODABLE:
        return UNDECODABLE_BYTES
    if shape == SOURCE_NOT_JSON:
        return NOT_JSON_TEXT.encode(encoding=TEXT_ENCODING)
    number_handler_group = {fake.KEY_MATCHER: TOOL_MATCHER, fake.KEY_HOOKS: [NUMBER_VALUE]}
    documents: dict[str, Any] = {
        SOURCE_LIST: [],
        SOURCE_LIST_HOOKS: {fake.KEY_HOOKS: []},
        SOURCE_NUMBER_GROUPS: {fake.KEY_HOOKS: {EVENT_PRE_TOOL_USE: NUMBER_VALUE}},
        SOURCE_NUMBER_GROUP: {fake.KEY_HOOKS: {EVENT_PRE_TOOL_USE: [NUMBER_VALUE]}},
        SOURCE_NUMBER_HANDLER: {fake.KEY_HOOKS: {EVENT_PRE_TOOL_USE: [number_handler_group]}},
    }
    return json.dumps(obj=documents[shape]).encode(encoding=TEXT_ENCODING)


def _matched_call(*, fake: ModuleType, tool: str) -> dict[str, Any]:
    """A ``tool`` step calling ``tool`` with ``TOOL_RESULT`` as its result: ``Bash`` with ``TOOL_INPUT``, any other tool
    with ``MATCHED_FILE`` as its ``file_path``."""
    tool_input = TOOL_INPUT if tool == TOOL_NAME else {WRITE_FILE_PATH: MATCHED_FILE}
    return _tool_step(fake=fake, name=tool, tool_input=tool_input, result=TOOL_RESULT)


def _leg_argv(
    *,
    builder: ModuleType,
    project: Project,
    session_id: str,
    resume: bool,
    include_hook_events: bool = True,
    max_turns: int = MAX_TURNS,
) -> list[str]:
    """A keeper leg's argument list, ``session_builder.arguments`` without its program, for the project's
    ``--settings`` file, with hook events unless ``include_hook_events`` is false."""
    plan = builder.SessionPlan(
        name=PLAN_NAME, prompt=PROMPT, max_turns=max_turns, resume=resume, include_hook_events=include_hook_events
    )
    argv = builder.arguments(plan=plan, session_id=session_id, settings_file=project.settings_file)
    assert argv[0] == builder.CLAUDE, f"session_builder.arguments starts {argv[0]!r}, not the program {builder.CLAUDE}"
    return list(argv[1:])


def _without_option(*, argv: Sequence[str], flag: str) -> list[str]:
    """``argv`` with ``flag`` and its value taken out, after an assertion that it holds ``flag``."""
    tokens = list(argv)
    assert flag in tokens, f"the leg's list holds no {flag}: {tokens}"
    position = tokens.index(flag)
    return tokens[:position] + tokens[position + FLAG_AND_VALUE :]


def _without_turn_limit(*, builder: ModuleType, argv: Sequence[str]) -> list[str]:
    """``argv`` with ``--max-turns`` and its value taken out, so the session has no turn limit (D1)."""
    return _without_option(argv=argv, flag=builder.MAX_TURNS_FLAG)


def _refused_list(*, refusal: Refusal, argv: Sequence[str]) -> list[str]:
    """The leg's list ``argv`` as ``refusal`` changes it: ``removed`` taken out, ``dropped`` taken out with its value,
    the value after ``replaced``'s flag set, ``added`` appended, then the first ``rotated`` tokens moved to its end."""
    tokens = list(argv)
    if refusal.removed is not None:
        assert refusal.removed in tokens, f"the leg's list holds no {refusal.removed}: {tokens}"
        tokens = [token for token in tokens if token != refusal.removed]
    if refusal.dropped is not None:
        tokens = _without_option(argv=tokens, flag=refusal.dropped)
    if refusal.replaced is not None:
        flag, value = refusal.replaced
        assert flag in tokens, f"the leg's list holds no {flag}: {tokens}"
        tokens[tokens.index(flag) + 1] = value
    tokens += list(refusal.added)
    return tokens[refusal.rotated :] + tokens[: refusal.rotated]


def _with_settings_value(*, builder: ModuleType, argv: Sequence[str], value: str) -> list[str]:
    """``argv`` with ``value`` as the ``--settings`` value."""
    tokens = list(argv)
    assert builder.SETTINGS_FLAG in tokens, f"the leg's list holds no {builder.SETTINGS_FLAG}: {tokens}"
    tokens[tokens.index(builder.SETTINGS_FLAG) + 1] = value
    return tokens


def _environment_outside(*, root: Path) -> dict[str, str]:
    """A copy of this process's environment whose ``CLAUDE_PROJECT_DIR`` names a directory beside the project; it is
    given to the fake's process only."""
    environment = dict(os.environ)
    environment[PROJECT_DIR_VARIABLE] = str(root / OUTSIDE_PROJECT)
    return environment


def _decoded(*, data: Optional[bytes]) -> str:
    return "" if data is None else data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)


def _run_fake(*, project: Project, argv: Sequence[str], environment: Optional[Mapping[str, str]] = None) -> FakeRun:
    """The client run as ``[sys.executable, "-I", client, *argv]`` in the project, stdin empty, output captured,
    within ``FAKE_TIMEOUT_SECONDS``, with ``environment`` as its environment when it is given; a run that outlives the
    bound fails the test with its output."""
    command = [sys.executable, ISOLATED_FLAG, str(project.client), *argv]
    try:
        completed = subprocess.run(
            args=command,
            cwd=project.directory,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=FAKE_TIMEOUT_SECONDS,
            check=False,
            env=None if environment is None else dict(environment),
        )
    except subprocess.TimeoutExpired as exc:
        pytest.fail(
            reason=(
                f"the fake outlived {FAKE_TIMEOUT_SECONDS} s: {command!r}; stdout {_decoded(data=exc.stdout)!r}, "
                f"stderr {_decoded(data=exc.stderr)!r}"
            )
        )
    return FakeRun(
        exit_code=completed.returncode,
        stdout=_decoded(data=completed.stdout),
        stderr=_decoded(data=completed.stderr),
    )


def _token_naming(*, token: str) -> re.Pattern[str]:
    """``token`` as a word of its own: no letter, digit, ``_`` or ``-`` on either side, so ``-h`` is not found in
    ``--help`` or ``--include-hook-events``."""
    return re.compile(pattern=rf"(?<![\w-]){re.escape(pattern=token)}(?![\w-])")


def _path_naming(*, path: Path) -> re.Pattern[str]:
    """``path`` as the platform writes it or with forward slashes."""
    spellings = sorted({str(path), path.as_posix()})
    return re.compile(pattern="|".join(re.escape(pattern=spelling) for spelling in spellings))


def _step_naming(*, index: int) -> re.Pattern[str]:
    """A word for the step, then ``index`` as a number of its own (``STEP_PATTERN``), in any case."""
    return re.compile(pattern=STEP_PATTERN.format(index=index), flags=re.IGNORECASE)


def _refusal_problems(*, run: FakeRun, project: Project, naming: re.Pattern[str], subject: str) -> list[str]:
    """A refusal (D1 to D3): exit 2, stderr naming ``subject`` (``naming``), and no hook run, so no record."""
    problems = []
    if run.exit_code != EXIT_USAGE:
        problems.append(f"exit code {run.exit_code}, not {EXIT_USAGE}")
    if naming.search(string=run.stderr) is None:
        problems.append(f"stderr does not name {subject}")
    if project.record.exists():
        records = project.record.read_text(encoding=TEXT_ENCODING)
        problems.append(f"a hook ran before the refusal: {records!r}")
    return problems


def _shown(*, problems: Sequence[str], run: FakeRun) -> str:
    return "\n".join(problems) + f"\nstdout: {run.stdout!r}\nstderr: {run.stderr!r}"


# --- The records ------------------------------------------------------------------------------------------------------


def _records(*, project: Project) -> list[dict[str, Any]]:
    """The recorder's records, in the order the entries ran; none when no entry ran."""
    if not project.record.is_file():
        return []
    lines = project.record.read_text(encoding=TEXT_ENCODING).splitlines()
    return [json.loads(s=line) for line in lines if line.strip()]


def _labelled(*, records: Sequence[Mapping[str, Any]], label: str) -> list[Mapping[str, Any]]:
    return [record for record in records if record.get(RECORD_LABEL) == label]


def _payload(*, record: Mapping[str, Any]) -> Mapping[str, Any]:
    """The record's payload when it is a JSON object, else an empty one."""
    payload = record.get(RECORD_PAYLOAD)
    return payload if isinstance(payload, dict) else {}


def _payloads(*, records: Sequence[Mapping[str, Any]], label: str) -> list[Mapping[str, Any]]:
    return [_payload(record=record) for record in _labelled(records=records, label=label)]


def _count_problems(*, records: Sequence[Mapping[str, Any]], expected: Mapping[str, int]) -> list[str]:
    """The entries of each label ran as many times as ``expected`` says."""
    found = {label: len(_labelled(records=records, label=label)) for label in expected}
    return [] if found == dict(expected) else [f"the entries ran {found} times by label, not {dict(expected)}"]


def _names_path(*, value: Any, expected: Path) -> bool:
    """``value`` is an absolute path that resolves to ``expected``."""
    return isinstance(value, str) and Path(value).is_absolute() and Path(value).resolve() == expected.resolve()


def _transcript_path(*, project: Project) -> Path:
    """D2: ``transcripts/<S>.jsonl`` beside the client."""
    return project.client.resolve().parent / TRANSCRIPTS_DIRECTORY / f"{SESSION_ID}{TRANSCRIPT_SUFFIX}"


# --- The stream -------------------------------------------------------------------------------------------------------


def _events(*, run: FakeRun) -> tuple[list[dict[str, Any]], list[str]]:
    """The JSON objects of the run's stdout, one per line, and a problem for each line that is none and for a stream
    with no event."""
    events: list[dict[str, Any]] = []
    problems: list[str] = []
    for number, line in enumerate(iterable=run.stdout.splitlines(), start=1):
        try:
            value = json.loads(s=line)
        except ValueError:
            problems.append(f"stdout line {number} is not JSON: {line!r}")
            continue
        if not isinstance(value, dict):
            problems.append(f"stdout line {number} is not a JSON object: {line!r}")
            continue
        events.append(value)
    if not events:
        problems.append("stdout holds no event")
    return events, problems


def _kind(*, event: Mapping[str, Any]) -> str:
    """``system/<subtype>`` for a ``system`` event, else the event's ``type``."""
    kind = str(event.get(STREAM_TYPE))
    return f"{kind}{KIND_SEPARATOR}{event.get(STREAM_SUBTYPE)}" if kind == TYPE_SYSTEM else kind


def _blocks(*, event: Mapping[str, Any]) -> list[Any]:
    """The event's ``message.content`` list; empty when it has none."""
    message = event.get(STREAM_MESSAGE)
    content = message.get(MESSAGE_CONTENT) if isinstance(message, dict) else None
    return content if isinstance(content, list) else []


def _only_block(*, event: Mapping[str, Any]) -> Mapping[str, Any]:
    """The event's one content block, or an empty one when it holds not exactly one object."""
    blocks = _blocks(event=event)
    return blocks[0] if len(blocks) == 1 and isinstance(blocks[0], dict) else {}


def _missing(*, mapping: Any, keys: Sequence[str]) -> list[str]:
    if not isinstance(mapping, dict):
        return list(keys)
    return [key for key in keys if key not in mapping]


def _message_problems(*, position: int, kind: str, event: Mapping[str, Any]) -> list[str]:
    """D6's ``message`` of an ``assistant`` or ``user`` event: one content block; an assistant message holds
    ``MESSAGE_KEYS``, and a user message's block is a ``tool_result`` holding ``TOOL_RESULT_KEYS``."""
    if kind not in (TYPE_ASSISTANT, TYPE_USER):
        return []
    problems = []
    count = len(_blocks(event=event))
    if count != 1:
        problems.append(f"event {position} ({kind}) holds {count} content blocks, not one")
    if kind == TYPE_ASSISTANT:
        missing = _missing(mapping=event.get(STREAM_MESSAGE), keys=MESSAGE_KEYS)
        if missing:
            problems.append(f"event {position} ({kind}): its message lacks {missing}")
        return problems
    block = _only_block(event=event)
    if _missing(mapping=block, keys=TOOL_RESULT_KEYS) or block.get(BLOCK_TYPE) != BLOCK_KIND_TOOL_RESULT:
        problems.append(f"event {position} ({kind}): its block {block!r} is no tool_result holding {TOOL_RESULT_KEYS}")
    return problems


def _shape_problems(*, events: Sequence[Mapping[str, Any]]) -> list[str]:
    """Each event is of a kind D6 names and holds the keys D6 lists for it."""
    problems = []
    for position, event in enumerate(iterable=events):
        kind = _kind(event=event)
        keys = KEYS_BY_KIND.get(kind)
        if keys is None:
            problems.append(f"event {position} is of the kind {kind!r}, which D6 does not name")
            continue
        missing = _missing(mapping=event, keys=COMMON_KEYS + keys)
        if missing:
            problems.append(f"event {position} ({kind}) lacks {missing}")
        if kind == TYPE_RESULT and RESULT_RESULT not in event and RESULT_ERRORS not in event:
            problems.append(f"event {position} ({kind}) holds neither `{RESULT_RESULT}` nor `{RESULT_ERRORS}`")
        problems += _message_problems(position=position, kind=kind, event=event)
    return problems


def _identity_problems(*, events: Sequence[Mapping[str, Any]]) -> list[str]:
    """Every event carries S as its ``session_id`` and a ``uuid`` no other event carries (D6)."""
    foreign = [position for position, event in enumerate(iterable=events) if event.get(STREAM_SESSION_ID) != SESSION_ID]
    uuids = [json.dumps(obj=event.get(STREAM_UUID)) for event in events]
    problems = []
    if foreign:
        problems.append(f"the events at {foreign} do not carry {SESSION_ID} as their session_id")
    if len(set(uuids)) != len(uuids):
        problems.append(f"two events share a uuid: {uuids}")
    return problems


def _pairing_problems(*, events: Sequence[Mapping[str, Any]]) -> list[str]:
    """Every ``hook_response`` follows a ``hook_started`` of its ``hook_id`` (D4)."""
    started: list[Any] = []
    problems = []
    for position, event in enumerate(iterable=events):
        kind = _kind(event=event)
        if kind == KIND_HOOK_STARTED:
            started.append(event.get(STREAM_HOOK_ID))
        elif kind == KIND_HOOK_RESPONSE and event.get(STREAM_HOOK_ID) not in started:
            problems.append(f"event {position}: a hook_response whose hook_id no earlier hook_started carries")
    return problems


def _hook_events(*, events: Sequence[Mapping[str, Any]], kind: str, hook_event: str) -> list[Mapping[str, Any]]:
    return [event for event in events if _kind(event=event) == kind and event.get(STREAM_HOOK_EVENT) == hook_event]


def _init_position(*, events: Sequence[Mapping[str, Any]]) -> Optional[int]:
    """The position of the first ``system/init``; ``None`` when there is none."""
    return next((position for position, event in enumerate(iterable=events) if _kind(event=event) == KIND_INIT), None)


def _before_init_problems(*, events: Sequence[Mapping[str, Any]], records: Sequence[Mapping[str, Any]]) -> list[str]:
    """The stream holds one ``system/init``; each SessionStart entry that ran has its ``hook_started`` and
    ``hook_response`` before it, and no other event comes before it (D6 item 1)."""
    inits = [event for event in events if _kind(event=event) == KIND_INIT]
    position = _init_position(events=events)
    if len(inits) != 1 or position is None:
        return [f"the stream holds {len(inits)} system/init events, not one"]
    before = events[:position]
    stray = [
        _kind(event=event)
        for event in before
        if _kind(event=event) not in HOOK_KINDS or event.get(STREAM_HOOK_EVENT) != EVENT_SESSION_START
    ]
    problems = [f"before system/init the stream holds {stray}, not SessionStart's hook events only"] if stray else []
    ran = len(_labelled(records=records, label=EVENT_SESSION_START))
    for kind in HOOK_KINDS:
        found = (
            len(_hook_events(events=before, kind=kind, hook_event=EVENT_SESSION_START)),
            len(_hook_events(events=events, kind=kind, hook_event=EVENT_SESSION_START)),
        )
        if found != (ran, ran):
            problems.append(f"SessionStart's {kind}: {found[0]} before system/init, {found[1]} in all, not {ran}")
    return problems


def _flagged_hook_problems(
    *, events: Sequence[Mapping[str, Any]], records: Sequence[Mapping[str, Any]], flagged: bool
) -> list[str]:
    """With ``--include-hook-events`` each PreToolUse, Stop and StopFailure entry that ran has one ``hook_started`` and
    one ``hook_response``; without it there is none. No hook event names an event outside ``RECORDED_EVENTS``."""
    problems = []
    for event_name in FLAGGED_EVENTS:
        ran = len(_labelled(records=records, label=event_name)) if flagged else 0
        for kind in HOOK_KINDS:
            found = len(_hook_events(events=events, kind=kind, hook_event=event_name))
            if found != ran:
                problems.append(f"{found} {kind} events of {event_name}, not {ran} (hook events flag {flagged})")
    unknown = [
        event.get(STREAM_HOOK_EVENT)
        for event in events
        if _kind(event=event) in HOOK_KINDS and event.get(STREAM_HOOK_EVENT) not in RECORDED_EVENTS
    ]
    if unknown:
        problems.append(f"hook events of events no entry is registered for: {unknown}")
    return problems


def _signature(*, event: Mapping[str, Any]) -> tuple[Any, ...]:
    """What the event says: an assistant text or ``tool_use`` block, a user ``tool_result`` block, a result."""
    kind = _kind(event=event)
    block = _only_block(event=event)
    if kind == TYPE_ASSISTANT and block.get(BLOCK_TYPE) == BLOCK_KIND_TOOL_USE:
        return (kind, BLOCK_KIND_TOOL_USE, block.get(BLOCK_NAME), block.get(BLOCK_INPUT))
    if kind == TYPE_ASSISTANT:
        return (kind, block.get(BLOCK_TYPE), block.get(BLOCK_TEXT))
    if kind == TYPE_USER:
        return (kind, block.get(BLOCK_TYPE), block.get(BLOCK_CONTENT), block.get(BLOCK_IS_ERROR))
    if kind == TYPE_RESULT:
        return (kind, event.get(STREAM_SUBTYPE), event.get(RESULT_RESULT))
    return (kind,)


def _step_signatures(*, events: Sequence[Mapping[str, Any]]) -> list[tuple[Any, ...]]:
    """The signatures of the events after the first ``system/init``, hook events left out."""
    position = _init_position(events=events)
    after = events if position is None else events[position + 1 :]
    return [_signature(event=event) for event in after if _kind(event=event) not in HOOK_KINDS]


def _assistant_texts(*, events: Sequence[Mapping[str, Any]]) -> list[Any]:
    """The text of each assistant text event, in order."""
    return [
        _only_block(event=event).get(BLOCK_TEXT)
        for event in events
        if _kind(event=event) == TYPE_ASSISTANT and _only_block(event=event).get(BLOCK_TYPE) == BLOCK_KIND_TEXT
    ]


def _assistant_count(*, events: Sequence[Mapping[str, Any]]) -> int:
    return len([event for event in events if _kind(event=event) == TYPE_ASSISTANT])


def _tool_use_ids(*, events: Sequence[Mapping[str, Any]]) -> list[Any]:
    """The ``id`` of each assistant ``tool_use`` block, in order."""
    return [
        _only_block(event=event).get(BLOCK_ID)
        for event in events
        if _kind(event=event) == TYPE_ASSISTANT and _only_block(event=event).get(BLOCK_TYPE) == BLOCK_KIND_TOOL_USE
    ]


def _tool_results(*, events: Sequence[Mapping[str, Any]]) -> list[tuple[Any, Any, Any]]:
    """The ``tool_use_id``, ``content`` and ``is_error`` of each user event's block, in order."""
    return [
        (block.get(BLOCK_TOOL_USE_ID), block.get(BLOCK_CONTENT), block.get(BLOCK_IS_ERROR))
        for block in (_only_block(event=event) for event in events if _kind(event=event) == TYPE_USER)
    ]


def _result_of(*, events: Sequence[Mapping[str, Any]]) -> Optional[Mapping[str, Any]]:
    """The last event when it is a ``result``, else ``None``."""
    return events[-1] if events and _kind(event=events[-1]) == TYPE_RESULT else None


def _end_problems(
    *, run: FakeRun, events: Sequence[Mapping[str, Any]], exit_code: int, subtype: str, is_error: bool
) -> list[str]:
    """The run exits ``exit_code`` and its last event is a ``result`` of ``subtype`` and ``is_error`` (D3 step 4)."""
    problems = [] if run.exit_code == exit_code else [f"exit code {run.exit_code}, not {exit_code}"]
    result = _result_of(events=events)
    if result is None:
        return problems + ["the last event is not a `result`"]
    found = (result.get(STREAM_SUBTYPE), result.get(RESULT_IS_ERROR))
    if found[0] != subtype or found[1] is not is_error:
        problems.append(f"the result's subtype and is_error are {found}, not {(subtype, is_error)}")
    return problems


def _max_turns_end_problems(*, run: FakeRun, events: Sequence[Mapping[str, Any]]) -> list[str]:
    """D3 step 4, the max-turns end under ``--max-turns 1``: ``TURN_LIMIT`` assistant events, then exit 1 and a last
    ``error_max_turns`` result with ``is_error`` true whose ``errors`` name the limit (AC-1.7)."""
    problems = _end_problems(
        run=run, events=events, exit_code=EXIT_ERROR, subtype=SUBTYPE_ERROR_MAX_TURNS, is_error=True
    )
    assistants = _assistant_count(events=events)
    if assistants != TURN_LIMIT:
        problems.append(f"the stream holds {assistants} assistant events, not {TURN_LIMIT}")
    result = _result_of(events=events)
    errors = [] if result is None else result.get(RESULT_ERRORS)
    named = isinstance(errors, list) and any(
        isinstance(text, str) and LIMIT_NAMING.search(string=text) for text in errors
    )
    if not named:
        problems.append(f"the result's errors {errors!r} do not name the limit {TURN_LIMIT}")
    return problems


def _success_problems(*, run: FakeRun, events: Sequence[Mapping[str, Any]], text: Optional[str] = None) -> list[str]:
    """The success end (D3 step 4, AC-2.2): exit 0 and a last ``success`` result, ``is_error`` false and ``text`` as its
    ``result`` when ``text`` is given."""
    problems = _end_problems(run=run, events=events, exit_code=EXIT_SUCCESS, subtype=SUBTYPE_SUCCESS, is_error=False)
    result = _result_of(events=events)
    if text is not None and result is not None and result.get(RESULT_RESULT) != text:
        problems.append(f"the result's text is {result.get(RESULT_RESULT)!r}, not {text!r}")
    return problems


# --- The payloads (AC-1.3, AC-1.4) ------------------------------------------------------------------------------------


def _placement_problems(*, records: Sequence[Mapping[str, Any]], project: Project) -> list[str]:
    """Each entry's stdin was a JSON object of its event, and the project was its working directory and its
    ``CLAUDE_PROJECT_DIR`` (D4)."""
    problems = []
    for record in records:
        label = record.get(RECORD_LABEL)
        payload = record.get(RECORD_PAYLOAD)
        if not isinstance(payload, dict) or payload.get(PAYLOAD_HOOK_EVENT_NAME) != label:
            problems.append(f"{label}: its stdin held {payload!r}, not a JSON object of its event")
        if not _names_path(value=record.get(RECORD_CWD), expected=project.directory):
            problems.append(f"{label}: it ran in {record.get(RECORD_CWD)!r}, not the project {project.directory}")
        if not _names_path(value=record.get(RECORD_PROJECT_DIR), expected=project.directory):
            problems.append(f"{label}: its CLAUDE_PROJECT_DIR was {record.get(RECORD_PROJECT_DIR)!r}, not the project")
    return problems


def _common_payload_problems(*, records: Sequence[Mapping[str, Any]], project: Project) -> list[str]:
    """D5: each payload holds S, D2's transcript path, the project as ``cwd`` and its event's name."""
    transcript = _transcript_path(project=project)
    problems = []
    for record in records:
        label = record.get(RECORD_LABEL)
        payload = _payload(record=record)
        if payload.get(PAYLOAD_SESSION_ID) != SESSION_ID:
            problems.append(f"{label}: session_id {payload.get(PAYLOAD_SESSION_ID)!r}, not {SESSION_ID}")
        if not _names_path(value=payload.get(PAYLOAD_TRANSCRIPT_PATH), expected=transcript):
            problems.append(f"{label}: transcript_path {payload.get(PAYLOAD_TRANSCRIPT_PATH)!r}, not {transcript}")
        if not _names_path(value=payload.get(PAYLOAD_CWD), expected=project.directory):
            problems.append(f"{label}: cwd {payload.get(PAYLOAD_CWD)!r}, not {project.directory}")
        if payload.get(PAYLOAD_HOOK_EVENT_NAME) != label:
            problems.append(f"{label}: hook_event_name {payload.get(PAYLOAD_HOOK_EVENT_NAME)!r}, not {label}")
    return problems


def _session_start_problems(*, records: Sequence[Mapping[str, Any]], resume: bool) -> list[str]:
    """D5: SessionStart's ``source`` is ``resume`` under ``--resume`` and ``startup`` under ``--session-id``."""
    sources = [payload.get(PAYLOAD_SOURCE) for payload in _payloads(records=records, label=EVENT_SESSION_START)]
    expected = [SOURCE_RESUME if resume else SOURCE_STARTUP]
    return [] if sources == expected else [f"SessionStart's source is {sources}, not {expected}"]


def _pre_tool_use_problems(*, records: Sequence[Mapping[str, Any]], events: Sequence[Mapping[str, Any]]) -> list[str]:
    """D5: PreToolUse's ``tool_name`` and ``tool_input`` are the step's, its ``tool_use_id`` the stream's block id."""
    found = [
        (payload.get(PAYLOAD_TOOL_NAME), payload.get(PAYLOAD_TOOL_INPUT), payload.get(PAYLOAD_TOOL_USE_ID))
        for payload in _payloads(records=records, label=EVENT_PRE_TOOL_USE)
    ]
    identifiers = _tool_use_ids(events=events)
    expected = [(TOOL_NAME, TOOL_INPUT, identifier) for identifier in identifiers]
    problems = [] if len(identifiers) == 1 else [f"the stream holds {len(identifiers)} tool_use blocks, not one"]
    if found != expected:
        problems.append(f"PreToolUse's tool_name, tool_input and tool_use_id are {found}, not {expected}")
    return problems


def _stop_payload_problems(*, records: Sequence[Mapping[str, Any]]) -> list[str]:
    """D5: the Stop payloads, the first blocked: ``stop_hook_active`` false then true, the step's text, no background
    task and no session cron."""
    found = [
        (
            payload.get(PAYLOAD_STOP_HOOK_ACTIVE),
            payload.get(PAYLOAD_LAST_ASSISTANT_MESSAGE),
            payload.get(PAYLOAD_BACKGROUND_TASKS),
            payload.get(PAYLOAD_SESSION_CRONS),
        )
        for payload in _payloads(records=records, label=EVENT_STOP)
    ]
    expected = [(False, FINISH_TEXT, [], []), (True, FINISH_TEXT, [], [])]
    flags_are_booleans = all(isinstance(entry[0], bool) for entry in found)
    if found == expected and flags_are_booleans:
        return []
    return [f"the Stop payloads' stop_hook_active, last message, tasks and crons are {found}, not {expected}"]


def _transcript_problems(*, hooklib: ModuleType, records: Sequence[Mapping[str, Any]], root: Path) -> list[str]:
    """AC-1.4: the transcript the first Stop entry found, read through ``hooklib``, gives the step's text as the last
    assistant text, the ``-p`` prompt as the turn's prompt, and one tool call since a ``<counter>.offset`` of 0."""
    stops = _labelled(records=records, label=EVENT_STOP)
    snapshot = stops[0].get(RECORD_TRANSCRIPT) if stops else None
    if not isinstance(snapshot, str):
        return ["the first Stop entry found no transcript file at its payload's transcript_path"]
    transcript = root / STOP_TRANSCRIPT_NAME
    transcript.write_bytes(data=snapshot.encode(encoding=TEXT_ENCODING))
    counter = root / TOOL_COUNTER_NAME
    counter.with_name(name=counter.name + OFFSET_SUFFIX).write_text(data=OFFSET_SEED, encoding=TEXT_ENCODING)
    turn = hooklib.transcript_current_turn(transcript=transcript)
    found = (
        hooklib.transcript_last_assistant_text(transcript=transcript),
        None if turn is None else turn.prompt,
        hooklib.transcript_tool_calls_since(counter=counter, transcript=transcript),
    )
    expected = (FINISH_TEXT, PROMPT, TOOL_CALLS_AT_STOP)
    if found == expected:
        return []
    return [f"at the first Stop, hooklib reads the last text, the prompt and the tool calls as {found}, not {expected}"]


# --- The other endings (AC-1.2, AC-1.4, AC-2.3 to AC-2.7) -------------------------------------------------------------


def _api_error_text(*, category: str) -> str:
    """D3: the API-error event's text for ``category``."""
    return f"{API_ERROR_PREFIX}{category}"


def _api_error_step(*, fake: ModuleType, category: str) -> dict[str, Any]:
    """An ``api_error`` step of ``category``."""
    return {fake.KEY_ACTION: fake.ACTION_API_ERROR, fake.KEY_CATEGORY: category}


def _park_step(*, fake: ModuleType, event: str) -> dict[str, Any]:
    """A ``park`` step on ``event`` with ``PARK_TEXT``."""
    return {fake.KEY_ACTION: fake.ACTION_PARK, fake.KEY_EVENT: event, fake.KEY_TEXT: PARK_TEXT}


def _ask_step(*, fake: ModuleType) -> dict[str, Any]:
    """An ``ask`` step of ``QUESTION`` with ``ASK_TEXT``."""
    return {fake.KEY_ACTION: fake.ACTION_ASK, fake.KEY_QUESTION: QUESTION, fake.KEY_TEXT: ASK_TEXT}


def _parking_step(*, fake: ModuleType, shape: str) -> dict[str, Any]:
    """The step a state-file refusal names: a ``park`` on ``drain`` or the ``ask``."""
    if shape == SHAPE_PARK:
        return _park_step(fake=fake, event=DRAIN_EVENT)
    return _ask_step(fake=fake)


def _assistant_errors(*, events: Sequence[Mapping[str, Any]]) -> list[tuple[Any, Any]]:
    """The text of each assistant event's one block and the event's ``error`` (``None`` when absent), in order."""
    return [
        (_only_block(event=event).get(BLOCK_TEXT), event.get(STREAM_ERROR))
        for event in events
        if _kind(event=event) == TYPE_ASSISTANT
    ]


def _stop_failure_problems(*, records: Sequence[Mapping[str, Any]], category: str) -> list[str]:
    """D5: the one StopFailure payload holds ``category`` as ``error`` and its error text as
    ``last_assistant_message``."""
    found = [
        (payload.get(PAYLOAD_ERROR), payload.get(PAYLOAD_LAST_ASSISTANT_MESSAGE))
        for payload in _payloads(records=records, label=EVENT_STOP_FAILURE)
    ]
    expected = [(category, _api_error_text(category=category))]
    if found == expected:
        return []
    return [f"the StopFailure payloads' error and last message are {found}, not {expected}"]


def _api_error_end_problems(*, run: FakeRun, events: Sequence[Mapping[str, Any]], category: str) -> list[str]:
    """D3 step 4, the API-error end: exit 1 and a last ``success`` result with ``is_error`` true and the error text as
    its ``result``."""
    problems = _end_problems(run=run, events=events, exit_code=EXIT_ERROR, subtype=SUBTYPE_SUCCESS, is_error=True)
    result = _result_of(events=events)
    text = _api_error_text(category=category)
    if result is not None and result.get(RESULT_RESULT) != text:
        problems.append(f"the result's text is {result.get(RESULT_RESULT)!r}, not {text!r}")
    return problems


def _state_path(*, project: Project) -> Path:
    """D3: ``<project>/.claude/agent-state/issue-work-orchestrator/runs/<S[:8]>/resume_state.md``."""
    run_directory = project.directory / CLAUDE_DIRECTORY / AGENT_STATE_DIRECTORY / ORCHESTRATOR_DIRECTORY
    return run_directory / RUNS_DIRECTORY / SESSION_ID[:RUN_KEY_LENGTH] / RESUME_STATE_NAME


def _seeded_state(*, project: Project, final_line_end: bool = True) -> tuple[Path, str]:
    """The run's state file, created holding ``SEEDED_STATE_LINES``, its last one ending in a line end only when
    ``final_line_end``, and the text it holds."""
    path = _state_path(project=project)
    path.parent.mkdir(parents=True)
    text = "\n".join(SEEDED_STATE_LINES) + ("\n" if final_line_end else "")
    path.write_text(data=text, encoding=TEXT_ENCODING)
    return path, path.read_text(encoding=TEXT_ENCODING)


def _appendable(*, path: Path) -> bool:
    """This process can open ``path`` to append to it; opening it writes nothing."""
    try:
        with path.open(mode="ab"):
            return True
    except PermissionError:
        return False


@contextlib.contextmanager
def _read_only(*, path: Path) -> Iterator[None]:
    """``path`` read-only while the block runs, after an assertion that this process can then no longer append to it
    (the owner's write permission off on POSIX, the read-only attribute on Windows), and its mode restored after."""
    mode = stat.S_IMODE(path.stat().st_mode)
    path.chmod(mode=stat.S_IREAD)
    try:
        assert not _appendable(path=path), (
            f"{path} is read-only, yet this process can append to it (a privileged user ignores the mode)"
        )
        yield
    finally:
        path.chmod(mode=mode)


def _state_lines_problems(*, path: Path, lines: Sequence[str]) -> list[str]:
    """D3: ``path`` holds exactly ``lines``, each on a line of its own, the last ending in a line end."""
    if not path.is_file():
        return [f"the state file {path} is gone"]
    text = path.read_text(encoding=TEXT_ENCODING)
    if text.splitlines() == list(lines) and text.endswith("\n"):
        return []
    return [f"the state file {path} holds {text!r}, not the lines {list(lines)}, each ending in a line end"]


def _parking_block(*, shape: str) -> list[str]:
    """The lines a ``park`` on ``drain`` or the ``ask`` of ``QUESTION`` appends to the run's state file (D3)."""
    if shape == SHAPE_PARK:
        return [PHASE_PARKED_LINE, _field_line(name=PARKED_ON_FIELD, value=DRAIN_EVENT)]
    return [
        _field_line(name=AWAITING_USER_FIELD, value=QUESTION),
        PHASE_PARKED_LINE,
        _field_line(name=PARKED_ON_FIELD, value=ANSWER_EVENT),
    ]


def _field_line(*, name: str, value: str) -> str:
    """A plain ``Name: value`` field line."""
    return f"{name}{FIELD_SEPARATOR}{value}"


def _appended_problems(*, path: Path, seed: str, block: Sequence[str]) -> list[str]:
    """D3: ``path`` still starts with ``seed``, and the lines after it that are not blank are ``block``, appended
    once."""
    if not path.is_file():
        return [f"the state file {path} is gone"]
    text = path.read_text(encoding=TEXT_ENCODING)
    if not text.startswith(seed):
        return [f"the state file {path} no longer starts with the seeded text {seed!r}: {text!r}"]
    appended = [line for line in text[len(seed) :].splitlines() if line.strip()]
    if appended == list(block):
        return []
    return [f"the lines appended to the state file are {appended}, not {list(block)}"]


def _names_any_path(*, text: str, paths: Sequence[Path]) -> bool:
    """``text`` names one of ``paths``, as the platform writes it or with forward slashes (``_path_naming``)."""
    return any(_path_naming(path=path).search(string=text) is not None for path in paths)


def _write_refusal(*, fake: ModuleType, client: Path, session_id: str) -> Optional[str]:
    """The message of the ``FakeArgumentError`` ``write_script`` raises for ``session_id`` (D1, D2); ``None`` when it
    writes the script instead."""
    try:
        fake.write_script(client=client, session_id=session_id, script=_finish_script(fake=fake))
    except fake.FakeArgumentError as error:
        return str(error)
    return None


@dataclass
class StreamWatch:
    """AC-2.5: the lines a reader thread took from the fake's stdout, each with its line end; ``shown`` is set once a
    line is the assistant text event of ``SAY_TEXT``, and ``settled`` then or at the end of the stream."""

    lines: list[str] = dataclasses.field(default_factory=list)
    shown: threading.Event = dataclasses.field(default_factory=threading.Event)
    settled: threading.Event = dataclasses.field(default_factory=threading.Event)


@dataclass(frozen=True)
class HangRun:
    """AC-2.5: a run of the fake left to hang. ``shown`` says whether the stream showed the ``SAY_TEXT`` event within
    ``FAKE_TIMEOUT_SECONDS``; ``early_exit`` is the exit code ``wait(timeout=HANG_WAIT_SECONDS)`` returned, ``None``
    when that wait raised ``TimeoutExpired``; ``run`` is the output once the process was terminated."""

    shown: bool
    early_exit: Optional[int]
    run: FakeRun


def _is_text_event(*, line: str, text: str) -> bool:
    """``line`` is a JSON assistant event whose one block is the text ``text``."""
    try:
        event = json.loads(s=line)
    except ValueError:
        return False
    if not isinstance(event, dict) or _kind(event=event) != TYPE_ASSISTANT:
        return False
    block = _only_block(event=event)
    return block.get(BLOCK_TYPE) == BLOCK_KIND_TEXT and block.get(BLOCK_TEXT) == text


def _watch_stream(*, stream: IO[bytes], watch: StreamWatch) -> None:
    """Reads ``stream`` to its end into ``watch``: ``shown`` and ``settled`` are set at the ``SAY_TEXT`` event, and
    ``settled`` at the end."""
    while True:
        raw = stream.readline()
        if not raw:
            break
        line = _decoded(data=raw)
        watch.lines.append(line)
        if _is_text_event(line=line, text=SAY_TEXT):
            watch.shown.set()
            watch.settled.set()
    watch.settled.set()


def _ended(*, process: subprocess.Popen[bytes]) -> None:
    """``process`` terminated when it still runs, and killed when it then outlives ``FAKE_TIMEOUT_SECONDS``."""
    if process.poll() is None:
        process.terminate()
    try:
        process.wait(timeout=FAKE_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=FAKE_TIMEOUT_SECONDS)


def _run_hanging_fake(*, project: Project, argv: Sequence[str], stderr_path: Path) -> HangRun:
    """AC-2.5: the client started as ``_run_fake`` starts it, its stdout read by a thread and its stderr written to
    ``stderr_path``. Once the stream shows the ``SAY_TEXT`` event or ends, within ``FAKE_TIMEOUT_SECONDS``, one
    ``wait(timeout=HANG_WAIT_SECONDS)``; then the process is terminated, whatever that wait gave."""
    command = [sys.executable, ISOLATED_FLAG, str(project.client), *argv]
    watch = StreamWatch()
    with stderr_path.open(mode="wb") as stderr_file:
        process = subprocess.Popen(
            args=command, cwd=project.directory, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=stderr_file
        )
        stream = process.stdout
        assert stream is not None, f"the fake's stdout is no pipe: {command!r}"
        reader = threading.Thread(target=lambda: _watch_stream(stream=stream, watch=watch), daemon=True)
        early_exit: Optional[int] = None
        try:
            reader.start()
            watch.settled.wait(timeout=FAKE_TIMEOUT_SECONDS)
            try:
                early_exit = process.wait(timeout=HANG_WAIT_SECONDS)
            except subprocess.TimeoutExpired:
                early_exit = None
        finally:
            _ended(process=process)
            reader.join(timeout=FAKE_TIMEOUT_SECONDS)
            stream.close()
    run = FakeRun(
        exit_code=process.returncode,
        stdout="".join(watch.lines),
        stderr=_decoded(data=stderr_path.read_bytes()),
    )
    return HangRun(shown=watch.shown.is_set(), early_exit=early_exit, run=run)


# --- The import, string and guard rules ------------------------------------------------------------------------------


def _standard_library() -> frozenset[str]:
    """``sys.stdlib_module_names``, after an assertion that this interpreter has it (Python 3.10+)."""
    names = getattr(sys, STDLIB_MODULE_NAMES, None)
    assert names is not None, f"sys.{STDLIB_MODULE_NAMES} needs Python 3.10+; this is {sys.version.split()[0]}"
    return frozenset(names)


def _imports(*, tree: ast.Module, layout: ModuleType) -> list[tuple[int, str]]:
    """The line and the module of every load of ``tree``: L's ``imported_modules`` and ``dynamic_imports``, and a
    relative import as its dots and module."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(node=tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            found.append((layout.line_of(node=node), MODULE_SEPARATOR * node.level + (node.module or "")))
            continue
        modules = layout.imported_modules(node=node) + layout.dynamic_imports(node=node)
        found += [(layout.line_of(node=node), module) for module in modules]
    return found


def _foreign_import_lines(*, tree: ast.Module, layout: ModuleType, standard_library: frozenset[str]) -> list[int]:
    """The lines that load a module whose top-level name is not in ``standard_library``; a relative import has
    none."""
    loads = _imports(tree=tree, layout=layout)
    return sorted({line for line, module in loads if module.split(sep=MODULE_SEPARATOR)[0] not in standard_library})


def _network_import_lines(*, tree: ast.Module, layout: ModuleType) -> list[int]:
    """The lines that load one of ``NETWORK_MODULES`` or a submodule of one."""
    loads = _imports(tree=tree, layout=layout)
    return sorted(
        {
            line
            for line, module in loads
            if any(layout.is_within(module=module, package=package) for package in NETWORK_MODULES)
        }
    )


def _credential_string_lines(*, tree: ast.Module, layout: ModuleType) -> list[int]:
    """The lines of the string constants but docstrings that name ``credentials`` (L's ``string_constants``)."""
    return sorted({line for line, text in layout.string_constants(tree=tree) if CREDENTIALS_WORD in text.casefold()})


def _enters_guard(*, statement: ast.stmt) -> bool:
    """``statement`` is a ``with`` one of whose items calls ``_offline_guard``."""
    return isinstance(statement, ast.With) and any(
        isinstance(item.context_expr, ast.Call)
        and isinstance(item.context_expr.func, ast.Name)
        and item.context_expr.func.id == GUARD_FUNCTION
        for item in statement.items
    )


def _runs_guarded(*, function: ast.FunctionDef) -> bool:
    """``function``'s body, its docstring aside, is one ``with`` statement that enters the guard."""
    body = function.body
    first = body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        body = body[1:]
    return len(body) == 1 and _enters_guard(statement=body[0])


def _tests_of(*, tree: ast.Module) -> list[ast.FunctionDef]:
    return [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name.startswith(TEST_PREFIX)]


def _unguarded_tests(*, tree: ast.Module) -> list[str]:
    """The module-level ``test_`` functions of ``tree`` that do not run inside the guard (``_runs_guarded``)."""
    return [function.name for function in _tests_of(tree=tree) if not _runs_guarded(function=function)]


# --- AC-1.1: the argument list ---------------------------------------------------------------------------------------


# The first example loads the subjects and the guard by path; a deadline would time that one-time cost against the
# later examples and report it as unreliable timing (`test/test_payload_shapes.py`).
@settings(deadline=None)
@given(
    prompt=PROMPTS,
    max_turns=TURN_LIMITS,
    session_id=st.uuids(),
    resume=st.booleans(),
    include_hook_events=st.booleans(),
)
def test_parse_arguments_gives_back_the_plan_of_every_leg(
    prompt: str, max_turns: int, session_id: uuid.UUID, resume: bool, include_hook_events: bool
) -> None:
    """AC-1.1 property: for any plan (any prompt text, a leading ``-`` and a flag of the leg's set included, a positive
    turn limit, a UUID, resume or not, hook events or not), ``parse_arguments`` of ``session_builder.arguments(...)``
    without its program is the plan's ``Arguments``. The guard is entered in the body, never through a fixture."""
    with _offline_guard():
        subjects = _subjects()
        builder = subjects.builder
        plan = builder.SessionPlan(
            name=PLAN_NAME, prompt=prompt, max_turns=max_turns, resume=resume, include_hook_events=include_hook_events
        )
        argv = builder.arguments(plan=plan, session_id=str(session_id), settings_file=PROPERTY_SETTINGS_FILE)
        assert argv[0] == builder.CLAUDE, f"session_builder.arguments starts {argv[0]!r}, not {builder.CLAUDE}"
        parsed = subjects.fake.parse_arguments(argv=argv[1:])
        expected = subjects.fake.Arguments(
            prompt=prompt,
            settings=str(PROPERTY_SETTINGS_FILE),
            max_turns=max_turns,
            session_id=str(session_id),
            resume=resume,
            include_hook_events=include_hook_events,
        )
        assert parsed == expected, f"parse_arguments({argv[1:]!r}) gave {parsed!r}, not {expected!r}"


@pytest.mark.parametrize(argnames="refusal", argvalues=list(REFUSALS.values()), ids=list(REFUSALS))
def test_an_argument_outside_the_leg_set_is_refused_before_any_hook(refusal: Refusal, tmp_path: Path) -> None:
    """AC-1.1, AC-2.1 (``--script``): a leg's argument list with an argument outside the set added (an abbreviation of
    ``--verbose`` included), ``--verbose`` taken out, ``-p <prompt>`` moved to its end, a ``--max-turns`` that is no
    positive integer or no integer, an ``--output-format`` other than ``stream-json`` or none, no session flag or both,
    or a session id that is not canonical or no UUID exits 2, its stderr naming the argument, with no record and no
    stdout line; the script for the canonical id exists, so the refusal is the argument's (D1)."""
    with _offline_guard():
        subjects = _subjects()
        project = _project(fake=subjects.fake, root=tmp_path)
        script = _finish_script(fake=subjects.fake)
        _write_script(fake=subjects.fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(
            builder=subjects.builder,
            project=project,
            session_id=refusal.session_id,
            resume=refusal.resume,
            max_turns=refusal.max_turns,
        )
        refused = _refused_list(refusal=refusal, argv=argv)
        run = _run_fake(project=project, argv=refused)
        naming = _token_naming(token=refusal.named)
        problems = _refusal_problems(run=run, project=project, naming=naming, subject=f"`{refusal.named}`")
        if run.stdout:
            problems.append("the refusal wrote to stdout")
        assert not problems, f"the fake given {refused!r}:\n" + _shown(problems=problems, run=run)


def test_the_fake_imports_only_the_standard_library() -> None:
    """AC-1.1 (AST): every module the fake loads, by an import statement, ``__import__`` or ``import_module``, has a
    top-level name in ``sys.stdlib_module_names``, and no import is relative. The rule first finds each kind of load
    in a synthetic sample."""
    with _offline_guard():
        layout = _layout()
        standard_library = _standard_library()
        sample = _foreign_import_lines(
            tree=ast.parse(source=FOREIGN_SAMPLE), layout=layout, standard_library=standard_library
        )
        assert sample == FOREIGN_SAMPLE_LINES, (
            f"the rule finds lines {sample} of its sample, not {FOREIGN_SAMPLE_LINES}"
        )
        tree = _parsed(path=FAKE_PATH, description=FAKE_DESCRIPTION)
        foreign = _foreign_import_lines(tree=tree, layout=layout, standard_library=standard_library)
        assert not foreign, f"{FAKE_NAME} loads a module outside the standard library on lines {foreign}"


@pytest.mark.parametrize(
    argnames=("resume", "include_hook_events"), argvalues=list(PLAN_SHAPES.values()), ids=list(PLAN_SHAPES)
)
def test_each_plan_shape_runs_the_fake_to_a_success_result(
    resume: bool, include_hook_events: bool, tmp_path: Path
) -> None:
    """AC-1.1 (examples): each of the four plan shapes, ``--session-id`` or ``--resume`` with or without
    ``--include-hook-events``, runs a one-``finish`` script to a success result (D3 step 4)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(
            builder=subjects.builder,
            project=project,
            session_id=SESSION_ID,
            resume=resume,
            include_hook_events=include_hook_events,
        )
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        assert not problems, f"the fake given {argv!r}:\n" + _shown(problems=problems, run=run)


# --- AC-1.2: the stream ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    argnames="include_hook_events", argvalues=[False, True], ids=["without-hook-events", "with-hook-events"]
)
def test_the_stream_holds_d6s_events_in_order(include_hook_events: bool, tmp_path: Path) -> None:
    """AC-1.2: for a ``say``, ``tool``, ``finish`` script, every stdout line is a JSON object of a kind D6 names with
    D6's keys, its own uuid and S as its session id; SessionStart's hook events alone come before the one
    ``system/init``; the PreToolUse and Stop entries that ran have their hook events with the flag and none without it;
    the other events are the steps' events in order, the ``result`` last."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        steps = [
            _step(fake=fake, action=fake.ACTION_SAY, text=SAY_TEXT),
            _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=TOOL_RESULT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(
            builder=subjects.builder,
            project=project,
            session_id=SESSION_ID,
            resume=False,
            include_hook_events=include_hook_events,
        )
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _count_problems(records=records, expected=ONE_RUN_EACH)
        problems += _shape_problems(events=events) + _identity_problems(events=events)
        problems += _pairing_problems(events=events)
        problems += _before_init_problems(events=events, records=records)
        problems += _flagged_hook_problems(events=events, records=records, flagged=include_hook_events)
        signatures = _step_signatures(events=events)
        if signatures != STREAM_SIGNATURES:
            problems.append(f"after system/init the other events are {signatures}, not {STREAM_SIGNATURES}")
        assert not problems, f"the stream of {argv!r}:\n" + _shown(problems=problems, run=run)


# --- AC-1.3: running the registered hooks ----------------------------------------------------------------------------


def test_each_entry_runs_once_in_the_project_with_its_payload_on_stdin(tmp_path: Path) -> None:
    """AC-1.3: for a ``tool``, ``finish`` script, each registered entry ran once (StopFailure's none), its stdin a JSON
    object of its event, the project its working directory and its ``CLAUDE_PROJECT_DIR``, although the fake's own
    environment names another directory (D4)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        steps = [
            _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=TOOL_RESULT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv, environment=_environment_outside(root=tmp_path))
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=records, expected=ONE_RUN_EACH)
        problems += _placement_problems(records=records, project=project)
        assert not problems, f"the entries of {argv!r}:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(
    argnames="source", argvalues=[SETTINGS_SOURCE_FILE, SETTINGS_SOURCE_INLINE, SETTINGS_SOURCE_SPACED_INLINE]
)
def test_a_handler_both_sources_hold_runs_once_and_a_distinct_one_runs(source: str, tmp_path: Path) -> None:
    """AC-1.3: the ``--settings`` source, a file or inline JSON (white space before its ``{`` included, D4 "Sources"),
    holds the SessionStart handler the project's settings hold and a distinct one; the shared handler ran once and the
    distinct one once (D4 "Merge")."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        shared = _handler(fake=fake, root=tmp_path, label=EVENT_SESSION_START, behaviour=DEFAULT_BEHAVIOUR)
        distinct = _handler(fake=fake, root=tmp_path, label=EXTRA_LABEL, behaviour=DEFAULT_BEHAVIOUR)
        groups = [_group(fake=fake, event=EVENT_SESSION_START, handler=handler) for handler in (shared, distinct)]
        text = _settings_text(fake=fake, hooks={EVENT_SESSION_START: groups})
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        if source == SETTINGS_SOURCE_FILE:
            project.settings_file.write_text(data=text, encoding=TEXT_ENCODING)
        else:
            leading = INLINE_LEADING_SPACE if source == SETTINGS_SOURCE_SPACED_INLINE else ""
            argv = _with_settings_value(builder=subjects.builder, argv=argv, value=leading + text)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(
            records=_records(project=project), expected={EVENT_SESSION_START: 1, EXTRA_LABEL: 1}
        )
        assert not problems, f"the {source} --settings source:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames="absent", argvalues=[ABSENT_PROJECT_SETTINGS, ABSENT_SETTINGS_FLAG])
def test_a_leg_with_one_settings_source_runs_that_sources_entries(absent: str, tmp_path: Path) -> None:
    """AC-1.3, D4 "Sources": with no ``<cwd>/.claude/settings.json`` and the recorder's registration in the
    ``--settings`` file, or with no ``--settings`` flag and the registration in the project's settings, a
    ``finish`` script runs the SessionStart and Stop entries once each and ends with success."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        settings = project.directory / CLAUDE_DIRECTORY / SETTINGS_NAME
        if absent == ABSENT_PROJECT_SETTINGS:
            project.settings_file.write_bytes(data=settings.read_bytes())
            settings.unlink()
        else:
            argv = _without_option(argv=argv, flag=subjects.builder.SETTINGS_FLAG)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_SESSION_START: 1, EVENT_STOP: 1})
        assert not problems, f"a leg with {absent} given {argv!r}:\n" + _shown(problems=problems, run=run)


def test_a_matcher_of_another_event_is_neither_checked_nor_applied(tmp_path: Path) -> None:
    """AC-1.3, D4 "Matching": matchers are evaluated for PreToolUse only, so a Stop group whose matcher is no regular
    expression is not refused, and its entry runs at the Stop; the session ends with success."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        handler = _handler(fake=fake, root=tmp_path, label=STOP_MATCHER_LABEL, behaviour=DEFAULT_BEHAVIOUR)
        group = {fake.KEY_MATCHER: UNCOMPILABLE_MATCHER, fake.KEY_HOOKS: [handler]}
        _add_group(fake=fake, project=project, event=EVENT_STOP, group=group)
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_STOP: 1, STOP_MATCHER_LABEL: 1})
        assert not problems, f"a Stop group whose matcher is {UNCOMPILABLE_MATCHER!r}:\n" + _shown(
            problems=problems, run=run
        )


def test_a_pre_tool_use_entry_whose_matcher_names_another_tool_does_not_run(tmp_path: Path) -> None:
    """AC-1.3: beside the ``Bash`` group, a PreToolUse group whose matcher is ``Read``; a ``Bash`` call runs the
    ``Bash`` entry once and the ``Read`` entry never (D4 "Matching")."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        other = _handler(fake=fake, root=tmp_path, label=OTHER_MATCHER_LABEL, behaviour=DEFAULT_BEHAVIOUR)
        group = {fake.KEY_MATCHER: OTHER_TOOL, fake.KEY_HOOKS: [other]}
        _add_group(fake=fake, project=project, event=EVENT_PRE_TOOL_USE, group=group)
        steps = [
            _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=TOOL_RESULT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(
            records=_records(project=project), expected={EVENT_PRE_TOOL_USE: 1, OTHER_MATCHER_LABEL: 0}
        )
        assert not problems, f"the {OTHER_TOOL} matcher for a {TOOL_NAME} call:\n" + _shown(problems=problems, run=run)


def test_a_shell_form_entry_runs(tmp_path: Path) -> None:
    """AC-1.3: a SessionStart handler with no ``args``, one command line ``sh`` runs, ran once with its event's payload
    on stdin (D4 "Running one entry")."""
    with _offline_guard():
        assert shutil.which(cmd=SHELL_PROGRAM) is not None, f"no `{SHELL_PROGRAM}` on PATH for the shell form"
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        shell = _shell_handler(fake=fake, root=tmp_path, label=SHELL_LABEL)
        _add_group(fake=fake, project=project, event=EVENT_SESSION_START, group={fake.KEY_HOOKS: [shell]})
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=records, expected={SHELL_LABEL: 1})
        events_seen = [
            payload.get(PAYLOAD_HOOK_EVENT_NAME) for payload in _payloads(records=records, label=SHELL_LABEL)
        ]
        if events_seen != [EVENT_SESSION_START]:
            problems.append(f"the shell-form entry's payloads name {events_seen}, not [{EVENT_SESSION_START!r}]")
        assert not problems, f"the shell-form entry {shell!r}:\n" + _shown(problems=problems, run=run)


def test_a_stop_entry_that_outlives_its_timeout_does_not_block(tmp_path: Path) -> None:
    """AC-1.3: a Stop entry that sleeps past its ``timeout``, then would exit 2, gives no decision: one Stop record and
    a success result (D4: "a timed-out hook renders no decision")."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        slow = Behaviour(exit_code=EXIT_BLOCK, sleep_seconds=SLOW_HOOK_SECONDS, timeout=HOOK_TIMEOUT_SECONDS)
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_STOP: slow})
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_STOP: 1})
        assert not problems, f"a Stop entry timed out after {HOOK_TIMEOUT_SECONDS} s:\n" + _shown(
            problems=problems, run=run
        )


def test_a_timed_out_entry_is_killed_before_its_sleep_ends(tmp_path: Path) -> None:
    """AC-1.3, D4 "Running one entry" ("A child still running then is killed"): a Stop entry that sleeps past its
    ``timeout`` and then writes its counter file wrote its record, so it was running at its timeout; its
    ``hook_response`` holds no ``exit_code``, the session ends with success, and its sleep and a margin after the leg
    ended there is no counter file, so the entry was killed."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        killed = Behaviour(block_first=1, sleep_seconds=KILLED_HOOK_SECONDS, timeout=HOOK_TIMEOUT_SECONDS)
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_STOP: killed})
        counter = tmp_path / f"{EVENT_STOP}{COUNTER_SUFFIX}"
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        time.sleep(KILLED_HOOK_SECONDS + KILLED_CHECK_MARGIN_SECONDS)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_STOP: 1})
        responses = [
            (STREAM_EXIT_CODE in response, response.get(STREAM_EXIT_CODE))
            for response in _hook_events(events=events, kind=KIND_HOOK_RESPONSE, hook_event=EVENT_STOP)
        ]
        if responses != KILLED_RESPONSES:
            problems.append(f"Stop's hook_response exit codes are {responses}, not {KILLED_RESPONSES}")
        if counter.exists():
            problems.append(
                f"{counter} exists: the entry was not killed at its {HOOK_TIMEOUT_SECONDS} s timeout and ended its "
                f"{KILLED_HOOK_SECONDS} s sleep"
            )
        assert not problems, f"a Stop entry timed out after {HOOK_TIMEOUT_SECONDS} s:\n" + _shown(
            problems=problems, run=run
        )


@pytest.mark.parametrize(argnames="case", argvalues=list(MATCHER_CASES.values()), ids=list(MATCHER_CASES))
def test_a_pre_tool_use_entry_runs_for_the_tools_its_matcher_matches(case: MatcherCase, tmp_path: Path) -> None:
    """AC-1.3, D4 "Matching": beside the ``Bash`` group, a PreToolUse group with no matcher, ``*``, ``""``, the regular
    expression ``ash$``, the ``|``-list ``Bash|Write`` that ``tool_matcher`` writes, or the lists ``Bash | Write`` and
    ``Bash , Write``, split on ``|`` or ``,`` and each name stripped; for a ``Bash``, a ``Write`` and a ``Read`` call
    its entry runs for exactly the tools that matcher matches, in call order, and the ``Bash`` entry for ``Bash`` only;
    the session ends with success."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        handler = _handler(fake=fake, root=tmp_path, label=MATCHER_LABEL, behaviour=DEFAULT_BEHAVIOUR)
        group: dict[str, Any] = {fake.KEY_HOOKS: [handler]}
        if case.matcher is not None:
            group[fake.KEY_MATCHER] = case.matcher
        _add_group(fake=fake, project=project, event=EVENT_PRE_TOOL_USE, group=group)
        steps = [_matched_call(fake=fake, tool=tool) for tool in MATCHED_TOOLS]
        steps.append(_step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT))
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        expected = {EVENT_PRE_TOOL_USE: [TOOL_NAME], MATCHER_LABEL: list(case.tools)}
        found = {
            label: [payload.get(PAYLOAD_TOOL_NAME) for payload in _payloads(records=records, label=label)]
            for label in expected
        }
        if found != expected:
            problems.append(f"the PreToolUse entries ran for the tools {found}, not {expected}")
        assert not problems, f"a PreToolUse group whose matcher is {case.matcher!r}:\n" + _shown(
            problems=problems, run=run
        )


@pytest.mark.parametrize(argnames="case", argvalues=list(MALFORMED_SETTINGS.values()), ids=list(MALFORMED_SETTINGS))
def test_a_malformed_settings_source_is_refused_naming_it_and_its_key(case: MalformedSettings, tmp_path: Path) -> None:
    """AC-1.3, D4 "Sources": a ``--settings`` source whose PreToolUse group's matcher is no string or no regular
    expression or whose ``hooks`` is no list, or whose handler's ``type`` is not ``command``, whose ``command`` is empty
    or no string, whose ``args`` is no list of strings or whose ``timeout`` is no positive number, is
    ``FakeInputError``: exit 2, its stderr naming the source and the key, with no record and no stdout line, so the
    sources are read before any hook runs."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        handler = _handler(fake=fake, root=tmp_path, label=MALFORMED_LABEL, behaviour=DEFAULT_BEHAVIOUR)
        group = _group(fake=fake, event=EVENT_PRE_TOOL_USE, handler=handler)
        target: dict[str, Any] = group if case.on_group else group[fake.KEY_HOOKS][0]
        target[case.key] = case.value
        text = _settings_text(fake=fake, hooks={EVENT_PRE_TOOL_USE: [group]})
        project.settings_file.write_text(data=text, encoding=TEXT_ENCODING)
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        naming = _token_naming(token=case.key)
        problems = _refusal_problems(run=run, project=project, naming=naming, subject=f"`{case.key}`")
        if _path_naming(path=project.settings_file).search(string=run.stderr) is None:
            problems.append(f"stderr does not name the source {project.settings_file}")
        if run.stdout:
            problems.append("the refusal wrote to stdout")
        assert not problems, f"the --settings source {text}:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames="refusal", argvalues=list(SOURCE_REFUSALS.values()), ids=list(SOURCE_REFUSALS))
def test_a_settings_source_outside_d4s_structure_is_refused_naming_it(refusal: SourceRefusal, tmp_path: Path) -> None:
    """AC-1.3, D4 "Sources": a ``--settings`` file that is missing, no UTF-8 or no JSON, a JSON list, or an object whose
    ``hooks`` is a list, whose PreToolUse holds a number for its groups, a number as a group or a group whose handlers
    hold a number, is ``FakeInputError``: exit 2, its stderr naming the source (and the member, where one is named),
    with no record and no stdout line."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        content = _refused_source(fake=fake, shape=refusal.shape)
        if content is None:
            project.settings_file.unlink()
        else:
            project.settings_file.write_bytes(data=content)
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        naming = _path_naming(path=project.settings_file)
        subject = f"the source {project.settings_file}"
        problems = _refusal_problems(run=run, project=project, naming=naming, subject=subject)
        if refusal.named is not None and _token_naming(token=refusal.named).search(string=run.stderr) is None:
            problems.append(f"stderr does not name `{refusal.named}`")
        if run.stdout:
            problems.append("the refusal wrote to stdout")
        assert not problems, f"the --settings file {content!r}:\n" + _shown(problems=problems, run=run)


def _undecided_entry_problems(*, subjects: Subjects, project: Project, command: str) -> tuple[FakeRun, list[str]]:
    """D4's table: an exec-form entry of ``command`` with no arguments, registered for SessionStart, PreToolUse and
    Stop after the recorder, for a ``tool``, ``finish`` script. The run, and its problems unless the entry gives a
    ``hook_response`` with no ``exit_code`` and decides nothing, and the fake's stderr names SessionStart: the ``Bash``
    call gets its ``result`` with ``is_error`` false, each recorder entry runs once, and the session ends with
    success."""
    fake = subjects.fake
    handler = {fake.KEY_TYPE: HANDLER_TYPE_COMMAND, fake.KEY_COMMAND: command, fake.KEY_ARGS: []}
    for event in UNRESOLVABLE_EVENTS:
        _add_group(fake=fake, project=project, event=event, group=_group(fake=fake, event=event, handler=handler))
    steps = [
        _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=TOOL_RESULT),
        _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
    ]
    _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
    argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
    run = _run_fake(project=project, argv=argv)
    events, problems = _events(run=run)
    problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
    problems += _count_problems(records=_records(project=project), expected=ONE_RUN_EACH)
    results = _tool_results(events=events)
    expected = [(identifier, TOOL_RESULT, False) for identifier in _tool_use_ids(events=events)]
    if len(expected) != 1 or results != expected:
        problems.append(f"the tool_result blocks are {results}, not one answering the tool_use: {expected}")
    for event in UNRESOLVABLE_EVENTS:
        responses = [
            (STREAM_EXIT_CODE in response, response.get(STREAM_EXIT_CODE))
            for response in _hook_events(events=events, kind=KIND_HOOK_RESPONSE, hook_event=event)
        ]
        if responses != UNRESOLVABLE_RESPONSES:
            problems.append(f"{event}'s hook_response exit codes are {responses}, not {UNRESOLVABLE_RESPONSES}")
    if _token_naming(token=EVENT_SESSION_START).search(string=run.stderr) is None:
        problems.append(f"the fake's stderr holds no line naming {EVENT_SESSION_START}")
    return run, problems


def test_an_entry_whose_program_resolves_to_nothing_decides_nothing(tmp_path: Path) -> None:
    """AC-1.3, D4's table: an exec-form entry whose command no ``PATH`` directory holds, registered for SessionStart,
    PreToolUse and Stop after the recorder, gives a ``hook_response`` with no ``exit_code``, a line on the fake's stderr
    naming SessionStart, and no decision: the ``Bash`` call gets its ``result`` with ``is_error`` false, each recorder
    entry runs once, and the session ends with success."""
    with _offline_guard():
        assert shutil.which(cmd=UNRESOLVABLE_PROGRAM) is None, f"`{UNRESOLVABLE_PROGRAM}` resolves on PATH"
        subjects = _subjects()
        project = _project(fake=subjects.fake, root=tmp_path)
        run, problems = _undecided_entry_problems(subjects=subjects, project=project, command=UNRESOLVABLE_PROGRAM)
        assert not problems, f"an entry of the unresolvable `{UNRESOLVABLE_PROGRAM}`:\n" + _shown(
            problems=problems, run=run
        )


def test_an_entry_whose_program_cannot_start_decides_nothing(tmp_path: Path) -> None:
    """AC-1.3, D4's table: an exec-form entry whose command ``shutil.which`` resolves to a file of text, which no
    process can start, registered for SessionStart, PreToolUse and Stop after the recorder, gives a ``hook_response``
    with no ``exit_code``, a line on the fake's stderr naming SessionStart, and no decision, as one that resolves to
    nothing does: the ``Bash`` call gets its ``result``, each recorder entry runs once, and the session ends with
    success."""
    with _offline_guard():
        program = _not_a_program(root=tmp_path)
        assert shutil.which(cmd=str(program)) is not None, f"shutil.which does not resolve {program}"
        subjects = _subjects()
        project = _project(fake=subjects.fake, root=tmp_path)
        run, problems = _undecided_entry_problems(subjects=subjects, project=project, command=str(program))
        assert not problems, f"an entry of {program}, which cannot start:\n" + _shown(problems=problems, run=run)


def test_a_timed_out_entry_whose_child_keeps_its_pipes_open_decides_nothing(tmp_path: Path) -> None:
    """AC-1.3, D4: a SessionStart entry after the recorder that starts a child holding its stdout and stderr, writes to
    both and outlives its ``timeout`` is killed, and the fake stops waiting for its pipes: its ``hook_response`` holds
    no ``exit_code`` and empty ``stdout`` and ``stderr`` ("a timed-out hook renders no decision"), the marker shows it
    started its child before it was killed, and the session ends with success."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        marker = tmp_path / HOLDER_MARKER_NAME
        handler = _holder_handler(fake=fake, root=tmp_path, marker=marker)
        _add_group(fake=fake, project=project, event=EVENT_SESSION_START, group={fake.KEY_HOOKS: [handler]})
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        if not marker.is_file():
            problems.append(f"the entry was killed before it started its child: no {marker}")
        responses = [
            (STREAM_EXIT_CODE in response, response.get(STREAM_EXIT_CODE))
            + (response.get(STREAM_STDOUT), response.get(STREAM_STDERR))
            for response in _hook_events(events=events, kind=KIND_HOOK_RESPONSE, hook_event=EVENT_SESSION_START)
        ]
        if responses != HOLDER_RESPONSES:
            problems.append(f"SessionStart's hook_response events are {responses}, not {HOLDER_RESPONSES}")
        assert not problems, "an entry whose child keeps its pipes open:\n" + _shown(problems=problems, run=run)


# --- AC-1.4: payloads and the transcript -----------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="resume", argvalues=[False, True], ids=["session-id", "resume"])
def test_each_payload_holds_d5s_fields_and_the_transcript_reads_as_the_session(resume: bool, tmp_path: Path) -> None:
    """AC-1.4: for a ``tool``, ``finish`` script whose Stop entry blocks once, each payload holds S, D2's transcript
    path, the project as ``cwd`` and its event's name, and its event's keys with D5's values; the transcript the first
    Stop entry found reads, through ``hooklib``, as the step's text, the ``-p`` prompt and one tool call."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_STOP: Behaviour(block_first=1)})
        steps = [
            _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=TOOL_RESULT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=resume)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(
            records=records, expected={EVENT_SESSION_START: 1, EVENT_PRE_TOOL_USE: 1, EVENT_STOP: 2}
        )
        problems += _common_payload_problems(records=records, project=project)
        problems += _session_start_problems(records=records, resume=resume)
        problems += _pre_tool_use_problems(records=records, events=events)
        problems += _stop_payload_problems(records=records)
        problems += _transcript_problems(hooklib=subjects.hooklib, records=records, root=tmp_path)
        assert not problems, f"the payloads of {argv!r}:\n" + _shown(problems=problems, run=run)


# --- AC-1.5: SessionStart -------------------------------------------------------------------------------------------


def test_a_session_start_entry_that_exits_2_does_not_stop_the_session(tmp_path: Path) -> None:
    """AC-1.5: a SessionStart entry that exits 2: its ``hook_response``, exit code 2, comes before ``system/init``, and
    the session ends with a success result (D4: SessionStart cannot block)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_SESSION_START: BLOCKING})
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_SESSION_START: 1})
        init = _init_position(events=events)
        before = [] if init is None else events[:init]
        codes = [
            event.get(STREAM_EXIT_CODE)
            for event in _hook_events(events=before, kind=KIND_HOOK_RESPONSE, hook_event=EVENT_SESSION_START)
        ]
        if codes != [EXIT_BLOCK]:
            problems.append(
                f"before system/init SessionStart's hook_response exit codes are {codes}, not [{EXIT_BLOCK}]"
            )
        assert not problems, "a SessionStart entry that exits 2:\n" + _shown(problems=problems, run=run)


# --- AC-1.6: PreToolUse and the tool call -----------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="case", argvalues=list(TOOL_CASES.values()), ids=list(TOOL_CASES))
def test_a_tool_call_gets_the_blocking_reason_or_its_result(case: ToolCase, tmp_path: Path) -> None:
    """AC-1.6: a PreToolUse entry that exits 2 makes the call's ``tool_result`` its stderr with ``is_error`` true; one
    that allows gives the step's ``result``, empty when the step has none, with ``is_error`` false; either way the
    block answers the ``tool_use`` block's id and the session ends with success (D3's ``tool`` row)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_PRE_TOOL_USE: case.behaviour})
        steps = [
            _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=case.result),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_PRE_TOOL_USE: 1})
        results = _tool_results(events=events)
        expected = [(identifier, case.content, case.is_error) for identifier in _tool_use_ids(events=events)]
        if len(expected) != 1 or results != expected:
            problems.append(f"the tool_result blocks are {results}, not one answering the tool_use: {expected}")
        assert not problems, f"a tool call with {case!r}:\n" + _shown(problems=problems, run=run)


def test_a_call_two_entries_block_gets_both_reasons_in_entry_order(tmp_path: Path) -> None:
    """AC-1.6, D4's table ("the reason is the blocking entries' stderr"): after the recorder's ``Bash`` entry, which
    allows, a ``Bash`` group of two entries that each write a reason of their own to stderr and exit 2; the call's
    ``tool_result`` is both reasons in entry order, joined by a line end, with ``is_error`` true and without the
    recorder's stderr; the block answers the ``tool_use`` block's id and the session ends with success."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        blockers = [_blocker_handler(fake=fake, root=tmp_path, reason=reason) for reason in BLOCKER_REASONS]
        group = {fake.KEY_MATCHER: TOOL_MATCHER, fake.KEY_HOOKS: blockers}
        _add_group(fake=fake, project=project, event=EVENT_PRE_TOOL_USE, group=group)
        steps = [
            _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=TOOL_RESULT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_PRE_TOOL_USE: 1})
        reason = REASON_SEPARATOR.join(BLOCKER_REASONS)
        results = _tool_results(events=events)
        expected = [(identifier, reason, True) for identifier in _tool_use_ids(events=events)]
        if len(expected) != 1 or results != expected:
            problems.append(f"the tool_result blocks are {results}, not one answering the tool_use: {expected}")
        assert not problems, f"a call two entries block with {list(BLOCKER_REASONS)}:\n" + _shown(
            problems=problems, run=run
        )


def test_a_tool_input_is_never_executed(tmp_path: Path) -> None:
    """AC-1.6: a ``Bash`` call whose command writes a marker file and a ``Write`` call of another marker file leave no
    marker; the session makes both calls and ends with success."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        bash_marker = tmp_path / BASH_MARKER_NAME
        write_marker = tmp_path / WRITE_MARKER_NAME
        bash_input = {TOOL_INPUT_COMMAND: f"echo {MARKER_TEXT} > {shlex.quote(s=bash_marker.as_posix())}"}
        write_input = {WRITE_FILE_PATH: str(write_marker), WRITE_CONTENT: MARKER_TEXT}
        steps = [
            _tool_step(fake=fake, name=TOOL_NAME, tool_input=bash_input),
            _tool_step(fake=fake, name=WRITE_TOOL, tool_input=write_input),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_PRE_TOOL_USE: 1})
        calls = len(_tool_results(events=events))
        if calls != len(steps) - 1:
            problems.append(f"the stream holds {calls} tool results, not {len(steps) - 1}")
        created = [str(marker) for marker in (bash_marker, write_marker) if marker.exists()]
        if created:
            problems.append(f"a tool input was executed: {created} exist")
        assert not problems, "the tool inputs that would write markers:\n" + _shown(problems=problems, run=run)


# --- AC-1.7: Stop, the cap and the turn limit -------------------------------------------------------------------------


def test_a_stop_that_blocks_once_continues_with_the_next_step(tmp_path: Path) -> None:
    """AC-1.7: a ``finish``, ``finish`` script whose Stop entry blocks once: a second Stop record, the next step's
    event, then success with that step's text."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_STOP: Behaviour(block_first=1)})
        steps = [
            _step(fake=fake, action=fake.ACTION_FINISH, text=FIRST_TEXT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=SECOND_TEXT),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _success_problems(run=run, events=events, text=SECOND_TEXT)
        messages = [
            payload.get(PAYLOAD_LAST_ASSISTANT_MESSAGE) for payload in _payloads(records=records, label=EVENT_STOP)
        ]
        if messages != [FIRST_TEXT, SECOND_TEXT]:
            problems.append(f"the Stop records' last messages are {messages}, not {[FIRST_TEXT, SECOND_TEXT]}")
        texts = _assistant_texts(events=events)
        if texts != [FIRST_TEXT, SECOND_TEXT]:
            problems.append(f"the assistant texts are {texts}, not {[FIRST_TEXT, SECOND_TEXT]}")
        assert not problems, "a Stop that blocks once:\n" + _shown(problems=problems, run=run)


def test_the_turn_limit_ends_a_session_its_stop_entry_keeps_going_with_an_error(tmp_path: Path) -> None:
    """AC-1.7: one ``finish`` under ``--max-turns 1`` whose Stop entry always blocks: one assistant event, then an
    ``error_max_turns`` result, ``is_error`` true, ``errors`` naming the limit, exit 1 (D3 steps 2 and 4)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_STOP: BLOCKING})
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(
            builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False, max_turns=TURN_LIMIT
        )
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _max_turns_end_problems(run=run, events=events)
        problems += _count_problems(records=_records(project=project), expected={EVENT_STOP: 1})
        assert not problems, f"--max-turns {TURN_LIMIT} with a Stop that blocks:\n" + _shown(problems=problems, run=run)


def test_the_turn_limit_lets_a_finish_its_stop_entry_allows_succeed(tmp_path: Path) -> None:
    """AC-1.7: one ``finish`` under ``--max-turns 1`` whose Stop entry allows: one assistant event, then success,
    exit 0."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(
            builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False, max_turns=TURN_LIMIT
        )
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_STOP: 1})
        assistants = _assistant_count(events=events)
        if assistants != TURN_LIMIT:
            problems.append(f"the stream holds {assistants} assistant events, not {TURN_LIMIT}")
        assert not problems, f"--max-turns {TURN_LIMIT} with a Stop that allows:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames=("shapes", "beyond_cap"), argvalues=list(CAP_SCRIPTS.values()), ids=list(CAP_SCRIPTS))
def test_stop_blocks_end_at_the_cap_counted_since_the_last_tool_call(
    shapes: tuple[str, ...], beyond_cap: int, tmp_path: Path
) -> None:
    """AC-1.7: with no turn limit and a Stop entry that always blocks, ``finish`` gives the cap + 1 Stop records,
    ``finish``, ``tool``, ``finish`` the cap + 2 (the count resets on the tool call) and ``finish``, ``say``,
    ``finish`` the cap + 1, each then success. The cap is the hooks reference's "eight times in a row", and the
    fake's ``CONTINUATION_CAP`` equals it."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_STOP: BLOCKING})
        steps = [_scripted_step(fake=fake, shape=shape) for shape in shapes]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        leg = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        argv = _without_turn_limit(builder=subjects.builder, argv=leg)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(
            records=_records(project=project), expected={EVENT_STOP: HOOKS_REFERENCE_STOP_CAP + beyond_cap}
        )
        if fake.CONTINUATION_CAP != HOOKS_REFERENCE_STOP_CAP:
            problems.append(f"CONTINUATION_CAP is {fake.CONTINUATION_CAP}, not {HOOKS_REFERENCE_STOP_CAP}")
        assert not problems, f"the script {list(shapes)} with a Stop that always blocks:\n" + _shown(
            problems=problems, run=run
        )


@pytest.mark.parametrize(argnames="shapes", argvalues=list(LIMIT_SCRIPTS.values()), ids=list(LIMIT_SCRIPTS))
def test_the_turn_limit_ends_the_session_at_the_step_that_needs_another_turn(
    shapes: tuple[str, ...], tmp_path: Path
) -> None:
    """AC-1.7, D3 step 2: under ``--max-turns 1``, a ``say`` and then a ``say``, a ``tool`` or an ``api_error``: the
    second step finds the limit reached before its assistant event, so the session ends with the max-turns end after
    the first ``say``'s one assistant event, and no PreToolUse, Stop or StopFailure entry runs."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        steps = [_scripted_step(fake=fake, shape=shape) for shape in shapes]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(
            builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False, max_turns=TURN_LIMIT
        )
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _max_turns_end_problems(run=run, events=events)
        problems += _count_problems(records=_records(project=project), expected=LIMIT_RUNS)
        texts = _assistant_texts(events=events)
        if texts != [SAY_TEXT]:
            problems.append(f"the assistant texts are {texts}, not [{SAY_TEXT!r}]")
        assert not problems, f"--max-turns {TURN_LIMIT} for the script {list(shapes)}:\n" + _shown(
            problems=problems, run=run
        )


# --- AC-1.8: offline ------------------------------------------------------------------------------------------------


def test_every_test_of_this_file_runs_inside_the_offline_guard() -> None:
    """AC-1.8 (AST): every module-level test of this file has a body that is, its docstring aside, one ``with``
    statement entering ``_offline_guard()``; the scan holds this test and the property, and first finds the two
    unguarded tests of a synthetic sample."""
    with _offline_guard():
        sample = _unguarded_tests(tree=ast.parse(source=GUARD_SAMPLE))
        assert sample == GUARD_SAMPLE_UNGUARDED, f"the rule finds {sample} in its sample, not {GUARD_SAMPLE_UNGUARDED}"
        tree = _parsed(path=THIS_FILE, description="this test file")
        scanned = {function.name for function in _tests_of(tree=tree)}
        own = {
            test_every_test_of_this_file_runs_inside_the_offline_guard.__name__,
            test_parse_arguments_gives_back_the_plan_of_every_leg.__name__,
        }
        assert own <= scanned, (
            f"the scan of {THIS_FILE_NAME} misses {sorted(own - scanned)}; it holds {sorted(scanned)}"
        )
        unguarded = _unguarded_tests(tree=tree)
        assert not unguarded, f"{THIS_FILE_NAME}: these tests do not run inside the offline guard: {unguarded}"


def test_the_fake_loads_no_network_module_and_names_no_credentials() -> None:
    """AC-1.8 (AST): the fake loads none of ``NETWORK_MODULES`` or their submodules, and no string constant of it but a
    docstring names ``credentials`` (L's ``string_constants``). Both rules first find what they look for in a
    synthetic sample, and leave its docstring alone."""
    with _offline_guard():
        layout = _layout()
        sample = ast.parse(source=NETWORK_SAMPLE)
        sample_network = _network_import_lines(tree=sample, layout=layout)
        sample_credentials = _credential_string_lines(tree=sample, layout=layout)
        found = (sample_network, sample_credentials)
        assert found == (NETWORK_SAMPLE_LINES, CREDENTIAL_SAMPLE_LINES), (
            f"the rules find lines {found} of their sample, not {(NETWORK_SAMPLE_LINES, CREDENTIAL_SAMPLE_LINES)}"
        )
        tree = _parsed(path=FAKE_PATH, description=FAKE_DESCRIPTION)
        problems = [
            f"{FAKE_NAME}:{line}: loads a network module" for line in _network_import_lines(tree=tree, layout=layout)
        ]
        problems += [
            f"{FAKE_NAME}:{line}: a string names `{CREDENTIALS_WORD}`"
            for line in _credential_string_lines(tree=tree, layout=layout)
        ]
        assert not problems, "the fake reaches the network or a credential:\n" + "\n".join(problems)


# --- AC-2.1: the script comes from the scenario ----------------------------------------------------------------------


def test_the_parsed_arguments_hold_no_script_option() -> None:
    """AC-2.1: ``Arguments`` holds exactly D1's six fields, in order, so the argument set has no script option; the
    ``--script`` case of the refusals shows the parser refuses one."""
    with _offline_guard():
        fake = _subjects().fake
        names = tuple(field.name for field in dataclasses.fields(class_or_instance=fake.Arguments))
        assert names == ARGUMENT_FIELDS, f"Arguments holds the fields {names}, not D1's {ARGUMENT_FIELDS}"


def test_a_missing_script_is_refused_naming_its_path(tmp_path: Path) -> None:
    """AC-2.1, D2: with no ``scripts/<S>.json`` beside the client, a leg's valid argument list exits 2, its stderr
    naming that path, and no hook runs."""
    with _offline_guard():
        subjects = _subjects()
        project = _project(fake=subjects.fake, root=tmp_path)
        expected = _script_path(client=project.client, session_id=SESSION_ID)
        assert not expected.exists(), f"the script {expected} exists before the test writes any"
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        problems = _refusal_problems(
            run=run, project=project, naming=_path_naming(path=expected), subject=f"the script {expected}"
        )
        assert not problems, f"the fake with no script at {expected}:\n" + _shown(problems=problems, run=run)


def test_an_unknown_action_is_refused_naming_its_step(tmp_path: Path) -> None:
    """AC-2.1, D3: a script whose step at index 1, between a ``say`` and a ``finish`` step, has an action D3 does not
    name exits 2, its stderr naming that step's index, and no hook runs."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        steps: list[dict[str, Any]] = [
            _step(fake=fake, action=fake.ACTION_SAY, text=SAY_TEXT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        steps.insert(UNKNOWN_STEP_INDEX, {fake.KEY_ACTION: UNKNOWN_ACTION})
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        naming = _step_naming(index=UNKNOWN_STEP_INDEX)
        problems = _refusal_problems(run=run, project=project, naming=naming, subject=f"step {UNKNOWN_STEP_INDEX}")
        assert not problems, f"the fake with the unknown action {UNKNOWN_ACTION!r}:\n" + _shown(
            problems=problems, run=run
        )


@pytest.mark.parametrize(argnames="refusal", argvalues=list(STEP_REFUSALS.values()), ids=list(STEP_REFUSALS))
def test_a_script_outside_d3s_rules_is_refused_naming_the_step(refusal: StepRefusal, tmp_path: Path) -> None:
    """AC-2.1, D3: a script whose last step is no ending, whose ``hang`` or ``api_error`` is not last, or whose step is
    no object, has a list as its action, a field of the wrong JSON type, a two-line or an empty ``event``, a two-line
    ``question``, a field outside its action's or none of a required one exits 2, its stderr naming the step's index,
    with no record, no stdout line and the run's seeded state file unchanged: the validation runs at start, before any
    hook."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        state, seed = _seeded_state(project=project)
        steps = [_refused_step(fake=fake, shape=shape) for shape in refusal.shapes]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        naming = _step_naming(index=refusal.index)
        problems = _refusal_problems(run=run, project=project, naming=naming, subject=f"step {refusal.index}")
        if run.stdout:
            problems.append("the refusal wrote to stdout")
        if state.read_text(encoding=TEXT_ENCODING) != seed:
            problems.append(f"the state file {state} no longer holds the seeded text {seed!r}")
        assert not problems, f"the script {steps!r}:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames="refusal", argvalues=list(MEMBER_REFUSALS.values()), ids=list(MEMBER_REFUSALS))
def test_a_script_member_outside_d3s_rules_is_refused_naming_it(refusal: MemberRefusal, tmp_path: Path) -> None:
    """AC-2.1, D3, D7: a one-``finish`` script with a member outside ``steps`` and ``stop_hooks``, or whose
    ``stop_hooks`` is text, not a boolean, exits 2, its stderr naming the member, with no record and no stdout line."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        member = fake.KEY_STOP_HOOKS if refusal.name is None else refusal.name
        script = {**_finish_script(fake=fake), member: refusal.value}
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        naming = _token_naming(token=member)
        problems = _refusal_problems(run=run, project=project, naming=naming, subject=f"the member `{member}`")
        if run.stdout:
            problems.append("the refusal wrote to stdout")
        assert not problems, f"the script {script!r}:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames="refusal", argvalues=list(SCRIPT_REFUSALS.values()), ids=list(SCRIPT_REFUSALS))
def test_a_script_outside_d3s_structure_is_refused_naming_its_path(refusal: ScriptRefusal, tmp_path: Path) -> None:
    """AC-2.1, D2, D3: a script that is no UTF-8 or no JSON, a JSON list, or an object whose ``steps`` is an empty list
    or text exits 2, its stderr naming the script's path (and ``steps``, for the last two), with no record, no stdout
    line and the run's seeded state file unchanged: the script is read and checked at start, before any hook."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        state, seed = _seeded_state(project=project)
        path = _script_path(client=project.client, session_id=SESSION_ID)
        path.parent.mkdir(parents=True)
        content = _refused_script(fake=fake, shape=refusal.shape)
        path.write_bytes(data=content)
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        naming = _path_naming(path=path)
        problems = _refusal_problems(run=run, project=project, naming=naming, subject=f"the script {path}")
        if refusal.member is not None and _token_naming(token=refusal.member).search(string=run.stderr) is None:
            problems.append(f"stderr does not name the member `{refusal.member}`")
        if run.stdout:
            problems.append("the refusal wrote to stdout")
        if state.read_text(encoding=TEXT_ENCODING) != seed:
            problems.append(f"the state file {state} no longer holds the seeded text {seed!r}")
        assert not problems, f"the script {content!r}:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames="session_id", argvalues=list(WRITE_REFUSED_IDS.values()), ids=list(WRITE_REFUSED_IDS))
def test_write_script_refuses_a_session_id_that_is_no_canonical_uuid(session_id: str, tmp_path: Path) -> None:
    """AC-2.1, D1, D2: ``write_script`` given a ``session_id`` that is not a canonical UUID, an upper-case spelling or a
    relative path, raises ``FakeArgumentError`` naming ``session_id`` and writes no file, so no script lands outside
    ``scripts/``."""
    with _offline_guard():
        fake = _subjects().fake
        client = _installed(fake=fake, directory=tmp_path / CLIENT_DIRECTORY)
        before = sorted(tmp_path.rglob(pattern=EVERY_PATH))
        message = _write_refusal(fake=fake, client=client, session_id=session_id)
        problems = []
        if message is None:
            problems.append("write_script wrote the script instead of refusing")
        elif _token_naming(token=SESSION_ID_PARAMETER).search(string=message) is None:
            problems.append(f"its refusal {message!r} does not name `{SESSION_ID_PARAMETER}`")
        after = sorted(tmp_path.rglob(pattern=EVERY_PATH))
        if after != before:
            problems.append(f"it wrote {sorted(set(after) - set(before))}")
        assert not problems, f"write_script(session_id={session_id!r}):\n" + "\n".join(problems)


# --- AC-2.2: finish ---------------------------------------------------------------------------------------------------


def test_finish_ends_with_a_success_result_once_no_stop_entry_blocks(tmp_path: Path) -> None:
    """AC-2.2: a ``finish`` whose Stop entry allows ends the turn through Stop (one record), then writes a ``success``
    result with ``is_error`` false and the step's text, and exits 0."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=_finish_script(fake=fake))
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=_records(project=project), expected={EVENT_STOP: 1})
        assert not problems, "a finish whose Stop entry allows:\n" + _shown(problems=problems, run=run)


# --- AC-1.2, AC-1.4: StopFailure's hook events and payload ------------------------------------------------------------


@pytest.mark.parametrize(
    argnames=("resume", "include_hook_events"), argvalues=list(PLAN_SHAPES.values()), ids=list(PLAN_SHAPES)
)
def test_an_api_error_runs_stop_failure_with_its_hook_events_and_payload(
    resume: bool, include_hook_events: bool, tmp_path: Path
) -> None:
    """AC-1.2, AC-1.4: a ``say``, ``api_error`` script under each plan shape runs the StopFailure entry once and the
    Stop entry never; with the flag StopFailure's entry has one ``hook_started`` and one ``hook_response``, without it
    none; the stream keeps D6's shape and order, the API-error event carrying the category as ``error``; and the
    StopFailure payload holds the common fields, the category as ``error`` and its text as ``last_assistant_message``
    (D4, D5)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        steps = [
            _step(fake=fake, action=fake.ACTION_SAY, text=SAY_TEXT),
            _api_error_step(fake=fake, category=EXAMPLE_ERROR),
        ]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(
            builder=subjects.builder,
            project=project,
            session_id=SESSION_ID,
            resume=resume,
            include_hook_events=include_hook_events,
        )
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _count_problems(records=records, expected=API_ERROR_RUNS)
        problems += _shape_problems(events=events) + _identity_problems(events=events)
        problems += _pairing_problems(events=events)
        problems += _before_init_problems(events=events, records=records)
        problems += _flagged_hook_problems(events=events, records=records, flagged=include_hook_events)
        text = _api_error_text(category=EXAMPLE_ERROR)
        expected_signatures = [
            (TYPE_ASSISTANT, BLOCK_KIND_TEXT, SAY_TEXT),
            (TYPE_ASSISTANT, BLOCK_KIND_TEXT, text),
            (TYPE_RESULT, SUBTYPE_SUCCESS, text),
        ]
        signatures = _step_signatures(events=events)
        if signatures != expected_signatures:
            problems.append(f"after system/init the other events are {signatures}, not {expected_signatures}")
        errors = _assistant_errors(events=events)
        if errors != [(SAY_TEXT, None), (text, EXAMPLE_ERROR)]:
            problems.append(f"the assistant events' texts and errors are {errors}, not the say's and {EXAMPLE_ERROR}")
        problems += _common_payload_problems(records=records, project=project)
        problems += _session_start_problems(records=records, resume=resume)
        problems += _stop_failure_problems(records=records, category=EXAMPLE_ERROR)
        assert not problems, f"the api_error script under {argv!r}:\n" + _shown(problems=problems, run=run)


# --- AC-2.3, AC-2.4: park and ask -------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="event", argvalues=list(PARK_EVENTS.values()), ids=list(PARK_EVENTS))
def test_park_appends_its_block_to_the_run_state_then_ends_as_finish(event: str, tmp_path: Path) -> None:
    """AC-2.3: a ``park`` on a single-line ``PARKED_ON`` value of design note §3 leaves the seeded
    ``runs/<S[:8]>/resume_state.md`` starting with its text and appends ``Phase: PARKED`` and ``PARKED_ON: <event>``
    once; the turn then ends as ``finish`` does: one Stop record, then success with the step's text (D3)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        state, seed = _seeded_state(project=project)
        script = {fake.KEY_STEPS: [_park_step(fake=fake, event=event)]}
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=PARK_TEXT)
        problems += _count_problems(records=_records(project=project), expected=PARK_RUNS)
        block = [PHASE_PARKED_LINE, _field_line(name=PARKED_ON_FIELD, value=event)]
        problems += _appended_problems(path=state, seed=seed, block=block)
        assert not problems, f"a park on {event!r}:\n" + _shown(problems=problems, run=run)


def test_ask_appends_the_question_and_parks_on_answer_then_ends_as_finish(tmp_path: Path) -> None:
    """AC-2.4: an ``ask`` of a question leaves the seeded state file starting with its text and appends
    ``AWAITING_USER: <question>``, ``Phase: PARKED`` and ``PARKED_ON: answer`` once; the turn then ends as ``finish``
    does: one Stop record, then success with the step's text (D3)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        state, seed = _seeded_state(project=project)
        _write_script(
            fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: [_ask_step(fake=fake)]}
        )
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=ASK_TEXT)
        problems += _count_problems(records=_records(project=project), expected=PARK_RUNS)
        block = [
            _field_line(name=AWAITING_USER_FIELD, value=QUESTION),
            PHASE_PARKED_LINE,
            _field_line(name=PARKED_ON_FIELD, value=ANSWER_EVENT),
        ]
        problems += _appended_problems(path=state, seed=seed, block=block)
        assert not problems, f"an ask of {QUESTION!r}:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames="shape", argvalues=[SHAPE_PARK, SHAPE_ASK])
def test_park_and_ask_refuse_a_run_with_no_state_file_naming_it(shape: str, tmp_path: Path) -> None:
    """AC-2.3, AC-2.4, D3: with no ``runs/<S[:8]>/resume_state.md``, a ``park`` or an ``ask`` is ``FakeInputError``:
    exit 2, stderr naming the file, no ``result`` event and no Stop record."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        state = _state_path(project=project)
        assert not state.exists(), f"the state file {state} exists before the test writes any"
        script = {fake.KEY_STEPS: [_parking_step(fake=fake, shape=shape)]}
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        problems = [] if run.exit_code == EXIT_USAGE else [f"exit code {run.exit_code}, not {EXIT_USAGE}"]
        if not _names_any_path(text=run.stderr, paths=[state, state.resolve()]):
            problems.append(f"stderr does not name the state file {state}")
        events, _ = _events(run=run)
        if _result_of(events=events) is not None:
            problems.append("the refusal wrote a `result` event")
        problems += _count_problems(records=_records(project=project), expected={EVENT_STOP: 0})
        assert not problems, f"a {shape} with no state file at {state}:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames="shape", argvalues=[SHAPE_PARK, SHAPE_ASK])
def test_park_and_ask_refuse_a_state_file_they_cannot_append_to_naming_it(shape: str, tmp_path: Path) -> None:
    """AC-2.3, AC-2.4, D3: on a seeded ``runs/<S[:8]>/resume_state.md`` that this process cannot append to (read-only),
    a ``park`` or an ``ask`` is ``FakeInputError``, not a traceback: exit 2, stderr naming the file, no ``result``
    event, no Stop record, and the file keeps its seeded text."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        state, seed = _seeded_state(project=project)
        script = {fake.KEY_STEPS: [_parking_step(fake=fake, shape=shape)]}
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        with _read_only(path=state):
            run = _run_fake(project=project, argv=argv)
        problems = [] if run.exit_code == EXIT_USAGE else [f"exit code {run.exit_code}, not {EXIT_USAGE}"]
        if not _names_any_path(text=run.stderr, paths=[state, state.resolve()]):
            problems.append(f"stderr does not name the state file {state}")
        events, _ = _events(run=run)
        if _result_of(events=events) is not None:
            problems.append("the refusal wrote a `result` event")
        problems += _count_problems(records=_records(project=project), expected={EVENT_STOP: 0})
        if state.read_text(encoding=TEXT_ENCODING) != seed:
            problems.append(f"the state file {state} no longer holds the seeded text {seed!r}")
        assert not problems, f"a {shape} on the read-only state file {state}:\n" + _shown(problems=problems, run=run)


@pytest.mark.parametrize(argnames="shape", argvalues=[SHAPE_PARK, SHAPE_ASK])
def test_park_and_ask_start_their_lines_after_a_last_line_with_no_line_end(shape: str, tmp_path: Path) -> None:
    """AC-2.3, AC-2.4, D3: on a seeded state file whose last line has no line end, a ``park`` on ``drain`` and an
    ``ask`` append their lines each on a line of its own after the seeded lines, which stay whole; the turn then ends
    as ``finish`` does: one Stop record, then success with the step's text."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        state, _seed = _seeded_state(project=project, final_line_end=False)
        script = {fake.KEY_STEPS: [_parking_step(fake=fake, shape=shape)]}
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        problems += _success_problems(run=run, events=events, text=PARK_TEXT if shape == SHAPE_PARK else ASK_TEXT)
        problems += _count_problems(records=_records(project=project), expected=PARK_RUNS)
        problems += _state_lines_problems(path=state, lines=[*SEEDED_STATE_LINES, *_parking_block(shape=shape)])
        assert not problems, f"a {shape} on a state file with no final line end:\n" + _shown(problems=problems, run=run)


# --- AC-2.5: hang -----------------------------------------------------------------------------------------------------


def test_hang_writes_no_result_and_runs_until_it_is_terminated(tmp_path: Path) -> None:
    """AC-2.5: a ``say``, ``hang`` script: once the stream shows the ``say`` event, a ``wait(timeout=...)`` raises
    ``TimeoutExpired``; after ``terminate`` every stdout line is JSON, none is a ``result``, and no Stop or StopFailure
    entry ran (D3, D6)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        steps = [_step(fake=fake, action=fake.ACTION_SAY, text=SAY_TEXT), {fake.KEY_ACTION: fake.ACTION_HANG}]
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        hang = _run_hanging_fake(project=project, argv=argv, stderr_path=tmp_path / HANG_STDERR_NAME)
        problems = []
        if not hang.shown:
            problems.append(f"within {FAKE_TIMEOUT_SECONDS} s the stream did not show the say event before the hang")
        if hang.early_exit is not None:
            problems.append(f"the fake exited {hang.early_exit} within {HANG_WAIT_SECONDS} s instead of hanging")
        events, parsed = _events(run=hang.run)
        problems += parsed
        results = [position for position, event in enumerate(iterable=events) if _kind(event=event) == TYPE_RESULT]
        if results:
            problems.append(f"the hanging fake wrote a `result` event at {results}")
        problems += _count_problems(records=_records(project=project), expected=HANG_RUNS)
        assert not problems, "a hang:\n" + _shown(problems=problems, run=hang.run)


# --- AC-2.6: api_error ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="category", argvalues=list(STOP_FAILURE_ERRORS))
def test_an_api_error_of_each_category_ends_through_stop_failure_with_an_error_result(
    category: str, tmp_path: Path
) -> None:
    """AC-2.6: an ``api_error`` of a StopFailure ``error`` value C of the hooks reference writes one assistant event,
    its ``error`` C and its text ``API Error: C``; runs the StopFailure entry once, with ``error`` C and that text as
    ``last_assistant_message``, and the Stop entry never; then ends with a ``success`` result whose ``is_error`` is true
    and whose ``result`` is the text, exit 1 (D3, D5)."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        script = {fake.KEY_STEPS: [_api_error_step(fake=fake, category=category)]}
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _api_error_end_problems(run=run, events=events, category=category)
        problems += _count_problems(records=records, expected=API_ERROR_RUNS)
        errors = _assistant_errors(events=events)
        expected = [(_api_error_text(category=category), category)]
        if errors != expected:
            problems.append(f"the assistant events' texts and errors are {errors}, not {expected}")
        problems += _stop_failure_problems(records=records, category=category)
        assert not problems, f"an api_error of {category!r}:\n" + _shown(problems=problems, run=run)


# --- AC-2.7: the Stop gate disabled -----------------------------------------------------------------------------------


def test_a_script_with_stop_hooks_off_ends_with_no_stop_entry_run(tmp_path: Path) -> None:
    """AC-2.7, D7: a ``tool``, ``finish`` script whose ``stop_hooks`` is false, with a Stop entry that always blocks,
    runs no Stop entry and the SessionStart and PreToolUse entries once each; its events are the steps', then success
    with the step's text, exit 0."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path, behaviours={EVENT_STOP: BLOCKING})
        steps = [
            _tool_step(fake=fake, name=TOOL_NAME, tool_input=TOOL_INPUT, result=TOOL_RESULT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        script = {fake.KEY_STEPS: steps, fake.KEY_STOP_HOOKS: False}
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        events, problems = _events(run=run)
        records = _records(project=project)
        problems += _success_problems(run=run, events=events, text=FINISH_TEXT)
        problems += _count_problems(records=records, expected=NO_STOP_RUNS)
        problems += _flagged_hook_problems(events=events, records=records, flagged=True)
        signatures = _step_signatures(events=events)
        expected = STREAM_SIGNATURES[1:]
        if signatures != expected:
            problems.append(f"after system/init the other events are {signatures}, not {expected}")
        assert not problems, "a script with stop_hooks false:\n" + _shown(problems=problems, run=run)
