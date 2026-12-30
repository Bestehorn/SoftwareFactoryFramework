"""Tests for scripts/framework_update_issue.py, the update steps of one clone (issue #93, design D2 to D8; AC-1.2 to
AC-1.5, AC-1.7, AC-2.1, AC-2.2, AC-3.1 to AC-3.6, AC-4.1, AC-4.2, AC-5.2 to AC-5.4, AC-6.1 to AC-6.3, AC-8.1 to
AC-8.3), the operator's verbs and the update run's failure verb that issue #95 adds (its design D1 to D10 and D13's
docstring; AC-1.1 to AC-1.3, AC-2.1 to AC-2.6, AC-3.1 to AC-3.7, AC-5.3 to AC-5.5, AC-6.5, UB-3, UB-7), the previous
release tag, the contract line and the body's contract paragraph that issue #173 adds (its design D2, D3 and D10;
AC-3.2, AC-3.4, AC-4.1, AC-4.2, UB-2 to UB-4), and the hold of the trunk's installer lock that issue #171 adds to
``file`` (its design D2, D3; AC-2.1, UB-1, UB-2, UB-4).

Loading: every row loads ``src/payload/scripts/framework_update_issue.py`` by path inside the test function, after
asserting that the file is one (``load_script``), under a name of its own that ``sys.modules`` holds until the test
ends (``dataclasses`` reads a class's module from there), and reads each name the change adds only after an
``assert hasattr`` naming it; a missing script fails each row on that assertion, never at collection. The script
imports ``framework_update_check``, ``framework_settings`` and ``suite_semaphore`` from its own directory (design D2);
a row reaches them through the script's attributes of those names.

Seams (design D2 names the classes, and no seam through which a step receives its forge):
- ``main(argv=...)`` runs one step from the working directory, the project root, and returns its exit status. It
  builds the step's forge by calling the module attribute ``make_forge`` with keyword arguments; the step rows replace
  that attribute with a function returning ``FakeForge``. The D2 forge-choice rows run the real ``make_forge`` from a
  copy of the script and its three siblings in a directory holding the wrappers each row names.
- ``UpdateForge``, ``GitHubUpdateForge(runner=...)`` and ``GitLabUpdateForge(runner=...)``: one keyword-only method
  per row of the D2 operation table: ``list_issues(label, state)``, ``read_issue(number)``,
  ``create_issue(title, body, labels)`` (the number created), ``comment_issue(number, body)``,
  ``close_issue(number)``, ``retitle_issue(number, title, body)``, ``add_label(number, label)``,
  ``open_update_prs(branch)`` (one element per open update PR), ``create_label(name, color, description)`` (``color``
  six hexadecimal digits), ``has_live_claim(number)``, ``claim(number, run_id, host)`` (whether it claimed) and
  ``release(number, run_id, host)``; issue #95 design D2 adds ``remove_label(number, label)`` (one label per call),
  ``create_pull_request(head, base, title, body)`` (the number created), ``close_pull_request(number)`` and
  ``delete_branch(branch)``. ``state`` is ``open`` or ``closed`` on both forges; an issue read is an object
  with ``number``, ``title``, ``state`` (``open`` or ``closed``) and ``labels`` (the names). ``FakeForge`` implements
  exactly this interface, and ``test_forge_classes_send_each_operation_argv`` holds both forge classes to it.
- ``utc_stamp()`` (#95 design D9): the stamp of a settings branch, which the ``mode`` rows replace with a fixed one;
  the failure rows of ``mode`` replace ``framework_settings.set_value`` and ``tempfile.TemporaryDirectory`` through
  the script's attributes of those names, fail the fake's PR create, or answer ``git worktree remove`` with a
  failure through ``recording_processes``.
- ``WrapperRunner(root=..., wrapper=...)``, whose ``run(arguments=...)`` returns a ``subprocess.CompletedProcess``
  with text streams (the precedent: ``test/forge/ephemeral.py`` ``WrapperRunner.run(arguments=...)``).
- ``_now()`` and ``_pause(seconds=...)``: the reconcile's clock and pause (DL-024); the rows of a lagging list replace
  both with ``VirtualClock``.
- ``GitRunner.run`` (``check`` calls it): the contract rows of issue #173 record every git command through a wrapper
  around it, which runs the real method (UB-3); ``crossed_tags`` and ``release_notes``, whose answers (``Crossed``,
  ``CrossedNotes``, its design D10) those rows keep through ``AnswerSpy``.

Fixtures: real git under ``tmp_path``, git asserted on PATH. A bare repository holding annotated release tags is
``update.source_url`` (``FrameworkSource``, built once per module on first use; the contract rows of issue #173 build
their own per row, each tag on a commit of its own that writes or removes ``src/hooks/CONTRACT_VERSION``). Per row
(``World``): a bare repository as the project's ``origin``; the seed clone that pushed the trunk ``main`` (two
commits: the settings, markers and installer lock, then the trunk tip) and later plays the other machine; and the
project, a clone whose working tree's markers, ``update.mode`` and installer lock ``config/framework-lock.json`` are
set apart from the trunk's (no lock on either side unless a row names one). Every clone's hooks path is an empty
directory, so no hook of this host runs. ``FakeForge`` records every call and answers from a model of issues, labels,
claims and open update PRs; ``recording_processes`` records every ``subprocess.run`` and delegates it, or answers a
wrapper call.

The expected values are this module's literals. Hypothesis (a dev dependency) drives the AC-1.4, AC-2.1/AC-2.2,
AC-5.2/AC-5.3 and AC-5.4 rows of #93 and the AC-2.3, AC-2.4 and AC-3.5 rows of #95, each over one ``World`` built
before its examples, and the AC-3.2 row of #173 (``previous_release_tag``), which runs no git and loads the script in
each example's own ``pytest.MonkeyPatch.context()``. The ``mode`` rows also give the project clone its own
``user.name``, ``user.email`` and ``commit.gpgSign false``, since the settings commit is made in a worktree of that
clone.

Issue #182 adds the framework-root rows (its AC-2.3, AC-3.1 and AC-4.2; its design D1, D3 and D9): the world's project
clone is the framework root, and a target beside it, a ``git init`` repository, holds in its git directory the root
record in the ``json.dumps`` form of that design's D1 (``configured_target``). ``record_projects`` replaces the
script's ``Project`` with a stand-in that records each ``root`` it is given and builds the real one, and
``count_framework_roots`` wraps ``framework_settings.framework_roots``, reached through the script's attribute of that
name, in a counting stand-in; each asserts the name it replaces first.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_update_issue.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import contextlib
import importlib.util
import inspect
import itertools
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import (
    Any,
    Callable,
    ContextManager,
    Dict,
    FrozenSet,
    Iterator,
    List,
    Mapping,
    Optional,
    Sequence,
    Set,
    Tuple,
)

import hypothesis
import pytest
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SCRIPTS_DIR / "framework_update_issue.py"
MISSING_SCRIPT = f"{SCRIPT} is not a file: the update steps framework_update_issue.py are not written yet"
SIBLING_NAMES: Tuple[str, ...] = ("framework_update_check.py", "framework_settings.py", "suite_semaphore.py")
GITHUB_WRAPPER = "github_wrapper.py"
GITLAB_WRAPPER = "gitlab_wrapper.py"
BOTH_WRAPPERS: Tuple[str, ...] = (GITHUB_WRAPPER, GITLAB_WRAPPER)
LOADED_NAME_PREFIX = "framework_update_issue_under_test_"
_LOAD_COUNT = itertools.count()
#: The real `subprocess.run`, taken before any row patches it, for the fixtures' own git calls.
REAL_RUN = subprocess.run
LOGGER = logging.getLogger(name="test_framework_update_issue")

# --- Bounds, encodings ----------------------------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
#: AC-8.2: "does nothing": a busy step that waited for the lock would exceed this by far.
BUSY_BOUND_SECONDS = 10.0
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
JSON_INDENT = 2
NO_OUTPUT = ""
LOCK_FILE_MODE = 0o600
GIT_PROPERTY_EXAMPLES = 20
SET_MAX_SIZE = 5
ISSUE_NUMBER_LIMIT = 40
#: DL-024: the reconcile lists again this long after a list without its own issue, until this long after its first.
RECONCILE_PAUSE_SECONDS = 3.0
RECONCILE_DEADLINE_SECONDS = 60.0
#: DL-024: how many list answers each issue a create makes stays out of, in the rows of a lagging list.
LAGGING_LISTS: Tuple[int, ...] = (1, 3)
#: DL-024: what standard error says of an own issue the list never shows, its labels dropped.
UNLISTED_TEXT = "is not in the list of the open issues labelled framework-update"
UNLISTED_READS = "it reads open, labelled none"

# --- The script's exit statuses (design D2) -------------------------------------------------------------------------
EXIT_DONE = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_HELD = 11
EXIT_BUSY = 12
EXIT_OFF = 13
EXIT_NOT_CONFIGURED = 14
EXIT_LANDED = 15
EXIT_NOT_TAKEN = 16
EXIT_WAITING = 17
#: Issue #95 design D1: `approve`, `skip`, `fail`: N is not an open update issue, or none qualifies without N.
EXIT_NO_UPDATE_ISSUE = 18
EXIT_STATUSES: Tuple[Tuple[str, int], ...] = (
    ("EXIT_DONE", EXIT_DONE),
    ("EXIT_ERROR", EXIT_ERROR),
    ("EXIT_USAGE", EXIT_USAGE),
    ("EXIT_HELD", EXIT_HELD),
    ("EXIT_BUSY", EXIT_BUSY),
    ("EXIT_OFF", EXIT_OFF),
    ("EXIT_NOT_CONFIGURED", EXIT_NOT_CONFIGURED),
    ("EXIT_LANDED", EXIT_LANDED),
    ("EXIT_NOT_TAKEN", EXIT_NOT_TAKEN),
    ("EXIT_WAITING", EXIT_WAITING),
    ("EXIT_NO_UPDATE_ISSUE", EXIT_NO_UPDATE_ISSUE),
)

# --- The names the change adds, each read only after an `assert hasattr` --------------------------------------------
NAME_MAIN = "main"
NAME_MAKE_FORGE = "make_forge"
NAME_UPDATE_FORGE = "UpdateForge"
NAME_GITHUB_FORGE = "GitHubUpdateForge"
NAME_GITLAB_FORGE = "GitLabUpdateForge"
NAME_WRAPPER_RUNNER = "WrapperRunner"
NAME_GIT_RUNNER = "GitRunner"
NAME_UPDATE_ISSUE = "UpdateIssue"
NAME_ERROR = "UpdateIssueError"
NAME_FORGE_CALL_ERROR = "ForgeCallError"
NAME_GIT_STEP_ERROR = "GitStepError"
NAME_RECORD_ERROR = "RecordError"
NAME_CHECK_MODULE = "framework_update_check"
NAME_SETTINGS_MODULE = "framework_settings"
NAME_SEMAPHORE_MODULE = "suite_semaphore"
NAME_READ_RECORD = "read_record"
NAME_WRITE_ATOMICALLY = "write_atomically"
NAME_TRY_LOCK = "try_lock"
NAME_UNLOCK = "unlock"
#: DL-024: the reconcile's clock and pause, replaced by `VirtualClock` in the rows of a lagging list.
NAME_NOW = "_now"
NAME_PAUSE = "_pause"
#: Issue #95 design D9: the settings branch's stamp, which the `mode` rows replace, and the bound on a commit or a
#: push that runs the project's git hooks; `framework_settings.set_value`, which the failure row replaces.
NAME_UTC_STAMP = "utc_stamp"
NAME_HOOKED_TIMEOUT = "HOOKED_GIT_TIMEOUT_SECONDS"
NAME_SET_VALUE = "set_value"
NAME_SETTINGS_ERROR = "SettingsError"
NAME_TEMPFILE = "tempfile"
NAME_TEMPORARY_DIRECTORY = "TemporaryDirectory"
#: Issue #173 design D2, D3, D10: the previous release tag, the contract line and its format, the body's contract
#: paragraph, and the answers of `crossed_tags` and `release_notes`; `crossed_tags` and `release_notes` exist already.
NAME_PREVIOUS_RELEASE_TAG = "previous_release_tag"
NAME_CONTRACT_TEXT = "contract_text"
NAME_CONTRACT_LINE = "contract_line"
NAME_CONTRACT_LINE_FORMAT = "CONTRACT_LINE"
NAME_BODY_CONTRACT = "BODY_CONTRACT"
NAME_CROSSED = "Crossed"
NAME_CROSSED_NOTES = "CrossedNotes"
NAME_CROSSED_TAGS = "crossed_tags"
NAME_RELEASE_NOTES = "release_notes"
#: Issue #171 design D2, D3: the reason `file` records for a tag the trunk's installer lock holds (the check's
#: constant, which both modules name), and the reader of the trunk's lock.
NAME_REASON_ROLLED_BACK = "REASON_ROLLED_BACK"
NAME_TRUNK_HOLDS = "trunk_holds"
STEP_NAMES: Tuple[str, ...] = (
    NAME_MAIN,
    NAME_MAKE_FORGE,
    NAME_FORGE_CALL_ERROR,
    NAME_CHECK_MODULE,
    NAME_SETTINGS_MODULE,
    NAME_SEMAPHORE_MODULE,
)
CLASS_NAMES: Tuple[str, ...] = (
    NAME_UPDATE_FORGE,
    NAME_GITHUB_FORGE,
    NAME_GITLAB_FORGE,
    NAME_WRAPPER_RUNNER,
    NAME_GIT_RUNNER,
    NAME_UPDATE_ISSUE,
    NAME_ERROR,
    NAME_FORGE_CALL_ERROR,
    NAME_GIT_STEP_ERROR,
    NAME_RECORD_ERROR,
)

# --- The command line (design D2) -----------------------------------------------------------------------------------
CMD_FILE = "file"
CMD_TAKE = "take"
CMD_HOLD_CHECK = "hold-check"
CMD_LABELS = "labels"
# Issue #95 design D1: the operator's verbs and the update run's failure verb.
CMD_STATUS = "status"
CMD_APPROVE = "approve"
CMD_SKIP = "skip"
CMD_HOLD = "hold"
CMD_RELEASE = "release"
CMD_MODE = "mode"
CMD_FAIL = "fail"
ALL_VERBS: Tuple[str, ...] = (
    CMD_FILE,
    CMD_TAKE,
    CMD_HOLD_CHECK,
    CMD_LABELS,
    CMD_STATUS,
    CMD_APPROVE,
    CMD_SKIP,
    CMD_HOLD,
    CMD_RELEASE,
    CMD_MODE,
    CMD_FAIL,
)
#: Design D10: the verbs that write a record.
RECORD_VERBS: Tuple[str, ...] = (CMD_APPROVE, CMD_SKIP)
OPTION_RUN_ID = "--run-id"
OPTION_HOST = "--host"
OPTION_REASON = "--reason"
UNKNOWN_MODE = "sometimes"
RUN_ID = "run-update-a"
OTHER_RUN_ID = "run-update-b"
HOST = "host-update-a"
UNKNOWN_COMMAND = "frobnicate"
NOT_A_NUMBER = "twelve"

# --- The labels (design D8) -----------------------------------------------------------------------------------------
LABEL_UPDATE = "framework-update"
LABEL_HOLD = "framework-update-hold"
LABEL_AWAITING = "framework-update-awaiting-approval"
#: Issue #95 DL-003: an update issue the update run could not finish; `labels` creates it beside the other three.
LABEL_NEEDS_OPERATOR = "framework-update-needs-operator"
NEEDS_OPERATOR_DESCRIPTION = "A framework update that could not be finished; it waits for the operator."
ALL_LABELS: FrozenSet[str] = frozenset({LABEL_UPDATE, LABEL_HOLD, LABEL_AWAITING, LABEL_NEEDS_OPERATOR})
COLOUR_RE = re.compile(pattern=r"[0-9A-Fa-f]{6}")

# --- Tags, their messages and the update titles ---------------------------------------------------------------------
OLDER_TAG = "v2026.01.04"
INSTALLED_TAG = "v2026.01.05"
MIDDLE_TAG = "v2026.01.06"
TARGET_TAG = "v2026.01.07"
NEWER_TAG = "v2026.01.08"
CANDIDATE_TAG = "v2026.01.07-rc"
LATEST_TAG = "latest"
RELEASE_TAGS: Tuple[str, ...] = (OLDER_TAG, INSTALLED_TAG, MIDDLE_TAG, TARGET_TAG, NEWER_TAG)
OLDER_THAN_TARGET: Tuple[str, ...] = (OLDER_TAG, INSTALLED_TAG, MIDDLE_TAG)
TARGET_OR_NEWER: Tuple[str, ...] = (TARGET_TAG, NEWER_TAG)
MESSAGE_OLDER = "Release v2026.01.04: the older notes."
MESSAGE_INSTALLED = "Release v2026.01.05: the installed notes."
#: AC-1.5: a message holding a backtick fence, a quick-action line and a run of four backticks.
MESSAGE_MIDDLE = "Release v2026.01.06: the middle notes.\n\n```\nprint(1)\n```\n/close\nA run of four: ````x````"
MESSAGE_TARGET = "Release v2026.01.07: the target notes."
MESSAGE_NEWER = "Release v2026.01.08: the newer notes."
MESSAGE_CANDIDATE = "Release candidate notes, no release."
SOURCE_TAGS: Tuple[Tuple[str, str], ...] = (
    (OLDER_TAG, MESSAGE_OLDER),
    (INSTALLED_TAG, MESSAGE_INSTALLED),
    (MIDDLE_TAG, MESSAGE_MIDDLE),
    (TARGET_TAG, MESSAGE_TARGET),
    (NEWER_TAG, MESSAGE_NEWER),
    (CANDIDATE_TAG, MESSAGE_CANDIDATE),
)
MESSAGE_OF: Mapping[str, str] = MappingProxyType(dict(SOURCE_TAGS))
#: Issue #95 AC-1.1, AC-1.2: a second framework source, one release tag per first line of a tag message: backtick runs
#: (and a second paragraph), a quick action at its start, a mention and a link, and no message at all.
QUESTION_BACKTICKS_TAG = "v2026.03.01"
QUESTION_COMMAND_TAG = "v2026.03.02"
QUESTION_MENTION_TAG = "v2026.03.03"
QUESTION_EMPTY_TAG = "v2026.03.04"
MESSAGE_BACKTICKS = "Notes with `one`, ``two`` and ```three``` backticks.\n\nThe second paragraph is no first line."
MESSAGE_COMMAND = "/close the notes open with a quick action"
MESSAGE_MENTION = "Thanks @someone for [the notes](https://example.invalid/notes)"
MESSAGE_EMPTY = ""
QUESTION_SOURCE_TAGS: Tuple[Tuple[str, str], ...] = (
    (QUESTION_BACKTICKS_TAG, MESSAGE_BACKTICKS),
    (QUESTION_COMMAND_TAG, MESSAGE_COMMAND),
    (QUESTION_MENTION_TAG, MESSAGE_MENTION),
    (QUESTION_EMPTY_TAG, MESSAGE_EMPTY),
)
QUESTION_MESSAGE_OF: Mapping[str, str] = MappingProxyType(dict(QUESTION_SOURCE_TAGS))
TITLE_PREFIX = "Framework update to "
#: AC-1.4: titles that are no update title: not a release tag, no calendar date, the wrong case, more text, two
#: spaces, an unpadded tag.
DECOY_TITLES: Tuple[str, ...] = (
    "Framework update to latest",
    "Framework update to v2026.02.30",
    "framework update to v2026.01.08",
    "Framework update to v2026.01.08 again",
    "Framework update to  v2026.01.08",
    "Framework update to v2026.1.9",
)
HOLD_TITLE = "Pause the framework updates"
#: Issue #95 design D7: the title of the hold issue `hold` creates; `release` closes an issue titled exactly so.
HOLD_ISSUE_TITLE = "Framework updates held"
#: AC-3.5: titles near the hold issue's that are not it.
NEAR_HOLD_TITLES: Tuple[str, ...] = ("framework updates held", "Framework updates held again")

# --- Branches and leases (design D6) --------------------------------------------------------------------------------
BRANCH_PREFIX = "framework-update-"
HEADS_PREFIX = "refs/heads/"
LEASE_PREFIX = "--force-with-lease="
FORCE_OPTIONS: FrozenSet[str] = frozenset({"--force", "-f"})
FORCED_REFSPEC_PREFIX = "+"

# --- The lines (design D2) ------------------------------------------------------------------------------------------
LINE_NOTHING = "nothing to file"
LINE_IN_PROGRESS = "in-progress {tag}: issue #{number} ({how})"
HOW_FOUND = "found"
HOW_CREATED = "created"
HOW_RECONCILED = "reconciled"
HOW_RETARGETED = "retargeted"
HOW_WAITING_PR = "waiting for its PR"
LINE_HELD = "held {tag}: {reason}"
LINE_LANDED = "landed {tag} on the trunk"
LINE_TAKEN = "taken #{number}: {branch} at {sha}"
LINE_TAKEN_OVER = "taken over #{number}: {branch} at {sha}"
LINE_NOT_TAKEN_PREFIX = "not taken #{number}: "
LINE_WAITING = "waiting #{number}: framework-update-awaiting-approval"
LINE_NO_HOLD = "no hold"
LINE_HOLD_CHECK_HELD = "held: issue #{number} carries framework-update-hold"
LINE_LABELS = "labels present"
LINE_BUSY = "busy: another update step of this clone is running"
LINE_OFF = "off: update.mode is off at the trunk; nothing done"
LINE_NOT_CONFIGURED_PREFIX = "not configured: "
TIP_PLACEHOLDER = "{tip}"

# --- The lines of issue #95 (its design D1) -------------------------------------------------------------------------
LINE_APPROVED = "approved #{number}: {tag} is ordinary backlog"
LINE_NOTHING_WAITING = "approved #{number}: nothing was waiting"
LINE_SKIPPED = "skipped #{number}: {tag} will not be applied"
LINE_NEEDS_OPERATOR = "needs the operator #{number}: framework-update-needs-operator, the claim released"
LINE_RELEASED = "released: no open issue carries framework-update-hold"
LINE_MODE_PR = "settings PR #{number}: update.mode {mode} on {branch}; it takes effect when it merges"
LINE_MODE_ALREADY = "update.mode is already {mode} at the trunk; nothing to change"
LINE_NOT_UPDATE_ISSUE = "no update issue: #{number} is not an open update issue"
LINE_NONE_WAITING = "no update issue: none waits for the operator"
LINE_NONE_OPEN = "no update issue: none is open"
LINE_WAITING_OPERATOR = "waiting #{number}: framework-update-needs-operator"
STATUS_LINE = "mode {mode} at the trunk; hold {holds}; update issue {issue}; record {record}"
STATUS_NONE = "none"
STATUS_JOINER = ", "
STATUS_HOLD = "#{number}"
STATUS_ISSUE = "#{number} {tag} {labels}, {claim}"
STATUS_WAITING = "waiting for approval"
STATUS_NEEDS_OPERATOR = "needs the operator"
#: AC-3.7: an update issue carrying both the waiting and the needs-operator label names each, in that order.
STATUS_BOTH_OPERATOR_LABELS = "waiting for approval and needs the operator"
STATUS_READY = "ready"
STATUS_CLAIMED = "claimed"
STATUS_UNCLAIMED = "unclaimed"
STATUS_RECORD = "{state} {tag}"
STATUS_RECORD_ISSUE = " #{issue}"
STATUS_RECORD_WAITING = " waiting"

# --- The records (design D3) ----------------------------------------------------------------------------------------
FIELD_STATE = "state"
FIELD_TAG = "tag"
FIELD_INSTALLED = "installed"
FIELD_REASON = "reason"
FIELD_UNTIL = "until"
FIELD_ISSUE = "issue"
FIELD_WAITING = "waiting_for_approval"
STATE_CURRENT = "current"
STATE_AVAILABLE = "available"
STATE_HELD = "held"
STATE_IN_PROGRESS = "in-progress"
REASON_COOLDOWN = "cooldown"
REASON_SKIPPED = "skipped"
REASON_HOLD = "hold"
#: Issue #171 design D3: a release the trunk's installer lock holds.
REASON_ROLLED_BACK = "rolled-back"
COOLDOWN_UNTIL = "2026-01-09"
IN_PROGRESS_MEMBERS: FrozenSet[str] = frozenset({FIELD_STATE, FIELD_TAG, FIELD_ISSUE, FIELD_WAITING})
UPDATE_STEPS_HELD_MEMBERS: FrozenSet[str] = frozenset({FIELD_STATE, FIELD_TAG, FIELD_REASON})
RESULT_FILENAME = "framework-update.json"
LOCK_FILENAME = "framework-update.lock"
NOT_JSON_BYTES = b"{not json"

# --- The body (design D5) -------------------------------------------------------------------------------------------
ORIGIN_LINE = "Origin: framework-release"
SUBJECT_LINE = "Subject: process"
RATIONALE_LINE = "Filing-rationale: HUMAN-REQUEST — update.mode {mode} files one issue per framework release"
HEADING = "### {tag}"
MINIMUM_FENCE = 3
DUPLICATE_COMMENT = "Duplicate of #{number}"
ASK_HEADING = "## Ask"
ASK_SENTENCE = "Apply framework release {tag} to this project, on the branch {branch}. The trunk has {installed}."
RELEASES_HEADING = "## Releases crossed"
RELEASE_HEADING_PREFIX = "### "

# --- Issue #173 design D2, D3, D10: the contract line and the body's contract paragraph -------------------------------
CONTRACT_PATH = Path("src") / "hooks" / "CONTRACT_VERSION"
CONTRACT_LINE_FORMAT = "Contract: {state} since {previous}"
CONTRACT_CHANGED_SINCE_MIDDLE = "Contract: changed since v2026.01.06"
CONTRACT_UNCHANGED_SINCE_MIDDLE = "Contract: unchanged since v2026.01.06"
CONTRACT_CHANGED_SINCE_NONE = "Contract: changed since no release tag"
#: The paragraph under `## Releases crossed`: the target's contract line in a code span, one space inside each end.
BODY_CONTRACT_FORMAT = "The contract line of {tag}, computed from git: {span}"
CONTRACT_SPAN = "` {contract} `"
TAG_REF = "refs/tags/{tag}"
#: A `src/hooks/CONTRACT_VERSION` text, another one, and the second again with other outer whitespace; the text
#: `contract_text` reads from each (outer whitespace removed), and from an absent file.
CONTRACT_ONE = "1\n"
CONTRACT_TWO = "2\n"
CONTRACT_TWO_SPACED = "  2 \r\n\n"
CONTRACT_ONE_TEXT = "1"
CONTRACT_TWO_TEXT = "2"
CONTRACT_ABSENT_TEXT = ""
NO_CONTRACTS: Mapping[str, Optional[str]] = MappingProxyType({})
#: AC-4.2 "whatever the target's notes hold": a target message whose own contract line contradicts git.
MESSAGE_TARGET_CLAIMING_UNCHANGED = "Release v2026.01.07: the target notes.\n\nContract: unchanged since v2026.01.06"
#: The property's release tags: `v2026.01.<day>`, with or without a counter (`.0` orders as no counter).
PROPERTY_TAG_FORMAT = "v2026.01.{day:02d}"
PROPERTY_COUNTER_FORMAT = "{tag}.{counter}"
PROPERTY_LAST_DAY = 9
PROPERTY_LAST_COUNTER = 3
PROPERTY_NAMES_MAX_SIZE = 8
PROPERTY_TEXT_MAX_SIZE = 12
#: Names no release tag: lightweight, a candidate, unpadded, no calendar date, day zero, peeled, a ref, upper case,
#: a trailing dot, empty.
NOT_RELEASE_NAMES: Tuple[str, ...] = (
    LATEST_TAG,
    CANDIDATE_TAG,
    "v2026.1.3",
    "v2026.02.30",
    "v2026.01.00",
    "v2026.01.03^{}",
    "refs/tags/v2026.01.03",
    "V2026.01.03",
    "v2026.01.03.",
    "",
)

# --- Issue #95 design D3: the question --------------------------------------------------------------------------------
QUESTION_HEADING = "## Question"
#: The question's first line around its span: `<opening><span><closing>`.
QUESTION_OPENING = "Apply framework release {tag} to this project, on the branch {branch}? Its notes open with "
QUESTION_CLOSING = "; the trunk has {installed}."
QUESTION_ANSWERS: Tuple[str, ...] = (
    "- `/framework-update approve` (Recommended): the next free worker applies it and opens its PR.",
    "- `/framework-update skip`: this release is not applied; a newer release opens a new update issue.",
    "- `/framework-update mode auto`: approve it, and apply every later release without asking (a settings PR).",
)
#: The span of a tag message with no first line; set in a code span or bare (the design's text allows both).
NO_NOTES = "(no notes)"
NO_NOTES_SPANS: FrozenSet[str] = frozenset({NO_NOTES, f"` {NO_NOTES} `"})
#: CommonMark 0.31.2 section 6.1: a backtick string, one space, the text, one space, a backtick string of equal length.
CODE_SPAN_RE = re.compile(pattern=r"(?P<fence>`+) (?P<text>.*) (?P=fence)", flags=re.DOTALL)
SPAN_FENCE = "fence"
SPAN_TEXT = "text"
QUICK_ACTION_PREFIX = "/"

# --- Issue #95 design D4 to D7: the comments and the hold issue's body -----------------------------------------------
APPROVE_COMMENT = (
    "Approved with `/framework-update approve`: the update to {tag} is ordinary backlog; the next free worker takes "
    "it on the branch {branch}."
)
SKIP_COMMENT = (
    "Skipped with `/framework-update skip`: release {tag} is not applied here; a newer release opens a new update "
    "issue."
)
FAIL_OPENING = "The update to {tag} could not be finished and waits for the operator."
FAIL_CLOSING = (
    "`/framework-update approve {number}` lets a worker take it again on {branch}; `/framework-update skip {number}` "
    "skips the release."
)
#: Design D11 item 8: one line, no `'`; backtick runs of three and four, a mention and a quick action, all inert.
FAIL_REASON = "the push was refused: a run of ``` and of ```` backticks, @someone /close"
HOLD_BODY = (
    "Origin: human-request\n"
    "Subject: process\n"
    "Filing-rationale: HUMAN-REQUEST — /framework-update hold holds every framework update until "
    "/framework-update release\n"
    "\n"
    "## Hold\n"
    "\n"
    "While this issue is open with the label framework-update-hold, no machine takes or merges a framework update.\n"
    "`/framework-update release` closes it.\n"
)

# --- Issue #95 design D9: the settings PR -----------------------------------------------------------------------------
SETTINGS_STAMP = "20260105T120000Z"
SETTINGS_BRANCH_FORMAT = "settings-update-mode-{mode}-{stamp}"
SETTINGS_SUBJECT = "Set update.mode to {mode}"
SETTINGS_PR_BODY = (
    "`/framework-update mode {mode}` sets `update.mode` to `{mode}` in `config/framework.json`. Every update step "
    "reads the mode at the trunk, so it takes effect when this PR merges."
)
SET_VALUE_FAILURE = "simulated: framework_settings.set_value refused"
DIRECTORY_FAILURE = "simulated: the settings worktree's temporary directory cannot be made"
REMOVE_FAILURE = "simulated: git worktree remove refused"
#: Design § Operability: the line naming the settings branch that a failed PR create leaves on the remote.
BRANCH_LEFT_LINE = "the settings branch {branch} is on {remote} with no PR; open its PR, or delete it"
MODE_FAILURE_PREPUSHED = "pre-pushed-branch"
MODE_FAILURE_SET_VALUE = "set-value-fails"
MODE_FAILURE_PR_CREATE = "pr-create-fails"
MODE_FAILURE_DIRECTORY = "directory-fails"
MODE_FAILURE_REMOVE = "worktree-remove-fails"

# --- The settings and the markers -----------------------------------------------------------------------------------
PROJECT_FILE = Path("config") / "framework.json"
NAMESPACE_UPDATE = "update"
NAMESPACE_DELIVERY = "delivery"
MEMBER_MODE = "mode"
MEMBER_SOURCE_URL = "source_url"
MEMBER_HOST = "host"
MEMBER_REMOTE = "remote"
MEMBER_TRUNK = "trunk"
KEY_UPDATE_MODE = "update.mode"
MODE_AUTO = "auto"
MODE_ASK = "ask"
MODE_OFF = "off"
HOST_GITHUB = "github"
HOST_GITLAB = "gitlab"
EMPTY_URL = ""
CLAUDE_MARKER = Path(".claude") / "FRAMEWORK_COMMIT"
KIRO_MARKER = Path(".kiro") / "FRAMEWORK_COMMIT"
#: A commit name of one repeated digit: forty hexadecimal digits of high entropy read as a secret to the scan.
MARKER_SHA = "2" * 40
MARKER_DATE = "2026-01-05"
#: Issue #171 design D1, D2: the installer lock (#168) and its five members, beside which `held_releases` stands;
#: `file` reads the trunk's lock document alone (`git show <trunk ref>:config/framework-lock.json`).
INSTALLER_LOCK = Path("config") / "framework-lock.json"
FIELD_HELD_RELEASES = "held_releases"
LOCK_FIELD_FORMAT = "format"
LOCK_FIELD_RELEASE_TAG = "release_tag"
LOCK_FIELD_GROUPS = "groups"
LOCK_FIELD_FILES = "files"
LOCK_FIELD_LEFT_TO_MERGE = "left_to_merge"
LOCK_FORMAT = 1

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the update steps need it"
GIT_SUCCESS = 0
GIT_PUSH = "push"
GIT_LS_REMOTE = "ls-remote"
#: Issue #173 UB-3: the one fetch of the release notes, depth one, and the `-c` options of git that empty the
#: credential helper and the askpass program (`framework_update_check.LISTING_OPTIONS`).
GIT_FETCH = "fetch"
DEPTH_ONE = "--depth=1"
CREDENTIAL_FREE_OPTIONS: Tuple[str, ...] = ("-c", "credential.helper=", "-c", "core.askPass=")
GIT_WORKTREE = "worktree"
GIT_ADD = "add"
GIT_REMOVE = "remove"
GIT_COMMIT = "commit"
DETACH_OPTION = "--detach"
NO_VERIFY = "--no-verify"
OPTION_MARK = "-"
WORKTREE_LINE_PREFIX = "worktree "
EXPECTED_SETTINGS_DIR_NAME = "expected-settings"
TRUNK_BRANCH = "main"
REMOTE_ORIGIN = "origin"
COMMAND_FLAG = "-c"
GIT_VARIABLE_PREFIX = "GIT_"
HOOKS_DIR_NAME = "no-hooks"
REMOTE_DIR_NAME = "remote.git"
GONE_REMOTE_DIR_NAME = "remote-gone.git"
SEED_DIR_NAME = "seed"
PROJECT_DIR_NAME = "project"
WORLD_DIR_NAME = "world"
#: Issue #171 UB-4: the world a no-hold row of `file` is compared with, the same but for its installer locks.
NO_LOCK_WORLD_DIR_NAME = "world-without-a-lock"
COPY_DIR_NAME = "scripts-copy"
SOURCE_WORK_DIR_NAME = "framework-work"
SOURCE_BARE_DIR_NAME = "framework.git"
CONTRACT_SOURCE_DIR_NAME = "contract-source"
TRUNK_TIP_FILE = "TRUNK_TIP.txt"
RACER_FILE = "RACER.txt"
HOLDER_FILE = "HOLDER.txt"
MOVER_FILE = "MOVER.txt"

# --- Issue #182: the framework root (its design D1, D3, D9) ---------------------------------------------------------
#: The root record of issue #182's design D1, in a checkout's git common directory, and its one member.
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
GIT_DIR_NAME = ".git"
TARGET_DIR_NAME = "target"
MISSING_ROOT_DIR_NAME = "missing-root"
NAME_PROJECT = "Project"
NAME_FRAMEWORK_ROOTS = "framework_roots"
MISSING_FRAMEWORK_ROOTS = "the accessor has no framework_roots (issue #182, design D3)"
KWARG_ROOT = "root"

# --- The forge interface (the seam; module docstring) ---------------------------------------------------------------
OP_LIST_ISSUES = "list_issues"
OP_READ_ISSUE = "read_issue"
OP_CREATE_ISSUE = "create_issue"
OP_COMMENT = "comment_issue"
OP_CLOSE = "close_issue"
OP_RETITLE = "retitle_issue"
OP_ADD_LABEL = "add_label"
OP_OPEN_PRS = "open_update_prs"
OP_CREATE_LABEL = "create_label"
OP_HAS_LIVE_CLAIM = "has_live_claim"
OP_CLAIM = "claim"
OP_RELEASE = "release"
# Issue #95 design D2: the four operations added.
OP_REMOVE_LABEL = "remove_label"
OP_CREATE_PR = "create_pull_request"
OP_CLOSE_PR = "close_pull_request"
OP_DELETE_BRANCH = "delete_branch"
WRITE_OPERATIONS: FrozenSet[str] = frozenset(
    {
        OP_CREATE_ISSUE,
        OP_COMMENT,
        OP_CLOSE,
        OP_RETITLE,
        OP_ADD_LABEL,
        OP_CREATE_LABEL,
        OP_CLAIM,
        OP_RELEASE,
        OP_REMOVE_LABEL,
        OP_CREATE_PR,
        OP_CLOSE_PR,
        OP_DELETE_BRANCH,
    }
)
#: UB-7 (#95 design D2): every operation of the forge interface; none reads a comment.
FORGE_OPERATIONS: FrozenSet[str] = WRITE_OPERATIONS | frozenset(
    {OP_LIST_ISSUES, OP_READ_ISSUE, OP_OPEN_PRS, OP_HAS_LIVE_CLAIM}
)
#: Design D4, D5: the events of a step's timeline besides its forge calls.
EVENT_BRANCH_READ = "git ls-remote of the update branch"
EVENT_RECORD = "the record written"
APPROVE_EVENTS: FrozenSet[str] = frozenset({OP_COMMENT, OP_REMOVE_LABEL, EVENT_RECORD})
SKIP_EVENTS: FrozenSet[str] = frozenset(
    {OP_OPEN_PRS, OP_CLOSE_PR, EVENT_BRANCH_READ, OP_DELETE_BRANCH, OP_COMMENT, OP_CLOSE, EVENT_RECORD}
)
ARG_HEAD = "head"
ARG_BASE = "base"
ARG_LABEL = "label"
ARG_STATE = "state"
ARG_NUMBER = "number"
ARG_TITLE = "title"
ARG_BODY = "body"
ARG_LABELS = "labels"
ARG_BRANCH = "branch"
ARG_NAME = "name"
ARG_COLOR = "color"
ARG_DESCRIPTION = "description"
ARG_RUN_ID = "run_id"
ARG_HOST = "host"
ISSUE_OPEN = "open"
ISSUE_CLOSED = "closed"
SIMULATED_FAILURE = "simulated forge failure of"

# --- Issue numbers --------------------------------------------------------------------------------------------------
OLDER_NUMBER = 3
FOUND_NUMBER = 4
LOWER_NUMBER = 5
HOLD_NUMBER = 9
TAKE_NUMBER = 12
FIRST_CREATED_NUMBER = 21
CREATED_AFTER_CLOSED = 100
PR_NUMBER = 31
DECOY_PR_NUMBER = 32
SECOND_PR_NUMBER = 33
SECOND_HOLD_NUMBER = 30
SETTINGS_PR_NUMBER = 41
#: AC-2.4 (property): the first number of the open update PRs, one per update branch.
PROPERTY_PR_BASE = 200

# --- The wrapper argv of the D2 operation table ---------------------------------------------------------------------
VERB_ISSUE = "issue"
VERB_LIST = "list"
VERB_SHOW = "show"
VERB_CREATE = "create"
VERB_COMMENT = "comment"
VERB_CLOSE = "close"
VERB_LABEL_ADD = "label-add"
VERB_CLAIM_CHECK = "claim-check"
VERB_START = "start"
VERB_RELEASE = "release"
VERB_GET_ISSUE = "get-issue"
VERB_CREATE_ISSUE = "create-issue"
VERB_COMMENT_ISSUE = "comment-issue"
VERB_UPDATE_ISSUE = "update-issue"
VERB_LIST_PRS = "list-prs"
VERB_MR = "mr"
VERB_LABEL = "label"
VERB_START_ISSUE = "start-issue"
VERB_RELEASE_ISSUE = "release-issue"
VERB_CALL = "call"
OPERATION_UPDATE_AN_ISSUE = "plan#update-an-issue"
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
OPTION_BODY_FILE = "--body-file"
OPTION_DESCRIPTION = "--description"
OPTION_HEAD = "--head"
OPTION_SOURCE_BRANCH = "--source-branch"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_PATH = "--path"
OPTION_RAW_FIELD_SHORT = "-f"
OPTION_RAW_FIELD = "--raw-field"
PARAM_ISSUE_IID = "issue_iid"
PARAM_TITLE = "title"
PARAM_DESCRIPTION = "description"
# Issue #95 design D2's rows.
VERB_LABEL_REMOVE = "label-remove"
VERB_CREATE_PR = "create-pr"
VERB_DELETE_REMOTE_BRANCH = "delete-remote-branch"
VERB_DELETE_BRANCH = "delete-branch"
OPTION_LABEL = "--label"
OPTION_BASE = "--base"
OPTION_SOURCE = "--source"
OPTION_TARGET = "--target"
OPERATION_PULLS_UPDATE = "pulls/update"
OPERATION_UPDATE_A_MERGE_REQUEST = "ai-coding#update-a-merge-request"
PARAM_PULL_NUMBER = "pull_number"
PARAM_MERGE_REQUEST_IID = "merge_request_iid"
PARAM_STATE = "state"
PARAM_STATE_EVENT = "state_event"
GITLAB_CLOSE_EVENT = "close"
GITHUB_OPEN = "open"
GITHUB_CLOSED = "closed"
GITLAB_OPENED = "opened"
GITLAB_CLOSED = "closed"
GITLAB_COLOUR_PREFIX = "#"
ASSIGNMENT = "="
LABEL_SEPARATOR = ","
#: What the recorded argv holds in place of the body file's path, which differs on every call.
BODY_FILE = "<the body file>"
FORGE_GITHUB = "github"
FORGE_GITLAB = "gitlab"
FORGE_CLASSES: Mapping[str, str] = MappingProxyType({FORGE_GITHUB: NAME_GITHUB_FORGE, FORGE_GITLAB: NAME_GITLAB_FORGE})
ARGV_NUMBER = 7
ARGV_NUMBER_TEXT = str(ARGV_NUMBER)
ARGV_BODY = "Origin: framework-release\n\nThe body of the update issue."
ARGV_COMMENT = "Duplicate of #3"
ARGV_COLOUR = "ededed"
ARGV_DESCRIPTION = "The update issue of a framework release."
ARGV_LABELS_JOINED = f"{LABEL_UPDATE}{LABEL_SEPARATOR}{LABEL_AWAITING}"
FAILURE_EXIT = 1
CLAIM_FREE_EXIT = 3
CLAIM_LIVE_EXIT = 0
# The JSON members of the wrappers' output.
JSON_NUMBER = "number"
JSON_IID = "iid"
JSON_TITLE = "title"
JSON_STATE = "state"
JSON_LABELS = "labels"
JSON_NAME = "name"
JSON_ID = "id"
JSON_BODY = "body"
JSON_HEAD = "head"
JSON_REF = "ref"
JSON_SOURCE_BRANCH = "source_branch"
JSON_CLAIMED = "claimed"
JSON_COLOR = "color"
JSON_DESCRIPTION = "description"
JSON_BRANCH = "branch"
JSON_DELETED = "deleted"
JUDGE_NONE = "none"
JUDGE_ISSUES = "issues"
JUDGE_ISSUE = "issue"
JUDGE_EQUAL = "equal"
JUDGE_COUNT = "count"

# --- The process recorder -------------------------------------------------------------------------------------------
MARKER_OPTION = "sff_test_marker"
INTERPRETER_OPTION = "-X"
ATTRIBUTE_RUN = "run"
ATTRIBUTE_PATH = "path"
ATTRIBUTE_WRITE = "write"
ATTRIBUTE_MODE = "mode"
BINARY_MODE_LETTER = "b"
KWARG_ARGS = "args"
KWARG_STDIN = "stdin"
KWARG_STDOUT = "stdout"
KWARG_STDERR = "stderr"
KWARG_CAPTURE_OUTPUT = "capture_output"
KWARG_CHECK = "check"
KWARG_SHELL = "shell"
KWARG_TIMEOUT = "timeout"
KWARG_CWD = "cwd"
#: The keyword arguments of the script's `GitRunner.run` (issue #173 UB-3).
KWARG_ARGUMENTS = "arguments"
KWARG_ENV = "env"
TEXT_MODE_KWARGS: Tuple[str, ...] = ("text", "universal_newlines", "encoding", "errors")


# --- Values -----------------------------------------------------------------------------------------------------------


def update_title(*, tag: str) -> str:
    return f"{TITLE_PREFIX}{tag}"


def update_branch(*, tag: str) -> str:
    return f"{BRANCH_PREFIX}{tag}"


TARGET_TITLE = update_title(tag=TARGET_TAG)
TARGET_BRANCH = update_branch(tag=TARGET_TAG)
TARGET_REF = f"{HEADS_PREFIX}{TARGET_BRANCH}"
EMPTY_LEASE = f"{LEASE_PREFIX}{TARGET_REF}:"
UPDATE_TITLES: Tuple[str, ...] = tuple(update_title(tag=tag) for tag in RELEASE_TAGS)
TAG_OF_TITLE: Mapping[str, str] = MappingProxyType({update_title(tag=tag): tag for tag in RELEASE_TAGS})
ANY_TITLES: Tuple[str, ...] = UPDATE_TITLES + DECOY_TITLES
OLDER_AND_DECOY_TITLES: Tuple[str, ...] = tuple(update_title(tag=tag) for tag in OLDER_THAN_TARGET) + DECOY_TITLES


def lease_on(*, tip: str) -> str:
    """The lease of a takeover on the tip read (AC-3.4)."""
    return f"{EMPTY_LEASE}{tip}"


def in_progress_line(*, tag: str, number: int, how: str) -> str:
    return LINE_IN_PROGRESS.format(tag=tag, number=number, how=how)


def not_taken_prefix(*, number: int = TAKE_NUMBER) -> str:
    return LINE_NOT_TAKEN_PREFIX.format(number=number)


def expected_labels(*, mode: str) -> Set[str]:
    """AC-1.5, AC-6.1: the labels of a created issue: the waiting label too in `ask`."""
    return {LABEL_UPDATE, LABEL_AWAITING} if mode == MODE_ASK else {LABEL_UPDATE}


def take_argv(*, host: Optional[str] = None) -> Tuple[str, ...]:
    base = (CMD_TAKE, str(TAKE_NUMBER), OPTION_RUN_ID, RUN_ID)
    return base if host is None else (*base, OPTION_HOST, host)


FILE_ARGV: Tuple[str, ...] = (CMD_FILE,)
TAKE_ARGV = take_argv()
HOLD_CHECK_ARGV: Tuple[str, ...] = (CMD_HOLD_CHECK,)
LABELS_ARGV: Tuple[str, ...] = (CMD_LABELS,)
STATUS_ARGV: Tuple[str, ...] = (CMD_STATUS,)
HOLD_ARGV: Tuple[str, ...] = (CMD_HOLD,)
RELEASE_ARGV: Tuple[str, ...] = (CMD_RELEASE,)


def approve_argv(*, number: Optional[int] = None) -> Tuple[str, ...]:
    """Design D1: `approve [N]`."""
    return (CMD_APPROVE,) if number is None else (CMD_APPROVE, str(number))


def skip_argv(*, number: Optional[int] = None) -> Tuple[str, ...]:
    """Design D1: `skip [N]`."""
    return (CMD_SKIP,) if number is None else (CMD_SKIP, str(number))


def fail_argv(*, number: int = TAKE_NUMBER, host: Optional[str] = None) -> Tuple[str, ...]:
    """Design D1: `fail N --run-id R [--host H] --reason TEXT`."""
    base = (CMD_FAIL, str(number), OPTION_RUN_ID, RUN_ID)
    hosted = base if host is None else (*base, OPTION_HOST, host)
    return (*hosted, OPTION_REASON, FAIL_REASON)


def mode_argv(*, mode: str) -> Tuple[str, ...]:
    """Design D1: `mode auto|ask|off`."""
    return (CMD_MODE, mode)


def settings_branch(*, mode: str) -> str:
    """Design D9: the settings branch under the patched stamp."""
    return SETTINGS_BRANCH_FORMAT.format(mode=mode, stamp=SETTINGS_STAMP)


def fixed_stamp() -> str:
    """Design D9: `utc_stamp()` in the `mode` rows."""
    return SETTINGS_STAMP


def status_issue(*, number: int, tag: str, labels: str, claimed: bool) -> str:
    """Design D1, D8: the update issue part of the `status` line."""
    claim = STATUS_CLAIMED if claimed else STATUS_UNCLAIMED
    return STATUS_ISSUE.format(number=number, tag=tag, labels=labels, claim=claim)


def status_record(*, record: Optional[Mapping[str, object]]) -> str:
    """Design D1, D8: the record part of the `status` line: `<state> <tag>[ #<issue>][ waiting]`, or `none`."""
    if record is None:
        return STATUS_NONE
    text = STATUS_RECORD.format(state=record[FIELD_STATE], tag=record[FIELD_TAG])
    if FIELD_ISSUE in record:
        text += STATUS_RECORD_ISSUE.format(issue=record[FIELD_ISSUE])
    if record.get(FIELD_WAITING) is True:
        text += STATUS_RECORD_WAITING
    return text


def status_line(
    *,
    mode: str,
    holds: Sequence[int] = (),
    issue: Optional[str] = None,
    record: Optional[Mapping[str, object]] = None,
) -> str:
    """AC-3.7: the `status` line: the trunk's mode, every hold in ascending order, the update issue and the record."""
    hold_text = STATUS_JOINER.join(STATUS_HOLD.format(number=number) for number in holds) or STATUS_NONE
    return STATUS_LINE.format(
        mode=mode, holds=hold_text, issue=STATUS_NONE if issue is None else issue, record=status_record(record=record)
    )


