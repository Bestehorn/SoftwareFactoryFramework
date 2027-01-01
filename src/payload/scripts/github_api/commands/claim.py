"""The claim subcommands of the GitHub wrapper (design D5): ``start-issue``, ``release-issue``, ``claim-check``,
``label-add``, ``label-remove``, ``assign`` and the list verb ``list-claims`` (issue #191 DL-006), each also spelled
``issue start|release|claim-check|label-add|label-remove|assign|claims`` in the nested ``issue`` group.

The two spellings of a verb are one ``ClaimSubcommand`` (``CLAIM_SUBCOMMANDS``): ONE argument helper and ONE handler,
so they can never accept different flags or behave differently, as the fork's ``ISSUE_GROUP_DISPATCH`` maps every
nested verb onto its flat handler. ``register`` adds each flat subcommand and the ``issue`` group with the fork's
arguments (``_add_start_issue_arguments``, ``_add_release_issue_arguments``, ``_add_label_add_arguments``,
``_add_label_remove_arguments``, ``_add_assign_arguments`` and the bare ``issue_number``), without ``--token-stdin``
(UB-1.1), and with the options issue #101 adds (its design D8): ``--host`` and ``--run-id`` on the start and release
verbs and ``--claim-host`` on the release verb, each defaulting to ``None`` and checked by its ``claim_label`` type
function (``claimer_host``, ``claimer_run``), so a value no claim can record is argparse's usage error (exit 2). Each
subparser carries its handler as ``handler``, called as ``handler(transport=..., owner=..., repo=..., args=...)`` (D6).
After the claim spellings, ``register`` adds the backlog search ``issue search`` to the same nested group with
``_issue_search.add_search_verb`` (issue #84 design D1), which holds that verb's arguments and handler, and then the
issue listing ``issue list`` with ``_issue_list.add_list_verb`` (issue #93 design D9), which holds that verb's.

A claim is exclusive across hosts (issue #101): a claim of issue N creates the repository label ``sff-claim-<N>``
(``claim_label.CLAIM_LABEL_PREFIX``) and never applies it to an issue. GitHub refuses a second label of one name, so
that create orders concurrent claimers, and the label's description names the claimer: a host and a run, which
``resolve_claimer`` resolves from ``--host`` (by default ``socket.gethostname()``) and ``--run-id`` (by default
``claim_label.CLAIM_RUN_DEFAULT``). A claim is live exactly while its claim label exists. A claim handler sends the
fork handler's requests on the ``issues`` and ``users`` families' records through ``github_api.registry``, and the
claim label's, and writes the fork handler's indented-JSON standard output:

- ``start-issue``: ``issues/get``, refusing an issue that is not open; the claimer, then ``users/get-authenticated``
  for the working identity; refusing another login's assignment unless ``--force``; ``issues/get-label`` of the claim
  label, a ``404`` meaning none. A claim label naming this claimer is re-claimed (``--strict`` refuses it); one naming
  another claimer, or none, is refused, ``--force`` or not. With none, a claim made without one
  (``carries_legacy_claim``: the ``in-progress`` label or any assignee) is refused unless ``--force``; else
  ``issues/create-label`` creates the claim label, colour ``CLAIM_LABEL_COLOR``, and on any error re-reads it: naming
  this claimer it was acquired (the create's answer was lost), naming another the race was lost (refused); absent
  after a create that answered the name is taken (``422`` ``already_exists``), the race was lost to a create the read
  does not show yet (refused, naming the claim label); absent otherwise the create's error is raised. An acquired
  label is followed by the claim record comment (``issues/create-comment`` of ``CLAIM_RECORD_FORMAT``, which
  ``registry.send`` marks once). Then ``issues/add-labels`` and
  ``issues/add-assignees``, each only when not yet satisfied; then a fresh ``issues/get`` and ``issues/get-label``
  that must show the label, the assignment and the claim label naming this claimer, else exit 1.
- ``release-issue``: ``issues/get-label`` of the claim label, then ``issues/get``. A plain release resolves the
  claimer only when the claim label exists: one naming this claimer is retired (``issues/delete-label``) before the
  issue step; one naming another claimer, or none, is refused with nothing written. ``--claim-host H`` (``--host`` and
  ``--run-id`` not read) retires a claim label naming host H, whatever its run, before the issue step, and writes
  nothing otherwise, exit 0. A retire answering ``404`` means another release retired it and clears the issue itself:
  nothing more is written, exit 0. The issue step, also run by a plain release with no claim label:
  ``users/get-authenticated`` only when the issue has assignees; ``issues/remove-label`` of ``in-progress`` alone, as
  ``label-remove`` sends it (one ``DELETE``, never the fork's whole-set ``PATCH``, so a label added since the read is
  kept), the verdict listing the labels it answers; ``issues/remove-assignees`` for your own login only. The verdict's
  ``claimed`` is true only while a claim label remains.
- ``claim-check``: ``issues/get`` and ``issues/get-label``, writing nothing; exit 3 when the issue is open and has none
  of the claim label, the ``in-progress`` label and an assignee, else 0 — a contract the claim-before-worktree gate
  keys on.
- ``label-add``: ``issues/add-labels``; ``label-remove``: ``issues/remove-label``, the name percent-encoded as one
  path segment; ``assign``: ``issues/add-assignees`` for ``--me`` (``users/get-authenticated``) or ``--user``, or for
  ``--unassign`` an ``issues/get`` and ``issues/remove-assignees`` of the current assignees.
- ``list-claims``: every page of ``issues/list-labels-for-repo`` (``per_page`` ``_issue_list.GITHUB_MAX_PER_PAGE``),
  writing nothing, and one indented JSON list sorted by number of the labels whose name ``claim_label.issue_of_label``
  reads: ``{number, host, run}`` where ``claimer_of`` reads the description, else ``{number, description}``.

Team mode (issue #191 design C3): in a no-commit install whose mode record names a claims place and to which no
companion is bound, the entry script's ``_refuse_no_commit`` checks the place and stores it on ``args`` as
``DEST_CLAIMS_PLACE``, a ``ClaimsRepository``; outside team mode it stores ``None`` and every verb above runs as
described. With a place, ``start-issue``, ``release-issue`` and ``claim-check`` run their team functions, which call
the same label helpers with the place's owner and repository and read the target only through ``issues/get``:

- ``_team_start``: ``issues/get`` of the target issue, refusing one that is not open; the claimer; ``issues/get-label``
  on the place; none: the create of ``_acquire_claim_label`` on the place, its race handling unchanged; a label: the
  refusal of another claimer or none, ``--force`` or not, and of this claimer under ``--strict``; then a fresh
  ``issues/get-label`` on the place that must name this claimer, else exit 1. It prints ``{number, state, claims,
  claimed, verified}``; no login read, assignment, ``in-progress`` label or claim record.
- ``_team_release``: ``issues/get-label`` on the place; none prints ``{number, claims, claimed: false}``; a label is
  retired on the place as a plain release or ``--claim-host H`` decides above, its ``404`` counting as retired, and
  otherwise left, ``claimed`` true. Nothing is sent to the target.
- ``_team_claim_check``: ``issues/get`` of the target issue and ``issues/get-label`` on the place; ``claimed`` is the
  place's label alone, the target's ``in-progress`` label and assignees not counted; exit 3 when the issue is open and
  unclaimed, else 0. It prints today's keys and ``claims``.

``list-claims`` reads the place's labels in team mode, the target's otherwise. A team refusal over a label that names
no claimer names the label and the claims place, to be deleted there by a person who can write there, in place of
the ``call`` it names outside team mode.

Companion mode (issue #186 design C3): where a companion is bound to the no-commit install, the entry script's
``_route`` hands every verb here the companion's owner and repository in place of the target's and stores ``None`` as
``DEST_CLAIMS_PLACE``, whatever claims place the mode record names, so each verb runs its committed body above on the
companion: the claim label, the claim record, the ``in-progress`` label and the assignee are taken, checked and
released there, and ``list-claims`` lists the companion's claim labels. No team function runs and no claims place is
read.

Every refusal raises ``GitHubAPIError`` (exit 1), its message naming the claim's holder or the claim label.
"""

