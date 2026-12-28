"""The runner stack (issue #99, design.md D5; requirements AC-4.1 to AC-4.8 and UB-4).

The session fixture ``synthesized_apps`` (``test/cdk/conftest.py``) builds the two-entry app, ``dev`` (111111111111,
eu-central-1) and ``staging`` (222222222222, us-west-2), each with a fixed version id, and every test reads one entry's
``SffRunner-<env>`` from it. Proven per entry: the source credential is GitHub by personal access token, its ``Token``
the dynamic reference to ``sff/codebuild/github-token`` at the fixture's version id, with the recorded logical id and
under the construct id ``GitHubSourceCredential`` (AC-4.1); the role's name and its one trust statement (AC-4.2); its
one inline policy is plan §11's four statements, its actions across every policy are theirs plus the three log writes,
each log write on the project's log group only, with no Secrets Manager action and no managed policy (AC-4.3); the log
group's name, retention and removal policy (AC-4.4); the project's properties (AC-4.5), its one filter group (AC-4.6)
and its ``DependsOn`` on the credential (AC-4.7); the two outputs (AC-4.8); and the stack's resource types (UB-4).

Oracles (Testing Strategy "Oracles"): every name, ARN, number, pattern, reference and output value is written here per
entry as the criteria and the glossary spell it, and plan §11 "Permissions policy"'s four statements as its JSON, with
``<region>`` and ``<account-id>`` replaced by the entry's; nothing comes from ``cdk/settings.py``. A template value is
compared after ``Renderer`` resolves the intrinsics CDK writes (``Ref``, ``Fn::GetAtt`` ``Arn`` and ``Fn::Join``) from
the stack's own resources and its entry's account and region, so a criterion's name or ARN matches whichever form CDK
chose. ``Fn::GetAtt`` ``Arn`` renders as CloudFormation documents it: a role's ``arn:aws:iam::<account>:role/<name>``,
and a log group's ARN with a trailing ``:*`` ("The ARN of the log group, such as
``arn:aws:logs:us-west-1:123456789012:log-group:/mystack-testgroup-12ABC1AB12A1:*``", ``AWS::Logs::LogGroup``, as chess
``test/ci_fallback/test_deploy_runner_synth.py`` quotes it). IAM values are compared as sets: a single string reads as
a one-item list, and a trust statement's ``Sid`` is not compared (AC-4.2 names none).

``GitHubSourceCredential7407ED1A`` is the recorded literal D5 step 1 asks for: read on 2026-12-27 from an in-memory
synth of D5's credential under aws-cdk-lib 2.279.0. CDK derives it from the construct path below the stack, so every
entry's stack carries it, and it changes only with the construct id or the construct's structure, either of which would
replace the account's one credential (D0.4). ``https://github.com/Bestehorn/SoftwareFactoryFramework.git`` is
``Source.git_hub``'s rendering of AC-4.5's ``Bestehorn/SoftwareFactoryFramework``, recorded by the same synth.

Every test first reads its stack through the fixture's ``template`` or ``stack`` helper, which fails on an assertion
when the app lacks the stack, and asserts that the fixture built it from the entry and the version id written here.

Run: ``python scripts/run_tests.py test/cdk/test_runner_stack.py``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import pytest
from aws_cdk import CfnResource
from constructs import Construct

# The template's top-level and per-resource keys.
RESOURCES = "Resources"
OUTPUTS = "Outputs"
TYPE = "Type"
PROPERTIES = "Properties"
DEPENDS_ON = "DependsOn"
DELETION_POLICY = "DeletionPolicy"
UPDATE_REPLACE_POLICY = "UpdateReplacePolicy"
VALUE = "Value"

# The intrinsics ``Renderer`` resolves, in CDK's two-item list form for ``Fn::GetAtt`` and ``Fn::Join``, and the
# pseudo parameters it renders; both fixture regions are in the ``aws`` partition.
REF = "Ref"
FN_GET_ATT = "Fn::GetAtt"
FN_JOIN = "Fn::Join"
INTRINSIC_PREFIX = "Fn::"
ARN_ATTRIBUTE = "Arn"
TWO_ITEMS = 2
AWS_PARTITION = "AWS::Partition"
AWS_REGION = "AWS::Region"
AWS_ACCOUNT_ID = "AWS::AccountId"
AWS_URL_SUFFIX = "AWS::URLSuffix"
PARTITION = "aws"
URL_SUFFIX = "amazonaws.com"

# D5's resource types (UB-4), and the identity resources UB-4 names; any type outside D5's set fails.
SOURCE_CREDENTIAL_TYPE = "AWS::CodeBuild::SourceCredential"
ROLE_TYPE = "AWS::IAM::Role"
POLICY_TYPE = "AWS::IAM::Policy"
LOG_GROUP_TYPE = "AWS::Logs::LogGroup"
PROJECT_TYPE = "AWS::CodeBuild::Project"
RUNNER_STACK_TYPES = frozenset({SOURCE_CREDENTIAL_TYPE, ROLE_TYPE, POLICY_TYPE, LOG_GROUP_TYPE, PROJECT_TYPE})
IDENTITY_TYPES = frozenset(
    {"AWS::IAM::OIDCProvider", "AWS::IAM::SAMLProvider", "AWS::IAM::User", "AWS::IAM::AccessKey"}
)

# AC-4.1: the credential's properties, its construct id and its recorded logical id.
SERVER_TYPE = "ServerType"
AUTH_TYPE = "AuthType"
TOKEN = "Token"
GITHUB = "GITHUB"
PERSONAL_ACCESS_TOKEN = "PERSONAL_ACCESS_TOKEN"
CREDENTIAL_CONSTRUCT_ID = "GitHubSourceCredential"
RECORDED_CREDENTIAL_LOGICAL_ID = "GitHubSourceCredential7407ED1A"

# AC-4.2 and AC-4.3: the role, its policies and their statements.
ROLE_NAME = "RoleName"
ROLE_PATH = "Path"
DEFAULT_ROLE_PATH = "/"
ASSUME_ROLE_POLICY_DOCUMENT = "AssumeRolePolicyDocument"
POLICIES = "Policies"
POLICY_DOCUMENT = "PolicyDocument"
MANAGED_POLICY_ARNS = "ManagedPolicyArns"
ROLES = "Roles"
STATEMENT = "Statement"
SID = "Sid"
EFFECT = "Effect"
ACTION = "Action"
NOT_ACTION = "NotAction"
RESOURCE = "Resource"
NOT_RESOURCE = "NotResource"
PRINCIPAL = "Principal"
NOT_PRINCIPAL = "NotPrincipal"
CONDITION = "Condition"
#: The statement keys compared as sets of strings.
SET_VALUED_KEYS = frozenset({ACTION, NOT_ACTION, RESOURCE, NOT_RESOURCE, PRINCIPAL, NOT_PRINCIPAL, CONDITION})
ALLOW = "Allow"
SERVICE = "Service"
CODEBUILD_SERVICE = "codebuild.amazonaws.com"
ASSUME_ROLE = "sts:AssumeRole"
STRING_EQUALS = "StringEquals"
ARN_LIKE = "ArnLike"
SOURCE_ACCOUNT = "aws:SourceAccount"
SOURCE_ARN = "aws:SourceArn"

#: Plan §11 "Permissions policy"'s statements that AC-4.3 names, as its JSON writes them. Its fifth statement,
#: ``RunnerProjectLogs``, is the project's log grants instead (design.md D0.6), so AC-4.3 counts its actions apart.
PLAN_STATEMENTS_JSON = """
[
  {
    "Sid": "InvokeAnthropicInferenceProfiles",
    "Effect": "Allow",
    "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
    "Resource": "arn:aws:bedrock:<region>:<account-id>:inference-profile/*anthropic.*"
  },
  {
    "Sid": "InvokeAnthropicModelsThroughProfiles",
    "Effect": "Allow",
    "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
    "Resource": [
      "arn:aws:bedrock:*::foundation-model/anthropic.*",
      "arn:aws:bedrock:::foundation-model/anthropic.*"
    ],
    "Condition": {
      "StringLike": {
        "bedrock:InferenceProfileArn": "arn:aws:bedrock:<region>:<account-id>:inference-profile/*anthropic.*"
      }
    }
  },
  {
    "Sid": "DiscoverInferenceProfiles",
    "Effect": "Allow",
    "Action": ["bedrock:ListInferenceProfiles", "bedrock:GetInferenceProfile"],
    "Resource": [
      "arn:aws:bedrock:<region>:<account-id>:inference-profile/*",
      "arn:aws:bedrock:<region>:<account-id>:application-inference-profile/*"
    ]
  },
  {
    "Sid": "FirstUseMarketplaceSubscription",
    "Effect": "Allow",
    "Action": ["aws-marketplace:ViewSubscriptions", "aws-marketplace:Subscribe", "aws-marketplace:Unsubscribe"],
    "Resource": "*",
    "Condition": {"StringEquals": {"aws:CalledViaLast": "bedrock.amazonaws.com"}}
  }
]
"""
REGION_PLACEHOLDER = "<region>"
ACCOUNT_PLACEHOLDER = "<account-id>"
#: AC-4.3: the four statements' actions plus the three log writes, and nothing else on the role.
EXPECTED_ROLE_ACTIONS = frozenset(
    {
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream",
        "bedrock:ListInferenceProfiles",
        "bedrock:GetInferenceProfile",
        "aws-marketplace:ViewSubscriptions",
        "aws-marketplace:Subscribe",
        "aws-marketplace:Unsubscribe",
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents",
    }
)
LOG_WRITE_ACTIONS = frozenset({"logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"})
LOG_ACTION_PREFIX = "logs:"
#: Secrets Manager's action prefix: no action of the role may read the token (AC-4.3).
TOKEN_STORE_ACTION_PREFIX = "secretsmanager:"
#: CodeBuild's action prefix: the report-group grants AC-4.5 excludes are ``codebuild:`` actions.
CODEBUILD_ACTION_PREFIX = "codebuild:"

# AC-4.4: the log group.
LOG_GROUP_NAME = "LogGroupName"
RETENTION_IN_DAYS = "RetentionInDays"
ONE_YEAR_IN_DAYS = 365
DELETE = "Delete"

# AC-4.5 to AC-4.7: the project.
NAME = "Name"
SOURCE = "Source"
LOCATION = "Location"
REPORT_BUILD_STATUS = "ReportBuildStatus"
BUILD_SPEC = "BuildSpec"
TRIGGERS = "Triggers"
WEBHOOK = "Webhook"
FILTER_GROUPS = "FilterGroups"
PATTERN = "Pattern"
EXCLUDE_MATCHED_PATTERN = "ExcludeMatchedPattern"
ENVIRONMENT = "Environment"
IMAGE = "Image"
COMPUTE_TYPE = "ComputeType"
PRIVILEGED_MODE = "PrivilegedMode"
TIMEOUT_IN_MINUTES = "TimeoutInMinutes"
QUEUED_TIMEOUT_IN_MINUTES = "QueuedTimeoutInMinutes"
CONCURRENT_BUILD_LIMIT = "ConcurrentBuildLimit"
BADGE_ENABLED = "BadgeEnabled"
LOGS_CONFIG = "LogsConfig"
CLOUD_WATCH_LOGS = "CloudWatchLogs"
GROUP_NAME = "GroupName"
STATUS = "Status"
SERVICE_ROLE = "ServiceRole"
REPOSITORY_LOCATION = "https://github.com/Bestehorn/SoftwareFactoryFramework.git"
BUILD_IMAGE = "aws/codebuild/standard:7.0"
SMALL_COMPUTE = "BUILD_GENERAL1_SMALL"
BUILD_TIMEOUT_MINUTES = 120
QUEUED_TIMEOUT_MINUTES = 30
CONCURRENT_BUILDS = 4
ENABLED = "ENABLED"
#: AC-4.6: the glossary's filter group, its filters in order; an absent ``ExcludeMatchedPattern`` reads as false.
FILTER_GROUP = [
    {TYPE: "EVENT", PATTERN: "WORKFLOW_JOB_QUEUED", EXCLUDE_MATCHED_PATTERN: False},
    {TYPE: "ACTOR_ACCOUNT_ID", PATTERN: "^35574067$", EXCLUDE_MATCHED_PATTERN: False},
    {TYPE: "WORKFLOW_NAME", PATTERN: "^client-contract$", EXCLUDE_MATCHED_PATTERN: False},
]

# AC-4.8: the outputs.
PROJECT_NAME_OUTPUT = "RunnerProjectName"
LABEL_PREFIX_OUTPUT = "RunnerLabelPrefix"

#: The property a ``Ref`` of each resource type returns: its physical name.
REF_NAME_PROPERTIES = {PROJECT_TYPE: NAME, LOG_GROUP_TYPE: LOG_GROUP_NAME, ROLE_TYPE: ROLE_NAME}


@dataclass(frozen=True)
class ExpectedRunnerStack:
    """One fixture entry's runner stack as the criteria and the glossary spell it, every value a literal."""

    entry: str
    account_id: str
    region: str
    version_id: str
    stack_id: str
    token_reference: str
    role_name: str
    role_arn: str
    project_name: str
    project_arn: str
    log_group_name: str
    log_group_arn: str
    log_streams_arn: str
    label_prefix: str


