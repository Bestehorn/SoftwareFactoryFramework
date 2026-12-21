"""The forge-neutral half of the ``ci`` group, ``commands/_ci_contract.py``, shipped as one text in both wrapper
packages, and the ``ci`` verbs both entry scripts build on it (issue #85, design.md D2 to D4, D7 and D8; AC-2.1,
AC-2.2, AC-2.4, AC-3.4, AC-4.1, AC-5.2).

What is pinned, on each copy:

- the two copies, ``github_api/commands/_ci_contract.py`` and ``gitlab_api/commands/_ci_contract.py``, are
  byte-identical, and neither imports either wrapper package or anything relative (D2; AC-2.1's identity half);
- the exit codes D2 names are the exit table: ``EXIT_OK`` 0, ``EXIT_HOST_FAILURE`` 1, ``EXIT_USAGE`` 2,
  ``EXIT_UNSUPPORTED`` 5, ``EXIT_NO_HIT`` 10 (AC-2.4);
- on a fresh parser per verb (D4; AC-2.1, AC-4.1): ``add_run_filter_arguments(parser=...)`` adds the eight run
  filters, ``add_runs_arguments(parser=...)`` them and ``--limit``, and ``add_grep_arguments(parser=...)`` the
  positionals ``PATTERN`` and ``RUN_ID ...``, the run filters, ``--job``, ``--step``, ``--failed-only``, ``--context``
  and the four bounds ``--max-runs``, ``--max-jobs``, ``--max-hits`` and ``--max-bytes``; no other option but ``-h``;
  each read as D4's default when not given and as given when given; ``--status`` and ``--event`` take exactly D3's
  vocabulary names;
- the refusals while parsing, exit 2 with standard error naming the argument (D4; AC-2.4): a limit or bound of 0, a
  ``--context`` below 0, a created time ``datetime.fromisoformat`` rejects, a ``--sha`` that is not a full commit SHA,
  an uncompilable ``PATTERN``, ``--job`` or ``--step``, a run id that is not an integer, no ``PATTERN`` and an unknown
  option; and D4's type functions ``positive_count``, ``context_count``, ``regex``, ``instant`` and ``full_sha``, each
  the ``type`` of an option of a parser of this module's own: integers from one, integers from zero, a compiled ``re``
  pattern, an aware instant, ``Z`` read as ``+00:00``, a time without an offset as UTC and a date as its midnight, and
  a SHA of 40 or 64 hexadecimal digits in lower case (``.claude/specs/ci-runs-full-sha/change.md``);
- a short ``--sha`` through each entry script's ``main`` exits 2 with a message naming ``--sha`` and a full commit SHA,
  and neither fake host records a request (``.claude/specs/ci-runs-full-sha/change.md`` AC-2);
- D7's shared normalisation, by examples (AC-3.4): ``split_log(text=...)`` gives the lines of a log split at each LF,
  a final LF opening no line, one trailing CR removed from each line and then a byte-order mark from the start of the
  first, a CR inside a line kept; ``strip_ansi(text=...)`` removes each ``ESC [ parameters intermediates final``
  sequence and keeps text that holds no escape;
- AC-5.2's parser test (AC-2.1, AC-4.1): the ``ci runs`` and ``ci grep`` parsers of both entry scripts,
  ``src/payload/scripts/github_wrapper.py`` (``_build_parser``) and ``src/payload/scripts/gitlab_wrapper.py``
  (``build_parser``), take the same option strings and the same positionals in the same order, each argument with the
  same dest, default, ``nargs``, choices and required flag; and on each, every argument, the four bounds included,
  reads as D4's default;
- AC-5.2's cross-forge case (AC-2.2): the same argv through each entry script's ``main`` on equivalent fakes,
  ``FakeGitHub`` and ``FakeGitLab``, each forge inside its own ``monkeypatch.context()`` since both fakes patch urllib:
  one run, its three jobs a passing one, a failing one whose step (GitLab: section) ``run_tests`` holds one failing
  line, and one whose log answers 404. For ``ci runs`` and ``ci grep`` the two documents' keys are equal at every
  level (in D8's order), the runs' status and event values are equal and vocabulary names, ``hits`` and
  ``unretrievable`` hold one entry each on both forges, and the exit codes are equal. GitLab's answers are queued in
  D5's and D6's request order (``FakeGitLab.script_next``), each recorded request's path checked against the answer it
  was meant for, since the order of a query's pairs is the adapter's own.

A copy is loaded by path from inside each test body (``_load_by_path``), registered in ``sys.modules`` under its own
key before it runs, as ``test/test_forge_gitlab_layout.py`` loads its layout module, so while a copy is not written
every test fails on the assertion naming it, never the collection. The fake hosts (``github_wrapper_fixtures.py``,
``gitlab_wrapper_fixtures.py``) and the entry scripts are loaded by path inside the test bodies too, so while an entry
script has no ``ci`` group its tests fail on the assertion naming the missing subcommand or document. Every name,
option string, default, vocabulary name and expected value is this module's own literal, never read from the module
under test. Like every suite under
``src/payload/test/``, this module is pytest-only (cross-wrapper decision X1): the Hypothesis properties of
``split_log``, ``strip_ansi`` and the matcher ``search_lines`` on both copies (AC-3.1, AC-3.4, AC-3.5) are
``test/test_github_api_ci_properties.py``'s, a module of this repository's own suite that no project installs.

Run: ``python scripts/run_tests.py src/payload/test/test_github_api_ci_contract.py`` (no network).
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlsplit

import pytest

PAYLOAD_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_DIR / "scripts"
COMMANDS = "commands"
CONTRACT_FILE = "_ci_contract.py"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
#: The two wrapper packages, neither of which the contract may import (D2): each project installs only one.
OWN_PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)
MODULE_SEPARATOR = "."
SOURCE_ENCODING = "utf-8"


@dataclass(frozen=True)
class ContractCopy:
    """One copy of the contract: its file and the fixed ``sys.modules`` key it is loaded under by path."""

    path: Path
    module: str


GITHUB_COPY = ContractCopy(
    path=SCRIPTS_DIR / GITHUB_PACKAGE / COMMANDS / CONTRACT_FILE, module="github_ci_contract_under_test"
)
GITLAB_COPY = ContractCopy(
    path=SCRIPTS_DIR / GITLAB_PACKAGE / COMMANDS / CONTRACT_FILE, module="gitlab_ci_contract_under_test"
)
CONTRACT_COPIES = (GITHUB_COPY, GITLAB_COPY)
ON_EACH_COPY = pytest.mark.parametrize(argnames="contract_copy", argvalues=CONTRACT_COPIES, ids=OWN_PACKAGES)

# The names D2 and D4 give the contract's members.
ADD_RUN_FILTER_ARGUMENTS = "add_run_filter_arguments"
ADD_RUNS_ARGUMENTS = "add_runs_arguments"
ADD_GREP_ARGUMENTS = "add_grep_arguments"
POSITIVE_COUNT = "positive_count"
CONTEXT_COUNT = "context_count"
REGEX = "regex"
INSTANT = "instant"
FULL_SHA = "full_sha"
SPLIT_LOG = "split_log"
STRIP_ANSI = "strip_ansi"
#: The exit table (requirements.md glossary; D2's names): 0 ok, 1 host failure, 2 usage, 5 unsupported, 10 no hit.
EXIT_TABLE: Mapping[str, int] = {
    "EXIT_OK": 0,
    "EXIT_HOST_FAILURE": 1,
    "EXIT_USAGE": 2,
    "EXIT_UNSUPPORTED": 5,
    "EXIT_NO_HIT": 10,
}
EXIT_USAGE = 2

# D4's option strings and positionals.
OPTION_WORKFLOW = "--workflow"
OPTION_BRANCH = "--branch"
OPTION_SHA = "--sha"
OPTION_EVENT = "--event"
OPTION_STATUS = "--status"
OPTION_ACTOR = "--actor"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
OPTION_LIMIT = "--limit"
OPTION_JOB = "--job"
OPTION_STEP = "--step"
OPTION_FAILED_ONLY = "--failed-only"
OPTION_CONTEXT = "--context"
OPTION_MAX_RUNS = "--max-runs"
OPTION_MAX_JOBS = "--max-jobs"
OPTION_MAX_HITS = "--max-hits"
OPTION_MAX_BYTES = "--max-bytes"
POSITIONAL_PATTERN = "PATTERN"
POSITIONAL_RUN_ID = "RUN_ID"
#: argparse's own help option, on every parser, which D4 does not list.
HELP_OPTIONS = ["-h", "--help"]
#: How an argument with more than one option string is named here, so such an argument matches no D4 option.
OPTION_JOINER = ", "
RUN_FILTER_OPTIONS = (
    OPTION_WORKFLOW,
    OPTION_BRANCH,
    OPTION_SHA,
    OPTION_EVENT,
    OPTION_STATUS,
    OPTION_ACTOR,
    OPTION_CREATED_FROM,
    OPTION_CREATED_TO,
)

# D4's defaults.
LIMIT_DEFAULT = 10
CONTEXT_DEFAULT = 0
MAX_RUNS_DEFAULT = 1
MAX_JOBS_DEFAULT = 50
MAX_HITS_DEFAULT = 100
MAX_BYTES_DEFAULT = 50000000
RUN_FILTER_DEFAULTS: Mapping[str, Any] = {option: None for option in RUN_FILTER_OPTIONS}
RUNS_DEFAULTS: Mapping[str, Any] = {**RUN_FILTER_DEFAULTS, OPTION_LIMIT: LIMIT_DEFAULT}
#: The one argument ``ci grep`` requires.
GREP_PATTERN = "needle"
GREP_DEFAULTS: Mapping[str, Any] = {
    POSITIONAL_PATTERN: re.compile(pattern=GREP_PATTERN),
    POSITIONAL_RUN_ID: [],
    **RUN_FILTER_DEFAULTS,
    OPTION_JOB: None,
    OPTION_STEP: None,
    OPTION_FAILED_ONLY: False,
    OPTION_CONTEXT: CONTEXT_DEFAULT,
    OPTION_MAX_RUNS: MAX_RUNS_DEFAULT,
    OPTION_MAX_JOBS: MAX_JOBS_DEFAULT,
    OPTION_MAX_HITS: MAX_HITS_DEFAULT,
    OPTION_MAX_BYTES: MAX_BYTES_DEFAULT,
}

# D3's vocabulary names, both tables' rows: the shared names, then each forge's own.
STATUS_NAMES = (
    "queued",
    "in_progress",
    "success",
    "failure",
    "cancelled",
    "skipped",
    "completed",
    "timed_out",
    "action_required",
    "neutral",
    "stale",
    "requested",
    "waiting",
    "pending",
    "startup_failure",
    "created",
    "waiting_for_resource",
    "preparing",
    "waiting_for_callback",
    "canceling",
    "manual",
    "scheduled",
)
EVENT_NAMES = (
    "push",
    "pull_request",
    "schedule",
    "branch_protection_rule",
    "check_run",
    "check_suite",
    "create",
    "delete",
    "deployment",
    "deployment_status",
    "discussion",
    "discussion_comment",
    "fork",
    "gollum",
    "image_version",
    "issue_comment",
    "issues",
    "label",
    "merge_group",
    "milestone",
    "page_build",
    "public",
    "pull_request_review",
    "pull_request_review_comment",
    "pull_request_target",
    "registry_package",
    "release",
    "repository_dispatch",
    "status",
    "watch",
    "workflow_call",
    "workflow_dispatch",
    "workflow_run",
    "unknown",
    "web",
    "trigger",
    "api",
    "external",
    "pipeline",
    "chat",
    "webide",
    "external_pull_request_event",
    "parent_pipeline",
    "ondemand_dast_scan",
    "ondemand_dast_validation",
    "security_orchestration_policy",
    "container_registry_push",
    "duo_workflow",
    "pipeline_execution_policy_schedule",
    "dependency_management_security_update",
)

# Instants as D4 reads them: `Z` as `+00:00`, a time without an offset as UTC, a date as its midnight.
UTC = timezone.utc
INSTANT_AT = datetime(year=2026, month=12, day=19, hour=10, minute=20, second=30, tzinfo=UTC)
MIDNIGHT = datetime(year=2026, month=12, day=19, tzinfo=UTC)
CREATED_FROM_AT = datetime(year=2026, month=12, day=1, hour=8, minute=30, tzinfo=UTC)

# Commit SHAs as `--sha` reads them: in full, a SHA-1's 40 or a SHA-256's 64 hexadecimal digits, in lower case; and a
# short SHA as `git log --oneline` prints one, which no run's head SHA equals.
SHA_1 = "4273cbb5d1e2a0f9c8b7a6e5d4c3b2a1f0e9d8c7"  # pragma: allowlist secret
SHA_256 = f"{SHA_1}0123456789abcdef01234567"  # pragma: allowlist secret
SHORT_SHA = "574b4fc"

#: An ANSI control sequence, removed from argparse's standard error before it is searched (Python 3.14 may colour it).
ANSI_SEQUENCE = re.compile(pattern=r"\x1b\[[0-?]*[ -/]*[@-~]")

# A type function under test is the `type` of this option of a parser of this module's own; `--value=<text>` hands it
# any text, one starting with `-` included.
TYPE_PROG = "type-under-test"
TYPE_OPTION = "--value"


@dataclass(frozen=True)
class Verb:
    """A verb of the ``ci`` group as D4 writes it: the contract helper that adds its arguments, the shortest argv it
    takes, its positionals in order, and what that argv reads each argument as."""

    name: str
    adder: str
    shortest_argv: Tuple[str, ...]
    positionals: Tuple[str, ...]
    defaults: Mapping[str, Any]


VERB_RUNS = Verb(name="runs", adder=ADD_RUNS_ARGUMENTS, shortest_argv=(), positionals=(), defaults=RUNS_DEFAULTS)
VERB_GREP = Verb(
    name="grep",
    adder=ADD_GREP_ARGUMENTS,
    shortest_argv=(GREP_PATTERN,),
    positionals=(POSITIONAL_PATTERN, POSITIONAL_RUN_ID),
    defaults=GREP_DEFAULTS,
)
VERBS = (VERB_RUNS, VERB_GREP)
ON_EACH_VERB = pytest.mark.parametrize(argnames="verb", argvalues=VERBS, ids=[verb.name for verb in VERBS])


@dataclass(frozen=True)
class Reading:
    """An argv of ``verb`` that parses, and what it reads each argument as."""

    label: str
    verb: Verb
    argv: Tuple[str, ...]
    expected: Mapping[str, Any]


READINGS = (
    Reading(
        label="runs-every-option",
        verb=VERB_RUNS,
        argv=(
            *(OPTION_WORKFLOW, "ci.yml", OPTION_BRANCH, "main", OPTION_SHA, SHA_1, OPTION_EVENT, "pull_request"),
            *(OPTION_STATUS, "failure", OPTION_ACTOR, "octocat", OPTION_CREATED_FROM, "2026-12-01T08:30:00Z"),
            *(OPTION_CREATED_TO, "2026-12-19", OPTION_LIMIT, "3"),
        ),
        expected={
            OPTION_WORKFLOW: "ci.yml",
            OPTION_BRANCH: "main",
            OPTION_SHA: SHA_1,
            OPTION_EVENT: "pull_request",
            OPTION_STATUS: "failure",
            OPTION_ACTOR: "octocat",
            OPTION_CREATED_FROM: CREATED_FROM_AT,
            OPTION_CREATED_TO: MIDNIGHT,
            OPTION_LIMIT: 3,
        },
    ),
    Reading(
        label="grep-run-ids-and-scopes",
        verb=VERB_GREP,
        argv=(
            *("Error: .*", "45362306563", "45362306564", OPTION_JOB, "tests", OPTION_STEP, "^run_tests$"),
            *(OPTION_FAILED_ONLY, OPTION_CONTEXT, "2", OPTION_MAX_RUNS, "2", OPTION_MAX_JOBS, "5"),
            *(OPTION_MAX_HITS, "7", OPTION_MAX_BYTES, "1000"),
        ),
        expected={
            **GREP_DEFAULTS,
            POSITIONAL_PATTERN: re.compile(pattern="Error: .*"),
            POSITIONAL_RUN_ID: [45362306563, 45362306564],
            OPTION_JOB: re.compile(pattern="tests"),
            OPTION_STEP: re.compile(pattern="^run_tests$"),
            OPTION_FAILED_ONLY: True,
            OPTION_CONTEXT: 2,
            OPTION_MAX_RUNS: 2,
            OPTION_MAX_JOBS: 5,
            OPTION_MAX_HITS: 7,
            OPTION_MAX_BYTES: 1000,
        },
    ),
    Reading(
        label="grep-run-filters",
        verb=VERB_GREP,
        argv=(
            *(GREP_PATTERN, OPTION_WORKFLOW, "CI", OPTION_BRANCH, "main", OPTION_SHA, SHA_1, OPTION_EVENT, "push"),
            *(OPTION_STATUS, "success", OPTION_ACTOR, "octocat", OPTION_CREATED_FROM, "2026-12-19T12:20:30+02:00"),
            *(OPTION_CREATED_TO, "2026-12-19T10:20:30"),
        ),
        expected={
            **GREP_DEFAULTS,
            OPTION_WORKFLOW: "CI",
            OPTION_BRANCH: "main",
            OPTION_SHA: SHA_1,
            OPTION_EVENT: "push",
            OPTION_STATUS: "success",
            OPTION_ACTOR: "octocat",
            OPTION_CREATED_FROM: INSTANT_AT,
            OPTION_CREATED_TO: INSTANT_AT,
        },
    ),
)


@dataclass(frozen=True)
class Refusal:
    """An argv of ``verb`` that parsing refuses with exit 2, and the argument argparse's message names."""

    label: str
    verb: Verb
    argv: Tuple[str, ...]
    named: str


