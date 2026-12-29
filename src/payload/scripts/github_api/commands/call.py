"""The GitHub wrapper's operation call, ``call <operation-id>`` (issue #28 design D2 to D4, issue #30 design D3 and
D5): any record a family module of ``github_api/families/`` or ``github_api/graphql_only.py`` declares, sent by its
operation ID.

The grammar (D2, and issue #46 design D1 for ``--input``)::

    python scripts/github_wrapper.py call <operation-id> [--path NAME=VALUE]... [--query NAME=VALUE]...
                                          [-f|--raw-field NAME=TEXT]... [-F|--field NAME=JSON]...
                                          [--raw-field-file NAME=PATH]... [--field-file NAME=PATH]... [--input FILE]

- ``<operation-id>``: the operation ID of the index (``issues/get``).
- ``--path NAME=VALUE``: a path parameter, as text, encoded by ``registry.expand``. When the record's path names
  ``{owner}`` or ``{repo}`` and the call gives no value for it, the value is the ``origin`` repository in
  ``.git/config``, which the entry script passes to every handler.
- ``--query NAME=VALUE``: a query parameter, as text. A name given more than once is sent once per value, in the order
  given. A name may end in ``[]``, the array spelling of ``conventions.md`` "Query strings", and is sent as written.
- ``-f/--raw-field NAME=TEXT``: a body member whose value is the string TEXT.
- ``-F/--field NAME=JSON``: a body member whose value is JSON parsed by ``json.loads``: a number, boolean, array,
  object, ``null`` or quoted string. Text that is not JSON, ``NaN`` and the infinities included, is refused, so a
  string is given quoted or with ``-f``.
- ``--raw-field-file NAME=PATH`` (issue #187 design D4): a body member whose value is the text of the file PATH names,
  read by ``text_file.read_text_file`` (UTF-8, a leading byte-order mark and one final line end dropped, every other
  character kept), so text holding quotes reaches the body as written whatever the shell does to an argument.
- ``--field-file NAME=PATH``: a body member whose value is that text parsed as ``-F`` parses its JSON.
- ``--input FILE``: the request body is the bytes of FILE, or of standard input's binary buffer when FILE is ``-``,
  sent unchanged under the record's ``content_type``. Only a record that has a ``content_type``, a body that is not
  JSON, takes it; such a record called without ``--input`` sends no body. The option's ``type``, ``read_input``, reads
  the bytes whole when the arguments are parsed; a file that cannot be read is an argparse usage error (exit 2) for
  ``--input``, before the credential is read, whose message names only the path, rendered with ``json.dumps``.

Each ``NAME=VALUE`` splits at its first ``=``. No ``=``, an empty name, and ``--field`` text that is not JSON are each
an argparse usage error (exit 2), raised by the option's ``type`` (``assignment``, ``json_member``) before the
credential is read; argparse names the option, and the message names the text before the first ``=`` (all of it when
there is none) rendered with ``json.dumps``, never a value. A file option's file that cannot be read as a file or is
not UTF-8 (``read_text_file``), and a ``--field-file`` text that is not JSON (``json_file_member``), are such a usage
error too, its message naming the name and the path, never the text of the file. A path or body name given twice
keeps its last value. The four body options share one destination, so the members keep their command-line order, and
every check below judges a file member as it judges a ``-f`` or ``-F`` one; ``body_of`` joins them into one JSON
object, or ``None`` when none was given, which sends no body. The raw body ``--input`` read goes to ``registry.send``
as its ``data``.

A GraphQL record, whose operation ID starts with ``graphql/`` (``registry.GRAPHQL_ID_PREFIX``; issue #30 design D3)::

    python scripts/github_wrapper.py call graphql/<member> [-f|--raw-field NAME=TEXT]... [-F|--field NAME=JSON]...

- ``graphql/<member>``: a record of ``github_api/graphql_only.py``, named by its mutation (``graphql/pinIssue``) or,
  for a query, by ``<Type>.<field>`` (``graphql/Repository.mergeQueue``).
- ``-f`` and ``-F``, and their file options, give the document's variables, parsed as the body members above; the
  variables are ``body_of``'s object, or ``{}`` when none was given. A mutation takes one variable, ``input``, its
  whole input object (``-F input=<JSON object>``). The ``origin`` repository is no default: the variables are exactly
  those given.
- ``--path``, ``--query``, ``--input`` (a GraphQL record has no ``content_type``) and a variable the document does not
  declare (``registry.declared_variables``; ``after`` on a record that pages a connection, which the transport sets on
  every page) are refused.

``cmd_call`` refuses, with exit 2 (``EXIT_REFUSED``) and before any request, in this order: a raw body given together
with one or more body members (``refuse_both_bodies``), in a message naming ``--input``, ``-f/--raw-field`` and
``-F/--field``, then ``--raw-field-file`` and ``--field-file``; an ID in ``GATED_OPERATIONS``, naming the
compatibility subcommand to use, or, for a record whose call commits to, creates, moves or renames a branch, creates
issues (issue #28 design D8, its exceptions row) or moves an issue into another repository (issue #30 design D5),
saying that no subcommand sends it. Then, for a REST record: an
ID no record declares (``registry.lookup``); a raw body for a record whose ``content_type`` is ``None``
(``refuse_raw_body``), in a message naming the ID and ``--input`` and saying that its body is given with ``-f``/``-F``;
once the path values are known, a record of ``DESTRUCTIVE_OPERATIONS`` (issue #79 design D1, D2: one that deletes,
moves, archives or changes the visibility of the repository, deletes a branch, tag, release, webhook, issue comment or
workflow run, writes a repository secret, or replaces an issue's label set), or one called with a body member its entry
names, in a message naming the ID, the gated members given, why, and the subcommand that sends it or that none does
(``refuse_destructive``), unless the test marker (``-X sff_test_marker``) is set and the call's ``repo``, given or the
origin's, is an ``sff-test-*`` repository (``marker_exception``, design D3); and a call that gives a path, query or
body name the record does not document or leaves a path parameter without a value, in one message naming each such
name with its kind, each missing path parameter, then the record's documented path, query and body parameters
(``check_call``). A record whose body names hold ``*`` (``registry.ANY_BODY_NAME``,
issue #14 AC-4) takes any body name; its path and query names are checked as any record's. For a GraphQL record: an
ID no record of ``graphql_only.py`` declares, or one declared twice (``registry.graphql_lookup``); a raw body, which no
GraphQL record takes (``refuse_graphql_raw_body``), in a message naming the ID and ``--input`` and saying that its
variables are given with ``-f``/``-F``; and a call that gives a ``--path`` or ``--query`` name or a variable the
document does not declare, in one message naming each such name with its kind, then the variables the document
declares (``check_graphql_call``). A refusal is logged; every name the caller gave is rendered with ``json.dumps``,
and no byte of a raw body is.

What prints (D3):

- a ``Paging.LINK`` record: every item of every page, in page order, as one JSON array (``print_json``), written once
  the last page has arrived;
- any other REST record, by its response body: nothing for an empty body; the parsed body as indented JSON
  (``print_json``) for a body that decodes as UTF-8 and parses with ``json.loads``; any other body as its bytes
  unchanged (``print_bytes``), with no line end added;
- a GraphQL record with a ``connection``: every node of every page, in page order, as one JSON array (``print_json``),
  written once the last page has arrived;
- any other GraphQL record: the response's ``data`` as indented JSON (``print_json``).

A ``GitHubAPIError`` (an HTTP error, a spent rate limit, no response, a ``.`` or ``..`` path segment, a GraphQL
response with ``errors``, a page without its connection) reaches the entry script, which logs its message and details
and exits 1.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Collection, Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

from github_api import registry
from github_api.commands._common import (
    EPHEMERAL_REPOSITORY_PREFIX,
    EXIT_REFUSED,
    FIELD_LABELS,
    marker_set,
    print_bytes,
    print_json,
)
from github_api.registry import GraphQLOperation, Paging, RestOperation
from github_api.text_file import read_text_file
from github_api.transport import Transport

CMD_CALL = "call"
ARG_OPERATION_ID = "operation_id"
METAVAR_OPERATION_ID = "operation-id"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD_SHORT = "-f"
OPTION_RAW_FIELD = "--raw-field"
OPTION_FIELD_SHORT = "-F"
OPTION_FIELD = "--field"
#: Issue #187 design D4: ``-f`` and ``-F`` with the value read from a file.
OPTION_RAW_FIELD_FILE = "--raw-field-file"
OPTION_FIELD_FILE = "--field-file"
OPTION_INPUT = "--input"
#: The ``argparse.Namespace`` attributes the options are stored under; ``-f``, ``-F`` and their file options share one.
ARG_PATH = "path"
ARG_QUERY = "query"
ARG_MEMBERS = "members"
ARG_RAW_BODY = "raw_body"
ACTION_APPEND = "append"
METAVAR_VALUE = "NAME=VALUE"
METAVAR_TEXT = "NAME=TEXT"
METAVAR_JSON = "NAME=JSON"
METAVAR_PATH = "NAME=PATH"
METAVAR_FILE = "FILE"
ASSIGNMENT_SEPARATOR = "="
#: The ``--input`` text that reads the raw body from standard input rather than from a file, as ``gh api`` spells it.
STDIN_INPUT = "-"

#: The path parameters that default to the ``origin`` repository when the call gives no value for them.
PATH_OWNER = "owner"
PATH_REPO = "repo"

KIND_PATH = "path"
KIND_QUERY = "query"
KIND_BODY = "body"
KIND_VARIABLE = "variable"
BODY_ENCODING = "utf-8"

#: The records ``call`` refuses. A record with a gated compatibility subcommand to use maps to that subcommand:
#: ``gate_merge_steward`` and ``gate_filing`` match the subcommand words, so ``call`` refuses these IDs rather than
#: reach them unjudged; the subcommand sends the record itself, but for an ID of ``GATED_NOT_SENT``. A record whose
#: call commits to, creates, moves or renames a branch, or creates issues (``campaigns/create-campaign``), maps to
#: ``None``: no subcommand sends it, so ``call`` refuses it with no alternative (issue #28 design D8, its exceptions
#: row); so does a record that moves an issue into another repository (``graphql/transferIssue``, issue #30 design D5).
GATED_OPERATIONS: Mapping[str, Optional[str]] = MappingProxyType(
    {
        "pulls/merge": "merge-pr",
        "pulls/merge-async": "merge-pr",
        "issues/create": "create-issue",
        "repos/merge": None,
        "repos/merge-upstream": None,
        "repos/rename-branch": None,
        "repos/create-or-update-file-contents": None,
        "repos/delete-file": None,
        "git/create-ref": None,
        "git/update-ref": None,
        "pulls/update-branch": None,
        "code-scanning/commit-autofix": None,
        "agent-tasks/create-task-in-repo": None,
        "agent-merge/put-agent-merge-enrollment": None,
        "agent-automations/create-repo-automation": None,
        "agent-automations/edit-repo-automation": None,
        "agent-automations/create-repo-automation-task": None,
        "codespaces/export-for-authenticated-user": None,
        "campaigns/create-campaign": None,
        "graphql/enablePullRequestAutoMerge": "merge-pr",
        "graphql/createCommitOnBranch": None,
        "graphql/revertPullRequest": None,
        "graphql/transferIssue": None,
    }
)
#: The IDs of ``GATED_OPERATIONS`` their subcommand does not send: ``merge-pr`` merges through ``pulls/merge``, never
#: through ``pulls/merge-async``, whose body can merge directly and bypass the rules (issue #32 DL-003), and never
#: turns auto-merge on, so it never sends ``graphql/enablePullRequestAutoMerge`` (issue #30 design D5).
GATED_NOT_SENT = frozenset({"pulls/merge-async", "graphql/enablePullRequestAutoMerge"})
#: The end of a refusal whose subcommand sends the refused record itself.
SENDS_IT = ", which sends it"
#: The end of a ``DESTRUCTIVE_OPERATIONS`` refusal whose entry names no subcommand.
NO_SUBCOMMAND_SENDS_IT = "no subcommand sends it"

#: Issue #79 design D1: why ``call`` refuses a record of ``DESTRUCTIVE_OPERATIONS``, as its refusal says it.
REASON_DELETES_THE_REPOSITORY = "it deletes the repository"
REASON_MOVES_THE_REPOSITORY = "it moves the repository to another owner"
REASON_CHANGES_ACCESS = "it changes who can see or change the repository"
REASON_DELETES_A_WEBHOOK = "it deletes a webhook"
REASON_DELETES_A_RELEASE = "it deletes a release"
REASON_DELETES_A_REF = "it deletes a branch or a tag"
REASON_DELETES_A_COMMENT = "it deletes a comment"
REASON_REPLACES_THE_LABEL_SET = "it replaces the issue's whole label set"
REASON_REMOVES_EVERY_LABEL = "it removes every label of the issue"
REASON_WRITES_AN_ENCRYPTED_VALUE = "it writes a secret"
REASON_DELETES_A_WORKFLOW_RUN = "it deletes a workflow run and its logs"
#: The body members that put a call of ``repos/update`` or ``issues/update`` into the class (issue #79 AC-1.2).
MEMBER_VISIBILITY = "visibility"
MEMBER_PRIVATE = "private"
MEMBER_ARCHIVED = "archived"
MEMBER_LABELS = FIELD_LABELS
#: How a refusal names the gated body members a call gave: one, or several.
BODY_MEMBER = f"{KIND_BODY} member"
BODY_MEMBERS = f"{KIND_BODY} members"


@dataclass(frozen=True)
class Destructive:
    """A record of the class: what it does (issue #79 AC-2.1's reason), the subcommand that sends it (None: none
    does), and the members that put a call of it into the class (empty: every call)."""

    reason: str
    subcommand: Optional[str] = None
    members: FrozenSet[str] = frozenset()


#: Issue #79 design D1: the records that delete, move, archive or change the visibility of the repository, delete a
#: branch, tag, release, webhook, issue comment or workflow run, write a repository secret, or replace an issue's label
#: set. ``refuse_destructive`` refuses each, or, for an entry that names members, each call that gives one of them,
#: unless the test marker is set and the call's ``repo`` starts with ``EPHEMERAL_REPOSITORY_PREFIX``
#: (``marker_exception``). Disjoint from ``GATED_OPERATIONS``, which the marker never lets through.
DESTRUCTIVE_OPERATIONS: Mapping[str, Destructive] = MappingProxyType(
    {
        "repos/delete": Destructive(reason=REASON_DELETES_THE_REPOSITORY),
        "repos/transfer": Destructive(reason=REASON_MOVES_THE_REPOSITORY),
        "repos/update": Destructive(
            reason=REASON_CHANGES_ACCESS, members=frozenset({MEMBER_VISIBILITY, MEMBER_PRIVATE, MEMBER_ARCHIVED})
        ),
        "repos/delete-webhook": Destructive(reason=REASON_DELETES_A_WEBHOOK),
        "repos/delete-release": Destructive(reason=REASON_DELETES_A_RELEASE),
        "git/delete-ref": Destructive(reason=REASON_DELETES_A_REF, subcommand="delete-remote-branch"),
        "issues/delete-comment": Destructive(reason=REASON_DELETES_A_COMMENT),
        "issues/update": Destructive(
            reason=REASON_REPLACES_THE_LABEL_SET, subcommand="update-issue", members=frozenset({MEMBER_LABELS})
        ),
        "issues/set-labels": Destructive(reason=REASON_REPLACES_THE_LABEL_SET),
        "issues/remove-all-labels": Destructive(reason=REASON_REMOVES_EVERY_LABEL),
        "actions/create-or-update-repo-secret": Destructive(reason=REASON_WRITES_AN_ENCRYPTED_VALUE),
        "actions/create-or-update-environment-secret": Destructive(reason=REASON_WRITES_AN_ENCRYPTED_VALUE),
        "agents/create-or-update-repo-secret": Destructive(reason=REASON_WRITES_AN_ENCRYPTED_VALUE),
        "codespaces/create-or-update-repo-secret": Destructive(reason=REASON_WRITES_AN_ENCRYPTED_VALUE),
        "dependabot/create-or-update-repo-secret": Destructive(reason=REASON_WRITES_AN_ENCRYPTED_VALUE),
        "actions/delete-workflow-run": Destructive(reason=REASON_DELETES_A_WORKFLOW_RUN),
    }
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Assignment:
    """One ``NAME=VALUE`` of the command line: the ``name`` before its first ``=``, and the ``value`` after it, as text
    or, for ``-F/--field``, as the JSON value the text parses to."""

    name: str
    value: Any


def _split(*, text: str) -> Tuple[str, str]:
    """``text`` cut at its first ``=`` into a name and a value; no ``=`` or an empty name raises
    ``argparse.ArgumentTypeError`` naming the name (all of ``text`` when there is no ``=``), never the value."""
    name, separator, value = text.partition(ASSIGNMENT_SEPARATOR)
    if not separator:
        raise argparse.ArgumentTypeError(f'{json.dumps(obj=name)} has no "=" between a name and its value')
    if not name:
        raise argparse.ArgumentTypeError(f'{json.dumps(obj=name)}: the name before the first "=" is empty')
    return name, value


def assignment(text: str) -> Assignment:
    """The ``type`` of ``--path``, ``--query`` and ``-f/--raw-field``: ``NAME=VALUE`` with the value as text."""
    name, value = _split(text=text)
    return Assignment(name=name, value=value)


def _refuse_constant(text: str) -> Any:
    """``json.loads``'s ``parse_constant``: ``NaN``, ``Infinity`` and ``-Infinity`` are not JSON, so each is refused."""
    raise ValueError(f"{json.dumps(obj=text)} is not a JSON value")


