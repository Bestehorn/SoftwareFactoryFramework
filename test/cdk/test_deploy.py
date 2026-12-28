"""The deploy command (issue #99, design.md D7; requirements AC-5.4, AC-6.1 to AC-6.7 and UB-3).

``cdk/deploy.py`` ``run`` is called with D7's keyword signature, the account entries written here, a token file under
pytest's temporary directory, a fake session factory and a fake process runner; ``main`` is called with an ``argv``
while ``cdk.deploy.load_accounts``, ``cdk.deploy.find_token_file``, ``subprocess.run``, ``shutil.which`` and
``boto3.session.Session`` are replaced. Proven: ``deploy`` runs D7's step table for each selected entry in file order
(AC-6.1); every CDK argv is the executable, the verb, the stack ids, ``--app`` with the current interpreter's
``-m cdk.app`` and ``--profile`` with the entry's profile, each deploy adding ``--exclusively`` and
``--require-approval never``, and ``app_command`` quotes an interpreter path holding a space for ``nt`` and ``posix``
(AC-6.2); ``synth`` and ``diff`` read the version id with ``describe_secret`` alone and name both stacks with the
``AWSCURRENT`` id in ``-c``, or, with no current version or no secret yet, the token stack alone and a log line
(AC-6.3); ``verify`` runs the verifier for each entry and starts no process (AC-6.4); ``--env`` selects entries, which
run in file order, and an unknown name is refused, naming the known entries, before anything is recorded (AC-6.5); a
missing CLI is refused before any step, the default runner starts a list from the repository root with neither
``shell`` nor ``env``, ``os.environ`` is the same before, at each CLI call and after, and a version id outside
DL-010's pattern fails its entry before any process starts, also as a property over generated ids (AC-6.6); a failed
step stops its entry, the next entry runs every step, each failure is logged as ``entry '<env>' failed at step
'<step>'`` and the command returns 1, and under ``synth`` and ``diff`` a ``describe_secret`` refused with another code
than ``ResourceNotFoundException`` is such a failure at the verb, its line naming the code, with no process started
for the entry (AC-6.3, AC-6.7); in a full ``deploy`` with the real token store, once succeeding and once each with a
refused get, a refused put and a runner-stack call exiting 1, neither the token nor the stored value is in a log
record captured at DEBUG or in an argv, and the token is only in the put's ``SecretString`` (AC-5.4); every AWS
operation a command makes is a read D6 to D8 name or the put on the token secret (UB-3); and
``python -m cdk.deploy --help``, run in-process through ``runpy`` as ``__main__``, exits 0 printing the usage (D7).

Oracles (Testing Strategy "Oracles"): stack ids, context keys, bootstrap targets, argv elements, step names, the
failure line, the secret name and exit codes are literals written here as the glossary, D7 and the criteria spell
them; nothing comes from ``cdk/settings.py``. The one computed oracle is ``--app``'s value for the running
interpreter, D7's quoting applied to ``sys.executable``, whose two quotings
``test_app_command_quotes_an_interpreter_path_holding_a_space`` pins as literals. The log line "that the runner stack
waits for the token" (AC-6.3) is a record at INFO or above whose message holds ``runner``, ``wait`` and the entry's
name, case aside. A CDK argv is compared as D7 shapes it (``CdkCall``): the executable, the verb, the stack ids as a
set, ``--app`` and ``--profile`` with their values right after them, and the remaining options as a multiset, so the
order of ``--exclusively``, ``--require-approval never`` and ``-c`` is the implementation's.

Fakes (Testing Strategy "Fakes"): the session factory gives one fake session per call, of the profile and region it
is given (an entry, or D6's ``profile_name`` and ``region_name``); its ``client(service_name=...)`` clients note every
operation, with the session's profile and region, in one ordered journal, and answer from the test's script for that
profile with a canned response or a ``botocore.exceptions.ClientError`` carrying the code (never a modeled exception
class); an operation the script holds nothing for fails the test. The process runner notes each argv, a list of text
given as its one argument, in the same journal and exits 0 unless the test chose another code for that call. Where the
property needs it, ``cdk.deploy.store_token`` and ``cdk.deploy.verify_entry`` are replaced by fakes noting their calls
in the journal, so ``cdk/deploy.py`` calls the names it imports from ``cdk.token_store`` and ``cdk.verify`` as its own
globals; AC-5.4's runs use the real token store, and UB-3's the real store and the real verifier. ``main``'s replaced
``subprocess.run``, ``shutil.which`` and ``boto3.session.Session`` (with ``boto3.Session``, the same class under the
package's name, so no real session is built) are replaced on their modules, so the command looks them up there when it
runs. Every fake ``VersionId`` is UUID-shaped; the token and the stored value are token-shaped sentinels, no real
token. No network, no CLI process, no jsii; nothing reads or lists the repository's ``credentials/``. Each harness is
built inside its test's body, because pytest's ``PYTEST_CURRENT_TEST`` changes ``os.environ`` between a test's phases.

``main`` exits with ``run``'s code (D7): it raises ``SystemExit``. The default selection and the refusals before any
step, which D7 ends "with one logged line and exit 1", are proven through ``main``, so ``run`` may raise or return
there; every other test hands ``run`` the names it selects.

Run: ``python scripts/run_tests.py test/cdk/test_deploy.py``.
"""

from __future__ import annotations

import copy
import functools
import logging
import os
import re
import runpy
import shlex
import shutil
import string
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Union

import boto3
import boto3.session
import pytest
from botocore.exceptions import ClientError
from hypothesis import given, settings
from hypothesis import strategies as st

from cdk import deploy
from cdk.accounts import AccountEntry
from cdk.errors import VerificationError

ROOT = Path(__file__).resolve().parents[2]
TEXT_ENCODING = "utf-8"
LINE_END = "\n"

# Glossary "Token file": ``credentials/codebuild-github-token.txt`` of a working tree; the tests' file lives under
# pytest's temporary directory.
CREDENTIALS_DIRECTORY = "credentials"
TOKEN_FILE_BASENAME = "codebuild-github-token.txt"

#: Glossary "Token secret".
SECRET_NAME = "sff/codebuild/github-token"  # pragma: allowlist secret

#: AC-5.4's sentinels, token-shaped (the token store accepts them) and no real token: the token file's token, and a
#: stored value that differs from it.
TOKEN_SENTINEL = "github_pat_DeployTokenSentinel_0000000000000000000000"
STORED_SENTINEL = "github_pat_DeployStoredSentinel_000000000000000000000"
SENTINELS = (TOKEN_SENTINEL, STORED_SENTINEL)

# The deploy command's commands (glossary "Deploy command") and its option.
SYNTH = "synth"
DIFF = "diff"
DEPLOY = "deploy"
VERIFY = "verify"
ENV_OPTION = "--env"

# The CDK CLI's verbs and options in D7's argv (AC-6.1, AC-6.2).
BOOTSTRAP = "bootstrap"
APP_OPTION = "--app"
PROFILE_OPTION = "--profile"
EXCLUSIVELY = "--exclusively"
REQUIRE_APPROVAL_OPTION = "--require-approval"
NEVER = "never"
CONTEXT_OPTION = "-c"
#: The options that take one value, so a value is never read as an option of its own.
ONE_VALUE_OPTIONS = frozenset({APP_OPTION, PROFILE_OPTION, REQUIRE_APPROVAL_OPTION, CONTEXT_OPTION, "--context"})
#: What every ``cdk deploy`` adds (AC-6.2).
DEPLOY_FLAGS = ((EXCLUSIVELY,), (REQUIRE_APPROVAL_OPTION, NEVER))

#: AC-6.2: ``--app`` runs the current interpreter with ``-m cdk.app``, quoted for the host as D7 and D0.8 quote it.
APP_ARGUMENTS = [sys.executable, "-m", "cdk.app"]
EXPECTED_APP = (
    subprocess.list2cmdline(seq=APP_ARGUMENTS) if os.name == "nt" else shlex.join(split_command=APP_ARGUMENTS)
)

#: The CLI the run tests hand ``run``, and the one the replaced ``shutil.which`` finds; neither is ever started.
CDK_EXECUTABLE = "/opt/fake-cdk/bin/cdk"
FOUND_CDK_EXECUTABLE = "/usr/local/fake-npm/bin/cdk"
#: AC-6.6: the name ``shutil.which`` is asked for.
CDK_NAME = "cdk"

# D7's step table, by the names its failure line gives them.
IDENTITY_STEP = "identity"
BOOTSTRAP_STEP = "bootstrap"
TOKEN_STACK_STEP = "token-stack"
TOKEN_STORE_STEP = "token-store"
RUNNER_STACK_STEP = "runner-stack"
VERIFY_STEP = "verify"
STEPS = (IDENTITY_STEP, BOOTSTRAP_STEP, TOKEN_STACK_STEP, TOKEN_STORE_STEP, RUNNER_STACK_STEP, VERIFY_STEP)