def json_text(*, document: object) -> str:
    return json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED


def json_bytes(*, document: object) -> bytes:
    return json_text(document=document).encode(encoding=TEXT_ENCODING)


def available_record(*, tag: str = TARGET_TAG) -> Dict[str, object]:
    return {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: tag, FIELD_INSTALLED: INSTALLED_TAG}


def current_record() -> Dict[str, object]:
    return {FIELD_STATE: STATE_CURRENT, FIELD_TAG: TARGET_TAG, FIELD_INSTALLED: TARGET_TAG}


def cooldown_record() -> Dict[str, object]:
    return {
        FIELD_STATE: STATE_HELD,
        FIELD_TAG: TARGET_TAG,
        FIELD_INSTALLED: INSTALLED_TAG,
        FIELD_REASON: REASON_COOLDOWN,
        FIELD_UNTIL: COOLDOWN_UNTIL,
    }


def held_record(*, tag: str, reason: str) -> Dict[str, object]:
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: tag, FIELD_REASON: reason}


def in_progress_record(*, tag: str, number: int, waiting: bool) -> Dict[str, object]:
    return {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: tag, FIELD_ISSUE: number, FIELD_WAITING: waiting}


def settings_bytes(*, mode: str, source_url: str, host: Optional[str]) -> bytes:
    """A `config/framework.json` holding `update.mode`, `update.source_url` and, when given, `delivery.host`."""
    document: Dict[str, object] = {NAMESPACE_UPDATE: {MEMBER_MODE: mode, MEMBER_SOURCE_URL: source_url}}
    if host is not None:
        document[NAMESPACE_DELIVERY] = {MEMBER_HOST: host}
    return json_bytes(document=document)


def marker_line(*, tag: str) -> bytes:
    return f"{MARKER_SHA} {MARKER_DATE} {tag}{LINE_FEED}".encode(encoding=TEXT_ENCODING)


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


@dataclass(frozen=True)
class Markers:
    """The release tag of each marker, None where the file is absent."""

    claude: Optional[str] = None
    kiro: Optional[str] = None


def write_markers(*, root: Path, markers: Markers) -> None:
    for relative, tag in ((CLAUDE_MARKER, markers.claude), (KIRO_MARKER, markers.kiro)):
        path = root / relative
        if tag is None:
            path.unlink(missing_ok=True)
        else:
            write_bytes(path=path, data=marker_line(tag=tag))


@dataclass(frozen=True)
class InstallerLock:
    """Issue #171 design D1: an installer lock of `release_tag` that installs no file; `holds` its `held_releases`
    member, None where the member is absent (a lock written before #171)."""

    release_tag: str
    holds: Optional[Tuple[str, ...]] = None


def installer_lock_bytes(*, lock: InstallerLock) -> bytes:
    """The lock document: its five members (#168), then `held_releases` when `holds` is not None."""
    document: Dict[str, object] = {
        LOCK_FIELD_FORMAT: LOCK_FORMAT,
        LOCK_FIELD_RELEASE_TAG: lock.release_tag,
        LOCK_FIELD_GROUPS: [],
        LOCK_FIELD_FILES: {},
        LOCK_FIELD_LEFT_TO_MERGE: [],
    }
    if lock.holds is not None:
        document[FIELD_HELD_RELEASES] = list(lock.holds)
    return json_bytes(document=document)


def write_installer_lock(*, root: Path, lock: Optional[InstallerLock]) -> None:
    """`config/framework-lock.json` under `root`, as `write_markers` writes a marker: absent when `lock` is None."""
    path = root / INSTALLER_LOCK
    if lock is None:
        path.unlink(missing_ok=True)
    else:
        write_bytes(path=path, data=installer_lock_bytes(lock=lock))


# --- Git fixtures -----------------------------------------------------------------------------------------------------


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a hook that runs the suite may set `GIT_DIR`)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def identity_options(*, hooks: Path) -> List[str]:
    """Hooks off, a fixed user, no signing, `main`, no line-end conversion."""
    return [
        COMMAND_FLAG,
        f"core.hooksPath={hooks.as_posix()}",
        COMMAND_FLAG,
        "user.name=test",
        COMMAND_FLAG,
        "user.email=test@example.invalid",
        COMMAND_FLAG,
        "commit.gpgsign=false",
        COMMAND_FLAG,
        "tag.gpgsign=false",
        COMMAND_FLAG,
        "init.defaultBranch=main",
        COMMAND_FLAG,
        "core.autocrlf=false",
    ]


