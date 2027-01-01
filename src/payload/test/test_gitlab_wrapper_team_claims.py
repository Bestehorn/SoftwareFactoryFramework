"""Tests of the product GitLab wrapper's claim verbs in team mode (issue #191 design C4; AC-2.1 to AC-2.5, AC-3.1,
AC-5.1, UB-1).

A clone is in team mode when its mode record, ``framework-install-mode.json`` in its git common directory, holds
``"mode": "no-commit"`` and a ``claims`` member naming the claims place: a GitLab project path or numeric id that is not
the target, ``gitlab.project_id``. In team mode ``scripts/gitlab_wrapper.py``'s ``issue start``, ``issue release`` and
``issue claim-check`` take, retire and check the claim label ``sff-claim-<iid>`` on the claims project and read the
target issue only, and the list verb ``issue claims`` prints every claim label of the place with its holder. With no
record, a ``committed`` one, or a no-commit record without ``claims``, the list verb reads the target and the claim
verbs serve the target as before. An unreadable record or claims member refuses the start and the release (exit 2,
nothing sent) and leaves the claim check and the list verb reading the target as with no record. A claims place that is
the target (the text where both are paths or both numeric; one read of the claims project,
``tenant-scale#retrieve-a-project``, where exactly one is numeric), and under the test marker one that is no
``<namespace>/sff-test-*`` path, refuses every claims verb with exit 2 before any write. GitLab's ``issue start`` has no
``--force`` or ``--strict``: a label naming another claimer or none is refused, this claimer's is a re-claim; a create
answered ``409`` whose re-read shows no label is refused naming ``sff-claim-<iid>`` without the create's answer
(DL-014), and any other create error is the create's own.

The seams are ``test_gitlab_wrapper_no_commit.py``'s: ``main(argv=...)`` of a freshly loaded entry script
(``gitlab_wrapper_fixtures.load_wrapper`` and ``run_main``) in a ``git init`` directory whose ``.git`` holds the record,
seeded as bytes in ``install_mode``'s layout (indent 2 and a line feed), with the settings and the token file
``gitlab_wrapper_fixtures.write_config`` writes, a fresh ``FakeGitLab`` recording every request, and the socket guard.
The fake serves each answer a test scripts for its method and URL in every order of the query pairs the caller gives,
the transport's ``per_page`` and ``page`` kept last as ``transport.pages`` appends them (``orderings``), and ``403`` to
any other request, so a wrapper without team mode meets an answer rather than an unscripted request and exits with a
status the test asserts. Requests are compared by method, path and the set of their query pairs (``canonical``). "No
write to the target" is an assertion that no request naming the target is anything but a ``GET``; "nothing was sent"
one on an empty request list.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_wrapper_team_claims.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import logging
import os
import subprocess
import sys
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import pytest

HERE = Path(__file__).resolve().parent
FIXTURES_FILE = HERE / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"


def load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process as ``test_gitlab_wrapper_no_commit.load_fixtures`` loads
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

WRAPPER_MODULE = "gitlab_wrapper_team_claims_under_test"

EXIT_OK = 0
#: A GitLab API error or a refused claim (`gitlab_wrapper.EXIT_API_ERROR`).
EXIT_API_ERROR = 1
#: A refusal before any request: the test marker's, the no-commit install's and the claims place's
#: (`gitlab_wrapper.EXIT_PROJECT_REFUSED`, design C4).
EXIT_REFUSED = 2
#: `issue claim-check` on an open issue with no claim (`issue.EXIT_CLAIM_UNCLAIMED`, UB-4).
EXIT_CLAIM_UNCLAIMED = 3

# The keys of the settings `gitlab_wrapper_fixtures.write_config` takes.
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
TOKEN = "glpat-team-claims-test"  # pragma: allowlist secret

# The keys of the fake host's answers (rest/plan.md "Issues API" and "Project labels API", rest/tenant-scale.md
# "Retrieve a project") and of the team verbs' output (design C4).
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
FIELD_PATH_WITH_NAMESPACE = "path_with_namespace"
FIELD_CLAIMS = "claims"
FIELD_CLAIMED = "claimed"
FIELD_HOST = "host"
FIELD_RUN = "run"

# The mode record (`install_mode` FILES, issue #191 design C1), written here and never read from the product.
GIT_DIR_NAME = ".git"
RECORD_FILE_NAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_DISCLOSURE = "disclosure"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
OTHER_MODE = "hidden"
DISCLOSURE_NOT_REQUIRED = "not-required"
RECORD_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"
NO_RECORD: Optional[bytes] = None
NOT_JSON_RECORD = b"{not json\n"
NOT_UTF8_RECORD = b"\xff\xfe\x00"

# The test marker's option (`_common.TEST_MARKER_OPTION`), and the words the no-commit refusal names.
MARKER_OPTION = "sff_test_marker"
NO_COMMIT_WORD = MODE_NO_COMMIT

# A message names a path with the platform's separator or with `/`; it is read with `/`, case folded.
BACKSLASH = "\\"
SLASH = "/"

# The git of the arrangement, as `test_gitlab_wrapper_no_commit.git_env` runs it: `git init` with the variables that
# point git at another repository removed from its environment (`git rev-parse --local-env-vars`).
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
CLONE_NAME = "clone"

# The target and the claims place, each as a path and as a numeric id (AC-1.2: a path of two or more parts, or ASCII
# digits). The ids are long so that no temporary path a message names holds one by chance.
TARGET_PATH = "group/target"
TARGET_PATH_OTHER_CASE = "Group/TARGET"
TARGET_ID = 8086421
CLAIMS_PATH = "group/claims"
CLAIMS_ID = "7700550011"
#: An `sff-test-*` target, which the test marker serves (`_refuse_unless_ephemeral`), and claims places that are no
#: `<namespace>/sff-test-*` path (AC-5.1).
EPHEMERAL_TARGET = "bestehorn-sff-test/sff-test-target"
NOT_TEST_PATH = "group/real"
NOT_TEST_ID = "123"

# The requests and the answers of the fake host.
METHOD_GET = "GET"
METHOD_POST = "POST"
METHOD_PUT = "PUT"
METHOD_DELETE = "DELETE"
OK = 200
CREATED = 201
NO_CONTENT = 204
FORBIDDEN = 403
NOT_FOUND = 404
CONFLICT = 409
FORBIDDEN_ANSWER = {FIELD_MESSAGE: "403 Forbidden"}
LABEL_NOT_FOUND = {FIELD_MESSAGE: "404 Label Not Found"}
LABEL_EXISTS = {FIELD_MESSAGE: "Label already exists"}
#: The `403` answers queued for requests no test scripts: more than the longest run here sends.
UNSCRIPTED_ANSWERS = 8
#: The transport's own query pairs of a list read, which it appends after the caller's (`transport.pages`).
PAGING_PARAMETERS = ("per_page", "page")
PAIR_SEPARATOR = "&"
QUERY_SEPARATOR = "?"
VALUE_SEPARATOR = "="
HEADER_NEXT_PAGE = "x-next-page"
#: The transport's page size and a second page (`transport.MAX_PER_PAGE`, offset paging).
PER_PAGE = "per_page=100"
SECOND_PAGE = 2

# The claim label of issue ISSUE_IID (`sff-claim-` and the iid), the `id` its read answers, its colour, its read's query
# (a project label only), and the list verb's query (design C4: `include_ancestor_groups` false, `search` the prefix).
ISSUE_IID = 7
CLAIM_LABEL = "sff-claim-7"
CLAIM_LABEL_ID = 611
CLAIM_COLOR = "#ededed"
NO_ANCESTOR_GROUPS = "include_ancestor_groups=false"
CLAIMS_SEARCH = "search=sff-claim-"
# The claimer the verbs name with `--host` and `--run-id`, and the descriptions a claim label may hold: this claimer's,
# another host's, this host under another run, and one that names no claimer (`claim_label.claimer_of`).
CLAIM_HOST = "build-host-1"
CLAIM_RUN = "run-0001"
CLAIMER_OPTIONS = ("--host", CLAIM_HOST, "--run-id", CLAIM_RUN)
CLAIM_DESCRIPTION = "host=build-host-1 run=run-0001"
OTHER_CLAIM_HOST = "other-host-2"
OTHER_CLAIM_RUN = "run-0002"
OTHER_HOST_DESCRIPTION = "host=other-host-2 run=run-0002"
OTHER_RUN_DESCRIPTION = "host=build-host-1 run=run-0002"
NO_CLAIMER_DESCRIPTION = "host=build-host-1 run=run-0001 (by hand)"
THIRD_HOST = "third-host-3"
#: The hint a refusal of a label naming no claimer gives outside team mode; in team mode it names the claims place in
#: its place (design C4).
DELETE_LABEL_CALL = "call plan#delete-a-project-label"
#: What the transport writes for an error answer (`transport.py`: `{method} {url} answered {status}: ...`).
ANSWERED_CONFLICT = f"answered {CONFLICT}"
ANSWERED_FORBIDDEN = f"answered {FORBIDDEN}"

# The target issue and the users a committed start reads and assigns.
ISSUE_TITLE = "Fix the parser"
STATE_OPENED = "opened"
STATE_CLOSED = "closed"
IN_PROGRESS = "in-progress"
OTHER_LABEL = "needs-triage"
ME: Dict[str, Any] = {FIELD_ID: 42, FIELD_USERNAME: "maintainer"}
OTHER_USER: Dict[str, Any] = {FIELD_ID: 99, FIELD_USERNAME: "someone-else"}
USER_URL = f"{fx.REST_BASE}/user"
NOTE_ID = 502

# The claims verbs (the requirements' Glossary "Claim verbs" and "List verb", design DL-006).
ISSUE = "issue"
START = (ISSUE, "start", str(ISSUE_IID), *CLAIMER_OPTIONS)
RELEASE = (ISSUE, "release", str(ISSUE_IID), *CLAIMER_OPTIONS)
CLAIM_CHECK = (ISSUE, "claim-check", str(ISSUE_IID))
CLAIMS_LIST = (ISSUE, "claims")
OPTION_CLAIM_HOST = "--claim-host"
CLAIMS_VERBS = (
    pytest.param(START, id="issue-start"),
    pytest.param(RELEASE, id="issue-release"),
    pytest.param(CLAIM_CHECK, id="issue-claim-check"),
    pytest.param(CLAIMS_LIST, id="issue-claims"),
)


def release_by_host(*, host: str) -> Tuple[str, ...]:
    """``issue release <iid> --claim-host <host>``: the retire of host ``host``'s claim, whatever its run."""
    return (ISSUE, "release", str(ISSUE_IID), OPTION_CLAIM_HOST, host)


