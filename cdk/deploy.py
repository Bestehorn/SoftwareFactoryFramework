"""The deploy command (issue #99, design.md D7; requirements AC-5.4, AC-6.1 to AC-6.7 and UB-3).

``python -m cdk.deploy {synth,diff,deploy,verify} [--env ENV ...]`` runs one command for each selected entry of the
accounts file, in file order. ``deploy`` runs D7's step table per entry: the identity check, ``cdk bootstrap``, the
token stack, the token store, the runner stack with the store's version id in its context key, and the verifier.
``synth`` and ``diff`` read the current version id with ``describe_secret``, which returns no secret value, and name the
runner stack only once there is one; ``verify`` runs the verifier alone. A failed step stops its entry and is logged as
``entry '<env>' failed at step '<step>'`` with the error's message; the next entry still runs, and the command exits 1
when any entry failed, else 0.

Every CDK call is a fixed argv, started from the repository root with no shell and no environment of its own; a
version id enters it only when it full-matches DL-010's pattern. Neither the token nor the secret's stored value
reaches a log record or an argv (AC-5.4): the token store is the one code path that holds them, and its put on the
token secret is the one AWS write of this module (UB-3).

``load_accounts``, ``find_token_file``, ``store_token`` and ``verify_entry`` are module globals, each called through
its name here when it runs, so ``test/cdk/test_deploy.py`` replaces them as attributes of this module.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import shlex
import shutil
import subprocess
import sys
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import boto3.session
from botocore.exceptions import BotoCoreError, ClientError

from cdk.accounts import AccountEntry, load_accounts
from cdk.errors import (
    AccountMismatchError,
    AppContextError,
    CdkCliMissingError,
    DeployStepError,
    RunnerAppError,
    UnknownEntryError,
)
from cdk.settings import (
    DETAIL_ENTRY,
    DETAIL_REASON,
    REPOSITORY_ROOT,
    TOKEN_SECRET_NAME,
    context_key,
    runner_stack_id,
    token_stack_id,
)
from cdk.token_store import (
    DETAIL_ACTUAL_ACCOUNT,
    DETAIL_EXPECTED_ACCOUNT,
    DETAIL_PROFILE,
    FIELD_ACCOUNT,
    FIELD_CODE,
    FIELD_ERROR,
    NOT_FOUND_CODE,
    SECRETS_MANAGER_SERVICE,
    STS_SERVICE,
    find_token_file,
    store_token,
)
from cdk.verify import verify_entry

__all__ = ["app_command", "find_token_file", "load_accounts", "main", "run", "store_token", "verify_entry"]

logger = logging.getLogger(name=__name__)

# The deploy command's commands (glossary "Deploy command") and its command line.
SYNTH_COMMAND = "synth"
DIFF_COMMAND = "diff"
DEPLOY_COMMAND = "deploy"
VERIFY_COMMAND = "verify"
COMMANDS = (SYNTH_COMMAND, DIFF_COMMAND, DEPLOY_COMMAND, VERIFY_COMMAND)
#: The commands that start the CDK CLI, and so are refused without one (AC-6.6).
CLI_COMMANDS = frozenset({SYNTH_COMMAND, DIFF_COMMAND, DEPLOY_COMMAND})
COMMAND_ARGUMENT = "command"
ENV_OPTION = "--env"
ENV_DESTINATION = "env"
ENV_METAVAR = "ENV"

# D7's steps of ``deploy``, by the names its failure line gives them; under ``synth`` and ``diff`` the step is the verb.
IDENTITY_STEP = "identity"
BOOTSTRAP_STEP = "bootstrap"
TOKEN_STACK_STEP = "token-stack"
TOKEN_STORE_STEP = "token-store"
RUNNER_STACK_STEP = "runner-stack"
VERIFY_STEP = "verify"

# The CDK CLI: the name ``shutil.which`` looks for, the verbs and the options of D7's argv (D0.7).
CDK_CLI_NAME = "cdk"
CDK_BOOTSTRAP = "bootstrap"
CDK_DEPLOY = "deploy"
APP_OPTION = "--app"
PROFILE_OPTION = "--profile"
CONTEXT_OPTION = "-c"
#: What every ``cdk deploy`` adds: only the named stack, and no approval prompt (AC-6.2).
DEPLOY_OPTIONS = ("--exclusively", "--require-approval", "never")
#: What ``--app`` runs with the current interpreter (D0.8).
APP_MODULE_ARGUMENTS = ("-m", "cdk.app")
#: The ``os.name`` whose shell is ``cmd.exe`` (D0.8).
WINDOWS_OS_NAME = "nt"
#: The bootstrap target of an entry, ``aws://<account>/<region>`` (D0.7; DL-005).
BOOTSTRAP_TARGET = "aws://{account_id}/{region}"

#: DL-010: a version id enters a CDK argv only when it full-matches this; ``list2cmdline`` quotes only whitespace, and
#: on Windows the CLI is a command script that ``cmd.exe`` parses.
VERSION_ID_PATTERN = re.compile(r"[A-Za-z0-9-]{32,64}")

# Secrets Manager's ``DescribeSecret`` field and the staging label of the current version (D0.2).
FIELD_VERSION_IDS_TO_STAGES = "VersionIdsToStages"
CURRENT_STAGE = "AWSCURRENT"

# The keys of this module's errors' ``details``, beside ``DETAIL_ENTRY`` and ``DETAIL_REASON``. The context key's is
# ``cdk/app.py``'s ``DETAIL_CONTEXT_KEY``, written here because importing that module would load ``aws_cdk`` (D1).
DETAIL_CONTEXT_KEY = "context_key"
DETAIL_UNKNOWN_ENTRIES = "unknown_entries"
DETAIL_KNOWN_ENTRIES = "known_entries"
DETAIL_COMMAND = "command"
DETAIL_STEP = "step"
DETAIL_EXIT_CODE = "exit_code"

#: What ends an entry at its step: the app's own errors, and botocore's from building its session or an AWS call (D7).
ENTRY_ERRORS = (RunnerAppError, BotoCoreError, ClientError)

EXIT_OK = 0
EXIT_FAILURE = 1
LOG_FORMAT = "%(levelname)s %(name)s: %(message)s"


def app_command(*, os_name: str = os.name) -> str:
    """The ``--app`` value: the current interpreter running ``-m cdk.app``, quoted for ``cmd.exe`` under ``nt`` and
    for a POSIX shell otherwise (D7, D0.8)."""
    arguments = [sys.executable, *APP_MODULE_ARGUMENTS]
    if os_name == WINDOWS_OS_NAME:
        return subprocess.list2cmdline(seq=arguments)
    return shlex.join(split_command=arguments)


def bootstrap_target(*, entry: AccountEntry) -> str:
    """The entry's environment as ``cdk bootstrap`` takes it, ``aws://<account>/<region>``."""
    return BOOTSTRAP_TARGET.format(account_id=entry.account_id, region=entry.region)