REFUSALS = (
    Refusal(label="limit-zero", verb=VERB_RUNS, argv=(OPTION_LIMIT, "0"), named=OPTION_LIMIT),
    Refusal(label="limit-negative", verb=VERB_RUNS, argv=(OPTION_LIMIT, "-1"), named=OPTION_LIMIT),
    Refusal(label="limit-not-an-integer", verb=VERB_RUNS, argv=(OPTION_LIMIT, "ten"), named=OPTION_LIMIT),
    Refusal(
        label="created-from-a-word", verb=VERB_RUNS, argv=(OPTION_CREATED_FROM, "yesterday"), named=OPTION_CREATED_FROM
    ),
    Refusal(
        label="created-to-month-13", verb=VERB_RUNS, argv=(OPTION_CREATED_TO, "2026-13-01"), named=OPTION_CREATED_TO
    ),
    Refusal(label="runs-sha-short", verb=VERB_RUNS, argv=(OPTION_SHA, SHORT_SHA), named=OPTION_SHA),
    Refusal(label="runs-sha-a-branch", verb=VERB_RUNS, argv=(OPTION_SHA, "main"), named=OPTION_SHA),
    Refusal(label="runs-unknown-option", verb=VERB_RUNS, argv=("--bogus",), named="--bogus"),
    Refusal(label="max-runs-zero", verb=VERB_GREP, argv=(GREP_PATTERN, OPTION_MAX_RUNS, "0"), named=OPTION_MAX_RUNS),
    Refusal(label="max-jobs-zero", verb=VERB_GREP, argv=(GREP_PATTERN, OPTION_MAX_JOBS, "0"), named=OPTION_MAX_JOBS),
    Refusal(label="max-hits-zero", verb=VERB_GREP, argv=(GREP_PATTERN, OPTION_MAX_HITS, "0"), named=OPTION_MAX_HITS),
    Refusal(label="max-bytes-zero", verb=VERB_GREP, argv=(GREP_PATTERN, OPTION_MAX_BYTES, "0"), named=OPTION_MAX_BYTES),
    Refusal(
        label="context-below-zero", verb=VERB_GREP, argv=(GREP_PATTERN, OPTION_CONTEXT, "-1"), named=OPTION_CONTEXT
    ),
    Refusal(label="pattern-uncompilable", verb=VERB_GREP, argv=("(",), named=POSITIONAL_PATTERN),
    Refusal(label="job-uncompilable", verb=VERB_GREP, argv=(GREP_PATTERN, OPTION_JOB, "["), named=OPTION_JOB),
    Refusal(label="step-uncompilable", verb=VERB_GREP, argv=(GREP_PATTERN, OPTION_STEP, "*"), named=OPTION_STEP),
    Refusal(label="run-id-not-an-integer", verb=VERB_GREP, argv=(GREP_PATTERN, "abc"), named=POSITIONAL_RUN_ID),
    Refusal(
        label="created-from-hour-25",
        verb=VERB_GREP,
        argv=(GREP_PATTERN, OPTION_CREATED_FROM, "2026-12-19T25:00:00"),
        named=OPTION_CREATED_FROM,
    ),
    Refusal(label="grep-sha-short", verb=VERB_GREP, argv=(GREP_PATTERN, OPTION_SHA, SHORT_SHA), named=OPTION_SHA),
    Refusal(label="no-pattern", verb=VERB_GREP, argv=(), named=POSITIONAL_PATTERN),
    Refusal(label="grep-unknown-option", verb=VERB_GREP, argv=(GREP_PATTERN, "--bogus"), named="--bogus"),
)


