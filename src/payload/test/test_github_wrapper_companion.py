"""Tests of the product GitHub wrapper in companion mode (issue #186 design C3; AC-1.1 to AC-3.2, AC-8.1, UB-3, UB-4).

A clone is in companion mode when its mode record (``framework-install-mode.json`` in its git common directory) holds
``"mode": "no-commit"`` and its root record (``framework-root.json`` beside it, issue #174) names a companion checkout
(``install_mode.bound_companion``, design C1). There every tracker verb of § The verb routing table runs its committed
body on the companion, the repository the checkout's ``origin`` names, after one ``repos/get`` of the companion and then
one of the target, which tell the two apart (C3 step 6); every pull-request verb runs on the target as issue #172 leaves
it, its refused verbs refused and ``create-pr`` judged by the disclosure answer (C3 step 1, UB-4). A tracker-write
``call`` naming another repository, a companion that cannot be named, one that is the target, one that cannot be
compared with it and, under the test marker, one that is no ``sff-test-*`` repository are refused with exit 2 and one
log record (C3 steps 3 to 6, § Error handling).

Every test runs the entry script's ``main(argv=...)`` in-process, as ``test_github_wrapper_team_claims.py`` does, in a
``git init`` target clone whose ``.git`` holds the two records and whose ``.git/config`` names the target's ``origin``;
the companion is a ``git init`` checkout holding the fixture credential, which the wrapper reads under the framework
root the root record names (``_bind_framework_root``), and a ``.git/config`` naming the companion's ``origin``. The fake
GitHub host of ``github_wrapper_fixtures.py`` records every request. In the tracker world the companion is ``o/r``, so
the golden cases' routes serve it, and the target is ``upstream/project``; in the pull-request world the target is
``o/r`` and the companion ``helper/notes``. Each world also routes both identity reads and every golden route moved
onto the other repository (``bait``), so a verb sent to the wrong one is judged by the requests it sent, not by an
unrouted request. A row is compared with its control: the same argv in a clone with no record whose ``origin`` is the
repository the row runs on. "Nothing was sent" is an empty request list.

Today's wrapper sends a tracker read to the target and refuses a tracker write with the no-commit line, so every row
but those of ``test_pull_request_verbs_address_the_target`` and
``test_refused_pull_request_verbs_stay_refused_in_companion_mode`` is red on its exit status, its requests or its log
line; those two pass before (design § Acceptance Criteria Mapping).

Two rows hold the other branches of design C3 step 2 (UB-1, UB-2): a working directory git names no clone for takes
the target's route as a committed clone of it does, and a root record naming no usable root when the companion read
meets it (the product's ``install_mode.Clone.at`` behind a stand-in that rewrites the record first, since
``_bind_framework_root`` refuses such a record before the route is decided) refuses the verb with the record's message.

Run: ``python scripts/run_tests.py src/payload/test/test_github_wrapper_companion.py`` (no network).
"""

from __future__ import annotations

import dataclasses
import http.client
import importlib.util
import json
import logging
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Type

import pytest

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "github_wrapper_fixtures.py"
FIXTURES_MODULE = "github_wrapper_fixtures"


def _load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process; ``sys.modules`` holds it for its dataclasses."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

SCRIPTS_DIR = HERE.parent / "scripts"
ENTRY_SCRIPT = SCRIPTS_DIR / "github_wrapper.py"
WRAPPER_MODULE = "github_wrapper_companion_under_test"
STEWARD_DELEGATE = "steward_delegate"
#: The entry script's settings accessor, which reads the root record without starting a process.
FRAMEWORK_SETTINGS = "framework_settings"

# --- The records: the mode record (issue #172 design C2, issue #191 design C1) and the root record (issue #174) -------
GIT_DIR_NAME = ".git"
RECORD_FILENAME = "framework-install-mode.json"
ROOT_RECORD_FILENAME = "framework-root.json"
FIELD_MODE = "mode"
FIELD_DISCLOSURE = "disclosure"
FIELD_CLAIMS = "claims"
FIELD_ROOT = "root"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_REQUIRED = "required"
DISCLOSURE_NOT_REQUIRED = "not-required"
#: What ``install_mode.py get --claims`` prints for a record holding no claims place (``STATE_NO_CLAIMS``).
CLAIMS_NONE = "none"
#: A claims place GitLab names by its numeric id, which the GitHub wrapper refuses in team mode.
CLAIMS_NUMBER = "123"
RECORD_INDENT = 2
RECORD_ENCODING = "utf-8"
LINE_FEED = "\n"

# --- git ----------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_INIT = ("init", "--quiet")
GIT_TIMEOUT_SECONDS = 60
GIT_SUCCESS = 0

# --- The directories a test builds under `tmp_path` ---------------------------------------------------------------
CONTROL_DIR = "control"
TARGET_DIR = "target"
COMPANION_DIR = "companion"
#: The companion of a row whose checkout lies inside another git checkout.
INNER_DIR = "notes"

# --- The test marker (AC-8.1, UB-5) -------------------------------------------------------------------------------
MARKER_OPTION = "sff_test_marker"

# --- The refusals of design § Error handling, each the wrapper's one log record -----------------------------------
NOTHING_SENT = "; nothing was sent"
NOTHING_WRITTEN = "; nothing was written"
#: C3 step 3: the start of the line; its problem is C1's, which for a URL the grammar refuses or a host other than
#: github.com may end in `on github.com` (§ Error handling), so a row judges the line by its start and its end.
COMPANION_UNNAMED_START = "{verb}: the companion {checkout} cannot be named: {problem}"
PROBLEM_NOT_THE_TOP = "it is not the top of a git checkout"
PROBLEM_NO_ORIGIN = "it has no origin"
PROBLEM_NO_REPOSITORY = "its origin names no repository"
COMPANION_MARKER_LINE = (
    "{verb}: the test marker (-X sff_test_marker) is set and the companion {companion} is not an sff-test-* "
    "repository; nothing was sent"
)
COMPANION_DESTINATION_LINE = (
    "{verb}: a tracker write in companion mode goes to the companion {companion} only, and this one names {named}; "
    "nothing was sent"
)
COMPANION_TARGET_LINE = "{verb}: the companion {checkout} ({companion}) is the target; nothing was written"
COMPANION_UNCOMPARED_START = "{verb}: the companion {checkout} ({companion}) could not be compared with the target: "
NAME_NOT_HELD = "it answers as {name}, a name its origin does not hold"
NO_STRING_FULL_NAME = "the read of the companion answered no string full_name"
#: Issue #172 design C3 steps 3 and 4, as `test_github_wrapper_no_commit.py` holds them; `{record}` the mode record.
NO_COMMIT_REFUSAL = (
    "{verb}: this clone is a no-commit install ({record}): a work session writes nothing to the target's tracker and "
    "lands no pull request; nothing was sent"
)
DISCLOSURE_REQUIRED_REFUSAL = (
    "{verb}: this clone records the disclosure answer required ({record}): the operator discloses and opens this pull "
    "request by hand; nothing was sent"
)
DISCLOSURE_UNASKED_REFUSAL = (
    "{verb}: this clone records the disclosure answer unasked ({record}): the operator records it with python "
    "scripts/install_mode.py set --mode no-commit --disclosure <required|not-required>; nothing was sent"
)

# --- The repositories -----------------------------------------------------------------------------------------------
REPOSITORY_PATH_PREFIX = "/repos/"
OWNER_SEPARATOR = "/"
GIT_SUFFIX = ".git"
#: The search qualifier naming the repository searched (`_issue_search.QUALIFIER_REPOSITORY`).
QUALIFIER_REPOSITORY = "repo:"
FIELD_FULL_NAME = "full_name"
COMPANION_ID = 48151
TARGET_ID = 62342
PLACE_ID = 91011


@dataclass(frozen=True)
class Repository:
    """A GitHub repository as a row names it: its owner and its name, spelled as given."""

    owner: str
    name: str

    @property
    def full_name(self) -> str:
        """``<owner>/<name>``."""
        return f"{self.owner}{OWNER_SEPARATOR}{self.name}"

    @property
    def path(self) -> str:
        """The API path of the repository, ``/repos/<owner>/<name>``."""
        return f"{REPOSITORY_PATH_PREFIX}{self.full_name}"

    def origin(self) -> str:
        """The HTTPS ``origin`` URL a clone of it names."""
        return f"{fx.WEB_ORIGIN}/{self.full_name}{GIT_SUFFIX}"


@dataclass(frozen=True)
class World:
    """The target the clone's ``origin`` names and the companion its bound checkout's ``origin`` names."""

    target: Repository
    companion: Repository


#: The repository every golden case of `github_wrapper_fixtures.CASES` runs on.
GOLDEN = Repository(owner=fx.OWNER, name=fx.REPOSITORY)
UPSTREAM = Repository(owner="upstream", name="project")
HELPER = Repository(owner="helper", name="notes")
#: A claims place a team's record names (issue #191).
PLACE = Repository(owner="team", name="claims")
THIRD = Repository(owner="third", name="party")
UPSTREAM_IN_OTHER_CASE = Repository(owner="Upstream", name="Project")
UPSTREAM_SHOUTED = Repository(owner="UPSTREAM", name="Project")
UPSTREAM_FORMER = Repository(owner="upstream", name="project-before-its-rename")
EPHEMERAL_TARGET = Repository(owner="upstream", name="sff-test-target")
#: AC-8.1's companion, no sff-test-* repository (design § Correctness Properties).
REAL = Repository(owner="owner", name="real")
ACME_CAPITALS = Repository(owner="Acme", name="Notes")
ACME_LOWER = Repository(owner="acme", name="notes")
SOMEONE_ELSE = "someone/else"

TRACKER_WORLD = World(target=UPSTREAM, companion=GOLDEN)
PR_WORLD = World(target=GOLDEN, companion=HELPER)

