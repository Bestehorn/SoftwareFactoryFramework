"""The no-commit texts of the Kiro work session (issue #196, design C2 to C7, § Testing strategy "Text pins").

One test per row KT1 to KT14; a row with several sites takes one case per site, a case's id being ``<path> <label>``.
The texts are the Kiro work texts: ``clients/kiro/agents/issue-work-orchestrator.md`` and its descriptor
``clients/kiro/agents/issue-work-orchestrator.json``, the prompts ``auto-work.md``, ``continue-work.md`` and
``close-session.md`` of ``clients/kiro/prompts/``, and the sites design C7 names in ``prompts/setup-kiro.txt``.

- KT1 ``test_a_kiro_no_commit_text_writes_nothing_to_the_tracker`` (AC-3.1, AC-3.2, AC-3.4 to AC-3.6, AC-6.1): the
  orchestrator's ``# The no-commit install`` says none of it applies in a committed install, the tracker takes no
  write, the notes go to ``qa_log.md`` and ``resume_state.md``, no claim is released, no update issue is filed and a
  defect is a ledger row, naming CLASSIFY, FIX step 1, Remote Sync 3b, DOCUMENT and Escalation; D3 runs ``get`` and
  names the section; auto-work's live-updates bullet and exit 2 name ``qa_log.md``; continue-work's Step 2 and the
  close-session block's Step 3 run no ``framework_update_issue.py file``; the block's Steps 2 and 7 give their rows;
  § 8.30's "Best-effort" paragraph and § 8.32 after "Route every filing" state the tracker and the filing gate.
- KT2 ``test_a_kiro_no_commit_claim_is_the_local_lock`` (AC-3.3): one sentence of the section and one of
  non-negotiable 3 name the local lock only, ``.locks/issue-<N>.lock``, its owner's state, ``framework-update`` and
  ``framework_update_issue.py take``, in that order.
- KT3 ``test_a_kiro_no_commit_text_keeps_the_spec_out_of_the_commits`` (AC-4.1 to AC-4.4): the section names the
  worktree's spec directory, no SPEC PUSH, commits of code and tests, the uncommitted ledger rows and lessons and the
  pull request body; auto-work's spec bullet no spec commit, no spec push and code and tests.
- KT4 ``test_a_kiro_no_commit_text_names_the_exclude_remedy`` (AC-4.1, AC-4.5, AC-6.1): one sentence of § 8.29's
  COMMIT paragraph names the no-commit install, the exclude file, ``python scripts/install_mode.py exclude <entry>``
  and "instead", in that order; the close-session block's Step 4 names the command.
- KT5 ``test_the_kiro_step_comes_right_after_the_worktree_add`` (AC-2.1, AC-2.2, AC-2.5, AC-2.8, UB-4): PREPARE step 2
  names the ``git worktree add``, ``get``, the Kiro form of the step and "Resolve and record" in that order; one
  sentence runs the step for ``no-commit`` from the session's directory before any other command and any delegate,
  one runs no step for ``committed`` or ``not-installed``; it names the failure path; and, the claim-gate row,
  ``gate_claim.WORKTREE_ADD_RE`` matches every code span opening with ``git worktree add`` and none holding the step.
- KT6 ``test_a_kiro_teardown_names_the_carried_install`` (AC-2.7, UB-1): one sentence of MERGE_CLEANUP step 2 and one
  of close-session's Step 6 say "not run", "no-commit mode", "carried install" and "excluded", in that order; each
  still names ``git worktree remove``.
- KT7 ``test_a_kiro_no_commit_close_out_keeps_the_worktree`` (AC-2.5, AC-2.8, AC-6.1, AC-6.2): one sentence each of
  the section, non-negotiable 5, exit 2, the close-session block, § 8.29's worktree bullet and 9.4c's prompt keeps the
  worktree, the branch, the remote branch where one exists and the lock, and pushes nothing, in that order; the
  section and § 8.29's bullet name the disclosure stop and the escalation; one sentence of the section, of
  non-negotiable 5 and of § 8.29's bullet names "PREPARE's failure path", then "keeps the local lock".
- KT8 ``test_a_kiro_no_commit_text_stops_before_the_push_without_a_disclosure`` (AC-5.2): the section pushes first at
  PR step 3 after ``get --disclosure``, names both blocked rows, the ``AWAITING_USER`` line, the operator's ``set``
  command and no ``install_mode.py set``, and states, one sentence each, any other exit, PROOF_GATE's push and
  IMPLEMENT's batch boundary; in PR step 3 each answer's sub-bullet gets its own outcome: ``not-required`` the push
  and ``create-pr`` / ``mr create`` and no blocked row, ``required`` and ``unasked`` no push and no pull request, each
  its own blocked row and an ``AWAITING_USER`` line naming the branch and the worktree, ``unasked`` also the
  operator's ``set`` command, any other exit no push and its standard error, none of the three a push.
- KT9 ``test_a_kiro_no_commit_text_awaits_every_run_of_the_head`` (AC-5.3, AC-5.5): the section lists and awaits every
  run of the head on both hosts, fixes a red run, and names both blocked rows; in PR step 6 each condition's piece of
  its sub-bullet gets its own outcome: GitHub ``ci runs --sha``, each run awaited, then ``wait-run``, GitLab
  ``mr checks`` and ``pipeline wait``, exit 11 the re-issued wait, exit 10 with a failed job the fix pushed once, any
  other run that does not pass ``blocked: CI run <id> did not pass`` and only a second empty listing
  ``blocked: no CI run on the head``, neither the other's row.
- KT10 ``test_a_kiro_text_ends_at_the_end_state`` (AC-5.1, AC-5.4, AC-5.6 to AC-5.8, AC-6.2, AC-6.3): the section
  names the end state, the maintainers, the single-issue release, the loop's clause, no delivery verb or setting, the
  pre-push verdict and the sibling branch, and, one sentence each, PR step 5 and QUEUE to RESOLVE as not run; the
  SESSION verdict's Now, Next, head and PR bullets; the close-session block's Steps 1 and 6 and the Issues grammar;
  auto-work's exit 1; continue-work's Step 4 and its definition of done; 8A.5's ``@auto-work`` paragraph and 9.4a's
  description and prompt with the local lock and the end state; 9.4c's prompt; and the descriptor's ``description``.
- KT11 ``test_a_kiro_no_commit_goal_names_the_end_state`` (AC-5.8, UB-1): continue-work's ``/goal`` paragraph and
  8A.5's ``@continue-work`` paragraph each hold exactly one sentence naming the committed ``/goal`` condition, and it
  also names the no-commit install, then the end state.
- KT12 ``test_the_installed_descriptor_drops_the_gitignore_write_path`` (AC-6.4, UB-1): Rule 8's PART 8A row, still
  ``untracked only``, writes ``issue-work-orchestrator.json`` without the ``\\\\.gitignore`` entry of its
  ``toolsSettings.write.allowedPaths``, and the shipped descriptor still holds that entry.
- KT13 ``test_the_kiro_end_to_end_check_is_collected_with_its_rows`` (AC-7.1, AC-7.2), a guard that passes before the
  texts change: ``test/e2e_installer/e2e_kiro_worktree_install.py`` defines KE1 to KE4 and ``pytest.ini`` collects it,
  and ``test/test_framework_install_ci_job.py`` pins the ``installer-e2e`` job's unchanged command.
- KT14 ``test_a_kiro_no_commit_phrase_is_keyed_to_the_mode`` (UB-1): every prose sentence of the Kiro work texts that
  names ``worktree-install``, the end state, the local lock only or the exclude remedy also names ``no-commit``;
  ``# The no-commit install`` and the close-session block are the mode's whole and are left out, and the setup
  prompt is read at the C7 sites only, so Rule 8 is never read.

Loading: ``test/test_no_commit_work_texts.py`` and ``test/test_kiro_no_commit_texts.py`` are loaded by path once per
process, each kept in ``sys.modules`` under a key of this module's own, as ``test/test_kiro_no_commit_texts.py``
``_load_helpers`` loads its helpers: the first for ``Cut``, ``Section``, ``Row``, ``_ids``, ``_plain``, ``_holds``,
``_in_order``, ``_units``, its cut starts and its phrase constants, the second for ``RULE_8_SECTION`` and its table
parsing. ``src/hooks/gate_claim.py`` is loaded as ``test/test_worktree_install_texts.py`` loads it, and
``test/test_framework_install_ci_job.py`` by path without a ``sys.modules`` entry.

Matching: a section is cut and its phrases matched as ``test/test_no_commit_work_texts.py`` does: each cut runs from
its start, which occurs exactly once in the text cut so far, to the first match of its end after it, else to the end
of that text; a missing file or passage fails an assertion naming it before any phrase is read. Phrases are matched on
plain text, case ignored, whole tokens at a word-character end; "together" is one prose sentence holding the phrases in
their order, a sentence never spanning two paragraphs or bullets, fenced blocks and table lines not prose. A
condition's piece (KT8, KT9) opens at the one prose sentence of its PR step, cut from the bullet ``- **PR step 3.**``
or ``- **PR step 6.**`` of the section to the next bullet at the line start, that opens with the condition, a bullet's
mark aside, and runs to the end of that sentence's sub-bullet, or to the first later sentence of the sub-bullet that
opens with another condition of the step: it holds its own outcome in its order and none of the outcomes the step
gives the other conditions.

The cuts: the orchestrator's ``# The no-commit install`` inside the text from ``# Discovery`` up to ``# The Outer
Loop``, D3 up to D4, ``## PREPARE`` step 2 and ``## MERGE_CLEANUP`` step 2 each up to the next numbered step at the line
start, and ``# The SESSION verdict`` up to ``# Escalation``, with its Now, Next, head and PR bullets; auto-work's
non-negotiables 3 and 5, the spec bullet, the live-updates bullet and exits 1 and 2; continue-work's Steps 2 and 4,
the definition-of-done paragraph and the ``/goal`` paragraph; close-session's ``**In a no-commit install**`` block
inside the text from "Scope" up to ``**Step 1``, to the next bold lead, with its Step bullets, Step 6 and the Issues
grammar; setup-kiro's § 8.29 COMMIT paragraph and worktree bullet, § 8.30's "Best-effort" paragraph, § 8.32 from
"Route every filing" up to "Mandatory provenance lines", the steering body of each of the three, 8A.5's
``@continue-work`` and ``@auto-work`` paragraphs, and 9.4a's ``description`` and ``prompt`` bullets and 9.4c's
``prompt``, each up to the next bullet or blank line; the descriptor's ``description``, read with ``json``. Only the
product files are read, never their installed copies.

Run: ``python scripts/run_tests.py test/test_kiro_no_commit_work_texts.py``.
"""

