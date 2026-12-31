"""The client-contract suite's offline guards, configuration, helpers, scenarios, probe and workflow, read and loaded
from the repository (issue #99, design.md "Collection", "The installed clone", "Sessions", "Verdict lines", the four
"Scenario:" sections, "The probe", "The workflow", Testing Strategy, Correctness Properties; AC-1.1 to AC-1.3, AC-2.1,
AC-3.1 to AC-3.4, AC-4.1, AC-4.2, AC-5.4, AC-7.4, AC-8.1 to AC-8.8, UB-1, UB-3).

``test/client_contract/`` is a live tree with its own ``pytest.ini``: the default collection collects none of its
scenarios but imports its ``conftest.py``. These tests run in the default collection with no network, no credential
and no ``claude``:

- UB-3: ``offline_guard()``, and the fixture ``offline`` over it, make ``socket.socket.connect`` raise, refuse a
  process start that names ``claude``, and make ``builtins.open``, ``io.open``, ``os.open`` and ``pathlib.Path.open``
  refuse any path under a directory named ``credentials``, wherever it is (in a linked worktree the real token is in
  the main checkout's ``credentials/``). The other default tests of the suite load this file by path
  under ``client_contract_layout`` and call ``offline_guard()``, so this file imports with no side effect.
- AC-1.3: with ``fleet_installed_clone``, ``forge_ephemeral`` and every ``framework_installer`` entry first taken off
  ``sys.modules``, the conftest loads by path inside the guard with every process start refused, and loads
  ``test/fleet_support/installed_clone.py`` under ``fleet_installed_clone``; and ``skipping_outcomes`` and
  ``collection_hooks`` of L find nothing in any module of ``test/client_contract/`` or ``test/fleet_support/``.
- AC-2.1 (AST): the conftest's ``installed_clone`` is a ``pytest.fixture`` with no ``scope`` that calls
  ``refuse_distributed_run`` before its one ``with`` block, whose item calls ``installed_clone`` on the module the
  conftest loaded under ``fleet_installed_clone``, whatever name binds it, and yields once inside it; and
  ``installed_clone.py`` enters ``provision`` once, as a ``with`` item.
- UB-1 (AST): no module of ``src/hooks/`` or ``src/payload/`` imports a module of the ``test`` package, or imports, or
  names in a string other than a docstring, ``fleet_support``, ``client_contract`` or ``forge_ephemeral``.
- AC-3.1: ``session_builder.arguments`` of a synthetic ``SessionPlan``, for each value of ``resume`` and of
  ``include_hook_events``, starts ``[claude, -p]``, holds the leg's flag pairs and ``--verbose``, ``--resume S`` or
  ``--session-id S`` and never both, ``--include-hook-events`` only when the plan asks for hook events, and none of
  ``--bare``, ``--permission-mode`` or ``--dangerously-skip-permissions`` (``_argument_problems``, which wave 4's
  test applies to every ``PLANS`` entry and ``PROBE_PLAN``).
- AC-3.3: the ``env`` that ``settings_writer.write_settings`` writes holds AC-3.3's pairs exactly, ``AWS_REGION`` read
  here from ``config/aws_accounts.json`` with ``json``, never through ``cdk``.
- AC-7.4: ``settings_writer.broken_credentials_env`` of a synthetic environment and ``tmp_path`` empties every
  ``AWS_CONTAINER_`` name it holds and the four documented ones, disables the metadata service, and names two empty
  files it created in ``tmp_path`` for the AWS config and shared-credentials files.
- AC-3.4: ``session_builder.require`` judges a synthetic ``SessionRun`` by its last ``result`` event, never by its exit
  code.
- AC-4.1, AC-4.2: ``verdict_log.log_verdict`` emits one INFO record, ``CONTRACT-VERDICT `` and a sorted-key JSON object
  of the five fields; ``verdict_log.expectation_problem`` gives a problem naming the pair exactly when a verdict
  differs from what ``relied_on`` holds for it.
- AC-8.1 to AC-8.5, AC-8.7, AC-8.8: ``.github/workflows/client-contract.yml``, read through L's ``WorkflowReader``
  after asserting that it exists, with ``cdk.settings`` imported by name: the name the webhook's ``WORKFLOW_NAME``
  filter matches and no ``run-name``; the suite's pull-request ``paths`` and one weekly ``cron``, nothing else; one job
  on ``label_prefix(env="dev")`` plus the run's id and attempt, under ``BUILD_TIMEOUT_MINUTES``, skipping a fork's
  pull request; ``contents: read`` only, no cache, no AWS credential step, ``secrets`` only as the test token in the
  credential step's ``env``, no change of user; the documented installer with no version, then ``claude --version``
  before the probe and the suite; the suite the last step, and nothing continuing on error.
- AC-8.6: the probe step before the suite step; and ``runner_probe.py``, loaded by path after the four helpers with
  every process start refused while it imports: ``PROBE_PLAN`` one turn of a fresh session; ``identity_problem`` gives
  none only for a session of ``role_name(env="dev")`` in the dev account; ``session_problem`` gives one for an error or
  a missing ``result``, none for a last ``result`` that is no error; and ``main``, with its ``aws`` runs
  (``subprocess.run``), ``session_builder.start``, its two checks and ``os.geteuid`` replaced and every other process
  start refused, runs both checks and exits 1 when one gives a problem, logging each, and 0 when neither does; and it
  exits 1, logging what failed, when ``aws`` cannot start, outlives its bound or exits non-zero, the identity is no
  JSON, or the session cannot start or outlives its bound, still making the check whose input it has.
- AC-1.1: ``test/client_contract/pytest.ini``, read with L's ``CaseKeepingParser``, is L's
  ``EXPECTED_FORGE_CONFIGURATION`` but ``python_files = contract_*.py``; no path of either tree is named ``test_*.py``
  or ``*_test.py``.
- AC-1.2, UB-3: ``pytest --collect-only`` (L's ``collect_only``, which runs no test) collects nothing under
  ``-c pyproject.toml test/client_contract``, so the default collection runs no scenario; on the suite path, with its
  configfile in place, it collects exactly the ``test_`` functions an AST walk finds in the ``contract_*.py`` modules.
- AC-2.1 (AST): no ``contract_*.py`` calls ``provision``.
- AC-3.1, AC-3.2: each ``contract_*.py``, loaded by path after the four helpers and ``payload_shapes.py`` with every
  process start refused, has a non-empty ``PLANS`` holding every plan it binds, and each entry and ``PROBE_PLAN``
  starts a keeper leg. AST: a string naming ``claude`` occurs only as ``session_builder.CLAUDE``; ``session_builder.py``
  makes one process start, inside ``start``, its argv a call of ``arguments``; ``runner_probe.py`` starts only
  ``aws`` from a list literal; no other module imports ``subprocess`` or starts a process; ``SessionPlan(...)`` is
  called only at module level.
- AC-4.1, AC-5.4 (AST; DL-013): each scenario ``test_`` function calls ``log_verdict`` and ends with its one
  ``assert``, ``assert not problems`` with or without a message, every ``log_verdict`` call before it; no other
  ``assert`` exists in the suite; ``contract_resume.py`` logs its ``settings-again`` verdict, a statement of its own,
  before the statement that raises its ``session-id`` precondition.
- AC-4.2 (AST): each scenario binds ``RELIED_ON`` once at module level and names it elsewhere only as
  ``expectation_problem``'s ``relied_on=``; no ``Verdict(...)`` argument names ``RELIED_ON`` or
  ``expectation_problem``.

Each AST rule over ``contract_*.py`` first asserts that the scanned set is exactly design Components' four scenario
modules, and each rule over every module of ``test/client_contract/`` that the set holds every module Components puts
there, ``capture_hook.py`` among them, so no rule passes over a missing file.

Every subject, and L (``test/test_forge_suite_layout.py``, whose AST helpers these tests reuse), is loaded by path
inside a test body (``_load_by_path``) after asserting that its file exists, so a missing subject fails its test on an
assertion, never on an import or a collection error. The helpers ``stream_reader.py``, ``session_builder.py``,
``settings_writer.py`` and ``verdict_log.py`` load in that order (``_helper``), each under its own module name, the
name the scenarios import it by, with the repository root first on ``sys.path`` for the test so that
``settings_writer.py`` imports ``cdk.accounts``. ``runner_probe.py`` loads after them under ``runner_probe``. Every
helper, probe and workflow test runs inside ``offline_guard()`` (fixture ``offline``).

Run: ``python scripts/run_tests.py test/test_client_contract_layout.py``.
"""

from __future__ import annotations

import ast
import builtins
import configparser
import contextlib
import fnmatch
import importlib.util
import io
import json
import logging
import os
import pathlib
import re
import socket
import subprocess
import sys
import uuid
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PurePath
from types import ModuleType
from typing import Any, Callable, Iterator, Mapping, Optional, Sequence

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ENCODING = "utf-8"
PYTHON_FILES = "*.py"
MODULE_SEPARATOR = "."

# L, the forge suite's layout test, loaded by path under its fixed key (`test/test_framework_install_ci_job.py`).
LAYOUT_PATH = ROOT / "test" / "test_forge_suite_layout.py"
LAYOUT_MODULE = "forge_suite_layout"
LAYOUT_DESCRIPTION = "the forge suite's layout test"

# design Components: the suite's conftest and the shared fixture, and the keys design "Collection" loads them under.
SUITE_DIRECTORY = ROOT / "test" / "client_contract"
FLEET_SUPPORT_DIRECTORY = ROOT / "test" / "fleet_support"
CONTRACT_TREES = (SUITE_DIRECTORY, FLEET_SUPPORT_DIRECTORY)
CONFTEST_PATH = SUITE_DIRECTORY / "conftest.py"
CONFTEST_NAME = "test/client_contract/conftest.py"
CONFTEST_DESCRIPTION = "the client-contract suite's conftest"
#: The key these tests load the conftest under; taken off ``sys.modules`` before each guarded load.
CONFTEST_MODULE = "client_contract_conftest"
INSTALLED_CLONE_PATH = FLEET_SUPPORT_DIRECTORY / "installed_clone.py"
INSTALLED_CLONE_NAME = "test/fleet_support/installed_clone.py"
INSTALLED_CLONE_DESCRIPTION = "the installed-clone fixture"
INSTALLED_CLONE_MODULE = "fleet_installed_clone"
EPHEMERAL_MODULE = "forge_ephemeral"
INSTALLER_PACKAGE = "framework_installer"
#: The ``sys.modules`` entries a guarded conftest load makes afresh, beside every ``framework_installer`` entry.
RELOADED_MODULES = frozenset({CONFTEST_MODULE, INSTALLED_CLONE_MODULE, EPHEMERAL_MODULE})
SYS_PATH = "path"

# AC-2.1: the conftest's fixture, and the function of `installed_clone.py` its one `with` item calls.
FIXTURE_NAME = "installed_clone"
CONTEXT_FUNCTION = "installed_clone"

# UB-3: what the guard refuses.
#: The directory name the guard refuses every path under, wherever it is.
CREDENTIALS_SEGMENT = "credentials"
CONNECTS = ("connect", "connect_ex")
#: The calls a read or a write of a file goes through (`test/test_forge_support.py` `OPEN_TARGETS`); the guard also
#: replaces ``pathlib.Path.open``.
OPEN_TARGETS = ((builtins, "open"), (io, "open"), (os, "open"))
PATH_OPEN = "open"
PATH_OPENER = "pathlib.Path.open"
#: The parameter that names the file: ``file`` of ``open`` and ``io.open``, ``path`` of ``os.open``.
OPENED_FILE_KEYWORDS = ("file", "path")
POPEN_INIT = "__init__"
POPEN_STARTER = "subprocess.Popen"
#: ``Popen(args, bufsize, executable, ...)``: the parameters that name the program, and their positions after ``self``.
POPEN_PROGRAM_KEYWORDS = ("args", "executable")
POPEN_PROGRAM_POSITIONS = (0, 2)
#: The ``os`` functions that start a program, where the platform has them.
OS_PROCESS_STARTS = ("system", "execv", "execve", "spawnv", "spawnve", "posix_spawn", "posix_spawnp", "startfile")
CLAUDE_PROGRAM = "claude"
#: A file name that runs Claude Code: the program, and the forms Windows starts it under.
CLAUDE_PROGRAMS = frozenset({CLAUDE_PROGRAM, "claude.exe", "claude.cmd", "claude.bat", "claude.ps1"})
QUOTES = "'\""

# UB-1: the shipped trees, the package the repository's `test/` imports as, and the suites' support names.
SHIPPED_TREES = (ROOT / "src" / "hooks", ROOT / "src" / "payload")
TEST_PACKAGE = "test"
TEST_SUPPORT_NAMES = ("fleet_support", "client_contract", "forge_ephemeral")
#: The nodes that can load a module: the two import statements, and a call of ``__import__`` or ``import_module``.
IMPORTING_NODES = (ast.Import, ast.ImportFrom, ast.Call)
#: A module that reaches the test tree on lines 2, 3 and 4 and names a support module in its docstring only, so UB-1's
#: scan is shown to find each kind of reach before it scans the shipped trees.
UB1_SAMPLE_NAME = "sample.py"
UB1_SAMPLE = (
    '"""Names client_contract in its docstring only."""\n'
    "import test.forge.ephemeral\n"
    "from . import fleet_support\n"
    'LOADED = "forge_ephemeral"\n'
)
UB1_SAMPLE_LINES = [2, 3, 4]
PROBLEM_SEPARATOR = ":"
PROBLEM_LINE_FIELD = 1

# The guard's own test: a name no file under a `credentials/` directory has, so an unguarded open reads nothing, and a
# file under `tmp_path` whose name starts with the segment but is no `credentials/` directory, which the guard allows.
GUARD_PROBE_NAME = "offline-guard-probe.txt"
GUARD_NOTE_NAME = "credentialsfile.txt"
GUARD_NOTE = "offline"
LOOPBACK = ("127.0.0.1", 9)

# design "Collection": the helpers, loaded by path in this order, each under the module name the scenarios import it by.
STREAM_READER = "stream_reader"
SESSION_BUILDER = "session_builder"
SETTINGS_WRITER = "settings_writer"
VERDICT_LOG = "verdict_log"
HELPERS = (STREAM_READER, SESSION_BUILDER, SETTINGS_WRITER, VERDICT_LOG)
HELPER_DESCRIPTION = "the client-contract helper"
PYTHON_SUFFIX = ".py"

# AC-3.1: a keeper leg's argument list (design "Sessions"; design note §2, row "Leg"; DL-002).
PRINT_FLAG = "-p"
OUTPUT_FORMAT_FLAG = "--output-format"
STREAM_JSON = "stream-json"
VERBOSE_FLAG = "--verbose"
SETTINGS_FLAG = "--settings"
MAX_TURNS_FLAG = "--max-turns"
SESSION_ID_FLAG = "--session-id"
RESUME_FLAG = "--resume"
HOOK_EVENTS_FLAG = "--include-hook-events"
#: The flags no leg passes.
FORBIDDEN_FLAGS = ("--bare", "--permission-mode", "--dangerously-skip-permissions")
#: Every flag a leg may pass ("No other flag exists in the module").
LEG_FLAGS = frozenset(
    {
        PRINT_FLAG,
        OUTPUT_FORMAT_FLAG,
        VERBOSE_FLAG,
        SETTINGS_FLAG,
        MAX_TURNS_FLAG,
        SESSION_ID_FLAG,
        RESUME_FLAG,
        HOOK_EVENTS_FLAG,
    }
)
FLAG_MARK = "-"
#: The synthetic plans' fields and the session id and settings file their argument lists are built for.
PLAN_NAME = "layout-plan"
PLAN_PROMPT = "Reply with the single word READY."
PLAN_MAX_TURNS = 3
SESSION_ID = "6f1c0d2a-4b7e-4c39-9a85-2e0f3b1d7c64"
SETTINGS_FILE = Path("contract-settings.json")

# AC-3.3: the settings file's `env` block (requirements AC-3.3), and the accounts file its region comes from.
SETTINGS_NAME = "settings.json"
ENV_KEY = "env"
ACCOUNTS_NAME = "config/aws_accounts.json"
ACCOUNTS_PATH = ROOT / ACCOUNTS_NAME
ACCOUNTS_KEY = "accounts"
DEV_ENTRY = "dev"
REGION_KEY = "region"
REGION_NAME = "AWS_REGION"
#: AC-3.3's pairs beside ``AWS_REGION``, as requirements AC-3.3 spells them.
BEDROCK_PAIRS = {
    "CLAUDE_CODE_USE_BEDROCK": "1",
    "DISABLE_AUTOUPDATER": "1",
    "DISABLE_UPDATES": "1",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "eu.anthropic.claude-opus-5-5",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "eu.anthropic.claude-sonnet-5-5",
}
#: An ``env_extra`` pair, as ``contract_resume.py``'s second settings file adds one.
MARKER_NAME = "SFF_CONTRACT_MARKER"
MARKER_VALUE = "layout-marker"

# AC-7.4: the broken-credentials recipe (design "Scenario: `contract_broken_credentials.py`").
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
#: The two file variables, each naming an empty file the recipe creates in the scenario's directory.
AWS_FILE_NAMES = ("AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE")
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
MAX_RETRIES_NAME = "CLAUDE_CODE_MAX_RETRIES"
MAX_RETRIES = "1"
EMPTY = ""
#: A job environment: one documented container name, one undocumented one, a look-alike that does not start with the
#: prefix, and two names the recipe leaves alone.
SYNTHETIC_ENVIRON = {
    "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI": "/v2/credentials/layout-probe",
    "AWS_CONTAINER_LAYOUT_PROBE": "probe",
    "AWS_CONTAINERISH": "not-a-container-name",
    "AWS_REGION": "eu-central-1",
    "PATH": "/usr/local/bin:/usr/bin",
}

# AC-3.4: the stream events a synthetic run holds (design "Sessions"), and what `require` accepts.
TYPE_KEY = "type"
SUBTYPE_KEY = "subtype"
IS_ERROR_KEY = "is_error"
TERMINAL_REASON_KEY = "terminal_reason"
SESSION_ID_KEY = "session_id"
VERSION_KEY = "claude_code_version"
MODEL_KEY = "model"
MESSAGE_KEY = "message"
MESSAGE_ID_KEY = "id"
SYSTEM_TYPE = "system"
INIT_SUBTYPE = "init"
ASSISTANT_TYPE = "assistant"
RESULT_TYPE = "result"
SUCCESS = "success"
DURING_EXECUTION = "error_during_execution"
MAX_TURNS_SUBTYPE = "error_max_turns"
TERMINAL_REASON = "layout-terminal-reason"
CLIENT_VERSION = "0.0.0-layout"
MODEL = "layout-model"
MESSAGE_ID = "layout-message"
STDERR_TEXT = "layout stderr: the session ended"
#: A session that must complete accepts only ``(False, "success")``; the Stop-gate session also accepts its turn limit.
ACCEPT_SUCCESS = ((False, SUCCESS),)
ACCEPT_SUCCESS_OR_MAX_TURNS = ((False, SUCCESS), (True, MAX_TURNS_SUBTYPE))
ERROR_EXIT = 1

# AC-4.1, AC-4.2: the verdict line (design "Verdict lines").
VERDICT_PREFIX = "CONTRACT-VERDICT "
ASSUMPTION_KEY = "assumption"
SIGNAL_KEY = "signal"
VERDICT_KEY = "verdict"
OBSERVED_KEY = "observed"
PROVEN = "proven"
REFUTED = "refuted"
LINE_BREAK = "\n"
LOGGED_ASSUMPTION = "§6.2"
LOGGED_SIGNAL = "session-id"
#: Observed values in an order that is not sorted, so the line's sorted keys are the writer's.
LOGGED_OBSERVED = {"records": 4, "every_session_id_matches": True}
#: Two (assumption, signal) pairs and the verdict the plan relies on for each.
RELIED_ON_FIRST = ("§6.1", "turn-continues")
RELIED_ON_SECOND = ("§6.5", "cold-not-above-held")
RELIED_ON_SAMPLE = {RELIED_ON_FIRST: PROVEN, RELIED_ON_SECOND: REFUTED}
JUDGED_OBSERVED = {"count": 1}

# `cdk.settings`, imported by absolute name with the repository root first on `sys.path` (design "Collection"), for the
# runner label, the build timeout, the webhook's filter group and the runner role's name.
CDK_SETTINGS_MODULE = "cdk.settings"
CDK_SETTINGS_PATH = ROOT / "cdk" / "settings.py"
DEV_ENV = "dev"
#: Another entry's name, whose role is a role the dev runner's identity check refuses.
OTHER_ENV = "prod"

