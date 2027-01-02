"""The ``issue`` subcommands of the GitLab wrapper (issue #13, design.md D6; UB-1)::

    issue list [--state opened|closed|all] [--assignee <username>|"*"|none] [--labels L]   every page
    issue show <iid>
    issue create (--title T | --title-file PATH) [--description D | --description-file PATH] [--labels L]
    issue comment <iid> (--body B | --body-file PATH)
    issue start <iid> [--host H] [--run-id R]   the claim, verified by a re-read: exit 0 when it took, 1 otherwise
    issue claim-check <iid>    read only: exit 0 when claimed or not open, 3 when open and unclaimed
    issue release <iid> [--host H] [--run-id R] [--claim-host H]   the claim retired, then the in-progress label
                               removed and the token's user unassigned; the other assignees stay
    issue claims               read only: every claim label of the claims project, or of this project outside a team
    issue label-add <iid> --labels L / issue label-remove <iid> --labels L   additive; never the replacing `labels`
    issue assign <iid> --me | --user <username> | --unassign
    issue close <iid>
    issue reopen <iid>         exit 0 also for an issue already open, which is printed and not changed
    issue search QUERY [--kind issue|pr|commit] [--label NAME] [--author LOGIN] [--created-from TIME]
                 [--created-to TIME] [--limit N]   added by ``_issue_search.add_search_verb`` (issue #84, D1)

Each handler composes records by id through ``gitlab_api.registry``: the ``plan`` family's issue, note and project
label records, the ``software-supply-chain-security`` family's ``GET /user`` and ``GET /users``, and, in team mode, the
``tenant-scale`` family's ``GET /projects/:id`` of the claims project. ``issue search`` is
served by ``_issue_search.py``, which ``_register_reads`` calls to add the verb to this group. Each free text of
``create`` and ``comment`` is an inline option and its file option in one mutually exclusive group
(``text_file.add_text_pair``, issue #187 design.md D3), both stored under the inline option's destination, so the
handlers read the text as before; the group is required where the inline option was. A body goes as JSON, so
``assignee_ids`` is an integer array in which ``0`` unassigns (``rest/plan.md`` "Update an issue"). The label a claim
adds and verifies is the configured ``in_progress_label``. Every result is printed as JSON on standard output; a
refused or unconfirmed claim raises ``GitLabClaimError`` and any other failure ``GitLabAPIError``, which the entry
script logs on standard error and exits 1 with.

The claim (issue #101, design.md D1 to D5, D8): a claim of issue N creates the project label ``sff-claim-<N>``
(``claim_label.CLAIM_LABEL_PREFIX``) and never applies it to an issue; GitLab refuses a second label of one title, so
the create orders concurrent claimers, and the label's description names the claimer, a host (``--host``, default
``socket.gethostname()``) and a run id (``--run-id``, default ``unnamed``), as ``claim_label.description_of`` writes it.
The label is read by title as a project label only (``include_ancestor_groups=false``), a ``404`` meaning no claim.
``issue start`` refuses a label naming another claimer or none, and an issue carrying the in-progress label or an
assignee without a label (a legacy claim, which a plain ``issue release`` clears); it creates an absent label, re-reads
it on any create error, posts the marked claim record comment (``claim_label.CLAIM_RECORD_FORMAT``) once it acquired
the label, sends the one claim ``PUT`` only where the in-progress label or the assignment is missing, and re-reads the
issue and the label. ``issue release`` reads the label first: its own claim, or with ``--claim-host H`` host H's, is
retired by the read's ``id`` before the issue step, which keeps the other assignees; another claimer's, or a label
naming none, is refused with no write. ``issue claim-check`` counts the label as a claim.

A team's claims (issue #191, design C4), which hold only while no companion is bound: in companion mode (issue #186
design C4) the entry script sets None there and hands every handler of this group the companion project, so each body
above runs on the companion whatever claims place the mode record holds. In team mode the entry script sets the claims
project its ``_refuse_no_commit`` returned on ``args`` (``_common.DEST_CLAIMS_PROJECT``), and ``start``, ``release`` and
``claim-check`` run their team function, which calls the claim-label helpers above with the claims project and reads
the target issue only; None runs each body above unchanged. Each team function first runs
``_refuse_the_target_as_claims``: where exactly one of the claims project and the target is a numeric ID it reads the
claims project (``tenant-scale#retrieve-a-project``) and refuses, ``GitLabNoCommitRefusedError`` (exit 2) before any
write, an answer whose ``id`` is the numeric target, whose ``path_with_namespace`` is the path target case folded, or
that holds no integer ``id`` / string ``path_with_namespace`` to compare (DL-009, DL-015). The team ``start`` reads the
target issue (a closed one refused, exit 1) and the claims project's label: none is created there, a label naming this
claimer is a re-claim, one naming another claimer or none is refused; a create answered ``409`` whose re-read shows no
label is refused naming ``sff-claim-<N>`` and not the create's answer, any other create error is the create's own
(DL-014); a fresh read must name this claimer; it prints ``{iid, state, claims, claimed}``, with no user read, ``PUT``
or note. The team ``release`` reads the claims project's label: none, or ``--claim-host H`` with a label not naming
host H, writes nothing; a plain release refuses another claimer's label or one naming none; a retire goes to the claims
project, its ``404`` counted as retired; no issue step; it prints ``{iid, claims, claimed}``. The team ``claim-check``
reads the target issue and the claims project's label, ``claimed`` that label alone, and prints ``{iid, state, claims,
claimed}``. A refusal of a label naming no claimer names the claims project and the label in place of the ``call`` that
deletes it. ``issue claims``, the list verb (DL-006), reads every page of the claims project's labels, or the target's
outside team mode (``plan#list-all-project-labels``, ``include_ancestor_groups=false``, ``search`` the claim-label
prefix), and prints the claim labels among them (``claim_label.issue_of_label``) sorted by iid, ``{iid, host, run}``
where the description names a claimer, else ``{iid, description}``.

Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
import socket
from dataclasses import dataclass
from http import HTTPStatus
from typing import TYPE_CHECKING, Any, Dict, List, Mapping, Optional, Sequence

from gitlab_api import registry
from gitlab_api.claim_label import (
    CLAIM_LABEL_PREFIX,
    CLAIM_RECORD_FORMAT,
    CLAIM_RUN_DEFAULT,
    Claimer,
    claimer_host,
    claimer_of,
    claimer_run,
    description_of,
    issue_of_label,
)
from gitlab_api.commands._common import (
    ACTION_DEST,
    DEST_CLAIMS_PROJECT,
    FIELD_DESCRIPTION,
    FIELD_ID,
    FIELD_TITLE,
    PATH_PROJECT,
    add_command,
    add_group,
    add_iid,
    print_json,
    project_number,
)
from gitlab_api.commands._issue_search import add_search_verb
from gitlab_api.errors import GitLabAPIError, GitLabClaimError, GitLabNoCommitRefusedError
from gitlab_api.text_file import add_text_pair

if TYPE_CHECKING:
    from gitlab_api.commands._common import SubParsers
    from gitlab_api.transport import Transport

GROUP = "issue"

# The records the handlers compose (design.md D6; issue #101 design.md D1).
OP_LIST_ISSUES = "plan#list-all-project-issues"
OP_SHOW_ISSUE = "plan#retrieve-a-project-issue"
OP_CREATE_ISSUE = "plan#create-an-issue"
OP_CREATE_NOTE = "plan#create-an-issue-note"
OP_UPDATE_ISSUE = "plan#update-an-issue"
OP_CURRENT_USER = "software-supply-chain-security#as-a-regular-user-1"
OP_LIST_USERS = "software-supply-chain-security#as-a-regular-user"
OP_READ_LABEL = "plan#retrieve-a-project-label"
OP_CREATE_LABEL = "plan#create-a-project-label"
OP_DELETE_LABEL = "plan#delete-a-project-label"
# Issue #191 design C4: the list verb's read of a project's labels, and the one read of the claims project that
# decides a mixed form (DL-009; rest/tenant-scale.md "Retrieve a project").
OP_LIST_LABELS = "plan#list-all-project-labels"
OP_RETRIEVE_PROJECT = "tenant-scale#retrieve-a-project"

# The `:issue_iid` path parameter of the issue records, and the `:label_id` one of the label records: a label's title
# for its read, its integer `id` for its retire (issue #101 design.md D1, D4).
PATH_ISSUE_IID = "issue_iid"
PATH_LABEL_ID = "label_id"

# Request and response keys only this module reads or sends (rest/plan.md "Issues API", "Notes API" and "Project
# labels API", rest/software-supply-chain-security.md "Users API") and the keys of `claim-check`'s output.
FIELD_IID = "iid"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
FIELD_ASSIGNEE = "assignee"
FIELD_ASSIGNEES = "assignees"
FIELD_ASSIGNEE_ID = "assignee_id"
FIELD_ASSIGNEE_USERNAME = "assignee_username"
FIELD_ASSIGNEE_IDS = "assignee_ids"
FIELD_ADD_LABELS = "add_labels"
FIELD_REMOVE_LABELS = "remove_labels"
FIELD_STATE_EVENT = "state_event"
FIELD_BODY = "body"
FIELD_USERNAME = "username"
FIELD_CLAIMED = "claimed"
FIELD_NAME = "name"
FIELD_COLOR = "color"
FIELD_INCLUDE_ANCESTOR_GROUPS = "include_ancestor_groups"
# Issue #191 design C4: the list verb's `search` query, the project read's member a path target is compared with, and
# the keys the team verbs and the list verb print (`claims` the claims project; `host` and `run` a label's holder).
FIELD_SEARCH = "search"
FIELD_PATH_WITH_NAMESPACE = "path_with_namespace"
FIELD_CLAIMS = "claims"
FIELD_HOST = "host"
FIELD_RUN = "run"

STATE_OPENED = "opened"
STATE_CHOICES = (STATE_OPENED, "closed", "all")
EVENT_CLOSE = "close"
EVENT_REOPEN = "reopen"
# `--assignee` values with a meaning of their own, and the `assignee_id` values they send (rest/plan.md "List all
# project issues": `None` lists the issues with no assignee, `Any` those with one).
ASSIGNEE_ANY = "*"
ASSIGNEE_NONE = "none"
ASSIGNEE_ID_ANY = "Any"
ASSIGNEE_ID_NONE = "None"
# `assignee_ids: [0]` unassigns every assignee (rest/plan.md "Update an issue").
UNASSIGN_ID = 0
# `issue claim-check` on an open issue with neither the claim label, the in-progress label nor an assignee.
EXIT_CLAIM_UNCLAIMED = 3
LIST_SEPARATOR = ", "
NOTHING_LISTED = "none"

# The claim label's colour, in the `#RRGGBB` form plan#create-a-project-label takes (issue #101 design.md D2).
CLAIM_LABEL_COLOR = "#ededed"
# The claimer's options (issue #101 design.md D8): `--host` and `--run-id` on `start` and `release`, `--claim-host` on
# `release`.
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_CLAIM_HOST = "--claim-host"
# What a refused start or release leaves behind: nothing (issue #101 design.md "Correctness Properties" P2).
NOT_CLAIMED = "not claimed, nothing changed"
NOT_RELEASED = f"not released, nothing changed; {OPTION_CLAIM_HOST} <host> retires the claim of that host"
# Issue #191 design C4 (DL-009, DL-015): the refusals of a claims place that the read of the claims project shows to be
# the target, or that answers no member to compare with it; `GitLabNoCommitRefusedError`, exit 2, nothing written.
CLAIMS_ARE_THE_TARGET_LINE = (
    "{verb}: the claims place {place} is the target project {project}: its read answers the {member} {value}; a "
    "team's claims live in a project that is not the target; nothing was written"
)
CLAIMS_UNCOMPARED_LINE = (
    "{verb}: the claims place {place} could not be compared with the target project {project}: its read answers no "
    "{kind} {member}; nothing was written"
)
KIND_INTEGER = "integer"
KIND_STRING = "string"
# The free-text options of `create` and `comment`, each beside its file option (issue #187 design.md D3), and the
# destinations the handlers read.
OPTION_TITLE = "--title"
OPTION_DESCRIPTION = "--description"
OPTION_BODY = "--body"
DEST_TITLE = "title"
DEST_DESCRIPTION = "description"
DEST_BODY = "body"


# --- Reading the records' answers ---------------------------------------------------------------------------------


def _issue_path(*, project: str, iid: int) -> Dict[str, Any]:
    """The path values of one issue of the configured project."""
    return {PATH_PROJECT: project, PATH_ISSUE_IID: iid}


def _json_object(*, value: Any, operation_id: str) -> Dict[str, Any]:
    """``value`` when it is a JSON object; another answer raises ``GitLabAPIError`` naming the record."""
    if not isinstance(value, dict):
        raise GitLabAPIError(f"{operation_id} answered {type(value).__name__}, not a JSON object")
    return value


def _read_issue(*, transport: Transport, project: str, iid: int) -> Dict[str, Any]:
    """The issue as ``GET /projects/:id/issues/:issue_iid`` returns it."""
    value = registry.call(transport=transport, operation_id=OP_SHOW_ISSUE, values=_issue_path(project=project, iid=iid))
    return _json_object(value=value, operation_id=OP_SHOW_ISSUE)


def _update_issue(*, transport: Transport, project: str, iid: int, changes: Mapping[str, Any]) -> Any:
    """One ``PUT /projects/:id/issues/:issue_iid`` with ``changes`` as its JSON body; the updated issue."""
    values = {**_issue_path(project=project, iid=iid), **changes}
    return registry.call(transport=transport, operation_id=OP_UPDATE_ISSUE, values=values)


def _labels(*, issue: Mapping[str, Any]) -> List[str]:
    """The issue's label names."""
    labels = issue.get(FIELD_LABELS)
    return [str(label) for label in labels] if isinstance(labels, list) else []