from __future__ import annotations

import argparse
import json
import logging
import socket
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from github_api import registry
from github_api.claim_label import (
    CLAIM_LABEL_PREFIX,
    CLAIM_RECORD_FORMAT,
    CLAIM_RUN_DEFAULT,
    CLAIMER_HOST_MAX_LENGTH,
    CLAIMER_RUN_MAX_LENGTH,
    Claimer,
    claimer_host,
    claimer_of,
    claimer_run,
    description_of,
    issue_of_label,
)
from github_api.commands._common import FIELD_BODY, FIELD_LABELS, FIELD_NAME, FIELD_NUMBER, FIELD_STATE, print_json
from github_api.commands._issue_list import GITHUB_MAX_PER_PAGE, add_list_verb
from github_api.commands._issue_search import add_search_verb
from github_api.errors import GitHubAPIError
from github_api.transport import Transport

logger = logging.getLogger(name=__name__)

#: What a subparser's ``handler`` is: called with ``transport``, ``owner``, ``repo`` and ``args``; returns ``None`` or
#: an exit code (D6).
Handler = Callable[..., Optional[int]]
#: What registers one verb's arguments on a parser, called as ``add_arguments(parser=...)``.
ArgumentHelper = Callable[..., None]

OP_GET = "issues/get"
OP_ADD_LABELS = "issues/add-labels"
OP_REMOVE_LABEL = "issues/remove-label"
OP_ADD_ASSIGNEES = "issues/add-assignees"
OP_REMOVE_ASSIGNEES = "issues/remove-assignees"
OP_GET_AUTHENTICATED = "users/get-authenticated"
# The claim label's records (issue #101 design D1) and the claim record comment's (D2).
OP_GET_LABEL = "issues/get-label"
OP_CREATE_LABEL = "issues/create-label"
OP_DELETE_LABEL = "issues/delete-label"
OP_CREATE_COMMENT = "issues/create-comment"
#: The list verb's record (issue #191 design C3; ``rest/issues.md`` "List labels for a repository").
OP_LIST_LABELS = "issues/list-labels-for-repo"
QUERY_PER_PAGE = "per_page"

PATH_OWNER = "owner"
PATH_REPO = "repo"
PATH_ISSUE_NUMBER = "issue_number"
PATH_LABEL_NAME = "name"

FIELD_ASSIGNEES = "assignees"
FIELD_LOGIN = "login"
FIELD_COLOR = "color"
FIELD_DESCRIPTION = "description"

KEY_CLAIMED = "claimed"
KEY_EXIT_CODE = "exit_code"
#: ``True`` in the ``start-issue`` verdict only when a FRESH re-read showed both the label and the assignment.
KEY_VERIFIED = "verified"
#: The logins a ``release-issue`` or ``assign --unassign`` verdict dropped.
KEY_UNASSIGNED = "unassigned"
#: The claim label a refusal's details name.
KEY_CLAIM_LABEL = "claim_label"
#: The claims place a team verdict names (issue #191 design C3), and a list entry's holder.
KEY_CLAIMS = "claims"
KEY_HOST = "host"
KEY_RUN = "run"
#: The ``argparse.Namespace`` attribute the entry script stores the claims place under (issue #191 design C3, DL-007):
#: a ``ClaimsRepository`` in team mode, else ``None``.
DEST_CLAIMS_PLACE = "claims_place"
#: What separates a claims place's owner from its name.
PLACE_SEPARATOR = "/"

#: The canonical "someone is working this issue" label (the fork's ``LABEL_IN_PROGRESS``).
LABEL_IN_PROGRESS = "in-progress"
ISSUE_STATE_OPEN = "open"
LABEL_SEPARATOR = ","
#: The claim label's colour in the form ``issues/create-label`` takes it: hexadecimal, without a leading ``#``
#: (``rest/issues.md`` "Create a label").
CLAIM_LABEL_COLOR = "ededed"
#: The status of a read or a retire that found no claim label.
STATUS_NOT_FOUND = 404
#: What ``issues/create-label`` answers when the name is taken (design D1): ``422`` with an ``errors[]`` entry whose
#: ``code`` is ``already_exists`` (``rest/issues.md`` "Create a label").
STATUS_UNPROCESSABLE = 422
FIELD_ERRORS = "errors"
FIELD_CODE = "code"
ERROR_CODE_ALREADY_EXISTS = "already_exists"

# ``claim-check``'s exit statuses, a contract with the claim-before-worktree gate: do not renumber them.
EXIT_OK = 0
EXIT_OPEN_AND_UNCLAIMED = 3

CMD_START_ISSUE = "start-issue"
CMD_RELEASE_ISSUE = "release-issue"
CMD_CLAIM_CHECK = "claim-check"
CMD_LABEL_ADD = "label-add"
CMD_LABEL_REMOVE = "label-remove"
CMD_ASSIGN = "assign"
CMD_ISSUE_GROUP = "issue"
CMD_ISSUE_GROUP_START = "start"
CMD_ISSUE_GROUP_RELEASE = "release"
#: The list verb's two spellings (issue #191 DL-006).
CMD_LIST_CLAIMS = "list-claims"
CMD_ISSUE_GROUP_CLAIMS = "claims"
CMD_CALL = "call"
#: The ``argparse`` ``dest`` of the verb chosen inside the nested group (the fork's ``DEST_ISSUE_SUBCOMMAND``).
DEST_ISSUE_SUBCOMMAND = "issue_subcommand"

ARG_ISSUE_NUMBER = "issue_number"
OPTION_FORCE = "--force"
OPTION_STRICT = "--strict"
OPTION_LABELS = "--labels"
OPTION_LABEL = "--label"
OPTION_ME = "--me"
OPTION_USER = "--user"
OPTION_UNASSIGN = "--unassign"
# The claimer's options (issue #101 design D8).
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_CLAIM_HOST = "--claim-host"
OPTION_PATH = "--path"
ACTION_STORE_TRUE = "store_true"

