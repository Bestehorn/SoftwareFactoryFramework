"""The read-only verifier (issue #99, design.md D8; requirements AC-7.1 to AC-7.3).

``cdk/verify.py`` ``verify_entry`` is given one entry and a fake boto3 session over one fake account (Testing Strategy
"Fakes"). The session's ``client(service_name=...)`` gives CodeBuild, IAM and CloudWatch Logs clients whose every call
is recorded in one journal and answered from the account's state: ``batch_get_projects`` lists the project only under
its own name in ``names``, ``list_source_credentials`` the credentials, ``get_role`` the role only under its own
``RoleName`` (else ``NoSuchEntity``), and ``describe_log_groups`` the groups under its ``logGroupNamePrefix``. A chosen
call answers a ``ClientError`` instead, and a call of any other operation is recorded and refused. No network, no CLI,
no jsii.

Proven: the account as AC-4.2 to AC-4.6 deploy it passes, as do the variants D8 reads as equal, and the verifier makes
D8's four read calls on the entry's names and no other call (AC-7.1); each single deviation AC-7.1 names, and each
refused call, yields exactly its mismatch while every check still runs (AC-7.1); three deviations give one
``VerificationError`` listing all three in its ``details`` and its message, naming the entry (AC-7.2); with a wrong
filter group, and on success, the webhook's sentinel ``url``, ``payloadUrl`` and ``secret`` reach neither the raised
error's text nor its ``details`` nor any log record at DEBUG (AC-7.3).

Proven of the shapes D8 reads beyond the deployed one (AC-7.1): a trust giving a single value as a list of one, or its
statement as one object (in a dict or in URL-encoded text), passes, while a list holding AC-4.2's value beside another,
in either order, is that field's one mismatch, as is a field of a one-object statement that differs; a trust that is no
policy document (text that is not JSON, the JSON of a list, no document) is one mismatch; filter groups not shaped as
lists of filter objects are one mismatch that shows none of the webhook's sentinels (AC-7.3).

Oracles (Testing Strategy "Oracles"): every name, ARN, number and the filter group are literals written here as AC-4.2
to AC-4.6 and the glossary spell them; nothing comes from ``cdk/settings.py``. A mismatch is one string of the error's
``details``, which D8 makes the list of mismatches. A mismatch reports a deviation when it names the check, case
aside, by one of the deviation's spellings (the API field D8's table compares, or its plain words; a refused call by
its error code), and holds every expected and found value the deviation lists (D8: "naming the check, the expected and
the found value").

Every test asserts that the part of the fake account it changes exists before changing it, and that the error's
``details`` is a list of strings before reading it.

Run: ``python scripts/run_tests.py test/cdk/test_verify.py``.
"""

from __future__ import annotations

import copy
import itertools
import json
import logging
import re
import urllib.parse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Union

import pytest
from botocore.exceptions import ClientError

from cdk.accounts import AccountEntry
from cdk.errors import VerificationError
from cdk.verify import verify_entry

# The entry the verifier checks, and the names and values AC-4.2 to AC-4.6 give its resources.
ENTRY_NAME = "dev"
ACCOUNT_ID = "111111111111"
PROFILE = "sff-dev"
REGION = "eu-central-1"
ENTRY = AccountEntry(name=ENTRY_NAME, account_id=ACCOUNT_ID, profile=PROFILE, region=REGION)
PROJECT_NAME = "sff-github-actions-runner-dev"
PROJECT_ARN = "arn:aws:codebuild:eu-central-1:111111111111:project/sff-github-actions-runner-dev"
ROLE_NAME = "sff-codebuild-runner-role-dev"
ROLE_ARN = "arn:aws:iam::111111111111:role/sff-codebuild-runner-role-dev"
LOG_GROUP_NAME = "/aws/codebuild/sff-github-actions-runner-dev"
CONCURRENT_BUILD_LIMIT = 4
BUILD_TIMEOUT_MINUTES = 120
QUEUED_TIMEOUT_MINUTES = 30
#: AC-4.4's "one year": CloudWatch Logs' 365 days (the API's allowed values hold 365, then 400 for 13 months).
LOG_RETENTION_DAYS = 365
GITHUB_SERVER_TYPE = "GITHUB"
PERSONAL_ACCESS_TOKEN_AUTH = "PERSONAL_ACCESS_TOKEN"
CODEBUILD_PRINCIPAL = "codebuild.amazonaws.com"
ASSUME_ROLE_ACTION = "sts:AssumeRole"
ALLOW = "Allow"
POLICY_VERSION = "2012-10-17"
#: The filter group (glossary): type and pattern, in order.
THE_FILTER_GROUP = (
    ("EVENT", "WORKFLOW_JOB_QUEUED"),
    ("ACTOR_ACCOUNT_ID", "^35574067$"),
    ("WORKFLOW_NAME", "^client-contract$"),
)

# The values a deviation puts in place of AC-4's.
OTHER_ROLE_ARN = "arn:aws:iam::111111111111:role/sff-other-role"
OTHER_PROJECT_ARN = "arn:aws:codebuild:eu-central-1:111111111111:project/sff-other-project"
OTHER_ACCOUNT_ID = "999999999999"
OTHER_ACTOR_PATTERN = "^12345678$"
OTHER_PRINCIPAL = "ec2.amazonaws.com"
OTHER_STATEMENT_PRINCIPAL = "lambda.amazonaws.com"
OTHER_ACTION = "sts:TagSession"
DENY = "Deny"
OTHER_AUTH_TYPE = "OAUTH"
OTHER_CONCURRENT_BUILD_LIMIT = 17
OTHER_BUILD_TIMEOUT_MINUTES = 95
OTHER_QUEUED_TIMEOUT_MINUTES = 47
OTHER_LOG_RETENTION_DAYS = 731
LONGER_LOG_GROUP_NAME = "/aws/codebuild/sff-github-actions-runner-dev-archive"
WRONG_ACTOR_GROUP = (
    ("EVENT", "WORKFLOW_JOB_QUEUED"),
    ("ACTOR_ACCOUNT_ID", OTHER_ACTOR_PATTERN),
    ("WORKFLOW_NAME", "^client-contract$"),
)
#: The group the CDK L2 renders before D5's override (D0.5): the event alone.
EVENT_ONLY_GROUP = (("EVENT", "WORKFLOW_JOB_QUEUED"),)

# AC-7.3's sentinels: the webhook's three values, and the distinctive part of each URL.
URL_SENTINEL_PART = "urlSentinel4f9e1b"
SENTINEL_URL = "https://api.github.com/repos/Bestehorn/SoftwareFactoryFramework/hooks/urlSentinel4f9e1b"
PAYLOAD_URL_SENTINEL_PART = "payloadSentinel7c2d5a"
SENTINEL_PAYLOAD_URL = "https://codebuild.eu-central-1.amazonaws.com/webhooks?t=payloadSentinel7c2d5a&v=1"
SENTINEL_SIGNING_VALUE = "signingSentinel3b8e6f"
WEBHOOK_SENTINELS = (
    SENTINEL_URL,
    URL_SENTINEL_PART,
    SENTINEL_PAYLOAD_URL,
    PAYLOAD_URL_SENTINEL_PART,
    SENTINEL_SIGNING_VALUE,
)

