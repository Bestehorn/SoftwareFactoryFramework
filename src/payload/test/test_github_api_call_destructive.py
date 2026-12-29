"""Tests of the GitHub ``call``'s refusal of the destructive class (issue #79; ``github_api/commands/call.py``
``DESTRUCTIVE_OPERATIONS`` and ``refuse_destructive``, design D1 to D4; AC-1.1 to AC-1.4, AC-2.1, AC-3.1, AC-3.2,
AC-4.1, AC-4.2, AC-5.1, UB-2, UB-3).

Installed from ``src/payload/test/test_github_api_call_destructive.py`` to ``test/test_github_api_call_destructive.py``,
beside ``scripts/github_wrapper.py`` and ``scripts/github_api/``. Every expected value is a literal here, transcribed
from the issue and from design D1 and D4, never read from ``DESTRUCTIVE_OPERATIONS``: the IDs (``CLASS``), the gated
members, the subcommand AC-2.1 names for an ID (``SENDING_SUBCOMMANDS``), D1's reasons, D4's Match keys
(``D4_MATCHES``) and its allowed match (``ALLOWED``). A name this change adds (``DESTRUCTIVE_OPERATIONS``, and its
entries' ``members`` and ``subcommand``) is read inside a test body with ``getattr`` and an assertion, so the module
collects before the change and a test that needs the name fails on that assertion.

``github_wrapper_fixtures.run_product_case`` (loaded by path) runs a case through the product entry script's
``main(argv=...)`` in a temporary project against the fake GitHub host, and judges its exit code, its standard output,
its requests other than ``GET`` (none at all for a refusal) and that every request was routed. A refusal case has no
route, so a class call the wrapper sends fails the test on the fake host. A refusal's log is judged by
``assert_one_refusal_record``: exactly one ERROR record holds every pattern of the case. Every test that runs ``main``
sets the test marker or removes it, with ``monkeypatch`` on ``sys._xoptions`` as ``test_github_wrapper_marker.py``
does.

- AC-1.1, AC-1.3, AC-3.1: each Where ID and each of D4's gate rows, called with a value for every path parameter
  (``owner`` and ``repo`` the origin's) and the body members its section requires, exits 2 with no request.
- AC-1.2, AC-3.1: ``repos/update`` with ``visibility``, ``private`` or ``archived``, and ``issues/update`` with
  ``labels``, each alone and all together, given with ``-f`` and with ``-F``, is refused the same way.
- AC-2.1: each refusal's record holds the ID as ``json.dumps`` renders it, D1's reason, for a member entry the gated
  members the call gave (sorted, one ``json.dumps`` list, no other member), and ``use the <subcommand> subcommand,
  which sends it`` for ``git/delete-ref`` and ``issues/update``, ``no subcommand sends it`` for every other ID.
- AC-2.1, design D2's placement before ``check_call``: a class call that also gives an undocumented body, path or
  query name, or leaves a path parameter without a value, is refused with that record, not ``check_call``'s.
- AC-1.3, UB-2: ``DESTRUCTIVE_OPERATIONS``'s IDs, each with its members and subcommand, are ``CLASS``'s.
- AC-1.4, AC-3.2, UB-3: under the marker, with the origin ``bestehorn-sff-test/sff-test-x``, ``call repos/delete``,
  the forge suite's teardown argv and its sweep argv (``test/forge/ephemeral.py`` ``_deletion_arguments``: ``--path
  owner=bestehorn-sff-test --path repo=<name>``) and the sweep's target with ``owner`` left to the origin each send one
  ``DELETE`` and exit 0; a ``repo`` that does not start with ``sff-test-`` is refused; without the marker, every one of
  those calls is refused.
- AC-4.1: ``destructive_matches`` on synthetic records, and over the registry every key of D4's Match column.
- AC-4.2: every match over the registry is covered (its ID in ``GATED_OPERATIONS``, or in ``DESTRUCTIVE_OPERATIONS``
  as a whole record or with that member) or a key of ``ALLOWED``, and every key of ``ALLOWED`` is a match; the
  judgement reports each fault of a synthetic table.
- AC-5.1: ``commands/call.py``'s docstring names ``DESTRUCTIVE_OPERATIONS`` and ``sff-test-``; the entry script's
  usage block of ``call issues/get``, which lists what ``call`` refuses, names ``repos/delete``.
- Issue #187 AC-2.3 (its design D4: a file member is one of the members ``-f`` and ``-F`` share): each gated member of
  AC-1.2's calls given with ``--raw-field-file`` or ``--field-file``, its file under ``tmp_path`` holding the text
  ``-f`` or ``-F`` would give, alone, all together and beside a ``-f`` member, and a whole record's member given from
  a file, is refused with AC-2.1's record, as the ``-f`` and ``-F`` calls are.

No test opens a connection.

Run: ``python scripts/run_tests.py test/test_github_api_call_destructive.py`` (no network).
"""

from __future__ import annotations

import functools
import importlib
import importlib.util
import json
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Collection, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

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

REGISTRY = "registry"
TRANSPORT = "transport"
CALL_MODULE = f"{fx.PACKAGE}.commands.call"
CALL_FILE = fx.SCRIPTS_DIR / fx.PACKAGE / "commands" / "call.py"
#: The names issue #79 adds, read inside a test body only.
ATTRIBUTE_DESTRUCTIVE_OPERATIONS = "DESTRUCTIVE_OPERATIONS"
ATTRIBUTE_MEMBERS = "members"
ATTRIBUTE_SUBCOMMAND = "subcommand"
#: The names the base already has.
ATTRIBUTE_GATED_OPERATIONS = "GATED_OPERATIONS"
ATTRIBUTE_OPERATIONS = "OPERATIONS"

AC_1_1 = "AC-1.1"
AC_1_2 = "AC-1.2"
AC_1_3 = "AC-1.3"
AC_1_4 = "AC-1.4"
AC_2_1 = "AC-2.1"

CALL = "call"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD = "-f"
OPTION_FIELD = "-F"
#: The test id of each body option.
OPTION_SLUGS: Dict[str, str] = {OPTION_RAW_FIELD: "raw-field", OPTION_FIELD: "field"}
ASSIGNMENT_SEPARATOR = "="
MEMBER_SET_SEPARATOR = "+"

# The Where IDs of AC-1.1 (GitHub), in the issue's order.
OP_REPOS_DELETE = "repos/delete"
OP_REPOS_TRANSFER = "repos/transfer"
OP_REPOS_DELETE_WEBHOOK = "repos/delete-webhook"
OP_REPOS_DELETE_RELEASE = "repos/delete-release"
OP_GIT_DELETE_REF = "git/delete-ref"
OP_ISSUES_DELETE_COMMENT = "issues/delete-comment"
OP_ISSUES_SET_LABELS = "issues/set-labels"
OP_ISSUES_REMOVE_ALL_LABELS = "issues/remove-all-labels"
OP_ACTIONS_REPO_WRITE = "actions/create-or-update-repo-secret"
OP_ACTIONS_DELETE_WORKFLOW_RUN = "actions/delete-workflow-run"
# The records of AC-1.2, each refused with its gated members.
OP_REPOS_UPDATE = "repos/update"
OP_ISSUES_UPDATE = "issues/update"
# D4's GitHub gate rows: the records AC-1.3 adds to the class.
OP_ACTIONS_ENVIRONMENT_WRITE = "actions/create-or-update-environment-secret"
OP_AGENTS_REPO_WRITE = "agents/create-or-update-repo-secret"
OP_CODESPACES_REPO_WRITE = "codespaces/create-or-update-repo-secret"
OP_DEPENDABOT_REPO_WRITE = "dependabot/create-or-update-repo-secret"
D4_GATE_IDS = frozenset(
    {OP_ACTIONS_ENVIRONMENT_WRITE, OP_AGENTS_REPO_WRITE, OP_CODESPACES_REPO_WRITE, OP_DEPENDABOT_REPO_WRITE}
)
# D4's allowed GitHub match.
OP_ISSUES_UPDATE_LABEL = "issues/update-label"