@dataclass(frozen=True)
class TypedValue:
    """A text a D4 type function reads, and the value it reads it as."""

    label: str
    function: str
    text: str
    expected: Any


TYPED_VALUES = (
    TypedValue(label="positive-count-one", function=POSITIVE_COUNT, text="1", expected=1),
    TypedValue(label="positive-count-large", function=POSITIVE_COUNT, text="50000000", expected=50000000),
    TypedValue(label="context-count-zero", function=CONTEXT_COUNT, text="0", expected=0),
    TypedValue(label="context-count-three", function=CONTEXT_COUNT, text="3", expected=3),
    TypedValue(label="regex-compiled", function=REGEX, text="fail(ed)?", expected=re.compile(pattern="fail(ed)?")),
    TypedValue(label="instant-z-designator", function=INSTANT, text="2026-12-19T10:20:30Z", expected=INSTANT_AT),
    TypedValue(label="instant-utc-offset", function=INSTANT, text="2026-12-19T10:20:30+00:00", expected=INSTANT_AT),
    TypedValue(label="instant-other-offset", function=INSTANT, text="2026-12-19T12:20:30+02:00", expected=INSTANT_AT),
    TypedValue(label="instant-no-offset-is-utc", function=INSTANT, text="2026-12-19T10:20:30", expected=INSTANT_AT),
    TypedValue(label="instant-date-is-midnight", function=INSTANT, text="2026-12-19", expected=MIDNIGHT),
    TypedValue(label="full-sha-1", function=FULL_SHA, text=SHA_1, expected=SHA_1),
    TypedValue(label="full-sha-256", function=FULL_SHA, text=SHA_256, expected=SHA_256),
    TypedValue(label="full-sha-upper-case-read-lower", function=FULL_SHA, text=SHA_1.upper(), expected=SHA_1),
)


@dataclass(frozen=True)
class TypedRefusal:
    """A text a D4 type function refuses, so a parser using it exits 2."""

    label: str
    function: str
    text: str


TYPED_REFUSALS = (
    TypedRefusal(label="positive-count-zero", function=POSITIVE_COUNT, text="0"),
    TypedRefusal(label="positive-count-negative", function=POSITIVE_COUNT, text="-1"),
    TypedRefusal(label="positive-count-word", function=POSITIVE_COUNT, text="one"),
    TypedRefusal(label="positive-count-fraction", function=POSITIVE_COUNT, text="1.5"),
    TypedRefusal(label="context-count-negative", function=CONTEXT_COUNT, text="-1"),
    TypedRefusal(label="context-count-word", function=CONTEXT_COUNT, text="none"),
    TypedRefusal(label="regex-open-group", function=REGEX, text="("),
    TypedRefusal(label="regex-open-set", function=REGEX, text="["),
    TypedRefusal(label="regex-nothing-to-repeat", function=REGEX, text="*"),
    TypedRefusal(label="regex-bad-repeat", function=REGEX, text="a{2,1}"),
    TypedRefusal(label="instant-word", function=INSTANT, text="yesterday"),
    TypedRefusal(label="instant-month-13", function=INSTANT, text="2026-13-01"),
    TypedRefusal(label="instant-hour-25", function=INSTANT, text="2026-12-19T25:00:00"),
    TypedRefusal(label="instant-day-first", function=INSTANT, text="19.12.2026"),
    TypedRefusal(label="instant-empty", function=INSTANT, text=""),
    TypedRefusal(label="full-sha-short", function=FULL_SHA, text=SHORT_SHA),
    TypedRefusal(label="full-sha-39-digits", function=FULL_SHA, text=SHA_1[:-1]),
    TypedRefusal(label="full-sha-41-digits", function=FULL_SHA, text=f"{SHA_1}0"),
    TypedRefusal(label="full-sha-63-digits", function=FULL_SHA, text=SHA_256[:-1]),
    TypedRefusal(label="full-sha-65-digits", function=FULL_SHA, text=f"{SHA_256}0"),
    TypedRefusal(label="full-sha-not-hexadecimal", function=FULL_SHA, text=f"{SHA_1[:-1]}g"),
    TypedRefusal(label="full-sha-surrounding-space", function=FULL_SHA, text=f" {SHA_1} "),
    TypedRefusal(label="full-sha-a-branch", function=FULL_SHA, text="main"),
    TypedRefusal(label="full-sha-empty", function=FULL_SHA, text=""),
)


@dataclass(frozen=True)
class SplitExample:
    """A log's text and the lines ``split_log`` gives of it (D7)."""

    label: str
    text: str
    lines: Tuple[str, ...]


SPLIT_EXAMPLES = (
    SplitExample(label="final-lf-opens-no-line", text="a\nb\n", lines=("a", "b")),
    SplitExample(label="no-final-lf", text="a\nb", lines=("a", "b")),
    SplitExample(label="crlf", text="a\r\nb\r\n", lines=("a", "b")),
    SplitExample(label="one-trailing-cr-only", text="a\r\r\n", lines=("a\r",)),
    SplitExample(label="cr-inside-a-line-stays", text="a\rb\n", lines=("a\rb",)),
    SplitExample(label="first-line-bom-only", text="\ufeffa\n\ufeffb\n", lines=("a", "\ufeffb")),
    SplitExample(label="bom-then-cr", text="\ufeff\r\n", lines=("",)),
    SplitExample(label="one-empty-line", text="\n", lines=("",)),
    SplitExample(label="empty-last-line", text="a\n\n", lines=("a", "")),
    SplitExample(
        label="github-log-head",
        text="\ufeff2026-11-24T09:08:15.1697433Z Current runner version: '2.329.0'\r\n2026-11-24T09:08:15.1Z x\r\n",
        lines=("2026-11-24T09:08:15.1697433Z Current runner version: '2.329.0'", "2026-11-24T09:08:15.1Z x"),
    ),
)


@dataclass(frozen=True)
class AnsiExample:
    """A text and what ``strip_ansi`` leaves of it (D7)."""

    label: str
    text: str
    stripped: str


ANSI_EXAMPLES = (
    AnsiExample(label="colour-and-reset", text="\x1b[31mred\x1b[0m", stripped="red"),
    AnsiExample(label="two-parameters-and-bare-reset", text="\x1b[1;32mok\x1b[m", stripped="ok"),
    AnsiExample(label="erase-in-line", text="\x1b[0K", stripped=""),
    AnsiExample(label="private-parameter", text="a\x1b[?25lb", stripped="ab"),
    AnsiExample(label="intermediate-byte", text="x\x1b[ q", stripped="x"),
    AnsiExample(label="no-escape-kept", text="[31m kept", stripped="[31m kept"),
)


