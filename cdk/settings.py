"""The CDK app's names and values (issue #99, design.md D1 to D8).

Every physical name, stack id, context key and setting that the stacks, the token store, the verifier and the deploy
command use is defined here once. Each name that carries an entry is built from the entry by a helper here, so no
module of ``cdk/`` names an entry (AC-2.4). The tests do not read this module: their oracles are literals (design.md
Testing Strategy "Oracles").
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cdk.accounts import AccountEntry

#: The repository root, the parent of ``cdk/`` (D2's ``<root>``; the deploy command's working directory, D7).
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
#: The encoding of every file the app reads (D2, D6).
TEXT_ENCODING = "utf-8"

# The accounts file's keys (requirements glossary "Accounts file"), and the field label of an entry's name, after
# ``AccountEntry.name`` (D2).
ACCOUNTS_KEY = "accounts"
ACCOUNT_ID_KEY = "account_id"
PROFILE_KEY = "profile"
REGION_KEY = "region"
NAME_FIELD = "name"

# The keys of a refusal's ``details`` (D2, D6).
DETAIL_PATH = "path"
DETAIL_ENTRY = "entry"
DETAIL_FIELD = "field"
DETAIL_REASON = "reason"

# The shapes of an entry's name and fields, each applied with ``re.fullmatch`` (D2; AC-1.3). The profile admits no
# character ``cmd.exe`` interprets (design.md Security Considerations, "Process launch").
ENTRY_NAME_PATTERN = re.compile(r"[a-z][a-z0-9-]{0,15}")
ACCOUNT_ID_PATTERN = re.compile(r"[0-9]{12}")
REGION_PATTERN = re.compile(r"([a-z]+-)+[0-9]+")
PROFILE_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,64}")

#: The token secret in every entry's account and region (glossary "Token secret"; D4).
TOKEN_SECRET_NAME = "sff/codebuild/github-token"  # pragma: allowlist secret

# The repository the runner project serves (AC-4.5).
GITHUB_OWNER = "Bestehorn"
GITHUB_REPO = "SoftwareFactoryFramework"

#: The project's one webhook filter group, as (type, pattern) pairs in their order (glossary "The filter group").
FILTER_GROUP = (
    ("EVENT", "WORKFLOW_JOB_QUEUED"),
    ("ACTOR_ACCOUNT_ID", "^35574067$"),
    ("WORKFLOW_NAME", "^client-contract$"),
)
# The keys of a filter in the project's ``Triggers.FilterGroups`` (D5 step 5).
FILTER_TYPE_KEY = "Type"
FILTER_PATTERN_KEY = "Pattern"

# The service role's trust conditions: their operators and keys (D5 step 2; AC-4.2).
CONDITION_STRING_EQUALS = "StringEquals"
CONDITION_ARN_LIKE = "ArnLike"
SOURCE_ACCOUNT_KEY = "aws:SourceAccount"  # pragma: allowlist secret
SOURCE_ARN_KEY = "aws:SourceArn"

# The runner project's limits (AC-4.5; the concurrent-build limit is plan §11 step 7's).
BUILD_TIMEOUT_MINUTES = 120
QUEUED_TIMEOUT_MINUTES = 30
CONCURRENT_BUILD_LIMIT = 4
#: The log group's retention, one year, as CloudWatch Logs' ``retentionInDays`` reports it (AC-4.4, D8).
LOG_RETENTION_DAYS = 365

# The tag both stacks of an entry carry (AC-2.2).
TAG_KEY = "sff:component"
TAG_VALUE = "codebuild-runner"

#: The name of the role's one inline policy, plan §11's "Permissions policy" (D5; AC-4.3).
RUNNER_POLICY_NAME = "sff-codebuild-runner-permissions"


def token_stack_id(*, env: str) -> str:
    """The token stack's id, ``SffRunnerToken-<env>`` (glossary "Token stack, runner stack")."""
    return f"SffRunnerToken-{env}"


def runner_stack_id(*, env: str) -> str:
    """The runner stack's id, ``SffRunner-<env>`` (glossary "Token stack, runner stack")."""
    return f"SffRunner-{env}"


def context_key(*, env: str) -> str:
    """The CDK context key carrying the entry's token version id (glossary "Version context key")."""
    return f"sff:github-token-version-id:{env}"


def project_name(*, env: str) -> str:
    """The runner project's name, ``sff-github-actions-runner-<env>`` (AC-4.5; DL-003)."""
    return f"sff-github-actions-runner-{env}"


def role_name(*, env: str) -> str:
    """The service role's name, ``sff-codebuild-runner-role-<env>`` (AC-4.2; DL-003)."""
    return f"sff-codebuild-runner-role-{env}"


def log_group_name(*, env: str) -> str:
    """The project's log group, ``/aws/codebuild/<project name>`` (AC-4.4)."""
    return f"/aws/codebuild/{project_name(env=env)}"


def label_prefix(*, env: str) -> str:
    """The runner label prefix a workflow job names, ``codebuild-<project name>`` (AC-4.8)."""
    return f"codebuild-{project_name(env=env)}"


def project_arn(*, entry: AccountEntry) -> str:
    """The runner project's ARN in the entry's region and account, the role's ``aws:SourceArn`` (AC-4.2)."""
    return f"arn:aws:codebuild:{entry.region}:{entry.account_id}:project/{project_name(env=entry.name)}"


def role_arn(*, entry: AccountEntry) -> str:
    """The service role's ARN in the entry's account, the project's expected ``serviceRole`` (D8)."""
    return f"arn:aws:iam::{entry.account_id}:role/{role_name(env=entry.name)}"
