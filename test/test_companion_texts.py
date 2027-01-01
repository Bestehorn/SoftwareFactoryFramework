"""The texts of the companion repository: setup's Rule 9 and the bound branches of the spec steps (issue #174).

The oracles of design D9 and D10, a parametrized test taking one row per section or sentence, a row's id being
``<path> <label>``; every Rule, Part 11 and report section is of ``prompts/setup-claude.txt``:

- ``test_rule_9_follows_rule_8`` (AC-1.1, UB-5): the line that ends Rule 8's section is the heading ``### Rule 9: The
  companion repository``.
- ``test_rule_9_is_the_no_commit_mode_only`` (AC-1.1): the first sentence after Rule 9's heading names the
  ``no-commit mode``.
- ``test_rule_9_asks_where_the_work_products_live`` (AC-1.1): Rule 9 holds exactly one question block, a fenced block
  whose first line asks a question; it is at most five lines, and its option lines are exactly ``a new companion
  (Recommended)``, ``an existing companion`` then ``this clone only``, the recommended option first.
- ``test_a_rule_9_sentence_states_its_obligation`` (AC-1.1): for each row, one sentence of Rule 9 holds every phrase
  of it: with no forge Rule 9 asks nothing and the install stays at stage 1; a creation answer whose ``private`` is
  not ``true`` or whose ``visibility`` is not ``private`` stops Rule 9; an existing companion is bound only when the
  target's forge holds it and reports it private; one on another host, or not private, is not bound and the report
  says so; after any other exit of the bind, ``companion show`` exiting 10 leaves stage 1 and exiting 0 runs the bind
  once more.
- ``test_rule_9_names_the_companion_steps`` (AC-1.1, AC-2.2): Rule 9 names the default checkout, the clone of an
  existing companion, "held by the companion", the two creation records with their privacy fields, the organisation
  creation, the two read records with their ``--path`` options, the credentials deny rule and ``permissions.deny``,
  the bind, ``permissions.additionalDirectories`` and the rewrite of the root instructions.
- ``test_the_rule_9_steps_come_in_their_order`` (AC-1.1): the ``git clone`` of an existing companion before the bind;
  the credentials deny rule and ``permissions.deny`` before the bind, ``permissions.additionalDirectories`` after it.
- ``test_rule_9_holds_the_companion_paragraph`` (AC-2.2): one fenced block of Rule 9, folded, is design D9's
  paragraph (``COMPANION_PARAGRAPH``), the one the root instructions are recomposed with.
- ``test_part_11_item_17_checks_the_companion`` (AC-1.1): the one item ``17.`` of Part 11's Verification checklist
  names ``companion show`` printing the checkout, the checkout's empty ``git status --porcelain``, its ``HEAD`` at
  ``refs/remotes/origin/<branch>`` unless the bind exited 3, ``permissions.additionalDirectories``, the credentials
  deny rule and item 16.
- ``test_the_situation_names_the_companion`` (AC-1.1): the ``## Situation`` of Part 11's report template has one
  ``- Companion:`` line naming ``<checkout>``, ``created``, ``bound`` and ``none``.
- ``test_rule_8_keeps_its_text`` (UB-5): Rule 8's folded section, the whole section with whitespace folded and
  backticks kept, is ``RULE_8_TEXT``, the text of this change's base; Rules 6 and 7 are pinned by
  ``test/test_install_mode_texts.py``. Issue #172's design C6 ends Rule 8's list of missing capabilities at the update
  of this install (#183) and adds the disclosure paragraph and question after it (#172 AC-6.6, AC-6.7); issue #191's
  design C7 adds the team question's paragraph and its block after the disclosure question's block (#191 AC-6.2,
  AC-6.3); and ``RULE_8_TEXT`` holds that text.
- ``test_a_spec_step_takes_the_bound_branch`` (AC-2.2, AC-3.2, UB-2): each passage design D9's table names holds the
  phrases of its bound branch, each phrase looked for in its passage only: ``work-issue.md`` from ``**Step 3:`` to
  ``**Step 4:``, from ``**Step 5:`` to ``**Step 6:`` and from ``**Step 6:`` to ``**Step 7:``; the orchestrator's
  ``## PREPARE``, its FIX from ``SPEC PUSH at spec approval`` to ``1. **Synthesize the prompt.**`` and its
  ``## DOCUMENT``; the conductor's ``# Conventions``; the auto-work ``- Commit the reviewed spec artifacts`` bullet.
  Today's text, the branch taken on exit 10, is pinned by ``test/test_remote_sync_texts.py``.

Issue #186 adds one test, from design C7 and the AC-6.1 row of its § Correctness Properties:

- ``test_the_companion_issue_closes_at_the_end_state`` (AC-6.1, provisional while Q001 is unanswered): at each of four
  places, one sentence of the place's Companion bound text holds C7's sentence, ``END_STATE_CLOSE_SENTENCE`` (the one
  constant that holds it) with the site's issue letter, ``X`` at ``work-issue.md`` and ``N`` elsewhere, as a whole
  clause: at the start of the sentence or after a punctuation mark, and followed by nothing but punctuation, so a
  negation or a qualifier of it does not pass. The places: the work-issue block from ``**No-commit install**`` inside
  the text from ``**Step 0:`` up to ``**Step 1:``; the orchestrator section from ``# The no-commit install`` inside the
  text from ``# Discovery`` up to ``# The Outer Loop``; continue-work's definition of done, the paragraph of
  ``**Then continue the recorded phase to a terminal state.**``; the Step 7 bullet of the close-session block from
  ``**In a no-commit install**`` inside the text from "Scope" up to ``**Step 1``, to the next bold lead, the bullet
  ending at the next bullet at the line start. A place's Companion bound text (``_companion_bound_texts``) is each
  sentence or bullet of its prose that opens with the lead ``Companion bound``, bold or not, its capital ``C`` telling
  it from the ``no companion bound`` of the unbound sentences: from the lead to the end of its sentence or, where the
  lead opens a bullet, to the end of that bullet, its sub-bullets included. A lead the sentence does not open with
  leads nothing, and a sentence of a Companion bound text never spans two paragraphs or two bullets of any depth.

A section is found by its heading or opening words: each cut runs from its start, which occurs exactly once in the
text cut so far, to the first match of its end after it, else to the end of that text, and a section with nothing
after its start fails. A cut of the setup prompt skips an end inside a fenced block that opens after its start (Rule
9's paragraph holds a ``## `` heading, the report template its own headings), as ``test/test_install_mode_texts.py``
cuts; a cut of an agent text takes every end, as ``test/test_remote_sync_texts.py`` cuts. The texts are read and cut
inside the test bodies, so every row is collected whatever the texts say, and a missing section fails an assertion
that names its start. Every phrase is matched on the section's plain text: whitespace runs, line breaks included,
folded to one space, backticks dropped, the ``**`` of bold and the ``'`` of a quoted name kept, case ignored. A phrase
that starts or ends with a word character matches only as a whole token. Where phrases must be stated together, one
sentence holds them all; a sentence never spans two paragraphs or two top-level bullets, and fenced blocks and table
lines are not prose.

Run: ``python scripts/run_tests.py test/test_companion_texts.py``.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The files whose texts are checked.
SETUP_CLAUDE = "prompts/setup-claude.txt"
WORK_ISSUE = "clients/claude/commands/work-issue.md"
ORCHESTRATOR = "clients/claude/agents/issue-work-orchestrator.md"
SPEC_CONDUCTOR = "clients/claude/agents/spec-conductor.md"
AUTO_WORK = "clients/claude/commands/auto-work.md"
CONTINUE_WORK = "clients/claude/commands/continue-work.md"
CLOSE_SESSION = "clients/claude/commands/close-session.md"

# The criteria, as the failure messages name them.
AC_1_1 = "AC-1.1"
AC_2_2 = "AC-2.2"
AC_3_2 = "AC-3.2"
AC_6_1 = "AC-6.1"
UB_2 = "UB-2"
UB_5 = "UB-5"

# The headings and opening words each section starts at.
RULE_8 = "### Rule 8:"
RULE_9 = "### Rule 9:"
RULE_9_HEADING = "### Rule 9: The companion repository"
PART_11 = "## PART 11 "
VERIFICATION_CHECKLIST = "### Verification checklist"
REPORT = "### Report"
SITUATION = "## Situation"
STEP_3 = "**Step 3:"
STEP_5 = "**Step 5:"
STEP_6 = "**Step 6:"
PREPARE_HEADING = "## PREPARE"
FIX_HEADING = "## FIX (embedded spec/TDD core"
FIX_SPEC_PUSH = "SPEC PUSH at spec approval"
DOCUMENT_HEADING = "## DOCUMENT"
CONVENTIONS_HEADING = "# Conventions"
RESEARCH_HEADING = "# Research, and the spec process"
SPEC_BULLET = "- Commit the reviewed spec artifacts"
# The places of the AC-6.1 sentence (design C7), each lead at a line start where the same words stand inside the text.
STEP_0 = "**Step 0:"
NO_COMMIT_BLOCK_LEAD = "\n**No-commit install**"
DISCOVERY_HEADING = "\n# Discovery"
NO_COMMIT_HEADING = "\n# The no-commit install"
DEFINITION_OF_DONE = "**Then continue the recorded phase to a terminal state.**"
SCOPE_PARAGRAPH = "**Scope: THIS session only.**"
CLOSE_SESSION_LEAD = "\n**In a no-commit install**"
STEP_7_BULLET = "- Step 7"

# What ends a section: the next part of the same or a higher level, the next step, bullet or numbered item named.
SUBSECTION_END_RE = re.compile(pattern=r"^(?:#{1,3} |---[ \t]*$)", flags=re.MULTILINE)
H1_END_RE = re.compile(pattern=r"^# ", flags=re.MULTILINE)
H1_TO_H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H1_TO_H3_END_RE = re.compile(pattern=r"^#{1,3} ", flags=re.MULTILINE)
H2_END_RE = re.compile(pattern=r"^## ", flags=re.MULTILINE)
BULLET_END_RE = re.compile(pattern=r"^[ \t]*- ", flags=re.MULTILINE)
STEP_4_END_RE = re.compile(pattern=r"^\*\*Step 4:", flags=re.MULTILINE)
STEP_6_END_RE = re.compile(pattern=r"^\*\*Step 6:", flags=re.MULTILINE)
STEP_7_END_RE = re.compile(pattern=r"^\*\*Step 7:", flags=re.MULTILINE)
SYNTHESIZE_END_RE = re.compile(pattern=r"^1\. \*\*Synthesize the prompt\.\*\*", flags=re.MULTILINE)
STEP_1_END_RE = re.compile(pattern=r"^\*\*Step 1:", flags=re.MULTILINE)
OUTER_LOOP_END_RE = re.compile(pattern=r"^# The Outer Loop", flags=re.MULTILINE)
CLOSE_SESSION_STEP_1_END_RE = re.compile(pattern=r"^\*\*Step 1 ", flags=re.MULTILINE)
BOLD_LEAD_END_RE = re.compile(pattern=r"^\*\*", flags=re.MULTILINE)
# A bullet at the line start, so the close-session block's Step 7 bullet keeps its sub-bullets.
TOP_BULLET_END_RE = re.compile(pattern=r"^- ", flags=re.MULTILINE)
PARAGRAPH_END_RE = re.compile(pattern=r"\n[ \t]*\n")
# A Verification checklist item opens with its number at the start of a line (`5.`, `5a.`, `11b.`).
CHECKLIST_ITEM_RE = re.compile(pattern=r"^\d+[a-z]?\. ", flags=re.MULTILINE)
ITEM_17_RE = re.compile(pattern=r"^17\. ", flags=re.MULTILINE)
ITEM_17 = "17."

# Fenced blocks, tables and the question block.
FENCE_LINE_RE = re.compile(pattern=r"^[ \t]*```[^\n]*$", flags=re.MULTILINE)
FENCED_BLOCK_RE = re.compile(
    pattern=r"^[ \t]*```[^\n]*\n(?P<body>.*?)^[ \t]*```[ \t]*$", flags=re.MULTILINE | re.DOTALL
)
FENCED_BODY = "body"
TABLE_MARK = "|"
OPTION_MARK = "- "
OPTION_LABEL_END = ":"
QUESTION_MARK = "?"
# `continuous-work.md`: a question is five lines at most.
MAX_QUESTION_LINES = 5

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
SENTENCE_END_RE = re.compile(pattern=r"(?<=[.!?])\s+")
BLOCK_BOUNDARY_RE = re.compile(pattern=r"\n[ \t]*\n|\n(?=- )")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
CODE_MARK = "`"
LINE_FEED = "\n"
PARAGRAPH_BREAK = "\n\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
BLANK = " "
TEXT_ENCODING = "utf-8"
# difflib's tag for a run of sentences both sides share, and what stands for a side that holds no sentence there.
EQUAL_OPCODE = "equal"
NO_SENTENCE = "(none)"

# How a Companion bound text is cut (design C7): its lead, bold or not, its two words across any whitespace run, the
# capital C telling it from the "no companion bound" of an unbound sentence; the bullet marker a lead may open; a
# paragraph or a bullet of any depth, which a sentence there never spans; a later line no deeper than the marker
# (`depth` its columns), which ends the bullet; and the marks that end the sentence before a lead that opens one.
COMPANION_BOUND_LEAD = "Companion bound"
COMPANION_BOUND_LEAD_RE = re.compile(
    pattern=TOKEN_HEAD
    + r"(?:\*\*)?"
    + r"\s+".join(re.escape(pattern=word) for word in COMPANION_BOUND_LEAD.split(sep=BLANK))
    + TOKEN_TAIL
)
INDENT = "indent"
BULLET_MARKER_RE = re.compile(pattern=r"(?P<indent>[ \t]*)- ")
BULLET_OR_PARAGRAPH_RE = re.compile(pattern=r"\n[ \t]*\n|\n(?=[ \t]*- )")
OUTDENT_PATTERN = r"^[ \t]{{0,{depth}}}\S"
SENTENCE_ENDS = (".", "!", "?")
# A whole clause of a plain sentence: at its start or after a punctuation mark and a space, and followed by nothing
# but punctuation to the sentence's end.
CLAUSE_HEAD = r"(?:^|[^\w\s] )"
CLAUSE_TAIL = r"[^\w\s]*$"

# AC-1.1: Rule 9's scope, question and sentences (D10).
NO_COMMIT_MODE = "no-commit mode"
OPTION_LABELS = ("a new companion (Recommended)", "an existing companion", "this clone only")
COMPANION_SHOW = "companion show"
STAGE_1 = "stage 1"
NO_FORGE_SENTENCE = ("no forge", "asks nothing", STAGE_1)
NOT_PRIVATE_STOP_SENTENCE = ("private is not true", "visibility is not private", "stops Rule 9")
BOUND_ONLY_SENTENCE = ("existing companion", "is bound only when", "forge holds it", "reports it private")
NOT_BOUND_SENTENCE = ("another host", "visibility is not private", "is not bound", "the report says so")
BIND_RERUN_SENTENCE = ("any other exit", COMPANION_SHOW, "exits 10", STAGE_1, "exits 0", "run once more")

# AC-1.1, AC-2.2: the checkout, the forge records, the local settings and the bind (D10).
DEFAULT_CHECKOUT = "<parent of the target root>/<target root's name>-companion"
CLONE_EXISTING = "git clone <URL> <checkout>"
HELD_BY_THE_COMPANION = "held by the companion"
GITHUB_CREATION = "github_wrapper.py call repos/create-for-authenticated-user -f name=<name> -F private=true"
GITHUB_ORG_CREATION = "repos/create-in-org --path org=<owner>"
GITLAB_CREATION = (
    "gitlab_wrapper.py call tenant-scale#create-a-project -f name=<name> -f path=<name> -f visibility=private"
)
GITHUB_READ = "github_wrapper.py call repos/get --path owner=<owner> --path repo=<name>"
GITLAB_READ = "gitlab_wrapper.py call tenant-scale#retrieve-a-project --path id=<project path>"
CREDENTIALS_DENY_RULE = "Read(//<checkout>/credentials/**)"
PERMISSIONS_DENY = "permissions.deny"
COMPANION_BIND = "install_mode.py companion bind --path <checkout>"
ADDITIONAL_DIRECTORIES = "permissions.additionalDirectories"
INSTRUCTIONS_COMMAND = "install_mode.py instructions --from"
RULE_9_PHRASES = (
    DEFAULT_CHECKOUT,
    CLONE_EXISTING,
    HELD_BY_THE_COMPANION,
    GITHUB_CREATION,
    GITHUB_ORG_CREATION,
    GITLAB_CREATION,
    GITHUB_READ,
    GITLAB_READ,
    CREDENTIALS_DENY_RULE,
    PERMISSIONS_DENY,
    COMPANION_BIND,
    ADDITIONAL_DIRECTORIES,
    INSTRUCTIONS_COMMAND,
)
CLONE_ORDER = (CLONE_EXISTING, COMPANION_BIND)
SETTINGS_ORDER = (CREDENTIALS_DENY_RULE, PERMISSIONS_DENY, COMPANION_BIND, ADDITIONAL_DIRECTORIES)

# AC-2.2: the root-instructions paragraph of design D9, folded, its two dashes the em dash D9 writes.
COMPANION_PARAGRAPH = (
    "## Companion This clone is bound to the companion checkout `<companion>`. Every work product an instruction "
    "names \N{EM DASH} `.claude/specs/<feature>/` (every `<feature>` but `_workflow`, whose phase fragments stay in "
    "this clone), `docs/forLLMConsumption.md`, `docs/lessons-learned.md`, `docs/findings-ledger.md`, `docs/archive/`, "
    "`config/framework.json`, `.claude/FRAMEWORK_COMMIT` \N{EM DASH} is that path under `<companion>`: read and write "
    "it there, never in this clone. Commit and push work products only with `python scripts/install_mode.py companion "
    "commit`, run from this clone; never `git add` one here."
)

# AC-1.1: Part 11's checklist item 17 and the report's Situation line (D10).
ITEM_17_PHRASES = (
    COMPANION_SHOW,
    "prints the checkout",
    "git -C <checkout> status --porcelain",
    "prints nothing",
    "refs/remotes/origin/<branch>",
    "exited 3",
    ADDITIONAL_DIRECTORIES,
    "credentials deny rule",
    "item 16",
)
COMPANION_LINE = "- Companion:"
COMPANION_LINE_PHRASES = ("<checkout>", "created", "bound", "none")

# AC-2.2, AC-3.2, UB-2: the bound branches of the spec steps (D9).
COMPANION_SPEC_DIRECTORY = "<companion>/.claude/specs/<slug>"
COMPANION_COMMIT_SPEC = "companion commit --spec"
NOTHING_IN_THE_WORKTREE = "nothing is added or committed in the worktree"
CODE_MERGE_REVIEWER = "code-merge-reviewer"
IN_THE_COMPANION = "in the companion"
WORK_ISSUE_STEP_5_NAME = "`work-issue.md` Step 5"
SPEC_DIRECTORY_PHRASES = (COMPANION_SHOW, COMPANION_SPEC_DIRECTORY)
SPEC_COMMIT_PHRASES = (COMPANION_COMMIT_SPEC, NOTHING_IN_THE_WORKTREE, CODE_MERGE_REVIEWER)
LATER_COMMIT_PHRASES = (COMPANION_COMMIT_SPEC,)
CONDUCTOR_PHRASES = (COMPANION_SHOW, COMPANION_COMMIT_SPEC)
AUTO_WORK_PHRASES = (IN_THE_COMPANION, WORK_ISSUE_STEP_5_NAME)

# AC-6.1 (provisional: Q001 is unanswered): design C7's sentence, the same words at every site that carries it, with
# the site's issue letter. This constant is the one place the sentence is held: Q001's other answer rewrites it, and
# the rewritten sentence keeps the words `companion issue` (tasks.md § Every wave).
END_STATE_CLOSE_SENTENCE = (
    "at the end-state row the session comments on companion issue {letter} with the pull request's URL, then closes "
    "{letter}"
)
WORK_ISSUE_LETTER = "X"
SITE_LETTER = "N"

# UB-5: the folded form of Rule 8 as this change's base writes it, the whole section with its backticks. The base holds
# issue #209's hook files row since the merge of its trunk: Part 2.2 items 1, 2, 4, the bash setup script deleted. It
# holds issue #179's rows (its design C7) since #179 was rebased onto this change: Part 2.2 items 1, 2, 4, Part 2.3 and
# Part 11 items 3 and 5a take a shipped command, and items 5b, 14 keep their own row. It holds issue #176's guard: the
# Part 2.3 row sets `push.default` and names the guard, the item 3 row checks both, and what the guard does not cover
# follows the table in place of the leak guard among the missing capabilities. It holds issue #172's disclosure question
# (its design C6): the list of missing capabilities ends at the update of this install (#183), and the paragraph of the
# disclosure question and its fenced block follow it. Issue #178's design D8 drops the per-issue worktree's install
# from that list. It holds issue #191's team question (its design C7): after the disclosure question's block, the
# paragraph of the team question, the roles and the token a team answer needs, and its fenced block, `alone` the
# recommended option. Each cited page is split across two literals only to keep 120 columns.
RULE_8_TEXT = (
    "### Rule 8: The no-commit mode In the no-commit mode only, this rule governs every Part the way Rule 1 does; no "
    "Part's own text changes for it. Every `install_mode.py` command below and in Part 11 runs as `python "
    "<staging>/src/payload/scripts/install_mode.py <command>` from the target root, as in Rule 6. Each diverging step "
    "in the table takes exactly one of three branches: - **untracked only**: the file is written only where the target "
    "does not track its path, its entry written with `install_mode.py exclude` before the file. - **shipped command**: "
    "a command the framework ships performs the step without a commit. - **skipped: #N**: the step does not run, and "
    "the report names it with the issue that will provide it. Every path is excluded before the Part that creates it "
    "writes it, by `install_mode.py exclude` with entries anchored by a leading `/`: - a directory setup creates "
    "whole, where it is `.claude/` or a directory below it, `venv/`, `tmp/` or `credentials/`, takes one entry "
    "(`/.claude`, `/.claude/hooks`, `/venv`); - every other file setup creates takes its own entry "
    "(`/scripts/run_tests.py`, `/config/framework.json`, `/.mcp.json`), so a directory the target may use itself "
    "(`scripts/`, `test/`, `docs/`, `config/`, `src/`) is never hidden whole; - Part 1 creates no empty directory: a "
    "directory appears when a later Part writes a file into it; - of Part 3's entries and the Kiro standard's it adds "
    "to, only the lines that match what setup or a tool it installs writes go to the exclude file as written (such as "
    "`__pycache__/`, `*.py[cod]`, `venv/`, the tool caches, `/reports/`, the `.claude/` lines, `credentials/*`), with "
    "Part 13.1's `.claude/worktrees/`; the `!` lines and the build-output and root-directory lines (`build/`, `dist/`, "
    "`/lib/`, `/var/`, the `cdk/` lines and their kind) are left out. The kept lines also cover what the tools "
    "generate, such as the `scripts/__pycache__/` the script's own import writes. Part 11 item 16 catches a path setup "
    "created without an entry. | Diverging step | No-commit branch | |---|---| | Rule 1: a merge into a file the "
    "target tracks | untracked only: a tracked path is not written, and a file the target's `.gitignore` re-includes "
    'is deleted at Part 11 item 16; "Files preserved / merged" lists both | | Part 0.1: `.mcp.json` | untracked only '
    "| | Parts 0.2, 5.1: permissions in `.claude/settings.json` | untracked only: merged into "
    "`.claude/settings.local.json` | | Part 2.2 items 1, 2, 4: `.pre-commit-config.yaml`, `.githooks/` with its "
    "index mode, line-ending rule and commit, `.secrets.baseline` | shipped command: Part 2.3's `python "
    "scripts/setup_hooks.py --hook-source <staging>/templates/githooks` places the hooks in `<git common "
    "dir>/framework-hooks/`; no `.pre-commit-config.yaml`, `.githooks/` or `.secrets.baseline` is written, and the "
    "secret scan of the checked-out tracked files runs at the push, in `scripts/run_checks.py`, where the target has a "
    "`.secrets.baseline` | | Part 2.2 item 3: the check scripts | untracked only | | Part 2.3: `core.hooksPath` | "
    "shipped command: `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks`, run from the target "
    "root, sets the local `core.hooksPath` to the absolute `<git common dir>/framework-hooks` and records the value it "
    "replaced, and sets the local `push.default` to `nothing`, so a push has to name its refspec; the framework "
    "hooks run that value's hooks (else `.git/hooks`) first, under each name it holds, and before that the pre-push "
    "hook refuses a push whose new commits add or change a path that an anchored entry of the exclude file hides, "
    "unless the upstream already holds it (#176). With "
    'the value set, `pre-commit install` refuses ("Cowardly refusing to install hooks with `core.hooksPath` set."), '
    "and a value that husky's `prepare` rewrites is replaced and chained at the next session start | | Parts 3, 12.4, "
    "13.1: `.gitignore` lines | untracked only: the lines the entry rule above keeps, written to the exclude file with "
    "`install_mode.py exclude` | | Part 4: `pyproject.toml` | untracked only: `pyproject.toml` is not written; the "
    'check tools go into `venv/` by name, `python -m pip install ruff mypy "bandit[toml]" detect-secrets pytest '
    "pytest-xdist`, with `pytest-cov` where the target's pytest `addopts` carries `--cov`, and `scripts/run_checks.py` "
    "and `scripts/run_tests.py` take the target's own configuration (#180) | | Part 5.3: the copies "
    "(`scripts/install_mode.py` and `scripts/framework_settings.py` among them), the credential stubs, `set "
    "update.mode`, `record-source` into `config/framework.json` | untracked only | | Part 5.3: "
    "`framework_update_issue.py labels` | skipped: #183 | | Part 5.4: the reaper and its test | untracked only | | "
    "Parts 6.2, 12.2: the `hooks` block of `.claude/settings.json` | shipped command: `python .claude/hooks/hooks.py "
    "registration --local --no-commit` (#181), then `selftest` | | Part 7: the CI jobs | skipped: #172 | | Part 7.1: "
    "the steward, its workflows, the labels, the bootstrap pull requests | skipped: #172 | | Part 8.1: `CLAUDE.md` | "
    "untracked only: the root instructions composed into a file under `<staging>` (Rule 1 merging an existing "
    "`CLAUDE.local.md`), written with `install_mode.py instructions --from <file>` | | Parts 8.2, 8.3, 12.1, 13.1: the "
    "`.claude/` files and the `.gitattributes` line | untracked only | | Part 9: the docs, the `.gitattributes` union "
    "lines, the compile's `--apply` steps | untracked only | | Part 10: `.vscode/settings.json` | untracked only | | "
    'Part 11: the marker | untracked only: `install_mode.py marker --line "<pinned framework sha> <YYYY-MM-DD> '
    '<release tag>"` | | Part 11 checklist items 6, 7 | untracked only: `CLAUDE.local.md` and '
    "`.claude/settings.local.json` are checked in place of `CLAUDE.md` and `.claude/settings.json` | | Part 11 "
    "checklist items 4, 5 | untracked only: run as written on the target's own configuration (#180); item 4 seeds its "
    "two failures in two framework files under `scripts/`, a lint error and a bandit finding, and reverts both; item "
    "5's `addopts` bullet is left out | | Part 11 checklist items 3 and 5a's pre-push sentence | shipped command: item "
    "3 checks that `git config --get core.hooksPath` prints the absolute `<git common dir>/framework-hooks` and `git "
    "config --get push.default` prints `nothing`, that a commit runs the target's own pre-commit hook and no "
    "framework check, that a push of a force-added excluded file is refused, and that a push without one runs "
    "`scripts/run_checks.py` and `scripts/run_tests.py` locally and says the verdict is a local run; item 5a's "
    "pre-push sentence is left out, because the push reads no marker | | Part 11 checklist items 5b, 14 | skipped: "
    "#172 | The pre-push hook's guard does not cover a person's `git push --no-verify`, a push from another clone, a "
    "`core.hooksPath` that no longer names the framework hook directory, or a file hidden only by an unanchored or "
    "glob line, such as `scripts/__pycache__/`. The no-commit mode also lacks capabilities that are no step of this "
    "prompt, and the report names each as not yet available: the update of this install (#183). **The disclosure "
    "question**, in the five-line shape of `continuous-work.md`, goes in the "
    "one message of Rule 6 when Rule 6 asks the install-mode question, and applies only to a `no-commit` answer. "
    "Where Rule 6's `install_mode.py get` prints `no-commit` and `install_mode.py get --disclosure`, run the same "
    "way, prints `unasked`, it is asked without Rule 6's question, in one message with Rule 9's question where "
    "that is asked too. The answer is recorded with `install_mode.py set --mode no-commit --disclosure <answer>` "
    "right after Rule 6's `set`, and "
    '"Situation" names it. A work session on a target that requires a disclosure stops before its branch push and '
    "tells the operator; the framework writes no disclosure. ``` Does this repository require contributors to "
    "disclose AI-assisted work in their pull requests? - required (Recommended): each work session stops before its "
    "push; you disclose and open the pull request by hand. - not-required: each work session pushes its branch and "
    "opens the pull request itself. ``` **The team question**, in the five-line shape of `continuous-work.md`, goes "
    "in the one message that asks the disclosure question, whenever that is asked. A team answer names the claims "
    "place, a private GitHub repository `<owner>/<name>` or GitLab project path or id that is not the target, where "
    "every contributor holds the Write role (GitHub, https://docs.github.com/en/organizations/"
    "managing-user-access-to-your-organizations-repositories/managing-repository-roles/"
    "repository-roles-for-an-organization), which deleting a label requires, or Planner or above (GitLab, "
    "https://docs.gitlab.com/user/project/labels/), and is recorded by adding `--claims <place>` to that same "
    "`install_mode.py set --mode no-commit --disclosure <answer>`. The token prerequisite: on GitHub a fine-grained "
    'personal access token "is limited to access resources owned by a single user or organization" '
    "(https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/"
    "managing-your-personal-access-tokens), so a claims repository with the target's owner is covered by the one "
    "fine-grained token that selects both repositories, and one of another owner needs a personal access token "
    '(classic), which "can access every repository that you can access" (same page). ``` Who claims this '
    "repository's issues through this install: you alone, or a team? - alone (Recommended): the claim is this "
    "clone's local lock; no other machine sees it. - team: name the claims place, a private repository or project "
    "every contributor can write; each claim is a label there. ```"
)


def _read(*, path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    return path.read_text(encoding=TEXT_ENCODING).replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED)


def _folded(*, text: str) -> str:
    """The text with each whitespace run, line breaks included, folded to one space."""
    return WHITESPACE_RE.sub(repl=BLANK, string=text).strip()


def _plain(*, text: str) -> str:
    """The folded text without its backticks, its ``**`` and its quotes kept: the form every phrase is matched in."""
    return _folded(text=text.replace(CODE_MARK, ""))


def _phrase_re(*, phrase: str) -> re.Pattern[str]:
    """``phrase`` in plain form, case ignored; at a word-character end it may not continue a longer word or name."""
    plain = _plain(text=phrase)
    head = TOKEN_HEAD if WORD_CHAR_RE.match(string=plain[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(string=plain[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=plain) + tail, flags=re.IGNORECASE)


def _holds(*, text: str, phrase: str) -> bool:
    """Whether the plain ``text`` holds ``phrase``, case ignored."""
    return _phrase_re(phrase=phrase).search(string=text) is not None


def _missing(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """The phrases the plain ``text`` does not hold."""
    return [phrase for phrase in phrases if not _holds(text=text, phrase=phrase)]


def _order_gaps(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """The gap lines, empty when the plain ``text`` holds ``phrases`` in their order, each searched from the end of
    the one before."""
    position = 0
    previous = ""
    for phrase in phrases:
        match = _phrase_re(phrase=phrase).search(string=text, pos=position)
        if match is None:
            after = f" after {previous!r}" if previous else ""
            return [f"does not say {phrase!r}{after}; expected the order {phrases}"]
        position = match.end()
        previous = phrase
    return []


def _fenced_bodies(*, text: str) -> list[str]:
    """The bodies of the fenced blocks of ``text``, as written."""
    return [match.group(FENCED_BODY) for match in FENCED_BLOCK_RE.finditer(string=text)]


def _fenced_spans(*, text: str, begin: int) -> list[tuple[int, int]]:
    """The fenced blocks that open at or after ``begin``, each from its opening fence line to the end of its closing
    one; a block that is never closed runs to the end of the text."""
    spans = []
    opening = None
    for fence in FENCE_LINE_RE.finditer(string=text, pos=begin):
        if opening is None:
            opening = fence.start()
        else:
            spans.append((opening, fence.end()))
            opening = None
    if opening is not None:
        spans.append((opening, len(text)))
    return spans


def _prose(*, text: str) -> str:
    """``text`` with each fenced block replaced by a paragraph break and without its table lines."""
    unfenced = FENCED_BLOCK_RE.sub(repl=PARAGRAPH_BREAK, string=text)
    lines = [line for line in unfenced.split(sep=LINE_FEED) if not line.lstrip().startswith(TABLE_MARK)]
    return LINE_FEED.join(lines)


def _sentences(*, text: str) -> list[str]:
    """The non-empty sentences of ``text``, each in plain form."""
    return [_plain(text=sentence) for sentence in SENTENCE_END_RE.split(string=_folded(text=text)) if sentence]


def _units(*, text: str) -> list[str]:
    """The prose sentences of ``text``, a paragraph or a top-level bullet never sharing one, each in plain form."""
    return [
        sentence for block in BLOCK_BOUNDARY_RE.split(string=_prose(text=text)) for sentence in _sentences(text=block)
    ]


def _lines(*, text: str) -> list[str]:
    """The non-blank lines of ``text``, each in plain form."""
    return [_plain(text=line) for line in text.split(sep=LINE_FEED) if line.strip()]


def _block_start(*, prose: str, position: int) -> int:
    """Where the paragraph or the bullet, of any depth, that holds ``position`` of ``prose`` starts."""
    starts = [match.end() for match in BULLET_OR_PARAGRAPH_RE.finditer(string=prose, endpos=position)]
    return starts[-1] if starts else 0


def _opens_a_sentence(*, prose: str, position: int) -> bool:
    """Whether a sentence of ``prose`` opens at ``position``: nothing of its paragraph or bullet stands before it, or
    what stands before it ends with a sentence's closing mark, as ``_sentences`` splits."""
    before = _folded(text=prose[_block_start(prose=prose, position=position) : position])
    return not before or before.endswith(SENTENCE_ENDS)


