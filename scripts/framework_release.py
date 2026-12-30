#!/usr/bin/env python
"""Draft the notes of a framework release tag, and check a pushed release tag and publish its GitHub release (#173).

WHY THIS EXISTS
    A release is an annotated tag vYYYY.MM.DD[.N] that the operator pushes. Its message is the release's notes, in
    the fixed shape below, and the GitHub release carries the same text. `.github/workflows/release.yml` runs
    `publish` for a pushed or dispatched tag; the operator runs `notes` to draft the message (docs/releasing.md).

THE NOTES (design D1)
    Release <tag>[: <the operator's summary>]

    Changes since <previous>:
    - <one item per change>

    Operator action needed:
    - <what a project's operator must do, or none>

    Contract: <changed|unchanged> since <previous>

    <previous> is the greatest release tag below the tag among the tags origin lists, else `no release tag`. The
    changes line, the operator line and the contract line stand once each and in that order; the changes and the
    operator line are each followed directly by a list item (a line starting with `- `); the contract line is the one
    framework_update_issue.contract_line computes from git. Every other line is free.

USAGE (git runs in the repository holding this script, against its origin)
    python scripts/framework_release.py notes --tag=<T> [--commit=<C>]
        the draft for the tag T at the commit C (default HEAD): its UTF-8 bytes, LF line ends, on standard output;
        nothing is created or pushed
    python scripts/framework_release.py publish --tag=<T> [--trunk=main] [--token-stdin]
        checks the existing tag T and publishes its release; prints "published <T>: <html_url>". With --token-stdin
        the first line of standard input is the token, written to credentials/github-pat.txt for this run alone

THE CHECKS OF publish (design D6), in order; every step before the last only reads
    1. the name is a release tag; 2. origin lists the tag, and as an annotated tag; 3. one forced fetch of the tag,
    its previous release tag and the trunk; 4. the fetched tag is the listed one; 5. the notes have their shape;
    6. the tagged commit is the trunk's tip or an ancestor of it; 7. a push run of ci.yml on the trunk for the tagged
    commit concluded success; 8. no release of the tag exists, draft or published; 9. origin still lists the tag as
    step 2 read it; 10. the one create call, `call repos/create-release`, the notes as its body.

EXIT STATUS
    0  done
    1  refused or failed: every reason on standard error, one per line; this run published nothing
    2  usage (argparse's own exit)

IMPORTS: src/payload/scripts/ goes first on sys.path, so framework_update_check and framework_update_issue are the
product copies, which hold design D3 before any promotion, never the installed copies beside this tool. They are
imported with importlib.import_module: a type checker given this file searches its directory, scripts/, first and
would read the installed copies' names, so their names are typed through the Protocols below instead. The forge
calls go through the product wrapper src/payload/scripts/github_wrapper.py (design D7). Standard library only,
Python 3.9+.

A repository tool, like scripts/api_reference/: it is never listed under `files`.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import json
import logging
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Protocol, Sequence, Tuple

# Design D4: the product scripts first on sys.path, whatever the interpreter put there before them; then the two
# product modules, which import their own siblings from the same directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "payload" / "scripts"))
framework_update_check = importlib.import_module(name="framework_update_check")
framework_update_issue = importlib.import_module(name="framework_update_issue")

LOGGER_NAME = "framework_release"
PROGRAM = "framework_release.py"
logger = logging.getLogger(name=LOGGER_NAME)

#: Design D4: the repository holding this tool, the root of the command line's git and wrapper runs.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
PRODUCT_SCRIPTS_DIRECTORY = REPOSITORY_ROOT / "src" / "payload" / "scripts"
PRODUCT_WRAPPER = PRODUCT_SCRIPTS_DIRECTORY / framework_update_issue.GITHUB_WRAPPER

# --- Exit statuses (design D4) ----------------------------------------------------------------------------------------
EXIT_DONE = 0
EXIT_ERROR = 1
EXIT_USAGE = 2  # argparse's own exit

# --- The command line (design D4, D8) ---------------------------------------------------------------------------------
CMD_NOTES = "notes"
CMD_PUBLISH = "publish"
OPTION_TAG = "--tag"
OPTION_COMMIT = "--commit"
OPTION_TRUNK = "--trunk"
OPTION_STDIN_CREDENTIAL = "--token-stdin"
ARGUMENT_COMMAND = "command"
COMMAND_METAVAR = "COMMAND"
DEFAULT_COMMIT = "HEAD"
DEFAULT_TRUNK = "main"
LINE_PUBLISHED = "published {tag}: {url}"

# --- Text -------------------------------------------------------------------------------------------------------------
TEXT_ENCODING = framework_update_issue.TEXT_ENCODING
DECODE_ERRORS = framework_update_issue.DECODE_ERRORS
LINE_END = framework_update_issue.LINE_END
NUL = framework_update_issue.NUL
PROBLEM_JOINER = "; "

# --- The notes (design D1) --------------------------------------------------------------------------------------------
TITLE_LINE = "Release {tag}"
CHANGES_PREFIX = "Changes since "
CHANGES_LINE = "Changes since {previous}:"
OPERATOR_LINE = "Operator action needed:"
LIST_ITEM_PREFIX = "- "
NO_ITEM = "- none"
CONTRACT_PREFIX = framework_update_issue.CONTRACT_PREFIX
NO_RELEASE_TAG = framework_update_check.NO_RELEASE_TAG
#: A part recognised by its whole line, or by the start of its line.
DESCRIBED_WHOLE = "is `{marker}`"
DESCRIBED_PREFIX = "starts with `{marker}`"
PROBLEM_NONE = "no line {described}: the notes need exactly one, `{expected}`"
PROBLEM_MANY = "{count} lines {described}: the notes need exactly one, `{expected}`"
PROBLEM_WRONG = "the line `{found}` is not `{expected}`"
PROBLEM_NO_ITEM = "the line after `{found}` is no list item, a line starting with `{prefix}`"
PROBLEM_ORDER = "the parts stand out of order: `{changes}`, `{operator}` and `{contract}` must stand in that order"
NOTES_REFUSED = "the notes break their fixed shape: {problems}"

# --- The draft (design D5) --------------------------------------------------------------------------------------------
#: A first-parent merge GitHub writes for a pull request; its body's first line is the pull request's title.
MERGE_SUBJECT_RE = re.compile(pattern=r"Merge pull request #(?P<number>[0-9]+) from \S+")
MERGE_NUMBER_GROUP = "number"
MERGE_ITEM = "- {title} (#{number})"
CHANGE_ITEM = "- {subject}"
LOG = "log"
FIRST_PARENT = "--first-parent"
REVERSE = "--reverse"
#: Each commit as NUL, its subject, NUL and its body (`%x00` is NUL in a pretty format).
LOG_FORMAT = "--format=%x00%s%x00%b"
LOG_RANGE = "{start}..{end}"
STEP_LOG = "git log of {range}"

# --- Git (design D5, D6) ----------------------------------------------------------------------------------------------
REMOTE = "origin"
LS_REMOTE = framework_update_issue.LS_REMOTE
TAGS_OPTION = "--tags"
FETCH = framework_update_issue.FETCH
NO_TAGS = framework_update_issue.NO_TAGS
NO_AUTO_GC = framework_update_issue.NO_AUTO_GC
TAGS_PREFIX = framework_update_issue.TAGS_PREFIX
#: `git ls-remote` lists an annotated tag twice: its tag object, and the commit it peels to under this suffix.
PEELED_SUFFIX = "^{}"
LISTING_SEPARATOR = "\t"
FORCED_REFSPEC = "+{source}:{destination}"
TRUNK_HEAD_REF = "refs/heads/{trunk}"
TRUNK_REMOTE_REF = "refs/remotes/origin/{trunk}"
REV_PARSE = framework_update_issue.REV_PARSE
VERIFY = framework_update_issue.VERIFY
COMMIT_PEEL = framework_update_issue.COMMIT_PEEL
FOR_EACH_REF = framework_update_issue.FOR_EACH_REF
NOTES_FORMAT = framework_update_issue.NOTES_FORMAT
MERGE_BASE = framework_update_issue.MERGE_BASE
IS_ANCESTOR = framework_update_issue.IS_ANCESTOR
ANCESTOR_YES = framework_update_issue.ANCESTOR_YES
ANCESTOR_NO = framework_update_issue.ANCESTOR_NO
OBJECT_NAME_RE = framework_update_issue.OBJECT_NAME_RE
STEP_LISTING = "git ls-remote --tags origin"
STEP_FETCH = "git fetch of {refspecs} from origin"
STEP_REV_PARSE = "git rev-parse of {ref}"
STEP_MESSAGE = "git for-each-ref of {ref}"
STEP_ANCESTRY = framework_update_issue.STEP_ANCESTRY
NOTHING_LISTED = "nothing"

# --- The forge (design D6, D7) ----------------------------------------------------------------------------------------
VERB_CALL = framework_update_issue.VERB_CALL
OPERATION_LIST_RUNS = "actions/list-workflow-runs"
OPERATION_LIST_RELEASES = "repos/list-releases"
OPERATION_CREATE_RELEASE = "repos/create-release"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD = "-f"
OPTION_FIELD = "-F"
OPTION_RAW_FIELD_FILE = "--raw-field-file"
ASSIGNMENT = "{name}={value}"
PARAM_WORKFLOW_ID = "workflow_id"
PARAM_HEAD_SHA = "head_sha"
PARAM_EVENT = "event"
PARAM_BRANCH = "branch"
TRUNK_WORKFLOW = "ci.yml"
EVENT_PUSH = "push"
JSON_FALSE = "false"
FIELD_TAG_NAME = "tag_name"
FIELD_NAME = "name"
FIELD_BODY = "body"
FIELD_DRAFT = "draft"
FIELD_ID = "id"
FIELD_STATUS = "status"
FIELD_CONCLUSION = "conclusion"
FIELD_HTML_URL = "html_url"
CONCLUSION_SUCCESS = "success"
WRAPPER_SUCCESS = 0
BODY_DIRECTORY_PREFIX = "framework-release-body-"
BODY_FILENAME = "notes.md"
RUN_PROBLEM = "run {run_id}: status {status}, conclusion {conclusion}"
NO_RUN_LISTED = "no push run of {workflow} on {trunk} is listed for {commit}"
TRUNK_CI_REFUSED = "the trunk CI of {commit} has no successful push run of {workflow} on {trunk}: {problems}"
RELEASE_EXISTS = "release {release_id} of {tag} exists already (draft: {draft})"

# --- The token file (design D8) ---------------------------------------------------------------------------------------
#: The product wrapper's only credential source, relative to the root it runs from (`github_wrapper.CREDENTIALS_FILE`).
CREDENTIAL_FILE = Path("credentials") / "github-pat.txt"
#: Owner-only: no permission bit of the group or of others.
CREDENTIAL_FILE_MODE = 0o600


# --- Errors (design D4) -----------------------------------------------------------------------------------------------


class ReleaseError(Exception):
    """A failed or refused step of the release tool: the message names it, never a credential. ``details`` holds one
    line per problem (the message itself when there is none), which ``main`` logs one per line."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