# The services and operations D8 calls, and the API names a ClientError carries.
CODEBUILD = "codebuild"
IAM = "iam"
LOGS = "logs"
BATCH_GET_PROJECTS = "batch_get_projects"
LIST_SOURCE_CREDENTIALS = "list_source_credentials"
GET_ROLE = "get_role"
DESCRIBE_LOG_GROUPS = "describe_log_groups"
READ_OPERATIONS = frozenset(
    {
        (CODEBUILD, BATCH_GET_PROJECTS),
        (CODEBUILD, LIST_SOURCE_CREDENTIALS),
        (IAM, GET_ROLE),
        (LOGS, DESCRIBE_LOG_GROUPS),
    }
)
OPERATION_NAMES = {
    BATCH_GET_PROJECTS: "BatchGetProjects",
    LIST_SOURCE_CREDENTIALS: "ListSourceCredentials",
    GET_ROLE: "GetRole",
    DESCRIBE_LOG_GROUPS: "DescribeLogGroups",
}
NO_SUCH_ENTITY = "NoSuchEntity"
ACCESS_DENIED_EXCEPTION = "AccessDeniedException"
IAM_ACCESS_DENIED = "AccessDenied"

# The API's JSON fields (D0.9; boto3's CodeBuild, IAM and CloudWatch Logs responses).
NAMES_ARGUMENT = "names"
PROJECTS_FIELD = "projects"
PROJECTS_NOT_FOUND_FIELD = "projectsNotFound"
NAME_FIELD = "name"
ARN_FIELD = "arn"
SERVICE_ROLE_FIELD = "serviceRole"
CONCURRENT_BUILD_LIMIT_FIELD = "concurrentBuildLimit"
TIMEOUT_FIELD = "timeoutInMinutes"
QUEUED_TIMEOUT_FIELD = "queuedTimeoutInMinutes"
WEBHOOK_FIELD = "webhook"
URL_FIELD = "url"
PAYLOAD_URL_FIELD = "payloadUrl"
#: The webhook's ``secret`` field (CodeBuild ``Webhook``).
WEBHOOK_SIGNING_FIELD = "secret"
FILTER_GROUPS_FIELD = "filterGroups"
BUILD_TYPE_FIELD = "buildType"
FILTER_TYPE_FIELD = "type"
PATTERN_FIELD = "pattern"
EXCLUDE_FIELD = "excludeMatchedPattern"
SOURCE_CREDENTIALS_INFOS_FIELD = "sourceCredentialsInfos"
SERVER_TYPE_FIELD = "serverType"
AUTH_TYPE_FIELD = "authType"
ROLE_FIELD = "Role"
ROLE_NAME_FIELD = "RoleName"
ROLE_ARN_FIELD = "Arn"
ASSUME_ROLE_POLICY_DOCUMENT_FIELD = "AssumeRolePolicyDocument"
VERSION_FIELD = "Version"
STATEMENT_FIELD = "Statement"
EFFECT_FIELD = "Effect"
PRINCIPAL_FIELD = "Principal"
SERVICE_PRINCIPAL_FIELD = "Service"
ACTION_FIELD = "Action"
CONDITION_FIELD = "Condition"
STRING_EQUALS = "StringEquals"
ARN_LIKE = "ArnLike"
SOURCE_ACCOUNT_CONDITION = "aws:SourceAccount"
SOURCE_ARN_CONDITION = "aws:SourceArn"
LOG_GROUP_NAME_PREFIX_ARGUMENT = "logGroupNamePrefix"
LOG_GROUPS_FIELD = "logGroups"
LOG_GROUP_NAME_FIELD = "logGroupName"
RETENTION_FIELD = "retentionInDays"
ERROR_FIELD = "Error"
CODE_FIELD = "Code"
MESSAGE_FIELD = "Message"

# The fake account's state: one section per call, and the error code each operation answers instead (None: none).
PROJECT_SECTION = "project"
CREDENTIALS_SECTION = "credentials"
ROLE_SECTION = "role"
LOG_GROUPS_SECTION = "log_groups"
FAILURES_SECTION = "failures"

#: What the error carries its mismatches in (D1, D8).
DETAILS_ATTRIBUTE = "details"
#: The entry's name as a word of its own, not the ``-dev`` ending of a resource name (D8: the error names the entry).
ENTRY_IN_MESSAGE = re.compile(pattern=rf"(?<![\w-]){re.escape(pattern=ENTRY_NAME)}(?![\w-])")

#: A change's value that removes the key instead of setting it.
REMOVED = object()

PathKey = Union[str, int]


@dataclass(frozen=True)
class Change:
    """Set the value at ``path`` of the fake account's state to ``value``; ``REMOVED`` removes the key instead."""

    path: tuple[PathKey, ...]
    value: Any


@dataclass(frozen=True)
class Deviation:
    """One way the account differs from AC-4's, and how its mismatch reads: it names the check by one of ``names``
    (case aside) and holds every one of ``holds``."""

    label: str
    change: Change
    names: tuple[str, ...]
    holds: tuple[str, ...] = ()


@dataclass(frozen=True)
class RecordedCall:
    """One call a fake client received: its service, its operation and its keyword arguments."""

    service: str
    operation: str
    arguments: dict[str, Any]


def refusal(*, operation: str, code: str) -> ClientError:
    """The ``ClientError`` boto3 raises when ``operation`` is answered with the error ``code``."""
    return ClientError(
        error_response={
            ERROR_FIELD: {CODE_FIELD: code, MESSAGE_FIELD: f"The fake account refuses {OPERATION_NAMES[operation]}."}
        },
        operation_name=OPERATION_NAMES[operation],
    )


class FakeClient:
    """A boto3 client of one service: every attribute is an operation that takes keyword arguments only, as boto3's
    do, and hands the call to the session."""

    def __init__(self, *, service: str, session: FakeSession) -> None:
        self.service = service
        self.session = session

    def __getattr__(self, operation: str) -> Callable[..., Any]:
        if operation.startswith("_"):
            raise AttributeError(operation)

        def call(**arguments: Any) -> Any:
            return self.session.answer(service=self.service, operation=operation, arguments=arguments)

        return call


class FakeSession:
    """A boto3 session over one fake account: ``client(service_name=...)`` gives a ``FakeClient``; every call is
    recorded in ``journal`` and answered from ``state``."""

    def __init__(self, *, state: Mapping[str, Any]) -> None:
        self.state = copy.deepcopy(x=dict(state))
        self.journal: list[RecordedCall] = []

    def client(self, service_name: str, **options: Any) -> FakeClient:
        return FakeClient(service=service_name, session=self)

    def answer(self, *, service: str, operation: str, arguments: Mapping[str, Any]) -> Any:
        """Record the call, then answer it: a refused operation raises its ``ClientError``, an unknown one fails."""
        self.journal.append(
            RecordedCall(service=service, operation=operation, arguments=copy.deepcopy(x=dict(arguments)))
        )
        responder = self.responders().get((service, operation))
        if responder is None:
            raise AssertionError(f"the fake account answers no {service}.{operation} (D8 makes four read calls)")
        code = self.state[FAILURES_SECTION][operation]
        if code is not None:
            raise refusal(operation=operation, code=code)
        return copy.deepcopy(x=responder(arguments=arguments))

    def responders(self) -> dict[tuple[str, str], Callable[..., dict[str, Any]]]:
        return {
            (CODEBUILD, BATCH_GET_PROJECTS): self.batch_get_projects,
            (CODEBUILD, LIST_SOURCE_CREDENTIALS): self.list_source_credentials,
            (IAM, GET_ROLE): self.get_role,
            (LOGS, DESCRIBE_LOG_GROUPS): self.describe_log_groups,
        }

    def batch_get_projects(self, *, arguments: Mapping[str, Any]) -> dict[str, Any]:
        names = list(arguments.get(NAMES_ARGUMENT, []))
        project = self.state[PROJECT_SECTION]
        found = [project] if project is not None and project[NAME_FIELD] in names else []
        missing = [name for name in names if not any(listed[NAME_FIELD] == name for listed in found)]
        return {PROJECTS_FIELD: found, PROJECTS_NOT_FOUND_FIELD: missing}

    def list_source_credentials(self, *, arguments: Mapping[str, Any]) -> dict[str, Any]:
        return {SOURCE_CREDENTIALS_INFOS_FIELD: self.state[CREDENTIALS_SECTION]}

    def get_role(self, *, arguments: Mapping[str, Any]) -> dict[str, Any]:
        role = self.state[ROLE_SECTION]
        if role is None or role[ROLE_NAME_FIELD] != arguments.get(ROLE_NAME_FIELD):
            raise refusal(operation=GET_ROLE, code=NO_SUCH_ENTITY)
        return {ROLE_FIELD: role}

    def describe_log_groups(self, *, arguments: Mapping[str, Any]) -> dict[str, Any]:
        prefix = arguments.get(LOG_GROUP_NAME_PREFIX_ARGUMENT, "")
        groups = self.state[LOG_GROUPS_SECTION]
        return {LOG_GROUPS_FIELD: [group for group in groups if group[LOG_GROUP_NAME_FIELD].startswith(prefix)]}