def _sentence_end(*, prose: str, position: int) -> int:
    """Where the sentence of ``prose`` that holds ``position`` ends: after its closing mark, and never past its
    paragraph or bullet."""
    boundary = BULLET_OR_PARAGRAPH_RE.search(string=prose, pos=position)
    stop = len(prose) if boundary is None else boundary.start()
    closing = SENTENCE_END_RE.search(string=prose, pos=position, endpos=stop)
    return stop if closing is None else closing.start()


def _bullet_end(*, prose: str, position: int, depth: int) -> int:
    """Where the bullet of ``prose`` whose first line holds ``position`` and whose marker stands ``depth`` columns in
    ends: at the first later line, not blank, that stands no deeper than its marker, else at the end of ``prose``."""
    line_end = prose.find(LINE_FEED, position)
    if line_end < 0:
        return len(prose)
    outdent = re.compile(pattern=OUTDENT_PATTERN.format(depth=depth), flags=re.MULTILINE)
    match = outdent.search(string=prose, pos=line_end + 1)
    return len(prose) if match is None else match.start()


def _companion_bound_texts(*, text: str) -> list[str]:
    """The Companion bound texts of the place ``text``, in their order, each as its prose writes it (design C7).

    Each is a sentence or a bullet of the prose of ``text`` (``_prose``) that opens with the lead ``Companion bound``,
    bold or not: from the lead to the end of its sentence, never past its paragraph or bullet, or, where the lead opens
    a bullet, to the end of that bullet, its sub-bullets included. A lead that opens neither leads nothing, and a lead
    inside another's bullet gives a text inside that one. An empty list is a place with no Companion bound text.
    """
    prose = _prose(text=text)
    texts = []
    for lead in COMPANION_BOUND_LEAD_RE.finditer(string=prose):
        line_start = prose.rfind(LINE_FEED, 0, lead.start()) + 1
        marker = BULLET_MARKER_RE.fullmatch(string=prose, pos=line_start, endpos=lead.start())
        if marker is not None:
            end = _bullet_end(prose=prose, position=lead.start(), depth=len(marker.group(INDENT)))
        elif _opens_a_sentence(prose=prose, position=lead.start()):
            end = _sentence_end(prose=prose, position=lead.start())
        else:
            continue
        texts.append(prose[lead.start() : end])
    return texts