def _assignees(*, issue: Mapping[str, Any]) -> List[Mapping[str, Any]]:
    """The issue's assignees: its ``assignees`` list, else its single ``assignee``."""
    people = issue.get(FIELD_ASSIGNEES)
    listed = [person for person in people if isinstance(person, Mapping)] if isinstance(people, list) else []
    if listed:
        return listed
    single = issue.get(FIELD_ASSIGNEE)
    return [single] if isinstance(single, Mapping) else []


def _integer_id(*, record: Mapping[str, Any], operation_id: str, kind: str) -> int:
    """A record's integer ``id``; a record without one raises ``GitLabAPIError`` naming the record and its ``kind``."""
    record_id = record.get(FIELD_ID)
    if not isinstance(record_id, int) or isinstance(record_id, bool):
        raise GitLabAPIError(f"{operation_id} answered a {kind} without an integer {FIELD_ID!r}")
    return record_id


def _user_id(*, user: Mapping[str, Any], operation_id: str) -> int:
    """A user's integer ``id``; a user without one raises ``GitLabAPIError`` naming the record."""
    return _integer_id(record=user, operation_id=operation_id, kind="user")


def _username(*, user: Mapping[str, Any]) -> str:
    return str(user.get(FIELD_USERNAME) or user.get(FIELD_ID))


