"""Tests of the product GitLab wrapper's companion route (issue #186 design C4; AC-1.1 to AC-1.3, AC-2.1, AC-3.1,
AC-3.2, AC-8.1, UB-3, UB-4).

A clone is in companion mode when its mode record, ``framework-install-mode.json`` in its git common directory, holds
``"mode": "no-commit"`` and its root record, ``framework-root.json`` beside it, names a companion checkout
(``install_mode.bound_companion``). There ``scripts/gitlab_wrapper.py`` sends every tracker verb of the requirements'
Glossary to the companion, the project its checkout's ``origin`` names on ``gitlab.hostname`` (or on the host of the
working directory's own ``origin``), after two identity reads, ``tenant-scale#retrieve-a-project`` of the companion and
then of the configured ``gitlab.project_id``, the target: it runs as a committed install runs it against the companion,
writes included and the claim verbs on their committed bodies whatever claims place the record holds. A ``call`` of a
tracker record defaults to the companion, a read record goes where its path values name, and a tracker-write ``call``
naming another project, a numeric ``id`` included, exits 2 before any request. A companion that cannot be named, that is
the target (its path in other case, or the same ``id``), whose identity reads fail or answer no integer ``id``, or
whose read answers a ``path_with_namespace`` its ``origin`` does not hold, refuses every tracker verb with exit 2 and
one log record naming the checkout; under the test marker so does a companion that is no ``<namespace>/sff-test-*``
path.
Every pull-request verb still addresses the target as #172 leaves it, the refused ones still refused.

The seams are ``test_gitlab_wrapper_team_claims.py``'s: ``main(argv=...)`` of a freshly loaded entry script
(``gitlab_wrapper_fixtures.load_wrapper`` and ``run_main``), a fresh ``FakeGitLab`` per run recording every request,
the socket guard, and a ``StewardRecorder`` in place of ``steward_delegate``. The world (design § Testing Strategy) is a
``git init`` target clone whose ``origin`` names the target and whose ``.git`` holds the mode record and a root record
naming a ``git init`` companion checkout with an ``origin``; the settings and the token file
(``gitlab_wrapper_fixtures.write_config``) lie in the companion checkout, the framework root after the bind, and name
the target. A committed control, a ``git init`` clone with no record whose settings name the companion (or, for a
pull-request verb, the target), is "as its committed run". The fake answers each scripted request for its method and
URL in every order of the caller's query pairs (``orderings``) and ``403`` to any other, so a wrapper without the
companion route meets an answer and exits with a status the test asserts. The refusals are log records (``main`` logs a
``GitLabNoCommitRefusedError``); "nothing was sent" is an empty request list.

Red before C4: every row but ``test_pull_request_verbs_address_the_target`` and
``test_refused_pull_request_verbs_stay_refused_in_companion_mode``, which pass before, fails on its exit code, its
requests or its log record (today a tracker read goes to the target and a tracker write gets the no-commit line).

``test_an_unusable_root_record_refuses_a_tracker_read_and_write`` holds design C4 step 2's raise of any other
``install_mode`` error: a root record naming no usable root when the companion read meets it (the product's
``install_mode.Clone.at`` behind a stand-in that rewrites the record first, since ``_bind_framework_root`` refuses such
a record before the route is decided) exits 1 with the record's message and nothing sent.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_wrapper_companion.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import logging
import os
import shutil
import subprocess
import sys
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, NamedTuple, Optional, Protocol, Sequence, Tuple

import pytest

HERE = Path(__file__).resolve().parent
FIXTURES_FILE = HERE / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"


def load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process as ``test_gitlab_wrapper_team_claims.load_fixtures`` loads
    it (it is neither a test module nor a package member)."""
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

WRAPPER_MODULE = "gitlab_wrapper_companion_under_test"
STEWARD_DELEGATE = "steward_delegate"

EXIT_OK = 0
#: A GitLab API error or a refused claim (`gitlab_wrapper.EXIT_API_ERROR`).
EXIT_API_ERROR = 1
#: A refusal before any request (`gitlab_wrapper.EXIT_PROJECT_REFUSED`, design § Error handling).
EXIT_REFUSED = 2
#: `issue claim-check` on an open issue with no claim.
EXIT_CLAIM_UNCLAIMED = 3
#: `issue search` with no hit.
EXIT_NO_HIT = 10

# The keys of the settings `gitlab_wrapper_fixtures.write_config` takes.
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
TOKEN = "glpat-companion-route-test"  # pragma: allowlist secret

# The keys of the fake host's answers (rest/plan.md "Issues API", "Notes API" and "Project labels API",
# rest/tenant-scale.md "Retrieve a project", rest/ai-coding.md "Merge requests API", rest/verify.md "Pipelines API").
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
FIELD_ASSIGNEES = "assignees"
FIELD_ASSIGNEE = "assignee"
FIELD_USERNAME = "username"
FIELD_NAME = "name"
FIELD_COLOR = "color"
FIELD_DESCRIPTION = "description"
FIELD_MESSAGE = "message"
FIELD_BODY = "body"
FIELD_NOTEABLE_IID = "noteable_iid"
FIELD_PATH_WITH_NAMESPACE = "path_with_namespace"
FIELD_STATUS = "status"
FIELD_WEB_URL = "web_url"
FIELD_ADD_LABELS = "add_labels"
FIELD_ASSIGNEE_IDS = "assignee_ids"
FIELD_DATA = "data"
FIELD_WORK_ITEM = "workItem"

# The mode record (`install_mode` FILES) and the root record (`framework_settings.ROOT_RECORD_FILE_NAME`, issue #174
# design D3's text), written here and never read from the product.
GIT_DIR_NAME = ".git"
RECORD_FILE_NAME = "framework-install-mode.json"
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
FIELD_MODE = "mode"
FIELD_DISCLOSURE = "disclosure"
FIELD_CLAIMS = "claims"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_REQUIRED = "required"
DISCLOSURE_NOT_REQUIRED = "not-required"
RECORD_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"

# The test marker's option (`_common.TEST_MARKER_OPTION`) and the words of the refusals this file reads: #172's
# no-commit and disclosure lines, and design § Error handling's companion lines, each a part that names its condition.
MARKER_OPTION = "sff_test_marker"
NO_COMMIT_WORD = MODE_NO_COMMIT
PHRASE_REQUIRED = "the disclosure answer required"
PHRASE_UNASKED = "the disclosure answer unasked"
PHRASE_SET_COMMAND = "install_mode.py set --mode no-commit --disclosure"
PHRASE_UNNAMED = "cannot be named"
PHRASE_TARGET = "is the target"
PHRASE_UNCOMPARED = "could not be compared with the target"
PROBLEM_NOT_THE_TOP = "is not the top of a git checkout"
PROBLEM_NO_ORIGIN = "has no origin"
#: The start both of C1's grammar refusal (`its origin names no repository`) and of C4 step 3's
#: (`its origin names no project on <hostname>`).
PROBLEM_NAMES_NONE = "its origin names no"
PROBLEM_NO_PROJECT_ON_HOST = f"no project on {fx.HOST}"

# A message names a path with the platform's separator or with `/`; it is read with `/`, case folded.
BACKSLASH = "\\"
SLASH = "/"

# The git of the arrangement, as `test_gitlab_wrapper_team_claims.git_env` runs it, with the variables that point git
# at another repository removed from its environment (`git rev-parse --local-env-vars`).
GIT_PROGRAM = "git"
GIT_INIT = ("init", "-q")
GIT_REMOTE_ADD = ("remote", "add", "origin")
GIT_REMOTE_REMOVE = ("remote", "remove", "origin")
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
TARGET_DIR = "target"
COMPANION_DIR = "companion"
CONTROL_DIR = "control"
NESTED_DIR = "nested"

# The target, the companion and the other projects (design § Data: a GitLab companion is a path of two or more parts).
# The ids are long, so that no temporary path a message names holds one by chance.
TARGET_PATH = "group/target"
TARGET_PATH_OTHER_CASE = "Group/TARGET"
TARGET_ID = 8086421
COMPANION_PATH = "group/sff-test-companion"
COMPANION_PATH_CAPITALS = "Group/SFF-Test-Companion"
COMPANION_ID = 5550001
#: A name the companion's read may answer that its `origin` does not hold (C4 step 6, `NAME_NOT_HELD`).
RENAMED_PATH = "group/sff-test-renamed"
THIRD_PATH = "group/third"
CLAIMS_PATH = "group/claims"
CLAIMS_ID = "7700550011"
#: An `sff-test-*` target, which the test marker serves (`_refuse_unless_ephemeral`), and a companion that is no
#: `<namespace>/sff-test-*` path (AC-8.1).
EPHEMERAL_TARGET = "bestehorn-sff-test/sff-test-target"
NOT_TEST_COMPANION = "group/real"

# The origins: on `gitlab.hostname` over HTTPS, and in git's scp form on a host of their own (C4 step 3). A user's
# name in the authority, which no refusal may name (design § Security Considerations).
SSH_HOST = f"ssh.{fx.HOST}"
THIRD_HOST = "ssh.elsewhere.example.org"
OTHER_FORGE_HOST = "github.com"
USER_INFORMATION = "someone@"
LOCAL_ORIGIN = "/srv/git/group/sff-test-companion.git"
GIT_SUFFIX = ".git"


def https_origin(*, path: str, host: str = fx.HOST, user: str = "") -> str:
    """An HTTPS ``origin`` naming ``path`` on ``host``, ``user`` (``name@``) in its authority where given."""
    return f"https://{user}{host}/{path}{GIT_SUFFIX}"


def scp_origin(*, host: str, path: str) -> str:
    """An ``origin`` in git's scp form naming ``path`` on ``host``."""
    return f"git@{host}:{path}{GIT_SUFFIX}"


TARGET_ORIGIN = https_origin(path=TARGET_PATH)
COMPANION_ORIGIN = https_origin(path=COMPANION_PATH)

