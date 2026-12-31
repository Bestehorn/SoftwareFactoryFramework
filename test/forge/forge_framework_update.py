"""F:framework_update (issue #93, design.md "End-to-end check", DL-018, DL-019; AC-10.1, AC-10.2, AC-1.5, AC-2.1,
AC-4.1, AC-4.2, AC-5.4): the update steps ``framework_update_issue.py`` of two machines against this run's repository
on github.com.

The setup, once for the module (``update_machines``), in the session's repository ``ephemeral_repository`` and under
the session's workspace, the parent of the fixture's clone (its ``tempfile.mkdtemp``, removed at its teardown), never
under pytest's ``tmp_path``:

- the framework source, ``update.source_url``: a local bare repository holding the two annotated release tags of
  ``RELEASES``, each with its own message, pushed there from a work repository beside it;
- machine A, a clone of the run's repository made as the fixture makes its own (``prepare_clone``, then
  ``fetch_seed``, of ``test/forge/ephemeral.py``), so it has its own git directory, its own result file and its
  credential file; its local git configuration gains the two helper entries of ``credential_helper_arguments``, in
  order: ``credential.helper`` empty, then the github.com helper reading the clone's credential file, so the git the
  steps run authenticates with the clone's token and asks no other configured helper;
- in A, on the remote's current default-branch tip, one commit of ``.claude/FRAMEWORK_COMMIT`` naming
  ``INSTALLED_TAG`` and ``config/framework.json`` with ``delivery.host`` ``github``, ``delivery.trunk`` the default
  branch, ``update.mode`` ``auto`` and ``update.source_url``, pushed from A; the fixture's clone stays at the seed;
- machine B, cloned the same way after the push, so at that commit;
- each machine's result file, ``framework-update.json`` in its git directory, written as ``available``
  ``NEWEST_TAG``, in the check's form (JSON, an indent of 2, a closing LF).

A step starts the script as ``sys.executable -X sff_test_marker <script> ...``, ``<script>`` this checkout's
``src/payload/scripts/framework_update_issue.py`` as an absolute path built from ``CHECKOUT``, with its machine's
clone as the working directory, so the script starts the product wrapper beside it, guarded. One machine's run, or two
machines' runs together, go through ``_invoke_together`` of the support module with one working directory per
process: every process is started before the first is waited for, each bounded, and each answer reads as
``run_together`` reads it (``_as_text``, DL-019). A take names its machine as the claimer, ``--run-id forge-run-a
--host forge-host-a`` in A and ``--run-id forge-run-b --host forge-host-b`` in B, so the two machines are two hosts.
The test's own forge reads and writes go through ``ephemeral_repository.wrapper``, its git through each machine's
runner. What the steps print, record and leave on the forge is this module's own literals (design D2, D3, D5, D6),
never read from the code under test; the comment the wrapper posts is stored marked (issue #97): a blank line and
``<!-- software-factory-framework -->`` after its text.

The steps, one test each, in file order, each on the state the one before left (DL-018):

1. ``test_two_filers_leave_one_open_issue``: ``file`` in A and B together. Each exits 0 printing ``in-progress
   <tag>: issue #<N> (created|reconciled|found)``, exactly one ``created``; exactly one open issue labelled
   ``framework-update`` remains, ``Framework update to <tag>``, and it is that N; every other issue the two created
   (one per ``reconciled``) is closed, titled for the tag, and carries exactly the comment ``Duplicate of #<N>``,
   re-read every ``COMMENT_PAUSE_SECONDS`` until one is listed or ``COMMENT_DEADLINE_SECONDS`` pass; both result files
   are ``in-progress`` naming N; N carries ``framework-update`` alone, and its body opens with the three provenance
   lines and holds both tags' messages, in tag order (AC-10.1, AC-2.1, AC-1.5); under ``## Releases crossed``, before
   the first release, it holds only the paragraph naming the target's contract line computed from git, ``Contract:
   unchanged since v2026.01.06``, in a code span (issue #173 design D10, AC-4.2).
2. ``test_hold_stops_take``: an open issue labelled ``framework-update-hold``; ``take <N>`` in A and in B each exits 11
   printing ``held <tag>: hold`` and records ``held`` ``hold``, after which ``claim-check <N>`` exits 3 (no claim) and
   ``framework-update-<tag>`` is absent (``git ls-remote --exit-code`` exits 2); ``hold-check`` exits 11 naming the
   hold issue; with the hold issue closed, in a ``finally``, ``hold-check`` exits 0 printing ``no hold`` (AC-4.1,
   AC-4.2). Both machines take, so both result files hold ``held`` ``hold`` before the next step.
3. ``test_two_racing_claimers_one_holder``: ``take <N>`` in A and B together. Exactly one exits 0, printing ``taken
   #<N>: framework-update-<tag> at <trunk tip>``; the other exits 16 printing ``not taken #<N>: ...``;
   ``framework-update-<tag>`` exists at the trunk tip; the claim label ``sff-claim-<N>`` names the winner's host and
   run; the winner's result file changed to ``in-progress`` naming N, not waiting, and the other's bytes did not
   change (AC-10.1).
4. ``test_closed_issue_skips_tag``: N closed by the test and A's result file written ``available`` again; ``file`` in
   A exits 11 printing ``held <tag>: skipped`` and records ``held`` ``skipped`` (AC-5.4).
5. ``test_forge_facts`` (AC-10.2): a create push of a commit other than the branch's tip onto the existing
   ``framework-update-<tag>``, with the empty lease, exits non-zero with its porcelain line flagged ``!``, and the
   branch keeps its tip; ``label create`` of the label ``FACT_LABEL`` exits 0 when it is absent and again once it
   exists; an issue whose number ``create-issue`` printed is in an ``issue list`` of its label within the bounded
   re-list, and is closed.

Every read of a label's list (``issue list --state <state> --labels <label>``) waits for what it expects: it lists
again every ``LIST_PAUSE_SECONDS`` until ``LIST_DEADLINE_SECONDS`` after its first list, because github.com's list
left just-created issues out for a while (DL-024), and a list that never settles fails naming every issue of the
repository with its state and labels. Step 2 waits for the hold issue to be listed before the takes and to leave the
open list before the last ``hold-check``; step 4 waits for the closed issue to leave the open list and join the closed
one before ``file``.

Every issue, label and branch lives in the run's repository, which the session's teardown deletes; the hold issue and
the fact issue are closed in their own steps, and nothing is pushed to the default branch but the setup commit, which
holds nothing under ``.github/workflows/`` (``fetch_seed`` asserts it of B's checkout), so no workflow runs. Nothing
here runs locally: the forge job of CI runs it with the test token.

Run: ``python scripts/run_tests.py --workers 1 test/forge``.
"""

from __future__ import annotations

import json
import logging
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

logger = logging.getLogger(name=__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005).
SUPPORT_MODULE = "forge_ephemeral"

# The update steps (design D2): the script, under the checkout; the interpreter option that marks the forge suite's
# run; the steps and their options; the exit statuses this module reads.
SCRIPT_PARTS = ("src", "payload", "scripts", "framework_update_issue.py")
INTERPRETER_OPTION = "-X"
TEST_MARKER_OPTION = "sff_test_marker"
STEP_FILE = "file"
STEP_TAKE = "take"
STEP_HOLD_CHECK = "hold-check"
OPTION_RUN_ID = "--run-id"
OPTION_HOST = "--host"
EXIT_DONE = 0
EXIT_HELD = 11
EXIT_NOT_TAKEN = 16

