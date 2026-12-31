"""F:subcommands (#17): the wrapper's compatibility subcommands on the new transport, against this run's repository
(issue #10, design.md D6, AC-8.2).

Two round trips through the product wrapper, which ``ephemeral_repository.wrapper`` starts with the test marker in the
fixture clone, so every record targets the clone's ``origin``, the run's ``sff-test-<run id>`` repository of the test
organization; no invocation names a repository. Each step's effect is read back through the wrapper:

- the issue round trip: ``call issues/create-label``, then ``create-issue``, ``get-issue``, ``comment-issue``,
  ``get-issue-comments``, ``call markdown/render`` of the stored comment, ``label-add``, ``get-issue``,
  ``update-issue --state closed`` and ``get-issue`` again;
- the pull-request round trip: in the clone, the branch ``forge-pull-request`` from the seed commit with one file
  committed, pushed with an authenticated ``git push``, and the default branch checked out again, so the clone is back
  on the seed for every other test (the support module's ``push_branch``); then ``create-pr``, ``get-pr``,
  ``merge-pr`` and ``get-pr`` again.

Each invocation's exit code and printed JSON are asserted against what the test knows in advance: the label, the
titles, bodies and comment of this run (each naming the run id), the branches and the pushed commit. Everything is
created inside the run's repository, which the session's teardown deletes. The token needs the repository permissions
Issues (write), Pull requests (write) and Contents (write) of D6's table. ``push_branch``, and the creations
``create_issue`` and ``create_pull_request`` that send ``create-issue`` and ``create-pr`` (issue #215 AC-7), are the
support module's, ``sys.modules["forge_ephemeral"]``, which ``conftest.py`` registers when it loads ``ephemeral.py`` by
path; it is read inside the test body (DL-005; issue #84 D10).

The comment marker (issue #97 AC-4.1, AC-4.3): the comment ``comment-issue`` answers with and the one
``get-issue-comments`` reads back each have as their body the marked text of the given comment, which this module
writes itself: the comment, a blank line and ``<!-- software-factory-framework -->``. The reader ``carries_marker`` of
the product's ``src/payload/scripts/github_api/comment_marker.py``, loaded by path inside the test body under its own
``sys.modules`` key (``_load_by_path``, as ``test/test_github_api_ci_properties.py`` loads a product copy), is true for
the stored body. That body is rendered by ``call markdown/render -f text=<stored body> -f mode=gfm -f context=<the
repository's full name>``, whose ``text/html`` answer ``call`` prints unchanged
(``docs/api-reference/github/rest/markdown.md``); the rendering's visible text, the data an ``html.parser.HTMLParser``
with ``convert_charrefs=True`` collects over ``feed`` and ``close`` (``VisibleText``: tags and HTML comments give no
data), lacks ``software-factory-framework`` and holds the comment's own word ``comment``.

Run: ``python scripts/run_tests.py --workers 1 test/forge``.
"""

from __future__ import annotations

import importlib.util
import sys
from html.parser import HTMLParser
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Sequence

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005).
SUPPORT_MODULE = "forge_ephemeral"

WRAPPER_EXIT_OK = 0
GIT_EXIT_OK = 0
ARGUMENT_SEPARATOR = " "

# The product wrapper's subcommands and their options (src/payload/scripts/github_api/commands/).
CMD_CALL = "call"
CMD_GET_ISSUE = "get-issue"
CMD_COMMENT_ISSUE = "comment-issue"
CMD_GET_ISSUE_COMMENTS = "get-issue-comments"
CMD_LABEL_ADD = "label-add"
CMD_UPDATE_ISSUE = "update-issue"
CMD_GET_PR = "get-pr"
CMD_MERGE_PR = "merge-pr"
OPERATION_CREATE_LABEL = "issues/create-label"
OPTION_RAW_FIELD = "-f"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
OPTION_LABELS = "--labels"
OPTION_STATE = "--state"
FIELD_ASSIGNMENT = "="

# The fields of the printed records: a label, an issue, an issue comment, a pull request and a merge result
# (docs.github.com "Create a label", "Get an issue", "Create an issue comment", "Get a pull request", "Merge a pull
# request").
FIELD_NAME = "name"
FIELD_ID = "id"
FIELD_NUMBER = "number"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
FIELD_HEAD = "head"
FIELD_BASE = "base"
FIELD_REF = "ref"
FIELD_SHA = "sha"
FIELD_MERGED = "merged"
STATE_OPEN = "open"
STATE_CLOSED = "closed"