class ReleaseRefusedError(ReleaseError):
    """A check refused the tag: nothing is published."""


class RefusedTagNameError(ReleaseRefusedError):
    """AC-1.2: the tag's name is no release tag."""


class RefusedTagMissingError(ReleaseRefusedError):
    """Design D6 step 2: origin lists no such tag."""


class RefusedNotesError(ReleaseRefusedError):
    """AC-3.1 to AC-3.6: the tag is no annotated tag, or its notes break their fixed shape."""


class RefusedNotOnTrunkError(ReleaseRefusedError):
    """AC-1.3: the tagged commit is neither the trunk's tip nor an ancestor of it."""


class RefusedTrunkCiError(ReleaseRefusedError):
    """AC-1.4: no push run of ci.yml on the trunk for the tagged commit concluded success."""


class RefusedReleaseExistsError(ReleaseRefusedError):
    """AC-2.2: a release of the tag exists, draft or published."""


class RefusedTagMovedError(ReleaseRefusedError):
    """AC-2.3: origin's tag names another tag object or another commit than the checks read."""


class ReleaseStepError(ReleaseError):
    """A forge call exited non-zero or printed what its operation cannot read, `merge-base --is-ancestor` exited
    neither 0 nor 1, or the token was empty or its file (or the release body's) could not be created."""