RUNNER_STACKS = [
    pytest.param(
        ExpectedRunnerStack(
            entry="dev",
            account_id="111111111111",
            region="eu-central-1",
            version_id="3f2b8c1e-5d4a-4e7b-9c6f-1a2b3c4d5e6f",
            stack_id="SffRunner-dev",
            token_reference=(
                "{{resolve:secretsmanager:sff/codebuild/github-token:SecretString:::"
                "3f2b8c1e-5d4a-4e7b-9c6f-1a2b3c4d5e6f}}"
            ),
            role_name="sff-codebuild-runner-role-dev",
            role_arn="arn:aws:iam::111111111111:role/sff-codebuild-runner-role-dev",
            project_name="sff-github-actions-runner-dev",
            project_arn="arn:aws:codebuild:eu-central-1:111111111111:project/sff-github-actions-runner-dev",
            log_group_name="/aws/codebuild/sff-github-actions-runner-dev",
            log_group_arn=(
                "arn:aws:logs:eu-central-1:111111111111:log-group:/aws/codebuild/sff-github-actions-runner-dev"
            ),
            log_streams_arn=(
                "arn:aws:logs:eu-central-1:111111111111:log-group:/aws/codebuild/sff-github-actions-runner-dev:*"
            ),
            label_prefix="codebuild-sff-github-actions-runner-dev",
        ),
        id="dev",
    ),
    pytest.param(
        ExpectedRunnerStack(
            entry="staging",
            account_id="222222222222",
            region="us-west-2",
            version_id="8a7d6e5f-4c3b-4a29-8b1c-0d9e8f7a6b5c",
            stack_id="SffRunner-staging",
            token_reference=(
                "{{resolve:secretsmanager:sff/codebuild/github-token:SecretString:::"
                "8a7d6e5f-4c3b-4a29-8b1c-0d9e8f7a6b5c}}"
            ),
            role_name="sff-codebuild-runner-role-staging",
            role_arn="arn:aws:iam::222222222222:role/sff-codebuild-runner-role-staging",
            project_name="sff-github-actions-runner-staging",
            project_arn="arn:aws:codebuild:us-west-2:222222222222:project/sff-github-actions-runner-staging",
            log_group_name="/aws/codebuild/sff-github-actions-runner-staging",
            log_group_arn=(
                "arn:aws:logs:us-west-2:222222222222:log-group:/aws/codebuild/sff-github-actions-runner-staging"
            ),
            log_streams_arn=(
                "arn:aws:logs:us-west-2:222222222222:log-group:/aws/codebuild/sff-github-actions-runner-staging:*"
            ),
            label_prefix="codebuild-sff-github-actions-runner-staging",
        ),
        id="staging",
    ),
]


