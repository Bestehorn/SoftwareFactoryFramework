# Change: backlog selection skips an issue with an open blocked-by dependency or open sub-issues

Tier: S. Kind: ENHANCEMENT. E2E: not applicable — instruction text only, pinned by
`test/test_selection_dependencies.py`; it takes effect in this repository only after a release carrying it is promoted.

## User Prompts

> /auto-work

Operator, 2026-12-22. The run selected issue #98; its body is the ask (`prompts.md`).

## Ask

SELECT in both clients' `issue-work-orchestrator` discards only in-progress, locked, queued and awaiting-verification
issues and judges dependencies from the issue text, so an issue blocked by an open one, or a tracking parent, can be
selected. Make SELECT read the native edges of the candidates it is about to choose and skip one with an open blocker
or an open sub-issue, and make `/work-issue` Step 1 and the named-issue path of `/auto-work` and `/issues-work` (both
clients) stop on such an issue before any claim. GitLab reads links only: its wrapper has no hierarchy query, and a
GitLab tracking parent stays out by its assignment to the operator, as #89 is (DL-001, DL-002).

## Acceptance criteria

- AC-1: WHEN SELECT has ranked the issues steps 0 and 1 leave, the orchestrator of each client SHALL read through the
  wrapper, in rank order, each candidate's blocked-by dependencies (GitHub `call issues/list-dependencies-blocked-by
  --path issue_number=<n>`; GitLab `call plan#list-all-issue-links --path issue_iid=<iid>`, the links whose
  `link_type` is `is_blocked_by`) and, on GitHub, its sub-issues (`call issues/list-sub-issues --path
  issue_number=<n>`). The first candidate neither AC-2 nor AC-3 skips is issue X; the candidates read up to X are the
  shortlist, and no other issue's edges are read. IF every candidate is skipped, THEN SELECT SHALL go to DONE, and
  `## DONE` in both orchestrators, item 1 of "When you may stop" in both auto-work files and `issues-work.md` `## The
  lifecycle to run` SHALL count a candidate skipped for an open blocker or open sub-issue as not workable.
- AC-2: IF a shortlisted candidate has a blocked-by dependency whose `state` is open (GitHub `open`, GitLab `opened`),
  THEN SELECT SHALL skip it and name the blocker (`#<M>`) in the step's `DL-NNN` entry.
- AC-3: IF a shortlisted candidate has a sub-issue whose `state` is `open`, THEN SELECT SHALL skip it and record it as
  a tracking parent in that entry.
