"""Tests of the product GitLab wrapper's no-commit refusal (issue #172 design C3; AC-1.1, AC-1.2, AC-6.4, UB-1, UB-3,
UB-5).

In a clone whose mode record, ``framework-install-mode.json`` in its git common directory, holds ``"mode":
"no-commit"``, the entry script ``scripts/gitlab_wrapper.py`` refuses every refused verb of the requirements' Glossary
(``issue create``, ``issue comment``, ``issue start``, ``issue release``, ``issue label-add``, ``issue label-remove``,
``issue assign``, ``issue close``, ``issue reopen``, ``label create``, ``mr approve``, ``mr merge``, ``enqueue-pr``,
``dequeue-pr``, and ``call`` of a record that is neither a read record nor exempt): exit 2, no request, no steward, and
one log record naming the verb, ``no-commit`` and the record. A record ``install_mode`` cannot read refuses such a verb,
naming the record and its problem (AC-1.2). ``mr create`` is sent only when the record's disclosure answer is
``not-required``; ``required`` and ``unasked`` refuse naming the answer, ``unasked`` also the ``set`` command the
operator records it with (AC-6.4). Sent although they write: the companion creation ``tenant-scale#create-a-project``,
and ``ai-coding#update-a-merge-request`` given ``description`` alone and no ``--input``. With no record or a
``committed`` one every subcommand is served as before (UB-1), and so it is where ``import install_mode`` finds no
such module, an install older than #177; an import of it that raises anything else refuses such a verb, naming the
error (AC-1.1, design C3 step 2). In a no-commit clone every subcommand that is not a refused verb is served as before
(UB-3), ``call`` of an ID no record declares on its endpoint meeting ``call``'s own refusal; and the test marker's
refusal comes before the no-commit one (UB-5).

The seams are ``test_gitlab_wrapper_marker.py``'s: ``main(argv=...)`` of a freshly loaded entry script
(``gitlab_wrapper_fixtures.load_wrapper`` and ``run_main``) with the working directory a project whose settings and
token file ``gitlab_wrapper_fixtures.write_config`` writes, a fresh ``FakeGitLab`` recording every request, the socket
guard, and a ``StewardRecorder`` in place of ``steward_delegate``. Here the project is a ``git init`` directory whose
``.git`` holds the record (or none), so the wrapper reads the mode as it reads a real clone's. The fake host answers a
request a row scripts with its answer and any other with ``403``, queued by ``script_next``, so a wrapper without the
refusal sends and exits 1 rather than meeting an unscripted request. A control run with no record shows each refused
argv sends its request or starts the steward. ``test_every_subcommand_is_classified`` walks the parser and the delivery
verbs: each is refused, opens a merge request, is ``call``, is a claims write or a claims read, or is in this file's
allowed set, as ``_no_commit_kind`` classifies it.

Issue #191 (design C4; UB-1, UB-3, UB-6) adds the claims kinds: ``issue start`` and ``issue release`` are claims writes
(``CLAIMS_WRITE``), still refused in a no-commit clone with no claims place (UB-2, ``REFUSED_ARGVS``), and
``issue claim-check`` and the list verb ``issue claims`` are claims reads (``CLAIMS_READ``). In a team's clone, whose
record names a claims place, ``call`` of a write record naming that place with ``--path id=`` is refused as every such
``call`` is (UB-3); the test marker's refusal still comes first (UB-6); and where ``import install_mode`` raises, the
claim check and the list verb read the target as with no record (UB-1). Their own behaviour in team mode is
``test_gitlab_wrapper_team_claims.py``'s.

Issue #186 (design C4; AC-2.1, UB-1, UB-2, UB-5) adds the tracker class: the Glossary's GitLab tracker verbs
(``TRACKER_COMMANDS``) are those whose handler ``_tracker_handlers()`` holds and for which ``_is_tracker`` answers True,
and every other subcommand but ``call`` is a pull-request verb, while the kinds above stay as #172 and #191 left them
(UB-2). The tracker reads, ``issue list``, ``issue show``, ``label list`` and ``call`` of a tracker read record, are
served as with no record where the record holds ``committed``, where there is no ``install_mode`` beside the script
and where its import raises (UB-1); and with a companion-mode record, the no-commit one and a root record naming a
companion checkout, the test marker's refusal still comes first (UB-5). Their behaviour in companion mode is
``test_gitlab_wrapper_companion.py``'s.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_wrapper_no_commit.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import logging
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import pytest

HERE = Path(__file__).resolve().parent
FIXTURES_FILE = HERE / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"


def load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process as ``test_gitlab_wrapper_marker.load_fixtures`` loads it
    (it is neither a test module nor a package member)."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_FILE)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_FILE}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = load_fixtures()

# The package beside the entry script, for `call`'s refusal tables (`GATED_OPERATIONS`, `DESTRUCTIVE_OPERATIONS`).
if str(fx.SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(fx.SCRIPTS_DIR))

WRAPPER_MODULE = "gitlab_wrapper_no_commit_under_test"
CALL_MODULE = "gitlab_api.commands.call"
STEWARD_DELEGATE = "steward_delegate"
#: `gitlab_wrapper.HANDLER` and `gitlab_wrapper.DELIVERY_VERBS`: the default each subcommand's parser carries, and the
#: delivery verbs `_run` hands to the steward unparsed.
HANDLER = "handler"
NAME_DELIVERY_VERBS = "DELIVERY_VERBS"
#: Design C3's new names in the entry script, asserted with `hasattr` before they are read: the classifier and the two
#: kinds it returns besides None.
NAME_KIND = "_no_commit_kind"
NAME_REFUSED = "REFUSED"
NAME_OPENS_PULL = "OPENS_PULL"
NEW_WRAPPER_NAMES = (NAME_KIND, NAME_REFUSED, NAME_OPENS_PULL)
#: Issue #191 design C4's kinds, asserted with `hasattr` before they are read: the claim verbs that write a claim label
#: (on the claims place in team mode) and those that read one.
NAME_CLAIMS_WRITE = "CLAIMS_WRITE"
NAME_CLAIMS_READ = "CLAIMS_READ"
TEAM_WRAPPER_NAMES = (NAME_CLAIMS_WRITE, NAME_CLAIMS_READ)
#: Issue #186 design C4's tracker class, asserted with `hasattr` before it is read: the handlers of the tracker verbs
#: (`_tracker_handlers()`, the command modules imported as `_handler_kinds` imports them) and the test of a parsed
#: subcommand (`_is_tracker`, C3's).
NAME_TRACKER_HANDLERS = "_tracker_handlers"
NAME_IS_TRACKER = "_is_tracker"
COMPANION_WRAPPER_NAMES = (NAME_TRACKER_HANDLERS, NAME_IS_TRACKER)

EXIT_OK = 0
#: The refusal's exit status, `gitlab_wrapper.EXIT_PROJECT_REFUSED` (design C3).
EXIT_REFUSED = 2
#: `gitlab_wrapper.DELIVERY_HOST`: the `host` the entry script hands `steward_delegate`.
DELIVERY_HOST = "gitlab"

# The keys of the settings `gitlab_wrapper_fixtures.write_config` takes, and of the answers the fake host gives.
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_NAME = "name"
FIELD_PATH = "path"
FIELD_DESCRIPTION = "description"
FIELD_MESSAGE = "message"
FIELD_DATA = "data"
FIELD_WORK_ITEM = "workItem"
FIELD_PATH_WITH_NAMESPACE = "path_with_namespace"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
STATE_OPENED = "opened"

TOKEN = "glpat-no-commit-refusal-test"  # pragma: allowlist secret
PROJECT_ID = 1
CONFIG: Dict[str, Any] = {FIELD_HOSTNAME: fx.HOST, FIELD_PROJECT_ID: PROJECT_ID, FIELD_TOKEN: TOKEN}

# The mode record (`install_mode` FILES, issue #172 design C2), written here and never read from the product.
GIT_DIR_NAME = ".git"
RECORD_FILE_NAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_DISCLOSURE = "disclosure"
FIELD_CLAIMS = "claims"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_REQUIRED = "required"
DISCLOSURE_NOT_REQUIRED = "not-required"
RECORD_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"
NO_RECORD: Optional[bytes] = None
#: Records `install_mode` cannot read (its `_recorded_mode`), each with the words of the problem its error names.
NOT_JSON_RECORD = b"{not json\n"
NOT_UTF8_RECORD = b"\xff\xfe\x00"
OTHER_MODE = "hidden"
PROBLEM_NOT_JSON = "not valid JSON"
PROBLEM_NOT_UTF8 = "not UTF-8 text"
PROBLEM_OTHER_MODE = "must be one of"

# What design C3's refusals say (steps 3 and 4), and the marker's option (UB-5).
NO_COMMIT_WORD = MODE_NO_COMMIT
PHRASE_REQUIRED = "the disclosure answer required"
PHRASE_UNASKED = "the disclosure answer unasked"
PHRASE_SET_COMMAND = "install_mode.py set --mode no-commit --disclosure"
MARKER_OPTION = "sff_test_marker"

# A message names a path with the platform's separator or with `/`; it is read with `/`, case folded.
BACKSLASH = "\\"
SLASH = "/"

# The git of the arrangement: `git init` with the variables that point git at another repository removed from its
# environment, as `test_gitlab_wrapper_compat.git_env` removes them (`git rev-parse --local-env-vars`).
GIT_PROGRAM = "git"
GIT_INIT = ("init", "-q")
GIT_TIMEOUT_SECONDS = 60
GIT_LOCAL_ENV = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_INTERNAL_SUPER_PREFIX",
    "GIT_NAMESPACE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)
GIT_CONFIG_PREFIXES = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")
GIT_ADD_ORIGIN = ("remote", "add", "origin")
CLONE_NAME = "target"

# The requests and the answers of the fake host.
METHOD_GET = "GET"
METHOD_POST = "POST"
METHOD_PUT = "PUT"
METHOD_DELETE = "DELETE"
OK = 200
CREATED = 201
FORBIDDEN = 403
NOT_FOUND = 404
FORBIDDEN_ANSWER = {FIELD_MESSAGE: "403 Forbidden"}
LABEL_NOT_FOUND = {FIELD_MESSAGE: "404 Label Not Found"}
#: The `403` answers queued for requests no row scripts: more than the longest control sends (`label create`: the
#: create, then the read of the label by its name).
UNSCRIPTED_ANSWERS = 4

# The values the argvs name.
ISSUE_IID = 7
MR_IID = 21
ISSUE_TITLE = "Fix the parser"
NOTE_BODY = "Claimed; working on it."
IN_PROGRESS = "in-progress"
LABEL_NAME = "blocked"
LABEL_COLOR = "#d9534f"
SOURCE_BRANCH = "feature/issue-7-parser"
TARGET_BRANCH = "main"
MR_TITLE = "Fix the parser on an empty file"
DEQUEUE_REASON = "withdrawn"
CLAIMER_OPTIONS = ("--host", "build-host-1", "--run-id", "run-0001")
COMPANION_NAME = "companion"
WORK_ITEM_ID = "gid://gitlab/WorkItem/1"
#: The description `ai-coding#update-a-merge-request` sends, read from a UTF-8 file in the project (its final line end
#: dropped, `text_file.read_text_file`).
DESCRIPTION_FILE = "description.md"
DESCRIPTION_TEXT = "Refs #7\n\nThe change and its tests."
#: Issue #191: a team's claims place (a GitLab project path, design C1), as ONE path segment (`/` written %2F,
#: conventions.md "URL-encoding path parameters"); the claim label of ISSUE_IID, the `id` a label read answers, its
#: description naming the claimer of CLAIMER_OPTIONS; the claim label's read as a project label only, and the list
#: verb's query (design C4: `include_ancestor_groups` false, `search` the claim-label prefix).
CLAIMS_PLACE = "group/claims"
CLAIMS_SEGMENT = "group%2Fclaims"
CLAIM_LABEL = "sff-claim-7"
CLAIM_LABEL_ID = 611
CLAIM_DESCRIPTION = "host=build-host-1 run=run-0001"
NO_ANCESTOR_GROUPS = "include_ancestor_groups=false"
CLAIMS_SEARCH = "search=sff-claim-"
PER_PAGE = "per_page=100"
#: Issue #186: a bound companion (the requirements' Glossary "Companion mode"), as `companion bind` leaves it: a
#: checkout beside the target whose `origin` names a project on the configured host (design C4 step 3), and the target's
#: root record naming it (`framework_settings.ROOT_RECORD_FILE_NAME`, member `root`), written as
#: `framework_settings._root_record_data` writes it.
COMPANION_CHECKOUT_NAME = "companion-checkout"
COMPANION_PROJECT = f"group/{COMPANION_NAME}"
COMPANION_ORIGIN = f"https://{fx.HOST}/{COMPANION_PROJECT}.git"
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
#: Issue #186 design C1's reader of companion mode, asserted with `hasattr` before it is read.
NAME_BOUND_COMPANION = "bound_companion"

# The argv groups whose subcommands are named by two words, and the compatibility verbs and records the rows send.
GROUPS = frozenset({"issue", "label", "mr", "pipeline", "ci"})
CALL = "call"
ISSUE_COMMENT = ("issue", "comment", str(ISSUE_IID), "--body", NOTE_BODY)
ISSUE_SHOW = ("issue", "show", str(ISSUE_IID))
MR_CREATE = ("mr", "create", "--source", SOURCE_BRANCH, "--target", TARGET_BRANCH, "--title", MR_TITLE)
MR_CREATE_WORDS = "mr create"
ENQUEUE = ("enqueue-pr", str(MR_IID))
QUEUE_STATUS = ("queue-status",)
#: A read record (`GET`), a GraphQL query, and the GitLab companion creation of Rule 9 (exempt, design C3 step 1).
OP_RETRIEVE_PROJECT = "tenant-scale#retrieve-a-project"
OP_WORK_ITEM = "graphql#workItem"
OP_CREATE_PROJECT = "tenant-scale#create-a-project"
RETRIEVE_PROJECT = (CALL, OP_RETRIEVE_PROJECT)
GRAPHQL_QUERY_CALL = (CALL, OP_WORK_ITEM, "-f", f"id={WORK_ITEM_ID}")
CREATE_PROJECT = (CALL, OP_CREATE_PROJECT, "-f", f"name={COMPANION_NAME}", "-f", f"path={COMPANION_NAME}")
#: Write records in neither `GATED_OPERATIONS` nor `DESTRUCTIVE_OPERATIONS`: a `POST`, the same on the merge-request
#: endpoint of an ID three records declare (`--endpoint`, looked up as `call.prepare_call` looks it up), and a GraphQL
#: mutation.
OP_ADD_SPENT_TIME = "plan#add-spent-time-for-an-issue"
OP_AWARD_EMOJI = "plan#add-an-emoji-reaction-to-a-resource"
AWARD_EMOJI_ON_MR = "POST /projects/:id/merge_requests/:merge_request_iid/award_emoji"
OP_WORK_ITEM_UPDATE = "graphql#workItemUpdate"
WRITE_RECORD_CALL = (CALL, OP_ADD_SPENT_TIME, "--path", f"issue_iid={ISSUE_IID}", "-f", "duration=3h")
ENDPOINT_WRITE_CALL = (
    CALL,
    OP_AWARD_EMOJI,
    "--path",
    f"merge_request_iid={MR_IID}",
    "-f",
    "name=thumbsup",
    "--endpoint",
    AWARD_EMOJI_ON_MR,
)
GRAPHQL_MUTATION_CALL = (
    CALL,
    OP_WORK_ITEM_UPDATE,
    "-F",
    f"input={json.dumps(obj={FIELD_ID: WORK_ITEM_ID, FIELD_TITLE: ISSUE_TITLE})}",
)
WRITE_RECORD_CALLS = (WRITE_RECORD_CALL, ENDPOINT_WRITE_CALL, GRAPHQL_MUTATION_CALL)
#: The merge-request update of the Glossary's exemption: `description` alone from a file; with `state_event` beside it;
#: and with `--input`.
OP_UPDATE_MR = "ai-coding#update-a-merge-request"
MR_UPDATE = (
    CALL,
    OP_UPDATE_MR,
    "--path",
    f"merge_request_iid={MR_IID}",
    "--raw-field-file",
    f"description={DESCRIPTION_FILE}",
)
MR_UPDATE_WITH_STATE = (*MR_UPDATE, "-f", "state_event=close")
MR_UPDATE_WITH_INPUT = (*MR_UPDATE, "--input", DESCRIPTION_FILE)

# The classification of every subcommand (design C3 step 1, the requirements' Glossary "Refused verb", UB-3): the
# refused verbs, the one that opens a merge request, `call` (classified by its record), the claim verbs (issue #191
# design C4 Classification: `issue start` and `issue release` moved from the refused verbs to the claims writes,
# `issue claim-check` from the allowed rest to the claims reads beside the list verb `issue claims`), and the allowed
# rest.
REFUSED_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset(
    {
        ("issue", "create"),
        ("issue", "comment"),
        ("issue", "label-add"),
        ("issue", "label-remove"),
        ("issue", "assign"),
        ("issue", "close"),
        ("issue", "reopen"),
        ("label", "create"),
        ("mr", "approve"),
        ("mr", "merge"),
        ("enqueue-pr",),
        ("dequeue-pr",),
    }
)
OPENS_PULL_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset({("mr", "create")})
CLAIMS_WRITE_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset({("issue", "start"), ("issue", "release")})
CLAIMS_READ_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset({("issue", "claim-check"), ("issue", "claims")})
CALL_COMMAND = (CALL,)
ALLOWED_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset(
    {
        ("delete-branch",),
        ("ci", "runs"),
        ("ci", "grep"),
        ("issue", "list"),
        ("issue", "show"),
        ("issue", "search"),
        ("label", "list"),
        ("mr", "list"),
        ("mr", "get"),
        ("mr", "checks"),
        ("pipeline", "status"),
        ("pipeline", "log"),
        ("pipeline", "wait"),
        ("queue-status",),
        ("wait-landed",),
        ("check-handoff",),
        ("check-landed",),
    }
)
#: Issue #186 (the requirements' Glossary "Tracker verb", design § The verb routing table): the GitLab subcommands of
#: the tracker class, `call` of a tracker record aside, which design C4 sends to the companion in companion mode. Every
#: other subcommand but `call` is a pull-request verb; the tracker writes are the refused verbs and the claims writes
#: among them, and the rest are tracker reads.
TRACKER_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset(
    {
        ("issue", "list"),
        ("issue", "show"),
        ("issue", "search"),
        ("issue", "create"),
        ("issue", "comment"),
        ("issue", "start"),
        ("issue", "release"),
        ("issue", "claim-check"),
        ("issue", "claims"),
        ("issue", "label-add"),
        ("issue", "label-remove"),
        ("issue", "assign"),
        ("issue", "close"),
        ("issue", "reopen"),
        ("label", "list"),
        ("label", "create"),
    }
)


def project_url(*, suffix: str = "") -> str:
    """``/projects/:id`` of the configured project, plus ``suffix``, under the fake host's REST base."""
    return f"{fx.REST_BASE}/projects/{PROJECT_ID}{suffix}"