def _bound_sentences(*, texts: list[str]) -> list[str]:
    """The sentences of the Companion bound ``texts``, each in plain form, a paragraph or a bullet of any depth never
    sharing one."""
    return [
        sentence
        for bound in texts
        for block in BULLET_OR_PARAGRAPH_RE.split(string=bound)
        for sentence in _sentences(text=block)
    ]


def _clause_re(*, sentence: str) -> re.Pattern[str]:
    """``sentence`` in plain form, case ignored, as a whole clause of a plain sentence: at its start or after a
    punctuation mark and a space, and followed by nothing but punctuation to its end."""
    return re.compile(pattern=CLAUSE_HEAD + re.escape(pattern=_plain(text=sentence)) + CLAUSE_TAIL, flags=re.IGNORECASE)


@dataclass(frozen=True)
class Cut:
    """One step of finding a section: from ``start`` to the first ``end`` after it, else to the end of the text.

    With ``outside_fences`` an ``end`` inside a fenced block that opens after ``start`` does not end the section, as
    ``test/test_install_mode_texts.py`` cuts the setup prompt; a cut that starts inside a fenced block (the report
    template's Situation), and every cut of an agent text, matches every ``end``, as ``test/test_remote_sync_texts.py``
    cuts.
    """

    start: str
    end: re.Pattern[str] | None = None
    outside_fences: bool = False

    def apply(self, *, text: str, where: str) -> str:
        count = text.count(self.start)
        assert count == 1, f"{where}: `{self.start}` occurs {count} times, expected exactly once"
        begin = text.index(self.start)
        return text[begin : self._stop(text=text, after=begin + len(self.start))]

    def _stop(self, *, text: str, after: int) -> int:
        if self.end is None:
            return len(text)
        fenced = _fenced_spans(text=text, begin=after) if self.outside_fences else []
        for match in self.end.finditer(string=text, pos=after):
            if not any(first <= match.start() < last for first, last in fenced):
                return match.start()
        return len(text)


