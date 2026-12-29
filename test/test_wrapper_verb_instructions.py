"""The wrapper verbs and ``call`` records the shipped instructions name (issue #78, AC-1).

An agent runs only what a product wrapper has. The assets named verbs and options no wrapper has
(``remove-label --run-id``, ``get-variable``, a wrapper ``check-pr``), a GitLab checklist toggle as required on both
hosts, GitHub spellings with no GitLab counterpart (``create-issue``, ``delete-remote-branch``, a PR body under
``mr create``), a GitLab MR left "without its source" where GitLab closes it, and a ``scripts/`` glob that misses both
wrappers. Each site names the forge's own verb, or the ``call`` record that does the work where no verb exists
(DL-001: no new verb). A row is one site, the part of the file AC-1 names, and one phrase:
``test_a_site_names_no_missing_verb`` asserts the wrong phrase is gone, ``test_a_site_names_the_forge_spelling``
that the named verb or record is there. Whitespace runs, line breaks included, fold to one space before matching;
a phrase that starts or ends with a word character matches only as a whole token, so ``label-remove`` never
satisfies a row about ``remove-label`` and ``issue created`` never satisfies one about ``issue create``.

Issue #85 adds rows of the same two kinds (AC-7.1): each caller that picks a run by head SHA names ``ci runs --sha``,
each that reads a run's logs for a failure names ``ci grep``, and both Rung 0 copies quote the suffixes ``get-jobs``
prints instead of a ``runner_name=`` line it never prints; and (UB-6) each of those sites still reads the complete
logs of every non-successful job and enumerates every failure before changing anything.

The housekeeping agent's Discovery Step 3 (AC-1.9) is a list of numbered steps, so its order is a test too:
``test_the_housekeeping_agent_tries_the_wrapper_before_a_cli`` asserts the first step naming each wrapper path comes
before the ``gh`` and the ``glab`` CLI step, ``test_the_housekeeping_agent_allows_a_cli_only_where_the_project_does``
that each CLI step carries the condition (``glab`` may refer back to the one ``gh`` states).

Issue #84 adds rows of the same two kinds for its search verb (AC-7.4). The intake agents' G.4 duplicate check and
the Kiro setup prompt's copy of the capacity ladder's Rung 2 search open AND closed issues with ``issue search``, the
one spelling on both wrappers, instead of a listing (AC-7.1), and keep their open-match, closed-match and no-match
branches (UB-4). Each host's list in the setup prompts' wrapper parts and in the orchestrators' "Subcommands you rely
on" names the verb (AC-7.2).

Issue #101 adds rows of the same kind (AC-5.1, AC-5.2): each site its design's D10 names runs the start or release
verb with the run id (``--run-id <run id>``), and each claim AC-5.1 names says the claim records this machine's host
name, the wrapper's ``--host`` default. Close-session's Step 6 now names the release verb, which takes ``--run-id``, so
the row barring that option from it goes. ``test_every_start_and_release_in_a_work_text_names_the_run`` asserts that no
code span of the D10 files under ``clients/`` runs a start verb, or a release verb other than the retire-by-host form
(``--claim-host``), with an argument and no ``--run-id``; ``test_a_resolved_issue_is_released_after_its_close`` that
where an issue is closed as resolved the release with the run id stands after the close (``update-issue``), by
position, as the housekeeping order test orders its steps.

After the release holding both verbs was promoted, the sites the two specs left for then gain rows of the same kinds:
this repository's own ``git-push.md`` Step F and the capacity ladder's Rung 0 pick the run of a head SHA with ``ci
runs --sha`` (issue #85's Residuals), and the product-management agents' duplicate check searches with ``issue
search``, keeping its open-match and regression branches (issue #84's Residuals).

Issue #187 adds rows of the same kind (AC-5.1 to AC-5.3, AC-1.5): the shared quoting text,
``clients/common/docs/wrapper-text.md``, names the file options, ``--phrase``, the file-writing tool, single quotes for
a pattern and the shells; both setup prompts install it beside the other shared docs; and each site its design's D8
names shows the file option or ``--phrase`` and cites the text by its installed path, ``.claude/docs/wrapper-text.md``
or ``.kiro/docs/wrapper-text.md``. ``test_no_client_text_shows_an_inline_body`` asserts that no file under
``clients/`` (a Kiro agent descriptor's ``prompt`` read from its JSON) and neither setup prompt shows an inline body:
``-f description=``, ``--description "<body>"`` or ``--body '<note>'``.

Run: ``python scripts/run_tests.py test/test_wrapper_verb_instructions.py``.
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

CLOSE_SESSION_CLAUDE = "clients/claude/commands/close-session.md"
CLOSE_SESSION_KIRO = "clients/kiro/prompts/close-session.md"
WORK_ISSUE = "clients/claude/commands/work-issue.md"
ORCHESTRATOR_CLAUDE = "clients/claude/agents/issue-work-orchestrator.md"
ORCHESTRATOR_KIRO = "clients/kiro/agents/issue-work-orchestrator.md"
HOUSEKEEPING_CLAUDE = "clients/claude/agents/issue-housekeeping-agent.md"
HOUSEKEEPING_KIRO = "clients/kiro/agents/issue-housekeeping-agent.json"
INTAKE_CLAUDE = "clients/claude/agents/issue-intake-agent.md"
INTAKE_KIRO = "clients/kiro/agents/issue-intake-agent.json"
PRODUCT_MANAGEMENT_CLAUDE = "clients/claude/agents/product-management-agent.md"
PRODUCT_MANAGEMENT_KIRO = "clients/kiro/agents/product-management-agent.json"
GIT_PUSH_COMMAND = ".claude/commands/git-push.md"
FILING_RULE = "clients/claude/rules/issue-filing-discipline.md"
DELIVERY_DOC = "clients/common/docs/delivery.md"
LADDER_DOC = "docs/ci-capacity-ladder.md"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
TEMPLATES_README = "templates/README.md"
MERGE_STEWARD = "src/payload/scripts/merge_steward.py"
GITLAB_WRAPPER = "src/payload/scripts/gitlab_wrapper.py"
AUTO_WORK_CLAUDE = "clients/claude/commands/auto-work.md"
AUTO_WORK_KIRO = "clients/kiro/prompts/auto-work.md"
TRACKING_RULE = "clients/claude/rules/issue-tracking.md"

# A Kiro agent descriptor carries its instructions as one JSON string.
FIELD_PROMPT = "prompt"

# What ends a section: the next line opening a part of the same or a higher level.
STEP_END_RE = re.compile(r"^\*\*", re.MULTILINE)
H2_END_RE = re.compile(r"^#{1,2} ", re.MULTILINE)
H3_END_RE = re.compile(r"^#{2,3} ", re.MULTILINE)
PARAGRAPH_END_RE = re.compile(r"^[ \t]*$", re.MULTILINE)
NUMBERED_ITEM_END_RE = re.compile(r"^\d+[a-z]?\. ", re.MULTILINE)
BULLET_END_RE = re.compile(r"^- ", re.MULTILINE)
# A level-2 part of a file a setup prompt embeds in a fence ends at the next level-1 or level-2 heading or the fence.
FENCED_H2_END_RE = re.compile(r"^(?:#{1,2} |```)", re.MULTILINE)
# What opens a numbered step of a Discovery step: `3.1 `, `3.2 `, ... at the start of a line, indentation allowed.
SUB_STEP_RE = re.compile(r"^[ \t]*\d+\.\d+ ", re.MULTILINE)

WHITESPACE_RE = re.compile(r"\s+")
WORD_CHAR_RE = re.compile(r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
# Characters of folded text shown on each side of a phrase that is still there.
CONTEXT_CHARS = 60


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT)} does not exist"
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def _collapsed(text: str) -> str:
    """The text with each whitespace run, line breaks included, collapsed to one space."""
    return WHITESPACE_RE.sub(" ", text)


def _phrase_re(phrase: str) -> re.Pattern[str]:
    """``phrase`` as a token: a word character at either end may not continue a longer word or hyphenated name."""
    head = TOKEN_HEAD if WORD_CHAR_RE.match(phrase[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(phrase[-1]) else ""
    return re.compile(head + re.escape(phrase) + tail)


@dataclass(frozen=True)
class Section:
    """One part of one shipped file: from ``start`` (which occurs once) to the first ``end`` after it.

    With no ``start`` the section is the whole text.
    """

    path: str
    label: str
    start: str = ""
    end: re.Pattern[str] | None = None

    def _source(self) -> str:
        return _read(path=ROOT / self.path)

    def _span(self) -> str:
        """The section as written, line breaks and indentation kept."""
        source = self._source()
        if not self.start:
            return source
        assert source.count(self.start) == 1, f"{self.path}: `{self.start}` does not occur exactly once"
        begin = source.index(self.start)
        stop = len(source)
        if self.end is not None:
            match = self.end.search(source, begin + len(self.start))
            assert match is not None, f"{self.path}: nothing ends the section that opens with `{self.start}`"
            stop = match.start()
        return source[begin:stop]

    def text(self) -> str:
        """The section's text, whitespace folded."""
        return _collapsed(text=self._span())

    def sub_steps(self) -> list[str]:
        """The section's numbered steps (``3.1``, ``3.2``, ...) in order, each whitespace folded and without its number.

        The text before the first numbered step is not a step.
        """
        return [_collapsed(text=part).strip() for part in SUB_STEP_RE.split(string=self._span())[1:]]


