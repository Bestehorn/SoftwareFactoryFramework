"""F:issue-search: the GitLab wrapper's ``issue search`` against this run's project (issue #84, design.md D10; AC-6.1,
AC-6.2).

Every invocation goes through the product GitLab wrapper, which ``ephemeral_project.wrapper`` starts with the test
marker in the fixture clone, so every request takes the project of the clone's ``config/gitlab.json``, the run's
``bestehorn-sff-test/sff-test-<run id>``; no invocation names a project, and the search is confined to it. The one step
outside the wrapper is the branch push, the support module's ``push_branch`` as it is.

The module-scoped fixture ``search_backlog`` creates, as ``forge_subcommands.py`` does, with ``label create``, ``issue
create``, ``issue comment``, ``issue close`` and ``mr create``:

- the label ``forge-search-label``;
- issue A, its title holding the title word, carrying that label;
- a note on A holding the comment word, which A's title and description lack; its ``id`` is recorded, and its web URL
  is ``<A's web_url>#note_<id>`` (D5). The ``body`` ``issue comment`` answers is the marked text of the given body: the
  body, a blank line and the comment marker ``<!-- software-factory-framework -->`` (issue #97, design.md D1), this
  module's literals; the comment hits still find the note by the comment word of its given body (issue #97 UB-6);
- issue B, its title holding the closed word, then closed;
- a merge request titled with the merge-request word, from the branch ``forge-search-pull-request``, one commit off the
  seed pushed by ``push_branch``; it is not merged.

Each role's word is a fixed word of letters only, none of them a prefix of another, and holding a letter past ``f``, so
neither the seed nor the run id (digits, lowercase hex and ``-``) holds one; the quote-bearing issue of issue #187's
case has three, ``FIRST_WORD``, ``SECOND_WORD`` and ``THIRD_WORD``, in its title in that order, one space apart, and no
other text of the run holds any of them. Every document ``issue search`` prints has exactly the keys ``query``,
``hits`` and ``cut``, in that order (issue #187 design.md D6, AC-4.1, AC-4.3), ``query`` a string. The cases, in this
order:

- ``issue search <comment word>``: a comment hit on A naming the note's ``id`` and web URL, exit 0 (AC-6.1);
- ``issue search <closed word>``: the item hit of B, ``state`` ``closed``;
- ``issue search <merge-request word> --kind pr``: the item hit of the merge request, ``kind`` ``pr``;
- ``issue search <comment word>`` with each filter alone gives AC-6.1's comment hit, exit 0: ``--label
  forge-search-label``; ``--author`` with the token's own username (``call
  software-supply-chain-security#as-a-regular-user-1``), which is A's author; ``--created-from`` and ``--created-to``,
  each A's own ``created_at``, so the inclusive ends compare no clock;
- ``issue search "<seed subject>" --kind commit``, the subject the first line of the seed's ``message`` (``call
  create#retrieve-a-commit`` on ``seed_sha``): the commit hit of ``seed_sha``, its ``url`` the record's ``web_url``;
- issue #187 (design.md "End-to-end check"; AC-1.1, AC-1.5, AC-2.1, AC-2.2, AC-4.1, AC-4.3), the free text crossing
  no argv: in pytest's ``tmp_path``, written with ``Path.write_bytes``, a title file holding a byte-order mark, the
  title (``QUOTED_TITLE``: ``"``, ``'``, a backtick, ``$``, a backslash, then the three words) and CR LF, and a
  description file holding a byte-order mark, the description (``QUOTED_DESCRIPTION``, the same characters) and LF;
  ``issue create --title-file <title file> --description-file <description file>``; ``issue show <iid>`` reads back
  the title and the description character for character; then ``issue search --phrase '<first word> <second
  word>'``, its argv holding no ``"``, prints the new issue's item hit, ``matched`` ``title_or_body``, in a document
  whose ``query`` is the two words enclosed in ``"``; then, with no wait, ``issue search --phrase '<first word> <third
  word>'``, a pair adjacent nowhere in the run, exits 10 and prints exactly ``{"query": <the pair in quotes>, "hits":
  [], "cut": []}``, where a word search would print the issue: GitLab's search requires a quoted term's words
  adjacent (issue #187 design.md D6, DL-015);
- last, with no wait: ``issue search <absent word>`` exits 10 and prints exactly ``{"query": "<absent word>", "hits":
  [], "cut": []}`` (issue #187 AC-4.3, UB-3).

Each case but the last runs through a bounded wait (``_assert_hit``), issue #187's second search excepted, which runs
once its first has found the issue: a ``time.monotonic`` deadline and a pause between tries, as the support module's
``fetch_seed`` and ``wait_until_checked`` poll. Exit 10, or exit 0 without the awaited hit, is tried again; any other
exit fails at once; at the deadline the case fails and shows the last document. The hit found is then compared whole,
its nine keys (D8) against what the test knows in advance from the fixture's or the case's records.

Nothing is pushed to the default branch, and the pushed branch carries no ``.gitlab-ci.yml``, so
``forge_subcommands.py`` ``test_no_pipeline_has_run``, collected after this module, still holds. Everything is created
inside the run's project, which the session's teardown deletes; the token's scope ``api`` covers every invocation.
``push_branch`` is the support module's, ``sys.modules["forge_gitlab_ephemeral"]``, which ``conftest.py`` registers
when it loads ``ephemeral.py`` by path; it is read inside the fixture's body.

Run: ``python scripts/run_tests.py --workers 1 test/forge_gitlab`` (with the test credential file,
``docs/forge-suite.md``).
"""