# --- The runners (design D4) ------------------------------------------------------------------------------------------


class Reported(Protocol):
    """A failure `main` reports: `ReleaseError`, and `framework_update_issue.UpdateIssueError` and
    `framework_update_check.UpdateCheckError`, which have the same two members."""

    @property
    def message(self) -> str: ...

    @property
    def details(self) -> Sequence[str]: ...


class GitOutcome(Protocol):
    """What one git command answered (`framework_update_issue.GitResult`)."""

    @property
    def returncode(self) -> int: ...

    @property
    def errors(self) -> str: ...


class Git(Protocol):
    """`framework_update_issue.GitRunner` as this tool uses it: `run` answers the exit status, `check` the standard
    output of a command that must exit 0, else raises `GitStepError` naming `step`."""

    def run(self, *, arguments: Sequence[str], step: str) -> GitOutcome: ...

    def check(self, *, arguments: Sequence[str], step: str) -> bytes: ...


class ForgeAnswer(Protocol):
    """What one wrapper run answered."""

    @property
    def returncode(self) -> int: ...

    @property
    def stdout(self) -> str: ...

    @property
    def stderr(self) -> str: ...


class ForgeRunner(Protocol):
    """Design D4: any object that runs the product wrapper with ``arguments`` (`framework_update_issue.WrapperRunner`
    on the command line, the forge suite's runner in the end-to-end check)."""

    def run(self, *, arguments: Sequence[str]) -> ForgeAnswer: ...


def _assignment(*, name: str, value: str) -> str:
    return ASSIGNMENT.format(name=name, value=value)


def _shown(*, value: object) -> str:
    """A JSON value of a forge answer as a refusal names it: a string as itself, anything else as JSON."""
    return value if isinstance(value, str) else json.dumps(obj=value)


def _forge_document(*, forge: ForgeRunner, arguments: Sequence[str]) -> object:
    """The JSON the wrapper printed for `arguments`; an exit other than 0, or output that is no JSON, raises
    `ReleaseStepError` naming the call."""
    called = " ".join(arguments[:2])
    answer = forge.run(arguments=arguments)
    if answer.returncode != WRAPPER_SUCCESS:
        said = " ".join((answer.stderr or "").split())
        raise ReleaseStepError(message=f"{called} exited {answer.returncode}: {said}")
    try:
        return json.loads(s=answer.stdout)
    except ValueError:
        pass
    raise ReleaseStepError(message=f"{called} printed no JSON")


