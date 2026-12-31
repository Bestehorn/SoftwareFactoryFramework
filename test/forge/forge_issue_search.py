"""F:issue_search (issue #84, design.md D10; AC-6.1, AC-6.2): the product wrapper's ``issue search`` against this run's
repository on github.com.

Everything goes through the product wrapper, which ``ephemeral_repository.wrapper`` starts with the test marker in the
fixture clone, so every record targets the clone's ``origin``, the run's ``sff-test-<run id>`` repository, and the
verb's ``repo:`` qualifier confines every search to it. The one step that is not the wrapper is the branch push: git in
the clone, through the support module's ``push_branch`` (``test/forge/ephemeral.py``), read from
``sys.modules["forge_ephemeral"]`` inside the fixture's body (DL-005). The support module's ``create_issue`` and
``create_pull_request`` send every ``create-issue`` and ``create-pr`` of this module through the wrapper (issue #215
AC-7).

The module-scoped fixture ``search_backlog`` makes what the cases search, as ``forge_subcommands.py`` makes its round
trips, and records what the cases know in advance:

- the label ``forge-search-label`` (``call issues/create-label``), distinct from ``forge_subcommands.py``'s
  ``forge-label``;
- issue A (``create-issue --labels``), its title holding ``TITLE_WORD``, carrying the label;
- a comment on A (``comment-issue``) holding ``COMMENT_WORD``, which A's title and body lack; its ``id`` and
  ``html_url`` are recorded. The wrapper stores its marked text (issue #97 AC-4.1), ``COMMENT_BODY``, a blank line and
  the comment marker ``<!-- software-factory-framework -->``, which this module writes itself
  (``MARKED_COMMENT_BODY``); the marker holds no role word, so the comment cases still find the comment by
  ``COMMENT_WORD``, a word of its given body (UB-6);
- issue B (``create-issue``), its title holding ``CLOSED_WORD``, then closed (``update-issue --state closed``);
- the branch ``forge-search-pull-request`` (distinct from ``forge-pull-request``), one commit off the seed, pushed with
  ``push_branch``, the clone back on the seed after it; then the pull request from it (``create-pr``), its title
  holding ``PULL_REQUEST_WORD``, never merged;
- the token's own login (``call users/get-authenticated``) and the seed commit (``call repos/get-commit``), the first
  line of whose message is the commit case's query.

Each role has a fixed, letter-only word that only its role's text holds: no seed, other title, body, comment, branch
file or commit message of the run holds it, and ``ABSENT_WORD`` is written nowhere. The quote-bearing issue of issue
#187's case has three, ``FIRST_WORD``, ``SECOND_WORD`` and ``THIRD_WORD``, in its title in that order, one space apart.

Every document ``issue search`` prints has exactly the keys ``query``, ``hits`` and ``cut``, in that order (issue #187
design.md D6, AC-4.1, AC-4.3), ``query`` a string. The cases, in this order, each but the last through
``_await_hit``'s bounded wait for GitHub's search index (exit 10, or exit 0 without the awaited hit, searches again
``SEARCH_PAUSE_SECONDS`` later until ``SEARCH_DEADLINE_SECONDS`` after the first try, when the case fails showing the
last document; any other exit fails at once). Once the awaited hit is printed, it must hold D8's nine keys in order and
equal the hit the fixture or the case expects:

- ``issue search <COMMENT_WORD>``: the comment hit of A, ``matched`` ``comment``, the comment's id and web URL, exit 0
  (AC-6.1);
- ``issue search '"comment <COMMENT_WORD>"'`` (issue #159 AC-1, AC-2, UB-3), ``QUOTED_COMMENT_PHRASE``: two words of
  ``COMMENT_BODY`` quoted as one phrase, which A's title and body do not hold together: the same comment hit, exit 0,
  and the document it is printed in holds no hit of A with ``matched`` ``title_or_body``;
- ``issue search <CLOSED_WORD>``: the item hit of B with ``state`` ``closed``;
- ``issue search <PULL_REQUEST_WORD> --kind pr``: the item hit of the pull request, ``kind`` ``pr``;
- ``issue search <COMMENT_WORD>`` with each filter alone, ``--label forge-search-label``, ``--author <login>``,
  ``--created-from`` and ``--created-to`` at A's own ``created_at`` (the ends are inclusive, so no clock is compared):
  AC-6.1's comment hit, exit 0;
- ``issue search <seed subject> --kind commit``: the commit hit of the seed commit, ``sha`` ``seed_sha``;
- issue #187 (design.md "End-to-end check"; AC-1.1, AC-1.5, AC-2.1, AC-2.2, AC-4.1), the free text crossing no argv:
  in pytest's ``tmp_path``, written with ``Path.write_bytes``, a title file holding a byte-order mark, ``QUOTED_TITLE``
  (``"``, ``'``, a backtick, ``$``, a backslash, then the three words) and CR LF, and a body file holding
  ``QUOTED_BODY`` (the same characters) with no byte-order mark and no final line end, since ``create-issue
  --body-file`` keeps today's reading (UB-2); ``create-issue --title-file <title file> --body-file <body file>``;
  ``get-issue <number>`` reads back ``QUOTED_TITLE`` and ``QUOTED_BODY`` character for character; then ``issue search
  --phrase '<FIRST_WORD> <SECOND_WORD>'``, its argv holding no ``"``, prints the new issue's item hit, ``matched``
  ``title_or_body``, in a document whose ``query`` is the two words enclosed in ``"``. GitHub does not require a quoted
  term's words adjacent (issue #187 design.md D6, DL-015), so this module runs no non-adjacent search;
- last, with no wait: ``issue search <ABSENT_WORD>`` exits 10 and prints exactly ``{"query": "<ABSENT_WORD>", "hits":
  [], "cut": []}`` (issue #187 AC-4.3, UB-3).

Nothing is merged and nothing is pushed to the default branch. The branch is cut from the seed, which
``forge_fixture.py`` asserts holds nothing under ``.github/workflows/``, and its one file is no workflow, so no workflow
can run.

Run: ``python scripts/run_tests.py --workers 1 test/forge``.
"""