# What the issue round trip creates; the repository is the run's own, so the label's name is fixed (D6).
LABEL = "forge-label"
ISSUE_TITLE = "Forge issue round trip of run {run_id}"
ISSUE_BODY = "The issue body of the forge run {run_id}."
ISSUE_COMMENT = "The issue comment of the forge run {run_id}."
#: A word of ``ISSUE_COMMENT`` that the visible text of its rendering must hold (issue #97 AC-4.3).
ISSUE_COMMENT_WORD = "comment"

# Issue #97: the comment marker the wrapper ends every comment it writes with, after a blank line (design.md D1), and
# the name between its ``<!--`` and ``-->``, which the visible text of the rendering must lack (AC-4.3). This module's
# own literals, never read from the code under test.
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"
COMMENT_MARKER_NAME = "software-factory-framework"
# The product's comment marker module, loaded by path inside the test body under its own ``sys.modules`` key, and its
# reader (design.md D1).
ROOT = Path(__file__).resolve().parents[2]
COMMENT_MARKER_PATH = ROOT / "src" / "payload" / "scripts" / "github_api" / "comment_marker.py"
COMMENT_MARKER_MODULE = "forge_github_comment_marker"
COMMENT_MARKER_DESCRIPTION = "The GitHub wrapper's comment marker module"
READER = "carries_marker"
# The rendering of the stored comment (design.md Testing Strategy; docs/api-reference/github/rest/markdown.md "Render a
# Markdown document"): the body members ``text``, ``mode`` and ``context``, the repository's full name.
OPERATION_RENDER_MARKDOWN = "markdown/render"
FIELD_TEXT = "text"
FIELD_MODE = "mode"
FIELD_CONTEXT = "context"
MODE_GFM = "gfm"
FULL_NAME_SEPARATOR = "/"

# What the pull-request round trip creates, and the git command that reads the clone back (D3 "The clone"; D6). The
# branch's file and commit are the support module's ``push_branch``'s (issue #84 D10).
BRANCH = "forge-pull-request"
PULL_REQUEST_TITLE = "Forge pull-request round trip of run {run_id}"
PULL_REQUEST_BODY = "The pull-request body of the forge run {run_id}."
GIT_REV_PARSE = "rev-parse"
HEAD = "HEAD"


def _support() -> ModuleType:
    """The forge suite's support module ``ephemeral.py``, as ``conftest.py`` registered its by-path load (DL-005)."""
    module = sys.modules.get(SUPPORT_MODULE)
    assert module is not None, f"no {SUPPORT_MODULE} in sys.modules: conftest.py did not load ephemeral.py"
    return module


