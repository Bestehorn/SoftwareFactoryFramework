"""``issue search`` on the GitLab wrapper (issue #84, design.md D1, D2, D5, D7 and D8)::

    issue search [QUERY] [--query-file PATH] [--phrase TEXT ...] [--kind {issue,pr,commit}] [--label NAME]
                 [--author LOGIN] [--created-from TIME] [--created-to TIME] [--limit N]

Not a command module: its name starts with ``_``, so ``gitlab_wrapper.command_modules`` skips it, and ``issue.py``'s
``_register_reads`` adds the verb to the existing ``issue`` group with ``add_search_verb(group=group)`` (D1). The
verb's arguments are the forge-neutral contract's (``_search_contract.add_search_arguments``, one parser on both
wrappers), ``--query-file`` read by this package's ``text_file.read_text_file``, injected as the contract's
``read_text`` (issue #187 design D7). The entry script calls the handler as ``search_issues(transport=..., project=...,
in_progress_label=..., args=...)``: it builds the ``SearchRequest``, whose ``query`` is the contract's search text,
and makes the contract's checks before any request (``from_args``: no source of the search text, or both ``QUERY``
and ``--query-file``; ``refuse_usage``: a filter with ``--kind commit``; each logged, exit 2), builds
``GitLabSearchForge``, writes the contract driver's document (``search_document``, ``query`` first) with
``_common.print_json`` and returns the driver's exit code. A failed request propagates as ``GitLabAPIError``: nothing
on standard output, exit 1 (the entry script's ``main``).

``GitLabSearchForge`` is GitLab's ``SearchForge`` (the Strategy of the contract, D2), composing records by id through
``gitlab_api.registry``:

- ``searches``: one ``registry.pages`` of ``analytics#search-a-project`` per scope of D5's table, in merge order (no
  ``--kind``: ``issues``, ``merge_requests``, ``notes``; ``issue``: ``issues``, ``notes``; ``pr``:
  ``merge_requests``, ``notes``; ``commit``: ``commits``), each with the project, ``scope``, ``search`` (the
  request's search text) and ``search_type`` ``basic``, and nothing else: no ``state``, ``ref``, ``order_by``, ``sort``
  or filter.
  The transport adds ``per_page`` and ``page`` and fetches a page only when the previous one is used up. As
  ``registry.pages`` yields items, an item scope yields one list per answered item: its item hit, or nothing when
  ``Filters.admits`` (``fold_labels`` false: GitLab's label titles are case-sensitive) refuses it. The notes scope
  yields one list per chunk of ``MAX_PER_PAGE`` answered notes, ``gitlab_note_chunk_hits``'s; the commits scope one
  list per answered commit, its commit hit without a URL.
- ``complete``: each printed commit hit's ``url``, the ``web_url`` ``create#retrieve-a-commit`` answers, read once per
  printed commit hit and in order; every other hit is printed as it is.
- ``forge_cuts``: always empty, for GitLab's basic search documents no result cap and no partial answer.

``gitlab_note_chunk_hits`` turns one chunk of notes into its comment hits (D5): a system note, a note on neither an
``Issue`` nor a ``MergeRequest`` and a note on a kind not searched are dropped; the kept notes' parents are read with
one ``plan#list-all-project-issues`` and then one ``ai-coding#list-project-merge-requests``, each with ``iids`` the
distinct iids of that kind in note order, every page, no list for a kind with no kept note; a note whose parent no
list answers is dropped with a warning on standard error, and a note whose parent ``Filters.admits`` refuses is
dropped; each other note gives a comment hit with its parent's iid, state, title and ``web_url``, its ``id`` and the
URL ``<parent web_url>#note_<id>``. States are D7's: ``opened`` and ``locked`` print ``open``, ``closed`` and
``merged`` themselves, any other state as GitLab spells it. An answered item that is not an object, or lacks a field a
hit reads, raises ``GitLabAPIError``.

Every record id and key this module sends or reads is its own constant, beside ``_common.py``'s ``FIELD_ID``,
``FIELD_TITLE`` and ``PATH_PROJECT``; it imports no other command module. Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass, replace
from itertools import islice
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, Mapping, Optional, Sequence

from gitlab_api import registry
from gitlab_api.commands._common import FIELD_ID, FIELD_TITLE, PATH_PROJECT, add_command, print_json
from gitlab_api.commands._search_contract import (
    EXIT_USAGE,
    STATE_CLOSED,
    STATE_MERGED,
    STATE_OPEN,
    Filters,
    Hit,
    Kind,
    SearchForge,
    SearchRequest,
    add_search_arguments,
    refuse_usage,
    search_document,
)
from gitlab_api.errors import GitLabAPIError
from gitlab_api.text_file import read_text_file
from gitlab_api.transport import MAX_PER_PAGE

if TYPE_CHECKING:
    from gitlab_api.commands._common import SubParsers
    from gitlab_api.transport import Transport

logger = logging.getLogger(name=__name__)

VERB = "search"
HELP_SEARCH = (
    "search the titles, descriptions and notes of issues and merge requests, open and closed (with --kind commit: the "
    "default branch's commit messages), as one JSON document of hits and the cut: exit 0 a hit printed, 1 an API "
    "error, 2 usage, 10 no hit"
)

# The records the forge composes (D5): rest/analytics.md "Search a project", rest/plan.md "List all project issues",
# rest/ai-coding.md "List project merge requests", rest/create.md "Retrieve a commit".
OP_SEARCH = "analytics#search-a-project"
OP_LIST_ISSUES = "plan#list-all-project-issues"
OP_LIST_MERGE_REQUESTS = "ai-coding#list-project-merge-requests"
OP_RETRIEVE_COMMIT = "create#retrieve-a-commit"
# The `:sha` path parameter of `create#retrieve-a-commit`.
PATH_SHA = "sha"

# The search's values (D5): the scope, the query and the search type, basic; nothing else is sent.
FIELD_SCOPE = "scope"
FIELD_SEARCH = "search"
FIELD_SEARCH_TYPE = "search_type"
SEARCH_TYPE_BASIC = "basic"
SCOPE_ISSUES = "issues"
SCOPE_MERGE_REQUESTS = "merge_requests"
SCOPE_NOTES = "notes"
SCOPE_COMMITS = "commits"
# The parent lists' one value: the iids of the parents, an integer array (`iids[]`).
FIELD_IIDS = "iids"

# The keys of the answered issues, merge requests, notes and commits a hit or a filter reads
# (docs.gitlab.com/api/search; rest/plan.md, rest/ai-coding.md, rest/create.md).
FIELD_IID = "iid"
FIELD_STATE = "state"
FIELD_WEB_URL = "web_url"
FIELD_LABELS = "labels"
FIELD_AUTHOR = "author"
FIELD_USERNAME = "username"
FIELD_CREATED_AT = "created_at"
FIELD_SYSTEM = "system"
FIELD_NOTEABLE_TYPE = "noteable_type"
FIELD_NOTEABLE_IID = "noteable_iid"
FIELD_MESSAGE = "message"

# The item scope of each item kind, and the parent list of each (D5).
ITEM_SCOPES: Dict[Kind, str] = {Kind.ISSUE: SCOPE_ISSUES, Kind.PR: SCOPE_MERGE_REQUESTS}
PARENT_LISTS: Dict[Kind, str] = {Kind.ISSUE: OP_LIST_ISSUES, Kind.PR: OP_LIST_MERGE_REQUESTS}
# A note's `noteable_type` and the kind of the item it comments on; a commit or snippet note has neither (D5).
NOTEABLE_KINDS: Dict[str, Kind] = {"Issue": Kind.ISSUE, "MergeRequest": Kind.PR}
# D7: GitLab's states and their vocabulary names; a merge request's `locked` is a merge in progress, still open.
VOCABULARY_STATES: Dict[str, str] = {
    "opened": STATE_OPEN,
    "closed": STATE_CLOSED,
    "merged": STATE_MERGED,
    "locked": STATE_OPEN,
}
# A note's web address: its parent's `web_url`, this anchor and the note's `id` (D5).
NOTE_ANCHOR = "#note_"


# --- Reading the answers ------------------------------------------------------------------------------------------


def _json_object(*, value: Any, operation_id: str) -> Mapping[str, Any]:
    """``value`` when it is a JSON object; another answer raises ``GitLabAPIError`` naming the record."""
    if not isinstance(value, dict):
        raise GitLabAPIError(f"{operation_id} answered {type(value).__name__}, not a JSON object")
    return value


def _integer(*, item: Mapping[str, Any], name: str, operation_id: str) -> int:
    """The integer ``name`` of ``item``; an item without one raises ``GitLabAPIError`` naming the record and the key."""
    value = item.get(name)
    if not isinstance(value, int) or isinstance(value, bool):
        raise GitLabAPIError(f"{operation_id} answered an item without an integer {name!r}")
    return value


def _text(*, item: Mapping[str, Any], name: str, operation_id: str) -> str:
    """The string ``name`` of ``item``; an item without one raises ``GitLabAPIError`` naming the record and the key."""
    value = item.get(name)
    if not isinstance(value, str):
        raise GitLabAPIError(f"{operation_id} answered an item without a string {name!r}")
    return value


def _vocabulary_state(*, state: str) -> str:
    """D7: GitLab's ``state`` as its vocabulary name; a state outside the table as GitLab spells it."""
    return VOCABULARY_STATES[state] if state in VOCABULARY_STATES else state


