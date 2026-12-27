"""The token store (issue #99, design.md D6; requirements AC-5.1 to AC-5.4).

``find_token_file`` names the token file a run reads: the checkout's own, else the main working tree's, which a linked
worktree shares the operator's saved token through (DL-011, DL-012). ``read_token`` gives the file's one token or
refuses the file with a ``TokenFileError`` naming only its path and the reason. ``store_token`` writes that token to
the entry's token secret only when it differs from the secret's current value, after checking that the session is
signed in to the entry's account, and returns the version id the runner stack's credential references.

Neither the token nor the secret's stored value is ever in a log record, an error's message or details, or an argv
(AC-5.4): the one log line of a store names the entry and ``stored`` or ``unchanged``.
"""

from __future__ import annotations

import logging
import re
import subprocess
from pathlib import Path
from typing import Any, Optional

from botocore.exceptions import ClientError

from cdk.accounts import AccountEntry
from cdk.errors import AccountMismatchError, TokenFileError, TokenStoreError
from cdk.settings import DETAIL_ENTRY, DETAIL_PATH, DETAIL_REASON, TEXT_ENCODING, TOKEN_SECRET_NAME

logger = logging.getLogger(name=__name__)

#: The token file, relative to a working tree (glossary "Token file"; D6).
TOKEN_FILE_NAME = Path("credentials/codebuild-github-token.txt")
#: The line of ``credentials/codebuild-github-token.txt.template``: a plain phrase, not token-shaped, which
#: ``read_token`` refuses (AC-8.6).
TOKEN_PLACEHOLDER = "Replace this line with the GitHub token of the CodeBuild runner"  # pragma: allowlist secret
#: The shape of a GitHub personal access token, applied with ``re.fullmatch`` (AC-5.1).
TOKEN_PATTERN = re.compile(r"(github_pat_|ghp_)[A-Za-z0-9_]+")

# The refusals of a token file, in D6's order, then the two a file that cannot be decoded or read meets (AC-5.1).
# None holds anything of the file's content.
_REASON_MISSING = "the file is missing; save the CodeBuild runner's GitHub token in it, on one line"
_REASON_EMPTY = "the file is empty"
_REASON_MORE_THAN_ONE_LINE = "the file holds more than one line"
_REASON_PLACEHOLDER = "the file holds the template's placeholder, not a token"
_REASON_NOT_TOKEN_SHAPED = f"the file's value does not match {TOKEN_PATTERN.pattern} in full"
_REASON_NOT_UTF8 = "the file is not UTF-8 text"
_REASON_UNREADABLE = "the file cannot be read: {cause}"

# D6's git call: git's common directory, whose parent is the main working tree.
GIT = "git"
GIT_COMMON_DIR_ARGUMENTS = ("rev-parse", "--path-format=absolute", "--git-common-dir")
GIT_EXIT_OK = 0
GIT_TIMEOUT_SECONDS = 60

# The AWS services the store calls, and the fields it reads of their responses and errors (D0.2).
STS_SERVICE = "sts"
SECRETS_MANAGER_SERVICE = "secretsmanager"  # pragma: allowlist secret
FIELD_ACCOUNT = "Account"
FIELD_SECRET_STRING = "SecretString"  # pragma: allowlist secret
FIELD_VERSION_ID = "VersionId"
FIELD_ERROR = "Error"
FIELD_CODE = "Code"
#: The code of a get on a secret that holds no value yet (D0.2).
NOT_FOUND_CODE = "ResourceNotFoundException"
# The API operations a ``TokenStoreError`` names.
GET_OPERATION = "GetSecretValue"
PUT_OPERATION = "PutSecretValue"

# The keys of an ``AccountMismatchError``'s and a ``TokenStoreError``'s ``details``, beside ``DETAIL_ENTRY``.
DETAIL_PROFILE = "profile"
DETAIL_EXPECTED_ACCOUNT = "expected_account"
DETAIL_ACTUAL_ACCOUNT = "actual_account"
DETAIL_OPERATION = "operation"
DETAIL_CODE = "code"

# The two outcomes the store's one log line names (AC-5.4).
OUTCOME_STORED = "stored"
OUTCOME_UNCHANGED = "unchanged"