@dataclass(frozen=True)
class Section:
    """One part of one file, found by applying its cuts in order to the whole file."""

    path: str
    label: str
    cuts: tuple[Cut, ...]

    @property
    def where(self) -> str:
        return f"{self.path} {self.label}"

    def found(self) -> str:
        """The section as written; it must hold something after its start."""
        text = _read(path=ROOT / self.path)
        for cut in self.cuts:
            text = cut.apply(text=text, where=self.where)
        start = self.cuts[-1].start
        assert _folded(text=text[len(start) :]), f"{self.where}: the section holds nothing after `{start}`"
        return text


@dataclass(frozen=True)
class Row:
    """One section with the phrases it must hold: anywhere in it, in their order, or together in one sentence."""

    section: Section
    phrases: tuple[str, ...]
    label: str = ""

    @property
    def where(self) -> str:
        return f"{self.section.where}: {self.label}" if self.label else self.section.where

    def gaps(self) -> list[str]:
        """One line per phrase the section does not hold."""
        plain = _plain(text=self.section.found())
        return [f"does not say {phrase!r}" for phrase in _missing(text=plain, phrases=self.phrases)]

    def order_gaps(self) -> list[str]:
        """The gap line of the first phrase not found after the one before it."""
        return _order_gaps(text=_plain(text=self.section.found()), phrases=self.phrases)

    def sentence_gaps(self) -> list[str]:
        """The gap line, empty when one prose sentence of the section holds every phrase."""
        lacking = [_missing(text=sentence, phrases=self.phrases) for sentence in _units(text=self.section.found())]
        if any(not missing for missing in lacking):
            return []
        closest = min(lacking, key=len, default=list(self.phrases))
        return [f"no sentence holds all of {self.phrases}; the closest lacks {closest}"]