@dataclass(frozen=True)
class KiroAgentPromptSection(Section):
    """A section of a Kiro agent descriptor's ``prompt`` string, parsed from the JSON rather than its raw text."""

    def _source(self) -> str:
        prompt = json.loads(_read(path=ROOT / self.path))[FIELD_PROMPT]
        assert isinstance(prompt, str), f"{self.path}: `{FIELD_PROMPT}` is not a string"
        return prompt


@dataclass(frozen=True)
class ModuleDocstringSection(Section):
    """A section of a Python module's docstring."""

    def _source(self) -> str:
        docstring = ast.get_docstring(node=ast.parse(source=_read(path=ROOT / self.path)))
        assert docstring is not None, f"{self.path} has no module docstring"
        return docstring


# close-session (both): Step 2, the task-item gate; Step 6, the worktree, branch, lock and claim markers.
STEP_2_CLAUDE = Section(path=CLOSE_SESSION_CLAUDE, label="Step 2", start="**Step 2 —", end=STEP_END_RE)
STEP_6_CLAUDE = Section(path=CLOSE_SESSION_CLAUDE, label="Step 6", start="**Step 6 —", end=STEP_END_RE)
STEP_2_KIRO = Section(path=CLOSE_SESSION_KIRO, label="Step 2", start="**Step 2 —", end=STEP_END_RE)
STEP_6_KIRO = Section(path=CLOSE_SESSION_KIRO, label="Step 6", start="**Step 6 —", end=STEP_END_RE)
WORK_ISSUE_STEP_7 = Section(path=WORK_ISSUE, label="Step 7", start="**Step 7:", end=STEP_END_RE)
WORK_ISSUE_STEP_8 = Section(path=WORK_ISSUE, label="Step 8", start="**Step 8:", end=STEP_END_RE)

# The orchestrator (both): its "Subcommands you rely on" paragraph, its PR step and the two that delete the branch.
SUBCOMMANDS_HEAD = "Subcommands you rely on"
PR_HEAD = "## PR (prepare and land the merge request)"
HAND_OFF_HEAD = "## HAND_OFF"
MERGE_CLEANUP_HEAD = "## MERGE_CLEANUP"
SUBCOMMANDS_CLAUDE = Section(
    path=ORCHESTRATOR_CLAUDE, label="Subcommands you rely on", start=SUBCOMMANDS_HEAD, end=PARAGRAPH_END_RE
)
SUBCOMMANDS_KIRO = Section(
    path=ORCHESTRATOR_KIRO, label="Subcommands you rely on", start=SUBCOMMANDS_HEAD, end=PARAGRAPH_END_RE
)
PR_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="PR", start=PR_HEAD, end=H2_END_RE)
PR_KIRO = Section(path=ORCHESTRATOR_KIRO, label="PR", start=PR_HEAD, end=H2_END_RE)
HAND_OFF_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="HAND_OFF", start=HAND_OFF_HEAD, end=H2_END_RE)
HAND_OFF_KIRO = Section(path=ORCHESTRATOR_KIRO, label="HAND_OFF", start=HAND_OFF_HEAD, end=H2_END_RE)
MERGE_CLEANUP_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="MERGE_CLEANUP", start=MERGE_CLEANUP_HEAD, end=H2_END_RE)
MERGE_CLEANUP_KIRO = Section(path=ORCHESTRATOR_KIRO, label="MERGE_CLEANUP", start=MERGE_CLEANUP_HEAD, end=H2_END_RE)

# The housekeeping agent (both): Discovery Step 3, the issue-access mechanism.
DISCOVERY_3_HEAD = "## Discovery Step 3:"
DISCOVERY_3_CLAUDE = Section(path=HOUSEKEEPING_CLAUDE, label="Discovery Step 3", start=DISCOVERY_3_HEAD, end=H2_END_RE)
DISCOVERY_3_KIRO = KiroAgentPromptSection(
    path=HOUSEKEEPING_KIRO, label="Discovery Step 3", start=DISCOVERY_3_HEAD, end=H2_END_RE
)

# The capacity ladder's Rung 1 and its copy in the Kiro setup prompt's steering 8.25.
RUNG_1_HEAD = "## Rung 1 —"
RUNG_1_LADDER = Section(path=LADDER_DOC, label="Rung 1", start=RUNG_1_HEAD, end=H2_END_RE)
RUNG_1_SETUP_KIRO = Section(path=SETUP_KIRO, label="Rung 1", start=RUNG_1_HEAD, end=H2_END_RE)
# Its Rung 0, the same twins.
RUNG_0_HEAD = "## Rung 0 —"
RUNG_0_LADDER = Section(path=LADDER_DOC, label="Rung 0", start=RUNG_0_HEAD, end=H2_END_RE)
RUNG_0_SETUP_KIRO = Section(path=SETUP_KIRO, label="Rung 0", start=RUNG_0_HEAD, end=H2_END_RE)

# The git-push workflow's CI monitoring: the Kiro setup prompt's Step F and the Claude setup prompt's `git-push.md`
# bullet that specifies it.
STEP_F_SETUP_KIRO = Section(path=SETUP_KIRO, label="Step F", start="## Step F: Monitor CI", end=FENCED_H2_END_RE)
PUSH_BULLET_SETUP_CLAUDE = Section(
    path=SETUP_CLAUDE,
    label="git-push.md bullet",
    start="- **One CI run per fix batch.**",
    end=PARAGRAPH_END_RE,
)
# This repository's own `git-push.md`, written from that bullet and outside `config/toolchain.json`: its Step F.
STEP_F_GIT_PUSH = Section(path=GIT_PUSH_COMMAND, label="Step F", start="## Step F: Monitor CI", end=H2_END_RE)

# The intake agent (both): G.4, the duplicate and adjacency check, which ends at its paragraph's blank line.
G4_HEAD = "G.4 DUPLICATE AND ADJACENCY CHECK"
G4_INTAKE_CLAUDE = Section(path=INTAKE_CLAUDE, label="G.4", start=G4_HEAD, end=PARAGRAPH_END_RE)
G4_INTAKE_KIRO = KiroAgentPromptSection(path=INTAKE_KIRO, label="G.4", start=G4_HEAD, end=PARAGRAPH_END_RE)