# The AWS services and operations D6 to D8 name, the API's names a ClientError carries, and the error codes.
STS = "sts"
SECRETS_MANAGER = "secretsmanager"  # pragma: allowlist secret
CODEBUILD = "codebuild"
IAM = "iam"
LOGS = "logs"
GET_CALLER_IDENTITY = "get_caller_identity"
DESCRIBE_SECRET = "describe_secret"  # pragma: allowlist secret
GET_SECRET_VALUE = "get_secret_value"  # pragma: allowlist secret
PUT_SECRET_VALUE = "put_secret_value"  # pragma: allowlist secret
BATCH_GET_PROJECTS = "batch_get_projects"
LIST_SOURCE_CREDENTIALS = "list_source_credentials"
GET_ROLE = "get_role"
DESCRIBE_LOG_GROUPS = "describe_log_groups"
DESCRIBE_OPERATION_NAME = "DescribeSecret"
GET_OPERATION_NAME = "GetSecretValue"
PUT_OPERATION_NAME = "PutSecretValue"
#: D8's four reads, with the API name a ClientError of each carries.
VERIFIER_READS = {
    (CODEBUILD, BATCH_GET_PROJECTS): "BatchGetProjects",
    (CODEBUILD, LIST_SOURCE_CREDENTIALS): "ListSourceCredentials",
    (IAM, GET_ROLE): "GetRole",
    (LOGS, DESCRIBE_LOG_GROUPS): "DescribeLogGroups",
}
#: UB-3: every read D6 to D8 name; the one write allowed is ``put_secret_value`` on the token secret.
READ_OPERATIONS = frozenset(
    {
        (STS, GET_CALLER_IDENTITY),
        (SECRETS_MANAGER, DESCRIBE_SECRET),
        (SECRETS_MANAGER, GET_SECRET_VALUE),
        *VERIFIER_READS,
    }
)
TOKEN_WRITE = (SECRETS_MANAGER, PUT_SECRET_VALUE)
NOT_FOUND = "ResourceNotFoundException"
ACCESS_DENIED = "AccessDeniedException"
ENCRYPTION_FAILURE = "EncryptionFailure"

# The API's JSON fields (D0.2; boto3's STS and Secrets Manager responses).
SECRET_ID = "SecretId"  # pragma: allowlist secret
SECRET_STRING = "SecretString"  # pragma: allowlist secret
FIELD_NAME = "Name"
FIELD_VERSION_ID = "VersionId"
FIELD_VERSION_STAGES = "VersionStages"
FIELD_VERSION_IDS_TO_STAGES = "VersionIdsToStages"
FIELD_USER_ID = "UserId"
FIELD_ACCOUNT = "Account"
FIELD_ARN = "Arn"
FIELD_ERROR = "Error"
FIELD_CODE = "Code"
FIELD_MESSAGE = "Message"
CURRENT_STAGE = "AWSCURRENT"
PREVIOUS_STAGE = "AWSPREVIOUS"

# The keywords the fakes read: D6's session's, ``subprocess.run``'s, and ``shutil.which``'s.
PROFILE_NAME = "profile_name"
REGION_NAME = "region_name"
SESSION_KEYWORDS = frozenset({PROFILE_NAME, REGION_NAME})
ARGS_KEYWORD = "args"
CWD_KEYWORD = "cwd"
SHELL_KEYWORD = "shell"
ENV_KEYWORD = "env"
CMD_KEYWORD = "cmd"

# The attributes the tests replace.
LOAD_ACCOUNTS_ATTRIBUTE = "load_accounts"
FIND_TOKEN_FILE_ATTRIBUTE = "find_token_file"
STORE_TOKEN_ATTRIBUTE = "store_token"
VERIFY_ENTRY_ATTRIBUTE = "verify_entry"
RUN_ATTRIBUTE = "run"
WHICH_ATTRIBUTE = "which"
SESSION_ATTRIBUTE = "Session"
EXECUTABLE_ATTRIBUTE = "executable"
ARGV_ATTRIBUTE = "argv"

# D7's module entry: the module ``python -m`` runs and the name it runs it under, the option asking for the usage, and
# the usage's literals, the commands as D7 spells them.
DEPLOY_MODULE = "cdk.deploy"
MAIN_RUN_NAME = "__main__"
HELP_OPTION = "--help"
USAGE_PREFIX = "usage: "
COMMAND_CHOICES = "{synth,diff,deploy,verify}"
HELP_SECTION_BREAK = "\n\n"
#: An SGR escape, which argparse colours its help with from Python 3.14 when the host forces colour; removed before the
#: usage is read, so the literals match either way.
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


@dataclass(frozen=True)
class EntryNames:
    """An entry the command runs for, with every name the glossary and D7 give it written out, and the UUID-shaped
    version id its token secret's ``AWSCURRENT`` version, and the replaced ``store_token``, give."""

    entry: AccountEntry
    token_stack: str
    runner_stack: str
    context_key: str
    bootstrap_target: str
    version_id: str


ALPHA = EntryNames(
    entry=AccountEntry(name="alpha", account_id="111111111111", profile="sff-alpha", region="eu-central-1"),
    token_stack="SffRunnerToken-alpha",
    runner_stack="SffRunner-alpha",
    context_key="sff:github-token-version-id:alpha",
    bootstrap_target="aws://111111111111/eu-central-1",
    version_id="1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d",
)
BRAVO = EntryNames(
    entry=AccountEntry(name="bravo", account_id="222222222222", profile="sff-bravo", region="us-west-2"),
    token_stack="SffRunnerToken-bravo",
    runner_stack="SffRunner-bravo",
    context_key="sff:github-token-version-id:bravo",
    bootstrap_target="aws://222222222222/us-west-2",
    version_id="2c3d4e5f-6071-4b8c-9d0e-1f2a3b4c5d6e",
)
CHARLIE = EntryNames(
    entry=AccountEntry(name="charlie", account_id="333333333333", profile="sff-charlie", region="ap-southeast-2"),
    token_stack="SffRunnerToken-charlie",
    runner_stack="SffRunner-charlie",
    context_key="sff:github-token-version-id:charlie",
    bootstrap_target="aws://333333333333/ap-southeast-2",
    version_id="3d4e5f60-7182-4c9d-8e1f-2a3b4c5d6e7f",
)
BY_NAME = {names.entry.name: names for names in (ALPHA, BRAVO, CHARLIE)}
#: An ``--env`` that names no entry.
UNKNOWN_NAME = "xray"
#: Another account than any entry's, for a caller identity that names the wrong one.
OTHER_ACCOUNT_ID = "999999999999"

# UUID-shaped version ids: an earlier version, the stored value's, and the one a put answers with.
PREVIOUS_VERSION_ID = "9f8e7d6c-5b4a-4938-8271-605f4e3d2c1b"
STORED_VERSION_ID = "6f1c2d3e-4b5a-4c7d-8e9f-0a1b2c3d4e5f"
PUT_VERSION_ID = "9e8d7c6b-5a4f-4e3d-9c2b-1a0f9e8d7c6b"
#: AC-6.6 (DL-010): a version id of 36 characters, UUID-shaped but for an ``&`` that ``cmd.exe`` would interpret.
AMPERSAND_VERSION_ID = "0f1e2d3c-4b5a-4968-8776-5a4b3c2d&1e0"

# DL-010's pattern, as D7 writes it, and the generated version ids of its property: well-formed ones, ones too short or
# too long, and ones holding one character the pattern refuses (shell metacharacters, blanks, a line end, the
# underscore, non-ASCII letters and digits).
ACCEPTED_VERSION_ID = re.compile(r"[A-Za-z0-9-]{32,64}")
VERSION_ID_CHARACTERS = string.ascii_letters + string.digits + "-"
FOREIGN_VERSION_ID_CHARACTERS = "&|<>^%!\"'`$;,=()[]{}*?~#@+./\\:_ \t\n\u00e9\u0663\uff11"
PROPERTY_EXAMPLES = 100
VERSION_IDS = st.one_of(
    st.text(alphabet=VERSION_ID_CHARACTERS, min_size=32, max_size=64),
    st.text(alphabet=VERSION_ID_CHARACTERS, min_size=1, max_size=31),
    st.text(alphabet=VERSION_ID_CHARACTERS, min_size=65, max_size=96),
    st.tuples(
        st.text(alphabet=VERSION_ID_CHARACTERS, min_size=16, max_size=32),
        st.sampled_from(elements=FOREIGN_VERSION_ID_CHARACTERS),
        st.text(alphabet=VERSION_ID_CHARACTERS, min_size=15, max_size=31),
    ).map(pack="".join),
)

#: What a fake client answers an operation with: a response, or the error it raises.
Answer = Union[dict[str, Any], ClientError]


# ---------------------------------------------------------------------------------------------------------------------
# The journal
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class AwsCall:
    """One AWS operation a fake client received, with the profile and region of the session it came through."""

    profile: str
    region: str
    service: str
    operation: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ProcessCall:
    """One argv the process runner, or the replaced ``subprocess.run``, received."""

    argv: tuple[str, ...]


@dataclass(frozen=True)
class StoreCall:
    """One call of the replaced ``store_token``: the entry, its session's profile and region, and the token path."""

    entry: str
    profile: str
    region: str
    token_path: Path


@dataclass(frozen=True)
class VerifyCall:
    """One call of the replaced ``verify_entry``: the entry, and its session's profile and region."""

    entry: str
    profile: str
    region: str


@dataclass(frozen=True)
class CdkCall:
    """A CDK argv as D7 shapes it: the executable, the verb, the stack ids (sorted), ``--app``'s and ``--profile``'s
    values when the two follow the stack ids in that order (else ``None``, every option then left in ``options``), and
    the remaining options (sorted), each with its value."""

    executable: str
    verb: str
    targets: tuple[str, ...]
    app: Optional[str]
    profile: Optional[str]
    options: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class SubprocessCall:
    """One call of the replaced ``subprocess.run``: the argv it was given, its other keyword arguments, and whether
    ``os.environ`` was the same as before the command ran."""

    argv: Any
    keywords: dict[str, Any]
    environ_unchanged: bool


def option_groups(*, parts: Sequence[str]) -> list[tuple[str, ...]]:
    """``parts`` as options, each with the value it takes."""
    groups: list[tuple[str, ...]] = []
    index = 0
    while index < len(parts):
        if parts[index] in ONE_VALUE_OPTIONS and index + 1 < len(parts):
            groups.append((parts[index], parts[index + 1]))
            index += 2
        else:
            groups.append((parts[index],))
            index += 1
    return groups


