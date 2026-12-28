"""The token stack (issue #99, design.md D4; requirements AC-3.1 and UB-4).

``SffRunnerTokenStack`` holds the token secret of one entry's account and region, and nothing else: an L1
``CfnSecret`` with neither ``secret_string`` nor ``generate_secret_string``, so CloudFormation creates it empty
(design.md D0.1; the L2 ``Secret`` would generate a value). The secret starts with no version; ``python -m cdk.deploy
deploy`` writes its value through the token store (D6), and only then is the entry's runner stack synthesized (D3, D7).
No KMS key, rotation or resource policy is declared. The app tags the stack (D3), so the secret's only tag is
``sff:component``.
"""

from __future__ import annotations

from typing import Any

from aws_cdk import Stack
from aws_cdk import aws_secretsmanager as secretsmanager
from constructs import Construct

from cdk.accounts import AccountEntry
from cdk.settings import TOKEN_SECRET_NAME

#: The construct id of the token secret under the stack (D4).
TOKEN_SECRET_CONSTRUCT_ID = "GitHubToken"
#: The secret's description: who writes its value, and what it holds (D4).
TOKEN_SECRET_DESCRIPTION = (
    "The GitHub token of the CodeBuild runner's source credential. Its value is written by "
    "'python -m cdk.deploy deploy' (cdk/token_store.py), never by CloudFormation."
)


class SffRunnerTokenStack(Stack):
    """One entry's token secret, ``sff/codebuild/github-token``, created empty (D4)."""

    def __init__(self, scope: Construct, construct_id: str, *, entry: AccountEntry, **kwargs: Any) -> None:
        super().__init__(scope=scope, id=construct_id, **kwargs)
        self.entry = entry
        self.token_secret = secretsmanager.CfnSecret(
            scope=self,
            id=TOKEN_SECRET_CONSTRUCT_ID,
            name=TOKEN_SECRET_NAME,
            description=TOKEN_SECRET_DESCRIPTION,
        )
