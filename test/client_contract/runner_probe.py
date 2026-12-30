"""The client-contract job's probe step: ``python test/client_contract/runner_probe.py`` (issue #99, design.md "The
probe"; AC-8.6).

The step runs before the suite and fails the job unless the runner can run it. ``main`` first logs, without exiting
early, the names (never the values) of the job's ``AWS_CONTAINER_`` variables, the effective user id and
``aws --version``; a missing ``aws`` is a problem. It then makes two checks, each through a function that gives a
problem or none:

- ``identity_problem`` on what ``aws sts get-caller-identity --output json`` prints: its ``Arn`` must be
  ``arn:aws:sts::<dev account>:assumed-role/<role_name(env="dev")>/<session name>``. A problem names the role segment
  it found, never the whole ARN.
- ``session_problem`` on the ``SessionRun`` of one ``PROBE_PLAN`` session (one turn, a fresh ``--session-id``),
  started through ``session_builder.start`` in a fresh temporary directory with a settings file from
  ``settings_writer.write_settings`` and no capture hook, so no hook of the checkout runs. It gives a problem unless
  the run's last ``result`` event has ``is_error`` false.

A check whose input cannot be had (``aws`` cannot start or exits non-zero, the identity is no JSON, the session cannot
start or outlives its bound) is not made; the reason is the problem instead. ``main`` logs every problem and returns 1
when there is any, otherwise 0. Importing the module starts no process and makes no check.

Run as a script, this file's directory is first on ``sys.path``, so the helpers import by module name (design
"Collection"); the repository root is put first here, so ``settings_writer`` and this module import ``cdk`` by
absolute name. Standard library otherwise, so the step runs before any package is installed.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import session_builder
import settings_writer
import stream_reader

import cdk.settings

logger = logging.getLogger(name=__name__)

#: The probe session's turn limit (AC-8.6).
PROBE_MAX_TURNS = 1
#: The probe's one session: one turn of a fresh session, no hook events in its stream (design "The probe").
PROBE_PLAN = session_builder.SessionPlan(
    name="runner-probe",
    prompt="Reply with the single word READY.",
    max_turns=PROBE_MAX_TURNS,
    resume=False,
    include_hook_events=False,
)

#: What follows ``aws`` in the probe's two ``aws`` runs, in its order (design "The probe").
AWS_VERSION_ARGUMENTS = ("--version",)
CALLER_IDENTITY_ARGUMENTS = ("sts", "get-caller-identity", "--output", "json")
#: The bound on each ``aws`` run.
AWS_TIMEOUT_SECONDS = 60
TEXT_ENCODING = "utf-8"
#: Output is read for a message, so an undecodable byte is replaced, never raised.
DECODE_ERRORS = "replace"
#: The ``details`` keys of a refused ``aws`` run.
DETAIL_COMMAND = "command"
DETAIL_EXIT_CODE = "exit_code"

#: The caller identity's ARN key, as ``aws sts get-caller-identity --output json`` prints it.
KEY_ARN = "Arn"
#: The start of every STS ARN in an account, and of a session ARN of a role there.
STS_ACCOUNT_PREFIX = "arn:aws:sts::{account_id}:"
ASSUMED_ROLE_PREFIX = STS_ACCOUNT_PREFIX + "assumed-role/{role}/"
#: What precedes an assumed-role ARN's role segment, and what ends that segment.
ASSUMED_ROLE_MARK = ":assumed-role/"
ARN_SEPARATOR = "/"

#: The probe session's files in its fresh temporary directory, removed after the session.
WORKSPACE_PREFIX = "sff-probe-"
SETTINGS_NAME = "probe-settings.json"
STREAM_NAME = "probe-stream.jsonl"

#: ``main``'s exit codes: no check gave a problem, or one did.
EXIT_PASSED = 0
EXIT_PROBLEM = 1
LOG_FORMAT = "%(levelname)s: %(message)s"


def _aws(*, arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """``aws <arguments>``, run with its output captured as text and bounded by ``AWS_TIMEOUT_SECONDS``. An ``aws``
    that cannot start, outlives its bound or exits non-zero raises ``ContractSuiteError`` naming the command."""
    shown = " ".join(["aws", *arguments])
    try:
        completed = subprocess.run(
            args=["aws", *arguments],
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=AWS_TIMEOUT_SECONDS,
            check=False,
        )
    except OSError as exc:
        raise session_builder.ContractSuiteError(
            message=f"`{shown}` could not start: {exc}", details={DETAIL_COMMAND: shown}
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise session_builder.ContractSuiteError(
            message=f"`{shown}` was still running after {AWS_TIMEOUT_SECONDS} seconds", details={DETAIL_COMMAND: shown}
        ) from exc
    if completed.returncode != 0:
        raise session_builder.ContractSuiteError(
            message=f"`{shown}` exited {completed.returncode}: {completed.stderr.strip()}",
            details={DETAIL_COMMAND: shown, DETAIL_EXIT_CODE: completed.returncode},
        )
    return completed


def _log_runner() -> None:
    """Logs the names, never the values, of the job's ``AWS_CONTAINER_`` variables and the effective user id."""
    names = sorted(name for name in os.environ if name.startswith(settings_writer.CONTAINER_PREFIX))
    logger.info("The job's environment holds the %s variables %s", settings_writer.CONTAINER_PREFIX, names)
    logger.info("The probe runs as effective user id %s", os.geteuid())


def _log_aws_version() -> None:
    """Logs what ``aws --version`` prints; an ``aws`` that cannot run raises ``ContractSuiteError``."""
    completed = _aws(arguments=AWS_VERSION_ARGUMENTS)
    logger.info("aws --version: %s", (completed.stdout + completed.stderr).strip())


