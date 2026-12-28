"""The runner stack (issue #99, design.md D5; requirements AC-4.1 to AC-4.8 and UB-4).

``SffRunnerStack`` is plan §11's CodeBuild runner of one entry, every physical name ending in ``-<env>`` (DL-003):

1. the GitHub source credential, its ``Token`` the dynamic reference to the token secret at the version id the deploy
   command read (D0.3). A rotated token is a new version id, so a changed ``Token``, which is what makes
   CloudFormation re-read the secret; the construct id and the server type never change, because a replacement would
   declare a second credential and then delete the account's one (D0.4);
2. the service role, trusted by CodeBuild for this project of this account only, with plan §11's four Bedrock and
   Marketplace statements as its one inline policy and nothing on Secrets Manager: CloudFormation resolves the token
   as the bootstrap's execution role, and CodeBuild uses its stored credential itself (D0.3);
3. the project's log group, kept a year and destroyed with the stack. The project's logging grants give the role the
   log writes on it, which together are plan §11's ``RunnerProjectLogs`` statement (D0.6);
4. the project, with no buildspec, which a runner build ignores (the gateway's ``CiRunnerStack``);
5. the webhook's one filter group, written through an L1 override because ``FilterGroup`` has no workflow-name
   condition (D0.5; chess ``CiRunnerProject`` ``_workflow_name_filter_groups``);
6. the project's dependency on the credential, which CDK does not add (D0.4);
7. the outputs ``RunnerProjectName`` and ``RunnerLabelPrefix`` (the gateway's ``runner_label_prefix``).

The role's trust names the project by a literal ARN, not by reading the project, because the project references the
role (chess ``codebuild_runner_service_role``: the reverse is a cycle).
"""

from __future__ import annotations

from typing import Any, cast

from aws_cdk import CfnOutput, Duration, RemovalPolicy, SecretValue, Stack
from aws_cdk import aws_codebuild as codebuild
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
from constructs import Construct

from cdk.accounts import AccountEntry
from cdk.settings import (
    BUILD_TIMEOUT_MINUTES,
    CONCURRENT_BUILD_LIMIT,
    CONDITION_ARN_LIKE,
    CONDITION_STRING_EQUALS,
    FILTER_GROUP,
    FILTER_PATTERN_KEY,
    FILTER_TYPE_KEY,
    GITHUB_OWNER,
    GITHUB_REPO,
    QUEUED_TIMEOUT_MINUTES,
    RUNNER_POLICY_NAME,
    SOURCE_ACCOUNT_KEY,
    SOURCE_ARN_KEY,
    TOKEN_SECRET_NAME,
    label_prefix,
    log_group_name,
    project_arn,
    project_name,
    role_name,
)

# The construct ids under the stack (D5). The credential's is fixed for good: its logical id derives from it (D0.4).
CREDENTIAL_CONSTRUCT_ID = "GitHubSourceCredential"
ROLE_CONSTRUCT_ID = "ServiceRole"
LOG_GROUP_CONSTRUCT_ID = "BuildLogs"
PROJECT_CONSTRUCT_ID = "RunnerProject"
# The outputs (AC-4.8).
PROJECT_NAME_OUTPUT_ID = "RunnerProjectName"
LABEL_PREFIX_OUTPUT_ID = "RunnerLabelPrefix"

#: The service that assumes the role (plan §11 "Trust policy").
CODEBUILD_SERVICE_PRINCIPAL = "codebuild.amazonaws.com"
#: The project property the filter group replaces (D5 step 5).
FILTER_GROUPS_PROPERTY_PATH = "Triggers.FilterGroups"

# Plan §11 "Permissions policy": the four statements' ids, actions and condition keys (D5 step 2; AC-4.3).
INVOKE_PROFILES_SID = "InvokeAnthropicInferenceProfiles"
INVOKE_MODELS_SID = "InvokeAnthropicModelsThroughProfiles"
DISCOVER_PROFILES_SID = "DiscoverInferenceProfiles"
MARKETPLACE_SID = "FirstUseMarketplaceSubscription"
INVOKE_ACTIONS = ("bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream")
DISCOVER_ACTIONS = ("bedrock:ListInferenceProfiles", "bedrock:GetInferenceProfile")
MARKETPLACE_ACTIONS = ("aws-marketplace:ViewSubscriptions", "aws-marketplace:Subscribe", "aws-marketplace:Unsubscribe")
#: The Anthropic foundation models, in a region and region-less (the ARN a global profile is authorized against).
ANTHROPIC_FOUNDATION_MODELS = (
    "arn:aws:bedrock:*::foundation-model/anthropic.*",
    "arn:aws:bedrock:::foundation-model/anthropic.*",
)
#: Every resource: the Marketplace subscription actions name no resource.
ALL_RESOURCES = "*"
CONDITION_STRING_LIKE = "StringLike"
INFERENCE_PROFILE_ARN_KEY = "bedrock:InferenceProfileArn"
CALLED_VIA_LAST_KEY = "aws:CalledViaLast"
BEDROCK_SERVICE_PRINCIPAL = "bedrock.amazonaws.com"


def _bedrock_arn(*, entry: AccountEntry, resource: str) -> str:
    """A Bedrock ARN in the entry's region and account."""
    return f"arn:aws:bedrock:{entry.region}:{entry.account_id}:{resource}"