def _json_objects(*, document: object, operation: str) -> List[Dict[str, object]]:
    """The objects of a list operation's answer: `call` prints every item of every page as one JSON array (design D7;
    DL-025). Anything else raises `ReleaseStepError`."""
    if not isinstance(document, list) or not all(isinstance(entry, dict) for entry in document):
        raise ReleaseStepError(message=f"{VERB_CALL} {operation} printed no JSON array of objects")
    return [dict(entry) for entry in document]


# --- The tag's name and the notes (design D1, D4) ---------------------------------------------------------------------


def check_tag_name(*, tag: str) -> None:
    """AC-1.2: `RefusedTagNameError` when `framework_update_check.release_tag_key` refuses `tag`."""
    if framework_update_check.release_tag_key(tag=tag) is None:
        raise RefusedTagNameError(
            message=f"{tag!r} is no release tag: vYYYY.MM.DD or vYYYY.MM.DD.N, the date a calendar date"
        )


@dataclass(frozen=True)
class NotesPart:
    """One marker line of design D1: `marker` is its whole line when `whole`, else the start of its line; `expected`
    is the line it must be; `listed` when a list item must follow it directly."""

    marker: str
    whole: bool
    expected: str
    listed: bool

    def matches(self, *, line: str) -> bool:
        return line == self.marker if self.whole else line.startswith(self.marker)

    @property
    def described(self) -> str:
        return (DESCRIBED_WHOLE if self.whole else DESCRIBED_PREFIX).format(marker=self.marker)


def notes_parts(*, previous: Optional[str], contract: str) -> Tuple[NotesPart, ...]:
    """Design D1's three parts, in their order: the changes line, the operator line, the contract line."""
    shown = NO_RELEASE_TAG if previous is None else previous
    return (
        NotesPart(marker=CHANGES_PREFIX, whole=False, expected=CHANGES_LINE.format(previous=shown), listed=True),
        NotesPart(marker=OPERATOR_LINE, whole=True, expected=OPERATOR_LINE, listed=True),
        NotesPart(marker=CONTRACT_PREFIX, whole=False, expected=contract, listed=False),
    )


def _list_item_follows(*, lines: Sequence[str], index: int) -> bool:
    return index + 1 < len(lines) and lines[index + 1].startswith(LIST_ITEM_PREFIX)


def _part_problems(*, lines: Sequence[str], part: NotesPart) -> Tuple[Optional[int], List[str]]:
    """Design D1 rules 1 to 3 and 5 for one part: the index of its one line (None unless it stands exactly once) and
    each rule it breaks, each problem naming the part."""
    found = [index for index, line in enumerate(lines) if part.matches(line=line)]
    if not found:
        return None, [PROBLEM_NONE.format(described=part.described, expected=part.expected)]
    if len(found) > 1:
        return None, [PROBLEM_MANY.format(count=len(found), described=part.described, expected=part.expected)]
    index = found[0]
    problems: List[str] = []
    if lines[index] != part.expected:
        problems.append(PROBLEM_WRONG.format(found=lines[index], expected=part.expected))
    if part.listed and not _list_item_follows(lines=lines, index=index):
        problems.append(PROBLEM_NO_ITEM.format(found=lines[index], prefix=LIST_ITEM_PREFIX))
    return index, problems


def check_notes(*, message: str, previous: Optional[str], contract: str) -> None:
    """Design D1 (AC-3.2 to AC-3.6): every rule `message` breaks, read by `str.splitlines`, collected and raised in
    one `RefusedNotesError`, each problem in `details` and in its message. `previous` is the previous release tag
    (None: there is none) and `contract` the contract line git computes (design D2). Rule 4, the order, is judged
    when each of the three parts stands exactly once."""
    lines = message.splitlines()
    parts = notes_parts(previous=previous, contract=contract)
    problems: List[str] = []
    indices: List[int] = []
    for part in parts:
        index, found = _part_problems(lines=lines, part=part)
        problems.extend(found)
        if index is not None:
            indices.append(index)
    if len(indices) == len(parts) and indices != sorted(indices):
        changes, operator, contract_part = parts
        problems.append(
            PROBLEM_ORDER.format(changes=changes.expected, operator=operator.expected, contract=contract_part.marker)
        )
    if problems:
        raise RefusedNotesError(message=NOTES_REFUSED.format(problems=PROBLEM_JOINER.join(problems)), details=problems)


# --- Git (design D5, D6) ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class TagListing:
    """One `git ls-remote --tags origin`: its output, and the object each listed ref names."""

    output: bytes
    objects: Dict[str, str]

    @property
    def release_tags(self) -> List[str]:
        """The listing's release tags (`framework_update_check.release_tags`, which leaves the peeled lines out)."""
        return framework_update_check.release_tags(listing=self.output)


@dataclass(frozen=True)
class ListedTag:
    """An annotated tag as the listing names it: its tag object, and the commit it peels to."""

    tag_object: str
    commit: str


def _tag_ref(*, tag: str) -> str:
    return f"{TAGS_PREFIX}{tag}"