def webhook_filters(*, group: Sequence[tuple[str, str]]) -> list[dict[str, Any]]:
    """A webhook filter group as CodeBuild returns it: each filter's type, pattern and ``excludeMatchedPattern``."""
    return [{FILTER_TYPE_FIELD: kind, PATTERN_FIELD: pattern, EXCLUDE_FIELD: False} for kind, pattern in group]


def github_credential() -> dict[str, Any]:
    return {
        ARN_FIELD: "arn:aws:codebuild:eu-central-1:111111111111:token/github",
        SERVER_TYPE_FIELD: GITHUB_SERVER_TYPE,
        AUTH_TYPE_FIELD: PERSONAL_ACCESS_TOKEN_AUTH,
    }


def bitbucket_credential() -> dict[str, Any]:
    return {
        ARN_FIELD: "arn:aws:codebuild:eu-central-1:111111111111:token/bitbucket",
        SERVER_TYPE_FIELD: "BITBUCKET",
        AUTH_TYPE_FIELD: "BASIC_AUTH",
    }


def trust_statement() -> dict[str, Any]:
    """AC-4.2's one trust statement, as IAM returns it for the role (plan §11 "Trust policy" without its ``Sid``)."""
    return {
        EFFECT_FIELD: ALLOW,
        PRINCIPAL_FIELD: {SERVICE_PRINCIPAL_FIELD: CODEBUILD_PRINCIPAL},
        ACTION_FIELD: ASSUME_ROLE_ACTION,
        CONDITION_FIELD: {
            STRING_EQUALS: {SOURCE_ACCOUNT_CONDITION: ACCOUNT_ID},
            ARN_LIKE: {SOURCE_ARN_CONDITION: PROJECT_ARN},
        },
    }


def trust_document() -> dict[str, Any]:
    return {VERSION_FIELD: POLICY_VERSION, STATEMENT_FIELD: [trust_statement()]}


def other_statement() -> dict[str, Any]:
    """A second trust statement, for another service."""
    return {
        EFFECT_FIELD: ALLOW,
        PRINCIPAL_FIELD: {SERVICE_PRINCIPAL_FIELD: OTHER_STATEMENT_PRINCIPAL},
        ACTION_FIELD: ASSUME_ROLE_ACTION,
    }


def log_group(*, name: str) -> dict[str, Any]:
    return {
        LOG_GROUP_NAME_FIELD: name,
        RETENTION_FIELD: LOG_RETENTION_DAYS,
        ARN_FIELD: f"arn:aws:logs:eu-central-1:111111111111:log-group:{name}:*",
    }


def matching_state() -> dict[str, Any]:
    """The fake account as AC-4.2 to AC-4.6 deploy it for ``ENTRY``, its webhook holding AC-7.3's sentinels."""
    return {
        PROJECT_SECTION: {
            NAME_FIELD: PROJECT_NAME,
            ARN_FIELD: PROJECT_ARN,
            SERVICE_ROLE_FIELD: ROLE_ARN,
            CONCURRENT_BUILD_LIMIT_FIELD: CONCURRENT_BUILD_LIMIT,
            TIMEOUT_FIELD: BUILD_TIMEOUT_MINUTES,
            QUEUED_TIMEOUT_FIELD: QUEUED_TIMEOUT_MINUTES,
            WEBHOOK_FIELD: {
                URL_FIELD: SENTINEL_URL,
                PAYLOAD_URL_FIELD: SENTINEL_PAYLOAD_URL,
                WEBHOOK_SIGNING_FIELD: SENTINEL_SIGNING_VALUE,
                FILTER_GROUPS_FIELD: [webhook_filters(group=THE_FILTER_GROUP)],
                BUILD_TYPE_FIELD: "BUILD",
            },
        },
        CREDENTIALS_SECTION: [github_credential()],
        ROLE_SECTION: {
            ROLE_NAME_FIELD: ROLE_NAME,
            ROLE_ARN_FIELD: ROLE_ARN,
            ASSUME_ROLE_POLICY_DOCUMENT_FIELD: trust_document(),
        },
        LOG_GROUPS_SECTION: [log_group(name=LOG_GROUP_NAME)],
        FAILURES_SECTION: dict.fromkeys(OPERATION_NAMES),
    }


def holds_key(*, container: Any, key: PathKey) -> bool:
    if isinstance(container, Mapping):
        return key in container
    if isinstance(container, list) and isinstance(key, int):
        return 0 <= key < len(container)
    return False


def apply_changes(*, state: Mapping[str, Any], changes: Sequence[Change]) -> dict[str, Any]:
    """A copy of ``state`` with every change applied, asserting first that each changed part exists."""
    result = copy.deepcopy(x=dict(state))
    for change in changes:
        *parents, last = change.path
        container: Any = result
        for depth, key in enumerate(parents):
            assert holds_key(container=container, key=key), f"the fake account has no {change.path[: depth + 1]}"
            container = container[key]
        assert holds_key(container=container, key=last), f"the fake account has no {change.path}"
        if change.value is REMOVED:
            del container[last]
        else:
            container[last] = copy.deepcopy(x=change.value)
    return result


def call_key(*, service: str, operation: str, arguments: Mapping[str, Any]) -> tuple[str, str, str]:
    """A call as a comparable value; a tuple argument reads as the list it is in JSON."""
    return service, operation, json.dumps(obj=dict(arguments), sort_keys=True, default=repr)


def recorded_calls(*, session: FakeSession) -> set[tuple[str, str, str]]:
    return {
        call_key(service=call.service, operation=call.operation, arguments=call.arguments) for call in session.journal
    }


def assert_every_check_ran(*, session: FakeSession) -> None:
    """D8's four read operations were each called, and no other operation was (AC-7.1: read-only calls)."""
    called = {(call.service, call.operation) for call in session.journal}
    unexpected = sorted(called - READ_OPERATIONS)
    missing = sorted(READ_OPERATIONS - called)
    assert not unexpected, f"the verifier called {unexpected}, beyond D8's read-only calls"
    assert not missing, f"the verifier did not call {missing}: not every check ran"


def raised_mismatches(*, session: FakeSession) -> tuple[BaseException, list[str]]:
    """The ``VerificationError`` ``verify_entry`` raises for ``ENTRY``, and its mismatches (D8: its ``details``)."""
    with pytest.raises(expected_exception=VerificationError) as raised:
        verify_entry(session=session, entry=ENTRY)
    details = getattr(raised.value, DETAILS_ATTRIBUTE, None)
    assert isinstance(details, (list, tuple)), f"the error's details are {details!r}, not the list of mismatches"
    assert all(isinstance(mismatch, str) for mismatch in details), f"a mismatch of {details!r} is not a string"
    return raised.value, list(details)