def json_member(text: str) -> Assignment:
    """The ``type`` of ``-F/--field``: ``NAME=JSON`` with the value parsed by ``json.loads``; text that is not JSON,
    ``NaN`` and the infinities included, raises ``argparse.ArgumentTypeError`` naming the name, never the value."""
    name, value = _split(text=text)
    try:
        parsed = json.loads(s=value, parse_constant=_refuse_constant)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f'{json.dumps(obj=name)}: the value after the first "=" is not JSON; give a string quoted or with '
            f"{OPTION_RAW_FIELD_SHORT}/{OPTION_RAW_FIELD}"
        ) from None
    return Assignment(name=name, value=parsed)


def raw_file_member(text: str) -> Assignment:
    """The ``type`` of ``--raw-field-file`` (issue #187 design D4): ``NAME=PATH`` with the text of the file PATH names
    as the value, read by ``read_text_file``, whose refusal names the path and none of the text."""
    name, path = _split(text=text)
    return Assignment(name=name, value=read_text_file(text=path))


def json_file_member(text: str) -> Assignment:
    """The ``type`` of ``--field-file`` (issue #187 design D4): ``NAME=PATH`` with the text of the file PATH names
    (``read_text_file``) parsed by ``json.loads`` as ``json_member`` parses its value; text that is not JSON, ``NaN``
    and the infinities included, raises ``argparse.ArgumentTypeError`` naming the name and the path, each rendered with
    ``json.dumps``, never the text."""
    name, path = _split(text=text)
    content = read_text_file(text=path)
    try:
        parsed = json.loads(s=content, parse_constant=_refuse_constant)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"{json.dumps(obj=name)}: the text of {json.dumps(obj=path)} is not JSON; give a string quoted or with "
            f"{OPTION_RAW_FIELD_FILE}"
        ) from None
    return Assignment(name=name, value=parsed)


