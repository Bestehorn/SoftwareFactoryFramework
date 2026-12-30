"""Tests for scripts/merge_steward.py — the merge queue, the train builder and the post-deploy verdict.

Installed from ``src/payload/test/test_merge_steward.py`` to ``test/test_merge_steward.py``. Each test builds
a real bare ``origin`` with git and drives the steward against it, with an in-memory tracker (``FakeHost``)
standing in for GitHub/GitLab. What is proven is the contract the agents and the CI templates rely on:
nothing lands that a green train did not test, a red train drops exactly its culprit, a moved trunk lands
nothing, a conflict drops only the conflicting PR, and an issue closes only on a green deploy that CONTAINS
its landing and only with a complete checklist.

The comment marker (issue #97): the two adapters send the marked text of every comment, and the scenarios that read
comments run on ``MarkingHost`` too, a tracker that stores the marked text of each comment, so every record the
steward reads back carries the comment marker as its last line.

The claim label (issue #101): both adapters' ``issue_release_claim`` delete the claim label ``sff-claim-<N>`` first,
then send today's requests in today's order.

The settings (issue #91): the steward reads its delivery settings through the settings accessor
``framework_settings.py`` beside it. Every ``World``, and every row that loads a configuration, writes its delivery
object as ``{"delivery": {...}}`` to a ``framework.json``, the project file ``load_settings`` is given. The legacy rows
write the same object as a ``delivery.json`` beside an absent ``framework.json``, which the accessor reads in its place
for one release.

The exempt set (issue #100): ``World`` also makes a PR and a trunk push that commit several files, so a row can give
the trunk a ``.gitattributes`` that union-merges a shared file and give two PRs that each append a row to it. The rows
that write ``delivery.steward.overlap_exempt_paths`` into a configuration first assert that the steward knows the key,
and the rows that call ``merge_steward.overlap_exempt`` first assert that it exists.

The solo retry (issue #100): a PR on its retry is tested alone in a solo train beside the batch, a second batch in
flight whose train commit carries a ``Steward-Solo`` trailer. ``World`` reads the trains by batch (``batches``), finds
the solo train by that trailer (``solo_branch``), reads the ordinary batch beside it (``batch_trains``) and sets one
train's CI (``set_train``); ``trains`` and ``set_trains`` keep their meaning while one batch is in flight.
``FakeHost.pr_remove_label`` fails once on request, as ``issue_comment`` does.

The stacked batches (issue #102): ``World`` writes ``delivery.steward.batches_in_flight: 1`` beside
``retry_culprit_once: False``, a row's own settings winning, only while the steward knows the key, so every row
written before it runs at one batch in flight; the rows that write the key into a configuration first assert that the
steward knows it. ``World`` reads the ordinary batches in flight bottom-up by their ``Steward-Base`` chain (``stack``),
sets one batch's CI by train index (``set_batch``) and reads the trunk, the trains and the tracker before a tick
(``snapshot``); ``batch_trains`` reads the stack. After every tick of a stacked row ``assert_tested_landing`` holds the
trunk to a commit CI tested exactly (P1). ``FakeHost.pr_remove_label`` records each removal in ``calls``, so a row
can prove that no PR of a batch that waited or was abandoned left the queue (P2). ``FakeHost.trigger_deploy`` fails
once on request, as ``issue_comment`` does, so a row can leave a tick's landings to the next tick's deploy (D9).

The lagging listing (issue #102 AC-5.3, CI run 52159116377): a row replaces ``queued_prs`` on its own world's host with
one that answers with what the host listed before a landing tick, as a tracker whose label-filtered list has not yet
reflected the landing's removal of the queue label does; ``FakeHost`` itself lists as before.

The reason file (issue #187): the ``dequeue --reason-file`` rows run ``merge_steward.main`` in this process on the
world's ``framework.json`` and a token file, with ``make_host`` answering the world's tracker, so every request the
steward sends is recorded by ``FakeHost`` and a refusal's standard error is argparse's own; argparse's ``SystemExit``
is read as the run's exit code, so a refused option is an assertion and never an error of the row.

The framework root (issue #182 AC-2.1, AC-2.2, AC-3.1, AC-4.2; its design D1, D3 and D7): ``make_world`` given
``framework_root`` configures the world's CI clone, the steward's target, with the root record of that design's D1 in
its git directory, naming that path in the ``json.dumps`` form of its D2 (``write_root_record``). ``run_steward_main``
runs ``main`` from the working directory a row gives and, with ``with_config`` false, without ``--config``, so the
steward reads the file its default names; every run records each settings file ``load_settings`` is given and the
repository of each ``Git`` that ``make_host`` is given, and given ``roots_calls`` it wraps
``framework_settings.framework_roots`` in a counting stand-in, only after asserting that the accessor the steward
imported has it (``count_framework_roots``).

Run: ``python scripts/run_tests.py test/test_merge_steward.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import copy
import datetime as dt
import importlib.util
import inspect
import json
import ntpath
import os
import re
import shutil
import string
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple, Type

import hypothesis
import pytest
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("merge_steward", ROOT / "scripts" / "merge_steward.py")
assert _SPEC and _SPEC.loader
ms = importlib.util.module_from_spec(_SPEC)
sys.modules["merge_steward"] = ms
_SPEC.loader.exec_module(ms)

# Hooks off for every git call the tests make: a machine-wide hooks directory (a corporate scanner, a
# git-defender install) would otherwise run — or wait for input — on each commit and push of the fixtures.
NO_HOOKS = tempfile.mkdtemp(prefix="steward-test-nohooks-")
IDENTITY = [
    "-c",
    f"core.hooksPath={NO_HOOKS}",
    "-c",
    "user.name=test",
    "-c",
    "user.email=test@example.invalid",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "init.defaultBranch=main",
]


def git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *IDENTITY, *args],
        cwd=str(cwd),
        env=ms.isolated_git_env(),
        capture_output=True,
        text=True,
        check=False,
        stdin=subprocess.DEVNULL,
    )
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout.strip()


# ------------------------------------------------------------------------------------------- the settings

#: The project file `load_settings` is given, the legacy file the accessor reads beside it while that project file is
#: absent (issue #91, design D3 and D7), the namespace the steward reads and its steward prefix, written here.
PROJECT_FILE_NAME = "framework.json"
LEGACY_DELIVERY_FILE_NAME = "delivery.json"
DELIVERY_NAMESPACE = "delivery"
DELIVERY_STEWARD_MEMBER = "steward"
STEWARD_PREFIX = "delivery.steward."
#: The in-flight setting (issue #102, design D1): its name after `delivery.steward.` and its key, written here, and
#: the value every `World` pins while the steward knows the key (one batch in flight, today's queue; AC-4.1).
STEWARD_BATCHES_IN_FLIGHT = "batches_in_flight"
KEY_BATCHES_IN_FLIGHT_LITERAL = STEWARD_PREFIX + STEWARD_BATCHES_IN_FLIGHT
WORLD_BATCHES_IN_FLIGHT = 1
#: The settings accessor beside the steward, loaded by path and never registered in `sys.modules`, and the steward.
ACCESSOR_SCRIPT = ROOT / "scripts" / "framework_settings.py"
ACCESSOR_MODULE_NAME = "framework_settings_beside_the_steward_under_test"
MISSING_ACCESSOR = f"{ACCESSOR_SCRIPT} does not exist: the settings accessor framework_settings.py is not written yet"
STEWARD_SCRIPT = ROOT / "scripts" / "merge_steward.py"
#: The two forms of the delivery settings: the `delivery` object of a `framework.json`, or a legacy `delivery.json`
#: beside an absent `framework.json`.
FORM_FRAMEWORK = "framework-json"
FORM_LEGACY = "legacy-delivery-json"
#: Today's `merge_steward.STEWARD_DEFAULTS`, copied literally: the oracle the derived dict and the schema's
#: `delivery.steward.*` defaults are held to (AC-7.4). Issue #100 adds `overlap_exempt_paths`, last: the three paths
#: `.gitattributes` merges with `merge=union`, and not the docs map `docs/forLLMConsumption.md` (AC-1.2). Issue #102
#: adds `batches_in_flight`, last, at 2 (its AC-1.1, UB-6).
TODAYS_STEWARD_DEFAULTS: Dict[str, Any] = {
    "queue_label": "queue",
    "failed_label": "queue-failed",
    "conflict_label": "queue-conflict",
    "retried_label": "queue-retried",
    "hold_label": "do-not-merge",
    "rework_label": "needs-rework",
    "awaiting_label": "awaiting-verification",
    "verified_label": "verified",
    "verification_failed_label": "verification-failed",
    "closeout_label": "needs-closeout",
    "reverify_label": "reverify",
    "in_progress_label": "in-progress",
    "batch_size": 4,
    "parallel_trains": True,
    "train_prefix": "steward/train-",
    "require_pr_ci": True,
    "require_approval": False,
    "retry_culprit_once": True,
    "ci_workflow": "ci.yml",
    "deploy_workflow": "",
    "steward_workflow": "merge-steward.yml",
    "dispatch_grace_minutes": 10,
    "train_timeout_minutes": 240,
    "git_user_name": "merge-steward",
    "git_user_email": "merge-steward@noreply.invalid",
    "github_api": "",
    "gitlab_url": "",
    "gitlab_project": "",
    "cookie_file": "",
    "status_label": "delivery-status",
    "landing_grace_minutes": 3,
    "reference_keywords": ["refs", "references"],
    "overlap_exempt_paths": ["docs/findings-ledger.md", "docs/lessons-learned.md", "docs/archive/*.md"],
    STEWARD_BATCHES_IN_FLIGHT: 2,
}


def write_settings(*, directory: Path, form: str, delivery: Dict[str, Any]) -> Path:
    """The project file `load_settings` is given for the delivery object `delivery` in `form`. In the framework form
    `delivery` is the `delivery` object of `directory/framework.json`; in the legacy form it is all of
    `directory/delivery.json`, and the `framework.json` returned beside it does not exist."""
    directory.mkdir(parents=True, exist_ok=True)
    project = directory / PROJECT_FILE_NAME
    if form == FORM_FRAMEWORK:
        project.write_text(json.dumps({DELIVERY_NAMESPACE: delivery}), encoding="utf-8")
        return project
    assert form == FORM_LEGACY, f"unknown settings form {form!r}"
    (directory / LEGACY_DELIVERY_FILE_NAME).write_text(json.dumps(delivery), encoding="utf-8")
    assert not project.exists(), f"{project} exists: the legacy form needs the project file absent"
    return project


def typed(*, values: Dict[str, Any]) -> Dict[str, Tuple[str, Any]]:
    """Each value with its type's name, so that `True` and `1`, or `"2"` and `2`, never compare equal."""
    return {key: (type(value).__name__, value) for key, value in values.items()}


def load_accessor() -> ModuleType:
    """The settings accessor beside the steward, loaded by path afresh and not registered in `sys.modules`."""
    assert ACCESSOR_SCRIPT.exists(), MISSING_ACCESSOR
    spec = importlib.util.spec_from_file_location(name=ACCESSOR_MODULE_NAME, location=ACCESSOR_SCRIPT)
    assert spec is not None and spec.loader is not None, f"{ACCESSOR_SCRIPT} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    return module


# -------------------------------------------------------------------------------------- the comment marker

#: The comment marker and the separator before it, written here: the marked text a test expects is the test's own,
#: never computed by the code under test.
COMMENT_MARKER_LITERAL = "<!-- software-factory-framework -->"
MARKER_SEPARATOR_LITERAL = "\n\n"


def literal_marked(text: str) -> str:
    """The marked text of `text` as requirements.md fixes it: `text`, a blank line, then the comment marker."""
    return text + MARKER_SEPARATOR_LITERAL + COMMENT_MARKER_LITERAL


def steward_marked(text: str) -> str:
    """The steward's own marked text of `text` (`ms.marked_text`, which the comment marker adds to the steward)."""
    assert hasattr(ms, "marked_text"), "merge_steward.marked_text is missing: the steward does not mark its comments"
    return str(ms.marked_text(text=text))


# ------------------------------------------------------------------------------------------- the fake host

#: The call `FakeHost.pr_remove_label` records for each removal it makes, with `(number, label)` (issue #102 P2).
CALL_REMOVE_LABEL = "remove-label"
#: The `FakeHost.fail_once` key that makes `trigger_deploy` raise, as `issue_comment` and `pr_remove_label` raise on
#: theirs (issue #102 design D9: a deploy dispatch that raises leaves the tick's landings to the next tick).
FAIL_TRIGGER_DEPLOY = "trigger_deploy"