def _admitted(*, item: Mapping[str, Any], filters: Filters, operation_id: str) -> bool:
    """D5: whether ``filters`` admit the issue or merge request ``item``, by its label names, its
    ``author.username`` (none when it has none) and its ``created_at``, the label compared exactly. A ``created_at``
    that is not a time while a created end is given raises ``GitLabAPIError`` naming the record."""
    labels = item.get(FIELD_LABELS)
    author = item.get(FIELD_AUTHOR)
    username = author.get(FIELD_USERNAME) if isinstance(author, Mapping) else None
    try:
        return filters.admits(
            labels=[label for label in labels if isinstance(label, str)] if isinstance(labels, list) else [],
            author=username if isinstance(username, str) else None,
            created_at=str(item.get(FIELD_CREATED_AT) or ""),
            fold_labels=False,
        )
    except ValueError as error:
        raise GitLabAPIError(
            f"{operation_id} answered an item whose {FIELD_CREATED_AT!r} is not a time: {error}"
        ) from None


def _item_hit(*, kind: Kind, item: Mapping[str, Any], operation_id: str) -> Hit:
    """The item hit of the issue or merge request ``item`` (D5, D8): its ``iid``, its state by D7, its ``title`` and
    its ``web_url``."""
    return Hit.for_item(
        kind=kind,
        number=_integer(item=item, name=FIELD_IID, operation_id=operation_id),
        state=_vocabulary_state(state=_text(item=item, name=FIELD_STATE, operation_id=operation_id)),
        title=_text(item=item, name=FIELD_TITLE, operation_id=operation_id),
        url=_text(item=item, name=FIELD_WEB_URL, operation_id=operation_id),
    )