@dataclass(frozen=True)
class Renderer:
    """Resolves the intrinsics in a value of one stack's template from the stack's own resources and its entry's
    account and region, so the value compares with the literal a criterion spells; anything else fails on an
    assertion naming what could not be rendered."""

    resources: Mapping[str, Any]
    account_id: str
    region: str

    def render(self, *, value: Any) -> Any:
        """``value`` with every ``Ref``, ``Fn::GetAtt`` and ``Fn::Join`` in it resolved."""
        if isinstance(value, list):
            return [self.render(value=item) for item in value]
        if not isinstance(value, Mapping):
            return value
        if len(value) == 1:
            key, argument = next(iter(value.items()))
            if key == REF:
                return self.ref(name=argument)
            if key == FN_GET_ATT:
                return self.get_att(argument=argument)
            if key == FN_JOIN:
                return self.join(argument=argument)
        unknown = sorted(key for key in value if str(key).startswith(INTRINSIC_PREFIX))
        assert not unknown, f"cannot render the intrinsics {unknown} in {value!r}"
        return {key: self.render(value=item) for key, item in value.items()}

    def string(self, *, value: Any, label: str) -> str:
        """``value`` rendered, asserting that it renders to a string."""
        rendered = self.render(value=value)
        assert isinstance(rendered, str), f"{label} renders to {rendered!r}, not a string"
        return rendered

    def resource(self, *, logical_id: Any) -> Mapping[str, Any]:
        assert isinstance(logical_id, str) and logical_id in self.resources, (
            f"the stack declares no resource {logical_id!r}; it declares {sorted(self.resources)}"
        )
        return self.resources[logical_id]

    def ref(self, *, name: Any) -> str:
        """A pseudo parameter's value, or the physical name a ``Ref`` of a named resource returns."""
        pseudo_parameters = {
            AWS_PARTITION: PARTITION,
            AWS_REGION: self.region,
            AWS_ACCOUNT_ID: self.account_id,
            AWS_URL_SUFFIX: URL_SUFFIX,
        }
        if isinstance(name, str) and name in pseudo_parameters:
            return pseudo_parameters[name]
        resource = self.resource(logical_id=name)
        name_property = REF_NAME_PROPERTIES.get(resource.get(TYPE))
        assert name_property is not None, f"cannot render a Ref of the {resource.get(TYPE)} {name!r}"
        return self.string(value=resource.get(PROPERTIES, {}).get(name_property), label=f"{name}.{name_property}")

    def get_att(self, *, argument: Any) -> str:
        """The ARN ``Fn::GetAtt [<logical id>, Arn]`` returns for a role or a log group (CloudFormation's return
        values: a role's ``arn:aws:iam::<account>:role<path><name>``, a log group's ARN with a trailing ``:*``)."""
        assert isinstance(argument, list) and len(argument) == TWO_ITEMS, f"cannot render Fn::GetAtt {argument!r}"
        logical_id, attribute = argument
        assert attribute == ARN_ATTRIBUTE, f"cannot render Fn::GetAtt {logical_id}.{attribute}"
        resource_type = self.resource(logical_id=logical_id).get(TYPE)
        name = self.ref(name=logical_id)
        if resource_type == ROLE_TYPE:
            path = self.string(
                value=self.resource(logical_id=logical_id).get(PROPERTIES, {}).get(ROLE_PATH, DEFAULT_ROLE_PATH),
                label=f"{logical_id}.{ROLE_PATH}",
            )
            return f"arn:{PARTITION}:iam::{self.account_id}:role{path}{name}"
        assert resource_type == LOG_GROUP_TYPE, f"cannot render Fn::GetAtt on the {resource_type} {logical_id!r}"
        return f"arn:{PARTITION}:logs:{self.region}:{self.account_id}:log-group:{name}:*"

    def join(self, *, argument: Any) -> str:
        assert isinstance(argument, list) and len(argument) == TWO_ITEMS, f"cannot render Fn::Join {argument!r}"
        separator, parts = argument
        assert isinstance(separator, str) and isinstance(parts, list), f"cannot render Fn::Join {argument!r}"
        return separator.join(self.string(value=part, label=FN_JOIN) for part in parts)