def satisfies(*, mismatch: str, deviation: Deviation) -> bool:
    """The mismatch names the deviation's check by one of its spellings, and holds every value it lists."""
    lowered = mismatch.lower()
    names_the_check = any(name.lower() in lowered for name in deviation.names)
    return names_the_check and all(value in mismatch for value in deviation.holds)


def matches_one_to_one(*, mismatches: Sequence[str], deviations: Sequence[Deviation]) -> bool:
    """Some ordering of ``mismatches`` reports each deviation with a mismatch of its own."""
    return any(
        all(satisfies(mismatch=mismatch, deviation=deviation) for mismatch, deviation in zip(ordering, deviations))
        for ordering in itertools.permutations(mismatches)
    )


def error_texts(*, error: BaseException) -> list[str]:
    """Every rendering of the raised error: its text, its ``repr``, its arguments and its ``details``."""
    return [str(error), repr(error), repr(error.args), repr(getattr(error, DETAILS_ATTRIBUTE, None))]


def record_texts(*, records: Sequence[logging.LogRecord]) -> list[str]:
    """Each record's formatted line (with any exception and stack), and its raw ``msg`` and ``args``."""
    formatter = logging.Formatter()
    return [
        text for record in records for text in (formatter.format(record=record), repr(record.msg), repr(record.args))
    ]


def leaks(*, texts: Sequence[str]) -> list[str]:
    """The sentinels of the webhook that occur in any of ``texts``."""
    return sorted({sentinel for sentinel in WEBHOOK_SENTINELS for text in texts if sentinel in text})


# Paths into the fake account's state.
PROJECT_PATH: tuple[PathKey, ...] = (PROJECT_SECTION,)
WEBHOOK_PATH: tuple[PathKey, ...] = (PROJECT_SECTION, WEBHOOK_FIELD)
FILTER_GROUPS_PATH: tuple[PathKey, ...] = (*WEBHOOK_PATH, FILTER_GROUPS_FIELD)
STATEMENT_PATH: tuple[PathKey, ...] = (ROLE_SECTION, ASSUME_ROLE_POLICY_DOCUMENT_FIELD, STATEMENT_FIELD)
TRUST_STATEMENT_PATH: tuple[PathKey, ...] = (*STATEMENT_PATH, 0)
CONDITION_PATH: tuple[PathKey, ...] = (*TRUST_STATEMENT_PATH, CONDITION_FIELD)
LOG_GROUP_PATH: tuple[PathKey, ...] = (LOG_GROUPS_SECTION, 0)

# How a mismatch names each check (the API field D8 compares, or its plain words).
PROJECT_NAMES = ("project",)
SERVICE_ROLE_NAMES = (SERVICE_ROLE_FIELD, "service role")
CONCURRENT_NAMES = (CONCURRENT_BUILD_LIMIT_FIELD, "concurrent")
BUILD_TIMEOUT_NAMES = (TIMEOUT_FIELD, "timeout")
QUEUED_TIMEOUT_NAMES = (QUEUED_TIMEOUT_FIELD, "queued")
FILTER_GROUP_NAMES = (FILTER_GROUPS_FIELD, "filter group")
URL_NAMES = (URL_FIELD,)
CREDENTIAL_NAMES = ("sourceCredentials", "source_credentials", "source credential", SERVER_TYPE_FIELD)
AUTH_TYPE_NAMES = (AUTH_TYPE_FIELD, "auth type")
TRUST_NAMES = (ASSUME_ROLE_POLICY_DOCUMENT_FIELD, "trust")
LOG_GROUP_NAMES = ("logGroup", "log_group", "log group")
RETENTION_NAMES = (RETENTION_FIELD, "retention")