def read_input(text: str) -> bytes:
    """The ``type`` of ``--input`` (issue #46 design D1): the bytes of standard input's binary buffer when ``text`` is
    ``-``, else the bytes of the file ``text`` names, read whole by ``Path.read_bytes``, which closes the file before
    it returns. An ``OSError`` raises ``argparse.ArgumentTypeError`` naming only the path, ``text`` as given rendered
    with ``json.dumps``; argparse handles no other exception type of a ``type``."""
    try:
        if text == STDIN_INPUT:
            return sys.stdin.buffer.read()
        return Path(text).read_bytes()
    except OSError:
        raise argparse.ArgumentTypeError(f"{json.dumps(obj=text)} cannot be read") from None


def body_of(*, members: Sequence[Assignment]) -> Optional[Dict[str, Any]]:
    """The request body ``members`` make: one JSON object of every member in command-line order, a name given twice
    holding its last value; ``None`` when no member was given, so no body is sent."""
    if not members:
        return None
    return {member.name: member.value for member in members}


def query_of(*, given: Sequence[Assignment]) -> Dict[str, Any]:
    """The query ``given`` makes: ``{name: value}``, or ``{name: [values in order]}`` for a name given more than once,
    which ``Transport.request`` encodes as one pair per value."""
    values: Dict[str, List[str]] = {}
    for each in given:
        values.setdefault(each.name, []).append(each.value)
    return {name: texts[0] if len(texts) == 1 else texts for name, texts in values.items()}