@dataclass(frozen=True)
class BoundSentenceRow:
    """One place whose Companion bound text holds ``sentence`` as a whole clause of one of its sentences."""

    section: Section
    sentence: str

    @property
    def where(self) -> str:
        return self.section.where

    def gaps(self) -> list[str]:
        """The gap line, empty when a sentence of the place's Companion bound text holds ``sentence`` as a whole
        clause."""
        texts = _companion_bound_texts(text=self.section.found())
        if not texts:
            return [f"holds no Companion bound text: no sentence or bullet of it opens with {COMPANION_BOUND_LEAD!r}"]
        sentences = _bound_sentences(texts=texts)
        clause = _clause_re(sentence=self.sentence)
        if any(clause.search(string=sentence) for sentence in sentences):
            return []
        return [
            f"no sentence of its Companion bound text holds {self.sentence!r} as a whole clause, from its start or a "
            f"punctuation mark to the sentence's end; its sentences are {sentences}"
        ]


# --- The sections -----------------------------------------------------------------------------------------------------

PART_11_CUT = Cut(start=PART_11, end=H1_TO_H2_END_RE, outside_fences=True)
RULE_8_SECTION = Section(
    path=SETUP_CLAUDE, label="Rule 8", cuts=(Cut(start=RULE_8, end=SUBSECTION_END_RE, outside_fences=True),)
)
RULE_9_SECTION = Section(
    path=SETUP_CLAUDE, label="Rule 9", cuts=(Cut(start=RULE_9, end=SUBSECTION_END_RE, outside_fences=True),)
)
CHECKLIST_SECTION = Section(
    path=SETUP_CLAUDE,
    label="Part 11 Verification checklist",
    cuts=(PART_11_CUT, Cut(start=VERIFICATION_CHECKLIST, end=H1_TO_H3_END_RE, outside_fences=True)),
)
SITUATION_SECTION = Section(
    path=SETUP_CLAUDE,
    label="Part 11 Report, Situation",
    cuts=(
        PART_11_CUT,
        Cut(start=REPORT, end=H1_TO_H3_END_RE, outside_fences=True),
        Cut(start=SITUATION, end=H2_END_RE),
    ),
)