def _forced(*, ref: str, destination: Optional[str] = None) -> str:
    return FORCED_REFSPEC.format(source=ref, destination=ref if destination is None else destination)


def read_listing(*, git: Git, git_options: Sequence[str]) -> TagListing:
    """`git <options> ls-remote --tags origin`: its output and the object of each ref it lists."""
    output = git.check(arguments=[*git_options, LS_REMOTE, TAGS_OPTION, REMOTE], step=STEP_LISTING)
    objects: Dict[str, str] = {}
    for line in output.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines():
        name, separator, ref = line.partition(LISTING_SEPARATOR)
        if separator:
            objects[ref.strip()] = name.strip()
    return TagListing(output=output, objects=objects)


def listed_tag(*, listing: TagListing, tag: str) -> ListedTag:
    """Design D6 step 2: the tag's object and its commit. No such ref raises `RefusedTagMissingError`; no peeled line,
    a lightweight tag, raises `RefusedNotesError` (AC-3.1)."""
    ref = _tag_ref(tag=tag)
    tag_object = listing.objects.get(ref)
    if tag_object is None:
        raise RefusedTagMissingError(message=f"origin lists no {ref}")
    commit = listing.objects.get(f"{ref}{PEELED_SUFFIX}")
    if commit is None:
        raise RefusedNotesError(message=f"{tag} is not an annotated tag: the notes are an annotated tag's message")
    return ListedTag(tag_object=tag_object, commit=commit)


def fetch(*, git: Git, git_options: Sequence[str], refspecs: Sequence[str]) -> None:
    """`git <options> fetch --no-tags --no-auto-gc origin <refspecs>`."""
    git.check(
        arguments=[*git_options, FETCH, NO_TAGS, NO_AUTO_GC, REMOTE, *refspecs],
        step=STEP_FETCH.format(refspecs=" ".join(refspecs)),
    )


def object_name(*, git: Git, ref: str) -> str:
    """`git rev-parse --verify <ref>`: the full object name it prints; anything else raises `GitStepError`."""
    step = STEP_REV_PARSE.format(ref=ref)
    name = git.check(arguments=[REV_PARSE, VERIFY, ref], step=step).decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    if OBJECT_NAME_RE.fullmatch(string=name.strip()) is None:
        raise framework_update_issue.GitStepError(message=f"{step} printed no object name")
    return name.strip()


def tag_message(*, git: Git, tag: str) -> str:
    """Design D6 step 5: the tag's message, `git for-each-ref NOTES_FORMAT refs/tags/<tag>` read by
    `framework_update_issue._notes_of` (outer whitespace at its end removed)."""
    ref = _tag_ref(tag=tag)
    step = STEP_MESSAGE.format(ref=ref)
    notes = framework_update_issue._notes_of(output=git.check(arguments=[FOR_EACH_REF, NOTES_FORMAT, ref], step=step))
    if tag not in notes:
        raise framework_update_issue.GitStepError(message=f"{step} printed no message")
    return notes[tag]


def _change_item(*, subject: str, body: str) -> str:
    """Design D5 step 4: a GitHub merge of a pull request as its title, the first non-blank line of its body, and its
    number; any other commit, and a merge whose body is blank, as its subject."""
    match = MERGE_SUBJECT_RE.fullmatch(string=subject)
    title = next((line.strip() for line in body.splitlines() if line.strip()), "")
    if match is None or not title:
        return CHANGE_ITEM.format(subject=subject)
    return MERGE_ITEM.format(title=title, number=match.group(MERGE_NUMBER_GROUP))


def change_items(*, git: Git, previous: Optional[str], commit: str) -> List[str]:
    """Design D5 step 4: one list item per first-parent commit since `previous` up to `commit`, oldest first;
    `NO_ITEM` alone when there is none."""
    revisions = commit if previous is None else LOG_RANGE.format(start=_tag_ref(tag=previous), end=commit)
    output = git.check(
        arguments=[LOG, FIRST_PARENT, REVERSE, LOG_FORMAT, revisions], step=STEP_LOG.format(range=revisions)
    )
    parts = output.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=NUL)[1:]
    items = [_change_item(subject=subject, body=body) for subject, body in zip(parts[0::2], parts[1::2])]
    return items or [NO_ITEM]


# --- notes (design D5) ------------------------------------------------------------------------------------------------


def draft_notes(*, root: Path, tag: str, commit: str, git_options: Sequence[str]) -> str:
    """Design D5: the draft of the notes for `tag` at `commit` in the clone `root`; `git_options` stand before every
    git command that reaches origin. It creates and pushes nothing; tagged unedited on `commit`, it passes
    `check_notes`."""
    check_tag_name(tag=tag)
    git = framework_update_issue.GitRunner(root=root)
    listing = read_listing(git=git, git_options=git_options)
    previous = framework_update_issue.previous_release_tag(names=listing.release_tags, tag=tag)
    if previous is not None:
        fetch(git=git, git_options=git_options, refspecs=[_forced(ref=_tag_ref(tag=previous))])
    items = change_items(git=git, previous=previous, commit=commit)
    contract = framework_update_issue.contract_line(git=git, location=(), ref=commit, previous=previous)
    lines = [
        TITLE_LINE.format(tag=tag),
        "",
        CHANGES_LINE.format(previous=NO_RELEASE_TAG if previous is None else previous),
        *items,
        "",
        OPERATOR_LINE,
        NO_ITEM,
        "",
        contract,
    ]
    return LINE_END.join(lines) + LINE_END