def find_token_file(*, checkout: Path) -> Path:
    """``checkout``'s own token file when it is a file; else the main working tree's, whether or not it is a file, so
    a "missing" refusal names the file the operator saves; ``checkout``'s own when git cannot run or exits non-zero
    (D6; DL-011, DL-012; precedent ``test/forge/ephemeral.py`` ``find_test_credential``)."""
    own = checkout / TOKEN_FILE_NAME
    if own.is_file():
        return own
    try:
        completed = subprocess.run(
            args=[GIT, *GIT_COMMON_DIR_ARGUMENTS],
            cwd=checkout,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding=TEXT_ENCODING,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        logger.debug("git could not run in %s (%s); the token file is the checkout's own", checkout, error)
        return own
    common_directory = completed.stdout.strip()
    if completed.returncode != GIT_EXIT_OK or not common_directory:
        logger.debug(
            "git exited %s in %s (%s); the token file is the checkout's own",
            completed.returncode,
            checkout,
            completed.stderr.strip(),
        )
        return own
    return Path(common_directory).parent / TOKEN_FILE_NAME


def read_token(*, path: Path) -> str:
    """The token file's token, its content stripped of surrounding whitespace; refuses, in this order, a missing file,
    an empty one, more than one line, the placeholder and a value that does not full-match ``TOKEN_PATTERN``
    (AC-5.1)."""
    token = _file_text(path=path).strip()
    if not token:
        raise _refusal(path=path, reason=_REASON_EMPTY)
    if len(token.splitlines()) > 1:
        raise _refusal(path=path, reason=_REASON_MORE_THAN_ONE_LINE)
    if token == TOKEN_PLACEHOLDER:
        raise _refusal(path=path, reason=_REASON_PLACEHOLDER)
    if TOKEN_PATTERN.fullmatch(string=token) is None:
        raise _refusal(path=path, reason=_REASON_NOT_TOKEN_SHAPED)
    return token


def store_token(*, session: Any, entry: AccountEntry, token_path: Path) -> str:
    """D6: the version id of the entry's token secret holding the token of ``token_path``. The file is read before any
    AWS call; the session must be signed in to the entry's account before any Secrets Manager call (AC-5.2); an equal
    current value is left as it is, and a different or absent one is replaced by one put (AC-5.3)."""
    token = read_token(path=token_path)
    _check_identity(session=session, entry=entry)
    secrets_manager = session.client(service_name=SECRETS_MANAGER_SERVICE)
    current = _current_version(secrets_manager=secrets_manager, entry=entry)
    if current is not None and current.get(FIELD_SECRET_STRING) == token:
        version_id: str = current[FIELD_VERSION_ID]
        outcome = OUTCOME_UNCHANGED
    else:
        version_id = _put_token(secrets_manager=secrets_manager, entry=entry, token=token)
        outcome = OUTCOME_STORED
    logger.info("Entry %r: the token secret %s is %s", entry.name, TOKEN_SECRET_NAME, outcome)
    return version_id


def _refusal(*, path: Path, reason: str) -> TokenFileError:
    """The ``TokenFileError`` whose message is ``<path>: <reason>`` and whose details hold that path and reason."""
    return TokenFileError(message=f"{path}: {reason}", details={DETAIL_PATH: str(path), DETAIL_REASON: reason})


def _file_text(*, path: Path) -> str:
    """The token file's UTF-8 text; refuses a missing file, one that is not UTF-8 and one that cannot be read. The
    refusal is raised once the handler has ended, so it carries no cause and no context: a ``UnicodeDecodeError``
    holds the file's bytes."""
    try:
        return path.read_text(encoding=TEXT_ENCODING)
    except FileNotFoundError:
        reason = _REASON_MISSING
    except UnicodeDecodeError:
        reason = _REASON_NOT_UTF8
    except OSError as error:
        reason = _REASON_UNREADABLE.format(cause=error.strerror or type(error).__name__)
    raise _refusal(path=path, reason=reason) from None


def _check_identity(*, session: Any, entry: AccountEntry) -> None:
    """Refuse a session whose caller identity is another account than the entry's (AC-5.2)."""
    identity = session.client(service_name=STS_SERVICE).get_caller_identity()
    account_id = identity.get(FIELD_ACCOUNT)
    if account_id != entry.account_id:
        raise AccountMismatchError(
            message=(
                f"entry {entry.name!r}: profile {entry.profile!r} is signed in to account {account_id}, not the "
                f"entry's account {entry.account_id}"
            ),
            details={
                DETAIL_ENTRY: entry.name,
                DETAIL_PROFILE: entry.profile,
                DETAIL_EXPECTED_ACCOUNT: entry.account_id,
                DETAIL_ACTUAL_ACCOUNT: account_id,
            },
        )


def _current_version(*, secrets_manager: Any, entry: AccountEntry) -> Optional[dict[str, Any]]:
    """The token secret's current version as ``get_secret_value`` returns it, or ``None`` when the secret holds no
    value yet (``ResourceNotFoundException``); any other error code raises ``TokenStoreError`` (D6 step 3)."""
    try:
        response: dict[str, Any] = secrets_manager.get_secret_value(SecretId=TOKEN_SECRET_NAME)
    except ClientError as error:
        code = _error_code(error=error)
        if code == NOT_FOUND_CODE:
            return None
        raise _store_error(entry=entry, operation=GET_OPERATION, code=code) from None
    return response


def _put_token(*, secrets_manager: Any, entry: AccountEntry, token: str) -> str:
    """The id of the version ``put_secret_value`` writes ``token`` as; it now carries ``AWSCURRENT`` (D6 step 4)."""
    try:
        response = secrets_manager.put_secret_value(SecretId=TOKEN_SECRET_NAME, SecretString=token)
    except ClientError as error:
        raise _store_error(entry=entry, operation=PUT_OPERATION, code=_error_code(error=error)) from None
    version_id: str = response[FIELD_VERSION_ID]
    return version_id


def _error_code(*, error: ClientError) -> str:
    """The error code of a ``ClientError``, read from its response (``Error.Code``)."""
    return str(error.response.get(FIELD_ERROR, {}).get(FIELD_CODE, ""))


def _store_error(*, entry: AccountEntry, operation: str, code: str) -> TokenStoreError:
    """The ``TokenStoreError`` naming the entry, the failed operation on the token secret and its error code."""
    return TokenStoreError(
        message=f"entry {entry.name!r}: {operation} on the token secret {TOKEN_SECRET_NAME} failed with {code}",
        details={DETAIL_ENTRY: entry.name, DETAIL_OPERATION: operation, DETAIL_CODE: code},
    )