def version_context(*, entry: AccountEntry, version_id: object) -> tuple[str, str]:
    """``-c`` and ``<context key>=<version id>`` for the entry; a version id that does not full-match
    ``VERSION_ID_PATTERN`` raises ``AppContextError`` naming the key, and never the value (DL-010)."""
    key = context_key(env=entry.name)
    if isinstance(version_id, str) and VERSION_ID_PATTERN.fullmatch(string=version_id) is not None:
        return (CONTEXT_OPTION, f"{key}={version_id}")
    reason = f"the token secret's version id does not match {VERSION_ID_PATTERN.pattern} in full"
    raise AppContextError(
        message=f"context key {key!r}: {reason}, so it does not enter a CDK argv",
        details={DETAIL_ENTRY: entry.name, DETAIL_CONTEXT_KEY: key, DETAIL_REASON: reason},
    )


def _listed(*, names: Sequence[str]) -> str:
    """``names`` as one line, each quoted."""
    return ", ".join(repr(name) for name in names)


def select_entries(*, accounts: Sequence[AccountEntry], env_names: Optional[Sequence[str]]) -> tuple[AccountEntry, ...]:
    """The entries ``env_names`` selects, in file order, every entry when it names none (AC-6.5); a name of no entry
    raises ``UnknownEntryError`` naming it and the known entries."""
    if not env_names:
        return tuple(accounts)
    known = [entry.name for entry in accounts]
    unknown = list(dict.fromkeys(name for name in env_names if name not in known))
    if unknown:
        raise UnknownEntryError(
            message=(
                f"{ENV_OPTION} names no entry of the accounts file: {_listed(names=unknown)}; the known entries are "
                f"{_listed(names=known)}"
            ),
            details={DETAIL_UNKNOWN_ENTRIES: unknown, DETAIL_KNOWN_ENTRIES: known},
        )
    selected = set(env_names)
    return tuple(entry for entry in accounts if entry.name in selected)


