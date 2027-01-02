"""The pull-request subcommands of the GitHub wrapper (design D5): ``create-pr``, ``get-pr``, ``get-pr-checks``,
``approve-pr``, ``merge-pr`` and ``delete-remote-branch``.

``register`` adds each subcommand with the fork's arguments — its ``_register_pr_subcommands``, names, types,
defaults, choices and required flags as it defines them, without ``--token-stdin`` (UB-1.1) — under argparse's default
``allow_abbrev``. Each subparser carries its handler as ``handler``, which the entry script calls as
``handler(transport=..., owner=..., repo=..., args=...)`` (D6). A handler sends the fork handler's requests on the
records of ``github_api/families/pulls.py``, ``checks.py``, ``repos.py`` and ``git.py`` through ``github_api.registry``
and writes the fork handler's standard output. The REST endpoints, one request each and none of them paged, but for
``create-pr``'s recovery:

- ``create-pr``: ``POST /repos/{owner}/{repo}/pulls`` (``pulls/create``) with ``title`` (``--title``, else the head
  branch), ``head``, ``base`` (``--base``, default ``main``) and ``body`` (``--body`` or ``--body-file``, left out when
  empty); the created pull request echoed as indented JSON. Issue #236: the transport raises a POST's 5xx on its first
  answer (a ``GitHubAPIError`` whose ``status_code`` is 500 to 599), so such an answer is logged as a warning and, after
  a pause of ``CREATE_RECOVERY_PAUSE_SECONDS`` through the module's ``time``, read back before any other request with
  ``GET /repos/{owner}/{repo}/pulls`` (``pulls/list``, every page) with ``head`` ``list_prs.head_filter`` of the owner
  and the head (a head that already holds ``:`` sent as given), ``base``, ``state`` ``open`` and ``per_page``
  ``GITHUB_MAX_PER_PAGE``. Exactly one listed is echoed as a created one; more than one raises ``GitHubAPIError``
  naming the count; none resends the same POST while fewer than ``CREATE_ATTEMPTS`` were sent, and a resend answered
  422 is read back once more, which lists exactly one or raises. Once ``CREATE_ATTEMPTS`` POSTs were answered a 5xx and
  each read-back listed none, ``GitHubAPIError`` carries the last answer's failure text and that count.
- ``get-pr``: ``GET /repos/{owner}/{repo}/pulls/{pull_number}`` (``pulls/get``), echoed as indented JSON.
- ``get-pr-checks``: ``pulls/get`` for the head commit, then ``GET /repos/{owner}/{repo}/commits/{ref}/check-runs``
  with ``per_page`` ``GITHUB_MAX_PER_PAGE`` (``checks/list-for-ref``, its first page only) and
  ``GET /repos/{owner}/{repo}/commits/{ref}/status`` with no query (``repos/get-combined-status-for-ref``, its first
  page only); one indented JSON summary of the head SHA, the mergeability, the combined status, each check run and each
  legacy commit status.
- ``approve-pr``: ``POST /repos/{owner}/{repo}/pulls/{pull_number}/reviews`` (``pulls/create-review``) with ``event``
  ``APPROVE`` and the ``--body`` comment when it is not empty; the review echoed as indented JSON. GitHub forbids
  approving your own PR; on that 422 the orchestrator falls back to polling for an external approval (see
  issue-work-orchestrator).
- ``merge-pr``: ``PUT /repos/{owner}/{repo}/pulls/{pull_number}/merge`` (``pulls/merge``) with ``merge_method``
  (``--method``, default ``merge``) and the ``--commit-message`` when it is not empty; the answer echoed as indented
  JSON. It serves ``"merge": "direct"`` projects; under the merge steward no agent merges.
- ``delete-remote-branch``: ``DELETE /repos/{owner}/{repo}/git/refs/heads/{branch}`` (``git/delete-ref``, whose
  ``ref`` is multi-segment, so a branch name keeps its ``/``); one ``Deleted remote branch: <branch>`` line.

Every error answer raises ``GitHubAPIError`` (exit 1), the own-PR approval's 422 included, but for the two answers
``create-pr`` reads back (issue #236): a 5xx to its POST, and a 422 to a resend. A first ``create-pr`` answer of any
other error raises at once, with no read-back and no pause.

The file options (issue #187, design.md D2): ``--title-file`` beside ``create-pr``'s ``--title``, ``--body-file``
beside ``approve-pr``'s ``--body`` and ``--commit-message-file`` beside ``merge-pr``'s ``--commit-message``, each
registered by ``text_file.add_text_pair`` in a mutually exclusive group, not required, under its inline option's
destination, so every handler reads the attribute it read before. ``approve-pr``'s ``--body-file`` is read by
``text_file.read_text_file``, not by ``_common.resolve_body``; ``create-pr``'s ``--body`` and ``--body-file`` stay
``add_body_arguments``' (UB-2). Both of a pair given is argparse's usage error, exit 2, before any request.
"""