# AC-7.1's deviations, one per sentence part, and a refusal of each call (D8: a ClientError is named by its code).
PROJECT_MISSING = Deviation(
    label="project-missing", change=Change(path=PROJECT_PATH, value=None), names=PROJECT_NAMES, holds=(PROJECT_NAME,)
)
SERVICE_ROLE_OTHER = Deviation(
    label="service-role-of-another-role",
    change=Change(path=(*PROJECT_PATH, SERVICE_ROLE_FIELD), value=OTHER_ROLE_ARN),
    names=SERVICE_ROLE_NAMES,
    holds=(ROLE_ARN, OTHER_ROLE_ARN),
)
CONCURRENT_LIMIT_OTHER = Deviation(
    label="concurrent-build-limit-differs",
    change=Change(path=(*PROJECT_PATH, CONCURRENT_BUILD_LIMIT_FIELD), value=OTHER_CONCURRENT_BUILD_LIMIT),
    names=CONCURRENT_NAMES,
    holds=(str(CONCURRENT_BUILD_LIMIT), str(OTHER_CONCURRENT_BUILD_LIMIT)),
)
CONCURRENT_LIMIT_ABSENT = Deviation(
    label="concurrent-build-limit-absent",
    change=Change(path=(*PROJECT_PATH, CONCURRENT_BUILD_LIMIT_FIELD), value=REMOVED),
    names=CONCURRENT_NAMES,
    holds=(str(CONCURRENT_BUILD_LIMIT),),
)
BUILD_TIMEOUT_OTHER = Deviation(
    label="build-timeout-differs",
    change=Change(path=(*PROJECT_PATH, TIMEOUT_FIELD), value=OTHER_BUILD_TIMEOUT_MINUTES),
    names=BUILD_TIMEOUT_NAMES,
    holds=(str(BUILD_TIMEOUT_MINUTES), str(OTHER_BUILD_TIMEOUT_MINUTES)),
)
QUEUED_TIMEOUT_OTHER = Deviation(
    label="queued-timeout-differs",
    change=Change(path=(*PROJECT_PATH, QUEUED_TIMEOUT_FIELD), value=OTHER_QUEUED_TIMEOUT_MINUTES),
    names=QUEUED_TIMEOUT_NAMES,
    holds=(str(QUEUED_TIMEOUT_MINUTES), str(OTHER_QUEUED_TIMEOUT_MINUTES)),
)
WRONG_ACTOR = Deviation(
    label="filter-group-of-another-actor",
    change=Change(path=FILTER_GROUPS_PATH, value=[webhook_filters(group=WRONG_ACTOR_GROUP)]),
    names=FILTER_GROUP_NAMES,
    holds=("^35574067$", OTHER_ACTOR_PATTERN),
)
EVENT_ONLY = Deviation(
    label="filter-group-of-the-event-alone",
    change=Change(path=FILTER_GROUPS_PATH, value=[webhook_filters(group=EVENT_ONLY_GROUP)]),
    names=FILTER_GROUP_NAMES,
    holds=("^35574067$",),
)
SECOND_FILTER_GROUP = Deviation(
    label="a-second-filter-group",
    change=Change(
        path=FILTER_GROUPS_PATH,
        value=[webhook_filters(group=THE_FILTER_GROUP), webhook_filters(group=EVENT_ONLY_GROUP)],
    ),
    names=FILTER_GROUP_NAMES,
)
EXCLUDING_FILTER = Deviation(
    label="filter-excluding-its-match",
    change=Change(path=(*FILTER_GROUPS_PATH, 0, 1, EXCLUDE_FIELD), value=True),
    names=FILTER_GROUP_NAMES,
)
NO_URL = Deviation(
    label="webhook-without-url", change=Change(path=(*WEBHOOK_PATH, URL_FIELD), value=REMOVED), names=URL_NAMES
)
NO_GITHUB_CREDENTIAL = Deviation(
    label="no-github-credential",
    change=Change(path=(CREDENTIALS_SECTION,), value=[bitbucket_credential()]),
    names=CREDENTIAL_NAMES,
    holds=(GITHUB_SERVER_TYPE,),
)
NO_CREDENTIAL = Deviation(
    label="no-credential",
    change=Change(path=(CREDENTIALS_SECTION,), value=[]),
    names=CREDENTIAL_NAMES,
    holds=(GITHUB_SERVER_TYPE,),
)
TWO_GITHUB_CREDENTIALS = Deviation(
    label="two-github-credentials",
    change=Change(path=(CREDENTIALS_SECTION,), value=[github_credential(), github_credential()]),
    names=CREDENTIAL_NAMES,
    holds=(GITHUB_SERVER_TYPE,),
)
OAUTH_CREDENTIAL = Deviation(
    label="github-credential-of-another-auth-type",
    change=Change(path=(CREDENTIALS_SECTION, 0, AUTH_TYPE_FIELD), value=OTHER_AUTH_TYPE),
    names=AUTH_TYPE_NAMES,
    holds=(PERSONAL_ACCESS_TOKEN_AUTH, OTHER_AUTH_TYPE),
)
ROLE_MISSING = Deviation(label="role-missing", change=Change(path=(ROLE_SECTION,), value=None), names=(NO_SUCH_ENTITY,))
TRUST_OTHER_PRINCIPAL = Deviation(
    label="trust-of-another-service",
    change=Change(path=(*TRUST_STATEMENT_PATH, PRINCIPAL_FIELD, SERVICE_PRINCIPAL_FIELD), value=OTHER_PRINCIPAL),
    names=TRUST_NAMES,
    holds=(CODEBUILD_PRINCIPAL, OTHER_PRINCIPAL),
)
TRUST_DENY = Deviation(
    label="trust-denying",
    change=Change(path=(*TRUST_STATEMENT_PATH, EFFECT_FIELD), value=DENY),
    names=TRUST_NAMES,
    holds=(ALLOW, DENY),
)
TRUST_OTHER_ACTION = Deviation(
    label="trust-of-another-action",
    change=Change(path=(*TRUST_STATEMENT_PATH, ACTION_FIELD), value=OTHER_ACTION),
    names=TRUST_NAMES,
    holds=(ASSUME_ROLE_ACTION, OTHER_ACTION),
)
TRUST_OTHER_ACCOUNT = Deviation(
    label="trust-of-another-source-account",
    change=Change(path=(*CONDITION_PATH, STRING_EQUALS, SOURCE_ACCOUNT_CONDITION), value=OTHER_ACCOUNT_ID),
    names=TRUST_NAMES,
    holds=(ACCOUNT_ID, OTHER_ACCOUNT_ID),
)
TRUST_OTHER_PROJECT = Deviation(
    label="trust-of-another-source-project",
    change=Change(path=(*CONDITION_PATH, ARN_LIKE, SOURCE_ARN_CONDITION), value=OTHER_PROJECT_ARN),
    names=TRUST_NAMES,
    holds=(PROJECT_ARN, OTHER_PROJECT_ARN),
)
TRUST_ARN_UNDER_STRING_EQUALS = Deviation(
    label="trust-source-arn-not-under-arn-like",
    change=Change(
        path=CONDITION_PATH,
        value={STRING_EQUALS: {SOURCE_ACCOUNT_CONDITION: ACCOUNT_ID, SOURCE_ARN_CONDITION: PROJECT_ARN}},
    ),
    names=TRUST_NAMES,
    holds=(PROJECT_ARN,),
)
TRUST_WITHOUT_SOURCE_ARN = Deviation(
    label="trust-without-source-arn",
    change=Change(path=(*CONDITION_PATH, ARN_LIKE), value=REMOVED),
    names=TRUST_NAMES,
    holds=(PROJECT_ARN,),
)
TRUST_SECOND_STATEMENT = Deviation(
    label="trust-of-two-statements",
    change=Change(path=STATEMENT_PATH, value=[trust_statement(), other_statement()]),
    names=TRUST_NAMES,
)
NO_LOG_GROUP = Deviation(
    label="log-group-missing",
    change=Change(path=(LOG_GROUPS_SECTION,), value=[]),
    names=LOG_GROUP_NAMES,
    holds=(LOG_GROUP_NAME,),
)
ONLY_A_LONGER_LOG_GROUP = Deviation(
    label="only-a-log-group-sharing-the-prefix",
    change=Change(path=(LOG_GROUPS_SECTION,), value=[log_group(name=LONGER_LOG_GROUP_NAME)]),
    names=LOG_GROUP_NAMES,
    holds=(LOG_GROUP_NAME,),
)
RETENTION_OTHER = Deviation(
    label="log-retention-differs",
    change=Change(path=(*LOG_GROUP_PATH, RETENTION_FIELD), value=OTHER_LOG_RETENTION_DAYS),
    names=RETENTION_NAMES,
    holds=(str(LOG_RETENTION_DAYS), str(OTHER_LOG_RETENTION_DAYS)),
)
RETENTION_ABSENT = Deviation(
    label="log-retention-absent",
    change=Change(path=(*LOG_GROUP_PATH, RETENTION_FIELD), value=REMOVED),
    names=RETENTION_NAMES,
    holds=(str(LOG_RETENTION_DAYS),),
)
PROJECTS_REFUSED = Deviation(
    label="batch-get-projects-refused",
    change=Change(path=(FAILURES_SECTION, BATCH_GET_PROJECTS), value=ACCESS_DENIED_EXCEPTION),
    names=(ACCESS_DENIED_EXCEPTION,),
)
CREDENTIALS_REFUSED = Deviation(
    label="list-source-credentials-refused",
    change=Change(path=(FAILURES_SECTION, LIST_SOURCE_CREDENTIALS), value=ACCESS_DENIED_EXCEPTION),
    names=(ACCESS_DENIED_EXCEPTION,),
)
ROLE_REFUSED = Deviation(
    label="get-role-refused",
    change=Change(path=(FAILURES_SECTION, GET_ROLE), value=IAM_ACCESS_DENIED),
    names=(IAM_ACCESS_DENIED,),
)
LOG_GROUPS_REFUSED = Deviation(
    label="describe-log-groups-refused",
    change=Change(path=(FAILURES_SECTION, DESCRIBE_LOG_GROUPS), value=ACCESS_DENIED_EXCEPTION),
    names=(ACCESS_DENIED_EXCEPTION,),
)
SINGLE_DEVIATIONS = [
    pytest.param(deviation, id=deviation.label)
    for deviation in (
        PROJECT_MISSING,
        SERVICE_ROLE_OTHER,
        CONCURRENT_LIMIT_OTHER,
        CONCURRENT_LIMIT_ABSENT,
        BUILD_TIMEOUT_OTHER,
        QUEUED_TIMEOUT_OTHER,
        WRONG_ACTOR,
        EVENT_ONLY,
        SECOND_FILTER_GROUP,
        EXCLUDING_FILTER,
        NO_URL,
        NO_GITHUB_CREDENTIAL,
        NO_CREDENTIAL,
        TWO_GITHUB_CREDENTIALS,
        OAUTH_CREDENTIAL,
        ROLE_MISSING,
        TRUST_OTHER_PRINCIPAL,
        TRUST_DENY,
        TRUST_OTHER_ACTION,
        TRUST_OTHER_ACCOUNT,
        TRUST_OTHER_PROJECT,
        TRUST_ARN_UNDER_STRING_EQUALS,
        TRUST_WITHOUT_SOURCE_ARN,
        TRUST_SECOND_STATEMENT,
        NO_LOG_GROUP,
        ONLY_A_LONGER_LOG_GROUP,
        RETENTION_OTHER,
        RETENTION_ABSENT,
        PROJECTS_REFUSED,
        CREDENTIALS_REFUSED,
        ROLE_REFUSED,
        LOG_GROUPS_REFUSED,
    )
]

