"""The read-only verifier (issue #99, design.md D8; requirements AC-7.1 to AC-7.3).

``verify_entry`` reads an entry's deployed runner with four read-only calls (the project, the region's source
credentials, the service role and the log group) and compares each with the app's settings. Every check runs: a
missing project skips only the project's own checks, and a refused call (a ``botocore`` ``ClientError``) is one
mismatch named by its error code. Each deviation is one mismatch string naming the check, the expected and the found
value. Any mismatch raises one ``VerificationError`` naming the entry, with the mismatches as its ``details`` and in its
message (AC-7.2); success logs one line. The webhook's ``url``, ``payloadUrl`` and ``secret`` are read only for
presence: no mismatch, error or log record holds them (AC-7.3; plan §11 step 8: the URL carries a secret).
"""

from __future__ import annotations

import json
import logging
import urllib.parse
from collections.abc import Mapping
from typing import Any

from botocore.exceptions import ClientError

from cdk.accounts import AccountEntry
from cdk.errors import VerificationError
from cdk.settings import (
    BUILD_TIMEOUT_MINUTES,
    CONCURRENT_BUILD_LIMIT,
    CONDITION_ARN_LIKE,
    CONDITION_STRING_EQUALS,
    FILTER_GROUP,
    LOG_RETENTION_DAYS,
    QUEUED_TIMEOUT_MINUTES,
    SOURCE_ACCOUNT_KEY,
    SOURCE_ARN_KEY,
    log_group_name,
    project_arn,
    project_name,
    role_arn,
    role_name,
)

logger = logging.getLogger(__name__)

# The boto3 services the verifier reads.
CODEBUILD_SERVICE = "codebuild"
IAM_SERVICE = "iam"
LOGS_SERVICE = "logs"

# The API operations, as a refused call's mismatch names them.
BATCH_GET_PROJECTS_CALL = "BatchGetProjects"
LIST_SOURCE_CREDENTIALS_CALL = "ListSourceCredentials"
GET_ROLE_CALL = "GetRole"
DESCRIBE_LOG_GROUPS_CALL = "DescribeLogGroups"

# CodeBuild's ``Project``, ``Webhook`` and ``SourceCredentialsInfo`` fields (design.md D0.9).
PROJECTS_FIELD = "projects"
PROJECT_NAME_FIELD = "name"
SERVICE_ROLE_FIELD = "serviceRole"
CONCURRENT_BUILD_LIMIT_FIELD = "concurrentBuildLimit"
TIMEOUT_FIELD = "timeoutInMinutes"
QUEUED_TIMEOUT_FIELD = "queuedTimeoutInMinutes"
WEBHOOK_FIELD = "webhook"
WEBHOOK_URL_FIELD = "url"
FILTER_GROUPS_FIELD = "filterGroups"
FILTER_TYPE_FIELD = "type"
FILTER_PATTERN_FIELD = "pattern"
FILTER_EXCLUDE_FIELD = "excludeMatchedPattern"
SOURCE_CREDENTIALS_INFOS_FIELD = "sourceCredentialsInfos"
SERVER_TYPE_FIELD = "serverType"
AUTH_TYPE_FIELD = "authType"

# The source credential the runner stack declares (D5 step 1; AC-4.1).
GITHUB_SERVER_TYPE = "GITHUB"
PERSONAL_ACCESS_TOKEN_AUTH_TYPE = "PERSONAL_ACCESS_TOKEN"

# IAM's ``GetRole`` fields and the trust policy's grammar (D5 step 2; AC-4.2).
ROLE_FIELD = "Role"
ASSUME_ROLE_POLICY_DOCUMENT_FIELD = "AssumeRolePolicyDocument"
STATEMENT_FIELD = "Statement"
EFFECT_FIELD = "Effect"
PRINCIPAL_FIELD = "Principal"
SERVICE_PRINCIPAL_FIELD = "Service"
ACTION_FIELD = "Action"
CONDITION_FIELD = "Condition"
ALLOW_EFFECT = "Allow"
CODEBUILD_PRINCIPAL = "codebuild.amazonaws.com"
ASSUME_ROLE_ACTION = "sts:AssumeRole"

# CloudWatch Logs' ``DescribeLogGroups`` fields.
LOG_GROUPS_FIELD = "logGroups"
LOG_GROUP_NAME_FIELD = "logGroupName"
RETENTION_FIELD = "retentionInDays"

# A ``ClientError``'s response fields.
ERROR_FIELD = "Error"
ERROR_CODE_FIELD = "Code"


def verify_entry(*, session: Any, entry: AccountEntry) -> None:
    """Compare the entry's deployed runner with the app's settings through D8's four read-only calls; raise one
    ``VerificationError`` listing every mismatch, else log one line."""
    codebuild = session.client(service_name=CODEBUILD_SERVICE)
    mismatches = [
        *_project_mismatches(codebuild=codebuild, entry=entry),
        *_source_credential_mismatches(codebuild=codebuild),
        *_trust_mismatches(iam=session.client(service_name=IAM_SERVICE), entry=entry),
        *_log_group_mismatches(logs=session.client(service_name=LOGS_SERVICE), entry=entry),
    ]
    if mismatches:
        listing = "; ".join(mismatches)
        message = f"entry {entry.name!r}: the deployed runner differs from the app's settings in: {listing}"
        raise VerificationError(message=message, details=mismatches)
    logger.info("entry %r: the deployed runner matches the app's settings", entry.name)