# --- publish (design D6) ----------------------------------------------------------------------------------------------


def _publish_refspecs(*, tag: str, previous: Optional[str], trunk: str) -> List[str]:
    """Design D6 step 3: the tag, the previous release tag when there is one, and the trunk, each forced."""
    refspecs = [_forced(ref=_tag_ref(tag=tag))]
    if previous is not None:
        refspecs.append(_forced(ref=_tag_ref(tag=previous)))
    refspecs.append(_forced(ref=TRUNK_HEAD_REF.format(trunk=trunk), destination=TRUNK_REMOTE_REF.format(trunk=trunk)))
    return refspecs


def _moved(*, tag: str, listed: ListedTag, tag_object: Optional[str], commit: Optional[str], where: str) -> None:
    """AC-2.3: `RefusedTagMovedError` unless `tag_object` and `commit` are those the listing of step 2 read."""
    if tag_object == listed.tag_object and commit == listed.commit:
        return
    raise RefusedTagMovedError(
        message=(
            f"{_tag_ref(tag=tag)} moved while the checks ran: origin listed the tag object {listed.tag_object} "
            f"(commit {listed.commit}); {where} {tag_object or NOTHING_LISTED} (commit {commit or NOTHING_LISTED})"
        )
    )


def check_fetched(*, git: Git, tag: str, listed: ListedTag) -> None:
    """Design D6 step 4: the fetched tag is the tag object and the commit the listing named."""
    ref = _tag_ref(tag=tag)
    _moved(
        tag=tag,
        listed=listed,
        tag_object=object_name(git=git, ref=ref),
        commit=object_name(git=git, ref=COMMIT_PEEL.format(ref=ref)),
        where="the fetch gave",
    )


def check_on_trunk(*, git: Git, commit: str, trunk: str) -> None:
    """Design D6 step 6 (AC-1.3): `git merge-base --is-ancestor <commit> refs/remotes/origin/<trunk>`."""
    result = git.run(
        arguments=[MERGE_BASE, IS_ANCESTOR, commit, TRUNK_REMOTE_REF.format(trunk=trunk)], step=STEP_ANCESTRY
    )
    if result.returncode == ANCESTOR_YES:
        return
    if result.returncode == ANCESTOR_NO:
        raise RefusedNotOnTrunkError(
            message=f"the tagged commit {commit} is neither the tip of {trunk} nor an ancestor of it"
        )
    raise ReleaseStepError(message=f"{STEP_ANCESTRY} exited {result.returncode}: {result.errors}")


def trunk_ci_arguments(*, commit: str, trunk: str) -> List[str]:
    """Design D6 step 7: the push runs of ci.yml on `trunk` for `commit`."""
    return [
        VERB_CALL,
        OPERATION_LIST_RUNS,
        OPTION_PATH,
        _assignment(name=PARAM_WORKFLOW_ID, value=TRUNK_WORKFLOW),
        OPTION_QUERY,
        _assignment(name=PARAM_HEAD_SHA, value=commit),
        OPTION_QUERY,
        _assignment(name=PARAM_EVENT, value=EVENT_PUSH),
        OPTION_QUERY,
        _assignment(name=PARAM_BRANCH, value=trunk),
    ]


def check_trunk_ci(*, forge: ForgeRunner, commit: str, trunk: str) -> None:
    """Design D6 step 7 (AC-1.4): a listed run whose `conclusion` is `success` passes; else `RefusedTrunkCiError`
    naming each listed run's `id`, `status` and `conclusion`, or that none is listed."""
    document = _forge_document(forge=forge, arguments=trunk_ci_arguments(commit=commit, trunk=trunk))
    runs = _json_objects(document=document, operation=OPERATION_LIST_RUNS)
    if any(run.get(FIELD_CONCLUSION) == CONCLUSION_SUCCESS for run in runs):
        return
    problems = [
        RUN_PROBLEM.format(
            run_id=_shown(value=run.get(FIELD_ID)),
            status=_shown(value=run.get(FIELD_STATUS)),
            conclusion=_shown(value=run.get(FIELD_CONCLUSION)),
        )
        for run in runs
    ] or [NO_RUN_LISTED.format(workflow=TRUNK_WORKFLOW, trunk=trunk, commit=commit)]
    raise RefusedTrunkCiError(
        message=TRUNK_CI_REFUSED.format(
            commit=commit, workflow=TRUNK_WORKFLOW, trunk=trunk, problems=PROBLEM_JOINER.join(problems)
        ),
        details=problems,
    )