# --- The fake host's answers --------------------------------------------------------------------------------------


class Answer(NamedTuple):
    """One response the fake host serves for its method and URL, in any order of the URL's own query pairs."""

    method: str
    url: str
    body: Any = None
    status: int = OK
    headers: Tuple[Tuple[str, str], ...] = ()


def segment(*, project: Any) -> str:
    """``project`` as ONE path segment, ``/`` written ``%2F`` (conventions.md "URL-encoding path parameters")."""
    return urllib.parse.quote(string=str(project), safe="")


def project_url(*, project: Any, suffix: str = "") -> str:
    """``/projects/:id`` of ``project``, plus ``suffix``, under the fake host's REST base."""
    return f"{fx.REST_BASE}/projects/{segment(project=project)}{suffix}"


def issue_url(*, project: Any) -> str:
    return project_url(project=project, suffix=f"/issues/{ISSUE_IID}")


def labels_url(*, project: Any) -> str:
    """``/projects/:id/labels``: where a claim label is created."""
    return project_url(project=project, suffix="/labels")


def claim_label_url(*, project: Any) -> str:
    """The claim label's read: by title, a project label only (issue #101 design.md D1)."""
    return f"{labels_url(project=project)}/{CLAIM_LABEL}{QUERY_SEPARATOR}{NO_ANCESTOR_GROUPS}"


def claims_list_url(*, project: Any, page: Optional[int] = None) -> str:
    """The list verb's read of ``project``'s labels (design C4): the claim-label search, a project label only, the
    transport's page size, and ``page`` where given."""
    pairs = [NO_ANCESTOR_GROUPS, CLAIMS_SEARCH, PER_PAGE]
    if page is not None:
        pairs.append(f"page={page}")
    return f"{labels_url(project=project)}{QUERY_SEPARATOR}{PAIR_SEPARATOR.join(pairs)}"


def issue_record(
    *, state: str = STATE_OPENED, labels: Sequence[str] = (), assignees: Sequence[Mapping[str, Any]] = ()
) -> Dict[str, Any]:
    """The target issue as ``GET /projects/:id/issues/:issue_iid`` returns it, with the fields the verbs read."""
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


def issue_read(
    *,
    project: Any,
    state: str = STATE_OPENED,
    labels: Sequence[str] = (),
    assignees: Sequence[Mapping[str, Any]] = (),
) -> Answer:
    return Answer(
        method=METHOD_GET,
        url=issue_url(project=project),
        body=issue_record(state=state, labels=labels, assignees=assignees),
    )


def label_record(*, description: str, name: str = CLAIM_LABEL, label_id: int = CLAIM_LABEL_ID) -> Dict[str, Any]:
    """A project label as the Project labels API returns and lists it."""
    return {FIELD_ID: label_id, FIELD_NAME: name, FIELD_COLOR: CLAIM_COLOR, FIELD_DESCRIPTION: description}


def label_read(*, project: Any, description: str) -> Answer:
    """The claim label's read answering a label of ``description``."""
    return Answer(method=METHOD_GET, url=claim_label_url(project=project), body=label_record(description=description))


def label_absent(*, project: Any) -> Answer:
    """The claim label's read answering ``404``: no claim."""
    return Answer(method=METHOD_GET, url=claim_label_url(project=project), body=LABEL_NOT_FOUND, status=NOT_FOUND)


def label_create(*, project: Any, status: int = CREATED, body: Any = None) -> Answer:
    """The claim label's create, answered ``201`` with this claimer's label unless ``status`` and ``body`` say
    otherwise."""
    answered = label_record(description=CLAIM_DESCRIPTION) if body is None else body
    return Answer(method=METHOD_POST, url=labels_url(project=project), body=answered, status=status)


def label_retire(*, project: Any, status: int = NO_CONTENT) -> Answer:
    """The retire: ``DELETE`` of the claim label by the ``id`` its read answered."""
    body = LABEL_NOT_FOUND if status == NOT_FOUND else None
    return Answer(method=METHOD_DELETE, url=f"{labels_url(project=project)}/{CLAIM_LABEL_ID}", body=body, status=status)


def project_read(*, place: Any, body: Any) -> Answer:
    """The read of the claims project, ``tenant-scale#retrieve-a-project`` with ``id`` the place (DL-009)."""
    return Answer(method=METHOD_GET, url=project_url(project=place), body=body)


def orderings(*, url: str) -> List[str]:
    """``url`` with its query in every order its own pairs may be given (``registry.encode`` keeps the caller's order),
    the transport's paging pairs (``PAGING_PARAMETERS``) kept last in their order."""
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