def _load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"the contract copy {path.relative_to(PAYLOAD_DIR).as_posix()} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _contract(*, contract_copy: ContractCopy) -> ModuleType:
    """The contract copy ``contract_copy``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=contract_copy.path, name=contract_copy.module)


def _named(*, contract: ModuleType, name: str) -> Any:
    """The member ``name`` of ``contract``; one it does not define fails the calling test on this assertion."""
    member = getattr(contract, name, None)
    assert member is not None, f"{Path(str(contract.__file__)).relative_to(PAYLOAD_DIR).as_posix()} defines no {name}"
    return member


def _verb_parser(*, contract: ModuleType, verb: Verb) -> argparse.ArgumentParser:
    """A fresh parser holding what ``verb``'s contract helper adds to it."""
    parser = argparse.ArgumentParser(prog=f"ci {verb.name}")
    _named(contract=contract, name=verb.adder)(parser=parser)
    return parser


def _arguments(*, parser: argparse.ArgumentParser) -> List[argparse.Action]:
    """The arguments of ``parser`` but argparse's own ``-h``/``--help``."""
    return [action for action in parser._actions if action.option_strings != HELP_OPTIONS]


def _argument_name(*, action: argparse.Action) -> str:
    """How D4 writes an argument: an option by its option strings, a positional by its metavar (its dest when it has
    none), as argparse's usage line names it."""
    if action.option_strings:
        return OPTION_JOINER.join(action.option_strings)
    return str(action.metavar if action.metavar is not None else action.dest)


def _parsed(*, parser: argparse.ArgumentParser, argv: Sequence[str]) -> Dict[str, Any]:
    """What parsing ``argv`` reads each argument of ``parser`` as, by the argument's name (``_argument_name``)."""
    try:
        namespace = parser.parse_args(args=list(argv))
    except SystemExit as exc:
        raise AssertionError(f"`{parser.prog} {' '.join(argv)}` is refused with exit {exc.code}") from exc
    return {_argument_name(action=action): getattr(namespace, action.dest) for action in _arguments(parser=parser)}


def _refusal_code(*, parser: argparse.ArgumentParser, argv: Sequence[str]) -> Optional[object]:
    """The code of the ``SystemExit`` parsing ``argv`` raises; ``None`` when ``argv`` parses."""
    try:
        parser.parse_args(args=list(argv))
    except SystemExit as exc:
        return exc.code
    return None


def _typed_parser(*, convert: Callable[[str], Any]) -> argparse.ArgumentParser:
    """A parser of this module's own whose one option ``--value`` has ``convert`` as its ``type``."""
    parser = argparse.ArgumentParser(prog=TYPE_PROG)
    parser.add_argument(TYPE_OPTION, type=convert)
    return parser


def _own_package_imports(*, tree: ast.Module) -> List[str]:
    """Each import in ``tree`` of ``github_api`` or ``gitlab_api`` (as the first dotted part), and each relative
    import, by its line."""
    found = []
    for node in ast.walk(node=tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            found.append(f"line {node.lineno}: a relative import")
            continue
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or ""]
        else:
            continue
        found += [
            f"line {node.lineno}: {module}"
            for module in modules
            if module.split(sep=MODULE_SEPARATOR)[0] in OWN_PACKAGES
        ]
    return found


def test_the_two_contract_copies_are_one_text() -> None:
    """AC-2.1's identity half (D2): both packages ship the contract, byte for byte the same file."""
    for contract_copy in CONTRACT_COPIES:
        assert contract_copy.path.is_file(), (
            f"the contract copy {contract_copy.path.relative_to(PAYLOAD_DIR).as_posix()} does not exist"
        )
    assert GITHUB_COPY.path.read_bytes() == GITLAB_COPY.path.read_bytes(), (
        f"{GITHUB_COPY.path.relative_to(PAYLOAD_DIR).as_posix()} and "
        f"{GITLAB_COPY.path.relative_to(PAYLOAD_DIR).as_posix()} differ; they are one text"
    )


@ON_EACH_COPY
def test_a_contract_copy_imports_neither_package(contract_copy: ContractCopy) -> None:
    """D2: the contract imports only the standard library and nothing of its own package, so one text serves both
    packages, of which a project installs only one."""
    assert contract_copy.path.is_file(), (
        f"the contract copy {contract_copy.path.relative_to(PAYLOAD_DIR).as_posix()} does not exist"
    )
    tree = ast.parse(source=contract_copy.path.read_text(encoding=SOURCE_ENCODING), filename=str(contract_copy.path))
    found = _own_package_imports(tree=tree)
    assert not found, f"{contract_copy.path.relative_to(PAYLOAD_DIR).as_posix()} imports a wrapper package: {found}"


@ON_EACH_COPY
def test_the_exit_codes_are_the_exit_table(contract_copy: ContractCopy) -> None:
    """AC-2.4 (D2): the five exit codes the verbs exit with, by D2's names."""
    contract = _contract(contract_copy=contract_copy)
    codes = {name: getattr(contract, name, None) for name in EXIT_TABLE}
    assert codes == dict(EXIT_TABLE)


@ON_EACH_COPY
def test_the_run_filters_are_d4s_eight_options(contract_copy: ContractCopy) -> None:
    """AC-2.1 (D4): ``add_run_filter_arguments`` adds exactly the eight run filters, none of them given by default."""
    contract = _contract(contract_copy=contract_copy)
    parser = argparse.ArgumentParser(prog="ci run-filters")
    _named(contract=contract, name=ADD_RUN_FILTER_ARGUMENTS)(parser=parser)
    assert _parsed(parser=parser, argv=()) == dict(RUN_FILTER_DEFAULTS)


@ON_EACH_COPY
@ON_EACH_VERB
def test_a_verb_parser_holds_d4s_arguments_and_defaults(contract_copy: ContractCopy, verb: Verb) -> None:
    """AC-2.1, AC-4.1 (D4): a fresh parser of the verb holds D4's option strings and positionals, the four bounds
    included, and nothing else but ``-h``; each argument not given reads as D4's default."""
    parser = _verb_parser(contract=_contract(contract_copy=contract_copy), verb=verb)
    positionals = [_argument_name(action=action) for action in _arguments(parser=parser) if not action.option_strings]
    assert positionals == list(verb.positionals), f"`ci {verb.name}` takes the positionals {positionals}"
    assert _parsed(parser=parser, argv=verb.shortest_argv) == dict(verb.defaults)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="reading", argvalues=READINGS, ids=[reading.label for reading in READINGS])
def test_every_option_is_read_as_given(contract_copy: ContractCopy, reading: Reading) -> None:
    """AC-2.1 (D4): every option given is read as given: names and texts as written, the counts as integers, run ids
    as integers in the order given, the regular expressions compiled, the created ends as instants."""
    parser = _verb_parser(contract=_contract(contract_copy=contract_copy), verb=reading.verb)
    assert _parsed(parser=parser, argv=reading.argv) == dict(reading.expected)


@ON_EACH_COPY
@ON_EACH_VERB
def test_status_and_event_take_exactly_the_vocabulary_names(contract_copy: ContractCopy, verb: Verb) -> None:
    """AC-2.1 (D3, D4): ``--status`` and ``--event`` take exactly D3's vocabulary names as their choices."""
    parser = _verb_parser(contract=_contract(contract_copy=contract_copy), verb=verb)
    choices = {_argument_name(action=action): action.choices for action in _arguments(parser=parser)}
    for option, names in ((OPTION_STATUS, STATUS_NAMES), (OPTION_EVENT, EVENT_NAMES)):
        offered = choices.get(option)
        assert offered is not None, f"`ci {verb.name}` {option} takes any value, not D3's names"
        offered_names = sorted(offered)
        assert offered_names == sorted(names), (
            f"`ci {verb.name}` {option} offers {sorted(set(offered_names) - set(names))} beyond D3's names and "
            f"misses {sorted(set(names) - set(offered_names))}"
        )


#: The contract's members the next test reads, by their D2/D3 names.
VOCABULARY_MEMBERS = ((OPTION_STATUS, "STATUS_VOCABULARY"), (OPTION_EVENT, "EVENT_VOCABULARY"))
FORGE_MEMBER = "Forge"
USAGE_ERROR_MEMBER = "CiUsageError"
NOT_A_NAME = "not-a-vocabulary-name"


@ON_EACH_COPY
def test_a_name_outside_the_vocabulary_is_a_usage_error(contract_copy: ContractCopy) -> None:
    """AC-2.4 (D3): ``Vocabulary.forge_value`` of a name outside its table raises ``CiUsageError`` (exit 2) on either
    forge, its message naming the option and the name, as a caller that bypasses argparse's ``choices`` meets it."""
    contract = _contract(contract_copy=contract_copy)
    usage_error = _named(contract=contract, name=USAGE_ERROR_MEMBER)
    for option, member in VOCABULARY_MEMBERS:
        vocabulary = _named(contract=contract, name=member)
        for forge in _named(contract=contract, name=FORGE_MEMBER):
            with pytest.raises(usage_error) as raised:
                vocabulary.forge_value(name=NOT_A_NAME, forge=forge)
            assert raised.value.exit_code == EXIT_USAGE
            assert option in str(raised.value) and NOT_A_NAME in str(raised.value), str(raised.value)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="refusal", argvalues=REFUSALS, ids=[refusal.label for refusal in REFUSALS])