# The product-management agent (both): filing gate step 5, its duplicate and adjacency check.
PM_DEDUPE_HEAD = "5. DUPLICATE AND ADJACENCY CHECK"
PM_DEDUPE_CLAUDE = Section(
    path=PRODUCT_MANAGEMENT_CLAUDE, label="filing gate 5", start=PM_DEDUPE_HEAD, end=PARAGRAPH_END_RE
)
PM_DEDUPE_KIRO = KiroAgentPromptSection(
    path=PRODUCT_MANAGEMENT_KIRO, label="filing gate 5", start=PM_DEDUPE_HEAD, end=PARAGRAPH_END_RE
)

# The capacity ladder's Rung 2 and its copy in the Kiro setup prompt's steering 8.25: the check for an existing issue.
RUNG_2_HEAD = "## Rung 2 —"
RUNG_2_LADDER = Section(path=LADDER_DOC, label="Rung 2", start=RUNG_2_HEAD, end=H2_END_RE)
RUNG_2_SETUP_KIRO = Section(path=SETUP_KIRO, label="Rung 2", start=RUNG_2_HEAD, end=H2_END_RE)

# The setup prompts: the wrapper parts, the verification and report lines about the wrapper, the filing rule.
PART_5_3 = Section(path=SETUP_CLAUDE, label="Part 5.3", start="### Part 5.3 —", end=H3_END_RE)
CHECK_10 = Section(
    path=SETUP_CLAUDE, label="Verification checklist item 10", start="10. Git wrapper —", end=NUMBERED_ITEM_END_RE
)
NEW_SUBCOMMANDS = Section(
    path=SETUP_CLAUDE,
    label="New wrapper subcommands line",
    start="- New wrapper subcommands required",
    end=BULLET_END_RE,
)
PART_6_2 = Section(path=SETUP_KIRO, label="Part 6.2", start="### Part 6.2 —", end=H3_END_RE)
REPORT_8A = Section(path=SETUP_KIRO, label="PART 8A report", start="## Custom agents (PART 8A)", end=H2_END_RE)
FILING_RULE_SETUP_KIRO = Section(
    path=SETUP_KIRO, label="steering 8.32", start="### 8.32 `issue-filing-discipline.md`", end=H3_END_RE
)

FILING_MECHANICS = Section(path=FILING_RULE, label="Filing mechanics", start="## Filing mechanics", end=H2_END_RE)
DELIVERY_SECTION_3 = Section(path=DELIVERY_DOC, label="section 3", start="## 3.", end=H2_END_RE)
STEWARD_DOCSTRING = ModuleDocstringSection(path=MERGE_STEWARD, label="module docstring")
README = Section(path=TEMPLATES_README, label="whole file")
GITLAB_WRAPPER_FILE = Section(path=GITLAB_WRAPPER, label="whole file")

# Issue #101 (D10): the parts that claim, re-claim or release an issue. work-issue: Step 2, the claim; its last part,
# the ambiguous-issue release, which runs to the end of the file.
WORK_ISSUE_STEP_2 = Section(path=WORK_ISSUE, label="Step 2", start="**Step 2:", end=STEP_END_RE)
WORK_ISSUE_ESCALATION = Section(
    path=WORK_ISSUE,
    label="Escalation and the ambiguous-issue path",
    start="**Escalation and the ambiguous-issue path**",
)
# The orchestrator (both): SELECT (its step 4 claims), FIX step 1 (the ambiguous-issue release), QUEUE (the steward
# re-claim) and RESOLVE (the close, then the release).
SELECT_HEAD = "## SELECT"
FIX_STEP_1_HEAD = "1. **Synthesize the prompt.**"
QUEUE_HEAD = "## QUEUE (`merge: steward`)"
RESOLVE_HEAD = "## RESOLVE"
SELECT_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="SELECT", start=SELECT_HEAD, end=H2_END_RE)
SELECT_KIRO = Section(path=ORCHESTRATOR_KIRO, label="SELECT", start=SELECT_HEAD, end=H2_END_RE)
FIX_STEP_1_CLAUDE = Section(
    path=ORCHESTRATOR_CLAUDE, label="FIX step 1", start=FIX_STEP_1_HEAD, end=NUMBERED_ITEM_END_RE
)
FIX_STEP_1_KIRO = Section(path=ORCHESTRATOR_KIRO, label="FIX step 1", start=FIX_STEP_1_HEAD, end=NUMBERED_ITEM_END_RE)
QUEUE_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="QUEUE", start=QUEUE_HEAD, end=H2_END_RE)
QUEUE_KIRO = Section(path=ORCHESTRATOR_KIRO, label="QUEUE", start=QUEUE_HEAD, end=H2_END_RE)
RESOLVE_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="RESOLVE", start=RESOLVE_HEAD, end=H2_END_RE)
RESOLVE_KIRO = Section(path=ORCHESTRATOR_KIRO, label="RESOLVE", start=RESOLVE_HEAD, end=H2_END_RE)
# auto-work (both): non-negotiable 3, the claim on pick; exit 2, the escalation with its ambiguous-issue release.
CLAIM_ON_PICK_HEAD = "3. **CLAIM EVERY ISSUE THE MOMENT YOU PICK IT**"
ESCALATION_EXIT_HEAD = "2. **A single batched escalation**"
CLAIM_ON_PICK_CLAUDE = Section(
    path=AUTO_WORK_CLAUDE, label="non-negotiable 3", start=CLAIM_ON_PICK_HEAD, end=NUMBERED_ITEM_END_RE
)
CLAIM_ON_PICK_KIRO = Section(
    path=AUTO_WORK_KIRO, label="non-negotiable 3", start=CLAIM_ON_PICK_HEAD, end=NUMBERED_ITEM_END_RE
)
ESCALATION_EXIT_CLAUDE = Section(
    path=AUTO_WORK_CLAUDE, label="exit 2", start=ESCALATION_EXIT_HEAD, end=NUMBERED_ITEM_END_RE
)
ESCALATION_EXIT_KIRO = Section(
    path=AUTO_WORK_KIRO, label="exit 2", start=ESCALATION_EXIT_HEAD, end=NUMBERED_ITEM_END_RE
)
# The issue-tracking rule's Claiming bullet, its copy in the Kiro setup prompt's steering (the Metadata bullet), and
# that prompt's `auto-work.kiro.hook` prompt.
CLAIMING_RULE = Section(
    path=TRACKING_RULE, label="Claiming", start="- **Claiming (DETERMINISTIC, fail-closed):**", end=BULLET_END_RE
)
METADATA_SETUP_KIRO = Section(
    path=SETUP_KIRO,
    label="issue-tracking Metadata bullet",
    start="- **Metadata (set what the host supports):**",
    end=BULLET_END_RE,
)
AUTO_WORK_HOOK_SETUP_KIRO = Section(
    path=SETUP_KIRO,
    label="auto-work.kiro.hook prompt",
    start='- prompt: "Switch to the `issue-work-orchestrator` agent.',
    end=PARAGRAPH_END_RE,
)

# What AC-5.1's claims say the claim records beside the run id: the host id, the wrapper's `--host` default.
HOST_ID_STATEMENT = "records this machine's host name (the `--host` default)"

# Issue #187 (D8): the shared quoting text, the path each client installs it at, and the sites that cite it.
WRAPPER_TEXT = "clients/common/docs/wrapper-text.md"
WRAPPER_TEXT_CLAUDE = ".claude/docs/wrapper-text.md"
WRAPPER_TEXT_KIRO = ".kiro/docs/wrapper-text.md"
FRAMEWORK_UPDATE_CLAUDE = "clients/claude/commands/framework-update.md"
FRAMEWORK_UPDATE_KIRO = "clients/kiro/prompts/framework-update.md"
WHOLE_FILE = "whole file"
# What ends a fenced block: its closing fence.
FENCE_END_RE = re.compile(r"^[ \t]*```", re.MULTILINE)