def record_bytes(*, mode: str, disclosure: Optional[str] = None, claims: Optional[str] = None) -> bytes:
    """The mode record holding ``mode``, then ``disclosure`` and ``claims`` where given, as
    ``install_mode.record_mode`` writes it: indent 2 and a line feed."""
    document = {FIELD_MODE: mode}
    if disclosure is not None:
        document[FIELD_DISCLOSURE] = disclosure
    if claims is not None:
        document[FIELD_CLAIMS] = claims
    return (json.dumps(obj=document, indent=RECORD_INDENT) + LINE_END).encode(encoding=TEXT_ENCODING)


#: A team's no-commit record (issue #191 design C1): the mode, the disclosure answer and the claims place.
TEAM_RECORD = record_bytes(mode=MODE_NO_COMMIT, disclosure=DISCLOSURE_NOT_REQUIRED, claims=CLAIMS_PLACE)


class Answer(NamedTuple):
    """One response the fake host serves for its exact method and URL."""

    method: str
    url: str
    body: Any
    status: int = OK


RETRIEVE_PROJECT_ANSWER = Answer(
    method=METHOD_GET,
    url=project_url(),
    body={FIELD_ID: PROJECT_ID, FIELD_PATH_WITH_NAMESPACE: "group/project"},
)
CREATE_PROJECT_URL = f"{fx.REST_BASE}/projects"
CREATE_PROJECT_ANSWER = Answer(
    method=METHOD_POST,
    url=CREATE_PROJECT_URL,
    body={FIELD_ID: PROJECT_ID + 1, FIELD_PATH_WITH_NAMESPACE: f"group/{COMPANION_NAME}"},
    status=CREATED,
)
WORK_ITEM_ANSWER = Answer(
    method=METHOD_POST, url=fx.GRAPHQL_URL, body={FIELD_DATA: {FIELD_WORK_ITEM: {FIELD_ID: WORK_ITEM_ID}}}
)
ISSUE_SHOW_ANSWER = Answer(
    method=METHOD_GET,
    url=project_url(suffix=f"/issues/{ISSUE_IID}"),
    body={FIELD_IID: ISSUE_IID, FIELD_TITLE: ISSUE_TITLE},
)
NOTE_ANSWER = Answer(
    method=METHOD_POST,
    url=project_url(suffix=f"/issues/{ISSUE_IID}/notes"),
    body={FIELD_ID: 501, FIELD_BODY: NOTE_BODY},
    status=CREATED,
)
MR_CREATE_URL = project_url(suffix="/merge_requests")
MR_RECORD = {FIELD_IID: MR_IID, FIELD_TITLE: MR_TITLE}
MR_CREATE_ANSWER = Answer(method=METHOD_POST, url=MR_CREATE_URL, body=MR_RECORD, status=CREATED)
MR_URL = project_url(suffix=f"/merge_requests/{MR_IID}")
MR_UPDATE_ANSWER = Answer(method=METHOD_PUT, url=MR_URL, body={**MR_RECORD, FIELD_DESCRIPTION: DESCRIPTION_TEXT})
#: Issue #191: the claim check of the configured project, open, carrying the in-progress label and no claim label
#: (claimed, exit 0); and the list verb's one page of the configured project's labels, scripted in both orders of the
#: caller's two query pairs (`registry.encode` keeps the caller's order; the transport appends `per_page`).
CLAIM_CHECK = ("issue", "claim-check", str(ISSUE_IID))
ISSUE_CLAIMS = ("issue", "claims")
CLAIM_CHECK_ANSWERS = (
    Answer(
        method=METHOD_GET,
        url=project_url(suffix=f"/issues/{ISSUE_IID}"),
        body={FIELD_IID: ISSUE_IID, FIELD_TITLE: ISSUE_TITLE, FIELD_STATE: STATE_OPENED, FIELD_LABELS: [IN_PROGRESS]},
    ),
    Answer(
        method=METHOD_GET,
        url=project_url(suffix=f"/labels/{CLAIM_LABEL}?{NO_ANCESTOR_GROUPS}"),
        body=LABEL_NOT_FOUND,
        status=NOT_FOUND,
    ),
)
CLAIMS_LIST_ANSWERS = tuple(
    Answer(
        method=METHOD_GET,
        url=project_url(suffix=f"/labels?{first}&{second}&{PER_PAGE}"),
        body=[{FIELD_ID: CLAIM_LABEL_ID, FIELD_NAME: CLAIM_LABEL, FIELD_DESCRIPTION: CLAIM_DESCRIPTION}],
    )
    for first, second in ((NO_ANCESTOR_GROUPS, CLAIMS_SEARCH), (CLAIMS_SEARCH, NO_ANCESTOR_GROUPS))
)
#: Issue #186 UB-1's tracker reads (the Glossary's "Tracker write": a tracker verb that is no refused verb), each of
#: which design C4 step 2 reads the mode for: the backlog, the issue, the project's labels, and `call` of a tracker read
#: record (`/projects/:id/issues/...`), each with the one answer its run meets, exit 0 having sent one `GET` to the
#: configured project.
OP_RETRIEVE_ISSUE = "plan#retrieve-a-project-issue"
ISSUE_LIST = ("issue", "list", "--state", STATE_OPENED)
LABEL_LIST = ("label", "list")
RETRIEVE_ISSUE = (CALL, OP_RETRIEVE_ISSUE, "--path", f"issue_iid={ISSUE_IID}")
ISSUE_LIST_ANSWER = Answer(
    method=METHOD_GET,
    url=project_url(suffix=f"/issues?state={STATE_OPENED}&{PER_PAGE}"),
    body=[{FIELD_IID: ISSUE_IID, FIELD_TITLE: ISSUE_TITLE, FIELD_STATE: STATE_OPENED}],
)
LABEL_LIST_ANSWER = Answer(
    method=METHOD_GET,
    url=project_url(suffix=f"/labels?{PER_PAGE}"),
    body=[{FIELD_ID: CLAIM_LABEL_ID, FIELD_NAME: LABEL_NAME}],
)
TRACKER_READ_ROWS = (
    pytest.param(ISSUE_LIST, (ISSUE_LIST_ANSWER,), id="issue-list"),
    pytest.param(ISSUE_SHOW, (ISSUE_SHOW_ANSWER,), id="issue-show"),
    pytest.param(LABEL_LIST, (LABEL_LIST_ANSWER,), id="label-list"),
    pytest.param(RETRIEVE_ISSUE, (ISSUE_SHOW_ANSWER,), id="call-a-tracker-read-record"),
)