# AC-8.6: the probe (design "The probe"), loaded by path after the four helpers under the name a scenario would import
# it by, and the process starts refused while it is imported and while its `main` runs with its effects replaced.
PROBE_PATH = SUITE_DIRECTORY / "runner_probe.py"
PROBE_NAME = "test/client_contract/runner_probe.py"
PROBE_MODULE = "runner_probe"
PROBE_DESCRIPTION = "the runner probe"
CONFTEST_IMPORT = f"{CONFTEST_NAME} was imported"
PROBE_IMPORT = f"{PROBE_NAME} was imported"
PROBE_RUN = f"{PROBE_NAME} `main` ran with its `aws` runs and its session start replaced"
PROBE_PLAN_SYMBOL = "PROBE_PLAN"
IDENTITY_CHECK = "identity_problem"
SESSION_CHECK = "session_problem"
PROBE_ENTRY = "main"
#: AC-8.6: the probe session's turn limit.
PROBE_MAX_TURNS = 1
#: The session start the probe calls through ``session_builder``, the ``subprocess`` function its ``aws`` runs go
#: through (``subprocess.check_output`` and ``getoutput`` call it too), and the ``os`` function it logs the user by.
START_FUNCTION = "start"
SUBPROCESS_RUN = "run"
GETEUID = "geteuid"
#: The build's user, root (DL-003), as the replaced ``os.geteuid`` gives it.
ROOT_UID = 0
#: ``session_builder.start``'s parameters the probe's session is judged by (design "Sessions").
PLAN_PARAMETER = "plan"
SESSION_ID_PARAMETER = "session_id"
SETTINGS_FILE_PARAMETER = "settings_file"
#: The two checks' parameters (design "The probe").
IDENTITY_PARAMETER = "identity"
ACCOUNT_ID_PARAMETER = "account_id"
ROLE_PARAMETER = "role"
RUN_PARAMETER = "run"
#: ``subprocess.run``'s parameter that names the command, and those that ask for text rather than bytes.
ARGS_PARAMETER = "args"
TEXT_PARAMETERS = ("text", "universal_newlines", "encoding", "errors")
#: The two ``aws`` commands the probe runs, in its order, and what the replaced runs print for them.
AWS_PROGRAM = "aws"
AWS_VERSION_ARGV = (AWS_PROGRAM, "--version")
CALLER_IDENTITY_ARGV = (AWS_PROGRAM, "sts", "get-caller-identity", "--output", "json")
PROBE_AWS_RUNS = [list(AWS_VERSION_ARGV), list(CALLER_IDENTITY_ARGV)]
AWS_VERSION_TEXT = "aws-cli/2.0.0 Python/3.10.0 Linux/layout exe/x86_64.layout\n"
EXIT_SUCCESS = 0
EXIT_FAILURE = 1
#: The problems the replaced checks give.
IDENTITY_PROBLEM = "layout: the caller identity is not a session of the dev runner role"
SESSION_PROBLEM = "layout: the probe session's result is an error"
#: How a replaced ``aws`` run fails (design "The probe": "A missing `aws` is a failure"), the ``subprocess.run``
#: parameter its bound is given by, and what a run that exits non-zero gives.
AWS_CANNOT_START = "cannot-start"
AWS_OUTLIVES_BOUND = "outlives-its-bound"
AWS_EXITS_NON_ZERO = "exits-non-zero"
TIMEOUT_PARAMETER = "timeout"
AWS_FAILED_EXIT = 255
AWS_FAILED_STDERR = "layout: aws could not run the command"
AWS_NOT_FOUND = "layout: no aws on the PATH"
#: The two commands as a probe problem names them, and a caller identity that is no JSON.
AWS_VERSION_SHOWN = " ".join(AWS_VERSION_ARGV)
CALLER_IDENTITY_SHOWN = " ".join(CALLER_IDENTITY_ARGV)
NO_JSON_IDENTITY = "layout: this is no JSON\n"
#: How the replaced probe session fails, and the message of the ``ContractSessionError`` it raises.
SESSION_CANNOT_START = "cannot-start"
SESSION_OUTLIVES_BOUND = "outlives-its-bound"
SESSION_START_ERROR = "layout: the probe session could not start"
SESSION_WAIT_ERROR = "layout: the probe session was still running at its deadline and was killed"
#: The settings file's hook block, which the probe's settings file does not hold (no capture hook).
HOOKS_KEY = "hooks"
#: The dev entry's account id field in ``config/aws_accounts.json``, read here with ``json``.
ACCOUNT_ID_FIELD = "account_id"

# AC-8.6: a caller identity as `aws sts get-caller-identity --output json` prints it, and the ARNs the check is given.
ARN_KEY = "Arn"
IDENTITY_ACCOUNT_KEY = "Account"  # pragma: allowlist secret
USER_ID_KEY = "UserId"
ROLE_SESSION_NAME = "layout-probe-session"
USER_ID_TEMPLATE = "LAYOUTROLEID:{session}"
ASSUMED_ROLE_ARN = "arn:aws:sts::{account_id}:assumed-role/{role}/{session}"
ROLE_ARN = "arn:aws:iam::{account_id}:role/{role}"
USER_ARN = "arn:aws:iam::{account_id}:user/{user}"
#: Appended to the dev role's name: a role whose name starts with the dev role's, which a prefix match would accept.
ROLE_SUFFIX = "-shadow"
#: The identities the check refuses (design Correctness Properties AC-8.6), by case.
REFUSED_ANOTHER_ROLE = "a-session-of-another-role"
REFUSED_LONGER_ROLE = "a-session-of-a-role-named-after-the-dev-role"
REFUSED_ANOTHER_ACCOUNT = "a-session-of-the-dev-role-in-another-account"
REFUSED_USER = "an-iam-user"
REFUSED_ROLE_ITSELF = "the-role-not-a-session-of-it"
REFUSED_NO_ARN = "no-arn"
REFUSED_IDENTITIES = (
    REFUSED_ANOTHER_ROLE,
    REFUSED_LONGER_ROLE,
    REFUSED_ANOTHER_ACCOUNT,
    REFUSED_USER,
    REFUSED_ROLE_ITSELF,
    REFUSED_NO_ARN,
)

# AC-8.1 to AC-8.7: the workflow (design "The workflow"), read through L's `WorkflowReader`; L's key constants reused.
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "client-contract.yml"
WORKFLOW_FILE_NAME = ".github/workflows/client-contract.yml"
WORKFLOW_DESCRIPTION = "the client-contract workflow"
#: AC-8.1: the workflow's name, which the webhook's `WORKFLOW_NAME` filter matches; design: the one job's id.
CLIENT_CONTRACT_WORKFLOW = "client-contract"
CLIENT_CONTRACT_JOB = "client-contract"
WORKFLOW_NAME_FILTER = "WORKFLOW_NAME"
NAME_KEY = "name"
RUN_NAME_KEY = "run-name"
PATHS_KEY = "paths"
SCHEDULE_KEY = "schedule"
CRON_KEY = "cron"
RUNS_ON_KEY = "runs-on"
TIMEOUT_KEY = "timeout-minutes"
PERMISSIONS_KEY = "permissions"
CONTENTS_SCOPE = "contents"
READ_ACCESS = "read"
CACHE_KEY = "cache"
CONTAINER_KEY = "container"
#: Issue #107 AC-5.8 (its design D16): the keeper's entry script and package; a pull request changing either runs the
#: suite.
KEEPER_ENTRY_PATH = "src/payload/scripts/fleet.py"
KEEPER_PACKAGE_PATHS = "src/payload/scripts/fleet_keeper/**"
#: AC-8.2, issue #107 AC-5.8: the paths a pull request must touch.
SUITE_PATHS = (
    "test/client_contract/**",
    "test/fleet_support/**",
    WORKFLOW_FILE_NAME,
    KEEPER_ENTRY_PATH,
    KEEPER_PACKAGE_PATHS,
)
#: AC-8.2: a weekly cron, its five fields single-spaced: one minute, one hour, every day of the month, every month, one
#: day of the week.
WEEKLY_CRON = re.compile(
    pattern=r"(?:[0-9]|[1-5][0-9]) (?:[0-9]|1[0-9]|2[0-3]) \* \* (?:[0-6]|sun|mon|tue|wed|thu|fri|sat)",
    flags=re.IGNORECASE,
)
#: AC-8.3: what follows `label_prefix(env="dev")` in `runs-on`, and the `if:` that skips a fork's pull request.
RUNNER_LABEL_SUFFIX = "-${{ github.run_id }}-${{ github.run_attempt }}"
FORK_SKIP = "github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name == github.repository"
#: AC-8.4: what no step may use or run, and the one place the word `secrets` may occur.
CACHE_ACTION = "actions/cache"
AWS_CREDENTIALS_ACTION = "configure-aws-credentials"
AWS_CONFIGURE = re.compile(pattern=r"\baws\s+configure\b")
SECRETS_WORD = re.compile(pattern=r"\bsecrets\b")  # pragma: allowlist secret
SECRET_PROPERTY = re.compile(pattern=r"\bsecrets\.SFF_TEST_TOKEN\b")  # pragma: allowlist secret
#: AC-8.4: what would run a step as another user than the one the credential file is written by.
USER_CHANGES = (
    ("sudo", re.compile(pattern=r"\bsudo\b")),
    ("su ", re.compile(pattern=r"\bsu\s")),
    ("runuser", re.compile(pattern=r"\brunuser\b")),
    ("setpriv", re.compile(pattern=r"\bsetpriv\b")),
)
#: AC-8.5: the documented installer (code.claude.com/docs/en/setup); ``arguments`` is what follows ``bash`` on its line.
INSTALLER = re.compile(pattern=r"\bcurl\b[^\n|]*\shttps://claude\.ai/install\.sh\s*\|\s*bash\b(?P<arguments>[^\n&;|]*)")
INSTALLER_ARGUMENTS = "arguments"
VERSION_COMMAND = "claude --version"
#: AC-8.6, AC-8.7: the probe step's and the suite step's commands.
PROBE_COMMAND = f"python {PROBE_NAME}"
SUITE_COMMAND = "python scripts/run_tests.py --workers 1 test/client_contract"

# AC-1.1, AC-1.2: the suite's own configfile and the files its `python_files` collects (design "Collection").
SUITE_PATH = "test/client_contract"
SUITE_CONFIGURATION_PATH = SUITE_DIRECTORY / "pytest.ini"
SUITE_CONFIGURATION_NAME = "test/client_contract/pytest.ini"
SUITE_CONFIGURATION_DESCRIPTION = "the client-contract suite's configfile"
PYTHON_FILES_KEY = "python_files"
SCENARIO_FILES = "contract_*.py"
#: The names pytest's default ``python_files`` collects, which no path of either tree may have.
DEFAULT_TEST_FILES = ("test_*.py", "*_test.py")
EVERY_PATH = "*"
CONFIGURATION_FLAG = "-c"
#: design Components: the four scenario modules, and every module it puts under `test/client_contract/`, which a rule
#: over the whole suite first finds there.
SCENARIO_NAMES = (
    "contract_broken_credentials.py",
    "contract_cold_resume.py",
    "contract_resume.py",
    "contract_stop_gate.py",
)
SUITE_MODULE_NAMES = (
    "conftest.py",
    "stream_reader.py",
    "session_builder.py",
    "settings_writer.py",
    "verdict_log.py",
    "payload_shapes.py",
    "capture_hook.py",
    "runner_probe.py",
    *SCENARIO_NAMES,
)
SCENARIO_DESCRIPTION = "the client-contract scenario"
SCENARIO_IMPORT = "{name} was imported"
#: The shapes helper, loaded by path after the four helpers under the name the scenarios import it by.
PAYLOAD_SHAPES = "payload_shapes"
PAYLOAD_SHAPES_PATH = SUITE_DIRECTORY / f"{PAYLOAD_SHAPES}{PYTHON_SUFFIX}"

# AC-3.2: what only the session builder may do (design "Sessions", Correctness Properties AC-3.2).
SESSION_BUILDER_PATH = SUITE_DIRECTORY / f"{SESSION_BUILDER}{PYTHON_SUFFIX}"
SESSION_BUILDER_NAME = "test/client_contract/session_builder.py"
PLANS_SYMBOL = "PLANS"
PLAN_CLASS = "SessionPlan"
CLAUDE_CONSTANT = "CLAUDE"
ARGUMENTS_FUNCTION = "arguments"
SUBPROCESS_MODULE = "subprocess"
OS_MODULE = "os"
#: The ``os`` functions that start a program: these, and every ``exec*``, ``spawn*`` and ``posix_spawn*``.
OS_STARTS = frozenset({"system", "popen", "startfile"})
OS_START_PREFIXES = ("exec", "spawn", "posix_spawn")
#: The scopes whose body does not run at module level.
NESTED_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
#: How a problem shows an argument a call does not give.
NOTHING_SHOWN = "nothing"

# AC-4.1, AC-4.2, AC-5.4: how a scenario logs and checks its verdicts (design "Verdict lines"; DL-013).
LOG_VERDICT_FUNCTION = "log_verdict"
VERDICT_CLASS = "Verdict"
EXPECTATION_FUNCTION = "expectation_problem"
RELIED_ON_NAME = "RELIED_ON"
RELIED_ON_PARAMETER = "relied_on"
VERDICT_PARAMETER = "verdict"
SIGNAL_PARAMETER = "signal"
#: What no ``Verdict(...)`` argument may name: a verdict is computed from the observation alone.
EXPECTATION_NAMES = (RELIED_ON_NAME, EXPECTATION_FUNCTION)
#: The name a scenario collects its problems in; its closing ``assert not problems`` asserts it empty.
PROBLEMS_NAME = "problems"
RESUME_SCENARIO_PATH = SUITE_DIRECTORY / "contract_resume.py"
RESUME_SCENARIO_NAME = "test/client_contract/contract_resume.py"
RESUME_TEST = "test_a_resumed_session_keeps_its_run"
SETTINGS_AGAIN_SIGNAL = "settings-again"
SESSION_ID_SIGNAL = "session-id"
SESSION_ERROR = "ContractSessionError"


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, "__file__", None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name``.

    It first asserts that the file exists, so a missing subject fails the calling test on this assertion. A
    ``sys.modules`` entry is reused only while its ``__file__`` resolves to ``path``; a new module is registered there
    before it runs, so its dataclasses resolve their module, and taken off again when it raises
    (``test/forge/conftest.py`` ``_load_ephemeral``, ``test/test_framework_install_ci_job.py`` ``_load_by_path``).
    """
    assert path.is_file(), f"{description} {path.relative_to(ROOT).as_posix()} does not exist"
    loaded = sys.modules.get(name)
    if loaded is not None and _is_loaded_from(module=loaded, path=path):
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"{description} {path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _layout() -> ModuleType:
    """L, ``test/test_forge_suite_layout.py``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=LAYOUT_PATH, name=LAYOUT_MODULE, description=LAYOUT_DESCRIPTION)


def _refuse_connection(self: socket.socket, *arguments: Any) -> None:
    pytest.fail(reason=f"a default test opened a connection to {arguments!r}; UB-3 allows none")


def _is_credential_path(*, target: Any) -> bool:
    """``target`` is a path name, not a descriptor, whose resolved path lies under a directory named exactly
    ``credentials``, wherever it is: this checkout's, the main checkout's of a linked worktree, or any other."""
    if not isinstance(target, (str, bytes, os.PathLike)):
        return False
    resolved = Path(os.fsdecode(filename=target)).resolve()
    return CREDENTIALS_SEGMENT in resolved.parent.parts


def _opened_file(*, positional: Sequence[Any], keywords: dict[str, Any]) -> Any:
    """The file an ``open`` call names: its first argument (``self`` of ``Path.open``), or its ``file`` or ``path``."""
    if positional:
        return positional[0]
    return next((keywords[name] for name in OPENED_FILE_KEYWORDS if name in keywords), None)


def _refusing_credentials(*, original: Callable[..., Any], opener: str) -> Callable[..., Any]:
    """``original``, an ``open``, that first fails the test when it is given a path under a ``credentials``
    directory."""

    def refusing(*positional: Any, **keywords: Any) -> Any:
        target = _opened_file(positional=positional, keywords=keywords)
        if _is_credential_path(target=target):
            pytest.fail(reason=f"`{opener}` was given {target!r}, under a credentials/ directory; UB-3 allows none")
        return original(*positional, **keywords)

    return refusing


def _program_names(*, value: Any) -> list[str]:
    """The case-folded file names ``value`` holds as a command: each whitespace-separated token, without quotes, of a
    command line or of each element of an argument list."""
    if isinstance(value, (str, bytes, os.PathLike)):
        return [PurePath(token.strip(QUOTES)).name.casefold() for token in os.fsdecode(filename=value).split()]
    if isinstance(value, (list, tuple)):
        return [name for part in value for name in _program_names(value=part)]
    return []


def _names_claude(*, values: Sequence[Any]) -> bool:
    """One of ``values`` names a program in ``CLAUDE_PROGRAMS``."""
    return any(name in CLAUDE_PROGRAMS for value in values for name in _program_names(value=value))


def _popen_program(*, positional: Sequence[Any], keywords: dict[str, Any]) -> list[Any]:
    """What a ``Popen(...)`` call runs: its ``args`` and its ``executable``, given by position or by name."""
    named = [keywords.get(name) for name in POPEN_PROGRAM_KEYWORDS]
    return named + [positional[index] for index in POPEN_PROGRAM_POSITIONS if len(positional) > index]


def _refusing_claude_popen(*, original: Callable[..., Any]) -> Callable[..., Any]:
    """``original``, ``Popen.__init__``, that first fails the test when the program it runs is ``claude``."""

    def guarded(self: subprocess.Popen[Any], *positional: Any, **keywords: Any) -> None:
        program = _popen_program(positional=positional, keywords=keywords)
        if _names_claude(values=program):
            pytest.fail(reason=f"a default test started `{CLAUDE_PROGRAM}`: {program!r}; UB-3 allows none")
        original(self, *positional, **keywords)

    return guarded


def _refusing_claude_start(*, original: Callable[..., Any], starter: str) -> Callable[..., Any]:
    """``original``, an ``os`` process start, that first fails the test when its command names ``claude``."""

    def guarded(*positional: Any, **keywords: Any) -> Any:
        if _names_claude(values=[*positional, *keywords.values()]):
            pytest.fail(reason=f"a default test started `{CLAUDE_PROGRAM}` through `os.{starter}`; UB-3 allows none")
        return original(*positional, **keywords)

    return guarded


def _os_process_starts() -> list[str]:
    """The names of ``OS_PROCESS_STARTS`` this platform's ``os`` has."""
    return [name for name in OS_PROCESS_STARTS if hasattr(os, name)]


@contextlib.contextmanager
def offline_guard() -> Iterator[None]:
    """UB-3: inside, ``socket.socket.connect`` and ``connect_ex`` fail the test; a ``subprocess.Popen`` or ``os``
    process start whose program or command line names ``claude`` (``CLAUDE_PROGRAMS``) fails it before the process
    exists; and ``builtins.open``, ``io.open``, ``os.open`` and ``pathlib.Path.open`` fail it, before anything is
    opened, for any path whose resolved parents include a directory named exactly ``credentials``, wherever it is (this
    checkout's, the main checkout's when this is a linked worktree, one under ``tmp_path``). A refusal is
    ``pytest.fail``, which no ``except Exception`` in a subject absorbs; every other call reaches the original, and
    every original is back on exit."""
    with pytest.MonkeyPatch.context() as patch:
        for name in CONNECTS:
            patch.setattr(target=socket.socket, name=name, value=_refuse_connection)
        for target, name in OPEN_TARGETS:
            refusing = _refusing_credentials(original=getattr(target, name), opener=f"{target.__name__}.{name}")
            patch.setattr(target=target, name=name, value=refusing)
        path_open = _refusing_credentials(original=pathlib.Path.open, opener=PATH_OPENER)
        patch.setattr(target=pathlib.Path, name=PATH_OPEN, value=path_open)
        popen = _refusing_claude_popen(original=subprocess.Popen.__init__)
        patch.setattr(target=subprocess.Popen, name=POPEN_INIT, value=popen)
        for name in _os_process_starts():
            patch.setattr(target=os, name=name, value=_refusing_claude_start(original=getattr(os, name), starter=name))
        yield


@pytest.fixture
def offline() -> Iterator[None]:
    """UB-3: the test runs inside ``offline_guard()``."""
    with offline_guard():
        yield


def _refusing_any_start(*, starter: str, during: str) -> Callable[..., None]:
    """A process start that fails the test, naming ``starter``, what was running (``during``) and the command it was
    given."""

    def refuse(*positional: Any, **keywords: Any) -> None:
        command = [value for value in positional if isinstance(value, (str, bytes, os.PathLike, list, tuple))]
        pytest.fail(reason=f"`{starter}` started a process while {during}: {command!r}")

    return refuse