def canonical(*, method: str, url: str) -> Tuple[str, str, Tuple[Tuple[str, str], ...]]:
    """A request as the assertions compare it: its method, its URL without the query (the path as sent, ``%2F`` kept),
    and its query pairs, decoded and sorted."""
    parts = urllib.parse.urlsplit(url=url)
    query = tuple(sorted(urllib.parse.parse_qsl(qs=parts.query, keep_blank_values=True)))
    return (method, f"{parts.scheme}://{parts.netloc}{parts.path}", query)


def expected(*, answers: Sequence[Answer]) -> List[Tuple[str, str, Tuple[Tuple[str, str], ...]]]:
    """The requests of ``answers``, in order, as ``canonical`` reads them."""
    return [canonical(method=answer.method, url=answer.url) for answer in answers]


# --- The mode record and the clone --------------------------------------------------------------------------------


def document_bytes(*, document: Mapping[str, Any]) -> bytes:
    """``document`` as ``install_mode.record_mode`` writes a record: indent 2 and a line feed."""
    return (json.dumps(obj=dict(document), indent=RECORD_INDENT) + LINE_END).encode(encoding=TEXT_ENCODING)


def team_record(*, place: Any) -> bytes:
    """The record of a team's no-commit clone: the mode, the disclosure answer and the claims place ``place``, as
    ``install_mode.py set --mode no-commit --disclosure not-required --claims <place>`` writes it (design C1)."""
    return document_bytes(
        document={FIELD_MODE: MODE_NO_COMMIT, FIELD_DISCLOSURE: DISCLOSURE_NOT_REQUIRED, FIELD_CLAIMS: place}
    )


#: A no-commit record with no claims place, and a committed one.
SOLO_RECORD = document_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_DISCLOSURE: DISCLOSURE_NOT_REQUIRED})
COMMITTED_RECORD = document_bytes(document={FIELD_MODE: MODE_COMMITTED})
TEAM_RECORD = team_record(place=CLAIMS_PATH)


def git_env() -> Dict[str, str]:
    """This process's environment without the variables that point git at another repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if name not in GIT_LOCAL_ENV and not name.startswith(GIT_CONFIG_PREFIXES)
    }


def init_clone(*, root: Path) -> Path:
    """``root`` made a git repository of its own with ``git init``: its ``.git`` is its git common directory."""
    root.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        args=[GIT_PROGRAM, *GIT_INIT],
        cwd=str(root),
        env=git_env(),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == 0, f"git init failed in {root}: {completed.stderr}"
    return root


def write_record(*, root: Path, data: Optional[bytes]) -> None:
    """The mode record of the clone at ``root`` holding exactly ``data``; none for ``NO_RECORD``."""
    path = root / GIT_DIR_NAME / RECORD_FILE_NAME
    if data is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(data=data)


#: The old settings file of the one-release fallback (``framework_settings``): while ``config/framework.json`` does not
#: exist it answers the ``gitlab.*`` keys as it holds them, with no check of their kind.
LEGACY_CONFIG_FILE = Path(fx.CONFIG_DIR) / "gitlab.json"


def write_settings(*, root: Path, project: Any, legacy: bool) -> None:
    """The settings of a run under ``root`` whose ``gitlab.project_id`` is ``project``: the files ``write_config``
    writes, or with ``legacy`` a ``config/gitlab.json`` holding ``hostname`` and ``project_id`` as given, no
    ``config/framework.json`` and no machine file, and the token in the token file."""
    if not legacy:
        fx.write_config(root=root, config={FIELD_HOSTNAME: fx.HOST, FIELD_PROJECT_ID: project, FIELD_TOKEN: TOKEN})
        return
    for newer in (fx.PROJECT_FILE, fx.MACHINE_FILE):
        (root / newer).unlink(missing_ok=True)
    legacy_file = root / LEGACY_CONFIG_FILE
    legacy_file.parent.mkdir(parents=True, exist_ok=True)
    document = {FIELD_HOSTNAME: fx.HOST, FIELD_PROJECT_ID: project}
    legacy_file.write_text(data=json.dumps(obj=document), encoding=TEXT_ENCODING)
    fx.write_token(root=root, token=TOKEN)


def set_marker(*, monkeypatch: pytest.MonkeyPatch, present: bool) -> None:
    """Put the test marker in ``sys._xoptions``, as ``-X sff_test_marker`` does, or take it out, until the test ends."""
    if present:
        monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)
    else:
        monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.install_socket_guard(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def _no_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test marker unless a test sets it."""
    set_marker(monkeypatch=monkeypatch, present=False)


# --- One run of the entry script ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Run:
    """One in-process run of the entry script: its exit code, what it wrote, the requests the fake host received and
    the messages of the log records it emitted."""

    exit_code: Any
    stdout: str
    stderr: str
    requests: Tuple[Any, ...]
    messages: Tuple[str, ...]


@dataclass
class Harness:
    """A ``git init`` project (``root``) and the fixtures one in-process run of the entry script needs."""

    root: Path
    monkeypatch: pytest.MonkeyPatch
    capsys: pytest.CaptureFixture[str]
    caplog: pytest.LogCaptureFixture

    @property
    def shown_record(self) -> str:
        """The mode record's path as ``install_mode`` names it (``Clone.record_path``), with ``/``."""
        return ((self.root / GIT_DIR_NAME).resolve() / RECORD_FILE_NAME).as_posix()

    def run(
        self,
        *,
        argv: Sequence[str],
        record: Optional[bytes],
        project: Any,
        answers: Sequence[Answer] = (),
        legacy: bool = False,
    ) -> Run:
        """Run ``argv`` through a freshly loaded entry script's ``main`` in ``root``, whose mode record holds exactly
        ``record`` (none for ``NO_RECORD``) and whose ``gitlab.project_id`` is ``project`` (``write_settings``, in the
        old ``config/gitlab.json`` with ``legacy``), against a fresh fake host serving ``answers`` (``orderings``) and
        ``403`` to anything else."""
        write_record(root=self.root, data=record)
        write_settings(root=self.root, project=project, legacy=legacy)
        self.monkeypatch.chdir(path=self.root)
        fake = fx.FakeGitLab().install(monkeypatch=self.monkeypatch)
        for answer in answers:
            for url in orderings(url=answer.url):
                fake.script(
                    method=answer.method, url=url, status=answer.status, headers=answer.headers, body=answer.body
                )
        for _ in range(UNSCRIPTED_ANSWERS):
            fake.script_next(status=FORBIDDEN, body=FORBIDDEN_ANSWER)
        wrapper = fx.load_wrapper(module_name=WRAPPER_MODULE)
        logged = len(self.caplog.records)
        exit_code = fx.run_main(wrapper=wrapper, argv=argv)
        captured = self.capsys.readouterr()
        return Run(
            exit_code=exit_code,
            stdout=captured.out,
            stderr=captured.err,
            requests=tuple(fake.requests),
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
        f"logged {list(run.messages)}"
    )


def sent(*, run: Run) -> List[Tuple[str, str, Tuple[Tuple[str, str], ...]]]:
    """The requests ``run`` sent, in order, as ``canonical`` reads them."""
    return [canonical(method=request.method, url=request.url) for request in run.requests]


def normalized(*, text: str) -> str:
    """``text`` as the assertions read it: ``/`` for every backslash, case folded."""
    return text.replace(BACKSLASH, SLASH).casefold()


def naming(*, run: Run, texts: Sequence[str]) -> List[str]:
    """The messages ``run`` logged that hold every one of ``texts``, each read with ``/`` and case folded."""
    wanted = [normalized(text=text) for text in texts]
    return [message for message in run.messages if all(piece in normalized(text=message) for piece in wanted)]


def verb_words(*, argv: Sequence[str]) -> str:
    """The verb of ``argv`` as a refusal names it: the group and its subcommand (``issue start``)."""
    return " ".join(argv[:2])