def cdk_call(*, argv: Sequence[str]) -> CdkCall:
    """``argv`` read as D7's CDK argv."""
    assert len(argv) >= 2, f"the CLI argv {list(argv)} names no verb"
    executable, verb, *rest = argv
    targets: list[str] = []
    for part in rest:
        if part.startswith("-"):
            break
        targets.append(part)
    groups = option_groups(parts=rest[len(targets) :])
    leading = groups[:2]
    shaped = [group[0] for group in leading] == [APP_OPTION, PROFILE_OPTION] and all(len(g) == 2 for g in leading)
    return CdkCall(
        executable=executable,
        verb=verb,
        targets=tuple(sorted(targets)),
        app=leading[0][1] if shaped else None,
        profile=leading[1][1] if shaped else None,
        options=tuple(sorted(groups[2:] if shaped else groups)),
    )


# ---------------------------------------------------------------------------------------------------------------------
# What the command is expected to do
# ---------------------------------------------------------------------------------------------------------------------


def expected_cdk(
    *,
    executable: str,
    verb: str,
    targets: Sequence[str],
    profile: str,
    options: Sequence[tuple[str, ...]] = (),
) -> CdkCall:
    """The CDK call D7 shapes for ``verb`` on ``targets``, with ``--app``, ``--profile`` and ``options``."""
    return CdkCall(
        executable=executable,
        verb=verb,
        targets=tuple(sorted(targets)),
        app=EXPECTED_APP,
        profile=profile,
        options=tuple(sorted(options)),
    )


def context_option(*, names: EntryNames, version_id: str) -> tuple[str, str]:
    """D7's ``-c``, ``<context key>=<version id>``."""
    return (CONTEXT_OPTION, f"{names.context_key}={version_id}")


def identity_call(*, names: EntryNames) -> AwsCall:
    """The ``identity`` step: ``get_caller_identity`` through the entry's session."""
    entry = names.entry
    return AwsCall(
        profile=entry.profile, region=entry.region, service=STS, operation=GET_CALLER_IDENTITY, parameters={}
    )


def describe_call(*, names: EntryNames) -> AwsCall:
    """D7's read of the version id under ``synth`` and ``diff``: ``describe_secret`` through the entry's session."""
    entry = names.entry
    return AwsCall(
        profile=entry.profile,
        region=entry.region,
        service=SECRETS_MANAGER,
        operation=DESCRIBE_SECRET,
        parameters={SECRET_ID: SECRET_NAME},
    )


def verify_call(*, names: EntryNames) -> VerifyCall:
    """The ``verify`` step: ``verify_entry`` with the entry and its session."""
    entry = names.entry
    return VerifyCall(entry=entry.name, profile=entry.profile, region=entry.region)


def deploy_steps(
    *,
    names: EntryNames,
    token_path: Path,
    executable: str = CDK_EXECUTABLE,
    version_id: Optional[str] = None,
    through: str = VERIFY_STEP,
) -> list[object]:
    """D7's step table for one entry, from ``identity`` through ``through``; the runner stack's ``-c`` carries
    ``version_id`` (``None``: the entry's)."""
    entry = names.entry
    version = names.version_id if version_id is None else version_id
    steps: dict[str, object] = {
        IDENTITY_STEP: identity_call(names=names),
        BOOTSTRAP_STEP: expected_cdk(
            executable=executable, verb=BOOTSTRAP, targets=(names.bootstrap_target,), profile=entry.profile
        ),
        TOKEN_STACK_STEP: expected_cdk(
            executable=executable,
            verb=DEPLOY,
            targets=(names.token_stack,),
            profile=entry.profile,
            options=DEPLOY_FLAGS,
        ),
        TOKEN_STORE_STEP: StoreCall(
            entry=entry.name, profile=entry.profile, region=entry.region, token_path=token_path
        ),
        RUNNER_STACK_STEP: expected_cdk(
            executable=executable,
            verb=DEPLOY,
            targets=(names.runner_stack,),
            profile=entry.profile,
            options=(*DEPLOY_FLAGS, context_option(names=names, version_id=version)),
        ),
        VERIFY_STEP: verify_call(names=names),
    }
    return [steps[step] for step in STEPS[: STEPS.index(through) + 1]]


def synth_call(
    *,
    names: EntryNames,
    verb: str,
    version_id: Optional[str],
    executable: str = CDK_EXECUTABLE,
) -> CdkCall:
    """D7's ``synth`` or ``diff`` call: the token stack and, with ``version_id``, the runner stack and its ``-c``."""
    profile = names.entry.profile
    if version_id is None:
        return expected_cdk(executable=executable, verb=verb, targets=(names.token_stack,), profile=profile)
    return expected_cdk(
        executable=executable,
        verb=verb,
        targets=(names.token_stack, names.runner_stack),
        profile=profile,
        options=(context_option(names=names, version_id=version_id),),
    )


def failure_line(*, name: str, step: str) -> str:
    """D7's line for entry ``name`` failing at ``step``."""
    return f"entry '{name}' failed at step '{step}'"


def failure_prefix(*, name: str) -> str:
    """D7's line for entry ``name`` failing, up to the step."""
    return f"entry '{name}' failed at step '"


# ---------------------------------------------------------------------------------------------------------------------
# The accounts' answers
# ---------------------------------------------------------------------------------------------------------------------


def identity_response(*, account_id: str) -> dict[str, Any]:
    """``get_caller_identity``'s answer naming ``account_id``."""
    return {
        FIELD_USER_ID: "AROAEXAMPLEOPERATOR:operator",
        FIELD_ACCOUNT: account_id,
        FIELD_ARN: f"arn:aws:sts::{account_id}:assumed-role/operator/session",
    }


def described(*, stages: Optional[Mapping[str, Sequence[str]]]) -> dict[str, Any]:
    """``describe_secret``'s answer for the token secret: its versions' staging labels in order (``None``: no
    ``VersionIdsToStages`` field, as for a secret with no version), and no value (D0.2)."""
    response: dict[str, Any] = {FIELD_NAME: SECRET_NAME}
    if stages is not None:
        response[FIELD_VERSION_IDS_TO_STAGES] = {version_id: list(labels) for version_id, labels in stages.items()}
    return response


def stored_response(*, value: str) -> dict[str, Any]:
    """``get_secret_value``'s answer: the token secret's current version holding ``value``."""
    return {
        FIELD_NAME: SECRET_NAME,
        FIELD_VERSION_ID: STORED_VERSION_ID,
        SECRET_STRING: value,
        FIELD_VERSION_STAGES: [CURRENT_STAGE],
    }


def put_response() -> dict[str, Any]:
    """``put_secret_value``'s answer: the new version, now carrying ``AWSCURRENT`` (D0.2)."""
    return {FIELD_NAME: SECRET_NAME, FIELD_VERSION_ID: PUT_VERSION_ID, FIELD_VERSION_STAGES: [CURRENT_STAGE]}


def client_error(*, code: str, operation_name: str) -> ClientError:
    """The ``ClientError`` botocore raises for ``code`` answering ``operation_name``."""
    return ClientError(
        error_response={FIELD_ERROR: {FIELD_CODE: code, FIELD_MESSAGE: f"The test answers {code}"}},
        operation_name=operation_name,
    )


def default_answers(*, names: EntryNames) -> dict[tuple[str, str], Answer]:
    """What an entry's account answers unless a test scripts otherwise: its own identity, and a token secret whose
    ``AWSCURRENT`` version is the entry's version id."""
    return {
        (STS, GET_CALLER_IDENTITY): identity_response(account_id=names.entry.account_id),
        (SECRETS_MANAGER, DESCRIBE_SECRET): described(stages={names.version_id: [CURRENT_STAGE]}),
    }


def token_file(*, directory: Path) -> Path:
    """``directory``'s token file, holding the token sentinel and a line end; asserts that it exists."""
    path = directory / CREDENTIALS_DIRECTORY / TOKEN_FILE_BASENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=TOKEN_SENTINEL + LINE_END, encoding=TEXT_ENCODING)
    assert path.is_file(), f"the test's token file {path} was not written"
    return path


def is_root(*, path: Any) -> bool:
    """``path`` names the repository root, the deploy command's working directory (D7)."""
    candidate = Path(path)
    return candidate.is_dir() and candidate.samefile(other_path=ROOT)


# ---------------------------------------------------------------------------------------------------------------------
# The fakes
# ---------------------------------------------------------------------------------------------------------------------


class FakeClient:
    """A boto3 client of ``service`` on ``session``: every attribute is an operation taking keyword arguments only, as
    boto3's do, which the session records and answers."""

    def __init__(self, *, session: FakeSession, service: str) -> None:
        self._session = session
        self._service = service

    def __getattr__(self, name: str) -> Callable[..., dict[str, Any]]:
        if name.startswith("_"):
            raise AttributeError(name)

        def operation(**parameters: Any) -> dict[str, Any]:
            return self._session.call(service=self._service, operation=name, parameters=parameters)

        return operation


class FakeSession:
    """A boto3 session of one profile and region, whose clients' operations the harness records and answers."""

    def __init__(self, *, harness: Harness, profile: str, region: str) -> None:
        self.profile_name = profile
        self.region_name = region
        self._harness = harness

    def client(self, service_name: str, **options: Any) -> FakeClient:
        return FakeClient(session=self, service=service_name)

    def call(self, *, service: str, operation: str, parameters: Mapping[str, Any]) -> dict[str, Any]:
        recorded = AwsCall(
            profile=self.profile_name,
            region=self.region_name,
            service=service,
            operation=operation,
            parameters=copy.deepcopy(x=dict(parameters)),
        )
        return self._harness.answer_call(call=recorded)


def profile_and_region(*, positional: tuple[Any, ...], keywords: Mapping[str, Any]) -> tuple[str, str]:
    """The profile and region a session factory call names: through the one entry it is given, or as D6's
    ``profile_name`` and ``region_name``; any other call fails the test."""
    given = [*positional, *keywords.values()]
    if len(given) == 1 and isinstance(given[0], AccountEntry):
        return given[0].profile, given[0].region
    by_keywords = not positional and set(keywords) == SESSION_KEYWORDS
    assert by_keywords, (
        f"the session factory was called with {positional!r} {dict(keywords)!r}: neither an entry nor D6's"
        f" {PROFILE_NAME} and {REGION_NAME}"
    )
    return str(keywords[PROFILE_NAME]), str(keywords[REGION_NAME])


