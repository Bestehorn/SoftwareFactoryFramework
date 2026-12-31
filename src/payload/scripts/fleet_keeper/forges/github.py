"""The GitHub forge client (issue #107, AC-4.2, AC-5.5, design D11).

``GitHubForgeClient(wrapper=...)`` reads a project's open issues through the project's own ``github_wrapper.py``:
``open_issues(project=..., timeout=...)`` runs ``[sys.executable, *interpreter.marker_options(), <wrapper>, "issue",
"list", "--state", "open"]`` once with ``subprocess.run`` (looked up on the module when called), in the project
directory, with no standard input, both streams captured as UTF-8 text, the given timeout and ``check=False``. The
argv is a list and no shell runs it; the keeper passes no ``env`` and reads no credential: the wrapper binds its own
framework root, reads its own token and detects its own origin. With the wrappers' test marker set on this interpreter
the wrapper is given it too, so under the e2e and forge suites it serves only a throwaway repository.

``issue list`` prints the repository's open issues as one JSON list of GitHub REST issue objects
(docs.github.com/en/rest/issues/issues#list-repository-issues), pull requests left out. The client keeps of each
entry only its ``int`` (not ``bool``) ``number``, the string ``name`` of each of its ``labels`` objects, the string
``login`` of each of its ``assignees`` objects and its string ``updated_at``, as an ``IssueRecord``; every other member
(the title and the body included) is dropped unread.

Refusals:

* ``ForgeCallError``: the wrapper could not be started, overran the timeout (``subprocess.run`` kills and reaps it),
  or exited non-zero, whatever its standard output; the message names the wrapper and carries the exit code and the
  standard error.
* ``ForgeAnswerError``: standard output that is not UTF-8, not JSON or not a JSON list, an entry that is no object,
  and a field that is missing or of another shape. The message names the wrapper, the entry's index and the field,
  and the JSON kind of what was found, never a value of the answer: tracker data is untrusted input (design
  § Security Considerations).

Standard library only.
"""

from __future__ import annotations

import json
import subprocess  # nosec B404  # this interpreter running the project's wrapper, a fixed argv list, never a shell
import sys
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Mapping, Optional, Tuple, Type

from fleet_keeper import interpreter
from fleet_keeper.errors import ForgeAnswerError, ForgeCallError
from fleet_keeper.forge import ForgeClient, IssueRecord

# --- The module contract (design D2) --------------------------------------------------------------------------------
#: The forge's name, this module's ``FORGE`` and its client's.
GITHUB_FORGE = "github"
FORGE = GITHUB_FORGE
#: The file name of the wrapper the client runs, as ``hooklib.project_wrapper`` answers it.
WRAPPER = "github_wrapper.py"

# --- The wrapper run (design D11) -----------------------------------------------------------------------------------
#: The wrapper's verb and options that list the open issues.
ISSUE_LIST_ARGUMENTS: Tuple[str, ...] = ("issue", "list", "--state", "open")
#: The encoding of the wrapper's standard streams.
STREAM_ENCODING = "utf-8"
#: How undecodable bytes of the standard error a timed-out run left are shown.
DECODE_ERRORS = "replace"

# --- The answer (docs.github.com/en/rest/issues/issues#list-repository-issues) --------------------------------------
FIELD_NUMBER = "number"
FIELD_LABELS = "labels"
FIELD_ASSIGNEES = "assignees"
FIELD_UPDATED_AT = "updated_at"
LABEL_NAME = "name"
ASSIGNEE_LOGIN = "login"
#: Each list field of an entry, with the string member the client keeps of each of its objects.
NAME_FIELDS: Mapping[str, str] = {FIELD_LABELS: LABEL_NAME, FIELD_ASSIGNEES: ASSIGNEE_LOGIN}
#: The JSON name of each Python type ``json.loads`` answers, so a refusal names a kind and never a value.
JSON_KINDS: Mapping[type, str] = {
    dict: "object",
    list: "array",
    str: "string",
    int: "number",
    float: "number",
    bool: "boolean",
}
JSON_NULL = "null"