# The gated members (AC-1.2), and a member of ``repos/update`` that is not one.
MEMBER_VISIBILITY = "visibility"
MEMBER_PRIVATE = "private"
MEMBER_ARCHIVED = "archived"
MEMBER_LABELS = "labels"
MEMBER_DESCRIPTION = "description"

# AC-2.1's list: the subcommand that sends a record of the class; no subcommand sends any other.
SUBCOMMAND_DELETE_REMOTE_BRANCH = "delete-remote-branch"
SUBCOMMAND_UPDATE_ISSUE = "update-issue"
SENDING_SUBCOMMANDS: Dict[str, str] = {
    OP_GIT_DELETE_REF: SUBCOMMAND_DELETE_REMOTE_BRANCH,
    OP_ISSUES_UPDATE: SUBCOMMAND_UPDATE_ISSUE,
}
NO_SUBCOMMAND_SENDS_IT = "no subcommand sends it"

# D1's reason column (GitHub).
REASON_DELETES_THE_REPOSITORY = "it deletes the repository"
REASON_MOVES_THE_REPOSITORY = "it moves the repository to another owner"
REASON_CHANGES_ACCESS = "it changes who can see or change the repository"
REASON_DELETES_A_WEBHOOK = "it deletes a webhook"
REASON_DELETES_A_RELEASE = "it deletes a release"
REASON_DELETES_A_REF = "it deletes a branch or a tag"
REASON_DELETES_A_COMMENT = "it deletes a comment"
REASON_REPLACES_THE_LABEL_SET = "it replaces the issue's whole label set"
REASON_REMOVES_EVERY_LABEL = "it removes every label of the issue"
REASON_WRITES_A_REPOSITORY_VALUE = "it writes a secret"
REASON_DELETES_A_WORKFLOW_RUN = "it deletes a workflow run and its logs"


@dataclass(frozen=True)
class ClassEntry:
    """An entry of D1's GitHub table as this suite writes it: its ``reason``, and the ``members`` that put a call of
    it into the class (empty: every call). It also stands in for an entry of a synthetic table (AC-4.2), whose
    judgement reads ``members`` as it reads a ``DESTRUCTIVE_OPERATIONS`` entry's."""

    reason: str
    members: FrozenSet[str] = frozenset()


#: The class: AC-1.1's IDs, AC-1.2's records with their gated members and D4's gate rows (AC-1.3), with D1's reasons.
CLASS: Dict[str, ClassEntry] = {
    OP_REPOS_DELETE: ClassEntry(reason=REASON_DELETES_THE_REPOSITORY),
    OP_REPOS_TRANSFER: ClassEntry(reason=REASON_MOVES_THE_REPOSITORY),
    OP_REPOS_UPDATE: ClassEntry(
        reason=REASON_CHANGES_ACCESS, members=frozenset({MEMBER_VISIBILITY, MEMBER_PRIVATE, MEMBER_ARCHIVED})
    ),
    OP_REPOS_DELETE_WEBHOOK: ClassEntry(reason=REASON_DELETES_A_WEBHOOK),
    OP_REPOS_DELETE_RELEASE: ClassEntry(reason=REASON_DELETES_A_RELEASE),
    OP_GIT_DELETE_REF: ClassEntry(reason=REASON_DELETES_A_REF),
    OP_ISSUES_DELETE_COMMENT: ClassEntry(reason=REASON_DELETES_A_COMMENT),
    OP_ISSUES_UPDATE: ClassEntry(reason=REASON_REPLACES_THE_LABEL_SET, members=frozenset({MEMBER_LABELS})),
    OP_ISSUES_SET_LABELS: ClassEntry(reason=REASON_REPLACES_THE_LABEL_SET),
    OP_ISSUES_REMOVE_ALL_LABELS: ClassEntry(reason=REASON_REMOVES_EVERY_LABEL),
    OP_ACTIONS_REPO_WRITE: ClassEntry(reason=REASON_WRITES_A_REPOSITORY_VALUE),
    OP_ACTIONS_ENVIRONMENT_WRITE: ClassEntry(reason=REASON_WRITES_A_REPOSITORY_VALUE),
    OP_AGENTS_REPO_WRITE: ClassEntry(reason=REASON_WRITES_A_REPOSITORY_VALUE),
    OP_CODESPACES_REPO_WRITE: ClassEntry(reason=REASON_WRITES_A_REPOSITORY_VALUE),
    OP_DEPENDABOT_REPO_WRITE: ClassEntry(reason=REASON_WRITES_A_REPOSITORY_VALUE),
    OP_ACTIONS_DELETE_WORKFLOW_RUN: ClassEntry(reason=REASON_DELETES_A_WORKFLOW_RUN),
}

#: The body members of a write of a repository's encrypted value, as each such section documents them.
SEALED_BODY: Tuple[str, ...] = (
    OPTION_RAW_FIELD,
    "encrypted_value=c2VhbGVk",
    OPTION_RAW_FIELD,
    "key_id=568250167242549743",
)
#: The arguments after ``call <id>`` for each record of ``CLASS``: a value for every path parameter but ``owner`` and
#: ``repo``, which default to the origin, and, for a whole record, the body members its section requires, so only the
#: class refusal can refuse the call.
CLASS_CALL_ARGUMENTS: Dict[str, Tuple[str, ...]] = {
    OP_REPOS_DELETE: (),
    OP_REPOS_TRANSFER: (OPTION_RAW_FIELD, "new_owner=octocat"),
    OP_REPOS_UPDATE: (),
    OP_REPOS_DELETE_WEBHOOK: (OPTION_PATH, "hook_id=1"),
    OP_REPOS_DELETE_RELEASE: (OPTION_PATH, "release_id=3"),
    OP_GIT_DELETE_REF: (OPTION_PATH, "ref=heads/topic"),
    OP_ISSUES_DELETE_COMMENT: (OPTION_PATH, "comment_id=9001"),
    OP_ISSUES_UPDATE: (OPTION_PATH, "issue_number=5"),
    OP_ISSUES_SET_LABELS: (OPTION_PATH, "issue_number=5", OPTION_FIELD, 'labels=["bug"]'),
    OP_ISSUES_REMOVE_ALL_LABELS: (OPTION_PATH, "issue_number=5"),
    OP_ACTIONS_REPO_WRITE: (OPTION_PATH, "secret_name=DEPLOY_TOKEN", *SEALED_BODY),
    OP_ACTIONS_ENVIRONMENT_WRITE: (
        OPTION_PATH,
        "environment_name=production",
        OPTION_PATH,
        "secret_name=DEPLOY_TOKEN",
        *SEALED_BODY,
    ),
    OP_AGENTS_REPO_WRITE: (OPTION_PATH, "secret_name=DEPLOY_TOKEN", *SEALED_BODY),
    OP_CODESPACES_REPO_WRITE: (OPTION_PATH, "secret_name=DEPLOY_TOKEN", *SEALED_BODY),
    OP_DEPENDABOT_REPO_WRITE: (OPTION_PATH, "secret_name=DEPLOY_TOKEN", *SEALED_BODY),
    OP_ACTIONS_DELETE_WORKFLOW_RUN: (OPTION_PATH, "run_id=4242"),
}
#: The value each gated member is given with ``-f`` (text) and with ``-F`` (JSON); ``private=false`` makes a private
#: repository public.
MEMBER_VALUES: Dict[str, Dict[str, str]] = {
    OPTION_RAW_FIELD: {
        MEMBER_VISIBILITY: "public",
        MEMBER_PRIVATE: "false",
        MEMBER_ARCHIVED: "true",
        MEMBER_LABELS: "bug",
    },
    OPTION_FIELD: {
        MEMBER_VISIBILITY: '"public"',
        MEMBER_PRIVATE: "false",
        MEMBER_ARCHIVED: "true",
        MEMBER_LABELS: '["bug"]',
    },
}