# --- D5: the notes ------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _KeptNote:
    """A note of a chunk that D5's drops keep: its ``id``, the kind of item it comments on and that item's iid."""

    comment_id: int
    kind: Kind
    iid: int


def _kept_note(*, note: Mapping[str, Any], kinds: Sequence[Kind]) -> Optional[_KeptNote]:
    """``note`` as a kept note, or ``None`` for a note D5 drops: a system note, a note on neither an issue nor a merge
    request, and a note on a kind not in ``kinds``."""
    if note.get(FIELD_SYSTEM) is True:
        return None
    noteable_type = note.get(FIELD_NOTEABLE_TYPE)
    kind = NOTEABLE_KINDS.get(noteable_type) if isinstance(noteable_type, str) else None
    if kind is None or kind not in kinds:
        return None
    return _KeptNote(
        comment_id=_integer(item=note, name=FIELD_ID, operation_id=OP_SEARCH),
        kind=kind,
        iid=_integer(item=note, name=FIELD_NOTEABLE_IID, operation_id=OP_SEARCH),
    )


def _parents(*, transport: Transport, project: str, kind: Kind, iids: Sequence[int]) -> Dict[int, Mapping[str, Any]]:
    """The parents of ``kind`` whose iids are ``iids``, by iid: every page of the kind's list record with ``iids`` set
    and every other value its default (D5)."""
    operation_id = PARENT_LISTS[kind]
    values = {PATH_PROJECT: project, FIELD_IIDS: list(iids)}
    parents: Dict[int, Mapping[str, Any]] = {}
    for answered in registry.pages(transport=transport, operation_id=operation_id, values=values):
        parent = _json_object(value=answered, operation_id=operation_id)
        parents[_integer(item=parent, name=FIELD_IID, operation_id=operation_id)] = parent
    return parents