def _listed(*, items: Sequence[str]) -> str:
    return LIST_SEPARATOR.join(items) if items else NOTHING_LISTED


def _current_user(*, transport: Transport) -> Mapping[str, Any]:
    """The token's owner, ``GET /user``."""
    value = registry.call(transport=transport, operation_id=OP_CURRENT_USER)
    return _json_object(value=value, operation_id=OP_CURRENT_USER)


def _named_user_id(*, transport: Transport, username: str) -> int:
    """The ``id`` of the user ``GET /users?username=<username>`` returns; no such user raises ``GitLabAPIError``.

    Only an entry whose ``username`` is the one asked for counts (compared case-insensitively), so an answer that
    lists other users never assigns one of them."""
    value = registry.call(transport=transport, operation_id=OP_LIST_USERS, values={FIELD_USERNAME: username})
    users = value if isinstance(value, list) else []
    wanted = username.casefold()
    for user in users:
        if isinstance(user, Mapping) and str(user.get(FIELD_USERNAME, "")).casefold() == wanted:
            return _user_id(user=user, operation_id=OP_LIST_USERS)
    raise GitLabAPIError(f"no GitLab user has the username {username!r}")


def _assignee_filter(*, assignee: Optional[str]) -> Dict[str, Any]:
    """The query values of ``--assignee``: ``*`` any assignee, ``none`` no assignee, else that username."""
    if assignee is None:
        return {}
    if assignee == ASSIGNEE_ANY:
        return {FIELD_ASSIGNEE_ID: ASSIGNEE_ID_ANY}
    if assignee == ASSIGNEE_NONE:
        return {FIELD_ASSIGNEE_ID: ASSIGNEE_ID_NONE}
    return {FIELD_ASSIGNEE_USERNAME: [assignee]}


def _is_not_found(*, error: GitLabAPIError) -> bool:
    """Whether ``error`` is a ``404`` answer."""
    return error.status_code == HTTPStatus.NOT_FOUND


# --- The claim label and the claimer (issue #101, design.md D1, D2) -------------------------------------------------


@dataclass(frozen=True)
class ClaimLabel:
    """The claim label as its read answers it: the integer ``id`` a retire deletes it by (design.md D4), and the
    claimer its description names, ``None`` when it names none (``claim_label.claimer_of``)."""

    label_id: int
    claimer: Optional[Claimer]


def claim_label_name(*, iid: int) -> str:
    """The claim label of issue ``iid``: ``CLAIM_LABEL_PREFIX`` and the iid, so no caller text enters it."""
    return f"{CLAIM_LABEL_PREFIX}{iid}"


def resolve_claimer(*, host: Optional[str] = None, run_id: Optional[str] = None) -> Claimer:
    """The claimer of a start or a plain release (design.md D2): ``host`` defaults to ``socket.gethostname()`` and
    ``run_id`` to ``CLAIM_RUN_DEFAULT``. A host outside ``CLAIMER_ID_RE`` or its cap (argparse's ``claimer_host`` has
    checked a given one, so only a defaulted one can be) raises ``GitLabClaimError`` naming ``--host``, before any
    write (AC-1.5)."""
    host_name = socket.gethostname() if host is None else host
    try:
        claimer_host(value=host_name)
    except argparse.ArgumentTypeError as refusal:
        raise GitLabClaimError(
            f"this machine's host name cannot name a claimer: {refusal}; give the claim's host with {OPTION_HOST}: "
            "nothing changed"
        ) from None
    return Claimer(host=host_name, run_id=CLAIM_RUN_DEFAULT if run_id is None else run_id)


def carries_legacy_claim(
    *, labels: Sequence[str], assignees: Sequence[Mapping[str, Any]], in_progress_label: str
) -> bool:
    """Whether an issue carries a claim of the kind made without a claim label (design.md D3): the in-progress label
    or any assignee."""
    return in_progress_label in labels or bool(assignees)


def _read_claim_label(*, transport: Transport, project: str, iid: int) -> Optional[ClaimLabel]:
    """The claim label of issue ``iid``, read by title as a project label only (``include_ancestor_groups=false``: a
    group label of the same title is not it, design.md D1); ``None`` when the read answers ``404``, no claim. Any other
    error propagates (UB-1)."""
    values = {PATH_PROJECT: project, PATH_LABEL_ID: claim_label_name(iid=iid), FIELD_INCLUDE_ANCESTOR_GROUPS: False}
    try:
        value = registry.call(transport=transport, operation_id=OP_READ_LABEL, values=values)
    except GitLabAPIError as error:
        if _is_not_found(error=error):
            return None
        raise
    label = _json_object(value=value, operation_id=OP_READ_LABEL)
    description = label.get(FIELD_DESCRIPTION)
    claimer = claimer_of(description=description) if isinstance(description, str) else None
    return ClaimLabel(label_id=_integer_id(record=label, operation_id=OP_READ_LABEL, kind="label"), claimer=claimer)


def _create_claim_label(*, transport: Transport, project: str, iid: int, claimer: Claimer) -> None:
    """``POST /projects/:id/labels``: the claim label, its description naming ``claimer`` (design.md D2)."""
    values = {
        PATH_PROJECT: project,
        FIELD_NAME: claim_label_name(iid=iid),
        FIELD_COLOR: CLAIM_LABEL_COLOR,
        FIELD_DESCRIPTION: description_of(claimer=claimer),
    }
    registry.call(transport=transport, operation_id=OP_CREATE_LABEL, values=values)