# The lines the steps print (design D2).
LINE_IN_PROGRESS = "in-progress {tag}: issue #{number} ({how})"
HOW_CREATED = "created"
HOW_RECONCILED = "reconciled"
HOW_FOUND = "found"
#: What a ``file`` of two filers may answer: its own issue kept, its own closed for a lower one, or one found.
FILER_HOWS = (HOW_CREATED, HOW_RECONCILED, HOW_FOUND)
LINE_HELD = "held {tag}: {reason}"
LINE_TAKEN = "taken #{number}: {branch} at {sha}"
LINE_NOT_TAKEN_PREFIX = "not taken #{number}: "
LINE_HOLD_CHECK_HELD = "held: issue #{number} carries framework-update-hold"
LINE_NO_HOLD = "no hold"

# The update issue, its branch, its labels and its body (design D4, D5, D8).
LABEL_UPDATE = "framework-update"
LABEL_HOLD = "framework-update-hold"
TITLE_FORMAT = "Framework update to {tag}"
BRANCH_FORMAT = "framework-update-{tag}"
HEADS_PREFIX = "refs/heads/"
TAGS_PREFIX = "refs/tags/"
MODE_AUTO = "auto"
PROVENANCE_LINES = (
    "Origin: framework-release",
    "Subject: process",
    f"Filing-rationale: HUMAN-REQUEST — update.mode {MODE_AUTO} files one issue per framework release",
)
DUPLICATE_COMMENT = "Duplicate of #{number}"
# Issue #97 design.md D1: the comment marker the wrapper ends every comment it writes with, after a blank line.
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"

# The check's result file and its records (design D3; framework_update_check.py "THE CALL CONTRACT").
RESULT_FILENAME = "framework-update.json"
FIELD_STATE = "state"
FIELD_TAG = "tag"
FIELD_INSTALLED = "installed"
FIELD_REASON = "reason"
FIELD_ISSUE = "issue"
FIELD_WAITING = "waiting_for_approval"
STATE_AVAILABLE = "available"
STATE_HELD = "held"
STATE_IN_PROGRESS = "in-progress"
REASON_HOLD = "hold"
REASON_SKIPPED = "skipped"
JSON_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"

# The releases: the trunk's installed tag, then the two annotated tags of the framework source, each with a message
# that holds no backtick, so each is one line of the body's fences.
INSTALLED_TAG = "v2026.01.05"
FIRST_TAG = "v2026.01.06"
NEWEST_TAG = "v2026.01.07"
RELEASES = (
    (FIRST_TAG, "Release v2026.01.06: the first release the forge suite's update steps cross."),
    (NEWEST_TAG, "Release v2026.01.07: the newest release the forge suite's update steps cross."),
)
SOURCE_DIRECTORY = "framework-update-source.git"
SOURCE_WORK_DIRECTORY = "framework-update-source-work"
SOURCE_COMMIT_MESSAGE = "The framework whose releases the forge suite's update steps follow"

# Issue #173 design D10: under ``## Releases crossed`` and before the first release's ``### `` heading, the body holds
# one paragraph naming the target's contract line, computed from git, in a code span. Both tags of ``RELEASES`` are on
# the source's one commit, which holds no ``src/hooks/CONTRACT_VERSION``, so the target's line is ``unchanged`` since
# the release tag below it in the source, ``FIRST_TAG``.
RELEASES_HEADING = "## Releases crossed"
RELEASE_HEADING_PREFIX = "### "
CONTRACT_LINE = "Contract: unchanged since v2026.01.06"
CONTRACT_PARAGRAPH = "The contract line of {tag}, computed from git: ` {line} `"

# The setup commit: the trunk's marker (design D4 step 3: the third field of its first line is the tag) and the
# project settings file (framework_settings.py ``PROJECT_FILE``, its namespaces and members).
MARKER_FILE = Path(".claude") / "FRAMEWORK_COMMIT"
MARKER_LINE = "{sha} {date} {tag}" + LINE_END
MARKER_SHA = "5" * 40
MARKER_DATE = "2026-01-05"
PROJECT_FILE = Path("config") / "framework.json"
NAMESPACE_DELIVERY = "delivery"
NAMESPACE_UPDATE = "update"
MEMBER_HOST = "host"
MEMBER_TRUNK = "trunk"
MEMBER_MODE = "mode"
MEMBER_SOURCE_URL = "source_url"
HOST_GITHUB = "github"
SETUP_COMMIT_MESSAGE = "Set the framework marker and the update settings of the forge suite's update steps"


@dataclass(frozen=True)
class MachineSpec:
    """One machine of the check before it exists: its name in messages, its clone's directory under the workspace,
    and the claimer its takes name."""

    name: str
    directory: str
    host: str
    run_id: str


MACHINE_A = MachineSpec(name="A", directory="framework-update-a", host="forge-host-a", run_id="forge-run-a")
MACHINE_B = MachineSpec(name="B", directory="framework-update-b", host="forge-host-b", run_id="forge-run-b")

# The product wrapper's subcommands and records this module sends (src/payload/scripts/github_api/commands/).
CMD_CALL = "call"
CMD_GET_ISSUE = "get-issue"
CMD_GET_ISSUE_COMMENTS = "get-issue-comments"
CMD_UPDATE_ISSUE = "update-issue"
CMD_CLAIM_CHECK = "claim-check"
GROUP_ISSUE = "issue"
GROUP_LABEL = "label"
VERB_LIST = "list"
VERB_CREATE = "create"
OPERATION_GET_LABEL = "issues/get-label"
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
OPTION_PATH = "--path"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_DESCRIPTION = "--description"
PARAMETER_NAME = "name"
FIELD_ASSIGNMENT = "="
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"
WRAPPER_EXIT_OK = 0
#: The product wrapper's exit on a ``GitHubAPIError``; a ``404`` names ``HTTP 404`` (``github_api/transport.py``).
WRAPPER_API_FAILURE = 1
NOT_FOUND_ANSWER = re.compile(pattern=r"\bHTTP 404\b")
#: ``claim-check``'s exits (issue #101): 0 claimed, 3 open and unclaimed.
CLAIM_CHECK_CLAIMED = 0
CLAIM_CHECK_UNCLAIMED = 3
CLAIM_CHECK_EXITS = (CLAIM_CHECK_CLAIMED, CLAIM_CHECK_UNCLAIMED)
# Issue #101 design D2: the claim label of issue N and its description, as this module's own literals.
CLAIM_LABEL_FORMAT = "sff-claim-{number}"
CLAIM_DESCRIPTION_FORMAT = "host={host} run={run}"

# The fields of the printed records: an issue, a label, an issue comment (docs.github.com "Get an issue", "Get a
# label", "List issue comments").
FIELD_NUMBER = "number"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_LABELS = "labels"
FIELD_NAME = "name"
FIELD_DESCRIPTION = "description"

# The bounded re-read of a duplicate's comments until its comment is listed; GitHub gives no figure for how soon a
# created comment is listed, so the deadline is this module's own bound, as forge_claim_race.py's.
COMMENT_PAUSE_SECONDS = 2.0
COMMENT_DEADLINE_SECONDS = 120.0
#: DL-024: github.com's list of a label left just-created issues out (CI run 51536975747), so every list read waits
#: for what it expects: listed again this long apart, until this long after the first list.
LIST_PAUSE_SECONDS = 5.0
LIST_DEADLINE_SECONDS = 180.0