# The requests and the answers of the fake host.
METHOD_GET = "GET"
METHOD_POST = "POST"
METHOD_PUT = "PUT"
OK = 200
CREATED = 201
FORBIDDEN = 403
NOT_FOUND = 404
SERVER_ERROR = 500
FORBIDDEN_ANSWER = {FIELD_MESSAGE: "403 Forbidden"}
LABEL_NOT_FOUND = {FIELD_MESSAGE: "404 Label Not Found"}
PROJECT_NOT_FOUND = {FIELD_MESSAGE: "404 Project Not Found"}
SERVER_ERROR_ANSWER = {FIELD_MESSAGE: "500 Internal Server Error"}
#: The `403` answers queued for requests no test scripts: more than the longest run here sends.
UNSCRIPTED_ANSWERS = 12
#: The transport's own query pairs of a list read, which it appends after the caller's (`transport.pages`).
PAGING_PARAMETERS = ("per_page", "page")
PAIR_SEPARATOR = "&"
QUERY_SEPARATOR = "?"
VALUE_SEPARATOR = "="
HEADER_NEXT_PAGE = "x-next-page"
PER_PAGE = "per_page=100"
USER_URL = f"{fx.REST_BASE}/user"

# The issue, the users, the labels and the merge request the verbs read and write.
ISSUE_IID = 7
MR_IID = 21
PIPELINE_ID = 1201
ISSUE_TITLE = "Fix the parser"
NOTE_BODY = "Claimed; working on it."
IN_PROGRESS = "in-progress"
OTHER_LABEL = "needs-triage"
LABEL_NAME = "blocked"
LABEL_COLOR = "#d9534f"
LABEL_ID = 601
SOURCE_BRANCH = "feature/issue-7-parser"
TARGET_BRANCH = "main"
MR_TITLE = "Fix the parser on an empty file"
DEQUEUE_REASON = "withdrawn"
SEARCH_QUERY = "parser"
#: `issue search`'s scopes with no `--kind`, in merge order (`_issue_search.GitLabSearchForge.searches`).
SEARCH_SCOPES = ("issues", "merge_requests", "notes")
SEARCH_TYPE_BASIC = "search_type=basic"
STATE_OPENED = "opened"
STATE_CLOSED = "closed"
STATUS_SUCCESS = "success"
WORK_ITEM_ID = "gid://gitlab/WorkItem/1"
ME: Dict[str, Any] = {FIELD_ID: 42, FIELD_USERNAME: "maintainer"}
OTHER_USER: Dict[str, Any] = {FIELD_ID: 99, FIELD_USERNAME: "someone-else"}
NOTE_RECORD = {FIELD_ID: 501, FIELD_BODY: NOTE_BODY, FIELD_NOTEABLE_IID: ISSUE_IID}
MR_RECORD = {FIELD_IID: MR_IID, FIELD_TITLE: MR_TITLE}

# The claim label of issue ISSUE_IID, its read's query (a project label only), the list verb's query, the claimer and
# the claim record comment, written out here and never read from the product (issue #101 design.md D1 to D3).
CLAIM_LABEL = "sff-claim-7"
CLAIM_LABEL_ID = 611
CLAIM_COLOR = "#ededed"
NO_ANCESTOR_GROUPS = "include_ancestor_groups=false"
CLAIMS_SEARCH = "search=sff-claim-"
CLAIM_HOST = "build-host-1"
CLAIM_RUN = "run-0001"
CLAIMER_OPTIONS = ("--host", CLAIM_HOST, "--run-id", CLAIM_RUN)
CLAIM_DESCRIPTION = "host=build-host-1 run=run-0001"
OTHER_CLAIM_HOST = "other-host-2"
OTHER_HOST_DESCRIPTION = "host=other-host-2 run=run-0002"
CLAIM_RECORD = "Claimed for host build-host-1, run run-0001; claim label sff-claim-7."
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"
CLAIM_NOTE = {FIELD_ID: 502, FIELD_BODY: CLAIM_RECORD, FIELD_NOTEABLE_IID: ISSUE_IID}

# The subcommands, one argv each. The groups a refusal names by both words (`issue start`); any other verb by its name.
ISSUE = "issue"
LABEL = "label"
CALL = "call"
GROUPS = frozenset({ISSUE, LABEL, "mr", "pipeline", "ci"})
ISSUE_SHOW = (ISSUE, "show", str(ISSUE_IID))
ISSUE_COMMENT = (ISSUE, "comment", str(ISSUE_IID), "--body", NOTE_BODY)
ISSUE_START = (ISSUE, "start", str(ISSUE_IID), *CLAIMER_OPTIONS)
ISSUE_START_PLAIN = (ISSUE, "start", str(ISSUE_IID))
ISSUE_RELEASE = (ISSUE, "release", str(ISSUE_IID), *CLAIMER_OPTIONS)
ISSUE_CLAIM_CHECK = (ISSUE, "claim-check", str(ISSUE_IID))
ISSUE_CLAIMS = (ISSUE, "claims")
OP_SHOW_ISSUE = "plan#retrieve-a-project-issue"
OP_CREATE_NOTE = "plan#create-an-issue-note"
OP_RETRIEVE_PROJECT = "tenant-scale#retrieve-a-project"
OP_UPDATE_MR = "ai-coding#update-a-merge-request"
OP_AWARD_EMOJI = "plan#add-an-emoji-reaction-to-a-resource"
OP_WORK_ITEM = "graphql#workItem"
OP_WORK_ITEM_UPDATE = "graphql#workItemUpdate"
AWARD_EMOJI_ON_MR = "POST /projects/:id/merge_requests/:merge_request_iid/award_emoji"
#: A tracker record's read and write, their path values naming no project (`id` defaults to the configured project).
CALL_READ = (CALL, OP_SHOW_ISSUE, "--path", f"issue_iid={ISSUE_IID}")
CALL_WRITE = (CALL, OP_CREATE_NOTE, "--path", f"issue_iid={ISSUE_IID}", "-f", f"body={NOTE_BODY}")
MR_CREATE = ("mr", "create", "--source", SOURCE_BRANCH, "--target", TARGET_BRANCH, "--title", MR_TITLE)


def naming_call(*, argv: Sequence[str], project: str) -> Tuple[str, ...]:
    """The ``call`` ``argv`` with ``--path id=<project>`` before its other options: its path values name ``project``."""
    return (argv[0], argv[1], "--path", f"id={project}", *argv[2:])


# --- The fake host's answers ------------------------------------------------------------------------------------------


class Answer(NamedTuple):
    """One response the fake host serves for its method and URL, in any order of the URL's own query pairs."""

    method: str
    url: str
    body: Any = None
    status: int = OK
    headers: Tuple[Tuple[str, str], ...] = ()


class AnswerBuilder(Protocol):
    """The answers a verb's committed run meets on ``project``."""

    def __call__(self, *, project: str) -> Tuple[Answer, ...]: ...


def segment(*, project: Any) -> str:
    """``project`` as ONE path segment, ``/`` written ``%2F`` (conventions.md "URL-encoding path parameters")."""
    return urllib.parse.quote(string=str(project), safe="")


def project_url(*, project: Any, suffix: str = "") -> str:
    """``/projects/:id`` of ``project``, plus ``suffix``, under the fake host's REST base."""
    return f"{fx.REST_BASE}/projects/{segment(project=project)}{suffix}"


def with_query(*, url: str, pairs: Sequence[str]) -> str:
    """``url`` with the already-encoded ``pairs`` as its query, in the order given."""
    return f"{url}{QUERY_SEPARATOR}{PAIR_SEPARATOR.join(pairs)}"


def issues_url(*, project: Any) -> str:
    return project_url(project=project, suffix="/issues")


def issue_url(*, project: Any) -> str:
    return f"{issues_url(project=project)}/{ISSUE_IID}"


def notes_url(*, project: Any) -> str:
    return f"{issue_url(project=project)}/notes"


def labels_url(*, project: Any) -> str:
    return project_url(project=project, suffix="/labels")


def claim_label_url(*, project: Any) -> str:
    """The claim label's read: by title, a project label only (issue #101 design.md D1)."""
    return with_query(url=f"{labels_url(project=project)}/{CLAIM_LABEL}", pairs=(NO_ANCESTOR_GROUPS,))


def issue_record(
    *, state: str = STATE_OPENED, labels: Sequence[str] = (), assignees: Sequence[Mapping[str, Any]] = ()
) -> Dict[str, Any]:
    """An issue as ``GET /projects/:id/issues/:issue_iid`` returns it, with the fields the verbs read."""
    people = [dict(person) for person in assignees]
    return {
        FIELD_ID: 9000 + ISSUE_IID,
        FIELD_IID: ISSUE_IID,
        FIELD_TITLE: ISSUE_TITLE,
        FIELD_STATE: state,
        FIELD_LABELS: list(labels),
        FIELD_ASSIGNEES: people,
        FIELD_ASSIGNEE: people[0] if people else None,
    }


def label_record(*, description: str, name: str = CLAIM_LABEL, label_id: int = CLAIM_LABEL_ID) -> Dict[str, Any]:
    """A project label as the Project labels API returns and lists it."""
    return {FIELD_ID: label_id, FIELD_NAME: name, FIELD_COLOR: CLAIM_COLOR, FIELD_DESCRIPTION: description}


def project_body(*, project_id: Any, path: Any) -> Dict[str, Any]:
    """A project as ``tenant-scale#retrieve-a-project`` answers it: its ``id`` and ``path_with_namespace``."""
    return {FIELD_ID: project_id, FIELD_PATH_WITH_NAMESPACE: path}


COMPANION_BODY = project_body(project_id=COMPANION_ID, path=COMPANION_PATH)
TARGET_BODY = project_body(project_id=TARGET_ID, path=TARGET_PATH)


def identity_answers(
    *,
    companion: str = COMPANION_PATH,
    target: str = TARGET_PATH,
    companion_body: Any = COMPANION_BODY,
    target_body: Any = TARGET_BODY,
    companion_status: int = OK,
    target_status: int = OK,
) -> Tuple[Answer, Answer]:
    """C4 step 6's two identity reads, ``tenant-scale#retrieve-a-project`` of the companion and then of the target,
    answered as given."""
    return (
        Answer(method=METHOD_GET, url=project_url(project=companion), body=companion_body, status=companion_status),
        Answer(method=METHOD_GET, url=project_url(project=target), body=target_body, status=target_status),
    )