@contextlib.contextmanager
def _no_process_start(*, during: str = CONFTEST_IMPORT) -> Iterator[None]:
    """AC-1.3, AC-8.6: inside, ``subprocess.Popen.__init__`` and every ``os`` process start fail the test before any
    process exists, the refusal naming what was running (``during``)."""
    with pytest.MonkeyPatch.context() as patch:
        popen = _refusing_any_start(starter=POPEN_STARTER, during=during)
        patch.setattr(target=subprocess.Popen, name=POPEN_INIT, value=popen)
        for name in _os_process_starts():
            patch.setattr(target=os, name=name, value=_refusing_any_start(starter=f"os.{name}", during=during))
        yield


@dataclass(frozen=True)
class GuardedLoad:
    """The conftest as loaded under the AC-1.3 guard, and the module it registered under ``fleet_installed_clone``."""

    conftest: ModuleType
    installed_clone: Optional[ModuleType]


def _is_reloaded(*, key: str) -> bool:
    """``key`` is a ``sys.modules`` entry a guarded conftest load makes afresh."""
    return key in RELOADED_MODULES or key == INSTALLER_PACKAGE or key.startswith(INSTALLER_PACKAGE + MODULE_SEPARATOR)


def _reloaded_keys() -> list[str]:
    return [key for key in sys.modules if _is_reloaded(key=key)]


def _load_conftest_offline(*, patch: pytest.MonkeyPatch) -> GuardedLoad:
    """AC-1.3: the conftest, loaded by path inside ``offline_guard()`` and ``_no_process_start()``.

    Through ``patch`` (undone after the test), the conftest's key, ``fleet_installed_clone``, ``forge_ephemeral`` and
    every ``framework_installer`` entry are first taken off ``sys.modules``, so the whole chain the conftest imports
    runs under the guard, and ``sys.path`` is a copy, so the root the conftest puts first is gone after the test. The
    entries the load made are taken off again before this returns.
    """
    for key in _reloaded_keys():
        patch.delitem(dic=sys.modules, name=key)
    patch.setattr(target=sys, name=SYS_PATH, value=list(sys.path))
    try:
        with offline_guard(), _no_process_start():
            conftest = _load_by_path(path=CONFTEST_PATH, name=CONFTEST_MODULE, description=CONFTEST_DESCRIPTION)
        return GuardedLoad(conftest=conftest, installed_clone=sys.modules.get(INSTALLED_CLONE_MODULE))
    finally:
        for key in _reloaded_keys():
            sys.modules.pop(key, None)