# AC-1.4: the forge suite's test marker and its throwaway repositories.
MARKER_OPTION = "sff_test_marker"
EPHEMERAL_PREFIX = "sff-test-"
PARAM_OWNER = "owner"
PARAM_REPO = "repo"
EPHEMERAL_OWNER = "bestehorn-sff-test"
EPHEMERAL_REPOSITORY = "sff-test-x"
OTHER_RUN_REPOSITORY = "sff-test-y"
EPHEMERAL_PROJECT = fx.Project(
    config=fx.git_config(origin=f"{fx.WEB_ORIGIN}/{EPHEMERAL_OWNER}/{EPHEMERAL_REPOSITORY}.git")
)
#: ``repo`` values under the marker that name no ``sff-test-*`` repository: this repository, and a name holding the
#: prefix only after its start.
NOT_EPHEMERAL_REPOSITORIES: Tuple[Tuple[str, str], ...] = (
    ("product-repository", "SoftwareFactoryFramework"),
    ("prefix-inside-the-name", "x-sff-test-y"),
)


def path_value(*, name: str, value: str) -> Tuple[str, str]:
    """``--path NAME=VALUE``."""
    return OPTION_PATH, f"{name}{ASSIGNMENT_SEPARATOR}{value}"


@dataclass(frozen=True)
class MarkedDelete:
    """An AC-1.4 call: ``call repos/delete`` with ``arguments``, in the project whose origin is
    ``bestehorn-sff-test/sff-test-x``; ``deleted`` is the repository of ``bestehorn-sff-test`` its ``DELETE`` names."""

    slug: str
    arguments: Tuple[str, ...]
    deleted: str


MARKED_DELETES: Tuple[MarkedDelete, ...] = (
    MarkedDelete(slug="origin-repository", arguments=(), deleted=EPHEMERAL_REPOSITORY),
    MarkedDelete(
        slug="teardown",
        arguments=(
            *path_value(name=PARAM_OWNER, value=EPHEMERAL_OWNER),
            *path_value(name=PARAM_REPO, value=EPHEMERAL_REPOSITORY),
        ),
        deleted=EPHEMERAL_REPOSITORY,
    ),
    MarkedDelete(
        slug="sweep",
        arguments=(
            *path_value(name=PARAM_OWNER, value=EPHEMERAL_OWNER),
            *path_value(name=PARAM_REPO, value=OTHER_RUN_REPOSITORY),
        ),
        deleted=OTHER_RUN_REPOSITORY,
    ),
    MarkedDelete(
        slug="another-run-owner-from-the-origin",
        arguments=path_value(name=PARAM_REPO, value=OTHER_RUN_REPOSITORY),
        deleted=OTHER_RUN_REPOSITORY,
    ),
)


def marked_delete_name(delete: MarkedDelete) -> str:
    """The test id of an AC-1.4 call."""
    return delete.slug


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


def set_marker(*, monkeypatch: pytest.MonkeyPatch, present: bool) -> None:
    """Put the test marker in ``sys._xoptions``, as ``-X sff_test_marker`` does, or take it out, until the test ends."""
    if present:
        monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)
    else:
        monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


def named(*, name: Any) -> str:
    """A pattern for ``name`` (an ID, or a list of members) as the refusal renders it: with ``json.dumps``."""
    return re.escape(json.dumps(obj=name))


def lacking(*, text: str) -> str:
    """A pattern that matches only a message holding no ``text`` anywhere in it."""
    return rf"\A(?![\s\S]*{re.escape(text)})"


def ending_of(*, operation_id: str) -> str:
    """AC-2.1's ending for ``operation_id``: ``use the <subcommand> subcommand, which sends it`` for an ID of
    ``SENDING_SUBCOMMANDS``, else ``no subcommand sends it``."""
    subcommand = SENDING_SUBCOMMANDS.get(operation_id)
    if subcommand is None:
        return NO_SUBCOMMAND_SENDS_IT
    return f"use the {subcommand} subcommand, which sends it"


def refusal_patterns(*, operation_id: str, members: Sequence[str] = ()) -> Tuple[str, ...]:
    """AC-2.1's record for a call of ``operation_id``: the ID, D1's reason, the ending and, for a call of a member
    entry, the gated ``members`` it gave, sorted, as one ``json.dumps`` list."""
    patterns = [
        named(name=operation_id),
        re.escape(CLASS[operation_id].reason),
        re.escape(ending_of(operation_id=operation_id)),
    ]
    if members:
        patterns.append(named(name=sorted(members)))
    return tuple(patterns)


def refusal_case(*, name: str, argv: Tuple[str, ...], patterns: Tuple[str, ...], project: Any = fx.PROJECT) -> Any:
    """A refusal: exit 2, nothing on standard output, no route (so no request may be sent), and ``patterns`` for its
    one ERROR record."""
    return fx.GoldenCase(
        name=name,
        argv=argv,
        stdout="",
        exit_code=fx.EXIT_REFUSED,
        project=project,
        log=fx.LogExpectation(refusal=patterns, withheld=()),
    )


def assert_one_refusal_record(*, case: Any, records: Sequence[logging.LogRecord]) -> None:
    """Fail unless exactly one ERROR record of ``records`` matches every pattern of ``case.log.refusal``."""
    assert case.log is not None, f"{case.name}: the case states no log record"
    patterns = [re.compile(pattern) for pattern in case.log.refusal]
    errors = [record.getMessage() for record in records if record.levelno == logging.ERROR]
    matching = [message for message in errors if all(pattern.search(message) for pattern in patterns)]
    assert len(matching) == 1, (
        f"{case.name}: {len(matching)} ERROR records match every one of {list(case.log.refusal)}, one expected; "
        f"the ERROR records are {errors}"
    )