def flagged(*, rows: Sequence[Any], flag: bool) -> Tuple[Any, ...]:
    """``rows``, each ``pytest.param`` with ``flag`` after its values, its id and marks kept."""
    return tuple(pytest.param(*row.values, flag, id=row.id, marks=row.marks) for row in rows)


#: The Glossary's GitLab refused verbs, one argv each, the `call` one a write record.
REFUSED_ARGVS = (
    pytest.param(("issue", "create", "--title", ISSUE_TITLE), id="issue-create"),
    pytest.param(ISSUE_COMMENT, id="issue-comment"),
    pytest.param(("issue", "start", str(ISSUE_IID), *CLAIMER_OPTIONS), id="issue-start"),
    pytest.param(("issue", "release", str(ISSUE_IID), *CLAIMER_OPTIONS), id="issue-release"),
    pytest.param(("issue", "label-add", str(ISSUE_IID), "--labels", IN_PROGRESS), id="issue-label-add"),
    pytest.param(("issue", "label-remove", str(ISSUE_IID), "--labels", IN_PROGRESS), id="issue-label-remove"),
    pytest.param(("issue", "assign", str(ISSUE_IID), "--me"), id="issue-assign"),
    pytest.param(("issue", "close", str(ISSUE_IID)), id="issue-close"),
    pytest.param(("issue", "reopen", str(ISSUE_IID)), id="issue-reopen"),
    pytest.param(("label", "create", "--name", LABEL_NAME, "--color", LABEL_COLOR), id="label-create"),
    pytest.param(("mr", "approve", str(MR_IID)), id="mr-approve"),
    pytest.param(("mr", "merge", str(MR_IID)), id="mr-merge"),
    pytest.param(ENQUEUE, id="enqueue-pr"),
    pytest.param(("dequeue-pr", str(MR_IID), "--reason", DEQUEUE_REASON), id="dequeue-pr"),
    pytest.param(WRITE_RECORD_CALL, id="call-write-record"),
)
#: UB-3's subcommands that are not refused verbs: reads, a branch delete, a read record and the delivery verbs that
#: land nothing (`pipeline wait`, `ci grep` and `issue search` are classified by `test_every_subcommand_is_classified`).
#: `issue claim-check` is a claims read since issue #191 (design C4): with no claims place recorded it reads the
#: configured project as with no record (UB-2), its mode read starting the one `git rev-parse --git-common-dir` of
#: `install_mode.Clone.at` (design § Deviations); this file records no process, so the row compares with the no-record
#: run alone.
ALLOWED_ARGVS = (
    pytest.param(("issue", "list"), id="issue-list"),
    pytest.param(ISSUE_SHOW, id="issue-show"),
    pytest.param(("issue", "claim-check", str(ISSUE_IID)), id="issue-claim-check"),
    pytest.param(("label", "list"), id="label-list"),
    pytest.param(("mr", "get", str(MR_IID)), id="mr-get"),
    pytest.param(("mr", "list", "--source-branch", SOURCE_BRANCH), id="mr-list"),
    pytest.param(("mr", "checks", str(MR_IID)), id="mr-checks"),
    pytest.param(("pipeline", "status"), id="pipeline-status"),
    pytest.param(("pipeline", "log"), id="pipeline-log"),
    pytest.param(("ci", "runs"), id="ci-runs"),
    pytest.param(("delete-branch", SOURCE_BRANCH), id="delete-branch"),
    pytest.param(RETRIEVE_PROJECT, id="call-read-record"),
    pytest.param(QUEUE_STATUS, id="queue-status"),
    pytest.param(("wait-landed", str(MR_IID), "--timeout-seconds", "540"), id="wait-landed"),
    pytest.param(("check-handoff", str(ISSUE_IID)), id="check-handoff"),
    pytest.param(("check-landed", str(MR_IID)), id="check-landed"),
)
#: AC-1.2's records, each with the words of its problem, and the writes they refuse: a handler verb, a delivery verb and
#: the verb that opens a merge request.
UNREADABLE_RECORDS = (
    pytest.param(NOT_JSON_RECORD, PROBLEM_NOT_JSON, id="not-json"),
    pytest.param(NOT_UTF8_RECORD, PROBLEM_NOT_UTF8, id="not-utf-8"),
    pytest.param(record_bytes(mode=OTHER_MODE), PROBLEM_OTHER_MODE, id="another-mode"),
)
UNREADABLE_WRITES = (
    pytest.param(ISSUE_COMMENT, id="issue-comment"),
    pytest.param(ENQUEUE, id="enqueue-pr"),
    pytest.param(MR_CREATE, id="mr-create"),
)
UNREADABLE_READS = (
    pytest.param(ISSUE_SHOW, (ISSUE_SHOW_ANSWER,), id="issue-show"),
    pytest.param(QUEUE_STATUS, (), id="queue-status"),
)
#: UB-1's rows: a tracker write, a delivery verb that lands, and the verb that opens a merge request.
COMMITTED_ROWS = (
    pytest.param(ISSUE_COMMENT, (NOTE_ANSWER,), id="issue-comment"),
    pytest.param(ENQUEUE, (), id="enqueue-pr"),
    pytest.param(MR_CREATE, (MR_CREATE_ANSWER,), id="mr-create"),
)
#: The rows of `test_no_install_mode_beside_the_script_sends_as_before`, each with whether the no-commit record refuses
#: it while `install_mode` imports: UB-1's writes do, and issue #186's tracker reads do not (UB-2).
NO_INSTALL_MODE_ROWS = (*flagged(rows=COMMITTED_ROWS, flag=True), *flagged(rows=TRACKER_READ_ROWS, flag=False))
#: AC-6.4's refusals: the disclosure member (None: unasked) and the phrases its refusal holds (design C3 step 4).
DISCLOSURE_REFUSALS = (
    pytest.param(DISCLOSURE_REQUIRED, (PHRASE_REQUIRED,), id="required"),
    pytest.param(None, (PHRASE_UNASKED, PHRASE_SET_COMMAND), id="unasked"),
)
#: UB-5's rows, one per branch of `_run`: the handler branch and the delivery branch, with the no-commit record; and
#: issue #191 UB-6's, with a team's record: both branches again, a claims write and a claims read. Each with whether a
#: companion is bound (`Harness.bind_companion`): issue #186 UB-5's rows, in companion mode, are a tracker write, a
#: tracker read, the delivery branch, and a claims write with a team's record.
NO_COMMIT_RECORD = record_bytes(mode=MODE_NO_COMMIT)
ISSUE_START = ("issue", "start", str(ISSUE_IID), *CLAIMER_OPTIONS)
MARKER_ROWS = (
    pytest.param(ISSUE_COMMENT, NO_COMMIT_RECORD, False, id="issue-comment"),
    pytest.param(ENQUEUE, NO_COMMIT_RECORD, False, id="enqueue-pr"),
    pytest.param(ISSUE_COMMENT, TEAM_RECORD, False, id="team-issue-comment"),
    pytest.param(ENQUEUE, TEAM_RECORD, False, id="team-enqueue-pr"),
    pytest.param(ISSUE_START, TEAM_RECORD, False, id="team-issue-start"),
    pytest.param(CLAIM_CHECK, TEAM_RECORD, False, id="team-issue-claim-check"),
    pytest.param(ISSUE_COMMENT, NO_COMMIT_RECORD, True, id="companion-issue-comment"),
    pytest.param(CLAIM_CHECK, NO_COMMIT_RECORD, True, id="companion-issue-claim-check"),
    pytest.param(ENQUEUE, NO_COMMIT_RECORD, True, id="companion-enqueue-pr"),
    pytest.param(ISSUE_START, TEAM_RECORD, True, id="companion-team-issue-start"),
)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.install_socket_guard(monkeypatch=monkeypatch)