class Harness:
    """The seams of ``run`` and ``main``: every fake notes in one ordered ``journal`` its AWS operations
    (``AwsCall``), argv (``ProcessCall``), and calls of the replaced ``store_token`` (``StoreCall``) and
    ``verify_entry`` (``VerifyCall``)."""

    def __init__(self, *, entries: Sequence[EntryNames], token_path: Path) -> None:
        assert token_path.is_file(), f"the test's token file {token_path} does not exist"
        self.accounts = tuple(names.entry for names in entries)
        self.token_path = token_path
        self.journal: list[object] = []
        self.sessions: list[tuple[str, str]] = []
        self.answers = {names.entry.profile: default_answers(names=names) for names in entries}
        self.exit_codes: dict[tuple[str, ...], int] = {}
        self.store_versions = {names.entry.name: names.version_id for names in entries}
        self.failing_verifications: set[str] = set()
        self.environ_before = dict(os.environ)
        self.environ_at_processes: list[bool] = []
        self.found_executable: Optional[str] = None
        self.account_loads: list[dict[str, Any]] = []
        self.token_file_checkouts: list[Any] = []
        self.which_names: list[object] = []
        self.boto3_sessions: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
        self.subprocess_calls: list[SubprocessCall] = []

    # The script and the journal.

    def script(self, *, names: EntryNames, service: str, operation: str, answer: Answer) -> None:
        """The entry's account answers ``service`` ``operation`` with ``answer`` from now on."""
        self.answers[names.entry.profile][(service, operation)] = answer

    def fail_cli_call(self, *, verb: str, target: str, exit_code: int) -> None:
        """The CLI call of ``verb`` whose first stack id or target is ``target`` exits ``exit_code``."""
        self.exit_codes[(verb, target)] = exit_code

    def answer_call(self, *, call: AwsCall) -> dict[str, Any]:
        """Record ``call``, then answer it from the script of its profile; an unscripted one fails the test."""
        self.journal.append(call)
        account = self.answers.get(call.profile)
        assert account is not None, f"{call.service} {call.operation} came through the profile {call.profile!r}"
        answer = account.get((call.service, call.operation))
        assert answer is not None, (
            f"{call.service} {call.operation} through {call.profile!r} is not in the test's script"
        )
        if isinstance(answer, ClientError):
            raise answer
        return copy.deepcopy(x=answer)

    def exit_code(self, *, argv: Sequence[str]) -> int:
        """The exit code the test chose for the CLI call ``argv``, by its verb and first stack id; else 0."""
        return self.exit_codes.get(tuple(argv[1:3]), 0)

    def steps(self) -> list[object]:
        """The journal, each argv read as a ``CdkCall``."""
        return [cdk_call(argv=event.argv) if isinstance(event, ProcessCall) else event for event in self.journal]

    def process_steps(self) -> list[CdkCall]:
        return [cdk_call(argv=event.argv) for event in self.journal if isinstance(event, ProcessCall)]

    def argvs(self) -> list[tuple[str, ...]]:
        return [event.argv for event in self.journal if isinstance(event, ProcessCall)]

    def aws_calls(self) -> list[AwsCall]:
        return [event for event in self.journal if isinstance(event, AwsCall)]

    def operations(self) -> list[tuple[str, str]]:
        return [(call.service, call.operation) for call in self.aws_calls()]

    def verify_calls(self) -> list[VerifyCall]:
        return [event for event in self.journal if isinstance(event, VerifyCall)]

    def store_calls(self) -> list[StoreCall]:
        return [event for event in self.journal if isinstance(event, StoreCall)]

    # ``run``'s seams.

    def session_factory(self, *positional: Any, **keywords: Any) -> FakeSession:
        profile, region = profile_and_region(positional=positional, keywords=keywords)
        self.sessions.append((profile, region))
        return FakeSession(harness=self, profile=profile, region=region)

    def process_runner(self, *positional: Any, **keywords: Any) -> int:
        given = [*positional, *keywords.values()]
        assert len(given) == 1, f"the process runner received {positional!r} {keywords!r}, not one argv (D7)"
        argv = given[0]
        assert isinstance(argv, list) and all(isinstance(part, str) for part in argv), (
            f"the process runner received {argv!r}, not a list of text (AC-6.6)"
        )
        self.journal.append(ProcessCall(argv=tuple(argv)))
        self.environ_at_processes.append(dict(os.environ) == self.environ_before)
        return self.exit_code(argv=argv)

    def run_command(
        self, *, command: str, env_names: Sequence[str], cdk_executable: Optional[str] = CDK_EXECUTABLE
    ) -> object:
        """``run`` with D7's keyword signature, this harness's seams, and the entries ``env_names`` selects."""
        return deploy.run(
            command=command,
            env_names=list(env_names),
            accounts=self.accounts,
            session_factory=self.session_factory,
            process_runner=self.process_runner,
            cdk_executable=cdk_executable,
            token_path=self.token_path,
        )

    # The replaced ``store_token`` and ``verify_entry``.

    def fake_store_token(self, *, session: Any, entry: AccountEntry, token_path: Path) -> str:
        call = StoreCall(
            entry=entry.name, profile=session.profile_name, region=session.region_name, token_path=token_path
        )
        self.journal.append(call)
        return self.store_versions[entry.name]

    def fake_verify_entry(self, *, session: Any, entry: AccountEntry) -> None:
        self.journal.append(VerifyCall(entry=entry.name, profile=session.profile_name, region=session.region_name))
        if entry.name in self.failing_verifications:
            raise VerificationError(message=f"entry {entry.name!r}: the test's verifier finds a mismatch")

    def replace_store_and_verify(self, *, monkeypatch: pytest.MonkeyPatch, store: bool = True) -> None:
        """``cdk.deploy.verify_entry`` and, with ``store``, ``cdk.deploy.store_token`` replaced by this harness's."""
        monkeypatch.setattr(target=deploy, name=VERIFY_ENTRY_ATTRIBUTE, value=self.fake_verify_entry)
        if store:
            monkeypatch.setattr(target=deploy, name=STORE_TOKEN_ATTRIBUTE, value=self.fake_store_token)

    # ``main``'s seams.

    def load_accounts(self, **keywords: Any) -> tuple[AccountEntry, ...]:
        self.account_loads.append(dict(keywords))
        return self.accounts

    def find_token_file(self, *, checkout: Path) -> Path:
        self.token_file_checkouts.append(checkout)
        return self.token_path

    def which(self, *positional: Any, **keywords: Any) -> Optional[str]:
        name = keywords[CMD_KEYWORD] if CMD_KEYWORD in keywords else (positional[0] if positional else None)
        self.which_names.append(name)
        return self.found_executable if name == CDK_NAME else None

    def boto3_session(self, *positional: Any, **keywords: Any) -> FakeSession:
        self.boto3_sessions.append((positional, dict(keywords)))
        profile, region = keywords.get(PROFILE_NAME), keywords.get(REGION_NAME)
        return FakeSession(harness=self, profile=str(profile), region=str(region))

    def subprocess_run(self, *positional: Any, **keywords: Any) -> subprocess.CompletedProcess[Any]:
        given = keywords[ARGS_KEYWORD] if ARGS_KEYWORD in keywords else (positional[0] if positional else None)
        self.subprocess_calls.append(
            SubprocessCall(
                argv=given,
                keywords={key: value for key, value in keywords.items() if key != ARGS_KEYWORD},
                environ_unchanged=dict(os.environ) == self.environ_before,
            )
        )
        parts = [str(part) for part in given] if isinstance(given, (list, tuple)) else [str(given)]
        self.journal.append(ProcessCall(argv=tuple(parts)))
        return subprocess.CompletedProcess(args=given, returncode=self.exit_code(argv=parts))

    def install_main_fakes(self, *, monkeypatch: pytest.MonkeyPatch, found_executable: Optional[str]) -> None:
        """Replace what ``main`` reaches: ``cdk.deploy.load_accounts``, ``cdk.deploy.find_token_file``,
        ``subprocess.run``, ``shutil.which`` (finding ``found_executable``) and ``boto3.session.Session``."""
        self.found_executable = found_executable
        monkeypatch.setattr(target=deploy, name=LOAD_ACCOUNTS_ATTRIBUTE, value=self.load_accounts)
        monkeypatch.setattr(target=deploy, name=FIND_TOKEN_FILE_ATTRIBUTE, value=self.find_token_file)
        monkeypatch.setattr(target=subprocess, name=RUN_ATTRIBUTE, value=self.subprocess_run)
        monkeypatch.setattr(target=shutil, name=WHICH_ATTRIBUTE, value=self.which)
        monkeypatch.setattr(target=boto3.session, name=SESSION_ATTRIBUTE, value=self.boto3_session)
        monkeypatch.setattr(target=boto3, name=SESSION_ATTRIBUTE, value=self.boto3_session)


def main_harness(
    *,
    monkeypatch: pytest.MonkeyPatch,
    directory: Path,
    entries: Sequence[EntryNames] = (ALPHA, BRAVO),
    found_executable: Optional[str] = FOUND_CDK_EXECUTABLE,
) -> Harness:
    """A harness for ``main``: its seams replaced, and ``store_token`` and ``verify_entry`` replaced by fakes."""
    harness = Harness(entries=entries, token_path=token_file(directory=directory))
    harness.install_main_fakes(monkeypatch=monkeypatch, found_executable=found_executable)
    harness.replace_store_and_verify(monkeypatch=monkeypatch)
    return harness


def exit_code_of_main(*, argv: Sequence[str]) -> object:
    """The code ``main(argv=argv)`` exits with; returning without exiting fails the test (D7)."""
    exited: Optional[SystemExit] = None
    try:
        deploy.main(argv=list(argv))
    except SystemExit as raised:
        exited = raised
    assert exited is not None, f"main(argv={list(argv)}) returned without exiting (D7: it exits with run's code)"
    return exited.code


