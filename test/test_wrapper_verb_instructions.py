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
FILING_RULE = "clients/claude/rules/issue-filing-discipline.md"
DELIVERY_DOC = "clients/common/docs/delivery.md"
LADDER_DOC = "docs/ci-capacity-ladder.md"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
TEMPLATES_README = "templates/README.md"
MERGE_STEWARD = "src/payload/scripts/merge_steward.py"
GITLAB_WRAPPER = "src/payload/scripts/gitlab_wrapper.py"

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

# The intake agent (both): G.4, the duplicate and adjacency check, which ends at its paragraph's blank line.
G4_HEAD = "G.4 DUPLICATE AND ADJACENCY CHECK"
G4_INTAKE_CLAUDE = Section(path=INTAKE_CLAUDE, label="G.4", start=G4_HEAD, end=PARAGRAPH_END_RE)
G4_INTAKE_KIRO = KiroAgentPromptSection(path=INTAKE_KIRO, label="G.4", start=G4_HEAD, end=PARAGRAPH_END_RE)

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

# Each wrong phrase, by the AC-1 site that carries it (the numbers are AC-1's items).
ABSENT_ROWS: tuple[tuple[Section, str], ...] = (
    # 1. No product wrapper has `remove-label` (it is `label-remove`) or a `--run-id` option.
    (STEP_6_CLAUDE, "remove-label"),
    (STEP_6_CLAUDE, "--run-id"),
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
)

# Each verb or `call` record AC-1 names, by the site that must name it.
PRESENT_ROWS: tuple[tuple[Section, str], ...] = (
    # 1.
    (STEP_6_CLAUDE, "issue label-remove"),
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