# The hold issue of step 2, and step 5's facts: its label, its listed issue and the commit of its leased push.
HOLD_TITLE = "Hold the framework updates of the forge run {run_id}"
HOLD_BODY = "An issue whose framework-update-hold label holds every update step of the forge suite."
FACT_LABEL = "forge-update-fact"
FACT_LABEL_COLOR = "0e8a16"
FACT_LABEL_DESCRIPTION = "The label of the forge suite's facts of the update steps."
FACT_TITLE = "The listed issue of the update steps' facts of the forge run {run_id}"
FACT_BODY = "An issue the forge suite creates and then finds in the next issue list of its label."
FACT_COMMIT_MESSAGE = "A commit the forge suite pushes with the empty lease onto {branch}"

# git (git-scm.com/docs: git-tag, git-push, git-ls-remote, git-commit-tree, git-config).
GIT_EXIT_OK = 0
#: ``git ls-remote --exit-code``: "Exit with status "2" when no matching refs are found".
LS_REMOTE_NOT_FOUND = 2
GIT_INIT = "init"
GIT_BARE_OPTION = "--bare"
GIT_COMMIT = "commit"
GIT_ALLOW_EMPTY_OPTION = "--allow-empty"
GIT_MESSAGE_OPTION = "-m"
GIT_TAG = "tag"
GIT_ANNOTATE_OPTION = "-a"
GIT_PUSH = "push"
GIT_TAGS_OPTION = "--tags"
GIT_ADD = "add"
GIT_PATHSPEC_SEPARATOR = "--"
GIT_REV_PARSE = "rev-parse"
HEAD = "HEAD"
HEAD_TREE = "HEAD^{tree}"
GIT_CONFIG = "config"
GIT_CONFIG_ADD_OPTION = "--add"
GIT_LS_REMOTE = "ls-remote"
GIT_EXIT_CODE_OPTION = "--exit-code"
GIT_COMMIT_TREE = "commit-tree"
GIT_PARENT_OPTION = "-p"
GIT_PORCELAIN_OPTION = "--porcelain"
LEASE_FORMAT = "--force-with-lease={ref}:{expect}"
REFSPEC_FORMAT = "{source}:{destination}"
#: The field separator of ``ls-remote``'s lines and of ``push --porcelain``'s ``<flag> TAB <from>:<to> TAB <summary>``.
FIELD_SEPARATOR = "\t"
REF_SEPARATOR = ":"
#: The porcelain flag of a rejected ref (git-scm.com/docs/git-push, OUTPUT).
PUSH_REJECTED_FLAG = "!"
CONFIG_OPTION = "-c"
#: No signing for the source's annotated tags, as ``COMMIT_IDENTITY`` turns commit signing off (DL-003 of issue #10).
TAG_UNSIGNED = "tag.gpgSign=false"
#: ``credential_helper_arguments`` gives two ``-c <key>=<value>`` options: the reset, then the github.com helper.
HELPER_OPTION_COUNT = 4
ARGUMENT_SEPARATOR = " "


@dataclass(frozen=True)
class Machine:
    """One machine of the check: its name in messages, its clone, the git runner bound to the clone, its result file
    in the clone's git directory, and the claimer its takes name."""

    name: str
    clone: Path
    git: Any
    result: Path
    host: str
    run_id: str

    @property
    def claimer(self) -> List[str]:
        """``--run-id <run id> --host <host>``, a take's claimer options."""
        return [OPTION_RUN_ID, self.run_id, OPTION_HOST, self.host]

    @property
    def description(self) -> str:
        """The description of the claim label this machine's take creates: ``host=<host> run=<run id>``."""
        return CLAIM_DESCRIPTION_FORMAT.format(host=self.host, run=self.run_id)


@dataclass(frozen=True)
class UpdateMachines:
    """What ``update_machines`` made: the two machines and the setup commit both are at."""

    a: Machine
    b: Machine
    setup_sha: str

    @property
    def both(self) -> Tuple[Machine, Machine]:
        return self.a, self.b


def _support() -> ModuleType:
    """The forge suite's support module ``ephemeral.py``, as ``conftest.py`` registered its by-path load (DL-005)."""
    module = sys.modules.get(SUPPORT_MODULE)
    assert module is not None, f"no {SUPPORT_MODULE} in sys.modules: conftest.py did not load ephemeral.py"
    return module


def _command(*, arguments: Sequence[str]) -> str:
    """``arguments`` as one line, for an assertion's message."""
    return ARGUMENT_SEPARATOR.join(arguments)


def _printed(*, invocation: Any) -> str:
    """What an invocation answered, for an assertion's message: its exit code and both streams."""
    return f"exit {invocation.returncode}\nstandard output:\n{invocation.stdout}\nstandard error:\n{invocation.stderr}"


def _title() -> str:
    return TITLE_FORMAT.format(tag=NEWEST_TAG)


def _branch() -> str:
    return BRANCH_FORMAT.format(tag=NEWEST_TAG)


def _branch_ref() -> str:
    return HEADS_PREFIX + _branch()


def _marked(*, text: str) -> str:
    """``text`` as the wrapper stores a comment it posts: a blank line and the comment marker after it."""
    return text + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER


# ---------------------------------------------------------------------------------------------------------------------
# git in a machine's clone or the framework source's work repository
# ---------------------------------------------------------------------------------------------------------------------


def _git(*, git: Any, arguments: Sequence[str], authenticated: bool = False) -> Any:
    """The ``Invocation`` of ``git`` (a ``SubprocessGitRunner``) run with ``arguments``; an exit other than 0 fails."""
    invocation = git.run(arguments=list(arguments), authenticated=authenticated)
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` did not exit {GIT_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return invocation


def _head(*, git: Any) -> str:
    """The commit ``HEAD`` names in the repository ``git`` is bound to."""
    return str(_git(git=git, arguments=[GIT_REV_PARSE, HEAD]).stdout).strip()


def _remote_tip(*, machine: Machine, ref: str) -> Optional[str]:
    """The tip of ``ref`` on the run's repository, ``git ls-remote --exit-code origin <ref>`` in ``machine``'s clone;
    ``None`` when it exits 2 (no such ref). Any other exit, or a listing without exactly one line of ``ref``, fails."""
    arguments = [GIT_LS_REMOTE, GIT_EXIT_CODE_OPTION, _support().ORIGIN_REMOTE, ref]
    listed = machine.git.run(arguments=arguments, authenticated=True)
    if listed.returncode == LS_REMOTE_NOT_FOUND:
        return None
    assert listed.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` in machine {machine.name} exited neither {GIT_EXIT_OK} nor "
        f"{LS_REMOTE_NOT_FOUND}: {_printed(invocation=listed)}"
    )
    rows = [line.split(sep=FIELD_SEPARATOR) for line in listed.stdout.splitlines()]
    tips = [fields[0] for fields in rows if fields[1:] == [ref]]
    assert len(tips) == 1, f"`git {_command(arguments=arguments)}` listed {listed.stdout!r}, not one line of {ref}"
    return tips[0]


def _porcelain_flags(*, output: str, ref: str) -> List[str]:
    """The flags of the lines of ``git push --porcelain``'s ``output`` whose ``<from>:<to>`` field pushes to ``ref``."""
    rows = [line.split(sep=FIELD_SEPARATOR) for line in output.splitlines()]
    return [fields[0] for fields in rows if len(fields) >= 2 and fields[1].endswith(REF_SEPARATOR + ref)]