def runner_trust_principal(*, entry: AccountEntry) -> iam.ServicePrincipal:
    """CodeBuild, for the entry's project of the entry's account only (plan §11 "Trust policy"; AC-4.2)."""
    return iam.ServicePrincipal(
        service=CODEBUILD_SERVICE_PRINCIPAL,
        conditions={
            CONDITION_STRING_EQUALS: {SOURCE_ACCOUNT_KEY: entry.account_id},
            CONDITION_ARN_LIKE: {SOURCE_ARN_KEY: project_arn(entry=entry)},
        },
    )


def runner_policy(*, entry: AccountEntry) -> iam.PolicyDocument:
    """Plan §11's four statements with the entry's region and account (AC-4.3): Anthropic models only through the
    region's inference profiles, profile discovery, and the first-use Marketplace subscription when Bedrock calls."""
    anthropic_profiles = _bedrock_arn(entry=entry, resource="inference-profile/*anthropic.*")
    return iam.PolicyDocument(
        statements=[
            iam.PolicyStatement(sid=INVOKE_PROFILES_SID, actions=list(INVOKE_ACTIONS), resources=[anthropic_profiles]),
            iam.PolicyStatement(
                sid=INVOKE_MODELS_SID,
                actions=list(INVOKE_ACTIONS),
                resources=list(ANTHROPIC_FOUNDATION_MODELS),
                conditions={CONDITION_STRING_LIKE: {INFERENCE_PROFILE_ARN_KEY: anthropic_profiles}},
            ),
            iam.PolicyStatement(
                sid=DISCOVER_PROFILES_SID,
                actions=list(DISCOVER_ACTIONS),
                resources=[
                    _bedrock_arn(entry=entry, resource="inference-profile/*"),
                    _bedrock_arn(entry=entry, resource="application-inference-profile/*"),
                ],
            ),
            iam.PolicyStatement(
                sid=MARKETPLACE_SID,
                actions=list(MARKETPLACE_ACTIONS),
                resources=[ALL_RESOURCES],
                conditions={CONDITION_STRING_EQUALS: {CALLED_VIA_LAST_KEY: BEDROCK_SERVICE_PRINCIPAL}},
            ),
        ]
    )


def filter_groups() -> list[list[dict[str, str]]]:
    """The webhook's ``Triggers.FilterGroups``: the one filter group, its filters in order (D5 step 5; AC-4.6)."""
    return [[{FILTER_TYPE_KEY: filter_type, FILTER_PATTERN_KEY: pattern} for filter_type, pattern in FILTER_GROUP]]


class SffRunnerStack(Stack):
    """One entry's CodeBuild runner: credential, role, log group, project, filter group and outputs (D5)."""

    def __init__(
        self, scope: Construct, construct_id: str, *, entry: AccountEntry, token_version_id: str, **kwargs: Any
    ) -> None:
        super().__init__(scope=scope, id=construct_id, **kwargs)
        self.entry = entry
        self.credential = codebuild.GitHubSourceCredentials(
            scope=self,
            id=CREDENTIAL_CONSTRUCT_ID,
            access_token=SecretValue.secrets_manager(secret_id=TOKEN_SECRET_NAME, version_id=token_version_id),
        )
        self.role = iam.Role(
            scope=self,
            id=ROLE_CONSTRUCT_ID,
            role_name=role_name(env=entry.name),
            assumed_by=runner_trust_principal(entry=entry),
            inline_policies={RUNNER_POLICY_NAME: runner_policy(entry=entry)},
        )
        self.log_group = logs.LogGroup(
            scope=self,
            id=LOG_GROUP_CONSTRUCT_ID,
            log_group_name=log_group_name(env=entry.name),
            retention=logs.RetentionDays.ONE_YEAR,
            removal_policy=RemovalPolicy.DESTROY,
        )
        self.project = self._runner_project()
        cast(codebuild.CfnProject, self.project.node.default_child).add_property_override(
            property_path=FILTER_GROUPS_PROPERTY_PATH, value=filter_groups()
        )
        self.project.node.add_dependency(self.credential)
        CfnOutput(scope=self, id=PROJECT_NAME_OUTPUT_ID, value=project_name(env=entry.name))
        CfnOutput(scope=self, id=LABEL_PREFIX_OUTPUT_ID, value=label_prefix(env=entry.name))

    def _runner_project(self) -> codebuild.Project:
        """The runner project (D5 step 4; AC-4.5): GitHub source with a webhook and no status reports, standard 7.0 on
        small compute, unprivileged, plan §11's limits, no badge, no report-group grants, logs to the log group."""
        return codebuild.Project(
            scope=self,
            id=PROJECT_CONSTRUCT_ID,
            project_name=project_name(env=self.entry.name),
            role=self.role,
            source=codebuild.Source.git_hub(
                owner=GITHUB_OWNER,
                repo=GITHUB_REPO,
                webhook=True,
                webhook_filters=[codebuild.FilterGroup.in_event_of(codebuild.EventAction.WORKFLOW_JOB_QUEUED)],
                report_build_status=False,
            ),
            environment=codebuild.BuildEnvironment(
                build_image=codebuild.LinuxBuildImage.STANDARD_7_0,
                compute_type=codebuild.ComputeType.SMALL,
                privileged=False,
            ),
            timeout=Duration.minutes(amount=BUILD_TIMEOUT_MINUTES),
            queued_timeout=Duration.minutes(amount=QUEUED_TIMEOUT_MINUTES),
            concurrent_build_limit=CONCURRENT_BUILD_LIMIT,
            grant_report_group_permissions=False,
            badge=False,
            logging=codebuild.LoggingOptions(
                cloud_watch=codebuild.CloudWatchLoggingOptions(log_group=self.log_group),
            ),
        )
