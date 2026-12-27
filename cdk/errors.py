"""The CDK app's errors (issue #99, design.md D1).

Every error the app, the token store, the verifier and the deploy command raise is a ``RunnerAppError``: its message
is the text a refusal or a failed step is logged with, and its ``details`` the same facts: a mapping (D2, D6), or the
verifier's list of mismatches (D8).
Neither ever holds the GitHub token or a stored secret value (AC-5.4).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional, Union


class RunnerAppError(Exception):
    """The base of every error the CDK app raises: a message and, optionally, its facts as ``details``."""

    def __init__(self, message: str, details: Optional[Union[Mapping[str, Any], Sequence[str]]] = None) -> None:
        super().__init__(message)
        self.details = details


class AccountsFileError(RunnerAppError):
    """The accounts file, or one of its entries, is refused (D2; AC-1.2 to AC-1.4)."""


class AppContextError(RunnerAppError):
    """A version context key holds a value that is not a version id (D3, D7; AC-2.3)."""


class TokenFileError(RunnerAppError):
    """The token file is refused; the error names only its path and the reason (D6; AC-5.1)."""


class AccountMismatchError(RunnerAppError):
    """The caller identity of an entry's session is another account than the entry's (D6, D7; AC-5.2)."""


class TokenStoreError(RunnerAppError):
    """Reading or writing the token secret failed (D6; AC-5.3)."""


class UnknownEntryError(RunnerAppError):
    """An ``--env`` names no entry of the accounts file (D7; AC-6.5)."""


class CdkCliMissingError(RunnerAppError):
    """No CDK CLI was found for a command that runs it (D7; AC-6.6)."""


class DeployStepError(RunnerAppError):
    """A CDK CLI call of a deploy step exited non-zero (D7; AC-6.7)."""


class VerificationError(RunnerAppError):
    """The deployed runner of an entry differs from the app's settings (D8; AC-7.2)."""