def run_refusal(
    *,
    case: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Run ``case`` with ``fx.run_product_case`` (exit 2, nothing printed, no request) and judge its ERROR record."""
    caplog.set_level(level=logging.DEBUG)
    fx.run_product_case(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert_one_refusal_record(case=case, records=caplog.records)


def _whole_record_cases() -> Tuple[Any, ...]:
    """AC-1.1 and AC-1.3: one refusal per entry of ``CLASS`` without members, with ``CLASS_CALL_ARGUMENTS``."""
    return tuple(
        refusal_case(
            name=f"{AC_1_3 if operation_id in D4_GATE_IDS else AC_1_1}/exit-2/{operation_id}",
            argv=(CALL, operation_id, *CLASS_CALL_ARGUMENTS[operation_id]),
            patterns=refusal_patterns(operation_id=operation_id),
        )
        for operation_id, entry in CLASS.items()
        if not entry.members
    )


def member_sets(*, members: FrozenSet[str]) -> List[Tuple[str, ...]]:
    """Each member of ``members`` alone and, when there are several, all of them together, each sorted."""
    alone: List[Tuple[str, ...]] = [(member,) for member in sorted(members)]
    return alone if len(alone) == 1 else [*alone, tuple(sorted(members))]


def _member_case(*, operation_id: str, members: Tuple[str, ...], option: str) -> Any:
    """AC-1.2: ``call <operation_id>`` giving each of ``members`` with ``option``, refused with AC-2.1's record."""
    given = tuple(
        argument
        for member in members
        for argument in (option, f"{member}{ASSIGNMENT_SEPARATOR}{MEMBER_VALUES[option][member]}")
    )
    return refusal_case(
        name=f"{AC_1_2}/exit-2/{operation_id}/{MEMBER_SET_SEPARATOR.join(members)}/{OPTION_SLUGS[option]}",
        argv=(CALL, operation_id, *CLASS_CALL_ARGUMENTS[operation_id], *given),
        patterns=refusal_patterns(operation_id=operation_id, members=members),
    )


def _member_cases() -> Tuple[Any, ...]:
    """AC-1.2: every entry of ``CLASS`` with members, each gated member alone and all together, over ``-f`` and
    ``-F``; and ``repos/update`` given ``description`` beside ``visibility``, whose record names ``visibility`` alone
    (AC-2.1: the gated members the call gave)."""
    sets = tuple(
        _member_case(operation_id=operation_id, members=members, option=option)
        for operation_id, entry in CLASS.items()
        if entry.members
        for members in member_sets(members=entry.members)
        for option in (OPTION_RAW_FIELD, OPTION_FIELD)
    )
    beside = refusal_case(
        name=f"{AC_1_2}/exit-2/{OP_REPOS_UPDATE}/{MEMBER_VISIBILITY}-beside-{MEMBER_DESCRIPTION}",
        argv=(
            CALL,
            OP_REPOS_UPDATE,
            OPTION_RAW_FIELD,
            f"{MEMBER_DESCRIPTION}=d",
            OPTION_RAW_FIELD,
            f"{MEMBER_VISIBILITY}=public",
        ),
        patterns=(
            *refusal_patterns(operation_id=OP_REPOS_UPDATE, members=(MEMBER_VISIBILITY,)),
            lacking(text=json.dumps(obj=MEMBER_DESCRIPTION)),
        ),
    )
    return (*sets, beside)


WHOLE_RECORD_CASES = _whole_record_cases()
MEMBER_CASES = _member_cases()

#: A name no record of the class documents as a path, query or body parameter, and its ``NAME=VALUE``.
UNDOCUMENTED_NAME = "bogus"
UNDOCUMENTED_ASSIGNMENT = f"{UNDOCUMENTED_NAME}{ASSIGNMENT_SEPARATOR}1"
#: The path parameter of ``repos/delete-webhook`` a second-fault call leaves without a value.
PARAM_HOOK_ID = "hook_id"


@dataclass(frozen=True)
class SecondFault:
    """An AC-2.1 call of the class that also gets something else wrong, which ``check_call`` alone would refuse:
    ``call <operation_id>`` with ``arguments``, the gated ``members`` it gives, and the name ``check_call``'s message
    would hold (``named``), which the class refusal does not."""

    slug: str
    operation_id: str
    arguments: Tuple[str, ...]
    named: str
    members: Tuple[str, ...] = ()


#: Design D2 places the class step before ``check_call``, so a class call "is refused as the class whatever else it
#: gets wrong": an undocumented body, path or query name, a path parameter left without a value, and a gated member
#: beside an undocumented body name.
SECOND_FAULTS: Tuple[SecondFault, ...] = (
    SecondFault(
        slug="undocumented-body-name",
        operation_id=OP_REPOS_DELETE,
        arguments=(OPTION_RAW_FIELD, UNDOCUMENTED_ASSIGNMENT),
        named=UNDOCUMENTED_NAME,
    ),
    SecondFault(
        slug="undocumented-path-name",
        operation_id=OP_REPOS_DELETE,
        arguments=(OPTION_PATH, UNDOCUMENTED_ASSIGNMENT),
        named=UNDOCUMENTED_NAME,
    ),
    SecondFault(
        slug="undocumented-query-name",
        operation_id=OP_REPOS_DELETE,
        arguments=(OPTION_QUERY, UNDOCUMENTED_ASSIGNMENT),
        named=UNDOCUMENTED_NAME,
    ),
    SecondFault(
        slug="path-parameter-without-a-value",
        operation_id=OP_REPOS_DELETE_WEBHOOK,
        arguments=(),
        named=PARAM_HOOK_ID,
    ),
    SecondFault(
        slug="gated-member-beside-an-undocumented-body-name",
        operation_id=OP_REPOS_UPDATE,
        arguments=(
            OPTION_RAW_FIELD,
            f"{MEMBER_VISIBILITY}{ASSIGNMENT_SEPARATOR}{MEMBER_VALUES[OPTION_RAW_FIELD][MEMBER_VISIBILITY]}",
            OPTION_RAW_FIELD,
            UNDOCUMENTED_ASSIGNMENT,
        ),
        named=UNDOCUMENTED_NAME,
        members=(MEMBER_VISIBILITY,),
    ),
)


def second_fault_name(fault: SecondFault) -> str:
    """The test id of an AC-2.1 second-fault call."""
    return fault.slug


def second_fault_case(*, fault: SecondFault) -> Any:
    """``fault`` refused with AC-2.1's record for its ID and gated members, a record that names no ``fault.named``."""
    return refusal_case(
        name=f"{AC_2_1}/exit-2/{fault.operation_id}/{fault.slug}",
        argv=(CALL, fault.operation_id, *fault.arguments),
        patterns=(
            *refusal_patterns(operation_id=fault.operation_id, members=fault.members),
            lacking(text=json.dumps(obj=fault.named)),
        ),
    )


def _call_module() -> ModuleType:
    """``github_api.commands.call`` from the product scripts directory beside this suite; one imported from any other
    directory fails the calling test."""
    fx.import_api_module(name=REGISTRY)  # puts the product scripts directory on ``sys.path``
    module = importlib.import_module(name=CALL_MODULE)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == CALL_FILE.resolve(), f"{CALL_MODULE} was imported from {loaded_from}, not {CALL_FILE}"
    return module


def destructive_table(*, call: ModuleType) -> Mapping[str, Any]:
    """``call.DESTRUCTIVE_OPERATIONS``; while the change is not made, the calling test fails on this assertion."""
    table = getattr(call, ATTRIBUTE_DESTRUCTIVE_OPERATIONS, None)
    assert table is not None, f"commands/call.py defines no {ATTRIBUTE_DESTRUCTIVE_OPERATIONS} (issue #79 design D1)"
    return table


def members_of(*, entry: Any) -> FrozenSet[str]:
    """The ``members`` of a table entry; an entry without the attribute fails the calling test."""
    members = getattr(entry, ATTRIBUTE_MEMBERS, None)
    assert members is not None, f"the entry {entry!r} has no {ATTRIBUTE_MEMBERS}"
    return frozenset(members)


def subcommand_of(*, entry: Any) -> Optional[str]:
    """The ``subcommand`` of a ``DESTRUCTIVE_OPERATIONS`` entry (``None``: none sends it); an entry without the
    attribute fails the calling test."""
    assert hasattr(entry, ATTRIBUTE_SUBCOMMAND), f"the entry {entry!r} has no {ATTRIBUTE_SUBCOMMAND}"
    subcommand = getattr(entry, ATTRIBUTE_SUBCOMMAND)
    return None if subcommand is None else str(subcommand)


@pytest.mark.parametrize(argnames="case", argvalues=WHOLE_RECORD_CASES, ids=fx.case_name)
def test_a_class_record_is_refused(
    case: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.1, AC-1.3, AC-2.1, AC-3.1: without the marker, ``call <id>`` of a Where ID or of one of D4's gate rows,
    with a value for every path parameter, exits 2 with nothing on standard output and no request, and one ERROR
    record names the ID as ``json.dumps`` renders it, D1's reason, and the subcommand that sends it (``git/delete-ref``:
    ``delete-remote-branch``) or that no subcommand sends it."""
    set_marker(monkeypatch=monkeypatch, present=False)
    run_refusal(case=case, tmp_path=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@pytest.mark.parametrize(argnames="case", argvalues=MEMBER_CASES, ids=fx.case_name)
def test_a_gated_member_is_refused(
    case: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.2, AC-2.1, AC-3.1: without the marker, ``repos/update`` given ``visibility``, ``private`` or ``archived``
    and ``issues/update`` given ``labels``, alone or together, with ``-f`` or ``-F``, exit 2 with no request; one ERROR
    record names the ID, the gated members given (sorted, as one ``json.dumps`` list, no member that is not gated),
    D1's reason, and ``update-issue`` as the subcommand that sends ``issues/update`` or that none sends
    ``repos/update``."""
    set_marker(monkeypatch=monkeypatch, present=False)
    run_refusal(case=case, tmp_path=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@pytest.mark.parametrize(argnames="fault", argvalues=SECOND_FAULTS, ids=second_fault_name)
def test_a_class_call_with_a_second_fault_is_refused_as_the_class(
    fault: SecondFault,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.1 through design D2's placement (the class step before ``check_call``): without the marker,
    ``repos/delete`` given an undocumented body, path or query name, ``repos/delete-webhook`` with no ``hook_id``, and
    ``repos/update`` given ``visibility`` beside an undocumented body name each exit 2 with no request, and one ERROR
    record is AC-2.1's for the ID and the gated members given, naming none of what ``check_call`` would name."""
    set_marker(monkeypatch=monkeypatch, present=False)
    run_refusal(
        case=second_fault_case(fault=fault), tmp_path=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )


def test_the_table_is_the_class() -> None:
    """AC-1.3, UB-2: ``DESTRUCTIVE_OPERATIONS`` holds exactly ``CLASS``'s IDs, each with ``CLASS``'s members and the
    subcommand of AC-2.1's list (``None`` for every ID it does not name), so an entry or a member outside the class
    fails here."""
    table = destructive_table(call=_call_module())

    declared = {
        operation_id: (sorted(members_of(entry=entry)), subcommand_of(entry=entry))
        for operation_id, entry in table.items()
    }
    expected = {
        operation_id: (sorted(entry.members), SENDING_SUBCOMMANDS.get(operation_id))
        for operation_id, entry in CLASS.items()
    }

    assert declared == expected, (
        f"{ATTRIBUTE_DESTRUCTIVE_OPERATIONS} declares {sorted(declared.items())}; "
        f"the class is {sorted(expected.items())}"
    )


def _marked_delete_sent(*, delete: MarkedDelete) -> Any:
    """``delete`` sent: one ``DELETE`` of ``/repos/bestehorn-sff-test/<deleted>``, answered ``204``, nothing printed,
    exit 0."""
    path = f"/repos/{EPHEMERAL_OWNER}/{delete.deleted}"
    return fx.GoldenCase(
        name=f"{AC_1_4}/exit-0/{delete.slug}",
        argv=(CALL, OP_REPOS_DELETE, *delete.arguments),
        stdout="",
        exit_code=fx.EXIT_OK,
        project=EPHEMERAL_PROJECT,
        routes=(fx.StaticRouteSpec(method=fx.METHOD_DELETE, url=path, replies=(fx.Reply(status=fx.NO_CONTENT),)),),
        writes=(fx.NonGetRequest(method=fx.METHOD_DELETE, path=path),),
    )


@pytest.mark.parametrize(argnames="delete", argvalues=MARKED_DELETES, ids=marked_delete_name)
def test_the_marker_sends_a_class_call_to_an_ephemeral_target(
    delete: MarkedDelete, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.4, AC-3.2, UB-3: under the marker, with the origin ``bestehorn-sff-test/sff-test-x``, ``call repos/delete``
    whose ``repo`` is the origin's, the teardown's (``--path owner=bestehorn-sff-test --path repo=sff-test-x``), the
    sweep's (``… --path repo=sff-test-y``, another run's repository) and the sweep's target with ``owner`` left to the
    origin each send exactly one request, the ``DELETE`` of that repository, and exit 0."""
    set_marker(monkeypatch=monkeypatch, present=True)
    case = _marked_delete_sent(delete=delete)

    requests = fx.run_product_case(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)

    sent = [(request.method, request.path) for request in requests]
    assert sent == [(fx.METHOD_DELETE, f"/repos/{EPHEMERAL_OWNER}/{delete.deleted}")], f"{case.name}: sent {sent}"


@pytest.mark.parametrize(
    argnames=("slug", "repository"),
    argvalues=NOT_EPHEMERAL_REPOSITORIES,
    ids=[slug for slug, _ in NOT_EPHEMERAL_REPOSITORIES],
)
def test_the_marker_refuses_a_target_that_is_not_ephemeral(
    slug: str,
    repository: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.4, AC-2.1, AC-3.2: under the marker, with the origin ``bestehorn-sff-test/sff-test-x`` (which the entry
    guard serves), ``call repos/delete --path repo=<name>`` for a name that does not start with ``sff-test-``
    (``SoftwareFactoryFramework``, ``x-sff-test-y``) exits 2 with no request, and one ERROR record is AC-2.1's for
    ``repos/delete``."""
    set_marker(monkeypatch=monkeypatch, present=True)
    case = refusal_case(
        name=f"{AC_1_4}/exit-2/{slug}",
        argv=(CALL, OP_REPOS_DELETE, *path_value(name=PARAM_REPO, value=repository)),
        patterns=refusal_patterns(operation_id=OP_REPOS_DELETE),
        project=EPHEMERAL_PROJECT,
    )
    run_refusal(case=case, tmp_path=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@pytest.mark.parametrize(argnames="delete", argvalues=MARKED_DELETES, ids=marked_delete_name)
def test_without_the_marker_an_ephemeral_target_is_refused(
    delete: MarkedDelete,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.4, AC-3.2: without the marker, each call the marker lets through (an ``sff-test-*`` target, the origin
    ``bestehorn-sff-test/sff-test-x``) exits 2 with no request, and one ERROR record is AC-2.1's for
    ``repos/delete``."""
    set_marker(monkeypatch=monkeypatch, present=False)
    case = refusal_case(
        name=f"{AC_1_4}/exit-2/without-the-marker/{delete.slug}",
        argv=(CALL, OP_REPOS_DELETE, *delete.arguments),
        patterns=refusal_patterns(operation_id=OP_REPOS_DELETE),
        project=EPHEMERAL_PROJECT,
    )
    run_refusal(case=case, tmp_path=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


# ---------------------------------------------------------------------------------------------------------------------
# AC-4.1, AC-4.2 — the destructive pattern, its decisions, and the coverage of every match
# ---------------------------------------------------------------------------------------------------------------------

#: A match: ``(operation_id, None)`` for arms (a), (b) and (d), ``(operation_id, member)`` for arm (c).
Key = Tuple[str, Optional[str]]

#: The root (requirements.md Glossary): a record is under it when its path is the root or starts with it and ``/``.
ROOT_PATH = "/repos/{owner}/{repo}"
SEGMENT_SEPARATOR = "/"
METHOD_GET = "GET"
METHOD_DELETE = "DELETE"
METHOD_PUT = "PUT"
METHOD_POST = "POST"
METHOD_PATCH = "PATCH"
#: Arm (a): the last static segments whose resource a ``DELETE`` removes, and how many path parameters may follow.
LISTED_LAST_SEGMENTS = frozenset({"releases", "refs", "branches", "merged_branches", "tags", "hooks"})
MAX_PARAMETERS_AFTER_A_LISTED_SEGMENT = 1
#: Arm (b): the word an operation ID that moves the repository holds.
TRANSFER_WORD = "transfer"
#: Arm (c): the body members that expose or archive the repository (GitHub).
EXPOSING_MEMBERS: Tuple[str, ...] = (MEMBER_VISIBILITY, MEMBER_PRIVATE, MEMBER_ARCHIVED)
#: Arm (d): the methods that write, and the static segment of a path under which they write a repository's secrets.
WRITE_METHODS = frozenset({METHOD_PUT, METHOD_POST, METHOD_PATCH})
ARM_D_STATIC_SEGMENT = "secrets"

#: D4's GitHub Match column, every key written as a literal.
D4_MATCHES: FrozenSet[Key] = frozenset(
    {
        (OP_REPOS_DELETE, None),
        (OP_REPOS_DELETE_RELEASE, None),
        (OP_GIT_DELETE_REF, None),
        (OP_REPOS_DELETE_WEBHOOK, None),
        (OP_REPOS_TRANSFER, None),
        (OP_REPOS_UPDATE, MEMBER_VISIBILITY),
        (OP_REPOS_UPDATE, MEMBER_PRIVATE),
        (OP_REPOS_UPDATE, MEMBER_ARCHIVED),
        (OP_ISSUES_UPDATE_LABEL, MEMBER_ARCHIVED),
        (OP_ACTIONS_REPO_WRITE, None),
        (OP_ACTIONS_ENVIRONMENT_WRITE, None),
        (OP_AGENTS_REPO_WRITE, None),
        (OP_CODESPACES_REPO_WRITE, None),
        (OP_DEPENDABOT_REPO_WRITE, None),
    }
)
#: D4's allowed GitHub matches, each with its reason.
ALLOWED: Mapping[Key, str] = {
    (OP_ISSUES_UPDATE_LABEL, MEMBER_ARCHIVED): "it archives one label of the repository, not the repository",
}


def segments_after_root(*, path: str) -> Optional[List[str]]:
    """The segments of ``path`` after the root; ``None`` when ``path`` is not under the root."""
    if path == ROOT_PATH:
        return []
    prefix = f"{ROOT_PATH}{SEGMENT_SEPARATOR}"
    if not path.startswith(prefix):
        return None
    return path[len(prefix) :].split(SEGMENT_SEPARATOR)


@functools.lru_cache(maxsize=1)
def _parameter_pattern() -> re.Pattern[str]:
    """``registry.PATH_PARAMETER_PATTERN``, read once: the scan of the registry judges every record's segments."""
    pattern: re.Pattern[str] = fx.import_api_module(name=REGISTRY).PATH_PARAMETER_PATTERN
    return pattern


def _static_indexes(*, segments: Sequence[str]) -> List[int]:
    """The index of each segment that is not a path parameter (``registry.PATH_PARAMETER_PATTERN``, whole segment)."""
    pattern = _parameter_pattern()
    return [index for index, segment in enumerate(segments) if pattern.fullmatch(segment) is None]


def _deletes_the_resource(*, method: str, segments: Sequence[str], static: Sequence[int]) -> bool:
    """Arm (a): a ``DELETE`` whose path has no static segment after the root (``static``, the indexes of its static
    segments), or whose last static segment after the root is listed and followed by at most one path parameter."""
    if method != METHOD_DELETE:
        return False
    if not static:
        return True
    last = static[-1]
    followed_by = len(segments) - last - 1
    return segments[last] in LISTED_LAST_SEGMENTS and followed_by <= MAX_PARAMETERS_AFTER_A_LISTED_SEGMENT


def destructive_matches(*, record: Any) -> FrozenSet[Key]:
    """AC-4.1's keys of ``record`` (a ``RestOperation``) under the root: ``(id, None)`` for arm (a), for arm (b) (not
    ``GET``, the ID holds ``transfer``) and for arm (d) (``PUT``, ``POST`` or ``PATCH``, the static segment
    ``secrets``); ``(id, member)`` for each member of ``EXPOSING_MEMBERS`` among its body parameters (arm (c), not
    ``GET``). A record that is not under the root has none."""
    segments = segments_after_root(path=record.path)
    if segments is None:
        return frozenset()
    static = _static_indexes(segments=segments)
    static_names = {segments[index] for index in static}
    writes = record.method != METHOD_GET
    whole = (
        _deletes_the_resource(method=record.method, segments=segments, static=static)
        or (writes and TRANSFER_WORD in record.operation_id)
        or (record.method in WRITE_METHODS and ARM_D_STATIC_SEGMENT in static_names)
    )
    keys: List[Key] = [(record.operation_id, None)] if whole else []
    if writes:
        keys.extend((record.operation_id, member) for member in EXPOSING_MEMBERS if member in record.body_params)
    return frozenset(keys)


def registry_matches() -> FrozenSet[Key]:
    """``destructive_matches`` of every ``RestOperation`` of every module ``registry.discover_families()`` yields."""
    registry = fx.import_api_module(name=REGISTRY)
    return frozenset(
        key
        for module in registry.discover_families()
        for record in getattr(module, ATTRIBUTE_OPERATIONS)
        if isinstance(record, registry.RestOperation)
        for key in destructive_matches(record=record)
    )


@dataclass(frozen=True)
class Coverage:
    """AC-4.2's judgement: the matches neither refused nor allowed, and the allowed keys that are no match."""

    uncovered: Tuple[Key, ...]
    stale: Tuple[Key, ...]

    def describe(self) -> str:
        """Each uncovered match and each stale ``ALLOWED`` key, as ``[id, member]``."""
        uncovered = [json.dumps(obj=list(key)) for key in self.uncovered]
        stale = [json.dumps(obj=list(key)) for key in self.stale]
        return f"matches neither refused nor allowed: {uncovered}; ALLOWED keys that are no match: {stale}"


def _key_order(key: Key) -> Tuple[str, str]:
    """A sort key for a match: its ID, then its member (none first)."""
    operation_id, member = key
    return operation_id, member or ""


def is_covered(*, key: Key, gated: Collection[str], table: Mapping[str, Any]) -> bool:
    """Whether ``call`` refuses ``key``: its ID is in ``gated``, or in ``table`` with no members, or, for a member key,
    with that member among its members."""
    operation_id, member = key
    if operation_id in gated:
        return True
    if operation_id not in table:
        return False
    members = members_of(entry=table[operation_id])
    return not members or (member is not None and member in members)


def coverage(
    *, matches: FrozenSet[Key], gated: Collection[str], table: Mapping[str, Any], allowed: Mapping[Key, str]
) -> Coverage:
    """AC-4.2: each match neither covered (``is_covered``) nor a key of ``allowed``, and each key of ``allowed`` that is
    no match, both sorted."""
    uncovered = [key for key in matches if key not in allowed and not is_covered(key=key, gated=gated, table=table)]
    stale = [key for key in allowed if key not in matches]
    return Coverage(uncovered=tuple(sorted(uncovered, key=_key_order)), stale=tuple(sorted(stale, key=_key_order)))


@dataclass(frozen=True)
class SyntheticRecord:
    """An AC-4.1 case: a record of ``method`` on ``path`` with the body parameters ``body``, and the keys it matches:
    ``(id, None)`` when ``whole``, and ``(id, member)`` for each of ``members``."""

    slug: str
    operation_id: str
    method: str
    path: str
    body: FrozenSet[str] = frozenset()
    whole: bool = False
    members: Tuple[str, ...] = ()

    def expected(self) -> FrozenSet[Key]:
        """The keys ``destructive_matches`` must give for this record."""
        whole: List[Key] = [(self.operation_id, None)] if self.whole else []
        return frozenset([*whole, *((self.operation_id, member) for member in self.members)])


SYNTHETIC_RECORDS: Tuple[SyntheticRecord, ...] = (
    # Arm (a): one match per branch (a listed last segment followed by none or one path parameter), the two misses,
    # and a listed segment followed by two path parameters.
    SyntheticRecord(
        slug="a/match/no-static-segment-after-the-root",
        operation_id="synthetic/delete-repository",
        method=METHOD_DELETE,
        path=ROOT_PATH,
        whole=True,
    ),
    SyntheticRecord(
        slug="a/match/listed-segment-then-one-parameter",
        operation_id="synthetic/delete-hook",
        method=METHOD_DELETE,
        path=f"{ROOT_PATH}/hooks/{{hook_id}}",
        whole=True,
    ),
    SyntheticRecord(
        slug="a/match/listed-segment-then-no-parameter",
        operation_id="synthetic/delete-merged-branches",
        method=METHOD_DELETE,
        path=f"{ROOT_PATH}/merged_branches",
        whole=True,
    ),
    SyntheticRecord(
        slug="a/miss/delete-of-a-sub-resource",
        operation_id="synthetic/delete-hook-config",
        method=METHOD_DELETE,
        path=f"{ROOT_PATH}/hooks/{{hook_id}}/config",
    ),
    SyntheticRecord(
        slug="a/miss/get",
        operation_id="synthetic/get-hook",
        method=METHOD_GET,
        path=f"{ROOT_PATH}/hooks/{{hook_id}}",
    ),
    SyntheticRecord(
        slug="a/miss/two-parameters-after-a-listed-segment",
        operation_id="synthetic/delete-release-part",
        method=METHOD_DELETE,
        path=f"{ROOT_PATH}/releases/{{release_id}}/{{asset_id}}",
    ),
    # Arm (b).
    SyntheticRecord(
        slug="b/match",
        operation_id="synthetic/transfer",
        method=METHOD_POST,
        path=f"{ROOT_PATH}/transfer",
        whole=True,
    ),
    SyntheticRecord(
        slug="b/miss/delete-of-a-sub-resource-whose-id-holds-no-transfer",
        operation_id="synthetic/cancel-handover",
        method=METHOD_DELETE,
        path=f"{ROOT_PATH}/transfer/{{request_id}}",
    ),
    SyntheticRecord(
        slug="b/miss/get",
        operation_id="synthetic/get-transfer",
        method=METHOD_GET,
        path=f"{ROOT_PATH}/transfer",
    ),
    SyntheticRecord(
        slug="b/miss/not-under-the-root",
        operation_id="synthetic/transfer-organization",
        method=METHOD_POST,
        path="/orgs/{org}/transfer",
    ),
    # Arm (c): one match per gated member.
    SyntheticRecord(
        slug="c/match/one-member",
        operation_id="synthetic/update",
        method=METHOD_PATCH,
        path=ROOT_PATH,
        body=frozenset({MEMBER_VISIBILITY, MEMBER_DESCRIPTION}),
        members=(MEMBER_VISIBILITY,),
    ),
    SyntheticRecord(
        slug="c/match/one-key-per-member",
        operation_id="synthetic/update",
        method=METHOD_PATCH,
        path=ROOT_PATH,
        body=frozenset({MEMBER_VISIBILITY, MEMBER_PRIVATE, MEMBER_ARCHIVED, MEMBER_DESCRIPTION}),
        members=(MEMBER_VISIBILITY, MEMBER_PRIVATE, MEMBER_ARCHIVED),
    ),
    SyntheticRecord(
        slug="c/miss/delete-of-a-sub-resource",
        operation_id="synthetic/delete-hook-config",
        method=METHOD_DELETE,
        path=f"{ROOT_PATH}/hooks/{{hook_id}}/config",
        body=frozenset({MEMBER_DESCRIPTION}),
    ),
    SyntheticRecord(
        slug="c/miss/get",
        operation_id="synthetic/get",
        method=METHOD_GET,
        path=ROOT_PATH,
        body=frozenset({MEMBER_VISIBILITY}),
    ),
    SyntheticRecord(
        slug="c/miss/not-under-the-root",
        operation_id="synthetic/create-in-org",
        method=METHOD_POST,
        path="/orgs/{org}/repos",
        body=frozenset({MEMBER_VISIBILITY, MEMBER_PRIVATE}),
    ),
    # Arm (d).
    SyntheticRecord(
        slug="d/match",
        operation_id="synthetic/write-value",
        method=METHOD_PUT,
        path=f"{ROOT_PATH}/actions/secrets/{{secret_name}}",
        whole=True,
    ),
    SyntheticRecord(
        slug="d/miss/delete-of-a-sub-resource",
        operation_id="synthetic/delete-value",
        method=METHOD_DELETE,
        path=f"{ROOT_PATH}/actions/secrets/{{secret_name}}",
    ),
    SyntheticRecord(
        slug="d/miss/get",
        operation_id="synthetic/get-value",
        method=METHOD_GET,
        path=f"{ROOT_PATH}/actions/secrets/{{secret_name}}",
    ),
)


def synthetic_record_name(synthetic: SyntheticRecord) -> str:
    """The test id of an AC-4.1 case."""
    return synthetic.slug


def _rest_operation(*, synthetic: SyntheticRecord) -> Any:
    """``synthetic`` as a ``registry.RestOperation``, with no query or multi-segment parameter and no paging."""
    registry = fx.import_api_module(name=REGISTRY)
    transport = fx.import_api_module(name=TRANSPORT)
    return registry.RestOperation(
        operation_id=synthetic.operation_id,
        method=synthetic.method,
        path=synthetic.path,
        query_params=frozenset(),
        body_params=synthetic.body,
        multi_segment=frozenset(),
        paging=registry.Paging.NONE,
        item_key=None,
        api_version=transport.API_VERSION_DEFAULT,
        accept=transport.ACCEPT_JSON,
    )


@pytest.mark.parametrize(argnames="synthetic", argvalues=SYNTHETIC_RECORDS, ids=synthetic_record_name)
def test_the_pattern_judges_a_synthetic_record(synthetic: SyntheticRecord) -> None:
    """AC-4.1: ``destructive_matches`` gives each synthetic record exactly its keys: a match of each arm, one per
    branch of arm (a) and one per gated member of arm (c); nothing for a ``GET``, a ``DELETE`` of a sub-resource, a
    listed segment followed by two path parameters, or a record that is not under the root."""
    matched = destructive_matches(record=_rest_operation(synthetic=synthetic))

    assert matched == synthetic.expected(), f"{synthetic.slug}: matched {sorted(matched, key=_key_order)}"


def test_the_registry_holds_every_decided_match() -> None:
    """AC-4.1: over the REST records of ``registry.discover_families()``, the matches include every key of D4's GitHub
    Match column."""
    missing = sorted(D4_MATCHES - registry_matches(), key=_key_order)

    assert missing == [], f"D4 decides these keys, which the pattern does not match over the registry: {missing}"


def test_every_match_is_refused_or_allowed() -> None:
    """AC-4.2: every match over the registry has its ID in ``GATED_OPERATIONS``, or in ``DESTRUCTIVE_OPERATIONS`` with
    no members or, for a member key, with that member, or is a key of ``ALLOWED``; and every key of ``ALLOWED`` is a
    match. The failure names each uncovered match and each stale key."""
    call = _call_module()
    table = destructive_table(call=call)

    report = coverage(
        matches=registry_matches(), gated=getattr(call, ATTRIBUTE_GATED_OPERATIONS), table=table, allowed=ALLOWED
    )

    assert report == Coverage(uncovered=(), stale=()), report.describe()


def test_the_coverage_judgement_reports_each_fault() -> None:
    """AC-4.2: on a synthetic table, the judgement reports an uncovered whole-record key, a member key whose ID is in
    the table with other members, and an ``ALLOWED`` key that is no match, and none of the covered or allowed keys;
    its description names all three."""
    uncovered_record: Key = ("synthetic/delete-everything", None)
    member_outside: Key = ("synthetic/update", MEMBER_VISIBILITY)
    stale: Key = ("synthetic/no-longer-declared", MEMBER_ARCHIVED)
    matches = frozenset(
        {
            uncovered_record,
            member_outside,
            ("synthetic/update", MEMBER_PRIVATE),  # covered: the entry names this member
            ("synthetic/delete", None),  # covered: an entry without members
            ("synthetic/merge", None),  # covered: gated
            ("synthetic/archive-label", MEMBER_ARCHIVED),  # allowed
        }
    )
    table = {
        "synthetic/update": ClassEntry(reason=REASON_CHANGES_ACCESS, members=frozenset({MEMBER_PRIVATE})),
        "synthetic/delete": ClassEntry(reason=REASON_DELETES_THE_REPOSITORY),
    }
    gated: Dict[str, Optional[str]] = {"synthetic/merge": None}
    allowed: Dict[Key, str] = {
        ("synthetic/archive-label", MEMBER_ARCHIVED): "it archives one label",
        stale: "it is no longer declared",
    }

    report = coverage(matches=matches, gated=gated, table=table, allowed=allowed)

    assert report == Coverage(uncovered=(uncovered_record, member_outside), stale=(stale,)), report.describe()
    description = report.describe()
    unnamed = [key for key in (uncovered_record, member_outside, stale) if json.dumps(obj=list(key)) not in description]
    assert unnamed == [], f"the description names none of {unnamed}: {description}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-5.1 — the docs name the class
# ---------------------------------------------------------------------------------------------------------------------

#: The usage line of the entry script whose comment lines list what ``call`` refuses.
USAGE_CALL_LINE = "github_wrapper.py call issues/get"
COMMENT_MARK = "#"
REFUSED_WORD = "refused"
#: ``repos/delete`` as an ID, not the start of ``repos/delete-webhook`` or ``repos/delete-release``.
REPOS_DELETE_NAMED = re.compile(rf"{re.escape(OP_REPOS_DELETE)}(?![-\w])")


def usage_block(*, usage: str, start: str) -> str:
    """The comment lines that follow the usage line holding ``start``, each without its ``#`` and outer white space,
    joined by spaces; empty when no line holds ``start``."""
    lines = usage.splitlines()
    starts = [index for index, line in enumerate(lines) if start in line]
    if not starts:
        return ""
    block: List[str] = []
    for line in lines[starts[0] + 1 :]:
        text = line.strip()
        if not text.startswith(COMMENT_MARK):
            break
        block.append(text[len(COMMENT_MARK) :].strip())
    return " ".join(block)


def test_the_call_docstring_names_the_class() -> None:
    """AC-5.1: the module docstring of ``commands/call.py`` names ``DESTRUCTIVE_OPERATIONS`` and the marker
    exception's ``sff-test-`` prefix."""
    docstring = _call_module().__doc__ or ""

    missing = [text for text in (ATTRIBUTE_DESTRUCTIVE_OPERATIONS, EPHEMERAL_PREFIX) if text not in docstring]

    assert missing == [], f"commands/call.py's docstring does not name {missing}"


def test_the_usage_names_the_class_among_the_refusals(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-5.1: the entry script's usage block of ``call issues/get``, which says what ``call`` refuses, names
    ``repos/delete``."""
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)

    block = usage_block(usage=wrapper.__doc__ or "", start=USAGE_CALL_LINE)

    assert block, f"the usage of {fx.PRODUCT_SCRIPT} has no comment block after {USAGE_CALL_LINE!r}"
    assert REFUSED_WORD in block, f"the {USAGE_CALL_LINE!r} block says nothing is {REFUSED_WORD}: {block!r}"
    assert REPOS_DELETE_NAMED.search(block), f"the {USAGE_CALL_LINE!r} block names no {OP_REPOS_DELETE}: {block!r}"


# ---------------------------------------------------------------------------------------------------------------------
# Issue #187 AC-2.3 — a member given from a file is judged as one given with ``-f`` or ``-F``
# ---------------------------------------------------------------------------------------------------------------------

ISSUE_187 = "issue-187"
ISSUE_187_AC_2_3 = "AC-2.3"
OPTION_RAW_FIELD_FILE = "--raw-field-file"
OPTION_FIELD_FILE = "--field-file"
#: Each file option and the inline option whose text its file holds (issue #187 design D4), and its test id.
FILE_TWINS: Dict[str, str] = {OPTION_RAW_FIELD_FILE: OPTION_RAW_FIELD, OPTION_FIELD_FILE: OPTION_FIELD}
FILE_OPTION_SLUGS: Dict[str, str] = {OPTION_RAW_FIELD_FILE: "raw-field-file", OPTION_FIELD_FILE: "field-file"}
TEXT_ENCODING = "utf-8"
#: The directory under ``tmp_path`` a test writes its member files in, and each file's suffix.
MEMBER_FILES = "member-files"
MEMBER_FILE_SUFFIX = ".txt"
PARAM_ISSUE_NUMBER = "issue_number"
#: The required body member of ``repos/transfer`` and the value ``CLASS_CALL_ARGUMENTS`` gives it.
MEMBER_NEW_OWNER = "new_owner"
NEW_OWNER = "octocat"


@dataclass(frozen=True)
class FileMember:
    """A body member an issue #187 call gives from a file: ``option NAME=<path>``, the file holding ``text``."""

    option: str
    name: str
    text: str


@dataclass(frozen=True)
class FileMemberCall:
    """An issue #187 AC-2.3 call of the class: ``call <operation_id>`` with ``arguments``, then each of ``files``; the
    gated members the call gives, from a file or inline, are ``members``."""

    slug: str
    operation_id: str
    arguments: Tuple[str, ...]
    files: Tuple[FileMember, ...]
    members: Tuple[str, ...] = ()


def file_member_call_name(file_call: FileMemberCall) -> str:
    """The test id of an issue #187 AC-2.3 call."""
    return file_call.slug


def gated_member_file(*, option: str, member: str) -> FileMember:
    """``member`` given with the file option ``option``, its file holding the text ``MEMBER_VALUES`` gives the inline
    twin of ``option``."""
    return FileMember(option=option, name=member, text=MEMBER_VALUES[FILE_TWINS[option]][member])


def _file_member_calls() -> Tuple[FileMemberCall, ...]:
    """Every entry of ``CLASS`` with members, each gated member alone and all together, over both file options, as
    ``_member_cases`` gives them with ``-f`` and ``-F``; ``repos/update`` with ``visibility`` given with ``-f`` and
    ``private`` from a file; and two whole records whose required member comes from a file, ``repos/transfer``'s
    ``new_owner`` (``--raw-field-file``) and ``issues/set-labels``' ``labels`` (``--field-file``)."""
    sets = tuple(
        FileMemberCall(
            slug=f"{operation_id}/{MEMBER_SET_SEPARATOR.join(members)}/{FILE_OPTION_SLUGS[option]}",
            operation_id=operation_id,
            arguments=CLASS_CALL_ARGUMENTS[operation_id],
            files=tuple(gated_member_file(option=option, member=member) for member in members),
            members=members,
        )
        for operation_id, entry in CLASS.items()
        if entry.members
        for members in member_sets(members=entry.members)
        for option in FILE_TWINS
    )
    beside = FileMemberCall(
        slug=f"{OP_REPOS_UPDATE}/{MEMBER_VISIBILITY}-inline-and-{MEMBER_PRIVATE}-from-a-file",
        operation_id=OP_REPOS_UPDATE,
        arguments=(
            OPTION_RAW_FIELD,
            f"{MEMBER_VISIBILITY}{ASSIGNMENT_SEPARATOR}{MEMBER_VALUES[OPTION_RAW_FIELD][MEMBER_VISIBILITY]}",
        ),
        files=(gated_member_file(option=OPTION_RAW_FIELD_FILE, member=MEMBER_PRIVATE),),
        members=(MEMBER_PRIVATE, MEMBER_VISIBILITY),
    )
    whole = (
        FileMemberCall(
            slug=f"{OP_REPOS_TRANSFER}/{FILE_OPTION_SLUGS[OPTION_RAW_FIELD_FILE]}",
            operation_id=OP_REPOS_TRANSFER,
            arguments=(),
            files=(FileMember(option=OPTION_RAW_FIELD_FILE, name=MEMBER_NEW_OWNER, text=NEW_OWNER),),
        ),
        FileMemberCall(
            slug=f"{OP_ISSUES_SET_LABELS}/{FILE_OPTION_SLUGS[OPTION_FIELD_FILE]}",
            operation_id=OP_ISSUES_SET_LABELS,
            arguments=path_value(name=PARAM_ISSUE_NUMBER, value="5"),
            files=(
                FileMember(
                    option=OPTION_FIELD_FILE, name=MEMBER_LABELS, text=MEMBER_VALUES[OPTION_FIELD][MEMBER_LABELS]
                ),
            ),
        ),
    )
    return (*sets, beside, *whole)


FILE_MEMBER_CALLS = _file_member_calls()


@pytest.mark.parametrize(argnames="file_call", argvalues=FILE_MEMBER_CALLS, ids=file_member_call_name)
def test_a_member_from_a_file_is_refused_as_one_given_inline(
    file_call: FileMemberCall,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #187 AC-2.3 (design D4: ``--raw-field-file`` and ``--field-file`` append to the members ``-f`` and ``-F``
    share, which ``refuse_destructive`` reads): without the marker, ``repos/update`` given ``visibility``, ``private``
    or ``archived`` and ``issues/update`` given ``labels`` from a file, alone, together or beside a ``-f`` member, and
    ``repos/transfer`` and ``issues/set-labels`` with their required member from a file, each exit 2 with no request,
    and one ERROR record is AC-2.1's for the ID and the gated members given, as for the same call with ``-f`` or
    ``-F``."""
    set_marker(monkeypatch=monkeypatch, present=False)
    directory = tmp_path / MEMBER_FILES
    directory.mkdir()
    given: List[str] = []
    for member in file_call.files:
        path = directory / f"{member.name}{MEMBER_FILE_SUFFIX}"
        path.write_bytes(data=member.text.encode(encoding=TEXT_ENCODING))
        given.extend((member.option, f"{member.name}{ASSIGNMENT_SEPARATOR}{path}"))
    case = refusal_case(
        name=f"{ISSUE_187}/{ISSUE_187_AC_2_3}/exit-2/{file_call.slug}",
        argv=(CALL, file_call.operation_id, *file_call.arguments, *given),
        patterns=refusal_patterns(operation_id=file_call.operation_id, members=file_call.members),
    )
    run_refusal(case=case, tmp_path=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