def refuse_gated(*, operation_id: str) -> None:
    """Refuse with ``ValueError`` every ID in ``GATED_OPERATIONS``: naming the subcommand to use and, unless the ID is
    in ``GATED_NOT_SENT``, that the subcommand sends it; or, for an ID mapped to ``None``, saying that no subcommand
    sends it."""
    if operation_id not in GATED_OPERATIONS:
        return
    subcommand = GATED_OPERATIONS[operation_id]
    refused = f"{CMD_CALL} refuses the GitHub operation {json.dumps(obj=operation_id)}"
    if subcommand is None:
        raise ValueError(f"{refused}: no subcommand sends it")
    ending = "" if operation_id in GATED_NOT_SENT else SENDS_IT
    raise ValueError(f"{refused}: use the {subcommand} subcommand{ending}")


def refuse_both_bodies(*, raw_body: Optional[bytes], members: Sequence[Assignment]) -> None:
    """Issue #46 design D1 step 1: refuse with ``ValueError`` a raw body given together with one or more body members,
    in a message naming ``--input``, ``-f/--raw-field`` and ``-F/--field``, then, in a sentence of its own,
    ``--raw-field-file`` and ``--field-file``, whose members are body members too (issue #187 design D4)."""
    if raw_body is None or not members:
        return
    raise ValueError(
        f"{CMD_CALL} refuses {OPTION_INPUT} together with {OPTION_RAW_FIELD_SHORT}/{OPTION_RAW_FIELD} or "
        f"{OPTION_FIELD_SHORT}/{OPTION_FIELD}: a raw body is the whole request body, with no body member beside it. "
        f"A member given with {OPTION_RAW_FIELD_FILE} or {OPTION_FIELD_FILE} is a body member too"
    )