def _comment_hit(*, note: _KeptNote, parent: Mapping[str, Any]) -> Hit:
    """The comment hit of ``note`` on ``parent`` (D5): the parent's item hit, the note's ``id`` and
    ``<parent web_url>#note_<id>``."""
    item = _item_hit(kind=note.kind, item=parent, operation_id=PARENT_LISTS[note.kind])
    return Hit.for_comment(
        item=item, comment_id=note.comment_id, comment_url=f"{item.url}{NOTE_ANCHOR}{note.comment_id}"
    )


def gitlab_note_chunk_hits(
    *, transport: Transport, project: str, notes: Sequence[Any], kinds: Sequence[Kind], filters: Filters
) -> List[Hit]:
    """The comment hits of one chunk of answered ``notes``, in note order (D5): the notes D5's drops keep for
    ``kinds``; their parents read with one list per kind holding a kept note, issues first, ``iids`` the distinct iids
    in note order; a note whose parent no list answers dropped with a warning, one whose parent ``filters`` refuse
    dropped; each other note's comment hit."""
    kept: List[_KeptNote] = []
    iids: Dict[Kind, List[int]] = {kind: [] for kind in kinds}
    for answered in notes:
        note = _kept_note(note=_json_object(value=answered, operation_id=OP_SEARCH), kinds=kinds)
        if note is None:
            continue
        kept.append(note)
        if note.iid not in iids[note.kind]:
            iids[note.kind].append(note.iid)
    parents = {
        kind: _parents(transport=transport, project=project, kind=kind, iids=listed)
        for kind, listed in iids.items()
        if listed
    }
    hits: List[Hit] = []
    for note in kept:
        parent = parents[note.kind].get(note.iid)
        if parent is None:
            logger.warning(
                "the note %d on the %s %d prints no hit: %s did not answer the %s",
                note.comment_id,
                note.kind.value,
                note.iid,
                PARENT_LISTS[note.kind],
                note.kind.value,
            )
            continue
        if _admitted(item=parent, filters=filters, operation_id=PARENT_LISTS[note.kind]):
            hits.append(_comment_hit(note=note, parent=parent))
    return hits


# --- D2 and D5: GitLab's SearchForge ------------------------------------------------------------------------------