def runner_template(*, apps: Any, expected: ExpectedRunnerStack) -> Mapping[str, Any]:
    """The JSON template of ``expected``'s runner stack in the two-entry app. The fixture's helper fails first on an
    app without the stack; then the entry and the version id the fixture built it from must be ``expected``'s."""
    built = apps.two_entry
    template = built.template(stack_id=expected.stack_id)
    entries = {entry.name: (entry.account_id, entry.region) for entry in built.accounts}
    assert entries.get(expected.entry) == (expected.account_id, expected.region), (
        f"the fixture's entries are {entries}, not {expected.entry!r} in {expected.account_id} {expected.region}"
    )
    assert built.token_versions.get(expected.entry) == expected.version_id, (
        f"the fixture gave {expected.entry!r} the version id {built.token_versions.get(expected.entry)!r}, not "
        f"{expected.version_id!r}"
    )
    document = template.to_json()
    assert isinstance(document, Mapping) and isinstance(document.get(RESOURCES), Mapping), (
        f"{expected.stack_id}'s template holds no {RESOURCES} object"
    )
    return document


def renderer_for(*, document: Mapping[str, Any], expected: ExpectedRunnerStack) -> Renderer:
    return Renderer(resources=document[RESOURCES], account_id=expected.account_id, region=expected.region)