WRAPPER_TEXT_FILE = Section(path=WRAPPER_TEXT, label=WHOLE_FILE)
# The setup prompts' install lists of the shared docs: Claude's Part 12.1 and the Kiro 8A.1 loop.
PART_12_1 = Section(path=SETUP_CLAUDE, label="Part 12.1", start="### Part 12.1 —", end=H3_END_RE)
INSTALL_8A_1 = Section(
    path=SETUP_KIRO, label="8A.1", start="### 8A.1 Create the agents directory and install the fleet", end=H3_END_RE
)
# The intake agent (both): F.2, the filing call.
F2_HEAD = "## Filing Step F.2: File the Issue"
F2_INTAKE_CLAUDE = Section(path=INTAKE_CLAUDE, label="F.2", start=F2_HEAD, end=H2_END_RE)
F2_INTAKE_KIRO = KiroAgentPromptSection(path=INTAKE_KIRO, label="F.2", start=F2_HEAD, end=H2_END_RE)
# The orchestrator (both): discipline B's Remote Sync block, whose step 3b e posts the note on a sibling conflict, and
# PR step 4, which opens the PR and writes the GitLab MR's description.
REMOTE_SYNC_HEAD = "Remote Sync(target ="
PR_STEP_4_HEAD = "4. **Open the PR**"
REMOTE_SYNC_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="Remote Sync", start=REMOTE_SYNC_HEAD, end=FENCE_END_RE)
REMOTE_SYNC_KIRO = Section(path=ORCHESTRATOR_KIRO, label="Remote Sync", start=REMOTE_SYNC_HEAD, end=FENCE_END_RE)
PR_STEP_4_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="PR step 4", start=PR_STEP_4_HEAD, end=NUMBERED_ITEM_END_RE)
PR_STEP_4_KIRO = Section(path=ORCHESTRATOR_KIRO, label="PR step 4", start=PR_STEP_4_HEAD, end=NUMBERED_ITEM_END_RE)
# work-issue: Step 6, whose Remote Sync bullet posts the same note.
WORK_ISSUE_STEP_6 = Section(path=WORK_ISSUE, label="Step 6", start="**Step 6:", end=STEP_END_RE)
# framework-update (both): Known limits, which stops an update PR already queued.
KNOWN_LIMITS_HEAD = "**Known limits.**"
KNOWN_LIMITS_CLAUDE = Section(
    path=FRAMEWORK_UPDATE_CLAUDE, label="Known limits", start=KNOWN_LIMITS_HEAD, end=STEP_END_RE
)
KNOWN_LIMITS_KIRO = Section(path=FRAMEWORK_UPDATE_KIRO, label="Known limits", start=KNOWN_LIMITS_HEAD, end=STEP_END_RE)

# What the shared quoting text states (D8 items 1 to 4): the file options, the phrase option, the tool that writes the
# file, single quotes for a pattern, and the shells, Windows PowerShell 5.1 and Git Bash's path rewrite among them.
PHRASE_FLAG = "--phrase"
WRAPPER_TEXT_PHRASES = (
    PHRASE_FLAG,
    "-file",
    "file-writing tool",
    "Git Bash",
    "PowerShell 5.1",
    "default terminal profile",
    "single quotes",
    r"\x2F",
)
# What each D8 site shows in place of an inline value.
PHRASE_SEARCH = "--phrase '<words>'"
FILING_CALL_GITHUB = "create-issue --title-file <path> --body-file <path>"
FILING_CALL_GITLAB = "issue create --title-file <path> --description-file <path>"
FILING_CALL_GLAB = 'glab issue create --title "<title>" --description-file <path>'
GITLAB_NOTE_FILE = "issue comment <iid> --body-file <path>"
DESCRIPTION_MEMBER_FILE = "--raw-field-file description=<path>"
TITLE_FILE = "--title-file <path>"
CHECKLIST_EDIT_FILE = "call plan#update-an-issue --path issue_iid=<iid> --raw-field-file description=<path>"
UPDATE_PR_DEQUEUE = "dequeue-pr <P> --reason-file <path>"
DEQUEUE_REASON_FILE = "dequeue-pr <n> --reason-file <path>"
# The file option beside each inline free-text option (requirements, Requirement 2), which the wrapper minimum sets
# name.
FILE_OPTIONS = (
    "--title-file",
    "--body-file",
    "--commit-message-file",
    "--tick-file",
    "--untick-file",
    "--name-file",
    "--description-file",
    "--reason-file",
    "--raw-field-file",
    "--field-file",
    "--query-file",
)

# Each wrong phrase, by the AC-1 site that carries it (the numbers are AC-1's items).
ABSENT_ROWS: tuple[tuple[Section, str], ...] = (
    # 1. No product wrapper has `remove-label` (it is `label-remove`). Since issue #101 the release verb Step 6 runs
    # takes `--run-id`, so Step 6 may name that option.
    (STEP_6_CLAUDE, "remove-label"),
    (STEP_6_CLAUDE, "removal guard"),
    (STEP_6_KIRO, "removal guard"),
    # 2. No wrapper has a variable verb.
    (RUNG_1_LADDER, "get-variable"),
    (RUNG_1_SETUP_KIRO, "get-variable"),
    # 3. `check-pr` is no wrapper verb; only the steward runs it.
    (STEWARD_DOCSTRING, "``check-pr``, through the git wrapper"),
    (README, "`status` / `check-pr`"),
    # 4. GitLab has no checklist verb; none is required of it or promised for it.
    (PART_5_3, "and the checklist toggle, which arrive"),
    (PART_5_3, "checklist toggle is required"),
    (PART_5_3, "on both hosts, because ticking"),
    (CHECK_10, "and the checklist toggle (mark one done)"),
    (NEW_SUBCOMMANDS, "checklist-toggle"),
    (PART_6_2, "and the checklist toggle, which arrive"),
    (PART_6_2, "and the checklist toggle are NOT optional"),
    (REPORT_8A, "and the checklist toggle, which"),
    (STEP_2_CLAUDE, "through the wrapper's checklist toggle"),
    (STEP_2_KIRO, "through the wrapper's checklist toggle"),
    (GITLAB_WRAPPER_FILE, "#15 builds them"),
    # 5. One rule for a missing listed verb: report it and stop.
    (SUBCOMMANDS_CLAUDE, "skip cleanly what it does not"),
    (SUBCOMMANDS_KIRO, "skip cleanly what it does not"),
    # 8. Deleting the head branch closes the GitLab MR.
    (WORK_ISSUE_STEP_8, "without its source"),
    (STEP_6_CLAUDE, "without its source"),
    (STEP_6_KIRO, "without its source"),
    # 9. The glob matches neither wrapper.
    (DISCOVERY_3_CLAUDE, "*issue*"),
    (DISCOVERY_3_KIRO, "*issue*"),
    # Issue #85, AC-7.1: `get-jobs` prints no `runner_name=` line; both Rung 0 copies quote the suffixes it prints.
    (RUNG_0_LADDER, "runner_name=… labels=… steps=N"),
    (RUNG_0_SETUP_KIRO, "runner_name=… labels=… steps=N"),
    # Issue #84, AC-7.1: a duplicate check searches with `issue search`, not a listing and a search of its own.
    (G4_INTAKE_CLAUDE, "`list-issues`, including a closed-state query"),
    (G4_INTAKE_KIRO, "`list-issues`, including a closed-state query"),
    (RUNG_2_SETUP_KIRO, "`list-issues`, including a closed-state query"),
    (RUNG_2_SETUP_KIRO, "plus a title/body search on the mechanism's terms"),
    (RUNG_2_LADDER, "`list-issues`, including a closed-state query"),
    (RUNG_2_LADDER, "plus a title/body search on the mechanism's terms"),
    # After the promotion: `git-push.md` picks the run by head SHA, not from a listing without SHAs.
    (STEP_F_GIT_PUSH, "list-runs --limit 5"),
    # ... and the product-management duplicate check searches rather than lists.
    (PM_DEDUPE_CLAUDE, "`list-issues` including a closed-state query"),
    (PM_DEDUPE_KIRO, "`list-issues` including a closed-state query"),
)