def identity_requests(*, companion: str = COMPANION_PATH, target: str = TARGET_PATH) -> List[Tuple[str, str]]:
    """The two identity reads as ``sent`` reads them, the companion's first."""
    return [(METHOD_GET, project_url(project=companion)), (METHOD_GET, project_url(project=target))]


def label_absent(*, project: str) -> Answer:
    """The claim label's read answering ``404``: no claim."""
    return Answer(method=METHOD_GET, url=claim_label_url(project=project), body=LABEL_NOT_FOUND, status=NOT_FOUND)


def label_read(*, project: str, description: str) -> Answer:
    """The claim label's read answering a label of ``description``."""
    return Answer(method=METHOD_GET, url=claim_label_url(project=project), body=label_record(description=description))


def issue_list_answers(*, project: str) -> Tuple[Answer, ...]:
    url = with_query(url=issues_url(project=project), pairs=(PER_PAGE,))
    return (Answer(method=METHOD_GET, url=url, body=[issue_record()]),)


def issue_show_answers(*, project: str) -> Tuple[Answer, ...]:
    return (Answer(method=METHOD_GET, url=issue_url(project=project), body=issue_record()),)


def issue_search_answers(*, project: str) -> Tuple[Answer, ...]:
    """Each scope of ``issue search`` read to its end with no item (``analytics#search-a-project``)."""
    return tuple(
        Answer(
            method=METHOD_GET,
            url=with_query(
                url=project_url(project=project, suffix="/search"),
                pairs=(f"scope={scope}", f"search={SEARCH_QUERY}", SEARCH_TYPE_BASIC, PER_PAGE),
            ),
            body=[],
            headers=((HEADER_NEXT_PAGE, ""),),
        )
        for scope in SEARCH_SCOPES
    )


def issue_create_answers(*, project: str) -> Tuple[Answer, ...]:
    return (Answer(method=METHOD_POST, url=issues_url(project=project), body=issue_record(), status=CREATED),)


def issue_comment_answers(*, project: str) -> Tuple[Answer, ...]:
    return (Answer(method=METHOD_POST, url=notes_url(project=project), body=NOTE_RECORD, status=CREATED),)


def issue_start_answers(*, project: str) -> Tuple[Answer, ...]:
    """A committed ``issue start`` that acquires the claim (issue #101 design.md D3): the issue, the token's user, the
    claim label (absent), its create, the claim record comment, ONE claim ``PUT``, and the re-reads."""
    claimed = issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME,))
    return (
        Answer(method=METHOD_GET, url=issue_url(project=project), body=issue_record(labels=(OTHER_LABEL,))),
        Answer(method=METHOD_GET, url=USER_URL, body=ME),
        label_absent(project=project),
        Answer(
            method=METHOD_POST,
            url=labels_url(project=project),
            body=label_record(description=CLAIM_DESCRIPTION),
            status=CREATED,
        ),
        Answer(method=METHOD_POST, url=notes_url(project=project), body=CLAIM_NOTE, status=CREATED),
        Answer(method=METHOD_PUT, url=issue_url(project=project), body=claimed),
        Answer(method=METHOD_GET, url=issue_url(project=project), body=claimed),
        label_read(project=project, description=CLAIM_DESCRIPTION),
    )


def issue_release_answers(*, project: str) -> Tuple[Answer, ...]:
    """A committed ``issue release`` of an issue with no claim label (issue #101 design.md D4): the label's read, then
    the issue step."""
    held = issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME,))
    return (
        label_absent(project=project),
        Answer(method=METHOD_GET, url=issue_url(project=project), body=held),
        Answer(method=METHOD_GET, url=USER_URL, body=ME),
        Answer(method=METHOD_PUT, url=issue_url(project=project), body=issue_record(labels=(OTHER_LABEL,))),
    )


def claim_check_answers(*, project: str) -> Tuple[Answer, ...]:
    """A committed ``issue claim-check`` of an open issue with no claim: exit 3."""
    read = Answer(method=METHOD_GET, url=issue_url(project=project), body=issue_record(labels=(OTHER_LABEL,)))
    return (read, label_absent(project=project))


def issue_claims_answers(*, project: str) -> Tuple[Answer, ...]:
    url = with_query(url=labels_url(project=project), pairs=(NO_ANCESTOR_GROUPS, CLAIMS_SEARCH, PER_PAGE))
    return (Answer(method=METHOD_GET, url=url, body=[label_record(description=CLAIM_DESCRIPTION)]),)


def issue_update_answers(*, project: str) -> Tuple[Answer, ...]:
    """The one ``PUT`` of ``label-add``, ``label-remove`` and ``close``."""
    return (Answer(method=METHOD_PUT, url=issue_url(project=project), body=issue_record(labels=(OTHER_LABEL,))),)


def issue_assign_answers(*, project: str) -> Tuple[Answer, ...]:
    return (
        Answer(method=METHOD_GET, url=USER_URL, body=ME),
        Answer(method=METHOD_PUT, url=issue_url(project=project), body=issue_record(assignees=(ME,))),
    )


def issue_reopen_answers(*, project: str) -> Tuple[Answer, ...]:
    return (
        Answer(method=METHOD_GET, url=issue_url(project=project), body=issue_record(state=STATE_CLOSED)),
        Answer(method=METHOD_PUT, url=issue_url(project=project), body=issue_record()),
    )


def label_list_answers(*, project: str) -> Tuple[Answer, ...]:
    url = with_query(url=labels_url(project=project), pairs=(PER_PAGE,))
    return (Answer(method=METHOD_GET, url=url, body=[label_record(description="", name=LABEL_NAME)]),)


def label_create_answers(*, project: str) -> Tuple[Answer, ...]:
    created = label_record(description="", name=LABEL_NAME, label_id=LABEL_ID)
    return (Answer(method=METHOD_POST, url=labels_url(project=project), body=created, status=CREATED),)


class TrackerVerb(NamedTuple):
    """One tracker verb of the Glossary: its argv, the answers its committed run meets, and that run's exit code."""

    argv: Tuple[str, ...]
    answers: AnswerBuilder
    exit_code: int = EXIT_OK


#: The GitLab tracker verbs of the requirements' Glossary and a `call` of a tracker record, read and write.
TRACKER_VERB_TABLE: Tuple[Tuple[str, TrackerVerb], ...] = (
    ("issue-list", TrackerVerb(argv=(ISSUE, "list"), answers=issue_list_answers)),
    ("issue-show", TrackerVerb(argv=ISSUE_SHOW, answers=issue_show_answers)),
    (
        "issue-search",
        TrackerVerb(argv=(ISSUE, "search", SEARCH_QUERY), answers=issue_search_answers, exit_code=EXIT_NO_HIT),
    ),
    ("issue-create", TrackerVerb(argv=(ISSUE, "create", "--title", ISSUE_TITLE), answers=issue_create_answers)),
    ("issue-comment", TrackerVerb(argv=ISSUE_COMMENT, answers=issue_comment_answers)),
    ("issue-start", TrackerVerb(argv=ISSUE_START, answers=issue_start_answers)),
    ("issue-release", TrackerVerb(argv=ISSUE_RELEASE, answers=issue_release_answers)),
    (
        "issue-claim-check",
        TrackerVerb(argv=ISSUE_CLAIM_CHECK, answers=claim_check_answers, exit_code=EXIT_CLAIM_UNCLAIMED),
    ),
    ("issue-claims", TrackerVerb(argv=ISSUE_CLAIMS, answers=issue_claims_answers)),
    (
        "issue-label-add",
        TrackerVerb(argv=(ISSUE, "label-add", str(ISSUE_IID), "--labels", OTHER_LABEL), answers=issue_update_answers),
    ),
    (
        "issue-label-remove",
        TrackerVerb(
            argv=(ISSUE, "label-remove", str(ISSUE_IID), "--labels", OTHER_LABEL), answers=issue_update_answers
        ),
    ),
    ("issue-assign", TrackerVerb(argv=(ISSUE, "assign", str(ISSUE_IID), "--me"), answers=issue_assign_answers)),
    ("issue-close", TrackerVerb(argv=(ISSUE, "close", str(ISSUE_IID)), answers=issue_update_answers)),
    ("issue-reopen", TrackerVerb(argv=(ISSUE, "reopen", str(ISSUE_IID)), answers=issue_reopen_answers)),
    ("label-list", TrackerVerb(argv=(LABEL, "list"), answers=label_list_answers)),
    (
        "label-create",
        TrackerVerb(argv=(LABEL, "create", "--name", LABEL_NAME, "--color", LABEL_COLOR), answers=label_create_answers),
    ),
    ("call-tracker-read", TrackerVerb(argv=CALL_READ, answers=issue_show_answers)),
    ("call-tracker-write", TrackerVerb(argv=CALL_WRITE, answers=issue_comment_answers)),
)
TRACKER_VERBS = tuple(pytest.param(verb, id=case_id) for case_id, verb in TRACKER_VERB_TABLE)
TRACKER_ARGVS = tuple(pytest.param(verb.argv, id=case_id) for case_id, verb in TRACKER_VERB_TABLE)
#: The claim verbs and the list verb (AC-1.2), and a read and a write for the case rows.
CLAIM_VERB_IDS = frozenset({"issue-start", "issue-release", "issue-claim-check", "issue-claims"})
CLAIM_VERBS = tuple(pytest.param(verb, id=case_id) for case_id, verb in TRACKER_VERB_TABLE if case_id in CLAIM_VERB_IDS)
CASE_VERB_IDS = frozenset({"issue-show", "issue-comment"})
CASE_VERBS = tuple(pytest.param(verb, id=case_id) for case_id, verb in TRACKER_VERB_TABLE if case_id in CASE_VERB_IDS)


# --- The records and the checkouts ------------------------------------------------------------------------------------