def resources_of_type(*, document: Mapping[str, Any], resource_type: str) -> dict[str, Mapping[str, Any]]:
    return {
        logical_id: resource
        for logical_id, resource in document[RESOURCES].items()
        if resource.get(TYPE) == resource_type
    }


def only_resource(*, document: Mapping[str, Any], resource_type: str) -> tuple[str, Mapping[str, Any]]:
    """The logical id and the resource of the stack's one resource of ``resource_type``."""
    found = resources_of_type(document=document, resource_type=resource_type)
    assert len(found) == 1, f"the stack declares {len(found)} {resource_type} resources {sorted(found)}, not one"
    return next(iter(found.items()))


def properties_of(*, resource: Mapping[str, Any]) -> Mapping[str, Any]:
    properties = resource.get(PROPERTIES, {})
    assert isinstance(properties, Mapping), f"a resource has the {PROPERTIES} {properties!r}"
    return properties


def as_list(*, value: Any) -> list[Any]:
    """``value`` as a list: a list as itself, anything else as a one-item list."""
    return list(value) if isinstance(value, list) else [value]


def sorted_strings(*, value: Any, label: str) -> Any:
    """A rendered IAM value as sorted strings: a mapping key by key, a string or a list of strings as a sorted list."""
    if isinstance(value, Mapping):
        return {key: sorted_strings(value=item, label=f"{label}.{key}") for key, item in value.items()}
    items = as_list(value=value)
    assert all(isinstance(item, str) for item in items), f"{label} holds {items!r}, not strings"
    return sorted(items)


def normalized_statement(*, statement: Any, renderer: Renderer) -> dict[str, Any]:
    """An IAM statement rendered, its set-valued keys as sorted strings."""
    rendered = renderer.render(value=statement)
    assert isinstance(rendered, Mapping), f"a policy statement is {rendered!r}, not an object"
    normalized = dict(rendered)
    for key in SET_VALUED_KEYS & set(normalized):
        normalized[key] = sorted_strings(value=normalized[key], label=key)
    return normalized


def normalized_by_sid(*, statements: list[Any], renderer: Renderer) -> dict[Any, dict[str, Any]]:
    """Statements by their ``Sid``, each normalized; a repeated ``Sid`` fails on an assertion."""
    normalized = [normalized_statement(statement=statement, renderer=renderer) for statement in statements]
    by_sid = {statement.get(SID): statement for statement in normalized}
    assert len(by_sid) == len(normalized), f"the statements repeat a {SID}: {[item.get(SID) for item in normalized]}"
    return by_sid


def statement_actions(*, statement: Mapping[str, Any], renderer: Renderer) -> set[str]:
    return set(sorted_strings(value=renderer.render(value=statement.get(ACTION, [])), label=ACTION))


def the_role(*, document: Mapping[str, Any]) -> Mapping[str, Any]:
    return only_resource(document=document, resource_type=ROLE_TYPE)[1]