def set_marker(*, monkeypatch: pytest.MonkeyPatch, present: bool) -> None:
    """Put the test marker in ``sys._xoptions``, as ``-X sff_test_marker`` does, or take it out, until the test ends."""
    if present:
        monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)
    else:
        monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


@pytest.fixture(autouse=True)
def _no_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test marker unless a test sets it, so the project guard lets the configured project through."""
    set_marker(monkeypatch=monkeypatch, present=False)


@dataclass
class StewardRecorder:
    """Stands in for the entry script's ``steward_delegate``, as ``test_gitlab_wrapper_marker.StewardRecorder`` does:
    records each delivery verb, its arguments and its host, never the token, and answers 0."""

    calls: List[Tuple[str, List[str], str]] = field(default_factory=list)

    def __call__(self, *, verb: str, args: List[str], token: str, host: str) -> int:
        del token  # the delegate's token is the config's; nothing here judges it
        self.calls.append((verb, list(args), host))
        return EXIT_OK


@dataclass(frozen=True)
class Run:
    """One in-process run of the entry script: its exit code, what it wrote, the requests the fake host received, the
    steward's calls and the messages of the log records it emitted."""

    exit_code: Any
    stdout: str
    stderr: str
    requests: Tuple[Any, ...]
    steward_calls: Tuple[Tuple[str, List[str], str], ...]
    messages: Tuple[str, ...]


def git_env() -> Dict[str, str]:
    """This process's environment without the variables that point git at another repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if name not in GIT_LOCAL_ENV and not name.startswith(GIT_CONFIG_PREFIXES)
    }


def run_git(*, root: Path, args: Sequence[str]) -> None:
    """``git <args>`` in ``root``, with ``git_env``, asserted to exit 0."""
    completed = subprocess.run(
        args=[GIT_PROGRAM, *args],
        cwd=str(root),
        env=git_env(),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == 0, f"git {' '.join(args)} failed in {root}: {completed.stderr}"


def init_clone(*, root: Path) -> Path:
    """``root`` made a git repository of its own with ``git init``: its ``.git`` is its git common directory."""
    root.mkdir(parents=True, exist_ok=True)
    run_git(root=root, args=GIT_INIT)
    return root


def write_record(*, root: Path, data: Optional[bytes]) -> None:
    """The mode record of the clone at ``root`` holding exactly ``data``; none for ``NO_RECORD``."""
    path = root / GIT_DIR_NAME / RECORD_FILE_NAME
    if data is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(data=data)


def normalized(*, text: str) -> str:
    """``text`` as the assertions read it: ``/`` for every backslash, case folded."""
    return text.replace(BACKSLASH, SLASH).casefold()


@dataclass
class Harness:
    """A ``git init`` project (``root``) and the fixtures one in-process run of the entry script needs."""

    root: Path
    monkeypatch: pytest.MonkeyPatch
    capsys: pytest.CaptureFixture[str]
    caplog: pytest.LogCaptureFixture

    @property
    def shown_record(self) -> str:
        """The mode record's path as ``install_mode`` names it (``Clone.record_path``): the resolved git common
        directory and the record's name, with ``/``."""
        return ((self.root / GIT_DIR_NAME).resolve() / RECORD_FILE_NAME).as_posix()

    def bind_companion(self) -> Path:
        """Issue #186's companion mode for ``root``, as ``companion bind`` leaves a clone: a ``git init`` checkout
        beside it whose ``origin`` is ``COMPANION_ORIGIN`` and which holds the settings and the token, the framework
        root's (``_bind_framework_root``), and a root record in ``root``'s ``.git`` naming that checkout, resolved. The
        checkout, resolved."""
        checkout = init_clone(root=self.root.parent / COMPANION_CHECKOUT_NAME).resolve()
        run_git(root=checkout, args=(*GIT_ADD_ORIGIN, COMPANION_ORIGIN))
        fx.write_config(root=checkout, config=CONFIG)
        document = json.dumps(obj={ROOT_MEMBER: checkout.as_posix()}) + LINE_END
        (self.root / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME).write_bytes(data=document.encode(encoding=TEXT_ENCODING))
        return checkout

    def run(self, *, argv: Sequence[str], record: Optional[bytes], answers: Sequence[Answer] = ()) -> Run:
        """Run ``argv`` through a freshly loaded entry script's ``main`` in ``root``, whose mode record holds exactly
        ``record`` (none for ``NO_RECORD``), against a fresh fake host serving ``answers`` and ``403`` to anything
        else; a fresh ``StewardRecorder`` stands in for ``steward_delegate``."""
        write_record(root=self.root, data=record)
        fx.write_config(root=self.root, config=CONFIG)
        self.monkeypatch.chdir(path=self.root)
        fake = fx.FakeGitLab().install(monkeypatch=self.monkeypatch)
        for answer in answers:
            fake.script(method=answer.method, url=answer.url, status=answer.status, body=answer.body)
        for _ in range(UNSCRIPTED_ANSWERS):
            fake.script_next(status=FORBIDDEN, body=FORBIDDEN_ANSWER)
        wrapper = fx.load_wrapper(module_name=WRAPPER_MODULE)
        steward = StewardRecorder()
        self.monkeypatch.setattr(target=wrapper, name=STEWARD_DELEGATE, value=steward)
        logged = len(self.caplog.records)
        exit_code = fx.run_main(wrapper=wrapper, argv=argv)
        captured = self.capsys.readouterr()
        return Run(
            exit_code=exit_code,
            stdout=captured.out,
            stderr=captured.err,
            requests=tuple(fake.requests),
            steward_calls=tuple(steward.calls),
            messages=tuple(entry.getMessage() for entry in self.caplog.records[logged:]),
        )