def check_identity(*, session: Any, entry: AccountEntry) -> None:
    """The ``identity`` step: the session's caller identity must be the entry's account, else
    ``AccountMismatchError`` (AC-6.1)."""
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


def current_version_id(*, session: Any) -> Optional[str]:
    """The id of the token secret's ``AWSCURRENT`` version, read with ``describe_secret`` (never the value, D0.2);
    ``None`` when no version carries the label or the secret does not exist yet (``ResourceNotFoundException``)."""
    secrets_manager = session.client(service_name=SECRETS_MANAGER_SERVICE)
    try:
        described = secrets_manager.describe_secret(SecretId=TOKEN_SECRET_NAME)
    except ClientError as error:
        if error.response.get(FIELD_ERROR, {}).get(FIELD_CODE) == NOT_FOUND_CODE:
            return None
        raise
    stages = described.get(FIELD_VERSION_IDS_TO_STAGES) or {}
    for version_id, labels in stages.items():
        if CURRENT_STAGE in labels:
            return version_id
    return None


@dataclass(frozen=True)
class CdkCli:
    """The CDK CLI as the command starts it: the executable found, and the process runner, which takes the argv, a
    list, as ``argv`` and returns the exit code (D7)."""

    executable: str
    process_runner: Callable[..., int]

    def call(
        self, *, step: str, verb: str, targets: Sequence[str], entry: AccountEntry, options: Sequence[str] = ()
    ) -> None:
        """``cdk <verb> <targets> --app <app_command()> --profile <the entry's profile> <options>``; a non-zero exit
        raises ``DeployStepError`` naming the step and the exit code."""
        argv = [self.executable, verb, *targets, APP_OPTION, app_command(), PROFILE_OPTION, entry.profile, *options]
        exit_code = self.process_runner(argv=argv)
        if exit_code != EXIT_OK:
            raise DeployStepError(
                message=f"step {step!r}: cdk {verb} exited with code {exit_code}",
                details={DETAIL_ENTRY: entry.name, DETAIL_STEP: step, DETAIL_EXIT_CODE: exit_code},
            )


@dataclass
class EntryState:
    """What an entry's steps share: the entry, its session, and the version id the token store returned."""

    entry: AccountEntry
    session: Any
    version_id: Optional[str] = None


class EntryCommand(ABC):
    """A command of the deploy command, run for each selected entry as named steps in order (D7)."""

    @abstractmethod
    def steps(self) -> tuple[tuple[str, Callable[..., None]], ...]:
        """The command's steps in order, each its name and its action, which takes the entry's state as ``state``."""

    def run_entry(self, *, entry: AccountEntry, session_factory: Callable[..., Any]) -> bool:
        """Build the entry's session and run its steps; the first error of ``ENTRY_ERRORS`` stops the entry at its step
        (building the session counts as the first step) and is logged with the step. True when every step ran."""
        steps = self.steps()
        step = steps[0][0]
        try:
            state = EntryState(entry=entry, session=session_factory(entry=entry))
            for step, action in steps:
                logger.info("entry '%s': step '%s'", entry.name, step)
                action(state=state)
        except ENTRY_ERRORS as error:
            logger.error("entry '%s' failed at step '%s': %s", entry.name, step, str(error))
            return False
        return True

    def verify_step(self, *, state: EntryState) -> None:
        """The ``verify`` step: the verifier with the entry and its session (D8)."""
        verify_entry(session=state.session, entry=state.entry)