# Each verb or `call` record AC-1 names, by the site that must name it.
PRESENT_ROWS: tuple[tuple[Section, str], ...] = (
    # 1. Step 6 removes a claim with the release verb (issue #101, AC-5.2).
    (STEP_6_CLAUDE, "issue release"),
    # 2.
    (RUNG_1_LADDER, "call actions/get-repo-variable"),
    (RUNG_1_LADDER, "call verify#retrieve-a-single-variable"),
    (RUNG_1_SETUP_KIRO, "call actions/get-repo-variable"),
    (RUNG_1_SETUP_KIRO, "call verify#retrieve-a-single-variable"),
    # 3.
    (STEWARD_DOCSTRING, "merge_steward.py check-pr"),
    (README, "merge_steward.py check-pr"),
    # 4.
    (PART_5_3, "call plan#update-an-issue"),
    (PART_6_2, "call plan#update-an-issue"),
    (STEP_2_CLAUDE, "call plan#update-an-issue"),
    (STEP_2_KIRO, "call plan#update-an-issue"),
    # 5.
    (SUBCOMMANDS_CLAUDE, "issue create"),
    (SUBCOMMANDS_CLAUDE, "delete-branch"),
    (SUBCOMMANDS_CLAUDE, "mr create"),
    (SUBCOMMANDS_KIRO, "issue create"),
    (SUBCOMMANDS_KIRO, "delete-branch"),
    (SUBCOMMANDS_KIRO, "mr create"),
    # 6.
    (PR_CLAUDE, "mr create"),
    (PR_CLAUDE, "call ai-coding#update-a-merge-request"),
    (PR_KIRO, "mr create"),
    (PR_KIRO, "call ai-coding#update-a-merge-request"),
    (WORK_ISSUE_STEP_7, "mr create"),
    (WORK_ISSUE_STEP_7, "call ai-coding#update-a-merge-request"),
    # 7. Beside `create-issue`, `issue create`; beside `delete-remote-branch`, `delete-branch`.
    (FILING_MECHANICS, "issue create"),
    (FILING_RULE_SETUP_KIRO, "issue create"),
    (DELIVERY_SECTION_3, "delete-branch"),
    (WORK_ISSUE_STEP_8, "delete-branch"),
    (STEP_6_CLAUDE, "delete-branch"),
    (STEP_6_KIRO, "delete-branch"),
    (HAND_OFF_CLAUDE, "delete-branch"),
    (HAND_OFF_KIRO, "delete-branch"),
    (MERGE_CLEANUP_CLAUDE, "delete-branch"),
    (MERGE_CLEANUP_KIRO, "delete-branch"),
    # 8.
    (WORK_ISSUE_STEP_8, "closes the GitLab MR"),
    (STEP_6_CLAUDE, "closes the GitLab MR"),
    (STEP_6_KIRO, "closes the GitLab MR"),
    # 9.
    (DISCOVERY_3_CLAUDE, "scripts/github_wrapper.py"),
    (DISCOVERY_3_CLAUDE, "scripts/gitlab_wrapper.py"),
    (DISCOVERY_3_KIRO, "scripts/github_wrapper.py"),
    (DISCOVERY_3_KIRO, "scripts/gitlab_wrapper.py"),
    # 10.
    (PART_5_3, "call plan#list-all-issue-notes"),
    (PART_6_2, "call plan#list-all-issue-notes"),
    (STEP_2_CLAUDE, "call plan#list-all-issue-notes"),
    # Issue #85, AC-7.1: the run of a head SHA is `ci runs --sha`, a failing line is found with `ci grep`.
    (STEP_F_SETUP_KIRO, "ci runs --sha"),
    (STEP_F_SETUP_KIRO, "ci grep"),
    (PUSH_BULLET_SETUP_CLAUDE, "ci runs --sha"),
    (PUSH_BULLET_SETUP_CLAUDE, "ci grep"),
    (PR_CLAUDE, "ci runs --sha"),
    (PR_CLAUDE, "ci grep"),
    (PR_KIRO, "ci runs --sha"),
    (PR_KIRO, "ci grep"),
    (MERGE_CLEANUP_CLAUDE, "ci runs --sha"),
    (MERGE_CLEANUP_KIRO, "ci runs --sha"),
    (RUNG_0_SETUP_KIRO, "ci runs --sha"),
    (SUBCOMMANDS_CLAUDE, "ci runs"),
    (SUBCOMMANDS_CLAUDE, "ci grep"),
    (SUBCOMMANDS_KIRO, "ci runs"),
    (SUBCOMMANDS_KIRO, "ci grep"),
    # Issue #85, UB-6: each site that now names the verbs still reads the complete logs of every non-successful job
    # and enumerates every failure before any fix.
    (STEP_F_SETUP_KIRO, "logs of EVERY non-successful job"),
    (STEP_F_SETUP_KIRO, "before changing anything"),
    (PUSH_BULLET_SETUP_CLAUDE, "enumerate EVERY non-successful job"),
    (PUSH_BULLET_SETUP_CLAUDE, "BEFORE changing anything"),
    (PR_CLAUDE, "COMPLETE logs of EVERY non-successful job"),
    (PR_CLAUDE, "BEFORE changing anything"),
    (PR_KIRO, "COMPLETE logs of EVERY non-successful job"),
    (PR_KIRO, "BEFORE changing anything"),
    # ... and the search sits beside that read, never in place of it.
    (STEP_F_SETUP_KIRO, "Beside those complete logs"),
    (PUSH_BULLET_SETUP_CLAUDE, "the search never replaces the read"),
    (PR_CLAUDE, "beside that read, never instead of it"),
    (PR_KIRO, "beside that read, never instead of it"),
    # Issue #84, AC-7.1: each duplicate check names `issue search`, its one spelling on both hosts, over open AND
    # closed issues.
    (G4_INTAKE_CLAUDE, "issue search"),
    (G4_INTAKE_CLAUDE, "the same spelling on"),
    (G4_INTAKE_CLAUDE, "open AND closed"),
    (G4_INTAKE_KIRO, "issue search"),
    (G4_INTAKE_KIRO, "the same spelling on"),
    (G4_INTAKE_KIRO, "open AND closed"),
    (RUNG_2_SETUP_KIRO, "issue search"),
    (RUNG_2_SETUP_KIRO, "the same spelling on"),
    (RUNG_2_SETUP_KIRO, "open AND closed"),
    (RUNG_2_LADDER, "issue search"),
    (RUNG_2_LADDER, "the same spelling on"),
    (RUNG_2_LADDER, "open AND closed"),
    # Issue #84, AC-7.2: each host's list or entry names `issue search` beside that host's listing verb.
    (PART_5_3, "`list-issues`, `issue search`"),
    (PART_5_3, "`issue list/show/create/comment/close/reopen`, `issue search`"),
    (PART_6_2, "`list-issues`, `issue search`"),
    (PART_6_2, "`issue list`, `issue search`"),
    (SUBCOMMANDS_CLAUDE, "issue search (`issue search`)"),
    (SUBCOMMANDS_KIRO, "issue search / `issue search`"),
    # Issue #84, UB-4: each duplicate check keeps its open-match, closed-match and no-match branches.
    (G4_INTAKE_CLAUDE, "An open issue already covers it"),
    (G4_INTAKE_CLAUDE, "A recently closed issue covers it"),
    (G4_INTAKE_CLAUDE, "Nothing covers it"),
    (G4_INTAKE_KIRO, "An open issue already covers it"),
    (G4_INTAKE_KIRO, "A recently closed issue covers it"),
    (G4_INTAKE_KIRO, "Nothing covers it"),
    (RUNG_2_SETUP_KIRO, "closed-as-done"),
    (RUNG_2_SETUP_KIRO, "closed-as-rejected"),
    (RUNG_2_SETUP_KIRO, "If an open issue exists"),
    (RUNG_2_LADDER, "closed-as-done"),
    (RUNG_2_LADDER, "closed-as-rejected"),
    (RUNG_2_LADDER, "If an open issue exists"),
    # Issue #101, AC-5.1: the claim of work-issue and of the orchestrator's SELECT passes the run id and says the claim
    # records the host id.
    (WORK_ISSUE_STEP_2, "issue start <X> --run-id <run id>"),
    (WORK_ISSUE_STEP_2, "start-issue <X> --run-id <run id>"),
    (WORK_ISSUE_STEP_2, HOST_ID_STATEMENT),
    (SELECT_CLAUDE, "issue start <X> --run-id <run id>"),
    (SELECT_CLAUDE, "start-issue <X> --run-id <run id>"),
    (SELECT_CLAUDE, HOST_ID_STATEMENT),
    (SELECT_KIRO, "issue start <X> --run-id <run id>"),
    (SELECT_KIRO, "start-issue <X> --run-id <run id>"),
    (SELECT_KIRO, HOST_ID_STATEMENT),
    # Issue #101, AC-5.2: every other claim passes the same run id ...
    (CLAIM_ON_PICK_CLAUDE, "issue start <N> --run-id <run id>"),
    (CLAIM_ON_PICK_CLAUDE, "start-issue <N> --run-id <run id>"),
    (CLAIM_ON_PICK_KIRO, "issue start <N> --run-id <run id>"),
    (CLAIM_ON_PICK_KIRO, "start-issue <N> --run-id <run id>"),
    (CLAIMING_RULE, "issue start <iid> --run-id <run id>"),
    (CLAIMING_RULE, "start-issue <n> --run-id <run id>"),
    (METADATA_SETUP_KIRO, "issue start <iid> --run-id <run id>"),
    (AUTO_WORK_HOOK_SETUP_KIRO, "issue start <N> --run-id <run id>"),
    # ... and every re-claim ...
    (WORK_ISSUE_STEP_8, "start-issue <X> --run-id <run id>"),
    (QUEUE_CLAUDE, "start-issue <X> --run-id <run id>"),
    (QUEUE_CLAUDE, "issue start <X> --run-id <run id>"),
    (QUEUE_KIRO, "issue start <X> --run-id <run id>"),
    (QUEUE_KIRO, "start-issue <X> --run-id <run id>"),
    (STEP_2_CLAUDE, "start-issue <N> --run-id <run id>"),
    (STEP_2_CLAUDE, "issue start <iid> --run-id <run id>"),
    (STEP_2_KIRO, "issue start <iid> --run-id <run id>"),
    (STEP_2_KIRO, "start-issue <N> --run-id <run id>"),
    (DELIVERY_SECTION_3, "start-issue <issue> --run-id <run id>"),
    (DELIVERY_SECTION_3, "issue start <issue> --run-id <run id>"),
    # ... and each site that removes a claim, or closes a resolved issue, releases it with the release verb and the run
    # id.
    (WORK_ISSUE_ESCALATION, "issue release <X> --run-id <run id>"),
    (WORK_ISSUE_STEP_8, "issue release <X> --run-id <run id>"),
    (FIX_STEP_1_CLAUDE, "issue release <X> --run-id <run id>"),
    (FIX_STEP_1_KIRO, "issue release <X> --run-id <run id>"),
    (RESOLVE_CLAUDE, "issue release <X> --run-id <run id>"),
    (RESOLVE_KIRO, "issue release <X> --run-id <run id>"),
    (ESCALATION_EXIT_CLAUDE, "issue release <N> --run-id <run id>"),
    (ESCALATION_EXIT_KIRO, "issue release <N> --run-id <run id>"),
    (STEP_6_CLAUDE, "release-issue <N> --run-id <run id>"),
    (STEP_6_CLAUDE, "issue release <iid> --run-id <run id>"),
    (STEP_6_KIRO, "issue release <iid> --run-id <run id>"),
    (CLAIMING_RULE, "issue release <iid> --run-id <run id>"),
    (METADATA_SETUP_KIRO, "issue release <iid> --run-id <run id>"),
    # After the promotion: `git-push.md` Step F and the ladder's Rung 0 name `ci runs --sha`; Step F still reads the
    # complete logs of every non-successful job, and its `ci grep` sits beside that read.
    (STEP_F_GIT_PUSH, "ci runs --sha"),
    (STEP_F_GIT_PUSH, "ci grep"),
    (STEP_F_GIT_PUSH, "logs of EVERY non-successful job"),
    (STEP_F_GIT_PUSH, "before changing anything"),
    (STEP_F_GIT_PUSH, "the search never replaces the read"),
    (RUNG_0_LADDER, "ci runs --sha"),
    # ... and the product-management duplicate check names `issue search` over open AND closed issues, keeping its
    # open-match and regression branches.
    (PM_DEDUPE_CLAUDE, "issue search"),
    (PM_DEDUPE_CLAUDE, "the same spelling on"),
    (PM_DEDUPE_CLAUDE, "open AND closed"),
    (PM_DEDUPE_CLAUDE, "treat as class A"),
    (PM_DEDUPE_CLAUDE, "file as a regression"),
    (PM_DEDUPE_KIRO, "issue search"),
    (PM_DEDUPE_KIRO, "the same spelling on"),
    (PM_DEDUPE_KIRO, "open AND closed"),
    (PM_DEDUPE_KIRO, "treat the candidate as class A"),
    (PM_DEDUPE_KIRO, "file it as a regression"),
    # Issue #187, AC-5.1 and AC-1.5: the shared quoting text says how text holding quotes reaches a wrapper, how a
    # phrase is searched, how a pattern is quoted and which shell runs a command.
    *((WRAPPER_TEXT_FILE, phrase) for phrase in WRAPPER_TEXT_PHRASES),
    # Issue #187, AC-5.3: both setup prompts install it beside the other shared docs.
    (PART_12_1, "cp clients/common/docs/wrapper-text.md .claude/docs/"),
    (INSTALL_8A_1, "for d in review-contract delivery wrapper-text"),
    # Issue #187, AC-5.2 and AC-1.5: each D8 site shows the file option or `--phrase` and cites the shared text by its
    # installed path. Each duplicate check searches a phrase with `--phrase` ...
    (G4_INTAKE_CLAUDE, PHRASE_SEARCH),
    (G4_INTAKE_CLAUDE, WRAPPER_TEXT_CLAUDE),
    (G4_INTAKE_KIRO, PHRASE_SEARCH),
    (G4_INTAKE_KIRO, WRAPPER_TEXT_KIRO),
    (PM_DEDUPE_CLAUDE, PHRASE_SEARCH),
    (PM_DEDUPE_CLAUDE, WRAPPER_TEXT_CLAUDE),
    (PM_DEDUPE_KIRO, PHRASE_SEARCH),
    (PM_DEDUPE_KIRO, WRAPPER_TEXT_KIRO),
    (RUNG_2_LADDER, PHRASE_SEARCH),
    (RUNG_2_LADDER, WRAPPER_TEXT_CLAUDE),
    (RUNG_2_SETUP_KIRO, PHRASE_SEARCH),
    (RUNG_2_SETUP_KIRO, WRAPPER_TEXT_KIRO),
    # ... the filing call passes the title and the body as files ...
    (F2_INTAKE_CLAUDE, FILING_CALL_GITHUB),
    (F2_INTAKE_CLAUDE, FILING_CALL_GITLAB),
    (F2_INTAKE_CLAUDE, FILING_CALL_GLAB),
    (F2_INTAKE_CLAUDE, WRAPPER_TEXT_CLAUDE),
    (F2_INTAKE_KIRO, FILING_CALL_GITHUB),
    (F2_INTAKE_KIRO, FILING_CALL_GITLAB),
    (F2_INTAKE_KIRO, FILING_CALL_GLAB),
    (F2_INTAKE_KIRO, WRAPPER_TEXT_KIRO),
    # ... the GitLab note on a sibling conflict, the MR's title and its description go in files ...
    (REMOTE_SYNC_CLAUDE, GITLAB_NOTE_FILE),
    (REMOTE_SYNC_CLAUDE, WRAPPER_TEXT_CLAUDE),
    (REMOTE_SYNC_KIRO, GITLAB_NOTE_FILE),
    (REMOTE_SYNC_KIRO, WRAPPER_TEXT_KIRO),
    (PR_STEP_4_CLAUDE, DESCRIPTION_MEMBER_FILE),
    (PR_STEP_4_CLAUDE, WRAPPER_TEXT_CLAUDE),
    (PR_STEP_4_KIRO, DESCRIPTION_MEMBER_FILE),
    (PR_STEP_4_KIRO, TITLE_FILE),
    (PR_STEP_4_KIRO, WRAPPER_TEXT_KIRO),
    (SUBCOMMANDS_CLAUDE, WRAPPER_TEXT_CLAUDE),
    (SUBCOMMANDS_KIRO, WRAPPER_TEXT_KIRO),
    (WORK_ISSUE_STEP_6, GITLAB_NOTE_FILE),
    (WORK_ISSUE_STEP_6, WRAPPER_TEXT_CLAUDE),
    (WORK_ISSUE_STEP_7, DESCRIPTION_MEMBER_FILE),
    (WORK_ISSUE_STEP_7, WRAPPER_TEXT_CLAUDE),
    # ... the GitLab checklist edit writes the description from a file ...
    (STEP_2_CLAUDE, CHECKLIST_EDIT_FILE),
    (STEP_2_CLAUDE, WRAPPER_TEXT_CLAUDE),
    (STEP_2_KIRO, CHECKLIST_EDIT_FILE),
    (STEP_2_KIRO, WRAPPER_TEXT_KIRO),
    # ... a queued update PR is stopped with the reason in a file ...
    (KNOWN_LIMITS_CLAUDE, UPDATE_PR_DEQUEUE),
    (KNOWN_LIMITS_CLAUDE, WRAPPER_TEXT_CLAUDE),
    (KNOWN_LIMITS_KIRO, UPDATE_PR_DEQUEUE),
    (KNOWN_LIMITS_KIRO, WRAPPER_TEXT_KIRO),
    # ... and the setup prompts' wrapper minimum sets name every file option, `--phrase` and the steward's reason file.
    *((PART_5_3, option) for option in FILE_OPTIONS),
    (PART_5_3, PHRASE_FLAG),
    (PART_5_3, DEQUEUE_REASON_FILE),
    (PART_5_3, WRAPPER_TEXT_CLAUDE),
    *((PART_6_2, option) for option in FILE_OPTIONS),
    (PART_6_2, PHRASE_FLAG),
    (PART_6_2, DEQUEUE_REASON_FILE),
    (PART_6_2, WRAPPER_TEXT_KIRO),
)


