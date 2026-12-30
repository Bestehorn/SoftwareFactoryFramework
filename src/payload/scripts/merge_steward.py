#!/usr/bin/env python
"""merge_steward.py — the merge queue, the train builder and the post-deploy verdict of this project.

Installed from ``src/payload/scripts/merge_steward.py`` to ``scripts/merge_steward.py`` and configured by the
delivery settings: the ``delivery`` keys of ``config/framework.json``, read through the settings accessor
``framework_settings.py`` beside this file (``python scripts/framework_settings.py schema`` lists every key; a name
such as ``batch_size`` or ``train_prefix`` below is the key ``delivery.steward.<name>``). While
``config/framework.json`` does not exist, the accessor answers from ``config/delivery.json`` for one release. The CI
host runs ``tick`` and ``verdict`` (``.github/workflows/merge-steward.yml``
and the deploy workflow's last job, or the GitLab ``merge-steward`` and ``delivery-verdict`` jobs); an
agent session runs ``enqueue``, ``dequeue``, ``status``, ``wait-landed``, ``check-handoff`` and ``check-landed``
through the git wrapper's delivery verbs, and ``check-pr`` only as ``python scripts/merge_steward.py check-pr <pr>``.
``.claude/docs/delivery.md`` is the agent-facing contract; this docstring is the mechanism.

THE FRAMEWORK ROOT (issue #182). Started in a clone whose git common directory holds a root record,
``framework-root.json``, naming a usable framework root, the steward reads the framework's files under that root —
``--config``'s default ``config/framework.json``, the credential files and a relative ``cookie_file`` — and runs git
in the working directory, the target clone; ``framework_settings.framework_roots`` resolves both once per run, and an
explicit ``--config`` still wins. A record that names no usable root exits 2, naming the record, before any settings
file is read. With no record, both are the parent of this file's directory.

WHY IT EXISTS. Measured 2026-10-25 on a project with about 24 merges a day and a 55-minute CI: every merge
cancelled the trunk run of the merge before it (29 of 34 runs in one day), the deploy that only a green
trunk tip could start ran about three times a day and queued for 4.7 h, workers re-synced their branches
99 times in 31 sessions, and sessions sat waiting for a deploy of their OWN commit that supersession never
produced. A queue that tests the EXACT state it lands removes the race; verification by ANCESTRY (a green
post-deploy check on commit N verifies every landing N contains) removes the wait for one's own commit.

ONE TICK. Stateless: git (the train branches and their commit trailers) and the tracker (labels, comments)
hold all of the state, so a lost runner or a cancelled tick loses nothing.
  0. ``reverify``: an open issue labelled ``reverify`` asks for a fresh deploy of the trunk (the one way a
     session asks for a re-verification without owning the deploy); the label is consumed.
  1. Finish the stack from the bottom up. Up to ``batches_in_flight`` ordinary batches are in flight, each built
     on the last train of the one before it. A batch's trains are the branches ``<train_prefix><batch>-<k>``,
     k = 1..n, each the batch's base (its ``Steward-Base``: the trunk, or the last train of the batch below it)
     plus the batch's first k PRs. A batch on the trunk is judged; a batch on a train of a batch still in flight
     waits, unjudged, whatever its CI says; any other is abandoned and its PRs stay queued, unblamed. A judged
     batch whose CI is still running stays in flight. A batch whose train the trunk already CONTAINS was pushed by
     a tick that stopped before its records were written: this tick completes them (every record is idempotent),
     and while they stay incomplete the tick stops there.
  2. Land, reading the trunk again after each landing, so the batch above is judged against the trunk that
     landing left and lands only while its base IS the trunk: a batch on one that landed only in part, or
     nothing, is abandoned and built again in step 3. L = the largest k for which trains 1..k are all green, cut
     further at the first train whose PR moved on while it ran (its head is not the commit the train merged, it
     was dequeued, put on hold or closed): its new commits were never tested. The trunk is fast-forwarded to
     train L (a plain push: a moved trunk makes it fail, and then NOTHING lands — the PRs stay queued and are
     planned again). Each landed PR and each issue it REFERENCES (``Refs #N``) gets the line
     ``merge-steward: landed <sha> (PR #<n>, ...)``; when a record cannot be written the trains stay and the
     next tick completes them. The culprit — train L+1's newest PR — leaves the queue with ``queue-failed``,
     or is retried ONCE (``queue-retried``) when ``retry_culprit_once`` holds and it never failed a train
     before (a flaky suite must not bounce a good change), and always once when its train could not run CI to
     a result (no run, cancelled, timed out). The retry runs alone in its own train beside the next batch (a
     solo train, its commit marked ``Steward-Solo``, built on the trunk and never a base), never at its head,
     and is judged once the batch on its own base is: green on the trunk it was built on, it lands; green on a
     moved trunk, the retry ends and the PR keeps its place in the queue; red or not run, the PR leaves the
     queue and its issues are returned. Later PRs stay queued. The trains are deleted, and at most one deploy is
     started per tick, of its newest landing.
  3. Plan into every free slot of ``batches_in_flight``: each batch on the newest batch's last train (the first
     on the trunk), the solo train on the trunk; at ``batches_in_flight`` 1 a solo train in flight holds the one
     slot. A batch takes the queued PRs in enqueue order, none in a train in flight, each ELIGIBLE (open, not
     draft, base = trunk, no hold label, no closing keyword in its description or its commits under watcher
     verification, PR CI green on its current head, approved when required, every ``Depends-on: #N`` landed,
     in a batch below or earlier in the batch, and none closed unlanded), up to ``batch_size``, preferring PRs
     whose changed files overlap neither the batches in flight nor the batch so far; a file
     ``overlap_exempt_paths`` matches (an append-only file git merges with ``merge=union``) is no overlap. A PR
     on its retry is never in a batch: the tick's first plan builds the earliest eligible one alone on the
     trunk, in a solo train beside it, while none is in flight, and the others wait (one solo retry per round).
     Train k = train k-1 + ``git merge --no-ff <head>`` (a message without the PR title, which could carry
     "Fix #N"); a conflict drops that PR (``queue-conflict``), a PR whose dependency was dropped waits, and
     the batch continues. Push the trains and start their CI.

``verdict`` is the deploy pipeline's LAST job (never run for a cancelled or superseded deploy). For every
open issue labelled ``awaiting-verification`` or ``verification-failed`` whose last landing line names an
ancestor of the deployed commit and none of whose PRs is still in flight (every ``merge-steward: queued PR
#n`` line landed, no queued PR references it): success → comment, tick its ``(post-deploy)`` checklist
items, label ``verified``, then CLOSE it when its counted checklist is complete (else ``needs-closeout``);
failure → ``verification-failed`` + ``needs-rework``. Every claim it returns to the pool is released (the
in-progress label and the assignees removed), because SELECT skips a claimed issue.

USAGE
  python scripts/merge_steward.py [--token-stdin | --token-file F] tick [--run-url URL] [--dry-run]
  python scripts/merge_steward.py [...] verdict --sha SHA | --sha-from-event FILE
         --conclusion success|failure|auto [--run-url URL] [--environment NAME]
         [--gitlab-pipeline ID --deploy-jobs job1,job2]
  python scripts/merge_steward.py deploy-guard --event-file FILE [--github-output FILE]  # the trunk's tip or exit 4
  python scripts/merge_steward.py [...] enqueue <pr> [--allow-pending]      # what `enqueue-pr` runs
  python scripts/merge_steward.py [...] dequeue <pr> [--reason TEXT | --reason-file PATH]  # PATH: a UTF-8 file
  python scripts/merge_steward.py [...] check-pr <pr>                       # would the queue take it now?
  python scripts/merge_steward.py [...] wait-landed <pr> [--timeout-seconds 540]  # the session waits for its landing
  python scripts/merge_steward.py [...] check-handoff <issue>               # may this issue be handed off?
  python scripts/merge_steward.py [...] check-landed <pr> [<pr> ...]        # have these PRs all landed?
  python scripts/merge_steward.py [...] record-landing <pr>                 # merge "direct": the landing line
  python scripts/merge_steward.py [...] status [--json]
The git wrapper's delivery verbs pass the wrapper's own token with ``--token-stdin``, so an agent session needs
no extra secret. Without a token option the steward reads ``credentials/github-pat.txt`` (GitHub) or, for GitLab,
the accessor's ``gitlab_token``: ``credentials/gitlab-pat.txt``, else the ``token`` of ``config/gitlab.json`` only
while git ignores that file — a token is never read from a tracked file. ``delivery.steward.cookie_file`` adds an
authenticating proxy's cookies to every API call and git push.

EXIT CODES  0 ran (check-pr / enqueue: accepted; wait-landed: landed; check-handoff: ready) · 1 host or git error ·
            2 usage or configuration error (a refused delivery setting or token included) ·
            4 refused (check-pr / enqueue / check-handoff: the reason is printed) ·
            10 wait-landed: the PR came back to its author (the reason is printed) · 11 wait-landed: timeout, re-issue

SECURITY  The tick runs the DEFAULT BRANCH's copy of this file (schedule / dispatch triggers only, never
          ``pull_request``), merges PR content as data and executes none of it (git runs with
          ``core.hooksPath`` pointed at an empty directory and without any inherited ``GIT_DIR``-style
          variable, so a parent git process cannot redirect it), and reads its token from stdin or a file —
          never from a shell variable (``no-environment-vars``). It pushes only branches under
          ``train_prefix`` and fast-forwards of the trunk; it never force-pushes.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import fnmatch
import json
import os
import re
import shutil
import subprocess  # nosec B404  # git with a fixed argv, never a shell
import sys
import tempfile
import time
import urllib.parse
from dataclasses import dataclass, field
from http.cookiejar import MozillaCookieJar
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Protocol, Sequence, Set, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, OpenerDirector, Request, build_opener, urlopen

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/merge_steward.py`, the interpreter already put this directory first; loaded by path
    # (`importlib.util.spec_from_file_location`), it did not. Either way the settings accessor beside it imports.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import framework_settings

#: The directory the framework's files are read under — the settings file `CONFIG_PATH` (`--config`'s default), the
#: credential files and a relative cookie file — and that settings file: the parent of this file's directory, which
#: `main` rebinds to the framework root of the working directory's clone (issue #182, design D7).
ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / framework_settings.PROJECT_FILE

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_REFUSED = 4

MERGE_MODES = ("steward", "direct")
VERIFICATION_MODES = ("watcher", "session", "none")
HOSTS = ("github", "gitlab")
HOST_GITHUB = "github"

#: The steward's own settings and their defaults, by name after `delivery.steward.`: the schema of the settings
#: accessor holds the only definition (`python scripts/framework_settings.py schema` gives each one's meaning).
STEWARD_DEFAULTS: Dict[str, Any] = framework_settings.defaults_under(prefix=framework_settings.PREFIX_STEWARD)

# ------------------------------------------------------------------------------------------- conventions
# The text conventions shared with the git wrapper, the agents and the watcher. Change them together.

#: An issue reference: `#12`; for closing keywords also `group/project#12` and an issue URL.
_LOCAL_REF = r"(?<![\w/])#\d+"
_ANY_REF = r"(?:[\w.-]+(?:/[\w.-]+)+)?#\d+|https?://[^\s)\]]+/issues/\d+"


def _ref_list(ref: str) -> str:
    """One reference or a list of them: `#12, #13 and #14`, `#12 #13`, `issues #12 & #13`."""
    return rf"(?:{ref})(?:\s*(?:,|&|\band\b)?\s*(?:issues?\s+)?(?:{ref}))*"


#: The way a PR names the issue(s) it delivers: `Refs #12` / `References: #12, #13` by default; a project sets
#: its own words with `delivery.steward.reference_keywords`. "Part of", "related to" and a bare mention are NOT
#: references unless configured — the steward acts on every referenced issue (the landing line, verification and
#: closing, returning it with its claim released), so a mention must never count as one.
def refs_pattern(keywords: Sequence[str]) -> "re.Pattern[str]":
    words = "|".join(r"\s+".join(re.escape(part) for part in str(word).split()) for word in keywords)
    return re.compile(rf"\b(?:{words})\b\s*:?\s+(?:issues?\s+)?(?P<list>{_ref_list(_LOCAL_REF)})", re.I)


REFS_RE = refs_pattern(["refs", "references"])


def configure_references(keywords: Sequence[str]) -> None:
    """Use the project's reference words for every reference this process reads."""
    global REFS_RE
    REFS_RE = refs_pattern(keywords)


#: A closing keyword as GitHub and GitLab's DEFAULT patterns read a PR description or a commit message (GitLab
#: also takes "implements" and the -ing forms): the host closes the issue when the commit reaches the default
#: branch — before any deploy check. Deliberately wider than either host; an instance with a CUSTOM GitLab
#: closing pattern is not covered by this and must keep the default under `verification: watcher`.
CLOSING_RE = re.compile(
    r"\b(?:clos(?:e[sd]?|ing)|fix(?:e[sd]|ing)?|resolv(?:e[sd]?|ing)|implement(?:s|ed|ing)?)\b\s*:?\s+"
    rf"(?:issues?\s+)?(?P<list>{_ref_list(_ANY_REF)})",
    re.I,
)
LOCAL_NUMBER_RE = re.compile(r"(?<![\w/])#(\d+)")
ANY_NUMBER_RE = re.compile(r"(?:#|/issues/)(\d+)")
DEPENDS_RE = re.compile(r"^\s*Depends-on\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE)
NUMBER_RE = re.compile(r"#(\d+)")
#: The one machine-readable landing record. The LAST such line on an issue is its current landing.
LANDED_RE = re.compile(r"^merge-steward: landed ([0-9a-f]{7,40})\b", re.MULTILINE)
QUEUED_LINE = "merge-steward: queued PR #{pr}"
QUEUED_RE = re.compile(r"^merge-steward: queued PR #(\d+)", re.MULTILINE)
LANDED_PR_RE = re.compile(r"^merge-steward: landed ([0-9a-f]{7,40}) \(PR #(\d+)", re.MULTILINE)
#: The delivery-status issue's machine lines, one per environment and kind. The last green deploy and the first red
#: deploy since it (a red streak); an issue that landed AFTER the streak began is not blamed for it.
STATUS_LINE_RE = re.compile(
    r"^merge-steward: (?P<env>\S+) (?P<kind>last-green|red-since) (?P<sha>[0-9a-f]{7,40}) (?P<at>\S+)$", re.MULTILINE
)
STATUS_TITLE = "merge-steward: delivery status"
STATUS_PREAMBLE = (
    "The merge steward's record of each deploy environment: its last green deploy and, while it is red, the first red "
    "deploy since (a red streak). An issue that lands while an environment is already red is not blamed for that red; "
    "the first green deploy that contains it verifies it. This issue is kept CLOSED on purpose, so no worker selects "
    "it; the steward rewrites this body — never edit it by hand."
)
STREAK_MARK = "<!-- merge-steward-red-streak:{env}:{sha} -->"
#: The comment marker: the last line of every comment the steward posts, after a blank line (`marked_text`). The same
#: text as `MARKER`, `SEPARATOR` and `FIELD_BODY` of `comment_marker.py` in the wrapper packages `github_api` and
#: `gitlab_api`; the steward imports no wrapper, so it carries its own copy.
COMMENT_MARKER = "<!-- software-factory-framework -->"
#: The prefix of an issue's claim label, `sff-claim-<N>`: the same text as `CLAIM_LABEL_PREFIX` of `claim_label.py` in
#: the wrapper packages; the steward imports no wrapper, so it carries its own copy (`issue_release_claim`).
CLAIM_LABEL_PREFIX = "sff-claim-"
COMMENT_SEPARATOR = "\n\n"
COMMENT_FIELD_BODY = "body"
EXIT_WAIT_NOT_SUCCESS = 10
EXIT_WAIT_TIMEOUT = 11
CULPRIT_MARK = "<!-- merge-steward-culprit:{sha} -->"
CLAIM_STARTED_RE = re.compile(r"^merge-steward: claim-started (\S+)", re.MULTILINE)
CHECKBOX_RE = re.compile(r"^(\s*[-*]\s*)\[( |x|X)\](.*)$")
POST_DEPLOY_MARK = "(post-deploy)"
VERDICT_MARK = "<!-- merge-steward-verdict:{conclusion}:{sha} -->"
RETRY_MARK = "<!-- merge-steward-retry -->"
#: The mark of a solo train that passed on a moved trunk, with that train's SHA: its judgement is written once
#: (`Steward._end_retry`), as `CULPRIT_MARK` makes a blame (issue #100 design D4).
SOLO_PASSED_MARK = "<!-- merge-steward-solo-passed:{sha} -->"
TRAILER_RE = re.compile(r"^(Steward-[A-Za-z]+):\s*(.*)$", re.MULTILINE)
#: The trailer of a solo train's commit, `Steward-Solo: #<n>`: the train of one PR on its retry, built alone on the
#: trunk beside the batch (issue #100 design D4). Letters only after `Steward-`, so `TRAILER_RE` reads it.
TRAILER_SOLO = "Steward-Solo"
#: The member of a `status --json` train entry naming the base its batch is built on, its `Steward-Base`: the trunk,
#: or the last train of the batch below it in the stack (issue #102 design D11).
STATUS_FIELD_BASE = "base"
TRAIN_REF_RE = re.compile(r"^refs/heads/(?P<branch>.+-(?P<batch>\d{14}[0-9a-f]{0,12})-(?P<index>\d+))$")


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso(moment: dt.datetime) -> str:
    return moment.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(text: str) -> Optional[dt.datetime]:
    try:
        return dt.datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def referenced_issues(body: str) -> Tuple[List[int], List[int]]:
    """(the issues of THIS repository the text references — `Refs` lists and closing-keyword lists —, the
    issue numbers it names with a CLOSING keyword, in any repository) — sorted, unique."""
    refs: set = set()
    closing: set = set()
    for match in REFS_RE.finditer(body or ""):
        refs.update(int(n) for n in LOCAL_NUMBER_RE.findall(match.group("list")))
    for match in CLOSING_RE.finditer(body or ""):
        closing.update(int(n) for n in ANY_NUMBER_RE.findall(match.group("list")))
        refs.update(int(n) for n in LOCAL_NUMBER_RE.findall(match.group("list")))
    return sorted(refs), sorted(closing)


def closing_line(text: str) -> Optional[str]:
    """The first line of `text` that carries a closing keyword with an issue reference, or None."""
    for line in (text or "").splitlines():
        if CLOSING_RE.search(line):
            return line.strip()
    return None


def depends_on(body: str) -> List[int]:
    found: List[int] = []
    for line in DEPENDS_RE.findall(body or ""):
        for number in NUMBER_RE.findall(line):
            if int(number) not in found:
                found.append(int(number))
    return found


def deployed_sha(event: Dict[str, Any]) -> str:
    """The commit a GitHub deploy run deploys, read from its event payload (`${{ github.event_path }}`): the
    dispatch input `sha` (the steward's dispatch), else the pushed `after` (a direct merge's trunk push). Read
    from the FILE, so the workflow needs no `env:` map to pass an untrusted dispatch input to a shell safely."""
    sha = str((event.get("inputs") or {}).get("sha") or event.get("after") or "").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ConfigError(f"the event names no 40-hex commit to deploy (got {sha[:60]!r})")
    return sha


def read_event(path: str) -> Dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"cannot read the event payload {path!r} ({exc})") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"the event payload {path!r} is not an object")
    return data