@pytest.fixture
def harness(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> Harness:
    caplog.set_level(level=logging.DEBUG)
    return Harness(root=init_clone(root=tmp_path / CLONE_NAME), monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


def outcome_of(*, run: Run) -> str:
    """``run`` described for an assertion message."""
    sent_requests = [f"{request.method} {request.url}" for request in run.requests]
    return (
        f"exit {run.exit_code}; stdout {run.stdout!r}; stderr {run.stderr!r}; requests {sent_requests}; "
        f"steward {list(run.steward_calls)}; logged {list(run.messages)}"
    )


def sent(*, run: Run) -> List[Tuple[str, str]]:
    """``(method, url)`` of each request ``run`` sent, in order."""
    return [(request.method, request.url) for request in run.requests]


def exchanges(*, run: Run) -> List[Tuple[str, str, Optional[bytes]]]:
    """``(method, url, body)`` of each request ``run`` sent, in order; the headers, which carry the token, left out."""
    return [(request.method, request.url, request.body) for request in run.requests]


def naming(*, run: Run, texts: Sequence[str]) -> List[str]:
    """The messages ``run`` logged that hold every one of ``texts``, each read with ``/`` and case folded."""
    wanted = [normalized(text=text) for text in texts]
    return [message for message in run.messages if all(piece in normalized(text=message) for piece in wanted)]


def verb_words(*, argv: Sequence[str]) -> str:
    """The verb of ``argv`` as the refusal names it: a group's subcommand by both words (``issue comment``), any other
    by its first (``enqueue-pr``, ``call``)."""
    return " ".join(argv[:2]) if argv[0] in GROUPS else argv[0]


def assert_refused(*, run: Run, texts: Sequence[str]) -> None:
    """Design C3 step 3 and AC-1.1: exit 2, no request, no steward, nothing printed, and exactly one log record holding
    every one of ``texts``; no log record holds the token."""
    assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), f"a refusal sent requests: {outcome_of(run=run)}"
    assert run.steward_calls == (), f"a refusal started the steward: {outcome_of(run=run)}"
    assert run.stdout == "", outcome_of(run=run)
    refusals = naming(run=run, texts=texts)
    assert len(refusals) == 1, f"no single log record names {list(texts)}: {outcome_of(run=run)}"
    assert [message for message in run.messages if TOKEN in message] == [], "a log record holds the token"


def assert_same(*, run: Run, control: Run, record: str) -> None:
    """``run`` served as ``control`` was: the control sent a request or started the steward, and ``run`` exits the
    same, sends the same requests with the same bodies, gives the steward the same calls, and logs nothing naming the
    no-commit mode or the mode record."""
    assert control.requests or control.steward_calls, f"the control run sent nothing: {outcome_of(run=control)}"
    assert run.exit_code == control.exit_code, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert exchanges(run=run) == exchanges(run=control), f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert run.steward_calls == control.steward_calls, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert naming(run=run, texts=(NO_COMMIT_WORD,)) == [], outcome_of(run=run)
    assert naming(run=run, texts=(record,)) == [], outcome_of(run=run)


def assert_not_gated(*, operation_id: str) -> None:
    """The record ``operation_id`` is one ``call`` itself sends: in neither ``GATED_OPERATIONS`` nor
    ``DESTRUCTIVE_OPERATIONS``, so only the no-commit refusal can refuse it."""
    call_module = importlib.import_module(name=CALL_MODULE)
    assert operation_id not in call_module.GATED_OPERATIONS, f"{operation_id} is in GATED_OPERATIONS"
    assert operation_id not in call_module.DESTRUCTIVE_OPERATIONS, f"{operation_id} is in DESTRUCTIVE_OPERATIONS"


def leaf_namespace(*, parser: argparse.ArgumentParser, chosen: Dict[str, str]) -> argparse.Namespace:
    """The namespace ``parse_args`` gives a leaf subcommand given none of its own arguments: each action's default, the
    subcommand choices made on the way to it (``chosen``), and the handler its parser carries."""
    values: Dict[str, Any] = {
        action.dest: action.default for action in parser._actions if action.default != argparse.SUPPRESS
    }
    values.update(chosen)
    values[HANDLER] = parser.get_default(dest=HANDLER)
    return argparse.Namespace(**values)


def leaf_commands(
    *, parser: argparse.ArgumentParser, path: Tuple[str, ...] = (), chosen: Optional[Dict[str, str]] = None
) -> List[Tuple[Tuple[str, ...], argparse.Namespace]]:
    """Every leaf subcommand of ``parser``, by the words that choose it, with its ``leaf_namespace``."""
    choices = dict(chosen or {})
    choosers = [action for action in parser._actions if isinstance(action, argparse._SubParsersAction)]
    if not choosers:
        return [(path, leaf_namespace(parser=parser, chosen=choices))]
    leaves: List[Tuple[Tuple[str, ...], argparse.Namespace]] = []
    for chooser in choosers:
        for name, sub in chooser.choices.items():
            leaves.extend(leaf_commands(parser=sub, path=(*path, name), chosen={**choices, chooser.dest: name}))
    return leaves


def expected_kinds(*, wrapper: ModuleType) -> Dict[Tuple[str, ...], Any]:
    """This file's classification as ``_no_commit_kind`` returns it: ``REFUSED``, ``OPENS_PULL``, ``CLAIMS_WRITE``,
    ``CLAIMS_READ`` or None."""
    kinds: Dict[Tuple[str, ...], Any] = {command: getattr(wrapper, NAME_REFUSED) for command in REFUSED_COMMANDS}
    kinds.update({command: getattr(wrapper, NAME_OPENS_PULL) for command in OPENS_PULL_COMMANDS})
    kinds.update({command: getattr(wrapper, NAME_CLAIMS_WRITE) for command in CLAIMS_WRITE_COMMANDS})
    kinds.update({command: getattr(wrapper, NAME_CLAIMS_READ) for command in CLAIMS_READ_COMMANDS})
    kinds.update({command: None for command in ALLOWED_COMMANDS})
    return kinds


# --- AC-1.1 -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="argv", argvalues=REFUSED_ARGVS)
def test_every_refused_verb_exits_2_and_sends_nothing(argv: Tuple[str, ...], harness: Harness) -> None:
    """AC-1.1 (design C3 steps 1 to 3): a control run with no record sends the argv's request or starts the steward;
    with the no-commit record the same argv exits 2, sends no request, starts no steward, prints nothing, and logs one
    record naming the verb, ``no-commit`` and the record path. The write record of the ``call`` row is in neither
    ``GATED_OPERATIONS`` nor ``DESTRUCTIVE_OPERATIONS``."""
    control = harness.run(argv=argv, record=NO_RECORD)
    assert control.requests or control.steward_calls, f"the control run sent nothing: {outcome_of(run=control)}"
    if argv[0] == CALL:
        assert_not_gated(operation_id=argv[1])

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_NO_COMMIT))

    assert_refused(run=run, texts=(verb_words(argv=argv), NO_COMMIT_WORD, harness.shown_record))


def test_every_subcommand_is_classified() -> None:
    """AC-1.1, UB-3 (design C3 step 1; issue #191 design C4 Classification): every leaf of the entry script's parser
    and every delivery verb is in this file's refused set, opens a merge request, is ``call``, is a claims write or a
    claims read, or is in its allowed set, and ``_no_commit_kind`` gives each the kind this file gives it:
    ``REFUSED``, ``OPENS_PULL``, ``CLAIMS_WRITE``, ``CLAIMS_READ`` or None. ``issue start`` and ``issue release``
    are claims writes, ``issue claim-check`` and ``issue claims`` claims reads, and every other row is as #172 left it.
    A leaf is classified by the handler its parser carries, with the namespace ``parse_args`` would give it; a delivery
    verb by its name, with no namespace.

    Issue #186 design C4 (AC-2.1, UB-2; § The verb routing table): those kinds unchanged, the handler of each leaf of
    ``TRACKER_COMMANDS`` is in ``_tracker_handlers()`` and ``_is_tracker`` answers True for its namespace; every other
    leaf but ``call``, a pull-request verb, has a handler ``_tracker_handlers()`` does not hold and ``_is_tracker``
    answers False for it."""
    wrapper = fx.load_wrapper(module_name=WRAPPER_MODULE)
    missing = [name for name in (*NEW_WRAPPER_NAMES, *TEAM_WRAPPER_NAMES) if not hasattr(wrapper, name)]
    assert missing == [], f"{fx.WRAPPER_FILE} does not define design C3's and C4's {missing}"
    leaves = leaf_commands(parser=wrapper.build_parser())
    delivery = [(verb,) for verb in getattr(wrapper, NAME_DELIVERY_VERBS)]
    expected = expected_kinds(wrapper=wrapper)
    walked = {path for path, _ in leaves} | set(delivery)
    classified = set(expected) | {CALL_COMMAND}
    assert walked == classified, (
        f"unclassified subcommands: {sorted(walked - classified)}; classified but gone: {sorted(classified - walked)}"
    )
    classify = getattr(wrapper, NAME_KIND)

    found = {path: classify(argv=list(path), args=args) for path, args in leaves if path != CALL_COMMAND}
    found.update({path: classify(argv=list(path), args=None) for path in delivery})

    wrong = {path: (found.get(path), kind) for path, kind in expected.items() if found.get(path) != kind}
    assert wrong == {}, f"(returned, expected) per subcommand _no_commit_kind misclassifies: {wrong}"
    missing_tracker = [name for name in COMPANION_WRAPPER_NAMES if not hasattr(wrapper, name)]
    assert missing_tracker == [], f"{fx.WRAPPER_FILE} does not define issue #186 design C4's {missing_tracker}"
    handlers = getattr(wrapper, NAME_TRACKER_HANDLERS)()
    is_tracker = getattr(wrapper, NAME_IS_TRACKER)
    parsed = [(path, args) for path, args in leaves if path != CALL_COMMAND]
    held = {path for path, args in parsed if getattr(args, HANDLER) in handlers}
    judged = {path for path, args in parsed if is_tracker(args=args)}
    assert held == TRACKER_COMMANDS, (
        f"tracker verbs whose handler _tracker_handlers() lacks: {sorted(TRACKER_COMMANDS - held)}; pull-request "
        f"verbs whose handler it holds: {sorted(held - TRACKER_COMMANDS)}"
    )
    assert judged == TRACKER_COMMANDS, (
        f"tracker verbs _is_tracker answers False for: {sorted(TRACKER_COMMANDS - judged)}; pull-request verbs it "
        f"answers True for: {sorted(judged - TRACKER_COMMANDS)}"
    )