def refuse_raw_body(*, operation: RestOperation, raw_body: Optional[bytes]) -> None:
    """Issue #46 design D1 step 4: refuse with ``ValueError`` a raw body for a record whose ``content_type`` is
    ``None``, whose body is JSON, in a message naming its ID and ``--input`` and saying that its body is given with
    ``-f``/``-F``."""
    if raw_body is None or operation.content_type is not None:
        return
    raise ValueError(
        f"{CMD_CALL} refuses {OPTION_INPUT} for the GitHub operation {json.dumps(obj=operation.operation_id)}: its "
        f"body is JSON, given with {OPTION_RAW_FIELD_SHORT}/{OPTION_RAW_FIELD} or {OPTION_FIELD_SHORT}/{OPTION_FIELD}"
    )


def refuse_graphql_raw_body(*, operation: GraphQLOperation, raw_body: Optional[bytes]) -> None:
    """Issue #46 design D1 (``--input`` is for exactly the records whose ``content_type`` is set) on a GraphQL record,
    which has none: refuse with ``ValueError`` a raw body, in a message naming its ID and ``--input`` and saying that
    its variables are given with ``-f``/``-F``."""
    if raw_body is None:
        return
    raise ValueError(
        f"{CMD_CALL} refuses {OPTION_INPUT} for the GitHub GraphQL record {json.dumps(obj=operation.operation_id)}: "
        f"its variables are JSON, given with {OPTION_RAW_FIELD_SHORT}/{OPTION_RAW_FIELD} or "
        f"{OPTION_FIELD_SHORT}/{OPTION_FIELD}"
    )