def _relative(*, path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _parsed(*, path: Path) -> ast.Module:
    return ast.parse(source=path.read_text(encoding=SOURCE_ENCODING), filename=str(path))


def _contract_modules() -> list[Path]:
    """Every ``.py`` file under ``test/client_contract/`` and ``test/fleet_support/``."""
    return sorted(path for tree in CONTRACT_TREES if tree.is_dir() for path in tree.rglob(PYTHON_FILES))


def _is_function_fixture(*, decorator: ast.expr, bindings: Any, layout: ModuleType) -> bool:
    """``decorator`` is ``pytest.fixture``, or ``fixture`` imported from pytest, bare or called with no ``scope`` (and
    no ``**`` that could carry one)."""
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(target, ast.Attribute):
        is_rooted = layout.is_rooted_in(node=target.value, roots=bindings.modules)
        names_fixture = target.attr == layout.FIXTURE_FUNCTION and is_rooted
    else:
        names_fixture = isinstance(target, ast.Name) and bindings.imported.get(target.id) == layout.FIXTURE_FUNCTION
    keywords = decorator.keywords if isinstance(decorator, ast.Call) else []
    scoped = any(keyword.arg in (layout.SCOPE_KEYWORD, None) for keyword in keywords)
    return bool(names_fixture) and not scoped


def _clone_bindings(*, loaded: GuardedLoad) -> frozenset[str]:
    """The conftest's module-level names bound to the module it loaded under ``fleet_installed_clone``."""
    clone = loaded.installed_clone
    if clone is None:
        return frozenset()
    return frozenset(name for name, value in vars(loaded.conftest).items() if value is clone)


def _calls_installed_clone(*, expression: ast.expr, bindings: frozenset[str]) -> bool:
    """``expression`` is ``<name>.installed_clone(...)``, ``<name>`` one of ``bindings``."""
    function = expression.func if isinstance(expression, ast.Call) else None
    return (
        isinstance(function, ast.Attribute)
        and function.attr == CONTEXT_FUNCTION
        and isinstance(function.value, ast.Name)
        and function.value.id in bindings
    )


def _with_item_problems(*, block: Any, bindings: frozenset[str]) -> list[str]:
    """The one ``with`` block's one item calls ``installed_clone`` on the module loaded under
    ``fleet_installed_clone``."""
    items = [item.context_expr for item in block.items]
    if len(items) == 1 and _calls_installed_clone(expression=items[0], bindings=bindings):
        return []
    entered = [ast.unparse(ast_obj=item) for item in items]
    return [
        f"its `with` block enters {entered}, not one call of `{CONTEXT_FUNCTION}` on the module loaded under "
        f"`{INSTALLED_CLONE_MODULE}` (bound to {sorted(bindings)})"
    ]


def _refusal_problems(*, function: Any, nodes: Sequence[ast.AST], block: Any, layout: ModuleType) -> list[str]:
    """The fixture calls ``refuse_distributed_run`` once, as a statement of its own body, before its ``with`` block."""
    refusal = layout.the_refusal(function=function, nodes=nodes)
    if refusal is None:
        return [f"it does not call `{layout.DISTRIBUTED_RUN_REFUSAL}` exactly once, as a statement of its own body"]
    if block is None:
        return []
    refused_at = layout.holding_statement(function=function, node=refusal)
    if refused_at >= layout.holding_statement(function=function, node=block):
        return [f"it calls `{layout.DISTRIBUTED_RUN_REFUSAL}` after, not before, its `with` block"]
    return []


def _yield_problems(*, nodes: Sequence[ast.AST], block: Any) -> list[str]:
    """The fixture's body holds one ``yield``, and it lies inside its ``with`` block."""
    yields = [node for node in nodes if isinstance(node, (ast.Yield, ast.YieldFrom))]
    if len(yields) != 1 or not isinstance(yields[0], ast.Yield):
        return [f"its body holds {len(yields)} `yield` or `yield from` expressions, not one `yield`"]
    inside = block is not None and any(
        node is yields[0] for statement in block.body for node in ast.walk(node=statement)
    )
    return [] if inside else ["its `yield` is not inside its `with` block"]


def _fixture_problems(*, function: Any, tree: ast.Module, bindings: frozenset[str], layout: ModuleType) -> list[str]:
    """AC-2.1: the conftest's ``installed_clone`` fixture, against design Correctness Properties AC-2.1."""
    problems = []
    names = layout.pytest_bindings(tree=tree)
    decorators = function.decorator_list
    if not any(_is_function_fixture(decorator=item, bindings=names, layout=layout) for item in decorators):
        problems.append("it is not decorated `pytest.fixture` with no `scope`")
    nodes = layout.body_nodes(function=function)
    blocks = [node for node in nodes if isinstance(node, layout.WITH_NODES)]
    block = blocks[0] if len(blocks) == 1 else None
    if block is None:
        problems.append(f"its body holds {len(blocks)} `with` blocks, not one")
    else:
        problems += _with_item_problems(block=block, bindings=bindings)
    problems += _refusal_problems(function=function, nodes=nodes, block=block, layout=layout)
    return problems + _yield_problems(nodes=nodes, block=block)


def _shipped_modules() -> list[Path]:
    """Every ``.py`` file under ``src/hooks/`` and ``src/payload/``."""
    return sorted(path for tree in SHIPPED_TREES for path in tree.rglob(PYTHON_FILES))


def _absolute_imports(*, node: ast.AST, layout: ModuleType) -> list[str]:
    """The modules an absolute import statement, or ``__import__`` or ``import_module`` of a constant, loads."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom) and node.level == 0:
        return list(layout.imported_modules(node=node))
    return list(layout.dynamic_imports(node=node))


def _names_test_support(*, module: str) -> bool:
    return any(part in TEST_SUPPORT_NAMES for part in module.split(sep=MODULE_SEPARATOR))


def _test_tree_imports(*, tree: ast.Module, layout: ModuleType) -> list[tuple[int, str]]:
    """Each import of a module of the ``test`` package, and each import, relative ones included, of a module one of
    whose dotted parts is in ``TEST_SUPPORT_NAMES``: its line and the module."""
    found: set[tuple[int, str]] = set()
    for node in ast.walk(node=tree):
        if not isinstance(node, IMPORTING_NODES):
            continue
        line = layout.line_of(node=node)
        absolute = _absolute_imports(node=node, layout=layout)
        found.update((line, module) for module in absolute if module.split(sep=MODULE_SEPARATOR)[0] == TEST_PACKAGE)
        loaded = [*layout.imported_modules(node=node), *layout.dynamic_imports(node=node)]
        found.update((line, module) for module in loaded if _names_test_support(module=module))
    return sorted(found)


def _tree_problems(*, tree: ast.Module, name: str, layout: ModuleType) -> list[str]:
    """UB-1 for one parsed module, ``name`` its path: each line ``<name>:<line>: <what it reaches>``."""
    problems = [f"{name}:{line}: imports `{module}`" for line, module in _test_tree_imports(tree=tree, layout=layout)]
    for line, text in layout.string_constants(tree=tree):
        named = [support for support in TEST_SUPPORT_NAMES if support in text]
        problems += [f"{name}:{line}: names {named} in a string"] if named else []
    return problems


def _test_tree_problems(*, path: Path, layout: ModuleType) -> list[str]:
    """UB-1 for one shipped module."""
    return _tree_problems(tree=_parsed(path=path), name=_relative(path=path), layout=layout)


def _connect_to_loopback() -> None:
    with socket.socket() as probe:
        probe.connect(LOOPBACK)


def _unrefused(*, probes: dict[str, Callable[[], Any]]) -> list[str]:
    """The labels of ``probes`` that ran without the guard's refusal, each with what happened instead."""
    unrefused = []
    for label, probe in probes.items():
        try:
            probe()
        except pytest.fail.Exception:
            continue
        except OSError as error:
            unrefused.append(f"{label}: {type(error).__name__}")
            continue
        unrefused.append(f"{label}: ran")
    return unrefused


def _guarded_callables() -> list[Any]:
    """The callables ``offline_guard()`` replaces, as they are now."""
    replaced = [getattr(socket.socket, name) for name in CONNECTS]
    replaced += [getattr(target, name) for target, name in OPEN_TARGETS]
    replaced += [pathlib.Path.open, subprocess.Popen.__init__]
    return replaced + [getattr(os, name) for name in _os_process_starts()]


def _open_probes(*, path: Path) -> dict[str, Callable[[], Any]]:
    """An open of ``path`` through each of the four open targets, labelled with the target and the path."""
    return {
        f"builtins.open of {path}": lambda: open(file=path, encoding=SOURCE_ENCODING),
        f"io.open of {path}": lambda: io.open(file=path, encoding=SOURCE_ENCODING),
        f"os.open of {path}": lambda: os.open(path=path, flags=os.O_RDONLY),
        f"{PATH_OPENER} of {path}": lambda: path.open(encoding=SOURCE_ENCODING),
    }


def test_the_offline_guard_refuses_a_connection_claude_and_a_credential_read(tmp_path: Path) -> None:
    """UB-3: inside ``offline_guard()`` a connection, a start of a program named ``claude``, and each of the four opens
    of a path under this checkout's, its parent directory's and ``tmp_path``'s ``credentials/`` fail with the guard's
    refusal, while ``<tmp_path>/credentialsfile.txt`` and another program still work; on exit every replaced callable
    is the original again. No probed path under a ``credentials/`` directory exists, so an unguarded open reads
    nothing."""
    probes = [directory / CREDENTIALS_SEGMENT / GUARD_PROBE_NAME for directory in (ROOT, ROOT.parent, tmp_path)]
    existing = [str(probe) for probe in probes if probe.exists()]
    assert not existing, f"the guard's probes must name no file, but these exist: {existing}"
    program = tmp_path / CLAUDE_PROGRAM
    note = tmp_path / GUARD_NOTE_NAME
    originals = _guarded_callables()
    with offline_guard():
        refused: dict[str, Callable[[], Any]] = {
            "socket.socket.connect": _connect_to_loopback,
            f"subprocess.Popen of {program.name}": lambda: subprocess.Popen(args=[str(program)]),
        }
        for probe in probes:
            refused.update(_open_probes(path=probe))
        unrefused = _unrefused(probes=refused)
        note.write_text(data=GUARD_NOTE, encoding=SOURCE_ENCODING)
        read_back = note.read_text(encoding=SOURCE_ENCODING)
        completed = subprocess.run(args=[sys.executable, "-c", ""], check=False)
    assert not unrefused, f"offline_guard() let these through: {unrefused}"
    assert read_back == GUARD_NOTE, f"offline_guard() changed a read of {note}: {read_back!r}"
    assert completed.returncode == 0, f"offline_guard() broke a process that is not claude: {completed}"
    restored = [before is after for before, after in zip(originals, _guarded_callables())]
    assert all(restored), f"offline_guard() left replaced callables behind: {restored}"


def test_the_conftest_imports_with_no_network_credential_or_process(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.3, UB-3: the conftest, with what it loads first taken off ``sys.modules``, loads by path with no connection,
    no credential open and no process start, and loads ``installed_clone.py`` under ``fleet_installed_clone``."""
    loaded = _load_conftest_offline(patch=monkeypatch)
    clone = loaded.installed_clone
    assert clone is not None and _is_loaded_from(module=clone, path=INSTALLED_CLONE_PATH), (
        f"{CONFTEST_NAME} did not load {INSTALLED_CLONE_NAME} under `{INSTALLED_CLONE_MODULE}` as it was imported: "
        f"{clone!r}"
    )


def test_nothing_keeps_a_contract_test_from_running(offline: None) -> None:
    """AC-1.3: no module of ``test/client_contract/`` or ``test/fleet_support/`` skips, xfails or ends a test or the
    run, defines a pytest hook, or names ``collect_ignore``; the scanned modules include both trees' first files."""
    modules = _contract_modules()
    missing = [_relative(path=path) for path in (CONFTEST_PATH, INSTALLED_CLONE_PATH) if path not in modules]
    assert not missing, f"the scanned trees lack {missing}; they hold {[_relative(path=path) for path in modules]}"
    layout = _layout()
    problems = []
    for path in modules:
        tree = _parsed(path=path)
        name = _relative(path=path)
        outcomes = layout.skipping_outcomes(tree=tree)
        problems += [f"{name}:{line}: skips, xfails or ends a test or the run" for line in outcomes]
        hooks = layout.collection_hooks(tree=tree)
        problems += [f"{name}:{line}: defines a pytest hook or names `collect_ignore`" for line in hooks]
    assert not problems, "something keeps a client-contract test from running:\n" + "\n".join(problems)


def test_the_conftest_fixture_gives_each_scenario_its_own_clone(monkeypatch: pytest.MonkeyPatch, offline: None) -> None:
    """AC-2.1: the conftest's ``installed_clone`` is a ``pytest.fixture`` with no ``scope``; it calls
    ``refuse_distributed_run`` before its one ``with`` block, whose item calls ``installed_clone`` on the module the
    conftest loaded under ``fleet_installed_clone``, whatever name binds it, and it yields once inside that block."""
    loaded = _load_conftest_offline(patch=monkeypatch)
    bindings = _clone_bindings(loaded=loaded)
    assert bindings, f"no module-level name of {CONFTEST_NAME} is bound to its `{INSTALLED_CLONE_MODULE}` module"
    layout = _layout()
    tree = _parsed(path=CONFTEST_PATH)
    fixtures = [node for node in tree.body if isinstance(node, layout.FUNCTION_NODES) and node.name == FIXTURE_NAME]
    assert len(fixtures) == 1, f"{CONFTEST_NAME} defines `{FIXTURE_NAME}` at module level {len(fixtures)} times"
    problems = _fixture_problems(function=fixtures[0], tree=tree, bindings=bindings, layout=layout)
    assert not problems, f"{CONFTEST_NAME} `{FIXTURE_NAME}`:\n" + "\n".join(problems)


def test_the_installed_clone_enters_provision_once(offline: None) -> None:
    """AC-2.1: ``installed_clone.py`` calls ``provision`` exactly once, as the item of a ``with`` statement."""
    assert INSTALLED_CLONE_PATH.is_file(), f"{INSTALLED_CLONE_DESCRIPTION} {INSTALLED_CLONE_NAME} does not exist"
    layout = _layout()
    nodes = list(ast.walk(node=_parsed(path=INSTALLED_CLONE_PATH)))
    provisions = layout.calls_named(nodes=nodes, name=layout.PROVISION)
    assert layout.the_provision_block(nodes=nodes) is not None, (
        f"{INSTALLED_CLONE_NAME} calls `{layout.PROVISION}` {len(provisions)} times, not once as the item of a `with`"
    )


def test_shipped_code_imports_nothing_from_the_test_tree(offline: None) -> None:
    """UB-1: no module of ``src/hooks/`` or ``src/payload/`` imports a module of the ``test`` package, or imports, or
    names in a string other than a docstring, ``fleet_support``, ``client_contract`` or ``forge_ephemeral``. The scan
    first finds each kind of reach in a synthetic module."""
    layout = _layout()
    sample = _tree_problems(tree=ast.parse(source=UB1_SAMPLE), name=UB1_SAMPLE_NAME, layout=layout)
    lines = sorted(int(problem.split(sep=PROBLEM_SEPARATOR)[PROBLEM_LINE_FIELD]) for problem in sample)
    assert lines == UB1_SAMPLE_LINES, f"the UB-1 scan finds {sample} in its sample, not lines {UB1_SAMPLE_LINES}"
    modules = _shipped_modules()
    assert modules, "src/hooks/ and src/payload/ hold no .py file to scan"
    problems = [problem for path in modules for problem in _test_tree_problems(path=path, layout=layout)]
    assert not problems, "shipped code reaches the test tree (UB-1):\n" + "\n".join(problems)


def _helper(*, name: str, patch: pytest.MonkeyPatch) -> ModuleType:
    """The helper ``name`` of ``HELPERS``, loaded by path (``_load_by_path``) under its module name after each helper
    before it in ``HELPERS``, so a by-name import of an earlier helper resolves from ``sys.modules`` (design
    "Collection"). Through ``patch`` (undone after the test) the repository root is first on ``sys.path``, so
    ``settings_writer.py`` imports ``cdk.accounts`` by absolute name. A missing helper fails the test on
    ``_load_by_path``'s assertion."""
    patch.syspath_prepend(path=str(ROOT))
    names = HELPERS[: HELPERS.index(name) + 1]
    loaded = [
        _load_by_path(path=SUITE_DIRECTORY / f"{helper}{PYTHON_SUFFIX}", name=helper, description=HELPER_DESCRIPTION)
        for helper in names
    ]
    return loaded[-1]


def _plan(*, builder: ModuleType, resume: bool, include_hook_events: bool) -> Any:
    """A synthetic ``SessionPlan`` of ``builder``, every field named."""
    return builder.SessionPlan(
        name=PLAN_NAME,
        prompt=PLAN_PROMPT,
        max_turns=PLAN_MAX_TURNS,
        resume=resume,
        include_hook_events=include_hook_events,
    )


def _flag_value_problems(*, argv: list[str], flag: str, value: str) -> list[str]:
    """``flag`` occurs once in ``argv`` and the next element is ``value``."""
    count = argv.count(flag)
    if count != 1:
        return [f"`{flag}` occurs {count} times, not once"]
    position = argv.index(flag)
    following = argv[position + 1] if position + 1 < len(argv) else None
    return [] if following == value else [f"`{flag}` is followed by {following!r}, not {value!r}"]


def _argument_problems(*, argv: Any, plan: Any, session_id: str, settings_file: Path) -> list[str]:
    """AC-3.1 for one argument list (design Correctness Properties AC-3.1, "Sessions"): a list of strings that starts
    ``[claude, -p]``; ``-p`` followed by the plan's prompt, and ``--output-format stream-json``, ``--settings
    <settings_file>`` and ``--max-turns <max_turns>``, each once; ``--verbose`` once; ``--resume <session_id>`` when the
    plan resumes, otherwise ``--session-id <session_id>``, and never the other; ``--include-hook-events`` once exactly
    when the plan asks for hook events; none of ``FORBIDDEN_FLAGS``, and no flag outside ``LEG_FLAGS``."""
    if not isinstance(argv, list) or not all(isinstance(part, str) for part in argv):
        return [f"`arguments` returned {argv!r}, not a list of strings"]
    problems = []
    start = [CLAUDE_PROGRAM, PRINT_FLAG]
    if argv[: len(start)] != start:
        problems.append(f"it starts {argv[: len(start)]!r}, not {start!r}")
    session_flag, other_flag = (RESUME_FLAG, SESSION_ID_FLAG) if plan.resume else (SESSION_ID_FLAG, RESUME_FLAG)
    pairs = (
        (PRINT_FLAG, plan.prompt),
        (OUTPUT_FORMAT_FLAG, STREAM_JSON),
        (SETTINGS_FLAG, str(settings_file)),
        (MAX_TURNS_FLAG, str(plan.max_turns)),
        (session_flag, session_id),
    )
    for flag, value in pairs:
        problems += _flag_value_problems(argv=argv, flag=flag, value=value)
    counts = {VERBOSE_FLAG: 1, other_flag: 0, HOOK_EVENTS_FLAG: 1 if plan.include_hook_events else 0}
    for flag, expected in counts.items():
        found = argv.count(flag)
        problems += [f"`{flag}` occurs {found} times, not {expected}"] if found != expected else []
    forbidden = [flag for flag in FORBIDDEN_FLAGS if flag in argv]
    problems += [f"it passes {forbidden}, which no leg passes"] if forbidden else []
    flags = [part for part in argv if part.startswith(FLAG_MARK)]
    unknown = [flag for flag in flags if flag not in LEG_FLAGS and flag not in FORBIDDEN_FLAGS]
    return problems + ([f"it passes {unknown}, flags outside a leg's {sorted(LEG_FLAGS)}"] if unknown else [])


@pytest.mark.parametrize(
    argnames=("resume", "include_hook_events"),
    argvalues=[(False, False), (False, True), (True, False), (True, True)],
    ids=["session-id", "session-id-with-hook-events", "resume", "resume-with-hook-events"],
)
def test_the_argument_list_starts_every_session_as_a_keeper_leg(
    resume: bool, include_hook_events: bool, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-3.1: ``arguments`` of a ``SessionPlan`` with this ``resume`` and ``include_hook_events`` starts
    ``[claude, -p]``, holds the leg's flag pairs, ``--resume S`` when the plan resumes and ``--session-id S`` otherwise
    (``S`` the given id), ``--include-hook-events`` only when the plan asks for hook events, and none of ``--bare``,
    ``--permission-mode`` or ``--dangerously-skip-permissions`` (``_argument_problems``)."""
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    plan = _plan(builder=builder, resume=resume, include_hook_events=include_hook_events)
    argv = builder.arguments(plan=plan, session_id=SESSION_ID, settings_file=SETTINGS_FILE)
    problems = _argument_problems(argv=argv, plan=plan, session_id=SESSION_ID, settings_file=SETTINGS_FILE)
    assert not problems, f"`arguments` returned {argv!r}:\n" + "\n".join(problems)


def _dev_field(*, key: str) -> str:
    """``accounts.dev.<key>`` of ``config/aws_accounts.json``, read here with ``json``, never through ``cdk``."""
    document = json.loads(s=ACCOUNTS_PATH.read_text(encoding=SOURCE_ENCODING))
    accounts = document.get(ACCOUNTS_KEY) if isinstance(document, dict) else None
    entry = accounts.get(DEV_ENTRY) if isinstance(accounts, dict) else None
    value = entry.get(key) if isinstance(entry, dict) else None
    assert isinstance(value, str) and value, (
        f"{ACCOUNTS_NAME} holds no `{ACCOUNTS_KEY}.{DEV_ENTRY}.{key}` string: {document!r}"
    )
    return value


def _dev_region() -> str:
    """``accounts.dev.region`` of ``config/aws_accounts.json``, read here with ``json``, never through ``cdk``."""
    return _dev_field(key=REGION_KEY)


@pytest.mark.parametrize(
    argnames="env_extra", argvalues=[None, {MARKER_NAME: MARKER_VALUE}], ids=["no-extra", "one-extra-pair"]
)
def test_the_settings_env_holds_the_bedrock_pairs_and_the_dev_region(
    env_extra: Optional[dict[str, str]], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-3.3: the ``env`` that ``write_settings`` writes holds exactly ``CLAUDE_CODE_USE_BEDROCK=1``, ``AWS_REGION``
    equal to ``config/aws_accounts.json`` ``accounts.dev.region`` (read here), ``DISABLE_AUTOUPDATER=1``,
    ``DISABLE_UPDATES=1`` and the two pinned model names, plus the ``env_extra`` pairs when they are given."""
    writer = _helper(name=SETTINGS_WRITER, patch=monkeypatch)
    expected = {**BEDROCK_PAIRS, REGION_NAME: _dev_region(), **(env_extra or {})}
    settings = tmp_path / SETTINGS_NAME
    writer.write_settings(path=settings, env_extra=env_extra)
    assert settings.is_file(), f"`write_settings` wrote no file at {settings}"
    document = json.loads(s=settings.read_text(encoding=SOURCE_ENCODING))
    env = document.get(ENV_KEY) if isinstance(document, dict) else None
    assert env == expected, f"the settings file's `{ENV_KEY}` is {env!r}, not {expected!r}"


def _expected_recipe(*, environ: Mapping[str, str]) -> dict[str, str]:
    """The AC-7.4 recipe for ``environ`` but for the two file variables (design "Scenario:
    `contract_broken_credentials.py`"): each ``AWS_CONTAINER_`` name of ``environ`` and the four documented container
    names empty, ``AWS_EC2_METADATA_DISABLED=true``, the static credential and profile names empty and
    ``CLAUDE_CODE_MAX_RETRIES=1``; no other name of ``environ``."""
    container = {*(name for name in environ if name.startswith(CONTAINER_PREFIX)), *DOCUMENTED_CONTAINER_NAMES}
    expected = {name: EMPTY for name in sorted(container)}
    expected.update({name: EMPTY for name in STATIC_SOURCE_NAMES})
    expected[METADATA_DISABLED_NAME] = METADATA_DISABLED
    expected[MAX_RETRIES_NAME] = MAX_RETRIES
    return expected


def _empty_file_problems(*, name: str, value: Any, directory: Path) -> list[str]:
    """``value``, the recipe's ``name``, is the path of an empty file directly in ``directory``."""
    if not isinstance(value, str) or not value:
        return [f"`{name}` is {value!r}, not a path"]
    path = Path(value)
    if path.parent.resolve() != directory.resolve():
        return [f"`{name}` names {value}, which is not a file in {directory}"]
    if not path.is_file():
        return [f"`{name}` names {value}, which is not a file"]
    size = path.stat().st_size
    return [] if size == 0 else [f"`{name}` names {value}, which holds {size} bytes, not none"]


def test_the_broken_credentials_recipe_empties_every_aws_credential_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-7.4 (the recipe): ``broken_credentials_env`` of a synthetic environment and ``tmp_path`` holds every
    ``AWS_CONTAINER_`` name of the environment and the four documented ones, empty; ``AWS_EC2_METADATA_DISABLED`` is
    ``true``; ``AWS_CONFIG_FILE`` and ``AWS_SHARED_CREDENTIALS_FILE`` name two empty files it created in ``tmp_path``;
    the rest is design "Scenario: `contract_broken_credentials.py`"'s list, and the environment it was given is
    unchanged."""
    writer = _helper(name=SETTINGS_WRITER, patch=monkeypatch)
    environ = dict(SYNTHETIC_ENVIRON)
    recipe = writer.broken_credentials_env(environ=environ, scenario_dir=tmp_path)
    assert environ == SYNTHETIC_ENVIRON, f"`broken_credentials_env` changed the environment it was given: {environ!r}"
    assert isinstance(recipe, Mapping), f"`broken_credentials_env` returned {recipe!r}, not a mapping"
    values = {name: value for name, value in recipe.items() if name not in AWS_FILE_NAMES}
    expected = _expected_recipe(environ=SYNTHETIC_ENVIRON)
    assert values == expected, f"the recipe holds {values!r} beside the two files, not {expected!r}"
    files = [recipe.get(name) for name in AWS_FILE_NAMES]
    problems = [
        problem
        for name, value in zip(AWS_FILE_NAMES, files)
        for problem in _empty_file_problems(name=name, value=value, directory=tmp_path)
    ]
    assert not problems, "the recipe's AWS files:\n" + "\n".join(problems)
    assert len(set(files)) == len(AWS_FILE_NAMES), f"{AWS_FILE_NAMES} name one file, not two: {files!r}"


def _init_event() -> dict[str, Any]:
    """A synthetic ``system/init`` event."""
    return {
        TYPE_KEY: SYSTEM_TYPE,
        SUBTYPE_KEY: INIT_SUBTYPE,
        SESSION_ID_KEY: SESSION_ID,
        VERSION_KEY: CLIENT_VERSION,
        MODEL_KEY: MODEL,
    }


def _assistant_event() -> dict[str, Any]:
    """A synthetic ``assistant`` event."""
    return {TYPE_KEY: ASSISTANT_TYPE, MESSAGE_KEY: {MESSAGE_ID_KEY: MESSAGE_ID}, SESSION_ID_KEY: SESSION_ID}


def _result(*, is_error: bool, subtype: str) -> dict[str, Any]:
    """A synthetic ``result`` event of this ``is_error`` and ``subtype``."""
    return {
        TYPE_KEY: RESULT_TYPE,
        SUBTYPE_KEY: subtype,
        IS_ERROR_KEY: is_error,
        TERMINAL_REASON_KEY: TERMINAL_REASON,
        SESSION_ID_KEY: SESSION_ID,
    }


def _run(*, builder: ModuleType, events: Sequence[dict[str, Any]], exit_code: int) -> Any:
    """A synthetic ``SessionRun`` of ``builder``: a fresh copy of ``events``, ``exit_code`` and ``STDERR_TEXT``."""
    plan = _plan(builder=builder, resume=False, include_hook_events=False)
    copied = [dict(event) for event in events]
    return builder.SessionRun(plan=plan, events=copied, exit_code=exit_code, stderr_text=STDERR_TEXT)


#: Runs ``require`` refuses with ``ACCEPT_SUCCESS``, each with the texts its refusal names beside the plan's name.
REFUSED_RUNS = [
    pytest.param(
        [_init_event(), _result(is_error=True, subtype=SUCCESS)],
        0,
        (SUCCESS, STDERR_TEXT),
        id="is-error-with-exit-0",
    ),
    pytest.param([_init_event(), _assistant_event()], 0, (), id="no-result-event-with-exit-0"),
    pytest.param(
        [_init_event(), _result(is_error=False, subtype=SUCCESS), _result(is_error=True, subtype=DURING_EXECUTION)],
        0,
        (DURING_EXECUTION, STDERR_TEXT),
        id="the-last-of-two-results-is-an-error",
    ),
]
#: Runs ``require`` accepts with the given pairs, whatever their exit code.
ACCEPTED_RUNS = [
    pytest.param(
        [_init_event(), _result(is_error=False, subtype=SUCCESS)],
        ERROR_EXIT,
        ACCEPT_SUCCESS,
        id="success-with-a-non-zero-exit",
    ),
    pytest.param(
        [_init_event(), _result(is_error=True, subtype=DURING_EXECUTION), _result(is_error=False, subtype=SUCCESS)],
        ERROR_EXIT,
        ACCEPT_SUCCESS,
        id="the-last-of-two-results-succeeds",
    ),
    pytest.param(
        [_init_event(), _result(is_error=True, subtype=MAX_TURNS_SUBTYPE)],
        ERROR_EXIT,
        ACCEPT_SUCCESS_OR_MAX_TURNS,
        id="an-accepted-error-pair",
    ),
]


@pytest.mark.parametrize(argnames=("events", "exit_code", "named"), argvalues=REFUSED_RUNS)
def test_require_refuses_a_session_whose_last_result_it_does_not_accept(
    events: list[dict[str, Any]],
    exit_code: int,
    named: Sequence[str],
    monkeypatch: pytest.MonkeyPatch,
    offline: None,
) -> None:
    """AC-3.4: ``require`` accepting only ``(False, "success")`` raises ``ContractSessionError`` naming the plan for a
    run whose last ``result`` event has ``is_error`` true, or that has no ``result`` event, though it exited 0; a
    refusal of a result also names its ``subtype`` and the stderr text."""
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    run = _run(builder=builder, events=events, exit_code=exit_code)
    with pytest.raises(expected_exception=builder.ContractSessionError) as refused:
        builder.require(run=run, accept=ACCEPT_SUCCESS)
    message = str(refused.value)
    missing = [text for text in (PLAN_NAME, *named) if text not in message]
    assert not missing, f"`require`'s refusal does not name {missing}: {message!r}"


@pytest.mark.parametrize(argnames=("events", "exit_code", "accept"), argvalues=ACCEPTED_RUNS)
def test_require_accepts_a_session_by_its_last_result_whatever_its_exit_code(
    events: list[dict[str, Any]],
    exit_code: int,
    accept: Sequence[tuple[bool, str]],
    monkeypatch: pytest.MonkeyPatch,
    offline: None,
) -> None:
    """AC-3.4: ``require`` raises nothing for a run whose last ``result`` event matches an accepted (``is_error``,
    ``subtype``) pair, though the run exited non-zero and an earlier ``result`` did not match."""
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    run = _run(builder=builder, events=events, exit_code=exit_code)
    try:
        builder.require(run=run, accept=accept)
    except builder.ContractSessionError as error:
        pytest.fail(reason=f"`require` refused a run whose last result it accepts ({accept!r}): {error}")


def _verdict(*, verdicts: ModuleType, pair: tuple[str, str], proven: bool, observed: Mapping[str, Any]) -> Any:
    """A ``Verdict`` of ``verdicts`` for the (assumption, signal) ``pair``, every field named."""
    assumption, signal = pair
    return verdicts.Verdict(assumption=assumption, signal=signal, proven=proven, observed=dict(observed))


@pytest.mark.parametrize(
    argnames=("proven", "word"), argvalues=[(True, PROVEN), (False, REFUTED)], ids=[PROVEN, REFUTED]
)
def test_a_verdict_is_logged_as_one_prefixed_json_info_record(
    proven: bool, word: str, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-4.1: ``log_verdict`` emits one INFO record, ``CONTRACT-VERDICT `` followed by one line of sorted-key JSON
    holding exactly ``assumption``, ``signal``, ``verdict`` (``proven`` or ``refuted``), ``observed`` and
    ``claude_code_version``, the version taken from the given ``init``."""
    verdicts = _helper(name=VERDICT_LOG, patch=monkeypatch)
    pair = (LOGGED_ASSUMPTION, LOGGED_SIGNAL)
    verdict = _verdict(verdicts=verdicts, pair=pair, proven=proven, observed=LOGGED_OBSERVED)
    caplog.set_level(level=logging.INFO)
    caplog.clear()
    verdicts.log_verdict(verdict=verdict, init=_init_event())
    records = list(caplog.records)
    assert len(records) == 1, f"`log_verdict` emitted {len(records)} records, not one: {records!r}"
    record = records[0]
    message = record.getMessage()
    assert record.levelno == logging.INFO, f"`log_verdict` logged at {record.levelname}, not INFO: {message!r}"
    assert message.startswith(VERDICT_PREFIX), f"the verdict line does not start {VERDICT_PREFIX!r}: {message!r}"
    assert LINE_BREAK not in message, f"the verdict line spans more than one line: {message!r}"
    payload = json.loads(s=message[len(VERDICT_PREFIX) :])
    expected = {
        ASSUMPTION_KEY: LOGGED_ASSUMPTION,
        SIGNAL_KEY: LOGGED_SIGNAL,
        VERDICT_KEY: word,
        OBSERVED_KEY: LOGGED_OBSERVED,
        VERSION_KEY: CLIENT_VERSION,
    }
    assert payload == expected, f"the verdict line holds {payload!r}, not {expected!r}"
    assert list(payload) == sorted(payload), f"the verdict line's keys are not sorted: {list(payload)}"


def test_a_verdict_that_matches_what_the_plan_relies_on_gives_no_problem(
    monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-4.2: with ``relied_on`` = {p1: ``proven``, p2: ``refuted``}, a ``proven`` verdict for p1 and a ``refuted``
    one for p2 each give no problem."""
    verdicts = _helper(name=VERDICT_LOG, patch=monkeypatch)
    agreeing = {RELIED_ON_FIRST: True, RELIED_ON_SECOND: False}
    given: dict[tuple[str, str], Any] = {}
    for pair, proven in agreeing.items():
        verdict = _verdict(verdicts=verdicts, pair=pair, proven=proven, observed=JUDGED_OBSERVED)
        problem = verdicts.expectation_problem(verdict=verdict, relied_on=RELIED_ON_SAMPLE)
        if problem:
            given[pair] = problem
    assert not given, f"`expectation_problem` gave problems for verdicts that match {RELIED_ON_SAMPLE!r}: {given!r}"


@pytest.mark.parametrize(
    argnames=("pair", "proven"),
    argvalues=[(RELIED_ON_FIRST, False), (RELIED_ON_SECOND, True)],
    ids=["refuted-where-proven-is-relied-on", "proven-where-refuted-is-relied-on"],
)
def test_a_verdict_that_differs_from_what_the_plan_relies_on_gives_one_problem_naming_its_pair(
    pair: tuple[str, str], proven: bool, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-4.2: with ``relied_on`` = {p1: ``proven``, p2: ``refuted``}, a ``refuted`` verdict for p1 and a ``proven``
    one for p2 each give one problem, a string naming the verdict's assumption and signal."""
    verdicts = _helper(name=VERDICT_LOG, patch=monkeypatch)
    verdict = _verdict(verdicts=verdicts, pair=pair, proven=proven, observed=JUDGED_OBSERVED)
    problem = verdicts.expectation_problem(verdict=verdict, relied_on=RELIED_ON_SAMPLE)
    assert isinstance(problem, str) and problem, (
        f"`expectation_problem` gave {problem!r}, not one problem, for {pair} judged {proven} against "
        f"{RELIED_ON_SAMPLE!r}"
    )
    unnamed = [part for part in pair if part not in problem]
    assert not unnamed, f"the problem does not name {unnamed}: {problem!r}"


def _cdk_settings(*, patch: pytest.MonkeyPatch) -> ModuleType:
    """``cdk.settings``, imported by absolute name with the repository root first on ``sys.path`` (through ``patch``,
    undone after the test; design "Collection"), and asserted to be this checkout's ``cdk/settings.py``."""
    patch.syspath_prepend(path=str(ROOT))
    settings = importlib.import_module(name=CDK_SETTINGS_MODULE)
    assert _is_loaded_from(module=settings, path=CDK_SETTINGS_PATH), (
        f"`{CDK_SETTINGS_MODULE}` was imported from {getattr(settings, '__file__', None)}, not {CDK_SETTINGS_PATH}"
    )
    return settings


def _symbol(*, module: ModuleType, name: str, description: str) -> Any:
    """``module``'s ``name``, asserted to exist, so a missing symbol fails the test on an assertion."""
    assert hasattr(module, name), f"{description} defines no `{name}`"
    return getattr(module, name)


def _probe(*, patch: pytest.MonkeyPatch) -> ModuleType:
    """The probe, ``test/client_contract/runner_probe.py``, loaded by path under ``runner_probe`` (``_load_by_path``)
    after the four helpers (``_helper``), so its by-name imports of ``session_builder`` and ``settings_writer`` resolve
    to them; every process start is refused while it is imported (``_no_process_start``), since importing the script
    runs no check. A missing probe fails the test on ``_load_by_path``'s assertion."""
    _helper(name=HELPERS[-1], patch=patch)
    with _no_process_start(during=PROBE_IMPORT):
        return _load_by_path(path=PROBE_PATH, name=PROBE_MODULE, description=PROBE_DESCRIPTION)


def test_the_probe_plan_is_one_turn_of_a_fresh_session(monkeypatch: pytest.MonkeyPatch, offline: None) -> None:
    """AC-8.6: ``PROBE_PLAN`` is a ``SessionPlan`` whose argument list holds ``--max-turns 1`` and a fresh
    ``--session-id S`` (design "The probe"), and is a keeper leg's (``_argument_problems``)."""
    probe = _probe(patch=monkeypatch)
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    plan = _symbol(module=probe, name=PROBE_PLAN_SYMBOL, description=PROBE_DESCRIPTION)
    assert isinstance(plan, builder.SessionPlan), f"`{PROBE_PLAN_SYMBOL}` is {plan!r}, not a `SessionPlan`"
    argv = builder.arguments(plan=plan, session_id=SESSION_ID, settings_file=SETTINGS_FILE)
    problems = _argument_problems(argv=argv, plan=plan, session_id=SESSION_ID, settings_file=SETTINGS_FILE)
    problems += _flag_value_problems(argv=argv, flag=MAX_TURNS_FLAG, value=str(PROBE_MAX_TURNS))
    problems += _flag_value_problems(argv=argv, flag=SESSION_ID_FLAG, value=SESSION_ID)
    assert not problems, f"`{PROBE_PLAN_SYMBOL}`'s argument list is {argv!r}:\n" + "\n".join(problems)


def _identity(*, account_id: str, arn: Optional[str]) -> dict[str, str]:
    """A caller identity in the account ``account_id`` as ``aws sts get-caller-identity --output json`` prints it,
    with the ``Arn`` ``arn``, or none when ``arn`` is ``None``."""
    identity = {USER_ID_KEY: USER_ID_TEMPLATE.format(session=ROLE_SESSION_NAME), IDENTITY_ACCOUNT_KEY: account_id}
    if arn is not None:
        identity[ARN_KEY] = arn
    return identity


def _session_arn(*, account_id: str, role: str) -> str:
    """The ARN of a session of ``role`` in ``account_id``, ``arn:aws:sts::<account_id>:assumed-role/<role>/<name>``."""
    return ASSUMED_ROLE_ARN.format(account_id=account_id, role=role, session=ROLE_SESSION_NAME)


def _other_account(*, account_id: str) -> str:
    """An account id as long as ``account_id`` that differs from it."""
    width = len(account_id)
    return str((int(account_id) + 1) % 10**width).zfill(width)


def _refused_identities(*, account_id: str, role: str, other_role: str) -> dict[str, dict[str, str]]:
    """Each ``REFUSED_IDENTITIES`` case: a session of ``other_role``, or of a role whose name starts with ``role``'s,
    in ``account_id``; a session of ``role`` in another account; an IAM user and the role ``role`` itself, not a
    session of it; and an identity with no ``Arn``."""
    other_account = _other_account(account_id=account_id)
    return {
        REFUSED_ANOTHER_ROLE: _identity(
            account_id=account_id, arn=_session_arn(account_id=account_id, role=other_role)
        ),
        REFUSED_LONGER_ROLE: _identity(
            account_id=account_id, arn=_session_arn(account_id=account_id, role=role + ROLE_SUFFIX)
        ),
        REFUSED_ANOTHER_ACCOUNT: _identity(
            account_id=other_account, arn=_session_arn(account_id=other_account, role=role)
        ),
        REFUSED_USER: _identity(account_id=account_id, arn=USER_ARN.format(account_id=account_id, user=role)),
        REFUSED_ROLE_ITSELF: _identity(account_id=account_id, arn=ROLE_ARN.format(account_id=account_id, role=role)),
        REFUSED_NO_ARN: _identity(account_id=account_id, arn=None),
    }


def test_the_identity_check_accepts_a_session_of_the_dev_runner_role(
    monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-8.6: ``identity_problem`` gives none for an identity whose ``Arn`` is
    ``arn:aws:sts::<dev account>:assumed-role/<role_name(env="dev")>/<session>``, the dev account read here from
    ``config/aws_accounts.json`` and the role from ``cdk.settings``."""
    probe = _probe(patch=monkeypatch)
    check = _symbol(module=probe, name=IDENTITY_CHECK, description=PROBE_DESCRIPTION)
    settings = _cdk_settings(patch=monkeypatch)
    account_id = _dev_field(key=ACCOUNT_ID_FIELD)
    role = settings.role_name(env=DEV_ENV)
    identity = _identity(account_id=account_id, arn=_session_arn(account_id=account_id, role=role))
    problem = check(identity=identity, account_id=account_id, role=role)
    assert not problem, f"`{IDENTITY_CHECK}` gave {problem!r} for a session of the dev runner role: {identity!r}"


@pytest.mark.parametrize(argnames="case", argvalues=REFUSED_IDENTITIES)
def test_the_identity_check_gives_one_problem_for_any_other_caller(
    case: str, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-8.6: ``identity_problem``, given the dev account and ``role_name(env="dev")``, gives one problem for a
    session of another role or in another account, a ``:user/`` ARN, the role's own ARN and an identity with no
    ``Arn``."""
    probe = _probe(patch=monkeypatch)
    check = _symbol(module=probe, name=IDENTITY_CHECK, description=PROBE_DESCRIPTION)
    settings = _cdk_settings(patch=monkeypatch)
    account_id = _dev_field(key=ACCOUNT_ID_FIELD)
    role = settings.role_name(env=DEV_ENV)
    refused = _refused_identities(account_id=account_id, role=role, other_role=settings.role_name(env=OTHER_ENV))
    identity = refused[case]
    problem = check(identity=identity, account_id=account_id, role=role)
    assert isinstance(problem, str) and problem, (
        f"`{IDENTITY_CHECK}` gave {problem!r}, not one problem, for {case}: {identity!r}"
    )


def _session_problem_of(*, check: Callable[..., Any], builder: ModuleType, run: Any) -> Any:
    """What ``session_problem`` gives for ``run``; a ``ContractSuiteError`` it raises instead fails the test."""
    try:
        return check(run=run)
    except builder.ContractSuiteError as error:
        pytest.fail(reason=f"`{SESSION_CHECK}` raised instead of giving a problem: {error!r}")


#: Probe sessions ``session_problem`` gives one problem for: an error result whatever the exit code, no result, and an
#: error result after one that succeeded.
REFUSED_PROBE_RUNS = [
    pytest.param([_init_event(), _result(is_error=True, subtype=DURING_EXECUTION)], ERROR_EXIT, id="is-error"),
    pytest.param([_init_event(), _result(is_error=True, subtype=SUCCESS)], 0, id="is-error-with-exit-0"),
    pytest.param([_init_event(), _assistant_event()], 0, id="no-result-event"),
    pytest.param(
        [_init_event(), _result(is_error=False, subtype=SUCCESS), _result(is_error=True, subtype=DURING_EXECUTION)],
        0,
        id="the-last-of-two-results-is-an-error",
    ),
]
#: Probe sessions ``session_problem`` gives none for: a last result with ``is_error`` false, whatever the exit code.
ACCEPTED_PROBE_RUNS = [
    pytest.param([_init_event(), _result(is_error=False, subtype=SUCCESS)], 0, id="success"),
    pytest.param(
        [_init_event(), _result(is_error=True, subtype=DURING_EXECUTION), _result(is_error=False, subtype=SUCCESS)],
        ERROR_EXIT,
        id="the-last-of-two-results-is-no-error",
    ),
]


@pytest.mark.parametrize(argnames=("events", "exit_code"), argvalues=REFUSED_PROBE_RUNS)
def test_the_session_check_gives_one_problem_for_an_error_or_a_missing_result(
    events: list[dict[str, Any]], exit_code: int, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-8.6: ``session_problem`` gives one problem for a ``SessionRun`` whose last ``result`` has ``is_error`` true,
    whatever its exit code, and for one whose stream holds no ``result`` event (``SessionRun.result`` raises)."""
    probe = _probe(patch=monkeypatch)
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    check = _symbol(module=probe, name=SESSION_CHECK, description=PROBE_DESCRIPTION)
    run = _run(builder=builder, events=events, exit_code=exit_code)
    problem = _session_problem_of(check=check, builder=builder, run=run)
    assert isinstance(problem, str) and problem, f"`{SESSION_CHECK}` gave {problem!r}, not one problem, for {run!r}"


@pytest.mark.parametrize(argnames=("events", "exit_code"), argvalues=ACCEPTED_PROBE_RUNS)
def test_the_session_check_gives_none_for_a_last_result_that_is_no_error(
    events: list[dict[str, Any]], exit_code: int, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-8.6: ``session_problem`` gives none for a ``SessionRun`` whose last ``result`` has ``is_error`` false, though
    the run exited non-zero or an earlier ``result`` was an error."""
    probe = _probe(patch=monkeypatch)
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    check = _symbol(module=probe, name=SESSION_CHECK, description=PROBE_DESCRIPTION)
    run = _run(builder=builder, events=events, exit_code=exit_code)
    problem = _session_problem_of(check=check, builder=builder, run=run)
    assert not problem, f"`{SESSION_CHECK}` gave {problem!r} for a run whose last result is no error: {run!r}"


@dataclass(frozen=True)
class RecordedSession:
    """The replaced ``session_builder.start``'s answer: ``wait()`` gives the run it was made with, or raises ``error``
    when it was made with one."""

    run: Any
    error: Optional[Exception] = None

    def wait(self) -> Any:
        if self.error is not None:
            raise self.error
        return self.run


def _settings_document(*, path: Any) -> Any:
    """The JSON document of the file ``path`` names, read when the probe starts its session; ``None`` when ``path``
    names no file."""
    if not isinstance(path, (str, os.PathLike)) or not Path(path).is_file():
        return None
    return json.loads(s=Path(path).read_text(encoding=SOURCE_ENCODING))


@dataclass
class ProbeRecorder:
    """The probe's effects, replaced (AC-8.6): ``run`` answers the two ``aws`` commands of design "The probe", failing
    a command ``aws_failures`` names the way it names, and fails the test on any other command; ``start`` records its
    parameters and the settings file it was given, and hands back a session whose ``wait()`` gives a ``SessionRun``
    that succeeded, unless ``session_failure`` makes the start or the wait raise ``ContractSessionError``; each check
    records its parameters and gives its answer."""

    builder: ModuleType
    identity_text: str
    identity_answer: Optional[str]
    session_answer: Optional[str]
    aws_failures: Mapping[tuple[str, ...], str] = field(default_factory=dict)
    session_failure: Optional[str] = None
    aws_runs: list[list[str]] = field(default_factory=list)
    starts: list[dict[str, Any]] = field(default_factory=list)
    settings_documents: list[Any] = field(default_factory=list)
    handed_runs: list[Any] = field(default_factory=list)
    identity_calls: list[dict[str, Any]] = field(default_factory=list)
    session_calls: list[dict[str, Any]] = field(default_factory=list)

    def run(self, *positional: Any, **keywords: Any) -> subprocess.CompletedProcess[Any]:
        """``subprocess.run`` for the probe's ``aws`` commands: the output ``aws`` prints, as text when text is asked
        for, otherwise as bytes, with exit 0, or exit 255 for a command that ``aws_failures`` makes exit non-zero; a
        command it makes unable to start raises ``FileNotFoundError``, one it makes outlive its bound
        ``subprocess.TimeoutExpired``."""
        command = keywords.get(ARGS_PARAMETER, positional[0] if positional else None)
        if not isinstance(command, (list, tuple)):
            pytest.fail(reason=f"the probe ran {command!r}, not an argument list starting `{AWS_PROGRAM}`")
        argv = [str(part) for part in command]
        self.aws_runs.append(argv)
        answers = {AWS_VERSION_ARGV: AWS_VERSION_TEXT, CALLER_IDENTITY_ARGV: self.identity_text}
        output = answers.get(tuple(argv))
        if output is None:
            pytest.fail(reason=f'the probe ran {argv!r}; design "The probe" runs only {[list(key) for key in answers]}')
        failure = self.aws_failures.get(tuple(argv))
        if failure == AWS_CANNOT_START:
            raise FileNotFoundError(AWS_NOT_FOUND)
        if failure == AWS_OUTLIVES_BOUND:
            raise subprocess.TimeoutExpired(cmd=argv, timeout=keywords.get(TIMEOUT_PARAMETER))
        failed = failure == AWS_EXITS_NON_ZERO
        error_text = AWS_FAILED_STDERR if failed else EMPTY
        as_text = any(keywords.get(name) for name in TEXT_PARAMETERS)
        stdout: Any = output if as_text else output.encode(encoding=SOURCE_ENCODING)
        stderr: Any = error_text if as_text else error_text.encode(encoding=SOURCE_ENCODING)
        returncode = AWS_FAILED_EXIT if failed else EXIT_SUCCESS
        return subprocess.CompletedProcess(args=argv, returncode=returncode, stdout=stdout, stderr=stderr)

    def start(self, **keywords: Any) -> RecordedSession:
        """``session_builder.start``: no process; a session whose stream holds an init and a successful result, or a
        ``ContractSessionError`` raised by the start or by the session's ``wait()`` as ``session_failure`` names."""
        self.starts.append(dict(keywords))
        self.settings_documents.append(_settings_document(path=keywords.get(SETTINGS_FILE_PARAMETER)))
        if self.session_failure == SESSION_CANNOT_START:
            raise self.builder.ContractSessionError(message=SESSION_START_ERROR)
        events = [_init_event(), _result(is_error=False, subtype=SUCCESS)]
        run = self.builder.SessionRun(
            plan=keywords.get(PLAN_PARAMETER), events=events, exit_code=EXIT_SUCCESS, stderr_text=EMPTY
        )
        self.handed_runs.append(run)
        outlived = self.session_failure == SESSION_OUTLIVES_BOUND
        error = self.builder.ContractSessionError(message=SESSION_WAIT_ERROR) if outlived else None
        return RecordedSession(run=run, error=error)

    def identity_problem(self, **keywords: Any) -> Optional[str]:
        self.identity_calls.append(dict(keywords))
        return self.identity_answer

    def session_problem(self, **keywords: Any) -> Optional[str]:
        self.session_calls.append(dict(keywords))
        return self.session_answer


def _root_uid() -> int:
    """The replaced ``os.geteuid``."""
    return ROOT_UID


def _replace_probe_effects(
    *, patch: pytest.MonkeyPatch, probe: ModuleType, builder: ModuleType, recorder: ProbeRecorder
) -> None:
    """Through ``patch``: the probe's two checks, ``session_builder.start`` and ``subprocess.run`` replaced by
    ``recorder``'s, and ``os.geteuid``, which Windows lacks, set with ``raising=False``."""
    for name in (IDENTITY_CHECK, SESSION_CHECK):
        _symbol(module=probe, name=name, description=PROBE_DESCRIPTION)
    patch.setattr(target=probe, name=IDENTITY_CHECK, value=recorder.identity_problem)
    patch.setattr(target=probe, name=SESSION_CHECK, value=recorder.session_problem)
    patch.setattr(target=builder, name=START_FUNCTION, value=recorder.start)
    patch.setattr(target=subprocess, name=SUBPROCESS_RUN, value=recorder.run)
    patch.setattr(target=os, name=GETEUID, value=_root_uid, raising=False)


def _exit_of(*, entry: Callable[[], Any]) -> Any:
    """What ``main`` exits with: the code of the ``SystemExit`` it raises, otherwise what it returns."""
    try:
        return entry()
    except SystemExit as exited:
        return exited.code


def _exit_problems(*, exit_code: Any, expected: int) -> list[str]:
    """``main`` exited with the integer ``expected``."""
    if isinstance(exit_code, int) and not isinstance(exit_code, bool) and exit_code == expected:
        return []
    return [f"`{PROBE_ENTRY}` exited {exit_code!r}, not {expected}"]


def _check_call_problems(*, calls: Sequence[Mapping[str, Any]], name: str, expected: Mapping[str, Any]) -> list[str]:
    """The replaced ``name`` was called once, each parameter of ``expected`` given its value."""
    if len(calls) != 1:
        return [f"`{name}` was called {len(calls)} times, not once"]
    given = {parameter: calls[0].get(parameter) for parameter in expected}
    return [] if given == dict(expected) else [f"`{name}` was given {given!r}, not {dict(expected)!r}"]


def _is_uuid(*, value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(hex=value)
    except ValueError:
        return False
    return True


def _session_start_problems(*, recorder: ProbeRecorder, plan: Any, env: Mapping[str, str]) -> list[str]:
    """The probe started one session through ``session_builder.start``: of ``PROBE_PLAN``, with a UUID session id, and
    with a settings file whose ``env`` is ``env`` and which registers no hook (design "The probe")."""
    if len(recorder.starts) != 1:
        return [f"`session_builder.{START_FUNCTION}` was called {len(recorder.starts)} times, not once"]
    start = recorder.starts[0]
    problems = []
    if start.get(PLAN_PARAMETER) != plan:
        problems.append(f"`{START_FUNCTION}` was given the plan {start.get(PLAN_PARAMETER)!r}, not {plan!r}")
    if not _is_uuid(value=start.get(SESSION_ID_PARAMETER)):
        problems.append(f"`{START_FUNCTION}` was given the session id {start.get(SESSION_ID_PARAMETER)!r}, not a UUID")
    document = recorder.settings_documents[0]
    found = document.get(ENV_KEY) if isinstance(document, dict) else None
    if found != dict(env):
        problems.append(f"the settings file `{START_FUNCTION}` was given holds the `{ENV_KEY}` {found!r}, not {env!r}")
    if isinstance(document, dict) and HOOKS_KEY in document:
        problems.append(f"the settings file `{START_FUNCTION}` was given registers `{HOOKS_KEY}`; the probe's has none")
    return problems


def _unlogged(*, problems: Sequence[str], messages: Sequence[str]) -> list[str]:
    """Each of ``problems`` that no log message holds."""
    return [
        f"`{PROBE_ENTRY}` logged no message holding the problem {problem!r}"
        for problem in problems
        if not any(problem in message for message in messages)
    ]


#: The two checks' answers and the exit ``main`` owes for them.
PROBE_EXITS = [
    pytest.param(IDENTITY_PROBLEM, None, EXIT_FAILURE, id="the-identity-check-gives-a-problem"),
    pytest.param(None, SESSION_PROBLEM, EXIT_FAILURE, id="the-session-check-gives-a-problem"),
    pytest.param(IDENTITY_PROBLEM, SESSION_PROBLEM, EXIT_FAILURE, id="both-checks-give-a-problem"),
    pytest.param(None, None, EXIT_SUCCESS, id="neither-check-gives-a-problem"),
]


@pytest.mark.parametrize(argnames=("identity_answer", "session_answer", "expected_exit"), argvalues=PROBE_EXITS)
def test_the_probe_exits_1_when_a_check_gives_a_problem_and_0_when_neither_does(
    identity_answer: Optional[str],
    session_answer: Optional[str],
    expected_exit: int,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
    offline: None,
) -> None:
    """AC-8.6: with ``identity_problem`` and ``session_problem`` replaced by checks that give these answers, its
    ``aws`` runs (``subprocess.run``) and ``session_builder.start`` by recorders, ``os.geteuid`` set, and every other
    process start refused, ``main`` exits 1 when a check gives a problem, having logged each, and 0 when neither does.
    In every case it runs ``aws --version`` and then ``aws sts get-caller-identity --output json``; hands the identity
    that printed, the dev account and ``role_name(env="dev")`` to ``identity_problem``; starts one ``PROBE_PLAN``
    session with a UUID session id and a settings file of AC-3.3's ``env`` with no hook; and hands that session's run
    to ``session_problem``."""
    probe = _probe(patch=monkeypatch)
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    entry = _symbol(module=probe, name=PROBE_ENTRY, description=PROBE_DESCRIPTION)
    plan = _symbol(module=probe, name=PROBE_PLAN_SYMBOL, description=PROBE_DESCRIPTION)
    settings = _cdk_settings(patch=monkeypatch)
    account_id = _dev_field(key=ACCOUNT_ID_FIELD)
    role = settings.role_name(env=DEV_ENV)
    identity = _identity(account_id=account_id, arn=_session_arn(account_id=account_id, role=role))
    recorder = ProbeRecorder(
        builder=builder,
        identity_text=json.dumps(obj=identity),
        identity_answer=identity_answer,
        session_answer=session_answer,
    )
    _replace_probe_effects(patch=monkeypatch, probe=probe, builder=builder, recorder=recorder)
    caplog.set_level(level=logging.DEBUG)
    with _no_process_start(during=PROBE_RUN):
        exit_code = _exit_of(entry=entry)
    messages = [record.getMessage() for record in caplog.records]
    problems = _exit_problems(exit_code=exit_code, expected=expected_exit)
    problems += _unlogged(
        problems=[answer for answer in (identity_answer, session_answer) if answer], messages=messages
    )
    if recorder.aws_runs != PROBE_AWS_RUNS:
        problems.append(f"the probe ran {recorder.aws_runs!r}, not {PROBE_AWS_RUNS!r}")
    expected_identity = {IDENTITY_PARAMETER: identity, ACCOUNT_ID_PARAMETER: account_id, ROLE_PARAMETER: role}
    problems += _check_call_problems(calls=recorder.identity_calls, name=IDENTITY_CHECK, expected=expected_identity)
    problems += _session_start_problems(recorder=recorder, plan=plan, env={**BEDROCK_PAIRS, REGION_NAME: _dev_region()})
    handed = recorder.handed_runs[0] if recorder.handed_runs else None
    problems += _check_call_problems(calls=recorder.session_calls, name=SESSION_CHECK, expected={RUN_PARAMETER: handed})
    assert not problems, f"the probe's `{PROBE_ENTRY}`:\n" + "\n".join(problems)


@dataclass(frozen=True)
class ProbeInputFailure:
    """An input of a probe check that cannot be had (AC-8.6, design "The probe"; DL-009): the ``aws`` runs that fail
    and how, what ``aws sts get-caller-identity`` prints instead of the dev session's identity, how the probe session
    fails, the texts the errors ``main`` logs must hold, and how many times each check is still made."""

    aws_failures: Mapping[tuple[str, ...], str] = field(default_factory=dict)
    identity_text: Optional[str] = None
    session_failure: Optional[str] = None
    logged: tuple[str, ...] = ()
    identity_checks: int = 1
    session_checks: int = 1


#: Each input of a check the probe cannot have: ``aws`` that cannot start, outlives its bound or exits non-zero for
#: either command, an identity that is no JSON, a session that cannot start or outlives its bound, and all at once.
PROBE_INPUT_FAILURES = [
    pytest.param(
        ProbeInputFailure(aws_failures={AWS_VERSION_ARGV: AWS_CANNOT_START}, logged=(AWS_VERSION_SHOWN,)),
        id="aws-cannot-start-for-its-version",
    ),
    pytest.param(
        ProbeInputFailure(aws_failures={AWS_VERSION_ARGV: AWS_OUTLIVES_BOUND}, logged=(AWS_VERSION_SHOWN,)),
        id="aws-version-outlives-its-bound",
    ),
    pytest.param(
        ProbeInputFailure(aws_failures={AWS_VERSION_ARGV: AWS_EXITS_NON_ZERO}, logged=(AWS_VERSION_SHOWN,)),
        id="aws-version-exits-non-zero",
    ),
    pytest.param(
        ProbeInputFailure(
            aws_failures={CALLER_IDENTITY_ARGV: AWS_CANNOT_START}, logged=(CALLER_IDENTITY_SHOWN,), identity_checks=0
        ),
        id="aws-cannot-start-for-the-identity",
    ),
    pytest.param(
        ProbeInputFailure(
            aws_failures={CALLER_IDENTITY_ARGV: AWS_OUTLIVES_BOUND}, logged=(CALLER_IDENTITY_SHOWN,), identity_checks=0
        ),
        id="the-identity-outlives-its-bound",
    ),
    pytest.param(
        ProbeInputFailure(
            aws_failures={CALLER_IDENTITY_ARGV: AWS_EXITS_NON_ZERO}, logged=(CALLER_IDENTITY_SHOWN,), identity_checks=0
        ),
        id="the-identity-exits-non-zero",
    ),
    pytest.param(
        ProbeInputFailure(identity_text=NO_JSON_IDENTITY, logged=(CALLER_IDENTITY_SHOWN,), identity_checks=0),
        id="the-identity-is-no-json",
    ),
    pytest.param(
        ProbeInputFailure(session_failure=SESSION_CANNOT_START, logged=(SESSION_START_ERROR,), session_checks=0),
        id="the-session-cannot-start",
    ),
    pytest.param(
        ProbeInputFailure(session_failure=SESSION_OUTLIVES_BOUND, logged=(SESSION_WAIT_ERROR,), session_checks=0),
        id="the-session-outlives-its-bound",
    ),
    pytest.param(
        ProbeInputFailure(
            aws_failures={AWS_VERSION_ARGV: AWS_CANNOT_START, CALLER_IDENTITY_ARGV: AWS_CANNOT_START},
            session_failure=SESSION_CANNOT_START,
            logged=(AWS_VERSION_SHOWN, CALLER_IDENTITY_SHOWN, SESSION_START_ERROR),
            identity_checks=0,
            session_checks=0,
        ),
        id="no-input-can-be-had",
    ),
]


@pytest.mark.parametrize(argnames="failure", argvalues=PROBE_INPUT_FAILURES)
def test_the_probe_exits_1_when_an_input_of_a_check_cannot_be_had(
    failure: ProbeInputFailure, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-8.6, design "The probe" ("A missing `aws` is a failure"; DL-009): with both checks replaced by ones that give
    no problem, ``main`` exits 1 and logs an error naming what failed when ``aws`` cannot start, outlives its bound or
    exits non-zero, when the identity it prints is no JSON, and when the probe session cannot start or outlives its
    bound. It still runs both ``aws`` commands and starts the one session: the check whose input it could not have is
    not made, the other check is."""
    probe = _probe(patch=monkeypatch)
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    entry = _symbol(module=probe, name=PROBE_ENTRY, description=PROBE_DESCRIPTION)
    settings = _cdk_settings(patch=monkeypatch)
    account_id = _dev_field(key=ACCOUNT_ID_FIELD)
    identity = _identity(
        account_id=account_id, arn=_session_arn(account_id=account_id, role=settings.role_name(env=DEV_ENV))
    )
    recorder = ProbeRecorder(
        builder=builder,
        identity_text=json.dumps(obj=identity) if failure.identity_text is None else failure.identity_text,
        identity_answer=None,
        session_answer=None,
        aws_failures=failure.aws_failures,
        session_failure=failure.session_failure,
    )
    _replace_probe_effects(patch=monkeypatch, probe=probe, builder=builder, recorder=recorder)
    caplog.set_level(level=logging.DEBUG)
    with _no_process_start(during=PROBE_RUN):
        exit_code = _exit_of(entry=entry)
    errors = [record.getMessage() for record in caplog.records if record.levelno >= logging.ERROR]
    problems = _exit_problems(exit_code=exit_code, expected=EXIT_FAILURE)
    problems += [
        f"`{PROBE_ENTRY}` logged no error holding {text!r}; its errors: {errors!r}"
        for text in failure.logged
        if not any(text in message for message in errors)
    ]
    if recorder.aws_runs != PROBE_AWS_RUNS:
        problems.append(f"the probe ran {recorder.aws_runs!r}, not {PROBE_AWS_RUNS!r}")
    if len(recorder.starts) != 1:
        problems.append(f"`session_builder.{START_FUNCTION}` was called {len(recorder.starts)} times, not once")
    made = {IDENTITY_CHECK: len(recorder.identity_calls), SESSION_CHECK: len(recorder.session_calls)}
    owed = {IDENTITY_CHECK: failure.identity_checks, SESSION_CHECK: failure.session_checks}
    problems += [
        f"`{name}` was called {made[name]} times, not {owed[name]}" for name in owed if made[name] != owed[name]
    ]
    assert not problems, f"the probe's `{PROBE_ENTRY}`:\n" + "\n".join(problems)


def _client_contract_workflow(*, layout: ModuleType) -> dict[str, Any]:
    """``.github/workflows/client-contract.yml``, read through L's ``WorkflowReader`` after asserting that it exists,
    so a missing workflow fails the test on that assertion."""
    assert WORKFLOW_PATH.is_file(), f"{WORKFLOW_DESCRIPTION} {WORKFLOW_FILE_NAME} does not exist"
    document: dict[str, Any] = layout.WorkflowReader(text=WORKFLOW_PATH.read_text(encoding=SOURCE_ENCODING)).read()
    return document


def _the_job(*, layout: ModuleType, workflow: dict[str, Any]) -> dict[str, Any]:
    """AC-8.3: the workflow's one job, ``client-contract`` (design "The workflow")."""
    jobs = workflow.get(layout.KEY_JOBS)
    names = sorted(jobs) if isinstance(jobs, dict) else jobs
    assert names == [CLIENT_CONTRACT_JOB], (
        f"{WORKFLOW_FILE_NAME} holds the jobs {names!r}, not the one job `{CLIENT_CONTRACT_JOB}`"
    )
    job: dict[str, Any] = layout.job_named(workflow=workflow, name=CLIENT_CONTRACT_JOB)
    return job


def _step_commands(*, layout: ModuleType, job: dict[str, Any]) -> list[Optional[str]]:
    """The command each step of ``job`` runs, in order; ``None`` for a step that runs none."""
    return [layout.run_of(step=step) for step in layout.steps_of(job=job, name=CLIENT_CONTRACT_JOB)]


def _positions(*, commands: Sequence[Optional[str]], command: str) -> list[int]:
    """The positions of the steps that run exactly ``command``."""
    return [index for index, found in enumerate(commands) if found == command]


def _keys_of(*, node: Any) -> list[str]:
    """Every mapping key under ``node``, depth first."""
    if isinstance(node, dict):
        return [text for key, value in node.items() for text in [str(key), *_keys_of(node=value)]]
    if isinstance(node, list):
        return [text for item in node for text in _keys_of(node=item)]
    return []


def test_the_workflow_is_named_for_the_runner_webhook_filter(monkeypatch: pytest.MonkeyPatch, offline: None) -> None:
    """AC-8.1: the workflow's ``name`` is ``client-contract``, which the ``WORKFLOW_NAME`` pattern of ``cdk.settings``
    ``FILTER_GROUP`` matches in full, and it has no ``run-name``."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    settings = _cdk_settings(patch=monkeypatch)
    name = workflow.get(NAME_KEY)
    assert name == CLIENT_CONTRACT_WORKFLOW, f"{WORKFLOW_FILE_NAME} is named {name!r}, not {CLIENT_CONTRACT_WORKFLOW!r}"
    assert RUN_NAME_KEY not in workflow, f"{WORKFLOW_FILE_NAME} has `{RUN_NAME_KEY}: {workflow.get(RUN_NAME_KEY)}`"
    pattern = dict(settings.FILTER_GROUP).get(WORKFLOW_NAME_FILTER)
    assert isinstance(pattern, str) and re.fullmatch(pattern=pattern, string=name), (
        f"the webhook's `{WORKFLOW_NAME_FILTER}` filter {pattern!r} does not match the name {name!r}"
    )


def test_the_workflow_runs_on_suite_pull_requests_and_weekly_only(offline: None) -> None:
    """AC-8.2, issue #107 AC-5.8: ``on`` holds exactly ``pull_request``, restricted by ``paths`` alone to the suite,
    the shared fixture, the workflow file and the keeper (``src/payload/scripts/fleet.py`` and its ``fleet_keeper``
    package), and ``schedule``, one entry holding one weekly ``cron``."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    triggers = workflow.get(layout.KEY_ON)
    events = sorted(triggers) if isinstance(triggers, dict) else triggers
    expected_events = sorted([layout.TRIGGER_PULL_REQUEST, SCHEDULE_KEY])
    assert isinstance(triggers, dict) and events == expected_events, (
        f"`{layout.KEY_ON}:` holds {events!r}, not exactly {expected_events!r}"
    )
    pull_request = triggers[layout.TRIGGER_PULL_REQUEST]
    assert isinstance(pull_request, dict) and list(pull_request) == [PATHS_KEY], (
        f"`{layout.TRIGGER_PULL_REQUEST}:` is {pull_request!r}, not restricted by `{PATHS_KEY}` alone"
    )
    paths = pull_request[PATHS_KEY]
    assert isinstance(paths, list) and sorted(paths) == sorted(SUITE_PATHS), (
        f"`{layout.TRIGGER_PULL_REQUEST}.{PATHS_KEY}` is {paths!r}, not exactly {list(SUITE_PATHS)!r}"
    )
    schedule = triggers[SCHEDULE_KEY]
    entries = [entry for entry in schedule if isinstance(entry, dict)] if isinstance(schedule, list) else []
    assert len(entries) == 1 and schedule == entries and list(entries[0]) == [CRON_KEY], (
        f"`{SCHEDULE_KEY}:` is {schedule!r}, not one entry holding one `{CRON_KEY}`"
    )
    cron = entries[0][CRON_KEY]
    assert isinstance(cron, str) and WEEKLY_CRON.fullmatch(string=" ".join(cron.split())), (
        f"the `{CRON_KEY}` {cron!r} is not weekly: one minute, one hour, `* *`, one day of the week"
    )


def test_the_one_job_runs_on_the_dev_runner_within_its_build_timeout_and_skips_forks(
    monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-8.3: the workflow holds one job; its ``runs-on`` is ``cdk.settings`` ``label_prefix(env="dev")`` followed by
    ``-${{ github.run_id }}-${{ github.run_attempt }}``, its ``timeout-minutes`` a whole number below
    ``BUILD_TIMEOUT_MINUTES``, and its ``if:`` the expression that skips a pull request from another repository."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    job = _the_job(layout=layout, workflow=workflow)
    settings = _cdk_settings(patch=monkeypatch)
    label = settings.label_prefix(env=DEV_ENV) + RUNNER_LABEL_SUFFIX
    assert job.get(RUNS_ON_KEY) == label, f"the job `{RUNS_ON_KEY}: {job.get(RUNS_ON_KEY)!r}`, not {label!r}"
    timeout = str(job.get(TIMEOUT_KEY, EMPTY)).strip()
    limit = settings.BUILD_TIMEOUT_MINUTES
    assert timeout.isdigit() and 0 < int(timeout) < limit, (
        f"the job's `{TIMEOUT_KEY}: {timeout!r}` is not a whole number of minutes below `BUILD_TIMEOUT_MINUTES` {limit}"
    )
    condition = " ".join(layout.condition_of(job=job).split())
    assert condition == FORK_SKIP, f"the job's `{layout.KEY_IF}:` is {condition!r}, not {FORK_SKIP!r}"


def test_the_workflow_may_read_contents_and_nothing_else(offline: None) -> None:
    """AC-8.4: the top-level ``permissions`` is exactly ``contents: read``, and the job declares none of its own."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    permissions = workflow.get(PERMISSIONS_KEY)
    expected = {CONTENTS_SCOPE: READ_ACCESS}
    assert permissions == expected, f"`{PERMISSIONS_KEY}:` is {permissions!r}, not exactly {expected!r}"
    job = _the_job(layout=layout, workflow=workflow)
    assert PERMISSIONS_KEY not in job, f"the job declares `{PERMISSIONS_KEY}: {job.get(PERMISSIONS_KEY)!r}`"


def test_no_step_restores_a_cache_or_configures_aws_credentials(offline: None) -> None:
    """AC-8.4: no key or value of the workflow names ``actions/cache`` or ``configure-aws-credentials`` or runs
    ``aws configure``, and no mapping holds a ``cache`` key (a ``cache:`` input)."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    found = [
        text
        for text in layout.scalars_of(node=workflow)
        if CACHE_ACTION in text or AWS_CREDENTIALS_ACTION in text or AWS_CONFIGURE.search(string=text)
    ]
    found += [f"the key `{key}`" for key in _keys_of(node=workflow) if key == CACHE_KEY]
    assert not found, f"{WORKFLOW_FILE_NAME} restores a cache or configures AWS credentials: {found!r}"


def test_the_test_token_secret_reaches_only_the_credential_step(offline: None) -> None:
    """AC-8.4: the word ``secrets`` occurs in the workflow file only as ``secrets.SFF_TEST_TOKEN``, and only in the
    ``env`` of the one step that runs ``python test/forge/write_credential.py``, which hands it to ``SFF_TEST_TOKEN``
    as the ``forge`` job of ``ci.yml`` does."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    text = WORKFLOW_PATH.read_text(encoding=SOURCE_ENCODING)
    words = [match.start() for match in SECRETS_WORD.finditer(string=text)]
    references = [match.start() for match in SECRET_PROPERTY.finditer(string=text)]
    assert words and words == references, (
        f"the word `secrets` occurs {len(words)} times in {WORKFLOW_FILE_NAME}, {len(references)} of them as "
        f"`secrets.{layout.SECRET_NAME}`"
    )
    steps = layout.steps_of(job=_the_job(layout=layout, workflow=workflow), name=CLIENT_CONTRACT_JOB)
    credential_steps = [step for step in steps if layout.run_of(step=step) == layout.CREDENTIAL_COMMAND]
    assert len(credential_steps) == 1, f"{len(credential_steps)} steps run `{layout.CREDENTIAL_COMMAND}`, not one"
    environment = credential_steps[0].get(layout.KEY_ENV)
    assert isinstance(environment, dict), f"the credential step has no `{layout.KEY_ENV}:` mapping: {credential_steps}"
    secret = environment.get(layout.SECRET_NAME)
    assert isinstance(secret, str) and layout.SECRET_EXPRESSION.match(string=secret), (
        f"the credential step's `{layout.KEY_ENV}:` does not hand {layout.SECRET_NAME} the secret: {environment!r}"
    )
    everywhere = sum(len(SECRETS_WORD.findall(string=value)) for value in layout.scalars_of(node=workflow))
    in_step = sum(len(SECRETS_WORD.findall(string=value)) for value in layout.scalars_of(node=environment))
    assert everywhere == in_step, (
        f"`secrets` occurs {everywhere} times in the workflow's keys and values, {in_step} of them in the credential "
        f"step's `{layout.KEY_ENV}:`"
    )


def test_no_step_runs_as_another_user_than_the_credential_file_writer(offline: None) -> None:
    """AC-8.4: the file the credential step writes is readable by the suite's user: the workflow holds no
    ``container`` key and no ``sudo``, ``su ``, ``runuser`` or ``setpriv``, so every step runs as one user."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    changes = [
        f"{label!r} in {text!r}"
        for text in layout.scalars_of(node=workflow)
        for label, pattern in USER_CHANGES
        if pattern.search(string=text)
    ]
    changes += [f"the key `{key}`" for key in _keys_of(node=workflow) if key == CONTAINER_KEY]
    assert not changes, f"{WORKFLOW_FILE_NAME} runs a step as another user or in a container: {changes!r}"


def _installer_arguments(*, command: Optional[str]) -> Optional[str]:
    """What follows ``bash`` in ``command``'s run of the documented installer, stripped; ``None`` when it runs none."""
    found = INSTALLER.search(string=command) if command is not None else None
    return found.group(INSTALLER_ARGUMENTS).strip() if found else None


def test_the_job_installs_the_current_claude_code_and_logs_its_version_before_the_probe_and_the_suite(
    offline: None,
) -> None:
    """AC-8.5: one step runs the documented installer, ``curl -fsSL https://claude.ai/install.sh | bash``, with no
    argument after ``bash`` (no version), and a later step runs ``claude --version`` before the probe step and the
    suite step."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    commands = _step_commands(layout=layout, job=_the_job(layout=layout, workflow=workflow))
    arguments = [_installer_arguments(command=command) for command in commands]
    installs = [index for index, found in enumerate(arguments) if found is not None]
    assert len(installs) == 1, f"{len(installs)} steps run the documented installer, not one: {commands!r}"
    assert arguments[installs[0]] == EMPTY, (
        f"the installer step names {arguments[installs[0]]!r} after `bash`; AC-8.5 names no version: "
        f"{commands[installs[0]]!r}"
    )
    checks = _positions(commands=commands, command=PROBE_COMMAND) + _positions(commands=commands, command=SUITE_COMMAND)
    assert checks, f"the job runs neither `{PROBE_COMMAND}` nor `{SUITE_COMMAND}`: {commands!r}"
    logged = [index for index in _positions(commands=commands, command=VERSION_COMMAND) if installs[0] < index]
    assert logged and logged[0] < min(checks), (
        f"no step runs `{VERSION_COMMAND}` after the installer (step {installs[0]}) and before the probe and the suite "
        f"(steps {sorted(checks)}): {commands!r}"
    )


def test_the_probe_step_runs_before_the_suite_step(offline: None) -> None:
    """AC-8.6: one step runs ``python test/client_contract/runner_probe.py`` and comes before the one step that runs the
    suite, so a failed probe fails the job before the suite runs."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    commands = _step_commands(layout=layout, job=_the_job(layout=layout, workflow=workflow))
    probes = _positions(commands=commands, command=PROBE_COMMAND)
    suites = _positions(commands=commands, command=SUITE_COMMAND)
    assert len(probes) == 1 and len(suites) == 1, (
        f"the job runs `{PROBE_COMMAND}` at steps {probes} and `{SUITE_COMMAND}` at steps {suites}, not once each"
    )
    assert probes[0] < suites[0], f"the probe (step {probes[0]}) runs after the suite (step {suites[0]}): {commands!r}"


def test_the_job_ends_with_the_suite_and_lets_no_failure_pass(offline: None) -> None:
    """AC-8.7: the job's last step runs ``python scripts/run_tests.py --workers 1 test/client_contract``, and neither
    the job nor any step carries ``continue-on-error``."""
    layout = _layout()
    workflow = _client_contract_workflow(layout=layout)
    job = _the_job(layout=layout, workflow=workflow)
    steps = layout.steps_of(job=job, name=CLIENT_CONTRACT_JOB)
    last = layout.run_of(step=steps[-1])
    assert last == SUITE_COMMAND, f"the job's last step runs {last!r}, not `{SUITE_COMMAND}`: {steps[-1]!r}"
    muted = [CLIENT_CONTRACT_JOB] if layout.KEY_CONTINUE_ON_ERROR in job else []
    muted += [repr(step) for step in steps if layout.KEY_CONTINUE_ON_ERROR in step]
    assert not muted, f"`{layout.KEY_CONTINUE_ON_ERROR}:` lets a failure pass in {muted}"


def _relative_to_suite(*, path: Path) -> str:
    """``path``'s path from ``test/client_contract/``, the rootdir the suite's configfile makes."""
    return path.relative_to(SUITE_DIRECTORY).as_posix()


def _scenario_modules() -> list[Path]:
    """The ``contract_*.py`` files under ``test/client_contract/``, asserted to be exactly design Components' four
    scenario modules, so a rule over them misses none and is never vacuous."""
    found = sorted(SUITE_DIRECTORY.rglob(SCENARIO_FILES)) if SUITE_DIRECTORY.is_dir() else []
    names = [_relative_to_suite(path=path) for path in found]
    expected = sorted(SCENARIO_NAMES)
    assert names == expected, f"{SUITE_PATH} holds the `{SCENARIO_FILES}` modules {names}, not exactly {expected}"
    return found


def _suite_modules() -> list[Path]:
    """Every ``.py`` file under ``test/client_contract/``, asserted to include each module design Components puts
    there, so a rule over the whole suite scans every one of them."""
    found = sorted(SUITE_DIRECTORY.rglob(PYTHON_FILES)) if SUITE_DIRECTORY.is_dir() else []
    missing = [name for name in SUITE_MODULE_NAMES if SUITE_DIRECTORY / name not in found]
    assert not missing, (
        f"{SUITE_PATH} lacks the design Components modules {missing}; it holds "
        f"{[_relative_to_suite(path=path) for path in found]}"
    )
    return found


@dataclass(frozen=True)
class SuiteModule:
    """One ``.py`` file under ``test/client_contract/``, parsed; ``name`` is its path from the repository root."""

    path: Path
    name: str
    tree: ast.Module


def _read_modules(*, paths: Sequence[Path]) -> list[SuiteModule]:
    return [SuiteModule(path=path, name=_relative(path=path), tree=_parsed(path=path)) for path in paths]


def _test_functions(*, tree: ast.Module, layout: ModuleType) -> list[Any]:
    """``tree``'s module-level ``test_`` functions, the ones pytest collects."""
    return [
        node
        for node in tree.body
        if isinstance(node, layout.FUNCTION_NODES) and node.name.startswith(layout.TEST_PREFIX)
    ]


def _shown(*, node: Optional[ast.AST]) -> str:
    """``node`` as source, or ``nothing`` when a call gives none."""
    return NOTHING_SHOWN if node is None else ast.unparse(ast_obj=node)


def _keyword(*, call: ast.Call, name: str) -> Optional[ast.expr]:
    """The value ``call`` gives its keyword ``name``; ``None`` when it gives none."""
    return next((keyword.value for keyword in call.keywords if keyword.arg == name), None)


def _assigned_targets(*, statement: ast.AST) -> list[ast.Name]:
    """The names an assignment, or an annotated assignment with a value, binds directly."""
    if isinstance(statement, ast.Assign):
        return [target for target in statement.targets if isinstance(target, ast.Name)]
    if isinstance(statement, ast.AnnAssign) and statement.value is not None and isinstance(statement.target, ast.Name):
        return [statement.target]
    return []


def _assigned(*, statement: ast.AST) -> list[tuple[str, ast.expr]]:
    """Each name an assignment or an annotated assignment binds directly, with the value it binds."""
    if not isinstance(statement, (ast.Assign, ast.AnnAssign)) or statement.value is None:
        return []
    return [(target.id, statement.value) for target in _assigned_targets(statement=statement)]


def _module_values(*, tree: ast.Module, name: str) -> list[ast.expr]:
    """The values ``tree``'s module-level assignments bind to ``name``."""
    return [value for statement in tree.body for bound, value in _assigned(statement=statement) if bound == name]


def _suite_configuration(*, layout: ModuleType) -> dict[str, str]:
    """``test/client_contract/pytest.ini``, asserted to exist and read with L's ``CaseKeepingParser``, which keeps each
    key as pytest reads it: the keys of its one section ``[pytest]``."""
    assert SUITE_CONFIGURATION_PATH.is_file(), (
        f"{SUITE_CONFIGURATION_DESCRIPTION} {SUITE_CONFIGURATION_NAME} does not exist"
    )
    parser = layout.CaseKeepingParser(interpolation=None)
    text = SUITE_CONFIGURATION_PATH.read_text(encoding=SOURCE_ENCODING)
    try:
        parser.read_string(string=text, source=SUITE_CONFIGURATION_NAME)
    except configparser.Error as error:
        pytest.fail(reason=f"{SUITE_CONFIGURATION_NAME} is not an INI file configparser reads: {error}")
    sections = parser.sections()
    assert sections == [layout.CONFIGURATION_SECTION], (
        f"{SUITE_CONFIGURATION_NAME} holds the sections {sections}, not exactly [{layout.CONFIGURATION_SECTION}]"
    )
    return dict(parser[layout.CONFIGURATION_SECTION])


def test_the_suite_configfile_holds_the_forge_keys_but_its_scenario_files(offline: None) -> None:
    """AC-1.1: ``test/client_contract/pytest.ini``, read with ``CaseKeepingParser``, holds one section ``[pytest]`` with
    exactly the keys and values of L's ``EXPECTED_FORGE_CONFIGURATION`` but ``python_files = contract_*.py``."""
    layout = _layout()
    keys = _suite_configuration(layout=layout)
    expected = {**layout.EXPECTED_FORGE_CONFIGURATION, PYTHON_FILES_KEY: SCENARIO_FILES}
    assert keys == expected, f"{SUITE_CONFIGURATION_NAME} holds {keys}, not exactly {expected}"


def _is_default_test_name(*, name: str) -> bool:
    """``name``, case folded, matches a pattern of pytest's default ``python_files``."""
    folded = name.casefold()
    return any(fnmatch.fnmatchcase(name=folded, pat=pattern) for pattern in DEFAULT_TEST_FILES)


def test_no_path_of_either_tree_is_named_for_the_default_collection(offline: None) -> None:
    """AC-1.1: no path under ``test/client_contract/`` or ``test/fleet_support/`` is named, case folded, ``test_*.py``
    or ``*_test.py``, the names the default collection's ``python_files`` takes; the scanned paths include both trees'
    first files."""
    paths = sorted(path for tree in CONTRACT_TREES if tree.is_dir() for path in tree.rglob(EVERY_PATH))
    missing = [_relative(path=path) for path in (CONFTEST_PATH, INSTALLED_CLONE_PATH) if path not in paths]
    assert not missing, f"the scanned trees lack {missing}; they hold {[_relative(path=path) for path in paths]}"
    named = [_relative(path=path) for path in paths if _is_default_test_name(name=path.name)]
    assert not named, f"the default collection's `{PYTHON_FILES_KEY}` would take {named}"


def _collection_errors(*, layout: ModuleType, output: str) -> list[str]:
    """The markers of a collection error that ``output`` holds."""
    return [marker for marker in layout.COLLECTION_ERROR_MARKERS if marker in output]


def test_the_default_collection_collects_no_scenario(offline: None) -> None:
    """AC-1.2, UB-3: ``pytest --collect-only -c pyproject.toml test/client_contract`` (L's ``collect_only``), which
    imports the suite's conftest and runs no test, exits with no tests collected and no collection error, so the
    default collection, the one the ``verify`` job runs with no credential file and no ``claude``, runs no
    scenario."""
    layout = _layout()
    completed = layout.collect_only(arguments=[CONFIGURATION_FLAG, layout.DEFAULT_CONFIGURATION, SUITE_PATH])
    output = completed.stdout + completed.stderr
    expected = int(pytest.ExitCode.NO_TESTS_COLLECTED)
    assert completed.returncode == expected, f"the collection exited {completed.returncode}, not {expected}:\n{output}"
    assert layout.NO_TESTS_COLLECTED in output, f"the collection does not say `{layout.NO_TESTS_COLLECTED}`:\n{output}"
    errors = _collection_errors(layout=layout, output=output)
    assert not errors, f"the collection reports {errors}:\n{output}"


def _scenario_test_functions(*, layout: ModuleType) -> set[tuple[str, str]]:
    """Each module-level ``test_`` function an AST walk finds in the four ``contract_*.py`` modules: its module's path
    from ``test/client_contract/``, the rootdir the suite's configfile makes, and its name."""
    return {
        (_relative_to_suite(path=module.path), function.name)
        for module in _read_modules(paths=_scenario_modules())
        for function in _test_functions(tree=module.tree, layout=layout)
    }


def test_the_suite_path_collects_every_scenario(offline: None) -> None:
    """AC-1.2: with ``test/client_contract/pytest.ini`` in place, ``pytest --collect-only test/client_contract`` (L's
    ``collect_only``), which runs no test, exits 0 with no collection error and lists exactly the module-level
    ``test_`` functions an AST walk finds in the four ``contract_*.py`` modules, a set that is not empty."""
    assert SUITE_CONFIGURATION_PATH.is_file(), (
        f"{SUITE_CONFIGURATION_DESCRIPTION} {SUITE_CONFIGURATION_NAME} does not exist"
    )
    layout = _layout()
    expected = _scenario_test_functions(layout=layout)
    assert expected, f"{SUITE_PATH}/{SCENARIO_FILES} defines no module-level `{layout.TEST_PREFIX}` function"
    completed = layout.collect_only(arguments=[SUITE_PATH])
    output = completed.stdout + completed.stderr
    succeeded = int(pytest.ExitCode.OK)
    assert completed.returncode == succeeded, (
        f"the collection exited {completed.returncode}, not {succeeded}:\n{output}"
    )
    errors = _collection_errors(layout=layout, output=output)
    assert not errors, f"the collection reports {errors}:\n{output}"
    collected = layout.collected_tests(output=completed.stdout)
    assert collected == expected, (
        f"the collection of {SUITE_PATH} lists {sorted(collected - expected)} beyond the `{layout.TEST_PREFIX}` "
        f"functions of its `{SCENARIO_FILES}` modules and misses {sorted(expected - collected)}:\n{output}"
    )


def test_no_scenario_provisions_a_repository_of_its_own(offline: None) -> None:
    """AC-2.1: no ``contract_*.py`` module calls ``provision``, so each scenario's repository comes only from the
    conftest's function-scoped ``installed_clone`` fixture."""
    layout = _layout()
    problems = [
        f"{module.name}:{call.lineno}: calls `{layout.PROVISION}`"
        for module in _read_modules(paths=_scenario_modules())
        for call in layout.calls_named(nodes=list(ast.walk(node=module.tree)), name=layout.PROVISION)
    ]
    assert not problems, "a scenario provisions a repository itself:\n" + "\n".join(problems)


def _scenario(*, path: Path, patch: pytest.MonkeyPatch) -> ModuleType:
    """The scenario module ``path``, loaded by path under its own name (``_load_by_path``) after the four helpers
    (``_helper``) and ``payload_shapes.py``, so its by-name imports of them resolve from ``sys.modules`` (design
    "Collection"); every process start is refused while it is imported (``_no_process_start``)."""
    _helper(name=HELPERS[-1], patch=patch)
    _load_by_path(path=PAYLOAD_SHAPES_PATH, name=PAYLOAD_SHAPES, description=HELPER_DESCRIPTION)
    with _no_process_start(during=SCENARIO_IMPORT.format(name=_relative(path=path))):
        return _load_by_path(path=path, name=path.stem, description=SCENARIO_DESCRIPTION)


def _keeper_leg_problems(*, builder: ModuleType, plan: Any, label: str) -> list[str]:
    """AC-3.1 for ``plan``: a ``SessionPlan`` whose argument list is a keeper leg's (``_argument_problems``), each
    problem prefixed with ``label``."""
    if not isinstance(plan, builder.SessionPlan):
        return [f"{label} is {plan!r}, not a `{PLAN_CLASS}`"]
    argv = builder.arguments(plan=plan, session_id=SESSION_ID, settings_file=SETTINGS_FILE)
    problems = _argument_problems(argv=argv, plan=plan, session_id=SESSION_ID, settings_file=SETTINGS_FILE)
    return [f"{label}, whose argument list is {argv!r}: {problem}" for problem in problems]


def _plans_problems(*, module: ModuleType, name: str, builder: ModuleType) -> list[str]:
    """AC-3.2 for one scenario module: ``PLANS`` is a non-empty tuple holding every ``SessionPlan`` the module binds at
    module level, and each entry starts a keeper leg (``_keeper_leg_problems``)."""
    plans = getattr(module, PLANS_SYMBOL, None)
    if not isinstance(plans, tuple) or not plans:
        return [f"{name}: `{PLANS_SYMBOL}` is {plans!r}, not a tuple of plans that is not empty"]
    problems = [
        problem
        for index, plan in enumerate(plans)
        for problem in _keeper_leg_problems(builder=builder, plan=plan, label=f"{name}: `{PLANS_SYMBOL}[{index}]`")
    ]
    unlisted = [
        symbol
        for symbol, value in vars(module).items()
        if isinstance(value, builder.SessionPlan) and all(value is not plan for plan in plans)
    ]
    return problems + ([f"{name}: binds the plans {unlisted} outside `{PLANS_SYMBOL}`"] if unlisted else [])


def test_every_scenario_plan_and_the_probe_plan_start_a_keeper_leg(
    monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-3.1, AC-3.2: each of the four ``contract_*.py`` modules, loaded by path after the four helpers and
    ``payload_shapes.py`` with every process start refused, has a non-empty ``PLANS`` tuple that holds every
    ``SessionPlan`` it binds at module level; ``arguments`` of each entry and of ``runner_probe.PROBE_PLAN`` starts
    ``[claude, -p]``, holds the leg's flag pairs and exactly one of ``--session-id`` or ``--resume``, and none of
    ``--bare``, ``--permission-mode`` or ``--dangerously-skip-permissions`` (``_argument_problems``)."""
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    problems: list[str] = []
    for path in _scenario_modules():
        module = _scenario(path=path, patch=monkeypatch)
        problems += _plans_problems(module=module, name=_relative(path=path), builder=builder)
    probe = _probe(patch=monkeypatch)
    plan = _symbol(module=probe, name=PROBE_PLAN_SYMBOL, description=PROBE_DESCRIPTION)
    problems += _keeper_leg_problems(builder=builder, plan=plan, label=f"{PROBE_NAME}: `{PROBE_PLAN_SYMBOL}`")
    assert not problems, "a plan does not start a keeper leg:\n" + "\n".join(problems)


def _strings(*, tree: ast.Module, layout: ModuleType) -> list[ast.Constant]:
    """Every string constant of ``tree`` but its docstrings (L's ``docstring_constants``), f-strings' literal parts
    included."""
    docstrings = layout.docstring_constants(tree=tree)
    return [
        node
        for node in ast.walk(node=tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node not in docstrings
    ]


def _claude_strings(*, module: SuiteModule, layout: ModuleType) -> list[str]:
    """AC-3.2 for one suite module: each string that is a name of the ``claude`` program (``CLAUDE_PROGRAMS``, case
    folded) and is not the value ``session_builder.py`` binds to ``CLAUDE``."""
    allowed = _module_values(tree=module.tree, name=CLAUDE_CONSTANT) if module.path == SESSION_BUILDER_PATH else []
    return [
        f"{module.name}:{node.lineno}: the string {node.value!r} names `{CLAUDE_PROGRAM}` outside "
        f"`{SESSION_BUILDER}.{CLAUDE_CONSTANT}`"
        for node in _strings(tree=module.tree, layout=layout)
        if node.value.strip().casefold() in CLAUDE_PROGRAMS and all(node is not value for value in allowed)
    ]


def test_only_the_session_builder_names_the_claude_program(offline: None) -> None:
    """AC-3.2: ``session_builder.py`` binds ``CLAUDE`` once at module level, to ``"claude"``; in every module of
    ``test/client_contract/``, design Components' modules all among them, a string other than a docstring that is a
    name of the program (``CLAUDE_PROGRAMS``, case folded) occurs only as that value."""
    layout = _layout()
    modules = _read_modules(paths=_suite_modules())
    values = _module_values(tree=_parsed(path=SESSION_BUILDER_PATH), name=CLAUDE_CONSTANT)
    is_claude = len(values) == 1 and isinstance(values[0], ast.Constant) and values[0].value == CLAUDE_PROGRAM
    assert is_claude, (
        f"{SESSION_BUILDER_NAME} binds `{CLAUDE_CONSTANT}` at module level to "
        f"{[_shown(node=value) for value in values]}, not once to {CLAUDE_PROGRAM!r}"
    )
    problems = [problem for module in modules for problem in _claude_strings(module=module, layout=layout)]
    assert not problems, f"a suite module names `{CLAUDE_PROGRAM}` past the builder:\n" + "\n".join(problems)


@dataclass(frozen=True)
class ProcessBindings:
    """What a module binds to the modules that start a program: the names of ``subprocess`` and of ``os``, the names
    it imports from ``subprocess``, and each name it imports from ``os`` with the function it imports."""

    subprocess_modules: frozenset[str]
    subprocess_names: frozenset[str]
    os_modules: frozenset[str]
    os_names: Mapping[str, str]


def _module_names(*, tree: ast.Module, module: str) -> frozenset[str]:
    """``module`` and each name an ``import`` binds to it (``import subprocess as sp`` binds ``sp``)."""
    aliases = {
        alias.asname
        for node in ast.walk(node=tree)
        if isinstance(node, ast.Import)
        for alias in node.names
        if alias.name == module and alias.asname
    }
    return frozenset({module, *aliases})


def _imported_from(*, tree: ast.Module, module: str) -> dict[str, str]:
    """Each name ``from <module> import`` binds, with the name it imports."""
    return {
        alias.asname or alias.name: alias.name
        for node in ast.walk(node=tree)
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module == module
        for alias in node.names
    }


def _process_bindings(*, tree: ast.Module) -> ProcessBindings:
    return ProcessBindings(
        subprocess_modules=_module_names(tree=tree, module=SUBPROCESS_MODULE),
        subprocess_names=frozenset(_imported_from(tree=tree, module=SUBPROCESS_MODULE)),
        os_modules=_module_names(tree=tree, module=OS_MODULE),
        os_names=_imported_from(tree=tree, module=OS_MODULE),
    )


def _is_os_start(*, name: str) -> bool:
    """``name`` is an ``os`` function that starts a program."""
    return name in OS_STARTS or name.startswith(OS_START_PREFIXES)


def _starts_process(*, call: ast.Call, bindings: ProcessBindings, layout: ModuleType) -> bool:
    """``call`` calls ``subprocess``, or an ``os`` function that starts a program, by any name the module binds."""
    function = call.func
    if isinstance(function, ast.Attribute):
        through_os = isinstance(function.value, ast.Name) and function.value.id in bindings.os_modules
        through_subprocess = layout.is_rooted_in(node=function.value, roots=bindings.subprocess_modules)
        return bool(through_subprocess) or (through_os and _is_os_start(name=function.attr))
    if isinstance(function, ast.Name):
        imported = bindings.os_names.get(function.id)
        return function.id in bindings.subprocess_names or (imported is not None and _is_os_start(name=imported))
    return False


def _process_starts(*, tree: ast.Module, layout: ModuleType) -> list[ast.Call]:
    """Every call of ``tree`` that starts a process (``_starts_process``)."""
    bindings = _process_bindings(tree=tree)
    return [
        node
        for node in ast.walk(node=tree)
        if isinstance(node, ast.Call) and _starts_process(call=node, bindings=bindings, layout=layout)
    ]


def _argv_of(*, call: ast.Call) -> Optional[ast.expr]:
    """What a process start runs: its ``args=``, else its first argument."""
    named = _keyword(call=call, name=ARGS_PARAMETER)
    if named is not None:
        return named
    return call.args[0] if call.args else None


def _is_aws_argv(*, argv: Optional[ast.expr]) -> bool:
    """``argv`` is a list or tuple display whose first element is the string ``aws``."""
    if not isinstance(argv, (ast.List, ast.Tuple)) or not argv.elts:
        return False
    first = argv.elts[0]
    return isinstance(first, ast.Constant) and first.value == AWS_PROGRAM


def test_the_session_builder_starts_its_one_process_in_start_from_arguments(offline: None) -> None:
    """AC-3.2: ``session_builder.py`` makes one process start (a call of ``subprocess``, or of an ``os`` function that
    starts a program), inside its module-level ``start``, and that start's argv (``args=``, else its first argument) is
    a call of the module's ``arguments``."""
    assert SESSION_BUILDER_PATH.is_file(), f"{HELPER_DESCRIPTION} {SESSION_BUILDER_NAME} does not exist"
    layout = _layout()
    tree = _parsed(path=SESSION_BUILDER_PATH)
    starts = _process_starts(tree=tree, layout=layout)
    assert len(starts) == 1, f"{SESSION_BUILDER_NAME} starts a process at lines {[call.lineno for call in starts]}"
    functions = [node for node in tree.body if isinstance(node, layout.FUNCTION_NODES) and node.name == START_FUNCTION]
    assert len(functions) == 1, (
        f"{SESSION_BUILDER_NAME} defines `{START_FUNCTION}` at module level {len(functions)} times, not once"
    )
    start = starts[0]
    inside = any(node is start for node in layout.body_nodes(function=functions[0]))
    assert inside, f"{SESSION_BUILDER_NAME}:{start.lineno}: its process start is not inside `{START_FUNCTION}`"
    argv = _argv_of(call=start)
    from_arguments = (
        isinstance(argv, ast.Call) and isinstance(argv.func, ast.Name) and argv.func.id == ARGUMENTS_FUNCTION
    )
    assert from_arguments, (
        f"{SESSION_BUILDER_NAME}:{start.lineno}: its process start runs `{_shown(node=argv)}`, not a call of "
        f"`{ARGUMENTS_FUNCTION}`"
    )


def _process_start_problems(*, module: SuiteModule, layout: ModuleType) -> list[str]:
    """AC-3.2 for one suite module other than ``session_builder.py``, whose one start its own test judges: each process
    start of ``runner_probe.py`` runs a list literal starting ``aws``; any other module neither imports ``subprocess``
    (L's ``subprocess_imports``) nor starts a process."""
    starts = _process_starts(tree=module.tree, layout=layout)
    if module.path == PROBE_PATH:
        return [
            f"{module.name}:{call.lineno}: starts a process whose argv is not a list literal starting `{AWS_PROGRAM}`"
            for call in starts
            if not _is_aws_argv(argv=_argv_of(call=call))
        ]
    only = f"which only {SESSION_BUILDER_NAME} and {PROBE_NAME} may"
    imports = [
        f"{module.name}:{line}: imports `{SUBPROCESS_MODULE}`, {only}"
        for line in layout.subprocess_imports(tree=module.tree)
    ]
    return imports + [f"{module.name}:{call.lineno}: starts a process, {only}" for call in starts]


def test_only_the_session_builder_and_the_probe_start_a_process(offline: None) -> None:
    """AC-3.2: in the modules of ``test/client_contract/``, design Components' modules all among them, a call of
    ``subprocess`` or of an ``os`` function that starts a program (``system``, ``popen``, ``startfile``, ``exec*``,
    ``spawn*``, ``posix_spawn*``) appears only in ``session_builder.py``, which its own test judges, and in
    ``runner_probe.py``, where each runs a list literal starting ``aws``; no other module imports ``subprocess``."""
    layout = _layout()
    modules = [module for module in _read_modules(paths=_suite_modules()) if module.path != SESSION_BUILDER_PATH]
    problems = [problem for module in modules for problem in _process_start_problems(module=module, layout=layout)]
    assert not problems, "a suite module starts a process past the builder and the probe:\n" + "\n".join(problems)


def _nested_calls(*, tree: ast.Module, name: str, layout: ModuleType) -> list[ast.Call]:
    """The calls of ``name`` inside a function, a lambda or a class of ``tree``, none of which runs at module level."""
    nested = {
        id(node): node
        for scope in ast.walk(node=tree)
        if isinstance(scope, NESTED_SCOPES)
        for node in ast.walk(node=scope)
        if isinstance(node, ast.Call) and layout.called_name(call=node) == name
    }
    return sorted(nested.values(), key=lambda call: call.lineno)


def test_session_plans_are_made_at_module_level_only(offline: None) -> None:
    """AC-3.2: in every module of ``test/client_contract/``, design Components' modules all among them,
    ``SessionPlan(...)`` is called only at module level, never inside a function, a lambda or a class, so each plan a
    session runs is one a module binds as it is imported, where the plan test reads it."""
    layout = _layout()
    problems = [
        f"{module.name}:{call.lineno}: calls `{PLAN_CLASS}` inside a function, a lambda or a class"
        for module in _read_modules(paths=_suite_modules())
        for call in _nested_calls(tree=module.tree, name=PLAN_CLASS, layout=layout)
    ]
    assert not problems, f"a `{PLAN_CLASS}` is made below module level:\n" + "\n".join(problems)


def _is_problems_assert(*, statement: ast.AST) -> bool:
    """``statement`` is ``assert not problems``, with or without a message (DL-013)."""
    if not isinstance(statement, ast.Assert):
        return False
    test = statement.test
    return (
        isinstance(test, ast.UnaryOp)
        and isinstance(test.op, ast.Not)
        and isinstance(test.operand, ast.Name)
        and test.operand.id == PROBLEMS_NAME
    )


def _scenario_test_problems(*, function: Any, name: str, layout: ModuleType) -> list[str]:
    """AC-4.1 for one scenario ``test_`` function: its last statement is ``assert not problems`` and its one
    ``assert``; it calls ``log_verdict``, and each call lies in a statement before that last one."""
    nodes = layout.body_nodes(function=function)
    last = function.body[-1]
    problems = []
    if not _is_problems_assert(statement=last):
        problems.append(
            f"{name}:{last.lineno}: the last statement of `{function.name}` is not `assert not {PROBLEMS_NAME}`"
        )
    asserts = [node.lineno for node in nodes if isinstance(node, ast.Assert)]
    if len(asserts) != 1:
        problems.append(f"{name}: `{function.name}` asserts at lines {asserts}, not once")
    logged = layout.calls_named(nodes=nodes, name=LOG_VERDICT_FUNCTION)
    if not logged:
        problems.append(f"{name}: `{function.name}` calls no `{LOG_VERDICT_FUNCTION}`")
    closing = len(function.body) - 1
    problems += [
        f"{name}:{call.lineno}: `{function.name}` calls `{LOG_VERDICT_FUNCTION}` in its closing statement, not before"
        for call in logged
        if layout.holding_statement(function=function, node=call) >= closing
    ]
    return problems


def _verdict_order_problems(*, module: SuiteModule, layout: ModuleType) -> list[str]:
    """AC-4.1 for one scenario module: it defines a ``test_`` function, each ends as ``_scenario_test_problems``
    requires, and no ``log_verdict`` call lies outside them, where it could not be shown to precede their assert."""
    functions = _test_functions(tree=module.tree, layout=layout)
    if not functions:
        return [f"{module.name}: defines no module-level `{layout.TEST_PREFIX}` function"]
    problems = [
        problem
        for function in functions
        for problem in _scenario_test_problems(function=function, name=module.name, layout=layout)
    ]
    inside = [node for function in functions for node in layout.body_nodes(function=function)]
    logged = layout.calls_named(nodes=list(ast.walk(node=module.tree)), name=LOG_VERDICT_FUNCTION)
    return problems + [
        f"{module.name}:{call.lineno}: calls `{LOG_VERDICT_FUNCTION}` outside a `{layout.TEST_PREFIX}` function"
        for call in logged
        if all(call is not node for node in inside)
    ]


def test_every_scenario_logs_its_verdicts_before_its_one_assert(offline: None) -> None:
    """AC-4.1 (DL-013): each module-level ``test_`` function of the four ``contract_*.py`` modules calls
    ``log_verdict`` and ends with its one ``assert``, ``assert not problems`` with or without a message; every
    ``log_verdict`` call of those modules lies in such a function, in a statement before that ``assert``."""
    layout = _layout()
    problems = [
        problem
        for module in _read_modules(paths=_scenario_modules())
        for problem in _verdict_order_problems(module=module, layout=layout)
    ]
    assert not problems, "a scenario does not log its verdicts before its one assert:\n" + "\n".join(problems)


def _closing_asserts(*, modules: Sequence[SuiteModule], layout: ModuleType) -> list[ast.stmt]:
    """The ``assert not problems`` statements that close a ``test_`` function of a scenario module."""
    scenarios = set(_scenario_modules())
    return [
        function.body[-1]
        for module in modules
        if module.path in scenarios
        for function in _test_functions(tree=module.tree, layout=layout)
        if _is_problems_assert(statement=function.body[-1])
    ]


def test_no_suite_module_asserts_but_to_close_a_scenario(offline: None) -> None:
    """AC-4.1: in the modules of ``test/client_contract/``, design Components' modules all among them, every ``assert``
    is the ``assert not problems`` that closes a ``test_`` function of one of the four ``contract_*.py`` modules; a
    helper or a precondition raises, never asserts."""
    layout = _layout()
    modules = _read_modules(paths=_suite_modules())
    closing = _closing_asserts(modules=modules, layout=layout)
    problems = [
        f"{module.name}:{node.lineno}: an `assert` that closes no scenario"
        for module in modules
        for node in ast.walk(node=module.tree)
        if isinstance(node, ast.Assert) and all(node is not other for other in closing)
    ]
    assert not problems, "a suite module asserts outside a scenario's closing assert:\n" + "\n".join(problems)


def _module_strings(*, tree: ast.Module) -> dict[str, str]:
    """Each name ``tree`` binds once at module level, by an assignment or an annotated assignment, to a string
    constant, with that string (``SIGNAL_SETTINGS_AGAIN = "settings-again"``)."""
    values: dict[str, list[ast.expr]] = {}
    for statement in tree.body:
        for name, value in _assigned(statement=statement):
            values.setdefault(name, []).append(value)
    return {
        name: bound[0].value
        for name, bound in values.items()
        if len(bound) == 1 and isinstance(bound[0], ast.Constant) and isinstance(bound[0].value, str)
    }


def _resolved(*, node: Optional[ast.AST], strings: Mapping[str, str]) -> Optional[str]:
    """``node``'s string: a string constant's own, or that of a module-level name ``strings`` holds; ``None``
    otherwise."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return strings.get(node.id) if isinstance(node, ast.Name) else None


def _verdict_signal(*, node: Optional[ast.AST], strings: Mapping[str, str], layout: ModuleType) -> Optional[str]:
    """The ``signal=`` of a ``Verdict(...)`` call, resolved (``_resolved``); ``None`` for anything else."""
    if not isinstance(node, ast.Call) or layout.called_name(call=node) != VERDICT_CLASS:
        return None
    return _resolved(node=_keyword(call=node, name=SIGNAL_PARAMETER), strings=strings)


def _settings_again_bindings(*, function: Any, strings: Mapping[str, str], layout: ModuleType) -> dict[str, ast.AST]:
    """Each name ``function`` binds exactly once, to a ``Verdict(...)`` whose signal is ``settings-again``, with the
    statement that binds it."""
    nodes = layout.body_nodes(function=function)
    stores = Counter(node.id for node in nodes if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store))
    return {
        name: node
        for node in nodes
        for name, value in _assigned(statement=node)
        if stores[name] == 1 and _verdict_signal(node=value, strings=strings, layout=layout) == SETTINGS_AGAIN_SIGNAL
    }


def _settings_again_logs(
    *, function: Any, strings: Mapping[str, str], layout: ModuleType
) -> list[tuple[ast.Call, Optional[ast.AST]]]:
    """Each ``log_verdict`` call of ``function`` given the ``settings-again`` ``Verdict``, inline or through a name
    bound once to it, with the statement that binds that name (``None`` for an inline ``Verdict``)."""
    bindings = _settings_again_bindings(function=function, strings=strings, layout=layout)
    logs: list[tuple[ast.Call, Optional[ast.AST]]] = []
    for call in layout.calls_named(nodes=layout.body_nodes(function=function), name=LOG_VERDICT_FUNCTION):
        given = _keyword(call=call, name=VERDICT_PARAMETER)
        if _verdict_signal(node=given, strings=strings, layout=layout) == SETTINGS_AGAIN_SIGNAL:
            logs.append((call, None))
        elif isinstance(given, ast.Name) and given.id in bindings:
            logs.append((call, bindings[given.id]))
    return logs


def _is_session_id_precondition(*, node: ast.AST, strings: Mapping[str, str], layout: ModuleType) -> bool:
    """``node`` raises ``ContractSessionError(...)`` with a part that resolves (``_resolved``) to the signal
    ``session-id``, as its ``details`` name it."""
    error = node.exc if isinstance(node, ast.Raise) else None
    if not isinstance(error, ast.Call) or layout.called_name(call=error) != SESSION_ERROR:
        return False
    return any(_resolved(node=part, strings=strings) == SESSION_ID_SIGNAL for part in ast.walk(node=error))


def _settings_again_problems(*, function: Any, strings: Mapping[str, str], layout: ModuleType) -> list[str]:
    """AC-5.4's ordering (design Correctness Properties AC-4.1): one ``log_verdict`` call logs the ``settings-again``
    verdict, as a statement of ``function``'s own body, after the statement that binds that verdict and before the
    statement of that body that raises the ``session-id`` precondition's ``ContractSessionError``, of which there is
    one."""
    logs = _settings_again_logs(function=function, strings=strings, layout=layout)
    if len(logs) != 1:
        return [f"{len(logs)} `{LOG_VERDICT_FUNCTION}` calls log the `{SETTINGS_AGAIN_SIGNAL}` verdict, not one"]
    call, binding = logs[0]
    direct = [index for index, item in enumerate(function.body) if isinstance(item, ast.Expr) and item.value is call]
    if not direct:
        return [f"line {call.lineno}: the `{SETTINGS_AGAIN_SIGNAL}` verdict is logged by no statement of its own"]
    logged_at = direct[0]
    problems = []
    if binding is not None and layout.holding_statement(function=function, node=binding) >= logged_at:
        problems.append(f"line {call.lineno}: the `{SETTINGS_AGAIN_SIGNAL}` verdict is logged before it is bound")
    nodes = layout.body_nodes(function=function)
    raises = [node for node in nodes if _is_session_id_precondition(node=node, strings=strings, layout=layout)]
    if len(raises) != 1:
        lines = [node.lineno for node in raises]
        return problems + [f"the `{SESSION_ID_SIGNAL}` precondition's `{SESSION_ERROR}` is raised at lines {lines}"]
    raised_at = layout.holding_statement(function=function, node=raises[0])
    if logged_at >= raised_at:
        problems.append(
            f"line {call.lineno}: the `{SETTINGS_AGAIN_SIGNAL}` verdict is logged at or after the statement at line "
            f"{function.body[raised_at].lineno} that raises the `{SESSION_ID_SIGNAL}` precondition"
        )
    return problems


def test_the_settings_again_verdict_is_logged_before_the_session_id_precondition(offline: None) -> None:
    """AC-5.4, AC-4.1: in ``contract_resume.py``'s ``test_a_resumed_session_keeps_its_run``, the one ``log_verdict``
    call given the ``Verdict`` whose ``signal`` is ``settings-again`` (a string, or a module-level name bound once to
    it; the ``Verdict`` inline, or bound once to a name in the function) is a statement of the function's own body,
    after the statement that binds that ``Verdict`` and before the statement of that body that raises the
    ``session-id`` precondition's ``ContractSessionError``, so an absent or empty ``capture-2.jsonl`` is still logged
    as ``refuted``."""
    layout = _layout()
    _scenario_modules()
    tree = _parsed(path=RESUME_SCENARIO_PATH)
    functions = [function for function in _test_functions(tree=tree, layout=layout) if function.name == RESUME_TEST]
    assert len(functions) == 1, f"{RESUME_SCENARIO_NAME} defines `{RESUME_TEST}` at module level {len(functions)} times"
    problems = _settings_again_problems(function=functions[0], strings=_module_strings(tree=tree), layout=layout)
    assert not problems, f"{RESUME_SCENARIO_NAME} `{RESUME_TEST}`:\n" + "\n".join(problems)


def _relied_on_definitions(*, tree: ast.Module) -> list[ast.Name]:
    """The ``RELIED_ON`` targets of ``tree``'s module-level assignments and annotated assignments: its definitions."""
    return [
        target
        for statement in tree.body
        for target in _assigned_targets(statement=statement)
        if target.id == RELIED_ON_NAME
    ]


def _relied_on_arguments(*, tree: ast.Module, layout: ModuleType) -> list[tuple[ast.Call, Optional[ast.expr]]]:
    """Each ``expectation_problem(...)`` call of ``tree`` with what it gives ``relied_on=``."""
    calls = layout.calls_named(nodes=list(ast.walk(node=tree)), name=EXPECTATION_FUNCTION)
    return [(call, _keyword(call=call, name=RELIED_ON_PARAMETER)) for call in calls]


def _is_relied_on(*, node: Optional[ast.AST]) -> bool:
    return isinstance(node, ast.Name) and node.id == RELIED_ON_NAME


def _expectation_call_problems(*, module: SuiteModule, layout: ModuleType) -> list[str]:
    """The module calls ``expectation_problem``, and gives each call ``relied_on=RELIED_ON``."""
    given = _relied_on_arguments(tree=module.tree, layout=layout)
    if not given:
        return [f"{module.name}: calls no `{EXPECTATION_FUNCTION}`"]
    return [
        f"{module.name}:{call.lineno}: gives `{EXPECTATION_FUNCTION}` `{RELIED_ON_PARAMETER}={_shown(node=value)}`, "
        f"not `{RELIED_ON_PARAMETER}={RELIED_ON_NAME}`"
        for call, value in given
        if not _is_relied_on(node=value)
    ]


def _verdict_argument_problems(*, module: SuiteModule, layout: ModuleType) -> list[str]:
    """No argument of a ``Verdict(...)`` call names ``RELIED_ON`` or ``expectation_problem`` (L's
    ``named_identifiers``)."""
    problems = []
    for call in layout.calls_named(nodes=list(ast.walk(node=module.tree)), name=VERDICT_CLASS):
        arguments = [*call.args, *(keyword.value for keyword in call.keywords)]
        named = sorted(
            {
                identifier
                for argument in arguments
                for node in ast.walk(node=argument)
                for identifier in layout.named_identifiers(node=node)
                if identifier in EXPECTATION_NAMES
            }
        )
        if named:
            problems.append(f"{module.name}:{call.lineno}: an argument of `{VERDICT_CLASS}(...)` names {named}")
    return problems


def _relied_on_problems(*, module: SuiteModule, layout: ModuleType) -> list[str]:
    """AC-4.2 for one scenario module: ``RELIED_ON`` is bound once, by a module-level assignment or annotated
    assignment; it is named elsewhere only as ``expectation_problem``'s ``relied_on=``, which every call gives it; and
    no ``Verdict(...)`` argument names ``RELIED_ON`` or ``expectation_problem``."""
    definitions = _relied_on_definitions(tree=module.tree)
    problems = []
    if len(definitions) != 1:
        problems.append(f"{module.name}: binds `{RELIED_ON_NAME}` at module level {len(definitions)} times, not once")
    problems += _expectation_call_problems(module=module, layout=layout)
    reads = [value for _, value in _relied_on_arguments(tree=module.tree, layout=layout) if _is_relied_on(node=value)]
    allowed = [*definitions, *reads]
    problems += [
        f"{module.name}:{layout.line_of(node=node)}: names `{RELIED_ON_NAME}` other than as "
        f"`{EXPECTATION_FUNCTION}`'s `{RELIED_ON_PARAMETER}=`"
        for node in ast.walk(node=module.tree)
        if RELIED_ON_NAME in layout.named_identifiers(node=node) and all(node is not other for other in allowed)
    ]
    return problems + _verdict_argument_problems(module=module, layout=layout)


def test_what_a_scenario_relies_on_never_feeds_its_verdicts(offline: None) -> None:
    """AC-4.2: each of the four ``contract_*.py`` modules binds ``RELIED_ON`` once, by a module-level assignment or
    annotated assignment, its definition; names it elsewhere only as the ``relied_on=`` of ``expectation_problem``,
    which it calls, every call with ``relied_on=RELIED_ON``; and gives no ``Verdict(...)`` an argument that names
    ``RELIED_ON`` or ``expectation_problem``, so a verdict is computed from the observation alone."""
    layout = _layout()
    problems = [
        problem
        for module in _read_modules(paths=_scenario_modules())
        for problem in _relied_on_problems(module=module, layout=layout)
    ]
    assert not problems, "a scenario's verdicts depend on what it relies on:\n" + "\n".join(problems)