def test_a_write_record_call_is_refused_and_a_read_record_call_is_sent(harness: Harness) -> None:
    """AC-1.1, UB-3 (design C3 step 1, the Glossary's "Read record"): with the no-commit record, ``call`` of a ``GET``
    record and of a GraphQL query is sent; ``call`` of a ``POST`` record, of the same on another endpoint of its ID
    (``--endpoint``) and of a GraphQL mutation, none of them in ``GATED_OPERATIONS`` or ``DESTRUCTIVE_OPERATIONS``,
    exits 2 with nothing sent and one log record naming ``call``, ``no-commit`` and the record path."""
    no_commit = record_bytes(mode=MODE_NO_COMMIT)
    read = harness.run(argv=RETRIEVE_PROJECT, record=no_commit, answers=(RETRIEVE_PROJECT_ANSWER,))
    assert read.exit_code == EXIT_OK, outcome_of(run=read)
    assert sent(run=read) == [(METHOD_GET, project_url())], outcome_of(run=read)
    query = harness.run(argv=GRAPHQL_QUERY_CALL, record=no_commit, answers=(WORK_ITEM_ANSWER,))
    assert sent(run=query) == [(METHOD_POST, fx.GRAPHQL_URL)], outcome_of(run=query)

    for argv in WRITE_RECORD_CALLS:
        assert_not_gated(operation_id=argv[1])
        run = harness.run(argv=argv, record=no_commit)
        assert_refused(run=run, texts=(CALL, NO_COMMIT_WORD, harness.shown_record))


#: Issue #191 UB-3: `call` of the project label records on the claims place, the writes the team's claim verbs send
#: there, named with `--path id=` (the configured project is `id`'s default, `call`'s USAGE), each with the one request
#: it sends there with no record.
OP_CREATE_LABEL = "plan#create-a-project-label"
OP_DELETE_LABEL = "plan#delete-a-project-label"
CLAIMS_LABELS_URL = f"{fx.REST_BASE}/projects/{CLAIMS_SEGMENT}/labels"
CLAIMS_PLACE_WRITE_CALLS = (
    pytest.param(
        (
            CALL,
            OP_CREATE_LABEL,
            "--path",
            f"id={CLAIMS_PLACE}",
            "-f",
            f"name={CLAIM_LABEL}",
            "-f",
            f"color={LABEL_COLOR}",
        ),
        (METHOD_POST, CLAIMS_LABELS_URL),
        id="create-a-label-on-the-claims-place",
    ),
    pytest.param(
        (CALL, OP_DELETE_LABEL, "--path", f"id={CLAIMS_PLACE}", "--path", f"label_id={CLAIM_LABEL_ID}"),
        (METHOD_DELETE, f"{CLAIMS_LABELS_URL}/{CLAIM_LABEL_ID}"),
        id="delete-a-label-on-the-claims-place",
    ),
)


@pytest.mark.parametrize(argnames=("argv", "request_line"), argvalues=CLAIMS_PLACE_WRITE_CALLS)
def test_a_write_call_naming_the_claims_place_is_refused(
    argv: Tuple[str, ...], request_line: Tuple[str, str], harness: Harness
) -> None:
    """UB-3 (issue #191 design C4 Classification: `_call_kind` unchanged): ``call`` of a write record that names the
    claims place with ``--path id=``, in neither ``GATED_OPERATIONS`` nor ``DESTRUCTIVE_OPERATIONS``, sends its one
    request to the claims project with no record; with a team's record, whose claims place it is, it exits 2 with
    nothing sent and one log record naming ``call``, ``no-commit`` and the record path, so the claim verbs stay the only
    wrapper writes to the place."""
    assert_not_gated(operation_id=argv[1])
    control = harness.run(argv=argv, record=NO_RECORD)
    assert sent(run=control) == [request_line], outcome_of(run=control)

    run = harness.run(argv=argv, record=TEAM_RECORD)

    assert_refused(run=run, texts=(CALL, NO_COMMIT_WORD, harness.shown_record))


def test_the_merge_request_update_record_is_not_refused(harness: Harness) -> None:
    """AC-1.1 and the Glossary's exemption (design C3 step 1; § Correctness Properties names this row
    ``test_the_merge_request_update_is_sent_with_description_alone``): with the no-commit record,
    ``call ai-coding#update-a-merge-request`` given ``description`` alone, through ``--raw-field-file``, sends its one
    ``PUT`` with that description; given ``-f state_event=close`` beside it, or given ``--input``, it exits 2 with
    nothing sent and one log record naming ``call``, ``no-commit`` and the record path."""
    text = DESCRIPTION_TEXT + LINE_END
    (harness.root / DESCRIPTION_FILE).write_bytes(data=text.encode(encoding=TEXT_ENCODING))
    no_commit = record_bytes(mode=MODE_NO_COMMIT)

    alone = harness.run(argv=MR_UPDATE, record=no_commit, answers=(MR_UPDATE_ANSWER,))

    assert alone.exit_code == EXIT_OK, outcome_of(run=alone)
    assert sent(run=alone) == [(METHOD_PUT, MR_URL)], outcome_of(run=alone)
    assert alone.requests[0].json() == {FIELD_DESCRIPTION: DESCRIPTION_TEXT}, outcome_of(run=alone)
    for argv in (MR_UPDATE_WITH_STATE, MR_UPDATE_WITH_INPUT):
        run = harness.run(argv=argv, record=no_commit, answers=(MR_UPDATE_ANSWER,))
        assert_refused(run=run, texts=(CALL, NO_COMMIT_WORD, harness.shown_record))


def test_the_companion_creations_are_sent(harness: Harness) -> None:
    """AC-1.1 and the Glossary's exemption (design C3 step 1): with the no-commit record,
    ``call tenant-scale#create-a-project``, Rule 9's GitLab companion creation, sends its one ``POST /projects`` with
    its name and path, and logs nothing naming ``no-commit``."""
    run = harness.run(argv=CREATE_PROJECT, record=record_bytes(mode=MODE_NO_COMMIT), answers=(CREATE_PROJECT_ANSWER,))

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == [(METHOD_POST, CREATE_PROJECT_URL)], outcome_of(run=run)
    assert run.requests[0].json() == {FIELD_NAME: COMPANION_NAME, FIELD_PATH: COMPANION_NAME}, outcome_of(run=run)
    assert naming(run=run, texts=(NO_COMMIT_WORD,)) == [], outcome_of(run=run)


def test_enqueue_starts_no_steward(harness: Harness) -> None:
    """AC-1.1 (design C3, the delivery branch of ``_run``): ``enqueue-pr`` reaches the steward with no record; with the
    no-commit record it exits 2, starts no steward, sends nothing and logs one record naming ``enqueue-pr``,
    ``no-commit`` and the record path."""
    control = harness.run(argv=ENQUEUE, record=NO_RECORD)
    assert control.steward_calls == ((ENQUEUE[0], list(ENQUEUE[1:]), DELIVERY_HOST),), outcome_of(run=control)

    run = harness.run(argv=ENQUEUE, record=record_bytes(mode=MODE_NO_COMMIT))

    assert_refused(run=run, texts=(ENQUEUE[0], NO_COMMIT_WORD, harness.shown_record))


# --- AC-1.2 -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames=("data", "problem"), argvalues=UNREADABLE_RECORDS)
@pytest.mark.parametrize(argnames="argv", argvalues=UNREADABLE_WRITES)
def test_an_unreadable_record_refuses_a_write_naming_it(
    argv: Tuple[str, ...], data: bytes, problem: str, harness: Harness
) -> None:
    """AC-1.2 (design C3 step 2): a mode record ``install_mode`` cannot read (not JSON, not UTF-8, another mode)
    refuses a refused verb, a delivery verb among them, and ``mr create``: exit 2, nothing sent, no steward, and one
    log record naming the record path and its problem."""
    run = harness.run(argv=argv, record=data, answers=(NOTE_ANSWER, MR_CREATE_ANSWER))

    assert_refused(run=run, texts=(harness.shown_record, problem))


@pytest.mark.parametrize(argnames=("argv", "answers"), argvalues=UNREADABLE_READS)
def test_an_unreadable_record_leaves_a_read_alone(
    argv: Tuple[str, ...], answers: Tuple[Answer, ...], harness: Harness
) -> None:
    """AC-1.2, UB-3 (design C3 step 1: None returns before the record is read): with a record that is not JSON, a read
    and a delivery verb that lands nothing are served as with no record, and nothing logged names the record."""
    control = harness.run(argv=argv, record=NO_RECORD, answers=answers)

    run = harness.run(argv=argv, record=NOT_JSON_RECORD, answers=answers)

    assert_same(run=run, control=control, record=harness.shown_record)


# --- AC-6.4 -----------------------------------------------------------------------------------------------------------


def test_open_pull_is_sent_only_when_not_required(harness: Harness) -> None:
    """AC-6.4 (design C3 step 4): in a no-commit clone, ``mr create`` sends its ``POST`` when the record's disclosure
    answer is ``not-required``; with ``required``, and with no disclosure member (``unasked``), it exits 2 and sends
    nothing."""
    not_required = record_bytes(mode=MODE_NO_COMMIT, disclosure=DISCLOSURE_NOT_REQUIRED)
    opened = harness.run(argv=MR_CREATE, record=not_required, answers=(MR_CREATE_ANSWER,))
    assert opened.exit_code == EXIT_OK, outcome_of(run=opened)
    assert sent(run=opened) == [(METHOD_POST, MR_CREATE_URL)], outcome_of(run=opened)

    for disclosure in (DISCLOSURE_REQUIRED, None):
        record = record_bytes(mode=MODE_NO_COMMIT, disclosure=disclosure)
        run = harness.run(argv=MR_CREATE, record=record, answers=(MR_CREATE_ANSWER,))
        assert run.exit_code == EXIT_REFUSED, f"disclosure {disclosure!r}: {outcome_of(run=run)}"
        assert run.requests == (), f"disclosure {disclosure!r}: {outcome_of(run=run)}"