from __future__ import annotations

import ast
import configparser
import fnmatch
import functools
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
LINE_FEED = "\n"

# The modules loaded by path, each under a sys.modules key of this module's own.
WORK_TEXTS_PATH = Path(__file__).resolve().parent / "test_no_commit_work_texts.py"
WORK_TEXTS_MODULE = "kiro_no_commit_work_texts_no_commit_work_texts"
KIRO_TEXTS_PATH = Path(__file__).resolve().parent / "test_kiro_no_commit_texts.py"
KIRO_TEXTS_MODULE = "kiro_no_commit_work_texts_kiro_no_commit_texts"
HOOKS_SOURCE = ROOT / "src" / "hooks"
GATE_PATH = HOOKS_SOURCE / "gate_claim.py"
GATE_MODULE = "kiro_no_commit_work_texts_gate_claim"
LIBRARY_IMPORT_NAME = "hooklib"
NAME_WORKTREE_ADD_RE = "WORKTREE_ADD_RE"
CI_JOB_TEST = ROOT / "test" / "test_framework_install_ci_job.py"
CI_JOB_MODULE = "kiro_no_commit_work_texts_ci_job"
NAME_E2E_COMMAND = "E2E_COMMAND"


def _relative(*, path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _load_by_path(*, path: Path, name: str, register: bool) -> ModuleType:
    """The module at ``path`` loaded afresh as ``name``; registered in ``sys.modules`` before it runs when asked."""
    assert path.is_file(), f"{_relative(path=path)} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"{_relative(path=path)} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    if register:
        sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


def _text_pins(*, path: Path, name: str) -> ModuleType:
    """A text-pin module, loaded by path once per process; ``sys.modules`` holds it under ``name`` for its
    dataclasses."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    return _load_by_path(path=path, name=name, register=True)


work = _text_pins(path=WORK_TEXTS_PATH, name=WORK_TEXTS_MODULE)
kiro_texts = _text_pins(path=KIRO_TEXTS_PATH, name=KIRO_TEXTS_MODULE)

# The rows, as the failure messages name them with their criteria.
KT1_CRITERIA = "KT1, AC-3.1, AC-3.2, AC-3.4, AC-3.5, AC-3.6, AC-6.1"
KT2_CRITERIA = "KT2, AC-3.3"
KT3_CRITERIA = "KT3, AC-4.1, AC-4.2, AC-4.3, AC-4.4"
KT4_CRITERIA = "KT4, AC-4.1, AC-4.5, AC-6.1"
KT5_CRITERIA = "KT5, AC-2.1, AC-2.2, AC-2.5, AC-2.8, UB-4"
KT6_CRITERIA = "KT6, AC-2.7, UB-1"
KT7_CRITERIA = "KT7, AC-2.5, AC-2.8, AC-6.1, AC-6.2"
KT8_CRITERIA = "KT8, AC-5.2"
KT9_CRITERIA = "KT9, AC-5.3, AC-5.5"
KT10_CRITERIA = "KT10, AC-5.1, AC-5.4, AC-5.6, AC-5.7, AC-5.8, AC-6.2, AC-6.3"
KT11_CRITERIA = "KT11, AC-5.8, UB-1"
KT12_CRITERIA = "KT12, AC-6.4, UB-1"
KT13_CRITERIA = "KT13, AC-7.1, AC-7.2"
KT14_CRITERIA = "KT14, UB-1"

# The Kiro work texts (requirements § Glossary), product files only.
KIRO_ORCHESTRATOR = "clients/kiro/agents/issue-work-orchestrator.md"
KIRO_DESCRIPTOR = "clients/kiro/agents/issue-work-orchestrator.json"
KIRO_AUTO_WORK = "clients/kiro/prompts/auto-work.md"
KIRO_CONTINUE_WORK = "clients/kiro/prompts/continue-work.md"
KIRO_CLOSE_SESSION = "clients/kiro/prompts/close-session.md"
SETUP_KIRO = "prompts/setup-kiro.txt"

# The descriptor's JSON fields.
FIELD_DESCRIPTION = "description"
FIELD_TOOLS_SETTINGS = "toolsSettings"
FIELD_WRITE = "write"
FIELD_ALLOWED_PATHS = "allowedPaths"
ALLOWED_PATHS_KEYS = (FIELD_TOOLS_SETTINGS, FIELD_WRITE, FIELD_ALLOWED_PATHS)
KEY_SEPARATOR = "."

# The orchestrator's sites that exist today, and what ends each.
D3_ITEM = "D3. **Conventions.**"
D4_END_RE = re.compile(pattern=r"^D4\. ", flags=re.MULTILINE)
PREPARE_HEADING = "\n## PREPARE\n"
PREPARE_STEP_2 = "2. Create the worktree"
MERGE_CLEANUP_HEADING = "\n## MERGE_CLEANUP\n"
MERGE_CLEANUP_STEP_2 = "2. Clean up per **keep-git-clean**"
NOW_BULLET = "- **Now**"
NEXT_BULLET = "- **Next**"
HEAD_BULLET = "- **The head"
PR_BULLET = "- **PR.**"
H1_TO_H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
PR_STEP_3_BULLET = "- **PR step 3.**"
PR_STEP_6_BULLET = "- **PR step 6.**"
# A numbered step of a phase opens at the line start; its bullets and sub-items are indented.
STEP_ITEM_END_RE = re.compile(pattern=r"^\d+[a-z]?\. ", flags=re.MULTILINE)
# A bullet at the line start, so a bullet keeps its sub-bullets.
TOP_BULLET_END_RE = re.compile(pattern=r"^- ", flags=re.MULTILINE)

# auto-work's sites.
NON_NEGOTIABLE_5 = "5. **ONE GIT WORKTREE PER ISSUE"
RESEARCH_HEADING = "# Research, and the spec process"
SPEC_BULLET = "- Commit the reviewed spec artifacts"
DONE_ITEM = "1. **DONE**"

# continue-work's sites: Step 4 is the last numbered step, so it runs to the next bold lead.
KIRO_RECONCILE_STEP_2 = "2. Verify that recorded state against reality"
RESUME_STEP_4 = "4. Resume the recorded phase"
RESUME_STEP_END_RE = re.compile(pattern=r"^(?:[ \t]*\d+\. |\*\*)", flags=re.MULTILINE)
GOAL_PARAGRAPH = "For a genuinely autonomous re-run"

# close-session's sites: the block's Step bullets, Step 6 of the steps.
BLOCK_STEP_1_BULLET = "- Step 1"
BLOCK_STEP_2_BULLET = "- Step 2"
BLOCK_STEP_7_BULLET = "- Step 7"
BULLET_MARK = "- "
KIRO_CLOSE_SESSION_STEP_6 = "**Step 6 \N{EM DASH}"

# setup-kiro's sites (design C7). The steering files of PART 8 are fenced, with `---` and headings inside, so a
# section ends only at the next steering section's heading or the next PART.
PART_8_29 = "### 8.29 `keep-git-clean.md`"
PART_8_30 = "### 8.30 `issue-tracking.md`"
PART_8_32 = "### 8.32 `issue-filing-discipline.md`"
PART_8_END_RE = re.compile(pattern=r"^(?:### 8\.\d+ |## PART )", flags=re.MULTILINE)
STEERING_FENCE = "```markdown"
FENCE_CLOSE_RE = re.compile(pattern=r"^```[ \t]*$", flags=re.MULTILINE)
COMMIT_PARAGRAPH = "**COMMIT** (belong in version control)"
WORKTREE_BULLET = "- Per-issue/per-task worktrees"
BEST_EFFORT_PARAGRAPH = "**Best-effort + graceful degradation:**"
ROUTE_EVERY_FILING = "**Route every filing through the `issue-intake-agent`**"
PROVENANCE_END_RE = re.compile(pattern=r"^\*\*Mandatory provenance lines", flags=re.MULTILINE)
PART_8A_5 = "### 8A.5 Reusable prompts"
SUBSECTION_END_RE = re.compile(pattern=r"^(?:#{1,3} |---[ \t]*$)", flags=re.MULTILINE)
CONTINUE_WORK_PARAGRAPH = "`@continue-work` is the recovery prompt"
AUTO_WORK_PARAGRAPH = "Then, with the `issue-work-orchestrator` agent active, type `@auto-work`."
PART_9_4A = "#### 9.4a `auto-work.kiro.hook`"
PART_9_4C = "#### 9.4c `close-session.kiro.hook`"
H1_TO_H4_END_RE = re.compile(pattern=r"^#{1,4} ", flags=re.MULTILINE)
DESCRIPTION_FIELD = "- description:"
PROMPT_FIELD = "- prompt:"
# A hook's field is one bullet; the last one ends at the blank line after it.
HOOK_FIELD_END_RE = re.compile(pattern=r"^(?:- |[ \t]*$)", flags=re.MULTILINE)

# The commands of PREPARE step 2 (design C2) and the claim gate's view of them (UB-4).
KIRO_WORKTREE_ADD = "git worktree add .kiro/worktrees/issue-<X> -b issue-<X>-<slug> origin/<main>"
GET_COMMAND = "python scripts/install_mode.py get"
KIRO_STEP_COMMAND = "python scripts/install_mode.py worktree-install --client kiro --path .kiro/worktrees/issue-<X>"
KIRO_WORKTREE_REMOVE = "git worktree remove .kiro/worktrees/issue-<X>"
KIRO_BRANCH_DELETE = "git branch -D issue-<X>-<slug>"
RESOLVE_AND_RECORD = "Resolve and record"
WORKTREE_ADD_OPENING = "git worktree add"
STEP_VERB = "install_mode.py worktree-install"
STEP_NAME = "worktree-install"
PLAIN_REMOVE = "git worktree remove"
CODE_SPAN_RE = re.compile(pattern=r"`(?P<code>[^`]+)`")
CODE_GROUP = "code"
# A condition's piece opens its sentence, or its bullet after the bullet's mark.
PIECE_HEAD = r"^(?:- )?"

# The words of several rows.
NO_COMMIT_SECTION_NAME = "The no-commit install"
TAKES_NO_WRITE = "takes no write"
CLAIM_IS_THE_LOCAL_LOCK = "the claim is the local lock"
MAINTAINERS = "maintainers"
LOCAL_LOCK = "local lock"

# KT1: the tracker takes no write; the notes, questions and filings stay local.
SECTION_LOCAL_RECORD_PHRASES = (
    "in a committed install none of it applies",
    TAKES_NO_WRITE,
    work.QA_LOG,
    work.RESUME_STATE,
    work.RELEASES_NO_CLAIM,
    work.NO_FILE_COMMAND,
    "ledger row",
    "CLASSIFY",
    "FIX step 1",
    "Remote Sync 3b",
    "DOCUMENT",
    "Escalation",
)
D3_PHRASES = (GET_COMMAND, NO_COMMIT_SECTION_NAME)
STEP_2_ROW = "no-commit: the tracker list is the maintainers'"
STEP_7_ROW = "no-commit: nothing written to the tracker"
TRACKER_STEERING_PHRASES = (TAKES_NO_WRITE, CLAIM_IS_THE_LOCAL_LOCK, work.QA_LOG, work.RESUME_STATE)
FILING_STEERING_PHRASES = ("refuses every create", "stays uncommitted", "hidden ledger")

# KT2: the claim is the local lock only, in one sentence.
LOCAL_CLAIM_CLAUSE = (
    work.LOCAL_LOCK_ONLY,
    ".locks/issue-<N>.lock",
    work.OWNER_STATE,
    "framework-update",
    "framework_update_issue.py take",
)

# KT3: the spec, the ledger rows and lessons and the pull request body stay out of the commits.
SECTION_SPEC_PHRASES = (
    "<worktree>/.kiro/specs/<slug>",
    "no SPEC PUSH",
    "code and tests",
    work.LEDGER_ROWS_AND_LESSONS,
    work.STAY_UNCOMMITTED,
    work.HIDDEN_FILES,
    work.MAIN_CHECKOUT,
    *work.PULL_REQUEST_BODY_PHRASES,
)
SPEC_BULLET_PHRASES = ("no spec commit", "no spec push", "code and tests")

# KT5: the step right after the worktree add, its two branches and its failure path.
PREPARE_ORDER = (KIRO_WORKTREE_ADD, GET_COMMAND, KIRO_STEP_COMMAND, RESOLVE_AND_RECORD)
NO_COMMIT_STEP_CLAUSE = (
    work.NO_COMMIT,
    KIRO_STEP_COMMAND,
    "from the session's directory",
    "before any other command",
    "delegate",
)
NO_STEP_CLAUSE = ("committed", "not-installed", "no step")
FAILURE_PATH = (
    "exits non-zero",
    "no other command",
    "no delegate",
    KIRO_WORKTREE_REMOVE,
    "--force",
    KIRO_BRANCH_DELETE,
    work.STANDARD_ERROR,
    work.AWAITING_USER,
    "not on the issue",
    "the local lock is kept",
)

# KT6: the teardown is not run in the mode, and a removal takes the carried install.
CARRIED_CLAUSE = ("not run", "no-commit mode", "carried install", "excluded")

# KT7: the close-out keeps the worktree, the branches and the lock, and pushes nothing.
KEPT_CLAUSE = (*work.KEPT_ITEMS, work.PUSHES_NOTHING)
FAILURE_PATH_CLAUSE = ("PREPARE's failure path", "keeps the local lock")
CLOSE_OUT_STOPS = ("disclosure stop", "escalation")

# KT8: the branch is pushed first at PR step 3, and only after the disclosure answer.
NO_PUSH_AND_NO_PULL_REQUEST = "no push and no pull request"
REQUIRED_ROW = "blocked: the target requires a disclosure"
UNASKED_ROW = "blocked: no disclosure answer recorded"
OPERATOR_SET_COMMAND = "install_mode.py set --mode no-commit --disclosure <required|not-required>"
DISCLOSURE_PHRASES = (
    "PR step 3",
    "first pushed",
    "get --disclosure",
    "not-required",
    REQUIRED_ROW,
    UNASKED_ROW,
    NO_PUSH_AND_NO_PULL_REQUEST,
    work.AWAITING_USER,
    OPERATOR_SET_COMMAND,
    work.NO_SET_COMMAND,
    "awaits no run",
)
DISCLOSURE_CLAUSES = (
    (work.ANY_OTHER_EXIT, NO_PUSH_AND_NO_PULL_REQUEST, work.STANDARD_ERROR),
    ("PROOF_GATE", "runs no push"),
    ("IMPLEMENT's batch boundary", work.PUSHES_NOTHING, "the branch's first"),
)
# Each answer of PR step 3, as its sub-bullet's sentence opens, and its own outcome (AC-5.2); the others' outcomes its
# piece must not hold.
PR_STEP_3_LEAD = "**PR step 3.**"
NOT_REQUIRED_LEAD = "`not-required`:"
REQUIRED_LEAD = "`required`:"
UNASKED_LEAD = "`unasked`:"
ANY_OTHER_EXIT_LEAD = f"{work.ANY_OTHER_EXIT}:"
WHATEVER_IT_PRINTS_LEAD = "Whatever it prints"
# The leads of PR step 3's conditions: a piece ends before a later sentence of its sub-bullet that opens with one.
PR_STEP_3_LEADS = (
    PR_STEP_3_LEAD,
    NOT_REQUIRED_LEAD,
    REQUIRED_LEAD,
    UNASKED_LEAD,
    ANY_OTHER_EXIT_LEAD,
    WHATEVER_IT_PRINTS_LEAD,
)
FIRST_PUSH_AFTER_THE_ANSWER = ("first pushed here", "after", "get --disclosure")
PUSHED = ("the push, then", "create-pr", "mr create")
PUSH_WORDS = ("the push", "create-pr", "mr create")
NOT_PUSHED_WORDS = ("no push", "no pull request")
HAND_DISCLOSURE = (work.AWAITING_USER, "the branch", "the worktree")
REQUIRED_OUTCOME = (NO_PUSH_AND_NO_PULL_REQUEST, REQUIRED_ROW, *HAND_DISCLOSURE)
UNASKED_OUTCOME = (NO_PUSH_AND_NO_PULL_REQUEST, UNASKED_ROW, *HAND_DISCLOSURE, OPERATOR_SET_COMMAND)
OTHER_EXIT_OUTCOME = (NO_PUSH_AND_NO_PULL_REQUEST, "the step stops", work.STANDARD_ERROR, work.AWAITING_USER)
NOT_REQUIRED_OTHERS = (*NOT_PUSHED_WORDS, REQUIRED_ROW, UNASKED_ROW, work.AWAITING_USER)
REQUIRED_OTHERS = (*PUSH_WORDS, UNASKED_ROW)
UNASKED_OTHERS = (*PUSH_WORDS, REQUIRED_ROW)
OTHER_EXIT_OTHERS = (*PUSH_WORDS, REQUIRED_ROW, UNASKED_ROW)

# KT9: every run of the head awaited; a red or missing run gives its row.
CI_RUN_ROW = "blocked: CI run <id> did not pass"
NO_RUN_ROW = "blocked: no CI run on the head"
CI_WAIT_PHRASES = (
    "ci runs --sha",
    "wait-run",
    "mr checks",
    "newest pipeline of each ref",
    "leaving out every pipeline",
    "exits 11",
    "listed again",
    "exits 10",
    "ci grep",
    "--failed-only",
    CI_RUN_ROW,
    NO_RUN_ROW,
    "second empty listing",
)
# Each host and each outcome of a wait in PR step 6, as its sentence in its sub-bullet opens, and its own outcome
# (AC-5.3, AC-5.5).
GITHUB_LEAD = "GitHub:"
GITLAB_LEAD = "GitLab:"
EACH_WAIT_LEAD = "Each wait"
FAILED_JOB_LEAD = "A run whose wait exits 10"
OTHER_RUN_LEAD = "Any other run that does not conclude with success"
EMPTY_LISTING_LEAD = "Only a second empty listing"
BLOCKED_ROW_LEAD = "Each blocked row"
# The leads of PR step 6's conditions: GitHub's piece ends where the GitLab sentence of the same sub-bullet opens.
PR_STEP_6_LEADS = (
    GITHUB_LEAD,
    GITLAB_LEAD,
    EACH_WAIT_LEAD,
    FAILED_JOB_LEAD,
    OTHER_RUN_LEAD,
    EMPTY_LISTING_LEAD,
    BLOCKED_ROW_LEAD,
)
# AC-5.3: each listed run is awaited, not one of them.
EACH_RUN_AWAITED = "each run awaited"
GITHUB_WAIT = ("ci runs --sha <full SHA>", EACH_RUN_AWAITED, "wait-run <id> --timeout-seconds 540")
GITLAB_WAIT = (
    "mr checks <iid>",
    "newest pipeline of each ref",
    "pipeline wait <id> --timeout-seconds 540",
    "leaving out every pipeline",
)
GITHUB_VERBS = ("ci runs", "wait-run")
GITLAB_VERBS = ("mr checks", "pipeline wait")
EXIT_11 = "exits 11"
EXIT_10 = "exits 10"
PUSHED_ONCE = "pushed once"
RE_ISSUED = ("is re-issued", f"while it {EXIT_11}")
FIXED_AS_A_RED_RUN = ("failed job", "ci grep", "--failed-only", "is fixed", "red run", PUSHED_ONCE)
BLOCKED_ROW_LINE = (work.AWAITING_USER, "naming the pull request")
RE_ISSUED_OTHERS = (EXIT_10, PUSHED_ONCE, CI_RUN_ROW, NO_RUN_ROW)
FIXED_OTHERS = (EXIT_11, CI_RUN_ROW, NO_RUN_ROW)
OTHER_RUN_OTHERS = (NO_RUN_ROW, PUSHED_ONCE)
EMPTY_LISTING_OTHERS = (CI_RUN_ROW, PUSHED_ONCE)

# KT10: the end state, and none of the landing.
SECTION_END_STATE_PHRASES = (
    work.END_STATE,
    MAINTAINERS,
    work.PHASE_DONE,
    work.STATUS_COMPLETED,
    "approve-pr",
    "merge-pr",
    "enqueue-pr",
    "record-landing",
    "check-handoff",
    "neither delivery setting",
    "pre-push hook",
    "#179",
    "sibling branch",
    "does not hold the push",
)
SECTION_NOT_RUN_CLAUSES = (
    work.LOOP_CLAUSE,
    ("PR step 5", "not run"),
    ("QUEUE", "HAND_OFF", "MERGE_CLEANUP", "RESOLVE", "not run"),
)
GITLAB_OPEN = "!<iid> open"
STEP_6_ROWS = (
    "kept for open PR #<n>",
    "kept: disclosure stop, no pull request",
    "kept: escalated, no pull request",
)
RESUME_CLAUSE = ("no re-claim", "enqueue", "MERGE_CLEANUP")
LOCAL_LOCK_AND_END_STATE = (LOCAL_LOCK, work.END_STATE)
DESCRIPTION_PHRASES = (
    work.NO_COMMIT_INSTALL,
    "writes nothing to the tracker",
    "open pull request with the target's CI green",
)

# KT11: the committed `/goal` condition, and the no-commit clause its sentence adds (design C5, DL-016).
COMMITTED_GOAL = "/goal continue to work until the current issue is implemented and closed"
NO_COMMIT_GOAL_CLAUSE = (work.NO_COMMIT_INSTALL, work.END_STATE)

# KT12: Rule 8's PART 8A row (design C3) and the shipped descriptor's write path.
PART_8A_STEP = (
    "PART 8A: `.kiro/agents/`, `.kiro/specs/_workflow/phases/`, `.kiro/docs/`, `.kiro/hooks-bin/`, `.kiro/prompts/`"
)
UNTRACKED_ONLY = "untracked only"
# The entry as the descriptor's JSON source writes it, and as its parsed value holds it.
GITIGNORE_ENTRY_AS_WRITTEN = r"\\.gitignore"
GITIGNORE_WRITE_PATH = r"\.gitignore"
DESCRIPTOR_CLAUSE = (
    "issue-work-orchestrator.json",
    "without",
    "toolsSettings.write.allowedPaths",
    GITIGNORE_ENTRY_AS_WRITTEN,
)

# KT13: the rows of design § Testing strategy "End to end", its collection and the job's command.
E2E_DIRECTORY = ROOT / "test" / "e2e_installer"
E2E_CHECK = E2E_DIRECTORY / "e2e_kiro_worktree_install.py"
E2E_CONFIG = E2E_DIRECTORY / "pytest.ini"
E2E_ROWS = (
    "test_the_launcher_exits_0_before_the_step",
    "test_the_kiro_form_places_a_clean_install",
    "test_the_worktree_dispatcher_blocks_a_bypass",
    "test_a_plain_remove_takes_the_install_and_leaves_the_main_one",
)
PYTEST_SECTION = "pytest"
PYTHON_FILES_OPTION = "python_files"
E2E_JOB_COMMAND = "python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts="

# KT14: the phrases only the no-commit install states, each keyed to the mode.
MODE_PHRASES = (STEP_NAME, work.END_STATE, work.LOCAL_LOCK_ONLY, work.EXCLUDE_COMMAND)


def _code_spans(*, text: str) -> list[str]:
    """The code spans of the markdown ``text``, each folded, in their order."""
    return [work._folded(text=match.group(CODE_GROUP)) for match in CODE_SPAN_RE.finditer(string=text)]


def _opening_re(*, lead: str) -> re.Pattern[str]:
    """A plain sentence that opens with ``lead``, a bullet's mark aside, case ignored."""
    return re.compile(pattern=PIECE_HEAD + work._phrase_re(phrase=lead).pattern, flags=re.IGNORECASE)


def _piece_end(*, sentences: list[str], begin: int, stops: tuple[re.Pattern[str], ...]) -> int:
    """The index of the first of ``sentences`` after ``begin`` that one of ``stops`` matches at its opening, else
    their count."""
    for index in range(begin + 1, len(sentences)):
        if any(stop.match(string=sentences[index]) is not None for stop in stops):
            return index
    return len(sentences)


def _pieces(*, text: str, lead: str, stops: tuple[str, ...]) -> list[str]:
    """The pieces of ``text`` that open with ``lead``, in plain form: each runs from a prose sentence that opens with
    ``lead``, a bullet's mark aside, to the end of that sentence's sub-bullet (a bullet or a paragraph, as
    ``work._units`` bounds one), cut short before the first later sentence of the sub-bullet that opens with one of
    ``stops``."""
    opening = _opening_re(lead=lead)
    stopping = tuple(_opening_re(lead=stop) for stop in stops)
    pieces = []
    for sub_bullet in work.BLOCK_BOUNDARY_RE.split(string=work._prose(text=text)):
        sentences = work._sentences(text=sub_bullet)
        for begin, sentence in enumerate(sentences):
            if opening.match(string=sentence) is not None:
                end = _piece_end(sentences=sentences, begin=begin, stops=stopping)
                pieces.append(work.BLANK.join(sentences[begin:end]))
    return pieces


@functools.lru_cache(maxsize=1)
def _worktree_add_pattern() -> re.Pattern[str]:
    """``gate_claim.WORKTREE_ADD_RE`` from ``src/hooks/gate_claim.py``, loaded by path with ``src/hooks/`` first on
    ``sys.path`` for its ``import hooklib``; ``sys.path`` and the ``hooklib`` entry of ``sys.modules`` are restored
    after, so a library another test imported is neither used here nor replaced."""
    saved_path = list(sys.path)
    saved_library = sys.modules.pop(LIBRARY_IMPORT_NAME, None)
    sys.path.insert(0, str(HOOKS_SOURCE))
    try:
        gate = _load_by_path(path=GATE_PATH, name=GATE_MODULE, register=True)
    finally:
        for name in (LIBRARY_IMPORT_NAME, GATE_MODULE):
            sys.modules.pop(name, None)
        if saved_library is not None:
            sys.modules[LIBRARY_IMPORT_NAME] = saved_library
        sys.path[:] = saved_path
    assert hasattr(gate, NAME_WORKTREE_ADD_RE), f"gate_claim defines no {NAME_WORKTREE_ADD_RE}"
    pattern = getattr(gate, NAME_WORKTREE_ADD_RE)
    assert isinstance(pattern, re.Pattern), f"gate_claim.{NAME_WORKTREE_ADD_RE} is no compiled pattern: {pattern!r}"
    return pattern


def _descriptor() -> dict[str, Any]:
    """The shipped descriptor, read with ``json``."""
    descriptor = json.loads(s=work._read(path=ROOT / KIRO_DESCRIPTOR))
    assert isinstance(descriptor, dict), f"{KIRO_DESCRIPTOR} holds no JSON object"
    return descriptor


def _allowed_write_paths() -> list[Any]:
    """The shipped descriptor's ``toolsSettings.write.allowedPaths``."""
    node: Any = _descriptor()
    for key in ALLOWED_PATHS_KEYS:
        assert isinstance(node, dict) and key in node, (
            f"{KIRO_DESCRIPTOR} holds no {KEY_SEPARATOR.join(ALLOWED_PATHS_KEYS)}"
        )
        node = node[key]
    assert isinstance(node, list), f"{KIRO_DESCRIPTOR} {KEY_SEPARATOR.join(ALLOWED_PATHS_KEYS)} is no list: {node!r}"
    return node


@dataclass(frozen=True)
class WholeFile:
    """A whole text file, read as a section of itself."""

    path: str

    @property
    def where(self) -> str:
        return self.path

    def found(self) -> str:
        return str(work._read(path=ROOT / self.path))


@dataclass(frozen=True)
class DescriptorField:
    """A text field of the shipped descriptor, read with ``json`` and cut as a section is."""

    path: str
    field: str

    @property
    def where(self) -> str:
        return f"{self.path} {self.field}"

    def found(self) -> str:
        text = _descriptor().get(self.field)
        assert isinstance(text, str) and text.strip(), f"{self.where} holds no text"
        return text


@dataclass(frozen=True)
class Pin:
    """One site of a KT row: the phrases its section holds, each group of ``together`` that one sentence of it holds
    in its order, and the phrases ``ordered`` the section holds in their order. ``Row`` reads the phrases and each
    group, so the section is found, and fails naming its start, before any phrase is read."""

    section: Any
    phrases: tuple[str, ...] = ()
    together: tuple[tuple[str, ...], ...] = ()
    ordered: tuple[str, ...] = ()
    label: str = ""

    @property
    def where(self) -> str:
        return f"{self.section.where}: {self.label}" if self.label else str(self.section.where)

    def gaps(self) -> list[str]:
        rows = (
            work.Row(section=self.section, phrases=self.phrases),
            *(work.Row(section=self.section, phrases=(), together=group) for group in self.together),
        )
        gaps = [gap for row in rows for gap in row.gaps()]
        if self.ordered and not work._in_order(text=work._plain(text=self.section.found()), phrases=self.ordered):
            gaps.append(f"does not say {self.ordered} in their order")
        return gaps


@dataclass(frozen=True)
class ClaimGateSite:
    """A creation passage as the claim gate sees it: ``gate_claim.WORKTREE_ADD_RE`` matches every code span that
    opens with ``git worktree add`` and no code span that holds the step's command, and no span holds both (UB-4)."""

    section: Any
    label: str

    @property
    def where(self) -> str:
        return f"{self.section.where}: {self.label}"

    def gaps(self) -> list[str]:
        spans = _code_spans(text=self.section.found())
        pattern = _worktree_add_pattern()
        adds = [span for span in spans if span.startswith(WORKTREE_ADD_OPENING)]
        steps = [span for span in spans if STEP_VERB in span]
        gaps = [] if adds else [f"names no command that opens with {WORKTREE_ADD_OPENING!r}"]
        gaps += [
            f"the gate's pattern {pattern.pattern!r} does not match {span!r}"
            for span in adds
            if pattern.search(string=span) is None
        ]
        gaps += [f"{span!r} runs the step inside the worktree add's command" for span in adds if STEP_VERB in span]
        if not steps:
            gaps.append(f"names no step command (a code span holding {STEP_VERB!r})")
        gaps += [
            f"the gate's pattern matches the step's command {span!r}"
            for span in steps
            if pattern.search(string=span) is not None
        ]
        return gaps


@dataclass(frozen=True)
class GoalSite:
    """A text naming Kiro's ``/goal`` loop: exactly one sentence holds the committed condition, and that sentence
    also holds the no-commit install, then the end state (design C5, DL-016)."""

    section: Any

    @property
    def where(self) -> str:
        return str(self.section.where)

    def gaps(self) -> list[str]:
        holding = [
            unit for unit in work._units(text=self.section.found()) if work._holds(text=unit, phrase=COMMITTED_GOAL)
        ]
        if len(holding) != 1:
            return [f"{len(holding)} sentences hold {COMMITTED_GOAL!r}, expected exactly one"]
        if work._in_order(text=holding[0], phrases=NO_COMMIT_GOAL_CLAUSE):
            return []
        return [f"its sentence {holding[0]!r} does not hold {NO_COMMIT_GOAL_CLAUSE} in their order"]


@dataclass(frozen=True)
class ConditionSite:
    """One condition of a step and its own outcome: exactly one prose sentence of the step opens with ``lead``, and
    its piece, from that sentence to the end of its sub-bullet or to the first later sentence of the sub-bullet that
    opens with one of ``stops``, the leads of the step's conditions, holds ``outcome`` in its order and none of
    ``others``, the outcomes the step gives its other conditions."""

    section: Any
    lead: str
    stops: tuple[str, ...]
    outcome: tuple[str, ...]
    others: tuple[str, ...] = ()

    @property
    def where(self) -> str:
        return f"{self.section.where} {work._plain(text=self.lead)!r}"

    def gaps(self) -> list[str]:
        pieces = _pieces(text=self.section.found(), lead=self.lead, stops=self.stops)
        if len(pieces) != 1:
            return [f"{len(pieces)} sentences open with {work._plain(text=self.lead)!r}, expected exactly one"]
        piece = pieces[0]
        gaps = []
        if not work._in_order(text=piece, phrases=self.outcome):
            gaps.append(f"its sub-bullet piece {piece!r} does not hold its outcome {self.outcome} in their order")
        gaps.extend(
            f"its sub-bullet piece {piece!r} holds {phrase!r}, the outcome of another condition"
            for phrase in self.others
            if work._holds(text=piece, phrase=phrase)
        )
        return gaps


@dataclass(frozen=True)
class KeyedText:
    """A Kiro work text as KT14 reads it: its section, less each part ``outside`` that states the no-commit mode
    whole; every prose sentence naming one of ``MODE_PHRASES`` also names ``no-commit``."""

    section: Any
    outside: tuple[Any, ...] = ()

    @property
    def where(self) -> str:
        return str(self.section.where)

    def text(self) -> str:
        text = str(self.section.found())
        for part in self.outside:
            found = part.found()
            count = text.count(found)
            assert count == 1, f"{part.where} occurs {count} times in {self.where}, expected exactly once"
            text = text.replace(found, work.PARAGRAPH_BREAK)
        return text

    def gaps(self) -> list[str]:
        gaps = []
        for unit in work._units(text=self.text()):
            named = [phrase for phrase in MODE_PHRASES if work._holds(text=unit, phrase=phrase)]
            if named and not work._holds(text=unit, phrase=work.NO_COMMIT):
                gaps.append(f"{self.where}: {unit!r} names {named} and not {work.NO_COMMIT!r}")
        return gaps


def _assert_site(*, site: Any, criteria: str, claim: str) -> None:
    gaps = site.gaps()
    assert not gaps, f"{criteria}: {site.where} {claim}:\n" + LINE_FEED.join(gaps)


# --- The sections -----------------------------------------------------------------------------------------------------


def _orchestrator(*, label: str, cuts: tuple[Any, ...]) -> Any:
    return work.Section(path=KIRO_ORCHESTRATOR, label=label, cuts=cuts)


def _close_session(*, label: str, cuts: tuple[Any, ...]) -> Any:
    return work.Section(path=KIRO_CLOSE_SESSION, label=label, cuts=cuts)


def _setup(*, label: str, cuts: tuple[Any, ...]) -> Any:
    return work.Section(path=SETUP_KIRO, label=label, cuts=cuts)


# The orchestrator (design C2).
KIRO_SECTION = _orchestrator(label="The no-commit install", cuts=work.ORCHESTRATOR_SECTION.cuts)
KIRO_PR_STEP_3 = _orchestrator(
    label="The no-commit install PR step 3",
    cuts=(*KIRO_SECTION.cuts, work.Cut(start=PR_STEP_3_BULLET, end=TOP_BULLET_END_RE)),
)
KIRO_PR_STEP_6 = _orchestrator(
    label="The no-commit install PR step 6",
    cuts=(*KIRO_SECTION.cuts, work.Cut(start=PR_STEP_6_BULLET, end=TOP_BULLET_END_RE)),
)
D3_SECTION = _orchestrator(
    label="D3",
    cuts=(work.Cut(start=work.DISCOVERY_HEADING, end=work.OUTER_LOOP_END_RE), work.Cut(start=D3_ITEM, end=D4_END_RE)),
)
PREPARE_STEP_2_SECTION = _orchestrator(
    label="PREPARE step 2",
    cuts=(work.Cut(start=PREPARE_HEADING, end=H1_TO_H2_END_RE), work.Cut(start=PREPARE_STEP_2, end=STEP_ITEM_END_RE)),
)
MERGE_CLEANUP_STEP_2_SECTION = _orchestrator(
    label="MERGE_CLEANUP step 2",
    cuts=(
        work.Cut(start=MERGE_CLEANUP_HEADING, end=H1_TO_H2_END_RE),
        work.Cut(start=MERGE_CLEANUP_STEP_2, end=STEP_ITEM_END_RE),
    ),
)
SESSION_VERDICT_CUT = work.Cut(start=work.SESSION_VERDICT_HEADING, end=work.H1_END_RE)
VERDICT_NOW = _orchestrator(
    label="The SESSION verdict Now", cuts=(SESSION_VERDICT_CUT, work.Cut(start=NOW_BULLET, end=TOP_BULLET_END_RE))
)
VERDICT_NEXT = _orchestrator(
    label="The SESSION verdict Next", cuts=(SESSION_VERDICT_CUT, work.Cut(start=NEXT_BULLET, end=TOP_BULLET_END_RE))
)
VERDICT_HEAD = _orchestrator(
    label="The SESSION verdict head", cuts=(SESSION_VERDICT_CUT, work.Cut(start=HEAD_BULLET, end=TOP_BULLET_END_RE))
)
VERDICT_PR = _orchestrator(
    label="The SESSION verdict PR", cuts=(SESSION_VERDICT_CUT, work.Cut(start=PR_BULLET, end=TOP_BULLET_END_RE))
)

# auto-work (design C4).
NON_NEGOTIABLES_CUT = work.Cut(start=work.NON_NEGOTIABLES_HEADING, end=work.H1_END_RE)
EXITS_CUT = work.Cut(start=work.WHEN_YOU_MAY_STOP_HEADING, end=work.H1_END_RE)
AUTO_WORK_NON_NEGOTIABLE_3 = work.Section(
    path=KIRO_AUTO_WORK,
    label="non-negotiable 3",
    cuts=(NON_NEGOTIABLES_CUT, work.Cut(start=work.NON_NEGOTIABLE_3, end=work.NUMBERED_ITEM_END_RE)),
)
AUTO_WORK_NON_NEGOTIABLE_5 = work.Section(
    path=KIRO_AUTO_WORK,
    label="non-negotiable 5",
    cuts=(NON_NEGOTIABLES_CUT, work.Cut(start=NON_NEGOTIABLE_5, end=work.NUMBERED_ITEM_END_RE)),
)
AUTO_WORK_SPEC_BULLET = work.Section(
    path=KIRO_AUTO_WORK,
    label="spec bullet",
    cuts=(work.Cut(start=RESEARCH_HEADING, end=work.H1_END_RE), work.Cut(start=SPEC_BULLET, end=TOP_BULLET_END_RE)),
)
AUTO_WORK_LIVE_UPDATES = work.Section(
    path=KIRO_AUTO_WORK,
    label="Keep issue N itself updated live",
    cuts=(
        work.Cut(start=work.COMPACTION_HEADING, end=work.H1_END_RE),
        work.Cut(start=work.LIVE_UPDATES_BULLET, end=TOP_BULLET_END_RE),
    ),
)
AUTO_WORK_EXIT_1 = work.Section(
    path=KIRO_AUTO_WORK,
    label="exit 1",
    cuts=(EXITS_CUT, work.Cut(start=DONE_ITEM, end=work.NUMBERED_ITEM_END_RE)),
)
AUTO_WORK_EXIT_2 = work.Section(
    path=KIRO_AUTO_WORK,
    label="exit 2",
    cuts=(EXITS_CUT, work.Cut(start=work.ESCALATION_ITEM, end=work.NUMBERED_ITEM_END_RE)),
)

# continue-work (design C5).
CONTINUE_WORK_STEP_2 = work.Section(
    path=KIRO_CONTINUE_WORK,
    label="Step 2",
    cuts=(work.Cut(start=KIRO_RECONCILE_STEP_2, end=work.NUMBERED_ITEM_END_RE),),
)
CONTINUE_WORK_STEP_4 = work.Section(
    path=KIRO_CONTINUE_WORK, label="Step 4", cuts=(work.Cut(start=RESUME_STEP_4, end=RESUME_STEP_END_RE),)
)
CONTINUE_WORK_DONE = work.Section(
    path=KIRO_CONTINUE_WORK, label="definition of done", cuts=work.CONTINUE_WORK_DONE.cuts
)
CONTINUE_WORK_GOAL = work.Section(
    path=KIRO_CONTINUE_WORK,
    label="/goal paragraph",
    cuts=(work.Cut(start=GOAL_PARAGRAPH, end=work.PARAGRAPH_END_RE),),
)

# close-session (design C6).
CLOSE_SESSION_BLOCK = _close_session(label="no-commit block", cuts=work.CLOSE_SESSION_BLOCK_CUTS)


def _block_step(*, start: str) -> Any:
    """The bullet of the close-session block that opens with ``start``, its sub-bullets kept."""
    return _close_session(
        label=f"no-commit block {start.removeprefix(BULLET_MARK)}",
        cuts=(*work.CLOSE_SESSION_BLOCK_CUTS, work.Cut(start=start, end=TOP_BULLET_END_RE)),
    )


BLOCK_STEP_1 = _block_step(start=BLOCK_STEP_1_BULLET)
BLOCK_STEP_2 = _block_step(start=BLOCK_STEP_2_BULLET)
BLOCK_STEP_3 = _block_step(start=work.CLOSE_SESSION_STEP_3)
BLOCK_STEP_4 = _block_step(start=work.CLOSE_SESSION_STEP_4)
BLOCK_STEP_6 = _block_step(start=work.CLOSE_SESSION_STEP_6)
BLOCK_STEP_7 = _block_step(start=BLOCK_STEP_7_BULLET)
CLOSE_SESSION_STEP_6 = _close_session(
    label="Step 6", cuts=(work.Cut(start=KIRO_CLOSE_SESSION_STEP_6, end=work.BOLD_LEAD_END_RE),)
)
CLOSE_SESSION_ISSUES_GRAMMAR = _close_session(label="Issues grammar", cuts=work.CLOSE_SESSION_ISSUES_GRAMMAR.cuts)

# setup-kiro (design C7).
PART_8_29_CUT = work.Cut(start=PART_8_29, end=PART_8_END_RE)
PART_8_30_CUT = work.Cut(start=PART_8_30, end=PART_8_END_RE)
PART_8_32_CUT = work.Cut(start=PART_8_32, end=PART_8_END_RE)
STEERING_CUT = work.Cut(start=STEERING_FENCE, end=FENCE_CLOSE_RE)
COMMIT_PARAGRAPH_SECTION = _setup(
    label="8.29 COMMIT paragraph", cuts=(PART_8_29_CUT, work.Cut(start=COMMIT_PARAGRAPH, end=work.PARAGRAPH_END_RE))
)
WORKTREE_BULLET_SECTION = _setup(
    label="8.29 worktree bullet", cuts=(PART_8_29_CUT, work.Cut(start=WORKTREE_BULLET, end=TOP_BULLET_END_RE))
)
BEST_EFFORT_SECTION = _setup(
    label="8.30 Best-effort paragraph",
    cuts=(PART_8_30_CUT, work.Cut(start=BEST_EFFORT_PARAGRAPH, end=work.PARAGRAPH_END_RE)),
)
ROUTE_FILING_SECTION = _setup(
    label="8.32 after Route every filing",
    cuts=(PART_8_32_CUT, work.Cut(start=ROUTE_EVERY_FILING, end=PROVENANCE_END_RE)),
)
STEERING_8_29 = _setup(label="8.29 steering file", cuts=(PART_8_29_CUT, STEERING_CUT))
STEERING_8_30 = _setup(label="8.30 steering file", cuts=(PART_8_30_CUT, STEERING_CUT))
STEERING_8_32 = _setup(label="8.32 steering file", cuts=(PART_8_32_CUT, STEERING_CUT))
PART_8A_5_CUT = work.Cut(start=PART_8A_5, end=SUBSECTION_END_RE)
CONTINUE_WORK_PARAGRAPH_SECTION = _setup(
    label="8A.5 @continue-work paragraph",
    cuts=(PART_8A_5_CUT, work.Cut(start=CONTINUE_WORK_PARAGRAPH, end=work.PARAGRAPH_END_RE)),
)
AUTO_WORK_PARAGRAPH_SECTION = _setup(
    label="8A.5 @auto-work paragraph",
    cuts=(PART_8A_5_CUT, work.Cut(start=AUTO_WORK_PARAGRAPH, end=work.PARAGRAPH_END_RE)),
)
PART_9_4A_CUT = work.Cut(start=PART_9_4A, end=H1_TO_H4_END_RE)
PART_9_4C_CUT = work.Cut(start=PART_9_4C, end=H1_TO_H4_END_RE)
HOOK_9_4A = _setup(label="9.4a", cuts=(PART_9_4A_CUT,))
HOOK_9_4C = _setup(label="9.4c", cuts=(PART_9_4C_CUT,))
HOOK_9_4A_DESCRIPTION = _setup(
    label="9.4a description", cuts=(PART_9_4A_CUT, work.Cut(start=DESCRIPTION_FIELD, end=HOOK_FIELD_END_RE))
)
HOOK_9_4A_PROMPT = _setup(
    label="9.4a prompt", cuts=(PART_9_4A_CUT, work.Cut(start=PROMPT_FIELD, end=HOOK_FIELD_END_RE))
)
HOOK_9_4C_PROMPT = _setup(
    label="9.4c prompt", cuts=(PART_9_4C_CUT, work.Cut(start=PROMPT_FIELD, end=HOOK_FIELD_END_RE))
)

# The descriptor (design C3).
DESCRIPTOR_DESCRIPTION = DescriptorField(path=KIRO_DESCRIPTOR, field=FIELD_DESCRIPTION)


# --- KT1: no tracker write --------------------------------------------------------------------------------------------

KT1_PINS = (
    Pin(section=KIRO_SECTION, phrases=SECTION_LOCAL_RECORD_PHRASES),
    Pin(section=D3_SECTION, phrases=D3_PHRASES),
    Pin(section=AUTO_WORK_LIVE_UPDATES, phrases=(work.QA_LOG,)),
    Pin(section=AUTO_WORK_EXIT_2, phrases=(work.QA_LOG,)),
    Pin(section=CONTINUE_WORK_STEP_2, phrases=(work.NO_FILE_COMMAND,)),
    Pin(section=BLOCK_STEP_3, phrases=(work.NO_FILE_COMMAND,)),
    Pin(section=BLOCK_STEP_2, phrases=(STEP_2_ROW,)),
    Pin(section=BLOCK_STEP_7, phrases=(STEP_7_ROW,)),
    Pin(section=BEST_EFFORT_SECTION, phrases=TRACKER_STEERING_PHRASES),
    Pin(section=ROUTE_FILING_SECTION, phrases=FILING_STEERING_PHRASES),
)


@pytest.mark.parametrize(argnames="pin", argvalues=KT1_PINS, ids=work._ids(rows=KT1_PINS))
def test_a_kiro_no_commit_text_writes_nothing_to_the_tracker(pin: Pin) -> None:
    _assert_site(site=pin, criteria=KT1_CRITERIA, claim="does not keep the no-commit install off the tracker")


# --- KT2: the claim is the local lock ---------------------------------------------------------------------------------

KT2_PINS = (
    Pin(section=KIRO_SECTION, together=(LOCAL_CLAIM_CLAUSE,)),
    Pin(section=AUTO_WORK_NON_NEGOTIABLE_3, together=(LOCAL_CLAIM_CLAUSE,)),
)


@pytest.mark.parametrize(argnames="pin", argvalues=KT2_PINS, ids=work._ids(rows=KT2_PINS))
def test_a_kiro_no_commit_claim_is_the_local_lock(pin: Pin) -> None:
    _assert_site(site=pin, criteria=KT2_CRITERIA, claim="does not make the local lock the only claim")


# --- KT3: the spec stays out of the commits ---------------------------------------------------------------------------

KT3_PINS = (
    Pin(section=KIRO_SECTION, phrases=SECTION_SPEC_PHRASES),
    Pin(section=AUTO_WORK_SPEC_BULLET, phrases=SPEC_BULLET_PHRASES),
)


@pytest.mark.parametrize(argnames="pin", argvalues=KT3_PINS, ids=work._ids(rows=KT3_PINS))
def test_a_kiro_no_commit_text_keeps_the_spec_out_of_the_commits(pin: Pin) -> None:
    _assert_site(
        site=pin, criteria=KT3_CRITERIA, claim="does not keep the spec and the hidden files out of the commits"
    )


# --- KT4: the exclude entry is the remedy -----------------------------------------------------------------------------

KT4_PINS = (
    Pin(section=COMMIT_PARAGRAPH_SECTION, together=(work.WHAT_TO_COMMIT_PHRASES,)),
    Pin(section=BLOCK_STEP_4, phrases=(work.EXCLUDE_COMMAND,)),
)


@pytest.mark.parametrize(argnames="pin", argvalues=KT4_PINS, ids=work._ids(rows=KT4_PINS))
def test_a_kiro_no_commit_text_names_the_exclude_remedy(pin: Pin) -> None:
    _assert_site(site=pin, criteria=KT4_CRITERIA, claim="does not name the exclude entry as the remedy")


# --- KT5: the Kiro step right after the worktree add, and the claim gate ----------------------------------------------

KT5_SITES = (
    Pin(section=PREPARE_STEP_2_SECTION, phrases=PREPARE_ORDER, ordered=PREPARE_ORDER, label="in order"),
    Pin(section=PREPARE_STEP_2_SECTION, together=(NO_COMMIT_STEP_CLAUSE,), label="no-commit runs the step"),
    Pin(section=PREPARE_STEP_2_SECTION, together=(NO_STEP_CLAUSE,), label="committed or not-installed runs none"),
    Pin(section=PREPARE_STEP_2_SECTION, phrases=FAILURE_PATH, label="the failure path"),
    ClaimGateSite(section=PREPARE_STEP_2_SECTION, label="the claim gate"),
)


@pytest.mark.parametrize(argnames="site", argvalues=KT5_SITES, ids=work._ids(rows=KT5_SITES))
def test_the_kiro_step_comes_right_after_the_worktree_add(site: Any) -> None:
    _assert_site(site=site, criteria=KT5_CRITERIA, claim="does not run the Kiro step as design C2 states it")


# --- KT6: a teardown names the carried install ------------------------------------------------------------------------

KT6_PINS = (
    Pin(section=MERGE_CLEANUP_STEP_2_SECTION, phrases=(PLAIN_REMOVE,), together=(CARRIED_CLAUSE,)),
    Pin(section=CLOSE_SESSION_STEP_6, phrases=(PLAIN_REMOVE,), together=(CARRIED_CLAUSE,)),
)


@pytest.mark.parametrize(argnames="pin", argvalues=KT6_PINS, ids=work._ids(rows=KT6_PINS))
def test_a_kiro_teardown_names_the_carried_install(pin: Pin) -> None:
    _assert_site(site=pin, criteria=KT6_CRITERIA, claim="does not keep its removal out of the no-commit mode")


# --- KT7: the close-out keeps the worktree ----------------------------------------------------------------------------

KT7_PINS = (
    Pin(section=KIRO_SECTION, phrases=CLOSE_OUT_STOPS, together=(KEPT_CLAUSE, FAILURE_PATH_CLAUSE)),
    Pin(section=AUTO_WORK_NON_NEGOTIABLE_5, together=(KEPT_CLAUSE, FAILURE_PATH_CLAUSE)),
    Pin(section=AUTO_WORK_EXIT_2, together=(KEPT_CLAUSE,)),
    Pin(section=CLOSE_SESSION_BLOCK, together=(KEPT_CLAUSE,)),
    Pin(section=WORKTREE_BULLET_SECTION, phrases=CLOSE_OUT_STOPS, together=(KEPT_CLAUSE, FAILURE_PATH_CLAUSE)),
    Pin(section=HOOK_9_4C_PROMPT, together=(KEPT_CLAUSE,)),
)


@pytest.mark.parametrize(argnames="pin", argvalues=KT7_PINS, ids=work._ids(rows=KT7_PINS))
def test_a_kiro_no_commit_close_out_keeps_the_worktree(pin: Pin) -> None:
    _assert_site(site=pin, criteria=KT7_CRITERIA, claim="does not keep what a no-commit close-out keeps")


# --- KT8: no push without a disclosure answer -------------------------------------------------------------------------


def _pr_step_3(*, lead: str, outcome: tuple[str, ...], others: tuple[str, ...] = ()) -> ConditionSite:
    """The condition of PR step 3 that opens with ``lead``, its piece ending where another answer's opens."""
    return ConditionSite(section=KIRO_PR_STEP_3, lead=lead, stops=PR_STEP_3_LEADS, outcome=outcome, others=others)


KT8_SITES = (
    Pin(section=KIRO_SECTION, phrases=DISCLOSURE_PHRASES, together=DISCLOSURE_CLAUSES),
    _pr_step_3(lead=PR_STEP_3_LEAD, outcome=FIRST_PUSH_AFTER_THE_ANSWER),
    _pr_step_3(lead=NOT_REQUIRED_LEAD, outcome=PUSHED, others=NOT_REQUIRED_OTHERS),
    _pr_step_3(lead=REQUIRED_LEAD, outcome=REQUIRED_OUTCOME, others=REQUIRED_OTHERS),
    _pr_step_3(lead=UNASKED_LEAD, outcome=UNASKED_OUTCOME, others=UNASKED_OTHERS),
    _pr_step_3(lead=ANY_OTHER_EXIT_LEAD, outcome=OTHER_EXIT_OUTCOME, others=OTHER_EXIT_OTHERS),
    _pr_step_3(lead=WHATEVER_IT_PRINTS_LEAD, outcome=(work.NO_SET_COMMAND,)),
)


@pytest.mark.parametrize(argnames="site", argvalues=KT8_SITES, ids=work._ids(rows=KT8_SITES))
def test_a_kiro_no_commit_text_stops_before_the_push_without_a_disclosure(site: Any) -> None:
    _assert_site(site=site, criteria=KT8_CRITERIA, claim="does not stop before the push as design C2 does")


# --- KT9: every run of the head awaited -------------------------------------------------------------------------------


def _pr_step_6(*, lead: str, outcome: tuple[str, ...], others: tuple[str, ...] = ()) -> ConditionSite:
    """The condition of PR step 6 that opens with ``lead``, its piece ending where another condition's opens."""
    return ConditionSite(section=KIRO_PR_STEP_6, lead=lead, stops=PR_STEP_6_LEADS, outcome=outcome, others=others)


KT9_SITES = (
    Pin(section=KIRO_SECTION, phrases=CI_WAIT_PHRASES),
    _pr_step_6(lead=GITHUB_LEAD, outcome=GITHUB_WAIT, others=GITLAB_VERBS),
    _pr_step_6(lead=GITLAB_LEAD, outcome=GITLAB_WAIT, others=GITHUB_VERBS),
    _pr_step_6(lead=EACH_WAIT_LEAD, outcome=RE_ISSUED, others=RE_ISSUED_OTHERS),
    _pr_step_6(lead=FAILED_JOB_LEAD, outcome=FIXED_AS_A_RED_RUN, others=FIXED_OTHERS),
    _pr_step_6(lead=OTHER_RUN_LEAD, outcome=(CI_RUN_ROW,), others=OTHER_RUN_OTHERS),
    _pr_step_6(lead=EMPTY_LISTING_LEAD, outcome=(NO_RUN_ROW,), others=EMPTY_LISTING_OTHERS),
    _pr_step_6(lead=BLOCKED_ROW_LEAD, outcome=BLOCKED_ROW_LINE),
)


@pytest.mark.parametrize(argnames="site", argvalues=KT9_SITES, ids=work._ids(rows=KT9_SITES))
def test_a_kiro_no_commit_text_awaits_every_run_of_the_head(site: Any) -> None:
    _assert_site(site=site, criteria=KT9_CRITERIA, claim="does not await every run of the head")


# --- KT10: the end state ----------------------------------------------------------------------------------------------

KT10_PINS = (
    Pin(section=KIRO_SECTION, phrases=SECTION_END_STATE_PHRASES, together=SECTION_NOT_RUN_CLAUSES),
    Pin(section=VERDICT_NOW, phrases=(work.END_STATE,)),
    Pin(section=VERDICT_NEXT, phrases=(MAINTAINERS,)),
    Pin(section=VERDICT_HEAD, phrases=(work.END_STATE,)),
    Pin(section=VERDICT_PR, phrases=(GITLAB_OPEN,)),
    Pin(section=BLOCK_STEP_1, phrases=(work.END_STATE,)),
    Pin(section=CLOSE_SESSION_ISSUES_GRAMMAR, phrases=work.ISSUES_GRAMMAR_PHRASES),
    Pin(section=BLOCK_STEP_6, phrases=STEP_6_ROWS),
    Pin(section=AUTO_WORK_EXIT_1, phrases=(work.END_STATE,)),
    Pin(section=CONTINUE_WORK_STEP_4, together=(RESUME_CLAUSE,)),
    Pin(section=CONTINUE_WORK_DONE, phrases=(work.END_STATE,)),
    Pin(section=AUTO_WORK_PARAGRAPH_SECTION, phrases=LOCAL_LOCK_AND_END_STATE),
    Pin(section=HOOK_9_4A_DESCRIPTION, phrases=LOCAL_LOCK_AND_END_STATE),
    Pin(section=HOOK_9_4A_PROMPT, phrases=LOCAL_LOCK_AND_END_STATE),
    Pin(section=HOOK_9_4C_PROMPT, phrases=(work.END_STATE,)),
    Pin(section=DESCRIPTOR_DESCRIPTION, phrases=DESCRIPTION_PHRASES),
)


@pytest.mark.parametrize(argnames="pin", argvalues=KT10_PINS, ids=work._ids(rows=KT10_PINS))
def test_a_kiro_text_ends_at_the_end_state(pin: Pin) -> None:
    _assert_site(site=pin, criteria=KT10_CRITERIA, claim="does not end a no-commit issue at the end state")


# --- KT11: the /goal sentence names the end state ---------------------------------------------------------------------

KT11_SITES = (GoalSite(section=CONTINUE_WORK_GOAL), GoalSite(section=CONTINUE_WORK_PARAGRAPH_SECTION))


@pytest.mark.parametrize(argnames="site", argvalues=KT11_SITES, ids=work._ids(rows=KT11_SITES))
def test_a_kiro_no_commit_goal_names_the_end_state(site: GoalSite) -> None:
    _assert_site(site=site, criteria=KT11_CRITERIA, claim="does not give the /goal condition its no-commit clause")


# --- KT12: the installed descriptor drops the .gitignore write path ---------------------------------------------------


def test_the_installed_descriptor_drops_the_gitignore_write_path() -> None:
    rows = kiro_texts._rows_for(step=PART_8A_STEP)
    assert len(rows) == 1, (
        f"{KT12_CRITERIA}: {len(rows)} rows of {kiro_texts.RULE_8_SECTION.where}'s table have the step cell "
        f"{work._plain(text=PART_8A_STEP)!r}, expected exactly one"
    )
    step, branch = rows[0]
    gaps = [] if branch.lower().startswith(UNTRACKED_ONLY) else [f"its branch does not start with {UNTRACKED_ONLY!r}"]
    gaps.extend(
        f"its branch does not say {phrase!r}"
        for phrase in DESCRIPTOR_CLAUSE
        if not work._holds(text=branch, phrase=phrase)
    )
    paths = _allowed_write_paths()
    if GITIGNORE_WRITE_PATH not in paths:
        gaps.append(
            f"{KIRO_DESCRIPTOR} {KEY_SEPARATOR.join(ALLOWED_PATHS_KEYS)} {paths} does not hold "
            f"{GITIGNORE_WRITE_PATH!r}, which the committed install keeps"
        )
    assert not gaps, (
        f"{KT12_CRITERIA}: the row {step!r} of {kiro_texts.RULE_8_SECTION.where}'s table has the branch {branch!r}:\n"
        + LINE_FEED.join(gaps)
    )


# --- KT13: the end-to-end check is collected and run by the unchanged job ---------------------------------------------


def test_the_kiro_end_to_end_check_is_collected_with_its_rows() -> None:
    """A guard: the check exists since task 1.2, and the job's command is pinned by its own suite."""
    tree = ast.parse(source=work._read(path=E2E_CHECK))
    defined = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    gaps = [f"{_relative(path=E2E_CHECK)} defines no row {name}" for name in E2E_ROWS if name not in defined]
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(string=work._read(path=E2E_CONFIG))
    patterns = parser.get(section=PYTEST_SECTION, option=PYTHON_FILES_OPTION, fallback="").split()
    if not any(fnmatch.fnmatch(name=E2E_CHECK.name, pat=pattern) for pattern in patterns):
        gaps.append(f"{_relative(path=E2E_CONFIG)} {PYTHON_FILES_OPTION} {patterns} does not collect {E2E_CHECK.name}")
    ci_job = _load_by_path(path=CI_JOB_TEST, name=CI_JOB_MODULE, register=False)
    assert hasattr(ci_job, NAME_E2E_COMMAND), f"{_relative(path=CI_JOB_TEST)} defines no {NAME_E2E_COMMAND}"
    pinned = getattr(ci_job, NAME_E2E_COMMAND)
    if pinned != E2E_JOB_COMMAND:
        gaps.append(f"{_relative(path=CI_JOB_TEST)} pins {pinned!r}, not AC-7.2's {E2E_JOB_COMMAND!r}")
    assert not gaps, f"{KT13_CRITERIA}: the Kiro end-to-end check is not collected as designed:\n" + LINE_FEED.join(
        gaps
    )


# --- KT14: every no-commit phrase is keyed to the mode ----------------------------------------------------------------

KEYED_TEXTS = (
    KeyedText(section=WholeFile(path=KIRO_ORCHESTRATOR), outside=(KIRO_SECTION,)),
    KeyedText(section=WholeFile(path=KIRO_CLOSE_SESSION), outside=(CLOSE_SESSION_BLOCK,)),
    KeyedText(section=DESCRIPTOR_DESCRIPTION),
    KeyedText(section=WholeFile(path=KIRO_AUTO_WORK)),
    KeyedText(section=WholeFile(path=KIRO_CONTINUE_WORK)),
    KeyedText(section=STEERING_8_29),
    KeyedText(section=STEERING_8_30),
    KeyedText(section=STEERING_8_32),
    KeyedText(section=CONTINUE_WORK_PARAGRAPH_SECTION),
    KeyedText(section=AUTO_WORK_PARAGRAPH_SECTION),
    KeyedText(section=HOOK_9_4A),
    KeyedText(section=HOOK_9_4C),
)


def test_a_kiro_no_commit_phrase_is_keyed_to_the_mode() -> None:
    gaps = [gap for keyed in KEYED_TEXTS for gap in keyed.gaps()]
    assert not gaps, (
        f"{KT14_CRITERIA}: a sentence of the Kiro work texts states what only a no-commit install does without naming "
        f"{work.NO_COMMIT!r}, so the committed install would read it too:\n" + LINE_FEED.join(gaps)
    )