class GitLabSearchForge(SearchForge):
    """GitLab's ``SearchForge`` (D2): the searches of the configured ``project`` through ``transport``, by D5."""

    def __init__(self, *, transport: Transport, project: str) -> None:
        self._transport = transport
        self._project = project

    def _search(self, *, scope: str, query: str) -> Iterator[Any]:
        """The answered items of ``scope`` for ``query``, every page lazily: the project, ``scope``, ``search`` and
        ``search_type`` ``basic``, in that order (D5)."""
        values = {
            PATH_PROJECT: self._project,
            FIELD_SCOPE: scope,
            FIELD_SEARCH: query,
            FIELD_SEARCH_TYPE: SEARCH_TYPE_BASIC,
        }
        return registry.pages(transport=self._transport, operation_id=OP_SEARCH, values=values)

    def _item_hits(self, *, request: SearchRequest, kind: Kind) -> Iterator[List[Hit]]:
        """The item scope of ``kind``: one list per answered item, its item hit when ``request``'s filters admit it."""
        for answered in self._search(scope=ITEM_SCOPES[kind], query=request.query):
            item = _json_object(value=answered, operation_id=OP_SEARCH)
            admitted = _admitted(item=item, filters=request.filters, operation_id=OP_SEARCH)
            yield [_item_hit(kind=kind, item=item, operation_id=OP_SEARCH)] if admitted else []

    def _note_hits(self, *, request: SearchRequest) -> Iterator[List[Hit]]:
        """The notes scope: one list per chunk of ``MAX_PER_PAGE`` answered notes, ``gitlab_note_chunk_hits``'s."""
        notes = self._search(scope=SCOPE_NOTES, query=request.query)
        while True:
            chunk = list(islice(notes, MAX_PER_PAGE))  # positional: islice takes its iterable and stop positional-only
            if not chunk:
                return
            yield gitlab_note_chunk_hits(
                transport=self._transport,
                project=self._project,
                notes=chunk,
                kinds=request.kinds(),
                filters=request.filters,
            )

    def _commit_hits(self, *, request: SearchRequest) -> Iterator[List[Hit]]:
        """The commits scope: one list per answered commit, its commit hit, its URL left for ``complete``."""
        for answered in self._search(scope=SCOPE_COMMITS, query=request.query):
            commit = _json_object(value=answered, operation_id=OP_SEARCH)
            sha = _text(item=commit, name=FIELD_ID, operation_id=OP_SEARCH)
            message = _text(item=commit, name=FIELD_MESSAGE, operation_id=OP_SEARCH)
            yield [Hit.for_commit(sha=sha, message=message, url=None)]

    def searches(self, *, request: SearchRequest) -> List[Iterator[List[Hit]]]:
        """D5's scopes for ``request``, in merge order: ``commits`` alone for ``--kind commit``, else each searched
        kind's item scope, then ``notes``. Nothing is sent until a search's first page is asked for."""
        if request.kind is Kind.COMMIT:
            return [self._commit_hits(request=request)]
        item_searches = [self._item_hits(request=request, kind=kind) for kind in request.kinds()]
        return [*item_searches, self._note_hits(request=request)]

    def _completed(self, *, hit: Hit) -> Hit:
        """``hit``, a commit hit with the ``web_url`` ``create#retrieve-a-commit`` answers for its SHA (D5)."""
        if hit.kind != Kind.COMMIT.value or hit.sha is None:
            return hit
        values = {PATH_PROJECT: self._project, PATH_SHA: hit.sha}
        value = registry.call(transport=self._transport, operation_id=OP_RETRIEVE_COMMIT, values=values)
        commit = _json_object(value=value, operation_id=OP_RETRIEVE_COMMIT)
        url = _text(item=commit, name=FIELD_WEB_URL, operation_id=OP_RETRIEVE_COMMIT)
        return replace(hit, url=url)  # positional: replace takes its object positional-only

    def complete(self, *, hits: Sequence[Hit]) -> List[Hit]:
        """The printed ``hits``, in order, each commit hit with its web URL, one read per printed commit hit (D5)."""
        return [self._completed(hit=hit) for hit in hits]

    def forge_cuts(self) -> List[str]:
        """None: GitLab's basic search documents no result cap and no partial answer (D5)."""
        return []


# --- The handler and the verb (D1, D2) ------------------------------------------------------------------------------


def search_issues(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> int:
    """``issue search``: refuse, before any request (logged, exit 2), no source of the search text and both ``QUERY``
    and ``--query-file`` (``SearchRequest.from_args``, issue #187 design D7) and a filter with ``--kind commit``, else
    print D8's document of ``GitLabSearchForge``'s hits and cut and return the driver's exit code, 0 with a hit and 10
    with none (D2, D6)."""
    try:
        request = SearchRequest.from_args(args=args)
        refuse_usage(request=request)
    except ValueError as refusal:
        logger.error("%s", refusal)
        return EXIT_USAGE
    forge = GitLabSearchForge(transport=transport, project=project)
    document, exit_code = search_document(forge=forge, request=request)
    print_json(value=document)
    return exit_code


def add_search_verb(*, group: SubParsers) -> None:
    """Add ``search`` to the ``issue`` group's subcommands ``group``, served by ``search_issues``, with the contract's
    arguments (D1, D3), ``--query-file`` read by this package's ``text_file.read_text_file`` (issue #187 design D7)."""
    parser = add_command(subparsers=group, name=VERB, handler=search_issues, help_text=HELP_SEARCH)
    add_search_arguments(parser=parser, read_text=read_text_file)