def checklist_counts(body: str) -> Tuple[int, int, List[str]]:
    """(ticked, total, the unticked items' text) over the `- [ ]` / `- [x]` lines outside code fences."""
    ticked = total = 0
    open_items: List[str] = []
    fenced = False
    for line in (body or "").splitlines():
        if line.strip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        match = None if fenced else CHECKBOX_RE.match(line)
        if not match:
            continue
        total += 1
        if match.group(2) in ("x", "X"):
            ticked += 1
        else:
            open_items.append(match.group(3).strip())
    return ticked, total, open_items


def tick_post_deploy_items(body: str) -> Tuple[str, int]:
    """The body with every unticked `(post-deploy)` item ticked, and how many were ticked."""
    out: List[str] = []
    count = 0
    fenced = False
    for line in (body or "").split("\n"):
        if line.strip().startswith(("```", "~~~")):
            fenced = not fenced
            out.append(line)
            continue
        match = None if fenced else CHECKBOX_RE.match(line.rstrip("\r"))
        if match and match.group(2) == " " and POST_DEPLOY_MARK in match.group(3).lower():
            ending = "\r" if line.endswith("\r") else ""
            out.append(f"{match.group(1)}[x]{match.group(3)}{ending}")
            count += 1
        else:
            out.append(line)
    return "\n".join(out), count


def marked_text(*, text: str) -> str:
    """The marked text of `text`: `text`, a blank line, then the comment marker (`COMMENT_MARKER`); `text` itself
    when it already carries the comment marker or holds only white space. The steward's own copy of
    `comment_marker.marked_text` of the wrapper packages, with the same rule."""
    if COMMENT_MARKER in text or not text.strip():
        return text
    return text + COMMENT_SEPARATOR + COMMENT_MARKER


def last_landing(comments: Iterable[str]) -> Optional[str]:
    landed: Optional[str] = None
    for text in comments:
        for match in LANDED_RE.finditer(text or ""):
            landed = match.group(1)
    return landed


def claim_started(comments: Iterable[str]) -> Optional[dt.datetime]:
    started: Optional[dt.datetime] = None
    for text in comments:
        for match in CLAIM_STARTED_RE.finditer(text or ""):
            started = parse_iso(match.group(1)) or started
    return started