# ---------------------------------------------------------------------------------------------------------------------
# Shared assertions
# ---------------------------------------------------------------------------------------------------------------------


def is_token_put(*, call: AwsCall) -> bool:
    """``call`` is ``put_secret_value`` on the token secret."""
    return (call.service, call.operation) == TOKEN_WRITE and call.parameters.get(SECRET_ID) == SECRET_NAME


def assert_no_aws_write_but_the_token_put(*, harness: Harness) -> None:
    """UB-3: every recorded AWS operation is a read D6 to D8 name, or ``put_secret_value`` on the token secret."""
    others = [
        f"{call.service} {call.operation}"
        for call in harness.aws_calls()
        if (call.service, call.operation) not in READ_OPERATIONS and not is_token_put(call=call)
    ]
    assert others == [], f"the command made AWS calls that are neither a read of D6 to D8 nor the token put: {others}"


def assert_the_environment_is_unchanged(*, harness: Harness) -> None:
    """AC-6.6: ``os.environ`` at each CLI call and after the command is what it was before."""
    assert all(harness.environ_at_processes), "os.environ differed at a CLI call from before the command (AC-6.6)"
    assert all(call.environ_unchanged for call in harness.subprocess_calls), (
        "os.environ differed at a subprocess.run call from before the command (AC-6.6)"
    )
    assert dict(os.environ) == harness.environ_before, "the command changed os.environ (AC-6.6)"


def messages(*, caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records]


def assert_logged(*, caplog: pytest.LogCaptureFixture, phrase: str) -> None:
    logged = messages(caplog=caplog)
    assert any(phrase in message for message in logged), f"no log record holds {phrase!r}: {logged}"


def assert_not_logged(*, caplog: pytest.LogCaptureFixture, phrase: str) -> None:
    holding = [message for message in messages(caplog=caplog) if phrase in message]
    assert holding == [], f"log records hold {phrase!r}: {holding}"


def says_the_runner_stack_waits(*, record: logging.LogRecord, name: str) -> bool:
    """AC-6.3's line: a record at INFO or above whose message holds ``runner``, ``wait`` and ``name``, case aside."""
    message = record.getMessage().lower()
    return record.levelno >= logging.INFO and all(word in message for word in ("runner", "wait", name))


def record_texts(*, records: Sequence[logging.LogRecord]) -> list[str]:
    """Each record's formatted line (with any exception and stack), and its raw ``msg`` and ``args``."""
    formatter = logging.Formatter()
    return [
        text for record in records for text in (formatter.format(record=record), repr(record.msg), repr(record.args))
    ]


def holds_pair(*, argv: Sequence[str], option: str, value: str) -> bool:
    """``argv`` holds ``option`` followed by ``value``."""
    return any(argv[index] == option and argv[index + 1] == value for index in range(len(argv) - 1))


# ---------------------------------------------------------------------------------------------------------------------
# AC-6.1: the step table
# ---------------------------------------------------------------------------------------------------------------------