def test_a_malformed_argument_exits_2(
    contract_copy: ContractCopy, refusal: Refusal, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.4 (D4): a malformed argument is refused while parsing, before any credential is read or request sent:
    exit 2, argparse's message naming the argument."""
    parser = _verb_parser(contract=_contract(contract_copy=contract_copy), verb=refusal.verb)
    code = _refusal_code(parser=parser, argv=refusal.argv)
    stderr = ANSI_SEQUENCE.sub(repl="", string=capsys.readouterr().err)
    assert code == EXIT_USAGE, f"`ci {refusal.verb.name} {' '.join(refusal.argv)}` exits {code}, not {EXIT_USAGE}"
    assert refusal.named in stderr, f"the refusal does not name {refusal.named}:\n{stderr}"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="typed", argvalues=TYPED_VALUES, ids=[typed.label for typed in TYPED_VALUES])
def test_a_type_function_reads_its_value(contract_copy: ContractCopy, typed: TypedValue) -> None:
    """AC-2.4 (D4): ``positive_count`` and ``context_count`` read integers, ``regex`` a compiled pattern, ``instant``
    an aware instant: ``Z`` as ``+00:00``, a time without an offset as UTC, a date as its midnight; ``full_sha`` a SHA
    of 40 or 64 hexadecimal digits, in lower case (``.claude/specs/ci-runs-full-sha/change.md`` AC-1)."""
    convert = _named(contract=_contract(contract_copy=contract_copy), name=typed.function)
    parser = _typed_parser(convert=convert)
    value = _parsed(parser=parser, argv=(f"{TYPE_OPTION}={typed.text}",))[TYPE_OPTION]
    assert value == typed.expected, f"{typed.function} reads {typed.text!r} as {value!r}, not {typed.expected!r}"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="typed", argvalues=TYPED_REFUSALS, ids=[typed.label for typed in TYPED_REFUSALS])
def test_a_type_function_refuses_a_malformed_value(
    contract_copy: ContractCopy, typed: TypedRefusal, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.4 (D4): a count below its floor or not an integer, an uncompilable pattern, a time
    ``datetime.fromisoformat`` rejects, and a text that is not 40 or 64 hexadecimal digits alone
    (``.claude/specs/ci-runs-full-sha/change.md`` AC-2) are usage errors: the parser using the function exits 2."""
    convert = _named(contract=_contract(contract_copy=contract_copy), name=typed.function)
    code = _refusal_code(parser=_typed_parser(convert=convert), argv=(f"{TYPE_OPTION}={typed.text}",))
    capsys.readouterr()
    assert code == EXIT_USAGE, f"a parser with {typed.function} reads {typed.text!r} (exit {code}), not exit 2"


@ON_EACH_COPY
@pytest.mark.parametrize(
    argnames="example", argvalues=SPLIT_EXAMPLES, ids=[example.label for example in SPLIT_EXAMPLES]
)
def test_split_log_gives_the_normalised_lf_lines(contract_copy: ContractCopy, example: SplitExample) -> None:
    """AC-3.4 (D7): the log split at each LF, a final LF opening no line, each line's one trailing CR and then the
    first line's byte-order mark removed; a CR inside a line stays."""
    split_log = _named(contract=_contract(contract_copy=contract_copy), name=SPLIT_LOG)
    assert list(split_log(text=example.text)) == list(example.lines)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=ANSI_EXAMPLES, ids=[example.label for example in ANSI_EXAMPLES])
def test_strip_ansi_removes_the_control_sequences(contract_copy: ContractCopy, example: AnsiExample) -> None:
    """AC-3.4 (D7): ``strip_ansi`` removes each ``ESC [ parameters intermediates final`` sequence."""
    strip_ansi = _named(contract=_contract(contract_copy=contract_copy), name=STRIP_ANSI)
    assert strip_ansi(text=example.text) == example.stripped


# --- AC-5.2 on both entry scripts: their parsers (AC-2.1, AC-4.1) and their documents (AC-2.2) -----------------------

TEST_DIR = Path(__file__).resolve().parent
GITHUB_FIXTURES_FILE = TEST_DIR / "github_wrapper_fixtures.py"
GITHUB_FIXTURES_MODULE = "github_wrapper_fixtures"
GITLAB_FIXTURES_FILE = TEST_DIR / "gitlab_wrapper_fixtures.py"
GITLAB_FIXTURES_MODULE = "gitlab_wrapper_fixtures"
GITHUB_ENTRY_SCRIPT = SCRIPTS_DIR / "github_wrapper.py"
GITLAB_ENTRY_SCRIPT = SCRIPTS_DIR / "gitlab_wrapper.py"
GITHUB_WRAPPER_MODULE = "github_wrapper_ci_contract_under_test"
GITLAB_WRAPPER_MODULE = "gitlab_wrapper_ci_contract_under_test"
#: What each entry script builds its whole parser with.
GITHUB_BUILD_PARSER = "_build_parser"
GITLAB_BUILD_PARSER = "build_parser"
ENTRY_MAIN = "main"
#: How a failure message names each forge.
GITHUB = "GitHub"
GITLAB = "GitLab"
#: The group both entry scripts add the two verbs to (D1).
CI_GROUP = "ci"
SPELLING_SEPARATOR = " "
DIFFERENCE_SEPARATOR = "; "

# D8's keys the cross-forge oracle reads.
KEY_RUNS = "runs"
KEY_STATUS = "status"
KEY_EVENT = "event"
KEY_HITS = "hits"
KEY_UNRETRIEVABLE = "unretrievable"

# The fields of the forge items the fakes serve, as D5 and D7 read them (docs.github.com "List workflow runs for a
# repository" and "List jobs for a workflow run"; GitLab rest/verify.md "List project pipelines" and "List all jobs by
# pipeline"), and of GitLab's error body.
FIELD_ID = "id"
FIELD_NAME = "name"
FIELD_STATUS = "status"
FIELD_CONCLUSION = "conclusion"
FIELD_NUMBER = "number"
FIELD_STARTED_AT = "started_at"
FIELD_COMPLETED_AT = "completed_at"
FIELD_STEPS = "steps"
FIELD_HEAD_BRANCH = "head_branch"
FIELD_HEAD_SHA = "head_sha"
FIELD_EVENT = "event"
FIELD_CREATED_AT = "created_at"
FIELD_HTML_URL = "html_url"
FIELD_REF = "ref"
FIELD_SHA = "sha"
FIELD_SOURCE = "source"
FIELD_WEB_URL = "web_url"
FIELD_STAGE = "stage"
FIELD_MESSAGE = "message"
# The keys of config/gitlab.json the GitLab entry script reads (gitlab_wrapper.py "Credentials").
CONFIG_HOSTNAME = "hostname"
CONFIG_PROJECT_ID = "project_id"
CONFIG_TOKEN = "token"  # a config key name, not a secret
GITLAB_TOKEN = "glpat-ci-contract-test"  # pragma: allowlist secret

# AC-5.2's equivalent fakes: on each forge one run of the `CI` workflow on `main`, pushed, that failed; its three jobs
# alike on both forges, with the same ids and names.
RUN_ID = 5150
WORKFLOW_NAME = "CI"
BRANCH = "main"
HEAD_SHA = "4273cbbd" * 5  # a full commit SHA: 40 hex characters
EVENT_PUSH = "push"  # the push event's value on both forges (D3)
GITHUB_COMPLETED = "completed"
GITHUB_SUCCESS = "success"
GITHUB_FAILURE = "failure"
GITLAB_SUCCESS = "success"
GITLAB_FAILED = "failed"
GITLAB_STAGE = "test"
JOB_STARTED_AT = "2026-12-19T10:00:00Z"
JOB_COMPLETED_AT = "2026-12-19T10:00:08Z"
#: The step (GitLab: the outermost section) that holds the failing line.
STEP_RUN_TESTS = "run_tests"
FAILING_LINE = "FAILED test/test_parser.py::test_empty_file - AssertionError"
#: What `ci grep` searches for: the failing line only, on both forges (the pattern is case-sensitive).
CROSS_FORGE_PATTERN = "FAILED"
LOG_ENCODING = "utf-8"
# The jobs' logs: GitHub's, each line after its UTC timestamp, the first one after a byte-order mark; GitLab's, the
# failing one's lines inside a `run_tests` section (D7).
GITHUB_PASSING_LOG = "2026-12-19T10:00:01.0000000Z $ ruff check .\n2026-12-19T10:00:02.0000000Z All checks passed!\n"
GITHUB_FAILING_LOG = (
    "\ufeff2026-12-19T10:00:05.0000000Z ##[group]Run python scripts/run_tests.py\n"
    f"2026-12-19T10:00:06.0000000Z {FAILING_LINE}\n"
    "2026-12-19T10:00:07.0000000Z ##[error]Process completed with exit code 1.\n"
)
GITLAB_PASSING_LOG = "$ ruff check .\nAll checks passed!\n"
GITLAB_FAILING_LOG = (
    f"\x1b[0Ksection_start:1766138405:{STEP_RUN_TESTS}\r\x1b[0K$ python scripts/run_tests.py\n"
    f"{FAILING_LINE}\n"
    f"\x1b[0Ksection_end:1766138407:{STEP_RUN_TESTS}\r\x1b[0K\n"
    "ERROR: Job failed: exit code 1\n"
)