from __future__ import annotations

import argparse
import logging
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

from github_api import registry
from github_api.commands._common import (
    ARG_BODY,
    FIELD_BODY,
    FIELD_CONCLUSION,
    FIELD_NAME,
    FIELD_STATE,
    FIELD_STATUS,
    FIELD_TITLE,
    add_body_arguments,
    print_json,
    print_line,
    resolve_body,
)
from github_api.commands.list_prs import HEAD_SEPARATOR, head_filter
from github_api.errors import GitHubAPIError
from github_api.text_file import add_text_pair
from github_api.transport import Transport

logger = logging.getLogger(name=__name__)

#: What a subparser's ``handler`` is: called with ``transport``, ``owner``, ``repo`` and ``args``; returns ``None`` or
#: an exit code (D6).
Handler = Callable[..., Optional[int]]

OP_PULLS_CREATE = "pulls/create"
#: ``create-pr``'s read-back after a server error (issue #236).
OP_PULLS_LIST = "pulls/list"
OP_PULLS_GET = "pulls/get"
OP_PULLS_CREATE_REVIEW = "pulls/create-review"
OP_PULLS_MERGE = "pulls/merge"
OP_CHECKS_LIST_FOR_REF = "checks/list-for-ref"
OP_COMBINED_STATUS_FOR_REF = "repos/get-combined-status-for-ref"
OP_GIT_DELETE_REF = "git/delete-ref"

PATH_OWNER = "owner"
PATH_REPO = "repo"
PATH_PULL_NUMBER = "pull_number"
PATH_REF = "ref"

QUERY_PER_PAGE = "per_page"
GITHUB_MAX_PER_PAGE = 100  # GitHub REST caps per_page at 100 (the fork's constant)
# The query names of ``create-pr``'s read-back (``pulls/list``, issue #236).
QUERY_HEAD = "head"
QUERY_BASE = "base"
QUERY_STATE = "state"
STATE_OPEN = "open"

# Issue #236: the recovery of a ``create-pr`` whose POST got a server error.
#: The most ``pulls/create`` POSTs one ``create-pr`` sends while each is answered a 5xx and read back as none.
CREATE_ATTEMPTS = 3
#: The pause before every read-back; GitHub gives no figure for how soon a server error passes, so it is the forge
#: suite's own bound (``test/forge/ephemeral.py`` ``SERVER_ERROR_PAUSE_SECONDS``).
CREATE_RECOVERY_PAUSE_SECONDS = 5.0
#: AC-1's "5xx answer": a ``GitHubAPIError`` of ``pulls/create`` whose ``status_code`` is 500 to 599.
SERVER_ERROR_STATUSES = range(500, 600)
#: The status GitHub refuses a ``pulls/create`` with while a pull request of its head into its base is open: a
#: resend's answer when the POST answered a 5xx did open it after all.
STATUS_UNPROCESSABLE = 422