def check_no_release(*, forge: ForgeRunner, tag: str) -> None:
    """Design D6 step 8 (AC-2.2): `RefusedReleaseExistsError` naming the `id` and `draft` of each release whose
    `tag_name` is `tag`; drafts are listed to a token with push access."""
    document = _forge_document(forge=forge, arguments=[VERB_CALL, OPERATION_LIST_RELEASES])
    existing = [
        release
        for release in _json_objects(document=document, operation=OPERATION_LIST_RELEASES)
        if release.get(FIELD_TAG_NAME) == tag
    ]
    if not existing:
        return
    problems = [
        RELEASE_EXISTS.format(
            release_id=_shown(value=release.get(FIELD_ID)), tag=tag, draft=_shown(value=release.get(FIELD_DRAFT))
        )
        for release in existing
    ]
    raise RefusedReleaseExistsError(message=PROBLEM_JOINER.join(problems), details=problems)


def check_unmoved(*, git: Git, git_options: Sequence[str], tag: str, listed: ListedTag) -> None:
    """Design D6 step 9 (AC-2.3): the listing again; the tag's object or its commit changed, or the tag gone, raises
    `RefusedTagMovedError`."""
    ref = _tag_ref(tag=tag)
    again = read_listing(git=git, git_options=git_options)
    _moved(
        tag=tag,
        listed=listed,
        tag_object=again.objects.get(ref),
        commit=again.objects.get(f"{ref}{PEELED_SUFFIX}"),
        where="it lists",
    )


def create_release(*, forge: ForgeRunner, tag: str, message: str) -> str:
    """Design D6 step 10 (AC-2.1): `message` written to a file in a temporary directory, then one `call
    repos/create-release` with `tag_name` and `name` the tag, `draft` false and the file as `body`, no
    `target_commitish`; the answer's `html_url`."""
    try:
        holder = tempfile.TemporaryDirectory(prefix=BODY_DIRECTORY_PREFIX)
    except OSError as error:
        raise ReleaseStepError(message=f"the release body's directory failed: {error.strerror or error}") from None
    with holder as directory:
        body = Path(directory) / BODY_FILENAME
        try:
            body.write_bytes(data=message.encode(encoding=TEXT_ENCODING))
        except OSError as error:
            raise ReleaseStepError(message=f"the release body's file failed: {error.strerror or error}") from None
        document = _forge_document(
            forge=forge,
            arguments=[
                VERB_CALL,
                OPERATION_CREATE_RELEASE,
                OPTION_RAW_FIELD,
                _assignment(name=FIELD_TAG_NAME, value=tag),
                OPTION_RAW_FIELD,
                _assignment(name=FIELD_NAME, value=tag),
                OPTION_FIELD,
                _assignment(name=FIELD_DRAFT, value=JSON_FALSE),
                OPTION_RAW_FIELD_FILE,
                _assignment(name=FIELD_BODY, value=str(body)),
            ],
        )
    url = document.get(FIELD_HTML_URL) if isinstance(document, dict) else None
    if not isinstance(url, str) or not url:
        raise ReleaseStepError(
            message=(
                f"{VERB_CALL} {OPERATION_CREATE_RELEASE} printed no {FIELD_HTML_URL}: read {VERB_CALL} "
                f"{OPERATION_LIST_RELEASES} before running publish again"
            )
        )
    return url


def publish_release(*, root: Path, tag: str, trunk: str, forge: ForgeRunner, git_options: Sequence[str]) -> str:
    """Design D6: the ten steps for `tag` in the clone `root` against its origin, `trunk` its trunk; `git_options`
    stand before every git command that reaches origin. A refusal raises before step 10, so nothing is published;
    answers the release's `html_url`."""
    check_tag_name(tag=tag)
    git = framework_update_issue.GitRunner(root=root)
    listing = read_listing(git=git, git_options=git_options)
    listed = listed_tag(listing=listing, tag=tag)
    previous = framework_update_issue.previous_release_tag(names=listing.release_tags, tag=tag)
    fetch(git=git, git_options=git_options, refspecs=_publish_refspecs(tag=tag, previous=previous, trunk=trunk))
    check_fetched(git=git, tag=tag, listed=listed)
    message = tag_message(git=git, tag=tag)
    contract = framework_update_issue.contract_line(git=git, location=(), ref=_tag_ref(tag=tag), previous=previous)
    check_notes(message=message, previous=previous, contract=contract)
    check_on_trunk(git=git, commit=listed.commit, trunk=trunk)
    check_trunk_ci(forge=forge, commit=listed.commit, trunk=trunk)
    check_no_release(forge=forge, tag=tag)
    check_unmoved(git=git, git_options=git_options, tag=tag, listed=listed)
    return create_release(forge=forge, tag=tag, message=message)


# --- The token file (design D8) ---------------------------------------------------------------------------------------


def _remove(*, path: Path) -> None:
    """`path` removed; a failure is logged, naming the path alone."""
    try:
        path.unlink()
    except OSError as error:
        logger.warning("%s could not be removed: %s", path, error.strerror or error)