#: The same argv on both forges, one per verb.
RUNS_ARGV = (CI_GROUP, VERB_RUNS.name)
GREP_ARGV = (CI_GROUP, VERB_GREP.name, CROSS_FORGE_PATTERN)
#: Each verb given a short `--sha`, the same argv on both forges (.claude/specs/ci-runs-full-sha/change.md AC-2).
SHORT_SHA_ARGVS = ((*RUNS_ARGV, OPTION_SHA, SHORT_SHA), (*GREP_ARGV, OPTION_SHA, SHORT_SHA))
#: What the refusal of a short `--sha` says is required.
FULL_SHA_REQUIRED = "full commit SHA"


def _github_step(*, number: int, name: str, conclusion: str, started_at: str, completed_at: str) -> Dict[str, Any]:
    """A step of a GitHub job as the jobs listing gives it, with the times D7's attribution reads."""
    return {
        FIELD_NUMBER: number,
        FIELD_NAME: name,
        FIELD_STATUS: GITHUB_COMPLETED,
        FIELD_CONCLUSION: conclusion,
        FIELD_STARTED_AT: started_at,
        FIELD_COMPLETED_AT: completed_at,
    }


@dataclass(frozen=True)
class FakeJob:
    """One job of AC-5.2's run, alike on both forges: its id and name, its GitHub conclusion and GitLab status, its
    GitHub steps in ``number`` order, and its log on each forge, ``None`` for a log whose request answers 404."""

    job_id: int
    name: str
    github_conclusion: str
    gitlab_status: str
    github_steps: Tuple[Mapping[str, Any], ...]
    github_log: Optional[str]
    gitlab_log: Optional[str]


PASSING_JOB = FakeJob(
    job_id=7001,
    name="lint",
    github_conclusion=GITHUB_SUCCESS,
    gitlab_status=GITLAB_SUCCESS,
    github_steps=(
        _github_step(
            number=1,
            name="ruff",
            conclusion=GITHUB_SUCCESS,
            started_at="2026-12-19T10:00:01Z",
            completed_at="2026-12-19T10:00:02Z",
        ),
    ),
    github_log=GITHUB_PASSING_LOG,
    gitlab_log=GITLAB_PASSING_LOG,
)
FAILING_JOB = FakeJob(
    job_id=7002,
    name="tests",
    github_conclusion=GITHUB_FAILURE,
    gitlab_status=GITLAB_FAILED,
    github_steps=(
        _github_step(
            number=1,
            name="Set up job",
            conclusion=GITHUB_SUCCESS,
            started_at="2026-12-19T10:00:00Z",
            completed_at="2026-12-19T10:00:04Z",
        ),
        _github_step(
            number=2,
            name=STEP_RUN_TESTS,
            conclusion=GITHUB_FAILURE,
            started_at="2026-12-19T10:00:05Z",
            completed_at="2026-12-19T10:00:07Z",
        ),
    ),
    github_log=GITHUB_FAILING_LOG,
    gitlab_log=GITLAB_FAILING_LOG,
)
UNREADABLE_JOB = FakeJob(
    job_id=7003,
    name="e2e",
    github_conclusion=GITHUB_FAILURE,
    gitlab_status=GITLAB_FAILED,
    github_steps=(),
    github_log=None,
    gitlab_log=None,
)
FAKE_JOBS = (PASSING_JOB, FAILING_JOB, UNREADABLE_JOB)

GITHUB_RUN: Mapping[str, Any] = {
    FIELD_ID: RUN_ID,
    FIELD_NAME: WORKFLOW_NAME,
    FIELD_HEAD_BRANCH: BRANCH,
    FIELD_HEAD_SHA: HEAD_SHA,
    FIELD_EVENT: EVENT_PUSH,
    FIELD_STATUS: GITHUB_COMPLETED,
    FIELD_CONCLUSION: GITHUB_FAILURE,
    FIELD_CREATED_AT: "2026-12-19T10:00:00Z",
    FIELD_HTML_URL: f"https://github.com/o/r/actions/runs/{RUN_ID}",
}
GITLAB_PIPELINE: Mapping[str, Any] = {
    FIELD_ID: RUN_ID,
    FIELD_NAME: WORKFLOW_NAME,
    FIELD_REF: BRANCH,
    FIELD_SHA: HEAD_SHA,
    FIELD_SOURCE: EVENT_PUSH,
    FIELD_STATUS: GITLAB_FAILED,
    FIELD_CREATED_AT: "2026-12-19T10:00:00.000Z",
    FIELD_WEB_URL: f"https://gitlab.example.com/group/project/-/pipelines/{RUN_ID}",
}


@dataclass(frozen=True)
class GitLabAnswer:
    """One answer of the GitLab fake, queued with ``FakeGitLab.script_next`` for the next request, and the path of the
    request it answers (D5, D6): the run listing, the run's jobs listing or a job's trace."""

    path: str
    body: Any
    status: int = 200
    headers: Tuple[Tuple[str, str], ...] = ()


GITLAB_PROJECT_ID = 1
GITLAB_PROJECT_PATH = f"/api/v4/projects/{GITLAB_PROJECT_ID}"
GITLAB_TEXT_HEADERS = (("Content-Type", "text/plain; charset=utf-8"),)
HTTP_NOT_FOUND = 404
GITLAB_NOT_FOUND: Mapping[str, Any] = {FIELD_MESSAGE: "404 Not Found"}
METHOD_GET = "GET"


def _gitlab_job_item(*, job: FakeJob) -> Dict[str, Any]:
    """``job`` as GitLab's jobs listing gives it."""
    return {FIELD_ID: job.job_id, FIELD_NAME: job.name, FIELD_STATUS: job.gitlab_status, FIELD_STAGE: GITLAB_STAGE}


def _gitlab_trace_answer(*, job: FakeJob) -> GitLabAnswer:
    """The answer to ``job``'s trace request: its log as text, or 404 with GitLab's error body."""
    path = f"{GITLAB_PROJECT_PATH}/jobs/{job.job_id}/trace"
    if job.gitlab_log is None:
        return GitLabAnswer(path=path, body=GITLAB_NOT_FOUND, status=HTTP_NOT_FOUND)
    return GitLabAnswer(path=path, body=job.gitlab_log, headers=GITLAB_TEXT_HEADERS)


GITLAB_RUNS_ANSWERS = (GitLabAnswer(path=f"{GITLAB_PROJECT_PATH}/pipelines", body=[dict(GITLAB_PIPELINE)]),)
GITLAB_GREP_ANSWERS = (
    *GITLAB_RUNS_ANSWERS,
    GitLabAnswer(
        path=f"{GITLAB_PROJECT_PATH}/pipelines/{RUN_ID}/jobs", body=[_gitlab_job_item(job=job) for job in FAKE_JOBS]
    ),
    *(_gitlab_trace_answer(job=job) for job in FAKE_JOBS),
)


@dataclass(frozen=True)
class ArgumentShape:
    """What AC-2.1 compares of one argument of a verb's parser: where it stores, how many values it takes, its default,
    its choices, whether it is required, and the metavar usage names it by."""

    dest: str
    nargs: Any
    default: Any
    choices: Optional[Tuple[Any, ...]]
    required: bool
    metavar: Any


@dataclass(frozen=True)
class VerbShape:
    """A verb's parser as AC-2.1 compares it: its options by their option strings, its positionals in order."""

    options: Mapping[str, ArgumentShape]
    positionals: Tuple[Tuple[str, ArgumentShape], ...]


@dataclass(frozen=True)
class ForgeRun:
    """One verb run through one entry script's ``main`` on its forge's fake: the forge, the exit code, and the JSON
    document standard output holds."""

    forge: str
    exit_code: Any
    document: Dict[str, Any]


def _fixtures_module(*, path: Path, name: str) -> ModuleType:
    """The fake host module at ``path``, loaded by path as ``name`` (``_load_by_path``), as the wrapper suites load
    it."""
    assert path.is_file(), f"the fake host module {path.relative_to(PAYLOAD_DIR).as_posix()} does not exist"
    return _load_by_path(path=path, name=name)


def _github_fixtures() -> ModuleType:
    """``github_wrapper_fixtures.py``: ``FakeGitHub`` and the helpers that run the GitHub entry script on it."""
    return _fixtures_module(path=GITHUB_FIXTURES_FILE, name=GITHUB_FIXTURES_MODULE)


def _gitlab_fixtures() -> ModuleType:
    """``gitlab_wrapper_fixtures.py``: ``FakeGitLab`` and the helpers that run the GitLab entry script on it."""
    return _fixtures_module(path=GITLAB_FIXTURES_FILE, name=GITLAB_FIXTURES_MODULE)