def _framework_source(*, workspace: Path) -> str:
    """The framework source under ``workspace``: a work repository with one empty commit and the annotated tags of
    ``RELEASES``, pushed with ``--tags`` into a new bare repository beside it, whose listing is asserted to hold both
    tags. Answers the bare repository's path in forward-slash form, ``update.source_url``."""
    support = _support()
    work = workspace / SOURCE_WORK_DIRECTORY
    work.mkdir()
    git = support.SubprocessGitRunner(clone=work)
    _git(git=git, arguments=[GIT_INIT])
    _git(git=git, arguments=[GIT_COMMIT, GIT_ALLOW_EMPTY_OPTION, GIT_MESSAGE_OPTION, SOURCE_COMMIT_MESSAGE])
    for tag, message in RELEASES:
        _git(
            git=git,
            arguments=[CONFIG_OPTION, TAG_UNSIGNED, GIT_TAG, GIT_ANNOTATE_OPTION, tag, GIT_MESSAGE_OPTION, message],
        )
    source = (workspace / SOURCE_DIRECTORY).as_posix()
    _git(git=git, arguments=[GIT_INIT, GIT_BARE_OPTION, source])
    _git(git=git, arguments=[GIT_PUSH, source, GIT_TAGS_OPTION])
    listed = str(_git(git=git, arguments=[GIT_LS_REMOTE, GIT_TAGS_OPTION, source]).stdout)
    missing = [tag for tag, _ in RELEASES if TAGS_PREFIX + tag not in listed]
    assert not missing, f"the framework source {source} lists no {missing}: {listed!r}"
    logger.info("The framework source %s holds the tags %s", source, [tag for tag, _ in RELEASES])
    return source


def _keep_one_credential_helper(*, git: Any, clone: Path) -> None:
    """The clone's local git configuration gains the two helper entries of ``credential_helper_arguments``, in its
    order, each with ``git config --add``: ``credential.helper`` empty, which empties the helper list read so far,
    then the github.com helper that reads the clone's credential file."""
    support = _support()
    options = support.credential_helper_arguments(clone=clone)
    flags, assignments = options[0::2], options[1::2]
    assert len(options) == HELPER_OPTION_COUNT and set(flags) == {CONFIG_OPTION}, (
        f"credential_helper_arguments gave {len(options)} arguments, not {HELPER_OPTION_COUNT // 2} `{CONFIG_OPTION} "
        f"<key>=<value>` options"
    )
    for assignment in assignments:
        key, separator, value = assignment.partition(support.CONFIG_ASSIGNMENT)
        assert separator and key, f"a helper option of credential_helper_arguments is no `<key>=<value>`: {key!r}"
        _git(git=git, arguments=[GIT_CONFIG, GIT_CONFIG_ADD_OPTION, key, value])


def _machine(*, repository: Any, token: str, workspace: Path, spec: MachineSpec) -> Machine:
    """``spec``'s machine: its clone under ``workspace`` prepared as the fixture prepares its own (``prepare_clone``:
    ``git init``, the credential file, its exclude line, ``origin``), its helper entries
    (``_keep_one_credential_helper``), then ``fetch_seed``: an authenticated fetch and a checkout of the default branch
    at the remote's current tip, whose tree is asserted to hold nothing under ``.github/workflows/``. Its result file
    is in its git directory, as ``git rev-parse --path-format=absolute --git-common-dir`` names it."""
    support = _support()
    clone = workspace / spec.directory
    git = support.SubprocessGitRunner(clone=clone)
    support.prepare_clone(clone=clone, token=token, name=repository.name, git=git)
    _keep_one_credential_helper(git=git, clone=clone)
    support.fetch_seed(git=git, default_branch=repository.default_branch)
    common = Path(str(_git(git=git, arguments=list(support.GIT_COMMON_DIR_ARGUMENTS)).stdout).strip())
    return Machine(
        name=spec.name,
        clone=clone,
        git=git,
        result=common / RESULT_FILENAME,
        host=spec.host,
        run_id=spec.run_id,
    )


def _write_text(*, path: Path, text: str) -> None:
    """``text`` as UTF-8 bytes at ``path``, its parent directories created."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))


def _settings_text(*, default_branch: str, source_url: str) -> str:
    """``config/framework.json``: ``delivery.host`` ``github`` and ``delivery.trunk`` ``default_branch``,
    ``update.mode`` ``auto`` and ``update.source_url`` ``source_url``."""
    document = {
        NAMESPACE_DELIVERY: {MEMBER_HOST: HOST_GITHUB, MEMBER_TRUNK: default_branch},
        NAMESPACE_UPDATE: {MEMBER_MODE: MODE_AUTO, MEMBER_SOURCE_URL: source_url},
    }
    return json.dumps(obj=document, indent=JSON_INDENT) + LINE_END


def _setup_commit(*, machine: Machine, default_branch: str, source_url: str) -> str:
    """The setup commit, made in ``machine``'s clone on the default branch it has checked out and pushed from there:
    the marker naming ``INSTALLED_TAG`` and the settings file, added by name, never with ``git add -A``. Answers its
    SHA."""
    marker = MARKER_LINE.format(sha=MARKER_SHA, date=MARKER_DATE, tag=INSTALLED_TAG)
    _write_text(path=machine.clone / MARKER_FILE, text=marker)
    settings = _settings_text(default_branch=default_branch, source_url=source_url)
    _write_text(path=machine.clone / PROJECT_FILE, text=settings)
    paths = [MARKER_FILE.as_posix(), PROJECT_FILE.as_posix()]
    _git(git=machine.git, arguments=[GIT_ADD, GIT_PATHSPEC_SEPARATOR, *paths])
    _git(git=machine.git, arguments=[GIT_COMMIT, GIT_MESSAGE_OPTION, SETUP_COMMIT_MESSAGE])
    sha = _head(git=machine.git)
    _git(git=machine.git, arguments=[GIT_PUSH, _support().ORIGIN_REMOTE, default_branch], authenticated=True)
    logger.info("Machine %s pushed the setup commit %s to %s", machine.name, sha, default_branch)
    return sha


# ---------------------------------------------------------------------------------------------------------------------
# The result files (design D3)
# ---------------------------------------------------------------------------------------------------------------------


def _available_record() -> Dict[str, object]:
    return {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: NEWEST_TAG, FIELD_INSTALLED: INSTALLED_TAG}


def _in_progress_record(*, number: int) -> Dict[str, object]:
    return {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: NEWEST_TAG, FIELD_ISSUE: number, FIELD_WAITING: False}


def _held_record(*, reason: str) -> Dict[str, object]:
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: NEWEST_TAG, FIELD_REASON: reason}


def _write_record(*, machine: Machine, record: Mapping[str, object]) -> None:
    """``record`` as ``machine``'s result file, in the check's form: JSON, an indent of 2 and a closing LF."""
    data = json.dumps(obj=dict(record), indent=JSON_INDENT) + LINE_END
    machine.result.write_bytes(data=data.encode(encoding=TEXT_ENCODING))


def _read_record(*, machine: Machine) -> Any:
    """``machine``'s result file, read as JSON; a missing file fails."""
    assert machine.result.is_file(), f"machine {machine.name} has no result file {machine.result}"
    return json.loads(s=machine.result.read_text(encoding=TEXT_ENCODING))


def _assert_record(*, machine: Machine, expected: Mapping[str, object]) -> None:
    record = _read_record(machine=machine)
    assert record == dict(expected), f"machine {machine.name}'s result file holds {record}, not {dict(expected)}"