# The fork's field names that only the pull-request commands read or write.
FIELD_HEAD = "head"
FIELD_BASE = "base"
FIELD_SHA = "sha"
FIELD_MERGEABLE = "mergeable"
FIELD_MERGEABLE_STATE = "mergeable_state"
FIELD_COMBINED_STATUS = "combined_status"
FIELD_CHECK_RUNS = "check_runs"
FIELD_STATUSES = "statuses"
FIELD_CONTEXT = "context"
FIELD_DESCRIPTION = "description"
FIELD_EVENT = "event"
FIELD_MERGE_METHOD = "merge_method"
FIELD_COMMIT_MESSAGE = "commit_message"

REVIEW_EVENT_APPROVE = "APPROVE"
BASE_DEFAULT = "main"
MERGE_METHOD_MERGE = "merge"
MERGE_METHOD_SQUASH = "squash"
MERGE_METHOD_REBASE = "rebase"
MERGE_METHODS = [MERGE_METHOD_MERGE, MERGE_METHOD_SQUASH, MERGE_METHOD_REBASE]
#: A branch's reference below ``refs/``, as ``git/delete-ref`` takes it.
BRANCH_REF_PREFIX = "heads/"
DELETED_BRANCH_LINE = "Deleted remote branch: {branch}"

CMD_CREATE_PR = "create-pr"
CMD_GET_PR = "get-pr"
CMD_GET_PR_CHECKS = "get-pr-checks"
CMD_APPROVE_PR = "approve-pr"
CMD_MERGE_PR = "merge-pr"
CMD_DELETE_REMOTE_BRANCH = "delete-remote-branch"

ARG_PR_NUMBER = "pr_number"
ARG_BRANCH = "branch"
OPTION_HEAD = "--head"
OPTION_BASE = "--base"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
OPTION_METHOD = "--method"
OPTION_COMMIT_MESSAGE = "--commit-message"
#: The ``argparse`` destinations of ``--title`` and ``--commit-message``, each shared with its file option; ``--body``'s
#: is ``_common.ARG_BODY``.
DEST_TITLE = "title"
DEST_COMMIT_MESSAGE = "commit_message"
TITLE_HELP = "The pull request's title (default: the head branch)"
#: The fork's help of ``approve-pr --body`` and ``merge-pr --commit-message``, verbatim.
REVIEW_BODY_HELP = "Optional review comment"
COMMIT_MESSAGE_HELP = "Optional merge commit message"


def _repository_params(*, owner: str, repo: str) -> Dict[str, Any]:
    """The path parameters of a repository-level record."""
    return {PATH_OWNER: owner, PATH_REPO: repo}


def _pull_params(*, owner: str, repo: str, pull_number: int) -> Dict[str, Any]:
    """The path parameters of a pull-request-level record."""
    return {PATH_OWNER: owner, PATH_REPO: repo, PATH_PULL_NUMBER: pull_number}


def _ref_params(*, owner: str, repo: str, ref: str) -> Dict[str, Any]:
    """The path parameters of a record addressed by a git reference (``ref`` multi-segment in each such record)."""
    return {PATH_OWNER: owner, PATH_REPO: repo, PATH_REF: ref}