# The fork's help texts, and the claim label's (issue #101).
CLAIM_CHECK_HELP = (
    "READ-ONLY claim probe (writes nothing): exit 0 = claimed (the claim label sff-claim-<N>, the 'in-progress' label "
    "or an assignee) or not open, exit 3 = OPEN and UNCLAIMED, exit 1 = API error. The claim-before-worktree gate "
    "blocks ONLY on exit 3."
)
START_ISSUE_HELP = (
    "THE claim: idempotent AND fail-closed, exclusive per claimer (--host, --run-id). Refuses a non-open issue, a "
    "claim label sff-claim-<N> naming another host or run, and a claim without that label unless --force; CREATES the "
    "claim label, posts the claim record, ADDS the 'in-progress' label additively, assigns you, then RE-READS to "
    "verify all three landed (exit 1 if not)."
)
RELEASE_ISSUE_HELP = (
    "Release a claim: RETIRE the claim label sff-claim-<N> when it names this claimer (or, with --claim-host H, host "
    "H), then REMOVE the 'in-progress' label AND your own assignment (inverts start-issue); another claimer's claim "
    "label is refused (exit 1)"
)
RELEASE_ALIAS_HELP = "Alias of release-issue: retire this claimer's claim label, then drop the label + your assignment"
LABEL_ADD_HELP = (
    "ADD labels without touching the others (POST .../labels). Use this instead of "
    "'update-issue --labels', whose 'labels' field REPLACES the whole set and drops siblings."
)
LABEL_REMOVE_HELP = "REMOVE exactly one label, leaving every other label intact (DELETE .../labels/{name})"
ASSIGN_HELP = "Set or clear the assignee via the additive assignees endpoints (--me / --user LOGIN / --unassign)"
ISSUE_GROUP_HELP = (
    "Nested claim verbs: 'issue claim-check|start|release|label-add|label-remove|assign <n>', the claim listing "
    "'issue claims', the backlog search 'issue search QUERY' and the issue listing 'issue list'"
)
LIST_CLAIMS_HELP = (
    "READ-ONLY: list every claim label sff-claim-<N> of the repository (in team mode, of the claims place) as one JSON "
    "list sorted by N, each naming its holder's host and run, or its description when it names none"
)
FORCE_HELP = (
    "Claim an issue assigned to another login, or carrying a claim made without a claim label (a deliberate take-over; "
    "refused without this); never a live claim label of another host or run"
)
STRICT_HELP = (
    "Also refuse a claim this claimer ALREADY HOLDS (its claim label names you), demanding a fresh acquisition"
)
CLAIMER_ID_TEXT = "ASCII letters, digits, '.', '_' and '-', starting with a letter or digit"
HOST_HELP = (
    f"The claimer's host id, recorded in the claim label (default: this machine's host name): {CLAIMER_ID_TEXT}, at "
    f"most {CLAIMER_HOST_MAX_LENGTH} characters"
)
RUN_ID_HELP = (
    f"The claimer's run id, recorded in the claim label (default: '{CLAIM_RUN_DEFAULT}'; pass the run's "
    f"registry-derived id): {CLAIMER_ID_TEXT}, at most {CLAIMER_RUN_MAX_LENGTH} characters"
)
CLAIM_HOST_HELP = (
    "Retire the claim of host H whatever its run, then clear the issue; writes nothing and exits 0 when the claim "
    f"label names another host or none. {OPTION_HOST} and {OPTION_RUN_ID} are not read"
)


@dataclass(frozen=True)
class ClaimLabel:
    """An issue's claim label as ``issues/get-label`` answered it: its name and its description (``None`` when it has
    none, or one that is not text)."""

    name: str
    description: Optional[str]

    @property
    def holder(self) -> Optional[Claimer]:
        """The claimer the description names; ``None`` when it names none (``claim_label.claimer_of``)."""
        if self.description is None:
            return None
        return claimer_of(description=self.description)


@dataclass(frozen=True)
class ClaimsRepository:
    """A team's claims place (issue #191 design C3): the repository ``owner``/``repo``, not the target, on which the
    claim verbs take, check and retire the claim labels in team mode. The entry script's ``_refuse_no_commit`` builds
    it from the mode record's ``claims`` member and stores it on ``args`` as ``DEST_CLAIMS_PLACE``."""

    owner: str
    repo: str

    @property
    def full_name(self) -> str:
        """How a verdict and a message name the place: ``<owner>/<name>``."""
        return f"{self.owner}{PLACE_SEPARATOR}{self.repo}"


def _claims_place_of(*, args: argparse.Namespace) -> Optional[ClaimsRepository]:
    """The claims place the entry script stored on ``args`` (``DEST_CLAIMS_PLACE``); ``None`` outside team mode, and
    for a namespace no entry script filled."""
    place: Optional[ClaimsRepository] = getattr(args, DEST_CLAIMS_PLACE, None)
    return place


def _issue_params(*, owner: str, repo: str, issue_number: int) -> Dict[str, Any]:
    """The path parameters of an issue-level record."""
    return {PATH_OWNER: owner, PATH_REPO: repo, PATH_ISSUE_NUMBER: issue_number}


def _repository_params(*, owner: str, repo: str) -> Dict[str, Any]:
    """The path parameters of a repository-level record."""
    return {PATH_OWNER: owner, PATH_REPO: repo}


def claim_label_name(*, issue_number: int) -> str:
    """The name of issue ``issue_number``'s claim label: ``CLAIM_LABEL_PREFIX`` and the number, no caller text."""
    return f"{CLAIM_LABEL_PREFIX}{issue_number}"


def _claim_label_params(*, owner: str, repo: str, issue_number: int) -> Dict[str, Any]:
    """The path parameters of issue ``issue_number``'s claim label (``issues/get-label``, ``issues/delete-label``)."""
    return {**_repository_params(owner=owner, repo=repo), PATH_LABEL_NAME: claim_label_name(issue_number=issue_number)}


def resolve_claimer(*, host: Optional[str] = None, run_id: Optional[str] = None) -> Claimer:
    """The claimer of a start or a plain release (issue #101 design D2): ``host``, by default this machine's host name
    (``socket.gethostname()``), and ``run_id``, by default ``CLAIM_RUN_DEFAULT``. A host or run id that no claim can
    record raises ``GitHubAPIError`` naming its option (exit 1); nothing is written either way."""
    resolved_host = socket.gethostname() if host is None else host
    try:
        checked_host = claimer_host(value=resolved_host)
    except argparse.ArgumentTypeError as error:
        source = "this machine's host name" if host is None else f"the {OPTION_HOST} value"
        raise GitHubAPIError(
            message=f"Cannot claim as {source}: {error}. Pass {OPTION_HOST} with a claimer id; nothing was written."
        ) from None
    if run_id is None:
        return Claimer(host=checked_host, run_id=CLAIM_RUN_DEFAULT)
    try:
        checked_run = claimer_run(value=run_id)
    except argparse.ArgumentTypeError as error:
        raise GitHubAPIError(
            message=f"Cannot claim as the {OPTION_RUN_ID} value: {error}. Pass {OPTION_RUN_ID} with a claimer id; "
            "nothing was written."
        ) from None
    return Claimer(host=checked_host, run_id=checked_run)


def carries_legacy_claim(*, labels: Sequence[str], assignees: Sequence[str], in_progress_label: str) -> bool:
    """Whether an issue carries a claim of the kind made before claim labels (design D3): ``in_progress_label`` or
    any assignee. Read when the issue has no claim label."""
    return in_progress_label in labels or bool(assignees)


def _fetch_issue(*, transport: Transport, owner: str, repo: str, issue_number: int) -> Dict[str, Any]:
    """One fresh read of the issue (``issues/get``); a response that is not a JSON object raises ``GitHubAPIError``.
    ``start-issue`` calls it twice on purpose: once to decide, once to verify."""
    issue = registry.call(
        transport=transport,
        operation_id=OP_GET,
        path_params=_issue_params(owner=owner, repo=repo, issue_number=issue_number),
    )
    if not isinstance(issue, dict):
        raise GitHubAPIError(message=f"Unexpected issue payload for #{issue_number}: not a JSON object.", details=issue)
    return issue


def _read_claim_label(*, transport: Transport, owner: str, repo: str, issue_number: int) -> Optional[ClaimLabel]:
    """One fresh read of issue ``issue_number``'s claim label (``issues/get-label``): ``None`` when it answers ``404``
    (no claim); any other error is raised, as is a response that is not a JSON object."""
    try:
        label = registry.call(
            transport=transport,
            operation_id=OP_GET_LABEL,
            path_params=_claim_label_params(owner=owner, repo=repo, issue_number=issue_number),
        )
    except GitHubAPIError as error:
        if error.status_code == STATUS_NOT_FOUND:
            return None
        raise
    if not isinstance(label, dict):
        raise GitHubAPIError(
            message=f"Unexpected label payload for {claim_label_name(issue_number=issue_number)}: not a JSON object.",
            details=label,
        )
    description = label.get(FIELD_DESCRIPTION)
    return ClaimLabel(
        name=claim_label_name(issue_number=issue_number),
        description=description if isinstance(description, str) else None,
    )