from __future__ import annotations

import logging
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Mapping, Sequence, Tuple

import pytest

logger = logging.getLogger(__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005).
SUPPORT_MODULE = "forge_ephemeral"

GIT_EXIT_OK = 0
WRAPPER_EXIT_OK = 0
ARGUMENT_SEPARATOR = " "

# The verb and its options (design.md D1, D3) and its exit codes (D2): 0 hits printed, 10 no hit.
ISSUE = "issue"
VERB_SEARCH = "search"
OPTION_KIND = "--kind"
OPTION_LABEL = "--label"
OPTION_AUTHOR = "--author"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
#: Issue #187 design.md D6: one phrase, sent enclosed in ``"`` as one term of the search text.
OPTION_PHRASE = "--phrase"
KIND_ISSUE = "issue"
KIND_PR = "pr"
KIND_COMMIT = "commit"
EXIT_OK = 0
EXIT_NO_HIT = 10
SEARCH_EXITS = (EXIT_OK, EXIT_NO_HIT)
#: The filters AC-6.2 gives one at a time, each with the comment word.
FILTER_OPTIONS = (OPTION_LABEL, OPTION_AUTHOR, OPTION_CREATED_FROM, OPTION_CREATED_TO)

# The verb's document (D8; issue #187 design.md D6): its three keys in their order, each hit's nine keys in their
# order, and the values the cases expect.
KEY_QUERY = "query"
KEY_HITS = "hits"
KEY_CUT = "cut"
DOCUMENT_KEYS = (KEY_QUERY, KEY_HITS, KEY_CUT)
KEY_KIND = "kind"
KEY_NUMBER = "number"
KEY_STATE = "state"
KEY_SHA = "sha"
KEY_TITLE = "title"
KEY_URL = "url"
KEY_MATCHED = "matched"
KEY_COMMENT_ID = "comment_id"
KEY_COMMENT_URL = "comment_url"
HIT_KEYS = (
    KEY_KIND,
    KEY_NUMBER,
    KEY_STATE,
    KEY_SHA,
    KEY_TITLE,
    KEY_URL,
    KEY_MATCHED,
    KEY_COMMENT_ID,
    KEY_COMMENT_URL,
)
MATCHED_TITLE_OR_BODY = "title_or_body"
MATCHED_COMMENT = "comment"
MATCHED_MESSAGE = "message"
STATE_OPEN = "open"
STATE_CLOSED = "closed"
# The keys a case waits for, which name the hit it awaits; the rest of the hit is asserted once it is printed.
COMMENT_HIT_KEYS = (KEY_KIND, KEY_NUMBER, KEY_MATCHED)
#: Issue #187: the quote-bearing issue's item hit, matched by its title.
TITLE_OR_BODY_HIT_KEYS = (KEY_KIND, KEY_NUMBER, KEY_MATCHED)
#: The keys that name an item, whichever way it matched.
ITEM_KEYS = (KEY_KIND, KEY_NUMBER)
CLOSED_HIT_KEYS = (KEY_KIND, KEY_NUMBER, KEY_STATE)
PULL_REQUEST_HIT_KEYS = (KEY_KIND, KEY_NUMBER)
COMMIT_HIT_KEYS = (KEY_KIND, KEY_SHA)

# The bounded wait for GitHub's search index (D10). GitHub gives no figure for its index lag
# (docs/api-reference/github/conventions.md "Search index lag"), so the deadline is this suite's own bound. GitHub
# allows 30 search requests a minute to an authenticated user (conventions.md "Rate limits"); a try without --kind
# sends two, so tries at least ``SEARCH_PAUSE_SECONDS`` apart send at most 12 a minute.
SEARCH_PAUSE_SECONDS = 10.0
SEARCH_DEADLINE_SECONDS = 600.0