def record_bytes(*, disclosure: Optional[str] = DISCLOSURE_NOT_REQUIRED, claims: Optional[str] = None) -> bytes:
    """A no-commit mode record, then ``disclosure`` and ``claims`` where given, as ``install_mode.record_mode`` writes
    it: indent 2 and a line feed."""
    document: Dict[str, Any] = {FIELD_MODE: MODE_NO_COMMIT}
    if disclosure is not None:
        document[FIELD_DISCLOSURE] = disclosure
    if claims is not None:
        document[FIELD_CLAIMS] = claims
    return (json.dumps(obj=document, indent=RECORD_INDENT) + LINE_END).encode(encoding=TEXT_ENCODING)


#: The record of the E2E's no-commit clone (`install_mode.py set --mode no-commit --disclosure not-required`).
COMPANION_RECORD = record_bytes()


def git_env() -> Dict[str, str]:
    """This process's environment without the variables that point git at another repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if name not in GIT_LOCAL_ENV and not name.startswith(GIT_CONFIG_PREFIXES)
    }


def git(*, directory: Path, args: Sequence[str], must_succeed: bool = True) -> None:
    """``git <args>`` in ``directory``; a failure fails the test unless ``must_succeed`` is false."""
    completed = subprocess.run(
        args=[GIT_PROGRAM, *args],
        cwd=str(directory),
        env=git_env(),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    if must_succeed:
        assert completed.returncode == 0, f"git {' '.join(args)} failed in {directory}: {completed.stderr}"


def init_checkout(*, root: Path, origin: Optional[str]) -> Path:
    """``root`` made a git repository of its own with ``git init``, its ``origin`` ``origin`` where given."""
    root.mkdir(parents=True, exist_ok=True)
    git(directory=root, args=GIT_INIT)
    if origin is not None:
        git(directory=root, args=(*GIT_REMOTE_ADD, origin))
    return root


def set_origin(*, directory: Path, url: Optional[str]) -> None:
    """``directory``'s ``origin`` made ``url``; none where ``url`` is None."""
    git(directory=directory, args=GIT_REMOTE_REMOVE, must_succeed=False)
    if url is not None:
        git(directory=directory, args=(*GIT_REMOTE_ADD, url))


def write_mode_record(*, clone: Path, data: bytes) -> None:
    (clone / GIT_DIR_NAME / RECORD_FILE_NAME).write_bytes(data=data)


def write_root_record(*, clone: Path, checkout: Path) -> None:
    """The root record ``companion bind`` writes (issue #174 design D3): ``{"root": <checkout, resolved, with />}`` and
    a line feed."""
    document = {ROOT_MEMBER: checkout.resolve().as_posix()}
    record = clone / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    record.write_bytes(data=(json.dumps(obj=document) + LINE_END).encode(encoding=TEXT_ENCODING))


def write_settings(*, root: Path, project: str) -> None:
    """The settings and the token file under ``root``, ``gitlab.project_id`` ``project``."""
    fx.write_config(root=root, config={FIELD_HOSTNAME: fx.HOST, FIELD_PROJECT_ID: project, FIELD_TOKEN: TOKEN})


def set_marker(*, monkeypatch: pytest.MonkeyPatch, present: bool) -> None:
    """Put the test marker in ``sys._xoptions``, as ``-X sff_test_marker`` does, or take it out, until the test ends."""
    if present:
        monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)
    else:
        monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