# ---------------------------------------------------------------------------------------------------------------------
# The steps, started through the support module (DL-019)
# ---------------------------------------------------------------------------------------------------------------------


def _script() -> Path:
    """This checkout's ``src/payload/scripts/framework_update_issue.py``, an absolute path built from ``CHECKOUT``;
    a script that is not a file fails."""
    script = _support().CHECKOUT.joinpath(*SCRIPT_PARTS)
    assert script.is_file(), f"the update steps {script} are not a file"
    return script


def _run_steps(*, runs: Sequence[Tuple[Machine, Sequence[str]]]) -> List[Any]:
    """The ``Invocation`` of each of ``runs``, in their order: the script started with the arguments of each, as
    ``sys.executable -X sff_test_marker <script> <arguments>``, in its machine's clone, every process started before
    the first is waited for (``_invoke_together`` with one working directory per process), each stream read as
    ``run_together`` reads it (``_as_text``)."""
    support = _support()
    script = str(_script())
    argv_lists = [[sys.executable, INTERPRETER_OPTION, TEST_MARKER_OPTION, script, *arguments] for _, arguments in runs]
    completed = support._invoke_together(
        argv_lists=argv_lists, directory=None, directories=[machine.clone for machine, _ in runs]
    )
    answers = [
        support.Invocation(
            returncode=answer.returncode,
            stdout=support._as_text(data=answer.stdout),
            stderr=support._as_text(data=answer.stderr),
        )
        for answer in completed
    ]
    for (machine, arguments), answer in zip(runs, answers):
        logger.info(
            "Machine %s: `%s` exited %s: %s; standard error: %s",
            machine.name,
            _command(arguments=arguments),
            answer.returncode,
            answer.stdout.strip(),
            answer.stderr.strip(),
        )
    return answers


def _line(*, machine: Machine, invocation: Any) -> str:
    """The one line a step printed on standard output; any other count fails."""
    lines = invocation.stdout.splitlines()
    assert len(lines) == 1, (
        f"machine {machine.name}'s step printed {len(lines)} lines, not one: {_printed(invocation=invocation)}"
    )
    return str(lines[0])


def _assert_step(*, machine: Machine, invocation: Any, status: int, line: str) -> None:
    """A step of ``machine`` exited ``status`` and printed exactly ``line``."""
    assert invocation.returncode == status, (
        f"machine {machine.name}'s step did not exit {status}: {_printed(invocation=invocation)}"
    )
    printed = _line(machine=machine, invocation=invocation)
    assert printed == line, f"machine {machine.name}'s step printed {printed!r}, not {line!r}"


def _take_arguments(*, number: int, machine: Machine) -> List[str]:
    """``take <number> --run-id <run id> --host <host>`` of ``machine``."""
    return [STEP_TAKE, str(number), *machine.claimer]


# ---------------------------------------------------------------------------------------------------------------------
# The forge, through the product wrapper in the fixture's clone
# ---------------------------------------------------------------------------------------------------------------------


def _run(*, repository: Any, arguments: Sequence[str]) -> Any:
    return repository.wrapper.run(arguments=list(arguments))


def _answer(*, repository: Any, arguments: Sequence[str]) -> Any:
    """The JSON the product wrapper printed for ``arguments``; an exit other than 0 fails the test."""
    invocation = _run(repository=repository, arguments=arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` did not exit {WRAPPER_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return invocation.json()


def _record(*, repository: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product wrapper printed for ``arguments``."""
    answer = _answer(repository=repository, arguments=arguments)
    assert isinstance(answer, dict), f"`{_command(arguments=arguments)}` printed no JSON object: {answer!r}"
    return answer


def _records(*, repository: Any, arguments: Sequence[str]) -> List[Mapping[str, Any]]:
    """The JSON array of objects the product wrapper printed for ``arguments``."""
    answer = _answer(repository=repository, arguments=arguments)
    assert isinstance(answer, list) and all(isinstance(item, dict) for item in answer), (
        f"`{_command(arguments=arguments)}` printed no JSON array of objects: {answer!r}"
    )
    return answer


def _number(*, issue: Mapping[str, Any]) -> int:
    number = issue.get(FIELD_NUMBER)
    assert isinstance(number, int), f"an issue without an integer {FIELD_NUMBER}: {issue}"
    return number


def _label_names(*, issue: Mapping[str, Any]) -> List[str]:
    """The names of an issue's labels, sorted."""
    return sorted(str(label[FIELD_NAME]) for label in issue[FIELD_LABELS])


def _shown(*, issues: Sequence[Mapping[str, Any]]) -> List[Tuple[Any, Any]]:
    """Each issue's number and title, for an assertion's message."""
    return [(issue.get(FIELD_NUMBER), issue.get(FIELD_TITLE)) for issue in issues]


def _labelled_issues(*, repository: Any, label: str, state: str) -> List[Mapping[str, Any]]:
    """``issue list --state <state> --labels <label>``: every page, pull requests left out."""
    return _records(
        repository=repository, arguments=[GROUP_ISSUE, VERB_LIST, OPTION_STATE, state, OPTION_LABELS, label]
    )


def _every_issue(*, repository: Any) -> List[Tuple[Any, Any, Any, List[str]]]:
    """Each issue of the repository, in any state and with any label, as (number, title, state, label names): shown
    beside a label list that never settled, so a lagging list reads apart from labels a create dropped."""
    issues = _records(repository=repository, arguments=[GROUP_ISSUE, VERB_LIST, OPTION_STATE, STATE_ALL])
    return [
        (issue.get(FIELD_NUMBER), issue.get(FIELD_TITLE), issue.get(FIELD_STATE), _label_names(issue=issue))
        for issue in issues
    ]


def _listed_once(
    *, repository: Any, label: str, state: str, settled: Callable[..., bool], awaited: str
) -> List[Mapping[str, Any]]:
    """The bounded re-list (DL-024): ``issue list --state <state> --labels <label>`` once ``settled(issues=...)`` holds
    of it, listed again ``LIST_PAUSE_SECONDS`` later (``time.sleep``) until ``LIST_DEADLINE_SECONDS`` after the first
    list began (``time.monotonic``), when the test fails naming the last list, ``awaited`` and every issue of the
    repository."""
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        listed = _labelled_issues(repository=repository, label=label, state=state)
        if settled(issues=listed):
            return listed
        assert time.monotonic() < deadline, (
            f"the {state} issues labelled {label} are {_shown(issues=listed)} {LIST_DEADLINE_SECONDS:g} seconds after "
            f"the first list, not {awaited}; every issue of the repository: {_every_issue(repository=repository)}"
        )
        logger.info(
            "The %s issues labelled %s are %s, not %s yet; listing again", state, label, _shown(issues=listed), awaited
        )
        time.sleep(LIST_PAUSE_SECONDS)


def _await_issue_listed(*, repository: Any, label: str, state: str, number: int, listed: bool) -> None:
    """Issue ``number`` is in the ``state`` list of ``label`` (``listed``), or out of it, within the bounded re-list."""
    _listed_once(
        repository=repository,
        label=label,
        state=state,
        settled=lambda issues: (number in [issue.get(FIELD_NUMBER) for issue in issues]) == listed,
        awaited=f"a list {'with' if listed else 'without'} issue #{number}",
    )


def _the_open_update_issue(*, repository: Any) -> Mapping[str, Any]:
    """The open issues labelled ``framework-update`` are exactly one, titled ``Framework update to <NEWEST_TAG>``,
    within the bounded re-list; answers it."""
    listed = _listed_once(
        repository=repository,
        label=LABEL_UPDATE,
        state=STATE_OPEN,
        settled=lambda issues: [issue.get(FIELD_TITLE) for issue in issues] == [_title()],
        awaited=f"exactly one titled {_title()!r}",
    )
    return listed[0]


def _create_issue(*, repository: Any, title: str, body: str, label: str) -> int:
    """``create-issue --title <title> --body <body> --labels <label>``, sent by the support module's ``create_issue``:
    the created issue's number, the issue asserted to carry ``label`` alone."""
    issue = _support().create_issue(
        wrapper=repository.wrapper,
        arguments=[OPTION_TITLE, title, OPTION_BODY, body, OPTION_LABELS, label],
        title=title,
    )
    assert isinstance(issue, dict), f"the creation of the issue {title!r} answered no JSON object: {issue!r}"
    number = _number(issue=issue)
    assert _label_names(issue=issue) == [label], f"the created issue #{number} carries {_label_names(issue=issue)}"
    logger.info("Created the issue #%s labelled %s", number, label)
    return number


def _close_issue(*, repository: Any, number: int) -> None:
    """``update-issue <number> --state closed``, the issue asserted closed."""
    closed = _record(repository=repository, arguments=[CMD_UPDATE_ISSUE, str(number), OPTION_STATE, STATE_CLOSED])
    assert closed.get(FIELD_STATE) == STATE_CLOSED, f"issue #{number} reads {closed.get(FIELD_STATE)!r} after its close"
    logger.info("Closed the issue #%s", number)


def _comment_bodies(*, repository: Any, number: int) -> List[str]:
    comments = _records(repository=repository, arguments=[CMD_GET_ISSUE_COMMENTS, str(number)])
    return [str(comment.get(FIELD_BODY)) for comment in comments]


def _comments_once_posted(*, repository: Any, number: int) -> List[str]:
    """The bounded re-read: issue ``number``'s comment bodies once one is listed, read again ``COMMENT_PAUSE_SECONDS``
    later (``time.sleep``) until ``COMMENT_DEADLINE_SECONDS`` after the first read began (``time.monotonic``), when the
    test fails."""
    deadline = time.monotonic() + COMMENT_DEADLINE_SECONDS
    while True:
        bodies = _comment_bodies(repository=repository, number=number)
        if bodies:
            return bodies
        assert time.monotonic() < deadline, (
            f"issue #{number} lists no comment {COMMENT_DEADLINE_SECONDS:g} seconds after the first read"
        )
        logger.info("Issue #%s lists no comment yet; reading its comments again", number)
        time.sleep(COMMENT_PAUSE_SECONDS)


def _label(*, repository: Any, name: str) -> Optional[Mapping[str, Any]]:
    """The label ``name`` as ``call issues/get-label --path name=<name>`` prints it, or ``None`` when the read exits 1
    naming ``HTTP 404``; any other answer fails the test."""
    arguments = [CMD_CALL, OPERATION_GET_LABEL, OPTION_PATH, PARAMETER_NAME + FIELD_ASSIGNMENT + name]
    invocation = _run(repository=repository, arguments=arguments)
    if invocation.returncode == WRAPPER_API_FAILURE and NOT_FOUND_ANSWER.search(string=invocation.stderr):
        return None
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` neither read the label nor answered HTTP 404: "
        f"{_printed(invocation=invocation)}"
    )
    label = invocation.json()
    assert isinstance(label, dict) and label.get(FIELD_NAME) == name, (
        f"`{_command(arguments=arguments)}` printed {label!r}, not the label {name}"
    )
    return label