class DeployEntryCommand(EntryCommand):
    """``deploy``: D7's step table, from the identity check to the verifier (AC-6.1, AC-6.2)."""

    def __init__(self, *, cli: CdkCli, token_path: Path) -> None:
        self._cli = cli
        self._token_path = token_path

    def steps(self) -> tuple[tuple[str, Callable[..., None]], ...]:
        return (
            (IDENTITY_STEP, self.identity_step),
            (BOOTSTRAP_STEP, self.bootstrap_step),
            (TOKEN_STACK_STEP, self.token_stack_step),
            (TOKEN_STORE_STEP, self.token_store_step),
            (RUNNER_STACK_STEP, self.runner_stack_step),
            (VERIFY_STEP, self.verify_step),
        )

    def identity_step(self, *, state: EntryState) -> None:
        check_identity(session=state.session, entry=state.entry)

    def bootstrap_step(self, *, state: EntryState) -> None:
        self._cli.call(
            step=BOOTSTRAP_STEP, verb=CDK_BOOTSTRAP, targets=(bootstrap_target(entry=state.entry),), entry=state.entry
        )

    def token_stack_step(self, *, state: EntryState) -> None:
        self._cli.call(
            step=TOKEN_STACK_STEP,
            verb=CDK_DEPLOY,
            targets=(token_stack_id(env=state.entry.name),),
            entry=state.entry,
            options=DEPLOY_OPTIONS,
        )

    def token_store_step(self, *, state: EntryState) -> None:
        state.version_id = store_token(session=state.session, entry=state.entry, token_path=self._token_path)

    def runner_stack_step(self, *, state: EntryState) -> None:
        """The runner stack's deploy, its context key holding the store's version id once DL-010's check passes."""
        context = version_context(entry=state.entry, version_id=state.version_id)
        self._cli.call(
            step=RUNNER_STACK_STEP,
            verb=CDK_DEPLOY,
            targets=(runner_stack_id(env=state.entry.name),),
            entry=state.entry,
            options=(*DEPLOY_OPTIONS, *context),
        )


class PreviewEntryCommand(EntryCommand):
    """``synth`` and ``diff``: one CLI call naming the token stack and, once the token secret has a current version,
    the runner stack with that version id; else the token stack alone and a line that the runner stack waits for the
    token (AC-6.3)."""

    def __init__(self, *, cli: CdkCli, verb: str) -> None:
        self._cli = cli
        self._verb = verb

    def steps(self) -> tuple[tuple[str, Callable[..., None]], ...]:
        return ((self._verb, self.preview_step),)

    def preview_step(self, *, state: EntryState) -> None:
        entry = state.entry
        targets = [token_stack_id(env=entry.name)]
        options: tuple[str, ...] = ()
        version_id = current_version_id(session=state.session)
        if version_id is None:
            logger.info(
                "entry '%s': the token secret %s has no current version, so the runner stack %s waits for the token; "
                "%s names the token stack alone",
                entry.name,
                TOKEN_SECRET_NAME,
                runner_stack_id(env=entry.name),
                self._verb,
            )
        else:
            options = version_context(entry=entry, version_id=version_id)
            targets.append(runner_stack_id(env=entry.name))
        self._cli.call(step=self._verb, verb=self._verb, targets=targets, entry=entry, options=options)


class VerifyEntryCommand(EntryCommand):
    """``verify``: the verifier alone, which needs no CLI (AC-6.4)."""

    def steps(self) -> tuple[tuple[str, Callable[..., None]], ...]:
        return ((VERIFY_STEP, self.verify_step),)