def _whole_parser(*, wrapper: ModuleType, builder: str, forge: str) -> argparse.ArgumentParser:
    """The parser the entry script ``wrapper`` builds with its function ``builder``."""
    build = getattr(wrapper, builder, None)
    assert callable(build), f"the {forge} entry script defines no {builder}"
    parser = build()
    assert isinstance(parser, argparse.ArgumentParser), f"the {forge} entry script's {builder} built {parser!r}"
    return parser


def _github_entry_parser(*, monkeypatch: pytest.MonkeyPatch) -> argparse.ArgumentParser:
    """The GitHub entry script's parser, the script loaded by path (``load_script``)."""
    wrapper = _github_fixtures().load_script(
        path=GITHUB_ENTRY_SCRIPT, name=GITHUB_WRAPPER_MODULE, monkeypatch=monkeypatch
    )
    return _whole_parser(wrapper=wrapper, builder=GITHUB_BUILD_PARSER, forge=GITHUB)


def _gitlab_entry_parser() -> argparse.ArgumentParser:
    """The GitLab entry script's parser, the script loaded by path (``load_wrapper``)."""
    wrapper = _gitlab_fixtures().load_wrapper(module_name=GITLAB_WRAPPER_MODULE)
    return _whole_parser(wrapper=wrapper, builder=GITLAB_BUILD_PARSER, forge=GITLAB)


def _verb_subparser(*, parser: argparse.ArgumentParser, verb: Verb, forge: str) -> argparse.ArgumentParser:
    """The subparser of ``ci <verb>``, reached one subcommand set at a time from ``parser``, as
    ``test/test_github_wrapper_fork_parity.py`` ``_subparser`` reaches a nested spelling."""
    spelling = (CI_GROUP, verb.name)
    current = parser
    for depth, name in enumerate(spelling):
        sets = [action for action in current._actions if isinstance(action, argparse._SubParsersAction)]
        reached = SPELLING_SEPARATOR.join(spelling[:depth]) or current.prog
        assert len(sets) == 1, f"the {forge} parser of {reached!r} has {len(sets)} subcommand sets, not one"
        named = SPELLING_SEPARATOR.join(spelling[: depth + 1])
        assert name in sets[0].choices, f"the {forge} entry script's parser has no subcommand {named!r}"
        current = sets[0].choices[name]
    return current


def _verb_shape(*, parser: argparse.ArgumentParser) -> VerbShape:
    """What AC-2.1 compares of ``parser``: each option by its option strings, each positional in order by its name
    (``_argument_name``)."""
    options: Dict[str, ArgumentShape] = {}
    positionals: List[Tuple[str, ArgumentShape]] = []
    for action in parser._actions:
        shape = ArgumentShape(
            dest=action.dest,
            nargs=action.nargs,
            default=action.default,
            choices=None if action.choices is None else tuple(action.choices),
            required=action.required,
            metavar=action.metavar,
        )
        if action.option_strings:
            options[_argument_name(action=action)] = shape
        else:
            positionals.append((_argument_name(action=action), shape))
    return VerbShape(options=options, positionals=tuple(positionals))


def _shape_differences(*, github: VerbShape, gitlab: VerbShape) -> List[str]:
    """One line per way the GitLab verb's parser differs from the GitHub one's: the positionals, then each option, in
    GitHub's order and then GitLab's extra ones."""
    found = []
    if github.positionals != gitlab.positionals:
        found.append(f"positionals: {GITHUB} {github.positionals!r}, {GITLAB} {gitlab.positionals!r}")
    keys = [*github.options, *(key for key in gitlab.options if key not in github.options)]
    for key in keys:
        theirs, ours = github.options.get(key), gitlab.options.get(key)
        if theirs != ours:
            found.append(f"{key}: {GITHUB} {theirs!r}, {GITLAB} {ours!r}")
    return found


def _main_exit_code(*, wrapper: ModuleType, argv: Sequence[str]) -> Any:
    """``wrapper.main(argv=argv)``'s exit code: its return value, or the code of the ``SystemExit`` it raised (argparse
    exits 2 on a usage error, such as a subcommand the parser does not have)."""
    main = getattr(wrapper, ENTRY_MAIN, None)
    assert callable(main), f"{wrapper.__file__} defines no {ENTRY_MAIN}"
    try:
        return main(argv=list(argv))
    except SystemExit as exc:
        return exc.code


def _document(*, forge: str, argv: Sequence[str], exit_code: Any, stdout: str) -> Dict[str, Any]:
    """The one JSON object ``stdout`` holds (D8); anything else fails the calling test on this assertion."""
    try:
        document = json.loads(s=stdout)
    except json.JSONDecodeError:
        raise AssertionError(
            f"{forge}: `{SPELLING_SEPARATOR.join(argv)}` printed no JSON document (exit {exit_code}): {stdout!r}"
        ) from None
    assert isinstance(document, dict), f"{forge}: `{SPELLING_SEPARATOR.join(argv)}` printed {document!r}, not an object"
    return document


def _github_routes(*, fx: ModuleType) -> List[Any]:
    """``FakeGitHub``'s routes for AC-5.2's run: the run listing, the run's jobs (``filter=latest``, D6 step 2), and
    each job's log, its ``302`` to the storage host and the log there, or ``404``."""
    jobs = tuple(
        {
            FIELD_ID: job.job_id,
            FIELD_NAME: job.name,
            FIELD_STATUS: GITHUB_COMPLETED,
            FIELD_CONCLUSION: job.github_conclusion,
            FIELD_STARTED_AT: JOB_STARTED_AT,
            FIELD_COMPLETED_AT: JOB_COMPLETED_AT,
            FIELD_STEPS: [dict(step) for step in job.github_steps],
        }
        for job in FAKE_JOBS
    )
    routes: List[Any] = [
        fx.ListRouteSpec(url=fx.RUNS_PATH, items=(dict(GITHUB_RUN),), item_key=fx.FIELD_WORKFLOW_RUNS),
        fx.ListRouteSpec(
            url=f"{fx.RUNS_PATH}/{RUN_ID}/jobs",
            items=jobs,
            query={fx.QUERY_FILTER: fx.JOBS_FILTER_LATEST},
            item_key=fx.FIELD_JOBS,
        ),
    ]
    for job in FAKE_JOBS:
        if job.github_log is None:
            logs = f"{fx.JOBS_PATH}/{job.job_id}/logs"
            routes.append(fx.StaticRouteSpec(method=METHOD_GET, url=logs, replies=(fx.NOT_FOUND,)))
        else:
            routes.extend(fx.job_log_routes(job_id=job.job_id, log=job.github_log.encode(encoding=LOG_ENCODING)))
    return routes