# AC-7.2: three deviations at once, across calls, within one call, and with a refused call among them.
THREE_DEVIATIONS = [
    pytest.param((CONCURRENT_LIMIT_OTHER, TRUST_OTHER_ACCOUNT, RETENTION_OTHER), id="one-in-each-of-three-calls"),
    pytest.param((CONCURRENT_LIMIT_OTHER, BUILD_TIMEOUT_OTHER, QUEUED_TIMEOUT_OTHER), id="three-in-the-project"),
    pytest.param((ROLE_REFUSED, OAUTH_CREDENTIAL, NO_LOG_GROUP), id="a-refused-call-among-them"),
]

# AC-7.1's passing accounts: as deployed, and as D8 reads equal to it.
MATCHING_VARIANTS = [
    pytest.param((), id="as-deployed"),
    pytest.param(
        tuple(
            Change(path=(*FILTER_GROUPS_PATH, 0, index, EXCLUDE_FIELD), value=REMOVED)
            for index in range(len(THE_FILTER_GROUP))
        ),
        id="exclude-flag-absent",
    ),
    pytest.param(
        (
            Change(
                path=(ROLE_SECTION, ASSUME_ROLE_POLICY_DOCUMENT_FIELD),
                value=urllib.parse.quote(string=json.dumps(obj=trust_document())),
            ),
        ),
        id="trust-as-url-encoded-text",
    ),
    pytest.param(
        (Change(path=(CREDENTIALS_SECTION,), value=[bitbucket_credential(), github_credential()]),),
        id="another-server-type-beside-github",
    ),
    pytest.param(
        (
            Change(
                path=(LOG_GROUPS_SECTION,),
                value=[log_group(name=LONGER_LOG_GROUP_NAME), log_group(name=LOG_GROUP_NAME)],
            ),
        ),
        id="a-log-group-sharing-the-prefix-listed-first",
    ),
]

# AC-7.3: deviations of the webhook, each with whether the webhook still holds its url.
WEBHOOK_DEVIATIONS = [
    pytest.param(WRONG_ACTOR, True, id=WRONG_ACTOR.label),
    pytest.param(EXCLUDING_FILTER, True, id=EXCLUDING_FILTER.label),
    pytest.param(NO_URL, False, id=NO_URL.label),
]

# D8's four calls, with the entry's names.
EXPECTED_CALLS = {
    call_key(service=CODEBUILD, operation=BATCH_GET_PROJECTS, arguments={NAMES_ARGUMENT: [PROJECT_NAME]}),
    call_key(service=CODEBUILD, operation=LIST_SOURCE_CREDENTIALS, arguments={}),
    call_key(service=IAM, operation=GET_ROLE, arguments={ROLE_NAME_FIELD: ROLE_NAME}),
    call_key(service=LOGS, operation=DESCRIBE_LOG_GROUPS, arguments={LOG_GROUP_NAME_PREFIX_ARGUMENT: LOG_GROUP_NAME}),
}

# The shapes D8 reads beyond the deployed one: IAM's grammar takes a single principal, action or condition value as it
# is or as a list of one, and a statement as a list or as one object; the trust comes as a dict or as URL-encoded text.
TRUST_DOCUMENT_PATH: tuple[PathKey, ...] = (ROLE_SECTION, ASSUME_ROLE_POLICY_DOCUMENT_FIELD)
PRINCIPAL_SERVICE_PATH: tuple[PathKey, ...] = (*TRUST_STATEMENT_PATH, PRINCIPAL_FIELD, SERVICE_PRINCIPAL_FIELD)
ACTION_PATH: tuple[PathKey, ...] = (*TRUST_STATEMENT_PATH, ACTION_FIELD)
SOURCE_ACCOUNT_PATH: tuple[PathKey, ...] = (*CONDITION_PATH, STRING_EQUALS, SOURCE_ACCOUNT_CONDITION)
SOURCE_ARN_PATH: tuple[PathKey, ...] = (*CONDITION_PATH, ARN_LIKE, SOURCE_ARN_CONDITION)
#: The filter group's actor pattern, which every filter-groups mismatch shows as expected.
THE_ACTOR_PATTERN = "^35574067$"
#: A trust as text that is not JSON (a Python dict's text), and a filter written as text instead of an object.
NOT_JSON_TRUST_TEXT = "{'Effect': 'Allow'}"
FILTER_AS_TEXT = "ACTOR_ACCOUNT_ID ^35574067$"
#: The plain words by which a mismatch names a trust that is no policy document.
POLICY_DOCUMENT_WORDS = "policy document"

# A trust in another spelling the grammar allows, which D8 reads as equal to AC-4.2's.
SERVICE_AS_A_LIST_OF_ONE = Change(path=PRINCIPAL_SERVICE_PATH, value=[CODEBUILD_PRINCIPAL])
ACTION_AS_A_LIST_OF_ONE = Change(path=ACTION_PATH, value=[ASSUME_ROLE_ACTION])
SOURCE_ACCOUNT_AS_A_LIST_OF_ONE = Change(path=SOURCE_ACCOUNT_PATH, value=[ACCOUNT_ID])
SOURCE_ARN_AS_A_LIST_OF_ONE = Change(path=SOURCE_ARN_PATH, value=[PROJECT_ARN])
TRUST_SPELLING_VARIANTS = [
    pytest.param((SERVICE_AS_A_LIST_OF_ONE,), id="principal-service-as-a-list-of-one"),
    pytest.param((ACTION_AS_A_LIST_OF_ONE,), id="action-as-a-list-of-one"),
    pytest.param((SOURCE_ACCOUNT_AS_A_LIST_OF_ONE,), id="source-account-as-a-list-of-one"),
    pytest.param((SOURCE_ARN_AS_A_LIST_OF_ONE,), id="source-arn-as-a-list-of-one"),
    pytest.param(
        (
            SERVICE_AS_A_LIST_OF_ONE,
            ACTION_AS_A_LIST_OF_ONE,
            SOURCE_ACCOUNT_AS_A_LIST_OF_ONE,
            SOURCE_ARN_AS_A_LIST_OF_ONE,
        ),
        id="every-single-value-as-a-list-of-one",
    ),
    pytest.param((Change(path=STATEMENT_PATH, value=trust_statement()),), id="statement-as-one-object"),
    pytest.param(
        (
            Change(
                path=TRUST_DOCUMENT_PATH,
                value=urllib.parse.quote(
                    string=json.dumps(obj={VERSION_FIELD: POLICY_VERSION, STATEMENT_FIELD: trust_statement()})
                ),
            ),
        ),
        id="statement-as-one-object-in-url-encoded-text",
    ),
]