@pytest.mark.parametrize(argnames=("disclosure", "phrases"), argvalues=DISCLOSURE_REFUSALS)
def test_required_and_unasked_refuse_naming_the_answer(
    disclosure: Optional[str], phrases: Tuple[str, ...], harness: Harness
) -> None:
    """AC-6.4 (design C3 step 4): ``mr create`` refused for the answer ``required`` logs one record naming the verb,
    the record path and ``the disclosure answer required``; for ``unasked`` one naming ``the disclosure answer
    unasked`` and ``install_mode.py set --mode no-commit --disclosure``, the command the operator records it with."""
    run = harness.run(argv=MR_CREATE, record=record_bytes(mode=MODE_NO_COMMIT, disclosure=disclosure))

    assert_refused(run=run, texts=(MR_CREATE_WORDS, harness.shown_record, *phrases))


# --- UB-1, UB-3, UB-5 -------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames=("argv", "answers"), argvalues=(*COMMITTED_ROWS, *TRACKER_READ_ROWS))
def test_a_committed_record_sends_as_before(
    argv: Tuple[str, ...], answers: Tuple[Answer, ...], harness: Harness
) -> None:
    """UB-1: with the record ``{"mode": "committed"}``, ``issue comment``, ``enqueue-pr`` and ``mr create`` are served
    exactly as with no record: the same exit, requests and steward calls, and nothing logged naming the no-commit mode
    or the record. Issue #186 UB-1 (design C4 step 2: a mode other than ``no-commit`` is step 1's route): so are the
    tracker reads ``issue list``, ``issue show``, ``label list`` and ``call`` of a tracker read record."""
    control = harness.run(argv=argv, record=NO_RECORD, answers=answers)
    assert control.exit_code == EXIT_OK, outcome_of(run=control)

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_COMMITTED), answers=answers)

    assert_same(run=run, control=control, record=harness.shown_record)


@pytest.mark.parametrize(argnames="argv", argvalues=ALLOWED_ARGVS)
def test_reads_and_pushes_are_unchanged_in_no_commit(argv: Tuple[str, ...], harness: Harness) -> None:
    """UB-3 (design C3 step 1: None for every other subcommand): in a no-commit clone each subcommand that is not a
    refused verb (a read, a branch delete, a read record, a delivery verb that lands nothing) is served as with no
    record: the same exit, requests and steward calls, and nothing logged naming the no-commit mode or the record."""
    control = harness.run(argv=argv, record=NO_RECORD)

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_NO_COMMIT))

    assert_same(run=run, control=control, record=harness.shown_record)


def bound_companion(*, root: Path) -> Any:
    """What ``install_mode.bound_companion`` answers for the clone at ``root`` (issue #186 design C1): the companion
    checkout, resolved, in companion mode, else None. ``install_mode`` is the module beside the entry script, the one
    the wrapper imports."""
    install_mode = importlib.import_module(name=INSTALL_MODE_MODULE)
    assert hasattr(install_mode, NAME_BOUND_COMPANION), f"install_mode does not define {NAME_BOUND_COMPANION}"
    return install_mode.bound_companion(clone=install_mode.Clone.at(root=root))


@pytest.mark.parametrize(argnames=("argv", "record", "bound"), argvalues=MARKER_ROWS)
def test_the_marker_refusal_comes_first(argv: Tuple[str, ...], record: bytes, bound: bool, harness: Harness) -> None:
    """UB-5 (design C3: the no-commit refusal runs after ``_refuse_unless_ephemeral`` in both branches of ``_run``),
    and issue #191 UB-6 (design C4: still right after it, in both branches): with the test marker set, a project that
    is not an ``sff-test-*`` path and the no-commit record or a team's, a refused verb, a claims write and a claims
    read each exit 2 with nothing sent and no steward, and log one record naming the marker and none naming
    ``no-commit`` or the claims place. Issue #186 UB-5 (design C4: ``_route`` runs after ``_refuse_unless_ephemeral``,
    in place of the no-commit refusal): the same holds in companion mode, a companion checkout bound whose ``origin``
    names ``group/companion``, for a tracker write, a tracker read, a delivery verb and a team's claims write, and no
    log record names the companion or its checkout. That clone is in companion mode as ``install_mode`` reads it."""
    set_marker(monkeypatch=harness.monkeypatch, present=True)
    checkout = harness.bind_companion() if bound else None
    companion_texts = [COMPANION_PROJECT, *(() if checkout is None else (checkout.as_posix(),))]

    run = harness.run(argv=argv, record=record)

    if checkout is not None:
        read = bound_companion(root=harness.root)
        assert read == checkout, f"install_mode reads the companion {read}, not {checkout}: the clone is not bound"
    assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), outcome_of(run=run)
    assert run.steward_calls == (), outcome_of(run=run)
    assert len(naming(run=run, texts=(MARKER_OPTION,))) == 1, outcome_of(run=run)
    assert naming(run=run, texts=(NO_COMMIT_WORD,)) == [], outcome_of(run=run)
    assert naming(run=run, texts=(CLAIMS_PLACE,)) == [], outcome_of(run=run)
    assert [text for text in companion_texts if naming(run=run, texts=(text,))] == [], outcome_of(run=run)


# --- AC-1.1, UB-1: the import of install_mode -------------------------------------------------------------------------

#: `gitlab_wrapper.IMPORT_FAILED_LINE`: the refusal of a verb whose `import install_mode` raised (design C3 step 2),
#: asserted with `hasattr` before it is read.
NAME_IMPORT_FAILED_LINE = "IMPORT_FAILED_LINE"
#: `gitlab_wrapper.INSTALL_MODE_MODULE`: the mode script beside the entry script, imported by `_install_mode_module`.
INSTALL_MODE_MODULE = "install_mode"
INSTALL_MODE_FILE_NAME = f"{INSTALL_MODE_MODULE}.py"
#: The two `install_mode` stand-ins whose import raises, as `test_run_checks.install_mode_whose_import_raises` and
#: `install_mode_whose_import_raises_a_runtime_error` write them: one imports a module that exists nowhere, so its
#: ModuleNotFoundError names that module and not install_mode; the other raises a RuntimeError. Each with the kind and
#: the text of the error its import raises.
ABSENT_DEPENDENCY = "install_mode_dependency_that_exists_nowhere"
ABSENT_DEPENDENCY_SOURCE = f"import {ABSENT_DEPENDENCY}\n"
ABSENT_DEPENDENCY_TEXT = f"No module named {ABSENT_DEPENDENCY!r}"
RUNTIME_ERROR_TEXT = "the install_mode stand-in fails at import"
RUNTIME_ERROR_SOURCE = f"raise RuntimeError({RUNTIME_ERROR_TEXT!r})\n"
STAND_IN_DIR_NAME = "raising-install-mode"
IMPORT_FAILURES = (
    pytest.param(
        ABSENT_DEPENDENCY_SOURCE,
        ModuleNotFoundError.__name__,
        ABSENT_DEPENDENCY_TEXT,
        id="module-not-found-naming-another-module",
    ),
    pytest.param(RUNTIME_ERROR_SOURCE, RuntimeError.__name__, RUNTIME_ERROR_TEXT, id="runtime-error"),
)
#: The verbs `_install_mode_module` is reached for, each with the answers its control run meets and whether a failing
#: import refuses it: a handler verb, a delivery verb and the verb that opens a merge request, as AC-1.2's rows name
#: them, are refused; the claims reads of issue #191 (design C4 step 1: a failing import returns None for
#: `CLAIMS_READ`), the claim check (exit 0, the issue claimed by the in-progress label) and the list verb, read the
#: configured project as with no record; and so do issue #186's tracker reads (design C4 step 2: a failing import gives
#: a tracker read step 1's route, which reads the target as today).
WRITE_ANSWERS = (NOTE_ANSWER, MR_CREATE_ANSWER)
IMPORT_FAILURE_ROWS = (
    pytest.param(ISSUE_COMMENT, WRITE_ANSWERS, True, id="issue-comment"),
    pytest.param(ENQUEUE, WRITE_ANSWERS, True, id="enqueue-pr"),
    pytest.param(MR_CREATE, WRITE_ANSWERS, True, id="mr-create"),
    pytest.param(CLAIM_CHECK, CLAIM_CHECK_ANSWERS, False, id="issue-claim-check"),
    pytest.param(ISSUE_CLAIMS, CLAIMS_LIST_ANSWERS, False, id="issue-claims"),
    *flagged(rows=TRACKER_READ_ROWS, flag=False),
)


def hide_install_mode(*, monkeypatch: pytest.MonkeyPatch) -> None:
    """For the rest of the test, ``import install_mode`` raises a ModuleNotFoundError naming install_mode, as it does
    beside an entry script with no ``scripts/install_mode.py`` (an install older than #177): the import system raises
    it for a name ``sys.modules`` maps to None (``test_run_checks.hide_install_mode``). ``modules`` is ``sys.modules``
    typed so that it may be given None."""
    modules: Mapping[str, object] = sys.modules
    monkeypatch.setitem(dic=modules, name=INSTALL_MODE_MODULE, value=None)