# The product wrapper's other subcommands and their options (src/payload/scripts/github_api/commands/).
CMD_CALL = "call"
CMD_GET_ISSUE = "get-issue"
CMD_COMMENT_ISSUE = "comment-issue"
CMD_UPDATE_ISSUE = "update-issue"
OPERATION_CREATE_LABEL = "issues/create-label"
OPERATION_AUTHENTICATED_USER = "users/get-authenticated"
OPERATION_GET_COMMIT = "repos/get-commit"
OPTION_RAW_FIELD = "-f"
OPTION_PATH = "--path"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
# Issue #187 design.md D2: ``create-issue``'s title read from a file; its ``--body-file`` is today's (UB-2).
OPTION_TITLE_FILE = "--title-file"
OPTION_BODY_FILE = "--body-file"
OPTION_LABELS = "--labels"
OPTION_STATE = "--state"
PARAMETER_REF = "ref"
FIELD_ASSIGNMENT = "="
#: ``--labels`` takes comma-separated label names (``github_api/commands/issues.py``).
LABEL_SEPARATOR = ","

# The fields of the printed records: a label, an issue, an issue comment, a pull request, the authenticated user and a
# commit (docs.github.com "Create a label", "Create an issue", "Create an issue comment", "Create a pull request", "Get
# the authenticated user", "Get a commit").
FIELD_NAME = "name"
FIELD_ID = "id"
FIELD_NUMBER = "number"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
FIELD_HTML_URL = "html_url"
FIELD_CREATED_AT = "created_at"
FIELD_HEAD = "head"
FIELD_REF = "ref"
FIELD_SHA = "sha"
FIELD_LOGIN = "login"
FIELD_COMMIT = "commit"
FIELD_MESSAGE = "message"

# The role words (D10): fixed, letter-only, each held only by its role's text; ``ABSENT_WORD`` is written nowhere.
TITLE_WORD = "wombat"
COMMENT_WORD = "quokka"
CLOSED_WORD = "narwhal"
PULL_REQUEST_WORD = "pangolin"
ABSENT_WORD = "axolotl"
# Issue #187: the quote-bearing issue's three words, in its title in this order, one space apart.
FIRST_WORD = "ocelot"
SECOND_WORD = "manatee"
THIRD_WORD = "capybara"
#: Issue #187 AC-4.3: the absent word's document, exactly.
NO_HIT_DOCUMENT = {KEY_QUERY: ABSENT_WORD, KEY_HITS: [], KEY_CUT: []}

# What the fixture creates in the run's repository; the repository is the run's own, so every name is fixed.
LABEL = "forge-search-label"
ISSUE_TITLE = "The forge search's commented issue " + TITLE_WORD
ISSUE_BODY = "The body of the issue whose comment the forge search finds."
COMMENT_BODY = "The forge search's comment " + COMMENT_WORD + "."
# Issue #97 design.md D1: the comment marker the wrapper ends every comment it writes with, after a blank line, and the
# body the comment on A is stored with; this module's own literals, never read from the code under test.
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"
MARKED_COMMENT_BODY = COMMENT_BODY + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER
# Issue #159: the two words ``comment <COMMENT_WORD>`` of ``COMMENT_BODY``, quoted as one phrase; A's title and body
# hold no ``COMMENT_WORD``, so only A's comment holds the phrase.
PHRASE_QUOTE = '"'
COMMENT_PHRASE = "comment " + COMMENT_WORD
QUOTED_COMMENT_PHRASE = PHRASE_QUOTE + COMMENT_PHRASE + PHRASE_QUOTE
CLOSED_TITLE = "The forge search's closed issue " + CLOSED_WORD
CLOSED_BODY = "The body of the issue the forge search closes."
BRANCH = "forge-search-pull-request"
PULL_REQUEST_TITLE = "The forge search's pull request " + PULL_REQUEST_WORD
PULL_REQUEST_BODY = "The body of the pull request the forge search finds by its title."
GIT_REV_PARSE = "rev-parse"
HEAD = "HEAD"