# --- Messages -------------------------------------------------------------------------------------------------------
LIST_COMMAND = " ".join(ISSUE_LIST_ARGUMENTS)
NOT_STARTED = "{wrapper}: {command} could not be started: {kind}: {error}"
TIMED_OUT = "{wrapper}: {command} did not end within {timeout} seconds; standard error: {stderr}"
EXITED = "{wrapper}: {command} exited {exit_code}; standard error: {stderr}"
NOT_TEXT = f"{{wrapper}}: the answer of {{command}} is not {STREAM_ENCODING} text"
NOT_JSON = "{wrapper}: the answer of {command} is not JSON"
NOT_A_LIST = "{wrapper}: the answer of {command} is a JSON {kind}, not a list"
ENTRY_PROBLEM = "{wrapper}: entry {index} of the answer of {command}: {problem}"
ENTRY_NOT_OBJECT = "it is a JSON {kind}, not an object"
FIELD_MISSING = "it has no {field}"
FIELD_NOT_INTEGER = "its {field} is a JSON {kind}, not an integer"
FIELD_NOT_STRING = "its {field} is a JSON {kind}, not a string"
FIELD_NOT_LIST = "its {field} is a JSON {kind}, not an array"
ITEM_NOT_OBJECT = "item {item} of its {field} is a JSON {kind}, not an object"
ITEM_NO_STRING = "item {item} of its {field} has no string {member}"


def json_kind(*, value: Any) -> str:
    """The JSON name of `value`'s type (``object``, ``array``, ``string``, ``number``, ``boolean``, ``null``)."""
    if value is None:
        return JSON_NULL
    return JSON_KINDS.get(type(value), type(value).__name__)


def stream_text(*, stream: object) -> str:
    """A captured stream as text, stripped: decoded when it is bytes, empty when nothing was captured."""
    if isinstance(stream, bytes):
        return stream.decode(encoding=STREAM_ENCODING, errors=DECODE_ERRORS).strip()
    if isinstance(stream, str):
        return stream.strip()
    return ""