# A trust field that differs from AC-4.2's in a shape beyond the deployed one, and the field its mismatch names.
TRUST_PRINCIPAL_OF_CODEBUILD_AND_ANOTHER = Deviation(
    label="trust-principal-of-codebuild-and-another-service",
    change=Change(path=PRINCIPAL_SERVICE_PATH, value=[CODEBUILD_PRINCIPAL, OTHER_PRINCIPAL]),
    names=TRUST_NAMES,
    holds=(ROLE_NAME, CODEBUILD_PRINCIPAL, OTHER_PRINCIPAL),
)
TRUST_PRINCIPAL_OF_ANOTHER_AND_CODEBUILD = Deviation(
    label="trust-principal-of-another-service-and-codebuild",
    change=Change(path=PRINCIPAL_SERVICE_PATH, value=[OTHER_PRINCIPAL, CODEBUILD_PRINCIPAL]),
    names=TRUST_NAMES,
    holds=(ROLE_NAME, CODEBUILD_PRINCIPAL, OTHER_PRINCIPAL),
)
TRUST_ACTION_AND_ANOTHER = Deviation(
    label="trust-action-and-another-action",
    change=Change(path=ACTION_PATH, value=[ASSUME_ROLE_ACTION, OTHER_ACTION]),
    names=TRUST_NAMES,
    holds=(ROLE_NAME, ASSUME_ROLE_ACTION, OTHER_ACTION),
)
TRUST_SOURCE_ACCOUNT_AND_ANOTHER = Deviation(
    label="trust-source-account-and-another-account",
    change=Change(path=SOURCE_ACCOUNT_PATH, value=[ACCOUNT_ID, OTHER_ACCOUNT_ID]),
    names=TRUST_NAMES,
    holds=(ROLE_NAME, ACCOUNT_ID, OTHER_ACCOUNT_ID),
)
TRUST_SOURCE_ARN_AND_ANOTHER = Deviation(
    label="trust-source-arn-and-another-project",
    change=Change(path=SOURCE_ARN_PATH, value=[PROJECT_ARN, OTHER_PROJECT_ARN]),
    names=TRUST_NAMES,
    holds=(ROLE_NAME, PROJECT_ARN, OTHER_PROJECT_ARN),
)
TRUST_ONE_OBJECT_STATEMENT_DENYING = Deviation(
    label="trust-statement-as-one-object-denying",
    change=Change(path=STATEMENT_PATH, value={**trust_statement(), EFFECT_FIELD: DENY}),
    names=TRUST_NAMES,
    holds=(ROLE_NAME, ALLOW, DENY),
)
TRUST_FIELD_DEVIATIONS = [
    pytest.param(deviation, field, id=deviation.label)
    for deviation, field in (
        (TRUST_PRINCIPAL_OF_CODEBUILD_AND_ANOTHER, PRINCIPAL_FIELD),
        (TRUST_PRINCIPAL_OF_ANOTHER_AND_CODEBUILD, PRINCIPAL_FIELD),
        (TRUST_ACTION_AND_ANOTHER, ACTION_FIELD),
        (TRUST_SOURCE_ACCOUNT_AND_ANOTHER, CONDITION_FIELD),
        (TRUST_SOURCE_ARN_AND_ANOTHER, CONDITION_FIELD),
        (TRUST_ONE_OBJECT_STATEMENT_DENYING, EFFECT_FIELD),
    )
]

# A trust that is no policy document.
TRUST_NOT_JSON = Deviation(
    label="trust-as-text-that-is-not-json",
    change=Change(path=TRUST_DOCUMENT_PATH, value=NOT_JSON_TRUST_TEXT),
    names=TRUST_NAMES,
    holds=(ROLE_NAME, NOT_JSON_TRUST_TEXT),
)
TRUST_JSON_OF_A_LIST = Deviation(
    label="trust-as-the-json-of-a-statement-list",
    change=Change(path=TRUST_DOCUMENT_PATH, value=urllib.parse.quote(string=json.dumps(obj=[trust_statement()]))),
    names=TRUST_NAMES,
    holds=(ROLE_NAME, CODEBUILD_PRINCIPAL),
)
TRUST_ABSENT = Deviation(
    label="trust-absent",
    change=Change(path=TRUST_DOCUMENT_PATH, value=REMOVED),
    names=TRUST_NAMES,
    holds=(ROLE_NAME,),
)
TRUST_NOT_A_DOCUMENT = [
    pytest.param(deviation, id=deviation.label) for deviation in (TRUST_NOT_JSON, TRUST_JSON_OF_A_LIST, TRUST_ABSENT)
]

# Filter groups not shaped as a list of filter-object lists.
FILTER_GROUPS_A_FLAT_LIST = Deviation(
    label="filter-groups-a-flat-list-of-filters",
    change=Change(path=FILTER_GROUPS_PATH, value=webhook_filters(group=THE_FILTER_GROUP)),
    names=FILTER_GROUP_NAMES,
    holds=(PROJECT_NAME, THE_ACTOR_PATTERN),
)
FILTER_GROUPS_AN_OBJECT = Deviation(
    label="filter-groups-an-object",
    change=Change(path=FILTER_GROUPS_PATH, value={FILTER_TYPE_FIELD: "EVENT", PATTERN_FIELD: "WORKFLOW_JOB_QUEUED"}),
    names=FILTER_GROUP_NAMES,
    holds=(PROJECT_NAME, THE_ACTOR_PATTERN),
)
FILTER_GROUP_BESIDE_A_TEXT = Deviation(
    label="the-filter-group-beside-a-text",
    change=Change(path=FILTER_GROUPS_PATH, value=[webhook_filters(group=THE_FILTER_GROUP), FILTER_AS_TEXT]),
    names=FILTER_GROUP_NAMES,
    holds=(PROJECT_NAME, THE_ACTOR_PATTERN, FILTER_AS_TEXT),
)
FILTER_GROUPS_ABSENT = Deviation(
    label="filter-groups-absent",
    change=Change(path=FILTER_GROUPS_PATH, value=REMOVED),
    names=FILTER_GROUP_NAMES,
    holds=(PROJECT_NAME, THE_ACTOR_PATTERN),
)
FILTER_AS_A_TEXT = Deviation(
    label="a-filter-written-as-text",
    change=Change(path=(*FILTER_GROUPS_PATH, 0, 1), value=FILTER_AS_TEXT),
    names=FILTER_GROUP_NAMES,
    holds=(PROJECT_NAME, THE_ACTOR_PATTERN, FILTER_AS_TEXT),
)
FILTER_GROUPS_SHAPE_DEVIATIONS = [
    pytest.param(deviation, id=deviation.label)
    for deviation in (
        FILTER_GROUPS_A_FLAT_LIST,
        FILTER_GROUPS_AN_OBJECT,
        FILTER_GROUP_BESIDE_A_TEXT,
        FILTER_GROUPS_ABSENT,
        FILTER_AS_A_TEXT,
    )
]


def reported_alone(*, session: FakeSession) -> tuple[BaseException, str]:
    """The raised error and its one mismatch, after every check ran; the error's message lists the mismatch and names
    the entry (AC-7.2)."""
    error, mismatches = raised_mismatches(session=session)
    assert_every_check_ran(session=session)
    assert len(mismatches) == 1, f"expected exactly one mismatch, got {mismatches}"
    message = str(error)
    assert mismatches[0] in message, f"the error's message {message!r} does not list the mismatch {mismatches[0]!r}"
    assert ENTRY_IN_MESSAGE.search(string=message), f"the error's message {message!r} does not name the entry"
    return error, mismatches[0]


def assert_reports(*, mismatch: str, deviation: Deviation) -> None:
    """The mismatch reports the deviation (``satisfies``)."""
    assert satisfies(mismatch=mismatch, deviation=deviation), (
        f"{deviation.label}: the mismatch {mismatch!r} names none of {deviation.names}"
        f" or lacks one of {deviation.holds}"
    )


# AC-7.1


@pytest.mark.parametrize(argnames="changes", argvalues=MATCHING_VARIANTS)
def test_an_account_as_deployed_passes(changes: tuple[Change, ...]) -> None:
    session = FakeSession(state=apply_changes(state=matching_state(), changes=changes))
    assert verify_entry(session=session, entry=ENTRY) is None
    assert_every_check_ran(session=session)