def _claim_check(*, repository: Any, number: int) -> int:
    """``claim-check <number>``'s exit code, asserted to be 0 (claimed) or 3 (unclaimed)."""
    arguments = [CMD_CLAIM_CHECK, str(number)]
    invocation = _run(repository=repository, arguments=arguments)
    assert invocation.returncode in CLAIM_CHECK_EXITS, (
        f"`{_command(arguments=arguments)}` exited neither {CLAIM_CHECK_CLAIMED} nor {CLAIM_CHECK_UNCLAIMED}: "
        f"{_printed(invocation=invocation)}"
    )
    return int(invocation.returncode)


# ---------------------------------------------------------------------------------------------------------------------
# The setup, once for the module
# ---------------------------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def update_machines(ephemeral_repository: Any) -> UpdateMachines:
    """The framework source, machine A, the setup commit pushed from A, machine B cloned after it, and both result
    files written ``available`` ``NEWEST_TAG``; the fixture's clone asserted to stay at the seed."""
    support = _support()
    repository = ephemeral_repository
    workspace = repository.clone.parent
    source_url = _framework_source(workspace=workspace)
    token = support.read_test_token(path=support.find_test_credential(checkout=support.CHECKOUT))
    a = _machine(repository=repository, token=token, workspace=workspace, spec=MACHINE_A)
    setup_sha = _setup_commit(machine=a, default_branch=repository.default_branch, source_url=source_url)
    b = _machine(repository=repository, token=token, workspace=workspace, spec=MACHINE_B)
    b_head = _head(git=b.git)
    assert b_head == setup_sha, f"machine B, cloned after the setup push, is at {b_head}, not at {setup_sha}"
    fixture_head = _head(git=repository.git)
    assert fixture_head == repository.seed_sha, (
        f"the fixture's clone is at {fixture_head}, not at the seed {repository.seed_sha}"
    )
    for machine in (a, b):
        _write_record(machine=machine, record=_available_record())
    return UpdateMachines(a=a, b=b, setup_sha=setup_sha)


# ---------------------------------------------------------------------------------------------------------------------
# Step 1: two filers
# ---------------------------------------------------------------------------------------------------------------------


def _filer_how(*, machine: Machine, invocation: Any, number: int) -> str:
    """How ``machine``'s ``file`` answered: it exited 0 printing ``in-progress <tag>: issue #<number> (<how>)``, one
    of ``FILER_HOWS``."""
    assert invocation.returncode == EXIT_DONE, (
        f"machine {machine.name}'s `{STEP_FILE}` did not exit {EXIT_DONE}: {_printed(invocation=invocation)}"
    )
    line = _line(machine=machine, invocation=invocation)
    hows = [how for how in FILER_HOWS if line == LINE_IN_PROGRESS.format(tag=NEWEST_TAG, number=number, how=how)]
    assert hows, (
        f"machine {machine.name}'s `{STEP_FILE}` printed {line!r}, not `in-progress {NEWEST_TAG}: issue #{number}` "
        f"with one of {FILER_HOWS}"
    )
    return hows[0]


def _assert_duplicates_closed(*, repository: Any, number: int, count: int) -> None:
    """The closed issues labelled ``framework-update`` are ``count`` issues titled for the tag, within the bounded
    re-list, each carrying exactly the comment ``Duplicate of #<number>``, marked."""
    closed = _listed_once(
        repository=repository,
        label=LABEL_UPDATE,
        state=STATE_CLOSED,
        settled=lambda issues: [issue.get(FIELD_TITLE) for issue in issues] == [_title()] * count,
        awaited=f"{count} titled {_title()!r}, one for each filer that closed its own",
    )
    expected = _marked(text=DUPLICATE_COMMENT.format(number=number))
    for duplicate in closed:
        own = _number(issue=duplicate)
        bodies = _comments_once_posted(repository=repository, number=own)
        assert bodies == [expected], f"the closed duplicate #{own} holds the comments {bodies}, not [{expected!r}]"