def _row_ids(rows: tuple[tuple[Section, str], ...]) -> list[str]:
    return [f"{section.path} {section.label}: {phrase}" for section, phrase in rows]


@pytest.mark.parametrize(("section", "phrase"), ABSENT_ROWS, ids=_row_ids(rows=ABSENT_ROWS))
def test_a_site_names_no_missing_verb(section: Section, phrase: str) -> None:
    text = section.text()
    match = _phrase_re(phrase=phrase).search(text)
    context = "" if match is None else text[max(0, match.start() - CONTEXT_CHARS) : match.end() + CONTEXT_CHARS]
    assert match is None, f"{section.path} ({section.label}) still says {phrase!r}: ...{context}..."


@pytest.mark.parametrize(("section", "phrase"), PRESENT_ROWS, ids=_row_ids(rows=PRESENT_ROWS))
def test_a_site_names_the_forge_spelling(section: Section, phrase: str) -> None:
    found = _phrase_re(phrase=phrase).search(section.text())
    assert found is not None, f"{section.path} ({section.label}) does not name {phrase!r}"


# 9. Discovery Step 3 tries the origin host's wrapper before either CLI, and a CLI only where the project allows it.
DISCOVERY_3_SECTIONS = (DISCOVERY_3_CLAUDE, DISCOVERY_3_KIRO)
WRAPPER_PATHS = ("scripts/github_wrapper.py", "scripts/gitlab_wrapper.py")
GH_STEP = "`gh` CLI"
GLAB_STEP = "`glab` CLI"
CLI_STEPS = (GH_STEP, GLAB_STEP)
PROJECT_CONDITION = "only where the project"
SAME_CONDITION = "on the same condition"
# What makes each CLI step conditional: the `gh` step states the condition, the `glab` step states it or refers to it.
CLI_CONDITIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (GH_STEP, (PROJECT_CONDITION,)),
    (GLAB_STEP, (PROJECT_CONDITION, SAME_CONDITION)),
)