def _run_on_github(
    *, argv: Sequence[str], root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> ForgeRun:
    """``argv`` through the GitHub entry script's ``main`` on ``FakeGitHub`` holding ``_github_routes``, in a project
    under ``root``, inside a ``monkeypatch.context()`` of its own; every request it sent was routed."""
    fx = _github_fixtures()
    with monkeypatch.context() as patch:
        fx.refuse_connections(monkeypatch=patch)
        host = fx.enter_project(project=fx.PROJECT, root=root, monkeypatch=patch, routes=_github_routes(fx=fx))
        wrapper = fx.load_script(path=GITHUB_ENTRY_SCRIPT, name=GITHUB_WRAPPER_MODULE, monkeypatch=patch)
        exit_code = _main_exit_code(wrapper=wrapper, argv=argv)
        stdout = capsys.readouterr().out
        host.assert_every_request_routed()
    document = _document(forge=GITHUB, argv=argv, exit_code=exit_code, stdout=stdout)
    return ForgeRun(forge=GITHUB, exit_code=exit_code, document=document)


def _run_on_gitlab(
    *,
    argv: Sequence[str],
    answers: Sequence[GitLabAnswer],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> ForgeRun:
    """``argv`` through the GitLab entry script's ``main`` on ``FakeGitLab``, ``answers`` queued in order, in a project
    under ``root`` holding ``config/gitlab.json``, inside a ``monkeypatch.context()`` of its own; the requests sent are
    ``GET`` the answers' paths, in order, so each answer reached the request it was meant for."""
    gl = _gitlab_fixtures()
    with monkeypatch.context() as patch:
        gl.install_socket_guard(monkeypatch=patch)
        fake = gl.FakeGitLab().install(monkeypatch=patch)
        for answer in answers:
            fake.script_next(status=answer.status, headers=answer.headers, body=answer.body)
        config = {CONFIG_HOSTNAME: gl.HOST, CONFIG_PROJECT_ID: GITLAB_PROJECT_ID, CONFIG_TOKEN: GITLAB_TOKEN}
        gl.write_config(root=root, config=config)
        patch.chdir(root)
        exit_code = _main_exit_code(wrapper=gl.load_wrapper(module_name=GITLAB_WRAPPER_MODULE), argv=argv)
        stdout = capsys.readouterr().out
    document = _document(forge=GITLAB, argv=argv, exit_code=exit_code, stdout=stdout)
    sent = [(request.method, urlsplit(request.url).path) for request in fake.requests]
    expected = [(METHOD_GET, answer.path) for answer in answers]
    assert sent == expected, f"{GITLAB}: `{SPELLING_SEPARATOR.join(argv)}` sent {sent}, not D5's and D6's {expected}"
    return ForgeRun(forge=GITLAB, exit_code=exit_code, document=document)


def _key_skeleton(*, value: Any) -> Any:
    """The keys of ``value`` at every level: an object as its keys in order, each with its value's skeleton; an array
    as its items' skeletons; any other value as ``None``."""
    if isinstance(value, dict):
        return [(key, _key_skeleton(value=item)) for key, item in value.items()]
    if isinstance(value, list):
        return [_key_skeleton(value=item) for item in value]
    return None


def _entries(*, run: ForgeRun, key: str) -> List[Any]:
    """The array under ``key`` in ``run``'s document; another value fails the calling test on this assertion."""
    entries = run.document.get(key)
    assert isinstance(entries, list), f"{run.forge}: the document holds no {key!r} array: {run.document!r}"
    return entries


@ON_EACH_VERB
def test_both_entry_scripts_build_the_same_verb_parser(verb: Verb, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.1, AC-4.1 (AC-5.2's parser test; D4): both entry scripts' ``ci <verb>`` parsers take the same option strings
    and positionals, each argument with the same dest, default, ``nargs``, choices and required flag; on each, the
    positionals are D4's in order and every argument, the four bounds of ``ci grep`` included, reads as D4's
    default."""
    github = _verb_subparser(parser=_github_entry_parser(monkeypatch=monkeypatch), verb=verb, forge=GITHUB)
    gitlab = _verb_subparser(parser=_gitlab_entry_parser(), verb=verb, forge=GITLAB)
    differences = _shape_differences(github=_verb_shape(parser=github), gitlab=_verb_shape(parser=gitlab))
    assert not differences, (
        f"`ci {verb.name}` differs between the entry scripts: {DIFFERENCE_SEPARATOR.join(differences)}"
    )
    for forge, parser in ((GITHUB, github), (GITLAB, gitlab)):
        positionals = [
            _argument_name(action=action) for action in _arguments(parser=parser) if not action.option_strings
        ]
        assert positionals == list(verb.positionals), f"{forge}: `ci {verb.name}` takes the positionals {positionals}"
        assert _parsed(parser=parser, argv=verb.shortest_argv) == dict(verb.defaults), (
            f"{forge}: `ci {verb.name}` does not read every argument as D4's default"
        )


def test_ci_runs_prints_one_document_on_both_forges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.2, AC-5.2: ``ci runs`` on the equivalent fakes prints, on each forge, one row for the one run; the two
    documents' keys are equal at every level, the rows' status and event values are equal and vocabulary names (D3),
    and the exit codes are equal."""
    github = _run_on_github(argv=RUNS_ARGV, root=tmp_path / GITHUB, monkeypatch=monkeypatch, capsys=capsys)
    gitlab = _run_on_gitlab(
        argv=RUNS_ARGV, answers=GITLAB_RUNS_ANSWERS, root=tmp_path / GITLAB, monkeypatch=monkeypatch, capsys=capsys
    )
    values: Dict[str, List[Tuple[Any, Any]]] = {}
    for run in (github, gitlab):
        rows = _entries(run=run, key=KEY_RUNS)
        assert len(rows) == 1, f"{run.forge}: `ci runs` printed {len(rows)} rows of the one run the fake holds"
        assert all(isinstance(row, dict) for row in rows), f"{run.forge}: a row is not an object: {rows!r}"
        values[run.forge] = [(row.get(KEY_STATUS), row.get(KEY_EVENT)) for row in rows]
    assert _key_skeleton(value=github.document) == _key_skeleton(value=gitlab.document), (
        f"the `ci runs` documents' keys differ: {GITHUB} {github.document!r}, {GITLAB} {gitlab.document!r}"
    )
    assert values[GITHUB] == values[GITLAB], f"the status and event values differ between the forges: {values}"
    for status, event in values[GITHUB]:
        assert status in STATUS_NAMES, f"the printed status {status!r} is not a vocabulary name"
        assert event in EVENT_NAMES, f"the printed event {event!r} is not a vocabulary name"
    assert github.exit_code == gitlab.exit_code, (
        f"`ci runs` exits {github.exit_code} on {GITHUB}, {gitlab.exit_code} on {GITLAB}"
    )


def test_ci_grep_prints_one_document_on_both_forges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.2, AC-5.2: ``ci grep`` with the same pattern on the equivalent fakes (the newest run; its passing job, its
    failing job whose ``run_tests`` step holds the one failing line, and its job whose log answers 404) prints, on each
    forge, one hit and one unretrievable entry; the two documents' keys are equal at every level, and the exit codes
    are equal."""
    github = _run_on_github(argv=GREP_ARGV, root=tmp_path / GITHUB, monkeypatch=monkeypatch, capsys=capsys)
    gitlab = _run_on_gitlab(
        argv=GREP_ARGV, answers=GITLAB_GREP_ANSWERS, root=tmp_path / GITLAB, monkeypatch=monkeypatch, capsys=capsys
    )
    for run in (github, gitlab):
        for key in (KEY_HITS, KEY_UNRETRIEVABLE):
            entries = _entries(run=run, key=key)
            assert len(entries) == 1, f"{run.forge}: `ci grep` {key} holds {entries!r}, not the fake's one entry"
    assert _key_skeleton(value=github.document) == _key_skeleton(value=gitlab.document), (
        f"the `ci grep` documents' keys differ: {GITHUB} {github.document!r}, {GITLAB} {gitlab.document!r}"
    )
    assert github.exit_code == gitlab.exit_code, (
        f"`ci grep` exits {github.exit_code} on {GITHUB}, {gitlab.exit_code} on {GITLAB}"
    )


@dataclass(frozen=True)
class Refused:
    """One argv through one entry script's ``main`` that is meant to be refused while parsing: the forge, the exit
    code, standard error with any ANSI sequence removed, and the ``(method, url)`` of each request the fake recorded."""

    forge: str
    exit_code: Any
    stderr: str
    sent: List[Tuple[str, str]]


def _refused_on_github(
    *, argv: Sequence[str], root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Refused:
    """``argv`` through the GitHub entry script's ``main`` in a project under ``root`` holding its credentials, on
    ``FakeGitHub`` holding no route, inside a ``monkeypatch.context()`` of its own."""
    fx = _github_fixtures()
    with monkeypatch.context() as patch:
        fx.refuse_connections(monkeypatch=patch)
        host = fx.enter_project(project=fx.PROJECT, root=root, monkeypatch=patch)
        wrapper = fx.load_script(path=GITHUB_ENTRY_SCRIPT, name=GITHUB_WRAPPER_MODULE, monkeypatch=patch)
        exit_code = _main_exit_code(wrapper=wrapper, argv=argv)
        stderr = capsys.readouterr().err
    sent = [(request.method, request.url) for request in host.requests]
    return Refused(forge=GITHUB, exit_code=exit_code, stderr=ANSI_SEQUENCE.sub(repl="", string=stderr), sent=sent)


def _refused_on_gitlab(
    *, argv: Sequence[str], root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Refused:
    """``argv`` through the GitLab entry script's ``main`` in a project under ``root`` holding ``config/gitlab.json``,
    on ``FakeGitLab`` holding no answer (a request raises ``AssertionError`` naming it), inside a
    ``monkeypatch.context()`` of its own."""
    gl = _gitlab_fixtures()
    with monkeypatch.context() as patch:
        gl.install_socket_guard(monkeypatch=patch)
        fake = gl.FakeGitLab().install(monkeypatch=patch)
        config = {CONFIG_HOSTNAME: gl.HOST, CONFIG_PROJECT_ID: GITLAB_PROJECT_ID, CONFIG_TOKEN: GITLAB_TOKEN}
        gl.write_config(root=root, config=config)
        patch.chdir(root)
        exit_code = _main_exit_code(wrapper=gl.load_wrapper(module_name=GITLAB_WRAPPER_MODULE), argv=argv)
        stderr = capsys.readouterr().err
    sent = [(request.method, request.url) for request in fake.requests]
    return Refused(forge=GITLAB, exit_code=exit_code, stderr=ANSI_SEQUENCE.sub(repl="", string=stderr), sent=sent)


@pytest.mark.parametrize(argnames="argv", argvalues=SHORT_SHA_ARGVS, ids=[argv[1] for argv in SHORT_SHA_ARGVS])
def test_a_short_sha_is_refused_before_any_request(
    argv: Tuple[str, ...], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``.claude/specs/ci-runs-full-sha/change.md`` AC-2: a short ``--sha`` through each entry script's ``main``, in a
    project holding its credentials, exits 2 while parsing, standard error naming ``--sha`` and a full commit SHA, and
    neither fake host records a request."""
    refusals = (
        _refused_on_github(argv=argv, root=tmp_path / GITHUB, monkeypatch=monkeypatch, capsys=capsys),
        _refused_on_gitlab(argv=argv, root=tmp_path / GITLAB, monkeypatch=monkeypatch, capsys=capsys),
    )
    spelled = SPELLING_SEPARATOR.join(argv)
    for refused in refusals:
        assert not refused.sent, f"{refused.forge}: `{spelled}` sent {refused.sent}"
        assert refused.exit_code == EXIT_USAGE, f"{refused.forge}: `{spelled}` exits {refused.exit_code}, not 2"
        assert OPTION_SHA in refused.stderr and FULL_SHA_REQUIRED in refused.stderr, (
            f"{refused.forge}: the refusal does not name {OPTION_SHA} and a {FULL_SHA_REQUIRED}:\n{refused.stderr}"
        )