@contextlib.contextmanager
def token_file(*, root: Path, token: str) -> Iterator[None]:
    """Design D8: `root/credentials/github-pat.txt` created exclusively and owner-only, the token its one line, while
    the block runs; removed afterwards, whether the block returns or raises. An existing file raises
    `ReleaseStepError` before any write and is left as it was; a file that cannot be created or written raises too."""
    path = root / CREDENTIAL_FILE
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(mode=CREDENTIAL_FILE_MODE, exist_ok=False)
    except FileExistsError:
        raise ReleaseStepError(
            message=f"{CREDENTIAL_FILE.as_posix()} exists already under {root}; it is left as it was"
        ) from None
    except OSError as error:
        raise ReleaseStepError(
            message=f"{CREDENTIAL_FILE.as_posix()} could not be created: {error.strerror or error}"
        ) from None
    try:
        try:
            path.write_bytes(data=f"{token}{LINE_END}".encode(encoding=TEXT_ENCODING))
        except OSError as error:
            raise ReleaseStepError(
                message=f"{CREDENTIAL_FILE.as_posix()} could not be written: {error.strerror or error}"
            ) from None
        yield
    finally:
        _remove(path=path)


# --- The command line (design D4) -------------------------------------------------------------------------------------


def _emit(*, text: str) -> None:
    """The command's one line on standard output."""
    sys.stdout.write(text + LINE_END)


def _write_bytes(*, data: bytes) -> None:
    """Design D4 `notes`: `data` to standard output's byte buffer, past the text layer's encoding and line ends."""
    sys.stdout.flush()
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()


def _standard_input_line() -> str:
    """Design D8: the first line of standard input, its outer whitespace removed; an empty one raises."""
    line = sys.stdin.readline().strip()
    if not line:
        raise ReleaseStepError(message=f"{OPTION_STDIN_CREDENTIAL}: the first line of standard input is empty")
    return line


def _command_notes(*, arguments: argparse.Namespace) -> int:
    draft = draft_notes(root=REPOSITORY_ROOT, tag=arguments.tag, commit=arguments.commit, git_options=())
    _write_bytes(data=draft.encode(encoding=TEXT_ENCODING))
    return EXIT_DONE


def _command_publish(*, arguments: argparse.Namespace) -> int:
    forge = framework_update_issue.WrapperRunner(root=REPOSITORY_ROOT, wrapper=PRODUCT_WRAPPER)
    if arguments.token_stdin:
        with token_file(root=REPOSITORY_ROOT, token=_standard_input_line()):
            url = publish_release(
                root=REPOSITORY_ROOT, tag=arguments.tag, trunk=arguments.trunk, forge=forge, git_options=()
            )
    else:
        url = publish_release(
            root=REPOSITORY_ROOT, tag=arguments.tag, trunk=arguments.trunk, forge=forge, git_options=()
        )
    _emit(text=LINE_PUBLISHED.format(tag=arguments.tag, url=url))
    return EXIT_DONE


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description="Draft the notes of a framework release tag, or check a release tag and publish its release.",
    )
    commands = parser.add_subparsers(dest=ARGUMENT_COMMAND, required=True, metavar=COMMAND_METAVAR)
    notes_help = "the draft of a release tag's notes on standard output; nothing is created or pushed"
    notes = commands.add_parser(name=CMD_NOTES, help=notes_help, description=notes_help)
    notes.add_argument(OPTION_TAG, required=True, help="the release tag the notes are for, vYYYY.MM.DD[.N]")
    notes.add_argument(OPTION_COMMIT, default=DEFAULT_COMMIT, help="the commit the tag will name (default: HEAD)")
    notes.set_defaults(handler=_command_notes)
    publish_help = "check an existing release tag and publish its GitHub release, its notes as the body"
    publish = commands.add_parser(name=CMD_PUBLISH, help=publish_help, description=publish_help)
    publish.add_argument(OPTION_TAG, required=True, help="the existing release tag, vYYYY.MM.DD[.N]")
    publish.add_argument(OPTION_TRUNK, default=DEFAULT_TRUNK, help="the trunk branch (default: main)")
    publish.add_argument(
        OPTION_STDIN_CREDENTIAL,
        action="store_true",
        help="read the token from standard input's first line into credentials/github-pat.txt for this run",
    )
    publish.set_defaults(handler=_command_publish)
    return parser


def _reasons(*, error: Reported) -> List[str]:
    """The lines a failure is reported in: its message, then each detail that is not the message."""
    return [error.message, *(detail for detail in error.details if detail != error.message)]


def main(argv: Optional[Sequence[str]] = None) -> int:
    """One command: its exit status. A refusal or a failure is logged one reason per line, with no traceback, and
    exits `EXIT_ERROR`; a usage error exits `EXIT_USAGE` (argparse's own exit)."""
    arguments = _parser().parse_args(args=None if argv is None else list(argv))
    try:
        return int(arguments.handler(arguments=arguments))
    except (ReleaseError, framework_update_issue.UpdateIssueError, framework_update_check.UpdateCheckError) as error:
        for reason in _reasons(error=error):
            logger.error("%s", reason)
        return EXIT_ERROR


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