WORK_ISSUE_STEP_3 = Section(path=WORK_ISSUE, label="Step 3", cuts=(Cut(start=STEP_3, end=STEP_4_END_RE),))
WORK_ISSUE_STEP_5 = Section(path=WORK_ISSUE, label="Step 5", cuts=(Cut(start=STEP_5, end=STEP_6_END_RE),))
WORK_ISSUE_STEP_6 = Section(path=WORK_ISSUE, label="Step 6", cuts=(Cut(start=STEP_6, end=STEP_7_END_RE),))
ORCHESTRATOR_PREPARE = Section(
    path=ORCHESTRATOR, label="PREPARE", cuts=(Cut(start=PREPARE_HEADING, end=H1_TO_H2_END_RE),)
)
ORCHESTRATOR_SPEC_PUSH = Section(
    path=ORCHESTRATOR,
    label="FIX spec push",
    cuts=(Cut(start=FIX_HEADING, end=H1_TO_H2_END_RE), Cut(start=FIX_SPEC_PUSH, end=SYNTHESIZE_END_RE)),
)
ORCHESTRATOR_DOCUMENT = Section(
    path=ORCHESTRATOR, label="DOCUMENT", cuts=(Cut(start=DOCUMENT_HEADING, end=H1_TO_H2_END_RE),)
)
CONDUCTOR_CONVENTIONS = Section(
    path=SPEC_CONDUCTOR, label="Conventions", cuts=(Cut(start=CONVENTIONS_HEADING, end=H1_END_RE),)
)
AUTO_WORK_SPEC_BULLET = Section(
    path=AUTO_WORK,
    label="spec bullet",
    cuts=(Cut(start=RESEARCH_HEADING, end=H1_END_RE), Cut(start=SPEC_BULLET, end=BULLET_END_RE)),
)