@dataclass(frozen=True)
class _PullRequestCreation:
    """One ``create-pr``'s pull request (issue #236): the ``pulls/create`` payload it POSTs to ``owner``/``repo``, and
    the ``pulls/list`` read-back that finds the pull request a POST answered a server error may have opened."""

    transport: Transport
    owner: str
    repo: str
    payload: Mapping[str, Any]

    @property
    def base(self) -> str:
        """The payload's base branch."""
        return str(self.payload[FIELD_BASE])

    @property
    def read_back_head(self) -> str:
        """``pulls/list``'s ``head`` for the payload's head: as given when it already holds ``HEAD_SEPARATOR`` (GitHub's
        ``user:ref-name``), else ``list_prs.head_filter`` of ``owner`` and it."""
        head = str(self.payload[FIELD_HEAD])
        if HEAD_SEPARATOR in head:
            return head
        return head_filter(owner=self.owner, branch=head)

    def post(self) -> Any:
        """Send the ``pulls/create`` POST once and return the created pull request."""
        return registry.call(
            transport=self.transport,
            operation_id=OP_PULLS_CREATE,
            path_params=_repository_params(owner=self.owner, repo=self.repo),
            body=self.payload,
        )

    def read_back(self) -> List[Any]:
        """After a pause of ``CREATE_RECOVERY_PAUSE_SECONDS`` through the module's ``time``, every page's open pull
        requests of ``read_back_head`` into ``base``, in page order; a failed request raises ``GitHubAPIError``."""
        time.sleep(CREATE_RECOVERY_PAUSE_SECONDS)  # positional: time.sleep takes its seconds positional-only
        return list(
            registry.pages(
                transport=self.transport,
                operation_id=OP_PULLS_LIST,
                path_params=_repository_params(owner=self.owner, repo=self.repo),
                query={
                    QUERY_HEAD: self.read_back_head,
                    QUERY_BASE: self.base,
                    QUERY_STATE: STATE_OPEN,
                    QUERY_PER_PAGE: GITHUB_MAX_PER_PAGE,
                },
            )
        )

    def the_one(self, *, listed: Sequence[Any]) -> Any:
        """The one pull request of ``listed``, a read-back's; any other count raises ``GitHubAPIError`` naming it."""
        if len(listed) != 1:
            raise GitHubAPIError(
                message=(
                    f"create-pr: after a server error, the read-back lists {len(listed)} open pull requests of "
                    f"{self.read_back_head} into {self.base}, not exactly one"
                )
            )
        return listed[0]


def _is_server_error(*, error: GitHubAPIError) -> bool:
    """Whether ``error`` is a 5xx answer: its ``status_code`` is one of ``SERVER_ERROR_STATUSES``."""
    return error.status_code is not None and error.status_code in SERVER_ERROR_STATUSES


def _server_errors_spent(*, error: GitHubAPIError, creation: _PullRequestCreation) -> GitHubAPIError:
    """AC-4's error once ``CREATE_ATTEMPTS`` POSTs were answered a 5xx and each read-back listed none: the last
    answer's failure text, status and details, and that count."""
    return GitHubAPIError(
        message=(
            f"{error}; {CREATE_ATTEMPTS} POSTs of create-pr were answered a server error, each read back with no open "
            f"pull request of {creation.read_back_head} into {creation.base}"
        ),
        status_code=error.status_code,
        details=error.details,
    )


def _create_recovering(*, creation: _PullRequestCreation) -> Any:
    """Issue #236: POST ``creation`` and return the pull request it opened.

    A POST answered a 5xx is logged as a warning and followed by ``creation.read_back`` before any other request
    (AC-1): exactly one listed is returned; more than one raises ``GitHubAPIError`` naming the count (AC-2); none,
    while fewer than ``CREATE_ATTEMPTS`` POSTs were sent, resends the same POST (AC-3). A resend answered 422 gets one
    more read-back, which lists exactly one or raises (AC-3). The ``CREATE_ATTEMPTS``-th 5xx whose read-back lists none
    raises ``_server_errors_spent`` (AC-4). A first answer of any other error raises as it came, with no read-back and
    no pause (UB-2)."""
    sent = 1
    while True:
        try:
            return creation.post()
        except GitHubAPIError as error:
            if sent > 1 and error.status_code == STATUS_UNPROCESSABLE:
                logger.warning("create-pr: the resend was refused (%s); reading the pull request back once more", error)
                return creation.the_one(listed=creation.read_back())
            if not _is_server_error(error=error):
                raise
            logger.warning(
                "create-pr: %s (POST %d of at most %d); reading the pull request back", error, sent, CREATE_ATTEMPTS
            )
            listed = creation.read_back()
            if listed:
                return creation.the_one(listed=listed)
            if sent >= CREATE_ATTEMPTS:
                raise _server_errors_spent(error=error, creation=creation) from error
        sent += 1