def role_statements(
    *, document: Mapping[str, Any], renderer: Renderer, expected: ExpectedRunnerStack
) -> list[Mapping[str, Any]]:
    """Every statement the role holds: its inline policies' and those of each ``AWS::IAM::Policy`` attached to it."""
    role_properties = properties_of(resource=the_role(document=document))
    inline = [policy.get(POLICY_DOCUMENT, {}) for policy in as_list(value=role_properties.get(POLICIES, []))]
    attached = [
        properties_of(resource=policy).get(POLICY_DOCUMENT, {})
        for policy in resources_of_type(document=document, resource_type=POLICY_TYPE).values()
        if expected.role_name in as_list(value=renderer.render(value=properties_of(resource=policy).get(ROLES, [])))
    ]
    return [statement for policy in inline + attached for statement in as_list(value=policy.get(STATEMENT, []))]


def role_actions(*, document: Mapping[str, Any], renderer: Renderer, expected: ExpectedRunnerStack) -> set[str]:
    """Every action of every statement the role holds."""
    statements = role_statements(document=document, renderer=renderer, expected=expected)
    return {action for statement in statements for action in statement_actions(statement=statement, renderer=renderer)}


def plan_statements(*, expected: ExpectedRunnerStack) -> list[Any]:
    """Plan §11's four statements with the entry's region and account in place of ``<region>`` and ``<account-id>``."""
    text = PLAN_STATEMENTS_JSON.replace(REGION_PLACEHOLDER, expected.region)
    return list(json.loads(s=text.replace(ACCOUNT_PLACEHOLDER, expected.account_id)))


def trust_statement(*, expected: ExpectedRunnerStack) -> dict[str, Any]:
    """AC-4.2's one trust statement: CodeBuild, for this project of this account only."""
    return {
        EFFECT: ALLOW,
        PRINCIPAL: {SERVICE: CODEBUILD_SERVICE},
        ACTION: ASSUME_ROLE,
        CONDITION: {
            STRING_EQUALS: {SOURCE_ACCOUNT: expected.account_id},
            ARN_LIKE: {SOURCE_ARN: expected.project_arn},
        },
    }


def project_properties(*, document: Mapping[str, Any]) -> Mapping[str, Any]:
    return properties_of(resource=only_resource(document=document, resource_type=PROJECT_TYPE)[1])


def normalized_filter_group(*, group: Any) -> list[Any]:
    """A webhook filter group's filters in their order, an absent ``ExcludeMatchedPattern`` read as false."""
    filters = as_list(value=group)
    assert all(isinstance(webhook_filter, Mapping) for webhook_filter in filters), f"a filter group is {group!r}"
    return [
        {**webhook_filter, EXCLUDE_MATCHED_PATTERN: webhook_filter.get(EXCLUDE_MATCHED_PATTERN, False)}
        for webhook_filter in filters
    ]