def raise_on_import(*, monkeypatch: pytest.MonkeyPatch, directory: Path, source: str) -> None:
    """For the rest of the test, ``import install_mode`` runs ``source``: an ``install_mode.py`` written to
    ``directory``, which is put first on ``sys.path``, with ``sys.modules`` holding no install_mode
    (``test_run_checks.install_mode_whose_import_raises``)."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / INSTALL_MODE_FILE_NAME).write_text(data=source, encoding=TEXT_ENCODING)
    monkeypatch.delitem(dic=sys.modules, name=INSTALL_MODE_MODULE, raising=False)
    monkeypatch.syspath_prepend(path=str(directory))


@pytest.mark.parametrize(argnames=("argv", "answers", "refused"), argvalues=NO_INSTALL_MODE_ROWS)
def test_no_install_mode_beside_the_script_sends_as_before(
    argv: Tuple[str, ...], answers: Tuple[Answer, ...], refused: bool, harness: Harness
) -> None:
    """UB-1, an install older than #177 (design C3 step 2: where there is no ``install_mode`` beside the script it
    returns): with the no-commit record, ``issue comment``, ``enqueue-pr`` and ``mr create`` exit 2 while
    ``install_mode`` imports; once ``import install_mode`` raises the ModuleNotFoundError naming install_mode, the same
    argv in the same no-commit clone is served exactly as with no record: the same exit, 0, the same requests and
    steward calls, and nothing logged naming the no-commit mode, the record or ``install_mode``. Issue #186 UB-1
    (design C4 step 2: no module is step 1's route): the tracker reads ``issue list``, ``issue show``, ``label list``
    and ``call`` of a tracker read record, served as with no record in that clone while ``install_mode`` imports
    (UB-2), are served so once the import raises too."""
    no_commit = record_bytes(mode=MODE_NO_COMMIT)
    control = harness.run(argv=argv, record=NO_RECORD, answers=answers)
    assert control.exit_code == EXIT_OK, outcome_of(run=control)
    imported = harness.run(argv=argv, record=no_commit, answers=answers)
    if refused:
        assert imported.exit_code == EXIT_REFUSED, outcome_of(run=imported)
    else:
        assert_same(run=imported, control=control, record=harness.shown_record)
    hide_install_mode(monkeypatch=harness.monkeypatch)

    run = harness.run(argv=argv, record=no_commit, answers=answers)

    assert_same(run=run, control=control, record=harness.shown_record)
    assert naming(run=run, texts=(INSTALL_MODE_MODULE,)) == [], outcome_of(run=run)


@pytest.mark.parametrize(argnames=("source", "kind", "error_text"), argvalues=IMPORT_FAILURES)
@pytest.mark.parametrize(argnames=("argv", "answers", "refused"), argvalues=IMPORT_FAILURE_ROWS)
def test_an_import_of_install_mode_that_raises_refuses_naming_it(
    argv: Tuple[str, ...],
    answers: Tuple[Answer, ...],
    refused: bool,
    source: str,
    kind: str,
    error_text: str,
    harness: Harness,
) -> None:
    """AC-1.1 fail-closed (design C3 step 2: any other failure of the import refuses a ``REFUSED`` or ``OPENS_PULL``
    verb with exit 2, naming the import error): a control run with no record sends the argv's request or starts the
    steward; with the no-commit record and an ``install_mode`` whose import raises a ModuleNotFoundError naming another
    module, or a RuntimeError, the same argv exits 2, sends no request, starts no steward, prints nothing, and logs
    exactly one record naming the verb, ``install_mode``, the error's kind and its text, which is the entry script's
    ``IMPORT_FAILED_LINE`` filled in with them. UB-1 (issue #191 design C4 step 1: a failing import returns None for a
    ``CLAIMS_READ`` verb): the claim check and the list verb, whose control exits 0 having sent a ``GET``, are served
    as that control was (``assert_same``); and so, issue #186 UB-1 (design C4 step 2: a failing import gives a
    tracker read step 1's route), are ``issue list``, ``issue show``, ``label list`` and ``call`` of a tracker read
    record."""
    wrapper = fx.load_wrapper(module_name=WRAPPER_MODULE)
    assert hasattr(wrapper, NAME_IMPORT_FAILED_LINE), f"{fx.WRAPPER_FILE} does not define {NAME_IMPORT_FAILED_LINE}"
    verb = verb_words(argv=argv)
    expected = getattr(wrapper, NAME_IMPORT_FAILED_LINE).format(verb=verb, kind=kind, error=error_text)
    control = harness.run(argv=argv, record=NO_RECORD, answers=answers)
    assert control.requests or control.steward_calls, f"the control run sent nothing: {outcome_of(run=control)}"
    if not refused:
        assert control.exit_code == EXIT_OK, f"the control run failed: {outcome_of(run=control)}"
        assert control.requests[0].method == METHOD_GET, outcome_of(run=control)
    raise_on_import(monkeypatch=harness.monkeypatch, directory=harness.root.parent / STAND_IN_DIR_NAME, source=source)

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_NO_COMMIT), answers=answers)

    if not refused:
        assert_same(run=run, control=control, record=harness.shown_record)
        return
    assert_refused(run=run, texts=(verb, INSTALL_MODE_MODULE, kind, error_text))
    assert [message for message in run.messages if message == expected] == [expected], outcome_of(run=run)


# --- AC-1.1, UB-3: a call no record declares --------------------------------------------------------------------------

#: `call` of an ID no record declares on the endpoint given (design C3 step 1: left to the handler, whose
#: `call.prepare_call` refuses it in `registry.lookup` with exit 2 before any request): an ID no family and no
#: `graphql_only` record declares, a write record's ID on an endpoint none of its records declares, and a GraphQL
#: mutation given an endpoint. Each with the words of the handler's refusal (`registry.lookup`'s `ValueError`).
OP_UNDECLARED = "plan#an-operation-no-record-declares"
NOTES_ON_MR = "POST /projects/:id/merge_requests/:merge_request_iid/notes"
GRAPHQL_ENDPOINT = "POST /graphql"
UNKNOWN_ID_CALL = (CALL, OP_UNDECLARED)
OTHER_ENDPOINT_CALL = (
    CALL,
    OP_AWARD_EMOJI,
    "--path",
    f"merge_request_iid={MR_IID}",
    "-f",
    "name=thumbsup",
    "--endpoint",
    NOTES_ON_MR,
)
GRAPHQL_ENDPOINT_CALL = (*GRAPHQL_MUTATION_CALL, "--endpoint", GRAPHQL_ENDPOINT)
UNDECLARED_CALL_ARGVS = (UNKNOWN_ID_CALL, OTHER_ENDPOINT_CALL, GRAPHQL_ENDPOINT_CALL)
PHRASE_UNKNOWN_ID = "unknown operation id"
PHRASE_NOT_ITS_ENDPOINT = "is none of its endpoints"
PHRASE_TAKES_NO_ENDPOINT = "takes no endpoint"
UNDECLARED_CALLS = (
    pytest.param(UNKNOWN_ID_CALL, PHRASE_UNKNOWN_ID, id="unknown-id"),
    pytest.param(OTHER_ENDPOINT_CALL, PHRASE_NOT_ITS_ENDPOINT, id="write-id-on-another-endpoint"),
    pytest.param(GRAPHQL_ENDPOINT_CALL, PHRASE_TAKES_NO_ENDPOINT, id="graphql-mutation-given-an-endpoint"),
)
#: The words of design C3 step 3's refusal (`gitlab_wrapper.NO_COMMIT_LINE`), which a call the handler refuses does not
#: meet.
PHRASE_NO_COMMIT_REFUSAL = "this clone is a no-commit install"


def test_a_call_no_record_declares_is_left_to_the_handler() -> None:
    """AC-1.1, UB-3 (design C3 step 1: an ID no record declares is left to the handler): each argv parsed by the entry
    script's parser, ``_no_commit_kind`` gives None to ``call`` of an ID no record declares, of a write record's ID on
    an endpoint none of its records declares, and of a GraphQL mutation given an endpoint; and ``REFUSED`` to the write
    records of ``WRITE_RECORD_CALLS``, the same IDs on endpoints they declare among them."""
    wrapper = fx.load_wrapper(module_name=WRAPPER_MODULE)
    missing = [name for name in NEW_WRAPPER_NAMES if not hasattr(wrapper, name)]
    assert missing == [], f"{fx.WRAPPER_FILE} does not define design C3's {missing}"
    parser = wrapper.build_parser()
    classify = getattr(wrapper, NAME_KIND)

    declared = {argv: classify(argv=list(argv), args=parser.parse_args(args=list(argv))) for argv in WRITE_RECORD_CALLS}
    undeclared = {
        argv: classify(argv=list(argv), args=parser.parse_args(args=list(argv))) for argv in UNDECLARED_CALL_ARGVS
    }

    assert declared == {argv: getattr(wrapper, NAME_REFUSED) for argv in WRITE_RECORD_CALLS}, declared
    assert undeclared == {argv: None for argv in UNDECLARED_CALL_ARGVS}, undeclared


@pytest.mark.parametrize(argnames=("argv", "phrase"), argvalues=UNDECLARED_CALLS)
def test_a_call_no_record_declares_meets_the_handlers_refusal(
    argv: Tuple[str, ...], phrase: str, harness: Harness
) -> None:
    """AC-1.1, UB-3 (design C3 step 1: the handler refuses an ID no record declares with exit 2 before any request):
    with no record, the ``call`` exits 2, sends nothing and logs one record holding the handler's refusal; with the
    no-commit record it is served the same: exit 2, no request, no steward, the same log records, and none of them
    holding the no-commit refusal or the record path."""
    control = harness.run(argv=argv, record=NO_RECORD)
    assert control.exit_code == EXIT_REFUSED, outcome_of(run=control)
    assert control.requests == (), outcome_of(run=control)
    assert len(naming(run=control, texts=(phrase,))) == 1, outcome_of(run=control)

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_NO_COMMIT))

    assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), outcome_of(run=run)
    assert run.steward_calls == (), outcome_of(run=run)
    assert run.messages == control.messages, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert naming(run=run, texts=(PHRASE_NO_COMMIT_REFUSAL,)) == [], outcome_of(run=run)
    assert naming(run=run, texts=(harness.shown_record,)) == [], outcome_of(run=run)
