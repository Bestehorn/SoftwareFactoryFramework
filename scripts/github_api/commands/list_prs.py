"""The ``list-prs`` subcommand of the GitHub wrapper (issue #93, design.md D9, AC-7.2): the pull requests of one head
branch as one JSON list.

``register`` adds ``list-prs`` with ``--head BRANCH`` (required) and ``--state open|closed|all`` (default ``open``); its
parser carries ``cmd_list_prs`` as ``handler``, which the entry script calls as ``handler(transport=..., owner=...,
repo=..., args=...)``. The handler sends ``pulls/list`` through ``registry.pages`` with ``head`` ``<owner>:<branch>``,
the origin's owner as the handler receives it (GitHub: "Filter pulls by head user or head organization and branch name
in the format of ``user:ref-name``", docs.github.com/en/rest/pulls/pulls#list-pull-requests), ``state`` and
``per_page`` ``GITHUB_MAX_PER_PAGE``, follows ``link`` to the last page, and writes every pull request, each as
answered, as one indented JSON list with ``_common.print_json``; an empty list is printed as ``[]``, exit 0. A failed
request propagates as ``GitHubAPIError``: nothing on standard output, exit 1 (the entry script's ``_run_command``).

Every record id, path parameter and query name this module reads is its own constant; it imports no other command
module. Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
from typing import Any, Dict, List

from github_api import registry
from github_api.commands._common import print_json
from github_api.transport import Transport

# The record the verb sends (docs/api-reference/github/rest/pulls.md "List pull requests").
OP_PULLS_LIST = "pulls/list"

PATH_OWNER = "owner"
PATH_REPO = "repo"

QUERY_HEAD = "head"
QUERY_STATE = "state"
QUERY_PER_PAGE = "per_page"
GITHUB_MAX_PER_PAGE = 100  # GitHub REST caps per_page at 100 (``conventions.md`` "Pagination")
#: Between the owner and the branch of ``head``'s ``user:ref-name``.
HEAD_SEPARATOR = ":"

STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"
LIST_STATES = [STATE_OPEN, STATE_CLOSED, STATE_ALL]

CMD_LIST_PRS = "list-prs"
OPTION_HEAD = "--head"
OPTION_STATE = "--state"
LIST_PRS_HELP = (
    "List the pull requests whose head is BRANCH of the origin's owner, every page, as one JSON list: exit 0, also "
    "when none is listed; 1 host failure"
)
HEAD_HELP = "The head branch, without its owner (sent as <owner>:<branch>)"
STATE_HELP = "The pull requests' state (default: open)"


def _repository_params(*, owner: str, repo: str) -> Dict[str, Any]:
    """The path parameters of a repository-level record."""
    return {PATH_OWNER: owner, PATH_REPO: repo}


def head_filter(*, owner: str, branch: str) -> str:
    """``pulls/list``'s ``head`` for ``branch`` of ``owner``: ``<owner>:<branch>``."""
    return f"{owner}{HEAD_SEPARATOR}{branch}"


def cmd_list_prs(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """``list-prs``: print every page's pull requests of ``--head`` of ``owner`` in ``--state`` as one indented JSON
    list, each as answered."""
    pulls: List[Any] = list(
        registry.pages(
            transport=transport,
            operation_id=OP_PULLS_LIST,
            path_params=_repository_params(owner=owner, repo=repo),
            query={
                QUERY_HEAD: head_filter(owner=owner, branch=args.head),
                QUERY_STATE: args.state,
                QUERY_PER_PAGE: GITHUB_MAX_PER_PAGE,
            },
        )
    )
    print_json(value=pulls)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add ``list-prs`` to the entry script's ``subparsers``, carrying ``cmd_list_prs`` as its ``handler``."""
    parser = subparsers.add_parser(name=CMD_LIST_PRS, help=LIST_PRS_HELP)
    parser.add_argument(OPTION_HEAD, required=True, help=HEAD_HELP)
    parser.add_argument(OPTION_STATE, default=STATE_OPEN, choices=LIST_STATES, help=STATE_HELP)
    parser.set_defaults(handler=cmd_list_prs)