def test_deploy_runs_the_step_table_for_each_entry_in_file_order(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-6.1: per entry, in file order, the identity check through its session, ``cdk bootstrap
    aws://<account>/<region>``, the token stack's deploy, the token store, the runner stack's deploy with the store's
    version id in ``-c``, and the verifier, all in one journal; the command returns 0."""
    harness = Harness(entries=(ALPHA, BRAVO), token_path=token_file(directory=tmp_path))
    harness.replace_store_and_verify(monkeypatch=monkeypatch)
    code = harness.run_command(command=DEPLOY, env_names=["alpha", "bravo"])
    expected = [
        *deploy_steps(names=ALPHA, token_path=harness.token_path),
        *deploy_steps(names=BRAVO, token_path=harness.token_path),
    ]
    assert harness.steps() == expected, f"deploy recorded {harness.steps()}, not D7's step table {expected}"
    assert code == 0, f"a deploy with no failure returned {code!r}"
    assert_the_environment_is_unchanged(harness=harness)
    assert_no_aws_write_but_the_token_put(harness=harness)


# ---------------------------------------------------------------------------------------------------------------------
# AC-6.2: every CDK argv
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="command", argvalues=(SYNTH, DIFF, DEPLOY))
def test_every_cdk_call_starts_with_the_executable_and_names_the_app_and_the_profile(
    command: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-6.2: every CDK argv starts with the executable and holds ``--app`` with the current interpreter's
    ``-m cdk.app`` and ``--profile`` with the entry's profile; every ``cdk deploy`` holds ``--exclusively`` and
    ``--require-approval never``."""
    harness = Harness(entries=(ALPHA,), token_path=token_file(directory=tmp_path))
    harness.replace_store_and_verify(monkeypatch=monkeypatch)
    code = harness.run_command(command=command, env_names=["alpha"])
    argvs = harness.argvs()
    assert argvs, f"{command} started no CDK call"
    for argv in argvs:
        assert argv[0] == CDK_EXECUTABLE, f"the CDK argv {argv} does not start with the executable"
        assert holds_pair(argv=argv, option=APP_OPTION, value=EXPECTED_APP), f"{argv} lacks --app {EXPECTED_APP}"
        assert holds_pair(argv=argv, option=PROFILE_OPTION, value="sff-alpha"), f"{argv} lacks --profile sff-alpha"
        if argv[1] == DEPLOY:
            assert EXCLUSIVELY in argv, f"the deploy {argv} lacks --exclusively"
            assert holds_pair(argv=argv, option=REQUIRE_APPROVAL_OPTION, value=NEVER), (
                f"the deploy {argv} lacks --require-approval never"
            )
    assert code == 0, f"{command} with no failure returned {code!r}"


@pytest.mark.parametrize(
    argnames=("os_name", "executable", "expected"),
    argvalues=(
        pytest.param(
            "nt",
            "C:\\Program Files\\Python 3.12\\python.exe",
            '"C:\\Program Files\\Python 3.12\\python.exe" -m cdk.app',
            id="nt",
        ),
        pytest.param("posix", "/opt/python 3.12/bin/python3", "'/opt/python 3.12/bin/python3' -m cdk.app", id="posix"),
    ),
)
def test_app_command_quotes_an_interpreter_path_holding_a_space(
    os_name: str, executable: str, expected: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-6.2, D0.8: with an interpreter path holding a space, ``app_command`` quotes it for ``cmd.exe`` under ``nt``
    and for a POSIX shell under ``posix``."""
    assert " " in executable, f"the test's interpreter path {executable!r} holds no space"
    monkeypatch.setattr(target=sys, name=EXECUTABLE_ATTRIBUTE, value=executable)
    command = deploy.app_command(os_name=os_name)
    assert command == expected, f"app_command(os_name={os_name!r}) gave {command!r}, not {expected!r}"


def test_app_command_quotes_the_running_interpreter_for_the_host() -> None:
    """AC-6.2: by default, ``app_command`` runs this interpreter with ``-m cdk.app``, quoted for ``os.name``."""
    command = deploy.app_command()
    assert command == EXPECTED_APP, f"app_command() gave {command!r}, not {EXPECTED_APP!r}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-6.3: synth and diff
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="verb", argvalues=(SYNTH, DIFF))
def test_synth_and_diff_pass_the_current_version_id_read_with_describe_secret(verb: str, tmp_path: Path) -> None:
    """AC-6.3: with an ``AWSCURRENT`` version listed after an ``AWSPREVIOUS`` one, the command reads them with
    ``describe_secret`` through the entry's session, never ``get_secret_value``, and names both stacks with the
    current id in ``-c``."""
    harness = Harness(entries=(ALPHA,), token_path=token_file(directory=tmp_path))
    stages = {PREVIOUS_VERSION_ID: [PREVIOUS_STAGE], ALPHA.version_id: [CURRENT_STAGE]}
    assert list(stages) == [PREVIOUS_VERSION_ID, ALPHA.version_id], "the current version is not listed second"
    harness.script(names=ALPHA, service=SECRETS_MANAGER, operation=DESCRIBE_SECRET, answer=described(stages=stages))
    code = harness.run_command(command=verb, env_names=["alpha"])
    expected = [synth_call(names=ALPHA, verb=verb, version_id=ALPHA.version_id)]
    assert harness.process_steps() == expected, f"{verb} started {harness.process_steps()}, not {expected}"
    assert describe_call(names=ALPHA) in harness.aws_calls(), f"{verb} did not describe the secret: {harness.journal}"
    assert (SECRETS_MANAGER, GET_SECRET_VALUE) not in harness.operations(), f"{verb} read the secret's value"
    assert code == 0, f"{verb} with no failure returned {code!r}"
    assert_no_aws_write_but_the_token_put(harness=harness)


NO_CURRENT_VERSION = (
    pytest.param(
        functools.partial(described, stages={PREVIOUS_VERSION_ID: [PREVIOUS_STAGE]}), id="only-a-previous-version"
    ),
    pytest.param(functools.partial(described, stages={}), id="no-version"),
    pytest.param(functools.partial(described, stages=None), id="no-version-map"),
    pytest.param(
        functools.partial(client_error, code=NOT_FOUND, operation_name=DESCRIBE_OPERATION_NAME), id="no-secret-yet"
    ),
)


@pytest.mark.parametrize(argnames="verb", argvalues=(SYNTH, DIFF))
@pytest.mark.parametrize(argnames="make_answer", argvalues=NO_CURRENT_VERSION)
def test_without_a_current_version_synth_and_diff_name_the_token_stack_alone(
    verb: str, make_answer: Callable[[], Answer], tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.3: with no ``AWSCURRENT`` version, or ``ResourceNotFoundException`` before the token stack exists, the
    command names the token stack alone with no ``-c``, logs that the runner stack waits for the token, never reads
    the secret's value, and returns 0."""
    caplog.set_level(level=logging.DEBUG)
    harness = Harness(entries=(ALPHA,), token_path=token_file(directory=tmp_path))
    harness.script(names=ALPHA, service=SECRETS_MANAGER, operation=DESCRIBE_SECRET, answer=make_answer())
    code = harness.run_command(command=verb, env_names=["alpha"])
    expected = [synth_call(names=ALPHA, verb=verb, version_id=None)]
    assert harness.process_steps() == expected, f"{verb} started {harness.process_steps()}, not {expected}"
    assert describe_call(names=ALPHA) in harness.aws_calls(), f"{verb} did not describe the secret: {harness.journal}"
    assert (SECRETS_MANAGER, GET_SECRET_VALUE) not in harness.operations(), f"{verb} read the secret's value"
    waiting = [
        record.getMessage() for record in caplog.records if says_the_runner_stack_waits(record=record, name="alpha")
    ]
    assert waiting, f"no record at INFO or above says the runner stack of alpha waits: {messages(caplog=caplog)}"
    assert code == 0, f"{verb} waiting for the token returned {code!r}"
    assert_no_aws_write_but_the_token_put(harness=harness)


# ---------------------------------------------------------------------------------------------------------------------
# AC-6.4, AC-6.5: verify, and the selected entries
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    argnames=("env_names", "verified"),
    argvalues=(
        pytest.param(["alpha", "bravo"], ("alpha", "bravo"), id="both"),
        pytest.param(["bravo", "alpha"], ("alpha", "bravo"), id="both-named-in-reverse-run-in-file-order"),
        pytest.param(["bravo"], ("bravo",), id="bravo-alone"),
    ),
)
def test_verify_runs_the_verifier_for_each_selected_entry_and_no_process(
    env_names: list[str], verified: tuple[str, ...], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-6.4, AC-6.5: ``verify`` runs the verifier with each selected entry and its session, in file order, starts no
    process and needs no CLI, and returns 0."""
    harness = Harness(entries=(ALPHA, BRAVO), token_path=token_file(directory=tmp_path))
    harness.replace_store_and_verify(monkeypatch=monkeypatch)
    code = harness.run_command(command=VERIFY, env_names=env_names, cdk_executable=None)
    expected = [verify_call(names=BY_NAME[name]) for name in verified]
    assert harness.verify_calls() == expected, f"verify ran {harness.verify_calls()}, not {expected}"
    assert harness.argvs() == [], f"verify started processes: {harness.argvs()}"
    assert harness.store_calls() == [], f"verify ran the token store: {harness.store_calls()}"
    assert code == 0, f"a verify with no failure returned {code!r}"
    assert_no_aws_write_but_the_token_put(harness=harness)


def test_a_failed_verification_is_logged_and_the_next_entry_is_verified(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.4, AC-6.7: a ``VerificationError`` for the first entry fails it at ``verify``, the second is verified, and
    the command returns 1."""
    caplog.set_level(level=logging.DEBUG)
    harness = Harness(entries=(ALPHA, BRAVO), token_path=token_file(directory=tmp_path))
    harness.replace_store_and_verify(monkeypatch=monkeypatch)
    harness.failing_verifications.add("alpha")
    code = harness.run_command(command=VERIFY, env_names=["alpha", "bravo"], cdk_executable=None)
    expected = [verify_call(names=ALPHA), verify_call(names=BRAVO)]
    assert harness.verify_calls() == expected, f"verify ran {harness.verify_calls()}, not {expected}"
    assert code == 1, f"a verify with a failed entry returned {code!r}"
    assert_logged(caplog=caplog, phrase=failure_line(name="alpha", step=VERIFY_STEP))
    assert_not_logged(caplog=caplog, phrase=failure_prefix(name="bravo"))


@pytest.mark.parametrize(
    argnames=("argv", "verified"),
    argvalues=(
        pytest.param([VERIFY], ("alpha", "bravo"), id="no-env-selects-every-entry"),
        pytest.param([VERIFY, ENV_OPTION, "bravo"], ("bravo",), id="env-bravo-selects-bravo"),
        pytest.param(
            [VERIFY, ENV_OPTION, "bravo", ENV_OPTION, "alpha"],
            ("alpha", "bravo"),
            id="env-bravo-env-alpha-in-file-order",
        ),
    ),
)
def test_main_selects_every_entry_by_default_and_the_named_ones_with_env(
    argv: list[str], verified: tuple[str, ...], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-6.5: no ``--env`` selects every entry; ``--env`` selects the named ones, which run in file order."""
    harness = main_harness(monkeypatch=monkeypatch, directory=tmp_path)
    code = exit_code_of_main(argv=argv)
    expected = [verify_call(names=BY_NAME[name]) for name in verified]
    assert harness.verify_calls() == expected, f"main({argv}) ran {harness.verify_calls()}, not {expected}"
    assert harness.subprocess_calls == [], f"main({argv}) started processes: {harness.subprocess_calls}"
    assert code == 0, f"main({argv}) with no failure exited {code!r}"


@pytest.mark.parametrize(
    argnames="argv",
    argvalues=(
        pytest.param([VERIFY, ENV_OPTION, UNKNOWN_NAME], id="verify-env-xray"),
        pytest.param([VERIFY, ENV_OPTION, "alpha", ENV_OPTION, UNKNOWN_NAME], id="verify-env-alpha-env-xray"),
        pytest.param([DEPLOY, ENV_OPTION, "alpha", ENV_OPTION, UNKNOWN_NAME], id="deploy-env-alpha-env-xray"),
    ),
)
def test_an_unknown_entry_is_refused_naming_the_known_ones_before_anything_is_recorded(
    argv: list[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.5: an ``--env`` naming no entry, alone or beside a known one, ends the command with exit 1 and a line
    naming it and the known entries, with no session built, no AWS call, no process and no step recorded."""
    caplog.set_level(level=logging.DEBUG)
    harness = main_harness(monkeypatch=monkeypatch, directory=tmp_path)
    code = exit_code_of_main(argv=argv)
    assert code == 1, f"main({argv}) exited {code!r}, not 1"
    assert harness.journal == [], f"main({argv}) recorded {harness.journal} before refusing"
    assert harness.boto3_sessions == [] and harness.subprocess_calls == [], (
        f"main({argv}) built sessions {harness.boto3_sessions} or started {harness.subprocess_calls} before refusing"
    )
    naming = [
        message
        for message in messages(caplog=caplog)
        if all(name in message for name in (UNKNOWN_NAME, "alpha", "bravo"))
    ]
    assert naming, f"no record names {UNKNOWN_NAME!r} and the known entries alpha and bravo: {messages(caplog=caplog)}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-6.6: the CLI, the process launch, the version id
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="command", argvalues=(SYNTH, DIFF, DEPLOY))
def test_without_a_cdk_cli_the_command_is_refused_before_any_step(
    command: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.6: when ``shutil.which("cdk")`` finds nothing, ``synth``, ``diff`` and ``deploy`` end with exit 1 and a
    logged line naming the CLI, with no session built, no AWS call, no process and no step recorded."""
    caplog.set_level(level=logging.DEBUG)
    harness = main_harness(monkeypatch=monkeypatch, directory=tmp_path, found_executable=None)
    code = exit_code_of_main(argv=[command])
    assert CDK_NAME in harness.which_names, f"main never asked shutil.which for {CDK_NAME!r}: {harness.which_names}"
    assert code == 1, f"main([{command!r}]) without a CLI exited {code!r}, not 1"
    assert harness.journal == [], f"main([{command!r}]) recorded {harness.journal} before refusing"
    assert harness.boto3_sessions == [] and harness.subprocess_calls == [], (
        f"main([{command!r}]) built {harness.boto3_sessions} or started {harness.subprocess_calls} before refusing"
    )
    lines = [record.getMessage() for record in caplog.records if record.levelno >= logging.INFO]
    assert any(CDK_NAME in line.lower() for line in lines), f"no line at INFO or above names the CDK CLI: {lines}"


@pytest.mark.parametrize(argnames="command", argvalues=(SYNTH, DEPLOY))
def test_the_default_runner_starts_a_list_from_the_root_with_no_shell_and_no_env(
    command: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-6.6: ``main``'s runner hands ``subprocess.run`` a list starting with the CLI ``shutil.which`` found, the
    repository root as ``cwd``, neither ``shell`` nor ``env``; ``os.environ`` is the same at each call and after; the
    token file is looked up for the root, and under ``deploy`` its path reaches the token store (D7)."""
    harness = main_harness(monkeypatch=monkeypatch, directory=tmp_path)
    code = exit_code_of_main(argv=[command])
    assert harness.subprocess_calls, f"main([{command!r}]) started no process"
    for call in harness.subprocess_calls:
        assert isinstance(call.argv, list), f"subprocess.run received {call.argv!r}, not a list"
        assert call.argv[:1] == [FOUND_CDK_EXECUTABLE], f"{call.argv} does not start with the CLI shutil.which found"
        cwd = call.keywords.get(CWD_KEYWORD)
        assert cwd is not None and is_root(path=cwd), f"{call.argv} ran in {cwd!r}, not {ROOT}"
        assert not call.keywords.get(SHELL_KEYWORD, False), f"{call.argv} ran through a shell"
        assert ENV_KEYWORD not in call.keywords, f"{call.argv} was given env={call.keywords[ENV_KEYWORD]!r}"
    assert_the_environment_is_unchanged(harness=harness)
    unrooted = [checkout for checkout in harness.token_file_checkouts if not is_root(path=checkout)]
    assert unrooted == [], f"main looked the token file up in {unrooted}, not the repository root {ROOT}"
    if command == DEPLOY:
        expected_steps = [
            *deploy_steps(names=ALPHA, token_path=harness.token_path, executable=FOUND_CDK_EXECUTABLE),
            *deploy_steps(names=BRAVO, token_path=harness.token_path, executable=FOUND_CDK_EXECUTABLE),
        ]
        assert harness.steps() == expected_steps, f"main([deploy]) recorded {harness.steps()}, not {expected_steps}"
    else:
        expected_calls = [
            synth_call(names=names, verb=SYNTH, version_id=names.version_id, executable=FOUND_CDK_EXECUTABLE)
            for names in (ALPHA, BRAVO)
        ]
        assert harness.process_steps() == expected_calls, (
            f"main([synth]) started {harness.process_steps()}, not {expected_calls}"
        )
    assert code == 0, f"main([{command!r}]) with no failure exited {code!r}"


def test_main_builds_each_entry_s_session_from_its_profile_and_region(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-6.6, D6: ``main(argv=["verify"])`` builds each entry's ``boto3.session.Session`` from its profile and region
    alone, the verifier receives that session, and ``os.environ`` is the same before and after."""
    harness = main_harness(monkeypatch=monkeypatch, directory=tmp_path)
    code = exit_code_of_main(argv=[VERIFY])
    assert harness.boto3_sessions, "main built no boto3 session"
    other_arguments = [
        (arguments, keywords)
        for arguments, keywords in harness.boto3_sessions
        if arguments or set(keywords) != SESSION_KEYWORDS
    ]
    assert other_arguments == [], f"main built sessions from more than a profile and a region: {other_arguments}"
    built = {(keywords[PROFILE_NAME], keywords[REGION_NAME]) for _arguments, keywords in harness.boto3_sessions}
    expected_sessions = {("sff-alpha", "eu-central-1"), ("sff-bravo", "us-west-2")}
    assert built == expected_sessions, f"main built the sessions {built}, not {expected_sessions}"
    expected = [verify_call(names=ALPHA), verify_call(names=BRAVO)]
    assert harness.verify_calls() == expected, f"main([verify]) ran {harness.verify_calls()}, not {expected}"
    assert dict(os.environ) == harness.environ_before, "main changed os.environ (AC-6.6)"
    assert code == 0, f"main([verify]) with no failure exited {code!r}"


def test_under_synth_a_version_id_holding_an_ampersand_fails_the_entry_before_any_process(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.6, DL-010: a 36-character version id holding ``&`` fails the entry at ``synth``, naming the context key,
    before any process starts; the command returns 1."""
    assert len(AMPERSAND_VERSION_ID) == 36 and "&" in AMPERSAND_VERSION_ID, "the test's id is not 36 holding '&'"
    caplog.set_level(level=logging.DEBUG)
    harness = Harness(entries=(ALPHA,), token_path=token_file(directory=tmp_path))
    harness.script(
        names=ALPHA,
        service=SECRETS_MANAGER,
        operation=DESCRIBE_SECRET,
        answer=described(stages={AMPERSAND_VERSION_ID: [CURRENT_STAGE]}),
    )
    code = harness.run_command(command=SYNTH, env_names=["alpha"])
    assert describe_call(names=ALPHA) in harness.aws_calls(), f"synth never read the version id: {harness.journal}"
    assert harness.argvs() == [], f"synth started {harness.argvs()} with a version id holding '&'"
    assert code == 1, f"synth with a refused version id returned {code!r}"
    assert_logged(caplog=caplog, phrase=failure_line(name="alpha", step=SYNTH))
    assert_logged(caplog=caplog, phrase="sff:github-token-version-id:alpha")


def test_under_deploy_a_stored_version_id_holding_an_ampersand_fails_the_entry_before_the_runner_stack(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.6, DL-010: a version id holding ``&`` from the token store fails the entry, naming the context key, before
    the runner stack's CLI call; the command returns 1."""
    caplog.set_level(level=logging.DEBUG)
    harness = Harness(entries=(ALPHA,), token_path=token_file(directory=tmp_path))
    harness.replace_store_and_verify(monkeypatch=monkeypatch)
    harness.store_versions["alpha"] = AMPERSAND_VERSION_ID
    code = harness.run_command(command=DEPLOY, env_names=["alpha"])
    expected = deploy_steps(names=ALPHA, token_path=harness.token_path, through=TOKEN_STORE_STEP)
    assert harness.steps() == expected, f"deploy recorded {harness.steps()}, not {expected}"
    assert code == 1, f"deploy with a refused version id returned {code!r}"
    assert_logged(caplog=caplog, phrase=failure_prefix(name="alpha"))
    assert_logged(caplog=caplog, phrase="sff:github-token-version-id:alpha")


@settings(deadline=None, max_examples=PROPERTY_EXAMPLES)
@given(version_id=VERSION_IDS)
def test_a_version_id_reaches_the_cdk_argv_exactly_when_it_matches_dl_010_s_pattern(
    version_id: str, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """AC-6.6, DL-010 (property): under ``synth``, the ``AWSCURRENT`` version id reaches the CDK argv's ``-c`` exactly
    when it full-matches ``[A-Za-z0-9-]{32,64}``; any other fails the entry before any process starts, and the
    command returns 1."""
    harness = Harness(entries=(ALPHA,), token_path=token_file(directory=tmp_path_factory.mktemp(basename="version")))
    harness.script(
        names=ALPHA,
        service=SECRETS_MANAGER,
        operation=DESCRIBE_SECRET,
        answer=described(stages={version_id: [CURRENT_STAGE]}),
    )
    code = harness.run_command(command=SYNTH, env_names=["alpha"])
    if ACCEPTED_VERSION_ID.fullmatch(string=version_id) is not None:
        expected = [synth_call(names=ALPHA, verb=SYNTH, version_id=version_id)]
        assert harness.process_steps() == expected, f"{version_id!r}: synth started {harness.process_steps()}"
        assert code == 0, f"{version_id!r}: synth with an accepted version id returned {code!r}"
        return
    assert harness.argvs() == [], f"{version_id!r}: a refused version id reached {harness.argvs()}"
    assert code == 1, f"{version_id!r}: synth with a refused version id returned {code!r}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-6.7: a failed step
# ---------------------------------------------------------------------------------------------------------------------


def test_a_failed_bootstrap_stops_its_entry_and_the_next_entry_runs_every_step(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.7: ``cdk bootstrap`` exiting 1 for the first of two entries stops it after that step, the second runs
    every step, the command returns 1 and logs the entry and the step."""
    caplog.set_level(level=logging.DEBUG)
    harness = Harness(entries=(ALPHA, BRAVO), token_path=token_file(directory=tmp_path))
    harness.replace_store_and_verify(monkeypatch=monkeypatch)
    harness.fail_cli_call(verb=BOOTSTRAP, target="aws://111111111111/eu-central-1", exit_code=1)
    code = harness.run_command(command=DEPLOY, env_names=["alpha", "bravo"])
    expected = [
        *deploy_steps(names=ALPHA, token_path=harness.token_path, through=BOOTSTRAP_STEP),
        *deploy_steps(names=BRAVO, token_path=harness.token_path),
    ]
    assert harness.steps() == expected, f"deploy recorded {harness.steps()}, not {expected}"
    assert code == 1, f"a deploy with a failed entry returned {code!r}"
    assert_logged(caplog=caplog, phrase=failure_line(name="alpha", step=BOOTSTRAP_STEP))
    assert_not_logged(caplog=caplog, phrase=failure_prefix(name="bravo"))


def test_each_failed_entry_is_named_with_its_step_and_the_others_run_every_step(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.7: of three entries, the first's identity names another account (``AccountMismatchError`` at
    ``identity``) and the second's verifier raises ``VerificationError`` (at ``verify``); the third runs every step,
    the command returns 1, and the log names both failed entries and their steps."""
    caplog.set_level(level=logging.DEBUG)
    harness = Harness(entries=(ALPHA, BRAVO, CHARLIE), token_path=token_file(directory=tmp_path))
    harness.replace_store_and_verify(monkeypatch=monkeypatch)
    harness.script(
        names=ALPHA, service=STS, operation=GET_CALLER_IDENTITY, answer=identity_response(account_id=OTHER_ACCOUNT_ID)
    )
    harness.failing_verifications.add("bravo")
    code = harness.run_command(command=DEPLOY, env_names=["alpha", "bravo", "charlie"])
    expected = [
        *deploy_steps(names=ALPHA, token_path=harness.token_path, through=IDENTITY_STEP),
        *deploy_steps(names=BRAVO, token_path=harness.token_path),
        *deploy_steps(names=CHARLIE, token_path=harness.token_path),
    ]
    assert harness.steps() == expected, f"deploy recorded {harness.steps()}, not {expected}"
    assert code == 1, f"a deploy with failed entries returned {code!r}"
    assert_logged(caplog=caplog, phrase=failure_line(name="alpha", step=IDENTITY_STEP))
    assert_logged(caplog=caplog, phrase=failure_line(name="bravo", step=VERIFY_STEP))
    assert_not_logged(caplog=caplog, phrase=failure_prefix(name="charlie"))


@pytest.mark.parametrize(argnames="verb", argvalues=(SYNTH, DIFF))
def test_a_describe_secret_refused_with_another_code_than_not_found_fails_its_entry_and_the_next_entry_runs(
    verb: str, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.3, AC-6.7: under ``synth`` and ``diff``, ``describe_secret`` refused with ``AccessDeniedException`` for the
    first of two entries fails it at the verb: one record holds the failure line and the code, no process starts for
    it and no line says its runner stack waits, unlike ``ResourceNotFoundException``, which names the token stack
    alone and returns 0; the second entry runs every step and the command returns 1."""
    caplog.set_level(level=logging.DEBUG)
    harness = Harness(entries=(ALPHA, BRAVO), token_path=token_file(directory=tmp_path))
    refused = client_error(code=ACCESS_DENIED, operation_name=DESCRIBE_OPERATION_NAME)
    harness.script(names=ALPHA, service=SECRETS_MANAGER, operation=DESCRIBE_SECRET, answer=refused)
    code = harness.run_command(command=verb, env_names=["alpha", "bravo"])
    expected = [
        describe_call(names=ALPHA),
        describe_call(names=BRAVO),
        synth_call(names=BRAVO, verb=verb, version_id=BRAVO.version_id),
    ]
    assert harness.steps() == expected, f"{verb} recorded {harness.steps()}, not {expected}"
    assert code == 1, f"{verb} with a describe_secret refused with {ACCESS_DENIED} returned {code!r}"
    line = failure_line(name="alpha", step=verb)
    naming_the_code = [message for message in messages(caplog=caplog) if line in message and ACCESS_DENIED in message]
    assert naming_the_code, f"no record holds {line!r} and {ACCESS_DENIED}: {messages(caplog=caplog)}"
    waiting = [
        record.getMessage() for record in caplog.records if says_the_runner_stack_waits(record=record, name="alpha")
    ]
    assert waiting == [], f"records say the runner stack of alpha waits after {ACCESS_DENIED}: {waiting}"
    assert_not_logged(caplog=caplog, phrase=failure_prefix(name="bravo"))
    assert (SECRETS_MANAGER, GET_SECRET_VALUE) not in harness.operations(), f"{verb} read the secret's value"
    assert_no_aws_write_but_the_token_put(harness=harness)


# ---------------------------------------------------------------------------------------------------------------------
# AC-5.4: the token in a full deploy
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SecretRun:
    """A full ``deploy`` of ``ALPHA`` with the real token store: whether the get and the put answer a ``ClientError``,
    how the runner stack's CLI call exits, and the step the entry fails at (``None``: none)."""

    get_fails: bool
    put_fails: bool
    runner_stack_exit: int
    failed_step: Optional[str]


SECRET_RUNS = (
    pytest.param(SecretRun(get_fails=False, put_fails=False, runner_stack_exit=0, failed_step=None), id="succeeding"),
    pytest.param(
        SecretRun(get_fails=True, put_fails=False, runner_stack_exit=0, failed_step=TOKEN_STORE_STEP),
        id="get-secret-value-access-denied",
    ),
    pytest.param(
        SecretRun(get_fails=False, put_fails=True, runner_stack_exit=0, failed_step=TOKEN_STORE_STEP),
        id="put-secret-value-fails",
    ),
    pytest.param(
        SecretRun(get_fails=False, put_fails=False, runner_stack_exit=1, failed_step=RUNNER_STACK_STEP),
        id="runner-stack-exits-1",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=SECRET_RUNS)
def test_neither_the_token_nor_the_stored_value_reaches_a_log_record_or_an_argv(
    case: SecretRun, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.4: in a full ``deploy`` with the real token store, succeeding or failing at the get, the put or the runner
    stack, no log record at DEBUG and no argv holds the token or the stored value, and the token is in no recorded
    call but the put's ``SecretString``; the put's version id reaches the runner stack's ``-c``."""
    caplog.set_level(level=logging.DEBUG)
    harness = Harness(entries=(ALPHA,), token_path=token_file(directory=tmp_path))
    harness.replace_store_and_verify(monkeypatch=monkeypatch, store=False)
    get_answer = (
        client_error(code=ACCESS_DENIED, operation_name=GET_OPERATION_NAME)
        if case.get_fails
        else stored_response(value=STORED_SENTINEL)
    )
    put_answer = (
        client_error(code=ENCRYPTION_FAILURE, operation_name=PUT_OPERATION_NAME) if case.put_fails else put_response()
    )
    harness.script(names=ALPHA, service=SECRETS_MANAGER, operation=GET_SECRET_VALUE, answer=get_answer)
    harness.script(names=ALPHA, service=SECRETS_MANAGER, operation=PUT_SECRET_VALUE, answer=put_answer)
    harness.fail_cli_call(verb=DEPLOY, target="SffRunner-alpha", exit_code=case.runner_stack_exit)
    code = harness.run_command(command=DEPLOY, env_names=["alpha"])
    operations = harness.operations()
    assert (SECRETS_MANAGER, GET_SECRET_VALUE) in operations, f"the token store never read the secret: {operations}"
    reaches_the_put = not case.get_fails
    assert ((SECRETS_MANAGER, PUT_SECRET_VALUE) in operations) is reaches_the_put, f"the puts recorded: {operations}"
    if not case.get_fails and not case.put_fails:
        runner_stack = deploy_steps(
            names=ALPHA, token_path=harness.token_path, version_id=PUT_VERSION_ID, through=RUNNER_STACK_STEP
        )[-1]
        assert runner_stack in harness.process_steps(), (
            f"no runner-stack deploy carries the put's version id: {harness.process_steps()}"
        )
    assert code == (0 if case.failed_step is None else 1), f"the deploy returned {code!r}"
    if case.failed_step is not None:
        assert_logged(caplog=caplog, phrase=failure_line(name="alpha", step=case.failed_step))
    texts = record_texts(records=caplog.records)
    in_records = [sentinel for sentinel in SENTINELS if any(sentinel in text for text in texts)]
    assert in_records == [], f"log records hold the sentinels {in_records}"
    parts = [part for argv in harness.argvs() for part in argv]
    in_argv = [sentinel for sentinel in SENTINELS if any(sentinel in part for part in parts)]
    assert in_argv == [], f"an argv holds the sentinels {in_argv}"
    holding_the_token = [call for call in harness.aws_calls() if TOKEN_SENTINEL in repr(call.parameters)]
    misplaced = [
        f"{call.service} {call.operation}"
        for call in holding_the_token
        if not is_token_put(call=call) or call.parameters.get(SECRET_STRING) != TOKEN_SENTINEL
    ]
    assert misplaced == [], f"the token is in recorded calls other than the put's SecretString: {misplaced}"
    stored_in_calls = [
        f"{call.service} {call.operation}" for call in harness.aws_calls() if STORED_SENTINEL in repr(call)
    ]
    assert stored_in_calls == [], f"recorded calls hold the stored value: {stored_in_calls}"
    assert_no_aws_write_but_the_token_put(harness=harness)


# ---------------------------------------------------------------------------------------------------------------------
# UB-3: no AWS write but the token put
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    argnames=("command", "reached"),
    argvalues=(
        pytest.param(SYNTH, (SECRETS_MANAGER, DESCRIBE_SECRET), id="synth"),
        pytest.param(DIFF, (SECRETS_MANAGER, DESCRIBE_SECRET), id="diff"),
        pytest.param(DEPLOY, TOKEN_WRITE, id="deploy"),
        pytest.param(VERIFY, (CODEBUILD, BATCH_GET_PROJECTS), id="verify"),
    ),
)
def test_no_command_makes_an_aws_write_but_the_put_on_the_token_secret(
    command: str, reached: tuple[str, str], tmp_path: Path
) -> None:
    """UB-3: with the real token store and the real verifier (each D8 read refused), every AWS operation ``command``
    makes is a read D6 to D8 name or ``put_secret_value`` on ``sff/codebuild/github-token``."""
    harness = Harness(entries=(ALPHA,), token_path=token_file(directory=tmp_path))
    harness.script(
        names=ALPHA, service=SECRETS_MANAGER, operation=GET_SECRET_VALUE, answer=stored_response(value=STORED_SENTINEL)
    )
    harness.script(names=ALPHA, service=SECRETS_MANAGER, operation=PUT_SECRET_VALUE, answer=put_response())
    for (service, operation), operation_name in VERIFIER_READS.items():
        refused = client_error(code=ACCESS_DENIED, operation_name=operation_name)
        harness.script(names=ALPHA, service=service, operation=operation, answer=refused)
    harness.run_command(command=command, env_names=["alpha"])
    assert reached in harness.operations(), f"{command} never called {reached}: {harness.operations()}"
    assert_no_aws_write_but_the_token_put(harness=harness)


# ---------------------------------------------------------------------------------------------------------------------
# D7: the module entry behind ``python -m cdk.deploy``
# ---------------------------------------------------------------------------------------------------------------------


def test_python_m_cdk_deploy_help_reaches_main_and_exits_0_with_the_usage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """D7: ``python -m cdk.deploy --help``, run in-process by ``runpy`` as ``__main__`` with ``sys.argv`` replaced,
    reaches ``main``: it exits 0 with a usage on stdout naming the four commands and ``--env``, and asks for no CLI,
    builds no session and starts no process. ``cdk.deploy`` is out of ``sys.modules`` for the run (restored after),
    so ``runpy`` runs the module afresh without warning that it was imported already."""
    harness = main_harness(monkeypatch=monkeypatch, directory=tmp_path)
    monkeypatch.setattr(target=sys, name=ARGV_ATTRIBUTE, value=[DEPLOY_MODULE, HELP_OPTION])
    monkeypatch.delitem(dic=sys.modules, name=DEPLOY_MODULE)
    with pytest.raises(expected_exception=SystemExit) as exited:
        runpy.run_module(mod_name=DEPLOY_MODULE, run_name=MAIN_RUN_NAME)
    assert exited.value.code == 0, f"python -m {DEPLOY_MODULE} {HELP_OPTION} exited {exited.value.code!r}, not 0"
    out = ANSI_ESCAPE.sub(repl="", string=capsys.readouterr().out)
    usage = out.split(HELP_SECTION_BREAK)[0]
    assert usage.startswith(USAGE_PREFIX), f"python -m {DEPLOY_MODULE} {HELP_OPTION} printed no usage: {out!r}"
    assert COMMAND_CHOICES in usage, f"the usage {usage!r} does not name the commands {COMMAND_CHOICES}"
    assert ENV_OPTION in usage, f"the usage {usage!r} does not name {ENV_OPTION}"
    assert harness.which_names == [], f"{HELP_OPTION} asked shutil.which for {harness.which_names}"
    assert harness.boto3_sessions == [] and harness.subprocess_calls == [], (
        f"{HELP_OPTION} built sessions {harness.boto3_sessions} or started {harness.subprocess_calls}"
    )
    assert harness.journal == [], f"{HELP_OPTION} recorded {harness.journal}"