def _create_claim_label(*, transport: Transport, owner: str, repo: str, issue_number: int, claimer: Claimer) -> Any:
    """Create issue ``issue_number``'s claim label naming ``claimer`` (``issues/create-label``); a name that exists
    answers ``422`` (design D1), raised as every error is."""
    return registry.call(
        transport=transport,
        operation_id=OP_CREATE_LABEL,
        path_params=_repository_params(owner=owner, repo=repo),
        body={
            FIELD_NAME: claim_label_name(issue_number=issue_number),
            FIELD_COLOR: CLAIM_LABEL_COLOR,
            FIELD_DESCRIPTION: description_of(claimer=claimer),
        },
    )


def _retire_claim_label(*, transport: Transport, owner: str, repo: str, issue_number: int) -> bool:
    """Delete issue ``issue_number``'s claim label (``issues/delete-label``): ``True`` when this call deleted it,
    ``False`` when it answered ``404`` (another release retired it first); any other error is raised."""
    try:
        registry.call(
            transport=transport,
            operation_id=OP_DELETE_LABEL,
            path_params=_claim_label_params(owner=owner, repo=repo, issue_number=issue_number),
        )
    except GitHubAPIError as error:
        if error.status_code == STATUS_NOT_FOUND:
            return False
        raise
    return True


def _post_claim_record(*, transport: Transport, owner: str, repo: str, issue_number: int, claimer: Claimer) -> Any:
    """Post the claim record comment naming ``claimer`` and the claim label (``issues/create-comment``, which
    ``registry.send`` marks once); its time is the comment's own creation time on GitHub."""
    text = CLAIM_RECORD_FORMAT.format(
        host=claimer.host, run=claimer.run_id, label=claim_label_name(issue_number=issue_number)
    )
    return registry.call(
        transport=transport,
        operation_id=OP_CREATE_COMMENT,
        path_params=_issue_params(owner=owner, repo=repo, issue_number=issue_number),
        body={FIELD_BODY: text},
    )


def _names_of(*, labels: Sequence[Mapping[str, Any]]) -> List[str]:
    """The names of a list of label objects."""
    return [label[FIELD_NAME] for label in labels]


def _label_names(*, issue: Mapping[str, Any]) -> List[str]:
    """The label names of an issue object."""
    return _names_of(labels=issue.get(FIELD_LABELS) or [])


def _assignee_logins(*, issue: Mapping[str, Any]) -> List[str]:
    """The assignee logins of an issue object."""
    return [user[FIELD_LOGIN] for user in issue.get(FIELD_ASSIGNEES) or []]


def _split_label_names(*, text: str) -> List[str]:
    """A comma-separated ``--labels`` value as the fork splits it: each name stripped, empty names dropped."""
    return [name.strip() for name in text.split(sep=LABEL_SEPARATOR) if name.strip()]


def _authenticated_login(*, transport: Transport) -> str:
    """The login of the account the token belongs to (``users/get-authenticated``): the working identity a claim
    records, resolved from the token rather than configured anywhere."""
    user = registry.call(transport=transport, operation_id=OP_GET_AUTHENTICATED, path_params={})
    login = user.get(FIELD_LOGIN) if isinstance(user, dict) else None
    if not isinstance(login, str) or not login:
        raise GitHubAPIError(message="GET /user returned no 'login' — cannot determine the working identity.")
    return login


def _add_assignees(*, transport: Transport, owner: str, repo: str, issue_number: int, assignees: List[str]) -> Any:
    """ADD assignees, keeping any already present (``issues/add-assignees``)."""
    return registry.call(
        transport=transport,
        operation_id=OP_ADD_ASSIGNEES,
        path_params=_issue_params(owner=owner, repo=repo, issue_number=issue_number),
        body={FIELD_ASSIGNEES: assignees},
    )


def _remove_assignees(*, transport: Transport, owner: str, repo: str, issue_number: int, assignees: List[str]) -> Any:
    """REMOVE the named assignees, leaving any others in place (``issues/remove-assignees``)."""
    return registry.call(
        transport=transport,
        operation_id=OP_REMOVE_ASSIGNEES,
        path_params=_issue_params(owner=owner, repo=repo, issue_number=issue_number),
        body={FIELD_ASSIGNEES: assignees},
    )


def _add_labels(*, transport: Transport, owner: str, repo: str, issue_number: int, labels: List[str]) -> Any:
    """ADD labels, leaving every other label untouched (``issues/add-labels``)."""
    return registry.call(
        transport=transport,
        operation_id=OP_ADD_LABELS,
        path_params=_issue_params(owner=owner, repo=repo, issue_number=issue_number),
        body={FIELD_LABELS: labels},
    )


def _remove_label(*, transport: Transport, owner: str, repo: str, issue_number: int, name: str) -> Any:
    """REMOVE exactly the label ``name``, leaving every other label untouched (``issues/remove-label``); the response
    is the list of labels that remain."""
    path_params = {**_issue_params(owner=owner, repo=repo, issue_number=issue_number), PATH_LABEL_NAME: name}
    return registry.call(transport=transport, operation_id=OP_REMOVE_LABEL, path_params=path_params)


def _issue_is_claimed(*, issue: Mapping[str, Any]) -> bool:
    """Whether the issue itself carries a claim: the ``in-progress`` label OR any assignee."""
    return carries_legacy_claim(
        labels=_label_names(issue=issue), assignees=_assignee_logins(issue=issue), in_progress_label=LABEL_IN_PROGRESS
    )


def _claimer_text(*, claimer: Claimer) -> str:
    """How a message names ``claimer``."""
    return f"host {claimer.host}, run {claimer.run_id}"


def _holder_text(*, label: ClaimLabel) -> str:
    """How a message names the holder of ``label``: its claimer, or no claimer and the description as GitHub gave it,
    rendered with ``json.dumps`` so no control character of it reaches standard error."""
    holder = label.holder
    if holder is None:
        return f"no claimer (its description is {json.dumps(obj=label.description)})"
    return _claimer_text(claimer=holder)


def _retire_hint(*, issue_number: int, label: ClaimLabel, place: Optional[ClaimsRepository] = None) -> str:
    """How a refusal tells the operator to free an abandoned claim: the retire-by-host of its holder's host, or, for a
    label that names no claimer, its deletion: with the wrapper's ``call`` outside team mode, and in team mode
    (``place``, issue #191 design C3) by a person who can write on the claims place, where no ``call`` reaches it."""
    holder = label.holder
    if holder is None:
        if place is not None:
            return (
                f"only deleting the label {label.name} on the claims place {place.full_name}, by a person who can "
                "write there, frees the issue"
            )
        deletion = f"{CMD_CALL} {OP_DELETE_LABEL} {OPTION_PATH} {PATH_LABEL_NAME}={label.name}"
        return f"only deleting the label frees the issue ('{deletion}')"
    retire = f"{CMD_RELEASE_ISSUE} {issue_number} {OPTION_CLAIM_HOST} {holder.host}"
    return f"retire it, only when it is abandoned, with '{retire}'"


def _label_details(*, issue_number: int, label: ClaimLabel) -> Dict[str, Any]:
    """The details of a refusal naming ``label``."""
    return {FIELD_NUMBER: issue_number, KEY_CLAIM_LABEL: label.name, FIELD_DESCRIPTION: label.description}