# --- The argv of the rows -----------------------------------------------------------------------------------------
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
OPTION_FIELD = "-F"
ISSUE_NUMBER_PATH = "issue_number=5"
PULL_NUMBER_PATH = "pull_number=77"
PATH_OWNER = "owner={owner}"
PATH_REPO = "repo={name}"
OP_ISSUES_GET = "issues/get"
OP_CREATE_COMMENT = "issues/create-comment"
OP_ADD_LABELS = "issues/add-labels"
OP_PULLS_GET = "pulls/get"
OP_PULLS_UPDATE = "pulls/update"
OP_PIN_ISSUE = "graphql/pinIssue"
COMMENT_BODY = "A note on the companion issue"
COMMENT_FIELD = f"body={COMMENT_BODY}"
ADD_LABELS_FIELD = f"labels={json.dumps(obj=['bug'])}"
TITLE_FIELD = "title=Renamed"
FIELD_ISSUE_ID = "issueId"
ISSUE_NODE_ID = "I_1"
PIN_INPUT = f"input={json.dumps(obj={FIELD_ISSUE_ID: ISSUE_NODE_ID})}"
LABEL_NAME = "sff-no-commit"
LABEL_COLOR = "0e8a16"
SEARCH_WORD = "wrapper"
QUERY_Q = "q"
QUERY_HEAD = "head"
SEARCH_PER_PAGE = 100
FIELD_ITEMS = "items"
FIELD_INCOMPLETE_RESULTS = "incomplete_results"
FIELD_DATA = "data"
FIELD_PIN_ISSUE = "pinIssue"
FIELD_ISSUE = "issue"
GRAPHQL_PATH = "/graphql"
SEARCH_PATH = "/search/issues"
RUNS_PATH = f"{fx.REPOSITORY_PATH}/actions/runs"
COMMENT_ID = 9001
TARGET_ISSUE_NUMBER = 7
TARGET_ISSUE_TITLE = "An issue of the target"


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def _no_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    """The test marker is not set unless a test sets it (AC-8.1's row does), so every origin here is served."""
    monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


@pytest.fixture(autouse=True)
def _every_record(caplog: pytest.LogCaptureFixture) -> None:
    """Every log record of the run is captured, whatever its level."""
    caplog.set_level(level=logging.DEBUG)


@dataclass(frozen=True)
class Harness:
    """The pytest fixtures one run takes: its directory, the patcher, and the output and log captures."""

    tmp_path: Path
    monkeypatch: pytest.MonkeyPatch
    capsys: pytest.CaptureFixture[str]
    caplog: pytest.LogCaptureFixture