def _shown(*, value: Any) -> str:
    """A found value as a mismatch shows it: ``no value`` for an absent field, else its ``repr``."""
    return "no value" if value is None else repr(value)


def _differs(*, subject: str, check: str, expected: Any, found: Any) -> str:
    """The mismatch of ``subject``'s ``check``: the expected and the found value."""
    return f"{subject}: {check}: expected {expected!r}, found {_shown(value=found)}"


def _refused(*, subject: str, call: str, error: ClientError) -> str:
    """The mismatch of a refused call, named by its error code (D8)."""
    code = error.response.get(ERROR_FIELD, {}).get(ERROR_CODE_FIELD)
    return f"{subject}: {call} refused with {code}"


def _project_mismatches(*, codebuild: Any, entry: AccountEntry) -> list[str]:
    """The project's mismatches: missing, or its service role, limits, filter groups or webhook ``url``."""
    name = project_name(env=entry.name)
    subject = f"project {name}"
    try:
        response = codebuild.batch_get_projects(names=[name])
    except ClientError as error:
        return [_refused(subject=subject, call=BATCH_GET_PROJECTS_CALL, error=error)]
    projects = [
        project
        for project in response.get(PROJECTS_FIELD, [])
        if isinstance(project, Mapping) and project.get(PROJECT_NAME_FIELD) == name
    ]
    if len(projects) != 1:
        return [f"{subject}: expected one project, found {len(projects)}"]
    project = projects[0]
    expected_settings = (
        (SERVICE_ROLE_FIELD, role_arn(entry=entry)),
        (CONCURRENT_BUILD_LIMIT_FIELD, CONCURRENT_BUILD_LIMIT),
        (TIMEOUT_FIELD, BUILD_TIMEOUT_MINUTES),
        (QUEUED_TIMEOUT_FIELD, QUEUED_TIMEOUT_MINUTES),
    )
    mismatches = [
        _differs(subject=subject, check=field, expected=expected, found=project.get(field))
        for field, expected in expected_settings
        if project.get(field) != expected
    ]
    webhook = project.get(WEBHOOK_FIELD)
    return mismatches + _webhook_mismatches(subject=subject, webhook=webhook if isinstance(webhook, Mapping) else {})


def _webhook_mismatches(*, subject: str, webhook: Mapping[str, Any]) -> list[str]:
    """The webhook's mismatches: its filter groups are not exactly the filter group, or it has no ``url``. The ``url``
    is read for presence only; nothing of the webhook but its filter groups is shown (AC-7.3)."""
    mismatches = []
    expected_groups = [
        [
            {FILTER_TYPE_FIELD: kind, FILTER_PATTERN_FIELD: pattern, FILTER_EXCLUDE_FIELD: False}
            for kind, pattern in FILTER_GROUP
        ]
    ]
    found_groups = _compared_filter_groups(value=webhook.get(FILTER_GROUPS_FIELD))
    if found_groups != expected_groups:
        check = f"{WEBHOOK_FIELD} {FILTER_GROUPS_FIELD}"
        mismatches.append(_differs(subject=subject, check=check, expected=expected_groups, found=found_groups))
    if not webhook.get(WEBHOOK_URL_FIELD):
        mismatches.append(f"{subject}: {WEBHOOK_FIELD} {WEBHOOK_URL_FIELD}: expected present, found absent")
    return mismatches


def _compared_filter_groups(*, value: Any) -> Any:
    """The webhook's filter groups with each filter cut to its ``type``, ``pattern`` and ``excludeMatchedPattern``
    (absent read as false); a value not shaped as a list of filter lists is returned as it is, so it compares
    unequal."""
    if not isinstance(value, list) or not all(isinstance(group, list) for group in value):
        return value
    return [[_compared_filter(value=item) for item in group] for group in value]


def _compared_filter(*, value: Any) -> Any:
    """One filter cut to the three fields D8 compares; a value that is not a filter object is returned as it is."""
    if not isinstance(value, Mapping):
        return value
    return {
        FILTER_TYPE_FIELD: value.get(FILTER_TYPE_FIELD),
        FILTER_PATTERN_FIELD: value.get(FILTER_PATTERN_FIELD),
        FILTER_EXCLUDE_FIELD: value.get(FILTER_EXCLUDE_FIELD, False),
    }