def elapsed_text(start: Optional[dt.datetime], end: dt.datetime) -> str:
    if start is None:
        return "not recorded"
    minutes = max(0, int((end - start).total_seconds() // 60))
    return f"{minutes // 60} h {minutes % 60:02d} min"


#: The separator of a changed file's path parts and of an exempt entry's parts (`HostAPI.pr_files` paths are
#: '/'-separated from the repository root on both hosts).
PATH_SEPARATOR = "/"


def overlap_exempt(*, path: str, patterns: Sequence[str]) -> bool:
    """Whether an entry of the exempt set `patterns` matches the changed file `path` (design D1): both are split at
    `PATH_SEPARATOR`, and an entry matches when it has as many parts as the path and each part matches its own with
    `fnmatch.fnmatchcase` (`*`, `?`, `[...]`, case-sensitive, no `os.path.normcase`), so a wildcard never crosses a
    '/' and an entry is anchored at the repository root, on every OS."""
    parts = path.split(sep=PATH_SEPARATOR)
    for pattern in patterns:
        pattern_parts = pattern.split(sep=PATH_SEPARATOR)
        if len(pattern_parts) != len(parts):
            continue
        if all(fnmatch.fnmatchcase(name=part, pat=pattern_part) for part, pattern_part in zip(parts, pattern_parts)):
            return True
    return False


# ---------------------------------------------------------------------------------------------- settings


class ConfigError(RuntimeError):
    """A refused configuration: a delivery setting the accessor refuses (an unknown key, a value of the wrong type or
    outside the key's allowed values, a file that does not parse), a value the steward's own checks refuse, or a
    token that cannot be read."""


@dataclass
class Settings:
    merge: str
    verification: str
    trunk: str
    host: str
    remote: str
    steward: Dict[str, Any]

    def label(self, key: str) -> str:
        return str(self.steward[key])

    @property
    def batch_size(self) -> int:
        return 1 if not self.steward["parallel_trains"] else max(1, int(self.steward["batch_size"]))

    @property
    def batches_in_flight(self) -> int:
        """The most ordinary batches in flight at once (issue #102 design D1); `load_settings` refused any value below
        `MINIMUM_BATCHES_IN_FLIGHT`, so it is not clamped here."""
        return int(self.steward[STEWARD_BATCHES_IN_FLIGHT])


#: The `delivery.steward` object itself, as `Settings.ignored` lists it when a legacy file holds no object there.
STEWARD_OBJECT_KEY = framework_settings.PREFIX_STEWARD.rstrip(framework_settings.KEY_SEPARATOR)
KEY_STEWARD_TRAIN_PREFIX = framework_settings.PREFIX_STEWARD + "train_prefix"
KEY_STEWARD_REFERENCE_KEYWORDS = framework_settings.PREFIX_STEWARD + "reference_keywords"
KEY_STEWARD_COOKIE_FILE = framework_settings.PREFIX_STEWARD + "cookie_file"
KEY_STEWARD_GITLAB_URL = framework_settings.PREFIX_STEWARD + "gitlab_url"
KEY_STEWARD_GITLAB_PROJECT = framework_settings.PREFIX_STEWARD + "gitlab_project"
#: The exempt set (design D1): its name after `delivery.steward.`, and its key.
STEWARD_OVERLAP_EXEMPT_PATHS = "overlap_exempt_paths"
KEY_STEWARD_OVERLAP_EXEMPT_PATHS = framework_settings.PREFIX_STEWARD + STEWARD_OVERLAP_EXEMPT_PATHS
#: The ordinary batches in flight at once (issue #102 design D1): its name after `delivery.steward.`, its key, and the
#: least value the steward accepts.
STEWARD_BATCHES_IN_FLIGHT = "batches_in_flight"
KEY_STEWARD_BATCHES_IN_FLIGHT = framework_settings.PREFIX_STEWARD + STEWARD_BATCHES_IN_FLIGHT
MINIMUM_BATCHES_IN_FLIGHT = 1
#: The text an exempt entry may not hold: each would match nothing, or not what the same text means in
#: `.gitattributes` (design D1).
EXEMPT_BACKSLASH = "\\"
EXEMPT_DOUBLE_STAR = "**"


def _settings_source(*, path: Path) -> Path:
    """The file the delivery values come from: the project file `path`, or while it does not exist the legacy
    delivery file beside it, which the accessor reads in its place (design D3, D7)."""
    return path if path.exists() else path.parent / framework_settings.DELIVERY_FILE_NAME


def _read_delivery(*, path: Path) -> framework_settings.Settings:
    """The delivery namespace through the accessor, `path` as its project file; a refusal is a `ConfigError` with the
    accessor's message, which names the file and every key at fault."""
    try:
        return framework_settings.read_settings(
            root=ROOT, namespaces=(framework_settings.NAMESPACE_DELIVERY,), project_file=path
        )
    except framework_settings.SettingsError as error:
        raise ConfigError(error.message) from error


def _refuse_ignored_steward(*, source: Path, ignored: Sequence[str]) -> None:
    """Today's refusals of a legacy file's `steward` member: one that is no object, and an unknown name in it (a typo
    would otherwise silently use a default). Any other skipped member passes, as today."""
    if STEWARD_OBJECT_KEY in ignored:
        raise ConfigError(f"{source}: 'steward' must be an object")
    prefix = framework_settings.PREFIX_STEWARD
    unknown = sorted(entry[len(prefix) :] for entry in ignored if entry.startswith(prefix))
    if unknown:
        raise ConfigError(f"{source}: unknown steward setting(s) {unknown} — a typo would silently use a default")


def _refuse_modes(*, source: Path, settings: Settings) -> None:
    """The merge mode, the verification mode and the host must each be one the steward knows."""
    if settings.merge not in MERGE_MODES:
        raise ConfigError(
            f"{source}: {framework_settings.KEY_DELIVERY_MERGE} must be one of {MERGE_MODES}, not {settings.merge!r}"
        )
    if settings.verification not in VERIFICATION_MODES:
        raise ConfigError(
            f"{source}: {framework_settings.KEY_DELIVERY_VERIFICATION} must be one of {VERIFICATION_MODES}, not "
            f"{settings.verification!r}"
        )
    if settings.host not in HOSTS:
        raise ConfigError(
            f"{source}: {framework_settings.KEY_DELIVERY_HOST} must be one of {HOSTS}, not {settings.host!r}"
        )


def _refuse_exempt_paths(*, source: Path, entries: Any) -> None:
    """The exempt set (design D1) is a list of strings, possibly empty, none with an empty part (an empty entry, a
    leading or trailing '/', '//'), a '\\' or '**': `overlap_exempt` would match nothing with any of them, or not what
    the same text means in `.gitattributes`. A legacy delivery file's value reaches this check as held."""
    if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):
        raise ConfigError(f"{source}: {KEY_STEWARD_OVERLAP_EXEMPT_PATHS} must be a list of paths, not {entries!r}")
    for entry in entries:
        if "" in entry.split(sep=PATH_SEPARATOR):
            fault = f"an empty part (an empty entry, a leading or trailing '{PATH_SEPARATOR}', or two in a row)"
        elif EXEMPT_BACKSLASH in entry:
            fault = f"a '{EXEMPT_BACKSLASH}' (parts are separated by '{PATH_SEPARATOR}')"
        elif EXEMPT_DOUBLE_STAR in entry:
            fault = f"'{EXEMPT_DOUBLE_STAR}' (a '*' matches within one part only)"
        else:
            continue
        raise ConfigError(f"{source}: {KEY_STEWARD_OVERLAP_EXEMPT_PATHS} entry {entry!r} holds {fault}")


def _refuse_batches_in_flight(*, source: Path, value: Any) -> None:
    """The batches in flight (issue #102 design D1) are an integer, not a boolean, of at least
    `MINIMUM_BATCHES_IN_FLIGHT`. A legacy delivery file's value reaches this check as held."""
    if isinstance(value, bool) or not isinstance(value, int) or value < MINIMUM_BATCHES_IN_FLIGHT:
        raise ConfigError(
            f"{source}: {KEY_STEWARD_BATCHES_IN_FLIGHT} must be an integer of at least {MINIMUM_BATCHES_IN_FLIGHT}, "
            f"not {value!r}"
        )


def _refuse_steward_shapes(*, source: Path, steward: Dict[str, Any]) -> None:
    """The value shapes the schema does not judge (design D2): the train prefix ends with '-' and holds no '..', the
    reference words are a non-empty list of words, none of them a closing keyword, the exempt set's entries are
    paths `overlap_exempt` can match (issue #100 design D1), and the batches in flight are an integer of at least
    `MINIMUM_BATCHES_IN_FLIGHT` (issue #102 design D1)."""
    prefix = str(steward["train_prefix"])
    if not prefix.endswith("-") or ".." in prefix:
        raise ConfigError(f"{source}: {KEY_STEWARD_TRAIN_PREFIX} must end with '-' and contain no '..'")
    words = steward["reference_keywords"]
    if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
        raise ConfigError(f"{source}: {KEY_STEWARD_REFERENCE_KEYWORDS} must be a non-empty list of words")
    closing = [w for w in words if CLOSING_RE.search(f"{w} #1")]
    if closing:
        raise ConfigError(
            f"{source}: {KEY_STEWARD_REFERENCE_KEYWORDS} {closing} are closing keywords — the host would close the "
            "issue at landing, before the deploy check"
        )
    _refuse_exempt_paths(source=source, entries=steward[STEWARD_OVERLAP_EXEMPT_PATHS])
    _refuse_batches_in_flight(source=source, value=steward[STEWARD_BATCHES_IN_FLIGHT])


def load_settings(path: Path = CONFIG_PATH) -> Settings:
    """The delivery settings, read through the accessor with `path` as the project file (`--config`); while `path`
    does not exist, the accessor reads the legacy delivery file beside it, its values as held. An empty or null
    `delivery.host` reads as github. Any refusal is a `ConfigError`, which `main` turns into exit 2."""
    read = _read_delivery(path=path)
    source = _settings_source(path=path)
    _refuse_ignored_steward(source=source, ignored=read.ignored)
    steward: Dict[str, Any] = read.under(prefix=framework_settings.PREFIX_STEWARD)
    settings = Settings(
        merge=str(read.value(key=framework_settings.KEY_DELIVERY_MERGE)),
        verification=str(read.value(key=framework_settings.KEY_DELIVERY_VERIFICATION)),
        trunk=str(read.value(key=framework_settings.KEY_DELIVERY_TRUNK)),
        host=str(read.value(key=framework_settings.KEY_DELIVERY_HOST) or HOST_GITHUB),
        remote=str(read.value(key=framework_settings.KEY_DELIVERY_REMOTE)),
        steward=steward,
    )
    _refuse_modes(source=source, settings=settings)
    _refuse_steward_shapes(source=source, steward=steward)
    return settings


# ------------------------------------------------------------------------------------------------- git


class GitError(RuntimeError):
    pass


#: The variables with which a parent git process points its children at ITS repository (`git rev-parse
#: --local-env-vars`), and this process's environment without them. Run from a git hook or under another git
#: command, the steward would otherwise read and push a different clone than the one it was started in. Both live in
#: the settings accessor, whose own git calls need them too.
GIT_LOCAL_ENV = framework_settings.GIT_LOCAL_ENV
isolated_git_env = framework_settings.isolated_git_env


class Git:
    """git in one working directory, with hooks disabled (the PR content is data, never code to run here)."""

    def __init__(self, cwd: Path, user_name: str, user_email: str) -> None:
        self.cwd = cwd
        self._hooks = Path(tempfile.mkdtemp(prefix="steward-nohooks-"))
        self._identity = ["-c", f"user.name={user_name}", "-c", f"user.email={user_email}"]
        self._private: List[Path] = []
        self.extra: List[str] = []

    def use_http_header(self, header: str) -> None:
        """Send `header` with every HTTP request git makes (the GitLab push credential). It lives in a private temp
        config file that git INCLUDES, so the secret is never in argv (readable by every process on the runner),
        in the remote URL, in .git/config or in an error message; `close` deletes it."""
        folder = Path(tempfile.mkdtemp(prefix="steward-cfg-"))
        self._private.append(folder)
        path = folder / "credential.gitconfig"
        path.write_text(f"[http]\n\textraHeader = {header}\n", encoding="utf-8")
        os.chmod(path, 0o600)
        self.extra += ["-c", f"include.path={path.as_posix()}"]

    def close(self) -> None:
        shutil.rmtree(self._hooks, ignore_errors=True)
        for folder in self._private:
            shutil.rmtree(folder, ignore_errors=True)

    def run(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        command = [
            "git",
            "-c",
            f"core.hooksPath={self._hooks}",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "advice.detachedHead=false",
            *self._identity,
            *self.extra,
            *args,
        ]
        completed = subprocess.run(  # nosec B603  # fixed argv, no shell
            command,
            cwd=str(self.cwd),
            env=isolated_git_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdin=subprocess.DEVNULL,
        )
        if check and completed.returncode != 0:
            raise GitError(f"git {' '.join(args)} failed ({completed.returncode}): {completed.stderr.strip()[:800]}")
        return completed

    def out(self, *args: str) -> str:
        return self.run(*args).stdout.strip()

    def rev(self, ref: str) -> str:
        return self.out("rev-parse", "--verify", ref + "^{commit}")

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        return self.run("merge-base", "--is-ancestor", ancestor, descendant, check=False).returncode == 0

    def has_commit(self, sha: str) -> bool:
        return self.run("cat-file", "-e", sha + "^{commit}", check=False).returncode == 0

    def trailers(self, sha: str) -> Dict[str, str]:
        message = self.out("log", "-1", "--format=%B", sha)
        return {key: value.strip() for key, value in TRAILER_RE.findall(message)}

    def merge(self, sha: str, message: str) -> Tuple[bool, List[str]]:
        result = self.run("merge", "--no-ff", "--no-edit", "-m", message, sha, check=False)
        if result.returncode == 0:
            return True, []
        conflicted = self.run("diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
        self.run("merge", "--abort", check=False)
        return False, conflicted or [result.stderr.strip()[:200] or "merge failed"]


# ----------------------------------------------------------------------------------------------- model


@dataclass
class PullRequest:
    number: int
    title: str
    head_sha: str
    base_ref: str
    draft: bool
    body: str
    url: str
    labels: List[str] = field(default_factory=list)
    enqueued_at: str = ""

    @property
    def issues(self) -> List[int]:
        return referenced_issues(self.body)[0]

    @property
    def closing_issues(self) -> List[int]:
        return referenced_issues(self.body)[1]

    @property
    def closing_text(self) -> Optional[str]:
        """The description line that would make the host close an issue when this PR's commits land."""
        return closing_line(self.body)

    @property
    def depends(self) -> List[int]:
        return depends_on(self.body)


@dataclass
class Issue:
    number: int
    state: str  # "open" | "closed"
    body: str
    labels: List[str]
    comments: List[str]


@dataclass
class Train:
    batch: str
    index: int
    branch: str
    sha: str
    prs: List[int]
    base: str
    #: A solo train: one PR on its retry alone on the trunk, its commit carrying `TRAILER_SOLO` (design D4).
    solo: bool = False


@dataclass
class Flight:
    """What is in flight after `Steward.finish` (issue #102 design D2): the ordinary batches still in flight,
    bottom-up, each the list of its trains; the solo train in flight (empty when none); and whether every landing's
    records are complete (False while one is not, so the tick plans nothing). The fill of `Steward.tick` and
    `Steward.plan` read it and add what they build to it."""

    stack: List[List[Train]] = field(default_factory=list)
    solo: List[Train] = field(default_factory=list)
    settled: bool = True


class HostAPI(Protocol):  # pragma: no cover — the interface the two adapters and the tests' fake implement
    def queued_prs(self, label: str) -> List[PullRequest]: ...
    def pr(self, number: int) -> PullRequest: ...
    def pr_state(self, number: int) -> str: ...
    def merge_commit(self, number: int) -> Optional[str]: ...
    def pr_files(self, number: int) -> List[str]: ...
    def head_ci(self, pr: PullRequest) -> str: ...
    def pr_approved(self, pr: PullRequest) -> bool: ...
    def pr_head_refspec(self, number: int) -> str: ...
    def pr_add_labels(self, number: int, labels: Sequence[str]) -> None: ...
    def pr_remove_label(self, number: int, label: str) -> None: ...
    def pr_comment(self, number: int, text: str) -> None: ...
    def pr_comment_texts(self, number: int) -> List[str]: ...
    def pr_close(self, number: int) -> None: ...
    def issue(self, number: int) -> Issue: ...
    def issues_with_label(self, label: str) -> List[int]: ...
    def issues_with_label_any_state(self, label: str) -> List[int]: ...
    def issue_create(self, title: str, body: str, labels: Sequence[str]) -> int: ...
    def issue_add_labels(self, number: int, labels: Sequence[str]) -> None: ...
    def issue_remove_label(self, number: int, label: str) -> None: ...
    def issue_comment(self, number: int, text: str) -> None: ...
    def issue_set_body(self, number: int, body: str) -> None: ...
    def issue_close(self, number: int) -> None: ...
    def issue_release_claim(self, number: int, in_progress_label: str) -> None: ...
    def trigger_ci(self, branch: str) -> None: ...
    def ci_state(self, branch: str, sha: str) -> Tuple[str, str]: ...
    def trigger_deploy(self, sha: str) -> None: ...
    def redeploy(self, sha: str) -> None: ...
    def trigger_tick(self) -> None: ...
    def deploy_conclusion(self, pipeline: str, jobs: Sequence[str]) -> str: ...


# ---------------------------------------------------------------------------------------------- HTTP


class HostError(RuntimeError):
    def __init__(self, message: str, status: int = 0) -> None:
        super().__init__(message)
        self.status = status


_OPENER: Optional[OpenerDirector] = None


def use_cookie_file(path: Path) -> None:
    """Send the cookies of a Netscape cookie file with every API request (an authenticating proxy in front of the
    host). The file is read, never written; its path is configuration, its content a secret kept out of git."""
    global _OPENER
    jar = MozillaCookieJar(str(path))
    try:
        jar.load(ignore_discard=True, ignore_expires=True)
    except OSError as exc:
        raise ConfigError(f"cannot read the cookie file {path} ({exc})") from exc
    _OPENER = build_opener(HTTPCookieProcessor(jar))


def http_json(method: str, url: str, headers: Dict[str, str], payload: Any = None, attempts: int = 3) -> Any:
    """One JSON request with a short retry on 5xx and connection errors. 404 on a DELETE is success. An answer
    that is not JSON — an authenticating proxy's sign-in page — is a host error, never a crash."""
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    last: Optional[Exception] = None
    for attempt in range(attempts):
        request = Request(url=url, data=body, method=method)
        for key, value in headers.items():
            request.add_header(key, value)
        if body is not None:
            request.add_header("Content-Type", "application/json")
        try:
            opened = _OPENER.open(request, timeout=30) if _OPENER else urlopen(request, timeout=30)  # nosec B310
            with opened as response:
                text = response.read().decode("utf-8", errors="replace")
                kind = str(response.headers.get("Content-Type") or "")
            try:
                return json.loads(text) if text.strip() else {}
            except ValueError as exc:
                raise HostError(
                    f"{method} {url} answered {kind or 'a non-JSON body'}, not JSON ({text.strip()[:80]!r}) — an "
                    f"authenticating proxy's sign-in page? Set {KEY_STEWARD_COOKIE_FILE}"
                ) from exc
        except HTTPError as exc:
            if method == "DELETE" and exc.code == 404:
                return {}
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            last = HostError(f"{method} {url} -> {exc.code}: {detail}", exc.code)
            if exc.code < 500:
                raise last from exc
        except (URLError, TimeoutError, ConnectionError) as exc:
            last = HostError(f"{method} {url} -> {exc}")
        if attempt + 1 < attempts:
            time.sleep(2 * (attempt + 1))
    raise last if last else HostError(f"{method} {url} failed")


def remote_url(git: Git, remote: str) -> str:
    return git.out("remote", "get-url", remote)


def github_api_root(web: str) -> str:
    """The REST root of a GitHub host, from its web origin: `api.<host>` for github.com, `<host>/api/v3` for a
    GitHub Enterprise Server. Derived, so no API host is a literal of this file."""
    host = urllib.parse.urlsplit(web).hostname or ""
    return f"https://api.{host}" if host == "github.com" else f"{web.rstrip('/')}/api/v3"


def redact(url: str) -> str:
    """`url` without any user or password part — a CI clone URL carries the job token there."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme and (parts.username or parts.password):
        netloc = (parts.hostname or "") + (f":{parts.port}" if parts.port else "")
        return urllib.parse.urlunsplit(parts._replace(netloc=netloc))
    return re.sub(r"^[^@/:]+@", "", url) if "://" not in url else url


def host_and_path(url: str) -> Optional[Tuple[str, str]]:
    """(`https://<host>[:port]`, `group/project`) from an https, ssh or scp-like remote URL — credentials dropped."""
    if "://" in url:
        parts = urllib.parse.urlsplit(url)
        if not parts.hostname:
            return None
        web = parts.scheme in ("http", "https")
        base = f"{parts.scheme if web else 'https'}://{parts.hostname}" + (
            f":{parts.port}" if web and parts.port else ""
        )
        path = parts.path
    else:
        match = re.match(r"^(?:[^@/]+@)?([^:/]+):(.+)$", url)
        if not match:
            return None
        base, path = f"https://{match.group(1)}", match.group(2)
    path = re.sub(r"\.git$", "", path.strip("/"))
    return (base, path) if path else None


class GitHubAPI:
    def __init__(self, token: str, settings: Settings, git: Git) -> None:
        url = remote_url(git, settings.remote)
        parsed = host_and_path(url)
        if not parsed or parsed[1].count("/") != 1:
            raise ConfigError(f"cannot read owner/repo from the remote URL {redact(url)!r}")
        self.repo = parsed[1]
        self.api = str(settings.steward["github_api"]).rstrip("/") or github_api_root(parsed[0])
        self.settings = settings
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _call(self, method: str, path: str, payload: Any = None) -> Any:
        return http_json(method, f"{self.api}/repos/{self.repo}{path}", self.headers, payload)

    def _pages(self, path: str, key: Optional[str] = None, limit: int = 30) -> List[Any]:
        items: List[Any] = []
        joiner = "&" if "?" in path else "?"
        for page in range(1, limit + 1):
            data = self._call("GET", f"{path}{joiner}per_page=100&page={page}")
            chunk = data.get(key, []) if key else data
            items.extend(chunk)
            if len(chunk) < 100:
                break
        return items

    def _pull(self, data: Dict[str, Any], enqueued_at: str = "") -> PullRequest:
        return PullRequest(
            number=int(data["number"]),
            title=str(data.get("title") or ""),
            head_sha=str(data["head"]["sha"]),
            base_ref=str(data["base"]["ref"]),
            draft=bool(data.get("draft")),
            body=str(data.get("body") or ""),
            url=str(data.get("html_url") or ""),
            labels=[str(label["name"]) for label in data.get("labels", [])],
            enqueued_at=enqueued_at or str(data.get("created_at") or ""),
        )

    def queued_prs(self, label: str) -> List[PullRequest]:
        quoted = urllib.parse.quote(label)
        found = []
        for item in self._pages(f"/issues?state=open&labels={quoted}"):
            if "pull_request" not in item:
                continue
            number = int(item["number"])
            stamp = ""
            for event in self._pages(f"/issues/{number}/events", limit=10):
                if event.get("event") == "labeled" and (event.get("label") or {}).get("name") == label:
                    stamp = str(event.get("created_at") or stamp)
            found.append(self._pull(self._call("GET", f"/pulls/{number}"), stamp))
        return found

    def pr(self, number: int) -> PullRequest:
        return self._pull(self._call("GET", f"/pulls/{number}"))

    def pr_state(self, number: int) -> str:
        data = self._call("GET", f"/pulls/{number}")
        return "merged" if data.get("merged") else ("closed" if data.get("state") == "closed" else "open")

    def merge_commit(self, number: int) -> Optional[str]:
        data = self._call("GET", f"/pulls/{number}")
        return str(data["merge_commit_sha"]) if data.get("merged") and data.get("merge_commit_sha") else None

    def pr_files(self, number: int) -> List[str]:
        return [str(item["filename"]) for item in self._pages(f"/pulls/{number}/files")]

    def head_ci(self, pr: PullRequest) -> str:
        runs = self._pages(f"/commits/{pr.head_sha}/check-runs", key="check_runs", limit=5)
        status = self._call("GET", f"/commits/{pr.head_sha}/status")
        states = []
        for run in runs:
            if run.get("status") != "completed":
                states.append("pending")
            elif run.get("conclusion") in ("success", "neutral", "skipped"):
                states.append("success")
            else:
                states.append("failure")
        if int(status.get("total_count") or 0):
            combined = str(status.get("state"))
            states.append({"success": "success", "pending": "pending"}.get(combined, "failure"))
        if not states:
            return "none"
        if "failure" in states:
            return "failure"
        return "pending" if "pending" in states else "success"

    def pr_approved(self, pr: PullRequest) -> bool:
        latest: Dict[str, str] = {}
        for review in self._pages(f"/pulls/{pr.number}/reviews"):
            user = str((review.get("user") or {}).get("login") or "")
            if review.get("state") in ("APPROVED", "CHANGES_REQUESTED"):
                latest[user] = str(review["state"])
        return "APPROVED" in latest.values() and "CHANGES_REQUESTED" not in latest.values()

    def pr_head_refspec(self, number: int) -> str:
        return f"+refs/pull/{number}/head:refs/steward/pr/{number}"

    def pr_add_labels(self, number: int, labels: Sequence[str]) -> None:
        self._call("POST", f"/issues/{number}/labels", {"labels": list(labels)})

    def pr_remove_label(self, number: int, label: str) -> None:
        self._call("DELETE", f"/issues/{number}/labels/{urllib.parse.quote(label)}")

    def pr_comment(self, number: int, text: str) -> None:
        self._call(
            method="POST", path=f"/issues/{number}/comments", payload={COMMENT_FIELD_BODY: marked_text(text=text)}
        )

    def pr_comment_texts(self, number: int) -> List[str]:
        return [str(c.get("body") or "") for c in self._pages(f"/issues/{number}/comments")]

    def pr_close(self, number: int) -> None:
        self._call("PATCH", f"/pulls/{number}", {"state": "closed"})

    def issue(self, number: int) -> Issue:
        data = self._call("GET", f"/issues/{number}")
        comments = [str(c.get("body") or "") for c in self._pages(f"/issues/{number}/comments")]
        return Issue(
            number=number,
            state="open" if data.get("state") == "open" else "closed",
            body=str(data.get("body") or ""),
            labels=[str(label["name"]) for label in data.get("labels", [])],
            comments=comments,
        )

    def issues_with_label(self, label: str) -> List[int]:
        items = self._pages(f"/issues?state=open&labels={urllib.parse.quote(label)}")
        return sorted(int(item["number"]) for item in items if "pull_request" not in item)

    def issues_with_label_any_state(self, label: str) -> List[int]:
        items = self._pages(f"/issues?state=all&labels={urllib.parse.quote(label)}")
        return sorted(int(item["number"]) for item in items if "pull_request" not in item)

    def issue_create(self, title: str, body: str, labels: Sequence[str]) -> int:
        return int(self._call("POST", "/issues", {"title": title, "body": body, "labels": list(labels)})["number"])

    issue_add_labels = pr_add_labels
    issue_remove_label = pr_remove_label
    issue_comment = pr_comment

    def issue_set_body(self, number: int, body: str) -> None:
        self._call("PATCH", f"/issues/{number}", {"body": body})

    def issue_close(self, number: int) -> None:
        self._call("PATCH", f"/issues/{number}", {"state": "closed", "state_reason": "completed"})

    def issue_release_claim(self, number: int, in_progress_label: str) -> None:
        self._call(method="DELETE", path=f"/labels/{CLAIM_LABEL_PREFIX}{number}")  # a 404 (none) is success
        data = self._call("GET", f"/issues/{number}")
        self.issue_remove_label(number, in_progress_label)
        logins = [str(a["login"]) for a in data.get("assignees", [])]
        if logins:
            self._call("DELETE", f"/issues/{number}/assignees", {"assignees": logins})

    def trigger_ci(self, branch: str) -> None:
        workflow = urllib.parse.quote(str(self.settings.steward["ci_workflow"]))
        self._call("POST", f"/actions/workflows/{workflow}/dispatches", {"ref": branch})

    def ci_state(self, branch: str, sha: str) -> Tuple[str, str]:
        workflow = urllib.parse.quote(str(self.settings.steward["ci_workflow"]))
        data = self._call("GET", f"/actions/workflows/{workflow}/runs?branch={urllib.parse.quote(branch)}&per_page=20")
        runs = [r for r in data.get("workflow_runs", []) if r.get("head_sha") == sha]
        if not runs:
            return "missing", ""
        run = max(runs, key=lambda r: (int(r.get("run_number") or 0), int(r.get("run_attempt") or 0)))
        url = str(run.get("html_url") or "")
        if run.get("status") != "completed":
            return "pending", url
        conclusion = str(run.get("conclusion") or "")
        if conclusion == "success":
            return "success", url
        return ("cancelled", url) if conclusion in ("cancelled", "skipped", "stale") else ("failure", url)

    def trigger_deploy(self, sha: str) -> None:
        workflow = str(self.settings.steward["deploy_workflow"])
        if workflow:
            self._call(
                "POST",
                f"/actions/workflows/{urllib.parse.quote(workflow)}/dispatches",
                {"ref": self.settings.trunk, "inputs": {"sha": sha}},
            )

    def redeploy(self, sha: str) -> None:
        self.trigger_deploy(sha)

    def trigger_tick(self) -> None:
        workflow = urllib.parse.quote(str(self.settings.steward["steward_workflow"]))
        self._call("POST", f"/actions/workflows/{workflow}/dispatches", {"ref": self.settings.trunk})

    def deploy_conclusion(self, pipeline: str, jobs: Sequence[str]) -> str:
        raise ConfigError("--conclusion auto is the GitLab form; a GitHub deploy job passes success or failure")


class GitLabAPI:
    def __init__(self, token: str, settings: Settings, git: Git) -> None:
        url = remote_url(git, settings.remote)
        base = str(settings.steward["gitlab_url"]).rstrip("/")
        project = str(settings.steward["gitlab_project"])
        if not base or not project:
            parsed = host_and_path(url)
            if not parsed:
                raise ConfigError(
                    f"set {KEY_STEWARD_GITLAB_URL} and {KEY_STEWARD_GITLAB_PROJECT} (remote URL {redact(url)!r})"
                )
            base = base or parsed[0]
            project = project or parsed[1]
        self.api = f"{base}/api/v4/projects/{urllib.parse.quote(project, safe='')}"
        self.settings = settings
        self.headers = {"PRIVATE-TOKEN": token}

    def _call(self, method: str, path: str, payload: Any = None) -> Any:
        return http_json(method, f"{self.api}{path}", self.headers, payload)

    def _pages(self, path: str, limit: int = 30) -> List[Any]:
        items: List[Any] = []
        joiner = "&" if "?" in path else "?"
        for page in range(1, limit + 1):
            chunk = self._call("GET", f"{path}{joiner}per_page=100&page={page}")
            items.extend(chunk)
            if len(chunk) < 100:
                break
        return items

    def _merge_request(self, data: Dict[str, Any], enqueued_at: str = "") -> PullRequest:
        return PullRequest(
            number=int(data["iid"]),
            title=str(data.get("title") or ""),
            head_sha=str(data.get("sha") or ""),
            base_ref=str(data.get("target_branch") or ""),
            draft=bool(data.get("draft") or data.get("work_in_progress")),
            body=str(data.get("description") or ""),
            url=str(data.get("web_url") or ""),
            labels=[str(label) for label in data.get("labels", [])],
            enqueued_at=enqueued_at or str(data.get("created_at") or ""),
        )

    def queued_prs(self, label: str) -> List[PullRequest]:
        found = []
        quoted = urllib.parse.quote(label)
        for item in self._pages(f"/merge_requests?state=opened&labels={quoted}"):
            iid = int(item["iid"])
            stamp = ""
            for event in self._pages(f"/merge_requests/{iid}/resource_label_events", limit=10):
                if event.get("action") == "add" and (event.get("label") or {}).get("name") == label:
                    stamp = str(event.get("created_at") or stamp)
            found.append(self._merge_request(item, stamp))
        return found

    def pr(self, number: int) -> PullRequest:
        return self._merge_request(self._call("GET", f"/merge_requests/{number}"))

    def pr_state(self, number: int) -> str:
        state = str(self._call("GET", f"/merge_requests/{number}").get("state"))
        return {"merged": "merged", "closed": "closed"}.get(state, "open")

    def merge_commit(self, number: int) -> Optional[str]:
        data = self._call("GET", f"/merge_requests/{number}")
        if data.get("state") != "merged":
            return None
        sha = data.get("merge_commit_sha") or data.get("squash_commit_sha") or data.get("sha")
        return str(sha) if sha else None

    def pr_files(self, number: int) -> List[str]:
        files: List[str] = []
        for diff in self._pages(f"/merge_requests/{number}/diffs"):
            for key in ("new_path", "old_path"):
                path = str(diff.get(key) or "")
                if path and path not in files:
                    files.append(path)
        return files

    def head_ci(self, pr: PullRequest) -> str:
        data = self._call("GET", f"/merge_requests/{pr.number}")
        pipeline = data.get("head_pipeline") or {}
        if not pipeline or str(pipeline.get("sha")) != pr.head_sha:
            return "none" if not pipeline else "pending"
        status = str(pipeline.get("status"))
        if status == "success":
            return "success"
        if status in ("failed", "canceled", "skipped"):
            return "failure"
        return "pending"

    def pr_approved(self, pr: PullRequest) -> bool:
        data = self._call("GET", f"/merge_requests/{pr.number}/approvals")
        return bool(data.get("approved")) or int(data.get("approvals_left") or 0) == 0 and bool(data.get("approved_by"))

    def pr_head_refspec(self, number: int) -> str:
        return f"+refs/merge-requests/{number}/head:refs/steward/pr/{number}"

    def pr_add_labels(self, number: int, labels: Sequence[str]) -> None:
        self._call("PUT", f"/merge_requests/{number}", {"add_labels": ",".join(labels)})

    def pr_remove_label(self, number: int, label: str) -> None:
        self._call("PUT", f"/merge_requests/{number}", {"remove_labels": label})

    def pr_comment(self, number: int, text: str) -> None:
        self._call(
            method="POST", path=f"/merge_requests/{number}/notes", payload={COMMENT_FIELD_BODY: marked_text(text=text)}
        )

    def pr_comment_texts(self, number: int) -> List[str]:
        notes = self._pages(f"/merge_requests/{number}/notes?sort=asc&order_by=created_at")
        return [str(n.get("body") or "") for n in notes if not n.get("system")]

    def pr_close(self, number: int) -> None:
        self._call("PUT", f"/merge_requests/{number}", {"state_event": "close"})

    def issue(self, number: int) -> Issue:
        data = self._call("GET", f"/issues/{number}")
        notes = [
            str(n.get("body") or "")
            for n in self._pages(f"/issues/{number}/notes?sort=asc&order_by=created_at")
            if not n.get("system")
        ]
        return Issue(
            number=number,
            state="open" if data.get("state") == "opened" else "closed",
            body=str(data.get("description") or ""),
            labels=[str(label) for label in data.get("labels", [])],
            comments=notes,
        )

    def issues_with_label(self, label: str) -> List[int]:
        items = self._pages(f"/issues?state=opened&labels={urllib.parse.quote(label)}")
        return sorted(int(item["iid"]) for item in items)

    def issues_with_label_any_state(self, label: str) -> List[int]:
        items = self._pages(f"/issues?state=all&labels={urllib.parse.quote(label)}")
        return sorted(int(item["iid"]) for item in items)

    def issue_create(self, title: str, body: str, labels: Sequence[str]) -> int:
        return int(
            self._call("POST", "/issues", {"title": title, "description": body, "labels": ",".join(labels)})["iid"]
        )

    def issue_add_labels(self, number: int, labels: Sequence[str]) -> None:
        self._call("PUT", f"/issues/{number}", {"add_labels": ",".join(labels)})

    def issue_remove_label(self, number: int, label: str) -> None:
        self._call("PUT", f"/issues/{number}", {"remove_labels": label})

    def issue_comment(self, number: int, text: str) -> None:
        self._call(method="POST", path=f"/issues/{number}/notes", payload={COMMENT_FIELD_BODY: marked_text(text=text)})

    def issue_set_body(self, number: int, body: str) -> None:
        self._call("PUT", f"/issues/{number}", {"description": body})

    def issue_close(self, number: int) -> None:
        self._call("PUT", f"/issues/{number}", {"state_event": "close"})

    def issue_release_claim(self, number: int, in_progress_label: str) -> None:
        self._call(method="DELETE", path=f"/labels/{CLAIM_LABEL_PREFIX}{number}")  # a 404 (none) is success
        self._call("PUT", f"/issues/{number}", {"remove_labels": in_progress_label, "assignee_ids": [0]})

    def trigger_ci(self, branch: str) -> None:
        return None  # the push of the train branch with the steward's token starts its pipeline

    def ci_state(self, branch: str, sha: str) -> Tuple[str, str]:
        ref = urllib.parse.quote(branch)
        pipelines = self._call("GET", f"/pipelines?ref={ref}&sha={sha}&order_by=id&sort=desc&per_page=5")
        if not pipelines:
            return "missing", ""
        pipeline = pipelines[0]
        url = str(pipeline.get("web_url") or "")
        status = str(pipeline.get("status"))
        if status == "success":
            return "success", url
        if status == "failed":
            return "failure", url
        if status in ("canceled", "skipped"):
            return "cancelled", url
        return "pending", url

    def trigger_deploy(self, sha: str) -> None:
        return None  # the fast-forward push of the trunk starts the trunk pipeline, which deploys

    def redeploy(self, sha: str) -> None:
        """A fresh trunk pipeline, for `reverify` (no push happens, so nothing else would start one). The deploy
        jobs and `delivery-verdict` admit it through MERGE_STEWARD=redeploy (templates/ci)."""
        self._call(
            "POST",
            "/pipeline",
            {"ref": self.settings.trunk, "variables": [{"key": "MERGE_STEWARD", "value": "redeploy"}]},
        )

    def trigger_tick(self) -> None:
        self._call(
            "POST",
            "/pipeline",
            {"ref": self.settings.trunk, "variables": [{"key": "MERGE_STEWARD", "value": "tick"}]},
        )

    def deploy_conclusion(self, pipeline: str, jobs: Sequence[str]) -> str:
        """success / failure / none for the listed jobs of a trunk pipeline. An outdated (superseded) deployment
        job is NOT a failure: GitLab fails it with `forward_deployment_failure`, and the newer deploy will
        render the verdict."""
        listed = {name.strip() for name in jobs if name.strip()}
        statuses: Dict[str, Tuple[str, str]] = {}
        for job in self._pages(f"/pipelines/{pipeline}/jobs?include_retried=false"):
            name = str(job.get("name"))
            if name in listed:
                status = str(job.get("status"))
                if status == "failed" and job.get("allow_failure"):
                    # The pipeline itself passes (with a warning): a job the jobs API reports with
                    # `allow_failure: true` failed in a way the project declared acceptable — not a failed deploy.
                    print(f"merge_steward: deploy job {name} failed, but is allowed to fail — counted as passed")
                    status = "success"
                statuses[name] = (status, str(job.get("failure_reason") or ""))
        if any(reason == "forward_deployment_failure" for _status, reason in statuses.values()):
            return "none"
        if any(status == "failed" for status, _reason in statuses.values()):
            return "failure"
        if listed and all(statuses.get(name, ("",))[0] == "success" for name in listed):
            return "success"
        return "none"


# ---------------------------------------------------------------------------------------------- report


@dataclass
class Report:
    dry_run: bool = False
    lines: List[str] = field(default_factory=list)

    def say(self, text: str) -> None:
        self.lines.append(text)
        print(("[dry-run] " if self.dry_run else "") + text, flush=True)


# ---------------------------------------------------------------------------------------------- steward


class Steward:
    def __init__(self, settings: Settings, git: Git, host: HostAPI, report: Report, run_url: str = "") -> None:
        self.s = settings
        self.git = git
        self.host = host
        self.report = report
        self.run_url = run_url
        self.dry = report.dry_run
        self._queued_refs: Optional[Dict[int, set]] = None  # issue -> queued PRs referencing it (one verdict run)
        self._batches: set = set()  # every batch id this process has built OR judged — never reused
        # The newest commit the walk of `finish` landed, and the trains of its landings, which `finish` deploys once
        # and deletes (issue #102 design D9).
        self._landed_tip: Optional[str] = None
        self._landed_trains: List[Train] = []
        configure_references(settings.steward["reference_keywords"])

    # -- small helpers --------------------------------------------------------------------------------
    @property
    def trunk_ref(self) -> str:
        return f"refs/remotes/{self.s.remote}/{self.s.trunk}"

    def fetch(self) -> str:
        prefix = str(self.s.steward["train_prefix"])
        self.git.run(
            "fetch",
            "--prune",
            "--no-auto-gc",
            self.s.remote,
            f"+refs/heads/{self.s.trunk}:{self.trunk_ref}",
            f"+refs/heads/{prefix}*:refs/remotes/{self.s.remote}/{prefix}*",
        )
        return self.git.rev(self.trunk_ref)

    def _do(self, what: str, action: Any, *args: Any, **kwargs: Any) -> None:
        """Every tracker or remote write goes through here, so --dry-run is complete by construction. The positional
        and keyword arguments are passed to `action` as given (issue #102 design D9)."""
        self.report.say(what)
        if not self.dry:
            action(*args, **kwargs)

    def _issue_labels(self, number: int, add: Sequence[str] = (), remove: Sequence[str] = ()) -> None:
        for label in remove:
            self._do(f"issue #{number}: -label {label}", self.host.issue_remove_label, number, label)
        if add:
            self._do(f"issue #{number}: +label {', '.join(add)}", self.host.issue_add_labels, number, list(add))

    def _return_issue(self, number: int, reason_label: str, text: str) -> None:
        """Hand an issue back to the pool: rework label, claim released, the reason on the issue."""
        self._issue_labels(number, add=[reason_label])
        self._do(
            f"issue #{number}: release claim",
            self.host.issue_release_claim,
            number,
            self.s.label("in_progress_label"),
        )
        self._do(f"issue #{number}: comment", self.host.issue_comment, number, text)

    # -- trains ---------------------------------------------------------------------------------------
    def trains_in_flight(self) -> Dict[str, List[Train]]:
        prefix = str(self.s.steward["train_prefix"])
        listing = self.git.out(
            "for-each-ref", "--format=%(objectname) %(refname)", f"refs/remotes/{self.s.remote}/{prefix}*"
        )
        batches: Dict[str, List[Train]] = {}
        for line in listing.splitlines():
            sha, _, ref = line.partition(" ")
            head_ref = "refs/heads/" + ref[len(f"refs/remotes/{self.s.remote}/") :]
            match = TRAIN_REF_RE.match(head_ref)
            if not match or not match.group("branch").startswith(prefix):
                continue
            trailers = self.git.trailers(sha)
            prs = [int(n) for n in NUMBER_RE.findall(trailers.get("Steward-PRs", ""))]
            train = Train(
                batch=match.group("batch"),
                index=int(match.group("index")),
                branch=match.group("branch"),
                sha=sha,
                prs=prs,
                base=trailers.get("Steward-Base", ""),
                solo=TRAILER_SOLO in trailers,
            )
            batches.setdefault(train.batch, []).append(train)
        for trains in batches.values():
            trains.sort(key=lambda t: t.index)
        return batches

    def delete_trains(self, trains: Sequence[Train]) -> None:
        if not trains:
            return
        refspecs = [f":refs/heads/{t.branch}" for t in trains]
        self._do(
            f"delete train branches {', '.join(t.branch for t in trains)}",
            self.git.run,
            "push",
            self.s.remote,
            *refspecs,
        )

    def train_age_minutes(self, train: Train) -> float:
        stamp = self.git.out("log", "-1", "--format=%cI", train.sha)
        moment = parse_iso(stamp)
        return (utcnow() - moment).total_seconds() / 60.0 if moment else 0.0

    # -- 0. reverify ----------------------------------------------------------------------------------
    def reverify(self, trunk: str) -> None:
        if self.s.verification != "watcher":
            return
        label = self.s.label("reverify_label")
        asked = self.host.issues_with_label(label)
        if not asked:
            return
        self._do(
            f"deploy {trunk[:12]} for re-verification (asked by {', '.join(f'#{n}' for n in asked)})",
            self.host.redeploy,
            trunk,
        )
        for number in asked:
            self._issue_labels(number, remove=[label])
            self._do(
                f"issue #{number}: comment",
                self.host.issue_comment,
                number,
                f"merge-steward: re-verification deploy of `{trunk[:12]}` started{self._run_suffix()}.",
            )

    def _run_suffix(self) -> str:
        return f" ({self.run_url})" if self.run_url else ""

    # -- 1 + 2. finish and land -----------------------------------------------------------------------
    def finish(self, trunk: str) -> Flight:  # noqa: C901 — one verdict per train state, in order
        """What is still in flight after the stack is walked from the bottom up (issue #102 design D6, D7): a batch
        whose base is the trunk, as the walk last read it, is judged and may land, and the trunk is read again after
        each landing; a batch on the last train of a batch still in flight waits, unjudged, whatever its CI says (its
        states are read only so a missing run is dispatched again); any other batch none of whose trains the trunk
        contains is abandoned without blame, its PRs queued, for the tick's fill to plan again. A landing whose
        records stay incomplete stops the walk (`Flight.settled` False). The solo trains are judged after the walk
        (issue #102 design D8), and the tick's newest landing is deployed once (issue #102 design D9)."""
        batches = self.trains_in_flight()
        # A batch judged and deleted here is gone from the remote, but its id must never be built again in this
        # process: a retry rebuilt within the same second would reuse it, produce byte-identical train commits,
        # and the culprit mark of the first judgement would then read as "already judged".
        self._batches.update(batches)
        ordinary = {batch: trains for batch, trains in batches.items() if not any(train.solo for train in trains)}
        solo = {batch: trains for batch, trains in batches.items() if batch not in ordinary}
        flight = Flight(stack=[], solo=[], settled=True)
        self._landed_tip = None
        self._landed_trains = []
        try:
            for trains in self._stack(ordinary=ordinary):
                batch = trains[0].batch
                below = next((lower for lower in flight.stack if lower[-1].sha == trains[0].base), None)
                landed_upto = self._landed_upto(trains=trains, trunk=trunk)
                if not landed_upto and below is not None:
                    states = self._train_states(trains=trains)
                    self.report.say(
                        text=f"batch {batch}: waits for batch {below[-1].batch} below it — "
                        + ", ".join(f"train {t.index} {s}" for t, s, _u in states)
                    )
                    flight.stack.append(trains)
                    continue
                if not landed_upto and trains[0].base != trunk:
                    numbers = " ".join(f"#{number}" for number in trains[-1].prs)
                    self.report.say(
                        text=f"batch {batch} (PRs {numbers}): its base {trains[0].base[:12]} is neither the trunk nor "
                        "a train in flight — abandoned; its PRs stay queued"
                    )
                    self.delete_trains(trains=trains)
                    continue
                if landed_upto:
                    # The trunk already contains train `landed_upto`: an earlier tick pushed it and stopped before its
                    # bookkeeping was done (a host error, a timeout, a lost runner). Finish that bookkeeping now —
                    # every step is idempotent — instead of abandoning PRs that already landed.
                    self.report.say(
                        text=f"batch {batch}: train {landed_upto} is on the trunk already — completing the landing"
                    )
                states = self._train_states(trains=trains)
                if any(state == "pending" for _t, state, _u in states):
                    self.report.say(text=f"batch {batch}: " + ", ".join(f"train {t.index} {s}" for t, s, _u in states))
                    flight.stack.append(trains)
                    continue
                if not self.land(batch=batch, states=states, trunk=trunk, landed_upto=landed_upto):
                    # The landing's bookkeeping is incomplete: the next tick completes it before anything else.
                    flight.stack.append(trains)
                    flight.settled = False
                    break
                trunk = self.fetch()
            flight.solo, settled = self._finish_solo(batches=solo, stack=flight.stack, settled=flight.settled)
            flight.settled = flight.settled and settled
        finally:
            self._deploy_landed()
        return flight

    def _stack(self, *, ordinary: Dict[str, List[Train]]) -> List[List[Train]]:
        """The ordinary batches in flight, bottom-up, each the list of its trains (issue #102 design D2). A batch whose
        base is no other ordinary batch's last train starts a chain, and a batch whose base is a chain's last train
        follows it; chains are taken in the id order of their first batch, batches on one base in id order. Each
        batch is placed once; a batch no chain start reaches (its bases loop back to itself) starts a chain of its
        own. Batch ids never order a chain: two batches built in one second differ in their base's prefix."""
        last = {batch: trains[-1].sha for batch, trains in ordinary.items()}
        starts = [
            batch
            for batch in sorted(ordinary)
            if not any(other != batch and ordinary[batch][0].base == sha for other, sha in last.items())
        ]
        placed: List[str] = []
        for start in starts + sorted(ordinary):
            pending = [start]
            while pending:
                batch = pending.pop()
                if batch in placed:
                    continue
                placed.append(batch)
                above = sorted(
                    other for other in ordinary if other not in placed and ordinary[other][0].base == last[batch]
                )
                pending.extend(reversed(above))
        return [ordinary[batch] for batch in placed]

    def _train_states(self, *, trains: Sequence[Train]) -> List[Tuple[Train, str, str]]:
        """Each train with its CI state and run link. A run still `missing` past `dispatch_grace_minutes` is
        dispatched again, and is `error` after twice that; a run `pending` past `train_timeout_minutes` is `error`.
        Reading judges nothing (design D6)."""
        grace = float(self.s.steward["dispatch_grace_minutes"])
        timeout = float(self.s.steward["train_timeout_minutes"])
        states: List[Tuple[Train, str, str]] = []
        for train in trains:
            state, url = self.host.ci_state(branch=train.branch, sha=train.sha)
            if state == "missing":
                age = self.train_age_minutes(train=train)
                if age > 2 * grace:
                    state = "error"
                elif age > grace:
                    self._start_ci(train=train, why="no CI run yet — dispatching again")
                    state = "pending"
                else:
                    state = "pending"
            if state == "pending" and self.train_age_minutes(train=train) > timeout:
                state = "error"
            states.append((train, state, url))
        return states

    def _finish_solo(
        self, *, batches: Dict[str, List[Train]], stack: List[List[Train]], settled: bool
    ) -> Tuple[List[Train], bool]:
        """The solo trains, after the walk of the stack (issue #100 design D6, issue #102 design D8): their CI states
        are read first, so a missing run is dispatched again. A solo train waits, unjudged, while a landing's records
        are incomplete (`settled` False) or an ordinary batch still in flight after the walk (`stack`) has its base;
        it waits for no batch stacked above that one, nor for one built on a later trunk. Otherwise it is judged
        against the trunk as this tick's landings left it. Answers the solo trains still in flight, and False when a
        solo landing's records are incomplete (so the tick plans nothing)."""
        read = [(batch, self._train_states(trains=trains)) for batch, trains in sorted(batches.items())]
        bases = {trains[0].base for trains in stack}
        still: List[Train] = []
        judged: List[Tuple[str, List[Tuple[Train, str, str]]]] = []
        for batch, states in read:
            if settled and states[-1][0].base not in bases:
                judged.append((batch, states))
                continue
            numbers = ", ".join(f"#{number}" for number in states[-1][0].prs)
            self.report.say(text=f"the solo retry of PR {numbers} waits for the batch beside it")
            still.extend(train for train, _state, _url in states)
        if not judged:
            return still, True
        trunk = self.fetch()
        complete = True
        for batch, states in judged:
            if not self._judge_solo(batch=batch, states=states, trunk=trunk):
                continue
            still.extend(train for train, _state, _url in states)
            if not any(state == "pending" for _train, state, _url in states):
                complete = False  # `_judge_solo` is in flight on a landing whose records are incomplete
        return still, complete

    def _deploy_landed(self) -> None:
        """The one deploy dispatch of a tick (issue #102 design D9): under watcher verification, the deploy of the
        newest commit the walk landed (`_landed_tip`, none while a landing's records are incomplete); then the trains
        of the landings are deleted. A dispatch that raises leaves them, and the next tick completes those landings
        and dispatches again."""
        if self.s.verification == "watcher" and self._landed_tip is not None:
            tip = self._landed_tip
            self._do(f"start the deploy of {tip[:12]}", self.host.trigger_deploy, sha=tip)
        handed, self._landed_trains = self._landed_trains, []
        self.delete_trains(trains=handed)

    def _judge_solo(self, *, batch: str, states: List[Tuple[Train, str, str]], trunk: str) -> bool:
        """One solo train's verdict (design D6): on the trunk it was built on, or already on the trunk, `land` judges
        it as any batch; on a moved trunk a green one ends its PR's retry and a red or unrun one drops the PR — the
        trunk moving does not void a verdict about the PR alone. True while it is still in flight."""
        trains = [train for train, _state, _url in states]
        train, state, url = states[-1]
        named = f"solo train {batch} of PR {', '.join(f'#{number}' for number in train.prs)}"
        if any(found == "pending" for _train, found, _url in states):
            self.report.say(text=f"{named}: {state}")
            return True
        landed_upto = self._landed_upto(trains=trains, trunk=trunk)
        if train.base == trunk or landed_upto:
            if landed_upto:
                self.report.say(text=f"{named}: on the trunk already — completing the landing")
            return not self.land(batch=batch, states=states, trunk=trunk, landed_upto=landed_upto)
        if train.prs and state == "success":
            self.report.say(
                text=f"{named}: green, but the trunk moved past its base {train.base[:12]} — the retry ends"
            )
            self._end_retry(number=train.prs[-1], url=url, train_sha=train.sha)
        elif train.prs:
            self.report.say(text=f"{named}: {state} — the PR leaves the queue")
            self.after_red_train(
                number=train.prs[-1],
                url=url,
                errored=state in ("error", "cancelled"),
                train_sha=train.sha,
                solo=True,
            )
        self.delete_trains(trains=trains)
        return False

    def _end_retry(self, *, number: int, url: str, train_sha: str) -> None:
        """A green solo train on a moved trunk (design D6): its PR is no longer on its retry and, while it carries the
        queue label, keeps its queue time and place. The comment comes before the label, so a tick interrupted
        between them leaves the label and the train, and the next tick repeats only the label."""
        mark = SOLO_PASSED_MARK.format(sha=train_sha)
        if not any(mark in text for text in self.host.pr_comment_texts(number=number)):
            self._do(
                f"PR #{number}: comment (solo retry passed)",
                self.host.pr_comment,
                number,
                f"merge-steward: its solo retry passed ({url or 'no run link'}): it was tested alone on the trunk, "
                f"but the trunk has moved on since, so it is no longer on its retry and, while it carries the queue "
                f"label, keeps its place for the next batch. {mark}",
            )
        label = self.s.label(key="retried_label")
        self._do(f"PR #{number}: -label {label}", self.host.pr_remove_label, number, label)

    def _landed_upto(self, trains: Sequence[Train], trunk: str) -> int:
        """The index of the newest train of the batch the trunk already contains, 0 when none."""
        found = 0
        for train in trains:
            if train.sha == trunk or self.git.is_ancestor(train.sha, trunk):
                found = max(found, train.index)
        return found

    def _start_ci(self, train: Train, why: str) -> None:
        try:
            self._do(f"train {train.branch}: {why}", self.host.trigger_ci, train.branch)
        except HostError as exc:
            # A train whose run never starts goes "missing" and then "error": retried once, then blamed.
            self.report.say(f"train {train.branch}: CI could not be started ({exc})")

    def _still_landable(self, states: Sequence[Tuple[Train, str, str]]) -> int:
        """How many of the green trains may still land: a train stops the prefix when the PR it added has moved
        on since the train was built (its head is not the commit the train merged and tested), left the queue,
        is on hold or is no longer open. Its later commits were never tested, and a dequeue is the author's."""
        for position, (train, _state, _url) in enumerate(states):
            if not train.prs:
                continue
            number = train.prs[-1]
            pr = self.host.pr(number)
            tested = self.git.rev(f"{train.sha}^2")
            why = ""
            if pr.head_sha != tested:
                why = f"its head moved to {pr.head_sha[:12]} after the train tested {tested[:12]}"
            elif self.s.label("queue_label") not in pr.labels:
                why = "it left the queue while its train ran"
            elif self.s.label("hold_label") in pr.labels:
                why = f"it was put on hold ({self.s.label('hold_label')}) while its train ran"
            elif self.host.pr_state(number) != "open":
                why = "it is no longer open"
            if why:
                self.report.say(f"PR #{number}: not landed — {why}; the trains from {train.index} on are discarded")
                return position
        return len(states)

    def land(  # noqa: C901 — push, bookkeeping, culprit, clean-up, each guarded
        self, batch: str, states: List[Tuple[Train, str, str]], trunk: str, landed_upto: int = 0
    ) -> bool:
        """Land the longest green prefix, record it, blame the culprit (issue #102 design D6, D9: `finish` calls it
        only for a batch whose base is the trunk as the walk last read it, or that the trunk already contains, and the
        ancestry check below stays a second guard). False when the bookkeeping of a landing could not be completed:
        the trains then STAY, the tick deploys nothing, and the next tick completes it before anything else. The
        trains of a landing are handed to `finish` (`_landed_trains`), which deploys the tick's newest landing once
        and deletes them; every other outcome deletes them here."""
        trains = [t for t, _s, _u in states]
        green = 0
        for _train, state, _url in states:
            if state != "success":
                break
            green += 1
        blame = green < len(states)
        if landed_upto:
            green, blame = landed_upto, blame and green == landed_upto
        else:
            landable = self._still_landable(states[:green])
            if landable < green:
                green, blame = landable, False
        if green:
            target = states[green - 1][0]
            if not landed_upto:
                if not self.git.is_ancestor(ancestor=trunk, descendant=target.sha):
                    self.report.say(f"batch {batch}: train {green} does not descend from the trunk — abandoned")
                    self.delete_trains(trains=trains)
                    return True
                self.report.say(f"land {target.sha[:12]} on {self.s.trunk} (train {green} of batch {batch})")
                if not self.dry:
                    result = self.git.run("push", self.s.remote, f"{target.sha}:refs/heads/{self.s.trunk}", check=False)
                    if result.returncode != 0:
                        self.report.say(
                            f"the fast-forward was refused ({result.stderr.strip()[:300]}) — nothing landed"
                        )
                        self.delete_trains(trains=trains)
                        return True
                # The trunk is past every commit noted before: until this landing is recorded, none is deployed.
                self._landed_tip = None
            urls = {train.prs[-1]: url for train, _state, url in states[:green] if train.prs}
            failures = []
            for number in target.prs:
                try:
                    self.after_landing(number, target.sha, urls.get(number, ""))
                except HostError as exc:
                    failures.append(f"PR #{number}: {exc}")
            if failures:
                self.report.say(
                    "the landing is on the trunk, but its records are incomplete — the trains stay and the next "
                    "tick completes them: " + "; ".join(failures)
                )
                self._landed_tip = None
                return False
            self.after_batch_landed(sha=target.sha)
        if blame:
            culprit_train, state, url = states[green]
            if culprit_train.prs:
                self.after_red_train(
                    number=culprit_train.prs[-1],
                    url=url,
                    errored=state in ("error", "cancelled"),
                    train_sha=culprit_train.sha,
                    solo=culprit_train.solo,
                )
        if green:
            self._landed_trains.extend(trains)
        else:
            self.delete_trains(trains=trains)
        return True

    def after_landing(self, number: int, sha: str, train_url: str) -> None:
        """Every record of one landed PR. Idempotent: a tick that completes an interrupted landing repeats it."""
        pr = self.host.pr(number)
        line = f"merge-steward: landed {sha} (PR #{number}, train run {train_url or 'n/a'})"
        recorded = any(f"merge-steward: landed {sha}" in text for text in self.host.pr_comment_texts(number))
        if not recorded:
            self._do(f"PR #{number}: comment landed", self.host.pr_comment, number, line)
        for label in (self.s.label("queue_label"), self.s.label("retried_label")):
            self._do(f"PR #{number}: -label {label}", self.host.pr_remove_label, number, label)
        if not self.dry and self._still_open(number):
            # The host marks a PR merged once its head is reachable from the trunk, a few seconds after the push;
            # when it has not after half a minute, the landing comment is the record and the PR is closed so
            # nothing reads it as open work. (`_still_landable` made sure the landed commit IS its head.)
            self._do(f"PR #{number}: close (landed by fast-forward)", self.host.pr_close, number)
        self.record_issue_landings(pr, line, sha, train_url)

    def _still_open(self, number: int, checks: int = 6, interval: float = 5.0) -> bool:
        for attempt in range(checks):
            if self.host.pr_state(number) != "open":
                return False
            if attempt + 1 < checks:
                time.sleep(interval)
        return True

    def record_issue_landings(self, pr: PullRequest, line: str, sha: str, run_url: str) -> None:
        """The landing line on every issue the PR references, then the verification path the mode selects.
        Idempotent, and an issue number that does not exist is skipped rather than retried forever."""
        for number in pr.issues:
            try:
                issue = self.host.issue(number)
            except HostError as exc:
                if exc.status == 404:
                    self.report.say(f"issue #{number}: does not exist — no landing recorded on it")
                    continue
                raise
            if not any(f"merge-steward: landed {sha} (PR #{pr.number}" in text for text in issue.comments):
                self._do(f"issue #{number}: landing line", self.host.issue_comment, number, line)
                issue.comments.append(line)
            if self.s.verification == "watcher":
                self._issue_labels(number, add=[self.s.label("awaiting_label")])
            elif self.s.verification == "none":
                self._queued_refs = None  # the queue changes during a landing: read it fresh for each issue
                pending = self._prs_in_flight(issue, exclude=[pr.number])
                if pending:
                    self.report.say(f"issue #{number}: {pending} still in flight — verified when the last lands")
                    continue
                self.verify_issue(number, sha, "success", run_url, "trunk (no deploy)", issue)

    def record_landing(self, number: int) -> int:
        """Direct-merge mode: record a PR the worker merged itself, so the watcher verifies its issues too."""
        sha = self.host.merge_commit(number)
        if not sha:
            self.report.say(f"PR #{number} is not merged — nothing to record")
            return EXIT_REFUSED
        pr = self.host.pr(number)
        line = f"merge-steward: landed {sha} (PR #{number}, direct merge)"
        self._do(f"PR #{number}: comment landed", self.host.pr_comment, number, line)
        self.record_issue_landings(pr, line, sha, pr.url)
        return EXIT_OK

    def after_batch_landed(self, sha: str) -> None:
        """Notes the landed commit `sha` as the tick's landed tip unless the one noted already contains it, so the tick
        deploys its newest landing by ancestry, not by walk order; `finish` dispatches that one deploy (issue #102
        design D9)."""
        tip = self._landed_tip
        if tip is None or not self.git.is_ancestor(ancestor=sha, descendant=tip):
            self._landed_tip = sha

    def after_red_train(
        self, number: int, url: str, errored: bool = False, train_sha: str = "", solo: bool = False
    ) -> None:
        """The culprit of a red train — or of a train whose CI never ran to a result (`errored`: no run, cancelled,
        timed out). A red train is retried once when `retry_culprit_once`; an errored one always once (the
        runner, not the change, is the usual cause); the retry runs alone in its own train beside the next batch.
        The culprit of that solo train (`solo`) leaves the queue whatever its labels — a change that keeps its train
        from running (a CI workflow it broke) must not wedge the queue (design D7)."""
        mark = CULPRIT_MARK.format(sha=train_sha) if train_sha else ""
        if mark and any(mark in text for text in self.host.pr_comment_texts(number)):
            return  # an interrupted tick already judged this train
        pr = self.host.pr(number)
        allowed = errored or bool(self.s.steward["retry_culprit_once"])
        retry = not solo and allowed and self.s.label(key="retried_label") not in pr.labels
        what = (
            f"the train with this PR could not run its CI to a result (no run, cancelled or timed out: "
            f"{url or 'no run link'})"
            if errored
            else f"the train with this PR failed ({url or 'no run link'})"
        )
        if retry:
            self._do(
                f"PR #{number}: +label {self.s.label('retried_label')}",
                self.host.pr_add_labels,
                number,
                [self.s.label("retried_label")],
            )
            self._do(
                f"PR #{number}: comment (re-queued once)",
                self.host.pr_comment,
                number,
                f"merge-steward: {what}. It stays queued for ONE retry, alone in its own train beside the next "
                f"batch, because its own CI was green and a flaky suite or runner must not bounce a good change; a "
                f"failure of that retry takes it out of the queue. {RETRY_MARK} {mark}",
            )
            return
        for label in (self.s.label("queue_label"), self.s.label("retried_label")):
            self._do(f"PR #{number}: -label {label}", self.host.pr_remove_label, number, label)
        self._do(
            f"PR #{number}: +label {self.s.label('failed_label')}",
            self.host.pr_add_labels,
            number,
            [self.s.label("failed_label")],
        )
        text = self._left_the_queue(link=url or "no run link", errored=errored, solo=solo)
        self._do(f"PR #{number}: comment (left the queue)", self.host.pr_comment, number, f"{text} {mark}".strip())
        for issue in pr.issues:
            self._return_issue(
                issue, self.s.label("rework_label"), f"merge-steward: PR #{number} left the queue — {text}"
            )

    @staticmethod
    def _left_the_queue(*, link: str, errored: bool, solo: bool) -> str:
        """The reason a culprit leaves the queue, with its train's run `link`: its train red or not run to a result
        (`errored`), an ordinary train or its solo retry (`solo`, design D7)."""
        if solo and errored:
            return (
                f"merge-steward: this PR left the queue — its solo retry train could not run CI to a result (no run, "
                f"cancelled or timed out), after a train with it failed before ({link}). Check that the change keeps "
                f"the CI workflow startable on a branch (`workflow_dispatch` on GitHub) and within "
                f"`train_timeout_minutes`, push once, and enqueue again when the PR's own CI is green."
            )
        if solo:
            return (
                f"merge-steward: this PR left the queue — CI failed on its solo retry, the train that tested it alone "
                f"on the trunk, after a train with it failed before; the other queued PRs kept landing ({link}). Read "
                f"every failing job, fix them all, push once, and enqueue again when the PR's own CI is green."
            )
        if errored:
            return (
                f"merge-steward: this PR left the queue — its train could not run CI to a result twice ({link}). "
                f"The PRs ahead of it landed without it. Check that the change keeps the CI workflow "
                f"startable on a branch (`workflow_dispatch` on GitHub) and within `train_timeout_minutes`, push "
                f"once, and enqueue again when the PR's own CI is green."
            )
        return (
            f"merge-steward: this PR left the queue — CI failed on the train that added it to the trunk and the "
            f"PRs ahead of it ({link}). The PRs ahead of it landed without it. Read every failing job, fix "
            f"them all, push once, and enqueue again when the PR's own CI is green."
        )

    # -- 3. plan --------------------------------------------------------------------------------------
    def eligibility(  # noqa: C901 — one test per admission rule, in the order the docstring lists them
        self, pr: PullRequest, landed: Sequence[int], ahead: Sequence[int], closed: Sequence[int] = ()
    ) -> Tuple[str, str]:
        """('eligible' | 'wait' | 'reject', why)."""
        st = self.s.steward
        if pr.base_ref != self.s.trunk:
            return "reject", f"its base is {pr.base_ref!r}, not the trunk {self.s.trunk!r}"
        if pr.draft:
            return "reject", "it is a draft"
        if self.s.label("hold_label") in pr.labels:
            return "wait", f"it carries {self.s.label('hold_label')}"
        if self.s.verification == "watcher" and pr.closing_text:
            refs = ", ".join(f"#{n}" for n in pr.closing_issues)
            return "reject", (
                f"its description would make the host CLOSE {refs} at landing, before the deploy check "
                f"(`{pr.closing_text[:120]}`). Write `Refs {refs}` instead"
            )
        for dependency in pr.depends:
            if dependency in closed:
                return "reject", f"it depends on #{dependency}, which was closed without landing"
            if dependency not in landed and dependency not in ahead:
                return "wait", f"it depends on #{dependency}, which has not landed"
        if st["require_pr_ci"]:
            ci = self.host.head_ci(pr)
            if ci == "failure":
                return "reject", f"its own CI is red on its head {pr.head_sha[:12]}"
            if ci == "pending":
                return "wait", f"its own CI is still running on {pr.head_sha[:12]}"
            if ci == "none":
                return "wait", f"no CI has reported on its head {pr.head_sha[:12]}"
        if st["require_approval"] and not self.host.pr_approved(pr):
            return "wait", "it is not approved"
        return "eligible", ""

    def plan(self, *, trunk: str, base: str, flight: Flight, solo_allowed: bool) -> List[Train]:
        """The next batch, built on `base` (the trunk, or the last train of the newest batch of `flight.stack`), from
        the queued PRs in no train of `flight` and not on their retry, and, when `solo_allowed`, beside it the solo
        train of the earliest eligible PR on its retry, always built on `trunk`, never on a batch, and never a base;
        the batch is built first (issue #100 design D5, issue #102 design D4)."""
        queued = sorted(self.host.queued_prs(self.s.label("queue_label")), key=lambda p: (p.enqueued_at, p.number))
        if not queued:
            self.report.say("queue empty")
            return []
        chosen, solo, deferred = self._choose(queued=queued, flight=flight, solo_allowed=solo_allowed)
        if not chosen and solo is None:
            self.report.say("no eligible PR this round" + (f" ({deferred} deferred)" if deferred else ""))
            return []
        if chosen and flight.stack and base == flight.stack[-1][-1].sha:
            below = flight.stack[-1][-1]
            self.report.say(
                text=f"plan a batch on train {below.index} of batch {below.batch} ({base[:12]}), the newest in flight"
            )
        trains = self.build(base=base, chosen=chosen) if chosen else []
        if solo is not None:
            trains += self.build(base=trunk, chosen=[solo], solo=True)
        return trains

    def _choose(
        self, *, queued: Sequence[PullRequest], flight: Flight, solo_allowed: bool
    ) -> Tuple[List[PullRequest], Optional[PullRequest], int]:
        """(the batch's PRs, the PR of the solo train or None, how many PRs overlap deferred) from the sorted queue
        (issue #100 design D5, issue #102 design D5). First, a PR whose head the fetched trunk already contains is
        passed over, on its retry or not, with no label, comment or rejection, and reported once per tick: the
        forge's queued listing can lag a landing's removal of the queue label, so the plan that follows the landing
        in the same tick can still be given the landed PR, and building it would push a no-op train at the trunk (CI
        run 52159116377). Every PR a train of `flight` lists is passed over, silently. A PR on its retry is never in
        the batch: when `solo_allowed`, the first eligible one, counted with no PR ahead of it, gets the solo train
        and the others wait; otherwise each waits. An ordinary PR counts the PRs of `flight.stack` and the batch so
        far as ahead of it, and is deferred when its files overlap theirs (the solo train's files do not count: it is
        built on the trunk). Once the batch is full, the scan goes on only for a PR on its retry."""
        stacked = self._stacked_prs(stack=flight.stack)
        in_flight = set(stacked) | {number for train in flight.solo for number in train.prs}
        exempt: List[str] = list(self.s.steward[STEWARD_OVERLAP_EXEMPT_PATHS])
        footprint: Set[str] = set()
        for number in stacked:
            footprint |= self._footprint(number=number, exempt=exempt)
        chosen: List[PullRequest] = []
        deferred = 0
        solo: Optional[PullRequest] = None
        retried_label = self.s.label(key="retried_label")
        for pr in queued:
            if self._head_landed(pr=pr):
                continue
            retried = retried_label in pr.labels
            if pr.number in in_flight or self._retry_waits(pr=pr, retried=retried, flight=flight, allowed=solo_allowed):
                continue
            if not retried and len(chosen) >= self.s.batch_size:
                continue
            landed, closed = self._dependencies(pr=pr)
            ahead: List[int] = [] if retried else stacked + [p.number for p in chosen]
            verdict, why = self.eligibility(pr=pr, landed=landed, ahead=ahead, closed=closed)
            if verdict == "reject":
                self.reject(pr=pr, label=self.s.label(key="failed_label"), why=f"the queue cannot take it: {why}.")
                continue
            if verdict == "wait":
                self.report.say(text=f"PR #{pr.number}: waits — {why}")
                continue
            if retried:
                solo = self._solo_of(pr=pr, solo=solo)
                continue
            # The footprint leaves out the exempt files (design D3): a PR changing only those defers no PR, nor waits.
            # It starts as the files of the PRs of the stack: empty while no batch is in flight, so that only a PR
            # chosen before it can defer a PR then, as before stacking (issue #102 design D5).
            files = self._footprint(number=pr.number, exempt=exempt)
            if files & footprint:
                deferred += 1
                self.report.say(text=f"PR #{pr.number}: deferred to the next batch — its files overlap the batch")
                continue
            chosen.append(pr)
            footprint |= files
        return chosen, solo, deferred

    @staticmethod
    def _stacked_prs(*, stack: List[List[Train]]) -> List[int]:
        """Every PR a train of the batches of `stack` lists, each once, bottom-up (issue #102 design D5)."""
        numbers: List[int] = []
        for trains in stack:
            for train in trains:
                numbers += [number for number in train.prs if number not in numbers]
        return numbers

    def _footprint(self, *, number: int, exempt: Sequence[str]) -> Set[str]:
        """The files PR `number` changes that no entry of the exempt set `exempt` matches (issue #100 design D3)."""
        return {path for path in self.host.pr_files(number=number) if not overlap_exempt(path=path, patterns=exempt)}

    def _solo_of(self, *, pr: PullRequest, solo: Optional[PullRequest]) -> PullRequest:
        """The PR of the solo train once the eligible PR on its retry `pr` is seen: `pr` itself when no PR has it yet
        (`solo` None), else `solo`, and `pr` waits (one solo retry per round, issue #100 design D5)."""
        if solo is None:
            self.report.say(text=f"PR #{pr.number}: retried alone beside the batch, in a solo train")
            return pr
        self.report.say(text=f"PR #{pr.number}: waits — one solo retry per round (PR #{solo.number} has it)")
        return solo

    def _retry_waits(self, *, pr: PullRequest, retried: bool, flight: Flight, allowed: bool) -> bool:
        """Whether the PR `pr`, on its retry (`retried`), waits because this plan may build no solo train (`allowed`
        False, issue #102 design D5): a solo train is in flight, or an earlier plan of this tick judged the PR
        already. Reported once per tick, by the first plan that passes it over: not when an earlier plan of the tick
        said why it waits, nor when no solo train is in flight, since then the tick's first plan was allowed one and
        judged the PR."""
        if not retried or allowed:
            return False
        said = f"PR #{pr.number}: waits"
        if flight.solo and not any(line.startswith(said) for line in self.report.lines):
            holder = ", ".join(f"#{number}" for number in flight.solo[-1].prs)
            self.report.say(text=f"{said} — one solo retry per round (PR {holder} has it)")
        return True

    def _on_the_trunk(self, *, sha: str) -> bool:
        """Whether the commit `sha` is in this clone and the fetched trunk (`trunk_ref`) contains it."""
        if not sha or not self.git.has_commit(sha=sha):
            return False
        return self.git.is_ancestor(ancestor=sha, descendant=self.trunk_ref)

    def _head_landed(self, *, pr: PullRequest) -> bool:
        """Whether the plan passes over the queued PR `pr` because the fetched trunk already contains its head (the
        rule `_choose` names). Reported once per tick, by the first plan that passes it over, as `_retry_waits`
        reports a waiting retry."""
        if not self._on_the_trunk(sha=pr.head_sha):
            return False
        said = f"PR #{pr.number}: passed over — its head {pr.head_sha[:12]} is on the trunk already"
        if said not in self.report.lines:
            self.report.say(text=said)
        return True

    def dependency_state(self, number: int) -> str:
        """`landed` / `closed` / `open` / `unknown` for the PR a `Depends-on:` names. Landed is judged by the host
        AND by ancestry (the PR's head on the trunk), so a dependency the steward landed and then closed counts;
        a number the host does not know is `unknown` (the dependent waits, with the reason in `status`)."""
        try:
            state = self.host.pr_state(number)
            if state == "merged":
                return "landed"
            head = self.host.pr(number).head_sha
        except HostError:
            return "unknown"
        if self._on_the_trunk(sha=head):
            return "landed"
        return "closed" if state == "closed" else "open"

    def _dependencies(self, pr: PullRequest) -> Tuple[List[int], List[int]]:
        states = {number: self.dependency_state(number) for number in pr.depends}
        return [n for n, s in states.items() if s == "landed"], [n for n, s in states.items() if s == "closed"]

    def reject(self, pr: PullRequest, label: str, why: str) -> None:
        for old in (self.s.label("queue_label"), self.s.label("retried_label")):
            self._do(f"PR #{pr.number}: -label {old}", self.host.pr_remove_label, pr.number, old)
        self._do(f"PR #{pr.number}: +label {label}", self.host.pr_add_labels, pr.number, [label])
        self._do(f"PR #{pr.number}: comment (left the queue)", self.host.pr_comment, pr.number, f"merge-steward: {why}")
        for issue in pr.issues:
            self._return_issue(
                issue, self.s.label("rework_label"), f"merge-steward: PR #{pr.number} left the queue — {why}"
            )

    def _fresh_batch(self, trunk: str) -> str:
        """A batch id no train of this repository carries: the UTC second plus the trunk prefix, and never one
        already used. Two builds in one second — a culprit's retry rebuilt in the same tick on a fast runner —
        would otherwise produce the same branches and byte-identical commits, and the first train's culprit mark
        would then read as "already judged", leaving a twice-red PR in the queue. So the id waits for the next
        second instead (the train trailers carry it, which makes every train commit distinct)."""
        taken = set(self._batches) | set(self.trains_in_flight())
        while True:
            batch = utcnow().strftime("%Y%m%d%H%M%S") + trunk[:7]
            if batch not in taken:
                self._batches.add(batch)
                return batch
            time.sleep(0.25)

    def build(self, base: str, chosen: List[PullRequest], *, solo: bool = False) -> List[Train]:
        """The cumulative trains of `chosen` on `base`, pushed with their CI started (issue #102 design D4): `base` is
        the commit the first train is built on and its `Steward-Base` — the trunk, or the last train of the newest
        batch in flight, a commit this process built or `fetch` read — and the closing-keyword scan reads only the
        commits a train adds to it. A `solo` build is the solo train of one PR on its retry, always on the trunk: its
        commit adds `TRAILER_SOLO`, and every check below applies to it (issue #100 design D5)."""
        batch = self._fresh_batch(trunk=base)
        prefix = str(self.s.steward["train_prefix"])
        refspecs = [self.host.pr_head_refspec(pr.number) for pr in chosen]
        self.git.run("fetch", "--no-auto-gc", self.s.remote, *refspecs)
        scratch = Path(tempfile.mkdtemp(prefix="steward-train-"))
        trains: List[Train] = []
        in_batch = {pr.number for pr in chosen}
        try:
            self.git.run("worktree", "add", "--detach", str(scratch), base)
            work = Git(scratch, str(self.s.steward["git_user_name"]), str(self.s.steward["git_user_email"]))
            try:
                landed_prs: List[int] = []
                for pr in chosen:
                    head = work.rev(f"refs/steward/pr/{pr.number}")
                    if head != pr.head_sha:
                        self.report.say(f"PR #{pr.number}: its head moved to {head[:12]} after CI — waits for CI on it")
                        continue
                    dropped = [d for d in pr.depends if d in in_batch and d not in landed_prs]
                    if dropped:
                        self.report.say(
                            f"PR #{pr.number}: waits — its dependency {', '.join(f'#{d}' for d in dropped)} "
                            "dropped out of this batch"
                        )
                        continue
                    if self.s.verification == "watcher":
                        found = closing_line(self.git.out("log", "--format=%B", f"{base}..{head}"))
                        if found:
                            self.reject(
                                pr,
                                self.s.label("failed_label"),
                                f"the queue cannot take it: a commit message on it would make the host close an "
                                f"issue when it lands, before the deploy check (`{found[:120]}`). Reword that "
                                f"commit (`Refs #N`), push once, and enqueue again when its CI is green.",
                            )
                            continue
                    prs_after = landed_prs + [pr.number]
                    # No PR title in the message: a title such as "Fix #45: ..." would close #45 at landing.
                    message = (
                        f"Merge PR #{pr.number} (merge steward)\n\n"
                        f"Steward-PR: #{pr.number}\n"
                        f"Steward-PRs: {' '.join(f'#{n}' for n in prs_after)}\n"
                        f"Steward-Issues: {' '.join(f'#{n}' for n in pr.issues) or 'none'}\n"
                        f"Steward-Batch: {batch}\n"
                        f"Steward-Base: {base}\n"
                    ) + (f"{TRAILER_SOLO}: #{pr.number}\n" if solo else "")
                    ok, conflicted = work.merge(pr.head_sha, message)
                    if not ok:
                        self.reject(
                            pr,
                            self.s.label("conflict_label"),
                            "it conflicts with the trunk or with the PRs queued ahead of it in "
                            + ", ".join(f"`{path}`" for path in conflicted[:20])
                            + ". Integrate the trunk (conflicts go to code-merge-reviewer), push once, and enqueue "
                            "again when its CI is green.",
                        )
                        continue
                    landed_prs.append(pr.number)
                    sha = work.rev("HEAD")
                    trains.append(
                        Train(
                            batch=batch,
                            index=len(trains) + 1,
                            branch=f"{prefix}{batch}-{len(trains) + 1}",
                            sha=sha,
                            prs=list(prs_after),
                            base=base,
                            solo=solo,
                        )
                    )
            finally:
                work.close()
        finally:
            self.git.run("worktree", "remove", "--force", str(scratch), check=False)
            shutil.rmtree(scratch, ignore_errors=True)
        if not trains:
            return []
        if not self.s.steward["parallel_trains"]:
            trains = trains[-1:]
        pushes = [f"{t.sha}:refs/heads/{t.branch}" for t in trains]
        self._do(f"push trains {', '.join(t.branch for t in trains)}", self.git.run, "push", self.s.remote, *pushes)
        for train in trains:
            self._start_ci(train, f"start CI (PRs {' '.join(f'#{n}' for n in train.prs)})")
        return trains

    # -- the tick -------------------------------------------------------------------------------------
    def tick(self) -> int:
        """The module docstring's ONE TICK (issue #102 design D3): `finish` walks the stack, and unless a landing's
        records stay incomplete, the fill plans into every free slot of `batches_in_flight`, each batch on the newest
        batch's last train (the first on the trunk) and the solo train on the trunk, by the tick's first plan only. At
        `batches_in_flight` 1 a solo train in flight holds the one slot, so one plan runs only while nothing is in
        flight: today's round. A plan that builds no ordinary batch ends the fill."""
        trunk = self.fetch()
        self.report.say(f"trunk {self.s.trunk} at {trunk[:12]}")
        self.reverify(trunk=trunk)
        if self.s.merge != "steward":
            # The scheduled tick also runs while a project merges directly — the bootstrap PR that installs this
            # workflow lands before delivery.merge says "steward", and a direct + watcher project still
            # needs `reverify`. It lands nothing and plans nothing, and it is green.
            self.report.say(f"merge is {self.s.merge!r}: the queue is off — nothing to land or plan")
            return EXIT_OK
        flight = self.finish(trunk=trunk)
        if not flight.settled:
            return EXIT_OK  # the next tick completes the landing before anything else
        trunk = self.fetch()
        first = True
        while self._free_slot(flight=flight):
            base = flight.stack[-1][-1].sha if flight.stack else trunk
            built = self.plan(trunk=trunk, base=base, flight=flight, solo_allowed=first and not flight.solo)
            first = False
            flight.solo += [train for train in built if train.solo]
            ordinary = [train for train in built if not train.solo]
            if not ordinary:
                break
            flight.stack.append(ordinary)
        return EXIT_OK

    def _free_slot(self, *, flight: Flight) -> bool:
        """Whether the stack has a free slot (issue #102 design D3): fewer ordinary batches in flight than
        `batches_in_flight`, a solo train in flight holding the one slot at 1. The fill of `tick` and `_landing_due`
        count it alike."""
        slots = self.s.batches_in_flight
        return len(flight.stack) + (1 if flight.solo and slots == 1 else 0) < slots

    # -- verdict --------------------------------------------------------------------------------------
    def verdict(self, sha: str, conclusion: str, run_url: str, environment: str) -> int:  # noqa: C901 — per-issue outcomes
        self.fetch()
        if not self.git.has_commit(sha):
            self.git.run("fetch", "--no-auto-gc", self.s.remote, sha, check=False)
        if not self.git.has_commit(sha):
            self.report.say(f"the deployed commit {sha} is not in this clone — no verdict")
            return EXIT_ERROR
        status = self._status_issue(create=True)
        lines = self._status_lines(status.body if status else "")
        green = lines.get((environment, "last-green"))
        red = lines.get((environment, "red-since"))
        red_before = red[0] if red and self.git.has_commit(red[0]) else None
        if red_before:
            assert red is not None  # red_before is set only when red is truthy
            self.report.say(f"deploy {environment} has been red since {red_before[:12]} ({red[1]})")
        candidates = set(self.host.issues_with_label(self.s.label("awaiting_label")))
        candidates |= set(self.host.issues_with_label(self.s.label("verification_failed_label")))
        if not candidates:
            self.report.say("no issue awaits verification")
        self._queued_refs = None
        for number in sorted(candidates):
            issue = self.host.issue(number)
            landing = last_landing(issue.comments)
            if landing is None:
                self.report.say(f"issue #{number}: no landing line — skipped")
                continue
            pending = self._prs_in_flight(issue)
            if pending:
                self.report.say(f"issue #{number}: {pending} still in flight — verified once every PR has landed")
                continue
            if not self.git.has_commit(landing) or not self.git.is_ancestor(landing, sha):
                self.report.say(
                    f"issue #{number}: landed {landing[:12]}, not contained in {sha[:12]} — not covered yet"
                )
                continue
            if conclusion != "success" and red_before and not self.git.is_ancestor(landing, red_before):
                self._note_red_streak(number, issue, environment, red_before, red[1] if red else "")
                continue
            self.verify_issue(number, sha, conclusion, run_url, environment, issue)
        if status is not None:
            if conclusion == "success":
                if red_before is None or self.git.is_ancestor(red_before, sha):
                    red = None
                if green is None or not self.git.has_commit(green[0]) or self.git.is_ancestor(green[0], sha):
                    green = (sha, iso(utcnow()))
            elif red is None and (
                green is None or not self.git.has_commit(green[0]) or not self.git.is_ancestor(sha, green[0])
            ):
                red = (sha, iso(utcnow()))  # a red verdict for a deploy OLDER than the last green starts no streak
            self._write_status(status, environment, green, red)
        return EXIT_OK

    # -- the delivery-status issue (B2: a red deploy blames only the issues that could have caused it) --------
    def _status_issue(self, create: bool) -> Optional[Issue]:
        label = self.s.label("status_label")
        numbers = self.host.issues_with_label_any_state(label)
        if numbers:
            return self.host.issue(numbers[0])
        if not create or self.dry:
            return None
        number = self.host.issue_create(STATUS_TITLE, STATUS_PREAMBLE, [label])
        self.host.issue_close(number)  # closed on purpose: no worker ever selects it as work
        self.report.say(f"created the delivery-status issue #{number}")
        numbers = self.host.issues_with_label_any_state(label)  # two verdicts at once: the LOWEST number is the one
        return self.host.issue(min(numbers) if numbers else number)

    @staticmethod
    def _status_lines(body: str) -> Dict[Tuple[str, str], Tuple[str, str]]:
        text = (body or "").replace("\r\n", "\n").replace("\r", "\n")  # the web editor saves CRLF
        return {
            (m.group("env"), m.group("kind")): (m.group("sha"), m.group("at")) for m in STATUS_LINE_RE.finditer(text)
        }

    def _write_status(
        self,
        issue: Issue,
        environment: str,
        green: Optional[Tuple[str, str]],
        red: Optional[Tuple[str, str]],
    ) -> None:
        """Rewrite only THIS environment's lines, on the body as it is NOW: another environment's verdict job may
        have written since this one read it."""
        issue = self.host.issue(issue.number)
        merged = {key: value for key, value in self._status_lines(issue.body).items() if key[0] != environment}
        if green:
            merged[(environment, "last-green")] = green
        if red:
            merged[(environment, "red-since")] = red
        body = (
            STATUS_PREAMBLE
            + "\n\n"
            + "\n".join(f"merge-steward: {env} {kind} {sha} {at}" for (env, kind), (sha, at) in sorted(merged.items()))
        )
        if body.strip() != (issue.body or "").strip():
            self._do(f"delivery status: deploy {environment} recorded", self.host.issue_set_body, issue.number, body)

    def _note_red_streak(self, number: int, issue: Issue, environment: str, red_sha: str, red_at: str) -> None:
        mark = STREAK_MARK.format(env=environment, sha=red_sha)
        self.report.say(f"issue #{number}: landed after deploy {environment} went red ({red_sha[:12]}) — waits")
        if any(mark in comment for comment in issue.comments):
            return
        self._do(
            f"issue #{number}: comment (red streak)",
            self.host.issue_comment,
            number,
            f"merge-steward: deploy `{environment}` has been red since `{red_sha[:12]}` "
            f"({red_at or 'time not recorded'}) — before this issue landed, so that red is not attributed to it. "
            "It stays awaiting verification; the first green deploy that contains its landing verifies it. "
            f"{mark}",
        )

    def _prs_in_flight(self, issue: Issue, exclude: Iterable[int] = ()) -> str:
        """The PRs of this issue that have NOT landed yet, as text ("" when none): every PR its hand-off note
        queued (`merge-steward: queued PR #n`) that is still open, and every queued PR that references it. An
        issue delivered by two PRs is verified only when the second has landed too."""
        if self._queued_refs is None:
            self._queued_refs = {}
            for pr in self.host.queued_prs(self.s.label("queue_label")):
                for number in pr.issues:
                    self._queued_refs.setdefault(number, set()).add(pr.number)
        skip = set(exclude)
        waiting = set(self._queued_refs.get(issue.number, set())) - skip
        for text in issue.comments:
            for found in QUEUED_RE.findall(text or ""):
                if int(found) in skip or int(found) in waiting:
                    continue
                try:
                    if self.host.pr_state(int(found)) == "open":
                        waiting.add(int(found))
                except HostError:
                    continue
        return ", ".join(f"PR #{n}" for n in sorted(waiting))

    def verify_issue(
        self, number: int, sha: str, conclusion: str, run_url: str, environment: str, issue: Optional[Issue] = None
    ) -> None:
        """Render one verdict. The marked COMMENT comes first and the label that makes the issue a candidate
        (`awaiting-verification`) goes LAST, so an interrupted run leaves a candidate the next run completes:
        with the mark present it skips the comment and repeats only the idempotent label and close steps."""
        issue = issue or self.host.issue(number)
        mark = VERDICT_MARK.format(conclusion=conclusion, sha=sha)
        recorded = any(mark in comment for comment in issue.comments)
        labels = self.s.steward
        if (
            recorded
            and labels["awaiting_label"] not in issue.labels
            and (conclusion != "success" or issue.state != "open")
        ):
            self.report.say(f"issue #{number}: verdict for {sha[:12]} already recorded")
            return
        if conclusion != "success":
            if labels["verification_failed_label"] in issue.labels and labels["awaiting_label"] not in issue.labels:
                return  # already returned on an earlier red deploy; the next green one verifies it
            if not recorded:
                self._do(
                    f"issue #{number}: comment (verification failed)",
                    self.host.issue_comment,
                    number,
                    f"merge-steward: the post-deploy check FAILED on `{sha[:12]}` ({environment}; "
                    f"{run_url or 'no run link'}), a deploy that contains this issue's landing. Every issue landed "
                    f"since the last green deploy is a suspect; this one stays open until a green deploy contains "
                    f"its landing. {mark}",
                )
            self._issue_labels(number, add=[labels["verification_failed_label"], labels["rework_label"]])
            self._do(
                f"issue #{number}: release claim", self.host.issue_release_claim, number, labels["in_progress_label"]
            )
            self._issue_labels(number, remove=[labels["awaiting_label"]])
            return
        body, ticked_now = tick_post_deploy_items(issue.body)
        if ticked_now:
            self._do(f"issue #{number}: tick {ticked_now} post-deploy item(s)", self.host.issue_set_body, number, body)
        ticked, total, open_items = checklist_counts(body)
        started = claim_started(issue.comments)
        lines = [
            f"merge-steward: verified — the post-deploy check passed on `{sha[:12]}` ({environment}; "
            f"{run_url or 'no run link'}), which contains this issue's landing.",
            f"Checklist: {ticked}/{total} ticked. "
            f"Time spent (claim to verification): {elapsed_text(started, utcnow())}.",
        ]
        done_labels = [labels["awaiting_label"], labels["verification_failed_label"], labels["rework_label"]]
        if open_items:
            lines.append(
                "Left OPEN for a session to finish (the watcher closes only a complete checklist): "
                + "; ".join(item[:80] for item in open_items[:10])
            )
            if not recorded:
                self._do(
                    f"issue #{number}: comment (verified, items open)",
                    self.host.issue_comment,
                    number,
                    "\n".join(lines + [mark]),
                )
            self._issue_labels(number, add=[labels["verified_label"], labels["closeout_label"]])
            self._do(
                f"issue #{number}: release claim", self.host.issue_release_claim, number, labels["in_progress_label"]
            )
            self._issue_labels(number, remove=done_labels)
            return
        if not recorded:
            self._do(
                f"issue #{number}: comment (verified, closing)",
                self.host.issue_comment,
                number,
                "\n".join(lines + [mark]),
            )
        self._issue_labels(number, add=[labels["verified_label"]])
        self._do(f"issue #{number}: release claim", self.host.issue_release_claim, number, labels["in_progress_label"])
        self._do(f"issue #{number}: close", self.host.issue_close, number)
        self._issue_labels(number, remove=done_labels)

    def deploy_guard(self, event_file: str, github_output: str = "") -> int:
        """The GitHub deploy job's FIRST step: the commit it is asked to deploy is the trunk's TIP, read now. An older
        trunk commit is refused too — a re-run, a queued run or a dispatch naming one would put old code live with
        the deploy role, and the tip's own deploy verifies it by ancestry. Runs the default branch's copy of this
        file, so a dispatch can never make the guard run the commit it guards. On admission it appends
        `admitted=<sha>` to `github_output` (the step's `$GITHUB_OUTPUT`): the verdict job runs only on that."""
        sha = deployed_sha(read_event(event_file))
        trunk = self.fetch()
        if sha == trunk:
            self.report.say(f"deploying {sha}, the tip of {self.s.trunk}")
            if github_output:
                with Path(github_output).open("a", encoding="utf-8") as out:
                    out.write(f"admitted={sha}\n")
            return EXIT_OK
        if self.git.has_commit(sha) and self.git.is_ancestor(sha, self.trunk_ref):
            self.report.say(
                f"REFUSED: {sha} is on {self.s.trunk} but superseded by its tip {trunk[:12]} — nothing is deployed, "
                "no verdict follows; the tip's deploy verifies it by ancestry"
            )
        else:
            self.report.say(
                f"REFUSED: {sha} is not a commit on {self.s.trunk} — nothing is deployed, no verdict follows"
            )
        return EXIT_REFUSED

    # -- the session waits for its landing (A2), and asks whether its issue may be handed off (B3) ------
    def landing_of(self, number: int) -> Optional[str]:
        """The commit PR `number` landed as, from the steward's `merge-steward: landed` line on it."""
        for text in reversed(self.host.pr_comment_texts(number)):
            for match in LANDED_PR_RE.finditer(text or ""):
                if int(match.group(2)) == number:
                    return match.group(1)
        return None

    def _landing_due(self, number: int) -> bool:
        """True when a tick has a decision to take for this PR (issue #102 design D10), read from the trains in flight
        and their stack: for a PR of an ordinary batch, no train of its batch or of a batch below it in the stack is
        pending or missing, since a tick judges a stacked batch only once the batch below it is judged; for the PR of
        a solo train, no train of it or of an ordinary batch on its base is pending or missing, which a tick judges
        first (issue #100 design D9, at issue #102 design D8's judging point); for a queued PR in no train, the stack
        has a free slot as the tick's fill counts it (at `batches_in_flight` 1 a solo train in flight holds it) and
        the queue would take the PR now."""
        self.fetch()
        batches = self.trains_in_flight()
        ordinary = {batch: trains for batch, trains in batches.items() if not any(train.solo for train in trains)}
        solo = {batch: trains for batch, trains in batches.items() if batch not in ordinary}
        stack = self._stack(ordinary=ordinary)
        for position, trains in enumerate(stack):
            if any(number in train.prs for train in trains):
                return self._finished_ci(trains=[train for lower in stack[: position + 1] for train in lower])
        for trains in solo.values():
            if any(number in train.prs for train in trains):
                beside = [train for lower in stack if lower[0].base == trains[-1].base for train in lower]
                return self._finished_ci(trains=trains + beside)
        # In no train: a plan is due only into a free slot, and only for a PR the queue would take now — one on hold,
        # waiting for its own CI or for a dependency gains nothing from a tick.
        flight = Flight(stack=stack, solo=[train for trains in solo.values() for train in trains])
        return self._free_slot(flight=flight) and self.check(number=number)[0]

    def _finished_ci(self, *, trains: Sequence[Train]) -> bool:
        """Whether every one of these trains has finished CI: none is pending or missing. Reading dispatches nothing,
        unlike `_train_states`."""
        states = [self.host.ci_state(branch=train.branch, sha=train.sha)[0] for train in trains]
        return all(state not in ("pending", "missing") for state in states)

    def _returned(self, number: int, state: str) -> Optional[str]:
        pr = self.host.pr(number)
        labels = set(pr.labels)
        if state != "open":
            return f"PR #{number} is {state} without a landing line"
        if self.s.label("queue_label") in labels:
            return None  # queued again: a return label left from an earlier round does not make it a return
        for key in ("failed_label", "conflict_label"):
            if self.s.label(key) in labels:
                return f"PR #{number} carries {self.s.label(key)}"
        if self.s.label("queue_label") not in labels:
            return f"PR #{number} left the queue"
        return None

    def wait_landed(  # noqa: C901 — one poll loop: landed, returned, due-nudge, timeout
        self, number: int, timeout_seconds: float, poll_seconds: float = 30.0, eval_seconds: float = 120.0
    ) -> int:
        """Block until PR `number` lands (0), comes back to its author (10) or the timeout passes (11). Polls the
        tracker; nudges ONE steward tick per call when a landing decision has been due for landing_grace_minutes."""
        deadline = time.monotonic() + timeout_seconds
        grace = float(self.s.steward["landing_grace_minutes"]) * 60.0
        due_since: Optional[float] = None
        evaluated: Optional[float] = None
        nudged = False
        while True:
            sha = self.landing_of(number)
            state = "open"
            if not sha:
                state = self.host.pr_state(number)
                if state == "merged":
                    # The trunk push comes first and the landing line seconds later: a PR the host already reports
                    # merged HAS landed, whatever the order the two arrive in.
                    sha = self.host.merge_commit(number) or self.host.pr(number).head_sha
            if sha:
                print(f"landed {sha}", flush=True)
                return EXIT_OK
            why = self._returned(number, state)
            if why:
                said = [t for t in self.host.pr_comment_texts(number) if t.startswith("merge-steward:")]
                print(f"returned: {why}", flush=True)
                if said:
                    print(said[-1][:600], flush=True)
                return EXIT_WAIT_NOT_SUCCESS
            now = time.monotonic()
            if not nudged and (evaluated is None or now - evaluated >= eval_seconds):
                evaluated = now
                try:
                    due = self._landing_due(number)
                except (GitError, HostError) as exc:  # a probe that fails costs the nudge, never the wait
                    print(f"wait-landed: could not judge the queue ({str(exc)[:200]}) — still waiting", flush=True)
                    due = False
                if due:
                    due_since = now if due_since is None else due_since
                    if now - due_since >= grace:
                        nudged = True
                        try:
                            self._do(
                                "dispatch a steward tick: a landing decision is due and no tick took it",
                                self.host.trigger_tick,
                            )
                        except HostError as exc:
                            print(
                                f"wait-landed: the tick dispatch failed ({str(exc)[:200]}) — still waiting", flush=True
                            )
                else:
                    due_since = None
            if time.monotonic() + poll_seconds > deadline:
                print(
                    f"timeout: PR #{number} is still queued after {timeout_seconds:g}s"
                    + (" (a tick was dispatched)" if nudged else "")
                    + " — re-issue the same command",
                    flush=True,
                )
                return EXIT_WAIT_TIMEOUT
            time.sleep(poll_seconds)

    def check_handoff(self, number: int) -> int:
        """May issue `number` be handed off? Every PR it queued has landed, and every open item is (post-deploy)."""
        issue = self.host.issue(number)
        queued = sorted({int(n) for text in issue.comments for n in QUEUED_RE.findall(text or "")})
        landed = {int(m.group(2)) for text in issue.comments for m in LANDED_PR_RE.finditer(text or "")}
        reasons: List[str] = []
        if not queued and not landed and issue.state != "closed":
            # A CLOSED issue with no PR (fixed elsewhere, a duplicate, obsolete) is finished, not handed off.
            reasons.append("no landing is recorded on the issue (no `merge-steward: landed` line)")
        reasons += [f"PR #{pr} has not landed" for pr in queued if pr not in landed]
        ticked, total, open_items = checklist_counts(issue.body)
        reasons += [
            f"open item not post-deploy: {item[:120]}" for item in open_items if POST_DEPLOY_MARK not in item.lower()
        ]
        if reasons:
            for reason in reasons:
                print(f"NOT ready for hand-off: {reason}", flush=True)
            return EXIT_REFUSED
        print(f"ready for hand-off: {ticked}/{total} ticked, every open item is (post-deploy), every PR landed")
        return EXIT_OK

    def check_landed(self, numbers: Sequence[int]) -> int:
        """Have ALL these PRs landed? (A loop's QUEUED_PRS before its DONE.) One line per PR that has not."""
        pending: List[str] = []
        for number in numbers:
            if self.landing_of(number):
                continue
            state = self.host.pr_state(number)
            if state == "merged":
                continue
            why = self._returned(number, state)
            pending.append(f"PR #{number}: returned — {why}" if why else f"PR #{number}: still queued")
        if pending:
            for line in pending:
                print(f"NOT landed: {line}", flush=True)
            return EXIT_REFUSED
        print(f"landed: all {len(numbers)} PR(s)", flush=True)
        return EXIT_OK

    # -- agent-facing ---------------------------------------------------------------------------------
    def check(self, number: int, allow_pending: bool = False) -> Tuple[bool, str]:
        pr = self.host.pr(number)
        landed, closed = self._dependencies(pr)
        verdict, why = self.eligibility(pr, landed, pr.depends, closed)  # dependencies may still be queued ahead
        if verdict == "eligible" or (allow_pending and verdict == "wait"):
            return True, why or "eligible"
        return False, why

    def enqueue(self, number: int, allow_pending: bool) -> int:
        ok, why = self.check(number, allow_pending)
        if not ok:
            self.report.say(f"PR #{number} NOT queued: {why}")
            return EXIT_REFUSED
        pr = self.host.pr(number)
        for key in ("failed_label", "conflict_label"):  # a fixed PR re-enters clean: the old return is over
            if self.s.label(key) in pr.labels:
                self._do(
                    f"PR #{number}: -label {self.s.label(key)}", self.host.pr_remove_label, number, self.s.label(key)
                )
        self._do(
            f"PR #{number}: +label {self.s.label('queue_label')}",
            self.host.pr_add_labels,
            number,
            [self.s.label("queue_label")],
        )
        self._do(f"PR #{number}: comment", self.host.pr_comment, number, QUEUED_LINE.format(pr=number))
        try:
            self._do("trigger a steward tick", self.host.trigger_tick)
        except HostError as exc:  # the schedule picks it up anyway; a failed trigger only delays it
            self.report.say(f"the tick trigger failed ({exc}); the scheduled tick will pick the PR up")
        self.report.say(f"PR #{number} queued ({why})")
        return EXIT_OK

    def dequeue(self, number: int, reason: str) -> int:
        self._do(
            f"PR #{number}: -label {self.s.label('queue_label')}",
            self.host.pr_remove_label,
            number,
            self.s.label("queue_label"),
        )
        self._do(f"PR #{number}: comment", self.host.pr_comment, number, f"merge-steward: dequeued — {reason}")
        return EXIT_OK

    def status(self, as_json: bool) -> int:
        trunk = self.fetch()
        queued = sorted(self.host.queued_prs(self.s.label("queue_label")), key=lambda p: (p.enqueued_at, p.number))
        rows: List[Dict[str, Any]] = []
        for pr in queued:
            landed, closed = self._dependencies(pr)
            verdict, why = self.eligibility(pr, landed, [], closed)
            rows.append({"pr": pr.number, "state": verdict, "why": why, "enqueued_at": pr.enqueued_at})
        batches = {
            batch: [
                {
                    "train": t.index,
                    "branch": t.branch,
                    "prs": t.prs,
                    "ci": self.host.ci_state(t.branch, t.sha)[0],
                    STATUS_FIELD_BASE: t.base,
                }
                for t in trains
            ]
            for batch, trains in self.trains_in_flight().items()
        }
        awaiting = self.host.issues_with_label(self.s.label("awaiting_label"))
        data = {"trunk": trunk, "queue": rows, "batches": batches, "awaiting_verification": awaiting}
        if as_json:
            print(json.dumps(data, indent=2))
        else:
            print(
                f"trunk {self.s.trunk} {trunk[:12]}; {len(rows)} queued; {len(batches)} batch(es) in flight; "
                f"{len(awaiting)} issue(s) awaiting verification"
            )
            for row in rows:
                print(f"  PR #{row['pr']}: {row['state']}{' — ' + row['why'] if row['why'] else ''}")
            for batch, trains in batches.items():
                print(f"  batch {batch}: " + ", ".join(f"train {t['train']} {t['ci']}" for t in trains))
        return EXIT_OK


# ---------------------------------------------------------------------------------------------- CLI


def _gitlab_token() -> str:
    """The GitLab token from the accessor's `gitlab_token` (design D7): `credentials/gitlab-pat.txt`, else the token
    of a legacy file git ignores. A refusal is a `ConfigError` that names the file, never the token."""
    try:
        return framework_settings.gitlab_token(root=ROOT)[0]
    except framework_settings.SettingsError as error:
        raise ConfigError(
            f"{error.message}; or pass the token with --token-stdin (the wrapper's delivery verbs do) or --token-file"
        ) from error


def read_token(args: argparse.Namespace, settings: Settings) -> str:
    """The API token: from stdin or a file when an option names one, else from the host's credential file. It is
    never printed or logged."""
    if args.token_stdin:
        token = sys.stdin.readline().strip()
    elif args.token_file:
        token = Path(args.token_file).read_text(encoding="utf-8").strip()
    elif settings.host == HOST_GITHUB:
        path = ROOT / "credentials" / "github-pat.txt"
        token = path.read_text(encoding="utf-8").strip() if path.is_file() else ""
    else:
        token = _gitlab_token()
    if not token or "PASTE" in token:
        raise ConfigError("no token: pass --token-stdin / --token-file, or fill the wrapper's credential file")
    return token


class _NoHost:
    """The host of a command that needs none (`deploy-guard`): any tracker call is a programming error."""

    def __getattr__(self, name: str) -> Any:
        raise ConfigError(f"deploy-guard reached the tracker ({name}) — it must use git only")


NO_HOST: Any = _NoHost()


def make_host(settings: Settings, token: str, git: Git) -> HostAPI:
    cookies = str(settings.steward["cookie_file"])
    if cookies:
        path = Path(cookies).expanduser()
        path = path if path.is_absolute() else ROOT / path
        use_cookie_file(path)
        git.extra += ["-c", f"http.cookieFile={path.as_posix()}"]
    if settings.host == "github":
        return GitHubAPI(token, settings, git)
    # The GitLab job token cannot push: the steward's project access token goes to git as an HTTP header.
    basic = base64.b64encode(f"oauth2:{token}".encode("utf-8")).decode("ascii")
    git.use_http_header(f"Authorization: Basic {basic}")
    return GitLabAPI(token, settings, git)


#: The reading of a `--reason-file`: the same rule and messages as `read_text_file` of `text_file.py` in the wrapper
#: packages `github_api` and `gitlab_api` (issue #187 design D1, D5); the steward imports no wrapper, so it carries
#: its own copy. UTF-8, an optional byte-order mark at the start skipped; one final CR LF, else one final LF, removed.
REASON_FILE_ENCODING = "utf-8-sig"
REASON_FILE_LINE_ENDS = ("\r\n", "\n")
OPTION_REASON = "--reason"
OPTION_REASON_FILE = "--reason-file"
DEST_REASON = "reason"
METAVAR_PATH = "PATH"
DEFAULT_DEQUEUE_REASON = "taken out of the queue by its author"


def read_reason_file(text: str) -> str:
    """The text of the file at the path `text`, the `type` of `dequeue --reason-file`: its bytes decoded as UTF-8, a
    leading byte-order mark skipped and one final line end removed, every other character kept. The path is read as
    given (relative to the working directory, no expansion; `-` is the file called `-`). A path that cannot be read
    and bytes that are not UTF-8 raise `argparse.ArgumentTypeError` naming the path, never the content, so argparse
    exits 2 with `argument --reason-file:` before any request is sent."""
    try:
        data = Path(text).read_bytes()
    except OSError:
        raise argparse.ArgumentTypeError(f"{json.dumps(obj=text)} cannot be read as a file") from None
    try:
        decoded = data.decode(encoding=REASON_FILE_ENCODING)
    except UnicodeDecodeError:
        raise argparse.ArgumentTypeError(f"{json.dumps(obj=text)} is not UTF-8") from None
    for line_end in REASON_FILE_LINE_ENDS:
        if decoded.endswith(line_end):
            return decoded[: len(decoded) - len(line_end)]
    return decoded


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="merge_steward.py", description=__doc__.split("\n\n")[0])
    # None: `main` reads `CONFIG_PATH` once it is rebound to the framework root (issue #182, design D7).
    parser.add_argument(
        "--config",
        default=None,
        help="the project settings file, shaped as config/framework.json (the delivery keys under 'delivery'); "
        "default: the framework root's config/framework.json",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--token-stdin", action="store_true", help="read the API token from the first stdin line")
    source.add_argument("--token-file", help="read the API token from this file")
    sub = parser.add_subparsers(dest="command", required=True)
    tick = sub.add_parser("tick")
    tick.add_argument("--run-url", default="")
    tick.add_argument("--dry-run", action="store_true")
    verdict = sub.add_parser("verdict")
    which = verdict.add_mutually_exclusive_group(required=True)
    which.add_argument("--sha")
    which.add_argument("--sha-from-event", metavar="FILE", help="read the deployed commit from a GitHub event file")
    verdict.add_argument("--conclusion", required=True, choices=("success", "failure", "auto"))
    verdict.add_argument("--run-url", default="")
    verdict.add_argument("--environment", default="dev")
    verdict.add_argument("--gitlab-pipeline", default="")
    verdict.add_argument("--deploy-jobs", default="")
    verdict.add_argument("--dry-run", action="store_true")
    for name in ("enqueue", "check-pr"):
        cmd = sub.add_parser(name)
        cmd.add_argument("pr", type=int)
        cmd.add_argument("--allow-pending", action="store_true")
        cmd.add_argument("--dry-run", action="store_true")
    dequeue = sub.add_parser("dequeue")
    dequeue.add_argument("pr", type=int)
    reason = dequeue.add_mutually_exclusive_group()
    reason.add_argument(OPTION_REASON, dest=DEST_REASON, default=DEFAULT_DEQUEUE_REASON)
    # SUPPRESS: the file option sets no default of its own, so `--reason`'s stays the namespace's.
    reason.add_argument(
        OPTION_REASON_FILE,
        dest=DEST_REASON,
        type=read_reason_file,
        metavar=METAVAR_PATH,
        default=argparse.SUPPRESS,
        help=f"read the reason from this UTF-8 file instead of {OPTION_REASON}",
    )
    dequeue.add_argument("--dry-run", action="store_true")
    record = sub.add_parser("record-landing")
    record.add_argument("pr", type=int)
    record.add_argument("--dry-run", action="store_true")
    status = sub.add_parser("status")
    status.add_argument("--json", action="store_true")
    landed = sub.add_parser("wait-landed")
    landed.add_argument("pr", type=int)
    landed.add_argument("--timeout-seconds", type=float, default=540.0)
    handoff = sub.add_parser("check-handoff")
    handoff.add_argument("issue", type=int)
    landed_all = sub.add_parser("check-landed")
    landed_all.add_argument("prs", type=int, nargs="+")
    guard = sub.add_parser("deploy-guard")
    guard.add_argument("--event-file", required=True)
    guard.add_argument("--github-output", default="", help="append admitted=<sha> here (the step's $GITHUB_OUTPUT)")
    return parser.parse_args(list(argv))


def _bind_framework_root(*, framework: Path) -> None:
    """Rebind `ROOT` and `CONFIG_PATH` to the framework root `framework` (issue #182, design D7), so every framework
    file the run reads after this is read under it. A caller that patches `ROOT` and calls no `main` is unaffected."""
    global ROOT, CONFIG_PATH
    ROOT = framework
    CONFIG_PATH = framework / framework_settings.PROJECT_FILE


def main(argv: Sequence[str]) -> int:  # noqa: C901 — one dispatch per subcommand
    """One subcommand. After the arguments parse, `framework_settings.framework_roots` resolves the framework root of
    the working directory's clone once (issue #182, design D3, D7): the framework's files are read under it, git runs
    in the target, and a root record that names no usable root exits `EXIT_USAGE` before any settings file is read.
    With no record, both are `ROOT`, as before."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass
    args = parse_args(argv)
    try:
        roots = framework_settings.framework_roots(start=Path.cwd(), default=ROOT)
    except framework_settings.FrameworkRootError as exc:
        print(f"merge_steward: {exc}", file=sys.stderr)
        return EXIT_USAGE
    _bind_framework_root(framework=roots.framework)
    config = CONFIG_PATH if args.config is None else Path(args.config)
    try:
        settings = load_settings(path=config)
    except ConfigError as exc:
        print(f"merge_steward: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if settings.merge != "steward" and args.command == "enqueue":
        print(
            f"merge_steward: {framework_settings.KEY_DELIVERY_MERGE} is {settings.merge!r}; the steward is not this "
            f"project's merge path (set {framework_settings.KEY_DELIVERY_MERGE} to 'steward' to enable it)",
            file=sys.stderr,
        )
        return EXIT_USAGE
    git = Git(
        cwd=roots.target,
        user_name=str(settings.steward["git_user_name"]),
        user_email=str(settings.steward["git_user_email"]),
    )
    try:
        if args.command == "deploy-guard":  # git only: no token, no tracker
            return Steward(settings, git, NO_HOST, Report()).deploy_guard(
                event_file=args.event_file, github_output=args.github_output
            )
        token = read_token(args, settings)
        host = make_host(settings, token, git)
        report = Report(dry_run=bool(getattr(args, "dry_run", False)))
        steward = Steward(settings, git, host, report, getattr(args, "run_url", ""))
        if args.command == "tick":
            return steward.tick()
        if args.command == "verdict":
            conclusion = args.conclusion
            if conclusion == "auto":
                conclusion = host.deploy_conclusion(args.gitlab_pipeline, args.deploy_jobs.split(","))
                if conclusion == "none":
                    report.say("no verdict: the deploy did not run to a result (superseded, cancelled or skipped)")
                    return EXIT_OK
            sha = args.sha or deployed_sha(read_event(args.sha_from_event))
            return steward.verdict(sha, conclusion, args.run_url, args.environment)
        if args.command == "enqueue":
            return steward.enqueue(args.pr, args.allow_pending)
        if args.command == "check-pr":
            ok, why = steward.check(args.pr, args.allow_pending)
            print(("acceptable: " if ok else "NOT acceptable: ") + why)
            return EXIT_OK if ok else EXIT_REFUSED
        if args.command == "dequeue":
            return steward.dequeue(args.pr, args.reason)
        if args.command == "record-landing":
            return steward.record_landing(args.pr)
        if args.command == "wait-landed":
            if not 0 < args.timeout_seconds <= 590:
                print("merge_steward: --timeout-seconds must be in (0, 590] (the Bash tool's ceiling is 600 s)")
                return EXIT_USAGE
            return steward.wait_landed(args.pr, args.timeout_seconds)
        if args.command == "check-handoff":
            return steward.check_handoff(args.issue)
        if args.command == "check-landed":
            return steward.check_landed(args.prs)
        return steward.status(args.json)
    except ConfigError as exc:
        print(f"merge_steward: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except (GitError, HostError, OSError) as exc:
        print(f"merge_steward: {exc}", file=sys.stderr)
        return EXIT_ERROR
    finally:
        git.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