def _retire_claim_label(*, transport: Transport, project: str, label: ClaimLabel) -> bool:
    """``DELETE /projects/:id/labels/:label_id`` by the ``id`` the read answered, so a label created after that read is
    not the one deleted (design.md D4): ``True`` when it was retired, ``False`` when the retire answers ``404``, as
    another release retired it."""
    values = {PATH_PROJECT: project, PATH_LABEL_ID: label.label_id}
    try:
        registry.call(transport=transport, operation_id=OP_DELETE_LABEL, values=values)
    except GitLabAPIError as error:
        if _is_not_found(error=error):
            return False
        raise
    return True


def _post_claim_record(*, transport: Transport, project: str, iid: int, claimer: Claimer) -> None:
    """The claim record comment (design.md D2), which ``registry.send`` marks with the comment marker."""
    record = CLAIM_RECORD_FORMAT.format(host=claimer.host, run=claimer.run_id, label=claim_label_name(iid=iid))
    values = {**_issue_path(project=project, iid=iid), FIELD_BODY: record}
    registry.call(transport=transport, operation_id=OP_CREATE_NOTE, values=values)


def _claimer_text(*, claimer: Claimer) -> str:
    return f"host {claimer.host}, run {claimer.run_id}"


def _label_names(*, label: ClaimLabel, iid: int) -> str:
    """What the claim label says: the claimer it names, or that it names none."""
    named = "no claimer" if label.claimer is None else _claimer_text(claimer=label.claimer)
    return f"the claim label {claim_label_name(iid=iid)} names {named}"


# --- The claim ----------------------------------------------------------------------------------------------------


def _refuse_not_open(*, issue: Mapping[str, Any], iid: int) -> None:
    """Raise ``GitLabClaimError`` when the issue is not open."""
    state = issue.get(FIELD_STATE)
    if state != STATE_OPENED:
        raise GitLabClaimError(f"issue #{iid} is {state!r}, not {STATE_OPENED!r}: {NOT_CLAIMED}")


def _refuse_foreign_assignee(*, issue: Mapping[str, Any], iid: int, me: Mapping[str, Any], me_id: int) -> None:
    """Raise ``GitLabClaimError`` when the issue is assigned to any user other than ``me``."""
    others = [person for person in _assignees(issue=issue) if person.get(FIELD_ID) != me_id]
    if others:
        names = _listed(items=[_username(user=person) for person in others])
        raise GitLabClaimError(f"issue #{iid} is assigned to {names}, not to {_username(user=me)}: {NOT_CLAIMED}")


def _refuse_legacy_claim(*, issue: Mapping[str, Any], iid: int, in_progress_label: str) -> None:
    """Raise ``GitLabClaimError`` when the issue, which has no claim label, carries a legacy claim (design.md D3, D6):
    a plain ``issue release`` clears it, and then ``issue start`` claims it."""
    labels = _labels(issue=issue)
    assignees = _assignees(issue=issue)
    if not carries_legacy_claim(labels=labels, assignees=assignees, in_progress_label=in_progress_label):
        return
    raise GitLabClaimError(
        f"issue #{iid} has no claim label {claim_label_name(iid=iid)} but carries a claim: the labels "
        f"{_listed(items=labels)} and the assignees {_listed(items=[_username(user=person) for person in assignees])} "
        f"(the in-progress label {in_progress_label!r} or an assignee); `issue release {iid}` clears it: {NOT_CLAIMED}"
    )


def _retire_hint(*, label: ClaimLabel, iid: int, claims: Optional[str] = None) -> str:
    """How a refusal tells the operator to free an abandoned claim, as GitHub's ``_retire_hint`` does: the
    retire-by-host of the holder's host, or, for a label that names no claimer, its deletion by the read's ``id``. In
    team mode (``claims`` the claims project, issue #191 design C4) a label naming no claimer is deleted on the claims
    project by a person who can write there, so the hint names that project and the label, and no ``call``."""
    if label.claimer is None:
        if claims is not None:
            return (
                f"only deleting the label {claim_label_name(iid=iid)} on the claims project {claims} frees the issue: "
                "a person who can write there deletes it"
            )
        deletion = f"call {OP_DELETE_LABEL} --path {PATH_LABEL_ID}={label.label_id}"
        return f"only deleting the label frees the issue (`{deletion}`)"
    retire = f"{GROUP} release {iid} {OPTION_CLAIM_HOST} {label.claimer.host}"
    return f"retire it, only when it is abandoned, with `{retire}`"


def _refuse_unless_named(
    *, label: ClaimLabel, iid: int, claimer: Claimer, outcome: str, claims: Optional[str] = None
) -> None:
    """Raise ``GitLabClaimError`` naming the holder unless the claim label names ``claimer``; ``outcome`` says what the
    refusal left behind. A refused start, and a refused release of a label that names no claimer, end with how to
    free the claim (``_retire_hint``, of the claims project ``claims`` in team mode)."""
    if label.claimer == claimer:
        return
    if outcome == NOT_CLAIMED or label.claimer is None:
        hint = f"; {_retire_hint(label=label, iid=iid, claims=claims)}"
    else:
        hint = ""
    raise GitLabClaimError(
        f"issue #{iid} is held elsewhere: {_label_names(label=label, iid=iid)}, not "
        f"{_claimer_text(claimer=claimer)}: {outcome}{hint}"
    )


def _refuse_unreadable_taken_label(*, iid: int, claims: str) -> GitLabClaimError:
    """Issue #191 DL-014: the refusal of a team start whose create answered ``409`` (conventions.md: the resource
    already exists) while the re-read shows no label: another claimer's create landed a moment before and the read does
    not show it yet, as GitHub's ``_refuse_unreadable_taken_label`` refuses. The holder is unknown, so the refusal names
    the claim label and the re-run that reads it, and not the create's answer."""
    name = claim_label_name(iid=iid)
    return GitLabClaimError(
        f"issue #{iid} is claimed: creating its claim label {name} on the claims project {claims} answered that it "
        f"already exists, but a re-read does not show the label yet, so its holder is unknown: {NOT_CLAIMED}; run "
        f"`{GROUP} start {iid}` again: it reads the label, and re-claims it if it names this claimer"
    )


def _acquire(*, transport: Transport, project: str, iid: int, claimer: Claimer, claims: Optional[str] = None) -> None:
    """D3 step 5: create the claim label. On any create error the label is read once more: naming ``claimer``, it was
    acquired (a create whose answer was lost); naming another claimer or none, the race was lost and the start is
    refused naming the holder; absent, the create's error is raised. In team mode (``claims`` the claims project, which
    ``project`` then is; issue #191 DL-014) an absent label after a create answered ``409`` is a race lost to a create
    the read does not show yet, refused naming the label (``_refuse_unreadable_taken_label``); any other create error is
    raised as it is."""
    try:
        _create_claim_label(transport=transport, project=project, iid=iid, claimer=claimer)
    except GitLabAPIError as create_error:
        label = _read_claim_label(transport=transport, project=project, iid=iid)
        if label is None:
            if claims is not None and create_error.status_code == HTTPStatus.CONFLICT:
                raise _refuse_unreadable_taken_label(iid=iid, claims=claims) from None
            raise
        _refuse_unless_named(label=label, iid=iid, claimer=claimer, outcome=NOT_CLAIMED, claims=claims)