def test_the_verifier_reads_the_entry_s_resources_with_d8_s_four_calls() -> None:
    session = FakeSession(state=matching_state())
    verify_entry(session=session, entry=ENTRY)
    assert recorded_calls(session=session) == EXPECTED_CALLS


@pytest.mark.parametrize(argnames="deviation", argvalues=SINGLE_DEVIATIONS)
def test_each_single_deviation_yields_exactly_its_mismatch(deviation: Deviation) -> None:
    """One deviation, one mismatch reporting it; a missing project or a refused call skips nothing but its own."""
    session = FakeSession(state=apply_changes(state=matching_state(), changes=(deviation.change,)))
    _, mismatches = raised_mismatches(session=session)
    assert_every_check_ran(session=session)
    assert len(mismatches) == 1, f"{deviation.label}: expected exactly its one mismatch, got {mismatches}"
    assert satisfies(mismatch=mismatches[0], deviation=deviation), (
        f"{deviation.label}: the mismatch {mismatches[0]!r} names none of {deviation.names}"
        f" or lacks one of {deviation.holds}"
    )


@pytest.mark.parametrize(argnames="changes", argvalues=TRUST_SPELLING_VARIANTS)
def test_a_trust_in_another_spelling_the_grammar_allows_passes(changes: tuple[Change, ...]) -> None:
    """A single value as a list of one, and the statement as one object, are AC-4.2's trust as IAM may return it."""
    session = FakeSession(state=apply_changes(state=matching_state(), changes=changes))
    assert verify_entry(session=session, entry=ENTRY) is None
    assert_every_check_ran(session=session)


@pytest.mark.parametrize(argnames=("deviation", "field"), argvalues=TRUST_FIELD_DEVIATIONS)
def test_a_trust_field_differing_in_another_shape_is_its_one_mismatch(deviation: Deviation, field: str) -> None:
    """A list of AC-4.2's value and another is no list of one, in either order; a one-object statement is still
    compared field by field."""
    session = FakeSession(state=apply_changes(state=matching_state(), changes=(deviation.change,)))
    _, mismatch = reported_alone(session=session)
    assert_reports(mismatch=mismatch, deviation=deviation)
    assert field.lower() in mismatch.lower(), f"{deviation.label}: the mismatch {mismatch!r} does not name {field}"


@pytest.mark.parametrize(argnames="deviation", argvalues=TRUST_NOT_A_DOCUMENT)
def test_a_trust_that_is_no_policy_document_is_one_mismatch(deviation: Deviation) -> None:
    session = FakeSession(state=apply_changes(state=matching_state(), changes=(deviation.change,)))
    _, mismatch = reported_alone(session=session)
    assert_reports(mismatch=mismatch, deviation=deviation)
    assert POLICY_DOCUMENT_WORDS in mismatch.lower(), (
        f"{deviation.label}: the mismatch {mismatch!r} does not say a policy document was expected"
    )


# AC-7.2


@pytest.mark.parametrize(argnames="deviations", argvalues=THREE_DEVIATIONS)
def test_every_mismatch_of_an_entry_is_listed_in_one_error(deviations: tuple[Deviation, ...]) -> None:
    changes = tuple(deviation.change for deviation in deviations)
    session = FakeSession(state=apply_changes(state=matching_state(), changes=changes))
    error, mismatches = raised_mismatches(session=session)
    assert_every_check_ran(session=session)
    labels = [deviation.label for deviation in deviations]
    assert len(mismatches) == len(deviations), f"{labels}: expected {len(deviations)} mismatches, got {mismatches}"
    assert matches_one_to_one(mismatches=mismatches, deviations=deviations), (
        f"the mismatches {mismatches} do not report each of {labels} once"
    )
    message = str(error)
    absent = [mismatch for mismatch in mismatches if mismatch not in message]
    assert not absent, f"the error's message {message!r} does not list the mismatches {absent}"
    assert ENTRY_IN_MESSAGE.search(string=message), f"the error's message {message!r} does not name the entry"


# AC-7.3


@pytest.mark.parametrize(argnames=("deviation", "url_present"), argvalues=WEBHOOK_DEVIATIONS)
def test_the_webhook_s_values_reach_no_error_and_no_log_record(
    deviation: Deviation, url_present: bool, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    state = apply_changes(state=matching_state(), changes=(deviation.change,))
    webhook = state[PROJECT_SECTION][WEBHOOK_FIELD]
    assert webhook[PAYLOAD_URL_FIELD] == SENTINEL_PAYLOAD_URL, "the fake webhook lacks its payloadUrl sentinel"
    assert webhook[WEBHOOK_SIGNING_FIELD] == SENTINEL_SIGNING_VALUE, "the fake webhook lacks its secret sentinel"
    assert (webhook.get(URL_FIELD) == SENTINEL_URL) is url_present, "the fake webhook's url is not as the case says"
    error, mismatches = raised_mismatches(session=FakeSession(state=state))
    assert any(satisfies(mismatch=mismatch, deviation=deviation) for mismatch in mismatches), (
        f"no mismatch reports {deviation.label}: {mismatches}"
    )
    in_error = leaks(texts=error_texts(error=error))
    assert not in_error, f"the raised error's text or details hold the webhook's {in_error}"
    in_log = leaks(texts=record_texts(records=caplog.records))
    assert not in_log, f"a log record holds the webhook's {in_log}"


def test_a_passing_verification_logs_none_of_the_webhook_s_values(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(level=logging.DEBUG)
    state = matching_state()
    webhook = state[PROJECT_SECTION][WEBHOOK_FIELD]
    held = (webhook[URL_FIELD], webhook[PAYLOAD_URL_FIELD], webhook[WEBHOOK_SIGNING_FIELD])
    assert held == (SENTINEL_URL, SENTINEL_PAYLOAD_URL, SENTINEL_SIGNING_VALUE), "the fake webhook lacks a sentinel"
    session = FakeSession(state=state)
    verify_entry(session=session, entry=ENTRY)
    assert_every_check_ran(session=session)
    in_log = leaks(texts=record_texts(records=caplog.records))
    assert not in_log, f"a log record holds the webhook's {in_log}"


@pytest.mark.parametrize(argnames="deviation", argvalues=FILTER_GROUPS_SHAPE_DEVIATIONS)
def test_filter_groups_not_shaped_as_filter_lists_are_one_mismatch_showing_no_webhook_value(
    deviation: Deviation, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-7.1: filter groups that are no list of filter lists, or a filter that is no object, are not the filter
    group; AC-7.3: the mismatch shows none of the webhook's ``url``, ``payloadUrl`` and ``secret``."""
    caplog.set_level(level=logging.DEBUG)
    state = apply_changes(state=matching_state(), changes=(deviation.change,))
    webhook = state[PROJECT_SECTION][WEBHOOK_FIELD]
    held = (webhook[URL_FIELD], webhook[PAYLOAD_URL_FIELD], webhook[WEBHOOK_SIGNING_FIELD])
    assert held == (SENTINEL_URL, SENTINEL_PAYLOAD_URL, SENTINEL_SIGNING_VALUE), "the fake webhook lacks a sentinel"
    error, mismatch = reported_alone(session=FakeSession(state=state))
    assert_reports(mismatch=mismatch, deviation=deviation)
    in_error = leaks(texts=error_texts(error=error))
    assert not in_error, f"the raised error's text or details hold the webhook's {in_error}"
    in_log = leaks(texts=record_texts(records=caplog.records))
    assert not in_log, f"a log record holds the webhook's {in_log}"