class GitHubForgeClient(ForgeClient):
    """The GitHub client: the open issues of a project, read with its own ``github_wrapper.py`` (design D11)."""

    FORGE: ClassVar[str] = GITHUB_FORGE

    def argv(self) -> List[str]:
        """``[sys.executable, *marker_options(), <wrapper>, "issue", "list", "--state", "open"]``, the marker options
        read now."""
        return [sys.executable, *interpreter.marker_options(), str(self.wrapper), *ISSUE_LIST_ARGUMENTS]

    def open_issues(self, *, project: Path, timeout: float) -> Tuple[IssueRecord, ...]:
        """The open issues of the project directory `project`, from one run of the wrapper there bounded by `timeout`
        seconds. Raises ``ForgeCallError`` and ``ForgeAnswerError`` as the module docstring states."""
        stdout = self.list_output(project=project, timeout=timeout)
        return parsed_answer(wrapper=self.wrapper, stdout=stdout)

    def list_output(self, *, project: Path, timeout: float) -> str:
        """The standard output of one successful ``issue list`` run of the wrapper in `project`."""
        try:
            completed = subprocess.run(  # nosec B603  # this interpreter and the project's wrapper, fixed argv, no shell
                args=self.argv(),
                cwd=project,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding=STREAM_ENCODING,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            stderr = stream_text(stream=error.stderr)
            message = TIMED_OUT.format(wrapper=self.wrapper, command=LIST_COMMAND, timeout=timeout, stderr=stderr)
            raise ForgeCallError(message=message) from error
        except UnicodeDecodeError:
            raise ForgeAnswerError(message=NOT_TEXT.format(wrapper=self.wrapper, command=LIST_COMMAND)) from None
        except OSError as error:
            kind = type(error).__name__
            message = NOT_STARTED.format(wrapper=self.wrapper, command=LIST_COMMAND, kind=kind, error=error)
            raise ForgeCallError(message=message) from error
        if completed.returncode != 0:
            stderr = stream_text(stream=completed.stderr)
            message = EXITED.format(
                wrapper=self.wrapper, command=LIST_COMMAND, exit_code=completed.returncode, stderr=stderr
            )
            raise ForgeCallError(message=message)
        return str(completed.stdout)


def parsed_answer(*, wrapper: Path, stdout: str) -> Tuple[IssueRecord, ...]:
    """The ``IssueRecord`` of each entry of the wrapper's answer `stdout`, in answer order; ``ForgeAnswerError``
    naming the entry's index and the field when the answer is not the list design D11 reads."""
    try:
        answer: object = json.loads(s=stdout)
    except (ValueError, RecursionError):
        # An integer over the interpreter's digit limit and nesting past the recursion limit included; the error
        # holds the answer, so it is not chained.
        raise ForgeAnswerError(message=NOT_JSON.format(wrapper=wrapper, command=LIST_COMMAND)) from None
    if not isinstance(answer, list):
        raise ForgeAnswerError(
            message=NOT_A_LIST.format(wrapper=wrapper, command=LIST_COMMAND, kind=json_kind(value=answer))
        )
    return tuple(issue_record(wrapper=wrapper, index=index, entry=entry) for index, entry in enumerate(answer))


def entry_refusal(*, wrapper: Path, index: int, problem: str) -> ForgeAnswerError:
    """The refusal of the answer's entry `index` for `problem`."""
    return ForgeAnswerError(
        message=ENTRY_PROBLEM.format(wrapper=wrapper, index=index, command=LIST_COMMAND, problem=problem)
    )


def entry_problem(*, entry: Dict[str, Any]) -> Optional[str]:
    """What makes the answer object `entry` no issue the client reads, the first field in field order; None when it
    is one."""
    for field in (FIELD_NUMBER, *NAME_FIELDS, FIELD_UPDATED_AT):
        if field not in entry:
            return FIELD_MISSING.format(field=field)
    number = entry[FIELD_NUMBER]
    if not isinstance(number, int) or isinstance(number, bool):
        return FIELD_NOT_INTEGER.format(field=FIELD_NUMBER, kind=json_kind(value=number))
    for field, member in NAME_FIELDS.items():
        problem = names_problem(field=field, member=member, value=entry[field])
        if problem is not None:
            return problem
    updated_at = entry[FIELD_UPDATED_AT]
    if not isinstance(updated_at, str):
        return FIELD_NOT_STRING.format(field=FIELD_UPDATED_AT, kind=json_kind(value=updated_at))
    return None


def names_problem(*, field: str, member: str, value: Any) -> Optional[str]:
    """What makes `value`, the entry's `field`, no array of objects each with a string `member`; None when it is one."""
    if not isinstance(value, list):
        return FIELD_NOT_LIST.format(field=field, kind=json_kind(value=value))
    for item, element in enumerate(value):
        if not isinstance(element, dict):
            return ITEM_NOT_OBJECT.format(item=item, field=field, kind=json_kind(value=element))
        if not isinstance(element.get(member), str):
            return ITEM_NO_STRING.format(item=item, field=field, member=member)
    return None


def issue_record(*, wrapper: Path, index: int, entry: Any) -> IssueRecord:
    """The ``IssueRecord`` of the answer's entry `index`; ``ForgeAnswerError`` naming `index` and the field when the
    entry is not an issue the client reads."""
    if not isinstance(entry, dict):
        problem: Optional[str] = ENTRY_NOT_OBJECT.format(kind=json_kind(value=entry))
    else:
        problem = entry_problem(entry=entry)
    if problem is not None:
        raise entry_refusal(wrapper=wrapper, index=index, problem=problem)
    return IssueRecord(
        number=entry[FIELD_NUMBER],
        labels=tuple(label[LABEL_NAME] for label in entry[FIELD_LABELS]),
        assignees=tuple(assignee[ASSIGNEE_LOGIN] for assignee in entry[FIELD_ASSIGNEES]),
        updated_at=entry[FIELD_UPDATED_AT],
    )


#: The client of this forge, which ``forge.select_forge`` builds (design D2).
FORGE_CLIENT: Type[ForgeClient] = GitHubForgeClient