# The places of the AC-6.1 sentence (design C7), cut as `test/test_no_commit_work_texts.py` cuts the no-commit blocks.
WORK_ISSUE_NO_COMMIT_BLOCK = Section(
    path=WORK_ISSUE,
    label="No-commit install block",
    cuts=(Cut(start=STEP_0, end=STEP_1_END_RE), Cut(start=NO_COMMIT_BLOCK_LEAD)),
)
ORCHESTRATOR_NO_COMMIT = Section(
    path=ORCHESTRATOR,
    label="The no-commit install",
    cuts=(Cut(start=DISCOVERY_HEADING, end=OUTER_LOOP_END_RE), Cut(start=NO_COMMIT_HEADING, end=H1_END_RE)),
)
CONTINUE_WORK_DONE = Section(
    path=CONTINUE_WORK, label="definition of done", cuts=(Cut(start=DEFINITION_OF_DONE, end=PARAGRAPH_END_RE),)
)
CLOSE_SESSION_STEP_7_BULLET = Section(
    path=CLOSE_SESSION,
    label="no-commit block Step 7",
    cuts=(
        Cut(start=SCOPE_PARAGRAPH, end=CLOSE_SESSION_STEP_1_END_RE),
        Cut(start=CLOSE_SESSION_LEAD, end=BOLD_LEAD_END_RE),
        Cut(start=STEP_7_BULLET, end=TOP_BULLET_END_RE),
    ),
)


# --- AC-1.1, UB-5: Rule 9 follows Rule 8 and governs the no-commit mode ----------------------------------------------


def test_rule_9_follows_rule_8() -> None:
    text = _read(path=ROOT / SETUP_CLAUDE)
    rule_8 = RULE_8_SECTION.found()
    following = text[text.index(RULE_8) + len(rule_8) :]
    heading = following.partition(LINE_FEED)[0].strip()
    assert heading == RULE_9_HEADING, (
        f"{AC_1_1}, {UB_5}: the line that ends {RULE_8_SECTION.where} is {heading!r}, expected {RULE_9_HEADING!r}"
    )


def test_rule_9_is_the_no_commit_mode_only() -> None:
    body = RULE_9_SECTION.found().partition(LINE_FEED)[2]
    sentences = _units(text=body)
    assert sentences, f"{AC_1_1}: {RULE_9_SECTION.where} holds no sentence after its heading"
    assert _holds(text=sentences[0], phrase=NO_COMMIT_MODE), (
        f"{AC_1_1}: the first sentence of {RULE_9_SECTION.where} does not name {NO_COMMIT_MODE!r}: {sentences[0]!r}"
    )


# --- AC-1.1: Rule 9 asks where the work products live ----------------------------------------------------------------


def _is_question_block(*, body: str) -> bool:
    """Whether a fenced block's first line asks a question and is no list item."""
    lines = _lines(text=body)
    return bool(lines) and lines[0].endswith(QUESTION_MARK) and not lines[0].startswith(OPTION_MARK)


def _option_labels(*, lines: list[str]) -> list[str]:
    """The label of each option line, the text between its ``- `` and its first colon."""
    return [
        line[len(OPTION_MARK) :].partition(OPTION_LABEL_END)[0].strip()
        for line in lines
        if line.startswith(OPTION_MARK)
    ]


def test_rule_9_asks_where_the_work_products_live() -> None:
    questions = [body for body in _fenced_bodies(text=RULE_9_SECTION.found()) if _is_question_block(body=body)]
    assert len(questions) == 1, (
        f"{AC_1_1}: {RULE_9_SECTION.where} holds {len(questions)} question blocks (a fenced block whose first line "
        "asks a question), expected exactly one"
    )
    lines = _lines(text=questions[0])
    gaps = []
    if len(lines) > MAX_QUESTION_LINES:
        gaps.append(f"the question block is {len(lines)} lines, at most {MAX_QUESTION_LINES} allowed")
    labels = _option_labels(lines=lines[1:])
    if labels != list(OPTION_LABELS):
        gaps.append(f"the option lines offer {labels}, expected exactly {list(OPTION_LABELS)}, the recommended first")
    assert not gaps, f"{AC_1_1}: {RULE_9_SECTION.where} does not ask as D10 states:\n" + LINE_FEED.join(gaps)


# --- AC-1.1: Rule 9's sentences ---------------------------------------------------------------------------------------

RULE_9_SENTENCE_ROWS = (
    Row(section=RULE_9_SECTION, phrases=NO_FORGE_SENTENCE, label="no forge"),
    Row(section=RULE_9_SECTION, phrases=NOT_PRIVATE_STOP_SENTENCE, label="a creation not private"),
    Row(section=RULE_9_SECTION, phrases=BOUND_ONLY_SENTENCE, label="bound only when private"),
    Row(section=RULE_9_SECTION, phrases=NOT_BOUND_SENTENCE, label="an existing companion not bound"),
    Row(section=RULE_9_SECTION, phrases=BIND_RERUN_SENTENCE, label="the bind run once more"),
)


@pytest.mark.parametrize(
    argnames="row", argvalues=RULE_9_SENTENCE_ROWS, ids=[row.where for row in RULE_9_SENTENCE_ROWS]
)
def test_a_rule_9_sentence_states_its_obligation(row: Row) -> None:
    gaps = row.sentence_gaps()
    assert not gaps, f"{AC_1_1}: {row.where} does not state what D10 states:\n" + LINE_FEED.join(gaps)


# --- AC-1.1, AC-2.2: Rule 9's records, settings and bind --------------------------------------------------------------


def test_rule_9_names_the_companion_steps() -> None:
    gaps = Row(section=RULE_9_SECTION, phrases=RULE_9_PHRASES).gaps()
    assert not gaps, f"{AC_1_1}, {AC_2_2}: {RULE_9_SECTION.where} does not name D10's steps:\n" + LINE_FEED.join(gaps)


