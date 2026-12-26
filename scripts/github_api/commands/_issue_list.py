"""The GitHub ``issue list`` verb (issue #93, design.md D9, AC-7.1): the issues of a repository as one JSON list.

``claim.py`` ``register`` adds the verb to its nested ``issue`` group with ``add_list_verb(subparsers=...)``, beside
``_issue_search.add_search_verb``, the precedent of a verb of that group; its parser carries ``cmd_issue_list`` as
``handler``, which the entry script calls as ``handler(transport=..., owner=..., repo=..., args=...)``. The handler
sends ``issues/list-for-repo`` through ``registry.pages`` with ``state`` (``--state``, default ``open``), ``labels``
(``--labels``, sent only when given) and ``per_page`` ``GITHUB_MAX_PER_PAGE``, follows ``link`` to the last page, leaves
out every entry carrying ``pull_request`` ("GitHub's REST API considers every pull request an issue",
docs.github.com/en/rest/issues/issues#list-repository-issues), and writes the rest, each as answered, as one indented
JSON list with ``_common.print_json``; an empty list is printed as ``[]``, exit 0. A failed request propagates as
``GitHubAPIError``: nothing on standard output, exit 1 (the entry script's ``_run_command``).

Every record id, path parameter and query name this module reads beside ``_common.py``'s is its own constant; it
imports no other command module. Not a command module: the entry script skips every ``_``-prefixed module of
``github_api.commands``. Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
from typing import Any, Dict, List

from github_api import registry
from github_api.commands._common import print_json
from github_api.transport import Transport

# The record the verb sends (docs/api-reference/github/rest/issues.md "List repository issues").
OP_LIST_FOR_REPO = "issues/list-for-repo"

PATH_OWNER = "owner"
PATH_REPO = "repo"

QUERY_STATE = "state"
QUERY_LABELS = "labels"
QUERY_PER_PAGE = "per_page"
GITHUB_MAX_PER_PAGE = 100  # GitHub REST caps per_page at 100 (``conventions.md`` "Pagination")

#: The field that marks an entry of ``issues/list-for-repo`` as a pull request.
FIELD_PULL_REQUEST = "pull_request"

STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"
LIST_STATES = [STATE_OPEN, STATE_CLOSED, STATE_ALL]

CMD_LIST = "list"
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
LIST_HELP = (
    "List the repository's issues, every page, pull requests left out, as one JSON list: exit 0, also when none is "
    "listed; 1 host failure"
)
STATE_HELP = "The issues' state (default: open)"
LABELS_HELP = "Comma-separated label names, sent as the record's labels filter"


def _repository_params(*, owner: str, repo: str) -> Dict[str, Any]:
    """The path parameters of a repository-level record."""
    return {PATH_OWNER: owner, PATH_REPO: repo}


def cmd_issue_list(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """``issue list``: print every page's issues of ``--state`` and ``--labels`` as one indented JSON list, each as
    answered, every entry carrying ``pull_request`` left out."""
    query: Dict[str, Any] = {QUERY_STATE: args.state, QUERY_PER_PAGE: GITHUB_MAX_PER_PAGE}
    if args.labels:
        query[QUERY_LABELS] = args.labels
    issues: List[Any] = [
        issue
        for issue in registry.pages(
            transport=transport,
            operation_id=OP_LIST_FOR_REPO,
            path_params=_repository_params(owner=owner, repo=repo),
            query=query,
        )
        if FIELD_PULL_REQUEST not in issue
    ]
    print_json(value=issues)


def add_list_verb(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add ``list`` to the ``issue`` group's ``subparsers`` (D9): ``--state`` and ``--labels``, ``cmd_issue_list`` as
    its ``handler``."""
    parser = subparsers.add_parser(name=CMD_LIST, help=LIST_HELP)
    parser.add_argument(OPTION_STATE, default=STATE_OPEN, choices=LIST_STATES, help=STATE_HELP)
    parser.add_argument(OPTION_LABELS, help=LABELS_HELP)
    parser.set_defaults(handler=cmd_issue_list)
