"""The settings file every client-contract session starts with (issue #99, design.md "Sessions", "Scenario:
`contract_broken_credentials.py`"; AC-3.3, AC-7.4).

``write_settings`` writes the file a session's ``--settings`` names. Its ``env`` block is ``BASE_ENV`` (AC-3.3's fixed
pairs), then ``AWS_REGION``, the region of the ``dev`` entry of ``config/aws_accounts.json`` (``dev_entry``), then the
caller's extra pairs. With ``capture`` it registers ``capture_hook.py`` for ``SessionStart``, ``PreToolUse``, ``Stop``
and ``StopFailure`` in the command-and-arguments shape ``src/hooks/hooks.py`` ``registration_block`` uses; with
``allow`` it writes ``permissions.allow``. Hooks and permissions are written only when given.

``broken_credentials_env`` is AC-7.4's recipe: the ``env`` pairs that remove every AWS credential source from one
session, given to ``write_settings`` as its extra pairs, so only that session's settings file carries them and the
job's environment is untouched.

The module imports ``cdk.accounts`` by absolute name (its caller puts the repository root on ``sys.path``) and its
sibling ``session_builder`` by module name (design "Collection").
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping, Optional, Sequence

import session_builder

from cdk.accounts import AccountEntry, load_accounts

logger = logging.getLogger(__name__)

TEXT_ENCODING = "utf-8"
JSON_INDENT = 2
LINE_END = "\n"

# The settings file's keys (design Components: each JSON key a named constant, defined once).
ENV_KEY = "env"
HOOKS_KEY = "hooks"
PERMISSIONS_KEY = "permissions"
ALLOW_KEY = "allow"
#: A hook object's keys and type, as ``src/hooks/hooks.py`` ``registration_block`` writes them.
HOOK_TYPE_KEY = "type"
HOOK_COMMAND_KEY = "command"
HOOK_ARGS_KEY = "args"
COMMAND_HOOK_TYPE = "command"
#: The events the capture hook records (design "Sessions").
CAPTURE_EVENTS = ("SessionStart", "PreToolUse", "Stop", "StopFailure")
#: ``capture_hook.py`` runs isolated, which keeps its own directory off ``sys.path`` (design "Collection").
ISOLATED_FLAG = "-I"

# AC-3.3: the accounts entry the region comes from, and the region's variable.
DEV_ENTRY_NAME = "dev"
REGION_NAME = "AWS_REGION"
#: AC-3.3's fixed pairs: Claude Code on Amazon Bedrock, no update, and the two pinned model names (requirements AC-3.3).
BASE_ENV: Mapping[str, str] = MappingProxyType(
    {
        "CLAUDE_CODE_USE_BEDROCK": "1",
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_UPDATES": "1",
        "ANTHROPIC_DEFAULT_OPUS_MODEL": "eu.anthropic.claude-opus-5-5",
        "ANTHROPIC_DEFAULT_SONNET_MODEL": "eu.anthropic.claude-sonnet-5-5",
    }
)
#: The ``details`` key of the refusal of an accounts file with no ``dev`` entry: the names it holds.
DETAIL_ENTRIES = "entries"

# AC-7.4: the broken-credentials recipe (design "Scenario: `contract_broken_credentials.py`").
EMPTY = ""
CONTAINER_PREFIX = "AWS_CONTAINER_"
#: The four documented container names, emptied whether or not the environment holds them.
DOCUMENTED_CONTAINER_NAMES = (
    "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI",
    "AWS_CONTAINER_CREDENTIALS_FULL_URI",
    "AWS_CONTAINER_AUTHORIZATION_TOKEN",
    "AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE",
)
METADATA_DISABLED_NAME = "AWS_EC2_METADATA_DISABLED"
METADATA_DISABLED = "true"
#: The two file variables, each with the name of the empty file it names in the scenario's directory: an empty file
#: variable falls back to ``~/.aws``, so both files exist.
AWS_FILES = (
    ("AWS_CONFIG_FILE", "empty-aws-config"),
    ("AWS_SHARED_CREDENTIALS_FILE", "empty-aws-shared-credentials"),
)
#: The static credential and profile names the recipe empties.
STATIC_SOURCE_NAMES = (
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_PROFILE",
    "AWS_WEB_IDENTITY_TOKEN_FILE",
    "AWS_ROLE_ARN",
    "AWS_BEARER_TOKEN_BEDROCK",
)
#: The bound on the session's API retries (code.claude.com/docs/en/env-vars).
MAX_RETRIES_NAME = "CLAUDE_CODE_MAX_RETRIES"
MAX_RETRIES = "1"


def dev_entry() -> AccountEntry:
    """The entry named ``dev`` of ``cdk.accounts.load_accounts()``; an accounts file without one raises
    ``ContractSuiteError`` naming the entries it holds."""
    entries = load_accounts()
    for entry in entries:
        if entry.name == DEV_ENTRY_NAME:
            return entry
    names = [entry.name for entry in entries]
    raise session_builder.ContractSuiteError(
        message=f"The accounts file holds no entry named {DEV_ENTRY_NAME!r}, only {names}",
        details={DETAIL_ENTRIES: names},
    )


def _capture_hooks(*, capture_hook: Path, capture_file: Path) -> dict[str, Any]:
    """The ``hooks`` block that runs ``capture_hook`` with ``capture_file`` for every ``CAPTURE_EVENTS`` event: one
    command hook each, ``command`` the running interpreter and ``args`` ``["-I", <capture_hook>, <capture_file>]``."""
    arguments = [ISOLATED_FLAG, str(capture_hook), str(capture_file)]
    return {
        event: [
            {
                HOOKS_KEY: [
                    {HOOK_TYPE_KEY: COMMAND_HOOK_TYPE, HOOK_COMMAND_KEY: sys.executable, HOOK_ARGS_KEY: list(arguments)}
                ]
            }
        ]
        for event in CAPTURE_EVENTS
    }


def write_settings(
    *,
    path: Path,
    env_extra: Optional[Mapping[str, str]] = None,
    capture: Optional[tuple[Path, Path]] = None,
    allow: Optional[Sequence[str]] = None,
) -> None:
    """Write the settings file at ``path``: ``env`` is ``BASE_ENV``, ``AWS_REGION`` the ``dev`` entry's region and the
    ``env_extra`` pairs; ``capture``, a ``(capture_hook, capture_file)`` pair, adds ``hooks``; ``allow`` adds
    ``permissions.allow``."""
    document: dict[str, Any] = {ENV_KEY: {**BASE_ENV, REGION_NAME: dev_entry().region, **(env_extra or {})}}
    if capture is not None:
        capture_hook, capture_file = capture
        document[HOOKS_KEY] = _capture_hooks(capture_hook=capture_hook, capture_file=capture_file)
    if allow is not None:
        document[PERMISSIONS_KEY] = {ALLOW_KEY: list(allow)}
    path.write_text(data=json.dumps(obj=document, indent=JSON_INDENT) + LINE_END, encoding=TEXT_ENCODING)
    logger.debug("Wrote the session settings file %s", path)


def _empty_file(*, directory: Path, name: str) -> Path:
    """The absolute path of the file ``name`` directly in ``directory``, created empty (an existing one is
    emptied)."""
    path = (directory / name).resolve()
    path.write_bytes(data=b"")
    return path


def broken_credentials_env(*, environ: Mapping[str, str], scenario_dir: Path) -> dict[str, str]:
    """AC-7.4's ``env`` pairs, which remove every AWS credential source from one session: each ``AWS_CONTAINER_``
    name of ``environ`` and the four documented container names empty; ``AWS_EC2_METADATA_DISABLED=true``;
    ``AWS_CONFIG_FILE`` and ``AWS_SHARED_CREDENTIALS_FILE`` naming two empty files created in ``scenario_dir``; the
    static credential and profile names empty; and ``CLAUDE_CODE_MAX_RETRIES=1``. No other name of ``environ`` is in
    it, and ``environ`` is left unchanged."""
    container = sorted({*(name for name in environ if name.startswith(CONTAINER_PREFIX)), *DOCUMENTED_CONTAINER_NAMES})
    recipe = {name: EMPTY for name in container}
    recipe[METADATA_DISABLED_NAME] = METADATA_DISABLED
    for variable, file_name in AWS_FILES:
        recipe[variable] = str(_empty_file(directory=scenario_dir, name=file_name))
    recipe.update({name: EMPTY for name in STATIC_SOURCE_NAMES})
    recipe[MAX_RETRIES_NAME] = MAX_RETRIES
    return recipe