RULE_9_ORDER_ROWS = (
    Row(section=RULE_9_SECTION, phrases=CLONE_ORDER, label="clone, then bind"),
    Row(section=RULE_9_SECTION, phrases=SETTINGS_ORDER, label="deny, bind, then additional directory"),
)


@pytest.mark.parametrize(argnames="row", argvalues=RULE_9_ORDER_ROWS, ids=[row.where for row in RULE_9_ORDER_ROWS])
def test_the_rule_9_steps_come_in_their_order(row: Row) -> None:
    gaps = row.order_gaps()
    assert not gaps, f"{AC_1_1}: {row.where} does not hold its steps in their order:\n" + LINE_FEED.join(gaps)


# --- AC-2.2: the root instructions name the companion -----------------------------------------------------------------


def test_rule_9_holds_the_companion_paragraph() -> None:
    bodies = [_folded(text=body) for body in _fenced_bodies(text=RULE_9_SECTION.found())]
    assert _folded(text=COMPANION_PARAGRAPH) in bodies, (
        f"{AC_2_2}: no fenced block of {RULE_9_SECTION.where} is design D9's paragraph (COMPANION_PARAGRAPH), the text "
        f"the root instructions are recomposed with; its {len(bodies)} fenced blocks open with "
        f"{[body.partition(BLANK)[0] for body in bodies]}"
    )


# --- AC-1.1: Part 11 checks the companion and the report names it -----------------------------------------------------


def test_part_11_item_17_checks_the_companion() -> None:
    checklist = CHECKLIST_SECTION.found()
    openings = list(ITEM_17_RE.finditer(string=checklist))
    assert len(openings) == 1, (
        f"{AC_1_1}: {len(openings)} lines of {CHECKLIST_SECTION.where} open item {ITEM_17}, expected exactly one"
    )
    following = CHECKLIST_ITEM_RE.search(string=checklist, pos=openings[0].end())
    item = checklist[openings[0].start() : len(checklist) if following is None else following.start()]
    gaps = [f"does not say {phrase!r}" for phrase in _missing(text=_plain(text=item), phrases=ITEM_17_PHRASES)]
    assert not gaps, f"{AC_1_1}: item {ITEM_17} of {CHECKLIST_SECTION.where}:\n" + LINE_FEED.join(gaps)


def test_the_situation_names_the_companion() -> None:
    opening = COMPANION_LINE.lower()
    lines = [line for line in _lines(text=SITUATION_SECTION.found()) if line.lower().startswith(opening)]
    assert len(lines) == 1, (
        f"{AC_1_1}: {len(lines)} lines of {SITUATION_SECTION.where} open with {COMPANION_LINE!r}, expected exactly one"
    )
    gaps = [f"does not say {phrase!r}" for phrase in _missing(text=lines[0], phrases=COMPANION_LINE_PHRASES)]
    assert not gaps, f"{AC_1_1}: the {COMPANION_LINE!r} line of {SITUATION_SECTION.where}:\n" + LINE_FEED.join(gaps)


# --- UB-5: Rule 8 keeps its text --------------------------------------------------------------------------------------


def _first_differing_sentences(*, kept: str, found: str) -> tuple[str, str]:
    """The first sentence of each folded text where the two part, ``NO_SENTENCE`` for a side that holds none there."""
    kept_sentences = SENTENCE_END_RE.split(string=kept)
    found_sentences = SENTENCE_END_RE.split(string=found)
    matcher = difflib.SequenceMatcher(isjunk=None, a=kept_sentences, b=found_sentences, autojunk=False)
    for opcode, kept_first, kept_last, found_first, found_last in matcher.get_opcodes():
        if opcode != EQUAL_OPCODE:
            return (
                kept_sentences[kept_first] if kept_first < kept_last else NO_SENTENCE,
                found_sentences[found_first] if found_first < found_last else NO_SENTENCE,
            )
    return NO_SENTENCE, NO_SENTENCE


def test_rule_8_keeps_its_text() -> None:
    found = _folded(text=RULE_8_SECTION.found())
    kept_sentence, found_sentence = _first_differing_sentences(kept=RULE_8_TEXT, found=found)
    assert found == RULE_8_TEXT, LINE_FEED.join(
        (
            f"{UB_5}: {RULE_8_SECTION.where} is not the text of this change's base (RULE_8_TEXT); Rule 9 is added "
            "after it and Rule 8 keeps its text.",
            f"first differing sentence, kept:  {kept_sentence!r}",
            f"first differing sentence, found: {found_sentence!r}",
        )
    )


# --- AC-2.2, AC-3.2, UB-2: the spec steps take the bound branch -------------------------------------------------------

BOUND_BRANCH_ROWS = (
    Row(section=WORK_ISSUE_STEP_3, phrases=SPEC_DIRECTORY_PHRASES),
    Row(section=WORK_ISSUE_STEP_5, phrases=SPEC_COMMIT_PHRASES),
    Row(section=WORK_ISSUE_STEP_6, phrases=LATER_COMMIT_PHRASES),
    Row(section=ORCHESTRATOR_PREPARE, phrases=SPEC_DIRECTORY_PHRASES),
    Row(section=ORCHESTRATOR_SPEC_PUSH, phrases=SPEC_COMMIT_PHRASES),
    Row(section=ORCHESTRATOR_DOCUMENT, phrases=LATER_COMMIT_PHRASES),
    Row(section=CONDUCTOR_CONVENTIONS, phrases=CONDUCTOR_PHRASES),
    Row(section=AUTO_WORK_SPEC_BULLET, phrases=AUTO_WORK_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=BOUND_BRANCH_ROWS, ids=[row.where for row in BOUND_BRANCH_ROWS])
def test_a_spec_step_takes_the_bound_branch(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, (
        f"{AC_2_2}, {AC_3_2}, {UB_2}: {row.where} does not take design D9's bound branch:\n" + LINE_FEED.join(gaps)
    )


# --- AC-6.1 (issue #186, provisional): the companion issue closes at the end state ------------------------------------

END_STATE_CLOSE_ROWS = (
    BoundSentenceRow(
        section=WORK_ISSUE_NO_COMMIT_BLOCK, sentence=END_STATE_CLOSE_SENTENCE.format(letter=WORK_ISSUE_LETTER)
    ),
    BoundSentenceRow(section=ORCHESTRATOR_NO_COMMIT, sentence=END_STATE_CLOSE_SENTENCE.format(letter=SITE_LETTER)),
    BoundSentenceRow(section=CONTINUE_WORK_DONE, sentence=END_STATE_CLOSE_SENTENCE.format(letter=SITE_LETTER)),
    BoundSentenceRow(section=CLOSE_SESSION_STEP_7_BULLET, sentence=END_STATE_CLOSE_SENTENCE.format(letter=SITE_LETTER)),
)


@pytest.mark.parametrize(
    argnames="row", argvalues=END_STATE_CLOSE_ROWS, ids=[row.where for row in END_STATE_CLOSE_ROWS]
)
def test_the_companion_issue_closes_at_the_end_state(row: BoundSentenceRow) -> None:
    gaps = row.gaps()
    assert not gaps, (
        f"{AC_6_1} (provisional, Q001): {row.where} does not close the companion issue at the end state as design C7 "
        "states:\n" + LINE_FEED.join(gaps)
    )