ORDER_ROWS: tuple[tuple[Section, str, str], ...] = tuple(
    (section, wrapper, step) for section in DISCOVERY_3_SECTIONS for wrapper in WRAPPER_PATHS for step in CLI_STEPS
)
CONDITION_ROWS: tuple[tuple[Section, str, tuple[str, ...]], ...] = tuple(
    (section, step, conditions) for section in DISCOVERY_3_SECTIONS for step, conditions in CLI_CONDITIONS
)


def _order_ids(rows: tuple[tuple[Section, str, str], ...]) -> list[str]:
    return [f"{section.path} {section.label}: {wrapper} before {step}" for section, wrapper, step in rows]


def _condition_ids(rows: tuple[tuple[Section, str, tuple[str, ...]], ...]) -> list[str]:
    return [f"{section.path} {section.label}: {step} {PROJECT_CONDITION} allows it" for section, step, _ in rows]


def _cli_step_position(section: Section, sub_steps: list[str], step: str) -> int:
    """The position among ``sub_steps`` of the one step that opens with ``step``."""
    step_re = _phrase_re(phrase=step)
    positions = [position for position, text in enumerate(sub_steps) if step_re.match(string=text)]
    assert len(positions) == 1, f"{section.path} ({section.label}): {len(positions)} numbered steps open with {step!r}"
    return positions[0]


@pytest.mark.parametrize(("section", "wrapper", "step"), ORDER_ROWS, ids=_order_ids(rows=ORDER_ROWS))
def test_the_housekeeping_agent_tries_the_wrapper_before_a_cli(section: Section, wrapper: str, step: str) -> None:
    sub_steps = section.sub_steps()
    wrapper_re = _phrase_re(phrase=wrapper)
    naming = [position for position, text in enumerate(sub_steps) if wrapper_re.search(string=text)]
    assert naming, f"{section.path} ({section.label}): no numbered step names {wrapper!r}"
    cli = _cli_step_position(section=section, sub_steps=sub_steps, step=step)
    assert naming[0] < cli, (
        f"{section.path} ({section.label}): the first step naming {wrapper!r} is step {naming[0] + 1}, "
        f"not before step {cli + 1}, the {step} step"
    )