# Issue #187 (design.md "End-to-end check" steps 1 to 4): the quote-bearing issue's texts, written to files with
# ``Path.write_bytes``. ``QUOTE_BEARING_TEXT`` holds ``"``, ``'``, a backtick, ``$`` and a backslash; the title adds the
# three words after them. The title file holds a byte-order mark, the title and CR LF, which the file option drops
# (AC-2.2); the body file holds the body alone, since ``--body-file`` keeps every byte (UB-2).
WORD_SEPARATOR = " "
QUOTE_BEARING_TEXT = "\"double\" 'single' `backtick` $dollar back\\slash"
QUOTED_TITLE = WORD_SEPARATOR.join(
    ["The forge search's quote-bearing issue", QUOTE_BEARING_TEXT, FIRST_WORD, SECOND_WORD, THIRD_WORD]
)
QUOTED_BODY = "The body of the quote-bearing issue: " + QUOTE_BEARING_TEXT + "."
TEXT_ENCODING = "utf-8"
BYTE_ORDER_MARK = "\ufeff"
CR_LF = "\r\n"
TITLE_FILE_NAME = "quoted-title.txt"
BODY_FILE_NAME = "quoted-body.txt"
# The phrase of the search, two adjacent words of ``QUOTED_TITLE`` with no ``"`` (AC-1.5), and the ``query`` the
# document echoes for it: the phrase enclosed in ``"`` (issue #187 design.md D6 ``search_text``).
TITLE_PHRASE = FIRST_WORD + WORD_SEPARATOR + SECOND_WORD
QUOTED_TITLE_PHRASE = PHRASE_QUOTE + TITLE_PHRASE + PHRASE_QUOTE


@dataclass(frozen=True)
class SearchBacklog:
    """What ``search_backlog`` made, known before any search: the hit each case awaits, in D8's form, and the value
    each filter of ``FILTER_OPTIONS`` is given."""

    comment_hit: Mapping[str, Any]
    closed_hit: Mapping[str, Any]
    pull_request_hit: Mapping[str, Any]
    commit_hit: Mapping[str, Any]
    seed_subject: str
    filter_values: Mapping[str, str]


def _support() -> ModuleType:
    """The forge suite's support module ``ephemeral.py``, as ``conftest.py`` registered its by-path load (DL-005)."""
    module = sys.modules.get(SUPPORT_MODULE)
    assert module is not None, f"no {SUPPORT_MODULE} in sys.modules: conftest.py did not load ephemeral.py"
    return module


def _command(*, arguments: Sequence[str]) -> str:
    """The product wrapper's ``arguments`` as one line, for an assertion's message."""
    return ARGUMENT_SEPARATOR.join(arguments)