def path_values(*, operation: RestOperation, given: Sequence[Assignment], owner: str, repo: str) -> Dict[str, Any]:
    """The path values of the call: the given ones, a name given twice holding its last value, and ``owner`` and
    ``repo`` for a ``{owner}`` or ``{repo}`` of the record's path that the call gives no value for."""
    values: Dict[str, Any] = {each.name: each.value for each in given}
    placeholders = registry.path_parameters(operation=operation)
    for name, default in ((PATH_OWNER, owner), (PATH_REPO, repo)):
        if name in placeholders and name not in values:
            values[name] = default
    return values


def marker_exception(*, path_params: Mapping[str, Any]) -> bool:
    """Issue #79 design D3: whether the test marker is set (``marker_set``) and the call's ``repo``, given or the
    origin's (``path_values``), starts with ``EPHEMERAL_REPOSITORY_PREFIX``. ``owner`` is not judged."""
    repo = path_params.get(PATH_REPO)
    return marker_set() and isinstance(repo, str) and repo.startswith(EPHEMERAL_REPOSITORY_PREFIX)


def refuse_destructive(*, operation_id: str, path_params: Mapping[str, Any], body_names: Iterable[str]) -> None:
    """Issue #79 design D2: refuse with ``ValueError`` a record of ``DESTRUCTIVE_OPERATIONS``, in a message naming the
    ID, the gated members ``body_names`` gives (sorted), the entry's reason, and the subcommand that sends it or that
    no subcommand does; the ID and the members are rendered with ``json.dumps`` and no value of the call appears.
    Return when the ID has no entry, when its entry names members and ``body_names`` gives none of them, or when
    ``marker_exception`` holds."""
    entry = DESTRUCTIVE_OPERATIONS.get(operation_id)
    if entry is None:
        return
    given = sorted(entry.members.intersection(body_names))
    if entry.members and not given:
        return
    if marker_exception(path_params=path_params):
        return
    refused = f"{CMD_CALL} refuses the GitHub operation {json.dumps(obj=operation_id)}"
    if given:
        kind = BODY_MEMBER if len(given) == 1 else BODY_MEMBERS
        refused = f"{refused} with the {kind} {json.dumps(obj=given)}"
    ending = NO_SUBCOMMAND_SENDS_IT if entry.subcommand is None else f"use the {entry.subcommand} subcommand{SENDS_IT}"
    raise ValueError(f"{refused}: {entry.reason}; {ending}")


def _undocumented(
    *, operation: RestOperation, path_names: Collection[str], query_names: Iterable[str], body_names: Iterable[str]
) -> List[Tuple[str, List[str]]]:
    """Each kind with the given names of that kind the record does not document, sorted; a query name is compared as
    ``registry.query_name`` gives it and named as given. A record whose body names hold ``registry.ANY_BODY_NAME``
    documents every body name (issue #14 AC-4); its path and query names are still compared."""
    documented_path = registry.path_parameters(operation=operation)
    path = {name for name in path_names if name not in documented_path}
    query = {name for name in query_names if registry.query_name(name=name) not in operation.query_params}
    takes_any_body_name = registry.ANY_BODY_NAME in operation.body_params
    body = {name for name in body_names if not takes_any_body_name and name not in operation.body_params}
    return [(KIND_PATH, sorted(path)), (KIND_QUERY, sorted(query)), (KIND_BODY, sorted(body))]