def _caller_identity() -> Any:
    """The JSON document ``aws sts get-caller-identity --output json`` prints; an ``aws`` that cannot run, or output
    that is no JSON, raises ``ContractSuiteError``."""
    completed = _aws(arguments=CALLER_IDENTITY_ARGUMENTS)
    try:
        return json.loads(s=completed.stdout)
    except ValueError as exc:
        shown = " ".join(["aws", *CALLER_IDENTITY_ARGUMENTS])
        raise session_builder.ContractSuiteError(
            message=f"`{shown}` printed no JSON: {exc}", details={DETAIL_COMMAND: shown}
        ) from exc


def _caller_described(*, arn: str, account_id: str) -> str:
    """How a problem names a caller that is no session of the runner role: its role segment, whether it is in the
    account ``account_id`` and whether it names a session, never the whole ARN."""
    _, mark, rest = arn.partition(ASSUMED_ROLE_MARK)
    if not mark:
        return "no assumed-role session"
    segment, _, session_name = rest.partition(ARN_SEPARATOR)
    in_account = arn.startswith(STS_ACCOUNT_PREFIX.format(account_id=account_id))
    where = "the dev account" if in_account else "another account"
    named = "" if session_name else ", with no session name"
    return f"a session of role {segment!r} in {where}{named}"


def identity_problem(*, identity: Any, account_id: str, role: str) -> Optional[str]:
    """The problem of a caller identity, or ``None`` when its ``Arn`` is
    ``arn:aws:sts::<account_id>:assumed-role/<role>/`` followed by a session name (AC-8.6). An identity that is no
    JSON object or holds no ``Arn`` string, an ARN of another role, account or kind, and one with no session name each
    give one problem."""
    arn = identity.get(KEY_ARN) if isinstance(identity, dict) else None
    if not isinstance(arn, str):
        return f"The caller identity holds no `{KEY_ARN}` string, so it is no session of the runner role {role}"
    prefix = ASSUMED_ROLE_PREFIX.format(account_id=account_id, role=role)
    if arn.startswith(prefix) and len(arn) > len(prefix):
        logger.info("The caller identity is a session of the runner role %s in the dev account", role)
        return None
    described = _caller_described(arn=arn, account_id=account_id)
    return f"The caller identity is not a session of the runner role {role} in the dev account: it is {described}"


def session_problem(*, run: session_builder.SessionRun) -> Optional[str]:
    """The problem of the probe session's run, or ``None`` when its last ``result`` event has ``is_error`` false
    (AC-8.6), whatever its exit code. A run with no ``result`` event (``SessionRun.result`` raises
    ``ContractSessionError``) gives a problem, never an error."""
    try:
        result = run.result
    except session_builder.ContractSessionError as exc:
        return f"The probe session has no result to judge: {exc}"
    is_error = result.get(stream_reader.KEY_IS_ERROR)
    subtype = result.get(stream_reader.KEY_SUBTYPE)
    if is_error is False:
        logger.info("The probe session of plan %s ended with subtype %r and no error", run.plan.name, subtype)
        return None
    terminal_reason = result.get(stream_reader.KEY_TERMINAL_REASON)
    return (
        f"The probe session of plan {run.plan.name} ended with is_error {is_error!r}, subtype {subtype!r} and "
        f"terminal_reason {terminal_reason!r} (exit code {run.exit_code}); its stderr: {run.stderr_text}"
    )


def _probe_run() -> session_builder.SessionRun:
    """The run of one ``PROBE_PLAN`` session with a fresh session id, started through ``session_builder.start`` in a
    fresh temporary directory, removed afterwards, with a ``write_settings`` file and no capture hook. A session that
    cannot start, outlives ``SESSION_TIMEOUT_SECONDS`` or writes an unreadable stream raises
    ``ContractSessionError``."""
    with tempfile.TemporaryDirectory(prefix=WORKSPACE_PREFIX) as name:
        directory = Path(name)
        settings_file = directory / SETTINGS_NAME
        settings_writer.write_settings(path=settings_file)
        handle = session_builder.start(
            plan=PROBE_PLAN,
            session_id=str(uuid.uuid4()),
            settings_file=settings_file,
            cwd=directory,
            stream_path=directory / STREAM_NAME,
            timeout_seconds=session_builder.SESSION_TIMEOUT_SECONDS,
        )
        return handle.wait()


def _exit_code(*, problems: Sequence[str]) -> int:
    """Logs each of ``problems``; 1 when there is any, otherwise 0."""
    for problem in problems:
        logger.error("Probe problem: %s", problem)
    if problems:
        logger.error("The runner probe found %d problems; the suite does not run", len(problems))
        return EXIT_PROBLEM
    logger.info("The runner probe found no problem")
    return EXIT_PASSED


def main() -> int:
    """The probe step (design "The probe"): logs the runner, runs ``aws --version``, makes the identity check on the
    caller identity and the session check on one ``PROBE_PLAN`` session, and returns 1 when any of them gave a
    problem, having logged each, otherwise 0. No check is skipped because another gave a problem."""
    _log_runner()
    problems: list[str] = []
    try:
        _log_aws_version()
    except session_builder.ContractSuiteError as exc:
        problems.append(str(exc))
    try:
        identity = _caller_identity()
    except session_builder.ContractSuiteError as exc:
        problems.append(str(exc))
    else:
        found = identity_problem(
            identity=identity,
            account_id=settings_writer.dev_entry().account_id,
            role=cdk.settings.role_name(env=settings_writer.DEV_ENTRY_NAME),
        )
        problems += [found] if found is not None else []
    try:
        run = _probe_run()
    except session_builder.ContractSessionError as exc:
        problems.append(str(exc))
    else:
        found = session_problem(run=run)
        problems += [found] if found is not None else []
    return _exit_code(problems=problems)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    sys.exit(main())