def _before_first_release(*, body: str) -> List[str]:
    """The lines of ``body`` that are not blank, after its line ``## Releases crossed`` and before its first line
    opening with ``### ``; a body without that heading fails."""
    lines = body.splitlines()
    assert RELEASES_HEADING in lines, f"the body of the update issue has no line {RELEASES_HEADING!r}:\n{body}"
    after = lines[lines.index(RELEASES_HEADING) + 1 :]
    releases = [index for index, line in enumerate(after) if line.startswith(RELEASE_HEADING_PREFIX)]
    end = releases[0] if releases else len(after)
    return [line for line in after[:end] if line.strip()]


def _assert_update_issue(*, repository: Any, number: int) -> None:
    """Issue ``number`` carries ``framework-update`` alone (``auto``: no waiting label), and its body opens with the
    provenance lines and holds the message of each release crossed, in tag order (AC-1.5); under ``## Releases
    crossed``, before the first release, it holds only the paragraph of the target's contract line (issue #173 design
    D10, AC-4.2)."""
    issue = _record(repository=repository, arguments=[CMD_GET_ISSUE, str(number)])
    labels = _label_names(issue=issue)
    assert labels == [LABEL_UPDATE], f"the update issue #{number} carries {labels}, not [{LABEL_UPDATE!r}]"
    body = issue.get(FIELD_BODY)
    assert isinstance(body, str), f"the update issue #{number} has the body {body!r}"
    opening = tuple(body.splitlines()[: len(PROVENANCE_LINES)])
    assert opening == PROVENANCE_LINES, f"the update issue #{number} opens with {opening}, not {PROVENANCE_LINES}"
    positions = [body.find(message) for _, message in RELEASES]
    assert all(position >= 0 for position in positions) and positions == sorted(positions), (
        f"the body of the update issue #{number} does not hold the messages of {[tag for tag, _ in RELEASES]} in "
        f"that order:\n{body}"
    )
    paragraph = CONTRACT_PARAGRAPH.format(tag=NEWEST_TAG, line=CONTRACT_LINE)
    shown = _before_first_release(body=body)
    assert shown == [paragraph], (
        f"the update issue #{number} holds {shown} under {RELEASES_HEADING!r} before its first release, not "
        f"[{paragraph!r}]:\n{body}"
    )


def test_two_filers_leave_one_open_issue(ephemeral_repository: Any, update_machines: UpdateMachines) -> None:
    """AC-10.1, AC-2.1, AC-1.5: ``file`` in A and B together leaves one open update issue, which both record; every
    other issue they created is closed as its duplicate, and the survivor's body holds the provenance lines and both
    releases' notes."""
    repository = ephemeral_repository
    machines = update_machines.both
    answers = _run_steps(runs=[(machine, [STEP_FILE]) for machine in machines])
    number = _number(issue=_the_open_update_issue(repository=repository))
    hows = [
        _filer_how(machine=machine, invocation=invocation, number=number)
        for machine, invocation in zip(machines, answers)
    ]
    assert hows.count(HOW_CREATED) == 1, f"the two filers of issue #{number} answered {hows}, not one {HOW_CREATED}"
    _assert_duplicates_closed(repository=repository, number=number, count=hows.count(HOW_RECONCILED))
    for machine in machines:
        _assert_record(machine=machine, expected=_in_progress_record(number=number))
    _assert_update_issue(repository=repository, number=number)


# ---------------------------------------------------------------------------------------------------------------------
# Step 2: the hold
# ---------------------------------------------------------------------------------------------------------------------


def _assert_held_takes(*, repository: Any, update_machines: UpdateMachines, number: int, hold: int) -> None:
    """With the hold issue ``hold`` open: ``take <number>`` in A and in B each exits 11 printing ``held <tag>: hold``
    and records it; no claim and no branch follow; ``hold-check`` in A exits 11 naming ``hold``."""
    machines = update_machines.both
    answers = _run_steps(runs=[(machine, _take_arguments(number=number, machine=machine)) for machine in machines])
    for machine, invocation in zip(machines, answers):
        _assert_step(
            machine=machine,
            invocation=invocation,
            status=EXIT_HELD,
            line=LINE_HELD.format(tag=NEWEST_TAG, reason=REASON_HOLD),
        )
        _assert_record(machine=machine, expected=_held_record(reason=REASON_HOLD))
    claimed = _claim_check(repository=repository, number=number)
    assert claimed == CLAIM_CHECK_UNCLAIMED, f"`{CMD_CLAIM_CHECK} {number}` exited {claimed} after the held takes"
    tip = _remote_tip(machine=update_machines.a, ref=_branch_ref())
    assert tip is None, f"{_branch_ref()} exists at {tip} after the held takes"
    (checked,) = _run_steps(runs=[(update_machines.a, [STEP_HOLD_CHECK])])
    _assert_step(
        machine=update_machines.a,
        invocation=checked,
        status=EXIT_HELD,
        line=LINE_HOLD_CHECK_HELD.format(number=hold),
    )


def test_hold_stops_take(ephemeral_repository: Any, update_machines: UpdateMachines) -> None:
    """AC-4.1, AC-4.2: an open issue labelled ``framework-update-hold`` stops ``take`` before any claim or push and
    makes ``hold-check`` exit 11; once it is closed, ``hold-check`` exits 0."""
    repository = ephemeral_repository
    number = _number(issue=_the_open_update_issue(repository=repository))
    hold = _create_issue(
        repository=repository, title=HOLD_TITLE.format(run_id=repository.run_id), body=HOLD_BODY, label=LABEL_HOLD
    )
    try:
        _await_issue_listed(repository=repository, label=LABEL_HOLD, state=STATE_OPEN, number=hold, listed=True)
        _assert_held_takes(repository=repository, update_machines=update_machines, number=number, hold=hold)
    finally:
        _close_issue(repository=repository, number=hold)
    _await_issue_listed(repository=repository, label=LABEL_HOLD, state=STATE_OPEN, number=hold, listed=False)
    (released,) = _run_steps(runs=[(update_machines.a, [STEP_HOLD_CHECK])])
    _assert_step(machine=update_machines.a, invocation=released, status=EXIT_DONE, line=LINE_NO_HOLD)


# ---------------------------------------------------------------------------------------------------------------------
# Step 3: two racing claimers
# ---------------------------------------------------------------------------------------------------------------------


def _race(*, results: Sequence[Tuple[Machine, Any]], number: int) -> Tuple[Tuple[Machine, Any], Tuple[Machine, Any]]:
    """The winner and the loser of the takes of issue ``number``: exactly one exited 0, and the other exited 16
    printing ``not taken #<number>: ...``."""
    everyone = "\n".join(f"machine {machine.name}: {_printed(invocation=answer)}" for machine, answer in results)
    winners = [result for result in results if result[1].returncode == EXIT_DONE]
    assert len(winners) == 1, f"{len(winners)} takes of issue #{number} exited {EXIT_DONE}, not one:\n{everyone}"
    winner = winners[0]
    loser = next(result for result in results if result[0].name != winner[0].name)
    assert loser[1].returncode == EXIT_NOT_TAKEN, (
        f"machine {loser[0].name}'s take of issue #{number} exited {loser[1].returncode}, not {EXIT_NOT_TAKEN}:\n"
        f"{everyone}"
    )
    refused = _line(machine=loser[0], invocation=loser[1])
    assert refused.startswith(LINE_NOT_TAKEN_PREFIX.format(number=number)), (
        f"machine {loser[0].name}'s take of issue #{number} printed {refused!r}"
    )
    return winner, loser