def run_bounded(*, argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """`argv` from `cwd` through the real `subprocess.run`: bounded, no input, both streams captured as text."""
    return REAL_RUN(
        args=list(argv),
        cwd=str(cwd),
        env=environment_without_git_variables(),
        capture_output=True,
        encoding=TEXT_ENCODING,
        errors=DECODE_ERRORS,
        stdin=subprocess.DEVNULL,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )


def describe(*, completed: subprocess.CompletedProcess[str]) -> str:
    return (
        f"{completed.args}: exit {completed.returncode}\n--- stdout\n{completed.stdout}\n--- stderr\n{completed.stderr}"
    )


def fixture_git(*, hooks: Path, cwd: Path, args: Sequence[str]) -> str:
    """One git command of a fixture; a failure is an assertion that names it."""
    completed = run_bounded(argv=[GIT_PROGRAM, *identity_options(hooks=hooks), *args], cwd=cwd)
    if completed.returncode != GIT_SUCCESS:
        raise AssertionError(f"git {' '.join(args)} failed in {cwd}: {describe(completed=completed)}")
    return completed.stdout.strip()


class FrameworkSource:
    """The bare repository `update.source_url` names: one commit, the annotated tags of `tags` (`SOURCE_TAGS` unless
    given) and the lightweight tag `latest`; built on first use, so a red row never builds it. `listed` is the tag its
    listing is checked for.

    Issue #173: with `contracts` given, each tag is on a commit of its own, which writes the text `contracts` maps the
    tag to into `src/hooks/CONTRACT_VERSION`, removes that file for None, and keeps the tree for a tag it does not
    name; without, every tag is on the one commit, as before, and no tree holds the file."""

    def __init__(
        self,
        *,
        base: Path,
        tags: Sequence[Tuple[str, str]] = SOURCE_TAGS,
        listed: str = TARGET_TAG,
        contracts: Mapping[str, Optional[str]] = NO_CONTRACTS,
    ) -> None:
        self.base = base
        self.tags = tuple(tags)
        self.listed = listed
        self.contracts: Mapping[str, Optional[str]] = MappingProxyType(dict(contracts))
        self._url: Optional[str] = None

    def url(self) -> str:
        if self._url is None:
            self._url = self._build()
        return self._url

    def work_tree(self) -> Path:
        """The clone that made the source's commits and tags (built on first use), a clone the contract line reads."""
        self.url()
        return self.base / SOURCE_WORK_DIR_NAME

    def _commit_contract(self, *, hooks: Path, work: Path, tag: str) -> None:
        """Issue #173: the commit of `tag`, writing or removing `src/hooks/CONTRACT_VERSION` as `contracts` says."""
        if tag in self.contracts:
            path = work / CONTRACT_PATH
            text = self.contracts[tag]
            if text is None:
                path.unlink(missing_ok=True)
            else:
                write_bytes(path=path, data=text.encode(encoding=TEXT_ENCODING))
        fixture_git(hooks=hooks, cwd=work, args=["add", "-A"])
        fixture_git(hooks=hooks, cwd=work, args=["commit", "--allow-empty", "-m", f"the framework at {tag}"])

    def _build(self) -> str:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        hooks = self.base / HOOKS_DIR_NAME
        hooks.mkdir(parents=True, exist_ok=True)
        work = self.base / SOURCE_WORK_DIR_NAME
        work.mkdir()
        fixture_git(hooks=hooks, cwd=work, args=["init", "-b", TRUNK_BRANCH])
        fixture_git(hooks=hooks, cwd=work, args=["commit", "--allow-empty", "-m", "the framework"])
        for tag, message in self.tags:
            if self.contracts:
                self._commit_contract(hooks=hooks, work=work, tag=tag)
            fixture_git(hooks=hooks, cwd=work, args=["tag", "-a", tag, "-m", message])
            read_back = fixture_git(
                hooks=hooks, cwd=work, args=["for-each-ref", "--format=%(contents)", f"refs/tags/{tag}"]
            )
            assert read_back == message, f"the fixture's tag {tag} holds {read_back!r}, not {message!r}"
        fixture_git(hooks=hooks, cwd=work, args=["tag", LATEST_TAG])
        bare = self.base / SOURCE_BARE_DIR_NAME
        fixture_git(hooks=hooks, cwd=self.base, args=["init", "--bare", bare.as_posix()])
        fixture_git(hooks=hooks, cwd=work, args=["push", bare.as_posix(), "--tags"])
        listed = fixture_git(hooks=hooks, cwd=self.base, args=["ls-remote", "--tags", bare.as_posix()])
        assert f"refs/tags/{self.listed}" in listed, f"the fixture's source lists no {self.listed}: {listed}"
        return bare.as_posix()


@pytest.fixture(scope="module")
def framework_source(tmp_path_factory: pytest.TempPathFactory) -> FrameworkSource:
    return FrameworkSource(base=tmp_path_factory.mktemp(basename="framework-source"))


@pytest.fixture(scope="module")
def question_source(tmp_path_factory: pytest.TempPathFactory) -> FrameworkSource:
    """Issue #95 AC-1.1, AC-1.2: the source whose tags' first message lines the question sets in a code span."""
    return FrameworkSource(
        base=tmp_path_factory.mktemp(basename="question-source"), tags=QUESTION_SOURCE_TAGS, listed=QUESTION_EMPTY_TAG
    )


@dataclass(frozen=True)
class WorldSpec:
    """One row's trunk and working tree: the trunk's `update.mode`, markers and installer lock, and the working
    tree's, set apart."""

    trunk_mode: str = MODE_AUTO
    tree_mode: str = MODE_OFF
    trunk_markers: Markers = Markers(claude=INSTALLED_TAG)
    tree_markers: Markers = Markers(claude=OLDER_TAG)
    host: Optional[str] = None
    #: The `update.source_url` of the trunk and of the working tree; None: the framework source.
    trunk_source_url: Optional[str] = None
    tree_source_url: Optional[str] = None
    #: Issue #171 design D2: the installer lock the trunk's first commit holds, and the one in the working tree;
    #: None: no lock there.
    trunk_lock: Optional[InstallerLock] = None
    tree_lock: Optional[InstallerLock] = None


DEFAULT_SPEC = WorldSpec()
LANDED_SPEC = WorldSpec(trunk_markers=Markers(claude=TARGET_TAG))
OFF_SPEC = WorldSpec(trunk_mode=MODE_OFF, tree_mode=MODE_AUTO)
#: Design D2 status 14: `update.source_url` empty when `file` needs it, at the trunk and in the working tree alike.
NO_SOURCE_SPEC = WorldSpec(trunk_source_url=EMPTY_URL, tree_source_url=EMPTY_URL)


class World:
    """One row's repositories: the bare `origin`, the seed clone that pushed the trunk (two commits, `trunk_base`
    then `trunk_tip`) and plays the other machine, and the project clone whose working tree is set apart."""

    def __init__(self, *, base: Path, source: FrameworkSource, spec: WorldSpec) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        base.mkdir(parents=True, exist_ok=True)
        LOGGER.debug("a world under %s", base)
        self.base = base
        self.hooks = base / HOOKS_DIR_NAME
        self.hooks.mkdir(parents=True, exist_ok=True)
        self.source_url = source.url()
        self.remote = base / REMOTE_DIR_NAME
        self.seed = base / SEED_DIR_NAME
        self.project = base / PROJECT_DIR_NAME
        self.spec = spec
        trunk_url = self.source_url if spec.trunk_source_url is None else spec.trunk_source_url
        self.trunk_url = trunk_url
        self.git(cwd=base, args=["init", "--bare", "-b", TRUNK_BRANCH, self.remote.as_posix()])
        self.seed.mkdir()
        self.git(cwd=self.seed, args=["init", "-b", TRUNK_BRANCH])
        trunk_settings = settings_bytes(mode=spec.trunk_mode, source_url=trunk_url, host=spec.host)
        write_bytes(path=self.seed / PROJECT_FILE, data=trunk_settings)
        write_markers(root=self.seed, markers=spec.trunk_markers)
        write_installer_lock(root=self.seed, lock=spec.trunk_lock)
        self.trunk_base = self._commit_all(message="the trunk's settings and markers")
        write_bytes(path=self.seed / TRUNK_TIP_FILE, data=b"the trunk tip\n")
        self.trunk_tip = self._commit_all(message="the trunk tip")
        self.git(cwd=self.seed, args=["remote", "add", REMOTE_ORIGIN, self.remote.as_posix()])
        self.git(cwd=self.seed, args=[GIT_PUSH, REMOTE_ORIGIN, TRUNK_BRANCH])
        self.git(cwd=base, args=["clone", self.remote.as_posix(), self.project.as_posix()])
        self.git(cwd=self.project, args=["config", "core.hooksPath", self.hooks.as_posix()])
        tree_url = self.source_url if spec.tree_source_url is None else spec.tree_source_url
        tree_settings = settings_bytes(mode=spec.tree_mode, source_url=tree_url, host=spec.host)
        write_bytes(path=self.project / PROJECT_FILE, data=tree_settings)
        write_markers(root=self.project, markers=spec.tree_markers)
        write_installer_lock(root=self.project, lock=spec.tree_lock)
        common = self.git(cwd=self.project, args=["rev-parse", "--git-common-dir"])
        self.common = (self.project / common).resolve()
        self.result = self.common / RESULT_FILENAME
        self.lock = self.common / LOCK_FILENAME

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        return fixture_git(hooks=self.hooks, cwd=cwd, args=args)

    def _commit_all(self, *, message: str) -> str:
        self.git(cwd=self.seed, args=["add", "-A"])
        self.git(cwd=self.seed, args=["commit", "-m", message])
        return self.git(cwd=self.seed, args=["rev-parse", "HEAD"])

    def write_record(self, *, record: Optional[Mapping[str, object]]) -> None:
        if record is None:
            self.result.unlink(missing_ok=True)
        else:
            write_bytes(path=self.result, data=json_bytes(document=dict(record)))

    def write_available(self) -> None:
        self.write_record(record=available_record())

    def write_result_bytes(self, *, data: Optional[bytes]) -> None:
        if data is None:
            self.result.unlink(missing_ok=True)
        else:
            write_bytes(path=self.result, data=data)

    def result_bytes(self) -> Optional[bytes]:
        return self.result.read_bytes() if self.result.exists() else None

    def record(self) -> Any:
        return json.loads(s=self.result.read_text(encoding=TEXT_ENCODING))

    def commit_on(self, *, parent: str, name: str) -> str:
        """A commit of the seed clone on `parent` adding the file `name` (the other machine's own commit)."""
        self.git(cwd=self.seed, args=["checkout", "-q", "--detach", parent])
        write_bytes(path=self.seed / name, data=f"{name}{LINE_FEED}".encode(encoding=TEXT_ENCODING))
        return self._commit_all(message=f"add {name}")

    def push_branch(self, *, commit: str, branch: str = TARGET_BRANCH) -> None:
        """The other machine pushes `commit` to `branch` of the remote (a create or a fast-forward)."""
        self.git(cwd=self.seed, args=[GIT_PUSH, REMOTE_ORIGIN, f"{commit}:{HEADS_PREFIX}{branch}"])

    def remote_tip(self, *, branch: str = TARGET_BRANCH) -> Optional[str]:
        listed = self.git(cwd=self.base, args=["ls-remote", self.remote.as_posix(), f"{HEADS_PREFIX}{branch}"])
        return listed.split()[0] if listed else None

    def project_has(self, *, commit: str) -> bool:
        completed = run_bounded(argv=[GIT_PROGRAM, "cat-file", "-e", f"{commit}^{{commit}}"], cwd=self.project)
        return completed.returncode == GIT_SUCCESS

    def break_remote(self) -> None:
        """The remote fails: its directory is moved away, so a push to it cannot run."""
        self.remote.rename(target=self.base / GONE_REMOTE_DIR_NAME)

    def configure_identity(self) -> None:
        """Issue #95 design D9: the project clone's own committer and no signing, so the settings commit made in a
        worktree of the clone needs no setting of this host."""
        for name, value in (("user.name", "test"), ("user.email", "test@example.invalid"), ("commit.gpgSign", "false")):
            self.git(cwd=self.project, args=["config", name, value])

    def advance_trunk(self, *, mode: str) -> str:
        """The other machine moves the trunk on after the project cloned: a commit setting the trunk's `update.mode`
        to `mode`, pushed; returns the new tip."""
        self.git(cwd=self.seed, args=["checkout", "-q", TRUNK_BRANCH])
        trunk_settings = settings_bytes(mode=mode, source_url=self.trunk_url, host=self.spec.host)
        write_bytes(path=self.seed / PROJECT_FILE, data=trunk_settings)
        self.trunk_tip = self._commit_all(message=f"the trunk's update.mode {mode}")
        self.git(cwd=self.seed, args=[GIT_PUSH, REMOTE_ORIGIN, TRUNK_BRANCH])
        return self.trunk_tip

    def worktrees(self) -> List[Path]:
        """The project clone's registered worktrees, its own first (`git worktree list --porcelain`)."""
        listed = self.git(cwd=self.project, args=[GIT_WORKTREE, "list", "--porcelain"])
        return [
            Path(line[len(WORKTREE_LINE_PREFIX) :]).resolve()
            for line in listed.splitlines()
            if line.startswith(WORKTREE_LINE_PREFIX)
        ]

    def local_branches(self) -> List[str]:
        """The project clone's local branches, as full ref names."""
        return self.git(cwd=self.project, args=["for-each-ref", "--format=%(refname)", HEADS_PREFIX]).splitlines()

    def remote_git(self, *, args: Sequence[str]) -> str:
        """One git command in the bare remote."""
        return self.git(cwd=self.base, args=[f"--git-dir={self.remote.as_posix()}", *args])

    def remote_blob(self, *, commit: str, path: Path) -> bytes:
        """The exact bytes of `path` at `commit` in the bare remote."""
        completed = REAL_RUN(
            args=[GIT_PROGRAM, f"--git-dir={self.remote.as_posix()}", "show", f"{commit}:{path.as_posix()}"],
            cwd=str(self.base),
            env=environment_without_git_variables(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )
        assert completed.returncode == GIT_SUCCESS, f"git show {commit}:{path.as_posix()} exited {completed.returncode}"
        return bytes(completed.stdout)


# --- Loading --------------------------------------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{module.__name__} defines no {name} (design D2)"


def load_by_path(*, location: Path, names: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The module at `location`, loaded afresh under a name of its own that `sys.modules` holds until the test ends
    (`dataclasses._is_type`, Python 3.14, reads a class's module from there), with each of `names` asserted."""
    name = f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    require(module=module, names=names)
    return module


def load_script(*, monkeypatch: pytest.MonkeyPatch, names: Sequence[str] = STEP_NAMES) -> ModuleType:
    assert SCRIPT.is_file(), MISSING_SCRIPT
    return load_by_path(location=SCRIPT, names=names, monkeypatch=monkeypatch)


def load_script_copy(*, monkeypatch: pytest.MonkeyPatch, directory: Path, wrappers: Sequence[str]) -> ModuleType:
    """The script loaded from a copy in `directory`, beside copies of its three siblings and an empty file of each of
    `wrappers` (design D2: the wrapper is the one beside the script). The script is loaded from its own directory
    first, so its siblings are already imported from there; `sys.path` is restored when the test ends."""
    load_script(monkeypatch=monkeypatch)
    directory.mkdir(parents=True)
    for name in (SCRIPT.name, *SIBLING_NAMES):
        shutil.copyfile(src=SCRIPTS_DIR / name, dst=directory / name)
    for wrapper in wrappers:
        write_bytes(path=directory / wrapper, data=b"")
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_PATH, value=list(sys.path))
    return load_by_path(location=directory / SCRIPT.name, names=STEP_NAMES, monkeypatch=monkeypatch)


def set_marker(*, monkeypatch: pytest.MonkeyPatch, present: bool) -> None:
    """Put the test marker in `sys._xoptions`, as `-X sff_test_marker` does, or take it out, until the test ends."""
    if present:
        monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)
    else:
        monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


# --- The lock -------------------------------------------------------------------------------------------------------


@contextlib.contextmanager
def held_lock(*, semaphore: ModuleType, path: Path) -> Iterator[None]:
    """The lock file at `path`, held by this process through its own descriptor until the block ends."""
    descriptor = os.open(path=str(path), flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)
    try:
        assert semaphore.try_lock(fd=descriptor), "the test could not take the free lock file"
        yield
    finally:
        semaphore.unlock(fd=descriptor)
        os.close(fd=descriptor)


def lock_is_free(*, semaphore: ModuleType, path: Path) -> bool:
    """Whether a fresh descriptor takes the lock file at once (released again at once)."""
    descriptor = os.open(path=str(path), flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)
    try:
        taken = bool(semaphore.try_lock(fd=descriptor))
        if taken:
            semaphore.unlock(fd=descriptor)
        return taken
    finally:
        os.close(fd=descriptor)


def lock_context(*, held: bool, semaphore: ModuleType, path: Path) -> ContextManager[None]:
    return held_lock(semaphore=semaphore, path=path) if held else contextlib.nullcontext()


# --- The process recorder -------------------------------------------------------------------------------------------


class Answer:
    """How the recorder answers one call: an exit status and the bytes of each stream."""

    def __init__(self, *, returncode: int = GIT_SUCCESS, stdout: bytes = b"", stderr: bytes = b"") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


@dataclass
class RecordedRun:
    """One `subprocess.run` call: its argument vector and its keyword arguments."""

    argv: List[str]
    kwargs: Dict[str, Any]


def is_git(*, argv: Sequence[str]) -> bool:
    return bool(argv) and Path(argv[0]).stem.lower() == GIT_PROGRAM


def is_wrapper_run(*, argv: Sequence[str]) -> bool:
    """A wrapper started by `WrapperRunner`: this interpreter (design D2)."""
    return bool(argv) and argv[0] == sys.executable


class ProcessRecord:
    def __init__(self) -> None:
        self.runs: List[RecordedRun] = []

    def pushes(self) -> List[List[str]]:
        return [run.argv for run in self.runs if is_git(argv=run.argv) and GIT_PUSH in run.argv]

    def wrapper_runs(self) -> List[RecordedRun]:
        return [run for run in self.runs if is_wrapper_run(argv=run.argv)]


def argv_of(*, args: Sequence[Any], kwargs: Mapping[str, Any]) -> List[str]:
    command = args[0] if args else kwargs.get(KWARG_ARGS, ())
    if isinstance(command, (str, bytes, os.PathLike)):
        return [os.fsdecode(filename=command)]
    return [os.fsdecode(filename=part) for part in command]


def deliver(*, target: Any, data: bytes, captured: bool, text: bool) -> Any:
    """`data` handed to one stream as `subprocess.run` would: returned when the call captures the stream, else
    written into the file object or descriptor the call names (and None returned)."""
    decoded = data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    if captured or (isinstance(target, int) and target == subprocess.PIPE):
        return decoded if text else data
    if hasattr(target, ATTRIBUTE_WRITE):
        binary = BINARY_MODE_LETTER in str(getattr(target, ATTRIBUTE_MODE, BINARY_MODE_LETTER))
        target.write(data if binary else decoded)
        target.flush()
        return None
    if isinstance(target, int) and target >= 0:
        os.write(target, data)
    return None


def answer_call(*, answer: Answer, argv: List[str], kwargs: Mapping[str, Any]) -> subprocess.CompletedProcess[Any]:
    captured = bool(kwargs.get(KWARG_CAPTURE_OUTPUT))
    text = any(kwargs.get(name) for name in TEXT_MODE_KWARGS)
    stdout = deliver(target=kwargs.get(KWARG_STDOUT), data=answer.stdout, captured=captured, text=text)
    stderr = deliver(target=kwargs.get(KWARG_STDERR), data=answer.stderr, captured=captured, text=text)
    if kwargs.get(KWARG_CHECK) and answer.returncode != GIT_SUCCESS:
        raise subprocess.CalledProcessError(returncode=answer.returncode, cmd=argv, output=stdout, stderr=stderr)
    return subprocess.CompletedProcess(args=argv, returncode=answer.returncode, stdout=stdout, stderr=stderr)


def answer_nothing(*, argv: List[str]) -> Optional[Answer]:
    """Delegate every call to the real `subprocess.run`."""
    return None


def answer_wrapper_with_no_issue(*, argv: List[str]) -> Optional[Answer]:
    """A wrapper call prints an empty JSON list and exits 0; git runs for real."""
    return Answer(stdout=json_bytes(document=[])) if is_wrapper_run(argv=argv) else None


CLAIM_FREE_TEXT = json_text(document={JSON_NUMBER: ARGV_NUMBER, JSON_STATE: GITHUB_OPEN, JSON_CLAIMED: False})


def answer_wrapper_claim_free(*, argv: List[str]) -> Optional[Answer]:
    """A wrapper call answers as `claim-check` of an open, unclaimed issue: exit 3."""
    if not is_wrapper_run(argv=argv):
        return None
    return Answer(returncode=CLAIM_FREE_EXIT, stdout=CLAIM_FREE_TEXT.encode(encoding=TEXT_ENCODING))


@contextlib.contextmanager
def recording_processes(*, answer: Callable[..., Optional[Answer]] = answer_nothing) -> Iterator[ProcessRecord]:
    """Record every `subprocess.run` call; answer what `answer(argv=...)` scripts, delegate the rest."""
    record = ProcessRecord()
    original_run = subprocess.run

    def recording_run(*args: Any, **kwargs: Any) -> Any:
        argv = argv_of(args=args, kwargs=kwargs)
        record.runs.append(RecordedRun(argv=argv, kwargs=dict(kwargs)))
        scripted = answer(argv=argv)
        if scripted is None:
            return original_run(*args, **kwargs)
        return answer_call(answer=scripted, argv=argv, kwargs=kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=recording_run)
        yield record


def assert_leased(*, pushes: Sequence[Sequence[str]]) -> None:
    """Design D6: every push carries one lease, and none is forced."""
    for push in pushes:
        leases = [part for part in push if part.startswith(LEASE_PREFIX)]
        assert len(leases) == 1, f"a push without exactly one lease: {push} (AC-3.4: never without a lease)"
        assert not FORCE_OPTIONS.intersection(push), f"a forced push: {push}"
        assert not any(part.startswith(FORCED_REFSPEC_PREFIX) for part in push), f"a forced refspec: {push}"


# --- The fake forge ---------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class IssueView:
    """An issue as the forge interface answers it: its number, title, state (open or closed) and label names."""

    number: int
    title: str
    state: str
    labels: Tuple[str, ...]


@dataclass
class ModelIssue:
    number: int
    title: str
    state: str
    labels: List[str]
    body: str = ""
    comments: List[str] = field(default_factory=list)

    def view(self) -> IssueView:
        return IssueView(number=self.number, title=self.title, state=self.state, labels=tuple(self.labels))


@dataclass(frozen=True)
class ForgeCall:
    operation: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True)
class Concurrent:
    """AC-2.1: the open issues for the target that every machine's create leaves, all shown by the list after this
    run's create, and `own`, the number this run's create returns."""

    own: int
    numbers: FrozenSet[int]


class FakeForge:
    """The forge interface over a model of issues, labels, claims and open update PRs; every call is recorded before
    it is answered. `failing` names operations that raise the script's `ForgeCallError`, `failing_labels` the labels
    whose create raises it; `after_claim` runs after a successful claim (another machine acting meanwhile).
    `lagging_lists` keeps every issue a create makes out of that many list answers after it, as GitHub's list did in
    DL-024; `unlabelled_creates` makes a create drop its labels, so the issue exists and no label list shows it.
    Issue #95: `timeline`, when set, receives each call's operation in order; `on_create_pr` runs at a PR create with
    its head; a created PR is numbered from `next_pr`."""

    def __init__(self, *, error_type: Callable[..., BaseException], next_number: int = FIRST_CREATED_NUMBER) -> None:
        self.error_type = error_type
        self.next_number = next_number
        self.next_pr = SETTINGS_PR_NUMBER
        self.timeline: Optional[List[str]] = None
        self.on_create_pr: Optional[Callable[..., None]] = None
        self.issues: Dict[int, ModelIssue] = {}
        self.labels: Set[str] = set()
        self.claims: Dict[int, str] = {}
        self.open_prs: Dict[str, List[int]] = {}
        self.calls: List[ForgeCall] = []
        self.failing: Set[str] = set()
        self.failing_labels: Set[str] = set()
        self.refuse_claims = False
        self.after_claim: Optional[Callable[[], None]] = None
        self.concurrent: Optional[Concurrent] = None
        self.lagging_lists = 0
        self.unlabelled_creates = False
        #: The issues a list still leaves out, by number: how many list answers more.
        self.hidden: Dict[int, int] = {}

    # The model.
    def add_issue(
        self, *, number: int, title: str, state: str = ISSUE_OPEN, labels: Sequence[str] = (LABEL_UPDATE,)
    ) -> None:
        self.issues[number] = ModelIssue(number=number, title=title, state=state, labels=list(labels))

    def add_update_issue(self, *, number: int, tag: str, state: str = ISSUE_OPEN, waiting: bool = False) -> None:
        labels = [LABEL_UPDATE, LABEL_AWAITING] if waiting else [LABEL_UPDATE]
        self.add_issue(number=number, title=update_title(tag=tag), state=state, labels=labels)

    def add_pr(self, *, branch: str, number: int) -> None:
        self.open_prs.setdefault(branch, []).append(number)

    def _note(self, *, operation: str, **arguments: Any) -> None:
        self.calls.append(ForgeCall(operation=operation, arguments=arguments))
        if self.timeline is not None:
            self.timeline.append(operation)
        if operation in self.failing:
            raise self.error_type(message=f"{SIMULATED_FAILURE} {operation}")

    def _issue(self, *, number: int) -> ModelIssue:
        if number not in self.issues:
            raise self.error_type(message=f"issue #{number} does not exist")
        return self.issues[number]

    # The forge interface (the module docstring's seam).
    def list_issues(self, *, label: str, state: str) -> List[IssueView]:
        self._note(operation=OP_LIST_ISSUES, label=label, state=state)
        found = [
            issue.view()
            for issue in self.issues.values()
            if label in issue.labels and issue.state == state and issue.number not in self.hidden
        ]
        self.hidden = {number: lists - 1 for number, lists in self.hidden.items() if lists > 1}
        return sorted(found, key=lambda view: view.number, reverse=True)

    def read_issue(self, *, number: int) -> IssueView:
        self._note(operation=OP_READ_ISSUE, number=number)
        return self._issue(number=number).view()

    def create_issue(self, *, title: str, body: str, labels: Sequence[str]) -> int:
        self._note(operation=OP_CREATE_ISSUE, title=title, body=body, labels=tuple(labels))
        if self.concurrent is None:
            number = self.next_number
            self.next_number += 1
            others: FrozenSet[int] = frozenset()
        else:
            number = self.concurrent.own
            others = self.concurrent.numbers - {number}
        kept: List[str] = [] if self.unlabelled_creates else list(labels)
        for other in others:
            self.issues[other] = ModelIssue(number=other, title=title, state=ISSUE_OPEN, labels=list(kept))
        self.issues[number] = ModelIssue(number=number, title=title, state=ISSUE_OPEN, labels=list(kept), body=body)
        if self.lagging_lists:
            self.hidden.update({created: self.lagging_lists for created in {number, *others}})
        return number

    def comment_issue(self, *, number: int, body: str) -> None:
        self._note(operation=OP_COMMENT, number=number, body=body)
        self._issue(number=number).comments.append(body)

    def close_issue(self, *, number: int) -> None:
        self._note(operation=OP_CLOSE, number=number)
        self._issue(number=number).state = ISSUE_CLOSED

    def retitle_issue(self, *, number: int, title: str, body: str) -> None:
        self._note(operation=OP_RETITLE, number=number, title=title, body=body)
        issue = self._issue(number=number)
        issue.title = title
        issue.body = body

    def add_label(self, *, number: int, label: str) -> None:
        self._note(operation=OP_ADD_LABEL, number=number, label=label)
        issue = self._issue(number=number)
        if label not in issue.labels:
            issue.labels.append(label)

    def open_update_prs(self, *, branch: str) -> List[int]:
        self._note(operation=OP_OPEN_PRS, branch=branch)
        return list(self.open_prs.get(branch, ()))

    def create_label(self, *, name: str, color: str, description: str) -> None:
        self._note(operation=OP_CREATE_LABEL, name=name, color=color, description=description)
        if name in self.failing_labels:
            raise self.error_type(message=f"{SIMULATED_FAILURE} label create {name}")
        self.labels.add(name)

    def has_live_claim(self, *, number: int) -> bool:
        self._note(operation=OP_HAS_LIVE_CLAIM, number=number)
        return number in self.claims

    def claim(self, *, number: int, run_id: str, host: Optional[str] = None) -> bool:
        self._note(operation=OP_CLAIM, number=number, run_id=run_id, host=host)
        holder = self.claims.get(number)
        if self.refuse_claims or (holder is not None and holder != run_id):
            return False
        self.claims[number] = run_id
        if self.after_claim is not None:
            self.after_claim()
        return True

    def release(self, *, number: int, run_id: str, host: Optional[str] = None) -> None:
        self._note(operation=OP_RELEASE, number=number, run_id=run_id, host=host)
        if self.claims.get(number) not in (None, run_id):
            raise self.error_type(message=f"issue #{number} is claimed by another claimer")
        self.claims.pop(number, None)

    # Issue #95 design D2: the operations added.
    def remove_label(self, *, number: int, label: str) -> None:
        self._note(operation=OP_REMOVE_LABEL, number=number, label=label)
        issue = self._issue(number=number)
        if label in issue.labels:
            issue.labels.remove(label)

    def create_pull_request(self, *, head: str, base: str, title: str, body: str) -> int:
        self._note(operation=OP_CREATE_PR, head=head, base=base, title=title, body=body)
        if self.on_create_pr is not None:
            self.on_create_pr(head=head)
        number = self.next_pr
        self.next_pr += 1
        self.open_prs.setdefault(head, []).append(number)
        return number

    def close_pull_request(self, *, number: int) -> None:
        self._note(operation=OP_CLOSE_PR, number=number)
        for numbers in self.open_prs.values():
            if number in numbers:
                numbers.remove(number)

    def delete_branch(self, *, branch: str) -> None:
        self._note(operation=OP_DELETE_BRANCH, branch=branch)

    # The record.
    def operations(self) -> List[str]:
        return [call.operation for call in self.calls]

    def calls_of(self, *, operation: str) -> List[ForgeCall]:
        return [call for call in self.calls if call.operation == operation]

    def writes(self) -> List[ForgeCall]:
        return [call for call in self.calls if call.operation in WRITE_OPERATIONS]

    def position(self, *, operation: str, **arguments: Any) -> int:
        """The index of the first call of `operation` whose arguments include `arguments`."""
        for index, call in enumerate(self.calls):
            if call.operation == operation and all(call.arguments.get(k) == v for k, v in arguments.items()):
                return index
        raise AssertionError(f"no {operation} call with {arguments}: {self.operations()}")


# --- Running a step ---------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    code: object
    out: str
    err: str


class Harness:
    """The script's `main` run in-process from the world's project, its forge the current `FakeForge`, injected by
    replacing the module attribute `make_forge` (the seam of the module docstring)."""

    def __init__(
        self,
        *,
        script: ModuleType,
        world: World,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        require(module=script, names=(NAME_MAIN, NAME_MAKE_FORGE, NAME_FORGE_CALL_ERROR))
        self.script = script
        self.world = world
        self.capsys = capsys
        self.caplog = caplog
        self.forge = FakeForge(error_type=script.ForgeCallError)
        monkeypatch.setattr(target=script, name=NAME_MAKE_FORGE, value=self._make_forge)
        monkeypatch.chdir(path=world.project)
        caplog.set_level(level=logging.DEBUG)

    def new_forge(self, *, next_number: int = FIRST_CREATED_NUMBER) -> FakeForge:
        self.forge = FakeForge(error_type=self.script.ForgeCallError, next_number=next_number)
        return self.forge

    def _make_forge(self, **kwargs: Any) -> FakeForge:
        return self.forge

    def run(self, *, argv: Sequence[str]) -> Outcome:
        self.capsys.readouterr()
        self.caplog.clear()
        try:
            code: object = self.script.main(argv=list(argv))
        except SystemExit as exit_request:
            code = exit_request.code
        streams = self.capsys.readouterr()
        return Outcome(code=code, out=streams.out, err=streams.err + self.caplog.text)


def make_harness(
    *,
    tmp_path: Path,
    source: FrameworkSource,
    spec: WorldSpec,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> Tuple[ModuleType, World, Harness]:
    """The script loaded, a world built from `spec` with an `available` record for the target, and a harness."""
    script = load_script(monkeypatch=monkeypatch)
    world = World(base=tmp_path, source=source, spec=spec)
    world.write_available()
    harness = Harness(script=script, world=world, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
    return script, world, harness


def assert_outcome(*, outcome: Outcome, code: int, line: str) -> None:
    assert outcome.code == code, f"exit {outcome.code!r}, expected {code}: {outcome.out}{outcome.err}"
    assert outcome.out == f"{line}{LINE_FEED}", f"standard output {outcome.out!r}; expected the one line {line!r}"


def assert_outcome_prefix(*, outcome: Outcome, code: int, prefix: str) -> None:
    assert outcome.code == code, f"exit {outcome.code!r}, expected {code}: {outcome.out}{outcome.err}"
    lines = outcome.out.splitlines()
    assert outcome.out.endswith(LINE_FEED) and len(lines) == 1, f"standard output {outcome.out!r}: not one line"
    assert lines[0].startswith(prefix) and len(lines[0]) > len(prefix), f"{lines[0]!r} is not {prefix!r}<reason>"


def assert_silent(*, outcome: Outcome, code: int) -> None:
    """An error or a usage error: its status, and nothing on standard output (design D2)."""
    assert outcome.code == code, f"exit {outcome.code!r}, expected {code}: {outcome.out}{outcome.err}"
    assert outcome.out == NO_OUTPUT, f"standard output {outcome.out!r} after exit {code}"


@dataclass
class VirtualClock:
    """The script's `_now` and `_pause` in the rows of a lagging list (DL-024): only a pause moves the time, and every
    pause is recorded, so no row sleeps."""

    time: float = 0.0
    pauses: List[float] = field(default_factory=list)

    def now(self) -> float:
        return self.time

    def pause(self, *, seconds: float) -> None:
        self.pauses.append(seconds)
        self.time += seconds


def install_clock(*, script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> VirtualClock:
    """A `VirtualClock` in place of the script's `_now` and `_pause`, each asserted to exist first."""
    require(module=script, names=(NAME_NOW, NAME_PAUSE))
    clock = VirtualClock()
    monkeypatch.setattr(target=script, name=NAME_NOW, value=clock.now)
    monkeypatch.setattr(target=script, name=NAME_PAUSE, value=clock.pause)
    return clock


# --- The body (design D5) ---------------------------------------------------------------------------------------------


def longest_backtick_run(*, text: str) -> int:
    return max((len(run) for run in re.findall(pattern=r"`+", string=text)), default=0)


def fenced_position(*, body: str, message: str) -> int:
    """Where `body` holds `message` alone in a fenced code block whose fence is longer than the message's longest
    backtick run and at least three backticks; -1 when it does not."""
    shortest = max(MINIMUM_FENCE, longest_backtick_run(text=message) + 1)
    pattern = re.compile(pattern=f"^(`{{{shortest},}})\n{re.escape(pattern=message)}\n+\\1$", flags=re.MULTILINE)
    match = pattern.search(string=body)
    return -1 if match is None else match.start()


def contract_paragraph(*, tag: str, contract: str) -> str:
    """Issue #173 design D10: the paragraph naming `tag` and its contract line in a code span."""
    return BODY_CONTRACT_FORMAT.format(tag=tag, span=CONTRACT_SPAN.format(contract=contract))


def assert_contract_paragraph(*, body: str, tag: str, contract: str) -> None:
    """Issue #173 AC-4.2 (design D10): `## Releases crossed` once, and between it and the first `### ` line exactly one
    paragraph, the contract line `contract` of the target `tag` in a code span."""
    lines = body.split(sep=LINE_FEED)
    assert lines.count(RELEASES_HEADING) == 1, f"the body has no one {RELEASES_HEADING}: {body}"
    start = lines.index(RELEASES_HEADING)
    releases = [index for index in range(start + 1, len(lines)) if lines[index].startswith(RELEASE_HEADING_PREFIX)]
    end = releases[0] if releases else len(lines)
    paragraphs = [line for line in lines[start + 1 : end] if line]
    expected = contract_paragraph(tag=tag, contract=contract)
    assert paragraphs == [expected], (
        f"under {RELEASES_HEADING}, before the first release: {paragraphs}; expected [{expected!r}]: {body}"
    )


def assert_update_body(*, body: str, mode: str, crossed: Sequence[str], contract: str) -> None:
    """AC-1.5: the provenance lines first; issue #173 AC-4.2: the target's contract paragraph under
    `## Releases crossed`, before the first release; then, in tag order, a heading and the fenced message of each
    release crossed; no message of any other tag."""
    lines = body.split(sep=LINE_FEED)
    assert lines[:3] == [ORIGIN_LINE, SUBJECT_LINE, RATIONALE_LINE.format(mode=mode)], body
    assert_contract_paragraph(body=body, tag=TARGET_TAG, contract=contract)
    positions: List[int] = []
    for tag in crossed:
        heading = re.search(pattern=f"^{re.escape(pattern=HEADING.format(tag=tag))}$", string=body, flags=re.MULTILINE)
        assert heading is not None, f"the body has no line {HEADING.format(tag=tag)!r}: {body}"
        fenced = fenced_position(body=body, message=MESSAGE_OF[tag])
        assert fenced > heading.start(), f"the body holds no fenced message of {tag} after its heading: {body}"
        positions.extend((heading.start(), fenced))
    assert positions == sorted(positions), f"the releases crossed are not in tag order: {body}"
    for tag, message in SOURCE_TAGS:
        if tag not in crossed:
            assert message.splitlines()[0] not in body, f"the body holds the message of {tag}: {body}"
            assert HEADING.format(tag=tag) not in lines, f"the body has a heading for {tag}: {body}"


# --- The seeds of the properties --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SeedIssue:
    number: int
    title: str
    waiting: bool
    labelled: bool = True


def seed_issues(*, forge: FakeForge, issues: Sequence[SeedIssue], state: str) -> None:
    for issue in issues:
        labels = [LABEL_UPDATE] if issue.labelled else []
        if issue.waiting:
            labels.append(LABEL_AWAITING)
        forge.add_issue(number=issue.number, title=issue.title, state=state, labels=labels)


ISSUE_NUMBERS = st.integers(min_value=1, max_value=ISSUE_NUMBER_LIMIT)
CLOSED_TITLES = st.just(value=TARGET_TITLE) | st.sampled_from(elements=ANY_TITLES)


@st.composite
def open_sets_with_a_target(draw: st.DrawFn) -> Tuple[SeedIssue, ...]:
    """AC-1.4: open issues labelled `framework-update`, update titles and decoys, one of the target or newer."""
    numbers = draw(strategy=st.lists(elements=ISSUE_NUMBERS, min_size=1, max_size=SET_MAX_SIZE, unique=True))
    titles = [draw(strategy=st.sampled_from(elements=ANY_TITLES)) for _ in numbers]
    chosen = draw(strategy=st.integers(min_value=0, max_value=len(numbers) - 1))
    titles[chosen] = update_title(tag=draw(strategy=st.sampled_from(elements=TARGET_OR_NEWER)))
    return tuple(
        SeedIssue(number=number, title=title, waiting=draw(strategy=st.booleans()))
        for number, title in zip(numbers, titles)
    )


@st.composite
def concurrent_creates(draw: st.DrawFn) -> Concurrent:
    """AC-2.1: the numbers every machine's create leaves open for the target, and this run's own among them."""
    numbers = draw(strategy=st.lists(elements=ISSUE_NUMBERS, min_size=1, max_size=SET_MAX_SIZE, unique=True))
    return Concurrent(own=draw(strategy=st.sampled_from(elements=numbers)), numbers=frozenset(numbers))


@dataclass(frozen=True)
class RetargetCase:
    issues: Tuple[SeedIssue, ...]
    pr_for_lowest: bool
    decoy_prs: bool


@st.composite
def older_sets(draw: st.DrawFn) -> RetargetCase:
    """AC-5.2, AC-5.3: open issues of older tags only (and decoys), with or without an update PR for the lowest."""
    numbers = draw(strategy=st.lists(elements=ISSUE_NUMBERS, min_size=1, max_size=SET_MAX_SIZE, unique=True))
    titles = [draw(strategy=st.sampled_from(elements=OLDER_AND_DECOY_TITLES)) for _ in numbers]
    chosen = draw(strategy=st.integers(min_value=0, max_value=len(numbers) - 1))
    titles[chosen] = update_title(tag=draw(strategy=st.sampled_from(elements=OLDER_THAN_TARGET)))
    issues = tuple(
        SeedIssue(number=number, title=title, waiting=draw(strategy=st.booleans()))
        for number, title in zip(numbers, titles)
    )
    return RetargetCase(
        issues=issues, pr_for_lowest=draw(strategy=st.booleans()), decoy_prs=draw(strategy=st.booleans())
    )


@st.composite
def closed_sets(draw: st.DrawFn) -> Tuple[SeedIssue, ...]:
    """AC-5.4: closed issues, labelled or not, update titles (the target's often) and decoys."""
    numbers = draw(strategy=st.lists(elements=ISSUE_NUMBERS, max_size=SET_MAX_SIZE, unique=True))
    return tuple(
        SeedIssue(
            number=number,
            title=draw(strategy=CLOSED_TITLES),
            waiting=False,
            labelled=draw(strategy=st.booleans()),
        )
        for number in numbers
    )


def arrange_retarget_case(*, forge: FakeForge, case: RetargetCase) -> Tuple[SeedIssue, str]:
    """The case's open issues and update PRs in the model; the lowest-numbered update issue and its older tag."""
    seed_issues(forge=forge, issues=case.issues, state=ISSUE_OPEN)
    updates = [issue for issue in case.issues if issue.title in TAG_OF_TITLE]
    lowest = min(updates, key=lambda issue: issue.number)
    old = TAG_OF_TITLE[lowest.title]
    if case.pr_for_lowest:
        forge.add_pr(branch=update_branch(tag=old), number=PR_NUMBER)
    if case.decoy_prs:
        for tag in sorted({TAG_OF_TITLE[issue.title] for issue in updates} - {old}):
            forge.add_pr(branch=update_branch(tag=tag), number=DECOY_PR_NUMBER)
    return lowest, old


# --- Arrangements of the forge model ----------------------------------------------------------------------------------


def arrange_nothing(*, world: World, forge: FakeForge) -> None:
    return None


def arrange_no_record(*, world: World, forge: FakeForge) -> None:
    world.write_record(record=None)


def arrange_found(*, world: World, forge: FakeForge) -> None:
    forge.add_update_issue(number=FOUND_NUMBER, tag=TARGET_TAG)


def arrange_reconciled(*, world: World, forge: FakeForge) -> None:
    forge.concurrent = Concurrent(own=FIRST_CREATED_NUMBER, numbers=frozenset({LOWER_NUMBER, FIRST_CREATED_NUMBER}))


def arrange_retarget(*, world: World, forge: FakeForge) -> None:
    forge.add_update_issue(number=OLDER_NUMBER, tag=MIDDLE_TAG)


def arrange_waiting_pr(*, world: World, forge: FakeForge) -> None:
    arrange_retarget(world=world, forge=forge)
    forge.add_pr(branch=update_branch(tag=MIDDLE_TAG), number=PR_NUMBER)


def arrange_skipped(*, world: World, forge: FakeForge) -> None:
    forge.add_update_issue(number=FOUND_NUMBER, tag=TARGET_TAG, state=ISSUE_CLOSED)


def arrange_list_fails(*, world: World, forge: FakeForge) -> None:
    forge.failing.add(OP_LIST_ISSUES)


def arrange_take(*, world: World, forge: FakeForge) -> None:
    forge.add_update_issue(number=TAKE_NUMBER, tag=TARGET_TAG)


def arrange_take_over(*, world: World, forge: FakeForge) -> None:
    arrange_take(world=world, forge=forge)
    world.push_branch(commit=world.trunk_base)


def arrange_take_closed(*, world: World, forge: FakeForge) -> None:
    forge.add_update_issue(number=TAKE_NUMBER, tag=TARGET_TAG, state=ISSUE_CLOSED)


def arrange_take_waiting(*, world: World, forge: FakeForge) -> None:
    forge.add_update_issue(number=TAKE_NUMBER, tag=TARGET_TAG, waiting=True)


def arrange_hold(*, world: World, forge: FakeForge) -> None:
    forge.add_issue(number=HOLD_NUMBER, title=HOLD_TITLE, labels=(LABEL_HOLD,))


def arrange_take_hold(*, world: World, forge: FakeForge) -> None:
    arrange_take(world=world, forge=forge)
    arrange_hold(world=world, forge=forge)


def arrange_take_check_fails(*, world: World, forge: FakeForge) -> None:
    arrange_take(world=world, forge=forge)
    forge.failing.add(OP_HAS_LIVE_CLAIM)


def arrange_foreign_title(*, world: World, forge: FakeForge) -> None:
    forge.add_issue(number=TAKE_NUMBER, title=DECOY_TITLES[0])


def arrange_no_update_label(*, world: World, forge: FakeForge) -> None:
    forge.add_issue(number=TAKE_NUMBER, title=TARGET_TITLE, labels=())


def arrange_lower_issue(*, world: World, forge: FakeForge) -> None:
    arrange_take(world=world, forge=forge)
    forge.add_update_issue(number=LOWER_NUMBER, tag=TARGET_TAG)


def arrange_label_fails(*, world: World, forge: FakeForge) -> None:
    forge.failing_labels.add(LABEL_HOLD)


def arrange_everything_off(*, world: World, forge: FakeForge) -> None:
    """AC-6.3: an issue to take, an older one to retarget and a hold issue: anything a step under `on` would act on."""
    arrange_take(world=world, forge=forge)
    arrange_retarget(world=world, forge=forge)
    arrange_hold(world=world, forge=forge)


# --- AC-1.2, AC-1.3: nothing to file, landed --------------------------------------------------------------------------

#: AC-1.2: the result file's bytes (None: no file); none holds an `available` record.
NOT_AVAILABLE_CASES = (
    pytest.param(None, id="no-result-file"),
    pytest.param(json_bytes(document=current_record()), id="current"),
    pytest.param(json_bytes(document=cooldown_record()), id="held-cooldown"),
    pytest.param(json_bytes(document=held_record(tag=TARGET_TAG, reason=REASON_SKIPPED)), id="held-skipped"),
    pytest.param(
        json_bytes(document=in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=False)), id="in-progress"
    ),
    pytest.param(NOT_JSON_BYTES, id="no-record-at-all"),
)


@pytest.mark.parametrize(argnames="result", argvalues=NOT_AVAILABLE_CASES)
def test_file_without_available_record_changes_nothing(
    result: Optional[bytes],
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.2: with any record but `available`, or none, `file` makes no forge call, leaves the result file's bytes
    as they were, prints `nothing to file` and exits 0, beside an older open update issue it would otherwise
    retarget."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    world.write_result_bytes(data=result)
    arrange_retarget(world=world, forge=harness.forge)
    outcome = harness.run(argv=FILE_ARGV)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_NOTHING)
    assert harness.forge.calls == [], harness.forge.operations()
    assert world.result_bytes() == result


#: AC-1.3: (the trunk's markers, the working tree's, whether the trunk carries the target).
LANDED_CASES = (
    pytest.param(Markers(claude=TARGET_TAG), Markers(claude=INSTALLED_TAG), True, id="claude-marker-at-the-tag"),
    pytest.param(Markers(claude=NEWER_TAG), Markers(claude=INSTALLED_TAG), True, id="claude-marker-newer"),
    pytest.param(Markers(kiro=TARGET_TAG), Markers(claude=INSTALLED_TAG), True, id="kiro-marker-only"),
    pytest.param(Markers(claude=INSTALLED_TAG, kiro=TARGET_TAG), Markers(claude=OLDER_TAG), True, id="greater-marker"),
    pytest.param(
        Markers(claude=TARGET_TAG), Markers(claude=OLDER_TAG, kiro=INSTALLED_TAG), True, id="working-tree-older"
    ),
    pytest.param(
        Markers(claude=INSTALLED_TAG), Markers(claude=TARGET_TAG), False, id="working-tree-carries-the-tag-trunk-not"
    ),
)


@pytest.mark.parametrize(argnames=("trunk_markers", "tree_markers", "landed"), argvalues=LANDED_CASES)
def test_file_exits_landed_when_trunk_carries_tag(
    trunk_markers: Markers,
    tree_markers: Markers,
    landed: bool,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.3: when the greater tag of the trunk's markers is the target or newer, `file` makes no forge call, writes
    no record and exits landed, whatever the working tree's markers hold; a working tree that carries the tag over a
    trunk that does not is not landed, and the issue is created."""
    spec = WorldSpec(trunk_markers=trunk_markers, tree_markers=tree_markers)
    _, world, harness = make_harness(
        tmp_path=tmp_path, source=framework_source, spec=spec, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )
    before = world.result_bytes()
    outcome = harness.run(argv=FILE_ARGV)
    if landed:
        assert_outcome(outcome=outcome, code=EXIT_LANDED, line=LINE_LANDED.format(tag=TARGET_TAG))
        assert harness.forge.calls == [], harness.forge.operations()
        assert world.result_bytes() == before
        return
    created = in_progress_line(tag=TARGET_TAG, number=FIRST_CREATED_NUMBER, how=HOW_CREATED)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=created)
    assert len(harness.forge.calls_of(operation=OP_CREATE_ISSUE)) == 1, harness.forge.operations()


# --- Issue #171 AC-2.1, UB-1, UB-4: the trunk's lock holds the tag ----------------------------------------------------

#: Issue #171 AC-2.1, UB-4 (design § Testing Strategy): (the trunk's installer lock, the working tree's, whether
#: `file` answers held `rolled-back`). The trunk's markers are `INSTALLED_TAG`, older than the target, in each world.
TRUNK_HOLD_CASES = (
    pytest.param(
        InstallerLock(release_tag=INSTALLED_TAG, holds=(MIDDLE_TAG, TARGET_TAG)),
        None,
        True,
        id="trunk-lock-holds-the-tag",
    ),
    pytest.param(InstallerLock(release_tag=INSTALLED_TAG), None, False, id="trunk-lock-without-held-releases"),
    pytest.param(
        InstallerLock(release_tag=INSTALLED_TAG, holds=(MIDDLE_TAG,)),
        None,
        False,
        id="trunk-lock-holds-an-older-tag-only",
    ),
    pytest.param(
        InstallerLock(release_tag=INSTALLED_TAG),
        InstallerLock(release_tag=OLDER_TAG, holds=(TARGET_TAG,)),
        False,
        id="working-tree-lock-holds-the-tag-trunk-lock-not",
    ),
)


def require_rolled_back(*, script: ModuleType) -> None:
    """Issue #171 design D2, D3: the names `file`'s held branch adds, each asserted before a row runs `file`, so every
    row fails on an assertion before the change: the reason, which is the check's constant, and the trunk's reader."""
    require(module=script, names=(NAME_REASON_ROLLED_BACK, NAME_TRUNK_HOLDS))
    check = script.framework_update_check
    require(module=check, names=(NAME_REASON_ROLLED_BACK,))
    assert script.REASON_ROLLED_BACK == REASON_ROLLED_BACK, repr(script.REASON_ROLLED_BACK)
    assert script.REASON_ROLLED_BACK == check.REASON_ROLLED_BACK, (script.REASON_ROLLED_BACK, check.REASON_ROLLED_BACK)


@pytest.mark.parametrize(argnames=("trunk_lock", "tree_lock", "held"), argvalues=TRUNK_HOLD_CASES)
def test_file_records_rolled_back_for_trunk_hold(
    trunk_lock: InstallerLock,
    tree_lock: Optional[InstallerLock],
    held: bool,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #171 AC-2.1: when the trunk's installer lock holds the target, `file` makes no forge call, records `held`
    `rolled-back`, prints `held <tag>: rolled-back` and exits held. UB-1, UB-4: a trunk lock without `held_releases`,
    one holding only an older tag, and a working-tree lock holding the target over a trunk lock without it each
    create the issue, with the exit status, the line, the forge operations and the record of the same world without
    a lock."""
    spec = WorldSpec(trunk_lock=trunk_lock, tree_lock=tree_lock)
    script, world, harness = make_harness(
        tmp_path=tmp_path / WORLD_DIR_NAME,
        source=framework_source,
        spec=spec,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    require_rolled_back(script=script)
    outcome = harness.run(argv=FILE_ARGV)
    if held:
        assert_outcome(
            outcome=outcome, code=EXIT_HELD, line=LINE_HELD.format(tag=TARGET_TAG, reason=REASON_ROLLED_BACK)
        )
        assert harness.forge.calls == [], harness.forge.operations()
        assert world.record() == held_record(tag=TARGET_TAG, reason=REASON_ROLLED_BACK)
        return
    operations = harness.forge.operations()
    record = world.record()
    _, unlocked_world, unlocked = make_harness(
        tmp_path=tmp_path / NO_LOCK_WORLD_DIR_NAME,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    expected = unlocked.run(argv=FILE_ARGV)
    created = in_progress_line(tag=TARGET_TAG, number=FIRST_CREATED_NUMBER, how=HOW_CREATED)
    assert_outcome(outcome=expected, code=EXIT_DONE, line=created)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=created)
    assert operations == unlocked.forge.operations(), (operations, unlocked.forge.operations())
    assert len(harness.forge.calls_of(operation=OP_CREATE_ISSUE)) == 1, operations
    assert record == unlocked_world.record(), (record, unlocked_world.record())


# --- AC-1.4: found ----------------------------------------------------------------------------------------------------


def test_file_records_lowest_open_issue_of_tag_or_newer(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.4 (property): for any set of open issues labelled `framework-update` holding one of the target or newer,
    `file` records the lowest number among those with its own tag and its own waiting label, writes nothing on the
    forge and says `found`; titles that are no update title, and older update issues, are passed over."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    @hypothesis.settings(max_examples=GIT_PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(issues=open_sets_with_a_target())
    def the_found_property(issues: Tuple[SeedIssue, ...]) -> None:
        world.write_available()
        forge = harness.new_forge()
        seed_issues(forge=forge, issues=issues, state=ISSUE_OPEN)
        candidates = [issue for issue in issues if TAG_OF_TITLE.get(issue.title) in TARGET_OR_NEWER]
        found = min(candidates, key=lambda issue: issue.number)
        tag = TAG_OF_TITLE[found.title]
        outcome = harness.run(argv=FILE_ARGV)
        assert_outcome(
            outcome=outcome, code=EXIT_DONE, line=in_progress_line(tag=tag, number=found.number, how=HOW_FOUND)
        )
        assert world.record() == in_progress_record(tag=tag, number=found.number, waiting=found.waiting)
        assert forge.writes() == [], forge.operations()

    the_found_property()


# --- AC-1.5, AC-1.7: create -------------------------------------------------------------------------------------------

#: AC-1.5: (the world, the releases crossed in tag order); issue #173 AC-4.2: the target's contract line. Every tag of
#: the default source is on one commit without `src/hooks/CONTRACT_VERSION`, and the target's previous release tag is
#: v2026.01.06, which `one-release-crossed` does not cross.
NOTES_CASES = (
    pytest.param(
        WorldSpec(trunk_markers=Markers(claude=MIDDLE_TAG), tree_markers=Markers(claude=OLDER_TAG), tree_mode=MODE_ASK),
        (TARGET_TAG,),
        CONTRACT_UNCHANGED_SINCE_MIDDLE,
        id="one-release-crossed",
    ),
    pytest.param(
        WorldSpec(
            trunk_mode=MODE_ASK,
            tree_mode=MODE_AUTO,
            trunk_markers=Markers(claude=INSTALLED_TAG),
            tree_markers=Markers(claude=OLDER_TAG),
        ),
        (MIDDLE_TAG, TARGET_TAG),
        CONTRACT_UNCHANGED_SINCE_MIDDLE,
        id="several-releases-crossed-in-ask",
    ),
    pytest.param(
        WorldSpec(trunk_markers=Markers(), tree_markers=Markers(claude=INSTALLED_TAG), tree_mode=MODE_ASK),
        (OLDER_TAG, INSTALLED_TAG, MIDDLE_TAG, TARGET_TAG),
        CONTRACT_UNCHANGED_SINCE_MIDDLE,
        id="trunk-with-no-marker",
    ),
    pytest.param(
        WorldSpec(trunk_markers=Markers(claude=OLDER_TAG, kiro=INSTALLED_TAG), tree_markers=Markers(kiro=MIDDLE_TAG)),
        (MIDDLE_TAG, TARGET_TAG),
        CONTRACT_UNCHANGED_SINCE_MIDDLE,
        id="the-greater-trunk-marker",
    ),
    pytest.param(
        WorldSpec(trunk_markers=Markers(claude=INSTALLED_TAG), tree_markers=Markers(claude=TARGET_TAG)),
        (MIDDLE_TAG, TARGET_TAG),
        CONTRACT_UNCHANGED_SINCE_MIDDLE,
        id="working-tree-marker-unlike-the-trunks",
    ),
)


@pytest.mark.parametrize(argnames=("spec", "crossed", "contract"), argvalues=NOTES_CASES)
def test_file_creates_issue_with_notes_of_releases_crossed(
    spec: WorldSpec,
    crossed: Tuple[str, ...],
    contract: str,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.5: with no update issue, `file` creates exactly `Framework update to <tag>`, labelled `framework-update`
    (plus the waiting label in `ask`), whose body opens with the three provenance lines naming the trunk's mode and
    holds the tag message of each release crossed since the trunk's installed tag, in tag order, each in a fence
    longer than its longest backtick run, and no other tag's message; it records and says `created`. Issue #173
    AC-4.1, AC-4.2, UB-2: the messages lack the notes' shape and are quoted as before, and the target's contract line
    stands under `## Releases crossed`, the previous release tag crossed or not."""
    _, world, harness = make_harness(
        tmp_path=tmp_path, source=framework_source, spec=spec, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )
    outcome = harness.run(argv=FILE_ARGV)
    created = in_progress_line(tag=TARGET_TAG, number=FIRST_CREATED_NUMBER, how=HOW_CREATED)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=created)
    creates = harness.forge.calls_of(operation=OP_CREATE_ISSUE)
    assert len(creates) == 1, harness.forge.operations()
    arguments = creates[0].arguments
    assert arguments[ARG_TITLE] == TARGET_TITLE
    assert set(arguments[ARG_LABELS]) == expected_labels(mode=spec.trunk_mode)
    assert_update_body(body=str(arguments[ARG_BODY]), mode=spec.trunk_mode, crossed=crossed, contract=contract)
    waiting = spec.trunk_mode == MODE_ASK
    assert world.record() == in_progress_record(tag=TARGET_TAG, number=FIRST_CREATED_NUMBER, waiting=waiting)


#: AC-1.7: (the labels the forge holds, the labels whose create fails, whether the issue is created).
LABEL_CASES = (
    pytest.param(frozenset(), frozenset(), True, id="every-label-absent"),
    pytest.param(ALL_LABELS, frozenset(), True, id="every-label-present"),
    pytest.param(frozenset(), frozenset({LABEL_HOLD}), False, id="one-label-create-fails"),
)


@pytest.mark.parametrize(argnames=("existing", "failing", "created"), argvalues=LABEL_CASES)
def test_file_creates_absent_labels_before_issue(
    existing: FrozenSet[str],
    failing: FrozenSet[str],
    created: bool,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.7: before the create, `file` sends `label create` for each of the three labels, a colour of six
    hexadecimal digits and a description each; an existing label's success continues to the create, and a failing
    one exits 1 with no create and the record as it was."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    forge.labels.update(existing)
    forge.failing_labels.update(failing)
    before = world.result_bytes()
    outcome = harness.run(argv=FILE_ARGV)
    if not created:
        assert_silent(outcome=outcome, code=EXIT_ERROR)
        assert OP_CREATE_ISSUE not in forge.operations(), forge.operations()
        assert world.result_bytes() == before
        return
    assert outcome.code == EXIT_DONE, outcome
    label_calls = forge.calls_of(operation=OP_CREATE_LABEL)
    assert {call.arguments[ARG_NAME] for call in label_calls} == ALL_LABELS, forge.operations()
    for call in label_calls:
        assert COLOUR_RE.fullmatch(string=str(call.arguments[ARG_COLOR])) is not None, call
        assert call.arguments[ARG_DESCRIPTION], call
    create = forge.position(operation=OP_CREATE_ISSUE)
    label_positions = [index for index, call in enumerate(forge.calls) if call.operation == OP_CREATE_LABEL]
    assert all(index < create for index in label_positions), forge.operations()
    assert ALL_LABELS <= forge.labels


# --- AC-2.1, AC-2.2: reconcile ----------------------------------------------------------------------------------------


def test_reconcile_keeps_lowest_and_closes_only_own(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.1, AC-2.2 (property): over any set of open issues for the target after the create and any own number M
    among them, `file` comments `Duplicate of #<min>` on M and then closes M iff M is not the minimum, closes nothing
    else, and records the minimum (`created` when it is M, else `reconciled`)."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    @hypothesis.settings(max_examples=GIT_PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(concurrent=concurrent_creates())
    def the_reconcile_property(concurrent: Concurrent) -> None:
        world.write_available()
        forge = harness.new_forge()
        forge.concurrent = concurrent
        lowest = min(concurrent.numbers)
        own = concurrent.own
        outcome = harness.run(argv=FILE_ARGV)
        how = HOW_CREATED if own == lowest else HOW_RECONCILED
        assert_outcome(outcome=outcome, code=EXIT_DONE, line=in_progress_line(tag=TARGET_TAG, number=lowest, how=how))
        assert world.record() == in_progress_record(tag=TARGET_TAG, number=lowest, waiting=False)
        closes = [call.arguments[ARG_NUMBER] for call in forge.calls_of(operation=OP_CLOSE)]
        comments = [
            (call.arguments[ARG_NUMBER], call.arguments[ARG_BODY]) for call in forge.calls_of(operation=OP_COMMENT)
        ]
        if own == lowest:
            assert closes == [] and comments == [], forge.operations()
            return
        assert closes == [own], forge.operations()
        assert comments == [(own, DUPLICATE_COMMENT.format(number=lowest))]
        assert forge.position(operation=OP_COMMENT) < forge.position(operation=OP_CLOSE)

    the_reconcile_property()


#: DL-024: this run's own number among the two every machine's create leaves, and how many list answers they stay out
#: of.
LAGGING_CASES = tuple(
    pytest.param(own, lists, id=f"own-{own}-hidden-{lists}")
    for own in (LOWER_NUMBER, FIRST_CREATED_NUMBER)
    for lists in LAGGING_LISTS
)


@pytest.mark.parametrize(argnames=("own", "lists"), argvalues=LAGGING_CASES)
def test_reconcile_lists_again_until_own_issue_is_listed(
    own: int,
    lists: int,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """DL-024, AC-2.1: while the list leaves out the issues just created, `file` lists the open update issues again,
    `RECONCILE_PAUSE_SECONDS` apart, until its own is listed, then keeps the lowest: `created` when its own is the
    lowest, else `Duplicate of #<lowest>` on its own, which it closes (`reconciled`)."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    clock = install_clock(script=script, monkeypatch=monkeypatch)
    forge = harness.forge
    forge.concurrent = Concurrent(own=own, numbers=frozenset({LOWER_NUMBER, FIRST_CREATED_NUMBER}))
    forge.lagging_lists = lists
    outcome = harness.run(argv=FILE_ARGV)
    how = HOW_CREATED if own == LOWER_NUMBER else HOW_RECONCILED
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=in_progress_line(tag=TARGET_TAG, number=LOWER_NUMBER, how=how))
    assert world.record() == in_progress_record(tag=TARGET_TAG, number=LOWER_NUMBER, waiting=False)
    assert clock.pauses == [RECONCILE_PAUSE_SECONDS] * lists, clock.pauses
    create = forge.position(operation=OP_CREATE_ISSUE)
    relists = [call.arguments for call in forge.calls[create + 1 :] if call.operation == OP_LIST_ISSUES]
    assert relists == [{ARG_LABEL: LABEL_UPDATE, ARG_STATE: ISSUE_OPEN}] * (lists + 1), forge.operations()
    closes = [call.arguments[ARG_NUMBER] for call in forge.calls_of(operation=OP_CLOSE)]
    assert closes == ([] if own == LOWER_NUMBER else [own]), forge.operations()


def test_unlisted_own_issue_fails_after_the_deadline(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """DL-024: when no list shows the issue this run created (its labels dropped), `file` lists again,
    `RECONCILE_PAUSE_SECONDS` apart, until `RECONCILE_DEADLINE_SECONDS` after its first reconcile list, then reads its
    own issue and exits 1 naming the issue, its state and its labels on standard error; it comments on and closes
    nothing, and the `available` record stays."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    clock = install_clock(script=script, monkeypatch=monkeypatch)
    forge = harness.forge
    forge.unlabelled_creates = True
    before = world.record()
    outcome = harness.run(argv=FILE_ARGV)
    assert_silent(outcome=outcome, code=EXIT_ERROR)
    for text in (f"issue #{FIRST_CREATED_NUMBER}", UNLISTED_TEXT, UNLISTED_READS):
        assert text in outcome.err, f"standard error does not say {text!r}: {outcome.err}"
    assert world.record() == before
    assert set(clock.pauses) == {RECONCILE_PAUSE_SECONDS}, clock.pauses
    waited = sum(clock.pauses)
    assert RECONCILE_DEADLINE_SECONDS <= waited < RECONCILE_DEADLINE_SECONDS + RECONCILE_PAUSE_SECONDS, clock.pauses
    assert forge.calls_of(operation=OP_COMMENT) == [] and forge.calls_of(operation=OP_CLOSE) == [], forge.operations()
    reads = [call.arguments[ARG_NUMBER] for call in forge.calls_of(operation=OP_READ_ISSUE)]
    assert reads == [FIRST_CREATED_NUMBER], forge.operations()


# --- Security verify C1: `delivery.*` refused before the fetch --------------------------------------------------------

#: The local ref a refspec-like `delivery.trunk` would make `git fetch <remote> <trunk>` write.
REFSPEC_REF = "refs/heads/written-by-the-trunk-value"
#: (the `delivery` member, its value): each a value git would read as a refspec or that names no ref part.
UNSAFE_DELIVERY_CASES = (
    pytest.param(MEMBER_TRUNK, f"+{TRUNK_BRANCH}:{REFSPEC_REF}", id="trunk-forced-refspec"),
    pytest.param(MEMBER_TRUNK, f"{TRUNK_BRANCH}:{REFSPEC_REF}", id="trunk-refspec"),
    pytest.param(MEMBER_REMOTE, f"+{REMOTE_ORIGIN}", id="remote-plus"),
)


def write_tree_delivery(*, world: World, member: str, value: str) -> None:
    """The working tree's `config/framework.json` with `delivery.<member>` set to `value`."""
    path = world.project / PROJECT_FILE
    document = json.loads(s=path.read_text(encoding=TEXT_ENCODING))
    document.setdefault(NAMESPACE_DELIVERY, {})[member] = value
    write_bytes(path=path, data=json_bytes(document=document))


@pytest.mark.parametrize(argnames=("member", "value"), argvalues=UNSAFE_DELIVERY_CASES)
def test_refspec_like_delivery_names_are_refused_before_the_fetch(
    member: str,
    value: str,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Security verify C1, design D4 step 2: a `delivery.trunk` or `delivery.remote` that starts with `+` or holds a
    character a ref part may not hold makes `file` exit 1 naming the key before any fetch, so no ref is written and
    no forge call is made."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    write_tree_delivery(world=world, member=member, value=value)
    outcome = harness.run(argv=FILE_ARGV)
    assert_silent(outcome=outcome, code=EXIT_ERROR)
    key = f"{NAMESPACE_DELIVERY}.{member}"
    assert key in outcome.err, f"standard error does not name {key}: {outcome.err}"
    written = run_bounded(argv=[GIT_PROGRAM, "show-ref", "--verify", "--quiet", REFSPEC_REF], cwd=world.project)
    assert written.returncode != GIT_SUCCESS, f"the fetch of {value!r} wrote {REFSPEC_REF}"
    assert harness.forge.calls == [], harness.forge.operations()


# --- AC-3.1 to AC-3.6: take -------------------------------------------------------------------------------------------


def test_take_pushes_with_empty_lease(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.1: with the branch absent, `take` claims and pushes the trunk's tip to `framework-update-<tag>` of the
    remote with the empty lease for that exact ref; the bare remote then holds the branch at the trunk's tip."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    arrange_take(world=world, forge=harness.forge)
    with recording_processes() as processes:
        outcome = harness.run(argv=TAKE_ARGV)
    taken = LINE_TAKEN.format(number=TAKE_NUMBER, branch=TARGET_BRANCH, sha=world.trunk_tip)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=taken)
    pushes = processes.pushes()
    assert len(pushes) == 1, pushes
    assert EMPTY_LEASE in pushes[0], pushes[0]
    assert REMOTE_ORIGIN in pushes[0], pushes[0]
    assert pushes[0][-1].endswith(f":{TARGET_REF}"), pushes[0]
    assert_leased(pushes=pushes)
    assert harness.forge.position(operation=OP_CLAIM) >= 0
    assert world.remote_tip() == world.trunk_tip


#: AC-3.2: (the live claim's holder or None, whether the claim verb refuses, whether the claim check fails, the exit
#: status, whether the claim verb is sent).
CLAIM_REFUSAL_CASES = (
    pytest.param(OTHER_RUN_ID, False, False, EXIT_NOT_TAKEN, False, id="a-live-claim"),
    pytest.param(None, True, False, EXIT_NOT_TAKEN, True, id="the-claim-verb-refuses"),
    pytest.param(None, False, True, EXIT_ERROR, False, id="the-claim-check-fails"),
)


@pytest.mark.parametrize(
    argnames=("holder", "refuse", "check_fails", "code", "claim_sent"), argvalues=CLAIM_REFUSAL_CASES
)
def test_take_pushes_nothing_after_live_or_refused_claim(
    holder: Optional[str],
    refuse: bool,
    check_fails: bool,
    code: int,
    claim_sent: bool,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.2: a live claim sends no claim and no push and exits not-taken; a refused claim pushes nothing and exits
    not-taken; a failing claim check exits 1; none writes a record or creates the branch."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    arrange_take(world=world, forge=forge)
    if holder is not None:
        forge.claims[TAKE_NUMBER] = holder
    forge.refuse_claims = refuse
    if check_fails:
        forge.failing.add(OP_HAS_LIVE_CLAIM)
    before = world.result_bytes()
    with recording_processes() as processes:
        outcome = harness.run(argv=TAKE_ARGV)
    if code == EXIT_ERROR:
        assert_silent(outcome=outcome, code=code)
    else:
        assert_outcome_prefix(outcome=outcome, code=code, prefix=not_taken_prefix())
    assert (OP_CLAIM in forge.operations()) is claim_sent, forge.operations()
    assert processes.pushes() == []
    assert forge.calls_of(operation=OP_RELEASE) == []
    assert world.remote_tip() is None
    assert world.result_bytes() == before


RACE_OTHER_COMMIT = "another-commit"
RACE_TRUNK_TIP = "the-trunk-tip"
RACE_REMOTE_GONE = "the-remote-gone"


class Racer:
    """AC-3.3: another machine acts after `take` read the branch (step 4), while this one claims (step 6): it creates
    the branch at another commit or at the trunk's tip, or the remote fails."""

    def __init__(self, *, world: World, race: str) -> None:
        self.world = world
        self.race = race
        self.pushed: Optional[str] = None

    def __call__(self) -> None:
        if self.race == RACE_REMOTE_GONE:
            self.world.break_remote()
            return
        if self.race == RACE_TRUNK_TIP:
            commit = self.world.trunk_tip
        else:
            commit = self.world.commit_on(parent=self.world.trunk_tip, name=RACER_FILE)
        self.world.push_branch(commit=commit)
        self.pushed = commit


@pytest.mark.parametrize(
    argnames="race",
    argvalues=(
        pytest.param(RACE_OTHER_COMMIT, id="created-at-another-commit-after-the-read"),
        pytest.param(RACE_TRUNK_TIP, id="created-at-the-trunk-tip-after-the-read"),
        pytest.param(RACE_REMOTE_GONE, id="a-failing-remote"),
    ),
)
def test_take_releases_claim_after_refused_push(
    race: str,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.3: a push refused (`!`), answered `=` (counted refused) or failed releases the claim with the same run id
    and host and exits not-taken, with no record written; the other machine's branch stays as it pushed it."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    arrange_take(world=world, forge=forge)
    racer = Racer(world=world, race=race)
    forge.after_claim = racer
    before = world.result_bytes()
    with recording_processes() as processes:
        outcome = harness.run(argv=take_argv(host=HOST))
    assert_outcome_prefix(outcome=outcome, code=EXIT_NOT_TAKEN, prefix=not_taken_prefix())
    releases = [dict(call.arguments) for call in forge.calls_of(operation=OP_RELEASE)]
    assert releases == [{ARG_NUMBER: TAKE_NUMBER, ARG_RUN_ID: RUN_ID, ARG_HOST: HOST}], forge.operations()
    assert forge.position(operation=OP_CLAIM) < forge.position(operation=OP_RELEASE)
    assert TAKE_NUMBER not in forge.claims
    assert world.result_bytes() == before
    pushes = processes.pushes()
    assert pushes, "take released its claim without trying the push"
    assert_leased(pushes=pushes)
    if racer.pushed is not None:
        assert world.remote_tip() == racer.pushed


PUSH_TIMES_OUT = "times-out"
PUSH_CANNOT_START = "cannot-start"
PUSH_START_FAILURE = "simulated: git cannot start"


class PushFailure:
    """AC-3.3 (verifier F-3): the `answer` of `recording_processes` under which a git push does not finish
    (`subprocess.TimeoutExpired`) or cannot start (`OSError`); every other call runs for real."""

    def __init__(self, *, failure: str) -> None:
        self.failure = failure

    def __call__(self, *, argv: List[str]) -> Optional[Answer]:
        if not (is_git(argv=argv) and GIT_PUSH in argv):
            return None
        if self.failure == PUSH_TIMES_OUT:
            raise subprocess.TimeoutExpired(cmd=argv, timeout=CHILD_TIMEOUT_SECONDS)
        raise OSError(PUSH_START_FAILURE)


@pytest.mark.parametrize(
    argnames="failure",
    argvalues=(
        pytest.param(PUSH_TIMES_OUT, id="a-push-that-does-not-finish"),
        pytest.param(PUSH_CANNOT_START, id="a-push-that-cannot-start"),
    ),
)
def test_take_releases_claim_after_push_that_cannot_run(
    failure: str,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.3 (verifier F-3): a push that does not finish or cannot start is not accepted: the claim is released with
    the same run id and host, the step exits not-taken, and neither a record nor a branch is written."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    arrange_take(world=world, forge=forge)
    before = world.result_bytes()
    with recording_processes(answer=PushFailure(failure=failure)) as processes:
        outcome = harness.run(argv=take_argv(host=HOST))
    assert_outcome_prefix(outcome=outcome, code=EXIT_NOT_TAKEN, prefix=not_taken_prefix())
    releases = [dict(call.arguments) for call in forge.calls_of(operation=OP_RELEASE)]
    assert releases == [{ARG_NUMBER: TAKE_NUMBER, ARG_RUN_ID: RUN_ID, ARG_HOST: HOST}], forge.operations()
    assert forge.position(operation=OP_CLAIM) < forge.position(operation=OP_RELEASE)
    assert TAKE_NUMBER not in forge.claims
    assert world.result_bytes() == before
    assert processes.pushes(), "take released its claim without trying the push"
    assert world.remote_tip() is None


TAKEOVER_ANCESTOR = "ancestor"
TAKEOVER_OWN_COMMIT = "own-commit"
TAKEOVER_MOVED = "moved"


class Mover:
    """AC-3.4: after `take` read the dead holder's tip, another machine moves the branch to a commit of its own."""

    def __init__(self, *, world: World, parent: str) -> None:
        self.world = world
        self.parent = parent
        self.moved: Optional[str] = None

    def __call__(self) -> None:
        self.moved = self.world.commit_on(parent=self.parent, name=MOVER_FILE)
        self.world.push_branch(commit=self.moved)


def arrange_dead_holder(*, world: World, kind: str) -> str:
    """The branch a dead holder left: at the trunk's first commit (an ancestor of its tip), or at a commit of its
    own on the tip that the taker's clone has never fetched. Returns the tip it left."""
    if kind == TAKEOVER_OWN_COMMIT:
        tip = world.commit_on(parent=world.trunk_tip, name=HOLDER_FILE)
    else:
        tip = world.trunk_base
    world.push_branch(commit=tip)
    if kind == TAKEOVER_OWN_COMMIT:
        assert not world.project_has(commit=tip), "the dead holder's commit is in the taker's clone before the take"
    return tip


@pytest.mark.parametrize(
    argnames="kind",
    argvalues=(
        pytest.param(TAKEOVER_ANCESTOR, id="read-tip-an-ancestor-of-the-trunk-tip"),
        pytest.param(TAKEOVER_OWN_COMMIT, id="read-tip-a-commit-of-its-own"),
        pytest.param(TAKEOVER_MOVED, id="branch-moved-after-the-read"),
    ),
)
def test_take_over_dead_holder_branch_by_lease(
    kind: str,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.4: an existing branch with no live claim is taken over by a push leased on the tip read: the trunk's tip
    when the read tip is its ancestor, the read tip itself otherwise (the branch stays there), each recorded and
    said `taken over`; a branch moved after the read refuses the push, and AC-3.3 follows. No push lacks a lease."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    arrange_take(world=world, forge=forge)
    read_tip = arrange_dead_holder(world=world, kind=kind)
    mover = Mover(world=world, parent=read_tip) if kind == TAKEOVER_MOVED else None
    forge.after_claim = mover
    before = world.result_bytes()
    with recording_processes() as processes:
        outcome = harness.run(argv=TAKE_ARGV)
    pushes = processes.pushes()
    assert pushes and all(lease_on(tip=read_tip) in push for push in pushes), pushes
    assert_leased(pushes=pushes)
    if mover is not None:
        assert_outcome_prefix(outcome=outcome, code=EXIT_NOT_TAKEN, prefix=not_taken_prefix())
        assert len(forge.calls_of(operation=OP_RELEASE)) == 1, forge.operations()
        assert world.remote_tip() == mover.moved
        assert world.result_bytes() == before
        return
    pushed = world.trunk_tip if kind == TAKEOVER_ANCESTOR else read_tip
    taken_over = LINE_TAKEN_OVER.format(number=TAKE_NUMBER, branch=TARGET_BRANCH, sha=pushed)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=taken_over)
    assert world.remote_tip() == pushed
    assert world.record() == in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=False)
    assert forge.calls_of(operation=OP_RELEASE) == []


def test_take_records_in_progress_and_keeps_claim(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.5: an accepted push records `in-progress` with N, the tag and `waiting_for_approval: false` (also when
    the trunk's mode is `ask`), exits 0 naming the branch at the trunk's tip, claims with the run id and host given,
    and keeps the claim: no release."""
    spec = WorldSpec(trunk_mode=MODE_ASK, tree_mode=MODE_OFF)
    script, world, harness = make_harness(
        tmp_path=tmp_path, source=framework_source, spec=spec, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )
    check = script.framework_update_check
    require(module=check, names=(NAME_READ_RECORD,))
    forge = harness.forge
    arrange_take(world=world, forge=forge)
    outcome = harness.run(argv=take_argv(host=HOST))
    taken = LINE_TAKEN.format(number=TAKE_NUMBER, branch=TARGET_BRANCH, sha=world.trunk_tip)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=taken)
    expected = in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=False)
    assert world.record() == expected
    assert check.read_record(path=world.result) == expected
    claims = [dict(call.arguments) for call in forge.calls_of(operation=OP_CLAIM)]
    assert claims == [{ARG_NUMBER: TAKE_NUMBER, ARG_RUN_ID: RUN_ID, ARG_HOST: HOST}], forge.operations()
    assert forge.claims == {TAKE_NUMBER: RUN_ID}
    assert forge.calls_of(operation=OP_RELEASE) == []
    assert world.remote_tip() == world.trunk_tip


#: AC-3.6: (the world, the arrangement, the exit status, the line or its prefix, whether it is a prefix).
TAKE_REFUSAL_CASES = (
    pytest.param(
        DEFAULT_SPEC,
        arrange_take_waiting,
        EXIT_WAITING,
        LINE_WAITING.format(number=TAKE_NUMBER),
        False,
        id="waiting-for-approval",
    ),
    pytest.param(OFF_SPEC, arrange_take, EXIT_OFF, LINE_OFF, False, id="mode-off-at-the-trunk"),
    pytest.param(DEFAULT_SPEC, arrange_take_closed, EXIT_NOT_TAKEN, not_taken_prefix(), True, id="a-closed-issue"),
    pytest.param(DEFAULT_SPEC, arrange_foreign_title, EXIT_NOT_TAKEN, not_taken_prefix(), True, id="a-foreign-title"),
    pytest.param(
        DEFAULT_SPEC,
        arrange_no_update_label,
        EXIT_NOT_TAKEN,
        not_taken_prefix(),
        True,
        id="an-update-title-without-the-label",
    ),
    pytest.param(
        DEFAULT_SPEC,
        arrange_lower_issue,
        EXIT_NOT_TAKEN,
        not_taken_prefix(),
        True,
        id="a-lower-numbered-open-update-issue-of-its-tag",
    ),
)


@pytest.mark.parametrize(argnames=("spec", "arrange", "code", "line", "prefix"), argvalues=TAKE_REFUSAL_CASES)
def test_take_claims_nothing_when_waiting_off_or_not_update_issue(
    spec: WorldSpec,
    arrange: Callable[..., None],
    code: int,
    line: str,
    prefix: bool,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.6: an issue carrying the waiting label (17), mode `off` at the trunk (13, no forge call), a closed issue,
    a foreign title, an update title without `framework-update`, and a lower-numbered open update issue of its tag
    (16) each claim nothing and push nothing; the working tree's mode differs from the trunk's in every case."""
    _, world, harness = make_harness(
        tmp_path=tmp_path, source=framework_source, spec=spec, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )
    arrange(world=world, forge=harness.forge)
    before = world.result_bytes()
    with recording_processes() as processes:
        outcome = harness.run(argv=TAKE_ARGV)
    if prefix:
        assert_outcome_prefix(outcome=outcome, code=code, prefix=line)
    else:
        assert_outcome(outcome=outcome, code=code, line=line)
    assert OP_CLAIM not in harness.forge.operations(), harness.forge.operations()
    assert processes.pushes() == []
    assert world.remote_tip() is None
    assert world.result_bytes() == before
    if code == EXIT_OFF:
        assert harness.forge.calls == [], harness.forge.operations()


# --- AC-4.1, AC-4.2: the hold -----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    argnames="held", argvalues=(pytest.param(True, id="a-hold-issue-open"), pytest.param(False, id="no-hold-issue"))
)
def test_take_records_hold_before_claim(
    held: bool,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-4.1: the open issues labelled `framework-update-hold` are listed after the claim check and immediately
    before the claim; with one open, `take` neither claims nor pushes, records `held` `hold` and exits held."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    arrange_take(world=world, forge=forge)
    if held:
        arrange_hold(world=world, forge=forge)
    with recording_processes() as processes:
        outcome = harness.run(argv=TAKE_ARGV)
    hold_position = forge.position(operation=OP_LIST_ISSUES, label=LABEL_HOLD, state=ISSUE_OPEN)
    assert forge.position(operation=OP_HAS_LIVE_CLAIM) < hold_position, forge.operations()
    if held:
        assert_outcome(outcome=outcome, code=EXIT_HELD, line=LINE_HELD.format(tag=TARGET_TAG, reason=REASON_HOLD))
        assert world.record() == held_record(tag=TARGET_TAG, reason=REASON_HOLD)
        assert OP_CLAIM not in forge.operations(), forge.operations()
        assert processes.pushes() == []
        assert world.remote_tip() is None
        return
    assert outcome.code == EXIT_DONE, outcome
    assert forge.position(operation=OP_CLAIM) == hold_position + 1, forge.operations()


#: AC-4.2: (the hold issue's state or None for none, whether another step holds the lock).
HOLD_CHECK_CASES = (
    pytest.param(None, False, id="no-hold-issue"),
    pytest.param(ISSUE_OPEN, False, id="an-open-hold-issue"),
    pytest.param(ISSUE_CLOSED, False, id="a-closed-hold-issue"),
    pytest.param(None, True, id="no-hold-issue-while-the-lock-is-held"),
    pytest.param(ISSUE_OPEN, True, id="an-open-hold-issue-while-the-lock-is-held"),
)


@pytest.mark.parametrize(argnames=("hold_state", "locked"), argvalues=HOLD_CHECK_CASES)
def test_hold_check_status(
    hold_state: Optional[str],
    locked: bool,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-4.2: `hold-check` lists the open issues labelled `framework-update-hold`, exits held naming the one open,
    else 0 `no hold`, also while another step holds the lock; it writes nothing on the forge or in the result file."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    if hold_state is not None:
        forge.add_issue(number=HOLD_NUMBER, title=HOLD_TITLE, state=hold_state, labels=(LABEL_HOLD,))
    before = world.result_bytes()
    with lock_context(held=locked, semaphore=script.suite_semaphore, path=world.lock):
        outcome = harness.run(argv=HOLD_CHECK_ARGV)
    if hold_state == ISSUE_OPEN:
        assert_outcome(outcome=outcome, code=EXIT_HELD, line=LINE_HOLD_CHECK_HELD.format(number=HOLD_NUMBER))
    else:
        assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_NO_HOLD)
    assert forge.position(operation=OP_LIST_ISSUES, label=LABEL_HOLD, state=ISSUE_OPEN) >= 0
    assert forge.writes() == [], forge.operations()
    assert world.result_bytes() == before


# --- AC-5.2 to AC-5.4: retarget, wait, skip ---------------------------------------------------------------------------


def test_file_retargets_without_update_pr_and_waits_with_one(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-5.2, AC-5.3 (property): with open update issues of older tags only, `file` asks for the open update PRs of
    the lowest one's branch; with none it retitles that issue alone to the target and rewrites its body with the
    target's body, and records it with the target; with one it writes nothing and records the older tag. Issue #173
    AC-4.2: the retargeted body carries the target's contract line under `## Releases crossed`."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    @hypothesis.settings(max_examples=GIT_PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(case=older_sets())
    def the_retarget_property(case: RetargetCase) -> None:
        world.write_available()
        forge = harness.new_forge()
        lowest, old = arrange_retarget_case(forge=forge, case=case)
        outcome = harness.run(argv=FILE_ARGV)
        assert forge.position(operation=OP_OPEN_PRS, branch=update_branch(tag=old)) >= 0
        if case.pr_for_lowest:
            waiting_line = in_progress_line(tag=old, number=lowest.number, how=HOW_WAITING_PR)
            assert_outcome(outcome=outcome, code=EXIT_DONE, line=waiting_line)
            assert forge.writes() == [], forge.operations()
            assert world.record() == in_progress_record(tag=old, number=lowest.number, waiting=lowest.waiting)
            return
        retargeted = in_progress_line(tag=TARGET_TAG, number=lowest.number, how=HOW_RETARGETED)
        assert_outcome(outcome=outcome, code=EXIT_DONE, line=retargeted)
        retitles = forge.calls_of(operation=OP_RETITLE)
        assert [(call.arguments[ARG_NUMBER], call.arguments[ARG_TITLE]) for call in retitles] == [
            (lowest.number, TARGET_TITLE)
        ]
        assert_update_body(
            body=str(retitles[0].arguments[ARG_BODY]),
            mode=MODE_AUTO,
            crossed=(MIDDLE_TAG, TARGET_TAG),
            contract=CONTRACT_UNCHANGED_SINCE_MIDDLE,
        )
        assert [call.operation for call in forge.writes()] == [OP_RETITLE], forge.operations()
        assert world.record() == in_progress_record(tag=TARGET_TAG, number=lowest.number, waiting=lowest.waiting)

    the_retarget_property()


def test_file_records_skipped_for_closed_issue_of_tag(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-5.4 (property): with no open update issue and any set of closed ones, `file` records `held` `skipped` and
    exits held, writing nothing, iff one labelled `framework-update` is titled for the target; else it creates."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    @hypothesis.settings(max_examples=GIT_PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(issues=closed_sets())
    def the_skip_property(issues: Tuple[SeedIssue, ...]) -> None:
        world.write_available()
        forge = harness.new_forge(next_number=CREATED_AFTER_CLOSED)
        seed_issues(forge=forge, issues=issues, state=ISSUE_CLOSED)
        skipped = any(issue.labelled and issue.title == TARGET_TITLE for issue in issues)
        outcome = harness.run(argv=FILE_ARGV)
        if skipped:
            line = LINE_HELD.format(tag=TARGET_TAG, reason=REASON_SKIPPED)
            assert_outcome(outcome=outcome, code=EXIT_HELD, line=line)
            assert world.record() == held_record(tag=TARGET_TAG, reason=REASON_SKIPPED)
            assert forge.writes() == [], forge.operations()
            return
        created = in_progress_line(tag=TARGET_TAG, number=CREATED_AFTER_CLOSED, how=HOW_CREATED)
        assert_outcome(outcome=outcome, code=EXIT_DONE, line=created)
        assert len(forge.calls_of(operation=OP_CREATE_ISSUE)) == 1, forge.operations()

    the_skip_property()


# --- AC-6.1 to AC-6.3: the mode ---------------------------------------------------------------------------------------

SITUATION_CREATE = "create"
SITUATION_RETARGET = "retarget"
SITUATION_FOUND = "found"
SITUATION_OFF_FILE = "off-file"
SITUATION_OFF_TAKE = "off-take"
SITUATION_OFF_HOLD_CHECK = "off-hold-check"
OFF_ARGV: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {SITUATION_OFF_FILE: FILE_ARGV, SITUATION_OFF_TAKE: TAKE_ARGV, SITUATION_OFF_HOLD_CHECK: HOLD_CHECK_ARGV}
)

#: AC-6.1 to AC-6.3: (the trunk's mode, the working tree's, the situation, whether the issue carries the waiting
#: label before the step, the `waiting_for_approval` recorded).
MODE_CASES = (
    pytest.param(MODE_AUTO, MODE_ASK, SITUATION_CREATE, False, False, id="create-in-auto"),
    pytest.param(MODE_ASK, MODE_AUTO, SITUATION_CREATE, False, True, id="create-in-ask"),
    pytest.param(MODE_AUTO, MODE_ASK, SITUATION_RETARGET, False, False, id="retarget-in-auto"),
    pytest.param(MODE_AUTO, MODE_ASK, SITUATION_RETARGET, True, True, id="retarget-in-auto-keeps-its-label"),
    pytest.param(MODE_ASK, MODE_AUTO, SITUATION_RETARGET, False, True, id="retarget-in-ask"),
    pytest.param(MODE_AUTO, MODE_ASK, SITUATION_FOUND, True, True, id="found-in-auto-labelled"),
    pytest.param(MODE_ASK, MODE_AUTO, SITUATION_FOUND, False, False, id="found-in-ask-unlabelled"),
    pytest.param(MODE_OFF, MODE_AUTO, SITUATION_OFF_FILE, False, False, id="off-file"),
    pytest.param(MODE_OFF, MODE_AUTO, SITUATION_OFF_TAKE, False, False, id="off-take"),
    pytest.param(MODE_OFF, MODE_AUTO, SITUATION_OFF_HOLD_CHECK, False, False, id="off-hold-check"),
)


def arrange_mode_situation(*, forge: FakeForge, situation: str, labelled: bool) -> int:
    """The issue the situation records: one found for the target, one of an older tag to retarget, or the next
    number created."""
    if situation == SITUATION_FOUND:
        forge.add_update_issue(number=FOUND_NUMBER, tag=TARGET_TAG, waiting=labelled)
        return FOUND_NUMBER
    if situation == SITUATION_RETARGET:
        forge.add_update_issue(number=OLDER_NUMBER, tag=MIDDLE_TAG, waiting=labelled)
        return OLDER_NUMBER
    return FIRST_CREATED_NUMBER


def assert_mode_writes(*, forge: FakeForge, situation: str, mode: str, number: int) -> None:
    """AC-6.1, AC-6.2: the labels a create sends; in `ask` the waiting label added before the retitle, in `auto`
    none added; a found issue written to not at all."""
    if situation == SITUATION_FOUND:
        assert forge.writes() == [], forge.operations()
        return
    if situation == SITUATION_CREATE:
        creates = forge.calls_of(operation=OP_CREATE_ISSUE)
        assert len(creates) == 1, forge.operations()
        assert set(creates[0].arguments[ARG_LABELS]) == expected_labels(mode=mode)
        return
    adds = [(call.arguments[ARG_NUMBER], call.arguments[ARG_LABEL]) for call in forge.calls_of(operation=OP_ADD_LABEL)]
    assert len(forge.calls_of(operation=OP_RETITLE)) == 1, forge.operations()
    if mode == MODE_ASK:
        assert adds == [(number, LABEL_AWAITING)], forge.operations()
        assert forge.position(operation=OP_ADD_LABEL) < forge.position(operation=OP_RETITLE), forge.operations()
    else:
        assert adds == [], forge.operations()


@pytest.mark.parametrize(argnames=("trunk_mode", "tree_mode", "situation", "labelled", "waiting"), argvalues=MODE_CASES)
def test_mode_decides_waiting_label_and_off_calls_nothing(
    trunk_mode: str,
    tree_mode: str,
    situation: str,
    labelled: bool,
    waiting: bool,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-6.1 to AC-6.3: the trunk's mode, never the working tree's, decides: `ask` labels the issue created or
    retargeted (the label before the retitle) and records true; `auto` adds no label and records the issue's own;
    a found issue reports its own label; `off` makes `file`, `take` and `hold-check` exit 13 with no forge call and
    the result file's bytes unchanged."""
    spec = WorldSpec(trunk_mode=trunk_mode, tree_mode=tree_mode)
    _, world, harness = make_harness(
        tmp_path=tmp_path, source=framework_source, spec=spec, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )
    if situation in OFF_ARGV:
        arrange_everything_off(world=world, forge=harness.forge)
        before = world.result_bytes()
        outcome = harness.run(argv=OFF_ARGV[situation])
        assert_outcome(outcome=outcome, code=EXIT_OFF, line=LINE_OFF)
        assert harness.forge.calls == [], harness.forge.operations()
        assert world.result_bytes() == before
        return
    number = arrange_mode_situation(forge=harness.forge, situation=situation, labelled=labelled)
    outcome = harness.run(argv=FILE_ARGV)
    assert outcome.code == EXIT_DONE, outcome
    assert world.record() == in_progress_record(tag=TARGET_TAG, number=number, waiting=waiting)
    assert_mode_writes(forge=harness.forge, situation=situation, mode=trunk_mode, number=number)


# --- The forge classes and the wrapper runner (design D2, DL-020) -----------------------------------------------------


@dataclass(frozen=True)
class OperationRow:
    """One row of the D2 operation table on one forge: the method and its arguments, the argv it must send, what the
    wrapper prints (`raw_stdout` when it prints a line, not JSON), how the answer is judged, and whether an unexpected
    exit raises `ForgeCallError`."""

    forge: str
    method: str
    arguments: Mapping[str, object]
    argv: Tuple[str, ...]
    stdout: object
    judge: str = JUDGE_NONE
    expected: object = None
    exit_code: int = GIT_SUCCESS
    body: Optional[str] = None
    failure_raises: bool = True
    raw_stdout: Optional[str] = None


def operation_row(*, ident: str, row: OperationRow) -> Any:
    return pytest.param(row, id=f"{row.forge}-{ident}")


def github_issue(*, state: str) -> Dict[str, object]:
    return {
        JSON_NUMBER: ARGV_NUMBER,
        JSON_TITLE: TARGET_TITLE,
        JSON_STATE: state,
        JSON_LABELS: [{JSON_NAME: LABEL_UPDATE}, {JSON_NAME: LABEL_AWAITING}],
    }


def gitlab_issue(*, state: str) -> Dict[str, object]:
    return {
        JSON_IID: ARGV_NUMBER,
        JSON_TITLE: TARGET_TITLE,
        JSON_STATE: state,
        JSON_LABELS: [LABEL_UPDATE, LABEL_AWAITING],
    }


EXPECTED_OPEN = (ARGV_NUMBER, TARGET_TITLE, ISSUE_OPEN, frozenset({LABEL_UPDATE, LABEL_AWAITING}))
EXPECTED_CLOSED = (ARGV_NUMBER, TARGET_TITLE, ISSUE_CLOSED, frozenset({LABEL_UPDATE, LABEL_AWAITING}))
LIST_OPEN = MappingProxyType({ARG_LABEL: LABEL_UPDATE, ARG_STATE: ISSUE_OPEN})
LIST_CLOSED = MappingProxyType({ARG_LABEL: LABEL_UPDATE, ARG_STATE: ISSUE_CLOSED})
ONE_ISSUE = MappingProxyType({ARG_NUMBER: ARGV_NUMBER})
CREATE = MappingProxyType({ARG_TITLE: TARGET_TITLE, ARG_BODY: ARGV_BODY, ARG_LABELS: (LABEL_UPDATE, LABEL_AWAITING)})
COMMENT = MappingProxyType({ARG_NUMBER: ARGV_NUMBER, ARG_BODY: ARGV_COMMENT})
RETITLE = MappingProxyType({ARG_NUMBER: ARGV_NUMBER, ARG_TITLE: TARGET_TITLE, ARG_BODY: ARGV_BODY})
ADD_LABEL = MappingProxyType({ARG_NUMBER: ARGV_NUMBER, ARG_LABEL: LABEL_AWAITING})
OPEN_PRS = MappingProxyType({ARG_BRANCH: TARGET_BRANCH})
CREATE_LABEL = MappingProxyType({ARG_NAME: LABEL_UPDATE, ARG_COLOR: ARGV_COLOUR, ARG_DESCRIPTION: ARGV_DESCRIPTION})
CLAIM_PLAIN = MappingProxyType({ARG_NUMBER: ARGV_NUMBER, ARG_RUN_ID: RUN_ID, ARG_HOST: None})
CLAIM_ON_HOST = MappingProxyType({ARG_NUMBER: ARGV_NUMBER, ARG_RUN_ID: RUN_ID, ARG_HOST: HOST})
LABEL_DOCUMENT = {JSON_NAME: LABEL_UPDATE, JSON_COLOR: ARGV_COLOUR, JSON_DESCRIPTION: ARGV_DESCRIPTION}
# Issue #95 design D2's rows: a settings PR of `mode ask`, the update PR `PR_NUMBER`, the target's update branch.
ARGV_SETTINGS_BRANCH = settings_branch(mode=MODE_ASK)
ARGV_PR_TITLE = SETTINGS_SUBJECT.format(mode=MODE_ASK)
ARGV_PR_BODY = SETTINGS_PR_BODY.format(mode=MODE_ASK)
REMOVE_LABEL = MappingProxyType({ARG_NUMBER: ARGV_NUMBER, ARG_LABEL: LABEL_AWAITING})
CREATE_PR = MappingProxyType(
    {ARG_HEAD: ARGV_SETTINGS_BRANCH, ARG_BASE: TRUNK_BRANCH, ARG_TITLE: ARGV_PR_TITLE, ARG_BODY: ARGV_PR_BODY}
)
ONE_PR = MappingProxyType({ARG_NUMBER: PR_NUMBER})
DELETE_BRANCH = MappingProxyType({ARG_BRANCH: TARGET_BRANCH})
#: `github_api/commands/pulls.py` `DELETED_BRANCH_LINE`: `delete-remote-branch` prints one line, not JSON.
DELETED_BRANCH_TEXT = f"Deleted remote branch: {TARGET_BRANCH}{LINE_FEED}"


def github_rows() -> Tuple[Any, ...]:
    """The D2 table's GitHub column."""
    forge = FORGE_GITHUB
    issue = github_issue(state=GITHUB_OPEN)
    claim_answer = {JSON_NUMBER: ARGV_NUMBER, JSON_STATE: GITHUB_OPEN}
    return (
        operation_row(
            ident="list-open",
            row=OperationRow(
                forge=forge,
                method=OP_LIST_ISSUES,
                arguments=LIST_OPEN,
                argv=(VERB_ISSUE, VERB_LIST, OPTION_STATE, GITHUB_OPEN, OPTION_LABELS, LABEL_UPDATE),
                stdout=[issue],
                judge=JUDGE_ISSUES,
                expected=[EXPECTED_OPEN],
            ),
        ),
        operation_row(
            ident="list-closed",
            row=OperationRow(
                forge=forge,
                method=OP_LIST_ISSUES,
                arguments=LIST_CLOSED,
                argv=(VERB_ISSUE, VERB_LIST, OPTION_STATE, GITHUB_CLOSED, OPTION_LABELS, LABEL_UPDATE),
                stdout=[github_issue(state=GITHUB_CLOSED)],
                judge=JUDGE_ISSUES,
                expected=[EXPECTED_CLOSED],
            ),
        ),
        operation_row(
            ident="read",
            row=OperationRow(
                forge=forge,
                method=OP_READ_ISSUE,
                arguments=ONE_ISSUE,
                argv=(VERB_GET_ISSUE, ARGV_NUMBER_TEXT),
                stdout=issue,
                judge=JUDGE_ISSUE,
                expected=EXPECTED_OPEN,
            ),
        ),
        operation_row(
            ident="create",
            row=OperationRow(
                forge=forge,
                method=OP_CREATE_ISSUE,
                arguments=CREATE,
                argv=(
                    VERB_CREATE_ISSUE,
                    OPTION_TITLE,
                    TARGET_TITLE,
                    OPTION_BODY_FILE,
                    BODY_FILE,
                    OPTION_LABELS,
                    ARGV_LABELS_JOINED,
                ),
                stdout=issue,
                judge=JUDGE_EQUAL,
                expected=ARGV_NUMBER,
                body=ARGV_BODY,
            ),
        ),
        operation_row(
            ident="comment",
            row=OperationRow(
                forge=forge,
                method=OP_COMMENT,
                arguments=COMMENT,
                argv=(VERB_COMMENT_ISSUE, ARGV_NUMBER_TEXT, OPTION_BODY, ARGV_COMMENT),
                stdout={JSON_ID: PR_NUMBER, JSON_BODY: ARGV_COMMENT},
            ),
        ),
        operation_row(
            ident="close",
            row=OperationRow(
                forge=forge,
                method=OP_CLOSE,
                arguments=ONE_ISSUE,
                argv=(VERB_UPDATE_ISSUE, ARGV_NUMBER_TEXT, OPTION_STATE, GITHUB_CLOSED),
                stdout=github_issue(state=GITHUB_CLOSED),
            ),
        ),
        operation_row(
            ident="retitle-and-rewrite",
            row=OperationRow(
                forge=forge,
                method=OP_RETITLE,
                arguments=RETITLE,
                argv=(VERB_UPDATE_ISSUE, ARGV_NUMBER_TEXT, OPTION_TITLE, TARGET_TITLE, OPTION_BODY_FILE, BODY_FILE),
                stdout=issue,
                body=ARGV_BODY,
            ),
        ),
        operation_row(
            ident="add-a-label",
            row=OperationRow(
                forge=forge,
                method=OP_ADD_LABEL,
                arguments=ADD_LABEL,
                argv=(VERB_LABEL_ADD, ARGV_NUMBER_TEXT, OPTION_LABELS, LABEL_AWAITING),
                stdout=[{JSON_NAME: LABEL_UPDATE}, {JSON_NAME: LABEL_AWAITING}],
            ),
        ),
        operation_row(
            ident="open-update-prs",
            row=OperationRow(
                forge=forge,
                method=OP_OPEN_PRS,
                arguments=OPEN_PRS,
                argv=(VERB_LIST_PRS, OPTION_HEAD, TARGET_BRANCH),
                stdout=[{JSON_NUMBER: PR_NUMBER, JSON_HEAD: {JSON_REF: TARGET_BRANCH}}],
                judge=JUDGE_COUNT,
                expected=1,
            ),
        ),
        operation_row(
            ident="no-open-update-pr",
            row=OperationRow(
                forge=forge,
                method=OP_OPEN_PRS,
                arguments=OPEN_PRS,
                argv=(VERB_LIST_PRS, OPTION_HEAD, TARGET_BRANCH),
                stdout=[],
                judge=JUDGE_COUNT,
                expected=0,
            ),
        ),
        operation_row(
            ident="create-a-label",
            row=OperationRow(
                forge=forge,
                method=OP_CREATE_LABEL,
                arguments=CREATE_LABEL,
                argv=(
                    VERB_LABEL,
                    VERB_CREATE,
                    OPTION_NAME,
                    LABEL_UPDATE,
                    OPTION_COLOR,
                    ARGV_COLOUR,
                    OPTION_DESCRIPTION,
                    ARGV_DESCRIPTION,
                ),
                stdout=LABEL_DOCUMENT,
            ),
        ),
        operation_row(
            ident="claim-check-live",
            row=OperationRow(
                forge=forge,
                method=OP_HAS_LIVE_CLAIM,
                arguments=ONE_ISSUE,
                argv=(VERB_CLAIM_CHECK, ARGV_NUMBER_TEXT),
                stdout={**claim_answer, JSON_CLAIMED: True},
                judge=JUDGE_EQUAL,
                expected=True,
                exit_code=CLAIM_LIVE_EXIT,
            ),
        ),
        operation_row(
            ident="claim-check-exit-3-no-live-claim",
            row=OperationRow(
                forge=forge,
                method=OP_HAS_LIVE_CLAIM,
                arguments=ONE_ISSUE,
                argv=(VERB_CLAIM_CHECK, ARGV_NUMBER_TEXT),
                stdout={**claim_answer, JSON_CLAIMED: False},
                judge=JUDGE_EQUAL,
                expected=False,
                exit_code=CLAIM_FREE_EXIT,
            ),
        ),
        operation_row(
            ident="claim",
            row=OperationRow(
                forge=forge,
                method=OP_CLAIM,
                arguments=CLAIM_PLAIN,
                argv=(VERB_START_ISSUE, ARGV_NUMBER_TEXT, OPTION_RUN_ID, RUN_ID),
                stdout=issue,
                judge=JUDGE_EQUAL,
                expected=True,
                failure_raises=False,
            ),
        ),
        operation_row(
            ident="claim-on-a-host",
            row=OperationRow(
                forge=forge,
                method=OP_CLAIM,
                arguments=CLAIM_ON_HOST,
                argv=(VERB_START_ISSUE, ARGV_NUMBER_TEXT, OPTION_RUN_ID, RUN_ID, OPTION_HOST, HOST),
                stdout=issue,
                judge=JUDGE_EQUAL,
                expected=True,
                failure_raises=False,
            ),
        ),
        operation_row(
            ident="release",
            row=OperationRow(
                forge=forge,
                method=OP_RELEASE,
                arguments=CLAIM_ON_HOST,
                argv=(VERB_RELEASE_ISSUE, ARGV_NUMBER_TEXT, OPTION_RUN_ID, RUN_ID, OPTION_HOST, HOST),
                stdout=issue,
            ),
        ),
        *github_rows_of_issue_95(),
    )


def github_rows_of_issue_95() -> Tuple[Any, ...]:
    """Issue #95 design D2's GitHub column: one label removed, a PR created, a PR closed, a branch deleted."""
    forge = FORGE_GITHUB
    return (
        operation_row(
            ident="remove-a-label",
            row=OperationRow(
                forge=forge,
                method=OP_REMOVE_LABEL,
                arguments=REMOVE_LABEL,
                argv=(VERB_LABEL_REMOVE, ARGV_NUMBER_TEXT, OPTION_LABEL, LABEL_AWAITING),
                stdout=[{JSON_NAME: LABEL_UPDATE}],
            ),
        ),
        operation_row(
            ident="create-a-pull-request",
            row=OperationRow(
                forge=forge,
                method=OP_CREATE_PR,
                arguments=CREATE_PR,
                argv=(
                    VERB_CREATE_PR,
                    OPTION_HEAD,
                    ARGV_SETTINGS_BRANCH,
                    OPTION_BASE,
                    TRUNK_BRANCH,
                    OPTION_TITLE,
                    ARGV_PR_TITLE,
                    OPTION_BODY_FILE,
                    BODY_FILE,
                ),
                stdout={JSON_NUMBER: PR_NUMBER, JSON_HEAD: {JSON_REF: ARGV_SETTINGS_BRANCH}},
                judge=JUDGE_EQUAL,
                expected=PR_NUMBER,
                body=ARGV_PR_BODY,
            ),
        ),
        operation_row(
            ident="close-a-pull-request",
            row=OperationRow(
                forge=forge,
                method=OP_CLOSE_PR,
                arguments=ONE_PR,
                argv=(
                    VERB_CALL,
                    OPERATION_PULLS_UPDATE,
                    OPTION_PATH,
                    f"{PARAM_PULL_NUMBER}{ASSIGNMENT}{PR_NUMBER}",
                    OPTION_RAW_FIELD_SHORT,
                    f"{PARAM_STATE}{ASSIGNMENT}{GITHUB_CLOSED}",
                ),
                stdout={JSON_NUMBER: PR_NUMBER, JSON_STATE: GITHUB_CLOSED},
            ),
        ),
        operation_row(
            ident="delete-a-branch",
            row=OperationRow(
                forge=forge,
                method=OP_DELETE_BRANCH,
                arguments=DELETE_BRANCH,
                argv=(VERB_DELETE_REMOTE_BRANCH, TARGET_BRANCH),
                stdout=None,
                raw_stdout=DELETED_BRANCH_TEXT,
            ),
        ),
    )


def gitlab_rows() -> Tuple[Any, ...]:
    """The D2 table's GitLab column; the retitle's `call` argv is judged by its members (`call_form`)."""
    forge = FORGE_GITLAB
    issue = gitlab_issue(state=GITLAB_OPENED)
    claim_answer = {JSON_IID: ARGV_NUMBER, JSON_STATE: GITLAB_OPENED}
    return (
        operation_row(
            ident="list-open",
            row=OperationRow(
                forge=forge,
                method=OP_LIST_ISSUES,
                arguments=LIST_OPEN,
                argv=(VERB_ISSUE, VERB_LIST, OPTION_STATE, GITLAB_OPENED, OPTION_LABELS, LABEL_UPDATE),
                stdout=[issue],
                judge=JUDGE_ISSUES,
                expected=[EXPECTED_OPEN],
            ),
        ),
        operation_row(
            ident="list-closed",
            row=OperationRow(
                forge=forge,
                method=OP_LIST_ISSUES,
                arguments=LIST_CLOSED,
                argv=(VERB_ISSUE, VERB_LIST, OPTION_STATE, GITLAB_CLOSED, OPTION_LABELS, LABEL_UPDATE),
                stdout=[gitlab_issue(state=GITLAB_CLOSED)],
                judge=JUDGE_ISSUES,
                expected=[EXPECTED_CLOSED],
            ),
        ),
        operation_row(
            ident="read",
            row=OperationRow(
                forge=forge,
                method=OP_READ_ISSUE,
                arguments=ONE_ISSUE,
                argv=(VERB_ISSUE, VERB_SHOW, ARGV_NUMBER_TEXT),
                stdout=issue,
                judge=JUDGE_ISSUE,
                expected=EXPECTED_OPEN,
            ),
        ),
        operation_row(
            ident="create",
            row=OperationRow(
                forge=forge,
                method=OP_CREATE_ISSUE,
                arguments=CREATE,
                argv=(
                    VERB_ISSUE,
                    VERB_CREATE,
                    OPTION_TITLE,
                    TARGET_TITLE,
                    OPTION_DESCRIPTION,
                    ARGV_BODY,
                    OPTION_LABELS,
                    ARGV_LABELS_JOINED,
                ),
                stdout=issue,
                judge=JUDGE_EQUAL,
                expected=ARGV_NUMBER,
            ),
        ),
        operation_row(
            ident="comment",
            row=OperationRow(
                forge=forge,
                method=OP_COMMENT,
                arguments=COMMENT,
                argv=(VERB_ISSUE, VERB_COMMENT, ARGV_NUMBER_TEXT, OPTION_BODY, ARGV_COMMENT),
                stdout={JSON_ID: PR_NUMBER, JSON_BODY: ARGV_COMMENT},
            ),
        ),
        operation_row(
            ident="close",
            row=OperationRow(
                forge=forge,
                method=OP_CLOSE,
                arguments=ONE_ISSUE,
                argv=(VERB_ISSUE, VERB_CLOSE, ARGV_NUMBER_TEXT),
                stdout=gitlab_issue(state=GITLAB_CLOSED),
            ),
        ),
        operation_row(
            ident="retitle-and-rewrite",
            row=OperationRow(
                forge=forge,
                method=OP_RETITLE,
                arguments=RETITLE,
                argv=(
                    VERB_CALL,
                    OPERATION_UPDATE_AN_ISSUE,
                    OPTION_PATH,
                    f"{PARAM_ISSUE_IID}{ASSIGNMENT}{ARGV_NUMBER}",
                    OPTION_RAW_FIELD_SHORT,
                    f"{PARAM_TITLE}{ASSIGNMENT}{TARGET_TITLE}",
                    OPTION_RAW_FIELD_SHORT,
                    f"{PARAM_DESCRIPTION}{ASSIGNMENT}{ARGV_BODY}",
                ),
                stdout=issue,
            ),
        ),
        operation_row(
            ident="add-a-label",
            row=OperationRow(
                forge=forge,
                method=OP_ADD_LABEL,
                arguments=ADD_LABEL,
                argv=(VERB_ISSUE, VERB_LABEL_ADD, ARGV_NUMBER_TEXT, OPTION_LABELS, LABEL_AWAITING),
                stdout=issue,
            ),
        ),
        operation_row(
            ident="open-update-prs",
            row=OperationRow(
                forge=forge,
                method=OP_OPEN_PRS,
                arguments=OPEN_PRS,
                argv=(VERB_MR, VERB_LIST, OPTION_SOURCE_BRANCH, TARGET_BRANCH),
                stdout=[{JSON_IID: PR_NUMBER, JSON_SOURCE_BRANCH: TARGET_BRANCH}],
                judge=JUDGE_COUNT,
                expected=1,
            ),
        ),
        operation_row(
            ident="no-open-update-pr",
            row=OperationRow(
                forge=forge,
                method=OP_OPEN_PRS,
                arguments=OPEN_PRS,
                argv=(VERB_MR, VERB_LIST, OPTION_SOURCE_BRANCH, TARGET_BRANCH),
                stdout=[],
                judge=JUDGE_COUNT,
                expected=0,
            ),
        ),
        operation_row(
            ident="create-a-label",
            row=OperationRow(
                forge=forge,
                method=OP_CREATE_LABEL,
                arguments=CREATE_LABEL,
                argv=(
                    VERB_LABEL,
                    VERB_CREATE,
                    OPTION_NAME,
                    LABEL_UPDATE,
                    OPTION_COLOR,
                    f"{GITLAB_COLOUR_PREFIX}{ARGV_COLOUR}",
                    OPTION_DESCRIPTION,
                    ARGV_DESCRIPTION,
                ),
                stdout={**LABEL_DOCUMENT, JSON_COLOR: f"{GITLAB_COLOUR_PREFIX}{ARGV_COLOUR}"},
            ),
        ),
        operation_row(
            ident="claim-check-live",
            row=OperationRow(
                forge=forge,
                method=OP_HAS_LIVE_CLAIM,
                arguments=ONE_ISSUE,
                argv=(VERB_ISSUE, VERB_CLAIM_CHECK, ARGV_NUMBER_TEXT),
                stdout={**claim_answer, JSON_CLAIMED: True},
                judge=JUDGE_EQUAL,
                expected=True,
                exit_code=CLAIM_LIVE_EXIT,
            ),
        ),
        operation_row(
            ident="claim-check-exit-3-no-live-claim",
            row=OperationRow(
                forge=forge,
                method=OP_HAS_LIVE_CLAIM,
                arguments=ONE_ISSUE,
                argv=(VERB_ISSUE, VERB_CLAIM_CHECK, ARGV_NUMBER_TEXT),
                stdout={**claim_answer, JSON_CLAIMED: False},
                judge=JUDGE_EQUAL,
                expected=False,
                exit_code=CLAIM_FREE_EXIT,
            ),
        ),
        operation_row(
            ident="claim",
            row=OperationRow(
                forge=forge,
                method=OP_CLAIM,
                arguments=CLAIM_PLAIN,
                argv=(VERB_ISSUE, VERB_START, ARGV_NUMBER_TEXT, OPTION_RUN_ID, RUN_ID),
                stdout=issue,
                judge=JUDGE_EQUAL,
                expected=True,
                failure_raises=False,
            ),
        ),
        operation_row(
            ident="claim-on-a-host",
            row=OperationRow(
                forge=forge,
                method=OP_CLAIM,
                arguments=CLAIM_ON_HOST,
                argv=(VERB_ISSUE, VERB_START, ARGV_NUMBER_TEXT, OPTION_RUN_ID, RUN_ID, OPTION_HOST, HOST),
                stdout=issue,
                judge=JUDGE_EQUAL,
                expected=True,
                failure_raises=False,
            ),
        ),
        operation_row(
            ident="release",
            row=OperationRow(
                forge=forge,
                method=OP_RELEASE,
                arguments=CLAIM_ON_HOST,
                argv=(VERB_ISSUE, VERB_RELEASE, ARGV_NUMBER_TEXT, OPTION_RUN_ID, RUN_ID, OPTION_HOST, HOST),
                stdout=issue,
            ),
        ),
        *gitlab_rows_of_issue_95(),
    )


def gitlab_rows_of_issue_95() -> Tuple[Any, ...]:
    """Issue #95 design D2's GitLab column: `mr create` takes no description, so the body is not sent."""
    forge = FORGE_GITLAB
    return (
        operation_row(
            ident="remove-a-label",
            row=OperationRow(
                forge=forge,
                method=OP_REMOVE_LABEL,
                arguments=REMOVE_LABEL,
                argv=(VERB_ISSUE, VERB_LABEL_REMOVE, ARGV_NUMBER_TEXT, OPTION_LABELS, LABEL_AWAITING),
                stdout=gitlab_issue(state=GITLAB_OPENED),
            ),
        ),
        operation_row(
            ident="create-a-pull-request",
            row=OperationRow(
                forge=forge,
                method=OP_CREATE_PR,
                arguments=CREATE_PR,
                argv=(
                    VERB_MR,
                    VERB_CREATE,
                    OPTION_SOURCE,
                    ARGV_SETTINGS_BRANCH,
                    OPTION_TARGET,
                    TRUNK_BRANCH,
                    OPTION_TITLE,
                    ARGV_PR_TITLE,
                ),
                stdout={JSON_IID: PR_NUMBER, JSON_SOURCE_BRANCH: ARGV_SETTINGS_BRANCH},
                judge=JUDGE_EQUAL,
                expected=PR_NUMBER,
            ),
        ),
        operation_row(
            ident="close-a-pull-request",
            row=OperationRow(
                forge=forge,
                method=OP_CLOSE_PR,
                arguments=ONE_PR,
                argv=(
                    VERB_CALL,
                    OPERATION_UPDATE_A_MERGE_REQUEST,
                    OPTION_PATH,
                    f"{PARAM_MERGE_REQUEST_IID}{ASSIGNMENT}{PR_NUMBER}",
                    OPTION_RAW_FIELD_SHORT,
                    f"{PARAM_STATE_EVENT}{ASSIGNMENT}{GITLAB_CLOSE_EVENT}",
                ),
                stdout={JSON_IID: PR_NUMBER, JSON_STATE: GITLAB_CLOSED},
            ),
        ),
        operation_row(
            ident="delete-a-branch",
            row=OperationRow(
                forge=forge,
                method=OP_DELETE_BRANCH,
                arguments=DELETE_BRANCH,
                argv=(VERB_DELETE_BRANCH, TARGET_BRANCH),
                stdout={JSON_BRANCH: TARGET_BRANCH, JSON_DELETED: True},
            ),
        ),
    )


OPERATION_ROWS = github_rows() + gitlab_rows()


@dataclass(frozen=True)
class RunnerCall:
    arguments: List[str]
    body_path: Optional[Path]
    body_text: Optional[str]


class RecordingRunner:
    """A `WrapperRunner` that records each argv (and the bytes of the body file it names, read at call time) and
    answers with one exit status and one standard output."""

    def __init__(self, *, returncode: int, stdout: str, stderr: str = NO_OUTPUT) -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.calls: List[RunnerCall] = []

    def run(self, *, arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
        argv = [str(part) for part in arguments]
        body_path: Optional[Path] = None
        body_text: Optional[str] = None
        if OPTION_BODY_FILE in argv and argv.index(OPTION_BODY_FILE) + 1 < len(argv):
            body_path = Path(argv[argv.index(OPTION_BODY_FILE) + 1])
            if body_path.is_file():
                body_text = body_path.read_bytes().decode(encoding=TEXT_ENCODING)
        self.calls.append(RunnerCall(arguments=argv, body_path=body_path, body_text=body_text))
        return subprocess.CompletedProcess(
            args=argv, returncode=self.returncode, stdout=self.stdout, stderr=self.stderr
        )


def call_form(*, argv: Sequence[str]) -> Tuple[object, ...]:
    """A GitLab `call` argv by its members: the verb and operation, the `--path` values, the text fields, the rest."""
    head = tuple(argv[:2])
    rest = list(argv[2:])
    paths: Dict[str, str] = {}
    fields: Dict[str, str] = {}
    others: List[Tuple[str, str]] = []
    while rest:
        option = rest.pop(0)
        value = rest.pop(0) if rest else NO_OUTPUT
        name, _, text = value.partition(ASSIGNMENT)
        if option == OPTION_PATH:
            paths[name] = text
        elif option in (OPTION_RAW_FIELD_SHORT, OPTION_RAW_FIELD):
            fields[name] = text
        else:
            others.append((option, value))
    return head, sorted(paths.items()), sorted(fields.items()), others


def normalized_argv(*, row: OperationRow, argv: Sequence[str]) -> Tuple[object, ...]:
    """`argv` with the body file's path as `BODY_FILE`; a `call` argv (the GitLab retitle, #95's PR closes) by its
    members."""
    parts = list(argv)
    if OPTION_BODY_FILE in parts and parts.index(OPTION_BODY_FILE) + 1 < len(parts):
        parts[parts.index(OPTION_BODY_FILE) + 1] = BODY_FILE
    if parts and parts[0] == VERB_CALL:
        return call_form(argv=parts)
    return tuple(parts)


def issue_tuple(*, issue: Any) -> Tuple[object, object, object, FrozenSet[str]]:
    return issue.number, issue.title, issue.state, frozenset(issue.labels)


def judge_result(*, row: OperationRow, result: Any) -> None:
    if row.judge == JUDGE_ISSUES:
        assert [issue_tuple(issue=issue) for issue in result] == row.expected, result
    elif row.judge == JUDGE_ISSUE:
        assert issue_tuple(issue=result) == row.expected, result
    elif row.judge == JUDGE_EQUAL:
        assert result == row.expected and type(result) is type(row.expected), repr(result)
    elif row.judge == JUDGE_COUNT:
        assert len(result) == row.expected, result


@pytest.mark.parametrize(argnames="row", argvalues=OPERATION_ROWS)
def test_forge_classes_send_each_operation_argv(row: OperationRow, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.3, AC-5.2, AC-5.3, AC-6.1 to AC-6.3 (design D2): each forge class sends exactly its row's argv through
    its `WrapperRunner` (a GitHub body through a file holding its bytes, gone after the call), reads the answer as the
    forge interface states it (`claim-check` exit 3: no live claim), and raises `ForgeCallError` on another exit, the
    claim excepted, whose refusal is a status; the classes' hierarchy shows in their names. Issue #95 design D2 adds
    four rows on each forge (AC-2.1, AC-2.4, AC-3.1, AC-3.5): one label removed per call, a PR created (its number
    read), a PR closed, a branch deleted through the wrapper's own verb."""
    script = load_script(monkeypatch=monkeypatch, names=CLASS_NAMES)
    for error in (script.ForgeCallError, script.GitStepError, script.RecordError):
        assert issubclass(error, script.UpdateIssueError), error
    forge_class = getattr(script, FORGE_CLASSES[row.forge])
    assert issubclass(forge_class, script.UpdateForge), forge_class
    assert hasattr(forge_class, row.method), f"{forge_class.__name__} has no operation {row.method} (#95 design D2)"
    stdout = row.raw_stdout if row.raw_stdout is not None else json_text(document=row.stdout)
    runner = RecordingRunner(returncode=row.exit_code, stdout=stdout)
    result = getattr(forge_class(runner=runner), row.method)(**row.arguments)
    assert len(runner.calls) == 1, [call.arguments for call in runner.calls]
    call = runner.calls[0]
    assert normalized_argv(row=row, argv=call.arguments) == normalized_argv(row=row, argv=row.argv), call.arguments
    if row.body is not None:
        assert call.body_text == row.body, f"the body file holds {call.body_text!r}"
        assert call.body_path is not None and not call.body_path.exists(), f"{call.body_path} is left behind"
    judge_result(row=row, result=result)
    failing = RecordingRunner(returncode=FAILURE_EXIT, stdout=NO_OUTPUT, stderr=SIMULATED_FAILURE)
    if row.failure_raises:
        with pytest.raises(expected_exception=script.ForgeCallError):
            getattr(forge_class(runner=failing), row.method)(**row.arguments)
    else:
        assert getattr(forge_class(runner=failing), row.method)(**row.arguments) is False


#: Design D2: (`delivery.host` or None, the wrappers beside the script, the one chosen or None for none).
FORGE_CHOICE_CASES = (
    pytest.param(HOST_GITHUB, BOTH_WRAPPERS, GITHUB_WRAPPER, id="host-github"),
    pytest.param(HOST_GITLAB, BOTH_WRAPPERS, GITLAB_WRAPPER, id="host-gitlab"),
    pytest.param(None, BOTH_WRAPPERS, GITLAB_WRAPPER, id="no-host-the-first-that-exists"),
    pytest.param(None, (GITHUB_WRAPPER,), GITHUB_WRAPPER, id="no-host-github-alone"),
    pytest.param(None, (GITLAB_WRAPPER,), GITLAB_WRAPPER, id="no-host-gitlab-alone"),
    pytest.param(None, (), None, id="no-wrapper"),
)
EXPECTED_HOLD_LIST: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {
        GITHUB_WRAPPER: (VERB_ISSUE, VERB_LIST, OPTION_STATE, GITHUB_OPEN, OPTION_LABELS, LABEL_HOLD),
        GITLAB_WRAPPER: (VERB_ISSUE, VERB_LIST, OPTION_STATE, GITLAB_OPENED, OPTION_LABELS, LABEL_HOLD),
    }
)


@pytest.mark.parametrize(argnames=("host", "wrappers", "chosen"), argvalues=FORGE_CHOICE_CASES)
def test_forge_choice_follows_delivery_host(
    host: Optional[str],
    wrappers: Tuple[str, ...],
    chosen: Optional[str],
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Design D2: the wrapper is the one beside the script that `delivery.host` names; with no host, the first of
    `gitlab_wrapper.py` and `github_wrapper.py` that exists, run with its forge's argv; with none, the step exits
    not-configured and starts no wrapper."""
    copy_dir = tmp_path / COPY_DIR_NAME
    script = load_script_copy(monkeypatch=monkeypatch, directory=copy_dir, wrappers=wrappers)
    world = World(base=tmp_path / WORLD_DIR_NAME, source=framework_source, spec=WorldSpec(host=host))
    set_marker(monkeypatch=monkeypatch, present=False)
    monkeypatch.chdir(path=world.project)
    capsys.readouterr()
    with recording_processes(answer=answer_wrapper_with_no_issue) as processes:
        try:
            code: object = script.main(argv=list(HOLD_CHECK_ARGV))
        except SystemExit as exit_request:
            code = exit_request.code
    out = capsys.readouterr().out
    runs = processes.wrapper_runs()
    if chosen is None:
        assert code == EXIT_NOT_CONFIGURED, out
        lines = out.splitlines()
        assert len(lines) == 1 and lines[0].startswith(LINE_NOT_CONFIGURED_PREFIX), out
        assert runs == [], [run.argv for run in runs]
        return
    assert code == EXIT_DONE, out
    assert out == f"{LINE_NO_HOLD}{LINE_FEED}", out
    assert len(runs) == 1, [run.argv for run in runs]
    argv = runs[0].argv
    assert Path(argv[1]).resolve() == (copy_dir / chosen).resolve(), argv
    assert tuple(argv[2:]) == EXPECTED_HOLD_LIST[chosen], argv


def captures_both_streams(*, kwargs: Mapping[str, Any]) -> bool:
    if kwargs.get(KWARG_CAPTURE_OUTPUT):
        return True
    return kwargs.get(KWARG_STDOUT) == subprocess.PIPE and kwargs.get(KWARG_STDERR) == subprocess.PIPE


@pytest.mark.parametrize(
    argnames="marked", argvalues=(pytest.param(True, id="marker-set"), pytest.param(False, id="marker-not-set"))
)
def test_wrapper_runner_forwards_the_test_marker(marked: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """DL-020 (design D2): `WrapperRunner` starts `[sys.executable, -X sff_test_marker, <wrapper>, *arguments]` when
    this interpreter holds the marker and `[sys.executable, <wrapper>, *arguments]` otherwise, from the project root,
    standard input closed, both streams captured, no shell and a bounded timeout; it returns the exit status and the
    standard output as text."""
    script = load_script(monkeypatch=monkeypatch, names=(NAME_WRAPPER_RUNNER,))
    wrapper = tmp_path / GITHUB_WRAPPER
    write_bytes(path=wrapper, data=b"")
    set_marker(monkeypatch=monkeypatch, present=marked)
    runner = script.WrapperRunner(root=tmp_path, wrapper=wrapper)
    with recording_processes(answer=answer_wrapper_claim_free) as processes:
        result = runner.run(arguments=[VERB_CLAIM_CHECK, ARGV_NUMBER_TEXT])
    runs = processes.wrapper_runs()
    assert len(runs) == 1, [run.argv for run in processes.runs]
    argv = runs[0].argv
    kwargs = runs[0].kwargs
    prefix = [sys.executable, INTERPRETER_OPTION, MARKER_OPTION] if marked else [sys.executable]
    assert argv[: len(prefix)] == prefix, argv
    assert Path(argv[len(prefix)]).resolve() == wrapper.resolve(), argv
    assert argv[len(prefix) + 1 :] == [VERB_CLAIM_CHECK, ARGV_NUMBER_TEXT], argv
    assert Path(kwargs[KWARG_CWD]).resolve() == tmp_path.resolve(), kwargs.get(KWARG_CWD)
    assert kwargs.get(KWARG_STDIN) == subprocess.DEVNULL, kwargs.get(KWARG_STDIN)
    assert captures_both_streams(kwargs=kwargs), kwargs
    assert not kwargs.get(KWARG_SHELL), kwargs
    timeout = kwargs.get(KWARG_TIMEOUT)
    assert isinstance(timeout, (int, float)) and not isinstance(timeout, bool) and timeout > 0, timeout
    assert result.returncode == CLAIM_FREE_EXIT
    assert result.stdout == CLAIM_FREE_TEXT


# --- AC-8.1 to AC-8.3: records, lock, lines ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RecordWrite:
    path: Path
    data: bytes
    lock_free: bool


class WriteSpy:
    """`framework_settings.write_atomically` recorded: each write's target, bytes, and whether the lock file was
    free at that moment (a second descriptor's `try_lock`), then delegated."""

    def __init__(self, *, real: Callable[..., None], semaphore: ModuleType, lock: Path) -> None:
        self.real = real
        self.semaphore = semaphore
        self.lock = lock
        self.writes: List[RecordWrite] = []

    def __call__(self, *, path: Path, data: bytes, name: str) -> None:
        free = lock_is_free(semaphore=self.semaphore, path=self.lock)
        self.writes.append(RecordWrite(path=Path(path), data=data, lock_free=free))
        self.real(path=path, data=data, name=name)


#: AC-8.1: (the step, the arrangement, the record it writes, that record's members).
RECORD_CASES = (
    pytest.param(
        FILE_ARGV,
        arrange_nothing,
        in_progress_record(tag=TARGET_TAG, number=FIRST_CREATED_NUMBER, waiting=False),
        IN_PROGRESS_MEMBERS,
        id="file-creates",
    ),
    pytest.param(
        FILE_ARGV,
        arrange_skipped,
        held_record(tag=TARGET_TAG, reason=REASON_SKIPPED),
        UPDATE_STEPS_HELD_MEMBERS,
        id="file-skips",
    ),
    pytest.param(
        TAKE_ARGV,
        arrange_take_hold,
        held_record(tag=TARGET_TAG, reason=REASON_HOLD),
        UPDATE_STEPS_HELD_MEMBERS,
        id="take-holds",
    ),
    pytest.param(
        TAKE_ARGV,
        arrange_take,
        in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=False),
        IN_PROGRESS_MEMBERS,
        id="take-takes",
    ),
    # Issue #95 design D10: `approve` and `skip` write #93's shapes, under the lock held for the run.
    pytest.param(
        approve_argv(number=TAKE_NUMBER),
        arrange_take_waiting,
        in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=False),
        IN_PROGRESS_MEMBERS,
        id="approve-approves",
    ),
    pytest.param(
        skip_argv(number=TAKE_NUMBER),
        arrange_take,
        held_record(tag=TARGET_TAG, reason=REASON_SKIPPED),
        UPDATE_STEPS_HELD_MEMBERS,
        id="skip-skips",
    ),
)


@pytest.mark.parametrize(argnames=("argv", "arrange", "record", "members"), argvalues=RECORD_CASES)
def test_records_are_check_records(
    argv: Tuple[str, ...],
    arrange: Callable[..., None],
    record: Dict[str, object],
    members: FrozenSet[str],
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-8.1: each record is written once into the result file through `framework_settings.write_atomically` while
    a second `try_lock` on the lock file fails, as the check's bytes (indent 2, a closing line feed), and
    `read_record` accepts it with exactly its shape's members."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    settings_module = script.framework_settings
    check = script.framework_update_check
    require(module=settings_module, names=(NAME_WRITE_ATOMICALLY,))
    require(module=check, names=(NAME_READ_RECORD,))
    require(module=script.suite_semaphore, names=(NAME_TRY_LOCK, NAME_UNLOCK))
    arrange(world=world, forge=harness.forge)
    spy = WriteSpy(real=settings_module.write_atomically, semaphore=script.suite_semaphore, lock=world.lock)
    monkeypatch.setattr(target=settings_module, name=NAME_WRITE_ATOMICALLY, value=spy)
    outcome = harness.run(argv=argv)
    assert outcome.code in (EXIT_DONE, EXIT_HELD), outcome
    result_writes = [write for write in spy.writes if write.path.resolve() == world.result.resolve()]
    assert len(result_writes) == 1, spy.writes
    assert not result_writes[0].lock_free, "the record was written while the lock file was free"
    assert result_writes[0].data == json_bytes(document=record), result_writes[0].data
    read = check.read_record(path=world.result)
    assert read == record
    assert frozenset(read) == members


def test_busy_lock_does_nothing(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-8.2: while another holder has the lock file, `file` and `take` exit busy at once with no forge call, no
    push and the result file as it was; `labels` and `hold-check`, which take no lock, still run. Issue #95 AC-2.6
    (design D10): `approve` and `skip` exit busy the same way; `fail`, `hold`, `release`, `status` and `mode`, which
    take no lock, run while it is held."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    semaphore = script.suite_semaphore
    require(module=semaphore, names=(NAME_TRY_LOCK, NAME_UNLOCK))
    before = world.result_bytes()
    with held_lock(semaphore=semaphore, path=world.lock):
        for argv, arrange in BUSY_STEPS:
            forge = harness.new_forge()
            arrange(world=world, forge=forge)
            with recording_processes() as processes:
                started = time.monotonic()
                outcome = harness.run(argv=argv)
                elapsed = time.monotonic() - started
            assert_outcome(outcome=outcome, code=EXIT_BUSY, line=LINE_BUSY)
            assert elapsed < BUSY_BOUND_SECONDS, f"{argv[0]} took {elapsed:.1f}s to answer busy"
            assert forge.calls == [], forge.operations()
            assert processes.pushes() == []
            assert world.result_bytes() == before
        forge = harness.new_forge()
        assert_outcome(outcome=harness.run(argv=LABELS_ARGV), code=EXIT_DONE, line=LINE_LABELS)
        assert {call.arguments[ARG_NAME] for call in forge.calls_of(operation=OP_CREATE_LABEL)} == ALL_LABELS
        harness.new_forge()
        assert_outcome(outcome=harness.run(argv=HOLD_CHECK_ARGV), code=EXIT_DONE, line=LINE_NO_HOLD)
        for argv, arrange, line in LOCK_FREE_STEPS:
            forge = harness.new_forge()
            arrange(world=world, forge=forge)
            assert_outcome(outcome=harness.run(argv=argv), code=EXIT_DONE, line=line)
    assert world.result_bytes() == before
    assert world.remote_tip() is None


@dataclass(frozen=True)
class LineCase:
    """AC-8.3: one outcome: the step, its exit status and its line (`{tip}`: the trunk's tip), or its prefix."""

    argv: Tuple[str, ...]
    code: int
    line: str
    arrange: Callable[..., None] = arrange_nothing
    spec: WorldSpec = DEFAULT_SPEC
    prefix: bool = False
    busy: bool = False


def line_case(*, ident: str, case: LineCase) -> Any:
    return pytest.param(case, id=ident)


TAKEN_LINE = LINE_TAKEN.format(number=TAKE_NUMBER, branch=TARGET_BRANCH, sha=TIP_PLACEHOLDER)
TAKEN_OVER_LINE = LINE_TAKEN_OVER.format(number=TAKE_NUMBER, branch=TARGET_BRANCH, sha=TIP_PLACEHOLDER)
LINE_CASES = (
    line_case(
        ident="file-nothing-to-file",
        case=LineCase(argv=FILE_ARGV, code=EXIT_DONE, line=LINE_NOTHING, arrange=arrange_no_record),
    ),
    line_case(
        ident="file-landed",
        case=LineCase(argv=FILE_ARGV, code=EXIT_LANDED, line=LINE_LANDED.format(tag=TARGET_TAG), spec=LANDED_SPEC),
    ),
    line_case(
        ident="file-found",
        case=LineCase(
            argv=FILE_ARGV,
            code=EXIT_DONE,
            line=in_progress_line(tag=TARGET_TAG, number=FOUND_NUMBER, how=HOW_FOUND),
            arrange=arrange_found,
        ),
    ),
    line_case(
        ident="file-created",
        case=LineCase(
            argv=FILE_ARGV,
            code=EXIT_DONE,
            line=in_progress_line(tag=TARGET_TAG, number=FIRST_CREATED_NUMBER, how=HOW_CREATED),
        ),
    ),
    line_case(
        ident="file-reconciled",
        case=LineCase(
            argv=FILE_ARGV,
            code=EXIT_DONE,
            line=in_progress_line(tag=TARGET_TAG, number=LOWER_NUMBER, how=HOW_RECONCILED),
            arrange=arrange_reconciled,
        ),
    ),
    line_case(
        ident="file-retargeted",
        case=LineCase(
            argv=FILE_ARGV,
            code=EXIT_DONE,
            line=in_progress_line(tag=TARGET_TAG, number=OLDER_NUMBER, how=HOW_RETARGETED),
            arrange=arrange_retarget,
        ),
    ),
    line_case(
        ident="file-waiting-for-its-pr",
        case=LineCase(
            argv=FILE_ARGV,
            code=EXIT_DONE,
            line=in_progress_line(tag=MIDDLE_TAG, number=OLDER_NUMBER, how=HOW_WAITING_PR),
            arrange=arrange_waiting_pr,
        ),
    ),
    line_case(
        ident="file-skipped",
        case=LineCase(
            argv=FILE_ARGV,
            code=EXIT_HELD,
            line=LINE_HELD.format(tag=TARGET_TAG, reason=REASON_SKIPPED),
            arrange=arrange_skipped,
        ),
    ),
    line_case(ident="file-off", case=LineCase(argv=FILE_ARGV, code=EXIT_OFF, line=LINE_OFF, spec=OFF_SPEC)),
    line_case(ident="file-busy", case=LineCase(argv=FILE_ARGV, code=EXIT_BUSY, line=LINE_BUSY, busy=True)),
    line_case(
        ident="file-not-configured",
        case=LineCase(
            argv=FILE_ARGV, code=EXIT_NOT_CONFIGURED, line=LINE_NOT_CONFIGURED_PREFIX, spec=NO_SOURCE_SPEC, prefix=True
        ),
    ),
    line_case(
        ident="file-error", case=LineCase(argv=FILE_ARGV, code=EXIT_ERROR, line=NO_OUTPUT, arrange=arrange_list_fails)
    ),
    line_case(ident="take-taken", case=LineCase(argv=TAKE_ARGV, code=EXIT_DONE, line=TAKEN_LINE, arrange=arrange_take)),
    line_case(
        ident="take-taken-over",
        case=LineCase(argv=TAKE_ARGV, code=EXIT_DONE, line=TAKEN_OVER_LINE, arrange=arrange_take_over),
    ),
    line_case(
        ident="take-not-taken",
        case=LineCase(
            argv=TAKE_ARGV, code=EXIT_NOT_TAKEN, line=not_taken_prefix(), arrange=arrange_take_closed, prefix=True
        ),
    ),
    line_case(
        ident="take-waiting",
        case=LineCase(
            argv=TAKE_ARGV,
            code=EXIT_WAITING,
            line=LINE_WAITING.format(number=TAKE_NUMBER),
            arrange=arrange_take_waiting,
        ),
    ),
    line_case(
        ident="take-held",
        case=LineCase(
            argv=TAKE_ARGV,
            code=EXIT_HELD,
            line=LINE_HELD.format(tag=TARGET_TAG, reason=REASON_HOLD),
            arrange=arrange_take_hold,
        ),
    ),
    line_case(
        ident="take-off",
        case=LineCase(argv=TAKE_ARGV, code=EXIT_OFF, line=LINE_OFF, arrange=arrange_take, spec=OFF_SPEC),
    ),
    line_case(
        ident="take-busy",
        case=LineCase(argv=TAKE_ARGV, code=EXIT_BUSY, line=LINE_BUSY, arrange=arrange_take, busy=True),
    ),
    line_case(
        ident="take-error",
        case=LineCase(argv=TAKE_ARGV, code=EXIT_ERROR, line=NO_OUTPUT, arrange=arrange_take_check_fails),
    ),
    line_case(ident="hold-check-no-hold", case=LineCase(argv=HOLD_CHECK_ARGV, code=EXIT_DONE, line=LINE_NO_HOLD)),
    line_case(
        ident="hold-check-held",
        case=LineCase(
            argv=HOLD_CHECK_ARGV,
            code=EXIT_HELD,
            line=LINE_HOLD_CHECK_HELD.format(number=HOLD_NUMBER),
            arrange=arrange_hold,
        ),
    ),
    line_case(ident="hold-check-off", case=LineCase(argv=HOLD_CHECK_ARGV, code=EXIT_OFF, line=LINE_OFF, spec=OFF_SPEC)),
    line_case(ident="labels-present", case=LineCase(argv=LABELS_ARGV, code=EXIT_DONE, line=LINE_LABELS)),
    line_case(
        ident="labels-error",
        case=LineCase(argv=LABELS_ARGV, code=EXIT_ERROR, line=NO_OUTPUT, arrange=arrange_label_fails),
    ),
    line_case(ident="usage-no-step", case=LineCase(argv=(), code=EXIT_USAGE, line=NO_OUTPUT)),
    line_case(ident="usage-unknown-step", case=LineCase(argv=(UNKNOWN_COMMAND,), code=EXIT_USAGE, line=NO_OUTPUT)),
    line_case(
        ident="usage-take-without-a-number",
        case=LineCase(argv=(CMD_TAKE, OPTION_RUN_ID, RUN_ID), code=EXIT_USAGE, line=NO_OUTPUT),
    ),
    line_case(
        ident="usage-take-number-not-an-integer",
        case=LineCase(argv=(CMD_TAKE, NOT_A_NUMBER, OPTION_RUN_ID, RUN_ID), code=EXIT_USAGE, line=NO_OUTPUT),
    ),
    line_case(
        ident="usage-take-without-a-run-id",
        case=LineCase(argv=(CMD_TAKE, str(TAKE_NUMBER)), code=EXIT_USAGE, line=NO_OUTPUT),
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=LINE_CASES)
def test_each_outcome_line_and_status(
    case: LineCase,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-8.3: each outcome of each step prints its one line on standard output and exits with its status; an error
    and a usage error print nothing there."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=case.spec,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    case.arrange(world=world, forge=harness.forge)
    with lock_context(held=case.busy, semaphore=script.suite_semaphore, path=world.lock):
        outcome = harness.run(argv=case.argv)
    if case.code in (EXIT_ERROR, EXIT_USAGE):
        assert_silent(outcome=outcome, code=case.code)
        return
    line = case.line.replace(TIP_PLACEHOLDER, world.trunk_tip)
    if case.prefix:
        assert_outcome_prefix(outcome=outcome, code=case.code, prefix=line)
    else:
        assert_outcome(outcome=outcome, code=case.code, line=line)


DOC_USAGE = "USAGE"
DOC_EXIT_STATUS = "EXIT STATUS"
DOC_OUTPUT = "OUTPUT"
DOC_RECORDS = "RECORDS"
DOC_LABELS = "LABELS"
#: Issue #95 design D13: the docstring's sections, each opened by a line that starts with its name.
DOC_HEADINGS: Tuple[str, ...] = (
    DOC_USAGE,
    DOC_EXIT_STATUS,
    DOC_OUTPUT,
    "THE STEPS",
    DOC_RECORDS,
    DOC_LABELS,
    "THE FORGE",
)
USAGE_COMMAND = "python scripts/framework_update_issue.py"


def docstring_section(*, lines: Sequence[str], heading: str) -> List[str]:
    """The docstring's lines from the one that opens `heading` up to the next section's opening line."""
    starts = [index for index, line in enumerate(lines) if line.startswith(heading)]
    assert starts, f"the docstring has no section {heading} (#95 design D13)"
    following = (index for index in range(starts[0] + 1, len(lines)) if lines[index].startswith(DOC_HEADINGS))
    return list(lines[starts[0] : next(following, len(lines))])


def names_word(*, text: str, word: str) -> bool:
    """Whether `text` names `word` as a word of its own (`hold` is not named by `hold-check`)."""
    return re.search(pattern=f"(?<![\\w-]){re.escape(pattern=word)}(?![\\w-])", string=text) is not None


def names_subject(*, text: str, word: str) -> bool:
    """Whether `text` names `word` as the subject of a status, as #93's EXIT STATUS does: the word alone, then `:` or
    `,` (`file: ...`, `file, take: ...`)."""
    return re.search(pattern=f"(?<![\\w-]){re.escape(pattern=word)}(?=[:,])", string=text) is not None


def usage_names(*, usage: Sequence[str], verb: str) -> bool:
    pattern = re.compile(pattern=f"{re.escape(pattern=USAGE_COMMAND)} {re.escape(pattern=verb)}(?:\\s|$)")
    return any(pattern.match(string=line.strip()) is not None for line in usage)


def test_docstring_states_every_status(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-8.3: each exit status is the constant of design D2's table, and the script's docstring states it on a line
    naming both its number and its constant. Issue #95 AC-6.5 (design D13): the docstring states every verb's
    command (USAGE), its statuses (EXIT STATUS) and its line (OUTPUT), names the verbs that write a record (RECORDS)
    and the needs-operator label (LABELS)."""
    script = load_script(monkeypatch=monkeypatch, names=tuple(name for name, _ in EXIT_STATUSES))
    lines = (script.__doc__ or NO_OUTPUT).splitlines()
    for name, code in EXIT_STATUSES:
        assert getattr(script, name) == code, f"{name} is {getattr(script, name)!r}, not {code} (design D2)"
        number = re.compile(pattern=f"(?<![0-9]){code}(?![0-9])")
        stated = [line for line in lines if name in line and number.search(string=line) is not None]
        assert stated, f"the docstring states no line naming {code} and {name} (AC-8.3)"
    usage = docstring_section(lines=lines, heading=DOC_USAGE)
    output = docstring_section(lines=lines, heading=DOC_OUTPUT)
    exits = LINE_FEED.join(docstring_section(lines=lines, heading=DOC_EXIT_STATUS))
    for verb in ALL_VERBS:
        assert usage_names(usage=usage, verb=verb), f"USAGE states no `{USAGE_COMMAND} {verb}` (AC-6.5)"
        assert any(line.split()[:1] == [verb] for line in output), f"OUTPUT states no line of {verb} (AC-6.5)"
        assert names_subject(text=exits, word=verb), f"EXIT STATUS names no status of {verb} (AC-6.5)"
    records = LINE_FEED.join(docstring_section(lines=lines, heading=DOC_RECORDS))
    for verb in RECORD_VERBS:
        assert names_word(text=records, word=verb), f"RECORDS names no record of {verb} (AC-6.5)"
    labels = LINE_FEED.join(docstring_section(lines=lines, heading=DOC_LABELS))
    assert LABEL_NEEDS_OPERATOR in labels, f"LABELS does not name {LABEL_NEEDS_OPERATOR} (AC-6.5)"


# --- Issue #95: the arrangements of the forge model -------------------------------------------------------------------

#: Issue #95 AC-1.1: the trunk asks; the working tree says otherwise.
ASK_SPEC = WorldSpec(trunk_mode=MODE_ASK, tree_mode=MODE_AUTO)


def arrange_take_needs_operator(*, world: World, forge: FakeForge) -> None:
    forge.add_issue(number=TAKE_NUMBER, title=TARGET_TITLE, labels=(LABEL_UPDATE, LABEL_NEEDS_OPERATOR))


def arrange_take_both_labels(*, world: World, forge: FakeForge) -> None:
    forge.add_issue(number=TAKE_NUMBER, title=TARGET_TITLE, labels=(LABEL_UPDATE, LABEL_AWAITING, LABEL_NEEDS_OPERATOR))


def arrange_two_holds(*, world: World, forge: FakeForge) -> None:
    """Two open issues carrying the hold label: #93's `Pause the framework updates` and a hold issue of `hold`."""
    arrange_hold(world=world, forge=forge)
    forge.add_issue(number=SECOND_HOLD_NUMBER, title=HOLD_ISSUE_TITLE, labels=(LABEL_HOLD,))


def arrange_held_update_issue(*, world: World, forge: FakeForge) -> None:
    """The update issue carries the hold label itself, as `hold` leaves it with an open update issue (design D7)."""
    forge.add_issue(number=TAKE_NUMBER, title=TARGET_TITLE, labels=(LABEL_UPDATE, LABEL_HOLD))


def arrange_status_ready_claimed(*, world: World, forge: FakeForge) -> None:
    """A lower issue labelled `framework-update` under a foreign title, the update issue claimed by another run, and a
    higher update issue of a newer tag."""
    forge.add_issue(number=OLDER_NUMBER, title=DECOY_TITLES[0])
    arrange_take(world=world, forge=forge)
    forge.add_update_issue(number=FIRST_CREATED_NUMBER, tag=NEWER_TAG)
    forge.claims[TAKE_NUMBER] = OTHER_RUN_ID


def arrange_closed_waiting(*, world: World, forge: FakeForge) -> None:
    forge.add_issue(number=TAKE_NUMBER, title=TARGET_TITLE, state=ISSUE_CLOSED, labels=(LABEL_UPDATE, LABEL_AWAITING))


def arrange_unlabelled_waiting(*, world: World, forge: FakeForge) -> None:
    forge.add_issue(number=TAKE_NUMBER, title=TARGET_TITLE, labels=(LABEL_AWAITING,))


def arrange_foreign_waiting(*, world: World, forge: FakeForge) -> None:
    forge.add_issue(number=TAKE_NUMBER, title=DECOY_TITLES[0], labels=(LABEL_UPDATE, LABEL_AWAITING))


def arrange_none_waiting(*, world: World, forge: FakeForge) -> None:
    """AC-2.3: an open update issue carrying neither label, the waiting label on an issue without `framework-update`
    and on a closed update issue: none qualifies for `approve` without N."""
    arrange_take(world=world, forge=forge)
    forge.add_issue(number=LOWER_NUMBER, title=TARGET_TITLE, labels=(LABEL_AWAITING,))
    forge.add_update_issue(number=OLDER_NUMBER, tag=MIDDLE_TAG, state=ISSUE_CLOSED, waiting=True)


def arrange_none_open(*, world: World, forge: FakeForge) -> None:
    """AC-2.5, AC-3.4: an open foreign title labelled `framework-update` and a closed update issue: no open update
    issue."""
    forge.add_issue(number=OLDER_NUMBER, title=DECOY_TITLES[0])
    forge.add_update_issue(number=FOUND_NUMBER, tag=TARGET_TAG, state=ISSUE_CLOSED)


def arrange_update_issues_to_hold(*, world: World, forge: FakeForge) -> None:
    """AC-3.4: a foreign title and a closed update issue below the lowest open update issue, a newer one above it."""
    arrange_none_open(world=world, forge=forge)
    arrange_take(world=world, forge=forge)
    forge.add_update_issue(number=FIRST_CREATED_NUMBER, tag=NEWER_TAG)


def carried_labels(*, labels: Sequence[str]) -> Tuple[str, ...]:
    """Design D4 step 3: the waiting label and the needs-operator label, those carried, in that order."""
    return tuple(label for label in (LABEL_AWAITING, LABEL_NEEDS_OPERATOR) if label in labels)


# --- Issue #95: a step's timeline and its writes ----------------------------------------------------------------------


class Timeline:
    """Design D4, D5: one step's events in order: its forge calls (`FakeForge.timeline`), the `git ls-remote` of the
    update branch (`answer`, the recorder's hook) and the record's write (`write`, in place of
    `framework_settings.write_atomically`, delegating)."""

    def __init__(self, *, real_write: Callable[..., None], result: Path, ref: str = TARGET_REF) -> None:
        self.events: List[str] = []
        self.real_write = real_write
        self.result = result.resolve()
        self.ref = ref

    def write(self, *, path: Path, data: bytes, name: str) -> None:
        if Path(path).resolve() == self.result:
            self.events.append(EVENT_RECORD)
        self.real_write(path=path, data=data, name=name)

    def answer(self, *, argv: List[str]) -> Optional[Answer]:
        if is_git(argv=argv) and GIT_LS_REMOTE in argv and self.ref in argv:
            self.events.append(EVENT_BRANCH_READ)
        return None

    def kept(self, *, events: FrozenSet[str]) -> List[str]:
        return [event for event in self.events if event in events]


def install_timeline(
    *, script: ModuleType, world: World, forge: FakeForge, monkeypatch: pytest.MonkeyPatch
) -> Timeline:
    settings_module = script.framework_settings
    require(module=settings_module, names=(NAME_WRITE_ATOMICALLY,))
    timeline = Timeline(real_write=settings_module.write_atomically, result=world.result)
    monkeypatch.setattr(target=settings_module, name=NAME_WRITE_ATOMICALLY, value=timeline.write)
    forge.timeline = timeline.events
    return timeline


def write_pairs(*, forge: FakeForge) -> List[Tuple[str, Dict[str, Any]]]:
    return [(call.operation, dict(call.arguments)) for call in forge.writes()]


def approve_writes(*, number: int, tag: str, carried: Sequence[str]) -> List[Tuple[str, Dict[str, Any]]]:
    """AC-2.1, AC-2.2: the approval comment, then one removal per carried label; nothing when none is carried."""
    if not carried:
        return []
    body = APPROVE_COMMENT.format(tag=tag, branch=update_branch(tag=tag))
    removals = [(OP_REMOVE_LABEL, {ARG_NUMBER: number, ARG_LABEL: label}) for label in carried]
    return [(OP_COMMENT, {ARG_NUMBER: number, ARG_BODY: body}), *removals]


def skip_writes(*, number: int, tag: str, deleted: bool) -> List[Tuple[str, Dict[str, Any]]]:
    """AC-2.4: the writes beside the PR closes: the branch's deletion when the remote has it, the comment, the close."""
    deletion: List[Tuple[str, Dict[str, Any]]] = [(OP_DELETE_BRANCH, {ARG_BRANCH: update_branch(tag=tag)})]
    comment = (OP_COMMENT, {ARG_NUMBER: number, ARG_BODY: SKIP_COMMENT.format(tag=tag)})
    return [*(deletion if deleted else []), comment, (OP_CLOSE, {ARG_NUMBER: number})]


def skip_events(*, prs: int, branch: bool) -> List[str]:
    """AC-2.4: the PR list, each close, the branch read, its deletion when present, the comment, the close, the
    record."""
    deletion = [OP_DELETE_BRANCH] if branch else []
    return [OP_OPEN_PRS, *([OP_CLOSE_PR] * prs), EVENT_BRANCH_READ, *deletion, OP_COMMENT, OP_CLOSE, EVENT_RECORD]


# --- Issue #95: the body's question (design D3) -----------------------------------------------------------------------


def first_line(*, message: str) -> str:
    """Design D3: the text before the first line boundary `str.splitlines` recognises; "" for no message."""
    lines = message.splitlines()
    return lines[0] if lines else NO_OUTPUT


def assert_question_line(*, line: str, tag: str, message: str) -> None:
    """AC-1.1, AC-1.2: the tag, its branch, the first line of its message in a code span whose fence is longer than
    that line's longest backtick run (or `(no notes)`), and the trunk's installed tag."""
    opening = QUESTION_OPENING.format(tag=tag, branch=update_branch(tag=tag))
    closing = QUESTION_CLOSING.format(installed=INSTALLED_TAG)
    assert line.startswith(opening), f"{line!r} does not open with {opening!r}"
    assert line.endswith(closing), f"{line!r} does not close with {closing!r}"
    span = line[len(opening) : len(line) - len(closing)]
    text = first_line(message=message)
    if not text:
        assert span in NO_NOTES_SPANS, f"{span!r} is not {NO_NOTES!r} for a message with no first line"
        return
    match = CODE_SPAN_RE.fullmatch(string=span)
    assert match is not None, f"{span!r} is no inline code span"
    assert match.group(SPAN_TEXT) == text, f"the span holds {match.group(SPAN_TEXT)!r}, not {text!r}"
    fence = len(match.group(SPAN_FENCE))
    assert fence > longest_backtick_run(text=text), (
        f"a fence of {fence} around a run of {longest_backtick_run(text=text)}"
    )


def assert_question_body(*, body: str, mode: str, tag: str, message: str) -> None:
    """AC-1.1, AC-1.2: the provenance lines, then `## Question` in place of `## Ask`: the question line and the three
    answers in order, no line opening with `/`, before `## Releases crossed`."""
    lines = body.split(sep=LINE_FEED)
    assert lines[:3] == [ORIGIN_LINE, SUBJECT_LINE, RATIONALE_LINE.format(mode=mode)], body
    assert ASK_HEADING not in lines, f"the body of a waiting issue keeps {ASK_HEADING}: {body}"
    assert lines.count(QUESTION_HEADING) == 1, f"the body has no one {QUESTION_HEADING}: {body}"
    assert RELEASES_HEADING in lines, body
    start = lines.index(QUESTION_HEADING)
    end = lines.index(RELEASES_HEADING)
    assert 3 <= start < end, f"{QUESTION_HEADING} is not between the provenance lines and {RELEASES_HEADING}: {body}"
    section = [line for line in lines[start + 1 : end] if line]
    assert len(section) == 1 + len(QUESTION_ANSWERS), f"the question holds {len(section)} lines: {section}"
    assert tuple(section[1:]) == QUESTION_ANSWERS, section
    assert not any(line.startswith(QUICK_ACTION_PREFIX) for line in section), section
    assert_question_line(line=section[0], tag=tag, message=message)


def assert_ask_body(*, body: str, mode: str) -> None:
    """AC-1.3: #93's `## Ask` and its sentence, and no question."""
    lines = body.split(sep=LINE_FEED)
    assert lines[:3] == [ORIGIN_LINE, SUBJECT_LINE, RATIONALE_LINE.format(mode=mode)], body
    assert QUESTION_HEADING not in lines, f"the body asks though the issue does not wait: {body}"
    assert ASK_HEADING in lines, body
    assert ASK_SENTENCE.format(tag=TARGET_TAG, branch=TARGET_BRANCH, installed=INSTALLED_TAG) in lines, body


def written_body(*, forge: FakeForge, retarget: bool) -> str:
    """The body `file` wrote: its one retitle's when it retargeted, else its one create's."""
    writes = forge.calls_of(operation=OP_RETITLE if retarget else OP_CREATE_ISSUE)
    assert len(writes) == 1, forge.operations()
    return str(writes[0].arguments[ARG_BODY])


QUESTION_CASES = (
    pytest.param(QUESTION_BACKTICKS_TAG, id="backtick-runs-and-a-second-paragraph"),
    pytest.param(QUESTION_COMMAND_TAG, id="a-quick-action-first"),
    pytest.param(QUESTION_MENTION_TAG, id="a-mention-and-a-link"),
    pytest.param(QUESTION_EMPTY_TAG, id="no-message"),
)


@pytest.mark.parametrize(argnames="tag", argvalues=QUESTION_CASES)
def test_waiting_issue_body_holds_the_question(
    tag: str,
    tmp_path: Path,
    question_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-1.1, AC-1.2 (design D3): in `ask` at the trunk, the created issue's body holds `## Question`
    between the provenance lines and `## Releases crossed`: one line naming the tag, its branch, the first line of
    its tag message in a code span longer than its backtick runs and the installed tag, then the three answers; no
    line opens with `/`, whatever the message holds."""
    _, world, harness = make_harness(
        tmp_path=tmp_path, source=question_source, spec=ASK_SPEC, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )
    world.write_record(record=available_record(tag=tag))
    outcome = harness.run(argv=FILE_ARGV)
    assert_outcome(
        outcome=outcome, code=EXIT_DONE, line=in_progress_line(tag=tag, number=FIRST_CREATED_NUMBER, how=HOW_CREATED)
    )
    creates = harness.forge.calls_of(operation=OP_CREATE_ISSUE)
    assert len(creates) == 1, harness.forge.operations()
    assert set(creates[0].arguments[ARG_LABELS]) == expected_labels(mode=MODE_ASK)
    body = str(creates[0].arguments[ARG_BODY])
    assert_question_body(body=body, mode=MODE_ASK, tag=tag, message=QUESTION_MESSAGE_OF[tag])


@dataclass(frozen=True)
class ShapeCase:
    """AC-1.3: the trunk's mode, whether `file` retargets an older issue (else it creates), whether that issue carries
    the waiting label before the step, and whether the body asks."""

    trunk_mode: str
    retarget: bool
    labelled: bool
    question: bool


SHAPE_CASES = (
    pytest.param(ShapeCase(trunk_mode=MODE_AUTO, retarget=False, labelled=False, question=False), id="create-in-auto"),
    pytest.param(ShapeCase(trunk_mode=MODE_ASK, retarget=False, labelled=False, question=True), id="create-in-ask"),
    pytest.param(
        ShapeCase(trunk_mode=MODE_AUTO, retarget=True, labelled=False, question=False), id="retarget-in-auto-unlabelled"
    ),
    pytest.param(
        ShapeCase(trunk_mode=MODE_AUTO, retarget=True, labelled=True, question=True),
        id="retarget-in-auto-still-labelled",
    ),
    pytest.param(ShapeCase(trunk_mode=MODE_ASK, retarget=True, labelled=False, question=True), id="retarget-in-ask"),
)


@pytest.mark.parametrize(argnames="case", argvalues=SHAPE_CASES)
def test_body_has_question_exactly_when_waiting(
    case: ShapeCase,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-1.3 (design D3): the body asks exactly when the issue carries the waiting label after the write:
    a create in `ask`, a retarget in `ask` or of an issue still labelled; a create in `auto` carries
    `framework-update` alone and #93's `## Ask`, as does a retarget in `auto` of an unlabelled issue."""
    tree_mode = MODE_AUTO if case.trunk_mode == MODE_ASK else MODE_ASK
    spec = WorldSpec(trunk_mode=case.trunk_mode, tree_mode=tree_mode)
    _, world, harness = make_harness(
        tmp_path=tmp_path, source=framework_source, spec=spec, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )
    forge = harness.forge
    if case.retarget:
        forge.add_update_issue(number=OLDER_NUMBER, tag=MIDDLE_TAG, waiting=case.labelled)
    outcome = harness.run(argv=FILE_ARGV)
    number, how = (OLDER_NUMBER, HOW_RETARGETED) if case.retarget else (FIRST_CREATED_NUMBER, HOW_CREATED)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=in_progress_line(tag=TARGET_TAG, number=number, how=how))
    body = written_body(forge=forge, retarget=case.retarget)
    if case.question:
        assert_question_body(body=body, mode=case.trunk_mode, tag=TARGET_TAG, message=MESSAGE_TARGET)
    else:
        assert_ask_body(body=body, mode=case.trunk_mode)
    if not case.retarget:
        labels = forge.calls_of(operation=OP_CREATE_ISSUE)[0].arguments[ARG_LABELS]
        assert set(labels) == expected_labels(mode=case.trunk_mode), labels


# --- Issue #95: approve (design D4) -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class ApproveCase:
    """AC-2.1, AC-2.2: the labels of the update issue N before `approve N`, in the model's order, and the world."""

    labels: Tuple[str, ...]
    spec: WorldSpec = DEFAULT_SPEC


APPROVE_CASES = (
    pytest.param(ApproveCase(labels=(LABEL_UPDATE, LABEL_AWAITING)), id="waiting"),
    pytest.param(ApproveCase(labels=(LABEL_UPDATE, LABEL_NEEDS_OPERATOR)), id="needs-the-operator"),
    pytest.param(
        ApproveCase(labels=(LABEL_UPDATE, LABEL_NEEDS_OPERATOR, LABEL_AWAITING)), id="both-labels-the-waiting-one-first"
    ),
    pytest.param(ApproveCase(labels=(LABEL_UPDATE,)), id="neither-label"),
    pytest.param(ApproveCase(labels=(LABEL_UPDATE, LABEL_AWAITING), spec=OFF_SPEC), id="waiting-in-mode-off"),
)


@pytest.mark.parametrize(argnames="case", argvalues=APPROVE_CASES)
def test_approve_comments_then_removes_carried_labels(
    case: ApproveCase,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-2.1, AC-2.2 (design D4): `approve N` comments the approval on N, then removes each of the waiting
    and the needs-operator label N carries, one per call, then records `in-progress` with N, its tag and
    `waiting_for_approval: false`; with neither label it writes nothing on the forge and records the same; in every
    mode; a lower waiting update issue is not touched."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=case.spec,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    forge.add_issue(number=TAKE_NUMBER, title=TARGET_TITLE, labels=case.labels)
    forge.add_update_issue(number=LOWER_NUMBER, tag=MIDDLE_TAG, waiting=True)
    timeline = install_timeline(script=script, world=world, forge=forge, monkeypatch=monkeypatch)
    with recording_processes() as processes:
        outcome = harness.run(argv=approve_argv(number=TAKE_NUMBER))
    carried = carried_labels(labels=case.labels)
    approved = LINE_APPROVED.format(number=TAKE_NUMBER, tag=TARGET_TAG)
    line = approved if carried else LINE_NOTHING_WAITING.format(number=TAKE_NUMBER)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=line)
    assert write_pairs(forge=forge) == approve_writes(number=TAKE_NUMBER, tag=TARGET_TAG, carried=carried)
    expected_events = [OP_COMMENT, *([OP_REMOVE_LABEL] * len(carried)), EVENT_RECORD] if carried else [EVENT_RECORD]
    assert timeline.kept(events=APPROVE_EVENTS) == expected_events, timeline.events
    record = in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=False)
    assert world.result_bytes() == json_bytes(document=record)
    assert forge.issues[TAKE_NUMBER].labels == [label for label in case.labels if label not in carried]
    assert forge.issues[LOWER_NUMBER].labels == [LABEL_UPDATE, LABEL_AWAITING]
    assert processes.pushes() == []


@dataclass(frozen=True)
class LabelledIssue:
    """One issue of a property's forge: its number, title, labels and state."""

    number: int
    title: str
    labels: Tuple[str, ...]
    state: str = ISSUE_OPEN


#: AC-2.3, AC-2.4: the titles of a property's issues: update titles, decoys and the hold issue's.
LABELLED_TITLES: Tuple[str, ...] = (*ANY_TITLES, HOLD_ISSUE_TITLE)
LABEL_CHOICES: Tuple[str, ...] = (LABEL_UPDATE, LABEL_AWAITING, LABEL_NEEDS_OPERATOR, LABEL_HOLD)
#: AC-3.5: the titles of the issues carrying the hold label: the hold issue's (often), near ones, #93's, others.
HOLD_SEED_TITLES: Tuple[str, ...] = (
    HOLD_ISSUE_TITLE,
    HOLD_ISSUE_TITLE,
    *NEAR_HOLD_TITLES,
    HOLD_TITLE,
    TARGET_TITLE,
    DECOY_TITLES[0],
)
OTHER_LABELS: Tuple[str, ...] = (LABEL_UPDATE, LABEL_AWAITING, LABEL_NEEDS_OPERATOR)
SEED_STATES: Tuple[str, ...] = (ISSUE_OPEN, ISSUE_OPEN, ISSUE_CLOSED)


@st.composite
def labelled_open_sets(draw: st.DrawFn) -> Tuple[LabelledIssue, ...]:
    """AC-2.3, AC-2.4: open issues with any labels: update issues, decoy titles, the hold issue, and update titles
    carrying the waiting label without `framework-update`."""
    numbers = draw(strategy=st.lists(elements=ISSUE_NUMBERS, max_size=SET_MAX_SIZE, unique=True))
    return tuple(
        LabelledIssue(
            number=number,
            title=draw(strategy=st.sampled_from(elements=LABELLED_TITLES)),
            labels=tuple(draw(strategy=st.lists(elements=st.sampled_from(elements=LABEL_CHOICES), unique=True))),
        )
        for number in numbers
    )


@st.composite
def hold_label_sets(draw: st.DrawFn) -> Tuple[LabelledIssue, ...]:
    """AC-3.5: open and closed issues, each carrying the hold label or not, under the hold issue's title or another."""
    numbers = draw(strategy=st.lists(elements=ISSUE_NUMBERS, max_size=SET_MAX_SIZE, unique=True))
    issues: List[LabelledIssue] = []
    for number in numbers:
        others = tuple(draw(strategy=st.lists(elements=st.sampled_from(elements=OTHER_LABELS), unique=True)))
        held = draw(strategy=st.booleans())
        issues.append(
            LabelledIssue(
                number=number,
                title=draw(strategy=st.sampled_from(elements=HOLD_SEED_TITLES)),
                labels=(*others, LABEL_HOLD) if held else others,
                state=draw(strategy=st.sampled_from(elements=SEED_STATES)),
            )
        )
    return tuple(issues)


@dataclass(frozen=True)
class SkipSeed:
    """AC-2.4: a property's open issues, and whether the update PR of the lowest update issue's branch is open."""

    issues: Tuple[LabelledIssue, ...]
    with_pr: bool


@st.composite
def skip_sets(draw: st.DrawFn) -> SkipSeed:
    return SkipSeed(issues=draw(strategy=labelled_open_sets()), with_pr=draw(strategy=st.booleans()))


def seed_labelled(*, forge: FakeForge, issues: Sequence[LabelledIssue]) -> None:
    for issue in issues:
        forge.add_issue(number=issue.number, title=issue.title, state=issue.state, labels=issue.labels)


def is_update_seed(*, issue: LabelledIssue) -> bool:
    """An open update issue: open, labelled `framework-update`, titled exactly for a release tag."""
    return issue.state == ISSUE_OPEN and LABEL_UPDATE in issue.labels and issue.title in TAG_OF_TITLE


def test_approve_without_number_takes_lowest_waiting(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-2.3 (property): over any set of open issues with any labels, `approve` without N acts on the
    lowest-numbered open update issue carrying the waiting or the needs-operator label and writes to no other issue;
    with none, it exits 18 with no call beyond the list and the result file's bytes unchanged."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    @hypothesis.settings(max_examples=GIT_PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(issues=labelled_open_sets())
    def the_approve_property(issues: Tuple[LabelledIssue, ...]) -> None:
        world.write_available()
        forge = harness.new_forge()
        seed_labelled(forge=forge, issues=issues)
        before = world.result_bytes()
        outcome = harness.run(argv=approve_argv())
        waiting = [issue for issue in issues if is_update_seed(issue=issue) and carried_labels(labels=issue.labels)]
        if not waiting:
            assert_outcome(outcome=outcome, code=EXIT_NO_UPDATE_ISSUE, line=LINE_NONE_WAITING)
            assert set(forge.operations()) <= {OP_LIST_ISSUES}, forge.operations()
            assert world.result_bytes() == before
            return
        chosen = min(waiting, key=lambda issue: issue.number)
        tag = TAG_OF_TITLE[chosen.title]
        assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_APPROVED.format(number=chosen.number, tag=tag))
        carried = carried_labels(labels=chosen.labels)
        assert write_pairs(forge=forge) == approve_writes(number=chosen.number, tag=tag, carried=carried)
        assert world.record() == in_progress_record(tag=tag, number=chosen.number, waiting=False)

    the_approve_property()


# --- Issue #95: skip (design D5) --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SkipCase:
    """AC-2.4: the open update PRs of the issue's branch, whether the remote has the branch, and the world."""

    prs: Tuple[int, ...]
    branch: bool
    spec: WorldSpec = DEFAULT_SPEC


SKIP_CASES = (
    pytest.param(SkipCase(prs=(PR_NUMBER, SECOND_PR_NUMBER), branch=True), id="two-prs-and-the-branch"),
    pytest.param(SkipCase(prs=(), branch=False), id="no-pr-and-no-branch"),
    pytest.param(SkipCase(prs=(), branch=True, spec=OFF_SPEC), id="the-branch-in-mode-off"),
)


@pytest.mark.parametrize(argnames="case", argvalues=SKIP_CASES)
def test_skip_closes_prs_deletes_branch_then_closes(
    case: SkipCase,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-2.4 (design D5): `skip N` closes every open update PR of `framework-update-<tag>`, reads the
    branch with `git ls-remote`, deletes it only when the remote has it, comments the skip, closes N and records
    `held` `skipped`, in that order, in every mode; the update PR of another branch stays open."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=case.spec,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    arrange_take(world=world, forge=forge)
    for number in case.prs:
        forge.add_pr(branch=TARGET_BRANCH, number=number)
    forge.add_pr(branch=update_branch(tag=MIDDLE_TAG), number=DECOY_PR_NUMBER)
    if case.branch:
        world.push_branch(commit=world.trunk_base)
    timeline = install_timeline(script=script, world=world, forge=forge, monkeypatch=monkeypatch)
    with recording_processes(answer=timeline.answer) as processes:
        outcome = harness.run(argv=skip_argv(number=TAKE_NUMBER))
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_SKIPPED.format(number=TAKE_NUMBER, tag=TARGET_TAG))
    assert timeline.kept(events=SKIP_EVENTS) == skip_events(prs=len(case.prs), branch=case.branch), timeline.events
    assert [call.arguments[ARG_BRANCH] for call in forge.calls_of(operation=OP_OPEN_PRS)] == [TARGET_BRANCH]
    closes = sorted(call.arguments[ARG_NUMBER] for call in forge.calls_of(operation=OP_CLOSE_PR))
    assert closes == sorted(case.prs), forge.operations()
    others = [pair for pair in write_pairs(forge=forge) if pair[0] != OP_CLOSE_PR]
    assert others == skip_writes(number=TAKE_NUMBER, tag=TARGET_TAG, deleted=case.branch), forge.operations()
    assert forge.open_prs[update_branch(tag=MIDDLE_TAG)] == [DECOY_PR_NUMBER]
    assert world.result_bytes() == json_bytes(document=held_record(tag=TARGET_TAG, reason=REASON_SKIPPED))
    assert processes.pushes() == []


def test_skip_without_number_takes_lowest(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-2.4 (property): over any set of open issues with any labels, `skip` without N acts on the
    lowest-numbered open update issue, whatever its labels, closing its branch's open update PR, and writes to no
    other issue; with none, it exits 18 with no call beyond the list and the result file's bytes unchanged."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    @hypothesis.settings(max_examples=GIT_PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(seed=skip_sets())
    def the_skip_property(seed: SkipSeed) -> None:
        world.write_available()
        forge = harness.new_forge()
        seed_labelled(forge=forge, issues=seed.issues)
        before = world.result_bytes()
        updates = [issue for issue in seed.issues if is_update_seed(issue=issue)]
        chosen = min(updates, key=lambda issue: issue.number) if updates else None
        if chosen is not None and seed.with_pr:
            forge.add_pr(branch=update_branch(tag=TAG_OF_TITLE[chosen.title]), number=PROPERTY_PR_BASE)
        outcome = harness.run(argv=skip_argv())
        if chosen is None:
            assert_outcome(outcome=outcome, code=EXIT_NO_UPDATE_ISSUE, line=LINE_NONE_OPEN)
            assert set(forge.operations()) <= {OP_LIST_ISSUES}, forge.operations()
            assert world.result_bytes() == before
            return
        tag = TAG_OF_TITLE[chosen.title]
        assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_SKIPPED.format(number=chosen.number, tag=tag))
        closes = [call.arguments[ARG_NUMBER] for call in forge.calls_of(operation=OP_CLOSE_PR)]
        assert closes == ([PROPERTY_PR_BASE] if seed.with_pr else []), forge.operations()
        others = [pair for pair in write_pairs(forge=forge) if pair[0] != OP_CLOSE_PR]
        assert others == skip_writes(number=chosen.number, tag=tag, deleted=False), forge.operations()
        assert world.record() == held_record(tag=tag, reason=REASON_SKIPPED)

    the_skip_property()


# --- Issue #95: the refusals of approve, skip and fail (AC-2.5, AC-5.3) -----------------------------------------------

NOT_UPDATE_SHAPES: Tuple[Tuple[str, Callable[..., None]], ...] = (
    ("closed", arrange_closed_waiting),
    ("unlabelled", arrange_unlabelled_waiting),
    ("foreign-title", arrange_foreign_waiting),
)
REFUSING_STEPS: Tuple[Tuple[str, ...], ...] = (
    approve_argv(number=TAKE_NUMBER),
    skip_argv(number=TAKE_NUMBER),
    fail_argv(),
)
#: (the step, the arrangement, the line): N not an open update issue, each shape carrying the waiting label, or none.
REFUSAL_CASES = (
    *(
        pytest.param(argv, arrange, LINE_NOT_UPDATE_ISSUE.format(number=TAKE_NUMBER), id=f"{argv[0]}-{shape}")
        for argv in REFUSING_STEPS
        for shape, arrange in NOT_UPDATE_SHAPES
    ),
    pytest.param(approve_argv(), arrange_none_waiting, LINE_NONE_WAITING, id="approve-none-waits"),
    pytest.param(skip_argv(), arrange_none_open, LINE_NONE_OPEN, id="skip-none-is-open"),
)


@pytest.mark.parametrize(argnames=("argv", "arrange", "line"), argvalues=REFUSAL_CASES)
def test_operator_steps_refuse_non_update_issue(
    argv: Tuple[str, ...],
    arrange: Callable[..., None],
    line: str,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-2.5, AC-5.3 (design D1): `approve N`, `skip N` and `fail N` for an N that is closed, lacks
    `framework-update` or has a foreign title, `approve` with no issue waiting and `skip` with none open, each exit 18
    with its line, write nothing on the forge, push nothing and leave the result file's bytes unchanged."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    arrange(world=world, forge=harness.forge)
    before = world.result_bytes()
    with recording_processes() as processes:
        outcome = harness.run(argv=argv)
    assert_outcome(outcome=outcome, code=EXIT_NO_UPDATE_ISSUE, line=line)
    assert harness.forge.writes() == [], harness.forge.operations()
    assert processes.pushes() == []
    assert world.result_bytes() == before


# --- Issue #95: mode (design D9) --------------------------------------------------------------------------------------


def prepare_mode(*, script: ModuleType, world: World, monkeypatch: pytest.MonkeyPatch, advance: Optional[str]) -> None:
    """The `mode` rows: `utc_stamp` fixed, the clone's own committer, and the trunk moved on to `advance`'s mode
    after the clone when given."""
    require(module=script, names=(NAME_UTC_STAMP, NAME_HOOKED_TIMEOUT))
    monkeypatch.setattr(target=script, name=NAME_UTC_STAMP, value=fixed_stamp)
    world.configure_identity()
    if advance is not None:
        world.advance_trunk(mode=advance)


def worktree_adds(*, processes: ProcessRecord) -> List[List[str]]:
    """The arguments after `add` of each `git worktree add` run."""
    adds: List[List[str]] = []
    for run in processes.runs:
        if is_git(argv=run.argv) and GIT_WORKTREE in run.argv:
            index = run.argv.index(GIT_WORKTREE)
            if run.argv[index + 1 : index + 2] == [GIT_ADD]:
                adds.append(run.argv[index + 2 :])
    return adds


def the_worktree(*, processes: ProcessRecord, tip: str) -> Path:
    """Design D9 step 3: the step's one `git worktree add --detach <dir>/worktree <T>`, at the trunk's tip T."""
    adds = worktree_adds(processes=processes)
    assert len(adds) == 1, f"the step added {len(adds)} worktrees: {adds}"
    assert DETACH_OPTION in adds[0], f"the worktree is not detached: {adds[0]}"
    positional = [part for part in adds[0] if not part.startswith(OPTION_MARK)]
    assert len(positional) == 2, f"no path and commit in {adds[0]}"
    assert positional[1] == tip, f"the worktree is at {positional[1]}, not the trunk's tip {tip}"
    return Path(positional[0])


def assert_no_worktree_left(*, world: World, worktree: Path, branches: Sequence[str]) -> None:
    """AC-3.1, AC-3.3: the clone's worktree list back to the clone alone, the directory gone, no local branch made."""
    assert world.worktrees() == [world.project.resolve()], world.worktrees()
    assert not worktree.exists(), f"{worktree} is left behind"
    assert world.local_branches() == list(branches), world.local_branches()


def assert_hooked_git(*, script: ModuleType, processes: ProcessRecord, worktree: Path, branch: str) -> None:
    """Design D9 step 5: one commit and one push, in the worktree, never `--no-verify`, each bounded by
    `HOOKED_GIT_TIMEOUT_SECONDS`; the push leased on the branch's absence, never forced."""
    bound = getattr(script, NAME_HOOKED_TIMEOUT)
    gits = [run for run in processes.runs if is_git(argv=run.argv)]
    commits = [run for run in gits if GIT_COMMIT in run.argv]
    pushes = [run for run in gits if GIT_PUSH in run.argv]
    assert len(commits) == 1, [run.argv for run in gits]
    assert len(pushes) == 1, [run.argv for run in gits]
    for run in (*commits, *pushes):
        assert NO_VERIFY not in run.argv, f"the project's hooks are skipped: {run.argv}"
        assert run.kwargs.get(KWARG_TIMEOUT) == bound, f"{run.argv}: timeout {run.kwargs.get(KWARG_TIMEOUT)!r}"
        assert Path(str(run.kwargs.get(KWARG_CWD))).resolve() == worktree.resolve(), run.kwargs.get(KWARG_CWD)
    push = pushes[0].argv
    assert f"{LEASE_PREFIX}{HEADS_PREFIX}{branch}:" in push, push
    assert push[-1].endswith(f":{HEADS_PREFIX}{branch}"), push
    assert_leased(pushes=[push])


def assert_settings_pr(*, forge: FakeForge, branch: str, mode: str) -> None:
    """AC-3.1: the one write: the settings PR of the branch against `delivery.trunk`, its title and body."""
    expected = {
        ARG_HEAD: branch,
        ARG_BASE: TRUNK_BRANCH,
        ARG_TITLE: SETTINGS_SUBJECT.format(mode=mode),
        ARG_BODY: SETTINGS_PR_BODY.format(mode=mode),
    }
    assert write_pairs(forge=forge) == [(OP_CREATE_PR, expected)], forge.operations()


def expected_settings(*, script: ModuleType, world: World, base: str, mode: str) -> bytes:
    """`config/framework.json` at `base` with `update.mode` set by `framework_settings.set_value` itself, in a scratch
    directory (it runs no git)."""
    settings_module = script.framework_settings
    require(module=settings_module, names=(NAME_SET_VALUE,))
    scratch = world.base / EXPECTED_SETTINGS_DIR_NAME
    write_bytes(path=scratch / PROJECT_FILE, data=world.remote_blob(commit=base, path=PROJECT_FILE))
    settings_module.set_value(root=scratch, key=KEY_UPDATE_MODE, text=mode)
    return (scratch / PROJECT_FILE).read_bytes()


def assert_settings_commit(*, script: ModuleType, world: World, branch: str, mode: str, base: str) -> None:
    """AC-3.1: the branch on the remote holds one commit on the trunk's tip, `Set update.mode to <m>`, changing
    `config/framework.json` alone into the bytes `set_value` writes."""
    tip = world.remote_tip(branch=branch)
    assert tip is not None, f"the remote has no branch {branch}"
    assert world.remote_git(args=["rev-parse", f"{tip}^"]) == base, "the settings commit is not on the trunk's tip"
    changed = world.remote_git(args=["diff-tree", "--no-commit-id", "--name-only", "-r", tip]).splitlines()
    assert changed == [PROJECT_FILE.as_posix()], changed
    assert world.remote_git(args=["log", "-1", "--format=%s", tip]) == SETTINGS_SUBJECT.format(mode=mode)
    expected = expected_settings(script=script, world=world, base=base, mode=mode)
    assert world.remote_blob(commit=tip, path=PROJECT_FILE) == expected


def assert_mode_already(
    *, outcome: Outcome, world: World, forge: FakeForge, processes: ProcessRecord, mode: str
) -> None:
    """AC-3.2: the already line; no worktree, no commit, no push, no PR."""
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_MODE_ALREADY.format(mode=mode))
    assert forge.writes() == [], forge.operations()
    assert worktree_adds(processes=processes) == [], "the mode already set added a worktree"
    assert processes.pushes() == [], processes.pushes()
    assert world.remote_tip(branch=settings_branch(mode=mode)) is None
    assert world.worktrees() == [world.project.resolve()], world.worktrees()


class PullRequestWatch:
    """Design D9 steps 5 and 6: at the PR create, the head branch's tip on the remote (the push precedes the PR)."""

    def __init__(self, *, world: World) -> None:
        self.world = world
        self.tips: List[Optional[str]] = []

    def __call__(self, *, head: str) -> None:
        self.tips.append(self.world.remote_tip(branch=head))


@dataclass(frozen=True)
class ModeCase:
    """AC-3.1, AC-3.2: the mode asked for, whether a settings PR opens, and the trunk's mode after the clone when the
    trunk moved on (the world's trunk is `auto`, its working tree `off`)."""

    mode: str
    opens: bool
    advance: Optional[str] = None


MODE_STEP_CASES = (
    pytest.param(ModeCase(mode=MODE_ASK, opens=True), id="ask-opens-a-pr"),
    pytest.param(ModeCase(mode=MODE_OFF, opens=True), id="off-opens-a-pr-though-the-working-tree-is-off"),
    pytest.param(ModeCase(mode=MODE_AUTO, opens=False), id="auto-is-already-set"),
    pytest.param(ModeCase(mode=MODE_ASK, opens=False, advance=MODE_ASK), id="ask-already-after-the-trunk-moved"),
    pytest.param(ModeCase(mode=MODE_AUTO, opens=True, advance=MODE_ASK), id="auto-opens-after-the-trunk-moved"),
)


@pytest.mark.parametrize(argnames="case", argvalues=MODE_STEP_CASES)
def test_mode_opens_settings_pr_from_detached_worktree(
    case: ModeCase,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-3.1, AC-3.2 (design D9): with `update.mode` at the trunk, after the step's own fetch, other than
    `<m>`, `mode <m>` checks the trunk's tip out in a detached worktree outside the clone, commits the file
    `set_value` writes there, pushes it to `settings-update-mode-<m>-<stamp>` on the branch's absence with the hooks
    run, opens its PR against the trunk once pushed, removes the worktree and leaves the trunk and the local branches
    as they were; with `<m>` already set it does nothing; a mode outside the three is a usage error."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    prepare_mode(script=script, world=world, monkeypatch=monkeypatch, advance=case.advance)
    forge = harness.forge
    watch = PullRequestWatch(world=world)
    forge.on_create_pr = watch
    branches = world.local_branches()
    branch = settings_branch(mode=case.mode)
    with recording_processes() as processes:
        outcome = harness.run(argv=mode_argv(mode=case.mode))
    if not case.opens:
        assert_mode_already(outcome=outcome, world=world, forge=forge, processes=processes, mode=case.mode)
        assert_silent(outcome=harness.run(argv=mode_argv(mode=UNKNOWN_MODE)), code=EXIT_USAGE)
        return
    line = LINE_MODE_PR.format(number=SETTINGS_PR_NUMBER, mode=case.mode, branch=branch)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=line)
    worktree = the_worktree(processes=processes, tip=world.trunk_tip)
    assert world.project.resolve() not in worktree.resolve().parents, f"the worktree {worktree} is inside the clone"
    assert_hooked_git(script=script, processes=processes, worktree=worktree, branch=branch)
    assert_settings_pr(forge=forge, branch=branch, mode=case.mode)
    assert watch.tips == [world.remote_tip(branch=branch)], f"the PR was opened before the push: {watch.tips}"
    assert_settings_commit(script=script, world=world, branch=branch, mode=case.mode, base=world.trunk_tip)
    assert world.remote_tip(branch=TRUNK_BRANCH) == world.trunk_tip, "the trunk moved"
    assert_no_worktree_left(world=world, worktree=worktree, branches=branches)


class SetValueRefusal:
    """Design D9 step 4 failing: `framework_settings.set_value` raises the module's `SettingsError`; each root it was
    given is recorded."""

    def __init__(self, *, error_type: Callable[..., BaseException]) -> None:
        self.error_type = error_type
        self.roots: List[Path] = []

    def __call__(self, *, root: Path, key: str, text: str) -> Path:
        self.roots.append(Path(root))
        raise self.error_type(message=SET_VALUE_FAILURE)


def install_set_value_refusal(*, script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> SetValueRefusal:
    settings_module = script.framework_settings
    require(module=settings_module, names=(NAME_SET_VALUE, NAME_SETTINGS_ERROR))
    refusal = SetValueRefusal(error_type=settings_module.SettingsError)
    monkeypatch.setattr(target=settings_module, name=NAME_SET_VALUE, value=refusal)
    return refusal


class DirectoryRefusal:
    """Design D9 step 3 failing: `tempfile.TemporaryDirectory` raises `OSError` with `DIRECTORY_FAILURE`; each call is
    recorded."""

    def __init__(self) -> None:
        self.calls: List[Dict[str, Any]] = []

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append(dict(kwargs))
        raise OSError(DIRECTORY_FAILURE)


def install_directory_refusal(*, script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> DirectoryRefusal:
    """The refusal in place of `TemporaryDirectory` of the script's `tempfile`, until the test ends."""
    require(module=script, names=(NAME_TEMPFILE,))
    refusal = DirectoryRefusal()
    monkeypatch.setattr(target=script.tempfile, name=NAME_TEMPORARY_DIRECTORY, value=refusal)
    return refusal


def is_worktree_command(*, argv: Sequence[str], command: str) -> bool:
    """Whether `argv` is `git ... worktree <command> ...`."""
    if not is_git(argv=argv) or GIT_WORKTREE not in argv:
        return False
    index = list(argv).index(GIT_WORKTREE)
    return list(argv[index + 1 : index + 2]) == [command]


def answer_worktree_remove_refused(*, argv: List[str]) -> Optional[Answer]:
    """Design D9 step 7 failing: `git worktree remove` exits 1 with `REMOVE_FAILURE` on standard error; every other
    call runs."""
    if is_worktree_command(argv=argv, command=GIT_REMOVE):
        return Answer(returncode=FAILURE_EXIT, stderr=REMOVE_FAILURE.encode(encoding=TEXT_ENCODING))
    return None


@dataclass(frozen=True)
class ModeFailure:
    """AC-3.3: what one failure row of `mode` put in place: the `set_value` refusal, the temporary directory's refusal
    and the recorder's answer."""

    refusal: Optional[SetValueRefusal] = None
    directories: Optional[DirectoryRefusal] = None
    answer: Callable[..., Optional[Answer]] = answer_nothing


def arrange_mode_failure(
    *, failure: str, script: ModuleType, world: World, forge: FakeForge, monkeypatch: pytest.MonkeyPatch, branch: str
) -> ModeFailure:
    """The failure of one row: a branch of the settings branch's name pushed first; the fake's PR create failing; the
    temporary directory refused; `set_value` refusing, and with it `git worktree remove` failing."""
    if failure == MODE_FAILURE_PREPUSHED:
        world.push_branch(commit=world.trunk_base, branch=branch)
        return ModeFailure()
    if failure == MODE_FAILURE_PR_CREATE:
        forge.failing.add(OP_CREATE_PR)
        return ModeFailure()
    if failure == MODE_FAILURE_DIRECTORY:
        return ModeFailure(directories=install_directory_refusal(script=script, monkeypatch=monkeypatch))
    refusal = install_set_value_refusal(script=script, monkeypatch=monkeypatch)
    answer = answer_worktree_remove_refused if failure == MODE_FAILURE_REMOVE else answer_nothing
    return ModeFailure(refusal=refusal, answer=answer)


def assert_no_settings_directory(
    *,
    world: World,
    forge: FakeForge,
    processes: ProcessRecord,
    refusal: DirectoryRefusal,
    outcome: Outcome,
    branch: str,
    branches: Sequence[str],
) -> None:
    """AC-3.3, design D9 step 3: the temporary directory refused once, its error on standard error; no worktree, no
    commit, no push, no PR and no local branch."""
    assert len(refusal.calls) == 1, refusal.calls
    assert DIRECTORY_FAILURE in outcome.err, outcome.err
    assert worktree_adds(processes=processes) == [], worktree_adds(processes=processes)
    commits = [run.argv for run in processes.runs if is_git(argv=run.argv) and GIT_COMMIT in run.argv]
    assert commits == [], commits
    assert processes.pushes() == [], processes.pushes()
    assert forge.writes() == [], forge.operations()
    assert world.worktrees() == [world.project.resolve()], world.worktrees()
    assert world.local_branches() == list(branches), world.local_branches()
    assert world.remote_tip(branch=branch) is None


def assert_branch_left_named(
    *, script: ModuleType, world: World, forge: FakeForge, processes: ProcessRecord, outcome: Outcome, branch: str
) -> None:
    """AC-3.3, design § Operability: the push accepted, then the PR create failed: the settings commit stays on the
    remote branch, no PR is open, and standard error carries the create's error and names the branch left there."""
    assert len(processes.pushes()) == 1, processes.pushes()
    assert_settings_commit(script=script, world=world, branch=branch, mode=MODE_ASK, base=world.trunk_tip)
    heads = [call.arguments[ARG_HEAD] for call in forge.calls_of(operation=OP_CREATE_PR)]
    assert heads == [branch], forge.operations()
    assert forge.open_prs == {}, forge.open_prs
    assert f"{SIMULATED_FAILURE} {OP_CREATE_PR}" in outcome.err, outcome.err
    assert BRANCH_LEFT_LINE.format(branch=branch, remote=REMOTE_ORIGIN) in outcome.err, outcome.err


def assert_cleanup_failure_logged(
    *, caplog: pytest.LogCaptureFixture, world: World, processes: ProcessRecord, worktree: Path
) -> None:
    """AC-3.3, design D9 step 7: the one `git worktree remove` of the worktree, from the clone, failed; that failure is
    logged as a warning, and the error `main` logs is still the step's own (`set_value`'s), not the clean-up's."""
    removes = [run for run in processes.runs if is_worktree_command(argv=run.argv, command=GIT_REMOVE)]
    assert [Path(run.argv[-1]) for run in removes] == [worktree], [run.argv for run in removes]
    assert Path(str(removes[0].kwargs.get(KWARG_CWD))).resolve() == world.project.resolve(), removes[0].kwargs
    warnings = [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING]
    errors = [record.getMessage() for record in caplog.records if record.levelno >= logging.ERROR]
    assert any(REMOVE_FAILURE in message for message in warnings), warnings
    assert any(SET_VALUE_FAILURE in message for message in errors), errors
    assert not any(REMOVE_FAILURE in message for message in errors), errors


MODE_FAILURE_CASES = (
    pytest.param(MODE_FAILURE_PREPUSHED, id="a-branch-of-that-name-pushed-first"),
    pytest.param(MODE_FAILURE_SET_VALUE, id="set-value-refuses"),
    pytest.param(MODE_FAILURE_PR_CREATE, id="the-pr-create-fails-after-the-push"),
    pytest.param(MODE_FAILURE_DIRECTORY, id="the-temporary-directory-cannot-be-made"),
    pytest.param(MODE_FAILURE_REMOVE, id="worktree-remove-fails-after-set-value-refuses"),
)


@pytest.mark.parametrize(argnames="failure", argvalues=MODE_FAILURE_CASES)
def test_mode_failure_leaves_no_worktree(
    failure: str,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-3.3 (design D9, § Operability): a branch of the settings branch's name pushed first (the stamp
    fixed) refuses the leased push, a failing `set_value` stops before it, a failing PR create follows an accepted
    push, and a refused temporary directory stops before any worktree; each time `mode` exits 1, opens no PR, removes
    its worktree and leaves the trunk, that branch's commit and the local branches as they were. A failed PR create
    names the branch it left on the remote; a failing `git worktree remove` after the `set_value` refusal is logged and
    leaves the step's own error, the directory still deleted and the worktree pruned."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    prepare_mode(script=script, world=world, monkeypatch=monkeypatch, advance=None)
    branch = settings_branch(mode=MODE_ASK)
    arranged = arrange_mode_failure(
        failure=failure, script=script, world=world, forge=harness.forge, monkeypatch=monkeypatch, branch=branch
    )
    branches = world.local_branches()
    with recording_processes(answer=arranged.answer) as processes:
        outcome = harness.run(argv=mode_argv(mode=MODE_ASK))
    assert_silent(outcome=outcome, code=EXIT_ERROR)
    assert world.remote_tip(branch=TRUNK_BRANCH) == world.trunk_tip, "the trunk moved"
    if arranged.directories is not None:
        assert_no_settings_directory(
            world=world,
            forge=harness.forge,
            processes=processes,
            refusal=arranged.directories,
            outcome=outcome,
            branch=branch,
            branches=branches,
        )
        return
    worktree = the_worktree(processes=processes, tip=world.trunk_tip)
    assert_no_worktree_left(world=world, worktree=worktree, branches=branches)
    if failure == MODE_FAILURE_PR_CREATE:
        assert_branch_left_named(
            script=script, world=world, forge=harness.forge, processes=processes, outcome=outcome, branch=branch
        )
        return
    assert OP_CREATE_PR not in harness.forge.operations(), harness.forge.operations()
    if arranged.refusal is None:
        assert world.remote_tip(branch=branch) == world.trunk_base, "the branch pushed first moved"
        return
    assert [root.resolve() for root in arranged.refusal.roots] == [worktree.resolve()], arranged.refusal.roots
    assert SET_VALUE_FAILURE in outcome.err, outcome.err
    assert processes.pushes() == [], processes.pushes()
    assert world.remote_tip(branch=branch) is None
    if failure == MODE_FAILURE_REMOVE:
        assert_cleanup_failure_logged(caplog=caplog, world=world, processes=processes, worktree=worktree)


# --- Issue #95: hold and release (design D7) --------------------------------------------------------------------------


@dataclass(frozen=True)
class HoldCase:
    """AC-3.4: the forge before `hold`, the hold its line names, the one write after the label creates (None: no
    write at all), and the world."""

    arrange: Callable[..., None]
    number: int
    write: Optional[Tuple[str, Mapping[str, object]]] = None
    spec: WorldSpec = DEFAULT_SPEC


HOLD_CASES = (
    pytest.param(HoldCase(arrange=arrange_hold, number=HOLD_NUMBER), id="a-hold-is-on"),
    pytest.param(HoldCase(arrange=arrange_two_holds, number=HOLD_NUMBER), id="two-holds-are-on-the-lowest-named"),
    pytest.param(
        HoldCase(
            arrange=arrange_update_issues_to_hold,
            number=TAKE_NUMBER,
            write=(OP_ADD_LABEL, MappingProxyType({ARG_NUMBER: TAKE_NUMBER, ARG_LABEL: LABEL_HOLD})),
        ),
        id="the-lowest-open-update-issue-labelled",
    ),
    pytest.param(
        HoldCase(
            arrange=arrange_none_open,
            number=FIRST_CREATED_NUMBER,
            write=(
                OP_CREATE_ISSUE,
                MappingProxyType({ARG_TITLE: HOLD_ISSUE_TITLE, ARG_BODY: HOLD_BODY, ARG_LABELS: (LABEL_HOLD,)}),
            ),
            spec=OFF_SPEC,
        ),
        id="no-open-update-issue-the-hold-issue-created-in-mode-off",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=HOLD_CASES)
def test_hold_labels_update_issue_or_creates_hold_issue(
    case: HoldCase,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-3.4, AC-3.6 (design D7): with a hold on, `hold` names the lowest and writes nothing; else it
    creates the four labels, then labels the lowest open update issue `framework-update-hold`, or, with none open,
    creates `Framework updates held` labelled the hold label alone with the hold body (the text
    `test_hold_issue_body_is_allowed` proves the filing gate allows); in every mode, and no record."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=case.spec,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    case.arrange(world=world, forge=forge)
    before = world.result_bytes()
    outcome = harness.run(argv=HOLD_ARGV)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_HOLD_CHECK_HELD.format(number=case.number))
    assert world.result_bytes() == before, "hold wrote a record"
    if case.write is None:
        assert forge.writes() == [], forge.operations()
        return
    pairs = write_pairs(forge=forge)
    creates = [pair for pair in pairs if pair[0] == OP_CREATE_LABEL]
    assert {pair[1][ARG_NAME] for pair in creates} == ALL_LABELS, forge.operations()
    assert pairs[len(creates) :] == [(case.write[0], dict(case.write[1]))], forge.operations()


def release_writes(*, forge: FakeForge) -> List[Tuple[str, int, str]]:
    """The writes of `release`, by operation, issue and label, in a fixed order."""
    return sorted(
        (call.operation, int(call.arguments[ARG_NUMBER]), str(call.arguments.get(ARG_LABEL, NO_OUTPUT)))
        for call in forge.writes()
    )


def expected_release_writes(*, held: Sequence[LabelledIssue]) -> List[Tuple[str, int, str]]:
    """AC-3.5: each open hold issue closed, each other open issue carrying the hold label unlabelled."""
    return sorted(
        (OP_CLOSE, issue.number, NO_OUTPUT)
        if issue.title == HOLD_ISSUE_TITLE
        else (OP_REMOVE_LABEL, issue.number, LABEL_HOLD)
        for issue in held
    )


def test_release_closes_hold_issues_and_unlabels_others(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-3.5, AC-3.6 (property): over any set of issues, `release` closes exactly the open ones titled
    `Framework updates held` and carrying the hold label, removes only the hold label from every other open issue
    carrying it, touches no closed issue and writes no record; with none carrying it, `no hold`."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    before = world.result_bytes()

    @hypothesis.settings(max_examples=GIT_PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(issues=hold_label_sets())
    def the_release_property(issues: Tuple[LabelledIssue, ...]) -> None:
        forge = harness.new_forge()
        seed_labelled(forge=forge, issues=issues)
        held = [issue for issue in issues if issue.state == ISSUE_OPEN and LABEL_HOLD in issue.labels]
        outcome = harness.run(argv=RELEASE_ARGV)
        assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_RELEASED if held else LINE_NO_HOLD)
        assert release_writes(forge=forge) == expected_release_writes(held=held), forge.operations()
        kept = [issue for issue in held if issue.title != HOLD_ISSUE_TITLE]
        for issue in kept:
            assert forge.issues[issue.number].labels == [label for label in issue.labels if label != LABEL_HOLD]
        assert world.result_bytes() == before

    the_release_property()


# --- Issue #95: status (design D8) ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class StatusCase:
    """AC-3.7: one situation of `status`: the trunk's mode the line names, the forge, the record in the result file
    (None: no file), the holds and the update issue the line names, the world, and the trunk's mode after the clone
    when the trunk moved on."""

    mode: str
    arrange: Callable[..., None] = arrange_nothing
    record: Optional[Mapping[str, object]] = None
    holds: Tuple[int, ...] = ()
    issue: Optional[str] = None
    spec: WorldSpec = DEFAULT_SPEC
    advance: Optional[str] = None


READY_UNCLAIMED = status_issue(number=TAKE_NUMBER, tag=TARGET_TAG, labels=STATUS_READY, claimed=False)
STATUS_CASES = (
    pytest.param(StatusCase(mode=MODE_AUTO), id="nothing-at-all"),
    pytest.param(
        StatusCase(
            mode=MODE_ASK,
            spec=ASK_SPEC,
            arrange=arrange_take_waiting,
            record=in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=True),
            issue=status_issue(number=TAKE_NUMBER, tag=TARGET_TAG, labels=STATUS_WAITING, claimed=False),
        ),
        id="waiting-for-approval-unclaimed",
    ),
    pytest.param(
        StatusCase(
            mode=MODE_AUTO,
            arrange=arrange_take_needs_operator,
            record=in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=False),
            issue=status_issue(number=TAKE_NUMBER, tag=TARGET_TAG, labels=STATUS_NEEDS_OPERATOR, claimed=False),
        ),
        id="needs-the-operator",
    ),
    pytest.param(
        StatusCase(
            mode=MODE_AUTO,
            arrange=arrange_take_both_labels,
            issue=status_issue(number=TAKE_NUMBER, tag=TARGET_TAG, labels=STATUS_BOTH_OPERATOR_LABELS, claimed=False),
        ),
        id="waiting-for-approval-and-needs-the-operator",
    ),
    pytest.param(
        StatusCase(
            mode=MODE_AUTO,
            arrange=arrange_status_ready_claimed,
            record=available_record(),
            issue=status_issue(number=TAKE_NUMBER, tag=TARGET_TAG, labels=STATUS_READY, claimed=True),
        ),
        id="ready-and-claimed",
    ),
    pytest.param(
        StatusCase(
            mode=MODE_AUTO,
            arrange=arrange_two_holds,
            record=held_record(tag=TARGET_TAG, reason=REASON_SKIPPED),
            holds=(HOLD_NUMBER, SECOND_HOLD_NUMBER),
        ),
        id="two-holds-and-a-skipped-record",
    ),
    pytest.param(
        StatusCase(mode=MODE_OFF, spec=OFF_SPEC, arrange=arrange_take, record=current_record(), issue=READY_UNCLAIMED),
        id="mode-off-at-the-trunk",
    ),
    pytest.param(StatusCase(mode=MODE_ASK, advance=MODE_ASK, record=cooldown_record()), id="the-trunk-moved-to-ask"),
    pytest.param(
        StatusCase(
            mode=MODE_AUTO,
            arrange=arrange_held_update_issue,
            record=in_progress_record(tag=TARGET_TAG, number=TAKE_NUMBER, waiting=False),
            holds=(TAKE_NUMBER,),
            issue=READY_UNCLAIMED,
        ),
        id="the-update-issue-carries-the-hold",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=STATUS_CASES)
def test_status_line(
    case: StatusCase,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-3.7 (design D8): `status` prints one line naming `update.mode` at the trunk after its own fetch,
    every open issue carrying the hold label, the lowest open update issue with its tag, its label and whether a
    live claim holds it, and this clone's record; it writes nothing on the forge or in the result file."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=case.spec,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    world.write_record(record=case.record)
    if case.advance is not None:
        world.advance_trunk(mode=case.advance)
    case.arrange(world=world, forge=harness.forge)
    before = world.result_bytes()
    with recording_processes() as processes:
        outcome = harness.run(argv=STATUS_ARGV)
    line = status_line(mode=case.mode, holds=case.holds, issue=case.issue, record=case.record)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=line)
    assert harness.forge.writes() == [], harness.forge.operations()
    assert world.result_bytes() == before
    assert processes.pushes() == []


# --- Issue #95: fail, take's new refusal, labels (design D6) ----------------------------------------------------------


def assert_fail_comment(*, body: str) -> None:
    """AC-5.3: the opening sentence, the reason alone in a fence longer than its longest backtick run, then the two
    answers; no line opens with `/`."""
    assert body.startswith(FAIL_OPENING.format(tag=TARGET_TAG)), body
    assert fenced_position(body=body, message=FAIL_REASON) > 0, f"the reason is not fenced alone: {body}"
    closing = FAIL_CLOSING.format(number=TAKE_NUMBER, branch=TARGET_BRANCH)
    assert body.rstrip(LINE_FEED).endswith(closing), body
    assert not any(line.startswith(QUICK_ACTION_PREFIX) for line in body.splitlines()), body


@pytest.mark.parametrize(argnames="host", argvalues=(pytest.param(None, id="no-host"), pytest.param(HOST, id="a-host")))
def test_fail_marks_comments_then_releases(
    host: Optional[str],
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-5.3 (design D6): `fail N --run-id R [--host H] --reason TEXT` creates the four labels, then adds
    `framework-update-needs-operator` to N, then comments the reason fenced, then releases the claim with R and H;
    N stays open, the branch stays, no record is written; `--reason` is required."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    forge = harness.forge
    arrange_take(world=world, forge=forge)
    forge.claims[TAKE_NUMBER] = RUN_ID
    world.push_branch(commit=world.trunk_tip)
    before = world.result_bytes()
    with recording_processes() as processes:
        outcome = harness.run(argv=fail_argv(host=host))
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=LINE_NEEDS_OPERATOR.format(number=TAKE_NUMBER))
    writes = forge.writes()
    expected_operations = [*([OP_CREATE_LABEL] * len(ALL_LABELS)), OP_ADD_LABEL, OP_COMMENT, OP_RELEASE]
    assert [call.operation for call in writes] == expected_operations, forge.operations()
    assert {call.arguments[ARG_NAME] for call in writes[: len(ALL_LABELS)]} == ALL_LABELS
    labelled, commented, released = writes[len(ALL_LABELS) :]
    assert dict(labelled.arguments) == {ARG_NUMBER: TAKE_NUMBER, ARG_LABEL: LABEL_NEEDS_OPERATOR}
    assert commented.arguments[ARG_NUMBER] == TAKE_NUMBER
    assert_fail_comment(body=str(commented.arguments[ARG_BODY]))
    assert dict(released.arguments) == {ARG_NUMBER: TAKE_NUMBER, ARG_RUN_ID: RUN_ID, ARG_HOST: host}
    assert forge.issues[TAKE_NUMBER].state == ISSUE_OPEN
    assert processes.pushes() == []
    assert world.remote_tip() == world.trunk_tip, "fail touched the branch"
    assert world.result_bytes() == before, "fail wrote a record"
    without_reason = (CMD_FAIL, str(TAKE_NUMBER), OPTION_RUN_ID, RUN_ID)
    assert_silent(outcome=harness.run(argv=without_reason), code=EXIT_USAGE)


TAKE_OPERATOR_CASES = (
    pytest.param(
        arrange_take_needs_operator, LINE_WAITING_OPERATOR.format(number=TAKE_NUMBER), id="needs-the-operator"
    ),
    pytest.param(arrange_take_both_labels, LINE_WAITING.format(number=TAKE_NUMBER), id="both-labels-the-waiting-line"),
    pytest.param(arrange_take_waiting, LINE_WAITING.format(number=TAKE_NUMBER), id="waiting-alone-as-before"),
)


@pytest.mark.parametrize(argnames=("arrange", "line"), argvalues=TAKE_OPERATOR_CASES)
def test_take_refuses_needs_operator(
    arrange: Callable[..., None],
    line: str,
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-5.4 (design D6): an update issue carrying `framework-update-needs-operator` is not taken: 17 with
    its line after the issue read alone, nothing claimed, pushed or recorded; the waiting label keeps its line, also
    beside the needs-operator label (UB-3)."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    arrange(world=world, forge=harness.forge)
    before = world.result_bytes()
    with recording_processes() as processes:
        outcome = harness.run(argv=TAKE_ARGV)
    assert_outcome(outcome=outcome, code=EXIT_WAITING, line=line)
    assert harness.forge.operations() == [OP_READ_ISSUE], harness.forge.operations()
    assert processes.pushes() == []
    assert world.remote_tip() is None
    assert world.result_bytes() == before


def test_labels_creates_four(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 AC-5.5 (design D6): `labels` sends one create per label of the four, the needs-operator label's
    with six hexadecimal digits and its description, and exits 0 whether the forge lacks them or holds them all."""
    _, _, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    for existing in (frozenset(), ALL_LABELS):
        forge = harness.new_forge()
        forge.labels.update(existing)
        assert_outcome(outcome=harness.run(argv=LABELS_ARGV), code=EXIT_DONE, line=LINE_LABELS)
        creates = forge.calls_of(operation=OP_CREATE_LABEL)
        assert sorted(call.arguments[ARG_NAME] for call in creates) == sorted(ALL_LABELS), forge.operations()
        assert forge.writes() == creates, forge.operations()
        needs = [call for call in creates if call.arguments[ARG_NAME] == LABEL_NEEDS_OPERATOR]
        assert needs[0].arguments[ARG_DESCRIPTION] == NEEDS_OPERATOR_DESCRIPTION, needs
        assert COLOUR_RE.fullmatch(string=str(needs[0].arguments[ARG_COLOR])) is not None, needs


# --- Issue #95: the lock (AC-2.6) and no comment read (UB-7) ----------------------------------------------------------

#: AC-8.2, issue #95 AC-2.6: the steps that take the lock, each with an arrangement it would act on.
BUSY_STEPS: Tuple[Tuple[Tuple[str, ...], Callable[..., None]], ...] = (
    (FILE_ARGV, arrange_take),
    (TAKE_ARGV, arrange_take),
    (approve_argv(number=TAKE_NUMBER), arrange_take_waiting),
    (skip_argv(number=TAKE_NUMBER), arrange_take),
)
#: Issue #95 AC-2.6 (design D10): the verbs that take no lock, each with its arrangement and its line.
LOCK_FREE_STEPS: Tuple[Tuple[Tuple[str, ...], Callable[..., None], str], ...] = (
    (fail_argv(), arrange_take, LINE_NEEDS_OPERATOR.format(number=TAKE_NUMBER)),
    (HOLD_ARGV, arrange_take, LINE_HOLD_CHECK_HELD.format(number=TAKE_NUMBER)),
    (RELEASE_ARGV, arrange_nothing, LINE_NO_HOLD),
    (STATUS_ARGV, arrange_take, status_line(mode=MODE_AUTO, issue=READY_UNCLAIMED, record=available_record())),
    (mode_argv(mode=MODE_AUTO), arrange_nothing, LINE_MODE_ALREADY.format(mode=MODE_AUTO)),
)
#: UB-7: every verb once, each with an arrangement under which it exits 0, in an order one world allows.
INTERFACE_STEPS: Tuple[Tuple[Tuple[str, ...], Callable[..., None]], ...] = (
    (FILE_ARGV, arrange_nothing),
    (TAKE_ARGV, arrange_take),
    (HOLD_CHECK_ARGV, arrange_nothing),
    (LABELS_ARGV, arrange_nothing),
    (STATUS_ARGV, arrange_take),
    (approve_argv(number=TAKE_NUMBER), arrange_take_waiting),
    (HOLD_ARGV, arrange_take),
    (RELEASE_ARGV, arrange_hold),
    (mode_argv(mode=MODE_AUTO), arrange_nothing),
    (fail_argv(), arrange_take),
    (skip_argv(number=TAKE_NUMBER), arrange_take),
)


def public_operations(*, cls: type) -> FrozenSet[str]:
    """The public functions of a forge class: its operations."""
    return frozenset(
        name for name, member in inspect.getmembers(cls) if not name.startswith("_") and inspect.isfunction(member)
    )


def run_interface_only(*, harness: Harness, argv: Sequence[str]) -> Outcome:
    """`argv` run on `FakeForge`, which holds the forge interface alone: an operation outside it is a failure."""
    try:
        return harness.run(argv=argv)
    except AttributeError as missing:
        raise AssertionError(f"{argv[0]} calls an operation outside the forge interface: {missing} (UB-7)") from None


def test_no_verb_reads_comments(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #95 UB-7 (design D2): the forge interface is #93's twelve operations and D2's four, none of which reads a
    comment, and neither forge class adds one; every verb runs to exit 0 on `FakeForge` calling only those."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    require(module=script, names=CLASS_NAMES)
    assert public_operations(cls=script.UpdateForge) == FORGE_OPERATIONS
    for name in (NAME_GITHUB_FORGE, NAME_GITLAB_FORGE):
        extra = public_operations(cls=getattr(script, name)) - FORGE_OPERATIONS
        assert not extra, f"{name} adds the operations {sorted(extra)} (UB-7)"
    assert {argv[0] for argv, _ in INTERFACE_STEPS} == set(ALL_VERBS)
    for argv, arrange in INTERFACE_STEPS:
        forge = harness.new_forge()
        arrange(world=world, forge=forge)
        outcome = run_interface_only(harness=harness, argv=argv)
        assert outcome.code == EXIT_DONE, f"{argv[0]} exited {outcome.code!r}: {outcome.out}{outcome.err}"
        assert set(forge.operations()) <= FORGE_OPERATIONS, forge.operations()


# --- Issue #173: the previous release tag, the contract line and the body's paragraph (design D2, D3, D10) ----------


@st.composite
def property_release_tags(draw: st.DrawFn) -> str:
    """Issue #173 AC-3.2: a release tag of the property's days, without a counter or with one (`.0` included, which
    `release_tag_key` orders as no counter)."""
    tag = PROPERTY_TAG_FORMAT.format(day=draw(strategy=st.integers(min_value=1, max_value=PROPERTY_LAST_DAY)))
    counter = draw(strategy=st.none() | st.integers(min_value=0, max_value=PROPERTY_LAST_COUNTER))
    return tag if counter is None else PROPERTY_COUNTER_FORMAT.format(tag=tag, counter=counter)


@dataclass(frozen=True)
class PreviousTagCase:
    """A listing's names, in listing order, and the release tag whose previous release tag is asked for."""

    names: Tuple[str, ...]
    tag: str


@st.composite
def previous_tag_cases(draw: st.DrawFn) -> PreviousTagCase:
    """Issue #173 AC-3.2: any names (release tags of the property's days, names no release tag, any text) and a
    release tag, itself listed or not."""
    tag = draw(strategy=property_release_tags())
    name = (
        property_release_tags() | st.sampled_from(elements=NOT_RELEASE_NAMES) | st.text(max_size=PROPERTY_TEXT_MAX_SIZE)
    )
    names = draw(strategy=st.lists(elements=name, max_size=PROPERTY_NAMES_MAX_SIZE))
    if draw(strategy=st.booleans()):
        names.insert(draw(strategy=st.integers(min_value=0, max_value=len(names))), tag)
    return PreviousTagCase(names=tuple(names), tag=tag)


@hypothesis.settings(deadline=None)
@hypothesis.given(case=previous_tag_cases())
def test_previous_release_tag_is_the_greatest_listed_release_tag_below(case: PreviousTagCase) -> None:
    """Issue #173 AC-3.2 (property; design D2): for any listing and a release tag, `previous_release_tag` answers a
    listed release tag below the tag by `release_tag_key`, with no listed release tag between the two, and None when
    no listed release tag is below it: a name no release tag never counts, and the tag is never its own previous."""
    with pytest.MonkeyPatch.context() as patch:
        script = load_script(monkeypatch=patch, names=(NAME_PREVIOUS_RELEASE_TAG, NAME_CHECK_MODULE))
        key = script.framework_update_check.release_tag_key
        answer = script.previous_release_tag(names=list(case.names), tag=case.tag)
        ceiling = key(tag=case.tag)
        below = [name for name in case.names if key(tag=name) is not None and key(tag=name) < ceiling]
        if not below:
            assert answer is None, f"{answer!r} is the previous of {case.tag}, though no listed release tag is below"
            return
        assert answer in below, f"{answer!r} is no listed release tag below {case.tag}: {case.names}"
        between = [name for name in below if key(tag=name) > key(tag=answer)]
        assert not between, f"{between} lie between {answer!r} and {case.tag}: {case.names}"


def tag_ref(*, tag: str) -> str:
    return TAG_REF.format(tag=tag)


#: Issue #173 AC-3.4: the table's source, the previous release tag and the target each on a commit of its own.
CONTRACT_LINE_TAGS: Tuple[Tuple[str, str], ...] = ((MIDDLE_TAG, MESSAGE_MIDDLE), (TARGET_TAG, MESSAGE_TARGET))


@dataclass(frozen=True)
class ContractLineCase:
    """Issue #173 AC-3.4: `src/hooks/CONTRACT_VERSION` at v2026.01.06 and at the target (None: absent), the previous
    release tag `contract_line` is given, the texts `contract_text` reads at the two tags, and the line."""

    previous_contract: Optional[str]
    target_contract: Optional[str]
    previous: Optional[str]
    texts: Tuple[str, str]
    line: str


CONTRACT_LINE_CASES = (
    pytest.param(
        ContractLineCase(
            previous_contract=CONTRACT_ONE,
            target_contract=CONTRACT_TWO,
            previous=MIDDLE_TAG,
            texts=(CONTRACT_ONE_TEXT, CONTRACT_TWO_TEXT),
            line=CONTRACT_CHANGED_SINCE_MIDDLE,
        ),
        id="changed",
    ),
    pytest.param(
        ContractLineCase(
            previous_contract=CONTRACT_TWO,
            target_contract=CONTRACT_TWO,
            previous=MIDDLE_TAG,
            texts=(CONTRACT_TWO_TEXT, CONTRACT_TWO_TEXT),
            line=CONTRACT_UNCHANGED_SINCE_MIDDLE,
        ),
        id="unchanged",
    ),
    pytest.param(
        ContractLineCase(
            previous_contract=CONTRACT_TWO,
            target_contract=CONTRACT_TWO_SPACED,
            previous=MIDDLE_TAG,
            texts=(CONTRACT_TWO_TEXT, CONTRACT_TWO_TEXT),
            line=CONTRACT_UNCHANGED_SINCE_MIDDLE,
        ),
        id="whitespace-only-difference",
    ),
    pytest.param(
        ContractLineCase(
            previous_contract=None,
            target_contract=CONTRACT_TWO,
            previous=MIDDLE_TAG,
            texts=(CONTRACT_ABSENT_TEXT, CONTRACT_TWO_TEXT),
            line=CONTRACT_CHANGED_SINCE_MIDDLE,
        ),
        id="absent-at-the-previous-tag",
    ),
    pytest.param(
        ContractLineCase(
            previous_contract=None,
            target_contract=None,
            previous=MIDDLE_TAG,
            texts=(CONTRACT_ABSENT_TEXT, CONTRACT_ABSENT_TEXT),
            line=CONTRACT_UNCHANGED_SINCE_MIDDLE,
        ),
        id="absent-at-both",
    ),
    pytest.param(
        ContractLineCase(
            previous_contract=CONTRACT_TWO,
            target_contract=CONTRACT_TWO,
            previous=None,
            texts=(CONTRACT_TWO_TEXT, CONTRACT_TWO_TEXT),
            line=CONTRACT_CHANGED_SINCE_NONE,
        ),
        id="no-previous-release-tag",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=CONTRACT_LINE_CASES)
def test_contract_line_compares_contract_version_with_previous_release_tag(
    case: ContractLineCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #173 AC-3.4 (design D2, D3): in a clone (no location), `contract_text` reads `src/hooks/CONTRACT_VERSION`
    at a tag with its outer whitespace removed, "" when the tag's tree lacks it; `contract_line` of the target is
    `changed` when that text differs from its previous release tag's, `unchanged` when it is equal, and `changed since
    no release tag` with no previous release tag, as `CONTRACT_LINE` formats it."""
    script = load_script(
        monkeypatch=monkeypatch,
        names=(NAME_GIT_RUNNER, NAME_CONTRACT_TEXT, NAME_CONTRACT_LINE, NAME_CONTRACT_LINE_FORMAT),
    )
    contracts = {MIDDLE_TAG: case.previous_contract, TARGET_TAG: case.target_contract}
    source = FrameworkSource(base=tmp_path, tags=CONTRACT_LINE_TAGS, contracts=contracts)
    git = script.GitRunner(root=source.work_tree())
    texts = tuple(script.contract_text(git=git, location=(), ref=tag_ref(tag=tag)) for tag in (MIDDLE_TAG, TARGET_TAG))
    assert texts == case.texts, f"contract_text read {texts} at {MIDDLE_TAG} and {TARGET_TAG}"
    line = script.contract_line(git=git, location=(), ref=tag_ref(tag=TARGET_TAG), previous=case.previous)
    assert line == case.line, f"contract_line answered {line!r}"
    assert script.CONTRACT_LINE == CONTRACT_LINE_FORMAT


@dataclass(frozen=True)
class GitCall:
    """Issue #173 UB-3: one git command the script's `GitRunner.run` ran: its arguments and the environment given."""

    arguments: Tuple[str, ...]
    env: Optional[Dict[str, str]]


def record_git_calls(*, script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> List[GitCall]:
    """Issue #173 UB-3: until the test ends, every git command of the script's `GitRunner.run` (which `check` calls)
    is recorded, then run by the real method."""
    require(module=script, names=(NAME_GIT_RUNNER,))
    runner_class = getattr(script, NAME_GIT_RUNNER)
    real_run = getattr(runner_class, ATTRIBUTE_RUN)
    calls: List[GitCall] = []

    def recording_run(runner: Any, *args: Any, **kwargs: Any) -> Any:
        env = kwargs.get(KWARG_ENV)
        arguments = tuple(kwargs.get(KWARG_ARGUMENTS, ()))
        calls.append(GitCall(arguments=arguments, env=None if env is None else dict(env)))
        return real_run(runner, *args, **kwargs)

    monkeypatch.setattr(target=runner_class, name=ATTRIBUTE_RUN, value=recording_run)
    return calls


def holds_before(*, arguments: Sequence[str], options: Sequence[str], command: str) -> bool:
    """Whether `options` stand together among git's own options in `arguments`: those before its subcommand
    `command`."""
    parts = list(arguments)
    if command not in parts:
        return False
    head = parts[: parts.index(command)]
    width = len(options)
    return any(head[start : start + width] == list(options) for start in range(len(head) - width + 1))


def differing_names(*, actual: Optional[Mapping[str, str]], expected: Mapping[str, str]) -> List[str]:
    """The variable names in which `actual` differs from `expected` (every name of `expected` for None), never a
    value: an environment may hold one that no test output should show."""
    if actual is None:
        return sorted(expected)
    return sorted(name for name in set(actual) | set(expected) if actual.get(name) != expected.get(name))


def assert_credential_free_reads(*, calls: Sequence[GitCall], url: str, env: Mapping[str, str]) -> None:
    """Issue #173 UB-3: of the git commands naming the framework URL, exactly one `ls-remote` and one `fetch`, each
    emptying the credential helper and the askpass program before its subcommand and run under `env`
    (`framework_update_check.listing_env()`), the fetch of depth one."""
    naming = [call for call in calls if url in call.arguments]
    listings = [call for call in naming if GIT_LS_REMOTE in call.arguments]
    fetches = [call for call in naming if GIT_FETCH in call.arguments]
    assert len(naming) == 2 and len(listings) == 1 and len(fetches) == 1, (
        f"the git commands naming {url}: {[call.arguments for call in naming]}"
    )
    for call, command in ((listings[0], GIT_LS_REMOTE), (fetches[0], GIT_FETCH)):
        assert holds_before(arguments=call.arguments, options=CREDENTIAL_FREE_OPTIONS, command=command), (
            f"the {command} of {url} does not empty the credential helper and askpass first: {call.arguments}"
        )
        differing = differing_names(actual=call.env, expected=env)
        assert differing == [], f"the {command} of {url} ran outside listing_env(), differing in {differing}"
    assert DEPTH_ONE in fetches[0].arguments, f"the fetch of {url} is not {DEPTH_ONE}: {fetches[0].arguments}"


class AnswerSpy:
    """Issue #173 design D10: a function of the script replaced, until the test ends, by this spy, which runs it and
    keeps each answer."""

    def __init__(self, *, script: ModuleType, name: str, monkeypatch: pytest.MonkeyPatch) -> None:
        require(module=script, names=(name,))
        self.function: Callable[..., Any] = getattr(script, name)
        self.answers: List[Any] = []
        monkeypatch.setattr(target=script, name=name, value=self)

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        answer = self.function(*args, **kwargs)
        self.answers.append(answer)
        return answer


@dataclass(frozen=True)
class ContractCase:
    """Issue #173 AC-4.2, UB-3: the source's tags and messages and each tag's `src/hooks/CONTRACT_VERSION` (absent
    for None, kept from the tag before for a tag not named), the row's world, the releases crossed, the target's
    previous release tag and the contract line the body shows."""

    tags: Tuple[Tuple[str, str], ...]
    contracts: Mapping[str, Optional[str]]
    spec: WorldSpec
    crossed: Tuple[str, ...]
    previous: Optional[str]
    contract: str


#: The target's message claims `unchanged` while its `src/hooks/CONTRACT_VERSION` differs from v2026.01.06's.
CONTRADICTING_TAGS: Tuple[Tuple[str, str], ...] = tuple(
    (tag, MESSAGE_TARGET_CLAIMING_UNCHANGED if tag == TARGET_TAG else message) for tag, message in SOURCE_TAGS
)
#: No release tag below the target: the candidate and `latest` are no release tags.
NO_PREVIOUS_TAGS: Tuple[Tuple[str, str], ...] = ((TARGET_TAG, MESSAGE_TARGET), (CANDIDATE_TAG, MESSAGE_CANDIDATE))
CHANGED_CONTRACTS: Mapping[str, Optional[str]] = MappingProxyType({MIDDLE_TAG: CONTRACT_ONE, TARGET_TAG: CONTRACT_TWO})
#: The trunk installed v2026.01.06, so the target's previous release tag is not crossed; a trunk with no marker.
TRUNK_AT_MIDDLE_SPEC = WorldSpec(trunk_markers=Markers(claude=MIDDLE_TAG))
TRUNK_WITHOUT_MARKER_SPEC = WorldSpec(trunk_markers=Markers())
GITLAB_SPEC = WorldSpec(host=HOST_GITLAB)

CONTRACT_CASES = (
    pytest.param(
        ContractCase(
            tags=SOURCE_TAGS,
            contracts=CHANGED_CONTRACTS,
            spec=TRUNK_AT_MIDDLE_SPEC,
            crossed=(TARGET_TAG,),
            previous=MIDDLE_TAG,
            contract=CONTRACT_CHANGED_SINCE_MIDDLE,
        ),
        id="changed-the-previous-not-crossed",
    ),
    pytest.param(
        ContractCase(
            tags=SOURCE_TAGS,
            contracts=MappingProxyType(
                {INSTALLED_TAG: CONTRACT_ONE, MIDDLE_TAG: CONTRACT_TWO, TARGET_TAG: CONTRACT_TWO}
            ),
            spec=DEFAULT_SPEC,
            crossed=(MIDDLE_TAG, TARGET_TAG),
            previous=MIDDLE_TAG,
            contract=CONTRACT_UNCHANGED_SINCE_MIDDLE,
        ),
        id="unchanged-since-the-previous-changed-since-the-installed",
    ),
    pytest.param(
        ContractCase(
            tags=SOURCE_TAGS,
            contracts=MappingProxyType({MIDDLE_TAG: CONTRACT_TWO, TARGET_TAG: CONTRACT_TWO_SPACED}),
            spec=DEFAULT_SPEC,
            crossed=(MIDDLE_TAG, TARGET_TAG),
            previous=MIDDLE_TAG,
            contract=CONTRACT_UNCHANGED_SINCE_MIDDLE,
        ),
        id="whitespace-only-difference",
    ),
    pytest.param(
        ContractCase(
            tags=SOURCE_TAGS,
            contracts=MappingProxyType({MIDDLE_TAG: None, TARGET_TAG: CONTRACT_TWO}),
            spec=DEFAULT_SPEC,
            crossed=(MIDDLE_TAG, TARGET_TAG),
            previous=MIDDLE_TAG,
            contract=CONTRACT_CHANGED_SINCE_MIDDLE,
        ),
        id="absent-at-the-previous-tag",
    ),
    pytest.param(
        ContractCase(
            tags=NO_PREVIOUS_TAGS,
            contracts=MappingProxyType({TARGET_TAG: CONTRACT_TWO}),
            spec=TRUNK_WITHOUT_MARKER_SPEC,
            crossed=(TARGET_TAG,),
            previous=None,
            contract=CONTRACT_CHANGED_SINCE_NONE,
        ),
        id="no-previous-release-tag",
    ),
    pytest.param(
        ContractCase(
            tags=CONTRADICTING_TAGS,
            contracts=CHANGED_CONTRACTS,
            spec=DEFAULT_SPEC,
            crossed=(MIDDLE_TAG, TARGET_TAG),
            previous=MIDDLE_TAG,
            contract=CONTRACT_CHANGED_SINCE_MIDDLE,
        ),
        id="the-target-message-contradicts-git",
    ),
    pytest.param(
        ContractCase(
            tags=SOURCE_TAGS,
            contracts=CHANGED_CONTRACTS,
            spec=GITLAB_SPEC,
            crossed=(MIDDLE_TAG, TARGET_TAG),
            previous=MIDDLE_TAG,
            contract=CONTRACT_CHANGED_SINCE_MIDDLE,
        ),
        id="delivery-host-gitlab",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=CONTRACT_CASES)
def test_body_shows_target_contract_line_computed_from_git(
    case: ContractCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #173 AC-4.2 (design D10): the created issue's body holds, under `## Releases crossed` and before the
    first release, the target's contract line as git gives it for the target and its previous release tag, whatever
    the target's message holds, with `delivery.host` gitlab alike; each message crossed is quoted as before (AC-4.1,
    UB-2). UB-3: the git commands naming the framework URL are one credential-free listing and one credential-free
    depth-one fetch. `crossed_tags` answers `Crossed` with the previous release tag, and `release_notes` answers
    `CrossedNotes` holding each message crossed and the contract line."""
    source = FrameworkSource(base=tmp_path / CONTRACT_SOURCE_DIR_NAME, tags=case.tags, contracts=case.contracts)
    script, _, harness = make_harness(
        tmp_path=tmp_path, source=source, spec=case.spec, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog
    )
    git_calls = record_git_calls(script=script, monkeypatch=monkeypatch)
    crossed_spy = AnswerSpy(script=script, name=NAME_CROSSED_TAGS, monkeypatch=monkeypatch)
    notes_spy = AnswerSpy(script=script, name=NAME_RELEASE_NOTES, monkeypatch=monkeypatch)
    outcome = harness.run(argv=FILE_ARGV)
    created = in_progress_line(tag=TARGET_TAG, number=FIRST_CREATED_NUMBER, how=HOW_CREATED)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=created)
    body = written_body(forge=harness.forge, retarget=False)
    assert_contract_paragraph(body=body, tag=TARGET_TAG, contract=case.contract)
    messages = dict(case.tags)
    for tag in case.crossed:
        assert fenced_position(body=body, message=messages[tag]) >= 0, f"the body quotes no message of {tag}: {body}"
    credential_free_env = script.framework_update_check.listing_env()
    assert_credential_free_reads(calls=git_calls, url=source.url(), env=credential_free_env)
    require(module=script, names=(NAME_BODY_CONTRACT, NAME_CROSSED, NAME_CROSSED_NOTES))
    assert script.BODY_CONTRACT == BODY_CONTRACT_FORMAT
    assert crossed_spy.answers == [script.Crossed(tags=list(case.crossed), previous=case.previous)]
    assert len(notes_spy.answers) == 1, notes_spy.answers
    notes = notes_spy.answers[0]
    assert isinstance(notes, script.CrossedNotes), f"release_notes answered a {type(notes).__name__}"
    assert notes.contract == case.contract
    assert {tag: notes.notes.get(tag) for tag in case.crossed} == {tag: messages[tag] for tag in case.crossed}


# --- Issue #182: the framework root's clone (its AC-2.3, AC-3.1, AC-4.2) --------------------------------------------


def configured_target(*, world: World, root_value: str) -> Path:
    """`target` beside the world's repositories, a `git init` repository whose git directory, its common directory,
    holds the root record of issue #182's design D1 naming `root_value` in the `json.dumps` form of that design's D1,
    as its D2 has the tests write it."""
    target = world.base / TARGET_DIR_NAME
    target.mkdir(parents=True)
    world.git(cwd=target, args=["init", "-b", TRUNK_BRANCH])
    record = target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    write_bytes(path=record, data=json.dumps(obj={ROOT_MEMBER: root_value}).encode(encoding=TEXT_ENCODING))
    return target


def record_projects(*, script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> List[object]:
    """Replace the script's `Project`, asserted to exist first, until the test ends with a stand-in that appends the
    `root` each call is given to the list returned and builds the real `Project` from the same arguments."""
    require(module=script, names=(NAME_PROJECT,))
    original: Callable[..., Any] = getattr(script, NAME_PROJECT)
    roots: List[object] = []

    def recording_project(*args: Any, **kwargs: Any) -> Any:
        roots.append(kwargs.get(KWARG_ROOT))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=script, name=NAME_PROJECT, value=recording_project)
    return roots


def count_framework_roots(*, script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> List[Dict[str, Any]]:
    """Wrap `framework_settings.framework_roots`, reached through the script's attribute, until the test ends in a
    counting stand-in that appends each call's keyword arguments to the list returned and delegates to the real
    function (issue #182, AC-4.2). The accessor is asserted to have it first, so an accessor without the resolver fails
    on that assertion and is never patched."""
    require(module=script, names=(NAME_SETTINGS_MODULE,))
    settings_module = script.framework_settings
    assert hasattr(settings_module, NAME_FRAMEWORK_ROOTS), MISSING_FRAMEWORK_ROOTS
    original: Callable[..., Any] = getattr(settings_module, NAME_FRAMEWORK_ROOTS)
    calls: List[Dict[str, Any]] = []

    def counting_framework_roots(*args: Any, **kwargs: Any) -> Any:
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=settings_module, name=NAME_FRAMEWORK_ROOTS, value=counting_framework_roots)
    return calls


def is_directory(*, given: object, directory: Path) -> bool:
    """Whether `given` is a path naming `directory`."""
    return isinstance(given, (str, os.PathLike)) and Path(given).resolve() == directory.resolve()


def runs_in(*, run: RecordedRun, directory: Path) -> bool:
    """Whether `run` was given `directory` as its working directory."""
    return is_directory(given=run.kwargs.get(KWARG_CWD), directory=directory)


def file_bytes(*, root: Path) -> Dict[str, bytes]:
    """Every file under `root` and its bytes, by POSIX path."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob(pattern="*"))
        if path.is_file()
    }


def changed_files(*, before: Mapping[str, bytes], after: Mapping[str, bytes]) -> List[str]:
    """Every file created, removed or changed between two `file_bytes` maps."""
    return sorted(key for key in set(before) | set(after) if before.get(key) != after.get(key))


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message may name `path`: as given and resolved, each in the platform's and the `/` form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


def names_path(*, text: str, path: Path) -> bool:
    """Whether `text` names `path` in one of its `path_texts`."""
    return any(form in text for form in path_texts(path=path))


def test_a_step_from_a_configured_target_acts_on_the_framework_roots_clone(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-2.3, AC-4.2 (design D3, D9): from a target whose root record names the framework root, the world's
    project clone, `main` gives `Project` the framework root, so `file` reads the root's `available` record and trunk,
    records the open update issue it finds in the root's result file, runs every git command in the root and writes
    nothing in the target; `main` calls `framework_roots` once."""
    script, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    arrange_found(world=world, forge=harness.forge)
    target = configured_target(world=world, root_value=world.project.as_posix())
    before = file_bytes(root=target)
    projects = record_projects(script=script, monkeypatch=monkeypatch)
    roots_calls = count_framework_roots(script=script, monkeypatch=monkeypatch)
    monkeypatch.chdir(path=target)
    with recording_processes() as processes:
        outcome = harness.run(argv=FILE_ARGV)
    assert len(projects) == 1 and is_directory(given=projects[0], directory=world.project), (
        f"main gave Project the roots {projects}; the framework root is {world.project} and the target {target} "
        f"(design D9): {outcome.out}{outcome.err}"
    )
    assert len(roots_calls) == 1, f"main called framework_roots {len(roots_calls)} times: {roots_calls}"
    found = in_progress_line(tag=TARGET_TAG, number=FOUND_NUMBER, how=HOW_FOUND)
    assert_outcome(outcome=outcome, code=EXIT_DONE, line=found)
    assert world.record() == in_progress_record(tag=TARGET_TAG, number=FOUND_NUMBER, waiting=False)
    assert harness.forge.writes() == [], harness.forge.operations()
    elsewhere = [
        run.argv for run in processes.runs if is_git(argv=run.argv) and not runs_in(run=run, directory=world.project)
    ]
    assert elsewhere == [], f"git ran outside the framework root {world.project}: {elsewhere}"
    changed = changed_files(before=before, after=file_bytes(root=target))
    assert changed == [], f"the step wrote {changed} in the target {target}"


def test_a_step_from_a_target_whose_root_is_missing_exits_1(
    tmp_path: Path,
    framework_source: FrameworkSource,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-3.1 (design D3, D7): a root record naming a missing directory makes `main` exit 1 before any
    process starts and before any forge call, print nothing on standard output, write nothing, and log a message that
    names the record and that directory."""
    _, world, harness = make_harness(
        tmp_path=tmp_path,
        source=framework_source,
        spec=DEFAULT_SPEC,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    arrange_found(world=world, forge=harness.forge)
    missing = tmp_path / MISSING_ROOT_DIR_NAME
    target = configured_target(world=world, root_value=missing.as_posix())
    record = target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    before = file_bytes(root=target)
    result_before = world.result_bytes()
    monkeypatch.chdir(path=target)
    with recording_processes() as processes:
        outcome = harness.run(argv=FILE_ARGV)
    assert_silent(outcome=outcome, code=EXIT_ERROR)
    assert names_path(text=outcome.err, path=record), f"the record {record} is not named: {outcome.err}"
    assert names_path(text=outcome.err, path=missing), f"the directory {missing} is not named: {outcome.err}"
    assert [run.argv for run in processes.runs] == [], "the refused step started a process"
    assert harness.forge.calls == [], harness.forge.operations()
    assert world.result_bytes() == result_before
    changed = changed_files(before=before, after=file_bytes(root=target))
    assert changed == [], f"the refused step wrote {changed} in the target {target}"
    assert not missing.exists()