# AC-4.1


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_source_credential_is_github_by_token_at_the_fixture_s_version(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    logical_id, credential = only_resource(document=document, resource_type=SOURCE_CREDENTIAL_TYPE)
    assert logical_id == RECORDED_CREDENTIAL_LOGICAL_ID, (
        f"{expected.stack_id}'s source credential has the logical id {logical_id!r}, not the recorded "
        f"{RECORDED_CREDENTIAL_LOGICAL_ID!r}: a new one would replace the account's one credential (D0.4)"
    )
    properties = properties_of(resource=credential)
    found = {key: renderer.render(value=properties.get(key)) for key in (SERVER_TYPE, AUTH_TYPE, TOKEN)}
    assert found == {SERVER_TYPE: GITHUB, AUTH_TYPE: PERSONAL_ACCESS_TOKEN, TOKEN: expected.token_reference}


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_credential_is_declared_under_the_construct_id_github_source_credential(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    """The construct ``GitHubSourceCredential`` of the stack declares the one source credential, the template's."""
    stack = synthesized_apps.two_entry.stack(stack_id=expected.stack_id)
    runner_template(apps=synthesized_apps, expected=expected)
    credential = stack.node.try_find_child(id=CREDENTIAL_CONSTRUCT_ID)
    assert isinstance(credential, Construct), (
        f"{expected.stack_id} holds no construct {CREDENTIAL_CONSTRUCT_ID!r}; its children are "
        f"{sorted(child.node.id for child in stack.node.children)}"
    )
    declared = [
        (construct.cfn_resource_type, stack.get_logical_id(element=construct))
        for construct in credential.node.find_all()
        if isinstance(construct, CfnResource)
    ]
    assert declared == [(SOURCE_CREDENTIAL_TYPE, RECORDED_CREDENTIAL_LOGICAL_ID)]


# AC-4.2


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_role_is_named_for_the_entry(synthesized_apps: Any, expected: ExpectedRunnerStack) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    properties = properties_of(resource=the_role(document=document))
    assert renderer.render(value=properties.get(ROLE_NAME)) == expected.role_name


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_role_is_assumable_only_by_codebuild_for_this_project_of_this_account(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    trust = properties_of(resource=the_role(document=document)).get(ASSUME_ROLE_POLICY_DOCUMENT, {})
    statements = as_list(value=trust.get(STATEMENT, []))
    assert len(statements) == 1, f"{expected.stack_id}'s role is trusted by {len(statements)} statements, not one"
    found = normalized_statement(statement=statements[0], renderer=renderer)
    found.pop(SID, None)
    assert found == normalized_statement(statement=trust_statement(expected=expected), renderer=renderer)


# AC-4.3


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_role_s_one_inline_policy_holds_plan_11_s_four_statements(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    policies = as_list(value=properties_of(resource=the_role(document=document)).get(POLICIES, []))
    assert len(policies) == 1, f"{expected.stack_id}'s role carries {len(policies)} inline policies, not one"
    statements = as_list(value=policies[0].get(POLICY_DOCUMENT, {}).get(STATEMENT, []))
    wanted = plan_statements(expected=expected)
    assert len(statements) == len(wanted), (
        f"{expected.stack_id}'s inline policy holds {len(statements)} statements, not plan §11's {len(wanted)}"
    )
    found = normalized_by_sid(statements=statements, renderer=renderer)
    assert found == normalized_by_sid(statements=wanted, renderer=renderer)


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_role_s_actions_across_all_its_policies_are_exactly_the_plan_s_and_the_log_writes(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    statements = role_statements(document=document, renderer=renderer, expected=expected)
    negated = [statement for statement in statements if NOT_ACTION in statement]
    assert not negated, f"{expected.stack_id}'s role holds {NOT_ACTION} statements {negated}, which grant the rest"
    assert role_actions(document=document, renderer=renderer, expected=expected) == EXPECTED_ROLE_ACTIONS


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_role_has_no_managed_policy_and_no_secrets_manager_action(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    managed = properties_of(resource=the_role(document=document)).get(MANAGED_POLICY_ARNS)
    assert not managed, f"{expected.stack_id}'s role has the {MANAGED_POLICY_ARNS} {managed!r}"
    actions = role_actions(document=document, renderer=renderer, expected=expected)
    readers = sorted(action for action in actions if action.lower().startswith(TOKEN_STORE_ACTION_PREFIX))
    assert not readers, f"{expected.stack_id}'s role holds the Secrets Manager actions {readers}"


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_every_log_write_is_granted_on_the_project_s_log_group_only(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    """Every statement holding a ``logs:`` action names only the group's ARN and its ``:*`` form, and the three log
    writes are each granted there."""
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    group = {expected.log_group_arn, expected.log_streams_arn}
    granted: set[str] = set()
    for statement in role_statements(document=document, renderer=renderer, expected=expected):
        actions = statement_actions(statement=statement, renderer=renderer)
        log_actions = {action for action in actions if action.lower().startswith(LOG_ACTION_PREFIX)}
        if not log_actions:
            continue
        assert NOT_RESOURCE not in statement, f"{expected.stack_id}'s role grants {sorted(log_actions)} by NotResource"
        resources = set(sorted_strings(value=renderer.render(value=statement.get(RESOURCE, [])), label=RESOURCE))
        assert resources and resources <= group, (
            f"{expected.stack_id}'s role grants {sorted(log_actions)} on {sorted(resources)}, beyond {sorted(group)}"
        )
        granted |= log_actions
    assert granted == LOG_WRITE_ACTIONS


# AC-4.4


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_log_group_is_named_for_the_project_kept_a_year_and_destroyed_with_the_stack(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    _logical_id, group = only_resource(document=document, resource_type=LOG_GROUP_TYPE)
    properties = properties_of(resource=group)
    found = {
        LOG_GROUP_NAME: renderer.render(value=properties.get(LOG_GROUP_NAME)),
        RETENTION_IN_DAYS: properties.get(RETENTION_IN_DAYS),
        DELETION_POLICY: group.get(DELETION_POLICY),
        UPDATE_REPLACE_POLICY: group.get(UPDATE_REPLACE_POLICY),
    }
    assert found == {
        LOG_GROUP_NAME: expected.log_group_name,
        RETENTION_IN_DAYS: ONE_YEAR_IN_DAYS,
        DELETION_POLICY: DELETE,
        UPDATE_REPLACE_POLICY: DELETE,
    }


# AC-4.5


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_project_builds_this_repository_on_a_webhook_without_status_reports_or_buildspec(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    properties = project_properties(document=document)
    source = properties.get(SOURCE, {})
    found = {
        NAME: renderer.render(value=properties.get(NAME)),
        TYPE: source.get(TYPE),
        LOCATION: source.get(LOCATION),
        REPORT_BUILD_STATUS: source.get(REPORT_BUILD_STATUS),
        WEBHOOK: properties.get(TRIGGERS, {}).get(WEBHOOK),
    }
    assert found == {
        NAME: expected.project_name,
        TYPE: GITHUB,
        LOCATION: REPOSITORY_LOCATION,
        REPORT_BUILD_STATUS: False,
        WEBHOOK: True,
    }
    assert BUILD_SPEC not in source, f"{expected.stack_id}'s project declares the buildspec {source[BUILD_SPEC]!r}"


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_project_runs_standard_7_0_small_unprivileged_within_plan_11_s_limits(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    """Image, compute type, privileged mode off (absent reads as off), the two timeouts and the concurrency limit."""
    document = runner_template(apps=synthesized_apps, expected=expected)
    properties = project_properties(document=document)
    environment = properties.get(ENVIRONMENT, {})
    found = {
        IMAGE: environment.get(IMAGE),
        COMPUTE_TYPE: environment.get(COMPUTE_TYPE),
        PRIVILEGED_MODE: environment.get(PRIVILEGED_MODE, False),
        TIMEOUT_IN_MINUTES: properties.get(TIMEOUT_IN_MINUTES),
        QUEUED_TIMEOUT_IN_MINUTES: properties.get(QUEUED_TIMEOUT_IN_MINUTES),
        CONCURRENT_BUILD_LIMIT: properties.get(CONCURRENT_BUILD_LIMIT),
    }
    assert found == {
        IMAGE: BUILD_IMAGE,
        COMPUTE_TYPE: SMALL_COMPUTE,
        PRIVILEGED_MODE: False,
        TIMEOUT_IN_MINUTES: BUILD_TIMEOUT_MINUTES,
        QUEUED_TIMEOUT_IN_MINUTES: QUEUED_TIMEOUT_MINUTES,
        CONCURRENT_BUILD_LIMIT: CONCURRENT_BUILDS,
    }


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_project_logs_to_its_log_group_and_runs_as_the_role(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    properties = project_properties(document=document)
    cloud_watch_logs = properties.get(LOGS_CONFIG, {}).get(CLOUD_WATCH_LOGS, {})
    found = {
        STATUS: cloud_watch_logs.get(STATUS),
        GROUP_NAME: renderer.render(value=cloud_watch_logs.get(GROUP_NAME)),
        SERVICE_ROLE: renderer.render(value=properties.get(SERVICE_ROLE)),
    }
    assert found == {STATUS: ENABLED, GROUP_NAME: expected.log_group_name, SERVICE_ROLE: expected.role_arn}


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_project_has_no_badge_and_its_role_no_report_group_permission(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    """No badge (absent reads as none), and no ``codebuild:`` action, the report-group grants', on the role."""
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    badge = project_properties(document=document).get(BADGE_ENABLED, False)
    assert badge is False, f"{expected.stack_id}'s project has {BADGE_ENABLED} {badge!r}"
    actions = role_actions(document=document, renderer=renderer, expected=expected)
    report_grants = sorted(action for action in actions if action.lower().startswith(CODEBUILD_ACTION_PREFIX))
    assert not report_grants, f"{expected.stack_id}'s role holds the CodeBuild actions {report_grants}"


# AC-4.6


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_webhook_holds_exactly_the_one_filter_group(synthesized_apps: Any, expected: ExpectedRunnerStack) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    groups = project_properties(document=document).get(TRIGGERS, {}).get(FILTER_GROUPS)
    assert isinstance(groups, list), f"{expected.stack_id}'s project has the {FILTER_GROUPS} {groups!r}"
    assert [normalized_filter_group(group=group) for group in groups] == [FILTER_GROUP]


# AC-4.7


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_project_depends_on_the_source_credential(synthesized_apps: Any, expected: ExpectedRunnerStack) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    credential_id, _credential = only_resource(document=document, resource_type=SOURCE_CREDENTIAL_TYPE)
    _project_id, project = only_resource(document=document, resource_type=PROJECT_TYPE)
    depends_on = as_list(value=project.get(DEPENDS_ON, []))
    assert credential_id in depends_on, (
        f"{expected.stack_id}'s project depends on {depends_on}, not on the source credential {credential_id!r}"
    )


# AC-4.8


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_stack_outputs_the_project_name_and_the_runner_label_prefix(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    document = runner_template(apps=synthesized_apps, expected=expected)
    renderer = renderer_for(document=document, expected=expected)
    outputs = document.get(OUTPUTS, {})
    names = (PROJECT_NAME_OUTPUT, LABEL_PREFIX_OUTPUT)
    found = {name: renderer.render(value=outputs.get(name, {}).get(VALUE)) for name in names}
    assert found == {PROJECT_NAME_OUTPUT: expected.project_name, LABEL_PREFIX_OUTPUT: expected.label_prefix}


# UB-4


@pytest.mark.parametrize(argnames="expected", argvalues=RUNNER_STACKS)
def test_the_runner_stack_declares_no_identity_provider_iam_user_or_access_key(
    synthesized_apps: Any, expected: ExpectedRunnerStack
) -> None:
    """The stack's resource types are exactly D5's set, so none of UB-4's identity resources."""
    document = runner_template(apps=synthesized_apps, expected=expected)
    types = {resource.get(TYPE) for resource in document[RESOURCES].values()}
    identities = sorted(types & IDENTITY_TYPES)
    assert not identities, f"{expected.stack_id} declares the identity resources {identities} (UB-4)"
    assert types == RUNNER_STACK_TYPES, (
        f"{expected.stack_id} declares the resource types {sorted(map(str, types))}, not {sorted(RUNNER_STACK_TYPES)}"
    )