class VisibleText(HTMLParser):
    """The visible text of an HTML document: the data between its tags, character references decoded
    (``convert_charrefs=True``); a tag and an HTML comment (the base class's ``handle_comment``, which does nothing)
    give no data (https://docs.python.org/3.9/library/html.parser.html)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: List[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _visible_text(*, html: str) -> str:
    """The visible text of ``html``: what ``VisibleText`` collects over ``feed`` and ``close``, joined."""
    parser = VisibleText()
    parser.feed(data=html)
    parser.close()
    return "".join(parser.parts)


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, and taken off again when it raises (the precedent
    ``test/test_github_api_ci_properties.py`` ``_load_by_path``).

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {path.relative_to(ROOT).as_posix()} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _carries_marker(*, body: str) -> bool:
    """What the reader ``carries_marker`` of the product's ``github_api/comment_marker.py``, loaded by path, says of
    ``body``; a module that defines no such function fails the test on this assertion."""
    module = _load_by_path(path=COMMENT_MARKER_PATH, name=COMMENT_MARKER_MODULE, description=COMMENT_MARKER_DESCRIPTION)
    reader = getattr(module, READER, None)
    assert callable(reader), f"{COMMENT_MARKER_PATH.relative_to(ROOT).as_posix()} defines no function {READER}"
    return bool(reader(body=body))


def _invocation(*, repository: Any, arguments: Sequence[str]) -> Any:
    """The product wrapper's ``Invocation`` for ``arguments``, run in the clone; an exit other than 0 fails the test
    with the wrapper's standard error."""
    invocation = repository.wrapper.run(arguments=list(arguments))
    command = ARGUMENT_SEPARATOR.join(arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{command}` exited {invocation.returncode}, not {WRAPPER_EXIT_OK}: {invocation.stderr.strip()}"
    )
    return invocation


def _answer(*, repository: Any, arguments: Sequence[str]) -> Any:
    """The JSON the product wrapper printed for ``arguments``, run in the clone; an exit other than 0 fails the test
    with the wrapper's standard error."""
    return _invocation(repository=repository, arguments=arguments).json()


def _rendered(*, repository: Any, text: str) -> str:
    """The HTML GitHub renders ``text`` to: ``call markdown/render -f text=<text> -f mode=gfm -f
    context=<owner>/<name>`` run in the clone, as ``call`` prints a ``text/html`` answer, unchanged."""
    full_name = repository.owner + FULL_NAME_SEPARATOR + repository.name
    invocation = _invocation(
        repository=repository,
        arguments=[
            CMD_CALL,
            OPERATION_RENDER_MARKDOWN,
            OPTION_RAW_FIELD,
            FIELD_TEXT + FIELD_ASSIGNMENT + text,
            OPTION_RAW_FIELD,
            FIELD_MODE + FIELD_ASSIGNMENT + MODE_GFM,
            OPTION_RAW_FIELD,
            FIELD_CONTEXT + FIELD_ASSIGNMENT + full_name,
        ],
    )
    return str(invocation.stdout)


def _record(*, repository: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product wrapper printed for ``arguments``."""
    answer = _answer(repository=repository, arguments=arguments)
    assert isinstance(answer, dict), f"`{ARGUMENT_SEPARATOR.join(arguments)}` printed no JSON object: {answer!r}"
    return answer


def _records(*, repository: Any, arguments: Sequence[str]) -> List[Mapping[str, Any]]:
    """The JSON array of objects the product wrapper printed for ``arguments``."""
    answer = _answer(repository=repository, arguments=arguments)
    assert isinstance(answer, list) and all(isinstance(item, dict) for item in answer), (
        f"`{ARGUMENT_SEPARATOR.join(arguments)}` printed no JSON array of objects: {answer!r}"
    )
    return answer


def _git(*, repository: Any, arguments: Sequence[str]) -> str:
    """The standard output, stripped, of git run in the clone with ``arguments``, unauthenticated; an exit other than 0
    fails the test with git's standard error."""
    invocation = repository.git.run(arguments=list(arguments))
    command = ARGUMENT_SEPARATOR.join(arguments)
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {command}` exited {invocation.returncode}, not {GIT_EXIT_OK}: {invocation.stderr.strip()}"
    )
    return invocation.stdout.strip()


def _label_names(*, labels: Sequence[Mapping[str, Any]]) -> List[str]:
    """The names of a list of label objects, in their order."""
    return [label[FIELD_NAME] for label in labels]


def _push_branch(*, repository: Any) -> str:
    """D6: the branch ``forge-pull-request`` from the seed commit, one file committed (not under ``credentials/``),
    pushed to ``origin``, and the default branch checked out again, even when a step failed, all by the support
    module's ``push_branch`` (issue #84 D10); answers the pushed commit, after asserting the clone is back on the seed
    and the pushed commit is not the seed."""
    pushed = _support().push_branch(git=repository.git, default_branch=repository.default_branch, branch=BRANCH)
    restored = _git(repository=repository, arguments=[GIT_REV_PARSE, HEAD])
    assert restored == repository.seed_sha, (
        f"the clone's {repository.default_branch} is at {restored} after the push, not at the seed "
        f"{repository.seed_sha}"
    )
    assert pushed != repository.seed_sha, f"the commit on {BRANCH} is the seed {repository.seed_sha} itself"
    return pushed


def _pull_request_view(*, pull: Mapping[str, Any]) -> Dict[str, Any]:
    """What the round trip knows of a pull request in advance: its number, title, body, head branch and commit, base
    branch and state."""
    return {
        FIELD_NUMBER: pull[FIELD_NUMBER],
        FIELD_TITLE: pull[FIELD_TITLE],
        FIELD_BODY: pull[FIELD_BODY],
        FIELD_HEAD: (pull[FIELD_HEAD][FIELD_REF], pull[FIELD_HEAD][FIELD_SHA]),
        FIELD_BASE: pull[FIELD_BASE][FIELD_REF],
        FIELD_STATE: pull[FIELD_STATE],
    }