def _record(*, repository: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product wrapper printed for ``arguments``, run in the clone; an exit other than 0 fails
    the test with the wrapper's standard error."""
    invocation = repository.wrapper.run(arguments=list(arguments))
    command = _command(arguments=arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{command}` exited {invocation.returncode}, not {WRAPPER_EXIT_OK}: {invocation.stderr.strip()}"
    )
    answer = invocation.json()
    assert isinstance(answer, dict), f"`{command}` printed no JSON object: {answer!r}"
    return answer


def _head(*, repository: Any) -> str:
    """The clone's ``HEAD`` commit, ``git rev-parse HEAD``; an exit other than 0 fails the test."""
    invocation = repository.git.run(arguments=[GIT_REV_PARSE, HEAD])
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {GIT_REV_PARSE} {HEAD}` exited {invocation.returncode} in the clone: {invocation.stderr.strip()}"
    )
    return str(invocation.stdout).strip()


def _hit(
    *,
    kind: str,
    title: str,
    url: Any,
    matched: str,
    number: Any = None,
    state: Any = None,
    sha: Any = None,
    comment_id: Any = None,
    comment_url: Any = None,
) -> Dict[str, Any]:
    """One hit of D8's document, its nine keys in their order; a key the hit's type does not fill is ``None``."""
    return {
        KEY_KIND: kind,
        KEY_NUMBER: number,
        KEY_STATE: state,
        KEY_SHA: sha,
        KEY_TITLE: title,
        KEY_URL: url,
        KEY_MATCHED: matched,
        KEY_COMMENT_ID: comment_id,
        KEY_COMMENT_URL: comment_url,
    }


def _create_issue(*, repository: Any, title: str, body: str, labels: Sequence[str] = ()) -> Mapping[str, Any]:
    """``create-issue --title <title> --body <body>``, with ``--labels`` when ``labels`` names any, sent by the support
    module's ``create_issue``: the created issue, asserted to hold ``title``, ``body``, the labels and an integer
    number."""
    arguments = [OPTION_TITLE, title, OPTION_BODY, body]
    if labels:
        arguments += [OPTION_LABELS, LABEL_SEPARATOR.join(labels)]
    issue = _support().create_issue(wrapper=repository.wrapper, arguments=arguments, title=title)
    assert isinstance(issue, dict), f"the creation of the issue {title!r} answered no JSON object: {issue!r}"
    assert isinstance(issue[FIELD_NUMBER], int), f"the created issue has no number: {issue}"
    assert (issue[FIELD_TITLE], issue[FIELD_BODY]) == (title, body), f"the created issue is {issue}"
    names = [label[FIELD_NAME] for label in issue[FIELD_LABELS]]
    assert names == list(labels), f"the created issue #{issue[FIELD_NUMBER]} carries the labels {names}"
    return issue


def _commented_issue(*, repository: Any) -> Tuple[Dict[str, Any], str]:
    """The label, issue A carrying it, and A's comment holding the comment word, stored as ``MARKED_COMMENT_BODY``
    (issue #97 AC-4.1): A's comment hit and A's ``created_at``."""
    label = _record(
        repository=repository,
        arguments=[CMD_CALL, OPERATION_CREATE_LABEL, OPTION_RAW_FIELD, FIELD_NAME + FIELD_ASSIGNMENT + LABEL],
    )
    assert label[FIELD_NAME] == LABEL, f"the created label is {label}"
    issue = _create_issue(repository=repository, title=ISSUE_TITLE, body=ISSUE_BODY, labels=[LABEL])
    number = issue[FIELD_NUMBER]
    comment = _record(repository=repository, arguments=[CMD_COMMENT_ISSUE, str(number), OPTION_BODY, COMMENT_BODY])
    assert comment[FIELD_BODY] == MARKED_COMMENT_BODY, (
        f"the comment posted on issue #{number} is {comment}, its body not the marked text {MARKED_COMMENT_BODY!r}"
    )
    assert isinstance(comment[FIELD_ID], int), f"the comment posted on issue #{number} has no integer id: {comment}"
    hit = _hit(
        kind=KIND_ISSUE,
        number=number,
        state=STATE_OPEN,
        title=ISSUE_TITLE,
        url=issue[FIELD_HTML_URL],
        matched=MATCHED_COMMENT,
        comment_id=comment[FIELD_ID],
        comment_url=comment[FIELD_HTML_URL],
    )
    created_at = issue[FIELD_CREATED_AT]
    assert isinstance(created_at, str) and created_at, f"issue #{number} has the {FIELD_CREATED_AT} {created_at!r}"
    return hit, created_at


def _closed_issue(*, repository: Any) -> Dict[str, Any]:
    """Issue B, its title holding the closed word, closed: its item hit."""
    issue = _create_issue(repository=repository, title=CLOSED_TITLE, body=CLOSED_BODY)
    number = issue[FIELD_NUMBER]
    closed = _record(repository=repository, arguments=[CMD_UPDATE_ISSUE, str(number), OPTION_STATE, STATE_CLOSED])
    assert (closed[FIELD_NUMBER], closed[FIELD_STATE]) == (number, STATE_CLOSED), f"issue #{number} reads {closed}"
    return _hit(
        kind=KIND_ISSUE,
        number=number,
        state=STATE_CLOSED,
        title=CLOSED_TITLE,
        url=issue[FIELD_HTML_URL],
        matched=MATCHED_TITLE_OR_BODY,
    )


def _pull_request(*, repository: Any) -> Dict[str, Any]:
    """The branch ``forge-search-pull-request`` pushed with the support module's ``push_branch``, the clone asserted
    back on the seed, and the pull request from it, created by the support module's ``create_pull_request``, titled
    with the pull-request word and never merged: its item hit."""
    support = _support()
    pushed = support.push_branch(git=repository.git, default_branch=repository.default_branch, branch=BRANCH)
    restored = _head(repository=repository)
    assert restored == repository.seed_sha, (
        f"the clone's {repository.default_branch} is at {restored} after the push, not at the seed "
        f"{repository.seed_sha}"
    )
    pull = support.create_pull_request(
        wrapper=repository.wrapper,
        head=BRANCH,
        base=repository.default_branch,
        title=PULL_REQUEST_TITLE,
        body=PULL_REQUEST_BODY,
    )
    assert isinstance(pull, dict), (
        f"the creation of the pull request {PULL_REQUEST_TITLE!r} answered no JSON object: {pull!r}"
    )
    number = pull[FIELD_NUMBER]
    assert isinstance(number, int), f"the created pull request has no number: {pull}"
    head = (pull[FIELD_HEAD][FIELD_REF], pull[FIELD_HEAD][FIELD_SHA])
    assert head == (BRANCH, pushed), f"pull request #{number} has the head {head}, not ({BRANCH}, {pushed})"
    assert (pull[FIELD_TITLE], pull[FIELD_STATE]) == (PULL_REQUEST_TITLE, STATE_OPEN), f"pull request #{number}: {pull}"
    return _hit(
        kind=KIND_PR,
        number=number,
        state=STATE_OPEN,
        title=PULL_REQUEST_TITLE,
        url=pull[FIELD_HTML_URL],
        matched=MATCHED_TITLE_OR_BODY,
    )


def _seed_commit(*, repository: Any) -> Dict[str, Any]:
    """The seed commit, ``call repos/get-commit --path ref=<seed_sha>``: its commit hit, the first line of its message
    as the title."""
    seed_sha = repository.seed_sha
    commit = _record(
        repository=repository,
        arguments=[CMD_CALL, OPERATION_GET_COMMIT, OPTION_PATH, PARAMETER_REF + FIELD_ASSIGNMENT + seed_sha],
    )
    assert commit[FIELD_SHA] == seed_sha, f"`{OPERATION_GET_COMMIT}` of {seed_sha} answered {commit[FIELD_SHA]!r}"
    message = commit[FIELD_COMMIT][FIELD_MESSAGE]
    assert isinstance(message, str) and message.strip(), f"the seed commit {seed_sha} has the message {message!r}"
    return _hit(
        kind=KIND_COMMIT,
        sha=seed_sha,
        title=message.splitlines()[0],
        url=commit[FIELD_HTML_URL],
        matched=MATCHED_MESSAGE,
    )


@pytest.fixture(scope="module")
def search_backlog(ephemeral_repository: Any) -> SearchBacklog:
    """D10: the label, issue A and its comment, the closed issue B, the pushed branch and its pull request in the run's
    repository, then the token's login and the seed commit, read once for the module's cases."""
    repository = ephemeral_repository
    commented, created_at = _commented_issue(repository=repository)
    closed = _closed_issue(repository=repository)
    pull = _pull_request(repository=repository)
    user = _record(repository=repository, arguments=[CMD_CALL, OPERATION_AUTHENTICATED_USER])
    login = user[FIELD_LOGIN]
    assert isinstance(login, str) and login, f"`{OPERATION_AUTHENTICATED_USER}` answered no login: {user}"
    commit = _seed_commit(repository=repository)
    return SearchBacklog(
        comment_hit=commented,
        closed_hit=closed,
        pull_request_hit=pull,
        commit_hit=commit,
        seed_subject=commit[KEY_TITLE],
        filter_values={
            OPTION_LABEL: LABEL,
            OPTION_AUTHOR: login,
            OPTION_CREATED_FROM: created_at,
            OPTION_CREATED_TO: created_at,
        },
    )


def _search(*, repository: Any, arguments: Sequence[str]) -> Tuple[int, Dict[str, Any]]:
    """One ``issue search <arguments>`` in the clone: its exit code and its document. An exit other than 0 and 10, or a
    document that is not ``{"query": "<text>", "hits": [<objects>], "cut": [...]}``, fails the test at once."""
    argv = [ISSUE, VERB_SEARCH, *arguments]
    command = _command(arguments=argv)
    invocation = repository.wrapper.run(arguments=argv)
    assert invocation.returncode in SEARCH_EXITS, (
        f"`{command}` exited {invocation.returncode}, neither {EXIT_OK} nor {EXIT_NO_HIT}:\n"
        f"standard output:\n{invocation.stdout}\nstandard error:\n{invocation.stderr}"
    )
    document = invocation.json()
    assert isinstance(document, dict) and tuple(document) == DOCUMENT_KEYS, (
        f"`{command}` printed {document!r}, not a document with exactly the keys {list(DOCUMENT_KEYS)}"
    )
    assert isinstance(document[KEY_QUERY], str), (
        f"`{command}` printed the {KEY_QUERY} {document[KEY_QUERY]!r}, not a string"
    )
    hits = document[KEY_HITS]
    assert isinstance(hits, list) and all(isinstance(hit, dict) for hit in hits), (
        f"`{command}` printed the {KEY_HITS} {hits!r}, not a list of objects"
    )
    assert isinstance(document[KEY_CUT], list), f"`{command}` printed the {KEY_CUT} {document[KEY_CUT]!r}, not a list"
    return invocation.returncode, document


def _holds(*, hit: Mapping[str, Any], awaited: Mapping[str, Any]) -> bool:
    """Whether ``hit`` holds every key of ``awaited`` with its value."""
    return all(key in hit and hit[key] == value for key, value in awaited.items())


def _await_hit(
    *, repository: Any, arguments: Sequence[str], awaited: Mapping[str, Any]
) -> Tuple[Mapping[str, Any], Dict[str, Any]]:
    """D10's bounded wait: the first hit of ``issue search <arguments>`` that holds ``awaited``, and the document it is
    printed in, once the search exits 0 printing one.

    Exit 10, or exit 0 without such a hit, is GitHub's search index lagging: the search runs again
    ``SEARCH_PAUSE_SECONDS`` later (``time.sleep``), until ``SEARCH_DEADLINE_SECONDS`` after the first try began
    (``time.monotonic``), when the test fails showing the last exit code and document. Any other exit fails at once
    (``_search``).
    """
    command = _command(arguments=[ISSUE, VERB_SEARCH, *arguments])
    deadline = time.monotonic() + SEARCH_DEADLINE_SECONDS
    while True:
        returncode, document = _search(repository=repository, arguments=arguments)
        found = [hit for hit in document[KEY_HITS] if _holds(hit=hit, awaited=awaited)]
        if returncode == EXIT_OK and found:
            return found[0], document
        assert time.monotonic() < deadline, (
            f"`{command}` printed no hit holding {dict(awaited)} {SEARCH_DEADLINE_SECONDS:g} seconds after the first "
            f"try; the last try exited {returncode} and printed {document}"
        )
        logger.info("`%s` exited %s with no hit holding %s yet; searching again", command, returncode, dict(awaited))
        time.sleep(SEARCH_PAUSE_SECONDS)


def _assert_found(
    *, repository: Any, arguments: Sequence[str], expected: Mapping[str, Any], awaited_keys: Sequence[str]
) -> Dict[str, Any]:
    """``issue search <arguments>`` exits 0, after ``_await_hit``'s wait, printing the hit that holds ``expected``'s
    ``awaited_keys``; that hit holds D8's nine keys in their order and equals ``expected``. Returns the document the
    hit is printed in."""
    awaited = {key: expected[key] for key in awaited_keys}
    hit, document = _await_hit(repository=repository, arguments=arguments, awaited=awaited)
    command = _command(arguments=[ISSUE, VERB_SEARCH, *arguments])
    assert tuple(hit) == HIT_KEYS, f"`{command}` printed a hit with the keys {list(hit)}, not {list(HIT_KEYS)}"
    assert hit == dict(expected), f"`{command}` printed the hit {hit}, not {dict(expected)}"
    return document


def test_a_comment_only_match_prints_its_comment_hit(ephemeral_repository: Any, search_backlog: SearchBacklog) -> None:
    """AC-6.1: ``issue search <comment word>``, a word only A's comment holds, exits 0 with A's comment hit naming the
    comment's id and web URL."""
    _assert_found(
        repository=ephemeral_repository,
        arguments=[COMMENT_WORD],
        expected=search_backlog.comment_hit,
        awaited_keys=COMMENT_HIT_KEYS,
    )


def test_a_quoted_comment_only_phrase_prints_its_comment_hit(
    ephemeral_repository: Any, search_backlog: SearchBacklog
) -> None:
    """Issue #159 AC-1, AC-2, UB-3: ``issue search '"comment <comment word>"'``, a phrase of A's comment that A's
    title and body do not hold together, exits 0 with A's comment hit naming the comment's id and web URL, and the
    document it is printed in holds no hit of A with ``matched`` ``title_or_body``."""
    arguments = [QUOTED_COMMENT_PHRASE]
    document = _assert_found(
        repository=ephemeral_repository,
        arguments=arguments,
        expected=search_backlog.comment_hit,
        awaited_keys=COMMENT_HIT_KEYS,
    )
    item_hit = {key: search_backlog.comment_hit[key] for key in ITEM_KEYS}
    item_hit[KEY_MATCHED] = MATCHED_TITLE_OR_BODY
    title_or_body = [hit for hit in document[KEY_HITS] if _holds(hit=hit, awaited=item_hit)]
    command = _command(arguments=[ISSUE, VERB_SEARCH, *arguments])
    assert not title_or_body, (
        f"`{command}` printed A's comment hit and also the hits {title_or_body} of A with {KEY_MATCHED} "
        f"{MATCHED_TITLE_OR_BODY}, though only A's comment holds the phrase: {document}"
    )


def test_a_closed_issue_is_found(ephemeral_repository: Any, search_backlog: SearchBacklog) -> None:
    """AC-6.2: ``issue search <closed word>`` prints the item hit of the closed issue B, its ``state`` ``closed``."""
    _assert_found(
        repository=ephemeral_repository,
        arguments=[CLOSED_WORD],
        expected=search_backlog.closed_hit,
        awaited_keys=CLOSED_HIT_KEYS,
    )


def test_the_pr_kind_finds_the_pull_request(ephemeral_repository: Any, search_backlog: SearchBacklog) -> None:
    """AC-6.2: ``issue search <pull-request word> --kind pr`` prints the item hit of the run's pull request, ``kind``
    ``pr``."""
    _assert_found(
        repository=ephemeral_repository,
        arguments=[PULL_REQUEST_WORD, OPTION_KIND, KIND_PR],
        expected=search_backlog.pull_request_hit,
        awaited_keys=PULL_REQUEST_HIT_KEYS,
    )


@pytest.mark.parametrize(argnames="option", argvalues=FILTER_OPTIONS)
def test_each_filter_keeps_the_comment_hit(
    ephemeral_repository: Any, search_backlog: SearchBacklog, option: str
) -> None:
    """AC-6.2: ``issue search <comment word>`` with the one filter ``option``, given the value A matches, exits 0 with
    AC-6.1's comment hit."""
    _assert_found(
        repository=ephemeral_repository,
        arguments=[COMMENT_WORD, option, search_backlog.filter_values[option]],
        expected=search_backlog.comment_hit,
        awaited_keys=COMMENT_HIT_KEYS,
    )


def test_the_commit_kind_finds_the_seed_commit(ephemeral_repository: Any, search_backlog: SearchBacklog) -> None:
    """AC-6.2: ``issue search <seed subject> --kind commit``, the first line of the seed commit's message, prints the
    seed commit's hit, its ``sha`` the seed's."""
    _assert_found(
        repository=ephemeral_repository,
        arguments=[search_backlog.seed_subject, OPTION_KIND, KIND_COMMIT],
        expected=search_backlog.commit_hit,
        awaited_keys=COMMIT_HIT_KEYS,
    )


def _quote_bearing_issue(*, repository: Any, directory: Path) -> Dict[str, Any]:
    """Issue #187 steps 1 to 3: the title and body files written in ``directory`` with ``Path.write_bytes``, the issue
    created from them with ``create-issue --title-file <title file> --body-file <body file>``, sent by the support
    module's ``create_issue`` with the title ``QUOTED_TITLE`` (issue #215 AC-7), and its title and body read back with
    ``get-issue <number>``, each asserted equal to ``QUOTED_TITLE`` and ``QUOTED_BODY`` character for character
    (AC-2.1, AC-2.2): the new issue's item hit."""
    title_file = directory / TITLE_FILE_NAME
    title_file.write_bytes(data=(BYTE_ORDER_MARK + QUOTED_TITLE + CR_LF).encode(encoding=TEXT_ENCODING))
    body_file = directory / BODY_FILE_NAME
    body_file.write_bytes(data=QUOTED_BODY.encode(encoding=TEXT_ENCODING))
    created = _support().create_issue(
        wrapper=repository.wrapper,
        arguments=[OPTION_TITLE_FILE, str(title_file), OPTION_BODY_FILE, str(body_file)],
        title=QUOTED_TITLE,
    )
    assert isinstance(created, dict), (
        f"the creation of the issue from {TITLE_FILE_NAME} and {BODY_FILE_NAME} answered no JSON object: {created!r}"
    )
    number = created[FIELD_NUMBER]
    assert isinstance(number, int), (
        f"the issue created from {TITLE_FILE_NAME} and {BODY_FILE_NAME} has no number: {created}"
    )
    read = _record(repository=repository, arguments=[CMD_GET_ISSUE, str(number)])
    texts = (read[FIELD_TITLE], read[FIELD_BODY])
    assert texts == (QUOTED_TITLE, QUOTED_BODY), (
        f"issue #{number} reads back the title and body {texts!r}, not {(QUOTED_TITLE, QUOTED_BODY)!r}"
    )
    return _hit(
        kind=KIND_ISSUE,
        number=number,
        state=STATE_OPEN,
        title=QUOTED_TITLE,
        url=created[FIELD_HTML_URL],
        matched=MATCHED_TITLE_OR_BODY,
    )


def test_quote_bearing_text_and_a_phrase_cross_no_argv(ephemeral_repository: Any, tmp_path: Path) -> None:
    """Issue #187 (design.md "End-to-end check"; AC-1.1, AC-1.5, AC-2.1, AC-2.2, AC-4.1): a title and a body holding
    ``"``, ``'``, a backtick, ``$`` and a backslash, handed over in files, read back character for character; then
    ``issue search --phrase '<first word> <second word>'``, its argv holding no ``"``, prints the new issue's item hit
    in a document whose ``query`` is the two words enclosed in ``"``."""
    expected = _quote_bearing_issue(repository=ephemeral_repository, directory=tmp_path)
    arguments = [OPTION_PHRASE, TITLE_PHRASE]
    quoted = [argument for argument in arguments if PHRASE_QUOTE in argument]
    assert not quoted, f"the phrase search's argv {arguments} holds {PHRASE_QUOTE} in {quoted} (AC-1.5)"
    document = _assert_found(
        repository=ephemeral_repository,
        arguments=arguments,
        expected=expected,
        awaited_keys=TITLE_OR_BODY_HIT_KEYS,
    )
    command = _command(arguments=[ISSUE, VERB_SEARCH, *arguments])
    assert document[KEY_QUERY] == QUOTED_TITLE_PHRASE, (
        f"`{command}` printed the {KEY_QUERY} {document[KEY_QUERY]!r}, not {QUOTED_TITLE_PHRASE!r}: {document}"
    )


def test_an_absent_word_prints_no_hit_and_exits_10(ephemeral_repository: Any, search_backlog: SearchBacklog) -> None:
    """AC-6.2, last and with no wait: ``issue search <absent word>``, a word nothing holds, exits 10 and prints exactly
    ``{"query": "<absent word>", "hits": [], "cut": []}`` (issue #187 AC-4.3, UB-3)."""
    returncode, document = _search(repository=ephemeral_repository, arguments=[ABSENT_WORD])
    command = _command(arguments=[ISSUE, VERB_SEARCH, ABSENT_WORD])
    assert returncode == EXIT_NO_HIT, f"`{command}` exited {returncode}, not {EXIT_NO_HIT}, printing {document}"
    assert document == NO_HIT_DOCUMENT, f"`{command}` printed {document}, not {NO_HIT_DOCUMENT}"