def test_two_racing_claimers_one_holder(ephemeral_repository: Any, update_machines: UpdateMachines) -> None:
    """AC-10.1: ``take <N>`` in A and B together leaves one holder: its take exits 0 and pushes
    ``framework-update-<tag>`` at the trunk tip, the claim label names it, and only its result file changed."""
    repository = ephemeral_repository
    machines = update_machines.both
    number = _number(issue=_the_open_update_issue(repository=repository))
    before = {machine.name: machine.result.read_bytes() for machine in machines}
    answers = _run_steps(runs=[(machine, _take_arguments(number=number, machine=machine)) for machine in machines])
    (winner, won), (loser, _) = _race(results=list(zip(machines, answers)), number=number)
    logger.info("Issue #%s went to machine %s", number, winner.name)
    trunk = _remote_tip(machine=winner, ref=HEADS_PREFIX + repository.default_branch)
    line = LINE_TAKEN.format(number=number, branch=_branch(), sha=trunk)
    _assert_step(machine=winner, invocation=won, status=EXIT_DONE, line=line)
    tip = _remote_tip(machine=winner, ref=_branch_ref())
    assert tip == trunk, f"{_branch_ref()} is at {tip}, not at the trunk tip {trunk}"
    label = _label(repository=repository, name=CLAIM_LABEL_FORMAT.format(number=number))
    assert label is not None and label.get(FIELD_DESCRIPTION) == winner.description, (
        f"the claim label of issue #{number} reads {label}, not the description {winner.description!r}"
    )
    assert winner.result.read_bytes() != before[winner.name], f"machine {winner.name}'s result file did not change"
    _assert_record(machine=winner, expected=_in_progress_record(number=number))
    assert loser.result.read_bytes() == before[loser.name], f"machine {loser.name}'s result file changed"


# ---------------------------------------------------------------------------------------------------------------------
# Step 4: the skip
# ---------------------------------------------------------------------------------------------------------------------


def test_closed_issue_skips_tag(ephemeral_repository: Any, update_machines: UpdateMachines) -> None:
    """AC-5.4: with the update issue closed, ``file`` with ``available <tag>`` exits 11 and records ``held``
    ``skipped``."""
    repository = ephemeral_repository
    a = update_machines.a
    number = _number(issue=_the_open_update_issue(repository=repository))
    _close_issue(repository=repository, number=number)
    _await_issue_listed(repository=repository, label=LABEL_UPDATE, state=STATE_OPEN, number=number, listed=False)
    _await_issue_listed(repository=repository, label=LABEL_UPDATE, state=STATE_CLOSED, number=number, listed=True)
    _write_record(machine=a, record=_available_record())
    (filed,) = _run_steps(runs=[(a, [STEP_FILE])])
    _assert_step(
        machine=a, invocation=filed, status=EXIT_HELD, line=LINE_HELD.format(tag=NEWEST_TAG, reason=REASON_SKIPPED)
    )
    _assert_record(machine=a, expected=_held_record(reason=REASON_SKIPPED))


# ---------------------------------------------------------------------------------------------------------------------
# Step 5: the forge facts (AC-10.2)
# ---------------------------------------------------------------------------------------------------------------------


def _assert_empty_lease_refused(*, machine: Machine) -> None:
    """A create push of a commit other than the branch's tip onto the existing ``framework-update-<tag>``, leased on
    the ref's absence, exits non-zero with its porcelain line flagged ``!``, and the branch keeps its tip."""
    ref = _branch_ref()
    tip = _remote_tip(machine=machine, ref=ref)
    assert tip is not None, f"{ref} does not exist; test_two_racing_claimers_one_holder pushes it"
    message = FACT_COMMIT_MESSAGE.format(branch=_branch())
    commit_tree = [GIT_COMMIT_TREE, GIT_PARENT_OPTION, HEAD, GIT_MESSAGE_OPTION, message, HEAD_TREE]
    other = str(_git(git=machine.git, arguments=commit_tree).stdout).strip()
    assert other != tip, f"the commit {other} made on machine {machine.name}'s HEAD is the branch's tip"
    lease = LEASE_FORMAT.format(ref=ref, expect="")
    refspec = REFSPEC_FORMAT.format(source=other, destination=ref)
    arguments = [GIT_PUSH, GIT_PORCELAIN_OPTION, lease, _support().ORIGIN_REMOTE, refspec]
    pushed = machine.git.run(arguments=arguments, authenticated=True)
    assert pushed.returncode != GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` was accepted: {_printed(invocation=pushed)}"
    )
    flags = _porcelain_flags(output=pushed.stdout, ref=ref)
    assert flags == [PUSH_REJECTED_FLAG], (
        f"`git {_command(arguments=arguments)}` flagged {ref} {flags}, not [{PUSH_REJECTED_FLAG!r}]: "
        f"{_printed(invocation=pushed)}"
    )
    kept = _remote_tip(machine=machine, ref=ref)
    assert kept == tip, f"{ref} moved from {tip} to {kept} after the refused push"


def _assert_existing_label_created(*, repository: Any) -> None:
    """``label create`` of ``FACT_LABEL`` exits 0 printing it while it is absent, and again once it exists."""
    absent = _label(repository=repository, name=FACT_LABEL)
    assert absent is None, f"the label {FACT_LABEL} exists before its first creation: {absent}"
    arguments = [
        GROUP_LABEL,
        VERB_CREATE,
        OPTION_NAME,
        FACT_LABEL,
        OPTION_COLOR,
        FACT_LABEL_COLOR,
        OPTION_DESCRIPTION,
        FACT_LABEL_DESCRIPTION,
    ]
    created = _record(repository=repository, arguments=arguments)
    assert created.get(FIELD_NAME) == FACT_LABEL, f"`{_command(arguments=arguments)}` printed {created}"
    assert _label(repository=repository, name=FACT_LABEL) is not None, f"no label {FACT_LABEL} after its creation"
    again = _record(repository=repository, arguments=arguments)
    assert again.get(FIELD_NAME) == FACT_LABEL, (
        f"`{_command(arguments=arguments)}` of the existing label printed {again}"
    )


def _assert_created_issue_listed(*, repository: Any) -> None:
    """An issue labelled ``FACT_LABEL``, whose number ``create-issue`` printed, is in an ``issue list`` of its label
    within the bounded re-list; it is closed afterwards, in a ``finally``."""
    number = _create_issue(
        repository=repository, title=FACT_TITLE.format(run_id=repository.run_id), body=FACT_BODY, label=FACT_LABEL
    )
    try:
        _await_issue_listed(repository=repository, label=FACT_LABEL, state=STATE_OPEN, number=number, listed=True)
    finally:
        _close_issue(repository=repository, number=number)


def test_forge_facts(ephemeral_repository: Any, update_machines: UpdateMachines) -> None:
    """AC-10.2: the forge facts the design relies on: the empty lease refuses a create push onto an existing branch,
    a created issue is in a list of its label within ``LIST_DEADLINE_SECONDS``, and ``label create`` of an existing
    label exits 0."""
    _assert_empty_lease_refused(machine=update_machines.a)
    _assert_existing_label_created(repository=ephemeral_repository)
    _assert_created_issue_listed(repository=ephemeral_repository)