def orderings(*, url: str) -> List[str]:
    """``url`` with its query in every order its own pairs may be given, the paging pairs kept last in their order."""
    base, separator, query = url.partition(QUERY_SEPARATOR)
    if not separator:
        return [url]
    pairs = query.split(PAIR_SEPARATOR)
    own = [pair for pair in pairs if pair.partition(VALUE_SEPARATOR)[0] not in PAGING_PARAMETERS]
    paging = [pair for pair in pairs if pair.partition(VALUE_SEPARATOR)[0] in PAGING_PARAMETERS]
    return [
        f"{base}{QUERY_SEPARATOR}{PAIR_SEPARATOR.join([*order, *paging])}"
        for order in itertools.permutations(iterable=own)
    ]


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.install_socket_guard(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def _no_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test marker unless a test sets it."""
    set_marker(monkeypatch=monkeypatch, present=False)


# --- One run of the entry script --------------------------------------------------------------------------------------


@dataclass
class StewardRecorder:
    """Stands in for the entry script's ``steward_delegate``: records each delivery verb, its arguments and its host,
    never the token, and answers 0."""

    calls: List[Tuple[str, Tuple[str, ...], str]] = field(default_factory=list)

    def __call__(self, *, verb: str, args: List[str], token: str, host: str) -> int:
        del token  # the delegate's token is the settings'; nothing here judges it
        self.calls.append((verb, tuple(args), host))
        return EXIT_OK


@dataclass(frozen=True)
class Run:
    """One in-process run of the entry script: its exit code, what it wrote, the requests the fake host received, the
    steward's calls and the messages of the log records it emitted."""

    exit_code: Any
    stdout: str
    stderr: str
    requests: Tuple[Any, ...]
    steward_calls: Tuple[Tuple[str, Tuple[str, ...], str], ...]
    messages: Tuple[str, ...]


@dataclass
class World:
    """The target clone, the companion checkout and the committed control under ``base``, copied from ``templates``,
    and the fixtures one in-process run of the entry script needs."""

    base: Path
    templates: Path
    monkeypatch: pytest.MonkeyPatch
    capsys: pytest.CaptureFixture[str]
    caplog: pytest.LogCaptureFixture

    @property
    def target(self) -> Path:
        return self.base / TARGET_DIR

    @property
    def companion(self) -> Path:
        return self.base / COMPANION_DIR

    @property
    def control(self) -> Path:
        return self.base / CONTROL_DIR

    @property
    def shown_record(self) -> str:
        """The target's mode record as ``install_mode`` names it (``Clone.record_path``), with ``/``."""
        return ((self.target / GIT_DIR_NAME).resolve() / RECORD_FILE_NAME).as_posix()

    def bound(
        self,
        *,
        argv: Sequence[str],
        answers: Sequence[Answer] = (),
        record: bytes = COMPANION_RECORD,
        checkout: Optional[Path] = None,
        project: str = TARGET_PATH,
    ) -> Run:
        """Run ``argv`` in the target clone in companion mode: its mode record ``record``, its root record naming
        ``checkout`` (the companion unless given), which holds the settings, ``gitlab.project_id`` ``project``."""
        named = self.companion if checkout is None else checkout
        write_mode_record(clone=self.target, data=record)
        write_root_record(clone=self.target, checkout=named)
        write_settings(root=named, project=project)
        return self._run(cwd=self.target, argv=argv, answers=answers)

    def committed(self, *, argv: Sequence[str], answers: Sequence[Answer] = (), project: str) -> Run:
        """Run ``argv`` in the committed control: a clone with no record, its own settings naming ``project``."""
        if not self.control.is_dir():
            shutil.copytree(src=self.templates / CONTROL_DIR, dst=self.control)
        write_settings(root=self.control, project=project)
        return self._run(cwd=self.control, argv=argv, answers=answers)

    def _run(self, *, cwd: Path, argv: Sequence[str], answers: Sequence[Answer]) -> Run:
        """``argv`` through a freshly loaded entry script's ``main`` in ``cwd``, against a fresh fake host serving
        ``answers`` (``orderings``) and ``403`` to anything else; a fresh ``StewardRecorder`` stands in for
        ``steward_delegate``."""
        self.monkeypatch.chdir(path=cwd)
        fake = fx.FakeGitLab().install(monkeypatch=self.monkeypatch)
        for answer in answers:
            for url in orderings(url=answer.url):
                fake.script(
                    method=answer.method, url=url, status=answer.status, headers=answer.headers, body=answer.body
                )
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


@pytest.fixture(scope="session")
def checkout_templates(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The target clone, the companion checkout and the control, each ``git init`` with its ``origin``, made once per
    test process: every world copies them rather than run git four times per row."""
    base = tmp_path_factory.mktemp(basename="checkout-templates")
    init_checkout(root=base / TARGET_DIR, origin=TARGET_ORIGIN)
    init_checkout(root=base / COMPANION_DIR, origin=COMPANION_ORIGIN)
    init_checkout(root=base / CONTROL_DIR, origin=None)
    return base


@pytest.fixture
def world(
    tmp_path: Path,
    checkout_templates: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> World:
    caplog.set_level(level=logging.DEBUG)
    for directory in (TARGET_DIR, COMPANION_DIR):
        shutil.copytree(src=checkout_templates / directory, dst=tmp_path / directory)
    return World(base=tmp_path, templates=checkout_templates, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


# --- The assertions ---------------------------------------------------------------------------------------------------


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


def written(*, run: Run) -> List[Tuple[str, str, Any]]:
    """``(method, url, JSON body)`` of each request ``run`` sent that is not a ``GET``, in order."""
    return [(request.method, request.url, request.json()) for request in run.requests if request.method != METHOD_GET]


def normalized(*, text: str) -> str:
    """``text`` as the assertions read it: ``/`` for every backslash, case folded."""
    return text.replace(BACKSLASH, SLASH).casefold()


def naming(*, run: Run, texts: Sequence[str]) -> List[str]:
    """The messages ``run`` logged that hold every one of ``texts``, each read with ``/`` and case folded."""
    wanted = [normalized(text=text) for text in texts]
    return [message for message in run.messages if all(piece in normalized(text=message) for piece in wanted)]


def verb_words(*, argv: Sequence[str]) -> str:
    """The verb of ``argv`` as a refusal names it: a group's subcommand by both words, any other by its first."""
    return " ".join(argv[:2]) if argv[0] in GROUPS else argv[0]


def shown(*, checkout: Path) -> str:
    """The companion checkout as the refusals name it: resolved, with ``/`` (design § Error handling)."""
    return checkout.resolve().as_posix()


def names_project(*, url: str, project: Any) -> bool:
    """Whether ``url`` is ``project``'s ``/projects/:id`` or lies under it."""
    prefix = project_url(project=project)
    return url == prefix or url.startswith((f"{prefix}/", f"{prefix}{QUERY_SEPARATOR}"))


def naming_project(*, requests: Sequence[Any], project: Any) -> List[str]:
    """The requests of ``requests`` that name ``project``."""
    return [
        f"{request.method} {request.url}" for request in requests if names_project(url=request.url, project=project)
    ]


def assert_as_committed(*, run: Run, control: Run, exit_code: int, companion: str = COMPANION_PATH) -> None:
    """AC-1.1: the committed control, against the companion, exited ``exit_code`` having sent a request; ``run``, in
    companion mode, exits the same, sends the two identity reads and then exactly the control's requests with their
    bodies, and no request after the identity reads names the target."""
    assert control.exit_code == exit_code, f"the committed control: {outcome_of(run=control)}"
    assert control.requests, f"the committed control sent nothing: {outcome_of(run=control)}"
    identity = [(method, url, None) for method, url in identity_requests(companion=companion)]
    assert run.exit_code == control.exit_code, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert exchanges(run=run) == [*identity, *exchanges(run=control)], (
        f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    )
    assert naming_project(requests=run.requests[len(identity) :], project=TARGET_PATH) == [], outcome_of(run=run)


def assert_refused(
    *, run: Run, texts: Sequence[str], requests: Sequence[Tuple[str, str]] = (), exit_code: int = EXIT_REFUSED
) -> None:
    """Design § Error handling: exit ``exit_code`` (2 unless given), exactly ``requests`` sent (none unless given), no
    steward, nothing printed, and exactly one log record holding every one of ``texts``; no log record holds the
    token."""
    assert run.exit_code == exit_code, outcome_of(run=run)
    assert sent(run=run) == list(requests), f"the requests sent: {outcome_of(run=run)}"
    assert run.steward_calls == (), f"a refusal started the steward: {outcome_of(run=run)}"
    assert run.stdout == "", outcome_of(run=run)
    assert len(naming(run=run, texts=texts)) == 1, f"no single log record names {list(texts)}: {outcome_of(run=run)}"
    assert [message for message in run.messages if TOKEN in message] == [], "a log record holds the token"


# --- AC-1.1 -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="verb", argvalues=TRACKER_VERBS)
def test_every_tracker_verb_runs_on_the_companion(verb: TrackerVerb, world: World) -> None:
    """AC-1.1 (design C4 steps 2 to 7): in companion mode every tracker verb of the Glossary, and a ``call`` of a
    tracker record read and write, exits as its committed run against the companion exits, sending the two identity
    reads and then that run's requests, every issue number the companion issue's; a tracker write is not refused."""
    answers = verb.answers(project=COMPANION_PATH)
    control = world.committed(argv=verb.argv, answers=answers, project=COMPANION_PATH)

    run = world.bound(argv=verb.argv, answers=(*identity_answers(), *answers))

    assert_as_committed(run=run, control=control, exit_code=verb.exit_code)


#: C4 step 6 compares the names case folded: an `origin` with capitals answered in lower case, and the other way round.
OTHER_CASE_SPELLINGS = (
    pytest.param(COMPANION_PATH_CAPITALS, COMPANION_PATH, id="origin-with-capitals-answered-in-lower-case"),
    pytest.param(COMPANION_PATH, COMPANION_PATH_CAPITALS, id="lower-case-origin-answered-with-capitals"),
)


@pytest.mark.parametrize(argnames=("spelled", "answered"), argvalues=OTHER_CASE_SPELLINGS)
@pytest.mark.parametrize(argnames="verb", argvalues=CASE_VERBS)
def test_a_companion_named_in_other_case_runs_the_verb(
    verb: TrackerVerb, spelled: str, answered: str, world: World
) -> None:
    """AC-1.1 (design C4 step 6, the name case folded): a companion whose ``origin`` spells its path as ``spelled``
    while its identity read answers ``answered`` runs the verb as its committed run against ``spelled`` does."""
    set_origin(directory=world.companion, url=https_origin(path=spelled))
    answers = verb.answers(project=spelled)
    control = world.committed(argv=verb.argv, answers=answers, project=spelled)
    identity = identity_answers(companion=spelled, companion_body=project_body(project_id=COMPANION_ID, path=answered))

    run = world.bound(argv=verb.argv, answers=(*identity, *answers))

    assert_as_committed(run=run, control=control, exit_code=verb.exit_code, companion=spelled)


# --- AC-1.2 -----------------------------------------------------------------------------------------------------------

#: The records of a companion-mode clone: a claims place by path, one by numeric id, and none (`get --claims` prints
#: `none`), each with the place no request may name.
CLAIMS_RECORDS = (
    pytest.param(record_bytes(claims=CLAIMS_PATH), CLAIMS_PATH, id="a-claims-path"),
    pytest.param(record_bytes(claims=CLAIMS_ID), CLAIMS_ID, id="a-numeric-claims-id"),
    pytest.param(COMPANION_RECORD, None, id="none"),
)


def assert_claim_written_on_the_companion(*, run: Run) -> None:
    """AC-1.2: the start created the claim label on the companion and sent ONE claim ``PUT`` adding the in-progress
    label and assigning the token's user to the companion issue."""
    writes = written(run=run)
    created = [
        body for method, url, body in writes if (method, url) == (METHOD_POST, labels_url(project=COMPANION_PATH))
    ]
    assert [body.get(FIELD_NAME) for body in created] == [CLAIM_LABEL], outcome_of(run=run)
    claim = {FIELD_ADD_LABELS: IN_PROGRESS, FIELD_ASSIGNEE_IDS: [ME[FIELD_ID]]}
    puts = [body for method, url, body in writes if (method, url) == (METHOD_PUT, issue_url(project=COMPANION_PATH))]
    assert puts == [claim], outcome_of(run=run)


@pytest.mark.parametrize(argnames=("record", "place"), argvalues=CLAIMS_RECORDS)
@pytest.mark.parametrize(argnames="verb", argvalues=CLAIM_VERBS)
def test_the_claim_verbs_run_on_the_companion_whatever_claims_place(
    verb: TrackerVerb, record: bytes, place: Optional[str], world: World
) -> None:
    """AC-1.2 (design C4 step 7, ``claims=None``): whatever claims place the record holds, the start, the release, the
    claim check and the list verb run their committed bodies on the companion and send no request to the claims place;
    the start writes the claim label, the in-progress label and the assignee there."""
    answers = verb.answers(project=COMPANION_PATH)
    control = world.committed(argv=verb.argv, answers=answers, project=COMPANION_PATH)

    run = world.bound(argv=verb.argv, answers=(*identity_answers(), *answers), record=record)

    assert_as_committed(run=run, control=control, exit_code=verb.exit_code)
    if place is not None:
        assert naming_project(requests=run.requests, project=place) == [], outcome_of(run=run)
    if verb.argv == ISSUE_START:
        assert_claim_written_on_the_companion(run=run)


# --- AC-1.3 -----------------------------------------------------------------------------------------------------------

#: A `call` of a tracker record and the one request it sends after the identity reads, with that request's answer.
TRACKER_RECORD_CALLS = (
    pytest.param(
        CALL_READ,
        Answer(method=METHOD_GET, url=issue_url(project=COMPANION_PATH), body=issue_record()),
        id="a-read-naming-no-project-reads-the-companion",
    ),
    pytest.param(
        CALL_WRITE,
        Answer(method=METHOD_POST, url=notes_url(project=COMPANION_PATH), body=NOTE_RECORD, status=CREATED),
        id="a-write-naming-no-project-writes-the-companion",
    ),
    pytest.param(
        naming_call(argv=CALL_WRITE, project=COMPANION_PATH),
        Answer(method=METHOD_POST, url=notes_url(project=COMPANION_PATH), body=NOTE_RECORD, status=CREATED),
        id="a-write-naming-the-companion-writes-it",
    ),
    pytest.param(
        naming_call(argv=CALL_READ, project=TARGET_PATH),
        Answer(method=METHOD_GET, url=issue_url(project=TARGET_PATH), body=issue_record()),
        id="a-read-naming-the-target-reads-the-target",
    ),
    pytest.param(
        naming_call(argv=CALL_READ, project=THIRD_PATH),
        Answer(method=METHOD_GET, url=issue_url(project=THIRD_PATH), body=issue_record()),
        id="a-read-naming-a-third-project-reads-it",
    ),
)


@pytest.mark.parametrize(argnames=("argv", "answer"), argvalues=TRACKER_RECORD_CALLS)
def test_a_tracker_record_call_defaults_to_the_companion_and_a_read_goes_where_named(
    argv: Tuple[str, ...], answer: Answer, world: World
) -> None:
    """AC-1.3 (design C4 steps 5 and 7): a ``call`` of a tracker record whose path values name no project addresses the
    companion, a write naming the companion writes it, and a read record goes to the project its ``id`` names: exit 0
    with the two identity reads and then that one request."""
    run = world.bound(argv=argv, answers=(*identity_answers(), answer))

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == [*identity_requests(), (answer.method, answer.url)], outcome_of(run=run)


# --- AC-2.1 -----------------------------------------------------------------------------------------------------------


def no_answers(*, project: str) -> Tuple[Answer, ...]:
    """No scripted answer: every request the verb sends meets ``403``, in the control as in companion mode."""
    return ()


def mr_create_answers(*, project: str) -> Tuple[Answer, ...]:
    url = project_url(project=project, suffix="/merge_requests")
    return (Answer(method=METHOD_POST, url=url, body=MR_RECORD, status=CREATED),)


def mr_get_answers(*, project: str) -> Tuple[Answer, ...]:
    url = project_url(project=project, suffix=f"/merge_requests/{MR_IID}")
    return (Answer(method=METHOD_GET, url=url, body=MR_RECORD),)


def mr_update_answers(*, project: str) -> Tuple[Answer, ...]:
    url = project_url(project=project, suffix=f"/merge_requests/{MR_IID}")
    return (Answer(method=METHOD_PUT, url=url, body=MR_RECORD),)


def pipeline_wait_answers(*, project: str) -> Tuple[Answer, ...]:
    url = project_url(project=project, suffix=f"/pipelines/{PIPELINE_ID}")
    body = {FIELD_ID: PIPELINE_ID, FIELD_STATUS: STATUS_SUCCESS, FIELD_WEB_URL: f"https://{fx.HOST}/pipelines/1"}
    return (Answer(method=METHOD_GET, url=url, body=body),)


def project_read_answers(*, project: str) -> Tuple[Answer, ...]:
    return (Answer(method=METHOD_GET, url=project_url(project=project), body=TARGET_BODY),)


def third_project_read_answers(*, project: str) -> Tuple[Answer, ...]:
    body = project_body(project_id=TARGET_ID + 1, path=THIRD_PATH)
    return (Answer(method=METHOD_GET, url=project_url(project=THIRD_PATH), body=body),)


def graphql_query_answers(*, project: str) -> Tuple[Answer, ...]:
    body = {FIELD_DATA: {FIELD_WORK_ITEM: {FIELD_ID: WORK_ITEM_ID}}}
    return (Answer(method=METHOD_POST, url=fx.GRAPHQL_URL, body=body),)


class PullRequestVerb(NamedTuple):
    """A pull-request verb that is not refused: its argv, the answers its run meets on the target, and the project
    every request it sends names (None: a GraphQL request, which names none)."""

    argv: Tuple[str, ...]
    answers: AnswerBuilder
    named: Optional[str] = TARGET_PATH


#: Design § The verb routing table, the GitLab pull-request rows a no-commit install sends: the merge-request reads and
#: `mr create` (the disclosure answer `not-required`), the branch delete, the pipeline and `ci` verbs, the delivery
#: verbs that land nothing, and a `call` of a record that is no tracker record: reads of the target, of a third project
#: and by GraphQL, and the merge-request update given `description` alone.
PULL_REQUEST_VERBS = (
    pytest.param(PullRequestVerb(argv=MR_CREATE, answers=mr_create_answers), id="mr-create"),
    pytest.param(PullRequestVerb(argv=("mr", "get", str(MR_IID)), answers=mr_get_answers), id="mr-get"),
    pytest.param(
        PullRequestVerb(argv=("mr", "list", "--source-branch", SOURCE_BRANCH), answers=no_answers), id="mr-list"
    ),
    pytest.param(PullRequestVerb(argv=("mr", "checks", str(MR_IID)), answers=no_answers), id="mr-checks"),
    pytest.param(PullRequestVerb(argv=("delete-branch", SOURCE_BRANCH), answers=no_answers), id="delete-branch"),
    pytest.param(PullRequestVerb(argv=("pipeline", "status"), answers=no_answers), id="pipeline-status"),
    pytest.param(PullRequestVerb(argv=("pipeline", "log"), answers=no_answers), id="pipeline-log"),
    pytest.param(
        PullRequestVerb(
            argv=("pipeline", "wait", str(PIPELINE_ID), "--timeout-seconds", "540"), answers=pipeline_wait_answers
        ),
        id="pipeline-wait",
    ),
    pytest.param(PullRequestVerb(argv=("ci", "runs"), answers=no_answers), id="ci-runs"),
    pytest.param(PullRequestVerb(argv=("ci", "grep", "FAILED", str(PIPELINE_ID)), answers=no_answers), id="ci-grep"),
    pytest.param(PullRequestVerb(argv=("queue-status",), answers=no_answers), id="queue-status"),
    pytest.param(
        PullRequestVerb(argv=("wait-landed", str(MR_IID), "--timeout-seconds", "540"), answers=no_answers),
        id="wait-landed",
    ),
    pytest.param(PullRequestVerb(argv=("check-handoff", str(ISSUE_IID)), answers=no_answers), id="check-handoff"),
    pytest.param(PullRequestVerb(argv=("check-landed", str(MR_IID)), answers=no_answers), id="check-landed"),
    pytest.param(
        PullRequestVerb(argv=(CALL, OP_RETRIEVE_PROJECT), answers=project_read_answers), id="call-read-of-the-target"
    ),
    pytest.param(
        PullRequestVerb(
            argv=(CALL, OP_RETRIEVE_PROJECT, "--path", f"id={THIRD_PATH}"),
            answers=third_project_read_answers,
            named=THIRD_PATH,
        ),
        id="call-read-naming-a-third-project",
    ),
    pytest.param(
        PullRequestVerb(
            argv=(CALL, OP_WORK_ITEM, "-f", f"id={WORK_ITEM_ID}"), answers=graphql_query_answers, named=None
        ),
        id="call-graphql-query",
    ),
    pytest.param(
        PullRequestVerb(
            argv=(CALL, OP_UPDATE_MR, "--path", f"merge_request_iid={MR_IID}", "-f", "description=Refs the issue"),
            answers=mr_update_answers,
        ),
        id="call-merge-request-update-of-its-description",
    ),
)


@pytest.mark.parametrize(argnames="verb", argvalues=PULL_REQUEST_VERBS)
def test_pull_request_verbs_address_the_target(verb: PullRequestVerb, world: World) -> None:
    """AC-2.1 (design C4 step 1; passes before): in companion mode a pull-request verb runs as #172 leaves it, as a
    committed clone whose settings name the target runs it: the same exit, the same requests with their bodies, the
    same steward calls; every request names the target, but that of a ``call`` whose ``id`` names another project, and
    none names the companion, so no identity read is sent."""
    answers = verb.answers(project=TARGET_PATH)
    control = world.committed(argv=verb.argv, answers=answers, project=TARGET_PATH)
    assert control.requests or control.steward_calls, f"the control sent nothing: {outcome_of(run=control)}"

    run = world.bound(argv=verb.argv, answers=answers)

    assert run.exit_code == control.exit_code, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert exchanges(run=run) == exchanges(run=control), f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert run.steward_calls == control.steward_calls, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert naming_project(requests=run.requests, project=COMPANION_PATH) == [], outcome_of(run=run)
    if verb.named is not None:
        elsewhere = [request.url for request in run.requests if not names_project(url=request.url, project=verb.named)]
        assert elsewhere == [], outcome_of(run=run)


# --- AC-3.1 -----------------------------------------------------------------------------------------------------------

#: What a tracker-write `call` may name that is not the companion: the target, a third project, a numeric `id` (the
#: companion is named by path, and nothing is sent to resolve a number, C4 step 5).
FOREIGN_WRITES = (
    pytest.param(TARGET_PATH, id="the-target"),
    pytest.param(THIRD_PATH, id="a-third-project"),
    pytest.param(str(TARGET_ID), id="a-numeric-id"),
)


@pytest.mark.parametrize(argnames="named", argvalues=FOREIGN_WRITES)
def test_a_tracker_write_call_naming_another_is_refused(named: str, world: World) -> None:
    """AC-3.1 (design C4 step 5): a tracker-write ``call`` whose ``id`` names anything but the companion exits 2 with
    nothing sent and one log record naming ``call``, what it names and the companion."""
    run = world.bound(argv=naming_call(argv=CALL_WRITE, project=named), answers=identity_answers())

    assert_refused(run=run, texts=(CALL, named, COMPANION_PATH))


# --- AC-3.2 -----------------------------------------------------------------------------------------------------------


class Arrangement(Protocol):
    """Makes the world's companion one that cannot be named, and returns the checkout the root record names."""

    def __call__(self, *, world: World) -> Path: ...


def a_directory_inside_the_checkout(*, world: World) -> Path:
    nested = world.companion / NESTED_DIR
    nested.mkdir(parents=True, exist_ok=True)
    return nested


def a_checkout_without_origin(*, world: World) -> Path:
    set_origin(directory=world.companion, url=None)
    return world.companion


def an_origin_on_another_host(*, world: World) -> Path:
    set_origin(
        directory=world.companion, url=https_origin(path=COMPANION_PATH, host=OTHER_FORGE_HOST, user=USER_INFORMATION)
    )
    return world.companion


def an_origin_of_one_part(*, world: World) -> Path:
    set_origin(directory=world.companion, url=https_origin(path=COMPANION_PATH.rpartition(SLASH)[2]))
    return world.companion


def an_origin_that_is_a_local_path(*, world: World) -> Path:
    set_origin(directory=world.companion, url=LOCAL_ORIGIN)
    return world.companion


#: AC-3.2's companions that cannot be named (C1, C4 step 3), the problem each refusal names, and the text of the
#: `origin` no message may hold (its user information), where it has one.
UNNAMED_COMPANIONS = (
    pytest.param(a_directory_inside_the_checkout, PROBLEM_NOT_THE_TOP, None, id="not-the-top-of-a-checkout"),
    pytest.param(a_checkout_without_origin, PROBLEM_NO_ORIGIN, None, id="no-origin"),
    pytest.param(an_origin_on_another_host, PROBLEM_NAMES_NONE, USER_INFORMATION, id="an-origin-on-another-host"),
    pytest.param(an_origin_of_one_part, PROBLEM_NAMES_NONE, None, id="an-origin-of-one-part"),
    pytest.param(an_origin_that_is_a_local_path, PROBLEM_NAMES_NONE, None, id="a-local-path"),
)


@pytest.mark.parametrize(argnames=("arrange", "problem", "hidden"), argvalues=UNNAMED_COMPANIONS)
@pytest.mark.parametrize(argnames="argv", argvalues=TRACKER_ARGVS)
def test_an_unnamed_companion_refuses_every_tracker_verb(
    argv: Tuple[str, ...], arrange: Arrangement, problem: str, hidden: Optional[str], world: World
) -> None:
    """AC-3.2 (design C4 steps 2 and 3): a companion checkout that is not the top of a git checkout, has no ``origin``,
    or whose ``origin`` names no project on ``gitlab.hostname`` or the target ``origin``'s host (another host, one
    part, a local path) refuses every tracker verb: exit 2, nothing sent, and one log record naming the verb, the
    checkout, that it cannot be named and the problem; no message holds the ``origin``'s user information."""
    checkout = arrange(world=world)

    run = world.bound(argv=argv, answers=identity_answers(), checkout=checkout)

    assert_refused(run=run, texts=(verb_words(argv=argv), shown(checkout=checkout), PHRASE_UNNAMED, problem))
    if hidden is not None:
        assert [message for message in run.messages if hidden in message] == [], outcome_of(run=run)
        assert hidden not in run.stderr, outcome_of(run=run)


class TargetCompanion(NamedTuple):
    """A companion that is the target: its ``origin`` (None: the world's), its path as that ``origin`` names it, the
    identity answers, and the number of identity reads sent before the refusal."""

    origin: Optional[str]
    companion: str
    answers: Tuple[Answer, Answer]
    reads: int


#: C4 step 6: the configured `project_id` a path equal to the companion's case folded, refused before any request; and
#: a companion whose read answers the target's `id` (a former name of the target), refused after the two reads.
TARGET_COMPANIONS = (
    pytest.param(
        TargetCompanion(
            origin=https_origin(path=TARGET_PATH_OTHER_CASE),
            companion=TARGET_PATH_OTHER_CASE,
            answers=identity_answers(companion=TARGET_PATH_OTHER_CASE),
            reads=0,
        ),
        id="the-target-path-in-other-case",
    ),
    pytest.param(
        TargetCompanion(
            origin=None,
            companion=COMPANION_PATH,
            answers=identity_answers(companion_body=TARGET_BODY),
            reads=2,
        ),
        id="a-former-name-of-the-target",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=TARGET_COMPANIONS)
@pytest.mark.parametrize(argnames="argv", argvalues=TRACKER_ARGVS)
def test_a_companion_that_is_the_target_refuses_every_tracker_verb(
    argv: Tuple[str, ...], case: TargetCompanion, world: World
) -> None:
    """AC-3.2 (design C4 step 6): a companion that is the target by its path case folded, with no request, or by its
    ``id``, after the two identity reads, refuses every tracker verb: exit 2 and one log record naming the verb, the
    checkout, the companion and that it is the target."""
    if case.origin is not None:
        set_origin(directory=world.companion, url=case.origin)

    run = world.bound(argv=argv, answers=case.answers)

    texts = (verb_words(argv=argv), shown(checkout=world.companion), case.companion, PHRASE_TARGET)
    assert_refused(run=run, texts=texts, requests=identity_requests(companion=case.companion)[: case.reads])


#: C4 step 6's uncompared companions: an identity read answering a `GitLabAPIError` (a 500, a 404) or no integer `id`,
#: the failed read the last one sent; and a companion answer whose `path_with_namespace` its `origin` does not hold, or
#: that holds none as a string, after both reads. Each with the number of identity reads sent.
UNCOMPARED_COMPANIONS = (
    pytest.param(
        identity_answers(companion_status=SERVER_ERROR, companion_body=SERVER_ERROR_ANSWER),
        1,
        id="the-companion-read-answers-500",
    ),
    pytest.param(
        identity_answers(companion_status=NOT_FOUND, companion_body=PROJECT_NOT_FOUND),
        1,
        id="the-companion-read-answers-404",
    ),
    pytest.param(
        identity_answers(companion_body=project_body(project_id=str(COMPANION_ID), path=COMPANION_PATH)),
        1,
        id="the-companion-read-answers-no-integer-id",
    ),
    pytest.param(
        identity_answers(target_status=SERVER_ERROR, target_body=SERVER_ERROR_ANSWER),
        2,
        id="the-target-read-answers-500",
    ),
    pytest.param(
        identity_answers(target_status=NOT_FOUND, target_body=PROJECT_NOT_FOUND), 2, id="the-target-read-answers-404"
    ),
    pytest.param(
        identity_answers(target_body={FIELD_PATH_WITH_NAMESPACE: TARGET_PATH}),
        2,
        id="the-target-read-answers-no-integer-id",
    ),
    pytest.param(
        identity_answers(companion_body=project_body(project_id=COMPANION_ID, path=RENAMED_PATH)),
        2,
        id="the-companion-answers-a-path-its-origin-does-not-hold",
    ),
    pytest.param(
        identity_answers(companion_body={FIELD_ID: COMPANION_ID}), 2, id="the-companion-answers-no-string-path"
    ),
)


@pytest.mark.parametrize(argnames=("answers", "reads"), argvalues=UNCOMPARED_COMPANIONS)
@pytest.mark.parametrize(argnames="argv", argvalues=TRACKER_ARGVS)
def test_an_uncompared_companion_refuses_every_tracker_verb(
    argv: Tuple[str, ...], answers: Tuple[Answer, Answer], reads: int, world: World
) -> None:
    """AC-3.2 (design C4 step 6, ``COMPANION_UNCOMPARED_LINE``): a failed identity read, one answering no integer
    ``id``, or a companion answering a ``path_with_namespace`` its ``origin`` does not hold or none as a string, refuses
    every tracker verb: exit 2, only the identity reads sent, and one log record naming the verb, the checkout, the
    companion and that it could not be compared with the target."""
    run = world.bound(argv=argv, answers=answers)

    texts = (verb_words(argv=argv), shown(checkout=world.companion), COMPANION_PATH, PHRASE_UNCOMPARED)
    assert_refused(run=run, texts=texts, requests=identity_requests()[:reads])


@pytest.mark.parametrize(argnames="verb", argvalues=CASE_VERBS)
def test_a_companion_on_the_target_origin_host_is_named(verb: TrackerVerb, world: World) -> None:
    """AC-3.2 (design C4 step 3): with the working directory's ``origin`` ``git@ssh.<h>:group/target`` and
    ``gitlab.hostname`` ``<h>``, a companion whose ``origin`` is ``git@ssh.<h>:group/sff-test-companion`` is named: the
    verb's requests address its path on ``gitlab.hostname`` after the identity reads. A companion on a third host
    exits 2 with nothing sent and one log record naming the checkout and that its origin names no project on
    ``gitlab.hostname``."""
    set_origin(directory=world.target, url=scp_origin(host=SSH_HOST, path=TARGET_PATH))
    set_origin(directory=world.companion, url=scp_origin(host=SSH_HOST, path=COMPANION_PATH))
    answers = verb.answers(project=COMPANION_PATH)
    control = world.committed(argv=verb.argv, answers=answers, project=COMPANION_PATH)

    named = world.bound(argv=verb.argv, answers=(*identity_answers(), *answers))

    assert_as_committed(run=named, control=control, exit_code=verb.exit_code)
    assert all(request.url.startswith(fx.REST_BASE) for request in named.requests), outcome_of(run=named)
    set_origin(directory=world.companion, url=scp_origin(host=THIRD_HOST, path=COMPANION_PATH))

    elsewhere = world.bound(argv=verb.argv, answers=(*identity_answers(), *answers))

    texts = (verb_words(argv=verb.argv), shown(checkout=world.companion), PHRASE_UNNAMED, PROBLEM_NO_PROJECT_ON_HOST)
    assert_refused(run=elsewhere, texts=texts)


# --- AC-8.1 -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="argv", argvalues=TRACKER_ARGVS)
def test_the_marker_refuses_a_companion_that_is_not_a_test_one(argv: Tuple[str, ...], world: World) -> None:
    """AC-8.1 (design C4 step 4): with the test marker set and an ``sff-test-*`` target, a companion that is no
    ``<namespace>/sff-test-*`` path refuses every tracker verb: exit 2, nothing sent, and one log record naming the
    companion and the marker."""
    set_marker(monkeypatch=world.monkeypatch, present=True)
    set_origin(directory=world.companion, url=https_origin(path=NOT_TEST_COMPANION))
    answers = identity_answers(companion=NOT_TEST_COMPANION, target=EPHEMERAL_TARGET)

    run = world.bound(argv=argv, answers=answers, project=EPHEMERAL_TARGET)

    assert_refused(run=run, texts=(verb_words(argv=argv), NOT_TEST_COMPANION, MARKER_OPTION))


# --- UB-3 -------------------------------------------------------------------------------------------------------------


class StartRefusal(NamedTuple):
    """``test_gitlab_wrapper_compat.py`` ``StartRefusal``: an ``issue start`` that must exit 1: the first read, the
    re-read after the claim (None: nothing may be written), the texts the logged refusal names, the claim label's
    re-read after the claim, and whether argv gives the claimer's options."""

    before: Dict[str, Any]
    reread: Optional[Dict[str, Any]]
    observed: Tuple[str, ...]
    label_reread: str = CLAIM_DESCRIPTION
    claimer_options: bool = True


#: `test_gitlab_wrapper_compat.py` `test_issue_start_refusals`'s cases.
START_REFUSALS = (
    pytest.param(
        StartRefusal(before=issue_record(state=STATE_CLOSED), reread=None, observed=(), claimer_options=False),
        id="closed",
    ),
    pytest.param(
        StartRefusal(before=issue_record(assignees=(OTHER_USER,)), reread=None, observed=()),
        id="assigned-to-another-user",
    ),
    pytest.param(
        StartRefusal(
            before=issue_record(labels=(OTHER_LABEL,)),
            reread=issue_record(labels=(OTHER_LABEL,), assignees=(ME,)),
            observed=(OTHER_LABEL,),
        ),
        id="re-read-lacks-the-label",
    ),
    pytest.param(
        StartRefusal(
            before=issue_record(labels=(OTHER_LABEL,)),
            reread=issue_record(labels=(OTHER_LABEL, IN_PROGRESS)),
            observed=(OTHER_LABEL,),
        ),
        id="re-read-lacks-the-assignee",
    ),
    pytest.param(
        StartRefusal(
            before=issue_record(labels=(OTHER_LABEL,)),
            reread=issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME,)),
            observed=(OTHER_CLAIM_HOST,),
            label_reread=OTHER_HOST_DESCRIPTION,
        ),
        id="re-read-label-names-another-claimer",
    ),
)


def start_refusal_answers(*, refusal: StartRefusal) -> Tuple[Answer, ...]:
    """The companion's answers to a start, as ``test_issue_start_refusals`` scripts the target's: the issue, the
    token's user, the claim label absent and then ``label_reread``, the create, the comment, and where the claim is
    written the ``PUT`` and the re-read."""
    answers = [
        Answer(method=METHOD_GET, url=issue_url(project=COMPANION_PATH), body=refusal.before),
        Answer(method=METHOD_GET, url=USER_URL, body=ME),
        label_absent(project=COMPANION_PATH),
        label_read(project=COMPANION_PATH, description=refusal.label_reread),
        Answer(
            method=METHOD_POST,
            url=labels_url(project=COMPANION_PATH),
            body=label_record(description=CLAIM_DESCRIPTION),
            status=CREATED,
        ),
        Answer(method=METHOD_POST, url=notes_url(project=COMPANION_PATH), body=CLAIM_NOTE, status=CREATED),
    ]
    if refusal.reread is not None:
        answers.append(Answer(method=METHOD_PUT, url=issue_url(project=COMPANION_PATH), body=refusal.reread))
        answers.append(Answer(method=METHOD_GET, url=issue_url(project=COMPANION_PATH), body=refusal.reread))
    return tuple(answers)


def claim_writes_on_the_companion() -> List[Tuple[str, str, Any]]:
    """The claim label's create, the claim record comment and ONE claim ``PUT`` on the companion, with their bodies
    (issue #101 design.md D3)."""
    label = {FIELD_NAME: CLAIM_LABEL, FIELD_COLOR: CLAIM_COLOR, FIELD_DESCRIPTION: CLAIM_DESCRIPTION}
    record = {FIELD_BODY: CLAIM_RECORD + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER}
    claim = {FIELD_ADD_LABELS: IN_PROGRESS, FIELD_ASSIGNEE_IDS: [ME[FIELD_ID]]}
    return [
        (METHOD_POST, labels_url(project=COMPANION_PATH), label),
        (METHOD_POST, notes_url(project=COMPANION_PATH), record),
        (METHOD_PUT, issue_url(project=COMPANION_PATH), claim),
    ]


@pytest.mark.parametrize(argnames="refusal", argvalues=START_REFUSALS)
def test_the_committed_start_cases_hold_on_the_companion(refusal: StartRefusal, world: World) -> None:
    """UB-3 (design C4 step 7: the committed body on the companion): in companion mode each refused or unconfirmed
    start of ``test_issue_start_refusals`` exits 1 after the identity reads: a closed or foreign-assigned companion
    issue gets no write, the others the label's create, the claim record and ONE claim ``PUT`` on the companion; nothing
    is printed, the logged refusal names what was observed, and no request after the identity reads names the target."""
    argv = ISSUE_START if refusal.claimer_options else ISSUE_START_PLAIN

    run = world.bound(argv=argv, answers=(*identity_answers(), *start_refusal_answers(refusal=refusal)))

    assert run.exit_code == EXIT_API_ERROR, outcome_of(run=run)
    assert sent(run=run)[:2] == identity_requests(), outcome_of(run=run)
    expected = [] if refusal.reread is None else claim_writes_on_the_companion()
    assert written(run=run) == expected, outcome_of(run=run)
    assert run.stdout == "", outcome_of(run=run)
    assert naming_project(requests=run.requests[2:], project=TARGET_PATH) == [], outcome_of(run=run)
    for text in refusal.observed:
        assert naming(run=run, texts=(text,)) != [], f"the logged refusal names {text!r}: {outcome_of(run=run)}"


# --- UB-4 -------------------------------------------------------------------------------------------------------------

REQUIRED_RECORD = record_bytes(disclosure=DISCLOSURE_REQUIRED)
UNASKED_RECORD = record_bytes(disclosure=None)
#: The refused pull-request verbs (design § The verb routing table, UB-4), each with the record it runs under and the
#: phrases its #172 refusal names: the merge-request approval and merge, the delivery verbs that land, a write `call`
#: of records that are no tracker record (a merge-request emoji, a GraphQL mutation, a merge-request update beyond its
#: description), and `mr create` under the disclosure answers `required` and unasked.
REFUSED_PULL_REQUEST_VERBS = (
    pytest.param(("mr", "approve", str(MR_IID)), COMPANION_RECORD, (NO_COMMIT_WORD,), id="mr-approve"),
    pytest.param(("mr", "merge", str(MR_IID)), COMPANION_RECORD, (NO_COMMIT_WORD,), id="mr-merge"),
    pytest.param(("enqueue-pr", str(MR_IID)), COMPANION_RECORD, (NO_COMMIT_WORD,), id="enqueue-pr"),
    pytest.param(
        ("dequeue-pr", str(MR_IID), "--reason", DEQUEUE_REASON), COMPANION_RECORD, (NO_COMMIT_WORD,), id="dequeue-pr"
    ),
    pytest.param(
        (
            CALL,
            OP_AWARD_EMOJI,
            "--path",
            f"merge_request_iid={MR_IID}",
            "-f",
            "name=thumbsup",
            "--endpoint",
            AWARD_EMOJI_ON_MR,
        ),
        COMPANION_RECORD,
        (NO_COMMIT_WORD,),
        id="call-merge-request-emoji",
    ),
    pytest.param(
        (
            CALL,
            OP_WORK_ITEM_UPDATE,
            "-F",
            f"input={json.dumps(obj={FIELD_ID: WORK_ITEM_ID, FIELD_TITLE: ISSUE_TITLE})}",
        ),
        COMPANION_RECORD,
        (NO_COMMIT_WORD,),
        id="call-graphql-mutation",
    ),
    pytest.param(
        (CALL, OP_UPDATE_MR, "--path", f"merge_request_iid={MR_IID}", "-f", "description=x", "-f", "state_event=close"),
        COMPANION_RECORD,
        (NO_COMMIT_WORD,),
        id="call-merge-request-update-beyond-its-description",
    ),
    pytest.param(MR_CREATE, REQUIRED_RECORD, (PHRASE_REQUIRED,), id="mr-create-required"),
    pytest.param(MR_CREATE, UNASKED_RECORD, (PHRASE_UNASKED, PHRASE_SET_COMMAND), id="mr-create-unasked"),
)


@pytest.mark.parametrize(argnames=("argv", "record", "phrases"), argvalues=REFUSED_PULL_REQUEST_VERBS)
def test_refused_pull_request_verbs_stay_refused_in_companion_mode(
    argv: Tuple[str, ...], record: bytes, phrases: Tuple[str, ...], world: World
) -> None:
    """UB-4 (design C4 step 1; passes before): in companion mode each refused pull-request verb, and ``mr create``
    under the disclosure answers ``required`` and unasked, exits 2 with nothing sent, no steward, and one log record
    naming the verb, its #172 phrases and the mode record."""
    run = world.bound(argv=argv, answers=identity_answers(), record=record)

    assert_refused(run=run, texts=(verb_words(argv=argv), *phrases, world.shown_record))


# --- UB-1, UB-2: design C4 step 2's raise (any other install_mode error) ------------------------------------------

SCRIPTS_DIR = HERE.parent / "scripts"
INSTALL_MODE_MODULE = "install_mode"
INSTALL_MODE_SCRIPT = SCRIPTS_DIR / f"{INSTALL_MODE_MODULE}.py"
#: The attribute of `install_mode.Clone` the row replaces: the first step of the companion read (`_companion_checkout`).
CLONE_AT = "at"
#: The directory a root record names once it names no usable root: nothing creates it.
REMOVED_DIR = "removed"
#: The parts of `framework_settings.framework_roots`'s refusal of a root record naming no usable root,
#: `<record>: the framework root <root> <MESSAGE_ROOT_NOT_USABLE>`: the message `_bind_framework_root` raises and
#: `install_mode.CompanionRecordError` carries.
PHRASE_FRAMEWORK_ROOT = "the framework root"
PHRASE_ROOT_NOT_USABLE = "is not a directory named by an absolute path with no part ending in a space or a period"


def product_install_mode(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The ``install_mode`` the entry script imports (``_install_mode_module``: ``import install_mode`` from its own
    directory), asserted to be the product script and kept in ``sys.modules`` until the test ends, as
    ``test_run_checks.install_clone_stand_in`` keeps it."""
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))
    module = importlib.import_module(name=INSTALL_MODE_MODULE)
    location = Path(str(module.__file__)).resolve()
    assert location == INSTALL_MODE_SCRIPT.resolve(), f"`import {INSTALL_MODE_MODULE}` loads {location}"
    monkeypatch.setitem(dic=sys.modules, name=INSTALL_MODE_MODULE, value=module)
    return module


def unusable_after_the_bind(*, monkeypatch: pytest.MonkeyPatch, removed: Path) -> None:
    """For the rest of the test, the companion read meets a root record naming ``removed``, no directory: the stand-in
    for ``install_mode.Clone.at`` rewrites the working directory's root record to name it (``write_root_record``) and
    then answers as the product's ``Clone.at``. ``_run`` runs ``_bind_framework_root`` on the same record first and
    refuses one naming no usable root there, so ``_companion_checkout`` meets such a record only where it is replaced
    between the two reads: this is that record."""
    install_mode = product_install_mode(monkeypatch=monkeypatch)
    product_clone_at = install_mode.Clone.at

    def clone_at(cls: type, *, root: Path) -> Any:
        del cls  # the product's Clone.at is bound to the class already
        write_root_record(clone=root, checkout=removed)
        return product_clone_at(root=root)

    monkeypatch.setattr(target=install_mode.Clone, name=CLONE_AT, value=classmethod(clone_at))


@pytest.mark.parametrize(argnames="verb", argvalues=CASE_VERBS)
def test_an_unusable_root_record_refuses_a_tracker_read_and_write(verb: TrackerVerb, world: World) -> None:
    """UB-1, UB-2 (design C4 step 2: any other ``install_mode`` error, a root record naming no usable root among them,
    raises ``GitLabAPIError`` with its message; § Error handling: GitLab exits 1, as today): where the companion read
    meets a root record naming no usable root (``unusable_after_the_bind``), a tracker read and a tracker write exit 1
    (``_report``) with nothing sent and one log record, the record's ``CompanionRecordError`` message naming the record
    and the root it holds."""
    removed = world.base / REMOVED_DIR
    unusable_after_the_bind(monkeypatch=world.monkeypatch, removed=removed)

    run = world.bound(argv=verb.argv, answers=identity_answers())

    record = world.target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    texts = (shown(checkout=record), PHRASE_FRAMEWORK_ROOT, removed.resolve().as_posix(), PHRASE_ROOT_NOT_USABLE)
    assert_refused(run=run, texts=texts, exit_code=EXIT_API_ERROR)