def build_entry_command(
    *, command: str, cdk_executable: Optional[str], process_runner: Callable[..., int], token_path: Path
) -> EntryCommand:
    """The ``EntryCommand`` of ``command``; a command that runs the CLI raises ``CdkCliMissingError`` when no
    executable was found (AC-6.6)."""
    if command == VERIFY_COMMAND:
        return VerifyEntryCommand()
    if command not in CLI_COMMANDS:
        raise ValueError(f"{command!r} is no command of the deploy command; the commands: {_listed(names=COMMANDS)}")
    if cdk_executable is None:
        raise CdkCliMissingError(
            message=(
                f"the CDK CLI {CDK_CLI_NAME!r} was not found on PATH, and {command} runs it; install it (npm install "
                "-g aws-cdk) and run the command again"
            ),
            details={DETAIL_COMMAND: command},
        )
    cli = CdkCli(executable=cdk_executable, process_runner=process_runner)
    if command == DEPLOY_COMMAND:
        return DeployEntryCommand(cli=cli, token_path=token_path)
    return PreviewEntryCommand(cli=cli, verb=command)


def run(
    *,
    command: str,
    env_names: Optional[Sequence[str]],
    accounts: Sequence[AccountEntry],
    session_factory: Callable[..., Any],
    process_runner: Callable[..., int],
    cdk_executable: Optional[str],
    token_path: Path,
) -> int:
    """D7: ``command`` for each entry ``env_names`` selects, in file order; 1 when any entry failed, else 0. An
    ``--env`` naming no entry, and a missing CLI for a command that runs it, raise before any step (AC-6.5, AC-6.6)."""
    entries = select_entries(accounts=accounts, env_names=env_names)
    entry_command = build_entry_command(
        command=command, cdk_executable=cdk_executable, process_runner=process_runner, token_path=token_path
    )
    succeeded = [entry_command.run_entry(entry=entry, session_factory=session_factory) for entry in entries]
    return EXIT_OK if all(succeeded) else EXIT_FAILURE


def entry_session(*, entry: AccountEntry) -> Any:
    """D6's session of ``entry``, from its profile and region, so no environment variable selects the account."""
    return boto3.session.Session(profile_name=entry.profile, region_name=entry.region)


def run_cli(*, argv: list[str]) -> int:
    """The default process runner: ``argv`` started from the repository root, with no shell and the operator's
    environment as it is; the CLI's output goes to the console (D7; AC-6.6)."""
    return subprocess.run(args=argv, cwd=REPOSITORY_ROOT, check=False).returncode


def build_parser() -> argparse.ArgumentParser:
    """The command line: one of ``COMMANDS``, and ``--env`` once per selected entry."""
    parser = argparse.ArgumentParser(
        prog="python -m cdk.deploy",
        description="Synthesize, diff, deploy or verify the CodeBuild runner per entry of config/aws_accounts.json.",
    )
    parser.add_argument(COMMAND_ARGUMENT, choices=COMMANDS, help="what to run for each selected entry")
    parser.add_argument(
        ENV_OPTION,
        action="append",
        dest=ENV_DESTINATION,
        metavar=ENV_METAVAR,
        help="an entry of the accounts file to run for; repeatable; every entry when absent",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> None:
    """Parse ``argv``, run the command for the selected entries with the accounts file, the token file of this
    checkout or the main working tree, D6's sessions, the default process runner and the CLI ``shutil.which`` finds,
    and exit with its code; a refusal before any step is one logged line and exit 1 (D7)."""
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    arguments = build_parser().parse_args(args=argv)
    try:
        code = run(
            command=arguments.command,
            env_names=arguments.env,
            accounts=load_accounts(),
            session_factory=entry_session,
            process_runner=run_cli,
            cdk_executable=shutil.which(cmd=CDK_CLI_NAME),
            token_path=find_token_file(checkout=REPOSITORY_ROOT),
        )
    except RunnerAppError as error:
        logger.error("%s", str(error))
        code = EXIT_FAILURE
    raise SystemExit(code)


if __name__ == "__main__":
    main()