def _holds_claim(*, issue: Mapping[str, Any], me_id: int, label: str) -> bool:
    """Whether the issue carries the in-progress ``label`` and has the user ``me_id`` among its assignees."""
    return label in _labels(issue=issue) and any(person.get(FIELD_ID) == me_id for person in _assignees(issue=issue))


def _verify_claim(*, issue: Mapping[str, Any], iid: int, me: Mapping[str, Any], me_id: int, label: str) -> None:
    """Raise ``GitLabClaimError`` naming the observed labels and assignees unless the re-read issue carries ``label``
    and has ``me`` among its assignees."""
    if _holds_claim(issue=issue, me_id=me_id, label=label):
        return
    labels = _labels(issue=issue)
    assignees = _assignees(issue=issue)
    raise GitLabClaimError(
        f"issue #{iid}: the claim did not take; the re-read shows the labels {_listed(items=labels)} and the "
        f"assignees {_listed(items=[_username(user=person) for person in assignees])}, and a claim needs the label "
        f"{label!r} and the assignee {_username(user=me)}"
    )


def _verify_claim_label(*, label: Optional[ClaimLabel], iid: int, claimer: Claimer) -> None:
    """Raise ``GitLabClaimError`` naming what the re-read found unless the claim label names ``claimer``."""
    if label is not None and label.claimer == claimer:
        return
    if label is None:
        observed = f"there is no claim label {claim_label_name(iid=iid)}"
    else:
        observed = _label_names(label=label, iid=iid)
    raise GitLabClaimError(
        f"issue #{iid}: the claim did not take; on the re-read {observed}, and a claim needs it to name "
        f"{_claimer_text(claimer=claimer)}"
    )


def _release_issue_step(*, transport: Transport, project: str, iid: int, in_progress_label: str) -> Any:
    """D4's issue step: read the issue and the token's user, then ONE ``PUT`` removing the in-progress label and
    setting ``assignee_ids`` to the other assignees' ids, or ``[UNASSIGN_ID]`` when none remains (AC-3.3); the
    ``PUT``'s issue."""
    issue = _read_issue(transport=transport, project=project, iid=iid)
    me_id = _user_id(user=_current_user(transport=transport), operation_id=OP_CURRENT_USER)
    others = [
        _user_id(user=person, operation_id=OP_SHOW_ISSUE)
        for person in _assignees(issue=issue)
        if person.get(FIELD_ID) != me_id
    ]
    changes = {FIELD_REMOVE_LABELS: in_progress_label, FIELD_ASSIGNEE_IDS: others or [UNASSIGN_ID]}
    return _update_issue(transport=transport, project=project, iid=iid, changes=changes)


# --- The team's claims place (issue #191, design C4) ----------------------------------------------------------------


def _claims_place(*, args: argparse.Namespace) -> Optional[str]:
    """The claims project the entry script set on ``args`` (``DEST_CLAIMS_PROJECT``), the one ``_refuse_no_commit``
    returned; None outside team mode, and where no entry script set it."""
    place = getattr(args, DEST_CLAIMS_PROJECT, None)
    return place if isinstance(place, str) else None


def _verb(*, args: argparse.Namespace) -> str:
    """The verb a refusal names: this group and its subcommand (``issue start``)."""
    return f"{GROUP} {getattr(args, ACTION_DEST)}"


def _refuse_uncompared(*, verb: str, place: str, project: str, kind: str, member: str) -> GitLabNoCommitRefusedError:
    """The refusal of a claims project whose read answers no ``kind`` ``member`` to compare with the target."""
    return GitLabNoCommitRefusedError(
        message=CLAIMS_UNCOMPARED_LINE.format(verb=verb, place=place, project=project, kind=kind, member=member)
    )


def _refuse_the_target_as_claims(*, transport: Transport, project: str, claims: str, verb: str) -> None:
    """DL-009, DL-015: where exactly one of the target ``project`` and the claims project ``claims`` is a numeric ID
    (``project_number``), read the claims project once (``tenant-scale#retrieve-a-project``) and raise
    ``GitLabNoCommitRefusedError`` (exit 2, nothing written) when its ``id`` is the numeric target, when its
    ``path_with_namespace`` is the path target case folded, or when the member it compares is not an integer ``id`` or
    a string ``path_with_namespace``. Where both are paths or both numeric the entry script's text check has decided,
    and nothing is sent. A read that fails raises its ``GitLabAPIError``."""
    target_number = project_number(project_id=project)
    if (target_number is None) == (project_number(project_id=claims) is None):
        return
    answer = registry.call(transport=transport, operation_id=OP_RETRIEVE_PROJECT, values={PATH_PROJECT: claims})
    found: Mapping[str, Any] = answer if isinstance(answer, Mapping) else {}
    if target_number is not None:
        member, kind = FIELD_ID, KIND_INTEGER
        project_id = found.get(FIELD_ID)
        if not isinstance(project_id, int) or isinstance(project_id, bool):
            raise _refuse_uncompared(verb=verb, place=claims, project=project, kind=kind, member=member)
        same, value = project_id == target_number, str(project_id)
    else:
        member, kind = FIELD_PATH_WITH_NAMESPACE, KIND_STRING
        path = found.get(FIELD_PATH_WITH_NAMESPACE)
        if not isinstance(path, str):
            raise _refuse_uncompared(verb=verb, place=claims, project=project, kind=kind, member=member)
        same, value = path.casefold() == project.casefold(), path
    if same:
        raise GitLabNoCommitRefusedError(
            message=CLAIMS_ARE_THE_TARGET_LINE.format(
                verb=verb, place=claims, project=project, member=member, value=value
            )
        )