def test_an_issue_round_trip(ephemeral_repository: Any) -> None:
    repository = ephemeral_repository
    title = ISSUE_TITLE.format(run_id=repository.run_id)
    body = ISSUE_BODY.format(run_id=repository.run_id)
    comment = ISSUE_COMMENT.format(run_id=repository.run_id)

    label = _record(
        repository=repository,
        arguments=[CMD_CALL, OPERATION_CREATE_LABEL, OPTION_RAW_FIELD, FIELD_NAME + FIELD_ASSIGNMENT + LABEL],
    )
    assert label[FIELD_NAME] == LABEL, f"the created label is {label}"

    created = _support().create_issue(
        wrapper=repository.wrapper, arguments=[OPTION_TITLE, title, OPTION_BODY, body], title=title
    )
    assert isinstance(created, dict), f"the creation of the issue {title!r} answered no JSON object: {created!r}"
    number = created[FIELD_NUMBER]
    assert isinstance(number, int), f"the created issue has no number: {created}"
    issue = str(number)
    expected = {FIELD_NUMBER: number, FIELD_TITLE: title, FIELD_BODY: body, FIELD_STATE: STATE_OPEN}
    assert {field: created[field] for field in expected} == expected

    read = _record(repository=repository, arguments=[CMD_GET_ISSUE, issue])
    assert {field: read[field] for field in expected} == expected

    marked = comment + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER
    posted = _record(repository=repository, arguments=[CMD_COMMENT_ISSUE, issue, OPTION_BODY, comment])
    assert posted[FIELD_BODY] == marked, f"the posted comment is {posted}, its body not the marked text {marked!r}"

    comments = _records(repository=repository, arguments=[CMD_GET_ISSUE_COMMENTS, issue])
    assert [(each[FIELD_ID], each[FIELD_BODY]) for each in comments] == [(posted[FIELD_ID], marked)]
    stored = comments[0][FIELD_BODY]
    assert _carries_marker(body=stored) is True, f"{READER} is not true for the stored comment body {stored!r}"

    assert ISSUE_COMMENT_WORD in comment.split(), f"{ISSUE_COMMENT_WORD!r} is no word of the comment {comment!r}"
    visible = _visible_text(html=_rendered(repository=repository, text=stored))
    assert COMMENT_MARKER_NAME not in visible, (
        f"the visible text of the stored comment's rendering shows {COMMENT_MARKER_NAME!r}: {visible!r}"
    )
    assert ISSUE_COMMENT_WORD in visible.split(), (
        f"the visible text of the stored comment's rendering lacks the comment's word {ISSUE_COMMENT_WORD!r}: "
        f"{visible!r}"
    )

    added = _records(repository=repository, arguments=[CMD_LABEL_ADD, issue, OPTION_LABELS, LABEL])
    assert _label_names(labels=added) == [LABEL]

    labelled = _record(repository=repository, arguments=[CMD_GET_ISSUE, issue])
    assert _label_names(labels=labelled[FIELD_LABELS]) == [LABEL]

    closed = _record(repository=repository, arguments=[CMD_UPDATE_ISSUE, issue, OPTION_STATE, STATE_CLOSED])
    assert (closed[FIELD_NUMBER], closed[FIELD_STATE]) == (number, STATE_CLOSED)

    reread = _record(repository=repository, arguments=[CMD_GET_ISSUE, issue])
    assert (reread[FIELD_NUMBER], reread[FIELD_STATE]) == (number, STATE_CLOSED)


def test_a_pull_request_round_trip(ephemeral_repository: Any) -> None:
    repository = ephemeral_repository
    title = PULL_REQUEST_TITLE.format(run_id=repository.run_id)
    body = PULL_REQUEST_BODY.format(run_id=repository.run_id)
    pushed = _push_branch(repository=repository)

    created = _support().create_pull_request(
        wrapper=repository.wrapper, head=BRANCH, base=repository.default_branch, title=title, body=body
    )
    assert isinstance(created, dict), f"the creation of the pull request {title!r} answered no JSON object: {created!r}"
    number = created[FIELD_NUMBER]
    assert isinstance(number, int), f"the created pull request has no number: {created}"
    pull = str(number)
    expected = {
        FIELD_NUMBER: number,
        FIELD_TITLE: title,
        FIELD_BODY: body,
        FIELD_HEAD: (BRANCH, pushed),
        FIELD_BASE: repository.default_branch,
        FIELD_STATE: STATE_OPEN,
    }
    assert _pull_request_view(pull=created) == expected

    read = _record(repository=repository, arguments=[CMD_GET_PR, pull])
    assert _pull_request_view(pull=read) == expected
    assert read[FIELD_MERGED] is False, f"pull request #{number} reads as merged before the merge: {read[FIELD_MERGED]}"

    merged = _record(repository=repository, arguments=[CMD_MERGE_PR, pull])
    assert merged[FIELD_MERGED] is True, f"the merge of pull request #{number} answered {merged}"

    after = _record(repository=repository, arguments=[CMD_GET_PR, pull])
    assert _pull_request_view(pull=after) == {**expected, FIELD_STATE: STATE_CLOSED}
    assert after[FIELD_MERGED] is True, f"pull request #{number} does not read as merged: {after[FIELD_MERGED]}"