class FakeHost:
    """An in-memory tracker over a real bare origin: a PR is MERGED when its head is reachable from main."""

    def __init__(self, origin: Path) -> None:
        self.origin = origin
        self.prs: Dict[int, Dict[str, Any]] = {}
        self.issues: Dict[int, Any] = {}
        self.assignees: Dict[int, List[str]] = {}
        self.pr_comments: Dict[int, List[str]] = {}
        self.train_ci: Dict[str, str] = {}
        self.calls: List[Tuple[str, object]] = []
        self.fail_once: Dict[str, int] = {}  # method name -> how many of its next calls raise a 5xx

    def _maybe_fail(self, name: str) -> None:
        if self.fail_once.get(name, 0) > 0:
            self.fail_once[name] -= 1
            raise ms.HostError(f"{name}: 502 (injected)", 502)

    # test set-up
    def add_pr(
        self,
        number: int,
        head: str,
        files: Sequence[str],
        body: str = "",
        ci: str = "success",
        labels: Sequence[str] = ("queue",),
        enqueued_at: str = "",
        draft: bool = False,
        base: str = "main",
    ) -> None:
        pr = ms.PullRequest(
            number=number,
            title=f"Change {number}",
            head_sha=head,
            base_ref=base,
            draft=draft,
            body=body,
            url=f"https://host/pr/{number}",
            labels=list(labels),
            enqueued_at=enqueued_at or f"2026-10-26T10:{number:02d}:00Z",
        )
        self.prs[number] = {"pr": pr, "files": list(files), "ci": ci, "approved": True, "closed": False, "merge": None}
        self.pr_comments[number] = []

    def add_issue(self, number: int, body: str = "", labels: Sequence[str] = (), comments: Sequence[str] = ()) -> None:
        stored = [self.stored_comment(text=text) for text in comments]
        self.issues[number] = ms.Issue(number=number, state="open", body=body, labels=list(labels), comments=stored)
        self.assignees[number] = ["worker"]

    def stored_comment(self, text: str) -> str:
        """The text this tracker keeps for a comment posted, seeded or appended as `text`: the text as given."""
        return text

    def labels_of(self, number: int) -> List[str]:
        return list(self.prs[number]["pr"].labels)

    # HostAPI
    def queued_prs(self, label: str) -> List[Any]:
        return [
            copy.deepcopy(entry["pr"])
            for number, entry in sorted(self.prs.items())
            if self.pr_state(number) == "open" and label in entry["pr"].labels
        ]

    def pr(self, number: int) -> Any:
        return copy.deepcopy(self.prs[number]["pr"])

    def pr_state(self, number: int) -> str:
        if number not in self.prs:
            raise ms.HostError(f"PR {number}: 404", 404)
        entry = self.prs[number]
        head = entry["pr"].head_sha
        merged = subprocess.run(
            ["git", *IDENTITY, "merge-base", "--is-ancestor", head, "main"],
            cwd=str(self.origin),
            env=ms.isolated_git_env(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
        )
        if merged.returncode == 0:
            return "merged"
        return "closed" if entry["closed"] else "open"

    def merge_commit(self, number: int) -> Optional[str]:
        return self.prs[number]["merge"]

    def pr_files(self, number: int) -> List[str]:
        return list(self.prs[number]["files"])

    def head_ci(self, pr: Any) -> str:
        return str(self.prs[pr.number]["ci"])

    def pr_approved(self, pr: Any) -> bool:
        return bool(self.prs[pr.number]["approved"])

    def pr_head_refspec(self, number: int) -> str:
        return f"+refs/heads/pr-{number}:refs/steward/pr/{number}"

    def pr_add_labels(self, number: int, labels: Sequence[str]) -> None:
        pr = self.prs[number]["pr"]
        for label in labels:
            if label not in pr.labels:
                pr.labels.append(label)

    def pr_remove_label(self, number: int, label: str) -> None:
        """Removes `label` from PR `number` and records the call as `("remove-label", (number, label))`, as the CI
        dispatch records `("ci", branch)`; a removal made to fail (`fail_once`) records nothing."""
        self._maybe_fail(name="pr_remove_label")
        self.calls.append((CALL_REMOVE_LABEL, (number, label)))
        pr = self.prs[number]["pr"]
        if label in pr.labels:
            pr.labels.remove(label)

    def pr_comment(self, number: int, text: str) -> None:
        self.pr_comments[number].append(self.stored_comment(text=text))

    def pr_comment_texts(self, number: int) -> List[str]:
        return list(self.pr_comments[number])

    def pr_close(self, number: int) -> None:
        self.prs[number]["closed"] = True

    def issue(self, number: int) -> Any:
        if number not in self.issues:
            raise ms.HostError(f"issue {number}: 404", 404)
        return copy.deepcopy(self.issues[number])

    def issues_with_label(self, label: str) -> List[int]:
        return sorted(n for n, i in self.issues.items() if i.state == "open" and label in i.labels)

    def issues_with_label_any_state(self, label: str) -> List[int]:
        return sorted(n for n, i in self.issues.items() if label in i.labels)

    def issue_create(self, title: str, body: str, labels: Sequence[str]) -> int:
        number = 9000 + len(self.issues)
        self.issues[number] = ms.Issue(number, "open", body, list(labels), [])
        self.assignees[number] = []
        self.calls.append(("create", title))
        return number

    def issue_add_labels(self, number: int, labels: Sequence[str]) -> None:
        for label in labels:
            if label not in self.issues[number].labels:
                self.issues[number].labels.append(label)

    def issue_remove_label(self, number: int, label: str) -> None:
        if label in self.issues[number].labels:
            self.issues[number].labels.remove(label)

    def issue_comment(self, number: int, text: str) -> None:
        self._maybe_fail("issue_comment")
        self.issues[number].comments.append(self.stored_comment(text=text))

    def issue_set_body(self, number: int, body: str) -> None:
        self.issues[number].body = body

    def issue_close(self, number: int) -> None:
        self._maybe_fail("issue_close")
        self.issues[number].state = "closed"

    def issue_release_claim(self, number: int, in_progress_label: str) -> None:
        self.issue_remove_label(number, in_progress_label)
        self.assignees[number] = []

    def trigger_ci(self, branch: str) -> None:
        self.calls.append(("ci", branch))

    def ci_state(self, branch: str, sha: str) -> Tuple[str, str]:
        return self.train_ci.get(branch, "pending"), f"https://ci/{branch}"

    def trigger_deploy(self, sha: str) -> None:
        """Records the deploy of `sha` as `("deploy", sha)`; a dispatch made to fail (`fail_once`) records nothing."""
        self._maybe_fail(name=FAIL_TRIGGER_DEPLOY)
        self.calls.append(("deploy", sha))

    def redeploy(self, sha: str) -> None:
        self.calls.append(("deploy", sha))

    def trigger_tick(self) -> None:
        self._maybe_fail("trigger_tick")
        self.calls.append(("tick", None))

    def deploy_conclusion(self, pipeline: str, jobs: Sequence[str]) -> str:
        return "none"


class MarkingHost(FakeHost):
    """A tracker whose every comment carries the comment marker, as a forge keeps the comments the steward and the
    wrappers post since issue #97: it stores the steward's marked text of each posted, seeded or appended comment."""

    def stored_comment(self, text: str) -> str:
        return steward_marked(text=text)


# ------------------------------------------------------------------------------------------------ fixtures


def build_seed(base: Path) -> Path:
    """origin (bare, one commit on main) + a developer clone + the CI clone, built ONCE per test session: on a
    loaded host one git process costs seconds, and every World copies these trees instead of re-running git."""
    origin = base / "origin.git"
    git(base, "init", "--bare", "-b", "main", origin.as_posix())
    dev = base / "dev"
    git(base, "clone", origin.as_posix(), dev.as_posix())
    for name in ("a.txt", "b.txt", "c.txt", "shared.txt"):
        (dev / name).write_text(f"{name} line 1\nline 2\nline 3\n", encoding="utf-8")
    git(dev, "-c", "core.autocrlf=false", "add", ".")
    git(dev, "commit", "-m", "initial")
    git(dev, "push", "origin", "main")
    git(base, "clone", origin.as_posix(), (base / "ci").as_posix())
    return base


#: The train branches on the origin, and the `for-each-ref` format that reads each one's short name, commit SHA and
#: commit message in one git call: fields separated by NUL, each record ended by \x01 (issue #102).
TRAIN_REF_PREFIX = "refs/heads/steward/"
TRAIN_RECORD_FORMAT = "--format=%(refname:short)%00%(objectname)%00%(contents)%01"
TRAIN_FIELD_SEPARATOR = "\x00"
TRAIN_RECORD_SEPARATOR = "\x01"
RECORD_LEADING_NEWLINE = "\n"


@dataclass(frozen=True)
class TrainCommit:
    """One train branch in flight on the origin: its batch id and index, its commit's SHA and message (issue #102)."""

    branch: str
    batch: str
    index: int
    sha: str
    message: str

    def trailer(self, *, name: str) -> str:
        """The value of the one trailer line `name` (e.g. `Steward-Base:`) of the train's commit."""
        lines = [line for line in self.message.splitlines() if line.startswith(name)]
        assert len(lines) == 1, f"{self.branch} carries no single {name} trailer: {self.message}"
        return lines[0][len(name) :].strip()

    @property
    def solo(self) -> bool:
        """The train's commit carries the `Steward-Solo` trailer (issue #100 design D4)."""
        return any(line.startswith(SOLO_TRAILER_LITERAL) for line in self.message.splitlines())


@dataclass(frozen=True)
class TrainSeen:
    """A train in flight as `World.snapshot` read it before a tick: its commit, its `Steward-Base` and the CI state the
    host reported for it."""

    commit: TrainCommit
    base: str
    state: str


@dataclass(frozen=True)
class Snapshot:
    """What `World.snapshot` reads before a tick (issue #102 P1 to P3): the trunk, the trains in flight by branch, each
    PR's labels and comments, each issue's labels and comments, and how many calls the host had recorded."""

    trunk: str
    trains: Dict[str, TrainSeen]
    pr_labels: Dict[int, List[str]]
    pr_comments: Dict[int, List[str]]
    issue_labels: Dict[int, List[str]]
    issue_comments: Dict[int, List[str]]
    call_count: int


def ordinary_batches(*, commits: Dict[str, TrainCommit]) -> Dict[str, Dict[int, TrainCommit]]:
    """The trains of `commits` by batch id, then by index, leaving out every batch a solo train is in."""
    batches: Dict[str, Dict[int, TrainCommit]] = {}
    for commit in commits.values():
        batches.setdefault(commit.batch, {})[commit.index] = commit
    return {batch: trains for batch, trains in batches.items() if not any(train.solo for train in trains.values())}


def stack_chain(*, batches: Dict[str, Dict[int, TrainCommit]]) -> List[str]:
    """The ids of `batches`, bottom-up by their `Steward-Base` chain: the bottom batch's base is the last train of no
    other batch, each batch above is built on the last train of the one below; every batch is on that one chain."""
    last = {batch: trains[max(trains)].sha for batch, trains in batches.items()}
    base = {batch: trains[min(trains)].trailer(name=BASE_TRAILER_LITERAL) for batch, trains in batches.items()}
    chain = [batch for batch in sorted(batches) if base[batch] not in last.values()]
    assert len(chain) <= 1, f"more than one ordinary batch in flight starts a stack: {chain} (bases {base})"
    while chain:
        above = sorted(batch for batch in batches if base[batch] == last[chain[-1]])
        assert len(above) <= 1, f"more than one ordinary batch is built on the last train of {chain[-1]}: {above}"
        if not above or above[0] in chain:
            break
        chain += above
    assert len(chain) == len(batches), f"an ordinary batch in flight is on no stack: {sorted(batches)}, chain {chain}"
    return chain


class World:
    """origin (bare) + a developer clone that makes PR branches + the CI clone the steward runs in, with the tracker
    `host_class` builds (`FakeHost`, or `MarkingHost` for the comment marker) and the steward's settings read from the
    `delivery` object of the world's `framework.json`: `retry_culprit_once` false, and `batches_in_flight` 1 while the
    steward knows the key (issue #102), each unless `steward_settings` sets it. It reads the trains in flight by batch
    (`batches`), the ordinary batches bottom-up by their `Steward-Base` chain (`stack`), and a snapshot of the trunk,
    the trains and the tracker before a tick (`snapshot`)."""

    def __init__(
        self,
        tmp: Path,
        seed: Path,
        steward_settings: Optional[Dict[str, object]] = None,
        verification: str = "watcher",
        host_class: Type[FakeHost] = FakeHost,
    ) -> None:
        self.tmp = tmp
        tmp.mkdir(parents=True, exist_ok=True)
        for name in ("origin.git", "dev", "ci"):
            shutil.copytree(seed / name, tmp / name)
        for name in ("dev", "ci"):
            config = tmp / name / ".git" / "config"
            text = config.read_text(encoding="utf-8")
            config.write_text(text.replace((seed / "origin.git").as_posix(), (tmp / "origin.git").as_posix()), "utf-8")
        self.origin = tmp / "origin.git"
        self.dev = tmp / "dev"
        self.ci = tmp / "ci"
        delivery: Dict[str, Any] = {"merge": "steward", "verification": verification, "trunk": "main", "host": "github"}
        pinned: Dict[str, Any] = {RETRY_CULPRIT_ONCE: False}
        if STEWARD_BATCHES_IN_FLIGHT in ms.STEWARD_DEFAULTS:
            pinned[STEWARD_BATCHES_IN_FLIGHT] = WORLD_BATCHES_IN_FLIGHT
        delivery[DELIVERY_STEWARD_MEMBER] = {**pinned, **(steward_settings or {})}
        self.settings = ms.load_settings(path=write_settings(directory=tmp, form=FORM_FRAMEWORK, delivery=delivery))
        self.host = host_class(origin=self.origin)
        self.git = ms.Git(self.ci, "merge-steward", "steward@example.invalid")

    def close(self) -> None:
        self.git.close()

    def pr(
        self, number: int, path: str, text: str, body: str = "", base_ref: str = "main", message: str = "", **kw: Any
    ) -> str:
        """A PR branch `pr-<n>` off `base_ref` that rewrites `path`; returns its head SHA."""
        return self.pr_with_files(
            number=number, files={path: text}, body=body, base_ref=base_ref, message=message, **kw
        )

    def pr_with_files(
        self,
        number: int,
        files: Dict[str, str],
        body: str = "",
        base_ref: str = "main",
        message: str = "",
        **kw: Any,
    ) -> str:
        """A PR branch `pr-<n>` off `base_ref` whose one commit rewrites each path of `files` with its text (a path in
        a directory the branch lacks creates it); the PR changes those paths. Returns its head SHA."""
        git(self.dev, "fetch", "origin")
        git(self.dev, "checkout", "-B", f"pr-{number}", f"origin/{base_ref}")
        self.write_files(files=files)
        git(self.dev, "add", *files)
        git(self.dev, "commit", "-m", message or f"change {number}")
        git(self.dev, "push", "-f", "origin", f"pr-{number}")
        head = git(self.dev, "rev-parse", "HEAD")
        self.host.add_pr(number=number, head=head, files=list(files), body=body or f"Refs #{100 + number}", **kw)
        if 100 + number not in self.host.issues:
            self.host.add_issue(number=100 + number, labels=["in-progress"])
        return head

    def write_files(self, files: Dict[str, str]) -> None:
        """Each path of `files` in the developer clone, holding its text."""
        for path, text in files.items():
            target = self.dev / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(data=text, encoding="utf-8")

    def amend_pr(self, number: int, path: str, text: str) -> str:
        """A follow-up commit on PR `number` (an author push after its train was built); returns the new head."""
        git(self.dev, "checkout", f"pr-{number}")
        (self.dev / path).write_text(text, encoding="utf-8")
        git(self.dev, "add", path)
        git(self.dev, "commit", "-m", f"follow-up on {number}")
        git(self.dev, "push", "origin", f"pr-{number}")
        head = git(self.dev, "rev-parse", "HEAD")
        self.host.prs[number]["pr"].head_sha = head
        return head

    def push_main(self, path: str, text: str) -> str:
        return self.push_main_with_files(files={path: text})

    def push_main_with_files(self, files: Dict[str, str]) -> str:
        """A direct push to the trunk whose one commit rewrites each path of `files` with its text; returns it."""
        git(self.dev, "fetch", "origin")
        git(self.dev, "checkout", "-B", "main", "origin/main")
        self.write_files(files=files)
        git(self.dev, "add", *files)
        git(self.dev, "commit", "-m", "a direct push")
        git(self.dev, "push", "origin", "main")
        return git(self.dev, "rev-parse", "HEAD")

    def main(self) -> str:
        return git(self.origin, "rev-parse", "main")

    def trains(self) -> Dict[int, str]:
        out = git(self.origin, "for-each-ref", "--format=%(refname:short)", "refs/heads/steward/")
        return {int(name.rsplit("-", 1)[1]): name for name in out.split() if name}

    def set_trains(self, *states: str) -> None:
        for index, branch in self.trains().items():
            self.host.train_ci[branch] = states[index - 1]

    def batches(self) -> Dict[str, Dict[int, str]]:
        """The train branches in flight by batch id, then by train index: a batch and the solo train beside it are
        two batches, each with its own train 1 (issue #100)."""
        out = git(self.origin, "for-each-ref", "--format=%(refname:short)", "refs/heads/steward/")
        found: Dict[str, Dict[int, str]] = {}
        for name in out.split():
            batch, index = batch_and_index(branch=name)
            found.setdefault(batch, {})[index] = name
        return found

    def message(self, branch: str) -> str:
        """The commit message of the train `branch` on the origin."""
        return git(self.origin, "log", "-1", "--format=%B", branch)

    def trailer(self, branch: str, name: str) -> str:
        """The value of the one trailer line `name` (e.g. `Steward-PRs:`) of the train `branch`'s commit."""
        message = self.message(branch=branch)
        lines = [line for line in message.splitlines() if line.startswith(name)]
        assert len(lines) == 1, f"{branch} carries no single {name} trailer: {message}"
        return lines[0][len(name) :].strip()

    def solo_branches(self) -> List[str]:
        """The train branches in flight whose commit carries the `Steward-Solo` trailer (design D4)."""
        return sorted(
            branch
            for trains in self.batches().values()
            for branch in trains.values()
            if any(line.startswith(SOLO_TRAILER_LITERAL) for line in self.message(branch=branch).splitlines())
        )

    def solo_branch(self) -> str:
        """The one solo train in flight."""
        found = self.solo_branches()
        assert len(found) == 1, (
            f"no single train in flight carries a {SOLO_TRAILER_LITERAL} trailer ({found}): no solo train was built "
            "beside the batch (design D4, D5)"
        )
        return found[0]

    def batch_trains(self) -> Dict[int, str]:
        """The trains of the ordinary batch in flight, by index (none: empty): every batch but the solo train's, read
        from `stack` (issue #102), which holds one batch while one ordinary batch is in flight."""
        stack = self.stack()
        assert len(stack) <= 1, f"more than one ordinary batch is in flight: {stack}"
        return stack[0] if stack else {}

    def train_commits(self) -> Dict[str, TrainCommit]:
        """Every train branch in flight on the origin, by branch, with its batch id, index, SHA and commit message,
        read in one git call (issue #102)."""
        out = git(self.origin, "for-each-ref", TRAIN_RECORD_FORMAT, TRAIN_REF_PREFIX)
        found: Dict[str, TrainCommit] = {}
        for record in out.split(sep=TRAIN_RECORD_SEPARATOR):
            if not record.strip():
                continue
            branch, sha, message = record.lstrip(RECORD_LEADING_NEWLINE).split(sep=TRAIN_FIELD_SEPARATOR, maxsplit=2)
            batch, index = batch_and_index(branch=branch)
            found[branch] = TrainCommit(branch=branch, batch=batch, index=index, sha=sha, message=message)
        return found

    def stack(self) -> List[Dict[int, str]]:
        """The ordinary batches in flight, bottom-up by their `Steward-Base` chain, each by train index to branch: the
        test's own reading of the trailers, not `Steward._stack` (issue #102). The bottom batch is built on the trunk
        (or on a trunk since moved), each batch above on the last train of the one below; none: empty."""
        batches = ordinary_batches(commits=self.train_commits())
        return [
            {index: commit.branch for index, commit in sorted(batches[batch].items())}
            for batch in stack_chain(batches=batches)
        ]

    def set_train(self, branch: str, state: str) -> None:
        """The CI state the host reports for the train `branch`."""
        self.host.train_ci[branch] = state

    def set_batch(self, trains: Dict[int, str], *states: str) -> None:
        """The CI state the host reports for each train of one batch, `trains` by index: train k gets `states[k-1]`."""
        for index, branch in trains.items():
            self.host.train_ci[branch] = states[index - 1]

    def snapshot(self) -> Snapshot:
        """The trunk, each train in flight with its `Steward-Base` and the CI state the host reports for it, every
        PR's labels and comments, every issue's labels and comments, and how many calls the host has recorded: read
        before a tick, for P1 to P3 (issue #102)."""
        trains = {
            branch: TrainSeen(
                commit=commit,
                base=commit.trailer(name=BASE_TRAILER_LITERAL),
                state=self.host.ci_state(branch=branch, sha=commit.sha)[0],
            )
            for branch, commit in self.train_commits().items()
        }
        return Snapshot(
            trunk=self.main(),
            trains=trains,
            pr_labels={number: self.host.labels_of(number=number) for number in self.host.prs},
            pr_comments={number: list(texts) for number, texts in self.host.pr_comments.items()},
            issue_labels={number: list(issue.labels) for number, issue in self.host.issues.items()},
            issue_comments={number: list(issue.comments) for number, issue in self.host.issues.items()},
            call_count=len(self.host.calls),
        )

    def tick(self, dry_run: bool = False) -> Any:
        report = ms.Report(dry_run=dry_run)
        ms.Steward(self.settings, self.git, self.host, report, "https://ci/steward-run").tick()
        return report

    def verdict(self, sha: str, conclusion: str) -> Any:
        report = ms.Report()
        ms.Steward(self.settings, self.git, self.host, report).verdict(sha, conclusion, "https://ci/deploy", "dev")
        return report


@pytest.fixture(scope="session")
def seed(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_seed(tmp_path_factory.mktemp("seed"))


@pytest.fixture
def world(request: pytest.FixtureRequest, tmp_path: Path, seed: Path):
    instance = World(tmp=tmp_path / "w", seed=seed, host_class=getattr(request, "param", FakeHost))
    yield instance
    instance.close()


@pytest.fixture
def make_world(request: pytest.FixtureRequest, tmp_path: Path, seed: Path):
    made: List[World] = []
    host_class = getattr(request, "param", FakeHost)

    def factory(*, framework_root: Optional[Path] = None, **kwargs: object) -> World:
        """A `World` in a directory of its own. Given `framework_root`, its CI clone, the steward's target, is
        configured: its git directory holds the root record of issue #182 naming that path (`write_root_record`)."""
        kwargs.setdefault("host_class", host_class)
        instance = World(tmp_path / f"w{len(made)}", seed, **kwargs)  # type: ignore[arg-type]
        made.append(instance)
        if framework_root is not None:
            write_root_record(checkout=instance.ci, root=framework_root)
        return instance

    yield factory
    for instance in made:
        instance.close()


#: The scenarios that read comments back run on both trackers, their assertions unchanged: `FakeHost` keeps each
#: comment as given, `MarkingHost` as its marked text (AC-3.3, UB-5). `world` and `make_world` take the class.
HOST_CLASSES = [FakeHost, MarkingHost]
HOST_IDS = ["FakeHost", "MarkingHost"]
ON_BOTH_HOSTS = pytest.mark.parametrize(argnames="world", argvalues=HOST_CLASSES, indirect=True, ids=HOST_IDS)
MADE_ON_BOTH_HOSTS = pytest.mark.parametrize(argnames="make_world", argvalues=HOST_CLASSES, indirect=True, ids=HOST_IDS)


# ---------------------------------------------------------------------------------------------- the queue


@ON_BOTH_HOSTS
def test_a_green_train_lands_by_fast_forward_and_hands_the_issue_to_the_watcher(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    trains = world.trains()
    assert list(trains) == [1], "one queued PR builds one train"
    assert ("ci", trains[1]) in world.host.calls, "the train's CI is started"
    before = world.main()
    world.set_trains("success")
    world.tick()
    landed = world.main()
    assert landed != before
    assert git(world.origin, "merge-base", "--is-ancestor", world.host.prs[1]["pr"].head_sha, "main") == ""
    assert world.trains() == {}, "the train branches are deleted after the landing"
    assert "queue" not in world.host.labels_of(1)
    assert any(f"merge-steward: landed {landed}" in c for c in world.host.pr_comments[1])
    issue = world.host.issues[101]
    assert any(f"merge-steward: landed {landed}" in c for c in issue.comments)
    assert "awaiting-verification" in issue.labels
    assert issue.state == "open", "landing never closes the issue: the deploy check does"
    assert ("deploy", landed) in world.host.calls


def test_the_landed_commit_is_exactly_the_tested_train(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    tested = git(world.origin, "rev-parse", world.trains()[1])
    world.set_trains("success")
    world.tick()
    assert world.main() == tested


@ON_BOTH_HOSTS
def test_a_red_train_drops_only_its_culprit(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.pr(2, "b.txt", "b changed\n")
    world.tick()
    assert sorted(world.trains()) == [1, 2], "two disjoint PRs build two cumulative trains"
    first = git(world.origin, "rev-parse", world.trains()[1])
    world.set_trains("success", "failure")
    world.tick()
    assert world.main() == first, "the green prefix lands without the culprit"
    assert "queue-failed" in world.host.labels_of(2) and "queue" not in world.host.labels_of(2)
    culprit_issue = world.host.issues[102]
    assert "needs-rework" in culprit_issue.labels
    assert "in-progress" not in culprit_issue.labels and world.host.assignees[102] == [], "the claim is released"
    assert "awaiting-verification" in world.host.issues[101].labels


def test_a_red_first_train_lands_nothing(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.pr(2, "b.txt", "b changed\n")
    before = world.main()
    world.tick()
    world.set_trains("failure", "failure")
    world.tick()
    assert world.main() == before
    assert "queue-failed" in world.host.labels_of(1)
    assert "queue" in world.host.labels_of(2), "a PR behind the culprit stays queued"


@MADE_ON_BOTH_HOSTS
def test_retry_once_requeues_a_first_failure_then_drops_the_second(make_world) -> None:
    world = make_world(steward_settings={"retry_culprit_once": True})
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    world.set_trains("failure")
    world.tick()
    assert "queue" in world.host.labels_of(1) and "queue-retried" in world.host.labels_of(1)
    world.set_trains("failure")  # the retry built a fresh train in the same tick
    world.tick()
    assert "queue-failed" in world.host.labels_of(1) and "queue" not in world.host.labels_of(1)
    assert "queue-retried" not in world.host.labels_of(1), "a PR that leaves the queue gets a fresh retry later"


def test_a_conflicting_pr_is_dropped_and_the_batch_continues(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.pr(2, "c.txt", "c from the PR\n")
    world.push_main("c.txt", "c from the trunk\n")
    world.tick()
    assert list(world.trains()) == [1], "only the clean PR is in the batch"
    assert "queue-conflict" in world.host.labels_of(2)
    assert any("c.txt" in c for c in world.host.pr_comments[2])
    assert "needs-rework" in world.host.issues[102].labels


@pytest.mark.parametrize(
    ("kwargs", "label", "why"),
    [
        ({"ci": "failure"}, "queue-failed", "red"),
        ({"draft": True}, "queue-failed", "draft"),
        ({"body": "Closes #101"}, "queue-failed", "Refs #101"),
    ],
)
def test_an_ineligible_pr_leaves_the_queue_with_the_reason(world: World, kwargs, label, why) -> None:
    world.pr(1, "a.txt", "a changed\n", **kwargs)
    world.tick()
    assert world.trains() == {}
    assert label in world.host.labels_of(1) and "queue" not in world.host.labels_of(1)
    assert any(why in c for c in world.host.pr_comments[1])


def test_a_pr_on_another_base_is_refused(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n", base="release")
    world.tick()
    assert "queue-failed" in world.host.labels_of(1)


@pytest.mark.parametrize("kwargs", [{"ci": "pending"}, {"ci": "none"}, {"labels": ("queue", "do-not-merge")}])
def test_a_pr_that_is_not_ready_waits_in_the_queue(world: World, kwargs) -> None:
    world.pr(1, "a.txt", "a changed\n", **kwargs)
    world.tick()
    assert world.trains() == {}
    assert "queue" in world.host.labels_of(1) and "queue-failed" not in world.host.labels_of(1)


def test_a_moved_trunk_lands_nothing_and_rebuilds(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    old_trains = world.trains()
    world.set_trains("success")
    pushed = world.push_main("b.txt", "someone pushed past the gate\n")
    world.tick()
    assert git(world.origin, "merge-base", "--is-ancestor", pushed, "main") == ""
    assert world.main() == pushed, "nothing landed on top of the unexpected push"
    rebuilt = world.trains()
    assert rebuilt and rebuilt != old_trains, "the batch is rebuilt on the new trunk in the same tick"
    assert "queue" in world.host.labels_of(1)


def test_a_batch_in_flight_blocks_the_next_plan(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    world.pr(2, "b.txt", "b changed\n")
    before = world.trains()
    world.tick()  # train 1 still pending
    assert world.trains() == before
    assert world.main() == git(world.origin, "rev-parse", "main")


def test_overlapping_footprints_go_to_separate_batches(world: World) -> None:
    world.pr(1, "shared.txt", "line one changed\nline 2\nline 3\n")
    world.pr(2, "shared.txt", "line 1\nline 2\nline three changed\n")
    world.tick()
    assert list(world.trains()) == [1]
    assert "queue" in world.host.labels_of(2), "the overlapping PR waits for the next batch"


# ------------------------------------------------------------------------------------ the exempt set (#100)

#: The steward's names this change adds, written here: the setting's name after `delivery.steward.` and its key, and
#: the matching function (design D1).
OVERLAP_EXEMPT_PATHS = "overlap_exempt_paths"
KEY_OVERLAP_EXEMPT_PATHS_LITERAL = STEWARD_PREFIX + OVERLAP_EXEMPT_PATHS
OVERLAP_EXEMPT_FUNCTION = "overlap_exempt"
#: The separator of an entry's parts and the wildcard that matches one whole part.
PATH_SEPARATOR_LITERAL = "/"
STAR = "*"
#: `os.path`'s case folding, which `fnmatch.fnmatch` applies and `fnmatch.fnmatchcase` does not; patched to Windows'
#: `ntpath.normcase` for the case example, so a matcher that folds case fails it on every host.
ATTRIBUTE_NORMCASE = "normcase"
#: The shared files of the rows: `.gitattributes`, the attribute that merges a path with git's union driver, the
#: ledger, a second union-merged file, the head both files start with on the trunk, and the row each PR appends.
GITATTRIBUTES_PATH = ".gitattributes"
UNION_ATTRIBUTE = "merge=union"
LEDGER_PATH = "docs/findings-ledger.md"
NOTES_PATH = "docs/notes.md"
SHARED_FILE_HEAD = "# Shared file\n\n| Date | Subject | Finding |\n|---|---|---|\n"
ROW_ONE = "| 2026-12-24 | first | the row the first PR appends |\n"
ROW_TWO = "| 2026-12-24 | second | the row the second PR appends |\n"
#: An entry the steward takes, listed before each refused one, so a refusal must name the entry at fault.
ACCEPTED_ENTRY = "docs/findings-ledger.md"
#: The trailer that lists a train's PRs, the labels and the host's PR state the rows read.
STEWARD_PRS_TRAILER = "Steward-PRs:"
QUEUE_LABEL = "queue"
CI_SUCCESS = "success"
PR_MERGED = "merged"
#: The bounds of AC-1.1's property: examples, the most parts of a drawn path, and the characters of a part (no
#: wildcard, no separator, no backslash).
PROPERTY_EXAMPLES = 200
MAX_PATH_PARTS = 5
MAX_PART_SIZE = 12
SAFE_PART_ALPHABET = string.ascii_letters + string.digits + "._-"
PATH_PARTS = st.lists(
    elements=st.text(alphabet=SAFE_PART_ALPHABET, min_size=1, max_size=MAX_PART_SIZE),
    min_size=1,
    max_size=MAX_PATH_PARTS,
)


def require_overlap_exempt() -> None:
    """The matching function of the exempt set exists (design D1), so a row may call it."""
    assert hasattr(ms, OVERLAP_EXEMPT_FUNCTION), (
        f"merge_steward.{OVERLAP_EXEMPT_FUNCTION} is missing: no exempt set is matched (design D1)"
    )


def require_exempt_setting() -> None:
    """The steward knows the exempt set's key, so a configuration may write it (tasks.md Conventions)."""
    assert OVERLAP_EXEMPT_PATHS in ms.STEWARD_DEFAULTS, (
        f"merge_steward.STEWARD_DEFAULTS has no {OVERLAP_EXEMPT_PATHS}: {KEY_OVERLAP_EXEMPT_PATHS_LITERAL} is no "
        "steward setting yet (design D1)"
    )


def union_merged_trunk(*, world: World, paths: Sequence[str]) -> str:
    """A trunk push of a `.gitattributes` that union-merges each of `paths`, and of each of them holding the shared
    head; returns the trunk."""
    attributes = "".join(f"{path} {UNION_ATTRIBUTE}\n" for path in paths)
    files = {GITATTRIBUTES_PATH: attributes, **{path: SHARED_FILE_HEAD for path in paths}}
    return world.push_main_with_files(files=files)


def appended(*, row: str) -> str:
    """A shared file as a PR leaves it: the trunk's head with `row` appended."""
    return SHARED_FILE_HEAD + row


def trains_prs(*, world: World) -> List[str]:
    """The PRs each train in flight lists in its `Steward-PRs` trailer, in train order (one batch in flight)."""
    listed: List[str] = []
    for _index, branch in sorted(world.trains().items()):
        message = git(world.origin, "log", "-1", "--format=%B", branch)
        lines = [line for line in message.splitlines() if line.startswith(STEWARD_PRS_TRAILER)]
        assert len(lines) == 1, f"{branch} carries no single {STEWARD_PRS_TRAILER} trailer: {message}"
        listed.append(lines[0][len(STEWARD_PRS_TRAILER) :].strip())
    return listed


def quoted_spellings(*, entry: str) -> Tuple[str, ...]:
    """The ways a message names `entry` quoted: Python's repr, JSON, and the entry between quotes or backticks (an
    empty entry is visible only quoted)."""
    return (repr(entry), json.dumps(obj=entry), f"'{entry}'", f'"{entry}"', f"`{entry}`")


#: AC-1.1's examples: (the entry, the path, whether the entry matches it, whether `os.path.normcase` is Windows').
EXEMPT_EXAMPLES = [
    pytest.param("docs/archive/*.md", "docs/archive/2026-12.md", True, False, id="a-star-within-its-part"),
    pytest.param("docs/archive/*.md", "docs/archive/incidents/a.md", False, False, id="a-star-never-crosses-a-slash"),
    pytest.param("docs/archive/*.md", "vendor/docs/archive/a.md", False, False, id="anchored-at-the-root"),
    pytest.param("docs/findings-ledger.md", "docs/findings-ledger.md", True, False, id="the-path-itself"),
    pytest.param("docs/findings-ledger.md", "docs/Findings-Ledger.md", False, False, id="case-sensitive"),
    pytest.param(
        "docs/findings-ledger.md", "docs/Findings-Ledger.md", False, True, id="case-sensitive-under-ntpath-normcase"
    ),
    pytest.param("docs/?.md", "docs/a.md", True, False, id="a-question-mark-is-one-character"),
    pytest.param("docs/?.md", "docs/ab.md", False, False, id="a-question-mark-is-not-two"),
    pytest.param("docs/[ab].md", "docs/b.md", True, False, id="a-set-member"),
    pytest.param("docs/[ab].md", "docs/c.md", False, False, id="not-a-set-member"),
]


@pytest.mark.parametrize(argnames=("entry", "path", "matches", "windows_normcase"), argvalues=EXEMPT_EXAMPLES)
def test_exempt_patterns_match_part_by_part(
    entry: str, path: str, matches: bool, windows_normcase: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An entry matches a path from the repository root part by part, each `/`-separated part with the wildcards
    `*`, `?` and `[...]` and case-sensitively, so only a path of as many parts (AC-1.1); the case example holds also
    while `os.path.normcase` folds case as on Windows."""
    require_overlap_exempt()
    if windows_normcase:
        monkeypatch.setattr(target=os.path, name=ATTRIBUTE_NORMCASE, value=ntpath.normcase)
    found = ms.overlap_exempt(path=path, patterns=[entry])
    assert found is matches, f"overlap_exempt({path!r}, [{entry!r}]) is {found!r}, not {matches!r}"


def test_an_exempt_pattern_matches_paths_of_its_shape() -> None:
    """For any path of safe parts (AC-1.1): the path itself as entry matches, so does the path with any one part
    replaced by `*`, and an entry of another part count never matches, even one of stars only; no entry, no match."""
    require_overlap_exempt()

    @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(parts=PATH_PARTS)
    def the_shape_property(parts: List[str]) -> None:
        path = PATH_SEPARATOR_LITERAL.join(parts)
        assert ms.overlap_exempt(path=path, patterns=[path]) is True, f"{path!r} does not match itself"
        assert ms.overlap_exempt(path=path, patterns=[]) is False, f"{path!r} matches an empty exempt set"
        for index in range(len(parts)):
            starred = PATH_SEPARATOR_LITERAL.join(parts[:index] + [STAR] + parts[index + 1 :])
            assert ms.overlap_exempt(path=path, patterns=[starred]) is True, f"{starred!r} does not match {path!r}"
        others = [PATH_SEPARATOR_LITERAL.join([STAR] * count) for count in range(1, MAX_PATH_PARTS + 2)]
        others = [entry for entry in others if entry.count(PATH_SEPARATOR_LITERAL) + 1 != len(parts)]
        others += [path + PATH_SEPARATOR_LITERAL + STAR, STAR + PATH_SEPARATOR_LITERAL + path]
        for entry in others:
            assert ms.overlap_exempt(path=path, patterns=[entry]) is False, f"{entry!r} matches {path!r}"
        assert ms.overlap_exempt(path=path, patterns=[*others, path]) is True, f"{path!r} is not found among others"

    the_shape_property()


def test_an_append_only_file_is_not_overlap(world: World) -> None:
    """Two PRs whose only common file is the union-merged ledger share one batch of two trains; both land, and the
    trunk's ledger holds the row of each (AC-1.3, AC-4.3)."""
    union_merged_trunk(world=world, paths=[LEDGER_PATH])
    world.pr_with_files(number=1, files={"a.txt": "a changed\n", LEDGER_PATH: appended(row=ROW_ONE)})
    world.pr_with_files(number=2, files={"b.txt": "b changed\n", LEDGER_PATH: appended(row=ROW_TWO)})
    world.tick()
    assert trains_prs(world=world) == ["#1", "#1 #2"], "a change to the exempt ledger deferred the second PR"
    tested = git(world.origin, "rev-parse", world.trains()[2])
    world.set_trains(CI_SUCCESS, CI_SUCCESS)
    world.tick()
    assert world.main() == tested, "the trunk is not the batch's second train"
    for number in (1, 2):
        assert world.host.pr_state(number=number) == PR_MERGED, f"PR #{number} did not land"
        assert QUEUE_LABEL not in world.host.labels_of(number=number), f"PR #{number} is still queued"
    ledger = git(world.origin, "show", f"main:{LEDGER_PATH}")
    for row in (ROW_ONE, ROW_TWO):
        assert row.strip() in ledger, f"the trunk's {LEDGER_PATH} lacks {row.strip()!r}: {ledger}"


def test_a_pr_changing_only_exempt_files_joins_the_batch(world: World) -> None:
    """A PR whose every changed file is exempt joins a batch that has room, whatever the PRs chosen before it change
    (AC-1.4)."""
    union_merged_trunk(world=world, paths=[LEDGER_PATH])
    world.pr_with_files(number=1, files={"a.txt": "a changed\n", LEDGER_PATH: appended(row=ROW_ONE)})
    world.pr_with_files(number=2, files={LEDGER_PATH: appended(row=ROW_TWO)})
    world.tick()
    assert trains_prs(world=world) == ["#1", "#1 #2"], "a PR that changes only the exempt ledger was deferred"


#: AC-1.5's refused entries, by case id: an empty part (an empty entry, a leading or a trailing `/`, `//`), a `\` and
#: `**`.
REFUSED_EXEMPT_ENTRIES: List[Tuple[str, str]] = [
    ("empty", ""),
    ("a-leading-slash", "/docs/x.md"),
    ("a-trailing-slash", "docs/"),
    ("two-slashes", "docs//x.md"),
    ("a-backslash", "docs\\x.md"),
    ("two-stars", "docs/**/x.md"),
]
REFUSED_EXEMPT_CASES = [
    pytest.param(form, entry, id=f"{form}-{case}")
    for form in (FORM_FRAMEWORK, FORM_LEGACY)
    for case, entry in REFUSED_EXEMPT_ENTRIES
]


@pytest.mark.parametrize(argnames=("form", "entry"), argvalues=REFUSED_EXEMPT_CASES)
def test_a_refused_exempt_entry_is_a_configuration_error(tmp_path: Path, form: str, entry: str) -> None:
    """An exempt entry with an empty part, a `\\` or `**` is refused by `load_settings` with a configuration error
    naming the key and the entry (AC-1.5), in both forms of the delivery settings."""
    require_exempt_setting()
    delivery = {"steward": {OVERLAP_EXEMPT_PATHS: [ACCEPTED_ENTRY, entry]}}
    project = write_settings(directory=tmp_path, form=form, delivery=delivery)
    with pytest.raises(expected_exception=ms.ConfigError) as refused:
        ms.load_settings(path=project)
    message = str(refused.value)
    assert KEY_OVERLAP_EXEMPT_PATHS_LITERAL in message, f"the refusal does not name the key: {message}"
    spellings = quoted_spellings(entry=entry)
    assert any(spelling in message for spelling in spellings), f"the refusal does not name {entry!r}: {message}"


#: A bare-string exempt set with no `/` in it: iterated as a list, none of its characters holds an empty part, a `\`
#: or `**`, so only the list-of-strings refusal can refuse it (design D1).
BARE_STRING_EXEMPT_SET = "CHANGELOG.md"
#: Exempt sets that are no list of strings (design D1), by case id: a bare string, and a list holding a number.
NO_LIST_EXEMPT_VALUES: List[Tuple[str, Any]] = [
    ("a-bare-string", BARE_STRING_EXEMPT_SET),
    ("a-list-holding-a-number", [ACCEPTED_ENTRY, 7]),
]
#: How each form refuses an exempt set that is no list of strings: the accessor judges a `framework.json` value by the
#: key's schema kind before the steward reads it; a legacy `delivery.json` value reaches the steward's own check as
#: held (`_refuse_exempt_paths`).
ACCESSOR_LIST_REFUSAL = "must be string-list"
STEWARD_LIST_REFUSAL = "must be a list of paths"
NO_LIST_REFUSALS = {FORM_FRAMEWORK: ACCESSOR_LIST_REFUSAL, FORM_LEGACY: STEWARD_LIST_REFUSAL}
NO_LIST_EXEMPT_CASES = [
    pytest.param(form, value, id=f"{form}-{case}")
    for form in (FORM_FRAMEWORK, FORM_LEGACY)
    for case, value in NO_LIST_EXEMPT_VALUES
]


def load_refusal(*, project: Path) -> Optional[Exception]:
    """What `load_settings` raises for the project file `project`, whatever its type; None when it loads. A row that
    holds a refusal to `ConfigError` and its text fails on its assertion, not on another exception escaping."""
    try:
        ms.load_settings(path=project)
    except Exception as error:  # every type: an escaping AttributeError is a missing refusal, asserted by the caller
        return error
    return None


@pytest.mark.parametrize(argnames=("form", "value"), argvalues=NO_LIST_EXEMPT_CASES)
def test_an_exempt_set_that_is_no_list_of_strings_is_a_configuration_error(
    tmp_path: Path, form: str, value: Any
) -> None:
    """An exempt set that is no list of strings is refused by `load_settings` with a configuration error naming the
    key and saying it must be a list (design D1), in both forms: a legacy `delivery.json` value reaches the steward's
    own check as held, and its refusal says it must be a list of paths."""
    require_exempt_setting()
    project = write_settings(directory=tmp_path, form=form, delivery={"steward": {OVERLAP_EXEMPT_PATHS: value}})
    refused = load_refusal(project=project)
    assert isinstance(refused, ms.ConfigError), f"{value!r} is not refused as a configuration error: {refused!r}"
    message = str(refused)
    assert KEY_OVERLAP_EXEMPT_PATHS_LITERAL in message, f"the refusal of {value!r} does not name the key: {message}"
    expected = NO_LIST_REFUSALS[form]
    assert expected in message, f"the refusal of {value!r} does not say the key {expected}: {message}"


def test_the_exempt_set_is_the_configured_one(make_world) -> None:
    """The setting, not `.gitattributes`, is the exempt set: with `["docs/notes.md"]` PRs overlapping only on it
    share a batch while one overlapping only on the union-merged ledger is deferred; with `[]` every changed file
    counts, the ledger included (AC-1.6)."""
    require_exempt_setting()
    configured = make_world(steward_settings={OVERLAP_EXEMPT_PATHS: [NOTES_PATH]})
    union_merged_trunk(world=configured, paths=[NOTES_PATH, LEDGER_PATH])
    configured.pr_with_files(number=1, files={"a.txt": "a changed\n", NOTES_PATH: appended(row=ROW_ONE)})
    configured.pr_with_files(number=2, files={"b.txt": "b changed\n", NOTES_PATH: appended(row=ROW_TWO)})
    configured.pr_with_files(number=3, files={"c.txt": "c changed\n", LEDGER_PATH: appended(row=ROW_ONE)})
    configured.pr_with_files(number=4, files={"shared.txt": "shared changed\n", LEDGER_PATH: appended(row=ROW_TWO)})
    configured.tick()
    assert trains_prs(world=configured) == ["#1", "#1 #2", "#1 #2 #3"], "the configured exempt set is not the one used"
    assert QUEUE_LABEL in configured.host.labels_of(number=4), "the PR overlapping on the ledger left the queue"
    empty = make_world(steward_settings={OVERLAP_EXEMPT_PATHS: []})
    union_merged_trunk(world=empty, paths=[LEDGER_PATH])
    empty.pr_with_files(number=1, files={"a.txt": "a changed\n", LEDGER_PATH: appended(row=ROW_ONE)})
    empty.pr_with_files(number=2, files={"b.txt": "b changed\n", LEDGER_PATH: appended(row=ROW_TWO)})
    empty.tick()
    assert trains_prs(world=empty) == ["#1"], "with an empty exempt set the ledger overlap did not defer"
    assert QUEUE_LABEL in empty.host.labels_of(number=2), "the deferred PR left the queue"


# ------------------------------------------------------------------------------------ the solo retry (#100)

#: The trailer this change adds to a solo train's commit (design D4), and the one naming the commit it was built on.
SOLO_TRAILER_LITERAL = "Steward-Solo:"
BASE_TRAILER_LITERAL = "Steward-Base:"
#: The separator of a train branch's batch id and index: `<train_prefix><batch>-<index>`.
TRAIN_INDEX_SEPARATOR = "-"
#: The labels the rows read, beside `QUEUE_LABEL` and `IN_PROGRESS_LABEL`.
RETRIED_LABEL = "queue-retried"
FAILED_LABEL = "queue-failed"
CONFLICT_LABEL = "queue-conflict"
HOLD_LABEL = "do-not-merge"
REWORK_LABEL = "needs-rework"
AWAITING_LABEL = "awaiting-verification"
#: The train CI states the rows set, beside `CI_SUCCESS`; the fake host reports an unset train `pending`.
CI_FAILURE = "failure"
CI_CANCELLED = "cancelled"
CI_MISSING = "missing"
CI_PENDING = "pending"
#: The fake host's run link of a train, and the calls it records: a train's CI started, a deploy, a tick dispatched.
CI_LINK = "https://ci/{branch}"
CALL_CI = "ci"
CALL_DEPLOY = "deploy"
CALL_TICK: Tuple[str, None] = ("tick", None)
#: The fake host's methods a row makes fail once (`FakeHost.fail_once`).
FAIL_PR_REMOVE_LABEL = "pr_remove_label"
FAIL_ISSUE_COMMENT = "issue_comment"
#: The phrases of the steward's texts the rows read (design D6, D7): the retry comment, the two reasons of a failed
#: solo retry (red, and could not run), and the comment of a solo retry that passed on a moved trunk.
RETRY_ALONE_PHRASE = "alone in its own train beside the next batch"
RED_SOLO_REASON = "CI failed on its solo retry"
ERRORED_SOLO_REASON = "its solo retry train could not run CI to a result"
SOLO_PASSED_PHRASE = "its solo retry passed"
#: The comment marks (design D4): the solo-passed mark with the solo train's SHA, its start, and the culprit mark.
SOLO_PASSED_MARK_LITERAL = "<!-- merge-steward-solo-passed:{sha} -->"
SOLO_PASSED_MARK_START = "<!-- merge-steward-solo-passed:"
CULPRIT_MARK_LITERAL = "<!-- merge-steward-culprit:{sha} -->"
#: The record lines: a PR's return on its issue, a landing, and a dequeue with its reason.
LEFT_THE_QUEUE_LINE = "merge-steward: PR #{number} left the queue — "
LANDED_LINE = "merge-steward: landed {sha}"
LANDED_PREFIX = "merge-steward: landed"
DEQUEUED_LINE = "merge-steward: dequeued — {reason}"
DEQUEUE_REASON = "the author withdrew it to rework the change"
#: `Train`'s attribute that tells a solo train from a batch train (design D4).
TRAIN_SOLO_ATTRIBUTE = "solo"
#: The settings the rows set, and how far past a train's build the clock is set in the waits row, in dispatch
#: graces: past one, short of two (a `missing` run is dispatched again after one grace and is an error after two).
RETRY_CULPRIT_ONCE = "retry_culprit_once"
LANDING_GRACE_MINUTES = "landing_grace_minutes"
DISPATCH_GRACE_MINUTES = "dispatch_grace_minutes"
PARALLEL_TRAINS = "parallel_trains"
GRACE_FRACTION = 1.5
SECONDS_PER_MINUTE = 60
#: The members of `status --json` the status row reads, and the state of a PR the queue would take.
STATUS_FIELD_TRUNK = "trunk"
STATUS_FIELD_QUEUE = "queue"
STATUS_FIELD_BATCHES = "batches"
STATUS_FIELD_PR = "pr"
STATUS_FIELD_STATE = "state"
STATUS_FIELD_TRAIN = "train"
STATUS_FIELD_BRANCH = "branch"
STATUS_FIELD_PRS = "prs"
STATUS_FIELD_CI = "ci"
ELIGIBLE = "eligible"
#: The file each PR of a red first round changes, PR n the n-th.
OWN_FILES = ("a.txt", "b.txt", "c.txt")
#: A failed solo train's CI state and the reason its drop names: red, or could not run CI to a result (design D7).
SOLO_FAILURES = [
    pytest.param(CI_FAILURE, RED_SOLO_REASON, id="red"),
    pytest.param(CI_CANCELLED, ERRORED_SOLO_REASON, id="cancelled"),
]


def batch_and_index(*, branch: str) -> Tuple[str, int]:
    """The batch id and the train index of the train branch `branch`."""
    _prefix, batch, index = branch.rsplit(sep=TRAIN_INDEX_SEPARATOR, maxsplit=2)
    return batch, int(index)


def listed_prs(*, world: World, branches: Dict[int, str]) -> List[str]:
    """The PRs each train of `branches` lists in its `Steward-PRs` trailer, in train order."""
    return [world.trailer(branch=branch, name=STEWARD_PRS_TRAILER) for _index, branch in sorted(branches.items())]


def failed_once(*, world: World, count: int) -> None:
    """PRs 1 to `count`, each changing its own file, in one batch whose every train goes red; the tick that judges it
    keeps the culprit PR 1 queued on its retry (`retry_culprit_once` true) and plans the next round."""
    for number in range(1, count + 1):
        world.pr(number=number, path=OWN_FILES[number - 1], text=f"change {number}\n")
    world.tick()
    world.set_trains(*[CI_FAILURE] * count)
    world.tick()


def solo_beside_a_batch(*, world: World) -> Tuple[str, Dict[int, str]]:
    """PR 1 queued on its retry and PR 2 queued plain, planned by one tick: the solo branch of PR 1 and the trains of
    the batch of PR 2 beside it."""
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.pr(number=2, path="b.txt", text="b changed\n")
    world.tick()
    solo = world.solo_branch()
    batch = world.batch_trains()
    assert listed_prs(world=world, branches=batch) == ["#2"], "the batch beside the solo train is not PR 2's alone"
    return solo, batch


def on_its_retry(*, world: World, number: int) -> bool:
    """PR `number` is queued on its retry: it carries the queue label and the retried label, and no return label."""
    labels = world.host.labels_of(number=number)
    return QUEUE_LABEL in labels and RETRIED_LABEL in labels and FAILED_LABEL not in labels


def dropped(*, world: World, number: int) -> bool:
    """PR `number` left the queue as a failure: it carries the failed label and neither queue label."""
    labels = world.host.labels_of(number=number)
    return FAILED_LABEL in labels and QUEUE_LABEL not in labels and RETRIED_LABEL not in labels


def test_a_failed_pr_is_retried_alone_beside_the_next_batch(make_world: Callable[..., World]) -> None:
    """PRs 1, 2 and 3 all red: the culprit PR 1 stays queued, gains the retried label and a comment that it is retried
    alone in its own train beside the next batch (AC-2.1); the same tick plans a batch of PRs 2 and 3 only and, beside
    it, a solo train of PR 1 alone on the trunk, which `trains_in_flight` reads as solo (AC-2.2, design D4)."""
    world = make_world(steward_settings={RETRY_CULPRIT_ONCE: True})
    failed_once(world=world, count=3)
    assert on_its_retry(world=world, number=1), f"the culprit is not on its retry: {world.host.labels_of(number=1)}"
    comments = world.host.pr_comments[1]
    assert any(RETRY_ALONE_PHRASE in text for text in comments), f"no retry comment says {RETRY_ALONE_PHRASE!r}"
    solo = world.solo_branch()
    assert world.trailer(branch=solo, name=STEWARD_PRS_TRAILER) == "#1", "the solo train holds more than PR 1"
    assert world.trailer(branch=solo, name=SOLO_TRAILER_LITERAL) == "#1", "the solo trailer does not name PR 1"
    assert world.trailer(branch=solo, name=BASE_TRAILER_LITERAL) == world.main(), "the solo train is not on the trunk"
    assert (CALL_CI, solo) in world.host.calls, "the solo train's CI is not started"
    batch = world.batch_trains()
    assert listed_prs(world=world, branches=batch) == ["#2", "#2 #3"], "the PR on its retry is in the ordinary batch"
    steward = steward_of(world=world)
    steward.fetch()
    read = {train.branch: train for trains in steward.trains_in_flight().values() for train in trains}
    assert all(hasattr(train, TRAIN_SOLO_ATTRIBUTE) for train in read.values()), "merge_steward.Train has no solo"
    solo_flags = {branch: train.solo for branch, train in read.items()}
    assert solo_flags == {solo: True, **{branch: False for branch in batch.values()}}, solo_flags


#: AC-2.3's cases: the extra labels of PR 1, the PR whose solo train is built, and the retried PR that waits.
ONE_SOLO_CASES = [
    pytest.param((), 1, 2, id="the-earliest-retried-pr"),
    pytest.param((HOLD_LABEL,), 2, 1, id="the-earliest-on-hold"),
]


@pytest.mark.parametrize(argnames=("first_extra", "solo_pr", "waiting_pr"), argvalues=ONE_SOLO_CASES)
def test_one_solo_retry_per_round(world: World, first_extra: Tuple[str, ...], solo_pr: int, waiting_pr: int) -> None:
    """PRs 1 and 2 on their retry and PR 3 plain: one solo train, the earliest-queued eligible retried PR's, beside a
    batch of PR 3; the other retried PR is in no train and keeps its labels (AC-2.3). With PR 1 on hold too, the solo
    train is PR 2's."""
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL, *first_extra))
    world.pr(number=2, path="b.txt", text="b changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.pr(number=3, path="c.txt", text="c changed\n")
    world.tick()
    solo = world.solo_branch()
    assert world.trailer(branch=solo, name=STEWARD_PRS_TRAILER) == f"#{solo_pr}", f"the solo train is not #{solo_pr}'s"
    assert listed_prs(world=world, branches=world.batch_trains()) == ["#3"], "the batch beside it is not PR 3's alone"
    for trains in world.batches().values():
        for branch in trains.values():
            listed = world.trailer(branch=branch, name=STEWARD_PRS_TRAILER).split()
            assert f"#{waiting_pr}" not in listed, f"{branch} holds PR #{waiting_pr}, a second PR on its retry"
    assert on_its_retry(world=world, number=waiting_pr), f"PR #{waiting_pr} lost its place on its retry"


def test_a_retried_pr_past_a_full_batch_gets_its_solo_train(make_world: Callable[..., World]) -> None:
    """A batch of one (`parallel_trains` false); PRs 1 and 2 plain and PR 3 on its retry, queued in that order: PR 1
    fills the batch, and the scan goes on past it only to find PR 3, whose solo train is built beside that batch
    (AC-2.2, design D5); PR 2, an ordinary PR past the full batch, is in no train and stays queued."""
    world = make_world(steward_settings={PARALLEL_TRAINS: False})
    world.pr(number=1, path="a.txt", text="a changed\n")
    world.pr(number=2, path="b.txt", text="b changed\n")
    world.pr(number=3, path="c.txt", text="c changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.tick()
    assert listed_prs(world=world, branches=world.batch_trains()) == ["#1"], "the full batch is not PR 1's alone"
    solo = world.solo_branch()
    assert world.trailer(branch=solo, name=SOLO_TRAILER_LITERAL) == "#3", "the solo train does not name PR 3"
    assert world.trailer(branch=solo, name=STEWARD_PRS_TRAILER) == "#3", "the solo train holds more than PR 3"
    for trains in world.batches().values():
        for branch in trains.values():
            listed = world.trailer(branch=branch, name=STEWARD_PRS_TRAILER).split()
            assert "#2" not in listed, f"{branch} holds PR #2, an ordinary PR past the full batch"
    labels = world.host.labels_of(number=2)
    assert QUEUE_LABEL in labels and FAILED_LABEL not in labels, f"PR #2 left the queue: {labels}"
    assert on_its_retry(world=world, number=3), f"PR #3 left its retry: {world.host.labels_of(number=3)}"


def _a_retried_pr_with_red_pr_ci(*, world: World) -> None:
    """Refused: `queue-failed`, both queue labels gone, its issue returned."""
    world.pr(number=1, path="a.txt", text="a changed\n", ci=CI_FAILURE, labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.tick()
    assert dropped(world=world, number=1), f"a red PR on its retry is not refused: {world.host.labels_of(number=1)}"
    issue = world.host.issues[101]
    assert REWORK_LABEL in issue.labels and IN_PROGRESS_LABEL not in issue.labels, "its issue is not returned"
    assert world.trains() == {}, "a refused PR is built"


def _a_retried_pr_on_hold(*, world: World) -> None:
    """Waits, on its retry still."""
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL, HOLD_LABEL))
    world.tick()
    assert on_its_retry(world=world, number=1), f"a held PR on its retry left it: {world.host.labels_of(number=1)}"
    assert world.trains() == {}, "a PR on hold is built"


def _a_retried_pr_depending_on_an_earlier_pr(*, world: World) -> None:
    """PR 2 on its retry depends on the ordinary PR 1, queued earlier: PR 1's batch is built, PR 2 waits."""
    world.pr(number=1, path="a.txt", text="a changed\n")
    depending = "Refs #102\nDepends-on: #1"
    world.pr(number=2, path="b.txt", text="b changed\n", body=depending, labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.tick()
    assert trains_prs(world=world) == ["#1"], "a PR on its retry counted a batch PR ahead of it"
    assert on_its_retry(world=world, number=2), f"the waiting PR left its retry: {world.host.labels_of(number=2)}"


def _a_retried_pr_conflicting_with_the_trunk(*, world: World) -> None:
    """Refused with `queue-conflict`, both queue labels gone."""
    world.pr(number=1, path="c.txt", text="c from the PR\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.push_main(path="c.txt", text="c from the trunk\n")
    world.tick()
    labels = world.host.labels_of(number=1)
    assert CONFLICT_LABEL in labels and QUEUE_LABEL not in labels and RETRIED_LABEL not in labels, labels
    assert world.trains() == {}, "a conflicting PR is built"


RETRIED_INELIGIBLE_CASES = [
    pytest.param(_a_retried_pr_with_red_pr_ci, id="red-pr-ci"),
    pytest.param(_a_retried_pr_on_hold, id="on-hold"),
    pytest.param(_a_retried_pr_depending_on_an_earlier_pr, id="depends-on-a-batch-pr"),
    pytest.param(_a_retried_pr_conflicting_with_the_trunk, id="conflicts-with-the-trunk"),
]


@pytest.mark.parametrize(argnames="case", argvalues=RETRIED_INELIGIBLE_CASES)
def test_a_retried_pr_must_be_eligible_for_its_solo_train(world: World, case: Callable[..., None]) -> None:
    """A PR on its retry passes `eligibility` with no PR counted ahead of it and the checks of `build` before its solo
    train is built, and is refused, left waiting or dropped exactly as a batch PR (AC-2.4): no solo train."""
    case(world=world)
    assert world.solo_branches() == [], "a solo train was built for a PR the queue would not take"


#: The solo train's CI state in the waits row, and how many times its CI is started by then: once at the build, and
#: once more for a run still missing past the dispatch grace.
SOLO_WAITS_CASES = [
    pytest.param(CI_SUCCESS, 1, id="green"),
    pytest.param(CI_FAILURE, 1, id="red"),
    pytest.param(CI_MISSING, 2, id="missing"),
]


class SteppingClock:
    """`merge_steward.utcnow` from `start` on, one second later at each reading. A frozen clock would hold a tick that
    builds twice in `_fresh_batch`'s wait for a new second for ever; this one lets that tick end, and the row fail."""

    def __init__(self, *, start: dt.datetime) -> None:
        self.start = start
        self.readings = 0

    def __call__(self) -> dt.datetime:
        moment = self.start + dt.timedelta(seconds=self.readings)
        self.readings += 1
        return moment


@pytest.mark.parametrize(argnames=("solo_state", "starts"), argvalues=SOLO_WAITS_CASES)
def test_a_solo_train_waits_for_the_batch_beside_it(
    world: World, solo_state: str, starts: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """While the batch beside it runs, a solo train is not judged, whatever its CI state (AC-2.5): the trunk, the solo
    branch and the PR on its retry stay, and no train is planned beside them; a run still missing past the dispatch
    grace is dispatched again. The clock is past one dispatch grace and, moving a second a reading, short of two."""
    trunk = world.main()
    solo, batch = solo_beside_a_batch(world=world)
    world.set_train(branch=solo, state=solo_state)
    grace = float(world.settings.steward[DISPATCH_GRACE_MINUTES])
    clock = SteppingClock(start=ms.utcnow() + dt.timedelta(minutes=GRACE_FRACTION * grace))
    monkeypatch.setattr(target=ms, name="utcnow", value=clock)
    world.tick()
    headroom = (2 - GRACE_FRACTION) * grace * SECONDS_PER_MINUTE
    assert clock.readings < headroom, f"the clock passed twice the dispatch grace: {clock.readings} readings"
    assert world.main() == trunk, "a solo train landed while the batch beside it ran"
    assert world.solo_branch() == solo, "the solo train was judged while the batch beside it ran"
    assert world.batch_trains() == batch, "the batch in flight changed"
    assert on_its_retry(world=world, number=1), f"the PR left its retry: {world.host.labels_of(number=1)}"
    assert world.host.calls.count((CALL_CI, solo)) == starts, f"the solo train's CI starts: {world.host.calls}"


def test_a_lone_solo_train_still_running_stays_in_flight(world: World) -> None:
    """A solo train with no batch beside it whose CI is still running at the next tick is in flight (AC-2.5, AC-2.7,
    AC-3.1; design D6, pending: in flight): the trunk and the solo branch stay, the PR keeps `queue` and
    `queue-retried` and gains no `queue-failed`, and its issue is not returned."""
    trunk = world.main()
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.tick()
    solo = world.solo_branch()
    assert world.batch_trains() == {}, "a batch was built beside the lone solo train"
    world.set_train(branch=solo, state=CI_PENDING)
    world.tick()
    assert world.main() == trunk, "a solo train still running moved the trunk"
    assert world.solo_branch() == solo, "a solo train still running was judged"
    labels = world.host.labels_of(number=1)
    assert on_its_retry(world=world, number=1), f"the PR left its retry while its train ran: {labels}"
    issue = world.host.issues[101]
    assert REWORK_LABEL not in issue.labels and IN_PROGRESS_LABEL in issue.labels, f"its issue: {issue.labels}"


def test_wait_landed_does_not_nudge_for_a_waiting_solo_train(make_world: Callable[..., World]) -> None:
    """`wait-landed` for the PR of a green solo train dispatches no tick while the batch beside it runs, and one tick
    once both have finished CI and no tick took them (AC-2.5, UB-8, design D9)."""
    world = make_world(steward_settings={LANDING_GRACE_MINUTES: 0})
    solo, batch = solo_beside_a_batch(world=world)
    world.set_train(branch=solo, state=CI_SUCCESS)
    code = steward_of(world=world).wait_landed(number=1, timeout_seconds=0.05, poll_seconds=0.01, eval_seconds=0)
    assert code == ms.EXIT_WAIT_TIMEOUT
    assert CALL_TICK not in world.host.calls, "a tick was dispatched for a solo train that waits for its batch"
    for branch in batch.values():
        world.set_train(branch=branch, state=CI_SUCCESS)
    code = steward_of(world=world).wait_landed(number=1, timeout_seconds=0.05, poll_seconds=0.01, eval_seconds=0)
    assert code == ms.EXIT_WAIT_TIMEOUT
    assert world.host.calls.count(CALL_TICK) == 1, "no single tick was dispatched once both trains finished"


@MADE_ON_BOTH_HOSTS
@pytest.mark.parametrize(argnames=("solo_state", "reason"), argvalues=SOLO_FAILURES)
def test_a_deterministic_culprit_leaves_the_queue_while_the_batch_lands(
    make_world: Callable[..., World], solo_state: str, reason: str
) -> None:
    """PRs 1, 2 and 3 red, then the batch of PRs 2 and 3 green and PR 1's solo train red or not run: the batch lands,
    judged first (AC-2.6); PR 1 leaves the queue whatever its labels (AC-3.1), with a comment naming its solo retry,
    the solo train's run link and the culprit mark, and its issue is returned with the same reason (AC-3.2, AC-4.1)."""
    world = make_world(steward_settings={RETRY_CULPRIT_ONCE: True})
    failed_once(world=world, count=3)
    solo = world.solo_branch()
    solo_sha = git(world.origin, "rev-parse", solo)
    batch = world.batch_trains()
    assert listed_prs(world=world, branches=batch) == ["#2", "#2 #3"], "the batch beside the solo train"
    last = git(world.origin, "rev-parse", batch[2])
    for branch in batch.values():
        world.set_train(branch=branch, state=CI_SUCCESS)
    world.set_train(branch=solo, state=solo_state)
    world.tick()
    assert world.main() == last, "the trunk is not the batch's last train"
    for number in (2, 3):
        assert world.host.pr_state(number=number) == PR_MERGED, f"PR #{number} did not land"
    assert dropped(world=world, number=1), f"the culprit is still queued: {world.host.labels_of(number=1)}"
    link = CI_LINK.format(branch=solo)
    mark = CULPRIT_MARK_LITERAL.format(sha=solo_sha)
    said = world.host.pr_comments[1]
    assert any(reason in text and link in text and mark in text for text in said), f"no drop comment: {said}"
    issue = world.host.issues[101]
    assert REWORK_LABEL in issue.labels and IN_PROGRESS_LABEL not in issue.labels, issue.labels
    assert world.host.assignees[101] == [], "the claim is not released"
    left = LEFT_THE_QUEUE_LINE.format(number=1)
    returned = [text for text in issue.comments if left in text and reason in text and link in text]
    assert len(returned) == 1, f"the issue's return does not name the solo retry and its run: {issue.comments}"
    assert world.trains() == {}, "a train is left in flight"


@MADE_ON_BOTH_HOSTS
def test_a_flaky_culprit_lands_from_its_solo_train(make_world: Callable[..., World]) -> None:
    """One PR red, then its solo train green on the unmoved trunk: the solo train lands by fast-forward with every
    record of a landing (AC-2.7, AC-4.2)."""
    world = make_world(steward_settings={RETRY_CULPRIT_ONCE: True})
    failed_once(world=world, count=1)
    solo = world.solo_branch()
    solo_sha = git(world.origin, "rev-parse", solo)
    world.set_train(branch=solo, state=CI_SUCCESS)
    world.tick()
    assert world.main() == solo_sha, "the trunk is not the solo train"
    landed = LANDED_LINE.format(sha=solo_sha)
    assert any(landed in text for text in world.host.pr_comments[1]), "the PR carries no landing line"
    labels = world.host.labels_of(number=1)
    assert QUEUE_LABEL not in labels and RETRIED_LABEL not in labels, f"a landed PR is still queued: {labels}"
    issue = world.host.issues[101]
    assert any(landed in text for text in issue.comments), "the issue carries no landing line"
    assert AWAITING_LABEL in issue.labels, "the issue is not handed to the watcher"
    assert (CALL_DEPLOY, solo_sha) in world.host.calls, "the landed solo train is not deployed"
    assert world.trains() == {}, "a train is left in flight"


@MADE_ON_BOTH_HOSTS
def test_a_flaky_culprit_beside_a_landing_batch_rejoins_the_queue(make_world: Callable[..., World]) -> None:
    """PRs 1 and 2 red, then the batch of PR 2 and the solo train of PR 1 both green: the batch lands (AC-2.6); PR 1,
    whose solo train the moved trunk cannot take, stays queued without its retry, with one solo-passed comment, and
    the same tick plans it into an ordinary batch at train 1, which lands green (AC-2.8, AC-4.2)."""
    world = make_world(steward_settings={RETRY_CULPRIT_ONCE: True})
    failed_once(world=world, count=2)
    solo = world.solo_branch()
    solo_sha = git(world.origin, "rev-parse", solo)
    batch = world.batch_trains()
    assert listed_prs(world=world, branches=batch) == ["#2"], "the batch beside the solo train is not PR 2's alone"
    landed_batch = git(world.origin, "rev-parse", batch[1])
    world.set_train(branch=batch[1], state=CI_SUCCESS)
    world.set_train(branch=solo, state=CI_SUCCESS)
    world.tick()
    assert world.main() == landed_batch, "the trunk is not the batch's train"
    assert world.host.pr_state(number=2) == PR_MERGED, "the batch PR did not land"
    labels = world.host.labels_of(number=1)
    assert QUEUE_LABEL in labels and RETRIED_LABEL not in labels and FAILED_LABEL not in labels, labels
    mark = SOLO_PASSED_MARK_LITERAL.format(sha=solo_sha)
    passed = [text for text in world.host.pr_comments[1] if mark in text]
    assert len(passed) == 1 and SOLO_PASSED_PHRASE in passed[0], f"no single solo-passed comment: {passed}"
    assert world.solo_branches() == [], "the passed solo train is still in flight"
    assert trains_prs(world=world) == ["#1"], "the PR is not planned into an ordinary batch at train 1"
    rebuilt = world.trains()[1]
    assert world.trailer(branch=rebuilt, name=BASE_TRAILER_LITERAL) == landed_batch, "not built on the new trunk"
    tested = git(world.origin, "rev-parse", rebuilt)
    world.set_trains(CI_SUCCESS)
    world.tick()
    assert world.main() == tested, "the PR's ordinary train did not land"
    assert world.host.pr_state(number=1) == PR_MERGED, "PR #1 did not land"


@MADE_ON_BOTH_HOSTS
def test_an_interrupted_solo_pass_comments_once(make_world: Callable[..., World]) -> None:
    """A green solo train on a moved trunk whose pass is interrupted (removing the retried label fails once): the tick
    raises and keeps the label and the train; the next tick leaves one solo-passed comment, no retried label and no
    solo train (AC-2.8, UB-5)."""
    world = make_world()
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.tick()
    solo = world.solo_branch()
    solo_sha = git(world.origin, "rev-parse", solo)
    world.push_main(path="b.txt", text="the trunk moved while the solo train ran\n")
    world.set_train(branch=solo, state=CI_SUCCESS)
    world.host.fail_once[FAIL_PR_REMOVE_LABEL] = 1
    with pytest.raises(expected_exception=ms.HostError):
        world.tick()
    assert world.solo_branch() == solo, "an interrupted pass did not keep the solo train for the next tick"
    assert RETRIED_LABEL in world.host.labels_of(number=1), "an interrupted pass lost the retried label"
    world.tick()
    mark = SOLO_PASSED_MARK_LITERAL.format(sha=solo_sha)
    assert sum(mark in text for text in world.host.pr_comments[1]) == 1, "the solo-passed comment is not written once"
    labels = world.host.labels_of(number=1)
    assert QUEUE_LABEL in labels and RETRIED_LABEL not in labels, f"the pass is not completed: {labels}"
    assert world.solo_branches() == [], "the passed solo train is still in flight"


@pytest.mark.parametrize(argnames=("solo_state", "reason"), argvalues=SOLO_FAILURES)
def test_a_failed_solo_retry_drops_the_pr_whatever_its_labels(
    make_world: Callable[..., World], solo_state: str, reason: str
) -> None:
    """With `retry_culprit_once` true, a solo train red or not run on a trunk that moved while it ran drops its PR even
    after the retried label was removed by hand (AC-3.1): `queue-failed`, neither queue label, the reason named."""
    world = make_world(steward_settings={RETRY_CULPRIT_ONCE: True})
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.tick()
    solo = world.solo_branch()
    world.push_main(path="b.txt", text="the trunk moved while the solo train ran\n")
    world.host.pr_remove_label(number=1, label=RETRIED_LABEL)
    world.set_train(branch=solo, state=solo_state)
    world.tick()
    assert dropped(world=world, number=1), f"a failed solo retry kept the PR queued: {world.host.labels_of(number=1)}"
    said = world.host.pr_comments[1]
    assert any(reason in text for text in said), f"no comment names {reason!r}: {said}"
    assert world.solo_branches() == [], "the failed solo train is still in flight"


@MADE_ON_BOTH_HOSTS
def test_an_interrupted_solo_landing_is_completed_by_the_next_tick(make_world: Callable[..., World]) -> None:
    """One PR red, then its solo train green while the issue's landing line fails once: the trunk is the solo train,
    which stays; the next tick writes each record once and no solo-passed comment (UB-5)."""
    world = make_world(steward_settings={RETRY_CULPRIT_ONCE: True})
    failed_once(world=world, count=1)
    solo = world.solo_branch()
    solo_sha = git(world.origin, "rev-parse", solo)
    world.set_train(branch=solo, state=CI_SUCCESS)
    world.host.fail_once[FAIL_ISSUE_COMMENT] = 1
    world.tick()
    assert world.main() == solo_sha, "the trunk is not the solo train"
    assert world.solo_branch() == solo, "an incomplete landing did not keep its train for the next tick"
    world.tick()
    landed = LANDED_LINE.format(sha=solo_sha)
    issue = world.host.issues[101]
    assert sum(landed in text for text in issue.comments) == 1, f"the issue's landing line: {issue.comments}"
    said = world.host.pr_comments[1]
    assert sum(LANDED_PREFIX in text for text in said) == 1, f"the PR's landing line: {said}"
    assert AWAITING_LABEL in issue.labels, "the issue is not handed to the watcher"
    assert not any(SOLO_PASSED_MARK_START in text for text in said), "a landed solo train was read as passed"
    assert world.trains() == {}, "a train is left in flight"
    assert (CALL_DEPLOY, solo_sha) in world.host.calls, "the landed solo train is not deployed"


def test_status_lists_a_batch_and_a_solo_train_in_flight(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    """`status --json` lists the queue and both batches in flight, the ordinary one and the solo train (UB-10)."""
    solo, batch = solo_beside_a_batch(world=world)
    capsys.readouterr()
    assert steward_of(world=world).status(as_json=True) == ms.EXIT_OK
    data = json.loads(s=capsys.readouterr().out)
    assert data[STATUS_FIELD_TRUNK] == world.main()
    queue = [(row[STATUS_FIELD_PR], row[STATUS_FIELD_STATE]) for row in data[STATUS_FIELD_QUEUE]]
    assert queue == [(1, ELIGIBLE), (2, ELIGIBLE)], data[STATUS_FIELD_QUEUE]
    listed = {
        batch_id: [
            (train[STATUS_FIELD_TRAIN], train[STATUS_FIELD_BRANCH], train[STATUS_FIELD_PRS], train[STATUS_FIELD_CI])
            for train in trains
        ]
        for batch_id, trains in data[STATUS_FIELD_BATCHES].items()
    }
    expected = {
        batch_and_index(branch=solo)[0]: [(1, solo, [1], CI_PENDING)],
        batch_and_index(branch=batch[1])[0]: [(1, batch[1], [2], CI_PENDING)],
    }
    assert listed == expected, data[STATUS_FIELD_BATCHES]


def test_dequeue_takes_the_pr_out_of_the_queue_with_the_reason(world: World) -> None:
    """`dequeue` removes the queue label and comments the reason; the next tick plans nothing (UB-10)."""
    world.pr(number=1, path="a.txt", text="a changed\n")
    assert steward_of(world=world).dequeue(number=1, reason=DEQUEUE_REASON) == ms.EXIT_OK
    assert QUEUE_LABEL not in world.host.labels_of(number=1), "the dequeued PR is still queued"
    line = DEQUEUED_LINE.format(reason=DEQUEUE_REASON)
    assert any(line in text for text in world.host.pr_comments[1]), f"no comment says {line!r}"
    world.tick()
    assert world.trains() == {}, "a dequeued PR was planned"


def test_depends_on_waits_for_the_dependency(world: World) -> None:
    world.pr(2, "b.txt", "b changed\n", body="Refs #102\nDepends-on: #3", enqueued_at="2026-10-26T09:00:00Z")
    world.pr(3, "a.txt", "a changed\n")
    world.tick()
    assert list(world.trains()) == [1]
    assert world.host.labels_of(2) == ["queue"], "the dependent PR is neither built nor dropped"
    world.set_trains("success")
    world.tick()
    assert list(world.trains()) == [1], "once its dependency landed it builds"


def test_serial_mode_tests_one_pr_at_a_time(make_world) -> None:
    world = make_world(steward_settings={"parallel_trains": False})
    world.pr(1, "a.txt", "a changed\n")
    world.pr(2, "b.txt", "b changed\n")
    world.tick()
    assert list(world.trains()) == [1]


@ON_BOTH_HOSTS
def test_a_mention_is_not_a_reference(world: World) -> None:
    world.host.add_issue(142, labels=["in-progress"])
    world.pr(1, "a.txt", "a changed\n", body="Refs #101\nRelated to #142, part of #142")
    world.tick()
    world.set_trains("success")
    world.tick()
    sha = world.main()
    world.verdict(sha, "success")
    assert world.host.issues[142].state == "open" and world.host.issues[142].comments == []
    assert world.host.issues[142].labels == ["in-progress"], "a mentioned issue keeps its claim and gets no verdict"
    assert world.host.issues[101].state == "closed"


@ON_BOTH_HOSTS
def test_a_refs_list_reaches_every_issue(world: World) -> None:
    world.host.add_issue(150, labels=["in-progress"])
    world.pr(1, "a.txt", "a changed\n", body="Refs #101, #150")
    world.tick()
    world.set_trains("success")
    world.tick()
    for number in (101, 150):
        assert any(f"merge-steward: landed {world.main()}" in c for c in world.host.issues[number].comments)


def test_the_train_commit_carries_no_pr_title(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.host.prs[1]["pr"].title = "Fix #101: the crash"
    world.tick()
    message = git(world.origin, "log", "-1", "--format=%B", world.trains()[1])
    assert "Fix #101" not in message and "Steward-PR: #1" in message


def test_a_commit_message_that_closes_an_issue_is_refused(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n", message="Fix #101: the crash")
    world.tick()
    assert world.trains() == {} and "queue-failed" in world.host.labels_of(1)
    assert any("commit message" in c and "Fix #101" in c for c in world.host.pr_comments[1])


def test_a_pr_whose_head_moved_after_its_train_is_not_landed(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    before = world.main()
    world.tick()
    world.amend_pr(1, "a.txt", "a changed again, untested\n")
    world.set_trains("success")
    world.tick()
    assert world.main() == before, "the trunk never takes a PR whose head is not the commit its train tested"
    assert world.host.pr_state(1) == "open" and "queue" in world.host.labels_of(1)
    assert not any("landed" in c for c in world.host.pr_comments[1])


def _take_it_out_of_the_queue(*, host: FakeHost, number: int) -> None:
    host.pr_remove_label(number=number, label=QUEUE_LABEL)


def _put_it_on_hold(*, host: FakeHost, number: int) -> None:
    host.pr_add_labels(number=number, labels=[HOLD_LABEL])


#: What happens to PR 2 while its train runs: it leaves the queue, or it is put on hold (UB-4).
WHILE_ITS_TRAIN_RAN = [
    pytest.param(_take_it_out_of_the_queue, id="dequeued"),
    pytest.param(_put_it_on_hold, id="put-on-hold"),
]


@pytest.mark.parametrize(argnames="meanwhile", argvalues=WHILE_ITS_TRAIN_RAN)
def test_a_pr_dequeued_while_its_train_ran_is_not_landed(world: World, meanwhile: Callable[..., None]) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.pr(2, "b.txt", "b changed\n")
    world.tick()
    first = git(world.origin, "rev-parse", world.trains()[1])
    meanwhile(host=world.host, number=2)
    world.set_trains("success", "success")
    world.tick()
    assert world.main() == first, "only the prefix before the dequeued PR lands"
    assert world.host.pr_state(2) == "open" and "queue-failed" not in world.host.labels_of(2)


@ON_BOTH_HOSTS
def test_an_interrupted_landing_is_completed_by_the_next_tick(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    world.set_trains("success")
    world.host.fail_once["issue_comment"] = 1
    world.tick()
    landed = world.main()
    assert world.trains(), "an incomplete landing keeps its trains so the next tick can finish it"
    world.tick()
    issue = world.host.issues[101]
    assert sum(f"merge-steward: landed {landed}" in c for c in issue.comments) == 1
    assert "awaiting-verification" in issue.labels and world.trains() == {}
    assert sum("merge-steward: landed" in c for c in world.host.pr_comments[1]) == 1
    assert ("deploy", landed) in world.host.calls


@ON_BOTH_HOSTS
def test_an_errored_train_lands_the_green_prefix_and_is_retried_once(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.pr(2, "b.txt", "b changed\n")
    world.tick()
    first = git(world.origin, "rev-parse", world.trains()[1])
    world.set_trains("success", "cancelled")
    world.tick()
    assert world.main() == first, "the green train ahead of a cancelled one still lands"
    assert "queue" in world.host.labels_of(2) and "queue-retried" in world.host.labels_of(2)
    world.set_trains("cancelled")
    world.tick()
    assert "queue-failed" in world.host.labels_of(2), "the second run that cannot finish takes it out of the queue"
    assert any(ERRORED_SOLO_REASON in c for c in world.host.pr_comments[2]), (
        f"no comment names the solo retry that could not run ({ERRORED_SOLO_REASON!r}): {world.host.pr_comments[2]}"
    )


@ON_BOTH_HOSTS
def test_an_interrupted_culprit_judgement_writes_one_culprit_comment(world: World) -> None:
    """The tick that blames a red train stops after the PR's culprit comment (the issue's note fails); the next tick
    finds the train's culprit mark in that comment and judges it no second time (UB-5)."""
    world.pr(number=1, path="a.txt", text="a changed\n")
    world.tick()
    judged = git(world.origin, "rev-parse", world.trains()[1])
    world.set_trains("failure")
    world.host.fail_once["issue_comment"] = 1
    with pytest.raises(expected_exception=ms.HostError):
        world.tick()
    assert world.trains(), "an interrupted judgement keeps its train, so the next tick sees it again"
    world.tick()
    mark = ms.CULPRIT_MARK.format(sha=judged)
    assert sum(mark in c for c in world.host.pr_comments[1]) == 1, "the culprit comment is written once"
    assert sum("left the queue" in c for c in world.host.pr_comments[1]) == 1
    assert "queue-failed" in world.host.labels_of(1) and world.trains() == {}


def test_a_dependency_dropped_from_the_batch_holds_its_dependent(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.pr(2, "c.txt", "c from the PR\n")
    world.pr(3, "b.txt", "b changed\n", body="Refs #103\nDepends-on: #2")
    world.push_main("c.txt", "c from the trunk\n")
    world.tick()
    assert "queue-conflict" in world.host.labels_of(2)
    trains = world.trains()
    assert list(trains) == [1] and "#3" not in git(world.origin, "log", "-1", "--format=%B", trains[1])
    assert "queue" in world.host.labels_of(3), "the dependent waits for its dependency instead of landing first"


def test_a_dependency_closed_without_landing_refuses_its_dependent(world: World) -> None:
    world.pr(2, "b.txt", "b changed\n", body="Refs #102\nDepends-on: #3")
    world.pr(3, "a.txt", "a changed\n", labels=())
    world.host.prs[3]["closed"] = True
    world.tick()
    assert "queue-failed" in world.host.labels_of(2)
    assert any("closed without landing" in c for c in world.host.pr_comments[2])


@MADE_ON_BOTH_HOSTS
def test_a_retry_rebuilt_in_the_same_second_is_a_new_batch(make_world, monkeypatch) -> None:
    """On a fast runner the tick that judges a red train rebuilds the retry within the SAME second the judged
    batch was built: the judged id must still count as taken, or the retry is byte-identical and reads as
    already judged — and a twice-red PR stays queued."""
    world = make_world(steward_settings={"retry_culprit_once": True})
    clock = [ms.utcnow()]
    monkeypatch.setattr(ms, "utcnow", lambda: clock[0])
    monkeypatch.setattr(ms.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + dt.timedelta(seconds=1)))
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    first = set(world.trains().values())
    world.set_trains("failure")
    world.tick()  # judges, re-queues once and rebuilds — all within the frozen second
    assert "queue-retried" in world.host.labels_of(1)
    assert set(world.trains().values()) != first, "the retry is a NEW batch, never the judged one rebuilt"
    world.set_trains("failure")
    world.tick()
    assert "queue-failed" in world.host.labels_of(1) and "queue" not in world.host.labels_of(1)


def test_two_batches_in_one_second_get_distinct_ids(world: World, monkeypatch) -> None:
    """A culprit's retry rebuilt in the same second must not reuse the batch id: identical ids rebuild
    byte-identical train commits, and the first train's culprit mark would then read as already judged."""
    clock = [dt.datetime(2026, 10, 30, 12, 0, 0, tzinfo=dt.timezone.utc)]
    monkeypatch.setattr(ms, "utcnow", lambda: clock[0])
    monkeypatch.setattr(ms.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + dt.timedelta(seconds=1)))
    steward = ms.Steward(world.settings, world.git, world.host, ms.Report())
    first, second = steward._fresh_batch("a" * 40), steward._fresh_batch("a" * 40)
    assert first != second and second.startswith("20261030120001")


def test_the_steward_ignores_a_parent_gits_repository(world: World, monkeypatch, tmp_path: Path) -> None:
    """Run from a git hook, GIT_DIR points at the hook's repository; the steward must act on its own clone."""
    other = tmp_path / "other"
    git(tmp_path, "init", "-b", "main", other.as_posix())
    monkeypatch.setenv("GIT_DIR", (other / ".git").as_posix())
    monkeypatch.setenv("GIT_WORK_TREE", other.as_posix())
    assert world.git.rev("HEAD") == git(world.ci, "rev-parse", "HEAD")


def test_reference_keywords_are_the_projects(make_world, monkeypatch) -> None:
    monkeypatch.setattr(ms, "REFS_RE", ms.REFS_RE)  # restored after the test
    world = make_world(steward_settings={"reference_keywords": ["refs", "issue"]})
    ms.Steward(world.settings, world.git, world.host, ms.Report())
    assert ms.referenced_issues("Issue #4\nRefs #5\nPart of #6") == ([4, 5], [])


def test_a_closing_keyword_is_never_a_reference_keyword(tmp_path: Path) -> None:
    delivery = {"steward": {"reference_keywords": ["refs", "fixes"]}}
    project = write_settings(directory=tmp_path, form=FORM_FRAMEWORK, delivery=delivery)
    with pytest.raises(expected_exception=ms.ConfigError, match="closing keywords"):
        ms.load_settings(path=project)


def test_the_deploy_guard_admits_only_the_trunk_tip(world: World, tmp_path: Path) -> None:
    older = world.main()
    off_trunk = world.pr(1, "a.txt", "a changed\n")
    world.git.run("fetch", "origin", "+refs/heads/pr-1:refs/remotes/origin/pr-1")
    event = tmp_path / "event.json"
    output = tmp_path / "github-output"
    report = ms.Report()
    steward = ms.Steward(world.settings, world.git, ms.NO_HOST, report)

    def guard(sha: str) -> int:
        event.write_text(json.dumps({"inputs": {"sha": sha}}), encoding="utf-8")
        return steward.deploy_guard(event_file=str(event), github_output=str(output))

    assert guard(sha=older) == ms.EXIT_OK, "the trunk's tip is deployed"
    assert output.read_text(encoding="utf-8") == f"admitted={older}\n", "the verdict job runs on this output"
    tip = world.push_main("b.txt", "trunk moved on\n")
    assert guard(sha=older) == ms.EXIT_REFUSED, "an older trunk commit is never deployed (a re-run, a queued run)"
    assert "superseded" in report.lines[-1], report.lines[-1]
    assert guard(sha=off_trunk) == ms.EXIT_REFUSED, "a commit off the trunk is never deployed"
    assert "not a commit on" in report.lines[-1], report.lines[-1]
    assert output.read_text(encoding="utf-8") == f"admitted={older}\n", "a refused commit writes no output"
    assert guard(sha=tip) == ms.EXIT_OK
    assert output.read_text(encoding="utf-8") == f"admitted={older}\nadmitted={tip}\n"


def test_the_deploy_guard_cli_takes_the_job_output_file() -> None:
    args = ms.parse_args(["deploy-guard", "--event-file", "event.json", "--github-output", "out"])
    assert (args.event_file, args.github_output) == ("event.json", "out")
    assert ms.parse_args(["deploy-guard", "--event-file", "event.json"]).github_output == ""


def steward_of(world: World) -> Any:
    return ms.Steward(world.settings, world.git, world.host, ms.Report())


@ON_BOTH_HOSTS
def test_wait_landed_reports_the_landing(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    world.set_trains("success")
    world.tick()
    assert steward_of(world).wait_landed(1, timeout_seconds=5, poll_seconds=0.01) == ms.EXIT_OK


def test_wait_landed_counts_a_merged_pr_before_its_landing_line(world: World) -> None:
    head = world.pr(1, "a.txt", "a changed\n")
    git(world.dev, "push", "origin", f"{head}:main")  # the trunk push arrives before any landing line
    assert steward_of(world).wait_landed(1, timeout_seconds=5, poll_seconds=0.01) == ms.EXIT_OK


@ON_BOTH_HOSTS
def test_wait_landed_reports_a_return(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n", ci="failure")
    world.tick()  # the queue refuses a red PR: queue-failed
    assert steward_of(world).wait_landed(1, timeout_seconds=5, poll_seconds=0.01) == ms.EXIT_WAIT_NOT_SUCCESS


def test_wait_landed_times_out_and_nudges_a_due_tick_once(make_world) -> None:
    world = make_world(steward_settings={"landing_grace_minutes": 0})
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    world.set_trains("success")  # the verdict is in, but no tick took it (the lost-tick case)
    code = steward_of(world).wait_landed(1, timeout_seconds=0.05, poll_seconds=0.01, eval_seconds=0)
    assert code == ms.EXIT_WAIT_TIMEOUT
    assert world.host.calls.count(("tick", None)) == 1, "exactly one tick per call"


def test_wait_landed_does_not_nudge_while_the_train_runs(make_world) -> None:
    world = make_world(steward_settings={"landing_grace_minutes": 0})
    world.pr(1, "a.txt", "a changed\n")
    world.tick()  # train CI pending
    assert steward_of(world).wait_landed(1, timeout_seconds=0.05, poll_seconds=0.01, eval_seconds=0) == 11
    assert ("tick", None) not in world.host.calls


@ON_BOTH_HOSTS
def test_check_handoff_needs_the_landing_and_only_post_deploy_items(world: World) -> None:
    sha = landed_world(world, "- [x] implement\n- [ ] the dev check passes (post-deploy)\n")
    issue = world.host.issues[101]
    issue.comments.append(world.host.stored_comment(text="merge-steward: queued PR #1"))
    assert sha and steward_of(world).check_handoff(101) == ms.EXIT_OK
    issue.body += "- [ ] update the operator guide\n"
    assert steward_of(world).check_handoff(101) == ms.EXIT_REFUSED, "an open item that is not (post-deploy)"
    issue.body = "- [x] implement\n"
    issue.comments.append(world.host.stored_comment(text="merge-steward: queued PR #2"))
    assert steward_of(world).check_handoff(101) == ms.EXIT_REFUSED, "a queued PR that has not landed"


@ON_BOTH_HOSTS
def test_a_re_enqueued_pr_is_not_read_as_returned(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n", ci="failure")
    world.tick()
    assert "queue-failed" in world.host.labels_of(1)
    world.host.prs[1]["ci"] = "success"  # fixed in one pass, its own CI green again
    assert steward_of(world).enqueue(1, allow_pending=False) == ms.EXIT_OK
    assert "queue-failed" not in world.host.labels_of(1), "a re-enqueue clears the old return"
    world.host.pr_add_labels(1, ["queue-failed"])  # even a stale label left behind is not a return while queued
    assert steward_of(world).wait_landed(1, timeout_seconds=0.05, poll_seconds=0.01, eval_seconds=3600) == 11


def test_a_failed_nudge_never_ends_the_wait(make_world) -> None:
    world = make_world(steward_settings={"landing_grace_minutes": 0})
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    world.set_trains("success")
    world.host.fail_once["trigger_tick"] = 5  # the session's token cannot dispatch workflows
    code = steward_of(world).wait_landed(1, timeout_seconds=0.05, poll_seconds=0.01, eval_seconds=0)
    assert code == ms.EXIT_WAIT_TIMEOUT


def test_no_nudge_for_a_pr_the_queue_would_not_take(make_world) -> None:
    world = make_world(steward_settings={"landing_grace_minutes": 0})
    world.pr(1, "a.txt", "a changed\n", labels=("queue", "do-not-merge"))
    code = steward_of(world).wait_landed(1, timeout_seconds=0.05, poll_seconds=0.01, eval_seconds=0)
    assert code == ms.EXIT_WAIT_TIMEOUT and ("tick", None) not in world.host.calls


def test_check_landed_counts_every_pr(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    world.set_trains("success")
    world.tick()
    world.pr(2, "b.txt", "b changed\n")  # still queued
    world.pr(3, "c.txt", "c changed\n", ci="failure")
    world.tick()  # #3 is refused (queue-failed); #2 builds a train
    steward = steward_of(world)
    assert steward.check_landed([1]) == ms.EXIT_OK
    assert steward.check_landed([1, 2]) == ms.EXIT_REFUSED
    assert steward.check_landed([3]) == ms.EXIT_REFUSED


def test_a_closed_issue_with_nothing_in_flight_may_end(world: World) -> None:
    world.host.add_issue(160, body="- [x] confirm it is already fixed\n")
    world.host.issues[160].state = "closed"
    assert steward_of(world).check_handoff(160) == ms.EXIT_OK


@ON_BOTH_HOSTS
def test_check_handoff_refuses_an_issue_with_no_landing(world: World) -> None:
    world.host.add_issue(150, body="- [x] implement\n", comments=["merge-steward: queued PR #9"])
    assert steward_of(world).check_handoff(150) == ms.EXIT_REFUSED


def test_a_direct_project_tick_is_green_and_lands_nothing(world: World, tmp_path: Path) -> None:
    config = {"merge": "direct", "verification": "watcher", "trunk": "main", "host": "github"}
    world.settings = ms.load_settings(path=write_settings(directory=tmp_path, form=FORM_FRAMEWORK, delivery=config))
    world.pr(1, "a.txt", "a changed\n")
    before = world.main()
    assert ms.Steward(world.settings, world.git, world.host, ms.Report()).tick() == ms.EXIT_OK
    assert world.trains() == {} and world.main() == before


def test_dry_run_changes_nothing(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n")
    before = world.main()
    report = world.tick(dry_run=True)
    assert world.trains() == {} and world.main() == before
    assert world.host.calls == [] and world.host.labels_of(1) == ["queue"]
    assert any("push trains" in line for line in report.lines)


def test_a_missing_train_run_is_abandoned_without_blame(make_world) -> None:
    world = make_world(steward_settings={"dispatch_grace_minutes": 0})
    world.pr(1, "a.txt", "a changed\n")
    world.tick()
    world.set_trains("missing")
    world.tick()
    assert "queue" in world.host.labels_of(1) and "queue-failed" not in world.host.labels_of(1)


def test_reverify_redeploys_the_trunk_and_consumes_the_label(world: World) -> None:
    world.host.add_issue(150, labels=["reverify"])
    world.tick()
    assert ("deploy", world.main()) in world.host.calls
    assert "reverify" not in world.host.issues[150].labels


# ------------------------------------------------------------------------------- the stacked batches (#102)


def require_batches_in_flight_setting() -> None:
    """The steward knows the in-flight setting's key, so a configuration may write it (tasks.md Conventions)."""
    assert STEWARD_BATCHES_IN_FLIGHT in ms.STEWARD_DEFAULTS, (
        f"merge_steward.STEWARD_DEFAULTS has no {STEWARD_BATCHES_IN_FLIGHT}: {KEY_BATCHES_IN_FLIGHT_LITERAL} is no "
        "steward setting yet (design D1)"
    )


#: AC-1.2's refused values, by case id: below 1, refused in both forms; no integer (a boolean included), refused in a
#: legacy `delivery.json`, whose value reaches the steward's own check as held (the accessor judges a `framework.json`
#: value by the key's schema kind before the steward reads it).
BELOW_ONE_BATCHES_IN_FLIGHT: List[Tuple[str, Any]] = [("zero", 0), ("minus-one", -1)]
NO_INTEGER_BATCHES_IN_FLIGHT: List[Tuple[str, Any]] = [("a-boolean", True), ("a-string", "2")]
REFUSED_BATCHES_IN_FLIGHT_CASES = [
    pytest.param(form, value, id=f"{form}-{case}")
    for form, cases in (
        (FORM_FRAMEWORK, BELOW_ONE_BATCHES_IN_FLIGHT),
        (FORM_LEGACY, BELOW_ONE_BATCHES_IN_FLIGHT + NO_INTEGER_BATCHES_IN_FLIGHT),
    )
    for case, value in cases
]


@pytest.mark.parametrize(argnames=("form", "value"), argvalues=REFUSED_BATCHES_IN_FLIGHT_CASES)
def test_a_batches_in_flight_below_one_is_refused(tmp_path: Path, form: str, value: Any) -> None:
    """A `batches_in_flight` below 1 is refused by `load_settings` with a configuration error naming the key, in both
    forms of the delivery settings, and so is one that is no integer, a boolean included, in a legacy `delivery.json`
    (AC-1.2)."""
    require_batches_in_flight_setting()
    delivery = {DELIVERY_STEWARD_MEMBER: {STEWARD_BATCHES_IN_FLIGHT: value}}
    project = write_settings(directory=tmp_path, form=form, delivery=delivery)
    refused = load_refusal(project=project)
    assert isinstance(refused, ms.ConfigError), f"{value!r} is not refused as a configuration error: {refused!r}"
    message = str(refused)
    assert KEY_BATCHES_IN_FLIGHT_LITERAL in message, f"the refusal of {value!r} does not name the key: {message}"


#: The file each PR of a stacked row changes, PR n the n-th: the seed's four files, no two PRs sharing one.
STACK_FILES = ("a.txt", "b.txt", "c.txt", "shared.txt")
#: How a train's `Steward-PRs` trailer names a PR, and the separator between the PRs it names.
PR_REFERENCE = "#{number}"
PR_SEPARATOR = " "
#: `World.pr` makes PR n reference the issue `ISSUE_OFFSET + n`, and the trunk branch on the origin.
ISSUE_OFFSET = 100
TRUNK_BRANCH = "main"
#: The batch size the stacked rows set, beside `PARALLEL_TRAINS` and `RETRY_CULPRIT_ONCE`.
BATCH_SIZE = "batch_size"
#: A PR body that references its issue and depends on PR 1 (AC-1.7).
DEPENDS_ON_ONE = "Refs #102\nDepends-on: #1"
#: The text a trunk push outside the queue writes (AC-3.2).
OUTSIDE_PUSH_TEXT = "the trunk moved outside the queue\n"
#: `git merge-base --is-ancestor`'s exit codes: an ancestor, and not one; any other code is an error.
IS_ANCESTOR = 0
NOT_AN_ANCESTOR = 1


def batch_listing(*numbers: int) -> List[str]:
    """What the trains of a batch of the PRs `numbers`, in that order, list in their `Steward-PRs` trailers: train k
    the first k of them."""
    names = [PR_REFERENCE.format(number=number) for number in numbers]
    return [PR_SEPARATOR.join(names[:count]) for count in range(1, len(names) + 1)]


def stacked_world(
    *, make_world: Callable[..., World], slots: int, settings: Optional[Dict[str, object]] = None
) -> World:
    """A world whose steward keeps up to `slots` ordinary batches in flight, with `settings` beside it; the key is
    asserted to be a steward setting first (tasks.md Conventions)."""
    require_batches_in_flight_setting()
    return make_world(steward_settings={STEWARD_BATCHES_IN_FLIGHT: slots, **(settings or {})})


def queue_prs(*, world: World, numbers: Sequence[int]) -> None:
    """PRs `numbers`, queued in that order, PR n changing the n-th of `STACK_FILES`."""
    for number in numbers:
        world.pr(number=number, path=STACK_FILES[number - 1], text=f"change {number}\n")


def on_the_trunk(*, world: World, sha: str) -> bool:
    """The commit `sha` is the origin's trunk or an ancestor of it."""
    done = subprocess.run(
        args=["git", *IDENTITY, "merge-base", "--is-ancestor", sha, TRUNK_BRANCH],
        cwd=str(world.origin),
        env=ms.isolated_git_env(),
        capture_output=True,
        text=True,
        check=False,
        stdin=subprocess.DEVNULL,
    )
    assert done.returncode in (IS_ANCESTOR, NOT_AN_ANCESTOR), f"git merge-base --is-ancestor {sha}: {done.stderr}"
    return done.returncode == IS_ANCESTOR


def last_sha(*, world: World, trains: Dict[int, str]) -> str:
    """The SHA of the last train of the batch `trains`, by index."""
    return git(world.origin, "rev-parse", trains[max(trains)])


def stack_prs(*, world: World) -> List[List[str]]:
    """What each train of each batch of the stack lists, bottom-up, each batch in train order."""
    return [listed_prs(world=world, branches=trains) for trains in world.stack()]


def prs_listed(*, world: World, leaving_out: Sequence[str] = ()) -> Set[str]:
    """Every PR (`#n`) a train in flight lists in its `Steward-PRs` trailer, the trains `leaving_out` left out."""
    return {
        number
        for branch, commit in world.train_commits().items()
        if branch not in leaving_out
        for number in commit.trailer(name=STEWARD_PRS_TRAILER).split()
    }


def deploy_calls(*, world: World) -> List[Tuple[str, object]]:
    """Every deploy the host was asked to start, in order."""
    return [call for call in world.host.calls if call[0] == CALL_DEPLOY]


def assert_stacked(*, world: World, stack: List[Dict[int, str]], trunk: str) -> None:
    """Every train of the bottom batch of `stack` is built on `trunk`, and every train of each batch above on the last
    train of the batch below it (AC-1.3, AC-1.4)."""
    base = trunk
    for position, trains in enumerate(stack):
        for branch in trains.values():
            found = world.trailer(branch=branch, name=BASE_TRAILER_LITERAL)
            assert found == base, f"{branch}, in batch {position + 1} of the stack, is built on {found}, not {base}"
        base = last_sha(world=world, trains=trains)


def green_prefix(*, trains: Sequence[TrainSeen]) -> List[TrainSeen]:
    """The trains of one batch, in index order, up to the first whose CI state was not `success`."""
    green: List[TrainSeen] = []
    for seen in trains:
        if seen.state != CI_SUCCESS:
            break
        green.append(seen)
    return green


def admitted_landings(*, before: Snapshot) -> Set[str]:
    """The commits P1 admits as the trunk after the tick `before` was read for: a train in flight before it whose CI
    state was `success`, as was every lower train of its batch, built on the trunk before the tick or on the last train
    of a batch that landed in full in it (every train of it `success`, and itself built on an admitted base)."""
    batches: Dict[str, List[TrainSeen]] = {}
    for seen in sorted(before.trains.values(), key=lambda train: train.commit.index):
        batches.setdefault(seen.commit.batch, []).append(seen)
    bases = {before.trunk}
    landings: Set[str] = set()
    while True:
        grown = set(bases)
        for trains in batches.values():
            if trains[0].base not in bases:
                continue
            green = green_prefix(trains=trains)
            landings |= {seen.commit.sha for seen in green}
            if len(green) == len(trains):
                grown.add(trains[-1].commit.sha)
        if grown == bases:
            return landings
        bases = grown


def assert_tested_landing(*, world: World, before: Snapshot) -> None:
    """P1 (I1, I2; AC-2.4, UB-1): after the tick `before` was read for, the trunk is the trunk before it, or a
    fast-forward of it to the commit of a train in flight before it whose CI state was `success`, as was every lower
    train of its batch, and whose `Steward-Base` was the trunk before the tick or the last train of a batch that
    landed in full in that tick."""
    after = world.main()
    if after == before.trunk:
        return
    assert on_the_trunk(world=world, sha=before.trunk), f"the trunk {after} is no fast-forward of {before.trunk}"
    admitted = admitted_landings(before=before)
    seen = sorted((train.commit.branch, train.commit.sha, train.base, train.state) for train in before.trains.values())
    assert after in admitted, (
        f"the trunk moved to {after}, a commit CI did not test exactly on a landable base: P1 admits only "
        f"{sorted(admitted)}; the trains before the tick (branch, SHA, base, CI state): {seen}"
    )


def assert_unjudged(*, world: World, before: Snapshot, numbers: Sequence[int]) -> None:
    """P2 (I4; AC-2.3, AC-3.3): no PR of `numbers`, of a batch that waited or was abandoned in the tick `before` was
    read for, gained a label or a comment (a culprit mark included), nor did its issue, and the host was asked for no
    removal of the queue label from it."""
    since = world.host.calls[before.call_count :]
    for number in numbers:
        gained = sorted(set(world.host.labels_of(number=number)) - set(before.pr_labels[number]))
        assert not gained, f"PR #{number} gained {gained} in a tick that judged none of its trains"
        said = world.host.pr_comments[number][len(before.pr_comments[number]) :]
        assert not said, f"PR #{number} gained comments in a tick that judged none of its trains: {said}"
        removal = (CALL_REMOVE_LABEL, (number, QUEUE_LABEL))
        assert removal not in since, f"the tick removed {QUEUE_LABEL} from PR #{number}: {since}"
        issue = world.host.issues[ISSUE_OFFSET + number]
        gained = sorted(set(issue.labels) - set(before.issue_labels[issue.number]))
        assert not gained, f"issue #{issue.number} of PR #{number} gained {gained}"
        said = issue.comments[len(before.issue_comments[issue.number]) :]
        assert not said, f"issue #{issue.number} of PR #{number} gained comments: {said}"


def assert_held(*, world: World, before: Snapshot) -> None:
    """P3 (I5; AC-2.5): the tick `before` was read for built no train and dispatched no deploy."""
    built = sorted(set(world.train_commits()) - set(before.trains))
    assert not built, f"a tick that left a landing's records incomplete built trains: {built}"
    deploys = [call for call in world.host.calls[before.call_count :] if call[0] == CALL_DEPLOY]
    assert not deploys, f"a tick that left a landing's records incomplete dispatched a deploy: {deploys}"


def checked_tick(*, world: World, interrupted: bool = False) -> Snapshot:
    """One tick of a stacked row, P1 asserted after it; answers the snapshot read before it. An `interrupted` tick is
    one that a host call made to fail (`FakeHost.fail_once`) ends with `HostError`, and P1 holds after it all the
    same."""
    before = world.snapshot()
    if interrupted:
        with pytest.raises(expected_exception=ms.HostError):
            world.tick()
    else:
        world.tick()
    assert_tested_landing(world=world, before=before)
    return before


#: AC-1.3's two ways to a batch of one PR: `batch_size` 1, and `parallel_trains` false (UB-7).
ONE_PR_PER_BATCH = [
    pytest.param({BATCH_SIZE: 1}, id="batch-size-1"),
    pytest.param({PARALLEL_TRAINS: False}, id="parallel-trains-false"),
]


@pytest.mark.parametrize(argnames="one_pr", argvalues=ONE_PR_PER_BATCH)
def test_a_tick_fills_every_free_slot_with_a_stacked_batch(
    make_world: Callable[..., World], one_pr: Dict[str, object]
) -> None:
    """Setting 2, PRs 1, 2 and 3 on their own files, one PR a batch: one tick builds two batches, the lower listing #1
    on the trunk, the upper #2 on the lower train's SHA, their ids distinct; PR 3 is in no train and keeps the queue
    label (AC-1.3, AC-1.4, UB-7)."""
    world = stacked_world(make_world=make_world, slots=2, settings=one_pr)
    queue_prs(world=world, numbers=(1, 2, 3))
    trunk = world.main()
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1), batch_listing(2)], "the tick did not fill both slots"
    lower, upper = world.stack()
    assert_stacked(world=world, stack=[lower, upper], trunk=trunk)
    ids = {batch_and_index(branch=trains[min(trains)])[0] for trains in (lower, upper)}
    assert len(ids) == 2, f"the two batches share an id: {ids}"
    assert PR_REFERENCE.format(number=3) not in prs_listed(world=world), "PR #3 is in a train past the free slots"
    assert QUEUE_LABEL in world.host.labels_of(number=3), "PR #3 left the queue"


def _a_pr_in_a_stacked_batch(*, make_world: Callable[..., World]) -> None:
    """Setting 2: PRs 1 and 2 make one batch and no second; PR 3, enqueued while the batch is pending, is stacked
    alone on it by the next tick."""
    world = stacked_world(make_world=make_world, slots=2)
    queue_prs(world=world, numbers=(1, 2))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1, 2)], "a PR in flight was planned into a second batch"
    lower = world.stack()[0]
    queue_prs(world=world, numbers=(3,))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1, 2), batch_listing(3)], "PR #3 was not stacked alone"
    assert world.stack()[0] == lower, "the batch in flight changed"


def _a_pr_in_the_solo_train(*, make_world: Callable[..., World]) -> None:
    """Setting 2, `batch_size` 1: PRs 1 and 2 on their retry, PR 3 plain make PR 1's solo train and a batch of PR 3;
    with the retried label then removed from PR 1, the next tick, all pending, builds no second solo train, lists PR 1
    in no train but its solo train, and PR 2 stays on its retry in no train."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1})
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.pr(number=2, path="b.txt", text="b changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.pr(number=3, path="c.txt", text="c changed\n")
    checked_tick(world=world)
    solo = world.solo_branch()
    assert world.trailer(branch=solo, name=STEWARD_PRS_TRAILER) == batch_listing(1)[0], "the solo train is not PR 1's"
    stack = world.stack()
    assert stack_prs(world=world) == [batch_listing(3)], "the batch beside the solo train is not PR 3's alone"
    world.host.pr_remove_label(number=1, label=RETRIED_LABEL)
    checked_tick(world=world)
    assert world.stack() == stack, "a batch was planned while every PR was in flight or on its retry"
    assert world.solo_branches() == [solo], "a second solo train was built"
    one, two = PR_REFERENCE.format(number=1), PR_REFERENCE.format(number=2)
    assert one not in prs_listed(world=world, leaving_out=[solo]), "PR #1 is in a train beside its solo train"
    assert two not in prs_listed(world=world), "PR #2, on its retry beside a solo train, is in a train"
    assert on_its_retry(world=world, number=2), f"PR #2 left its retry: {world.host.labels_of(number=2)}"


IN_FLIGHT_CASES = [
    pytest.param(_a_pr_in_a_stacked_batch, id="in-the-batch"),
    pytest.param(_a_pr_in_the_solo_train, id="in-the-solo-train"),
]


@pytest.mark.parametrize(argnames="case", argvalues=IN_FLIGHT_CASES)
def test_a_pr_in_flight_is_not_planned_again(make_world: Callable[..., World], case: Callable[..., None]) -> None:
    """`plan` leaves out every PR a train in flight lists, of an ordinary batch or of the solo train (AC-1.5), and a
    solo train takes no slot above setting 1 (AC-4.2)."""
    case(make_world=make_world)


def test_a_pr_overlapping_the_stack_waits(make_world: Callable[..., World]) -> None:
    """Setting 2, `batch_size` 1: PRs 1 and 2 change `shared.txt`, PR 3 `b.txt`: the lower batch is #1, the upper #3;
    PR 2 keeps the queue label, gains no label and is in no train (AC-1.6)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1})
    world.pr(number=1, path="shared.txt", text="line one changed\nline 2\nline 3\n")
    world.pr(number=2, path="shared.txt", text="line 1\nline 2\nline three changed\n")
    world.pr(number=3, path="b.txt", text="b changed\n")
    before = checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1), batch_listing(3)], "the PR overlapping the stack was stacked"
    labels = world.host.labels_of(number=2)
    assert QUEUE_LABEL in labels and labels == before.pr_labels[2], f"the deferred PR #2's labels changed: {labels}"
    assert PR_REFERENCE.format(number=2) not in prs_listed(world=world), "the deferred PR #2 is in a train"


def _a_dependency_in_a_lower_batch(*, make_world: Callable[..., World]) -> None:
    """PR 2 depends on PR 1, in the batch below: it is stacked on PR 1's batch."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1})
    world.pr(number=1, path="a.txt", text="a changed\n")
    world.pr(number=2, path="b.txt", text="b changed\n", body=DEPENDS_ON_ONE)
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1), batch_listing(2)], "the dependent PR was not stacked"


def _a_dependency_in_the_solo_train(*, make_world: Callable[..., World]) -> None:
    """PR 2 depends on PR 1, in the solo train, which is never a base: PR 2 waits in no train."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1})
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    world.pr(number=2, path="b.txt", text="b changed\n", body=DEPENDS_ON_ONE)
    before = checked_tick(world=world)
    assert stack_prs(world=world) == [], "a PR depending on the solo train's PR was built"
    assert world.trailer(branch=world.solo_branch(), name=STEWARD_PRS_TRAILER) == batch_listing(1)[0]
    assert PR_REFERENCE.format(number=2) not in prs_listed(world=world), "the waiting PR #2 is in a train"
    labels = world.host.labels_of(number=2)
    assert QUEUE_LABEL in labels and labels == before.pr_labels[2], f"the waiting PR #2's labels changed: {labels}"


DEPENDENCY_CASES = [
    pytest.param(_a_dependency_in_a_lower_batch, id="in-the-stack"),
    pytest.param(_a_dependency_in_the_solo_train, id="in-the-solo-train"),
]


@pytest.mark.parametrize(argnames="case", argvalues=DEPENDENCY_CASES)
def test_a_dependency_in_the_stack_counts_as_ahead(make_world: Callable[..., World], case: Callable[..., None]) -> None:
    """Setting 2, `batch_size` 1: a `Depends-on` naming a PR of the stack counts as a PR ahead; one naming the PR of
    the solo train does not (AC-1.7)."""
    case(make_world=make_world)


@MADE_ON_BOTH_HOSTS
def test_two_stacked_batches_land_in_one_tick(make_world: Callable[..., World]) -> None:
    """The lower batch #1 and the upper #2 both green, one tick: the trunk is the upper train; PR 1's landing line
    names the lower train's SHA and PR 2's the upper's; both issues carry it and `awaiting-verification`; the host is
    asked for exactly one deploy, of the upper SHA; no train is left (AC-2.1, AC-2.2, AC-2.6, AC-5.1)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1})
    queue_prs(world=world, numbers=(1, 2))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1), batch_listing(2)], "the tick did not stack two batches"
    lower, upper = world.stack()
    shas = {1: last_sha(world=world, trains=lower), 2: last_sha(world=world, trains=upper)}
    world.set_batch(lower, CI_SUCCESS)
    world.set_batch(upper, CI_SUCCESS)
    checked_tick(world=world)
    assert world.main() == shas[2], "the trunk is not the upper batch's train"
    for number, sha in shas.items():
        line = LANDED_LINE.format(sha=sha)
        assert any(line in text for text in world.host.pr_comments[number]), f"PR #{number} does not say {line!r}"
        issue = world.host.issues[ISSUE_OFFSET + number]
        assert any(line in text for text in issue.comments), f"issue #{issue.number} does not say {line!r}"
        assert AWAITING_LABEL in issue.labels, f"issue #{issue.number} is not handed to the watcher"
    assert deploy_calls(world=world) == [(CALL_DEPLOY, shas[2])], "not one deploy, of the upper train"
    assert world.batches() == {}, "a train is left in flight"


#: How the report of a tick names a queued PR its plan passes over because the trunk already contains the PR's head:
#: the tracker's queued listing still lists a PR the tick landed (CI run 52159116377, issue #102 AC-5.3).
PASSED_OVER_LINE = "PR #{number}: passed over — its head {head} is on the trunk already"
#: How many leading characters of a head SHA the report names.
SHORT_SHA = 12
#: The PRs the lagging-listing rows queue, land in one tick and find listed again in that tick's plan.
LANDED_PRS = (1, 2)
#: The lagging-listing rows by in-flight setting: its settings beside it, and what the first tick builds — one batch
#: of PRs 1 and 2 at setting 1, the forge row's two stacked one-train batches at setting 2 and `batch_size` 1.
LAGGING_LISTING_CASES = [
    pytest.param(1, {}, [batch_listing(1, 2)], id="setting-1"),
    pytest.param(2, {BATCH_SIZE: 1}, [batch_listing(1), batch_listing(2)], id="setting-2-batch-size-1"),
]


def lag_the_queued_listing(*, monkeypatch: pytest.MonkeyPatch, world: World) -> None:
    """From now on the host's listing of the queue label answers with the PRs it lists now, queue label included, as a
    tracker whose label-filtered list (GitHub's `/issues?labels=queue`) has not yet reflected a landing's removal of
    that label does; the listing of any other label is the host's."""
    listed = world.host.queued_prs(label=QUEUE_LABEL)
    listing = world.host.queued_prs

    def lagging(label: str) -> List[Any]:
        if label == QUEUE_LABEL:
            return copy.deepcopy(listed)
        return listing(label=label)

    monkeypatch.setattr(target=world.host, name="queued_prs", value=lagging)


@pytest.mark.parametrize(argnames=("slots", "settings", "built"), argvalues=LAGGING_LISTING_CASES)
def test_a_landed_pr_the_queued_listing_still_lists_is_passed_over(
    make_world: Callable[..., World],
    monkeypatch: pytest.MonkeyPatch,
    slots: int,
    settings: Dict[str, object],
    built: List[List[str]],
) -> None:
    """PRs 1 and 2 in flight, every train green, the host's queued listing lagging the landing: the tick lands both
    PRs, and its fill, given both again by the listing, builds no train — no train branch remains, the trunk is the
    landed train, neither PR is in a train, and the report names each as passed over, its head on the trunk already
    (CI run 52159116377: a no-op merge of a landed head pushed a train pointing at the trunk; issue #102 AC-5.3)."""
    world = stacked_world(make_world=make_world, slots=slots, settings=settings)
    queue_prs(world=world, numbers=LANDED_PRS)
    checked_tick(world=world)
    assert stack_prs(world=world) == built, f"the first tick did not build {built}"
    stack = world.stack()
    for trains in stack:
        world.set_batch(trains, *([CI_SUCCESS] * len(trains)))
    landed = last_sha(world=world, trains=stack[-1])
    heads = {number: world.host.prs[number]["pr"].head_sha for number in LANDED_PRS}
    lag_the_queued_listing(monkeypatch=monkeypatch, world=world)
    before = world.snapshot()
    report = world.tick()
    assert_tested_landing(world=world, before=before)
    left = {branch: commit.sha for branch, commit in world.train_commits().items()}
    assert not left, f"after the landing tick the train branches {left} remain; the trunk is {world.main()}"
    assert world.main() == landed, f"the trunk is not the landed train {landed}"
    listed = prs_listed(world=world)
    for number in LANDED_PRS:
        assert PR_REFERENCE.format(number=number) not in listed, f"the landed PR #{number} is in a train: {listed}"
        expected = PASSED_OVER_LINE.format(number=number, head=heads[number][:SHORT_SHA])
        assert any(expected in line for line in report.lines), f"the report does not say {expected!r}: {report.lines}"


#: The upper batch's CI state in AC-2.3's row, and how many times its CI is started by then: once at the build, and
#: once more for a run still missing past the dispatch grace.
UPPER_WAITS_CASES = [
    pytest.param(CI_SUCCESS, 1, id="green"),
    pytest.param(CI_FAILURE, 1, id="red"),
    pytest.param(CI_MISSING, 2, id="missing"),
]


@pytest.mark.parametrize(argnames=("upper_state", "starts"), argvalues=UPPER_WAITS_CASES)
def test_a_stacked_batch_waits_for_the_batch_below(
    make_world: Callable[..., World], upper_state: str, starts: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """While the batch below it is in flight (its train 1 red, its train 2 pending), a stacked batch is neither judged
    nor abandoned, whatever its CI state: the trunk and both batches stay, no PR is touched (P2), and a run still
    missing past the dispatch grace is dispatched again (AC-2.3). The clock is past one dispatch grace and, moving a
    second a reading, short of two."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 2})
    queue_prs(world=world, numbers=(1, 2, 3))
    trunk = world.main()
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1, 2), batch_listing(3)], "the tick did not stack two batches"
    stack = world.stack()
    lower, upper = stack
    world.set_batch(lower, CI_FAILURE, CI_PENDING)
    world.set_batch(upper, upper_state)
    grace = float(world.settings.steward[DISPATCH_GRACE_MINUTES])
    clock = SteppingClock(start=ms.utcnow() + dt.timedelta(minutes=GRACE_FRACTION * grace))
    monkeypatch.setattr(target=ms, name="utcnow", value=clock)
    before = checked_tick(world=world)
    headroom = (2 - GRACE_FRACTION) * grace * SECONDS_PER_MINUTE
    assert clock.readings < headroom, f"the clock passed twice the dispatch grace: {clock.readings} readings"
    assert world.main() == trunk, "the trunk moved while the batch below the stacked one ran"
    assert world.stack() == stack, "a batch was judged or abandoned while the batch below it ran"
    assert_unjudged(world=world, before=before, numbers=(1, 2, 3))
    assert world.host.calls.count((CALL_CI, upper[1])) == starts, f"the upper train's CI starts: {world.host.calls}"


def test_an_incomplete_landing_holds_the_stack(make_world: Callable[..., World]) -> None:
    """Both batches green, PR 3 queued, PR 4's solo train green beside the lower batch, the issue's landing line
    failing once: the trunk is the lower train, the upper batch, the solo train and PR 4's retry stay, PR 3 is in no
    train and no deploy is started (P3); the next tick writes each landing line once, lands the upper train, starts
    one deploy, of it, and plans PR 3 (AC-2.5, UB-4)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1})
    queue_prs(world=world, numbers=(1, 2, 3))
    world.pr(number=4, path=STACK_FILES[3], text="change 4\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1), batch_listing(2)], "the tick did not stack two batches"
    lower, upper = world.stack()
    solo = world.solo_branch()
    assert world.trailer(branch=solo, name=STEWARD_PRS_TRAILER) == batch_listing(4)[0], "the solo train is not PR 4's"
    shas = {1: last_sha(world=world, trains=lower), 2: last_sha(world=world, trains=upper)}
    world.set_batch(lower, CI_SUCCESS)
    world.set_batch(upper, CI_SUCCESS)
    world.set_train(branch=solo, state=CI_SUCCESS)
    world.host.fail_once[FAIL_ISSUE_COMMENT] = 1
    before = checked_tick(world=world)
    assert world.main() == shas[1], "the trunk is not the lower batch's train"
    in_flight = set(world.train_commits())
    assert set(upper.values()) <= in_flight, "the upper batch was dropped while the landing below it is incomplete"
    assert solo in in_flight and RETRIED_LABEL in world.host.labels_of(number=4), "PR 4's solo retry did not stay"
    assert PR_REFERENCE.format(number=3) not in prs_listed(world=world), "PR #3 was planned"
    assert_held(world=world, before=before)
    checked_tick(world=world)
    for number, sha in shas.items():
        line = LANDED_LINE.format(sha=sha)
        issue = world.host.issues[ISSUE_OFFSET + number]
        assert sum(line in text for text in issue.comments) == 1, f"issue #{issue.number}: {issue.comments}"
        said = world.host.pr_comments[number]
        assert sum(LANDED_PREFIX in text for text in said) == 1, f"PR #{number}'s landing lines: {said}"
    assert world.main() == shas[2], "the trunk is not the upper batch's train"
    assert deploy_calls(world=world) == [(CALL_DEPLOY, shas[2])], "not one deploy, of the upper train"
    assert PR_REFERENCE.format(number=3) in prs_listed(world=world), "PR #3 was not planned"


#: The deploy rows' settings beside the in-flight setting: a deploy workflow configured
#: (`delivery.steward.deploy_workflow`), so each landing tick has a deploy to dispatch (AC-2.6).
DEPLOY_WORKFLOW = "deploy_workflow"
DEPLOY_WORKFLOW_FILE = "deploy.yml"
DEPLOYING: Dict[str, object] = {BATCH_SIZE: 1, DEPLOY_WORKFLOW: DEPLOY_WORKFLOW_FILE}
#: The body of a PR that references no issue: its landing writes no issue comment, so the first `issue_comment` of
#: a tick that lands it and the batch above is the upper landing's.
NO_ISSUE_BODY = "A change with no tracked issue."


def assert_landing_lines_once(*, world: World, shas: Dict[int, str], with_issue: Sequence[int]) -> None:
    """Each PR of `shas` has one landing line, of its SHA in `shas`, as has the issue of each PR of `with_issue`."""
    for number, sha in shas.items():
        said = world.host.pr_comments[number]
        assert sum(LANDED_PREFIX in text for text in said) == 1, f"PR #{number}'s landing lines: {said}"
        assert any(LANDED_LINE.format(sha=sha) in text for text in said), f"PR #{number} does not name {sha}: {said}"
    for number in with_issue:
        issue = world.host.issues[ISSUE_OFFSET + number]
        line = LANDED_LINE.format(sha=shas[number])
        assert sum(line in text for text in issue.comments) == 1, f"issue #{issue.number}: {issue.comments}"


def landed_with_a_failed_dispatch(*, make_world: Callable[..., World]) -> Tuple[World, Dict[int, str]]:
    """Setting 2, `batch_size` 1, a deploy workflow configured: the lower batch #1 and the upper #2 both green, and the
    deploy dispatch of the tick that lands both fails once; asserts the trunk is the upper train, both batches stay and
    no deploy is recorded. Answers the world and each PR's train SHA."""
    world = stacked_world(make_world=make_world, slots=2, settings=DEPLOYING)
    queue_prs(world=world, numbers=(1, 2))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1), batch_listing(2)], "the tick did not stack two batches"
    stack = world.stack()
    lower, upper = stack
    shas = {1: last_sha(world=world, trains=lower), 2: last_sha(world=world, trains=upper)}
    world.set_batch(lower, CI_SUCCESS)
    world.set_batch(upper, CI_SUCCESS)
    world.host.fail_once[FAIL_TRIGGER_DEPLOY] = 1
    checked_tick(world=world, interrupted=True)
    assert world.host.fail_once[FAIL_TRIGGER_DEPLOY] == 0, "the tick that landed both batches dispatched no deploy"
    assert world.main() == shas[2], "the trunk is not the upper batch's train"
    assert world.stack() == stack, "the landings whose deploy dispatch failed did not keep their trains"
    assert deploy_calls(world=world) == [], f"a failed dispatch recorded a deploy: {deploy_calls(world=world)}"
    return world, shas


def fail_one_removal(*, monkeypatch: pytest.MonkeyPatch, world: World, target: int) -> List[int]:
    """PR `target`'s next `pr_remove_label` raises a 502 `HostError` and removes nothing, every other removal as the
    host makes it; answers the list the failure is noted in, empty until it fired."""
    fired: List[int] = []
    removal = world.host.pr_remove_label

    def remove(number: int, label: str) -> None:
        if number == target and not fired:
            fired.append(number)
            raise ms.HostError(message=f"pr_remove_label: 502 (injected for PR #{target})", status=502)
        removal(number=number, label=label)

    monkeypatch.setattr(target=world.host, name="pr_remove_label", value=remove)
    return fired


@MADE_ON_BOTH_HOSTS
def test_a_failed_deploy_dispatch_deploys_the_newest_landing_next_tick(make_world: Callable[..., World]) -> None:
    """Setting 2, `batch_size` 1, a deploy workflow configured: the lower batch #1 and the upper #2 both green, and the
    deploy dispatch of the tick that lands both fails once: the trunk is the upper train and both batches stay. The
    next tick completes both landings without a push, each record written once, and starts exactly one deploy, of the
    upper train, the trunk's tip, never of the lower (AC-2.6, design D9's ancestry rule)."""
    world, shas = landed_with_a_failed_dispatch(make_world=make_world)
    before = checked_tick(world=world)
    assert before.trunk == shas[2] and world.main() == shas[2], "the tick that completed the landings moved the trunk"
    deploys = deploy_calls(world=world)
    assert deploys == [(CALL_DEPLOY, shas[2])], f"not one deploy, of the upper train {shas[2]}: {deploys}"
    assert_landing_lines_once(world=world, shas=shas, with_issue=(1, 2))
    assert world.batches() == {}, "a train is left in flight"


@MADE_ON_BOTH_HOSTS
def test_a_completed_landing_under_an_incomplete_one_deploys_nothing(
    make_world: Callable[..., World], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both batches landed and their deploy dispatch failed; in the next tick, which completes the landings without a
    push, the lower completes and PR 2's label removal fails once, so the upper's records stay incomplete: that tick
    starts no deploy, not even of the lower landing it completed (P3's deploy half, AC-2.6; no PR is queued, so the
    no-train half is the incomplete-upper-landing row's). The tick after completes the upper landing and starts one
    deploy, of the upper train."""
    world, shas = landed_with_a_failed_dispatch(make_world=make_world)
    fired = fail_one_removal(monkeypatch=monkeypatch, world=world, target=2)
    before = checked_tick(world=world)
    assert fired == [2], "PR 2's label removal did not fail in the tick that completed the landings"
    assert before.trunk == shas[2] and world.main() == shas[2], "the tick that completed the landings moved the trunk"
    assert_held(world=world, before=before)
    checked_tick(world=world)
    assert world.main() == shas[2], "the tick that completed the upper landing moved the trunk"
    deploys = deploy_calls(world=world)
    assert deploys == [(CALL_DEPLOY, shas[2])], f"not one deploy, of the upper train {shas[2]}: {deploys}"
    assert_landing_lines_once(world=world, shas=shas, with_issue=(1, 2))
    assert world.batches() == {}, "a train is left in flight"


@MADE_ON_BOTH_HOSTS
def test_an_incomplete_upper_landing_holds_the_solo_train_and_every_deploy(make_world: Callable[..., World]) -> None:
    """Setting 2, `batch_size` 1, a deploy workflow configured: the lower batch #1 (PR 1 references no issue) and the
    upper #2 green, PR 3 queued, PR 4 on its retry with its solo train green on the old trunk beside the lower batch,
    the upper landing's issue line failing once. The tick lands the lower batch with every record and leaves the
    upper landing incomplete: it builds no train and starts no deploy, not even of the lower landing it recorded
    (P3, AC-2.6), and judges neither PR 4 nor its issue, though the solo train's base is no batch still in flight
    (AC-2.5). The next tick completes the upper landing and starts one deploy, of the upper train."""
    world = stacked_world(make_world=make_world, slots=2, settings=DEPLOYING)
    world.pr(number=1, path=STACK_FILES[0], text="change 1\n", body=NO_ISSUE_BODY)
    queue_prs(world=world, numbers=(2, 3))
    world.pr(number=4, path=STACK_FILES[3], text="change 4\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    trunk = world.main()
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1), batch_listing(2)], "the tick did not stack two batches"
    lower, upper = world.stack()
    solo = world.solo_branch()
    assert world.trailer(branch=solo, name=STEWARD_PRS_TRAILER) == batch_listing(4)[0], "the solo train is not PR 4's"
    assert world.trailer(branch=solo, name=BASE_TRAILER_LITERAL) == trunk, "the solo train is not on the old trunk"
    shas = {1: last_sha(world=world, trains=lower), 2: last_sha(world=world, trains=upper)}
    world.set_batch(lower, CI_SUCCESS)
    world.set_batch(upper, CI_SUCCESS)
    world.set_train(branch=solo, state=CI_SUCCESS)
    world.host.fail_once[FAIL_ISSUE_COMMENT] = 1
    before = checked_tick(world=world)
    assert world.host.fail_once[FAIL_ISSUE_COMMENT] == 0, "no landing record failed in the tick"
    assert world.main() == shas[2], "the trunk is not the upper batch's train"
    assert_held(world=world, before=before)
    assert_unjudged(world=world, before=before, numbers=(4,))
    assert_landing_lines_once(world=world, shas={1: shas[1]}, with_issue=())
    assert QUEUE_LABEL not in world.host.labels_of(number=1), "the lower landing's records are incomplete"
    issue = world.host.issues[ISSUE_OFFSET + 2]
    assert not any(LANDED_PREFIX in text for text in issue.comments), f"issue #{issue.number}: {issue.comments}"
    in_flight = set(world.train_commits())
    assert set(upper.values()) <= in_flight, "the upper batch's incomplete landing did not keep its trains"
    assert solo in in_flight and on_its_retry(world=world, number=4), "PR 4's solo retry did not stay"
    assert PR_REFERENCE.format(number=3) not in prs_listed(world=world), "PR #3 was planned"
    checked_tick(world=world)
    assert world.main() == shas[2], "the tick that completed the upper landing moved the trunk"
    assert_landing_lines_once(world=world, shas=shas, with_issue=(2,))
    deploys = deploy_calls(world=world)
    assert deploys == [(CALL_DEPLOY, shas[2])], f"not one deploy, of the upper train {shas[2]}: {deploys}"


def _red_second_train(*, world: World, lower: Dict[int, str]) -> None:
    """The lower batch's train 2 red."""
    world.set_batch(lower, CI_SUCCESS, CI_FAILURE)


def _second_pr_dequeued(*, world: World, lower: Dict[int, str]) -> None:
    """The lower batch green, its PR 2 dequeued while its train ran."""
    world.set_batch(lower, CI_SUCCESS, CI_SUCCESS)
    _take_it_out_of_the_queue(host=world.host, number=2)


def _the_red_pr_left_the_queue(*, world: World, before: Snapshot) -> None:
    """PR 2, the culprit, carries `queue-failed` and no queue label."""
    assert dropped(world=world, number=2), f"the red PR #2 did not leave the queue: {world.host.labels_of(number=2)}"


def _the_dequeued_pr_is_untouched(*, world: World, before: Snapshot) -> None:
    """PR 2, dequeued, gained no label or comment, nor did its issue."""
    assert_unjudged(world=world, before=before, numbers=(2,))


#: AC-3.1's partial landings of the lower batch, and what each leaves on its PR 2.
PARTIAL_LANDINGS = [
    pytest.param(_red_second_train, _the_red_pr_left_the_queue, id="train-2-red"),
    pytest.param(_second_pr_dequeued, _the_dequeued_pr_is_untouched, id="pr-2-dequeued"),
]


@MADE_ON_BOTH_HOSTS
@pytest.mark.parametrize(argnames=("partial", "second_pr"), argvalues=PARTIAL_LANDINGS)
def test_a_partial_landing_rebuilds_the_stacked_batch(
    make_world: Callable[..., World], partial: Callable[..., None], second_pr: Callable[..., None]
) -> None:
    """`batch_size` 2: the lower batch #1, #1 #2 lands only its train 1 (its train 2 red, or PR 2 dequeued), the upper
    #3, #3 #4 green: one tick puts the trunk at the lower's train 1; PRs 3 and 4 are untouched (P2) and keep the queue
    label; no upper train is on the trunk; the same tick builds #3, #3 #4 on the new trunk (AC-3.1, AC-3.3, AC-3.4,
    AC-5.2)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 2})
    queue_prs(world=world, numbers=(1, 2, 3, 4))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1, 2), batch_listing(3, 4)], "the tick did not stack two batches"
    lower, upper = world.stack()
    first = git(world.origin, "rev-parse", lower[1])
    upper_shas = [git(world.origin, "rev-parse", branch) for branch in upper.values()]
    world.set_batch(upper, CI_SUCCESS, CI_SUCCESS)
    partial(world=world, lower=lower)
    before = checked_tick(world=world)
    assert world.main() == first, "the trunk is not the lower batch's train 1"
    second_pr(world=world, before=before)
    assert_unjudged(world=world, before=before, numbers=(3, 4))
    for number in (3, 4):
        assert QUEUE_LABEL in world.host.labels_of(number=number), f"PR #{number} left the queue"
    landed = [sha for sha in upper_shas if on_the_trunk(world=world, sha=sha)]
    assert not landed, f"a train of the batch on the partly landed one is on the trunk: {landed}"
    assert stack_prs(world=world) == [batch_listing(3, 4)], "the same tick did not build PRs 3 and 4 again"
    assert_stacked(world=world, stack=world.stack(), trunk=world.main())


def _lowest_red(*, world: World, stack: List[Dict[int, str]]) -> None:
    """The lowest batch red as well."""
    world.set_batch(stack[0], CI_FAILURE)


def _trunk_moved(*, world: World, stack: List[Dict[int, str]]) -> None:
    """The lowest batch green, and the trunk moved outside the queue."""
    world.set_batch(stack[0], CI_SUCCESS)
    world.push_main(path=STACK_FILES[3], text=OUTSIDE_PUSH_TEXT)


#: AC-3.2's cases: how the lowest batch lands nothing, the PRs left unjudged, and the stack the same tick builds.
NOTHING_LANDS_BELOW = [
    pytest.param(_lowest_red, (2, 3), [batch_listing(2), batch_listing(3)], id="lowest-red"),
    pytest.param(_trunk_moved, (1, 2, 3), [batch_listing(1), batch_listing(2), batch_listing(3)], id="trunk-moved"),
]


@pytest.mark.parametrize(argnames=("below", "unjudged", "rebuilt"), argvalues=NOTHING_LANDS_BELOW)
def test_a_batch_below_that_lands_nothing_abandons_the_stack(
    make_world: Callable[..., World], below: Callable[..., None], unjudged: Tuple[int, ...], rebuilt: List[List[str]]
) -> None:
    """Setting 3, `batch_size` 1, three stacked batches of PRs 1, 2 and 3, the upper two red: when the lowest is red,
    PRs 2 and 3 are untouched (P2) and the same tick builds #2 on the trunk and stacks #3 on it; when the trunk moved,
    PRs 1, 2 and 3 are untouched and the same tick builds #1 on the moved trunk, #2 on it and #3 on that (AC-3.1,
    AC-3.2, AC-3.3)."""
    world = stacked_world(make_world=make_world, slots=3, settings={BATCH_SIZE: 1})
    queue_prs(world=world, numbers=(1, 2, 3))
    checked_tick(world=world)
    expected = [batch_listing(1), batch_listing(2), batch_listing(3)]
    assert stack_prs(world=world) == expected, "the tick did not stack three batches"
    stack = world.stack()
    abandoned = set(world.train_commits())
    world.set_batch(stack[1], CI_FAILURE)
    world.set_batch(stack[2], CI_FAILURE)
    below(world=world, stack=stack)
    before = checked_tick(world=world)
    assert_unjudged(world=world, before=before, numbers=unjudged)
    left = sorted(abandoned & set(world.train_commits()))
    assert not left, f"a train of a batch that landed nothing, or of one on it, is still in flight: {left}"
    assert stack_prs(world=world) == rebuilt, "the same tick did not build the abandoned PRs again"
    assert_stacked(world=world, stack=world.stack(), trunk=world.main())


#: AC-4.2's settings and what a tick beside a pending lone solo train builds: no batch at 1, a batch of PR 2 at 2.
SOLO_SLOT_CASES = [
    pytest.param(1, [], id="setting-1"),
    pytest.param(2, [batch_listing(2)], id="setting-2"),
]


@pytest.mark.parametrize(argnames=("slots", "beside"), argvalues=SOLO_SLOT_CASES)
def test_a_solo_holds_the_slot_only_at_one(
    make_world: Callable[..., World], slots: int, beside: List[List[str]]
) -> None:
    """PR 1 on its retry alone makes a lone solo train; PR 2 enqueued, the next tick, with the solo train pending,
    builds no batch at setting 1 and a batch of #2 on the trunk at setting 2, and no second solo train (AC-4.2)."""
    world = stacked_world(make_world=make_world, slots=slots)
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    checked_tick(world=world)
    solo = world.solo_branch()
    assert world.stack() == [], "a batch was built beside the lone solo train"
    world.set_train(branch=solo, state=CI_PENDING)
    world.pr(number=2, path="b.txt", text="b changed\n")
    checked_tick(world=world)
    assert stack_prs(world=world) == beside, f"at setting {slots} the tick beside the pending solo train: {beside}"
    assert_stacked(world=world, stack=world.stack(), trunk=world.main())
    assert world.solo_branches() == [solo], "a second solo train was built"


def test_a_solo_train_waits_only_for_the_batch_on_its_base(make_world: Callable[..., World]) -> None:
    """Setting 2, `batch_size` 1, `retry_culprit_once` true: PR 1 on its retry, PRs 2 and 3 make a solo train of PR 1,
    the lower #2 and the upper #3; the lower and the solo train green, the upper pending: one tick lands the lower,
    ends PR 1's retry (one solo-passed comment, the queue label kept, the retried label gone, no solo train) and keeps
    the upper (AC-4.3)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1, RETRY_CULPRIT_ONCE: True})
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    queue_prs(world=world, numbers=(2, 3))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(2), batch_listing(3)], "the tick did not stack two batches"
    lower, upper = world.stack()
    solo = world.solo_branch()
    assert world.trailer(branch=solo, name=STEWARD_PRS_TRAILER) == batch_listing(1)[0], "the solo train is not PR 1's"
    landed = last_sha(world=world, trains=lower)
    solo_sha = git(world.origin, "rev-parse", solo)
    world.set_batch(lower, CI_SUCCESS)
    world.set_train(branch=solo, state=CI_SUCCESS)
    world.set_batch(upper, CI_PENDING)
    checked_tick(world=world)
    assert world.main() == landed, "the trunk is not the lower batch's train"
    mark = SOLO_PASSED_MARK_LITERAL.format(sha=solo_sha)
    passed = [text for text in world.host.pr_comments[1] if mark in text]
    assert len(passed) == 1 and SOLO_PASSED_PHRASE in passed[0], f"no single solo-passed comment: {passed}"
    labels = world.host.labels_of(number=1)
    assert QUEUE_LABEL in labels and RETRIED_LABEL not in labels, f"PR 1's retry did not end: {labels}"
    assert world.solo_branches() == [], "the passed solo train is still in flight"
    stack = world.stack()
    assert stack and stack[0] == upper, f"the upper batch was not kept at the bottom of the stack: {stack}"


#: One `wait_landed` call of the due rows (AC-2.7, AC-4.4, UB-8): it waits and polls this long, in seconds, and judges
#: the queue at every poll (`eval_seconds` 0) until it nudges; nothing lands in it, so it times out.
WAIT_TIMEOUT_SECONDS = 0.05
WAIT_POLL_SECONDS = 0.01
WAIT_EVAL_SECONDS = 0
#: The due rows' settings beside the in-flight setting: a landing decision due is nudged at once (landing grace 0).
DUE_AT_ONCE: Dict[str, object] = {LANDING_GRACE_MINUTES: 0}
#: The file PR 5 changes, one no PR of `STACK_FILES` changes (the seed lacks it: the PR creates it).
FIFTH_PR_FILE = "e.txt"


def waited_ticks(*, world: World, number: int) -> int:
    """How many steward ticks one `wait_landed` call for PR `number` dispatched; the call times out, since nothing
    lands while it waits."""
    before = world.host.calls.count(CALL_TICK)
    code = steward_of(world=world).wait_landed(
        number=number,
        timeout_seconds=WAIT_TIMEOUT_SECONDS,
        poll_seconds=WAIT_POLL_SECONDS,
        eval_seconds=WAIT_EVAL_SECONDS,
    )
    assert code == ms.EXIT_WAIT_TIMEOUT, f"wait-landed for PR #{number} ended with {code}, not the timeout"
    return world.host.calls.count(CALL_TICK) - before


def assert_eligible(*, world: World, number: int) -> None:
    """The queue would take PR `number` now (`Steward.check`)."""
    admitted, why = steward_of(world=world).check(number=number)
    assert admitted, f"PR #{number} is not eligible: {why}"


def _the_upper_batch_green_over_a_pending_lower(*, make_world: Callable[..., World]) -> None:
    """Setting 2, `batch_size` 1, the lower batch #1 and the upper #2: with the upper green and the lower pending,
    `wait_landed` for PR 2 dispatches no tick; with the lower green too, one (AC-2.7, UB-8)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1, **DUE_AT_ONCE})
    queue_prs(world=world, numbers=(1, 2))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1), batch_listing(2)], "the tick did not stack two batches"
    lower, upper = world.stack()
    world.set_batch(upper, CI_SUCCESS)
    world.set_batch(lower, CI_PENDING)
    assert waited_ticks(world=world, number=2) == 0, "a tick was dispatched for PR #2 while the batch below it runs"
    world.set_batch(lower, CI_SUCCESS)
    assert waited_ticks(world=world, number=2) == 1, "no single tick was dispatched once the batch below finished"


def _a_queued_pr_beside_a_free_slot(*, make_world: Callable[..., World]) -> None:
    """Setting 2, one batch #1, #1 #2 pending, PR 3 queued after it and eligible: the stack has a free slot, so
    `wait_landed` for PR 3 dispatches one tick (AC-2.7, UB-8)."""
    world = stacked_world(make_world=make_world, slots=2, settings=DUE_AT_ONCE)
    queue_prs(world=world, numbers=(1, 2))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1, 2)], "the tick did not build one batch of PRs 1 and 2"
    (lower,) = world.stack()
    world.set_batch(lower, CI_PENDING, CI_PENDING)
    queue_prs(world=world, numbers=(3,))
    assert_eligible(world=world, number=3)
    assert waited_ticks(world=world, number=3) == 1, "no single tick was dispatched for PR #3 beside a free slot"


def _a_queued_pr_beside_a_full_stack(*, make_world: Callable[..., World]) -> None:
    """Setting 2, `batch_size` 2, the lower batch #1, #1 #2 and the upper #3, #3 #4 both pending, PR 5 queued after
    them and eligible: the stack has no free slot, so `wait_landed` for PR 5 dispatches no tick (AC-2.7, UB-8)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 2, **DUE_AT_ONCE})
    queue_prs(world=world, numbers=(1, 2, 3, 4))
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1, 2), batch_listing(3, 4)], "the tick did not stack two batches"
    lower, upper = world.stack()
    world.set_batch(lower, CI_PENDING, CI_PENDING)
    world.set_batch(upper, CI_PENDING, CI_PENDING)
    world.pr(number=5, path=FIFTH_PR_FILE, text="change 5\n")
    assert_eligible(world=world, number=5)
    assert waited_ticks(world=world, number=5) == 0, "a tick was dispatched for PR #5 while the stack has no free slot"


def _a_solo_train_beside_its_green_base_batch(*, make_world: Callable[..., World]) -> None:
    """Setting 2, `batch_size` 1: PR 1 on its retry, PRs 2 and 3 make a solo train of PR 1 and the lower #2, both on
    the trunk, and the upper #3 on the lower; with the solo train and the lower green and the upper pending,
    `wait_landed` for PR 1 dispatches one tick (AC-4.4, UB-8)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 1, **DUE_AT_ONCE})
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    queue_prs(world=world, numbers=(2, 3))
    trunk = world.main()
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(2), batch_listing(3)], "the tick did not stack two batches"
    lower, upper = world.stack()
    assert_stacked(world=world, stack=[lower, upper], trunk=trunk)
    solo = world.solo_branch()
    assert world.trailer(branch=solo, name=STEWARD_PRS_TRAILER) == batch_listing(1)[0], "the solo train is not PR 1's"
    assert world.trailer(branch=solo, name=BASE_TRAILER_LITERAL) == trunk, "the solo train is not on the trunk"
    world.set_train(branch=solo, state=CI_SUCCESS)
    world.set_batch(lower, CI_SUCCESS)
    world.set_batch(upper, CI_PENDING)
    assert waited_ticks(world=world, number=1) == 1, "no single tick was dispatched once the batch on its base finished"


def _a_queued_pr_beside_a_solo_train_at_one(*, make_world: Callable[..., World]) -> None:
    """Setting 1: PR 1 on its retry alone makes a lone solo train, pending; PR 2, queued after it and eligible, finds
    the one slot held by the solo train, so `wait_landed` for PR 2 dispatches no tick (AC-2.7, UB-8)."""
    world = stacked_world(make_world=make_world, slots=1, settings=DUE_AT_ONCE)
    world.pr(number=1, path="a.txt", text="a changed\n", labels=(QUEUE_LABEL, RETRIED_LABEL))
    checked_tick(world=world)
    solo = world.solo_branch()
    assert world.stack() == [], "a batch was built beside the lone solo train"
    world.set_train(branch=solo, state=CI_PENDING)
    world.pr(number=2, path="b.txt", text="b changed\n")
    assert_eligible(world=world, number=2)
    assert waited_ticks(world=world, number=2) == 0, "a tick was dispatched for PR #2 while a solo train holds the slot"


#: AC-2.7's, AC-4.4's and UB-8's cases of `wait_landed`, by what is in flight when it is called.
WAIT_BELOW_CASES = [
    pytest.param(_the_upper_batch_green_over_a_pending_lower, id="upper-green-over-a-pending-lower"),
    pytest.param(_a_queued_pr_beside_a_free_slot, id="queued-pr-beside-a-free-slot"),
    pytest.param(_a_queued_pr_beside_a_full_stack, id="queued-pr-beside-a-full-stack"),
    pytest.param(_a_solo_train_beside_its_green_base_batch, id="solo-beside-its-green-base-batch"),
    pytest.param(_a_queued_pr_beside_a_solo_train_at_one, id="setting-1-queued-pr-beside-a-solo"),
]


@pytest.mark.parametrize(argnames="case", argvalues=WAIT_BELOW_CASES)
def test_wait_landed_waits_for_the_batch_below(make_world: Callable[..., World], case: Callable[..., None]) -> None:
    """`wait-landed`, its landing grace 0, nudges a tick for a PR of an ordinary batch only once no train of its batch
    or of a batch below it is pending or missing, for a queued PR in no train only while the stack has a free slot (at
    setting 1 a solo train in flight holds it), and for the PR of a solo train once the ordinary batch on its base has
    finished CI, whatever a batch stacked above that one does; at most one tick per call (AC-2.7, AC-4.4, UB-8)."""
    case(make_world=make_world)


#: The member of a `status --json` train entry naming its batch's base (issue #102 design D11), the member listing
#: the issues awaiting verification, and the members `status --json` holds (UB-9).
STATUS_FIELD_BASE = "base"
STATUS_FIELD_AWAITING = "awaiting_verification"
STATUS_FIELDS = (STATUS_FIELD_TRUNK, STATUS_FIELD_QUEUE, STATUS_FIELD_BATCHES, STATUS_FIELD_AWAITING)


def status_train(*, index: int, branch: str, prs: List[int], base: str) -> Dict[str, Any]:
    """The `status --json` entry of train `index` on `branch`, listing `prs`, its CI pending, in a batch built on
    `base`: today's members and `base` (AC-2.8, design D11)."""
    return {
        STATUS_FIELD_TRAIN: index,
        STATUS_FIELD_BRANCH: branch,
        STATUS_FIELD_PRS: prs,
        STATUS_FIELD_CI: CI_PENDING,
        STATUS_FIELD_BASE: base,
    }


def test_status_names_each_batch_base(make_world: Callable[..., World], capsys: pytest.CaptureFixture[str]) -> None:
    """Setting 2, `batch_size` 2, the lower batch #1, #1 #2 and the upper #3: `status --json` gives each train entry
    `base`, the trunk for every train of the lower batch and the lower batch's last train for the upper, beside
    `train`, `branch`, `prs` and `ci`, and still holds `trunk`, `queue`, `batches` and `awaiting_verification`
    (AC-2.8, UB-9)."""
    world = stacked_world(make_world=make_world, slots=2, settings={BATCH_SIZE: 2})
    queue_prs(world=world, numbers=(1, 2, 3))
    trunk = world.main()
    checked_tick(world=world)
    assert stack_prs(world=world) == [batch_listing(1, 2), batch_listing(3)], "the tick did not stack two batches"
    lower, upper = world.stack()
    capsys.readouterr()
    assert steward_of(world=world).status(as_json=True) == ms.EXIT_OK
    data = json.loads(s=capsys.readouterr().out)
    absent = [field for field in STATUS_FIELDS if field not in data]
    assert not absent, f"status --json no longer holds {absent}: {sorted(data)}"
    entries = [entry for trains in data[STATUS_FIELD_BATCHES].values() for entry in trains]
    unnamed = [entry.get(STATUS_FIELD_BRANCH) for entry in entries if STATUS_FIELD_BASE not in entry]
    assert entries and not unnamed, f"status --json gives no {STATUS_FIELD_BASE!r} for the train entries of {unnamed}"
    assert data[STATUS_FIELD_TRUNK] == trunk, "status --json names another trunk"
    queue = [(row[STATUS_FIELD_PR], row[STATUS_FIELD_STATE]) for row in data[STATUS_FIELD_QUEUE]]
    assert queue == [(1, ELIGIBLE), (2, ELIGIBLE), (3, ELIGIBLE)], data[STATUS_FIELD_QUEUE]
    upper_base = last_sha(world=world, trains=lower)
    expected = {
        batch_and_index(branch=lower[1])[0]: [
            status_train(index=1, branch=lower[1], prs=[1], base=trunk),
            status_train(index=2, branch=lower[2], prs=[1, 2], base=trunk),
        ],
        batch_and_index(branch=upper[1])[0]: [status_train(index=1, branch=upper[1], prs=[3], base=upper_base)],
    }
    assert data[STATUS_FIELD_BATCHES] == expected, data[STATUS_FIELD_BATCHES]
    assert data[STATUS_FIELD_AWAITING] == [], data[STATUS_FIELD_AWAITING]


# -------------------------------------------------------------------------------------------- the watcher


def landed_world(world: World, body: str) -> str:
    world.pr(1, "a.txt", "a changed\n")
    world.host.issues[101].body = body
    world.host.issues[101].comments.append(
        world.host.stored_comment(text="merge-steward: claim-started 2026-10-26T08:00:00Z")
    )
    world.tick()
    world.set_trains("success")
    world.tick()
    return world.main()


@ON_BOTH_HOSTS
def test_a_green_deploy_containing_the_landing_verifies_and_closes(world: World) -> None:
    sha = landed_world(world, "- [x] implement\n- [ ] the dev check passes (post-deploy)\n")
    world.verdict(sha, "success")
    issue = world.host.issues[101]
    assert issue.state == "closed"
    assert "- [x] the dev check passes (post-deploy)" in issue.body
    assert "verified" in issue.labels and "awaiting-verification" not in issue.labels
    assert "in-progress" not in issue.labels
    closing = issue.comments[-1]
    assert "verified" in closing and "2/2" in closing and "Time spent" in closing


@ON_BOTH_HOSTS
def test_the_verdict_is_idempotent(world: World) -> None:
    sha = landed_world(world, "- [x] implement\n")
    world.verdict(sha, "success")
    count = len(world.host.issues[101].comments)
    world.host.issues[101].state = "open"
    world.host.issues[101].labels.append("awaiting-verification")
    world.verdict(sha, "success")
    assert len(world.host.issues[101].comments) == count


@ON_BOTH_HOSTS
def test_an_issue_waits_for_every_pr_it_queued(world: World) -> None:
    world.pr(2, "b.txt", "b changed\n", labels=())  # the issue's second PR, still open and not yet queued
    sha = landed_world(world, "- [x] implement\n")
    world.host.issues[101].comments.append(world.host.stored_comment(text="merge-steward: queued PR #2"))
    world.verdict(sha, "success")
    issue = world.host.issues[101]
    assert issue.state == "open" and "awaiting-verification" in issue.labels


@ON_BOTH_HOSTS
def test_an_interrupted_verdict_is_completed_by_the_next_one(world: World) -> None:
    sha = landed_world(world, "- [x] implement\n")
    world.host.fail_once["issue_close"] = 1
    with pytest.raises(ms.HostError):
        world.verdict(sha, "success")
    issue = world.host.issues[101]
    assert issue.state == "open" and "awaiting-verification" in issue.labels, "still a candidate"
    world.verdict(sha, "success")
    issue = world.host.issues[101]
    assert issue.state == "closed" and "awaiting-verification" not in issue.labels
    assert sum("merge-steward: verified" in c for c in issue.comments) == 1


@ON_BOTH_HOSTS
def test_open_checklist_items_keep_the_issue_open_for_a_session(world: World) -> None:
    sha = landed_world(world, "- [x] implement\n- [ ] update the operator guide\n")
    world.verdict(sha, "success")
    issue = world.host.issues[101]
    assert issue.state == "open" and "needs-closeout" in issue.labels and "verified" in issue.labels
    assert "update the operator guide" in issue.comments[-1]


@ON_BOTH_HOSTS
def test_a_red_deploy_returns_only_the_covered_issues(world: World) -> None:
    sha = landed_world(world, "- [x] implement\n")
    world.host.add_issue(190, labels=["awaiting-verification"], comments=["merge-steward: landed " + "f" * 40])
    world.verdict(sha, "failure")
    covered = world.host.issues[101]
    assert {"verification-failed", "needs-rework"} <= set(covered.labels) and covered.state == "open"
    assert world.host.assignees[101] == []
    assert world.host.issues[190].labels == ["awaiting-verification"], "a landing the deploy does not contain"


def status_body(world: World) -> str:
    numbers = world.host.issues_with_label_any_state("delivery-status")
    assert len(numbers) == 1, "exactly one delivery-status issue"
    status = world.host.issues[numbers[0]]
    assert status.state == "closed", "kept closed, so no worker selects it"
    return status.body


@ON_BOTH_HOSTS
def test_an_issue_landed_into_a_red_environment_is_not_blamed(world: World) -> None:
    first = landed_world(world, "- [x] implement\n")
    world.verdict(first, "failure")  # the streak starts: #101 landed since the last green deploy — a suspect
    assert "needs-rework" in world.host.issues[101].labels
    assert f"merge-steward: dev red-since {first}" in status_body(world)
    world.pr(2, "b.txt", "b changed\n")
    world.host.issues[102].body = "- [x] implement\n"
    world.tick()
    world.set_trains("success")
    world.tick()
    second = world.main()
    world.verdict(second, "failure")  # still red: #102 landed AFTER the streak began
    issue = world.host.issues[102]
    assert "needs-rework" not in issue.labels and "verification-failed" not in issue.labels
    assert "awaiting-verification" in issue.labels and issue.state == "open"
    assert sum("red since" in c for c in issue.comments) == 1
    world.verdict(second, "failure")
    assert sum("red since" in c for c in world.host.issues[102].comments) == 1, "the streak note is posted once"
    world.verdict(second, "success")
    assert world.host.issues[102].state == "closed" and world.host.issues[101].state == "closed"
    body = status_body(world)
    assert f"merge-steward: dev last-green {second}" in body and "red-since" not in body


def test_a_late_red_verdict_for_an_older_deploy_starts_no_streak(world: World) -> None:
    older = world.main()
    newer = landed_world(world, "- [x] implement\n")
    world.verdict(newer, "success")
    world.verdict(older, "failure")  # a re-run of an OLD deploy reports red after the newer green
    assert "red-since" not in status_body(world)


def test_a_status_body_saved_with_crlf_still_parses() -> None:
    body = "preamble\r\n\r\nmerge-steward: dev red-since " + "a" * 40 + " 2026-11-02T10:00:00Z\r\n"
    body += "merge-steward: prod last-green " + "b" * 40 + " 2026-11-02T09:00:00Z\r\n"
    lines = ms.Steward._status_lines(body)
    assert set(lines) == {("dev", "red-since"), ("prod", "last-green")}


def test_a_first_red_deploy_still_returns_the_issues_it_contains(world: World) -> None:
    sha = landed_world(world, "- [x] implement\n")
    world.verdict(sha, "failure")
    assert {"verification-failed", "needs-rework"} <= set(world.host.issues[101].labels)


def test_a_deploy_older_than_the_landing_does_not_cover_it(world: World) -> None:
    old = world.main()
    sha = landed_world(world, "- [x] implement\n")
    assert old != sha
    world.verdict(old, "success")
    assert world.host.issues[101].state == "open"
    assert "awaiting-verification" in world.host.issues[101].labels


def test_verification_none_verifies_at_landing(make_world) -> None:
    world = make_world(verification="none")
    world.pr(1, "a.txt", "a changed\n")
    world.host.issues[101].body = "- [x] implement\n"
    world.tick()
    world.set_trains("success")
    world.tick()
    assert world.host.issues[101].state == "closed"
    assert not [c for c in world.host.calls if c[0] == "deploy"]


@ON_BOTH_HOSTS
def test_record_landing_serves_a_direct_merge(world: World) -> None:
    head = world.pr(1, "a.txt", "a changed\n")
    world.host.prs[1]["merge"] = head
    report = ms.Report()
    code = ms.Steward(world.settings, world.git, world.host, report).record_landing(1)
    assert code == ms.EXIT_OK
    assert any(f"merge-steward: landed {head}" in c for c in world.host.issues[101].comments)
    assert "awaiting-verification" in world.host.issues[101].labels


def test_enqueue_refuses_red_ci_and_accepts_green(world: World) -> None:
    world.pr(1, "a.txt", "a changed\n", ci="failure", labels=())
    steward = ms.Steward(world.settings, world.git, world.host, ms.Report())
    assert steward.enqueue(1, allow_pending=False) == ms.EXIT_REFUSED
    assert "queue" not in world.host.labels_of(1)
    world.host.prs[1]["ci"] = "success"
    assert steward.enqueue(1, allow_pending=False) == ms.EXIT_OK
    assert "queue" in world.host.labels_of(1) and ("tick", None) in world.host.calls


# ------------------------------------------------------------------------------------------ pure functions


def test_issue_references_tell_closing_keywords_apart() -> None:
    text = "Refs #12, #16, closes #13 and Fixes: #14\nPart of #15\nRelated to #17\nhotfix #18"
    assert ms.referenced_issues(text) == ([12, 13, 14, 16], [13, 14])


def test_closing_keywords_are_read_as_both_hosts_read_them() -> None:
    assert ms.referenced_issues("Implements group/proj#9; fixing https://gl/g/p/-/issues/8")[1] == [8, 9]
    assert ms.closing_line("subject\n\nResolves: #4 and #5") == "Resolves: #4 and #5"
    assert ms.closing_line("prefix #3, a hotfix #4, see #5") is None


def test_a_ci_clone_url_yields_host_and_project_without_its_token() -> None:
    url = "https://gitlab-ci-token:s3cret@gitlab.example.com/group/sub/proj.git"  # pragma: allowlist secret
    assert ms.host_and_path(url) == ("https://gitlab.example.com", "group/sub/proj")
    assert "s3cret" not in ms.redact(url)
    assert ms.host_and_path("git@github.com:owner/repo.git") == ("https://github.com", "owner/repo")
    assert ms.host_and_path("ssh://git@gitlab.example.com:2222/g/p.git") == ("https://gitlab.example.com", "g/p")


def test_the_deployed_commit_is_read_from_the_event_file() -> None:
    sha = "0123456789abcdef0123456789abcdef01234567"  # pragma: allowlist secret — a fake commit id
    assert ms.deployed_sha({"inputs": {"sha": sha}, "after": "f" * 40}) == sha, "a dispatch names its commit"
    assert ms.deployed_sha({"after": sha}) == sha, "a trunk push deploys the pushed commit"
    for bad in ({"inputs": {"sha": "main"}}, {"inputs": {"sha": sha + '"; rm -rf /'}}, {}):
        with pytest.raises(ms.ConfigError):
            ms.deployed_sha(bad)


def test_a_sign_in_page_is_a_host_error_not_a_crash(monkeypatch) -> None:
    class Page:
        headers = {"Content-Type": "text/html"}

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self) -> bytes:
            return b"<html><title>Sign in</title></html>"

    monkeypatch.setattr(ms, "_OPENER", None)
    monkeypatch.setattr(ms, "urlopen", lambda request, timeout=30: Page())
    with pytest.raises(ms.HostError, match="cookie_file"):
        ms.http_json("GET", "https://gitlab.example.invalid/api/v4/projects/1", {})


def test_a_cookie_file_is_sent_with_every_request(monkeypatch, tmp_path: Path) -> None:
    jar = tmp_path / "cookies.txt"
    jar.write_text("# Netscape HTTP Cookie File\n.example.invalid\tTRUE\t/\tTRUE\t0\tsession\tabc\n")
    monkeypatch.setattr(ms, "_OPENER", None)
    ms.use_cookie_file(jar)
    assert ms._OPENER is not None
    with pytest.raises(ms.ConfigError):
        ms.use_cookie_file(tmp_path / "absent.txt")


def test_a_failed_deploy_job_allowed_to_fail_is_not_a_failure() -> None:
    api = ms.GitLabAPI.__new__(ms.GitLabAPI)
    jobs: List[Dict[str, Any]] = [
        {"name": "deploy", "status": "success"},
        {"name": "e2e", "status": "failed", "allow_failure": True, "failure_reason": "script_failure"},
    ]
    api._pages = lambda path, limit=30: jobs  # type: ignore[method-assign]
    assert api.deploy_conclusion("7", ["deploy", "e2e"]) == "success"
    jobs[1]["allow_failure"] = False
    assert api.deploy_conclusion("7", ["deploy", "e2e"]) == "failure"


#: The JSON members of the adapters' comment and issue payloads, and what the recorded requests name.
FIELD_BODY = "body"
FIELD_TITLE = "title"
FIELD_DESCRIPTION = "description"
FIELD_LABELS = "labels"
FIELD_NUMBER = "number"
FIELD_IID = "iid"
TARGET_NUMBER = 5
CREATED_NUMBER = 7
STATUS_LABEL = "delivery-status"
#: A steward comment that holds an HTML comment of its own which is not the comment marker.
STEWARD_COMMENT = (
    "merge-steward: this PR left the queue — CI failed on the train that added it to the trunk. "
    "<!-- merge-steward-culprit:" + "a" * 40 + " -->"
)
STATUS_BODY = ms.STATUS_PREAMBLE + "\n\nmerge-steward: dev last-green " + "b" * 40 + " 2026-11-02T09:00:00Z"
RecordedRequest = Tuple[str, str, Any]


def recording_adapter(adapter_class: Any) -> Tuple[Any, List[RecordedRequest]]:
    """An adapter built with `__new__` (no token, no remote) whose `_call` is replaced on the instance by a recorder:
    every request the adapter would send, as (method, path, payload), and none sent."""
    api = adapter_class.__new__(adapter_class)
    sent: List[RecordedRequest] = []

    def record(method: str, path: str, payload: Any = None) -> Any:
        sent.append((method, path, payload))
        return {FIELD_NUMBER: CREATED_NUMBER, FIELD_IID: CREATED_NUMBER}

    api._call = record
    return api, sent


COMMENT_POSTS = [
    pytest.param(ms.GitHubAPI, "pr_comment", f"/issues/{TARGET_NUMBER}/comments", id="GitHubAPI.pr_comment"),
    pytest.param(ms.GitHubAPI, "issue_comment", f"/issues/{TARGET_NUMBER}/comments", id="GitHubAPI.issue_comment"),
    pytest.param(ms.GitLabAPI, "pr_comment", f"/merge_requests/{TARGET_NUMBER}/notes", id="GitLabAPI.pr_comment"),
    pytest.param(ms.GitLabAPI, "issue_comment", f"/issues/{TARGET_NUMBER}/notes", id="GitLabAPI.issue_comment"),
]


@pytest.mark.parametrize(argnames=("adapter_class", "method", "path"), argvalues=COMMENT_POSTS)
def test_a_steward_comment_is_sent_as_its_marked_text(adapter_class: Any, method: str, path: str) -> None:
    """The comment's body is the text, a blank line and the comment marker, the marker exactly once (AC-3.1)."""
    api, sent = recording_adapter(adapter_class=adapter_class)
    getattr(api, method)(number=TARGET_NUMBER, text=STEWARD_COMMENT)
    assert sent == [("POST", path, {FIELD_BODY: literal_marked(text=STEWARD_COMMENT)})]
    assert sent[0][2][FIELD_BODY].count(COMMENT_MARKER_LITERAL) == 1


@pytest.mark.parametrize(argnames=("adapter_class", "method", "path"), argvalues=COMMENT_POSTS)
def test_an_already_marked_steward_comment_is_sent_unchanged(adapter_class: Any, method: str, path: str) -> None:
    """The unmarked text gains the comment marker; the same text already marked, and a text that quotes the marker
    inside it, are sent as they are (AC-3.2): no comment carries the marker twice."""
    api, sent = recording_adapter(adapter_class=adapter_class)
    marked = literal_marked(text=STEWARD_COMMENT)
    quoting = "A person quoted " + COMMENT_MARKER_LITERAL + " in the middle of a comment."
    for text in (STEWARD_COMMENT, marked, quoting):
        getattr(api, method)(number=TARGET_NUMBER, text=text)
    assert {(verb, where) for verb, where, _payload in sent} == {("POST", path)}
    bodies = [payload for _verb, _where, payload in sent]
    assert bodies == [{FIELD_BODY: marked}, {FIELD_BODY: marked}, {FIELD_BODY: quoting}]
    assert [body[FIELD_BODY].count(COMMENT_MARKER_LITERAL) for body in bodies] == [1, 1, 1]


@pytest.mark.parametrize(
    argnames=("adapter_class", "payload"),
    argvalues=[
        pytest.param(
            ms.GitHubAPI,
            {FIELD_TITLE: ms.STATUS_TITLE, FIELD_BODY: ms.STATUS_PREAMBLE, FIELD_LABELS: [STATUS_LABEL]},
            id="GitHubAPI",
        ),
        pytest.param(
            ms.GitLabAPI,
            {FIELD_TITLE: ms.STATUS_TITLE, FIELD_DESCRIPTION: ms.STATUS_PREAMBLE, FIELD_LABELS: STATUS_LABEL},
            id="GitLabAPI",
        ),
    ],
)
def test_the_steward_creates_an_issue_with_its_text_as_given(adapter_class: Any, payload: Dict[str, Any]) -> None:
    """An issue's title and description are not comment writes: `issue_create` sends them unmarked (UB-1)."""
    api, sent = recording_adapter(adapter_class=adapter_class)
    assert api.issue_create(title=ms.STATUS_TITLE, body=ms.STATUS_PREAMBLE, labels=[STATUS_LABEL]) == CREATED_NUMBER
    assert sent == [("POST", "/issues", payload)]


@pytest.mark.parametrize(
    argnames=("adapter_class", "expected"),
    argvalues=[
        pytest.param(ms.GitHubAPI, ("PATCH", f"/issues/{TARGET_NUMBER}", {FIELD_BODY: STATUS_BODY}), id="GitHubAPI"),
        pytest.param(
            ms.GitLabAPI, ("PUT", f"/issues/{TARGET_NUMBER}", {FIELD_DESCRIPTION: STATUS_BODY}), id="GitLabAPI"
        ),
    ],
)
def test_the_steward_rewrites_an_issue_body_as_given(adapter_class: Any, expected: RecordedRequest) -> None:
    """An issue's description is not a comment write: `issue_set_body` sends it unmarked (UB-1)."""
    api, sent = recording_adapter(adapter_class=adapter_class)
    api.issue_set_body(number=TARGET_NUMBER, body=STATUS_BODY)
    assert sent == [expected]


# ------------------------------------------------------------------- the claim label the steward retires

#: The claim label's prefix and the requests a release sends, written here: never computed by the code under test.
CLAIM_LABEL_PREFIX_LITERAL = "sff-claim-"
CLAIM_LABEL_PATH = f"/labels/{CLAIM_LABEL_PREFIX_LITERAL}{TARGET_NUMBER}"
IN_PROGRESS_LABEL = "in-progress"
FIELD_ASSIGNEES = "assignees"
FIELD_LOGIN = "login"
FIELD_REMOVE_LABELS = "remove_labels"
FIELD_ASSIGNEE_IDS = "assignee_ids"
#: GitLab's `assignee_ids` value that unassigns everyone.
UNASSIGN_EVERYONE = [0]
ASSIGNEE_LOGINS = ["worker-one", "worker-two"]
#: `http_json`'s answer to a `DELETE` the host answers `404` (no such label): success, an empty object.
DELETE_NOT_FOUND_ANSWER: Dict[str, Any] = {}
ISSUE_PATH = f"/issues/{TARGET_NUMBER}"
RecordedAnswers = Dict[Tuple[str, str], Any]


def answering_adapter(adapter_class: Any, answers: RecordedAnswers) -> Tuple[Any, List[RecordedRequest]]:
    """An adapter built as `recording_adapter` builds it, whose recorder answers a (method, path) named in `answers`
    with its answer and every other request with an empty object: every request recorded, none sent."""
    api = adapter_class.__new__(adapter_class)
    sent: List[RecordedRequest] = []

    def record(method: str, path: str, payload: Any = None) -> Any:
        sent.append((method, path, payload))
        return copy.deepcopy(answers.get((method, path), {}))

    api._call = record
    return api, sent


RELEASE_CLAIM_CASES = [
    pytest.param(
        ms.GitHubAPI,
        {
            ("DELETE", CLAIM_LABEL_PATH): DELETE_NOT_FOUND_ANSWER,
            ("GET", ISSUE_PATH): {FIELD_ASSIGNEES: [{FIELD_LOGIN: login} for login in ASSIGNEE_LOGINS]},
        },
        [
            ("DELETE", CLAIM_LABEL_PATH, None),
            ("GET", ISSUE_PATH, None),
            ("DELETE", f"{ISSUE_PATH}/labels/{IN_PROGRESS_LABEL}", None),
            ("DELETE", f"{ISSUE_PATH}/assignees", {FIELD_ASSIGNEES: ASSIGNEE_LOGINS}),
        ],
        id="GitHubAPI-assigned",
    ),
    pytest.param(
        ms.GitHubAPI,
        {("DELETE", CLAIM_LABEL_PATH): DELETE_NOT_FOUND_ANSWER, ("GET", ISSUE_PATH): {FIELD_ASSIGNEES: []}},
        [
            ("DELETE", CLAIM_LABEL_PATH, None),
            ("GET", ISSUE_PATH, None),
            ("DELETE", f"{ISSUE_PATH}/labels/{IN_PROGRESS_LABEL}", None),
        ],
        id="GitHubAPI-unassigned",
    ),
    pytest.param(
        ms.GitLabAPI,
        {("DELETE", CLAIM_LABEL_PATH): DELETE_NOT_FOUND_ANSWER},
        [
            ("DELETE", CLAIM_LABEL_PATH, None),
            ("PUT", ISSUE_PATH, {FIELD_REMOVE_LABELS: IN_PROGRESS_LABEL, FIELD_ASSIGNEE_IDS: UNASSIGN_EVERYONE}),
        ],
        id="GitLabAPI",
    ),
]


@pytest.mark.parametrize(argnames=("adapter_class", "answers", "expected"), argvalues=RELEASE_CLAIM_CASES)
def test_the_steward_release_retires_the_claim_label_first(
    adapter_class: Any, answers: RecordedAnswers, expected: List[RecordedRequest]
) -> None:
    """`issue_release_claim` deletes the claim label `sff-claim-<N>` by name first — a `404` (none) answered as
    `http_json` answers it — then sends today's requests in today's order (AC-3.6, UB-5): GitHub the issue read, the
    in-progress label's removal and, when there are any, the assignees' removal; GitLab its one `PUT`."""
    api, sent = answering_adapter(adapter_class=adapter_class, answers=answers)
    api.issue_release_claim(number=TARGET_NUMBER, in_progress_label=IN_PROGRESS_LABEL)
    assert sent == expected


def test_the_steward_carries_the_claim_label_prefix() -> None:
    """The steward imports no wrapper, so it carries its own copy of the claim label's prefix, pinned to the test's
    literal as the wrappers' copies are (AC-3.6)."""
    assert hasattr(ms, "CLAIM_LABEL_PREFIX"), "merge_steward.CLAIM_LABEL_PREFIX is missing: no claim label is named"
    assert ms.CLAIM_LABEL_PREFIX == CLAIM_LABEL_PREFIX_LITERAL


def test_the_github_api_root_is_derived_from_the_remote() -> None:
    assert ms.github_api_root("https://github.com") == "https://api.github.com"
    assert ms.github_api_root("https://ghe.corp.example") == "https://ghe.corp.example/api/v3"


#: The token file the accessor reads before `config/gitlab.json` (design D7), a fake token in it, and the ignore
#: rules of a project that keeps both files out of git.
TOKEN_FILE = Path("credentials") / "gitlab-pat.txt"
TOKEN_FILE_TOKEN = "glpat-test-only-2222"  # pragma: allowlist secret
IGNORED_TOKEN_SOURCES = "config/gitlab.json\ncredentials/\n"


def test_a_token_is_never_read_from_a_tracked_file(monkeypatch, tmp_path: Path) -> None:
    """For host gitlab without a token option, the token comes from the accessor's `gitlab_token` only (AC-6.3): the
    token of a `config/gitlab.json` git does not ignore is refused, that token is taken once git ignores the file, and
    the token file's token is taken before it once the token file holds one."""
    root = tmp_path / "project"
    git(tmp_path, "init", "-b", "main", root.as_posix())
    (root / "config").mkdir()
    (root / "config" / "gitlab.json").write_text(json.dumps({"token": "glpat-x"}), encoding="utf-8")
    monkeypatch.setattr(ms, "ROOT", root)
    settings = ms.load_settings(tmp_path / "absent.json")
    settings.host = "gitlab"
    args = ms.parse_args(["status"])
    with pytest.raises(ms.ConfigError, match="token-stdin"):
        ms.read_token(args, settings)
    (root / ".gitignore").write_text("config/gitlab.json\n", encoding="utf-8")
    assert ms.read_token(args, settings) == "glpat-x"
    token_file = root / TOKEN_FILE
    token_file.parent.mkdir()
    token_file.write_text(TOKEN_FILE_TOKEN + "\n", encoding="utf-8")
    (root / ".gitignore").write_text(IGNORED_TOKEN_SOURCES, encoding="utf-8")
    assert ms.read_token(args, settings) == TOKEN_FILE_TOKEN, f"the token in {TOKEN_FILE.as_posix()} is not taken first"


def test_checklist_counts_ignore_fenced_examples() -> None:
    body = "- [x] one\n```\n- [ ] not an item\n```\n* [ ] two\n"
    assert ms.checklist_counts(body) == (1, 2, ["two"])


def test_post_deploy_items_are_the_only_ones_ticked() -> None:
    body, count = ms.tick_post_deploy_items("- [ ] smoke on dev (post-deploy)\r\n- [ ] docs\r\n")
    assert count == 1 and body == "- [x] smoke on dev (post-deploy)\r\n- [ ] docs\r\n"


def test_the_last_landing_line_wins() -> None:
    assert ms.last_landing(["merge-steward: landed abcdef1 (PR #1)", "x\nmerge-steward: landed 1234567 (PR #2)"]) == (
        "1234567"
    )


#: An agent's hand-off note, whose last line is its `claim-started` line.
HAND_OFF_NOTE = (
    "Handed off: the PR is queued and the watcher verifies the issue after the deploy.\n"
    "merge-steward: queued PR #1\n"
    "merge-steward: claim-started 2026-10-26T08:00:00Z"
)
CLAIM_STARTED_AT = dt.datetime(year=2026, month=10, day=26, hour=8, minute=0, second=0, tzinfo=dt.timezone.utc)


@pytest.mark.parametrize(
    argnames=("comments", "landed"),
    argvalues=[
        (["merge-steward: landed abcdef1 (PR #1)", "x\nmerge-steward: landed 1234567 (PR #2)"], "1234567"),
        (["merge-steward: landed abcdef1 (PR #1)", "merge-steward: landed 1234567"], "1234567"),
        ([HAND_OFF_NOTE], None),
    ],
    ids=["the-last-line-wins", "a-landing-line-that-ends-its-comment", "no-landing"],
)
def test_the_last_landing_line_wins_on_marked_comments(comments: List[str], landed: Optional[str]) -> None:
    """`last_landing` reads the marked texts as it reads the comments themselves (AC-3.3)."""
    marked = [steward_marked(text=text) for text in comments]
    assert marked == [literal_marked(text=text) for text in comments]
    assert ms.last_landing(comments=marked) == ms.last_landing(comments=comments) == landed


@pytest.mark.parametrize(
    argnames=("comments", "started"),
    argvalues=[
        ([HAND_OFF_NOTE], CLAIM_STARTED_AT),
        (["merge-steward: claim-started 2026-10-25T08:00:00Z", HAND_OFF_NOTE], CLAIM_STARTED_AT),
        ([HAND_OFF_NOTE, "merge-steward: landed 1234567 (PR #1, train run n/a)"], CLAIM_STARTED_AT),
        (["merge-steward: queued PR #1"], None),
    ],
    ids=["a-hand-off-note-ending-in-its-claim", "the-last-claim-wins", "a-later-landing", "no-claim"],
)
def test_claim_started_reads_a_marked_hand_off_note(comments: List[str], started: Optional[dt.datetime]) -> None:
    """`claim_started` reads the marked texts as it reads the comments themselves, a hand-off note whose last line
    is its `claim-started` line included (AC-3.3)."""
    marked = [steward_marked(text=text) for text in comments]
    assert marked == [literal_marked(text=text) for text in comments]
    assert ms.claim_started(comments=marked) == ms.claim_started(comments=comments) == started


#: Today's refused delivery objects, each with its case id and the name its refusal holds (UB-4, AC-7.4). An unknown
#: host (R10) is refused by the accessor in the framework form and, its legacy value passed as held (AC-5.2), by
#: `_refuse_modes` in the legacy form; an empty `reference_keywords` (R11) passes the accessor's string-list check in
#: both forms and is refused by `_refuse_steward_shapes`.
REFUSED_DELIVERY_OBJECTS: List[Tuple[str, Dict[str, object], str]] = [
    ("unknown-steward-setting", {"merge": "steward", "steward": {"batch_sise": 3}}, "batch_sise"),
    ("unknown-merge-mode", {"merge": "queue"}, "queue"),
    ("unknown-verification-mode", {"verification": "maybe"}, "maybe"),
    ("train-prefix-without-a-dash", {"steward": {"train_prefix": "trains"}}, "train_prefix"),
    ("unknown-host", {"merge": "steward", "host": "bitbucket"}, "bitbucket"),
    ("empty-reference-keywords", {"merge": "steward", "steward": {"reference_keywords": []}}, "reference_keywords"),
]
#: The legacy form's own case: a `steward` that is not an object, which the accessor lists in `Settings.ignored` and
#: the steward refuses with today's message (design D7, D9).
LEGACY_REFUSED_DELIVERY_OBJECTS: List[Tuple[str, Dict[str, object], str]] = [
    ("steward-not-an-object", {"steward": "x"}, "'steward' must be an object"),
]
CONFIGURATION_CASES = [
    pytest.param(form, config, named, id=f"{form}-{case}")
    for form, cases in (
        (FORM_FRAMEWORK, REFUSED_DELIVERY_OBJECTS),
        (FORM_LEGACY, REFUSED_DELIVERY_OBJECTS + LEGACY_REFUSED_DELIVERY_OBJECTS),
    )
    for case, config, named in cases
]


@pytest.mark.parametrize(argnames=("form", "config", "named"), argvalues=CONFIGURATION_CASES)
def test_the_configuration_is_validated(tmp_path: Path, form: str, config: Dict[str, object], named: str) -> None:
    """Today's refused delivery objects stay refused in both forms (AC-7.4, UB-4): as the `delivery` object of the
    `framework.json` `load_settings` is given, and as a `delivery.json` beside it while it is absent (AC-5.6), where
    `batch_sise` and a `steward` that is not an object are refused through `Settings.ignored`, and a host the steward
    does not know (verifier R10) and an empty `reference_keywords` (verifier R11) by the steward's own checks."""
    project = write_settings(directory=tmp_path, form=form, delivery=config)
    with pytest.raises(expected_exception=ms.ConfigError, match=re.escape(named)):
        ms.load_settings(path=project)


#: The unset hosts the steward reads as github (UB-4, UB-2): an empty one in either form, and a null one in a legacy
#: `delivery.json`, whose value the accessor passes as held (AC-5.2). The framework form refuses a null host itself.
UNSET_HOST_CASES = [
    pytest.param(FORM_LEGACY, None, id=f"{FORM_LEGACY}-null-host"),
    pytest.param(FORM_LEGACY, "", id=f"{FORM_LEGACY}-empty-host"),
    pytest.param(FORM_FRAMEWORK, "", id=f"{FORM_FRAMEWORK}-empty-host"),
]
HOST_GITHUB_LITERAL = "github"


@pytest.mark.parametrize(argnames=("form", "host"), argvalues=UNSET_HOST_CASES)
def test_an_unset_host_reads_as_github(tmp_path: Path, form: str, host: Optional[str]) -> None:
    """A steward configuration whose `host` is empty, or null in a legacy `delivery.json`, loads with host github
    instead of being refused (UB-4, verifier R9)."""
    project = write_settings(directory=tmp_path, form=form, delivery={"merge": "steward", "host": host})
    try:
        settings = ms.load_settings(path=project)
    except ms.ConfigError as error:
        raise AssertionError(f"an unset host {host!r} is refused instead of read as github: {error}") from error
    assert settings.host == HOST_GITHUB_LITERAL, f"an unset host {host!r} read as {settings.host!r}, not github"


#: A legacy `config/delivery.json` with a value off the default for every top-level key, a `_comment` at both levels
#: and three steward keys, `batch_size` as a string the schema would refuse and today's steward takes as held.
LEGACY_DELIVERY: Dict[str, Any] = {
    "_comment": "the delivery settings of a project that has not migrated yet",
    "merge": "steward",
    "verification": "watcher",
    "trunk": "develop",
    "host": "gitlab",
    "remote": "upstream",
    "steward": {
        "_comment": "the steward's own settings",
        "batch_size": "2",
        "parallel_trains": False,
        "reference_keywords": ["refs", "issue"],
    },
}
#: What today's `load_settings` reads from `LEGACY_DELIVERY`: merge, verification, trunk, host and remote, and the
#: steward values that override `TODAYS_STEWARD_DEFAULTS`.
LEGACY_TOP_LEVEL = ("steward", "watcher", "develop", "gitlab", "upstream")
LEGACY_STEWARD_VALUES: Dict[str, Any] = {
    "batch_size": "2",
    "parallel_trains": False,
    "reference_keywords": ["refs", "issue"],
}


def test_a_legacy_delivery_json_is_read_as_today(tmp_path: Path) -> None:
    """While the `framework.json` `load_settings` is given is absent, the `delivery.json` beside it is read as today
    (AC-5.6, AC-7.4): every value as the file holds it, unchecked by the schema, and each `_comment` skipped."""
    project = write_settings(directory=tmp_path, form=FORM_LEGACY, delivery=LEGACY_DELIVERY)
    settings = ms.load_settings(path=project)
    read = (settings.merge, settings.verification, settings.trunk, settings.host, settings.remote)
    assert read == LEGACY_TOP_LEVEL, f"the delivery.json beside the absent {PROJECT_FILE_NAME} is not read"
    assert typed(values=settings.steward) == typed(values={**TODAYS_STEWARD_DEFAULTS, **LEGACY_STEWARD_VALUES})


def test_the_steward_defaults_are_the_schemas() -> None:
    """`merge_steward.STEWARD_DEFAULTS` equals the schema's `delivery.steward.*` defaults and today's dict (AC-7.4)."""
    accessor = load_accessor()
    assert hasattr(accessor, "defaults_under"), f"{ACCESSOR_SCRIPT} defines no defaults_under"
    schema_defaults = accessor.defaults_under(prefix=STEWARD_PREFIX)
    assert typed(values=dict(ms.STEWARD_DEFAULTS)) == typed(values=TODAYS_STEWARD_DEFAULTS)
    assert typed(values=dict(ms.STEWARD_DEFAULTS)) == typed(values=dict(schema_defaults))


#: A delivery member the schema does not know and its key (UB-4), the placeholder an unfilled token file holds, the
#: exit code of a refused configuration, the prefix of the steward's refusals, and the bound on the child.
UNKNOWN_DELIVERY_MEMBER = "speed"
UNKNOWN_DELIVERY_KEY = "delivery.speed"
PLACEHOLDER_TOKEN = "PASTE_YOUR_TOKEN_HERE"  # pragma: allowlist secret
EXIT_CONFIGURATION_REFUSED = 2
STEWARD_REFUSAL_PREFIX = "merge_steward:"
TRACEBACK_MARK = "Traceback"
CHILD_TIMEOUT_SECONDS = 120


def test_a_settings_error_exits_2(tmp_path: Path) -> None:
    """`merge_steward.py --config <framework.json holding delivery.speed> status`, run as a child, exits 2 and names
    the key after `merge_steward:` on stderr, with no traceback (UB-4). The child is given a token file holding the
    placeholder, so a steward that missed the settings error refuses the token instead and never reaches a host."""
    project = write_settings(directory=tmp_path, form=FORM_FRAMEWORK, delivery={UNKNOWN_DELIVERY_MEMBER: 1})
    placeholder = tmp_path / "token.txt"
    placeholder.write_text(PLACEHOLDER_TOKEN + "\n", encoding="utf-8")
    done = subprocess.run(
        [sys.executable, str(STEWARD_SCRIPT), "--config", str(project), "--token-file", str(placeholder), "status"],
        cwd=str(tmp_path),
        env=ms.isolated_git_env(),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        stdin=subprocess.DEVNULL,
        timeout=CHILD_TIMEOUT_SECONDS,
    )
    assert done.returncode == EXIT_CONFIGURATION_REFUSED, f"exit {done.returncode}: {done.stdout}{done.stderr}"
    assert STEWARD_REFUSAL_PREFIX in done.stderr, done.stderr
    assert UNKNOWN_DELIVERY_KEY in done.stderr, f"the refusal does not name {UNKNOWN_DELIVERY_KEY}: {done.stderr}"
    assert TRACEBACK_MARK not in done.stderr, done.stderr


def test_an_absent_configuration_is_todays_behaviour(tmp_path: Path) -> None:
    settings = ms.load_settings(tmp_path / "absent.json")
    assert (settings.merge, settings.verification) == ("direct", "session")


def test_the_push_credential_never_reaches_argv_and_is_deleted(tmp_path: Path, monkeypatch) -> None:
    seen: List[List[str]] = []

    def fake_run(command, **_kwargs):
        seen.append(list(command))
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(ms.subprocess, "run", fake_run)
    repo = ms.Git(tmp_path, "merge-steward", "steward@example.invalid")
    repo.use_http_header("Authorization: Basic c2VjcmV0")
    repo.run("push", "origin", "HEAD")
    include = next(arg for arg in seen[0] if arg.startswith("include.path="))
    config = Path(include.split("=", 1)[1])
    assert "c2VjcmV0" in config.read_text(encoding="utf-8")
    assert not any("c2VjcmV0" in arg for arg in seen[0])
    repo.close()
    assert not config.exists()


# ---------------------------------------------------------------------- the dequeue reason file (issue #187)

#: The global options `main` is given, the `dequeue` command, the PR it takes out of the queue, and its two reason
#: options (design D5), written here.
OPTION_CONFIG = "--config"
OPTION_TOKEN_FILE = "--token-file"
COMMAND_DEQUEUE = "dequeue"
DEQUEUED_PR = 1
OPTION_REASON = "--reason"
OPTION_REASON_FILE = "--reason-file"
#: argparse's words: the prefix of a refused option's message, and its refusal of an option given with another of its
#: mutually exclusive group (docs.python.org/3.9/library/argparse.html, "Mutual exclusion").
ARGUMENT_PREFIX = "argument {option}:"
NOT_ALLOWED_WITH = "argument {later}: not allowed with argument {earlier}"
#: `--reason`'s default, copied literally from today's `parse_args`: the reason of a `dequeue` given neither option,
#: and the PR of that row, as the wrapper's `dequeue-pr 77` rows name it (UB-1).
TODAYS_DEFAULT_DEQUEUE_REASON = "taken out of the queue by its author"
PARSED_PR = 77
#: A reason holding `"`, `'`, a backtick, `$` and backslashes, and the byte-order mark and CR LF its file holds around
#: it, neither of which is part of the reason (AC-2.2).
QUOTE_BEARING_REASON = 'the author\'s "second" try: `make check` costs $5 in C:\\work\\ci'
UTF8_BOM = "\ufeff"
CRLF = "\r\n"
#: The files of the rows: the reason file, a reason file never written, and the token file `main` reads.
REASON_FILE_NAME = "reason.txt"
ABSENT_REASON_FILE_NAME = "absent-reason.txt"
STEWARD_TOKEN_FILE_NAME = "steward-token.txt"
STEWARD_TEST_TOKEN = "steward-test-only-token"


@dataclass(frozen=True)
class HostMade:
    """One call of the steward's `make_host` in a `run_steward_main` run: the settings it was given and the repository
    of the `Git` it was given (issue #182)."""

    settings: Any
    git_directory: Path


@dataclass
class StewardRun:
    """One in-process run of `merge_steward.main`: its exit code, argparse's `SystemExit` code included, what it
    wrote to standard error, each settings file `load_settings` was given, and each `make_host` call (issue #182)."""

    code: object
    stderr: str
    settings_paths: List[Path] = field(default_factory=list)
    hosts_made: List[HostMade] = field(default_factory=list)


def queued_pr(*, world: World) -> None:
    """PR `DEQUEUED_PR` in the queue of the world's tracker. `dequeue` reads no git, so the PR needs no branch."""
    world.host.add_pr(number=DEQUEUED_PR, head=world.main(), files=[OWN_FILES[0]])


def run_steward_main(
    *,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    argv: Sequence[str],
    with_config: bool = True,
    working_directory: Optional[Path] = None,
    roots_calls: Optional[List[Dict[str, Any]]] = None,
) -> StewardRun:
    """`merge_steward.main` on `--config <the world's framework.json> --token-file <a token file>`, then `argv`, with
    `make_host` answering the world's tracker: nothing reaches a network, and every request the steward sends is
    recorded by `world.host`. Issue #182: `with_config` false gives no `--config`, so the steward reads the file its
    default names; `working_directory`, when given, is the run's working directory; given `roots_calls`,
    `framework_settings.framework_roots` is first wrapped in the counting stand-in of `count_framework_roots`. The run
    records each settings file `load_settings` is given and the repository of each `Git` that `make_host` is given."""
    token_file = world.tmp / STEWARD_TOKEN_FILE_NAME
    token_file.write_text(data=STEWARD_TEST_TOKEN + "\n", encoding="utf-8")
    hosts_made: List[HostMade] = []

    def make_world_host(settings: Any, token: str, git: Any) -> FakeHost:
        hosts_made.append(HostMade(settings=settings, git_directory=Path(git.cwd)))
        return world.host

    monkeypatch.setattr(target=ms, name=ATTRIBUTE_MAKE_HOST, value=make_world_host)
    settings_paths = record_settings_paths(monkeypatch=monkeypatch)
    if working_directory is not None:
        monkeypatch.chdir(working_directory)
    if roots_calls is not None:
        count_framework_roots(monkeypatch=monkeypatch, calls=roots_calls)
    config = [OPTION_CONFIG, str(world.tmp / PROJECT_FILE_NAME)] if with_config else []
    capsys.readouterr()
    try:
        code: object = ms.main(argv=[*config, OPTION_TOKEN_FILE, str(token_file), *argv])
    except SystemExit as stop:
        code = stop.code
    return StewardRun(code=code, stderr=capsys.readouterr().err, settings_paths=settings_paths, hosts_made=hosts_made)


def assert_nothing_sent(*, world: World) -> None:
    """The world's tracker received no request: no label removed, no comment posted, PR `DEQUEUED_PR` still queued."""
    assert world.host.calls == [], f"the refused dequeue sent {world.host.calls}"
    assert world.host.pr_comments[DEQUEUED_PR] == [], f"the refused dequeue commented {world.host.pr_comments}"
    assert QUEUE_LABEL in world.host.labels_of(number=DEQUEUED_PR), "the refused dequeue took the PR out of the queue"


def test_dequeue_posts_the_text_of_a_reason_file_as_the_reason(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`dequeue 1 --reason-file <file>` posts the file's text as the reason, its quotes, backtick, `$` and backslashes
    intact and its byte-order mark and final CR LF not part of it: the comment `dequeue 1 --reason <that text>` posts
    (AC-2.1), which posts as today (UB-1)."""
    queued_pr(world=world)
    reason_file = tmp_path / REASON_FILE_NAME
    reason_file.write_bytes(data=(UTF8_BOM + QUOTE_BEARING_REASON + CRLF).encode(encoding="utf-8"))
    from_file = run_steward_main(
        world=world,
        monkeypatch=monkeypatch,
        capsys=capsys,
        argv=[COMMAND_DEQUEUE, str(DEQUEUED_PR), OPTION_REASON_FILE, str(reason_file)],
    )
    assert from_file.code == ms.EXIT_OK, f"dequeue {OPTION_REASON_FILE} exited {from_file.code}: {from_file.stderr}"
    inline = run_steward_main(
        world=world,
        monkeypatch=monkeypatch,
        capsys=capsys,
        argv=[COMMAND_DEQUEUE, str(DEQUEUED_PR), OPTION_REASON, QUOTE_BEARING_REASON],
    )
    assert inline.code == ms.EXIT_OK, f"dequeue {OPTION_REASON} exited {inline.code}: {inline.stderr}"
    line = DEQUEUED_LINE.format(reason=QUOTE_BEARING_REASON)
    comments = world.host.pr_comments[DEQUEUED_PR]
    assert comments == [line, line], f"the reason file's comment is not its inline twin's {line!r}: {comments}"


@pytest.mark.parametrize(argnames="file_first", argvalues=[False, True], ids=["reason-then-file", "file-then-reason"])
def test_dequeue_given_both_reason_options_exits_2_and_sends_nothing(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], file_first: bool
) -> None:
    """`dequeue 1` given `--reason` and `--reason-file` (a readable file) in either order exits 2 with argparse's
    refusal naming both options, the later one first, and sends nothing (AC-2.4)."""
    queued_pr(world=world)
    reason_file = tmp_path / REASON_FILE_NAME
    reason_file.write_bytes(data=QUOTE_BEARING_REASON.encode(encoding="utf-8"))
    inline = [OPTION_REASON, DEQUEUE_REASON]
    from_file = [OPTION_REASON_FILE, str(reason_file)]
    options = from_file + inline if file_first else inline + from_file
    later, earlier = (OPTION_REASON, OPTION_REASON_FILE) if file_first else (OPTION_REASON_FILE, OPTION_REASON)
    run = run_steward_main(
        world=world, monkeypatch=monkeypatch, capsys=capsys, argv=[COMMAND_DEQUEUE, str(DEQUEUED_PR), *options]
    )
    assert run.code == ms.EXIT_USAGE, f"dequeue {' '.join(options)} exited {run.code}: {run.stderr}"
    refusal = NOT_ALLOWED_WITH.format(later=later, earlier=earlier)
    assert refusal in run.stderr, f"standard error does not say {refusal!r}: {run.stderr}"
    assert_nothing_sent(world=world)


def test_dequeue_given_a_missing_reason_file_exits_2_naming_the_option_and_the_path(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`dequeue 1 --reason-file <a path no file is at>` exits 2, its standard error holding `argument --reason-file:`
    and the path, and sends nothing (AC-3.1). The path is given with forward slashes, so a refusal that spells it as a
    JSON string spells it as given."""
    queued_pr(world=world)
    absent = tmp_path / ABSENT_REASON_FILE_NAME
    assert not absent.exists(), f"{absent} exists: the row needs a path no file is at"
    run = run_steward_main(
        world=world,
        monkeypatch=monkeypatch,
        capsys=capsys,
        argv=[COMMAND_DEQUEUE, str(DEQUEUED_PR), OPTION_REASON_FILE, absent.as_posix()],
    )
    assert run.code == ms.EXIT_USAGE, f"dequeue {OPTION_REASON_FILE} <absent> exited {run.code}: {run.stderr}"
    prefix = ARGUMENT_PREFIX.format(option=OPTION_REASON_FILE)
    assert prefix in run.stderr, f"standard error does not hold {prefix!r}: {run.stderr}"
    assert absent.as_posix() in run.stderr, f"standard error does not name {absent.as_posix()}: {run.stderr}"
    assert_nothing_sent(world=world)


def test_dequeue_given_neither_reason_option_keeps_todays_default_reason() -> None:
    """`parse_args` of `dequeue 77`, given neither `--reason` nor `--reason-file`, sets `reason` to `--reason`'s
    default of today (UB-1; design D5 gives `--reason-file` the default `argparse.SUPPRESS`)."""
    args = ms.parse_args(argv=[COMMAND_DEQUEUE, str(PARSED_PR)])
    assert (args.pr, args.reason) == (PARSED_PR, TODAYS_DEFAULT_DEQUEUE_REASON)


# ------------------------------------------------------------------------------ the framework root (issue #182)

#: The root record of issue #182's design D1, its one member, and the git directory of a clone, which `git clone` makes
#: its git common directory; written here.
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
GIT_DIR_NAME = ".git"
#: The framework root a configured row lays out, a root no directory is at, and the directory under the root of the
#: settings file `--config`'s default names there (`config/framework.json`, design D7).
FRAMEWORK_ROOT_NAME = "framework-root"
MISSING_ROOT_NAME = "missing-root"
ROOT_CONFIG_DIR_NAME = "config"
#: The queue label the root's settings file sets: `dequeue` removes this label only when the steward read that file.
STEWARD_QUEUE_LABEL = "queue_label"
ROOT_QUEUE_LABEL = "framework-root-queue"
#: The accessor's resolver (design D3), the steward's seams a run records, and the parameter of `load_settings` that
#: names the settings file.
ATTRIBUTE_FRAMEWORK_ROOTS = "framework_roots"
MISSING_FRAMEWORK_ROOTS = "the settings accessor the steward imported has no framework_roots (issue #182, design D3)"
ATTRIBUTE_MAKE_HOST = "make_host"
ATTRIBUTE_LOAD_SETTINGS = "load_settings"
PARAMETER_PATH = "path"
#: The steward's own `load_settings`, read once at import, so the recorder of one run never wraps another run's.
STEWARD_LOAD_SETTINGS: Callable[..., Any] = ms.load_settings


def root_record_of(*, checkout: Path) -> Path:
    """The root record of `checkout`, a clone whose `.git` directory is its git common directory (design D1)."""
    return checkout / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME


def write_root_record(*, checkout: Path, root: Path) -> Path:
    """The root record of `checkout` naming `root`, in the `json.dumps` form of issue #182's design D1, as its D2 has
    the tests write it: the record's path."""
    record = root_record_of(checkout=checkout)
    record.write_text(data=json.dumps(obj={ROOT_MEMBER: root.as_posix()}), encoding="utf-8")
    return record


def record_settings_paths(*, monkeypatch: pytest.MonkeyPatch) -> List[Path]:
    """Wrap the steward's `load_settings` for the rest of the test in a stand-in that appends the settings file each
    call is given, its default included, to the list returned and delegates to the steward's own (issue #182)."""
    paths: List[Path] = []
    signature = inspect.signature(STEWARD_LOAD_SETTINGS)

    def recording_load_settings(*args: Any, **kwargs: Any) -> Any:
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        paths.append(Path(bound.arguments[PARAMETER_PATH]))
        return STEWARD_LOAD_SETTINGS(*args, **kwargs)

    monkeypatch.setattr(target=ms, name=ATTRIBUTE_LOAD_SETTINGS, value=recording_load_settings)
    return paths


def count_framework_roots(*, monkeypatch: pytest.MonkeyPatch, calls: List[Dict[str, Any]]) -> None:
    """Wrap `framework_roots` of the settings accessor the steward imported, for the rest of the test, in a counting
    stand-in that appends each call's keyword arguments to `calls` and delegates to the real function (issue #182,
    AC-4.2). The accessor is asserted to have it first, so an accessor without the resolver fails on that assertion and
    is never patched."""
    accessor = ms.framework_settings
    assert hasattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS), MISSING_FRAMEWORK_ROOTS
    original: Callable[..., Any] = getattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS)

    def counting_framework_roots(*args: Any, **kwargs: Any) -> Any:
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=accessor, name=ATTRIBUTE_FRAMEWORK_ROOTS, value=counting_framework_roots)


def names_path(*, text: str, path: Path) -> bool:
    """Whether `text` names `path` as given or resolved, in the platform's or the `/` form."""
    forms = {spelling for form in (path, path.resolve()) for spelling in (str(form), form.as_posix())}
    return any(form in text for form in forms)


def test_a_configured_target_reads_the_framework_roots_config_and_runs_git_in_the_target(
    make_world: Callable[..., World],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Issue #182 AC-2.1, AC-2.2, AC-4.2 (design D3, D7): `dequeue 1` without `--config`, started in the CI clone
    whose root record names a usable framework root, reads the root's `config/framework.json` (`--config`'s default),
    acts on its queue label, gives `make_host` a `Git` of the target, and `main` calls `framework_roots` once."""
    framework = tmp_path / FRAMEWORK_ROOT_NAME
    root_settings = write_settings(
        directory=framework / ROOT_CONFIG_DIR_NAME,
        form=FORM_FRAMEWORK,
        delivery={DELIVERY_STEWARD_MEMBER: {STEWARD_QUEUE_LABEL: ROOT_QUEUE_LABEL}},
    )
    world = make_world(framework_root=framework)
    queued_pr(world=world)
    roots_calls: List[Dict[str, Any]] = []
    run = run_steward_main(
        world=world,
        monkeypatch=monkeypatch,
        capsys=capsys,
        argv=[COMMAND_DEQUEUE, str(DEQUEUED_PR)],
        with_config=False,
        working_directory=world.ci,
        roots_calls=roots_calls,
    )
    assert run.code == ms.EXIT_OK, f"dequeue from the configured target exited {run.code}: {run.stderr}"
    read = [path.resolve() for path in run.settings_paths]
    assert read == [root_settings.resolve()], (
        f"with no {OPTION_CONFIG} the steward read {read}, not the framework root's {root_settings}"
    )
    removal = (CALL_REMOVE_LABEL, (DEQUEUED_PR, ROOT_QUEUE_LABEL))
    assert world.host.calls == [removal], f"the dequeue did not act on the root's settings: {world.host.calls}"
    repositories = [made.git_directory.resolve() for made in run.hosts_made]
    assert repositories == [world.ci.resolve()], f"the steward's git runs in {repositories}, not the target {world.ci}"
    assert len(roots_calls) == 1, f"main called framework_roots {len(roots_calls)} times: {roots_calls}"


def test_a_configured_target_whose_framework_root_is_missing_exits_2_naming_the_record_and_the_root(
    make_world: Callable[..., World],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Issue #182 AC-3.1 (design D3, D7): `dequeue 1` without `--config`, started in the CI clone whose root record
    names a missing directory, exits 2 with `merge_steward:` on standard error naming the record and that directory,
    reads no settings file and sends nothing."""
    missing = tmp_path / MISSING_ROOT_NAME
    world = make_world(framework_root=missing)
    record = root_record_of(checkout=world.ci)
    assert record.is_file(), f"{record} was not written: the row needs a configured target"
    assert not missing.exists(), f"{missing} exists: the row needs a root no directory is at"
    queued_pr(world=world)
    run = run_steward_main(
        world=world,
        monkeypatch=monkeypatch,
        capsys=capsys,
        argv=[COMMAND_DEQUEUE, str(DEQUEUED_PR)],
        with_config=False,
        working_directory=world.ci,
    )
    assert run.code == ms.EXIT_USAGE, f"dequeue from a target whose root is missing exited {run.code}: {run.stderr}"
    assert STEWARD_REFUSAL_PREFIX in run.stderr, (
        f"standard error does not hold {STEWARD_REFUSAL_PREFIX!r}: {run.stderr}"
    )
    assert names_path(text=run.stderr, path=record), f"standard error does not name the record {record}: {run.stderr}"
    assert names_path(text=run.stderr, path=missing), f"standard error does not name {missing}: {run.stderr}"
    assert run.settings_paths == [], f"the refused run read settings first: {run.settings_paths}"
    assert_nothing_sent(world=world)
    assert not missing.exists(), f"the refused run created {missing}"