def _source_credential_mismatches(*, codebuild: Any) -> list[str]:
    """The region's source credentials: exactly one ``GITHUB`` credential, of ``authType`` ``PERSONAL_ACCESS_TOKEN``;
    credentials of other server types beside it are no mismatch."""
    subject = "source credentials"
    try:
        response = codebuild.list_source_credentials()
    except ClientError as error:
        return [_refused(subject=subject, call=LIST_SOURCE_CREDENTIALS_CALL, error=error)]
    github = [
        info
        for info in response.get(SOURCE_CREDENTIALS_INFOS_FIELD, [])
        if isinstance(info, Mapping) and info.get(SERVER_TYPE_FIELD) == GITHUB_SERVER_TYPE
    ]
    if len(github) != 1:
        return [f"{subject}: {SERVER_TYPE_FIELD} {GITHUB_SERVER_TYPE!r}: expected one credential, found {len(github)}"]
    auth_type = github[0].get(AUTH_TYPE_FIELD)
    if auth_type != PERSONAL_ACCESS_TOKEN_AUTH_TYPE:
        mismatch = _differs(
            subject=f"source credential {GITHUB_SERVER_TYPE}",
            check=AUTH_TYPE_FIELD,
            expected=PERSONAL_ACCESS_TOKEN_AUTH_TYPE,
            found=auth_type,
        )
        return [mismatch]
    return []


def _trust_mismatches(*, iam: Any, entry: AccountEntry) -> list[str]:
    """The role's trust: one statement, ``Allow``, the CodeBuild service principal, ``sts:AssumeRole`` and AC-4.2's two
    conditions; one mismatch per field that differs."""
    name = role_name(env=entry.name)
    try:
        response = iam.get_role(RoleName=name)
    except ClientError as error:
        return [_refused(subject=f"role {name}", call=GET_ROLE_CALL, error=error)]
    subject = f"role {name} trust ({ASSUME_ROLE_POLICY_DOCUMENT_FIELD})"
    document = _policy_document(value=response.get(ROLE_FIELD, {}).get(ASSUME_ROLE_POLICY_DOCUMENT_FIELD))
    if not isinstance(document, Mapping):
        return [f"{subject}: expected a policy document, found {_shown(value=document)}"]
    statements = document.get(STATEMENT_FIELD)
    if isinstance(statements, Mapping):
        statements = [statements]
    if not isinstance(statements, list) or len(statements) != 1 or not isinstance(statements[0], Mapping):
        return [_differs(subject=subject, check=STATEMENT_FIELD, expected="one statement", found=statements)]
    statement = statements[0]
    expected_fields = (
        (EFFECT_FIELD, ALLOW_EFFECT),
        (PRINCIPAL_FIELD, {SERVICE_PRINCIPAL_FIELD: CODEBUILD_PRINCIPAL}),
        (ACTION_FIELD, ASSUME_ROLE_ACTION),
        (
            CONDITION_FIELD,
            {
                CONDITION_STRING_EQUALS: {SOURCE_ACCOUNT_KEY: entry.account_id},
                CONDITION_ARN_LIKE: {SOURCE_ARN_KEY: project_arn(entry=entry)},
            },
        ),
    )
    return [
        _differs(subject=subject, check=field, expected=expected, found=statement.get(field))
        for field, expected in expected_fields
        if _canonical(value=statement.get(field)) != _canonical(value=expected)
    ]


def _policy_document(*, value: Any) -> Any:
    """The trust policy as an object: a mapping as it is, a string URL-decoded and parsed as JSON; a string that is
    not JSON is returned as it is, so it is no mapping."""
    if not isinstance(value, str):
        return value
    try:
        return json.loads(s=urllib.parse.unquote(string=value))
    except json.JSONDecodeError:
        return value


def _canonical(*, value: Any) -> Any:
    """``value`` with every one-element list read as its element, at every depth: IAM's policy grammar takes a single
    principal, action or condition value either as it is or as a list of one."""
    if isinstance(value, Mapping):
        return {key: _canonical(value=item) for key, item in value.items()}
    if isinstance(value, list):
        if len(value) == 1:
            return _canonical(value=value[0])
        return [_canonical(value=item) for item in value]
    return value


def _log_group_mismatches(*, logs: Any, entry: AccountEntry) -> list[str]:
    """The log group: the group whose name equals the project's group name (others may share the prefix), with
    ``retentionInDays`` the settings' retention."""
    name = log_group_name(env=entry.name)
    subject = f"log group {name}"
    try:
        response = logs.describe_log_groups(logGroupNamePrefix=name)
    except ClientError as error:
        return [_refused(subject=subject, call=DESCRIBE_LOG_GROUPS_CALL, error=error)]
    groups = [
        group
        for group in response.get(LOG_GROUPS_FIELD, [])
        if isinstance(group, Mapping) and group.get(LOG_GROUP_NAME_FIELD) == name
    ]
    if not groups:
        return [f"{subject}: expected the group, found none of that name"]
    retention = groups[0].get(RETENTION_FIELD)
    if retention != LOG_RETENTION_DAYS:
        return [_differs(subject=subject, check=RETENTION_FIELD, expected=LOG_RETENTION_DAYS, found=retention)]
    return []