- AC-4: WHEN `/work-issue N` (Step 1), or `/auto-work` or `/issues-work` given an issue number (Claude: `$ARGUMENTS`;
  Kiro `auto-work`: a number the operator names in the invoking message, DL-002), reads an issue with an open
  blocked-by dependency or an open sub-issue, read as AC-1 reads a candidate, it SHALL NOT claim it and SHALL report it
  as a `not started: blocked by #<M>` or `not started: tracking parent` row of the SESSION verdict. `/work-issue` then
  stops with `Phase: ABANDONED` (its Step 0 "EVERY exit" bullet names the stop); `/auto-work` and `/issues-work`
  continue with the rest of the backlog, as the Claude named-issue wording does ("work that one first, then continue
  with the rest of the backlog"). Each orchestrator's "The SESSION verdict" `not started: <why>` list SHALL name both
  reasons; the Kiro sentence states only this rule and adds no work-it-first ordering.
- AC-5: `test/test_selection_dependencies.py` SHALL pin these rules in both orchestrators' `## SELECT` and "The SESSION
  verdict", in `work-issue.md` Step 0's "EVERY exit" bullet and Step 1, in the three named-issue paths and in the stop
  sections AC-1 names.

## Unchanged behaviour

- UB-1: SELECT step 0, step 1's discards, step 2's ranking criteria (the dependencies the issue text states included),
  step 3's lock and step 4's claim SHALL CONTINUE TO read as they do; an issue with no blocked-by dependency and no
  sub-issue, or only closed ones, SHALL CONTINUE TO be selected and claimed as today.
- UB-2: A candidate SELECT passes over SHALL CONTINUE TO get no SESSION verdict row ("Rows": never an issue passed over
  in SELECT); `work-issue.md` Step 1's closed and absent stops SHALL CONTINUE TO read as they do.
- UB-3: On GitLab no hierarchy is read; a tracking parent SHALL CONTINUE TO be kept out by step 1's assignee discard.
- UB-4: No wrapper verb or `call` record SHALL be added and no file `config/toolchain.json` lists SHALL be edited; the
  installed `.claude/` copies change only by promotion.

## Files

`clients/claude/agents/issue-work-orchestrator.md` and `clients/kiro/agents/issue-work-orchestrator.md` (`## SELECT`,
`## DONE`, "The SESSION verdict"); `clients/claude/commands/work-issue.md` (Step 0's "EVERY exit" bullet, `Step 1:
Read issue X fresh from the remote`); `clients/claude/commands/auto-work.md` and `clients/kiro/prompts/auto-work.md`
(the outer-loop paragraph of `# Setup, then the loop`; item 1 of `# When you may stop (the only three exits)`);
`clients/claude/commands/issues-work.md` (`## Scope, and what does NOT let you stop`, `## The lifecycle to run`);
`test/test_selection_dependencies.py` (new).

## Tests

All in `test/test_selection_dependencies.py`, modelled on `test/test_wrapper_verb_instructions.py`: one `Section` per
site (its start marker to the next part of the same level, whitespace folded, phrases matched as tokens) and one
parametrized case per site and phrase, `test_a_site_states_the_dependency_rule`.

- AC-1 to AC-3: each `## SELECT` names `call issues/list-dependencies-blocked-by`, `call issues/list-sub-issues`,
  `call plan#list-all-issue-links`, `is_blocked_by`, `in rank order`, `--path issue_number=`, `--path issue_iid=`,
  `` GitLab `opened` ``, `shortlist`, `no other issue's edges`, `naming the blocker`, `recording it there as a tracking
  parent` and `every candidate is skipped`; each `## DONE`, each auto-work file's item 1 of "When you may stop" and
  `issues-work.md` `## The lifecycle to run` name `open blocker or open sub-issue`.
- AC-4: `work-issue.md` Step 1 names the three `call` records, `--path issue_number=`, `--path issue_iid=`,
  `` GitLab `opened` ``, `not started: blocked by #<M>`, `not started: tracking parent` and `` `Phase: ABANDONED` ``
  (verifier F1–F3, `evidence/REPORT.md`); its Step 0 "EVERY exit" bullet names `"X is blocked or a tracking parent" stop`; the three named-issue paths
  name `not started: blocked by #<M>`, `not started: tracking parent` and `is not claimed and the run continues`, the
  Kiro one also `invoking message`; each "The SESSION verdict" names `blocked by #<M>` and `tracking parent`.
- UB-1 to UB-3: each `## SELECT` still names `dependencies between issues` and `assignee set`; each "The SESSION
  verdict" still names `passed over in SELECT`; Step 1 still names `not started: closed` and `not started: <the
  wrapper's error>`. UB-4:
  `test/test_toolchain_integrity.py`. The existing text tests of these files (`test/test_wrapper_verb_instructions.py`,
  `test/test_session_title.py`, `test/test_release_install_instructions.py`, `test/test_no_ai_attribution_rule.py`)
  run unedited.

## Tasks

Wave 1 (red: T1, then green: T2, one commit).

- [x] T1 TEST: the cases above. Files: `test/test_selection_dependencies.py`. Validates: AC-1 to AC-5, UB-1 to UB-3.
  Red: every AC case fails (no target file names these phrases today); the UB cases pass.
- [x] T2 IMPL: the instruction text. Files: the six `clients/` files of Files. Validates: AC-1 to AC-4, UB-1 to UB-4.

## Residuals

- GitLab's blocking links are a Premium and Ultimate feature ("Blocked items",
  https://docs.gitlab.com/user/work_items/linked_items/) while the Issue links API is Free tier
  (`docs/api-reference/gitlab/rest/plan.md` "Issue links API"): on a Free-tier project no `is_blocked_by` link exists,
  and only the issue text and the assignment guard keep a blocked issue out.