def cmd_create_pr(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Open a pull request of ``--head`` into ``--base``, titled ``--title`` or else the head branch, with the body when
    it is not empty; print the created pull request.

    Issue #236: a POST answered a 5xx is read back, after a pause, as the open pull requests of the head into the base:
    the one listed is printed as a created one, none resends the same POST, at most ``CREATE_ATTEMPTS`` in all, and a
    resend answered 422 is read back once more (``_create_recovering``). A first answer of any other error raises at
    once, with no read-back and no pause."""
    payload: Dict[str, Any] = {
        FIELD_TITLE: args.title or args.head,
        FIELD_HEAD: args.head,
        FIELD_BASE: args.base,
    }
    resolved_body = resolve_body(args=args)
    if resolved_body:
        payload[FIELD_BODY] = resolved_body
    creation = _PullRequestCreation(transport=transport, owner=owner, repo=repo, payload=payload)
    print_json(value=_create_recovering(creation=creation))


def cmd_get_pr(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Print the pull request as indented JSON."""
    data = registry.call(
        transport=transport,
        operation_id=OP_PULLS_GET,
        path_params=_pull_params(owner=owner, repo=repo, pull_number=args.pr_number),
    )
    print_json(value=data)


def _check_run_summary(*, run: Mapping[str, Any]) -> Dict[str, Any]:
    """One check run as the fork's summary lists it: its name, status and conclusion."""
    return {FIELD_NAME: run[FIELD_NAME], FIELD_STATUS: run[FIELD_STATUS], FIELD_CONCLUSION: run.get(FIELD_CONCLUSION)}


def _status_summary(*, status: Mapping[str, Any]) -> Dict[str, Any]:
    """One legacy commit status as the fork's summary lists it: its context, state and description."""
    return {
        FIELD_CONTEXT: status[FIELD_CONTEXT],
        FIELD_STATE: status[FIELD_STATE],
        FIELD_DESCRIPTION: status.get(FIELD_DESCRIPTION),
    }


def cmd_get_pr_checks(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Print the combined CI state of the pull request's head commit: the Checks API's check runs (one page of
    ``GITHUB_MAX_PER_PAGE``) beside the legacy commit-status API's combined state and statuses, as the fork reads
    them; the orchestrator polls this to decide when CI is green."""
    pull = registry.call(
        transport=transport,
        operation_id=OP_PULLS_GET,
        path_params=_pull_params(owner=owner, repo=repo, pull_number=args.pr_number),
    )
    head_sha = pull[FIELD_HEAD][FIELD_SHA]
    ref_params = _ref_params(owner=owner, repo=repo, ref=head_sha)
    check_runs = registry.call(
        transport=transport,
        operation_id=OP_CHECKS_LIST_FOR_REF,
        path_params=ref_params,
        query={QUERY_PER_PAGE: GITHUB_MAX_PER_PAGE},
    )
    combined = registry.call(transport=transport, operation_id=OP_COMBINED_STATUS_FOR_REF, path_params=ref_params)
    summary = {
        FIELD_HEAD: head_sha,
        FIELD_MERGEABLE: pull.get(FIELD_MERGEABLE),
        FIELD_MERGEABLE_STATE: pull.get(FIELD_MERGEABLE_STATE),
        FIELD_COMBINED_STATUS: combined.get(FIELD_STATE),
        FIELD_CHECK_RUNS: [_check_run_summary(run=run) for run in check_runs.get(FIELD_CHECK_RUNS, [])],
        FIELD_STATUSES: [_status_summary(status=status) for status in combined.get(FIELD_STATUSES, [])],
    }
    print_json(value=summary)


def cmd_approve_pr(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Submit an APPROVE review on the pull request, with the ``--body`` comment when it is not empty; print the review.

    GitHub forbids approving your own PR; on that 422 the orchestrator falls back to polling for an external approval
    (see issue-work-orchestrator).
    """
    payload: Dict[str, Any] = {FIELD_EVENT: REVIEW_EVENT_APPROVE}
    if args.body:
        payload[FIELD_BODY] = args.body
    data = registry.call(
        transport=transport,
        operation_id=OP_PULLS_CREATE_REVIEW,
        path_params=_pull_params(owner=owner, repo=repo, pull_number=args.pr_number),
        body=payload,
    )
    print_json(value=data)


def cmd_merge_pr(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Merge the pull request by ``--method``, with the ``--commit-message`` when it is not empty; print the answer."""
    payload: Dict[str, Any] = {FIELD_MERGE_METHOD: args.method}
    if args.commit_message:
        payload[FIELD_COMMIT_MESSAGE] = args.commit_message
    data = registry.call(
        transport=transport,
        operation_id=OP_PULLS_MERGE,
        path_params=_pull_params(owner=owner, repo=repo, pull_number=args.pr_number),
        body=payload,
    )
    print_json(value=data)


def cmd_delete_remote_branch(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Delete the branch's reference on the remote, its ``/`` kept, and print one confirming line."""
    registry.call(
        transport=transport,
        operation_id=OP_GIT_DELETE_REF,
        path_params=_ref_params(owner=owner, repo=repo, ref=f"{BRANCH_REF_PREFIX}{args.branch}"),
    )
    print_line(text=DELETED_BRANCH_LINE.format(branch=args.branch))


def _add_command(
    *, subparsers: argparse._SubParsersAction[argparse.ArgumentParser], name: str, help_text: str, handler: Handler
) -> argparse.ArgumentParser:
    """The subparser ``name`` with the fork's help text, carrying ``handler`` as ``handler`` (D6)."""
    parser = subparsers.add_parser(name=name, help=help_text)
    parser.set_defaults(handler=handler)
    return parser


def _register_lifecycle(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """``create-pr``, ``get-pr`` and ``get-pr-checks``, as the fork's ``_register_pr_subcommands``."""
    parser = _add_command(
        subparsers=subparsers, name=CMD_CREATE_PR, help_text="Create a pull request", handler=cmd_create_pr
    )
    parser.add_argument(OPTION_HEAD, required=True)
    parser.add_argument(OPTION_BASE, default=BASE_DEFAULT)
    title = parser.add_mutually_exclusive_group()
    add_text_pair(group=title, option=OPTION_TITLE, dest=DEST_TITLE, help_text=TITLE_HELP)
    add_body_arguments(parser=parser)

    parser = _add_command(
        subparsers=subparsers, name=CMD_GET_PR, help_text="Show a single pull request", handler=cmd_get_pr
    )
    parser.add_argument(ARG_PR_NUMBER, type=int)

    parser = _add_command(
        subparsers=subparsers,
        name=CMD_GET_PR_CHECKS,
        help_text="Show combined CI check state for a PR's head commit",
        handler=cmd_get_pr_checks,
    )
    parser.add_argument(ARG_PR_NUMBER, type=int)


def _register_landing(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """``approve-pr``, ``merge-pr`` and ``delete-remote-branch``, as the fork's ``_register_pr_subcommands``."""
    parser = _add_command(
        subparsers=subparsers,
        name=CMD_APPROVE_PR,
        help_text="Submit an APPROVE review on a PR",
        handler=cmd_approve_pr,
    )
    parser.add_argument(ARG_PR_NUMBER, type=int)
    body = parser.add_mutually_exclusive_group()
    add_text_pair(group=body, option=OPTION_BODY, dest=ARG_BODY, help_text=REVIEW_BODY_HELP)

    parser = _add_command(
        subparsers=subparsers, name=CMD_MERGE_PR, help_text="Merge a pull request", handler=cmd_merge_pr
    )
    parser.add_argument(ARG_PR_NUMBER, type=int)
    parser.add_argument(OPTION_METHOD, default=MERGE_METHOD_MERGE, choices=MERGE_METHODS)
    commit_message = parser.add_mutually_exclusive_group()
    add_text_pair(
        group=commit_message, option=OPTION_COMMIT_MESSAGE, dest=DEST_COMMIT_MESSAGE, help_text=COMMIT_MESSAGE_HELP
    )

    parser = _add_command(
        subparsers=subparsers,
        name=CMD_DELETE_REMOTE_BRANCH,
        help_text="Delete a remote branch",
        handler=cmd_delete_remote_branch,
    )
    parser.add_argument(ARG_BRANCH, help="Branch name (without refs/heads/)")


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the pull-request subcommands to the entry script's ``subparsers``, each carrying its handler (D6)."""
    _register_lifecycle(subparsers=subparsers)
    _register_landing(subparsers=subparsers)