def names_project(*, url: str, project: Any) -> bool:
    """Whether ``url`` is ``project``'s ``/projects/:id`` or lies under it."""
    prefix = project_url(project=project)
    return url == prefix or url.startswith((f"{prefix}/", f"{prefix}{QUERY_SEPARATOR}"))


def target_writes(*, run: Run, project: Any) -> List[str]:
    """The requests of ``run`` that name the target ``project`` and are not a ``GET``."""
    return [
        f"{request.method} {request.url}"
        for request in run.requests
        if request.method != METHOD_GET and names_project(url=request.url, project=project)
    ]


def target_requests(*, run: Run, project: Any) -> List[str]:
    """Every request of ``run`` that names the target ``project``."""
    return [
        f"{request.method} {request.url}" for request in run.requests if names_project(url=request.url, project=project)
    ]


def printed(*, run: Run) -> Any:
    """The JSON value ``run`` printed on standard output."""
    assert run.stdout.strip(), f"nothing was printed: {outcome_of(run=run)}"
    return json.loads(s=run.stdout)


def claim_check_output(*, state: str, place: Any, claimed: bool) -> Dict[str, Any]:
    """What ``issue claim-check`` and ``issue start`` print in team mode (design C4): ``{iid, state, claims,
    claimed}``."""
    return {FIELD_IID: ISSUE_IID, FIELD_STATE: state, FIELD_CLAIMS: place, FIELD_CLAIMED: claimed}


def assert_read_as_the_control(*, run: Run, control: Run, record: str) -> None:
    """``run`` served as ``control``, the no-record run, was: the control exited 0 having sent a ``GET``, and ``run``
    exits the same, sends the same requests with the same bodies and prints the same, and logs nothing naming the
    no-commit mode or the mode record (``test_gitlab_wrapper_no_commit.assert_same``)."""
    assert control.exit_code == EXIT_OK, f"the control run failed: {outcome_of(run=control)}"
    assert control.requests and control.requests[0].method == METHOD_GET, outcome_of(run=control)
    assert run.exit_code == control.exit_code, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert [(request.method, request.url, request.body) for request in run.requests] == [
        (request.method, request.url, request.body) for request in control.requests
    ], f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert run.stdout == control.stdout, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert naming(run=run, texts=(NO_COMMIT_WORD,)) == [], outcome_of(run=run)
    assert naming(run=run, texts=(record,)) == [], outcome_of(run=run)


# --- AC-2.1 -----------------------------------------------------------------------------------------------------------

#: The forms in which neither the text nor a read can show the place to be the target: both paths, both numeric ids,
#: each pair unequal, so the target check sends nothing (DL-009).
UNMIXED_FORMS = (
    pytest.param(TARGET_PATH, CLAIMS_PATH, id="both-paths"),
    pytest.param(TARGET_ID, CLAIMS_ID, id="both-numeric"),
)