def _team_claim_check(
    *, transport: Transport, owner: str, repo: str, args: argparse.Namespace, place: ClaimsRepository
) -> int:
    """The claim check in team mode (issue #191 design C3, AC-2.4): read target issue N and the claims place's claim
    label, write nothing, print today's verdict keys and ``claims``, ``claimed`` the place's label alone, and return 3
    when the issue is open and the place holds no claim label, else 0."""
    number = args.issue_number
    issue = _fetch_issue(transport=transport, owner=owner, repo=repo, issue_number=number)
    label = _read_claim_label(transport=transport, owner=place.owner, repo=place.repo, issue_number=number)
    state = issue.get(FIELD_STATE)
    claimed = label is not None
    exit_code = EXIT_OPEN_AND_UNCLAIMED if state == ISSUE_STATE_OPEN and not claimed else EXIT_OK
    print_json(
        value={
            FIELD_NUMBER: number,
            FIELD_STATE: state,
            FIELD_LABELS: _label_names(issue=issue),
            FIELD_ASSIGNEES: _assignee_logins(issue=issue),
            KEY_CLAIMED: claimed,
            KEY_EXIT_CODE: exit_code,
            KEY_CLAIMS: place.full_name,
        }
    )
    return exit_code


def cmd_claim_check(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> int:
    """Print the issue's claim verdict and return 3 when it is open and unclaimed (no claim label, no ``in-progress``
    label, no assignee), else 0; writes nothing. In team mode the claims place's label alone decides
    (``_team_claim_check``)."""
    place = _claims_place_of(args=args)
    if place is not None:
        return _team_claim_check(transport=transport, owner=owner, repo=repo, args=args, place=place)
    issue = _fetch_issue(transport=transport, owner=owner, repo=repo, issue_number=args.issue_number)
    label = _read_claim_label(transport=transport, owner=owner, repo=repo, issue_number=args.issue_number)
    state = issue.get(FIELD_STATE)
    claimed = label is not None or _issue_is_claimed(issue=issue)
    exit_code = EXIT_OPEN_AND_UNCLAIMED if state == ISSUE_STATE_OPEN and not claimed else EXIT_OK
    print_json(
        value={
            FIELD_NUMBER: args.issue_number,
            FIELD_STATE: state,
            FIELD_LABELS: _label_names(issue=issue),
            FIELD_ASSIGNEES: _assignee_logins(issue=issue),
            KEY_CLAIMED: claimed,
            KEY_EXIT_CODE: exit_code,
        }
    )
    return exit_code


def _refuse_another_assignee(*, args: argparse.Namespace, assignees: List[str], me: str) -> None:
    """Raise when another login is assigned and ``--force`` was not given (design D3 step 3); nothing has been
    written at this point."""
    number = args.issue_number
    if args.force or all(login == me for login in assignees):
        return
    raise GitHubAPIError(
        message=(
            f"Issue #{number} is assigned to another login (assignees={assignees}; you are '{me}') — not starting; "
            f"nothing was written and no claim label {claim_label_name(issue_number=number)} was created. "
            f"Pass {OPTION_FORCE} only to deliberately take it over."
        ),
        details={FIELD_NUMBER: number, FIELD_ASSIGNEES: assignees},
    )


def _refuse_held_claim_label(
    *, args: argparse.Namespace, label: ClaimLabel, claimer: Claimer, place: Optional[ClaimsRepository] = None
) -> None:
    """Raise when ``label`` names another claimer or none, ``--force`` or not, or names this claimer under
    ``--strict`` (design D3 step 4); nothing has been written at this point. ``place`` is the claims place a team
    start read ``label`` on, which the hint names."""
    number = args.issue_number
    if label.holder != claimer:
        hint = _retire_hint(issue_number=number, label=label, place=place)
        raise GitHubAPIError(
            message=(
                f"Issue #{number} is claimed: its claim label {label.name} names {_holder_text(label=label)}, not this "
                f"claimer ({_claimer_text(claimer=claimer)}) — not starting; nothing was written. {OPTION_FORCE} never "
                f"takes over a live claim; {hint}."
            ),
            details=_label_details(issue_number=number, label=label),
        )
    if args.strict:
        raise GitHubAPIError(
            message=(
                f"Issue #{number} is already claimed by this claimer ({_claimer_text(claimer=claimer)}; claim label "
                f"{label.name}) — strict claim rejected; nothing was written."
            ),
            details=_label_details(issue_number=number, label=label),
        )


def _refuse_legacy_claim(*, args: argparse.Namespace, labels: List[str], assignees: List[str]) -> None:
    """Raise when the issue, with no claim label, carries a claim made without one and ``--force`` was not given
    (design D3 step 4); nothing has been written at this point."""
    number = args.issue_number
    if args.force or not carries_legacy_claim(labels=labels, assignees=assignees, in_progress_label=LABEL_IN_PROGRESS):
        return
    raise GitHubAPIError(
        message=(
            f"Issue #{number} carries a claim made without a claim label ('{LABEL_IN_PROGRESS}' label and/or an "
            f"assignee: labels={labels}, assignees={assignees}) and no claim label "
            f"{claim_label_name(issue_number=number)} exists — not starting; nothing was written. "
            f"Pass {OPTION_FORCE} only to deliberately take it over."
        ),
        details={FIELD_NUMBER: number, FIELD_LABELS: labels, FIELD_ASSIGNEES: assignees},
    )


def _names_taken(*, error: GitHubAPIError) -> bool:
    """Whether a create error is GitHub's answer that the label's name is taken: ``422`` with an ``errors[]`` entry
    whose ``code`` is ``already_exists``."""
    if error.status_code != STATUS_UNPROCESSABLE or not isinstance(error.details, dict):
        return False
    entries = error.details.get(FIELD_ERRORS)
    return isinstance(entries, list) and any(
        isinstance(entry, dict) and entry.get(FIELD_CODE) == ERROR_CODE_ALREADY_EXISTS for entry in entries
    )


def _refuse_unreadable_taken_label(*, issue_number: int) -> GitHubAPIError:
    """The refusal of a start whose create answered that the name is taken while the re-read cannot show the label
    yet: another claimer's create landed a moment before, and the read does not reflect it. The holder is unknown, so
    the refusal names the claim label and the re-run that reads it."""
    name = claim_label_name(issue_number=issue_number)
    return GitHubAPIError(
        message=(
            f"Issue #{issue_number} is claimed: creating its claim label {name} answered that the name already exists, "
            f"but a re-read does not show the label yet, so its holder is unknown — not starting; only the refused "
            f"create was sent. Run '{CMD_START_ISSUE} {issue_number}' again: it reads the label, and re-claims it if "
            f"it names this claimer."
        ),
        details={FIELD_NUMBER: issue_number, KEY_CLAIM_LABEL: name},
    )


def _acquire_claim_label(*, transport: Transport, owner: str, repo: str, issue_number: int, claimer: Claimer) -> None:
    """Create the claim label for ``claimer`` (design D3 step 5). On any error, read it once more: naming ``claimer``
    it was acquired (the create's answer was lost); naming another claimer, or none, the race was lost and the start is
    refused; absent after a create that answered the name is taken, the race was lost to a create the read does not
    show yet and the start is refused naming the label; absent otherwise, the create's own error is raised."""
    try:
        _create_claim_label(transport=transport, owner=owner, repo=repo, issue_number=issue_number, claimer=claimer)
    except GitHubAPIError as create_error:
        label = _read_claim_label(transport=transport, owner=owner, repo=repo, issue_number=issue_number)
        if label is None:
            if _names_taken(error=create_error):
                raise _refuse_unreadable_taken_label(issue_number=issue_number) from create_error
            raise create_error
        if label.holder != claimer:
            raise GitHubAPIError(
                message=(
                    f"Issue #{issue_number} was claimed by another start: creating its claim label {label.name} "
                    f"failed ({create_error}) and a re-read shows it names {_holder_text(label=label)}, not this "
                    f"claimer ({_claimer_text(claimer=claimer)}) — not starting; only the refused create was sent."
                ),
                details=_label_details(issue_number=issue_number, label=label),
            ) from create_error
        logger.warning(
            "Creating claim label %s answered an error (%s), but a re-read shows it names this claimer: acquired.",
            label.name,
            create_error,
        )


def _verify_claim(
    *, transport: Transport, owner: str, repo: str, issue_number: int, claimer: Claimer, me: str
) -> Dict[str, Any]:
    """Re-read the issue and the claim label (design D3 step 8) and return the issue; raise unless the issue carries
    the ``in-progress`` label and ``me``'s assignment and the claim label names ``claimer``."""
    verified = _fetch_issue(transport=transport, owner=owner, repo=repo, issue_number=issue_number)
    label = _read_claim_label(transport=transport, owner=owner, repo=repo, issue_number=issue_number)
    labels_after = _label_names(issue=verified)
    assignees_after = _assignee_logins(issue=verified)
    if LABEL_IN_PROGRESS in labels_after and me in assignees_after and label is not None and label.holder == claimer:
        return verified
    shown = "absent" if label is None else f"naming {_holder_text(label=label)}"
    raise GitHubAPIError(
        message=(
            f"Claim on issue #{issue_number} did NOT land: re-read shows labels={labels_after}, "
            f"assignees={assignees_after}, claim label {claim_label_name(issue_number=issue_number)} {shown} "
            f"(expected '{LABEL_IN_PROGRESS}', '{me}' and the claim label naming {_claimer_text(claimer=claimer)}). "
            "Do NOT start work on an unverified claim."
        ),
        details={
            FIELD_NUMBER: issue_number,
            FIELD_LABELS: labels_after,
            FIELD_ASSIGNEES: assignees_after,
            KEY_CLAIM_LABEL: None if label is None else label.description,
            KEY_VERIFIED: False,
        },
    )


def _refuse_not_open(*, number: int, state: Any) -> None:
    """Raise when issue ``number``'s ``state`` is not ``open`` (design D3 step 1); nothing has been written."""
    if state != ISSUE_STATE_OPEN:
        raise GitHubAPIError(
            message=f"Issue #{number} is not open (state={state}) — refusing to claim work that is not outstanding.",
            details={FIELD_NUMBER: number, FIELD_STATE: state},
        )


def _verify_claims_label(*, transport: Transport, place: ClaimsRepository, issue_number: int, claimer: Claimer) -> None:
    """A team start's verification (issue #191 design C3, AC-2.2): a fresh read of the claims place's claim label,
    raising unless it names ``claimer``."""
    label = _read_claim_label(transport=transport, owner=place.owner, repo=place.repo, issue_number=issue_number)
    if label is not None and label.holder == claimer:
        return
    shown = "absent" if label is None else f"naming {_holder_text(label=label)}"
    raise GitHubAPIError(
        message=(
            f"Claim on issue #{issue_number} did NOT land: a re-read of the claims place {place.full_name} shows its "
            f"claim label {claim_label_name(issue_number=issue_number)} {shown} (expected it naming "
            f"{_claimer_text(claimer=claimer)}). Do NOT start work on an unverified claim."
        ),
        details={
            FIELD_NUMBER: issue_number,
            KEY_CLAIMS: place.full_name,
            KEY_CLAIM_LABEL: None if label is None else label.description,
            KEY_VERIFIED: False,
        },
    )


def _team_start(
    *, transport: Transport, owner: str, repo: str, args: argparse.Namespace, place: ClaimsRepository
) -> None:
    """The start in team mode (issue #191 design C3, AC-2.1, AC-2.2): read target issue N and refuse it unless it is
    open; read the claims place's claim label, creating it for this claimer where there is none
    (``_acquire_claim_label``) and otherwise refusing another claimer or none, and this claimer under ``--strict``
    (``_refuse_held_claim_label``); then raise unless a fresh read of the place shows the label naming this claimer
    (``_verify_claims_label``); print ``{number, state, claims, claimed, verified}``. The target is only read: no
    login, assignee, in-progress label, legacy claim or claim record step."""
    number = args.issue_number
    issue = _fetch_issue(transport=transport, owner=owner, repo=repo, issue_number=number)
    state = issue.get(FIELD_STATE)
    _refuse_not_open(number=number, state=state)
    claimer = resolve_claimer(host=args.host, run_id=args.run_id)
    label = _read_claim_label(transport=transport, owner=place.owner, repo=place.repo, issue_number=number)
    if label is None:
        _acquire_claim_label(
            transport=transport, owner=place.owner, repo=place.repo, issue_number=number, claimer=claimer
        )
    else:
        _refuse_held_claim_label(args=args, label=label, claimer=claimer, place=place)
    _verify_claims_label(transport=transport, place=place, issue_number=number, claimer=claimer)
    print_json(
        value={
            FIELD_NUMBER: number,
            FIELD_STATE: state,
            KEY_CLAIMS: place.full_name,
            KEY_CLAIMED: True,
            KEY_VERIFIED: True,
        }
    )


def cmd_start_issue(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Claim the issue (design D3): refuse one that is not open, assigned to another login, held by another claimer's
    claim label, or carrying a claim made without one; create the claim label and post the claim record when it is
    absent; add the label and assign the working identity where not yet done; then raise unless a fresh re-read shows
    all three; print the verified verdict. In team mode the claim is the claims place's label alone
    (``_team_start``)."""
    place = _claims_place_of(args=args)
    if place is not None:
        _team_start(transport=transport, owner=owner, repo=repo, args=args, place=place)
        return
    number = args.issue_number
    issue = _fetch_issue(transport=transport, owner=owner, repo=repo, issue_number=number)
    state = issue.get(FIELD_STATE)
    _refuse_not_open(number=number, state=state)
    claimer = resolve_claimer(host=args.host, run_id=args.run_id)
    me = _authenticated_login(transport=transport)
    labels_before = _label_names(issue=issue)
    assignees_before = _assignee_logins(issue=issue)
    _refuse_another_assignee(args=args, assignees=assignees_before, me=me)
    label = _read_claim_label(transport=transport, owner=owner, repo=repo, issue_number=number)
    if label is None:
        _refuse_legacy_claim(args=args, labels=labels_before, assignees=assignees_before)
        _acquire_claim_label(transport=transport, owner=owner, repo=repo, issue_number=number, claimer=claimer)
        _post_claim_record(transport=transport, owner=owner, repo=repo, issue_number=number, claimer=claimer)
    else:
        _refuse_held_claim_label(args=args, label=label, claimer=claimer)
    if LABEL_IN_PROGRESS not in labels_before:
        _add_labels(transport=transport, owner=owner, repo=repo, issue_number=number, labels=[LABEL_IN_PROGRESS])
    if me not in assignees_before:
        _add_assignees(transport=transport, owner=owner, repo=repo, issue_number=number, assignees=[me])
    verified = _verify_claim(transport=transport, owner=owner, repo=repo, issue_number=number, claimer=claimer, me=me)
    print_json(
        value={
            FIELD_NUMBER: number,
            FIELD_STATE: state,
            FIELD_LABELS: _label_names(issue=verified),
            FIELD_ASSIGNEES: _assignee_logins(issue=verified),
            KEY_CLAIMED: True,
            KEY_VERIFIED: True,
        }
    )


def _print_release_verdict(*, issue_number: int, labels: List[str], claimed: bool, unassigned: List[str]) -> None:
    """The release verdict: the issue's labels, whether a claim label remains, and the logins unassigned."""
    print_json(
        value={FIELD_NUMBER: issue_number, FIELD_LABELS: labels, KEY_CLAIMED: claimed, KEY_UNASSIGNED: unassigned}
    )


def _release_retires(*, args: argparse.Namespace, label: ClaimLabel, place: Optional[ClaimsRepository] = None) -> bool:
    """Whether this release retires ``label`` (design D4): with ``--claim-host H``, when it names host H whatever its
    run (``--host`` and ``--run-id`` not read); plainly, when it names this claimer, the release being refused with
    nothing written when it names another claimer or none. ``place`` is the claims place a team release read
    ``label`` on, which the hint names."""
    if args.claim_host is not None:
        holder = label.holder
        return holder is not None and holder.host == args.claim_host
    number = args.issue_number
    claimer = resolve_claimer(host=args.host, run_id=args.run_id)
    if label.holder != claimer:
        raise GitHubAPIError(
            message=(
                f"Issue #{number}'s claim label {label.name} names {_holder_text(label=label)}, not this claimer "
                f"({_claimer_text(claimer=claimer)}) — not releasing; nothing was written; "
                f"{_retire_hint(issue_number=number, label=label, place=place)}."
            ),
            details=_label_details(issue_number=number, label=label),
        )
    return True


def _team_release(*, transport: Transport, args: argparse.Namespace, place: ClaimsRepository) -> None:
    """The release in team mode (issue #191 design C3, AC-2.3): read the claims place's claim label; with none, print
    ``{number, claims, claimed: false}``, nothing written. A label this release retires (``_release_retires``: this
    claimer's, or with ``--claim-host H`` host H's) is retired on the place, a ``404`` counting as retired; one it
    does not retire is left, ``claimed`` true; another claimer's or none is refused by a plain release. Nothing is
    sent to the target."""
    number = args.issue_number
    label = _read_claim_label(transport=transport, owner=place.owner, repo=place.repo, issue_number=number)
    claimed = False
    if label is not None:
        if _release_retires(args=args, label=label, place=place):
            _retire_claim_label(transport=transport, owner=place.owner, repo=place.repo, issue_number=number)
        else:
            claimed = True
    print_json(value={FIELD_NUMBER: number, KEY_CLAIMS: place.full_name, KEY_CLAIMED: claimed})


def _clear_issue(*, transport: Transport, owner: str, repo: str, issue_number: int, issue: Mapping[str, Any]) -> None:
    """The release's issue step: drop the ``in-progress`` label (one ``issues/remove-label``, every other label
    untouched) and your own assignment, and print the release verdict, its labels those the ``DELETE`` answers; an
    issue with neither to drop is reported and not written."""
    before = _label_names(issue=issue)
    assignees = _assignee_logins(issue=issue)
    mine: List[str] = []
    if assignees:
        me = _authenticated_login(transport=transport)
        mine = [login for login in assignees if login == me]
    if LABEL_IN_PROGRESS not in before and not mine:
        _print_release_verdict(issue_number=issue_number, labels=before, claimed=False, unassigned=[])
        return
    after = before
    if LABEL_IN_PROGRESS in before:
        remaining = _remove_label(
            transport=transport, owner=owner, repo=repo, issue_number=issue_number, name=LABEL_IN_PROGRESS
        )
        if not isinstance(remaining, list):
            raise GitHubAPIError(
                message=f"Unexpected label payload for #{issue_number}: not a JSON array.", details=remaining
            )
        after = _names_of(labels=remaining)
    if mine:
        _remove_assignees(transport=transport, owner=owner, repo=repo, issue_number=issue_number, assignees=mine)
    _print_release_verdict(issue_number=issue_number, labels=after, claimed=False, unassigned=mine)


def cmd_release_issue(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Release the claim (design D4): read the claim label, then the issue. A claim label this release retires (its
    own claimer's, or with ``--claim-host H`` host H's) is retired first, then the issue is cleared, unless the retire
    answers ``404`` (another release retired it and clears the issue): then nothing more is written. A plain release
    refuses another claimer's claim label; ``--claim-host`` writes nothing when it retires none. With no claim label,
    a plain release clears the issue. In team mode only the claims place's label is read and retired
    (``_team_release``)."""
    place = _claims_place_of(args=args)
    if place is not None:
        _team_release(transport=transport, args=args, place=place)
        return
    number = args.issue_number
    label = _read_claim_label(transport=transport, owner=owner, repo=repo, issue_number=number)
    issue = _fetch_issue(transport=transport, owner=owner, repo=repo, issue_number=number)
    if label is not None:
        if not _release_retires(args=args, label=label):
            _print_release_verdict(issue_number=number, labels=_label_names(issue=issue), claimed=True, unassigned=[])
            return
        if not _retire_claim_label(transport=transport, owner=owner, repo=repo, issue_number=number):
            _print_release_verdict(issue_number=number, labels=_label_names(issue=issue), claimed=False, unassigned=[])
            return
    elif args.claim_host is not None:
        _print_release_verdict(issue_number=number, labels=_label_names(issue=issue), claimed=False, unassigned=[])
        return
    _clear_issue(transport=transport, owner=owner, repo=repo, issue_number=number, issue=issue)


def cmd_label_add(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """ADD the ``--labels`` names, keeping every other label, and print the labels the response returns."""
    labels = _split_label_names(text=args.labels)
    if not labels:
        raise GitHubAPIError(message=f"{CMD_LABEL_ADD} requires at least one label name in {OPTION_LABELS}")
    data = _add_labels(transport=transport, owner=owner, repo=repo, issue_number=args.issue_number, labels=labels)
    print_json(value=data)


def cmd_label_remove(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """REMOVE exactly the ``--label`` name, keeping every other label, and print the labels that remain."""
    data = _remove_label(transport=transport, owner=owner, repo=repo, issue_number=args.issue_number, name=args.label)
    print_json(value=data)


def cmd_assign(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """Assign the working identity (``--me``) or a login (``--user``) beside any other assignee, or clear every
    current assignee (``--unassign``, writing nothing when there is none); print the assignment verdict."""
    number = args.issue_number
    if args.unassign:
        current = _assignee_logins(issue=_fetch_issue(transport=transport, owner=owner, repo=repo, issue_number=number))
        if current:
            _remove_assignees(transport=transport, owner=owner, repo=repo, issue_number=number, assignees=current)
        print_json(value={FIELD_NUMBER: number, FIELD_ASSIGNEES: [], KEY_UNASSIGNED: current})
        return
    login = _authenticated_login(transport=transport) if args.me else args.user
    data = _add_assignees(transport=transport, owner=owner, repo=repo, issue_number=number, assignees=[login])
    print_json(value={FIELD_NUMBER: number, FIELD_ASSIGNEES: _assignee_logins(issue=data)})


def _listed_claim(*, label: Any) -> Optional[Dict[str, Any]]:
    """The list verb's entry for one label of ``issues/list-labels-for-repo``: ``{number, host, run}`` for a claim
    label whose description names a claimer, ``{number, description}`` for one whose description names none; ``None``
    for a label whose name is no claim label's (``claim_label.issue_of_label``)."""
    name = label.get(FIELD_NAME) if isinstance(label, dict) else None
    number = issue_of_label(name=name) if isinstance(name, str) else None
    if number is None:
        return None
    description = label.get(FIELD_DESCRIPTION)
    holder = claimer_of(description=description) if isinstance(description, str) else None
    if holder is None:
        return {FIELD_NUMBER: number, FIELD_DESCRIPTION: description}
    return {FIELD_NUMBER: number, KEY_HOST: holder.host, KEY_RUN: holder.run_id}


def _claim_number(entry: Mapping[str, Any]) -> int:
    """The issue number a list entry is sorted by; ``sorted`` passes the entry positionally."""
    number: int = entry[FIELD_NUMBER]
    return number


def cmd_issue_claims(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """The list verb (issue #191 design C3, DL-006, AC-3.1): read every page of the claims place's labels, or the
    target's outside team mode (``issues/list-labels-for-repo``, ``per_page`` ``GITHUB_MAX_PER_PAGE``), and print the
    claim labels among them (``_listed_claim``) as one indented JSON list sorted by number; sends read requests only."""
    place = _claims_place_of(args=args)
    listed_owner, listed_repo = (owner, repo) if place is None else (place.owner, place.repo)
    labels = registry.pages(
        transport=transport,
        operation_id=OP_LIST_LABELS,
        path_params=_repository_params(owner=listed_owner, repo=listed_repo),
        query={QUERY_PER_PAGE: GITHUB_MAX_PER_PAGE},
    )
    claims = [entry for entry in (_listed_claim(label=label) for label in labels) if entry is not None]
    print_json(value=sorted(claims, key=_claim_number))


def _add_no_arguments(*, parser: argparse.ArgumentParser) -> None:
    """The list verb's arguments: none (issue #191 design C3)."""
    del parser  # the verb takes no argument; its parser keeps only argparse's own help option


def _add_issue_number_argument(*, parser: argparse.ArgumentParser) -> None:
    """The bare ``issue_number`` positional, all of ``claim-check``'s arguments."""
    parser.add_argument(ARG_ISSUE_NUMBER, type=int)


def _add_claimer_arguments(*, parser: argparse.ArgumentParser) -> None:
    """``--host`` and ``--run-id`` (issue #101 design D8): defaulting to ``None``, which no ``type`` sees, so the
    handler resolves the defaults (``resolve_claimer``) and no parser's shape depends on the machine."""
    parser.add_argument(OPTION_HOST, type=claimer_host, default=None, help=HOST_HELP)
    parser.add_argument(OPTION_RUN_ID, type=claimer_run, default=None, help=RUN_ID_HELP)


def _add_start_issue_arguments(*, parser: argparse.ArgumentParser) -> None:
    """``start-issue``'s arguments (the fork's ``_add_start_issue_arguments``), and the claimer's."""
    _add_issue_number_argument(parser=parser)
    parser.add_argument(OPTION_FORCE, action=ACTION_STORE_TRUE, help=FORCE_HELP)
    parser.add_argument(OPTION_STRICT, action=ACTION_STORE_TRUE, help=STRICT_HELP)
    _add_claimer_arguments(parser=parser)


def _add_release_issue_arguments(*, parser: argparse.ArgumentParser) -> None:
    """``release-issue``'s arguments: the fork's bare ``issue_number``, the claimer's, and ``--claim-host``."""
    _add_issue_number_argument(parser=parser)
    _add_claimer_arguments(parser=parser)
    parser.add_argument(OPTION_CLAIM_HOST, type=claimer_host, default=None, help=CLAIM_HOST_HELP)


def _add_label_add_arguments(*, parser: argparse.ArgumentParser) -> None:
    """``label-add``'s arguments (the fork's ``_add_label_add_arguments``)."""
    _add_issue_number_argument(parser=parser)
    parser.add_argument(OPTION_LABELS, required=True, help="Comma-separated label names to ADD (existing ones kept)")


def _add_label_remove_arguments(*, parser: argparse.ArgumentParser) -> None:
    """``label-remove``'s arguments (the fork's ``_add_label_remove_arguments``)."""
    _add_issue_number_argument(parser=parser)
    parser.add_argument(OPTION_LABEL, required=True, help="The ONE label name to remove (all others kept)")


def _add_assign_arguments(*, parser: argparse.ArgumentParser) -> None:
    """``assign``'s arguments (the fork's ``_add_assign_arguments``): the three modes are a REQUIRED mutually
    exclusive group, so a call naming no mode is an argparse usage error rather than a silent no-op."""
    _add_issue_number_argument(parser=parser)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(OPTION_ME, action=ACTION_STORE_TRUE, help="Assign the account the PAT belongs to (GET /user)")
    mode.add_argument(OPTION_USER, help="Assign this login")
    mode.add_argument(OPTION_UNASSIGN, action=ACTION_STORE_TRUE, help="Clear the issue's current assignees")


@dataclass(frozen=True)
class ClaimSubcommand:
    """One claim verb in both its spellings: the flat ``flat_name`` and the nested ``issue <nested_name>``, each with
    its help text, sharing ONE ``add_arguments`` helper and ONE ``handler``."""

    flat_name: str
    nested_name: str
    flat_help: str
    nested_help: str
    add_arguments: ArgumentHelper
    handler: Handler


#: Every claim verb, in the fork's nested order (``_register_issue_group_subcommands``), then the list verb, which the
#: fork does not have (issue #191 DL-006).
CLAIM_SUBCOMMANDS: Tuple[ClaimSubcommand, ...] = (
    ClaimSubcommand(
        flat_name=CMD_CLAIM_CHECK,
        nested_name=CMD_CLAIM_CHECK,
        flat_help=CLAIM_CHECK_HELP,
        nested_help=CLAIM_CHECK_HELP,
        add_arguments=_add_issue_number_argument,
        handler=cmd_claim_check,
    ),
    ClaimSubcommand(
        flat_name=CMD_START_ISSUE,
        nested_name=CMD_ISSUE_GROUP_START,
        flat_help=START_ISSUE_HELP,
        nested_help=START_ISSUE_HELP,
        add_arguments=_add_start_issue_arguments,
        handler=cmd_start_issue,
    ),
    ClaimSubcommand(
        flat_name=CMD_RELEASE_ISSUE,
        nested_name=CMD_ISSUE_GROUP_RELEASE,
        flat_help=RELEASE_ISSUE_HELP,
        nested_help=RELEASE_ALIAS_HELP,
        add_arguments=_add_release_issue_arguments,
        handler=cmd_release_issue,
    ),
    ClaimSubcommand(
        flat_name=CMD_LABEL_ADD,
        nested_name=CMD_LABEL_ADD,
        flat_help=LABEL_ADD_HELP,
        nested_help=LABEL_ADD_HELP,
        add_arguments=_add_label_add_arguments,
        handler=cmd_label_add,
    ),
    ClaimSubcommand(
        flat_name=CMD_LABEL_REMOVE,
        nested_name=CMD_LABEL_REMOVE,
        flat_help=LABEL_REMOVE_HELP,
        nested_help=LABEL_REMOVE_HELP,
        add_arguments=_add_label_remove_arguments,
        handler=cmd_label_remove,
    ),
    ClaimSubcommand(
        flat_name=CMD_ASSIGN,
        nested_name=CMD_ASSIGN,
        flat_help=ASSIGN_HELP,
        nested_help=ASSIGN_HELP,
        add_arguments=_add_assign_arguments,
        handler=cmd_assign,
    ),
    ClaimSubcommand(
        flat_name=CMD_LIST_CLAIMS,
        nested_name=CMD_ISSUE_GROUP_CLAIMS,
        flat_help=LIST_CLAIMS_HELP,
        nested_help=LIST_CLAIMS_HELP,
        add_arguments=_add_no_arguments,
        handler=cmd_issue_claims,
    ),
)


def _add_spelling(
    *,
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
    name: str,
    help_text: str,
    subcommand: ClaimSubcommand,
) -> None:
    """The subparser ``name`` with ``subcommand``'s arguments, carrying its handler as ``handler`` (D6)."""
    parser = subparsers.add_parser(name=name, help=help_text)
    subcommand.add_arguments(parser=parser)
    parser.set_defaults(handler=subcommand.handler)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add each claim verb's flat spelling and the nested ``issue`` group to the entry script's ``subparsers``, the
    group holding the claim verbs and the list verb ``issue claims``, then ``issue search`` and ``issue list``."""
    for subcommand in CLAIM_SUBCOMMANDS:
        _add_spelling(
            subparsers=subparsers, name=subcommand.flat_name, help_text=subcommand.flat_help, subcommand=subcommand
        )
    group = subparsers.add_parser(name=CMD_ISSUE_GROUP, help=ISSUE_GROUP_HELP)
    nested = group.add_subparsers(dest=DEST_ISSUE_SUBCOMMAND, required=True)
    for subcommand in CLAIM_SUBCOMMANDS:
        _add_spelling(
            subparsers=nested, name=subcommand.nested_name, help_text=subcommand.nested_help, subcommand=subcommand
        )
    add_search_verb(subparsers=nested)
    add_list_verb(subparsers=nested)