@pytest.mark.parametrize(("section", "step", "conditions"), CONDITION_ROWS, ids=_condition_ids(rows=CONDITION_ROWS))
def test_the_housekeeping_agent_allows_a_cli_only_where_the_project_does(
    section: Section, step: str, conditions: tuple[str, ...]
) -> None:
    sub_steps = section.sub_steps()
    text = sub_steps[_cli_step_position(section=section, sub_steps=sub_steps, step=step)]
    stated = [condition for condition in conditions if _phrase_re(phrase=condition).search(string=text)]
    assert stated, f"{section.path} ({section.label}): the {step} step says none of {conditions!r}: {text}"


# Issue #101, AC-5.2: in the D10 files under `clients/`, each code span that runs a start verb, or a release verb other
# than the retire-by-host form, with an argument passes the run id.
D10_CLIENT_FILES = (
    WORK_ISSUE,
    ORCHESTRATOR_CLAUDE,
    ORCHESTRATOR_KIRO,
    AUTO_WORK_CLAUDE,
    AUTO_WORK_KIRO,
    CLOSE_SESSION_CLAUDE,
    CLOSE_SESSION_KIRO,
    DELIVERY_DOC,
    TRACKING_RULE,
)
# A fenced block holds no code span, and its backticks would pair with the spans around it, so it goes first.
FENCED_BLOCK_RE = re.compile(r"^[ \t]*```[^\n]*\n.*?^[ \t]*```[ \t]*$", re.MULTILINE | re.DOTALL)
# A code span (CommonMark): a run of backticks, text within one paragraph, then a run of the same length.
CODE_SPAN_RE = re.compile(r"(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)+?)(?<!`)\1(?!`)", re.DOTALL)
# A verb run with an argument: the verb as a whole token, a space, then something other than a space.
START_CALL_RE = re.compile(TOKEN_HEAD + r"(?:start-issue|issue start)" + TOKEN_TAIL + r" \S")
RELEASE_CALL_RE = re.compile(TOKEN_HEAD + r"(?:release-issue|issue release)" + TOKEN_TAIL + r" \S")
RUN_ID_OPTION = "--run-id"
CLAIM_HOST_OPTION = "--claim-host"


def _code_spans(text: str) -> list[str]:
    """Each code span of ``text`` outside its fenced blocks, whitespace folded."""
    unfenced = FENCED_BLOCK_RE.sub(repl="\n\n", string=text)
    return [_collapsed(text=match.group(2)).strip() for match in CODE_SPAN_RE.finditer(string=unfenced)]


def _runs_a_claim_verb(span: str) -> bool:
    """Whether ``span`` runs a start or a release verb with an argument."""
    return START_CALL_RE.search(string=span) is not None or RELEASE_CALL_RE.search(string=span) is not None


def _runs_without_the_run(span: str) -> bool:
    """Whether ``span`` runs a start verb, or a release verb without ``--claim-host``, and gives no ``--run-id``."""
    if _phrase_re(phrase=RUN_ID_OPTION).search(string=span) is not None:
        return False
    if START_CALL_RE.search(string=span) is not None:
        return True
    retires_by_host = _phrase_re(phrase=CLAIM_HOST_OPTION).search(string=span) is not None
    return RELEASE_CALL_RE.search(string=span) is not None and not retires_by_host


def test_every_start_and_release_in_a_work_text_names_the_run() -> None:
    calls = {
        path: [span for span in _code_spans(text=_read(path=ROOT / path)) if _runs_a_claim_verb(span=span)]
        for path in D10_CLIENT_FILES
    }
    unnamed = [
        f"{path}: `{span}`" for path, spans in calls.items() for span in spans if _runs_without_the_run(span=span)
    ]
    # Each of these files runs a claim, a re-claim or a release, so a file with none means the spans were misread.
    silent = [path for path, spans in calls.items() if not spans]
    assert not unnamed and not silent, (
        f"code spans that run a start or release verb without {RUN_ID_OPTION!r}: {unnamed}; "
        f"files where no code span runs a start or release verb with an argument: {silent}"
    )


# Issue #101, AC-5.2: where a resolved issue is closed, the release with the run id stands after the close, by position
# in the section's folded text (these sections have no numbered steps to order).
CLOSE_PHRASE = "via `update-issue`"
RELEASE_AFTER_CLOSE = "issue release <X> --run-id <run id>"
CLOSING_SECTIONS: tuple[Section, ...] = (WORK_ISSUE_STEP_8, RESOLVE_CLAUDE, RESOLVE_KIRO)


def _section_ids(sections: tuple[Section, ...]) -> list[str]:
    return [f"{section.path} {section.label}" for section in sections]


@pytest.mark.parametrize("section", CLOSING_SECTIONS, ids=_section_ids(sections=CLOSING_SECTIONS))
def test_a_resolved_issue_is_released_after_its_close(section: Section) -> None:
    text = section.text()
    close = _phrase_re(phrase=CLOSE_PHRASE).search(string=text)
    assert close is not None, f"{section.path} ({section.label}) does not close the issue {CLOSE_PHRASE!r}"
    releases = [match.start() for match in _phrase_re(phrase=RELEASE_AFTER_CLOSE).finditer(string=text)]
    assert any(position >= close.end() for position in releases), (
        f"{section.path} ({section.label}): {RELEASE_AFTER_CLOSE!r} at folded offsets {releases}, "
        f"none after the close {CLOSE_PHRASE!r} at {close.start()}"
    )


# Issue #187, AC-5.2: no file under `clients/`, and neither setup prompt, shows an inline body. A Kiro agent
# descriptor's instructions are its JSON `prompt`, read decoded, so an escaped `\"` in the file still counts as `"`.
CLIENTS_DIR = "clients"
KIRO_AGENTS_DIR = "clients/kiro/agents"
JSON_SUFFIX = ".json"
ANY_FILE_GLOB = "*"
INLINE_BODIES = ("-f description=", '--description "<body>"', "--body '<note>'")


def _client_text(path: Path) -> Section:
    """The whole text of one file under ``clients/``: a Kiro agent descriptor's ``prompt``, another file as written."""
    relative = path.relative_to(ROOT).as_posix()
    if path.parent == ROOT / KIRO_AGENTS_DIR and path.suffix == JSON_SUFFIX:
        return KiroAgentPromptSection(path=relative, label=FIELD_PROMPT)
    return Section(path=relative, label=WHOLE_FILE)


def _client_texts() -> list[Section]:
    """Every file under ``clients/`` as one whole-text section, then both setup prompts."""
    files = sorted(path for path in (ROOT / CLIENTS_DIR).rglob(pattern=ANY_FILE_GLOB) if path.is_file())
    setup_prompts = [Section(path=SETUP_CLAUDE, label=WHOLE_FILE), Section(path=SETUP_KIRO, label=WHOLE_FILE)]
    return [_client_text(path=path) for path in files] + setup_prompts


@pytest.mark.parametrize("phrase", INLINE_BODIES, ids=list(INLINE_BODIES))
def test_no_client_text_shows_an_inline_body(phrase: str) -> None:
    texts = _client_texts()
    # The scan reads the descriptors through their JSON, so a scan that found none has misread the tree.
    descriptors = [section.path for section in texts if isinstance(section, KiroAgentPromptSection)]
    assert descriptors, f"no Kiro agent descriptor ({JSON_SUFFIX}) under {KIRO_AGENTS_DIR}"
    phrase_re = _phrase_re(phrase=phrase)
    showing = []
    for section in texts:
        text = section.text()
        match = phrase_re.search(string=text)
        if match is not None:
            context = text[max(0, match.start() - CONTEXT_CHARS) : match.end() + CONTEXT_CHARS]
            showing.append(f"{section.path} ({section.label}): ...{context}...")
    assert not showing, f"AC-5.2: {len(showing)} texts show the inline body {phrase!r}:\n" + "\n".join(showing)