@pytest.mark.parametrize(argnames=("target", "place"), argvalues=UNMIXED_FORMS)
def test_team_start_claims_on_the_place_and_only_reads_the_target(target: Any, place: str, harness: Harness) -> None:
    """AC-2.1 (design C4, the team branch of ``start_issue``): in team mode, the target issue open, assigned to another
    login and carrying the in-progress label, ``issue start`` exits 0 having sent exactly the target issue's read and
    the place's claim-label read, create and re-read: no ``GET /user``, no ``PUT``, no note, no request to the target
    but its issue's ``GET``. The create names this claimer, and the start prints ``{iid, state, claims, claimed}``."""
    answers = (
        issue_read(project=target, labels=(IN_PROGRESS, OTHER_LABEL), assignees=(OTHER_USER,)),
        label_absent(project=place),
        label_create(project=place),
        label_read(project=place, description=CLAIM_DESCRIPTION),
    )

    run = harness.run(argv=START, record=team_record(place=place), project=target, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert target_writes(run=run, project=target) == [], outcome_of(run=run)
    created = {FIELD_NAME: CLAIM_LABEL, FIELD_COLOR: CLAIM_COLOR, FIELD_DESCRIPTION: CLAIM_DESCRIPTION}
    assert run.requests[2].json() == created, outcome_of(run=run)
    assert printed(run=run) == claim_check_output(state=STATE_OPENED, place=place, claimed=True), outcome_of(run=run)


def test_team_start_refuses_an_issue_that_is_not_open(harness: Harness) -> None:
    """AC-2.1 (design C4: ``_read_issue`` on the target and ``_refuse_not_open``, exit 1): in team mode a closed target
    issue exits 1 having sent only its read, and one log record names the issue and its state."""
    answers = (issue_read(project=TARGET_PATH, state=STATE_CLOSED),)

    run = harness.run(argv=START, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_API_ERROR, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert len(naming(run=run, texts=(f"#{ISSUE_IID}", STATE_CLOSED))) == 1, outcome_of(run=run)


# --- AC-2.2 -----------------------------------------------------------------------------------------------------------

#: A claim label on the place naming another claimer, or none: the texts the one refusal names (the holder; for a label
#: naming none, the label and the claims place the hint sends the operator to, design C4).
HELD_LABELS = (
    pytest.param(OTHER_HOST_DESCRIPTION, (CLAIM_LABEL, OTHER_CLAIM_HOST, OTHER_CLAIM_RUN), id="another-claimer"),
    pytest.param(NO_CLAIMER_DESCRIPTION, (CLAIM_LABEL, CLAIMS_PATH), id="no-claimer"),
)


@pytest.mark.parametrize(argnames=("description", "texts"), argvalues=HELD_LABELS)
def test_team_start_refuses_another_holder_or_none(description: str, texts: Tuple[str, ...], harness: Harness) -> None:
    """AC-2.2 (design C4: a label → ``_refuse_unless_named`` with ``NOT_CLAIMED``; GitLab's ``issue start`` has no
    ``--force``): a place label naming another claimer, or naming none, exits 1 having sent only the target issue's
    read and the place's label read; one log record names the holder, or the label and the claims place, and none
    names the ``call`` that deletes a label on the target."""
    answers = (issue_read(project=TARGET_PATH), label_read(project=CLAIMS_PATH, description=description))

    run = harness.run(argv=START, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_API_ERROR, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert len(naming(run=run, texts=texts)) == 1, outcome_of(run=run)
    assert naming(run=run, texts=(DELETE_LABEL_CALL,)) == [], outcome_of(run=run)


def test_team_start_reclaims_its_own_label(harness: Harness) -> None:
    """AC-2.2 (design C4: this claimer's label is a re-claim; GitLab's ``issue start`` has no ``--strict``): a place
    label naming this claimer exits 0 with no create, having sent the target issue's read and the place's label read
    and fresh re-read, and prints the claim."""
    answers = (
        issue_read(project=TARGET_PATH),
        label_read(project=CLAIMS_PATH, description=CLAIM_DESCRIPTION),
        label_read(project=CLAIMS_PATH, description=CLAIM_DESCRIPTION),
    )

    run = harness.run(argv=START, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    output = claim_check_output(state=STATE_OPENED, place=CLAIMS_PATH, claimed=True)
    assert printed(run=run) == output, outcome_of(run=run)


class CreateRace(NamedTuple):
    """A create that loses: its answer, the re-read's, the texts some log record names and those none may hold."""

    status: int
    body: Any
    reread: Answer
    named: Tuple[str, ...]
    unnamed: Tuple[str, ...]


#: DL-014: a `409` whose re-read names another claimer refuses naming the holder; a `409` whose re-read shows none
#: refuses naming the claim label without the create's answer; a `403` whose re-read shows none is the create's own
#: error (a token that cannot write the place is no lost race).
LOST_CREATES = (
    pytest.param(
        CreateRace(
            status=CONFLICT,
            body=LABEL_EXISTS,
            reread=label_read(project=CLAIMS_PATH, description=OTHER_HOST_DESCRIPTION),
            named=(OTHER_CLAIM_HOST, OTHER_CLAIM_RUN),
            unnamed=(),
        ),
        id="409-another-claimer",
    ),
    pytest.param(
        CreateRace(
            status=CONFLICT,
            body=LABEL_EXISTS,
            reread=label_absent(project=CLAIMS_PATH),
            named=(CLAIM_LABEL,),
            unnamed=(ANSWERED_CONFLICT,),
        ),
        id="409-no-label",
    ),
    pytest.param(
        CreateRace(
            status=FORBIDDEN,
            body=FORBIDDEN_ANSWER,
            reread=label_absent(project=CLAIMS_PATH),
            named=(ANSWERED_FORBIDDEN,),
            unnamed=(),
        ),
        id="403-no-label",
    ),
)


@pytest.mark.parametrize(argnames="race", argvalues=LOST_CREATES)
def test_team_start_loses_a_concurrent_create(race: CreateRace, harness: Harness) -> None:
    """AC-2.2 (design C4, DL-014): the place holds no label at the start's read and the create is refused; the start
    exits 1 having sent the target issue's read and the place's label read, create and re-read, and nothing after; a
    log record holds each of the case's named texts, and none the case's unnamed ones."""
    answers = (
        issue_read(project=TARGET_PATH),
        label_absent(project=CLAIMS_PATH),
        label_create(project=CLAIMS_PATH, status=race.status, body=race.body),
        race.reread,
    )

    run = harness.run(argv=START, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_API_ERROR, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert naming(run=run, texts=race.named) != [], outcome_of(run=run)
    for text in race.unnamed:
        assert naming(run=run, texts=(text,)) == [], f"a log record holds {text!r}: {outcome_of(run=run)}"


def test_team_start_fails_when_the_fresh_read_shows_no_label(harness: Harness) -> None:
    """AC-2.2 (design C4: a fresh ``_read_claim_label`` on the place and ``_verify_claim_label``): a create answered
    ``201`` whose fresh re-read shows no label exits 1, the start exiting 0 only when that read names this claimer, and
    a log record names the claim label."""
    answers = (
        issue_read(project=TARGET_PATH),
        label_absent(project=CLAIMS_PATH),
        label_create(project=CLAIMS_PATH),
        label_absent(project=CLAIMS_PATH),
    )

    run = harness.run(argv=START, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_API_ERROR, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert naming(run=run, texts=(CLAIM_LABEL,)) != [], outcome_of(run=run)


# --- AC-2.3 -----------------------------------------------------------------------------------------------------------


def assert_release_output(*, run: Run, claimed: Optional[bool] = None) -> None:
    """A team release printed ``{iid, claims, claimed}`` (design C4), the place as ``claims``; ``claimed`` as given
    where one is."""
    output = printed(run=run)
    assert set(output) == {FIELD_IID, FIELD_CLAIMS, FIELD_CLAIMED}, outcome_of(run=run)
    assert (output[FIELD_IID], output[FIELD_CLAIMS]) == (ISSUE_IID, CLAIMS_PATH), outcome_of(run=run)
    if claimed is not None:
        assert output[FIELD_CLAIMED] is claimed, outcome_of(run=run)


def test_team_release_retires_its_own_label_on_the_place(harness: Harness) -> None:
    """AC-2.3 (design C4: a retire goes to the place, no issue step): a place label naming this claimer is retired by
    its ``id`` on the place; the release exits 0 having sent no request to the target at all."""
    answers = (label_read(project=CLAIMS_PATH, description=CLAIM_DESCRIPTION), label_retire(project=CLAIMS_PATH))

    run = harness.run(argv=RELEASE, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert target_requests(run=run, project=TARGET_PATH) == [], outcome_of(run=run)
    assert_release_output(run=run)


@pytest.mark.parametrize(argnames=("description", "texts"), argvalues=HELD_LABELS)
def test_team_release_refuses_another_or_no_claimer(description: str, texts: Tuple[str, ...], harness: Harness) -> None:
    """AC-2.3 (design C4: a plain release runs ``_refuse_unless_named`` with ``NOT_RELEASED``): a place label naming
    another claimer, or naming none, exits 1 with no write, having sent only the place's label read; one log record
    names the holder, or the label and the claims place, and none names the ``call`` that deletes a label."""
    answers = (label_read(project=CLAIMS_PATH, description=description),)

    run = harness.run(argv=RELEASE, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_API_ERROR, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert len(naming(run=run, texts=texts)) == 1, outcome_of(run=run)
    assert naming(run=run, texts=(DELETE_LABEL_CALL,)) == [], outcome_of(run=run)


def test_team_release_of_no_label_writes_nothing(harness: Harness) -> None:
    """AC-2.3 (design C4: none prints ``{iid, claims, claimed}`` with nothing written): with no claim label on the
    place the release exits 0 having sent only the place's label read, and prints ``claimed`` false."""
    answers = (label_absent(project=CLAIMS_PATH),)

    run = harness.run(argv=RELEASE, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert_release_output(run=run, claimed=False)


#: `--claim-host H` (design C4): the place's label, None for none, the host given, and whether the label is retired: a
#: label naming host H, whatever its run, is; any other label, or none, is not, and nothing is written.
CLAIM_HOST_RELEASES = (
    pytest.param(OTHER_HOST_DESCRIPTION, OTHER_CLAIM_HOST, True, id="another-host-matching"),
    pytest.param(OTHER_RUN_DESCRIPTION, CLAIM_HOST, True, id="this-host-another-run"),
    pytest.param(OTHER_HOST_DESCRIPTION, THIRD_HOST, False, id="another-host-not-matching"),
    pytest.param(NO_CLAIMER_DESCRIPTION, CLAIM_HOST, False, id="no-claimer"),
    pytest.param(None, OTHER_CLAIM_HOST, False, id="no-label"),
)


@pytest.mark.parametrize(argnames=("description", "host", "retired"), argvalues=CLAIM_HOST_RELEASES)
def test_team_release_by_claim_host(description: Optional[str], host: str, retired: bool, harness: Harness) -> None:
    """AC-2.3 (design C4, DL-004): ``issue release <iid> --claim-host H`` in team mode exits 0; it retires the place's
    label where it names host H, whatever its run, and otherwise sends nothing but the label's read; no request names
    the target."""
    read = (
        label_absent(project=CLAIMS_PATH)
        if description is None
        else label_read(project=CLAIMS_PATH, description=description)
    )
    answers = (read, label_retire(project=CLAIMS_PATH)) if retired else (read,)

    run = harness.run(argv=release_by_host(host=host), record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert target_requests(run=run, project=TARGET_PATH) == [], outcome_of(run=run)


def test_team_release_counts_a_404_retired(harness: Harness) -> None:
    """AC-2.3 (design C4: the retire's ``404`` counts as retired): this claimer's place label whose ``DELETE`` answers
    ``404`` exits 0, having sent the label's read and its retire and nothing to the target."""
    answers = (
        label_read(project=CLAIMS_PATH, description=CLAIM_DESCRIPTION),
        label_retire(project=CLAIMS_PATH, status=NOT_FOUND),
    )

    run = harness.run(argv=RELEASE, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert target_requests(run=run, project=TARGET_PATH) == [], outcome_of(run=run)


# --- AC-2.4 -----------------------------------------------------------------------------------------------------------

#: The target issue's state × the place holding the claim label or not, and the exit (UB-4's contract): 3 only for an
#: open issue whose place holds no label. The target issue carries the in-progress label and an assignee in every case,
#: which in team mode do not count as a claim.
CLAIM_CHECKS = (
    pytest.param(STATE_OPENED, False, EXIT_CLAIM_UNCLAIMED, id="open-no-label"),
    pytest.param(STATE_OPENED, True, EXIT_OK, id="open-label"),
    pytest.param(STATE_CLOSED, False, EXIT_OK, id="closed-no-label"),
    pytest.param(STATE_CLOSED, True, EXIT_OK, id="closed-label"),
)


@pytest.mark.parametrize(argnames=("state", "held", "exit_code"), argvalues=CLAIM_CHECKS)
def test_team_claim_check_exits_3_only_when_open_and_the_place_holds_no_label(
    state: str, held: bool, exit_code: int, harness: Harness
) -> None:
    """AC-2.4 (design C4: ``_read_issue`` on the target and ``_read_claim_label`` on the place): in team mode
    ``issue claim-check`` sends the target issue's read and the place's label read, both ``GET``, prints ``{iid, state,
    claims, claimed}`` with ``claimed`` the place's label alone, and exits 3 when the issue is open and unclaimed,
    else 0."""
    label = (
        label_read(project=CLAIMS_PATH, description=CLAIM_DESCRIPTION) if held else label_absent(project=CLAIMS_PATH)
    )
    answers = (
        issue_read(project=TARGET_PATH, state=state, labels=(IN_PROGRESS,), assignees=(OTHER_USER,)),
        label,
    )

    run = harness.run(argv=CLAIM_CHECK, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == exit_code, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert printed(run=run) == claim_check_output(state=state, place=CLAIMS_PATH, claimed=held), outcome_of(run=run)


# --- AC-2.5 -----------------------------------------------------------------------------------------------------------

#: Records `install_mode` cannot read (`_record_object`), and no-commit records whose `claims` member is no claims place
#: (`read_claims`: null, a number, a list, one part, whitespace).
UNREADABLE_RECORDS = (
    pytest.param(NOT_JSON_RECORD, id="not-json"),
    pytest.param(NOT_UTF8_RECORD, id="not-utf-8"),
    pytest.param(document_bytes(document={FIELD_MODE: OTHER_MODE, FIELD_CLAIMS: CLAIMS_PATH}), id="another-mode"),
    pytest.param(document_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_CLAIMS: None}), id="claims-null"),
    pytest.param(document_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_CLAIMS: 4242}), id="claims-number"),
    pytest.param(document_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_CLAIMS: [CLAIMS_PATH]}), id="claims-list"),
    pytest.param(document_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_CLAIMS: "claims"}), id="claims-one-part"),
    pytest.param(
        document_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_CLAIMS: "group/ claims"}), id="claims-whitespace"
    ),
)
#: The target's answers to its claim check (open, the in-progress label, no claim label: claimed, exit 0) and to its
#: list verb (one page, one claim label).
TARGET_CLAIM_CHECK_ANSWERS = (
    issue_read(project=TARGET_PATH, labels=(IN_PROGRESS,)),
    label_absent(project=TARGET_PATH),
)
TARGET_CLAIMS_LIST_ANSWERS = (
    Answer(
        method=METHOD_GET,
        url=claims_list_url(project=TARGET_PATH),
        body=[label_record(description=CLAIM_DESCRIPTION)],
    ),
)
#: The claims verbs with what the target answers them, and whether an unreadable record refuses them (the start and
#: the release) or leaves them reading the target (the claim check and the list verb).
UNREADABLE_VERBS = (
    pytest.param(START, (), True, id="issue-start"),
    pytest.param(RELEASE, (), True, id="issue-release"),
    pytest.param(CLAIM_CHECK, TARGET_CLAIM_CHECK_ANSWERS, False, id="issue-claim-check"),
    pytest.param(CLAIMS_LIST, TARGET_CLAIMS_LIST_ANSWERS, False, id="issue-claims"),
)


@pytest.mark.parametrize(argnames=("argv", "answers", "refused"), argvalues=UNREADABLE_VERBS)
@pytest.mark.parametrize(argnames="record", argvalues=UNREADABLE_RECORDS)
def test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone(
    argv: Tuple[str, ...], answers: Tuple[Answer, ...], refused: bool, record: bytes, harness: Harness
) -> None:
    """AC-2.5, DL-013 (design C4 steps 1 to 3): with a record ``install_mode`` cannot read, or a no-commit record whose
    ``claims`` member is no claims place, ``issue start`` and ``issue release`` exit 2, send nothing and log one record
    naming the verb and the record; ``issue claim-check`` and ``issue claims`` are served as with no record, reading
    the target (``assert_read_as_the_control``)."""
    if refused:
        run = harness.run(argv=argv, record=record, project=TARGET_PATH)
        assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
        assert run.requests == (), outcome_of(run=run)
        assert len(naming(run=run, texts=(verb_words(argv=argv), harness.shown_record))) == 1, outcome_of(run=run)
        return
    control = harness.run(argv=argv, record=NO_RECORD, project=TARGET_PATH, answers=answers)

    run = harness.run(argv=argv, record=record, project=TARGET_PATH, answers=answers)

    assert_read_as_the_control(run=run, control=control, record=harness.shown_record)


#: A claims place that is the target as the text shows it (DL-009: both paths, equal casefolded; both numeric ids,
#: equal as numbers).
TARGET_AS_PLACE = (
    pytest.param(TARGET_PATH, TARGET_PATH, id="the-target-path"),
    pytest.param(TARGET_PATH, TARGET_PATH_OTHER_CASE, id="the-target-path-in-other-case"),
    pytest.param(TARGET_ID, str(TARGET_ID), id="the-target-id"),
    pytest.param(TARGET_ID, f"0{TARGET_ID}", id="the-target-id-with-a-leading-zero"),
)


@pytest.mark.parametrize(argnames=("target", "place"), argvalues=TARGET_AS_PLACE)
@pytest.mark.parametrize(argnames="argv", argvalues=CLAIMS_VERBS)
def test_a_bad_claims_place_refuses_every_claims_verb_with_exit_2(
    argv: Tuple[str, ...], target: Any, place: str, harness: Harness
) -> None:
    """AC-2.5 (design C4, the target step of ``_refuse_no_commit``): a claims place that is the target by its text
    refuses each claims verb: exit 2, nothing sent, and one log record naming the verb and the place."""
    run = harness.run(argv=argv, record=team_record(place=place), project=target)

    assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), outcome_of(run=run)
    assert len(naming(run=run, texts=(verb_words(argv=argv), place))) == 1, outcome_of(run=run)


class MixedForm(NamedTuple):
    """One target and claims place of which exactly one is numeric, the claims project's read answer, and whether the
    answer shows the place to be the target (or gives no member to compare), refusing."""

    target: Any
    place: str
    answer: Dict[str, Any]
    refused: bool


#: DL-009, DL-015: the read answering the target's `id` (a numeric target) or its `path_with_namespace` (a path target,
#: in other case), or an answer whose compared member is not an integer `id` or a string `path_with_namespace`, is
#: refused; another project's integer `id` and string `path_with_namespace` pass.
def numeric_target(*, answer: Dict[str, Any], refused: bool) -> MixedForm:
    """A numeric target and a path place whose read answers ``answer``."""
    return MixedForm(target=TARGET_ID, place=CLAIMS_PATH, answer=answer, refused=refused)


def path_target(*, answer: Dict[str, Any], refused: bool) -> MixedForm:
    """A path target and a numeric place whose read answers ``answer``."""
    return MixedForm(target=TARGET_PATH, place=CLAIMS_ID, answer=answer, refused=refused)


CLAIMS_PROJECT_ID = int(CLAIMS_ID)
MIXED_REFUSALS = (
    ("answering-the-target-id", numeric_target(answer={FIELD_ID: TARGET_ID}, refused=True)),
    (
        "answering-the-target-path",
        path_target(
            answer={FIELD_ID: CLAIMS_PROJECT_ID, FIELD_PATH_WITH_NAMESPACE: TARGET_PATH_OTHER_CASE}, refused=True
        ),
    ),
    ("answering-no-id", numeric_target(answer={FIELD_PATH_WITH_NAMESPACE: CLAIMS_PATH}, refused=True)),
    (
        "answering-a-text-id",
        numeric_target(answer={FIELD_ID: CLAIMS_ID, FIELD_PATH_WITH_NAMESPACE: CLAIMS_PATH}, refused=True),
    ),
    ("answering-no-path", path_target(answer={FIELD_ID: CLAIMS_PROJECT_ID}, refused=True)),
    (
        "answering-a-numeric-path",
        path_target(answer={FIELD_ID: CLAIMS_PROJECT_ID, FIELD_PATH_WITH_NAMESPACE: 5}, refused=True),
    ),
)
ANOTHER_PROJECT = {FIELD_ID: CLAIMS_PROJECT_ID, FIELD_PATH_WITH_NAMESPACE: CLAIMS_PATH}
MIXED_CASES = (
    *(
        pytest.param(verb.values[0], form, id=f"{verb.id}-{case_id}")
        for verb in CLAIMS_VERBS
        for case_id, form in MIXED_REFUSALS
    ),
    pytest.param(START, numeric_target(answer=ANOTHER_PROJECT, refused=False), id="issue-start-numeric-target"),
    pytest.param(START, path_target(answer=ANOTHER_PROJECT, refused=False), id="issue-start-path-target"),
)


@pytest.mark.parametrize(argnames=("argv", "form"), argvalues=MIXED_CASES)
def test_a_mixed_form_target_is_refused_after_one_read(
    argv: Tuple[str, ...], form: MixedForm, harness: Harness
) -> None:
    """AC-2.5, DL-009, DL-015 (design C4, ``_refuse_the_target_as_claims``): where exactly one of the target and the
    place is numeric, the handler's first request is one ``GET`` of the claims project. An answer showing the place to
    be the target, or holding no integer ``id`` / string ``path_with_namespace`` to compare, refuses each claims verb
    with exit 2 after that one read and logs one record naming the verb and the place; another project's answer lets
    ``issue start`` go on to the target issue's read and the place's label read, create and re-read, exit 0."""
    read = project_read(place=form.place, body=form.answer)
    if form.refused:
        run = harness.run(argv=argv, record=team_record(place=form.place), project=form.target, answers=(read,))
        assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
        assert sent(run=run) == expected(answers=(read,)), outcome_of(run=run)
        assert len(naming(run=run, texts=(verb_words(argv=argv), form.place))) == 1, outcome_of(run=run)
        return
    answers = (
        read,
        issue_read(project=form.target),
        label_absent(project=form.place),
        label_create(project=form.place),
        label_read(project=form.place, description=CLAIM_DESCRIPTION),
    )

    run = harness.run(argv=argv, record=team_record(place=form.place), project=form.target, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert target_writes(run=run, project=form.target) == [], outcome_of(run=run)


#: The claims place that is the numeric ID 1, and a `project_id` the old `config/gitlab.json` holds as JSON `true`,
#: which reaches the entry script's text check as the `bool` `True`, equal to 1 as a number.
PLACE_ONE = "1"
BOOLEAN_PROJECT_ID = True


def test_a_boolean_project_id_is_not_the_project_1(harness: Harness) -> None:
    """AC-2.5, DL-009 (design C4, the target text check, ``_common.project_number``): a ``bool`` is no numeric project
    ID, so a ``project_id`` of ``true`` is never the project ``1``. Beside the claims place ``1`` the text check finds
    exactly one numeric form and refuses nothing; ``issue claims`` sends the one read of the claims project, whose
    answer is another project, then reads the place's labels and prints its claim label, exit 0."""
    answers = (
        project_read(place=PLACE_ONE, body={FIELD_ID: int(PLACE_ONE), FIELD_PATH_WITH_NAMESPACE: CLAIMS_PATH}),
        claims_page(project=PLACE_ONE, labels=(label_record(description=CLAIM_DESCRIPTION),)),
    )

    run = harness.run(
        argv=CLAIMS_LIST,
        record=team_record(place=PLACE_ONE),
        project=BOOLEAN_PROJECT_ID,
        answers=answers,
        legacy=True,
    )

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert printed(run=run) == [THIS_CLAIMERS_ENTRY], outcome_of(run=run)


# --- AC-3.1 -----------------------------------------------------------------------------------------------------------

#: The place's labels over two pages: a claimer's label, a label whose description names no claimer, an unrelated
#: label, a name with a leading zero and a name that only holds the prefix; the list verb keeps the claim labels
#: (`claim_label.issue_of_label`), sorted by iid.
FIRST_PAGE = [
    label_record(name="sff-claim-12", description=OTHER_HOST_DESCRIPTION, label_id=701),
    label_record(name=IN_PROGRESS, description="Work has started.", label_id=702),
    label_record(name=CLAIM_LABEL, description=CLAIM_DESCRIPTION, label_id=703),
]
FOREIGN_DESCRIPTION = "held by hand for the release"
SECOND_PAGE_LABELS = [
    label_record(name="sff-claim-3", description=FOREIGN_DESCRIPTION, label_id=704),
    label_record(name="sff-claim-07", description=CLAIM_DESCRIPTION, label_id=705),
    label_record(name="notes on sff-claim-9", description=CLAIM_DESCRIPTION, label_id=706),
]
#: The list verb's entry of ``sff-claim-7`` naming this claimer.
THIS_CLAIMERS_ENTRY = {FIELD_IID: ISSUE_IID, FIELD_HOST: CLAIM_HOST, FIELD_RUN: CLAIM_RUN}
LISTED_CLAIMS = [
    {FIELD_IID: 3, FIELD_DESCRIPTION: FOREIGN_DESCRIPTION},
    THIS_CLAIMERS_ENTRY,
    {FIELD_IID: 12, FIELD_HOST: OTHER_CLAIM_HOST, FIELD_RUN: OTHER_CLAIM_RUN},
]


def claims_pages(*, project: Any) -> Tuple[Answer, Answer]:
    """``project``'s labels read to their end by offset paging: page 1 naming page 2 in ``x-next-page``, which page 2
    sends empty."""
    return (
        Answer(
            method=METHOD_GET,
            url=claims_list_url(project=project),
            body=FIRST_PAGE,
            headers=((HEADER_NEXT_PAGE, str(SECOND_PAGE)),),
        ),
        Answer(
            method=METHOD_GET,
            url=claims_list_url(project=project, page=SECOND_PAGE),
            body=SECOND_PAGE_LABELS,
            headers=((HEADER_NEXT_PAGE, ""),),
        ),
    )


def test_the_list_verb_prints_every_claim_label_of_the_place(harness: Harness) -> None:
    """AC-3.1 (design C4, DL-006: ``issue claims``): in team mode the list verb reads every page of the place's
    labels, every request a ``GET`` and none to the target, and prints one JSON list sorted by iid: ``{iid, host,
    run}`` for a label naming a claimer, ``{iid, description}`` for one naming none, and nothing for a label that is no
    claim label."""
    answers = claims_pages(project=CLAIMS_PATH)

    run = harness.run(argv=CLAIMS_LIST, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert target_requests(run=run, project=TARGET_PATH) == [], outcome_of(run=run)
    assert printed(run=run) == LISTED_CLAIMS, outcome_of(run=run)


def claims_page(*, project: Any, labels: Sequence[Any]) -> Answer:
    """``project``'s labels read as one page holding ``labels``, whose empty ``x-next-page`` ends the list."""
    return Answer(
        method=METHOD_GET,
        url=claims_list_url(project=project),
        body=list(labels),
        headers=((HEADER_NEXT_PAGE, ""),),
    )


#: Listed items that are no JSON object, each beside the claim label `sff-claim-7`: a string naming a claim label, and
#: an array holding a claim label's object.
NOT_OBJECT_ITEMS = (
    pytest.param("sff-claim-9", id="a-string"),
    pytest.param([label_record(name="sff-claim-4", description=OTHER_HOST_DESCRIPTION, label_id=707)], id="an-array"),
)


@pytest.mark.parametrize(argnames="item", argvalues=NOT_OBJECT_ITEMS)
def test_the_list_verb_leaves_out_a_listed_item_that_is_no_object(item: Any, harness: Harness) -> None:
    """AC-3.1 (design C4, the list verb's ``_claim_entry``): in team mode a labels answer holding an item that is no
    JSON object beside the claim label ``sff-claim-7`` makes ``issue claims`` exit 0, every request a ``GET`` of the
    place and none to the target, and print the claim label's entry alone."""
    answers = (claims_page(project=CLAIMS_PATH, labels=(item, label_record(description=CLAIM_DESCRIPTION))),)

    run = harness.run(argv=CLAIMS_LIST, record=TEAM_RECORD, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert target_requests(run=run, project=TARGET_PATH) == [], outcome_of(run=run)
    assert printed(run=run) == [THIS_CLAIMERS_ENTRY], outcome_of(run=run)


#: Outside team mode (AC-3.1): no record, a committed one, a no-commit one without a claims place.
OUTSIDE_TEAM_LIST_RECORDS = (
    pytest.param(NO_RECORD, id="no-record"),
    pytest.param(COMMITTED_RECORD, id="committed"),
    pytest.param(SOLO_RECORD, id="no-commit-without-claims"),
)


@pytest.mark.parametrize(argnames="record", argvalues=OUTSIDE_TEAM_LIST_RECORDS)
def test_the_list_verb_reads_the_target_outside_team_mode(record: Optional[bytes], harness: Harness) -> None:
    """AC-3.1 (design C4: with no place, the target): outside team mode ``issue claims`` reads every page of the
    target's labels and prints its claim labels, exit 0."""
    answers = claims_pages(project=TARGET_PATH)

    run = harness.run(argv=CLAIMS_LIST, record=record, project=TARGET_PATH, answers=answers)

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
    assert printed(run=run) == LISTED_CLAIMS, outcome_of(run=run)


# --- AC-5.1 -----------------------------------------------------------------------------------------------------------

NOT_TEST_PLACES = (
    pytest.param(NOT_TEST_PATH, id="a-path-outside-the-test-prefix"),
    pytest.param(NOT_TEST_ID, id="a-numeric-id"),
)


@pytest.mark.parametrize(argnames="place", argvalues=NOT_TEST_PLACES)
@pytest.mark.parametrize(argnames="argv", argvalues=CLAIMS_VERBS)
def test_the_marker_refuses_a_claims_place_that_is_not_a_test_one(
    argv: Tuple[str, ...], place: str, harness: Harness
) -> None:
    """AC-5.1 (design C4, the marker step of ``_refuse_no_commit``): with the test marker set and an ``sff-test-*``
    target, a claims place that is no ``<namespace>/sff-test-*`` path, a numeric id included, refuses each claims verb:
    exit 2, nothing sent, and one log record naming the place and the marker."""
    set_marker(monkeypatch=harness.monkeypatch, present=True)

    run = harness.run(argv=argv, record=team_record(place=place), project=EPHEMERAL_TARGET)

    assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), outcome_of(run=run)
    assert len(naming(run=run, texts=(place, MARKER_OPTION))) == 1, outcome_of(run=run)


# --- UB-1 -------------------------------------------------------------------------------------------------------------

#: The records outside team mode under UB-1: none, a committed one, and a committed one holding `claims: null` (design
#: C4 step 2 returns before the claims member is read).
OUTSIDE_TEAM_RECORDS = (
    pytest.param(NO_RECORD, id="no-record"),
    pytest.param(COMMITTED_RECORD, id="committed"),
    pytest.param(document_bytes(document={FIELD_MODE: MODE_COMMITTED, FIELD_CLAIMS: None}), id="committed-claims-null"),
)
#: Today's claim on the target (issue #101 design.md D3 to D5): the start reads the issue and the token's user, creates
#: the claim label, posts the claim record, sends the one claim `PUT` and re-reads; the release retires its label, then
#: reads the issue and the user and sends one `PUT`; the claim check reads the issue and the label.
CLAIMED_ISSUE = issue_record(labels=(IN_PROGRESS,), assignees=(ME,))
RELEASED_ISSUE = issue_record()
TARGET_START = (
    issue_read(project=TARGET_PATH),
    Answer(method=METHOD_GET, url=USER_URL, body=ME),
    label_absent(project=TARGET_PATH),
    label_create(project=TARGET_PATH),
    Answer(
        method=METHOD_POST,
        url=f"{issue_url(project=TARGET_PATH)}/notes",
        body={FIELD_ID: NOTE_ID, FIELD_BODY: "Claimed."},
        status=CREATED,
    ),
    Answer(method=METHOD_PUT, url=issue_url(project=TARGET_PATH), body=CLAIMED_ISSUE),
    Answer(method=METHOD_GET, url=issue_url(project=TARGET_PATH), body=CLAIMED_ISSUE),
    label_read(project=TARGET_PATH, description=CLAIM_DESCRIPTION),
)
TARGET_RELEASE = (
    label_read(project=TARGET_PATH, description=CLAIM_DESCRIPTION),
    label_retire(project=TARGET_PATH),
    Answer(method=METHOD_GET, url=issue_url(project=TARGET_PATH), body=CLAIMED_ISSUE),
    Answer(method=METHOD_GET, url=USER_URL, body=ME),
    Answer(method=METHOD_PUT, url=issue_url(project=TARGET_PATH), body=RELEASED_ISSUE),
)
TARGET_CLAIM_CHECK = (issue_read(project=TARGET_PATH), label_absent(project=TARGET_PATH))
OUTSIDE_TEAM_VERBS = (
    pytest.param(START, TARGET_START, EXIT_OK, id="issue-start"),
    pytest.param(RELEASE, TARGET_RELEASE, EXIT_OK, id="issue-release"),
    pytest.param(CLAIM_CHECK, TARGET_CLAIM_CHECK, EXIT_CLAIM_UNCLAIMED, id="issue-claim-check"),
)


@pytest.mark.parametrize(argnames=("argv", "answers", "exit_code"), argvalues=OUTSIDE_TEAM_VERBS)
@pytest.mark.parametrize(argnames="record", argvalues=OUTSIDE_TEAM_RECORDS)
def test_outside_team_mode_the_claim_verbs_address_the_target(
    argv: Tuple[str, ...], answers: Tuple[Answer, ...], exit_code: int, record: Optional[bytes], harness: Harness
) -> None:
    """UB-1 (design C4: a claims place of None runs today's body): with no record, a committed one, or a committed one
    holding ``claims: null``, the start claims on the target, the release releases there and the claim check checks
    there, each sending exactly today's requests to the target."""
    run = harness.run(argv=argv, record=record, project=TARGET_PATH, answers=answers)

    assert run.exit_code == exit_code, outcome_of(run=run)
    assert sent(run=run) == expected(answers=answers), outcome_of(run=run)