def _team_output(*, iid: int, claims: str, claimed: bool, issue: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """What a team verb prints: ``{iid, claims, claimed}``, and the target issue's ``state`` where ``issue`` is
    given (start and claim-check)."""
    output: Dict[str, Any] = {FIELD_IID: iid}
    if issue is not None:
        output[FIELD_STATE] = issue.get(FIELD_STATE)
    output.update({FIELD_CLAIMS: claims, FIELD_CLAIMED: claimed})
    return output


def _team_start(*, transport: Transport, project: str, claims: str, args: argparse.Namespace) -> None:
    """``issue start`` in team mode (AC-2.1, AC-2.2): the mixed-form check (``_refuse_the_target_as_claims``); the
    target issue read, a closed one refused; the claimer; the claim label read on the claims project. None: the label
    created there (``_acquire``, DL-014's ``409``); a label: a re-claim when it names this claimer, else refused naming
    the holder. A fresh read of the claims project's label must name this claimer (``_verify_claim_label``). It prints
    ``{iid, state, claims, claimed}``. The target receives its issue's read only: no user read, no ``PUT``, no note."""
    _refuse_the_target_as_claims(transport=transport, project=project, claims=claims, verb=_verb(args=args))
    issue = _read_issue(transport=transport, project=project, iid=args.iid)
    _refuse_not_open(issue=issue, iid=args.iid)
    claimer = resolve_claimer(host=args.host, run_id=args.run_id)
    label = _read_claim_label(transport=transport, project=claims, iid=args.iid)
    if label is None:
        _acquire(transport=transport, project=claims, iid=args.iid, claimer=claimer, claims=claims)
    else:
        _refuse_unless_named(label=label, iid=args.iid, claimer=claimer, outcome=NOT_CLAIMED, claims=claims)
    verified = _read_claim_label(transport=transport, project=claims, iid=args.iid)
    _verify_claim_label(label=verified, iid=args.iid, claimer=claimer)
    print_json(value=_team_output(iid=args.iid, claims=claims, claimed=True, issue=issue))


def _team_retires(*, label: ClaimLabel, claims: str, args: argparse.Namespace) -> bool:
    """Whether a team release retires ``label`` (AC-2.3): a plain release retires it where it names this claimer
    (``resolve_claimer``) and refuses one naming another claimer or none (``NOT_RELEASED``); ``--claim-host H``
    retires it where it names host H, whatever its run, and otherwise writes nothing."""
    if args.claim_host is None:
        claimer = resolve_claimer(host=args.host, run_id=args.run_id)
        _refuse_unless_named(label=label, iid=args.iid, claimer=claimer, outcome=NOT_RELEASED, claims=claims)
        return True
    return label.claimer is not None and label.claimer.host == args.claim_host


def _team_release(*, transport: Transport, project: str, claims: str, args: argparse.Namespace) -> None:
    """``issue release`` in team mode (AC-2.3): the mixed-form check, then the claim label read on the claims project;
    a label ``_team_retires`` retires is retired there by its ``id``, a ``404`` counting as retired; no label writes
    nothing. It prints ``{iid, claims, claimed}``, ``claimed`` whether a label still stands. No issue step: no request
    reaches the target, as the mixed-form check reads the claims project."""
    _refuse_the_target_as_claims(transport=transport, project=project, claims=claims, verb=_verb(args=args))
    label = _read_claim_label(transport=transport, project=claims, iid=args.iid)
    if label is not None and _team_retires(label=label, claims=claims, args=args):
        _retire_claim_label(transport=transport, project=claims, label=label)
        label = None
    print_json(value=_team_output(iid=args.iid, claims=claims, claimed=label is not None))


def _team_claim_check(*, transport: Transport, project: str, claims: str, args: argparse.Namespace) -> Optional[int]:
    """``issue claim-check`` in team mode (AC-2.4): the mixed-form check, the target issue read and the claims
    project's claim label read, both ``GET``; ``claimed`` is that label alone, so the target's in-progress label and
    assignees do not count. It prints ``{iid, state, claims, claimed}`` and returns ``EXIT_CLAIM_UNCLAIMED`` when the
    issue is open and unclaimed."""
    _refuse_the_target_as_claims(transport=transport, project=project, claims=claims, verb=_verb(args=args))
    issue = _read_issue(transport=transport, project=project, iid=args.iid)
    label = _read_claim_label(transport=transport, project=claims, iid=args.iid)
    claimed = label is not None
    print_json(value=_team_output(iid=args.iid, claims=claims, claimed=claimed, issue=issue))
    if issue.get(FIELD_STATE) == STATE_OPENED and not claimed:
        return EXIT_CLAIM_UNCLAIMED
    return None


def _claim_entry(*, label: Any) -> Optional[Dict[str, Any]]:
    """The list verb's entry of one listed label (AC-3.1): for a claim label (``issue_of_label``) ``{iid, host, run}``
    where its description names a claimer (``claimer_of``), else ``{iid, description}``; None for any other label."""
    if not isinstance(label, Mapping):
        return None
    name = label.get(FIELD_NAME)
    iid = issue_of_label(name=name) if isinstance(name, str) else None
    if iid is None:
        return None
    description = label.get(FIELD_DESCRIPTION)
    claimer = claimer_of(description=description) if isinstance(description, str) else None
    if claimer is None:
        return {FIELD_IID: iid, FIELD_DESCRIPTION: description}
    return {FIELD_IID: iid, FIELD_HOST: claimer.host, FIELD_RUN: claimer.run_id}


def _entry_iid(entry: Mapping[str, Any]) -> int:
    """The sort key of a list verb's entry: its iid. ``list.sort`` passes the entry positionally."""
    iid: int = entry[FIELD_IID]
    return iid


# --- The handlers (design.md D6) ----------------------------------------------------------------------------------


def list_issues(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue list``: the issues of every page, filtered by state, assignee and labels."""
    values: Dict[str, Any] = {PATH_PROJECT: project, FIELD_STATE: args.state}
    values.update(_assignee_filter(assignee=args.assignee))
    values[FIELD_LABELS] = args.labels
    print_json(value=list(registry.pages(transport=transport, operation_id=OP_LIST_ISSUES, values=values)))


def show_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue show <iid>``: the issue."""
    print_json(value=_read_issue(transport=transport, project=project, iid=args.iid))


def create_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue create``: the created issue."""
    values = {
        PATH_PROJECT: project,
        FIELD_TITLE: args.title,
        FIELD_DESCRIPTION: args.description,
        FIELD_LABELS: args.labels,
    }
    print_json(value=registry.call(transport=transport, operation_id=OP_CREATE_ISSUE, values=values))


def comment_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue comment <iid> --body B``: the created note. Its record, ``OP_CREATE_NOTE``, is one of
    ``registry.COMMENT_WRITE_OPERATIONS``, so ``registry.send`` posts the body marked with the comment marker: ``B``, a
    blank line, then the comment marker, unless ``B`` carries it already or holds only white space (issue #97,
    design.md D2)."""
    values = {**_issue_path(project=project, iid=args.iid), FIELD_BODY: args.body}
    print_json(value=registry.call(transport=transport, operation_id=OP_CREATE_NOTE, values=values))


def start_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue start <iid> [--host H] [--run-id R]`` (issue #101 design.md D3): read the issue (a closed one is
    refused), the token's user and the claimer (``resolve_claimer``); refuse an issue assigned to another user; read the
    claim label. A label naming this claimer is a re-claim; one naming another claimer or none is refused, naming it.
    No label: a legacy claim is refused, else the label is created (``_acquire``) and the claim record comment posted.
    Then ONE claim ``PUT`` (the in-progress label added, the user assigned) only where either is missing; the issue and
    the label are re-read, and the issue printed only when both confirm the claim. Every refusal before the create
    writes nothing; an unconfirmed claim is refused naming what was observed. In team mode (a claims project on
    ``args``, issue #191 design C4) ``_team_start`` runs instead."""
    claims = _claims_place(args=args)
    if claims is not None:
        _team_start(transport=transport, project=project, claims=claims, args=args)
        return
    issue = _read_issue(transport=transport, project=project, iid=args.iid)
    _refuse_not_open(issue=issue, iid=args.iid)
    me = _current_user(transport=transport)
    me_id = _user_id(user=me, operation_id=OP_CURRENT_USER)
    claimer = resolve_claimer(host=args.host, run_id=args.run_id)
    _refuse_foreign_assignee(issue=issue, iid=args.iid, me=me, me_id=me_id)
    label = _read_claim_label(transport=transport, project=project, iid=args.iid)
    if label is None:
        _refuse_legacy_claim(issue=issue, iid=args.iid, in_progress_label=in_progress_label)
        _acquire(transport=transport, project=project, iid=args.iid, claimer=claimer)
        _post_claim_record(transport=transport, project=project, iid=args.iid, claimer=claimer)
    else:
        _refuse_unless_named(label=label, iid=args.iid, claimer=claimer, outcome=NOT_CLAIMED)
    if not _holds_claim(issue=issue, me_id=me_id, label=in_progress_label):
        claim = {FIELD_ADD_LABELS: in_progress_label, FIELD_ASSIGNEE_IDS: [me_id]}
        _update_issue(transport=transport, project=project, iid=args.iid, changes=claim)
    verified = _read_issue(transport=transport, project=project, iid=args.iid)
    verified_label = _read_claim_label(transport=transport, project=project, iid=args.iid)
    _verify_claim(issue=verified, iid=args.iid, me=me, me_id=me_id, label=in_progress_label)
    _verify_claim_label(label=verified_label, iid=args.iid, claimer=claimer)
    print_json(value=verified)


def claim_check_issue(
    *, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace
) -> Optional[int]:
    """``issue claim-check <iid>``, read only: the issue, then the claim label; prints ``{iid, state, claimed}``;
    ``claimed`` is the claim label, the in-progress label or any assignee being present (issue #101 design.md D5).
    Exit 0 when claimed or not open, ``EXIT_CLAIM_UNCLAIMED`` when open and unclaimed. In team mode (a claims project
    on ``args``, issue #191 design C4) ``_team_claim_check`` runs instead."""
    claims = _claims_place(args=args)
    if claims is not None:
        return _team_claim_check(transport=transport, project=project, claims=claims, args=args)
    issue = _read_issue(transport=transport, project=project, iid=args.iid)
    state = issue.get(FIELD_STATE)
    label = _read_claim_label(transport=transport, project=project, iid=args.iid)
    claimed = label is not None or carries_legacy_claim(
        labels=_labels(issue=issue), assignees=_assignees(issue=issue), in_progress_label=in_progress_label
    )
    print_json(value={FIELD_IID: args.iid, FIELD_STATE: state, FIELD_CLAIMED: claimed})
    if state == STATE_OPENED and not claimed:
        return EXIT_CLAIM_UNCLAIMED
    return None


def release_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue release <iid> [--host H] [--run-id R] [--claim-host H]`` (issue #101 design.md D4): read the claim
    label first. A plain release retires a label naming this claimer (``resolve_claimer``, resolved only then) and
    refuses one naming another claimer or none with no write; with ``--claim-host H`` a label naming host H, whatever
    its run, is retired, and any other label, or none, leaves everything as it is. The issue step
    (``_release_issue_step``) follows a retire, and a plain release of an issue with no label. The ``PUT``'s issue is
    printed, or, when nothing was written (a ``--claim-host`` matching nothing, a retire answering ``404``), the read
    issue. In team mode (a claims project on ``args``, issue #191 design C4) ``_team_release`` runs instead."""
    claims = _claims_place(args=args)
    if claims is not None:
        _team_release(transport=transport, project=project, claims=claims, args=args)
        return
    label = _read_claim_label(transport=transport, project=project, iid=args.iid)
    if args.claim_host is None:
        if label is not None:
            claimer = resolve_claimer(host=args.host, run_id=args.run_id)
            _refuse_unless_named(label=label, iid=args.iid, claimer=claimer, outcome=NOT_RELEASED)
    elif label is None or label.claimer is None or label.claimer.host != args.claim_host:
        print_json(value=_read_issue(transport=transport, project=project, iid=args.iid))
        return
    if label is not None and not _retire_claim_label(transport=transport, project=project, label=label):
        print_json(value=_read_issue(transport=transport, project=project, iid=args.iid))
        return
    print_json(
        value=_release_issue_step(
            transport=transport, project=project, iid=args.iid, in_progress_label=in_progress_label
        )
    )


def claims_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue claims``, read only (issue #191 design C4, DL-006; AC-3.1): every page of the claims project's labels,
    or the configured project's outside team mode, searched for ``CLAIM_LABEL_PREFIX`` as project labels only
    (``include_ancestor_groups=false``), printed as one JSON list sorted by iid of the claim labels among them
    (``_claim_entry``). In team mode the mixed-form check (``_refuse_the_target_as_claims``) comes first."""
    claims = _claims_place(args=args)
    if claims is not None:
        _refuse_the_target_as_claims(transport=transport, project=project, claims=claims, verb=_verb(args=args))
    values = {
        PATH_PROJECT: project if claims is None else claims,
        FIELD_INCLUDE_ANCESTOR_GROUPS: False,
        FIELD_SEARCH: CLAIM_LABEL_PREFIX,
    }
    labels = registry.pages(transport=transport, operation_id=OP_LIST_LABELS, values=values)
    entries = [entry for entry in (_claim_entry(label=label) for label in labels) if entry is not None]
    entries.sort(key=_entry_iid)
    print_json(value=entries)


def label_add_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue label-add <iid> --labels L``: ``add_labels``, so the issue's other labels stay; the issue."""
    changes = {FIELD_ADD_LABELS: args.labels}
    print_json(value=_update_issue(transport=transport, project=project, iid=args.iid, changes=changes))


def label_remove_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue label-remove <iid> --labels L``: ``remove_labels``, so the issue's other labels stay; the issue."""
    changes = {FIELD_REMOVE_LABELS: args.labels}
    print_json(value=_update_issue(transport=transport, project=project, iid=args.iid, changes=changes))


def assign_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue assign <iid> --me | --user U | --unassign``: ``assignee_ids`` set to the token's user, the named user
    or ``[0]``; the issue."""
    if args.unassign:
        assignee_id = UNASSIGN_ID
    elif args.me:
        assignee_id = _user_id(user=_current_user(transport=transport), operation_id=OP_CURRENT_USER)
    else:
        assignee_id = _named_user_id(transport=transport, username=args.user)
    changes = {FIELD_ASSIGNEE_IDS: [assignee_id]}
    print_json(value=_update_issue(transport=transport, project=project, iid=args.iid, changes=changes))


def close_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue close <iid>``: ``state_event=close`` in the JSON body; the issue."""
    changes = {FIELD_STATE_EVENT: EVENT_CLOSE}
    print_json(value=_update_issue(transport=transport, project=project, iid=args.iid, changes=changes))


def reopen_issue(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``issue reopen <iid>``: an open issue is printed unchanged, with no ``PUT``; any other gets
    ``state_event=reopen`` and the ``PUT``'s answer is printed."""
    issue = _read_issue(transport=transport, project=project, iid=args.iid)
    if issue.get(FIELD_STATE) == STATE_OPENED:
        print_json(value=issue)
        return
    changes = {FIELD_STATE_EVENT: EVENT_REOPEN}
    print_json(value=_update_issue(transport=transport, project=project, iid=args.iid, changes=changes))


# --- The argv group -----------------------------------------------------------------------------------------------


def _register_reads(*, group: SubParsers) -> None:
    """``list``, ``show``, ``create``, ``comment`` and ``search`` (``_issue_search.add_search_verb``, issue #84 D1)."""
    listing = add_command(subparsers=group, name="list", handler=list_issues, help_text="list the issues, every page")
    listing.add_argument("--state", choices=STATE_CHOICES, help="opened, closed or all")
    listing.add_argument("--assignee", help='a username, "*" (any assignee) or none (no assignee)')
    listing.add_argument("--labels", help="comma-separated label names, all of which an issue carries")
    show = add_command(subparsers=group, name="show", handler=show_issue, help_text="print one issue")
    add_iid(parser=show, help_text="the issue's iid")
    create = add_command(subparsers=group, name="create", handler=create_issue, help_text="create an issue")
    add_text_pair(
        group=create.add_mutually_exclusive_group(required=True),
        option=OPTION_TITLE,
        dest=DEST_TITLE,
        help_text="the title",
    )
    add_text_pair(
        group=create.add_mutually_exclusive_group(required=False),
        option=OPTION_DESCRIPTION,
        dest=DEST_DESCRIPTION,
        help_text="the description (Markdown)",
    )
    create.add_argument("--labels", help="comma-separated label names")
    comment = add_command(subparsers=group, name="comment", handler=comment_issue, help_text="add a note")
    add_iid(parser=comment, help_text="the issue's iid")
    add_text_pair(
        group=comment.add_mutually_exclusive_group(required=True),
        option=OPTION_BODY,
        dest=DEST_BODY,
        help_text="the note's text (Markdown)",
    )
    add_search_verb(group=group)


def _add_claimer_options(*, parser: argparse.ArgumentParser) -> None:
    """``--host`` and ``--run-id`` (issue #101 design.md D8): checked by ``claimer_host`` and ``claimer_run``, so a
    value outside the claimer pattern or its cap is a usage error (exit 2); the default ``None`` is resolved by the
    handler (``resolve_claimer``)."""
    parser.add_argument(
        OPTION_HOST, type=claimer_host, default=None, help="the claimer's host id (default: this machine's host name)"
    )
    parser.add_argument(
        OPTION_RUN_ID, type=claimer_run, default=None, help=f"the claimer's run id (default: {CLAIM_RUN_DEFAULT})"
    )


def _register_claims(*, group: SubParsers) -> None:
    """``start``, ``claim-check``, ``release``, ``claims``, ``label-add`` and ``label-remove``; ``start`` and
    ``release`` take the claimer's options, and ``release`` ``--claim-host`` (issue #101 design.md D8); ``claims``, the
    list verb (issue #191 design C4, DL-006), takes no argument."""
    start = add_command(
        subparsers=group,
        name="start",
        handler=start_issue,
        help_text="claim the issue: create its claim label sff-claim-<iid> naming the claimer, then the in-progress "
        "label and the token's user, verified by a re-read",
    )
    add_iid(parser=start, help_text="the issue's iid")
    _add_claimer_options(parser=start)
    check = add_command(
        subparsers=group,
        name="claim-check",
        handler=claim_check_issue,
        help_text="read only: exit 0 when claimed (the claim label, the in-progress label or an assignee) or not "
        "open, 3 when open and unclaimed",
    )
    add_iid(parser=check, help_text="the issue's iid")
    release = add_command(
        subparsers=group,
        name="release",
        handler=release_issue,
        help_text="drop the claim: retire the claimer's claim label, then remove the in-progress label and the "
        "token's user; the other assignees stay",
    )
    add_iid(parser=release, help_text="the issue's iid")
    _add_claimer_options(parser=release)
    release.add_argument(
        OPTION_CLAIM_HOST,
        type=claimer_host,
        default=None,
        metavar="HOST",
        help=f"retire the claim of host HOST, whatever its run; {OPTION_HOST} and {OPTION_RUN_ID} are not read",
    )
    add_command(
        subparsers=group,
        name="claims",
        handler=claims_issue,
        help_text="read only: list every claim label sff-claim-<iid> of the claims project (outside a team, of this "
        "project) with its holder's host and run",
    )
    labelling = (
        ("label-add", label_add_issue, "add labels; the issue's other labels stay"),
        ("label-remove", label_remove_issue, "remove labels; the issue's other labels stay"),
    )
    for name, handler, help_text in labelling:
        parser = add_command(subparsers=group, name=name, handler=handler, help_text=help_text)
        add_iid(parser=parser, help_text="the issue's iid")
        parser.add_argument("--labels", required=True, help="comma-separated label names")


def _register_changes(*, group: SubParsers) -> None:
    """``assign``, ``close`` and ``reopen``."""
    assign = add_command(subparsers=group, name="assign", handler=assign_issue, help_text="set or clear the assignee")
    add_iid(parser=assign, help_text="the issue's iid")
    who = assign.add_mutually_exclusive_group(required=True)
    who.add_argument("--me", action="store_true", help="the token's user")
    who.add_argument("--user", metavar="USERNAME", help="the user with this username")
    who.add_argument("--unassign", action="store_true", help="no assignee")
    states = (
        ("close", close_issue, "close the issue"),
        ("reopen", reopen_issue, "reopen the issue; exit 0 also when it is already open"),
    )
    for name, handler, help_text in states:
        parser = add_command(subparsers=group, name=name, handler=handler, help_text=help_text)
        add_iid(parser=parser, help_text="the issue's iid")


def register(subparsers: SubParsers) -> None:
    """Add the ``issue`` group and its subcommands to the entry script's top-level ``subparsers``."""
    group = add_group(
        subparsers=subparsers, name=GROUP, help_text="GitLab issues: read, search, create, claim and change them"
    )
    _register_reads(group=group)
    _register_claims(group=group)
    _register_changes(group=group)