from __future__ import annotations

import logging
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Sequence

import pytest

logger = logging.getLogger(__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (#10's DL-005).
SUPPORT_MODULE = "forge_gitlab_ephemeral"

WRAPPER_EXIT_OK = 0
ARGUMENT_SEPARATOR = " "

# The product GitLab wrapper's subcommands and their options (src/payload/scripts/gitlab_api/commands/).
LABEL_GROUP = "label"
ISSUE_GROUP = "issue"
MR_GROUP = "mr"
ACTION_CREATE = "create"
ACTION_COMMENT = "comment"
ACTION_CLOSE = "close"
ACTION_SEARCH = "search"
ACTION_SHOW = "show"
CMD_CALL = "call"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_TITLE = "--title"
OPTION_DESCRIPTION = "--description"
# Issue #187 design.md D3: ``issue create``'s title and description read from files.
OPTION_TITLE_FILE = "--title-file"
OPTION_DESCRIPTION_FILE = "--description-file"
OPTION_LABELS = "--labels"
OPTION_BODY = "--body"
OPTION_SOURCE = "--source"
OPTION_TARGET = "--target"
OPTION_PATH = "--path"
PARAMETER_ASSIGNMENT = "="

# ``issue search``'s options (design.md D3) and its exit codes (D6): 0 hits printed, 10 no hit.
OPTION_KIND = "--kind"
OPTION_LABEL = "--label"
OPTION_AUTHOR = "--author"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
#: Issue #187 design.md D6: one phrase, sent enclosed in ``"`` as one term of the search text.
OPTION_PHRASE = "--phrase"
SEARCH_EXIT_OK = 0
SEARCH_EXIT_NO_HIT = 10
#: The exits a try of the bounded wait judges; any other fails the case at once (D10).
WAITED_EXITS = (SEARCH_EXIT_OK, SEARCH_EXIT_NO_HIT)

# The records the cases read (``families/software_supply_chain_security.py`` "Users API: As a regular user" ``GET
# /user``; ``families/create.py`` "Commits API: Get a single commit") and the commit's ``:sha`` path parameter.
CURRENT_USER_RECORD = "software-supply-chain-security#as-a-regular-user-1"
COMMIT_RECORD = "create#retrieve-a-commit"
SHA_PARAMETER = "sha"

# The fields of the printed records (docs.gitlab.com/api/labels/, /api/issues/, /api/notes/, /api/merge_requests/,
# /api/users/, /api/commits/).
FIELD_NAME = "name"
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
FIELD_DESCRIPTION = "description"
FIELD_BODY = "body"
FIELD_WEB_URL = "web_url"
FIELD_CREATED_AT = "created_at"
FIELD_AUTHOR = "author"
FIELD_USERNAME = "username"
FIELD_SOURCE_BRANCH = "source_branch"
FIELD_TARGET_BRANCH = "target_branch"
FIELD_MESSAGE = "message"
GITLAB_OPENED = "opened"
GITLAB_CLOSED = "closed"

# D8's document, its three keys in their order (issue #187 design.md D6), and the keys of each hit, and the values of
# D7 and D8 the cases expect.
FIELD_QUERY = "query"
FIELD_HITS = "hits"
FIELD_CUT = "cut"
DOCUMENT_KEYS = (FIELD_QUERY, FIELD_HITS, FIELD_CUT)
KEY_KIND = "kind"
KEY_NUMBER = "number"
KEY_STATE = "state"
KEY_SHA = "sha"
KEY_TITLE = "title"
KEY_URL = "url"
KEY_MATCHED = "matched"
KEY_COMMENT_ID = "comment_id"
KEY_COMMENT_URL = "comment_url"
KIND_ISSUE = "issue"
KIND_PR = "pr"
KIND_COMMIT = "commit"
STATE_OPEN = "open"
STATE_CLOSED = "closed"
MATCHED_TITLE_OR_BODY = "title_or_body"
MATCHED_COMMENT = "comment"
MATCHED_MESSAGE = "message"
#: D5: a note's web address is its parent's ``web_url``, this anchor, then the note's ``id``.
NOTE_ANCHOR = "#note_"

# The keys each case's bounded wait awaits (D10); the hit found is then compared on all nine.
AWAITED_COMMENT_KEYS = (KEY_MATCHED, KEY_NUMBER, KEY_COMMENT_ID, KEY_COMMENT_URL)
AWAITED_ITEM_KEYS = (KEY_KIND, KEY_NUMBER)
#: Issue #187: the quote-bearing issue's item hit, matched by its title.
AWAITED_TITLE_OR_BODY_KEYS = (KEY_KIND, KEY_NUMBER, KEY_MATCHED)
AWAITED_COMMIT_KEYS = (KEY_SHA,)

# D10 "Each assertion runs through a bounded wait": the pause between two tries and the deadline, measured with
# ``time.monotonic`` from before the first try. gitlab.com allows a user 100 project search requests a minute
# (docs/api-reference/gitlab/conventions.md "GitLab.com limits that matter for an automation client"); a try without
# ``--kind`` sends three (``issues``, ``merge_requests``, ``notes``), so tries 10 seconds apart send 18 a minute. The
# deadline is the support module's mergeability wait's, ``CHECK_DEADLINE_SECONDS``.
SEARCH_PAUSE_SECONDS = 10.0
SEARCH_DEADLINE_SECONDS = 180.0

# What the fixture creates (D10): the label, the branch, and the texts, each naming the run; each role's word is fixed,
# of letters only, a prefix of no other, and holds a letter past ``f``, so neither the seed nor the run id holds it.
SEARCH_LABEL = "forge-search-label"
LABEL_COLOR = "#1F75CB"
SEARCH_BRANCH = "forge-search-pull-request"
TITLE_WORD = "quetzalpivot"
COMMENT_WORD = "wombatlantern"
CLOSED_WORD = "yarrowjunket"
MERGE_REQUEST_WORD = "kumquatgondola"
ABSENT_WORD = "zymurgyvortex"
COMMENTED_TITLE = "Forge search issue {word} of run {run_id}"
COMMENTED_DESCRIPTION = "The description of the forge search issue of run {run_id}."
COMMENT_BODY = "The forge search note {word} of run {run_id}."
# Issue #97 (design.md D1): the comment marker and the separator before it, this module's own literals, never read from
# the code under test; the marked text of a note body ``T`` is ``T + MARKER_SEPARATOR + COMMENT_MARKER``.
COMMENT_MARKER = "<!-- software-factory-framework -->"
MARKER_SEPARATOR = "\n\n"
CLOSED_TITLE = "Forge search closed issue {word} of run {run_id}"
MERGE_REQUEST_TITLE = "Forge search merge request {word} of run {run_id}"

# Issue #187 (design.md "End-to-end check" steps 1 to 4): the quote-bearing issue's three words, in its title in this
# order, one space apart, under the role-word rule above, and its texts, written to files with ``Path.write_bytes``.
# ``QUOTE_BEARING_TEXT`` holds ``"``, ``'``, a backtick, ``$`` and a backslash; the title adds the three words after it.
# Each file holds a byte-order mark and its text, the title file then CR LF and the description file LF, which the
# file options drop (AC-2.2).
FIRST_WORD = "lynxmarigold"
SECOND_WORD = "ospreynutmeg"
THIRD_WORD = "pumicethimble"
QUOTE_BEARING_TEXT = "\"double\" 'single' `backtick` $dollar back\\slash"
QUOTED_TITLE = "Forge search quote-bearing issue of run {run_id}: {text} {first} {second} {third}"
QUOTED_DESCRIPTION = "The description of the quote-bearing issue of run {run_id}: {text}."
TEXT_ENCODING = "utf-8"
BYTE_ORDER_MARK = "\ufeff"
CR_LF = "\r\n"
LF = "\n"
TITLE_FILE_NAME = "quoted-title.txt"
DESCRIPTION_FILE_NAME = "quoted-description.txt"
# The phrases of the two searches (no ``"`` in either, AC-1.5): two adjacent words of the title, and two words of it
# that are adjacent nowhere in the run; the ``query`` the document echoes for each is the phrase enclosed in ``"``
# (issue #187 design.md D6 ``search_text``).
WORD_SEPARATOR = " "
PHRASE_QUOTE = '"'
ADJACENT_PHRASE = FIRST_WORD + WORD_SEPARATOR + SECOND_WORD
APART_PHRASE = FIRST_WORD + WORD_SEPARATOR + THIRD_WORD

#: D10: each filter given alone with the comment word.
FILTER_OPTIONS = (OPTION_LABEL, OPTION_AUTHOR, OPTION_CREATED_FROM, OPTION_CREATED_TO)


@dataclass(frozen=True)
class CreatedItem:
    """An issue or merge request the fixture created: its ``iid``, ``title`` and ``web_url``, as its creation answered
    them."""

    iid: int
    title: str
    web_url: str


@dataclass(frozen=True)
class SearchBacklog:
    """What ``search_backlog`` created: issue A (``commented``) with its ``created_at`` and its author's username, the
    note on it with its ``id`` and web URL, the closed issue B, and the merge request."""

    commented: CreatedItem
    created_at: str
    author: str
    comment_id: int
    comment_url: str
    closed: CreatedItem
    merge_request: CreatedItem


def _support() -> ModuleType:
    """The GitLab forge suite's support module ``ephemeral.py``, as ``conftest.py`` registered its by-path load."""
    module = sys.modules.get(SUPPORT_MODULE)
    assert module is not None, f"no {SUPPORT_MODULE} in sys.modules: conftest.py did not load ephemeral.py"
    return module


def _record(*, project: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product GitLab wrapper printed for ``arguments``, run in the clone; an exit other than 0
    fails the test with the wrapper's standard error."""
    invocation = project.wrapper.run(arguments=list(arguments))
    command = ARGUMENT_SEPARATOR.join(arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{command}` exited {invocation.returncode}, not {WRAPPER_EXIT_OK}: {invocation.stderr.strip()}"
    )
    answer = invocation.json()
    assert isinstance(answer, dict), f"`{command}` printed no JSON object: {answer!r}"
    return answer


def _view(*, record: Mapping[str, Any], fields: Sequence[str]) -> Dict[str, Any]:
    """The values ``record`` holds for ``fields`` (``None`` for a key it lacks)."""
    return {field: record.get(field) for field in fields}


def _integer(*, record: Mapping[str, Any], field: str, what: str) -> int:
    """The integer ``field`` of ``record``, the created ``what``."""
    value = record.get(field)
    assert isinstance(value, int) and not isinstance(value, bool), (
        f"the created {what} has no integer {field}: {record}"
    )
    return value


def _text(*, record: Mapping[str, Any], field: str, what: str) -> str:
    """The non-empty text ``field`` of ``record``, the created ``what``."""
    value = record.get(field)
    assert isinstance(value, str) and value, f"the created {what} has no {field} text: {record}"
    return value


def _created_item(*, record: Mapping[str, Any], what: str) -> CreatedItem:
    """The ``iid``, ``title`` and ``web_url`` of a created issue or merge request ``record``."""
    return CreatedItem(
        iid=_integer(record=record, field=FIELD_IID, what=what),
        title=_text(record=record, field=FIELD_TITLE, what=what),
        web_url=_text(record=record, field=FIELD_WEB_URL, what=what),
    )


def _create_issue(
    *, project: Any, arguments: Sequence[str], title: str, labels: List[str], what: str
) -> Mapping[str, Any]:
    """``issue create`` with ``arguments`` after the group and action; the record, asserted to be open with ``title``
    and ``labels``."""
    created = _record(project=project, arguments=[ISSUE_GROUP, ACTION_CREATE, *arguments])
    expected = {FIELD_TITLE: title, FIELD_STATE: GITLAB_OPENED, FIELD_LABELS: labels}
    assert _view(record=created, fields=list(expected)) == expected, f"the created {what} is {created}"
    return created


@pytest.fixture(scope="module")
def search_backlog(ephemeral_project: Any) -> SearchBacklog:
    """D10's items in the run's project: the label, issue A carrying it, the note on A, the closed issue B, and the
    merge request of the pushed branch ``forge-search-pull-request``, not merged."""
    project = ephemeral_project
    run_id = project.run_id

    label = _record(
        project=project, arguments=[LABEL_GROUP, ACTION_CREATE, OPTION_NAME, SEARCH_LABEL, OPTION_COLOR, LABEL_COLOR]
    )
    assert label.get(FIELD_NAME) == SEARCH_LABEL, f"the created label is {label}"

    commented_title = COMMENTED_TITLE.format(word=TITLE_WORD, run_id=run_id)
    commented_record = _create_issue(
        project=project,
        arguments=[
            OPTION_TITLE,
            commented_title,
            OPTION_DESCRIPTION,
            COMMENTED_DESCRIPTION.format(run_id=run_id),
            OPTION_LABELS,
            SEARCH_LABEL,
        ],
        title=commented_title,
        labels=[SEARCH_LABEL],
        what="issue A",
    )
    commented = _created_item(record=commented_record, what="issue A")
    author = commented_record.get(FIELD_AUTHOR)
    username = author.get(FIELD_USERNAME) if isinstance(author, dict) else None
    assert isinstance(username, str) and username, f"the created issue A names no author username: {commented_record}"

    body = COMMENT_BODY.format(word=COMMENT_WORD, run_id=run_id)
    marked = body + MARKER_SEPARATOR + COMMENT_MARKER
    note = _record(project=project, arguments=[ISSUE_GROUP, ACTION_COMMENT, str(commented.iid), OPTION_BODY, body])
    assert note.get(FIELD_BODY) == marked, (
        f"the note posted on issue #{commented.iid} is {note}, its {FIELD_BODY} not the marked text {marked!r}"
    )
    comment_id = _integer(record=note, field=FIELD_ID, what="note on issue A")

    closed_title = CLOSED_TITLE.format(word=CLOSED_WORD, run_id=run_id)
    closed = _created_item(
        record=_create_issue(
            project=project, arguments=[OPTION_TITLE, closed_title], title=closed_title, labels=[], what="issue B"
        ),
        what="issue B",
    )
    shut = {FIELD_IID: closed.iid, FIELD_STATE: GITLAB_CLOSED}
    closing = _record(project=project, arguments=[ISSUE_GROUP, ACTION_CLOSE, str(closed.iid)])
    assert _view(record=closing, fields=list(shut)) == shut, f"issue #{closed.iid} after `{ACTION_CLOSE}` is {closing}"

    pushed = _support().push_branch(git=project.git, default_branch=project.default_branch, branch=SEARCH_BRANCH)
    assert isinstance(pushed, str) and pushed, f"push_branch answered no commit for {SEARCH_BRANCH}: {pushed!r}"
    assert pushed != project.seed_sha, f"the commit pushed on {SEARCH_BRANCH} is the seed {project.seed_sha} itself"

    merge_request_title = MERGE_REQUEST_TITLE.format(word=MERGE_REQUEST_WORD, run_id=run_id)
    opened = _record(
        project=project,
        arguments=[
            MR_GROUP,
            ACTION_CREATE,
            OPTION_SOURCE,
            SEARCH_BRANCH,
            OPTION_TARGET,
            project.default_branch,
            OPTION_TITLE,
            merge_request_title,
        ],
    )
    expected = {
        FIELD_SOURCE_BRANCH: SEARCH_BRANCH,
        FIELD_TARGET_BRANCH: project.default_branch,
        FIELD_TITLE: merge_request_title,
        FIELD_STATE: GITLAB_OPENED,
    }
    assert _view(record=opened, fields=list(expected)) == expected, f"the created merge request is {opened}"

    return SearchBacklog(
        commented=commented,
        created_at=_text(record=commented_record, field=FIELD_CREATED_AT, what="issue A"),
        author=username,
        comment_id=comment_id,
        comment_url=commented.web_url + NOTE_ANCHOR + str(comment_id),
        closed=closed,
        merge_request=_created_item(record=opened, what="merge request"),
    )


def _search_arguments(*, query: str, options: Sequence[str] = ()) -> List[str]:
    """``issue search <query>`` and ``options``."""
    return [ISSUE_GROUP, ACTION_SEARCH, query, *options]


def _phrase_arguments(*, phrase: str) -> List[str]:
    """``issue search --phrase <phrase>``, no ``QUERY`` (issue #187 design.md D6)."""
    return [ISSUE_GROUP, ACTION_SEARCH, OPTION_PHRASE, phrase]


def _quoted(*, phrase: str) -> str:
    """``phrase`` enclosed in ``"``, the search text and ``query`` of a search given ``--phrase <phrase>`` alone."""
    return PHRASE_QUOTE + phrase + PHRASE_QUOTE


def _no_hit_document(*, query: str) -> Dict[str, Any]:
    """D10 and issue #187 AC-4.3: the document of a search that finds nothing, exactly, ``query`` its search text."""
    return {FIELD_QUERY: query, FIELD_HITS: [], FIELD_CUT: []}


def _printed_hits(*, document: Any, command: str) -> List[Mapping[str, Any]]:
    """The hits of D8's document ``document``, asserted to be ``{"query": "<text>", "hits": [...], "cut": [...]}``
    with an object per hit."""
    assert isinstance(document, dict) and tuple(document) == DOCUMENT_KEYS, (
        f"`{command}` printed no document of the keys {list(DOCUMENT_KEYS)}: {document!r}"
    )
    assert isinstance(document[FIELD_QUERY], str), f"`{command}` printed no {FIELD_QUERY} text: {document!r}"
    hits = document[FIELD_HITS]
    assert isinstance(hits, list) and all(isinstance(hit, dict) for hit in hits), (
        f"`{command}` printed no list of hit objects: {document!r}"
    )
    assert isinstance(document[FIELD_CUT], list), f"`{command}` printed no cut list: {document!r}"
    return hits


def _assert_hit(
    *, project: Any, arguments: Sequence[str], expected: Mapping[str, Any], awaited: Sequence[str]
) -> Dict[str, Any]:
    """D10's bounded wait: runs ``arguments`` until it exits 0 with a hit whose ``awaited`` keys hold ``expected``'s
    values, then asserts that hit equals ``expected`` on all its keys; returns the document it is printed in.

    Exit 10, or exit 0 without the awaited hit, is tried again ``SEARCH_PAUSE_SECONDS`` later (``time.sleep``); any
    other exit, or exit 10 with a hit printed, fails at once with the wrapper's standard error; a hit still not printed
    ``SEARCH_DEADLINE_SECONDS`` after the first try began (``time.monotonic``) fails with the last document.
    """
    command = ARGUMENT_SEPARATOR.join(arguments)
    wanted = _view(record=expected, fields=awaited)
    deadline = time.monotonic() + SEARCH_DEADLINE_SECONDS
    while True:
        invocation = project.wrapper.run(arguments=list(arguments))
        code = invocation.returncode
        assert code in WAITED_EXITS, (
            f"`{command}` exited {code}, neither {SEARCH_EXIT_OK} nor {SEARCH_EXIT_NO_HIT}: {invocation.stderr.strip()}"
        )
        document = invocation.json()
        hits = _printed_hits(document=document, command=command)
        assert code == SEARCH_EXIT_OK or not hits, f"`{command}` exited {code} and printed hits: {document!r}"
        found = [hit for hit in hits if _view(record=hit, fields=awaited) == wanted]
        if code == SEARCH_EXIT_OK and found:
            assert found[0] == dict(expected), f"`{command}` printed the hit {found[0]}, not {dict(expected)}"
            return dict(document)
        assert time.monotonic() < deadline, (
            f"`{command}` printed no hit holding {wanted} {SEARCH_DEADLINE_SECONDS:g} seconds after the first try; it "
            f"last exited {code} and printed {document!r}"
        )
        logger.debug("`%s` exited %s without a hit holding %s; searching again", command, code, wanted)
        time.sleep(SEARCH_PAUSE_SECONDS)


def _comment_hit(*, backlog: SearchBacklog) -> Dict[str, Any]:
    """AC-6.1's comment hit: the note on issue A, with A's number, state, title and URL (D8)."""
    return {
        KEY_KIND: KIND_ISSUE,
        KEY_NUMBER: backlog.commented.iid,
        KEY_STATE: STATE_OPEN,
        KEY_SHA: None,
        KEY_TITLE: backlog.commented.title,
        KEY_URL: backlog.commented.web_url,
        KEY_MATCHED: MATCHED_COMMENT,
        KEY_COMMENT_ID: backlog.comment_id,
        KEY_COMMENT_URL: backlog.comment_url,
    }


def _item_hit(*, kind: str, item: CreatedItem, state: str) -> Dict[str, Any]:
    """The item hit of ``item``, matched by its title, its ``state`` in D7's vocabulary (D8)."""
    return {
        KEY_KIND: kind,
        KEY_NUMBER: item.iid,
        KEY_STATE: state,
        KEY_SHA: None,
        KEY_TITLE: item.title,
        KEY_URL: item.web_url,
        KEY_MATCHED: MATCHED_TITLE_OR_BODY,
        KEY_COMMENT_ID: None,
        KEY_COMMENT_URL: None,
    }


def _token_username(*, project: Any) -> str:
    """The token's own username, ``call software-supply-chain-security#as-a-regular-user-1`` (``GET /user``)."""
    user = _record(project=project, arguments=[CMD_CALL, CURRENT_USER_RECORD])
    username = user.get(FIELD_USERNAME)
    assert isinstance(username, str) and username, f"`{CMD_CALL} {CURRENT_USER_RECORD}` answered no username: {user}"
    return username


def _filter_value(*, option: str, project: Any, backlog: SearchBacklog) -> str:
    """The value D10 gives ``option``: the label; the token's own username, asserted to be issue A's author; A's own
    ``created_at`` for either created end."""
    if option == OPTION_LABEL:
        return SEARCH_LABEL
    if option == OPTION_AUTHOR:
        username = _token_username(project=project)
        assert username == backlog.author, f"issue A's author is {backlog.author!r}, not the token's user {username!r}"
        return username
    return backlog.created_at


def _assert_no_hit(*, project: Any, arguments: Sequence[str], query: str) -> None:
    """With no wait: ``arguments`` exits 10 and prints exactly ``_no_hit_document`` of ``query``, its keys in
    ``DOCUMENT_KEYS``' order (D10; issue #187 AC-4.3)."""
    command = ARGUMENT_SEPARATOR.join(arguments)
    invocation = project.wrapper.run(arguments=list(arguments))
    assert invocation.returncode == SEARCH_EXIT_NO_HIT, (
        f"`{command}` exited {invocation.returncode}, not {SEARCH_EXIT_NO_HIT}, printing {invocation.stdout.strip()}: "
        f"{invocation.stderr.strip()}"
    )
    document = invocation.json()
    expected = _no_hit_document(query=query)
    assert document == expected and tuple(document) == DOCUMENT_KEYS, (
        f"`{command}` printed {document!r}, not exactly {expected}"
    )


def _quote_bearing_issue(*, project: Any, directory: Path) -> CreatedItem:
    """Issue #187 steps 1 to 3: the title and description files written in ``directory`` with ``Path.write_bytes``,
    the issue created from them with ``issue create --title-file <title file> --description-file <description file>``,
    and its title and description read back with ``issue show <iid>``, each asserted equal to the text written,
    character for character (AC-2.1, AC-2.2): the created issue."""
    run_id = project.run_id
    title = QUOTED_TITLE.format(
        run_id=run_id, text=QUOTE_BEARING_TEXT, first=FIRST_WORD, second=SECOND_WORD, third=THIRD_WORD
    )
    description = QUOTED_DESCRIPTION.format(run_id=run_id, text=QUOTE_BEARING_TEXT)
    title_file = directory / TITLE_FILE_NAME
    title_file.write_bytes(data=(BYTE_ORDER_MARK + title + CR_LF).encode(encoding=TEXT_ENCODING))
    description_file = directory / DESCRIPTION_FILE_NAME
    description_file.write_bytes(data=(BYTE_ORDER_MARK + description + LF).encode(encoding=TEXT_ENCODING))
    what = "quote-bearing issue"
    created = _create_issue(
        project=project,
        arguments=[OPTION_TITLE_FILE, str(title_file), OPTION_DESCRIPTION_FILE, str(description_file)],
        title=title,
        labels=[],
        what=what,
    )
    item = _created_item(record=created, what=what)
    shown = {FIELD_IID: item.iid, FIELD_TITLE: title, FIELD_DESCRIPTION: description}
    read = _record(project=project, arguments=[ISSUE_GROUP, ACTION_SHOW, str(item.iid)])
    assert _view(record=read, fields=list(shown)) == shown, (
        f"the {what} #{item.iid} reads back as {_view(record=read, fields=list(shown))!r}, not {shown!r}"
    )
    return item


def test_a_comment_only_match_prints_its_comment_hit(ephemeral_project: Any, search_backlog: SearchBacklog) -> None:
    _assert_hit(
        project=ephemeral_project,
        arguments=_search_arguments(query=COMMENT_WORD),
        expected=_comment_hit(backlog=search_backlog),
        awaited=AWAITED_COMMENT_KEYS,
    )


def test_a_closed_issue_prints_its_closed_hit(ephemeral_project: Any, search_backlog: SearchBacklog) -> None:
    _assert_hit(
        project=ephemeral_project,
        arguments=_search_arguments(query=CLOSED_WORD),
        expected=_item_hit(kind=KIND_ISSUE, item=search_backlog.closed, state=STATE_CLOSED),
        awaited=AWAITED_ITEM_KEYS,
    )


def test_the_pr_kind_prints_the_merge_request_hit(ephemeral_project: Any, search_backlog: SearchBacklog) -> None:
    _assert_hit(
        project=ephemeral_project,
        arguments=_search_arguments(query=MERGE_REQUEST_WORD, options=[OPTION_KIND, KIND_PR]),
        expected=_item_hit(kind=KIND_PR, item=search_backlog.merge_request, state=STATE_OPEN),
        awaited=AWAITED_ITEM_KEYS,
    )


@pytest.mark.parametrize(argnames="option", argvalues=FILTER_OPTIONS)
def test_each_filter_alone_keeps_the_comment_hit(
    ephemeral_project: Any, search_backlog: SearchBacklog, option: str
) -> None:
    value = _filter_value(option=option, project=ephemeral_project, backlog=search_backlog)
    _assert_hit(
        project=ephemeral_project,
        arguments=_search_arguments(query=COMMENT_WORD, options=[option, value]),
        expected=_comment_hit(backlog=search_backlog),
        awaited=AWAITED_COMMENT_KEYS,
    )


def test_the_commit_kind_prints_the_seed_commit_hit(ephemeral_project: Any) -> None:
    seed = ephemeral_project.seed_sha
    commit = _record(
        project=ephemeral_project,
        arguments=[CMD_CALL, COMMIT_RECORD, OPTION_PATH, SHA_PARAMETER + PARAMETER_ASSIGNMENT + seed],
    )
    assert commit.get(FIELD_ID) == seed, f"`{CMD_CALL} {COMMIT_RECORD}` of the seed {seed} answered {commit}"
    message = _text(record=commit, field=FIELD_MESSAGE, what="seed commit")
    subject = message.splitlines()[0]
    assert subject.strip(), f"the seed {seed}'s message starts with an empty line: {message!r}"
    _assert_hit(
        project=ephemeral_project,
        arguments=_search_arguments(query=subject, options=[OPTION_KIND, KIND_COMMIT]),
        expected={
            KEY_KIND: KIND_COMMIT,
            KEY_NUMBER: None,
            KEY_STATE: None,
            KEY_SHA: seed,
            KEY_TITLE: subject,
            KEY_URL: _text(record=commit, field=FIELD_WEB_URL, what="seed commit"),
            KEY_MATCHED: MATCHED_MESSAGE,
            KEY_COMMENT_ID: None,
            KEY_COMMENT_URL: None,
        },
        awaited=AWAITED_COMMIT_KEYS,
    )


def test_quote_bearing_text_and_a_phrase_cross_no_argv(ephemeral_project: Any, tmp_path: Path) -> None:
    """Issue #187 (design.md "End-to-end check"; AC-1.1, AC-1.5, AC-2.1, AC-2.2, AC-4.1, AC-4.3): a title and a
    description holding ``"``, ``'``, a backtick, ``$`` and a backslash, handed over in files, read back character for
    character; ``issue search --phrase '<first word> <second word>'`` prints the new issue's item hit with that phrase
    in ``"`` as its ``query``; ``issue search --phrase '<first word> <third word>'``, a pair adjacent nowhere in the
    run, exits 10 with no hit; neither argv holds a ``"``."""
    item = _quote_bearing_issue(project=ephemeral_project, directory=tmp_path)
    adjacent = _phrase_arguments(phrase=ADJACENT_PHRASE)
    apart = _phrase_arguments(phrase=APART_PHRASE)
    quoted = [argument for argument in [*adjacent, *apart] if PHRASE_QUOTE in argument]
    assert not quoted, f"the phrase searches' argvs {adjacent} and {apart} hold {PHRASE_QUOTE} in {quoted} (AC-1.5)"
    document = _assert_hit(
        project=ephemeral_project,
        arguments=adjacent,
        expected=_item_hit(kind=KIND_ISSUE, item=item, state=STATE_OPEN),
        awaited=AWAITED_TITLE_OR_BODY_KEYS,
    )
    query = _quoted(phrase=ADJACENT_PHRASE)
    assert document[FIELD_QUERY] == query, (
        f"`{ARGUMENT_SEPARATOR.join(adjacent)}` printed the {FIELD_QUERY} {document[FIELD_QUERY]!r}, not {query!r}: "
        f"{document!r}"
    )
    _assert_no_hit(project=ephemeral_project, arguments=apart, query=_quoted(phrase=APART_PHRASE))


def test_a_query_nothing_matches_exits_10_with_an_empty_document(ephemeral_project: Any) -> None:
    _assert_no_hit(project=ephemeral_project, arguments=_search_arguments(query=ABSENT_WORD), query=ABSENT_WORD)