@pytest.fixture
def harness(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> Harness:
    """The fixtures of one test, together."""
    return Harness(tmp_path=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


# --- The records ----------------------------------------------------------------------------------------------------


def mode_record(*, disclosure: Optional[str] = None, claims: Optional[str] = None) -> bytes:
    """A no-commit mode record as ``install_mode.record_mode`` writes it: mode, then ``disclosure`` and ``claims``
    where given, indent 2 and a line feed."""
    document: Dict[str, str] = {FIELD_MODE: MODE_NO_COMMIT}
    if disclosure is not None:
        document[FIELD_DISCLOSURE] = disclosure
    if claims is not None:
        document[FIELD_CLAIMS] = claims
    return (json.dumps(obj=document, indent=RECORD_INDENT) + LINE_FEED).encode(encoding=RECORD_ENCODING)


#: A tracker-world record: no-commit, no disclosure answer, no claims place.
COMPANION_RECORD = mode_record()
#: A pull-request-world record: no-commit with the disclosure answer not-required, so `create-pr` is sent.
PR_RECORD = mode_record(disclosure=DISCLOSURE_NOT_REQUIRED)


def record_path(*, root: Path) -> Path:
    """The mode record of the clone at ``root``: ``framework-install-mode.json`` in its ``.git``."""
    return root / GIT_DIR_NAME / RECORD_FILENAME


def root_record(*, checkout: Path) -> bytes:
    """The root record naming ``checkout``, as ``framework_settings.write_root_record`` writes it:
    ``{"root": <its resolved POSIX form>}`` and a line feed."""
    document = json.dumps(obj={FIELD_ROOT: checkout.resolve().as_posix()}) + LINE_FEED
    return document.encode(encoding=RECORD_ENCODING)


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message may name the mode record ``path``: as given and resolved, each in the platform's
    and the ``/`` form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


def posix_texts(*, path: Path) -> Set[str]:
    """The texts by which a companion refusal names the checkout ``path``: POSIX-style (§ Error handling), as given
    and resolved."""
    return {path.as_posix(), path.resolve().as_posix()}


# --- The companion checkout -----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Companion:
    """How a row builds the companion checkout: ``origin``, the URL its ``.git/config`` names (None: no ``origin``);
    ``checkout``, whether it is the top of a ``git init`` checkout, else a plain directory; ``inside``, a plain
    directory inside a ``git init`` checkout. Each holds the fixture credential."""

    origin: Optional[str]
    checkout: bool = True
    inside: bool = False


def companion_of(*, repository: Repository) -> Companion:
    """A ``git init`` companion checkout whose ``origin`` names ``repository``."""
    return Companion(origin=repository.origin())


def git_init(*, root: Path) -> None:
    """``git init --quiet`` in ``root``, created first; a failure is an assertion naming git's output."""
    root.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        args=[GIT_PROGRAM, *GIT_INIT],
        cwd=root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == GIT_SUCCESS, f"git init in {root}: {completed.stdout!r} {completed.stderr!r}"


def build_companion(*, place: Path, companion: Companion) -> Path:
    """Build ``companion`` at ``place`` and return the checkout the root record names: ``place`` itself, or for
    ``inside`` the directory ``INNER_DIR`` of a ``git init`` checkout at ``place``."""
    credential = fx.Project(credential=fx.PROJECT.credential, config=None)
    if companion.inside:
        git_init(root=place)
        checkout = place / INNER_DIR
        checkout.mkdir()
        credential.build(root=checkout)
        return checkout
    if not companion.checkout:
        place.mkdir(parents=True)
        credential.build(root=place)
        return place
    git_init(root=place)
    fx.Project(credential=fx.PROJECT.credential, config=fx.git_config(origin=companion.origin)).build(root=place)
    return place


# --- The host's routes ----------------------------------------------------------------------------------------------


def _static(*, method: str, url: str, reply: Any) -> Any:
    """A static route answering ``method`` on ``url`` with ``reply``."""
    return fx.StaticRouteSpec(method=method, url=url, replies=(reply,))


def repository_body(*, repository_id: Any, full_name: Any) -> Dict[str, Any]:
    """A repository as ``repos/get`` answers it, cut to its ``id`` and ``full_name``."""
    return {fx.FIELD_ID: repository_id, FIELD_FULL_NAME: full_name}


def repository_read(*, repository: Repository, reply: Any) -> Any:
    """``GET`` of ``repository`` (``repos/get``), answered with ``reply``."""
    return _static(method=fx.METHOD_GET, url=repository.path, reply=reply)


def identity_read(*, repository: Repository, repository_id: int, answered: Optional[str] = None) -> Any:
    """``repos/get`` of ``repository`` answering ``repository_id`` and ``answered``, by default its own name."""
    full_name = repository.full_name if answered is None else answered
    body = repository_body(repository_id=repository_id, full_name=full_name)
    return repository_read(repository=repository, reply=fx.Reply(body=body))


def identity_routes(*, world: World) -> Tuple[Any, Any]:
    """The two identity reads of design C3 step 6: the companion answering ``COMPANION_ID`` and its name, the target
    ``TARGET_ID`` and its name."""
    return (
        identity_read(repository=world.companion, repository_id=COMPANION_ID),
        identity_read(repository=world.target, repository_id=TARGET_ID),
    )


def _moved_url(*, url: str, source: Repository, onto: Repository) -> str:
    """``url`` with its repository ``source`` replaced by ``onto``, for a path on the API host or an absolute URL on
    it; any other ``url`` as given."""
    for prefix in (source.path, f"{fx.API_ORIGIN}{source.path}"):
        if url == prefix or url.startswith((f"{prefix}/", f"{prefix}?")):
            return f"{prefix[: len(prefix) - len(source.path)]}{onto.path}{url[len(prefix) :]}"
    return url


def _moved_value(*, value: Any, source: Repository, onto: Repository) -> Any:
    """A query value with its ``repo:<source>`` qualifier naming ``onto``; a list or tuple value item by item."""
    if isinstance(value, str):
        # positional: str.replace takes its arguments positional-only
        return value.replace(f"{QUALIFIER_REPOSITORY}{source.full_name}", f"{QUALIFIER_REPOSITORY}{onto.full_name}")
    if isinstance(value, (list, tuple)):
        return type(value)(_moved_value(value=item, source=source, onto=onto) for item in value)
    return value


def moved_route(*, route: Any, source: Repository, onto: Repository) -> Any:
    """``route`` answering on ``onto`` what it answers on ``source``; ``route`` itself where it names no repository."""
    url = _moved_url(url=route.url, source=source, onto=onto)
    query = {name: _moved_value(value=value, source=source, onto=onto) for name, value in route.query.items()}
    if url == route.url and query == dict(route.query):
        return route
    return dataclasses.replace(route, url=url, query=query)  # positional: replace takes the instance positional-only


def moved(*, routes: Sequence[Any], source: Repository, onto: Repository) -> Tuple[Any, ...]:
    """Every route of ``routes`` moved from ``source`` onto ``onto``."""
    return tuple(moved_route(route=route, source=source, onto=onto) for route in routes)


def bait(*, routes: Sequence[Any], source: Repository, onto: Repository) -> Tuple[Any, ...]:
    """The routes of ``routes`` that name ``source``, moved onto ``onto``: what a verb sent to the wrong repository
    reaches, so that it is judged by its requests."""
    moved_routes = moved(routes=routes, source=source, onto=onto)
    return tuple(after for before, after in zip(routes, moved_routes) if after is not before)


def tracker_routes(
    *,
    routes: Sequence[Any],
    companion: Repository = GOLDEN,
    target: Repository = UPSTREAM,
    identity: Optional[Sequence[Any]] = None,
) -> Tuple[Any, ...]:
    """A tracker-world host: ``identity`` first (by default both identity reads), then ``routes``, written for
    ``o/r``, moved onto ``companion``, and the bait of ``routes`` on ``target``, which today's wrapper reads."""
    reads = identity_routes(world=World(target=target, companion=companion)) if identity is None else tuple(identity)
    return (
        *reads,
        *moved(routes=routes, source=GOLDEN, onto=companion),
        *bait(routes=routes, source=GOLDEN, onto=target),
    )


def pr_routes(*, routes: Sequence[Any]) -> Tuple[Any, ...]:
    """A pull-request-world host: ``routes`` on the target ``o/r``, their bait on the companion, and both identity
    reads, which no pull-request verb sends."""
    return (*routes, *bait(routes=routes, source=GOLDEN, onto=HELPER), *identity_routes(world=PR_WORLD))


def label_entry(*, label_id: int, name: str, description: Optional[str]) -> Dict[str, Any]:
    """A repository label as ``issues/list-labels-for-repo`` lists it, cut to a few fields."""
    return {
        fx.FIELD_ID: label_id,
        fx.FIELD_NAME: name,
        fx.FIELD_COLOR: fx.CLAIM_LABEL_COLOR,
        fx.FIELD_DESCRIPTION: description,
    }


class UnansweredReply:
    """A read that gets no answer, routed where a ``github_wrapper_fixtures.Reply`` is, as in
    ``test_github_wrapper_team_claims.py``: the fake host records the request and asks the reply for its ``response``,
    which raises ``kind(text)``."""

    def __init__(self, *, kind: Type[Exception], text: str) -> None:
        self.kind = kind
        self.text = text

    def response(self, *, url: str) -> Any:
        """Raise ``kind(text)`` in place of the answer to ``url``."""
        del url  # no answer arrives, whatever was asked
        raise self.kind(self.text)  # positional: an HTTPException takes its message positionally only


ISSUE_5_READ = _static(
    method=fx.METHOD_GET, url=fx.ISSUE_5_PATH, reply=fx.Reply(body=fx.claim_entry(labels=(fx.LABEL_ENHANCEMENT,)))
)
COMMENTS_PATH = "{repository}/issues/5/comments"
COMMENT_CREATED = fx.Reply(
    status=fx.CREATED, body=fx.comment_entry(comment_id=COMMENT_ID, issue_number=fx.CLAIM_NUMBER, body=COMMENT_BODY)
)


def comment_create(*, repository: Repository) -> Any:
    """``POST`` of a comment on issue 5 of ``repository`` (``issues/create-comment``), answered as created."""
    return _static(method=fx.METHOD_POST, url=COMMENTS_PATH.format(repository=repository.path), reply=COMMENT_CREATED)


def add_labels(*, repository: Repository) -> Any:
    """``POST`` of labels on issue 5 of ``repository`` (``issues/add-labels``), answered with the issue's labels."""
    return _static(
        method=fx.METHOD_POST,
        url=f"{repository.path}/issues/5/labels",
        reply=fx.Reply(body=fx.label_list(names=("bug",))),
    )


TARGET_ISSUE_READ = _static(
    method=fx.METHOD_GET,
    url=f"{UPSTREAM.path}/issues/{TARGET_ISSUE_NUMBER}",
    reply=fx.Reply(body=fx.issue_entry(number=TARGET_ISSUE_NUMBER, title=TARGET_ISSUE_TITLE)),
)
COMPANION_LABELS = (
    label_entry(label_id=801, name="sff-claim-9", description=fx.OTHER_CLAIMER_DESCRIPTION),
    label_entry(label_id=802, name=fx.LABEL_ENHANCEMENT, description=None),
    label_entry(label_id=803, name=fx.CLAIM_LABEL_NAME, description=fx.CLAIM_DESCRIPTION),
)
LABELS_ROUTE = fx.ListRouteSpec(url=fx.LABELS_PATH, items=COMPANION_LABELS)
LABEL_CREATE_ROUTE = _static(
    method=fx.METHOD_POST,
    url=fx.LABELS_PATH,
    reply=fx.Reply(status=fx.CREATED, body={fx.FIELD_NAME: LABEL_NAME, fx.FIELD_COLOR: LABEL_COLOR}),
)
ISSUE_LIST_ROUTE = fx.ListRouteSpec(url=fx.ISSUES_PATH, items=fx.LISTED_ENTRIES, query={fx.QUERY_STATE: fx.STATE_OPEN})
#: One empty page of the item search (`_issue_search`: `q` is `<QUERY> repo:<owner>/<repo> is:issue`, `per_page`
#: the largest page), which the verb answers with exit 10, no hit.
SEARCH_ROUTE = fx.StaticRouteSpec(
    method=fx.METHOD_GET,
    url=SEARCH_PATH,
    replies=(fx.Reply(body={fx.FIELD_TOTAL_COUNT: 0, FIELD_INCOMPLETE_RESULTS: False, FIELD_ITEMS: []}),),
    query={
        QUERY_Q: f"{SEARCH_WORD} {QUALIFIER_REPOSITORY}{GOLDEN.full_name} is:issue",
        fx.QUERY_PER_PAGE: SEARCH_PER_PAGE,
    },
)
PULL_77_READ = _static(method=fx.METHOD_GET, url=fx.PULL_77_PATH, reply=fx.Reply(body=fx.PULL_77))
HELPER_PULL_77_READ = _static(method=fx.METHOD_GET, url=f"{HELPER.path}/pulls/77", reply=fx.Reply(body=fx.PULL_77))
PULL_77_UPDATE = _static(method=fx.METHOD_PATCH, url=fx.PULL_77_PATH, reply=fx.Reply(body=fx.PULL_77))
PIN_ROUTE = _static(
    method=fx.METHOD_POST,
    url=GRAPHQL_PATH,
    reply=fx.Reply(body={FIELD_DATA: {FIELD_PIN_ISSUE: {FIELD_ISSUE: {fx.FIELD_ID: ISSUE_NODE_ID}}}}),
)
PULLS_LIST_ROUTE = fx.ListRouteSpec(
    url=fx.PULLS_PATH, items=(), query={QUERY_HEAD: f"{fx.OWNER}:{fx.FEATURE_BRANCH}", fx.QUERY_STATE: fx.STATE_OPEN}
)
RUNS_LIST_ROUTE = fx.ListRouteSpec(url=RUNS_PATH, items=(), item_key=fx.FIELD_WORKFLOW_RUNS)
#: The claims place `team/claims` as issue #191's team verbs read and write it: its identity, its claim label (absent,
#: then this claimer's), its label create and retire, and its labels. A companion-mode claim verb sends none of them.
PLACE_LABELS_PATH = f"{PLACE.path}/labels"
PLACE_CLAIM_LABEL_PATH = f"{PLACE_LABELS_PATH}/{fx.CLAIM_LABEL_NAME}"
PLACE_BAIT = (
    identity_read(repository=PLACE, repository_id=PLACE_ID),
    fx.claim_label_reads(
        replies=(fx.NOT_FOUND, fx.label_held(description=fx.CLAIM_DESCRIPTION)), url=PLACE_CLAIM_LABEL_PATH
    ),
    _static(
        method=fx.METHOD_POST,
        url=PLACE_LABELS_PATH,
        reply=fx.Reply(status=fx.CREATED, body=fx.claim_label_entry(description=fx.CLAIM_DESCRIPTION)),
    ),
    _static(method=fx.METHOD_DELETE, url=PLACE_CLAIM_LABEL_PATH, reply=fx.Reply(status=fx.NO_CONTENT)),
    fx.ListRouteSpec(url=PLACE_LABELS_PATH, items=()),
)


# --- The rows -------------------------------------------------------------------------------------------------------


def golden_case(*, name: str) -> Any:
    """The row of ``CASES`` named ``name``, which runs in the default project; a name no row holds fails the test
    rather than its collection."""
    cases = {case.name: case for case in fx.CASES}
    assert name in cases, f"github_wrapper_fixtures.CASES holds no case {name!r}"
    case = cases[name]
    assert case.project.credential == fx.PROJECT.credential, f"{name} runs with another credential"
    assert case.project.config == fx.PROJECT.config, f"{name} runs with another .git/config"
    return case


@dataclass(frozen=True)
class Row:
    """One argv of a row: ``verb``, the subcommand words a refusal names; ``argv``, its ``routes`` (written for
    ``o/r``) and the ``files`` of its working directory, or ``golden``, the name of the ``CASES`` row that holds all
    three."""

    verb: str
    argv: Tuple[str, ...] = ()
    routes: Tuple[Any, ...] = ()
    files: Tuple[Tuple[str, str], ...] = ()
    golden: Optional[str] = None

    def resolved(self) -> Row:
        """This row, its argv, routes and files read from its golden case where it names one."""
        if self.golden is None:
            return self
        case = golden_case(name=self.golden)
        return Row(verb=self.verb, argv=tuple(case.argv), routes=tuple(case.routes), files=tuple(case.project.files))


def path_values(*, repository: Repository) -> Tuple[str, ...]:
    """The ``call`` options naming ``repository``: ``--path owner=<owner> --path repo=<name>``."""
    return (
        OPTION_PATH,
        PATH_OWNER.format(owner=repository.owner),
        OPTION_PATH,
        PATH_REPO.format(name=repository.name),
    )


GET_ISSUE = Row(verb="get-issue", golden="get-issue/exit-0/https-origin")
COMMENT_ISSUE = Row(verb="comment-issue", golden="comment-issue/exit-0/body")
START_GOLDEN = "start-issue/exit-0/open-and-unclaimed"
START_ISSUE = Row(verb="start-issue", golden=START_GOLDEN)
CLAIM_CHECK = Row(verb="claim-check", golden="claim-check/exit-3/open-and-unclaimed")
RELEASE_ISSUE = Row(verb="release-issue", golden="release-issue/exit-0/label-and-your-assignment-dropped")
LIST_CLAIMS = Row(verb="list-claims", argv=("list-claims",), routes=(LABELS_ROUTE,))
CALL_ISSUE_READ = Row(verb="call", argv=("call", OP_ISSUES_GET, OPTION_PATH, ISSUE_NUMBER_PATH), routes=(ISSUE_5_READ,))

#: The tracker verbs of § The verb routing table (GitHub), each spelling, each an argv a committed clone sends.
TRACKER_ROWS = (
    pytest.param(START_ISSUE, id="start-issue"),
    pytest.param(Row(verb="issue start", golden="issue/start/exit-0/open-and-unclaimed"), id="issue-start"),
    pytest.param(RELEASE_ISSUE, id="release-issue"),
    pytest.param(
        Row(verb="issue release", golden="issue/release/exit-0/label-and-your-assignment-dropped"),
        id="issue-release",
    ),
    pytest.param(CLAIM_CHECK, id="claim-check"),
    pytest.param(
        Row(verb="issue claim-check", golden="issue/claim-check/exit-3/open-and-unclaimed"), id="issue-claim-check"
    ),
    pytest.param(LIST_CLAIMS, id="list-claims"),
    pytest.param(Row(verb="issue claims", argv=("issue", "claims"), routes=(LABELS_ROUTE,)), id="issue-claims"),
    pytest.param(Row(verb="label-add", golden="label-add/exit-0/added-beside-the-others"), id="label-add"),
    pytest.param(
        Row(verb="issue label-add", golden="issue/label-add/exit-0/added-beside-the-others"), id="issue-label-add"
    ),
    pytest.param(Row(verb="label-remove", golden="label-remove/exit-0/name-with-a-slash"), id="label-remove"),
    pytest.param(
        Row(verb="issue label-remove", golden="issue/label-remove/exit-0/name-with-a-slash"), id="issue-label-remove"
    ),
    pytest.param(Row(verb="assign", golden="assign/exit-0/me"), id="assign"),
    pytest.param(Row(verb="issue assign", golden="issue/assign/exit-0/me"), id="issue-assign"),
    pytest.param(
        Row(verb="list-issues", golden="list-issues/exit-0/open-issues-without-pull-requests"), id="list-issues"
    ),
    pytest.param(GET_ISSUE, id="get-issue"),
    pytest.param(
        Row(verb="get-issue-comments", golden="get-issue-comments/exit-0/every-page"), id="get-issue-comments"
    ),
    pytest.param(Row(verb="issue list", argv=("issue", "list"), routes=(ISSUE_LIST_ROUTE,)), id="issue-list"),
    pytest.param(
        Row(verb="issue search", argv=("issue", "search", SEARCH_WORD, "--kind", "issue"), routes=(SEARCH_ROUTE,)),
        id="issue-search",
    ),
    pytest.param(COMMENT_ISSUE, id="comment-issue"),
    pytest.param(Row(verb="comment-issue", golden="comment-issue/exit-0/body-file"), id="comment-issue-body-file"),
    pytest.param(Row(verb="create-issue", golden="create-issue/exit-0/title-body-labels"), id="create-issue"),
    pytest.param(Row(verb="update-issue", golden="update-issue/exit-0/close"), id="update-issue"),
    pytest.param(Row(verb="reopen-issue", golden="reopen-issue/exit-0/reopened-and-verified"), id="reopen-issue"),
    pytest.param(Row(verb="checklist", golden="checklist/exit-0/count"), id="checklist-count"),
    pytest.param(Row(verb="checklist", golden="checklist/exit-0/tick-verified"), id="checklist-tick"),
    pytest.param(Row(verb="checklist", golden="checklist/exit-0/untick-file"), id="checklist-untick-file"),
    pytest.param(
        Row(
            verb="label create",
            argv=("label", "create", "--name", LABEL_NAME, "--color", LABEL_COLOR),
            routes=(LABEL_CREATE_ROUTE,),
        ),
        id="label-create",
    ),
)

#: The tracker verbs each refusal row runs: a read, a write, the claim verbs that write and read, the list verb and a
#: `call` of a tracker read record.
REFUSAL_VERBS = (
    pytest.param(GET_ISSUE, id="get-issue"),
    pytest.param(COMMENT_ISSUE, id="comment-issue"),
    pytest.param(START_ISSUE, id="start-issue"),
    pytest.param(CLAIM_CHECK, id="claim-check"),
    pytest.param(LIST_CLAIMS, id="list-claims"),
    pytest.param(CALL_ISSUE_READ, id="call-issues-get"),
)


# --- One run of the entry script ------------------------------------------------------------------------------------


@dataclass
class StewardRecorder:
    """Stands in for the entry script's ``steward_delegate``, as in ``test_github_wrapper_no_commit.py``: records each
    delivery verb and its arguments, never the token, and answers 0."""

    calls: List[Tuple[str, List[str], str]] = field(default_factory=list)

    def __call__(self, *, verb: str, args: List[str], token: str, host: str) -> int:
        del token  # the delegate's token is the fixture credential; nothing here judges it
        self.calls.append((verb, list(args), host))
        return int(fx.EXIT_OK)


@dataclass(frozen=True)
class Run:
    """One in-process run of the entry script: the clone it ran in and the companion checkout its root record names
    (None for a control), its exit code, what it wrote, the requests the fake host received, the steward starts and
    the log records."""

    root: Path
    checkout: Optional[Path]
    exit_code: int
    stdout: str
    stderr: str
    requests: Tuple[Any, ...]
    steward_calls: Tuple[Tuple[str, List[str], str], ...]
    records: Tuple[logging.LogRecord, ...]

    @property
    def messages(self) -> List[str]:
        """The run's log messages."""
        return [record.getMessage() for record in self.records]


def run_main(*, wrapper: ModuleType, argv: Sequence[str]) -> int:
    """The exit code of ``wrapper.main(argv=argv)``: its return value, or the code of the ``SystemExit`` it raises."""
    main = getattr(wrapper, "main", None)
    assert callable(main), f"{ENTRY_SCRIPT} defines no main"
    try:
        result = main(argv=list(argv))
    except SystemExit as exc:
        return int(fx.exit_code_of(exc=exc))
    assert isinstance(result, int), f"main(argv={list(argv)}) returned {result!r}, not an exit code"
    return result


def assert_the_root_record_names(*, wrapper: ModuleType, root: Path, checkout: Path) -> None:
    """The world holds: the root record of the clone at ``root`` names ``checkout`` as its framework root
    (``framework_settings.framework_roots``, which reads files only), so the run reads its credential there."""
    roots = getattr(wrapper, FRAMEWORK_SETTINGS).framework_roots(start=root, default=root)
    assert roots.record is not None, f"the root record of {root} is not read"
    assert roots.framework.resolve() == checkout.resolve(), f"the root record of {root} names {roots.framework}"


def _run_entry(*, harness: Harness, argv: Sequence[str], root: Path, host: Any, checkout: Optional[Path] = None) -> Run:
    """Run ``argv`` through a freshly loaded entry script's ``main`` in ``root``, the working directory, against
    ``host``; ``steward_delegate`` is a fresh ``StewardRecorder``."""
    wrapper = fx.load_script(path=ENTRY_SCRIPT, name=WRAPPER_MODULE, monkeypatch=harness.monkeypatch)
    if checkout is not None:
        assert_the_root_record_names(wrapper=wrapper, root=root, checkout=checkout)
    recorder = StewardRecorder()
    harness.monkeypatch.setattr(target=wrapper, name=STEWARD_DELEGATE, value=recorder)
    harness.capsys.readouterr()
    harness.caplog.clear()
    exit_code = run_main(wrapper=wrapper, argv=argv)
    captured = harness.capsys.readouterr()
    host.assert_every_request_routed()
    return Run(
        root=root,
        checkout=checkout,
        exit_code=exit_code,
        stdout=captured.out,
        stderr=captured.err,
        requests=tuple(host.requests),
        steward_calls=tuple(recorder.calls),
        records=tuple(harness.caplog.records),
    )


def run_control(*, harness: Harness, row: Row, origin: str, routes: Sequence[Any]) -> Run:
    """``row`` in a ``git init`` clone with no record, holding the fixture credential, the row's files and the
    ``origin`` ``origin``, against a host holding ``routes``."""
    root = harness.tmp_path / CONTROL_DIR
    git_init(root=root)
    project = fx.Project(config=fx.git_config(origin=origin), files=row.files)
    host = fx.enter_project(project=project, root=root, monkeypatch=harness.monkeypatch, routes=routes)
    return _run_entry(harness=harness, argv=row.argv, root=root, host=host)


def run_companion_mode(
    *,
    harness: Harness,
    row: Row,
    routes: Sequence[Any],
    target: Repository = UPSTREAM,
    companion: Optional[Companion] = None,
    record: bytes = COMPANION_RECORD,
    in_a_clone: bool = True,
) -> Run:
    """``row`` in companion mode: a ``git init`` target clone whose ``origin`` names ``target``, holding the row's
    files, no credential, the mode record ``record`` and a root record naming the checkout ``companion`` is built as
    (by default ``o/r``'s), against a host holding ``routes``. ``in_a_clone`` false: the same files in a directory
    with no ``git init``, whose ``.git`` holds no repository."""
    root = harness.tmp_path / TARGET_DIR
    if in_a_clone:
        git_init(root=root)
    shape = companion_of(repository=GOLDEN) if companion is None else companion
    checkout = build_companion(place=harness.tmp_path / COMPANION_DIR, companion=shape)
    project = fx.Project(credential=None, config=fx.git_config(origin=target.origin()), files=row.files)
    host = fx.enter_project(project=project, root=root, monkeypatch=harness.monkeypatch, routes=routes)
    record_path(root=root).write_bytes(data=record)
    (root / GIT_DIR_NAME / ROOT_RECORD_FILENAME).write_bytes(data=root_record(checkout=checkout))
    return _run_entry(harness=harness, argv=row.argv, root=root, host=host, checkout=checkout)


# --- What a row asserts ---------------------------------------------------------------------------------------------


def outcome_of(*, run: Run) -> str:
    """``run`` described for an assertion message: its exit code, output, requests, steward starts and log."""
    sent = [f"{request.method} {request.url}" for request in run.requests]
    return (
        f"exit {run.exit_code}; stdout {run.stdout!r}; requests {sent}; steward {list(run.steward_calls)}; "
        f"log {run.messages}"
    )


def compared(*, run: Run, control: Run) -> str:
    """``run`` and its control described for an assertion message."""
    return f"{outcome_of(run=run)}; the control: {outcome_of(run=control)}"


def request_keys(*, requests: Sequence[Any]) -> List[Tuple[str, str, Optional[bytes]]]:
    """The method, URL and body of each of ``requests``, in order."""
    return [(request.method, request.url, request.body) for request in requests]


def sent_paths(*, run: Run) -> List[Tuple[str, str]]:
    """The method and the path of every request the run sent, in order."""
    return [(request.method, request.path) for request in run.requests]


def writes_of(*, run: Run) -> List[Any]:
    """The requests other than ``GET`` the run sent, in the golden comparison's form (``NonGetRequest``)."""
    return [fx.NonGetRequest.of(request=request) for request in run.requests if request.method != fx.METHOD_GET]


def assert_the_control_ran(*, control: Run) -> None:
    """The argv with no record is one the wrapper runs: not refused, and a request sent or the steward started."""
    assert control.exit_code != fx.EXIT_REFUSED, f"the control run was refused: {outcome_of(run=control)}"
    assert control.requests or control.steward_calls, f"the control run sent nothing: {outcome_of(run=control)}"


def assert_after_the_identity_reads(*, run: Run, world: World) -> None:
    """The run's first two requests are design C3 step 6's reads: ``repos/get`` of the companion, then of the
    target."""
    expected = [(fx.METHOD_GET, world.companion.path), (fx.METHOD_GET, world.target.path)]
    assert sent_paths(run=run)[:2] == expected, (
        f"the run does not start with the identity reads {expected}: {outcome_of(run=run)}"
    )


def assert_run_on_the_companion(*, run: Run, control: Run, world: World) -> None:
    """AC-1.1: ``run`` exits as ``control``, its committed run on the companion, did, sends the identity reads and then
    exactly the control's requests, and prints what the control printed."""
    assert run.exit_code == control.exit_code, f"not the control's exit code: {compared(run=run, control=control)}"
    assert_after_the_identity_reads(run=run, world=world)
    assert request_keys(requests=run.requests[2:]) == request_keys(requests=control.requests), (
        f"after the identity reads the run sent not the control's requests: {compared(run=run, control=control)}"
    )
    assert run.stdout == control.stdout, f"not the control's output: {compared(run=run, control=control)}"


def assert_refused(*, run: Run) -> None:
    """A refusal: exit 2, no write sent, no steward started, nothing printed."""
    assert run.exit_code == fx.EXIT_REFUSED, f"not refused with exit 2: {outcome_of(run=run)}"
    assert writes_of(run=run) == [], f"a refusal sent a write: {outcome_of(run=run)}"
    assert run.steward_calls == (), f"a refusal started the steward: {outcome_of(run=run)}"
    assert run.stdout == "", f"a refusal printed: {outcome_of(run=run)}"


def assert_read_only(*, run: Run, paths: Sequence[str]) -> None:
    """The run sent a ``GET`` of each of ``paths``, in order, and nothing else."""
    expected = [(fx.METHOD_GET, path) for path in paths]
    assert sent_paths(run=run) == expected, f"the refusal sent not {expected}: {outcome_of(run=run)}"


def assert_sent_nothing(*, run: Run) -> None:
    """A refusal before any request: ``assert_refused``, and no request at all."""
    assert_refused(run=run)
    assert run.requests == (), f"a refusal sent requests: {outcome_of(run=run)}"


def assert_one_line(*, run: Run, expected: Set[str]) -> None:
    """Exactly one of the run's log messages is one of ``expected``."""
    matching = [message for message in run.messages if message in expected]
    assert len(matching) == 1, f"no single log record is {sorted(expected)[0]!r}: {outcome_of(run=run)}"


def assert_one_framed_line(*, run: Run, starts: Set[str], end: str) -> None:
    """Exactly one of the run's log messages starts with one of ``starts`` and ends with ``end``."""
    matching = [
        message for message in run.messages if message.endswith(end) and any(message.startswith(s) for s in starts)
    ]
    assert len(matching) == 1, f"no single log record is {sorted(starts)[0]!r}...{end!r}: {outcome_of(run=run)}"


def checkout_of(*, run: Run) -> Path:
    """The companion checkout of a companion-mode run."""
    assert run.checkout is not None, "a control run has no companion checkout"
    return run.checkout


def no_commit_refusals(*, template: str, verb: str, run: Run) -> Set[str]:
    """``template`` for ``verb`` with each text by which it may name the mode record of the run's clone."""
    return {template.format(verb=verb, record=text) for text in path_texts(path=record_path(root=run.root))}


# --- AC-1.1 ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="row", argvalues=TRACKER_ROWS)
def test_every_tracker_verb_runs_on_the_companion(row: Row, harness: Harness) -> None:
    """AC-1.1 (design C3 steps 2 to 7): in companion mode each tracker verb of § The verb routing table, in each
    spelling, exits and prints as its run in a committed clone of the companion ``o/r`` does, and sends, after the
    identity reads of the companion and of the target, exactly that run's requests: every one on the companion, the
    given issue number the companion issue's, and a tracker write not refused."""
    resolved = row.resolved()
    routes = tracker_routes(routes=resolved.routes)
    control = run_control(harness=harness, row=resolved, origin=GOLDEN.origin(), routes=routes)
    assert_the_control_ran(control=control)

    run = run_companion_mode(harness=harness, row=resolved, routes=routes)

    assert_run_on_the_companion(run=run, control=control, world=TRACKER_WORLD)


#: Each row: the companion as its `origin` spells it, and the `full_name` its `repos/get` answers.
CASE_SPELLINGS = (
    pytest.param(ACME_CAPITALS, ACME_LOWER.full_name, id="capitals-answered-in-lower-case"),
    pytest.param(ACME_LOWER, ACME_CAPITALS.full_name, id="lower-case-answered-with-capitals"),
)


@pytest.mark.parametrize(
    argnames="row", argvalues=(pytest.param(GET_ISSUE, id="get-issue"), pytest.param(COMMENT_ISSUE, id="comment-issue"))
)
@pytest.mark.parametrize(argnames=("companion", "answered"), argvalues=CASE_SPELLINGS)
def test_a_companion_named_in_other_case_runs_the_verb(
    companion: Repository, answered: str, row: Row, harness: Harness
) -> None:
    """AC-1.1 (design C3 step 6 compares the names case folded): a companion whose ``origin`` spells its owner and
    repository in another case than its identity read answers them, each way round, runs a tracker read and a tracker
    write as a committed clone of that ``origin`` does, after the two identity reads."""
    resolved = row.resolved()
    identity = (
        identity_read(repository=companion, repository_id=COMPANION_ID, answered=answered),
        identity_read(repository=UPSTREAM, repository_id=TARGET_ID),
    )
    routes = tracker_routes(routes=resolved.routes, companion=companion, identity=identity)
    control = run_control(harness=harness, row=resolved, origin=companion.origin(), routes=routes)
    assert_the_control_ran(control=control)

    run = run_companion_mode(harness=harness, row=resolved, routes=routes, companion=companion_of(repository=companion))

    assert_run_on_the_companion(run=run, control=control, world=World(target=UPSTREAM, companion=companion))


# --- AC-1.2 ---------------------------------------------------------------------------------------------------------

#: The record's claims member: a claims place, a numeric one, the word `get --claims` prints for none, and absent.
CLAIMS_RECORDS = (
    pytest.param(mode_record(claims=PLACE.full_name), id="a-claims-place"),
    pytest.param(mode_record(claims=CLAIMS_NUMBER), id="a-numeric-claims-place"),
    pytest.param(mode_record(claims=CLAIMS_NONE), id="none"),
    pytest.param(COMPANION_RECORD, id="absent"),
)
CLAIM_VERBS = (
    pytest.param(START_ISSUE, id="start-issue"),
    pytest.param(CLAIM_CHECK, id="claim-check"),
    pytest.param(RELEASE_ISSUE, id="release-issue"),
    pytest.param(LIST_CLAIMS, id="list-claims"),
)


@pytest.mark.parametrize(argnames="row", argvalues=CLAIM_VERBS)
@pytest.mark.parametrize(argnames="record", argvalues=CLAIMS_RECORDS)
def test_the_claim_verbs_run_on_the_companion_whatever_claims_place(record: bytes, row: Row, harness: Harness) -> None:
    """AC-1.2 (§ Deviations flagged: the committed bodies, whatever claims place is recorded): with the record's claims
    a place, a numeric place, ``none`` or absent, the start, the claim check, the release and the list verb run on the
    companion as a committed clone of it runs them and send no request to the claims place ``team/claims``; the start
    writes the claim label, the claim record, the in-progress label and the assignee there."""
    resolved = row.resolved()
    routes = (*tracker_routes(routes=resolved.routes), *PLACE_BAIT)
    control = run_control(harness=harness, row=resolved, origin=GOLDEN.origin(), routes=routes)
    assert_the_control_ran(control=control)

    run = run_companion_mode(harness=harness, row=resolved, routes=routes, record=record)

    assert_run_on_the_companion(run=run, control=control, world=TRACKER_WORLD)
    to_the_place = [path for _, path in sent_paths(run=run) if path == PLACE.path or path.startswith(f"{PLACE.path}/")]
    assert to_the_place == [], f"a claim verb sent to the claims place: {outcome_of(run=run)}"
    if row.golden == START_GOLDEN:
        golden_writes = list(golden_case(name=START_GOLDEN).writes)
        assert writes_of(run=run) == golden_writes, f"the start wrote not {golden_writes}: {outcome_of(run=run)}"


# --- AC-1.3 ---------------------------------------------------------------------------------------------------------

TRACKER_CALLS = (
    pytest.param(CALL_ISSUE_READ, id="a-read-naming-no-repository"),
    pytest.param(
        Row(
            verb="call",
            argv=("call", OP_CREATE_COMMENT, OPTION_PATH, ISSUE_NUMBER_PATH, OPTION_RAW_FIELD, COMMENT_FIELD),
            routes=(comment_create(repository=GOLDEN),),
        ),
        id="a-write-naming-no-repository",
    ),
    pytest.param(
        Row(
            verb="call",
            argv=(
                "call",
                OP_CREATE_COMMENT,
                *path_values(repository=GOLDEN),
                OPTION_PATH,
                ISSUE_NUMBER_PATH,
                OPTION_RAW_FIELD,
                COMMENT_FIELD,
            ),
            routes=(comment_create(repository=GOLDEN),),
        ),
        id="a-write-naming-the-companion",
    ),
    pytest.param(
        Row(
            verb="call",
            argv=(
                "call",
                OP_ISSUES_GET,
                *path_values(repository=UPSTREAM),
                OPTION_PATH,
                f"issue_number={TARGET_ISSUE_NUMBER}",
            ),
            routes=(TARGET_ISSUE_READ,),
        ),
        id="a-read-naming-the-target",
    ),
)


@pytest.mark.parametrize(argnames="row", argvalues=TRACKER_CALLS)
def test_a_tracker_record_call_defaults_to_the_companion_and_a_read_goes_where_named(
    row: Row, harness: Harness
) -> None:
    """AC-1.3 (design C3 step 7): in companion mode a ``call`` of a tracker record naming no repository, a read or a
    write, is sent to the companion, a write naming the companion is sent there, and a read naming the target sends its
    ``GET`` to the target: each after the identity reads, exactly as a committed clone of the companion sends it."""
    routes = tracker_routes(routes=row.routes)
    control = run_control(harness=harness, row=row, origin=GOLDEN.origin(), routes=routes)
    assert_the_control_ran(control=control)

    run = run_companion_mode(harness=harness, row=row, routes=routes)

    assert_run_on_the_companion(run=run, control=control, world=TRACKER_WORLD)


# --- AC-2.1 and UB-4: the pull-request verbs -----------------------------------------------------------------------

#: The pull-request verbs of § The verb routing table (GitHub) that #172 sends in a no-commit install whose disclosure
#: answer is not-required, each an argv a committed clone of `o/r` sends.
PR_ROWS = (
    pytest.param(Row(verb="create-pr", golden="create-pr/exit-0/head-title-body"), id="create-pr"),
    pytest.param(
        Row(verb="create-pr", golden="create-pr/exit-0/title-of-the-head-base-body-file"), id="create-pr-body-file"
    ),
    pytest.param(Row(verb="get-pr", golden="get-pr/exit-0/pull-request"), id="get-pr"),
    pytest.param(Row(verb="get-pr-checks", golden="get-pr-checks/exit-0/check-runs-and-statuses"), id="get-pr-checks"),
    pytest.param(
        Row(verb="delete-remote-branch", golden="delete-remote-branch/exit-0/branch"), id="delete-remote-branch"
    ),
    pytest.param(Row(verb="list-workflows", golden="list-workflows/exit-0/every-workflow"), id="list-workflows"),
    pytest.param(Row(verb="list-runs", golden="list-runs/exit-0/default-limit-of-ten"), id="list-runs"),
    pytest.param(Row(verb="get-run", golden="get-run/exit-0/run"), id="get-run"),
    pytest.param(Row(verb="wait-run", golden="wait-run/exit-0/completed-success"), id="wait-run"),
    pytest.param(Row(verb="get-logs", golden="get-logs/exit-0/archive-from-the-storage-host"), id="get-logs"),
    pytest.param(Row(verb="get-jobs", golden="get-jobs/exit-0/latest-attempt"), id="get-jobs"),
    pytest.param(Row(verb="rerun", golden="rerun/exit-0/whole-run"), id="rerun"),
    pytest.param(Row(verb="cancel", golden="cancel/exit-0/requested"), id="cancel"),
    pytest.param(
        Row(verb="list-prs", argv=("list-prs", "--head", fx.FEATURE_BRANCH), routes=(PULLS_LIST_ROUTE,)), id="list-prs"
    ),
    pytest.param(Row(verb="ci runs", argv=("ci", "runs"), routes=(RUNS_LIST_ROUTE,)), id="ci-runs"),
    pytest.param(
        Row(verb="call", argv=("call", OP_PULLS_GET, OPTION_PATH, PULL_NUMBER_PATH), routes=(PULL_77_READ,)),
        id="call-pulls-get",
    ),
    pytest.param(
        Row(
            verb="call",
            argv=("call", OP_PULLS_GET, *path_values(repository=HELPER), OPTION_PATH, PULL_NUMBER_PATH),
            routes=(HELPER_PULL_77_READ,),
        ),
        id="call-pulls-get-naming-another",
    ),
    pytest.param(Row(verb="queue-status", argv=("queue-status",)), id="queue-status"),
    pytest.param(Row(verb="wait-landed", argv=("wait-landed", "77", "--timeout-seconds", "540")), id="wait-landed"),
    pytest.param(Row(verb="check-handoff", argv=("check-handoff", "5")), id="check-handoff"),
    pytest.param(Row(verb="check-landed", argv=("check-landed", "77", "78")), id="check-landed"),
)


@pytest.mark.parametrize(argnames="row", argvalues=PR_ROWS)
def test_pull_request_verbs_address_the_target(row: Row, harness: Harness) -> None:
    """AC-2.1 (design C3 step 1; passes before): in companion mode every pull-request verb exits, prints, sends and
    starts the steward exactly as in a committed clone of the target ``o/r``: every request names the target, but that
    of a ``call`` whose path values name another repository, and no identity read is sent."""
    resolved = row.resolved()
    routes = pr_routes(routes=resolved.routes)
    control = run_control(harness=harness, row=resolved, origin=GOLDEN.origin(), routes=routes)
    assert control.exit_code == fx.EXIT_OK, f"the control run failed: {outcome_of(run=control)}"
    assert_the_control_ran(control=control)

    run = run_companion_mode(
        harness=harness,
        row=resolved,
        routes=routes,
        target=GOLDEN,
        companion=companion_of(repository=HELPER),
        record=PR_RECORD,
    )

    assert run.exit_code == control.exit_code, f"not the control's exit code: {compared(run=run, control=control)}"
    assert request_keys(requests=run.requests) == request_keys(requests=control.requests), (
        f"not the control's requests: {compared(run=run, control=control)}"
    )
    assert run.steward_calls == control.steward_calls, (
        f"not the control's steward: {compared(run=run, control=control)}"
    )
    assert run.stdout == control.stdout, f"not the control's output: {compared(run=run, control=control)}"


@dataclass(frozen=True)
class RefusedRow:
    """A pull-request verb #172 refuses: the row, the refusal's template and the mode record it is refused under."""

    row: Row
    template: str = NO_COMMIT_REFUSAL
    record: bytes = PR_RECORD


CREATE_PR = Row(verb="create-pr", golden="create-pr/exit-0/head-title-body")
REFUSED_PR_ROWS = (
    pytest.param(RefusedRow(row=Row(verb="approve-pr", golden="approve-pr/exit-0/approve")), id="approve-pr"),
    pytest.param(RefusedRow(row=Row(verb="merge-pr", golden="merge-pr/exit-0/merge-by-default")), id="merge-pr"),
    pytest.param(RefusedRow(row=Row(verb="enqueue-pr", argv=("enqueue-pr", "77"))), id="enqueue-pr"),
    pytest.param(
        RefusedRow(row=Row(verb="dequeue-pr", argv=("dequeue-pr", "77", "--reason", "superseded"))), id="dequeue-pr"
    ),
    pytest.param(
        RefusedRow(
            row=Row(
                verb="call",
                argv=("call", OP_PULLS_UPDATE, OPTION_PATH, PULL_NUMBER_PATH, OPTION_RAW_FIELD, TITLE_FIELD),
                routes=(PULL_77_UPDATE,),
            )
        ),
        id="call-pulls-update",
    ),
    pytest.param(
        RefusedRow(row=Row(verb="call", argv=("call", OP_PIN_ISSUE, OPTION_FIELD, PIN_INPUT), routes=(PIN_ROUTE,))),
        id="call-a-graphql-mutation",
    ),
    pytest.param(
        RefusedRow(
            row=CREATE_PR, template=DISCLOSURE_REQUIRED_REFUSAL, record=mode_record(disclosure=DISCLOSURE_REQUIRED)
        ),
        id="create-pr-required",
    ),
    pytest.param(
        RefusedRow(row=CREATE_PR, template=DISCLOSURE_UNASKED_REFUSAL, record=mode_record()), id="create-pr-unasked"
    ),
)


@pytest.mark.parametrize(argnames="refused", argvalues=REFUSED_PR_ROWS)
def test_refused_pull_request_verbs_stay_refused_in_companion_mode(refused: RefusedRow, harness: Harness) -> None:
    """UB-4 (design C3 step 1; passes before): in companion mode ``approve-pr``, ``merge-pr``, ``enqueue-pr``,
    ``dequeue-pr`` and a write ``call`` of a non-tracker record, REST or a GraphQL mutation, exit 2 with the no-commit
    line naming the mode record; ``create-pr`` is refused for the disclosure answers required and unasked. Nothing is
    sent and no steward starts."""
    resolved = refused.row.resolved()

    run = run_companion_mode(
        harness=harness,
        row=resolved,
        routes=pr_routes(routes=resolved.routes),
        target=GOLDEN,
        companion=companion_of(repository=HELPER),
        record=refused.record,
    )

    assert_sent_nothing(run=run)
    assert_one_line(run=run, expected=no_commit_refusals(template=refused.template, verb=resolved.verb, run=run))


# --- AC-3.1 ---------------------------------------------------------------------------------------------------------

#: Each row: a tracker-write `call` naming a repository other than the companion `o/r`, and the repository it names.
OTHER_WRITES = (
    pytest.param(
        Row(
            verb="call",
            argv=(
                "call",
                OP_CREATE_COMMENT,
                *path_values(repository=UPSTREAM),
                OPTION_PATH,
                ISSUE_NUMBER_PATH,
                OPTION_RAW_FIELD,
                COMMENT_FIELD,
            ),
            routes=(comment_create(repository=UPSTREAM),),
        ),
        UPSTREAM,
        id="the-target",
    ),
    pytest.param(
        Row(
            verb="call",
            argv=(
                "call",
                OP_CREATE_COMMENT,
                *path_values(repository=UPSTREAM_IN_OTHER_CASE),
                OPTION_PATH,
                ISSUE_NUMBER_PATH,
                OPTION_RAW_FIELD,
                COMMENT_FIELD,
            ),
            routes=(comment_create(repository=UPSTREAM_IN_OTHER_CASE),),
        ),
        UPSTREAM_IN_OTHER_CASE,
        id="the-target-in-other-case",
    ),
    pytest.param(
        Row(
            verb="call",
            argv=(
                "call",
                OP_ADD_LABELS,
                *path_values(repository=THIRD),
                OPTION_PATH,
                ISSUE_NUMBER_PATH,
                OPTION_FIELD,
                ADD_LABELS_FIELD,
            ),
            routes=(add_labels(repository=THIRD),),
        ),
        THIRD,
        id="a-third-repository",
    ),
)


@pytest.mark.parametrize(argnames=("row", "named"), argvalues=OTHER_WRITES)
def test_a_tracker_write_call_naming_another_is_refused(row: Row, named: Repository, harness: Harness) -> None:
    """AC-3.1 (design C3 step 5): in companion mode a tracker-write ``call`` whose path values name the target, the
    target in other case, or a third repository exits 2 with the one line naming the verb, the companion and what it
    names, and no request is recorded; a committed clone sends the same argv as a write to what it names."""
    routes = tracker_routes(routes=row.routes)
    control = run_control(harness=harness, row=row, origin=GOLDEN.origin(), routes=routes)
    assert_the_control_ran(control=control)
    assert [path for method, path in sent_paths(run=control) if method != fx.METHOD_GET] == [row.routes[0].url], (
        f"the control run wrote elsewhere than {named.full_name}: {outcome_of(run=control)}"
    )

    run = run_companion_mode(harness=harness, row=row, routes=routes)

    assert_sent_nothing(run=run)
    line = COMPANION_DESTINATION_LINE.format(verb=row.verb, companion=GOLDEN.full_name, named=named.full_name)
    assert_one_line(run=run, expected={line})


# --- AC-3.2 ---------------------------------------------------------------------------------------------------------

#: An `origin` on another host whose authority holds user information, which no message may hold.
OTHER_HOST_ORIGIN = f"https://user:{fx.USERINFO_PASSWORD}@gitlab.com/helper/notes.git"  # pragma: allowlist secret
ONE_PART_ORIGIN = f"{fx.WEB_ORIGIN}/notes.git"
THREE_PARTS_ORIGIN = f"{fx.WEB_ORIGIN}/helper/notes/extra.git"
LOCAL_PATH_ORIGIN = "/srv/git/notes.git"
#: Each row: the companion as built, and the problem its refusal names (design C1, § Error handling).
UNNAMED_COMPANIONS = (
    pytest.param(Companion(origin=HELPER.origin(), checkout=False), PROBLEM_NOT_THE_TOP, id="not-a-checkout"),
    pytest.param(Companion(origin=HELPER.origin(), inside=True), PROBLEM_NOT_THE_TOP, id="inside-a-checkout"),
    pytest.param(Companion(origin=None), PROBLEM_NO_ORIGIN, id="no-origin"),
    pytest.param(Companion(origin=OTHER_HOST_ORIGIN), PROBLEM_NO_REPOSITORY, id="another-host"),
    pytest.param(Companion(origin=ONE_PART_ORIGIN), PROBLEM_NO_REPOSITORY, id="one-part"),
    pytest.param(Companion(origin=THREE_PARTS_ORIGIN), PROBLEM_NO_REPOSITORY, id="three-parts"),
    pytest.param(Companion(origin=LOCAL_PATH_ORIGIN), PROBLEM_NO_REPOSITORY, id="a-local-path"),
)


@pytest.mark.parametrize(argnames="row", argvalues=REFUSAL_VERBS)
@pytest.mark.parametrize(argnames=("companion", "problem"), argvalues=UNNAMED_COMPANIONS)
def test_an_unnamed_companion_refuses_every_tracker_verb(
    companion: Companion, problem: str, row: Row, harness: Harness
) -> None:
    """AC-3.2 (design C3 step 3): a companion checkout that is no checkout, lies inside another, has no ``origin``, or
    whose ``origin`` is on another host, of one or three parts, or a local path, makes every tracker verb exit 2 with
    no request and one line naming the verb, the checkout and the problem; no record holds the ``origin`` or its user
    information."""
    resolved = row.resolved()

    run = run_companion_mode(
        harness=harness, row=resolved, routes=tracker_routes(routes=resolved.routes), companion=companion
    )

    assert_sent_nothing(run=run)
    starts = {
        COMPANION_UNNAMED_START.format(verb=resolved.verb, checkout=text, problem=problem)
        for text in posix_texts(path=checkout_of(run=run))
    }
    assert_one_framed_line(run=run, starts=starts, end=NOTHING_SENT)
    withheld = [fx.USERINFO_PASSWORD, *([] if companion.origin is None else [companion.origin])]
    leaking = [message for message in run.messages if any(text in message for text in withheld)]
    assert leaking == [], f"a log record holds the origin: {leaking}"
    assert not any(text in run.stderr for text in withheld), "standard error holds the origin"


#: Each row: the companion's `origin`, and the requests its refusal sends: none for the target and the target in
#: other case, the two identity reads for a former name of the target, whose `repos/get` answers the target's `id`.
TARGET_COMPANIONS = (
    pytest.param(UPSTREAM, (), id="the-target"),
    pytest.param(UPSTREAM_SHOUTED, (), id="the-target-in-other-case"),
    pytest.param(UPSTREAM_FORMER, (UPSTREAM_FORMER.path, UPSTREAM.path), id="a-former-name-of-the-target"),
)
TARGET_IDENTITIES = (
    identity_read(repository=UPSTREAM_FORMER, repository_id=TARGET_ID, answered=UPSTREAM.full_name),
    identity_read(repository=UPSTREAM_SHOUTED, repository_id=TARGET_ID, answered=UPSTREAM.full_name),
    identity_read(repository=UPSTREAM, repository_id=TARGET_ID),
)


@pytest.mark.parametrize(argnames="row", argvalues=REFUSAL_VERBS)
@pytest.mark.parametrize(argnames=("companion", "reads"), argvalues=TARGET_COMPANIONS)
def test_a_companion_that_is_the_target_refuses_every_tracker_verb(
    companion: Repository, reads: Tuple[str, ...], row: Row, harness: Harness
) -> None:
    """AC-3.2 (design C3 step 6): a companion whose ``origin`` names the target, or the target in other case, makes
    every tracker verb exit 2 before any request; one whose ``origin`` names a former name of the target sends the two
    identity reads only. Each names the verb, the checkout and the companion as its ``origin`` names it."""
    resolved = row.resolved()
    routes = tracker_routes(routes=resolved.routes, identity=TARGET_IDENTITIES)

    run = run_companion_mode(harness=harness, row=resolved, routes=routes, companion=companion_of(repository=companion))

    assert_refused(run=run)
    assert_read_only(run=run, paths=reads)
    lines = {
        COMPANION_TARGET_LINE.format(verb=resolved.verb, checkout=text, companion=companion.full_name)
        for text in posix_texts(path=checkout_of(run=run))
    }
    assert_one_line(run=run, expected=lines)


@dataclass(frozen=True)
class Uncompared:
    """An identity read that fails, or a companion answer naming no name its ``origin`` holds: the companion's reply
    and the target's (None: the default answer), the paths the refusal reads, and the problem it names, where design
    C3 step 6 names it."""

    reads: Tuple[str, ...]
    companion_reply: Any = None
    target_reply: Any = None
    problem: Optional[str] = None

    def routes(self) -> Tuple[Any, Any]:
        """The two identity reads, each answered with its reply or the default."""
        default_companion, default_target = identity_routes(world=TRACKER_WORLD)
        return (
            default_companion
            if self.companion_reply is None
            else repository_read(repository=GOLDEN, reply=self.companion_reply),
            default_target
            if self.target_reply is None
            else repository_read(repository=UPSTREAM, reply=self.target_reply),
        )


SERVER_ERROR = fx.error_reply(status=500, message="Server Error")
COMPANION_ONLY = (GOLDEN.path,)
BOTH_READS = (GOLDEN.path, UPSTREAM.path)
UNCOMPARED = (
    pytest.param(Uncompared(reads=COMPANION_ONLY, companion_reply=SERVER_ERROR), id="companion-5xx"),
    pytest.param(Uncompared(reads=COMPANION_ONLY, companion_reply=fx.NOT_FOUND), id="companion-not-found"),
    pytest.param(
        Uncompared(reads=COMPANION_ONLY, companion_reply=fx.Reply(body={FIELD_FULL_NAME: GOLDEN.full_name})),
        id="companion-without-an-id",
    ),
    pytest.param(
        Uncompared(
            reads=COMPANION_ONLY,
            companion_reply=fx.Reply(body=repository_body(repository_id=str(COMPANION_ID), full_name=GOLDEN.full_name)),
        ),
        id="companion-id-not-an-integer",
    ),
    pytest.param(
        Uncompared(
            reads=COMPANION_ONLY,
            companion_reply=UnansweredReply(
                kind=http.client.RemoteDisconnected, text="Remote end closed connection without response"
            ),
        ),
        id="companion-read-unanswered",
    ),
    pytest.param(Uncompared(reads=BOTH_READS, target_reply=SERVER_ERROR), id="target-5xx"),
    pytest.param(Uncompared(reads=BOTH_READS, target_reply=fx.NOT_FOUND), id="target-not-found"),
    pytest.param(
        Uncompared(reads=BOTH_READS, target_reply=fx.Reply(body={FIELD_FULL_NAME: UPSTREAM.full_name})),
        id="target-without-an-id",
    ),
    pytest.param(
        Uncompared(
            reads=BOTH_READS,
            companion_reply=fx.Reply(body=repository_body(repository_id=COMPANION_ID, full_name=SOMEONE_ELSE)),
            problem=NAME_NOT_HELD.format(name=SOMEONE_ELSE),
        ),
        id="companion-answering-another-name",
    ),
    pytest.param(
        Uncompared(
            reads=BOTH_READS,
            companion_reply=fx.Reply(body={fx.FIELD_ID: COMPANION_ID}),
            problem=NO_STRING_FULL_NAME,
        ),
        id="companion-answering-no-name",
    ),
    pytest.param(
        Uncompared(
            reads=BOTH_READS,
            companion_reply=fx.Reply(body=repository_body(repository_id=COMPANION_ID, full_name=COMPANION_ID)),
            problem=NO_STRING_FULL_NAME,
        ),
        id="companion-answering-a-number-as-its-name",
    ),
)


@pytest.mark.parametrize(argnames="row", argvalues=REFUSAL_VERBS)
@pytest.mark.parametrize(argnames="case", argvalues=UNCOMPARED)
def test_an_uncompared_companion_refuses_every_tracker_verb(case: Uncompared, row: Row, harness: Harness) -> None:
    """AC-3.2 (design C3 step 6): an identity read of the companion or of the target answered a 5xx, a 404, a body
    with no integer ``id`` or no answer, and a companion answer naming another ``full_name`` or none as a string, make
    every tracker verb exit 2 with the uncompared line naming the verb, the checkout and the companion, having sent
    the companion's read and then the target's, none after the read that failed, and no write."""
    resolved = row.resolved()
    routes = tracker_routes(routes=resolved.routes, identity=case.routes())

    run = run_companion_mode(harness=harness, row=resolved, routes=routes)

    assert_refused(run=run)
    assert_read_only(run=run, paths=case.reads)
    starts = {
        COMPANION_UNCOMPARED_START.format(verb=resolved.verb, checkout=text, companion=GOLDEN.full_name)
        for text in posix_texts(path=checkout_of(run=run))
    }
    if case.problem is None:
        assert_one_framed_line(run=run, starts=starts, end=NOTHING_WRITTEN)
        return
    assert_one_line(run=run, expected={f"{start}{case.problem}{NOTHING_WRITTEN}" for start in starts})


# --- AC-8.1 ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="row", argvalues=REFUSAL_VERBS)
def test_the_marker_refuses_a_companion_that_is_not_a_test_one(
    row: Row, harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-8.1 (design C3 step 4): with the test marker set, the target an ``sff-test-*`` repository and the companion
    ``owner/real``, every tracker verb exits 2 with one line naming the verb, the marker and the companion, and sends
    no request."""
    monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)
    resolved = row.resolved()
    routes = tracker_routes(routes=resolved.routes, companion=REAL, target=EPHEMERAL_TARGET)

    run = run_companion_mode(
        harness=harness,
        row=resolved,
        routes=routes,
        target=EPHEMERAL_TARGET,
        companion=companion_of(repository=REAL),
    )

    assert_sent_nothing(run=run)
    assert_one_line(run=run, expected={COMPANION_MARKER_LINE.format(verb=resolved.verb, companion=REAL.full_name)})


# --- UB-3 -----------------------------------------------------------------------------------------------------------

START_CASE_PREFIXES = ("start-issue/", "issue/start/")
#: `github_wrapper_fixtures._start_cases` in both spellings, but the refusals the wrapper makes before any routing.
START_CASES = tuple(
    pytest.param(case, id=case.name)
    for case in fx.CASES
    if case.name.startswith(START_CASE_PREFIXES) and case.exit_code != fx.EXIT_REFUSED
)


@pytest.mark.parametrize(argnames="case", argvalues=START_CASES)
def test_the_committed_start_cases_hold_on_the_companion(case: Any, harness: Harness) -> None:
    """UB-3 (design C3 step 7: the committed bodies): every committed start case of ``_start_cases`` holds in companion
    mode on the companion ``o/r`` — a foreign claim refused without ``--force``, a re-claim idempotent, the fresh read
    verifying — with its exit code, its output, its writes and its log; the identity reads come first, and every later
    request naming a repository names the companion."""
    row = Row(verb=case.argv[0], argv=tuple(case.argv), routes=tuple(case.routes), files=tuple(case.project.files))

    run = run_companion_mode(harness=harness, row=row, routes=tracker_routes(routes=row.routes))

    fx.assert_outcome(case=case, outcome=fx.Outcome(stdout=run.stdout, exit_code=run.exit_code, requests=run.requests))
    fx.assert_log(case=case, records=run.records, stderr=run.stderr)
    assert_after_the_identity_reads(run=run, world=TRACKER_WORLD)
    elsewhere = [
        path
        for _, path in sent_paths(run=run)[2:]
        if path.startswith(REPOSITORY_PATH_PREFIX) and not path.startswith(f"{GOLDEN.path}/")
    ]
    assert elsewhere == [], f"a start sent to another repository than the companion: {outcome_of(run=run)}"


# --- UB-1, UB-2: design C3 step 2's other branches (no clone; a root record naming no usable root) ------------------

INSTALL_MODE_MODULE = "install_mode"
INSTALL_MODE_SCRIPT = SCRIPTS_DIR / f"{INSTALL_MODE_MODULE}.py"
#: The attribute of `install_mode.Clone` a row replaces: the first step of the companion read (`_companion_checkout`).
CLONE_AT = "at"
#: The directories git searches no higher than, set to `tmp_path` as `test_install_mode.py` sets it.
CEILING_VARIABLE = "GIT_CEILING_DIRECTORIES"
#: The directory a root record names once it names no usable root: nothing creates it.
REMOVED_DIR = "removed"
#: `framework_settings.framework_roots`'s refusal of a root record naming no usable root (`MESSAGE_ROOT_NOT_USABLE`),
#: the message `_bind_framework_root` logs and `install_mode.CompanionRecordError` carries; `{record}` the record.
ROOT_NOT_USABLE_LINE = (
    "{record}: the framework root {root} is not a directory named by an absolute path with no part ending in a space "
    "or a period"
)
#: A tracker read and a tracker write.
READ_AND_WRITE = (pytest.param(GET_ISSUE, id="get-issue"), pytest.param(COMMENT_ISSUE, id="comment-issue"))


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
    for ``install_mode.Clone.at`` rewrites the working directory's root record to name it, as ``root_record`` writes
    one, and then answers as the product's ``Clone.at``. ``main`` runs ``_bind_framework_root`` on the same record
    first and refuses one naming no usable root there (spec review C4), so ``_companion_checkout`` meets such a
    record only where it is replaced between the two reads: this is that record."""
    install_mode = product_install_mode(monkeypatch=monkeypatch)
    product_clone_at = install_mode.Clone.at

    def clone_at(cls: type, *, root: Path) -> Any:
        del cls  # the product's Clone.at is bound to the class already
        (root / GIT_DIR_NAME / ROOT_RECORD_FILENAME).write_bytes(data=root_record(checkout=removed))
        return product_clone_at(root=root)

    monkeypatch.setattr(target=install_mode.Clone, name=CLONE_AT, value=classmethod(clone_at))


@pytest.mark.parametrize(argnames="row", argvalues=READ_AND_WRITE)
def test_a_tracker_verb_outside_a_clone_takes_the_target_route(row: Row, harness: Harness) -> None:
    """UB-1, UB-2 (design C3 step 2: no clone is step 1's route): in a working directory git names no clone for, its
    ``.git`` holding the ``config`` naming the target ``upstream/project``, the mode record and a root record naming
    the companion ``o/r``'s checkout but no repository (``GIT_CEILING_DIRECTORIES`` keeps git inside ``tmp_path``), a
    tracker read and a tracker write exit, print and send exactly what a committed clone of the target does: no
    identity read, nothing to the companion, the write not refused. An ``install_mode`` error that ``main`` lets
    escape fails the row on its assertion."""
    harness.monkeypatch.setenv(name=CEILING_VARIABLE, value=str(harness.tmp_path))
    install_mode = product_install_mode(monkeypatch=harness.monkeypatch)
    resolved = row.resolved()
    routes = tracker_routes(routes=resolved.routes)
    control = run_control(harness=harness, row=resolved, origin=UPSTREAM.origin(), routes=routes)
    assert_the_control_ran(control=control)

    try:
        run = run_companion_mode(harness=harness, row=resolved, routes=routes, in_a_clone=False)
    except install_mode.InstallModeError as error:
        raise AssertionError(f"main let {type(error).__name__} escape: {error}") from error

    with pytest.raises(expected_exception=install_mode.NotAGitRepositoryError):
        install_mode.Clone.at(root=run.root)
    assert run.exit_code == control.exit_code, f"not the control's exit code: {compared(run=run, control=control)}"
    assert request_keys(requests=run.requests) == request_keys(requests=control.requests), (
        f"not the control's requests: {compared(run=run, control=control)}"
    )
    assert run.stdout == control.stdout, f"not the control's output: {compared(run=run, control=control)}"


@pytest.mark.parametrize(argnames="row", argvalues=READ_AND_WRITE)
def test_an_unusable_root_record_refuses_a_tracker_read_and_write(row: Row, harness: Harness) -> None:
    """UB-1, UB-2 (design C3 step 2, § Error handling: a root record naming no usable root gets today's
    ``_bind_framework_root`` line): where the companion read meets a root record naming no usable root
    (``unusable_after_the_bind``), a tracker read and a tracker write exit 2 with one log record, the record's
    ``CompanionRecordError`` message naming the record and the root it holds, and send nothing."""
    removed = harness.tmp_path / REMOVED_DIR
    unusable_after_the_bind(monkeypatch=harness.monkeypatch, removed=removed)
    resolved = row.resolved()

    run = run_companion_mode(harness=harness, row=resolved, routes=tracker_routes(routes=resolved.routes))

    assert_sent_nothing(run=run)
    record = run.root / GIT_DIR_NAME / ROOT_RECORD_FILENAME
    named = removed.resolve().as_posix()
    assert_one_line(
        run=run, expected={ROOT_NOT_USABLE_LINE.format(record=text, root=named) for text in path_texts(path=record)}
    )