def check_call(
    *, operation: RestOperation, path_names: Collection[str], query_names: Iterable[str], body_names: Iterable[str]
) -> None:
    """D4's check: refuse with ``ValueError``, in one message, every path, query or body name the record does not
    document, each with its kind, and every path parameter of the record ``path_names`` lacks; the message then names
    the record's documented path parameters (in path order), query and body parameters. A record whose body names hold
    ``*`` (``registry.ANY_BODY_NAME``) takes any body name (issue #14 AC-4); its path and query names are checked as
    any record's."""
    documented_path = list(registry.path_parameters(operation=operation))
    named = [
        f"no {kind} parameter {json.dumps(obj=names)}"
        for kind, names in _undocumented(
            operation=operation, path_names=path_names, query_names=query_names, body_names=body_names
        )
        if names
    ]
    missing = [name for name in documented_path if name not in path_names]
    problems = []
    if named:
        problems.append(f"documents {', '.join(named)}")
    if missing:
        problems.append(f"has no value for the path parameter {json.dumps(obj=missing)}")
    if not problems:
        return
    raise ValueError(
        f"The GitHub operation {json.dumps(obj=operation.operation_id)} {'; it '.join(problems)}; "
        f"its path parameters are {json.dumps(obj=documented_path)}, "
        f"its query parameters are {json.dumps(obj=sorted(operation.query_params))}, "
        f"its body parameters are {json.dumps(obj=sorted(operation.body_params))}"
    )


def check_graphql_call(
    *,
    operation: GraphQLOperation,
    path_names: Iterable[str],
    query_names: Iterable[str],
    variable_names: Iterable[str],
) -> None:
    """Issue #30 D3's check: refuse with ``ValueError``, in one message, every ``--path`` and ``--query`` name given (a
    GraphQL record documents none, #28 D4's undocumented-parameter rule), then every variable outside
    ``registry.declared_variables``, each sorted with its kind; the message then names the variables the document
    declares, in document order."""
    declared = registry.declared_variables(operation=operation)
    refused = (
        (f"{KIND_PATH} parameter", sorted(set(path_names))),
        (f"{KIND_QUERY} parameter", sorted(set(query_names))),
        (KIND_VARIABLE, sorted({name for name in variable_names if name not in declared})),
    )
    named = [f"no {kind} {json.dumps(obj=names)}" for kind, names in refused if names]
    if not named:
        return
    raise ValueError(
        f"The GitHub GraphQL record {json.dumps(obj=operation.operation_id)} takes {', '.join(named)}; "
        f"its variables are {json.dumps(obj=list(declared))}"
    )


def _given(*, args: argparse.Namespace, dest: str) -> List[Assignment]:
    """The assignments stored under ``dest``, in command-line order; none when the option was not given."""
    return list(getattr(args, dest, None) or ())


def print_body(*, body: bytes) -> None:
    """D3's ``Paging.NONE`` output: nothing for an empty body, ``print_json`` of a body that decodes as UTF-8 and
    parses as JSON, and any other body as its bytes unchanged."""
    if not body:
        return
    try:
        parsed = json.loads(s=body.decode(encoding=BODY_ENCODING))
    except ValueError:
        print_bytes(data=body)
        return
    print_json(value=parsed)


def _call_graphql(*, transport: Transport, operation_id: str, args: argparse.Namespace) -> Optional[int]:
    """Issue #30 D3's GraphQL call: a raw body beside body members (issue #46 D1 step 1), a gated ID, an ID no record
    of ``graphql_only.py`` declares once, a raw body (``refuse_graphql_raw_body``), then ``check_graphql_call``, each a
    ``ValueError`` logged and returned as ``EXIT_REFUSED`` before any request; then the record sent through
    ``registry.graphql_call`` with the ``-f``/``-F`` members as its variables, and its result printed by
    ``print_json``."""
    members = _given(args=args, dest=ARG_MEMBERS)
    raw_body: Optional[bytes] = getattr(args, ARG_RAW_BODY, None)
    try:
        refuse_both_bodies(raw_body=raw_body, members=members)
        refuse_gated(operation_id=operation_id)
        operation = registry.graphql_lookup(operation_id=operation_id)
        refuse_graphql_raw_body(operation=operation, raw_body=raw_body)
        check_graphql_call(
            operation=operation,
            path_names=[each.name for each in _given(args=args, dest=ARG_PATH)],
            query_names=[each.name for each in _given(args=args, dest=ARG_QUERY)],
            variable_names=[each.name for each in members],
        )
    except ValueError as refusal:
        logger.error("%s", refusal)
        return EXIT_REFUSED
    result = registry.graphql_call(
        transport=transport, operation_id=operation_id, variables=body_of(members=members) or {}
    )
    print_json(value=result)
    return None


def cmd_call(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> Optional[int]:
    """Send the record ``args.operation_id`` names and print its response (D2 steps 1 to 7, D3; issue #46 design D1).

    An ID starting with ``registry.GRAPHQL_ID_PREFIX`` is a GraphQL record, sent by ``_call_graphql`` (issue #30 D3),
    which takes no default from ``owner`` and ``repo``. For any other ID, the steps up to D4's check decide every
    refusal before anything is sent: a raw body beside body members, a gated ID, an ID no record declares, a raw body
    for a record whose body is JSON, then the path values (``owner`` and ``repo`` defaulted), a record of
    ``DESTRUCTIVE_OPERATIONS`` or one called with a member its entry names (``refuse_destructive``, issue #79 design
    D2), and D4's check. Each
    refusal is a ``ValueError``, logged, and the call returns ``EXIT_REFUSED``. Then the query and the body are built,
    and a ``Paging.LINK`` record goes through ``registry.pages``, any other through ``registry.send``, the raw body as
    its ``data``. A comment write (``registry.COMMENT_WRITE_OPERATIONS``, issue #97 design D2) is such a record:
    ``registry.send`` sends its ``body`` member's marked text, with the comment marker, which is not the test marker of
    ``marker_exception``, and every other path, query and body value as given.
    """
    operation_id = str(getattr(args, ARG_OPERATION_ID))
    if operation_id.startswith(registry.GRAPHQL_ID_PREFIX):
        return _call_graphql(transport=transport, operation_id=operation_id, args=args)
    query_given = _given(args=args, dest=ARG_QUERY)
    members = _given(args=args, dest=ARG_MEMBERS)
    body_names = [each.name for each in members]
    raw_body: Optional[bytes] = getattr(args, ARG_RAW_BODY, None)
    try:
        refuse_both_bodies(raw_body=raw_body, members=members)
        refuse_gated(operation_id=operation_id)
        operation = registry.lookup(operation_id=operation_id)
        refuse_raw_body(operation=operation, raw_body=raw_body)
        path_params = path_values(operation=operation, given=_given(args=args, dest=ARG_PATH), owner=owner, repo=repo)
        refuse_destructive(operation_id=operation_id, path_params=path_params, body_names=body_names)
        check_call(
            operation=operation,
            path_names=path_params,
            query_names=[each.name for each in query_given],
            body_names=body_names,
        )
    except ValueError as refusal:
        logger.error("%s", refusal)
        return EXIT_REFUSED
    query = query_of(given=query_given)
    if operation.paging == Paging.LINK:
        items = list(
            registry.pages(transport=transport, operation_id=operation_id, path_params=path_params, query=query)
        )
        print_json(value=items)
        return None
    response = registry.send(
        transport=transport,
        operation_id=operation_id,
        path_params=path_params,
        query=query,
        body=body_of(members=members),
        data=raw_body,
    )
    print_body(body=response.body)
    return None


def register(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add ``call`` to the entry script's ``subparsers``, carrying ``cmd_call`` as its ``handler``."""
    parser = subparsers.add_parser(name=CMD_CALL, help="Send any declared operation record, named by its operation ID")
    parser.set_defaults(handler=cmd_call)
    parser.add_argument(ARG_OPERATION_ID, metavar=METAVAR_OPERATION_ID, help="The operation ID, e.g. issues/get")
    parser.add_argument(
        OPTION_PATH,
        dest=ARG_PATH,
        action=ACTION_APPEND,
        default=None,
        type=assignment,
        metavar=METAVAR_VALUE,
        help="A path parameter; owner and repo default to the origin in .git/config",
    )
    parser.add_argument(
        OPTION_QUERY,
        dest=ARG_QUERY,
        action=ACTION_APPEND,
        default=None,
        type=assignment,
        metavar=METAVAR_VALUE,
        help="A query parameter; a name repeated sends each value, an array parameter is NAME[]",
    )
    parser.add_argument(
        OPTION_RAW_FIELD_SHORT,
        OPTION_RAW_FIELD,
        dest=ARG_MEMBERS,
        action=ACTION_APPEND,
        default=None,
        type=assignment,
        metavar=METAVAR_TEXT,
        help="A body member whose value is the string TEXT",
    )
    parser.add_argument(
        OPTION_FIELD_SHORT,
        OPTION_FIELD,
        dest=ARG_MEMBERS,
        action=ACTION_APPEND,
        default=None,
        type=json_member,
        metavar=METAVAR_JSON,
        help="A body member whose value is JSON: a number, boolean, array, object, null or quoted string",
    )
    parser.add_argument(
        OPTION_RAW_FIELD_FILE,
        dest=ARG_MEMBERS,
        action=ACTION_APPEND,
        default=None,
        type=raw_file_member,
        metavar=METAVAR_PATH,
        help="A body member whose value is the text of the UTF-8 file PATH, as -f sends it",
    )
    parser.add_argument(
        OPTION_FIELD_FILE,
        dest=ARG_MEMBERS,
        action=ACTION_APPEND,
        default=None,
        type=json_file_member,
        metavar=METAVAR_PATH,
        help="A body member whose value is the JSON text of the UTF-8 file PATH, as -F parses it",
    )
    parser.add_argument(
        OPTION_INPUT,
        dest=ARG_RAW_BODY,
        default=None,
        type=read_input,
        metavar=METAVAR_FILE,
        help="The request body, its bytes sent unchanged (- reads standard input); only for a body that is not JSON",
    )
