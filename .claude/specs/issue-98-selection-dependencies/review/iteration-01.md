# Review — issue-98-selection-dependencies — iteration 01 (tier S, combined pass)

Checked and found correct, so no finding: the wrapper records and their path parameters
(`issues/list-dependencies-blocked-by` and `issues/list-sub-issues` take `issue_number`, with `{owner}`/`{repo}`
defaulting to `origin` per `github_api/commands/call.py`; `plan#list-all-issue-links` takes `issue_iid`, with `:id`
defaulting to the configured project per `gitlab_api/commands/call.py`; none is gated); `state` `open`/`opened` and
`link_type` (the upstream "List all issue links" example); the Premium-tier residual; every named section exists
once; no AC phrase occurs in its section today; every UB phrase does; the test model fits.

### B1 — AC-1's DONE route contradicts the unchanged DONE conditions
Severity: B
Location: change.md § AC-1, "IF every candidate is skipped, THEN SELECT SHALL go to DONE, as step 1 does when no
open, unlocked issue remains"; § Files.
Defect: AC-1 sends the run to DONE while open, unassigned, unlocked issues remain (the skipped ones). But every
unchanged statement of the stop condition says DONE is reached only when no such issue exists: `## DONE` in both
orchestrators ("Reached when SELECT finds no not-in-progress, unlocked open issue"), item 1 of "When you may stop
(the only three exits)" in both auto-work files ("SELECT finds no open, not-in-progress, unlocked issue"; "Anything
else … is not a stopping point. Select the next issue and keep going"), and issues-work.md `## The lifecycle to run`
("until no not-in-progress open issue remains").
Material-because: wrong-behaviour. When every remaining issue is blocked, the agent has two stop rules that
contradict each other. The one that forbids stopping tells it to select the next issue, which is exactly the blocked
issue AC-2/AC-3 must skip.
Proposed-edit: replace AC-1's last sentence with "IF every candidate is skipped, THEN SELECT SHALL go to DONE, and
`## DONE` in both orchestrators, item 1 of "When you may stop" in both auto-work files and issues-work.md `## The
lifecycle to run` SHALL count a candidate skipped for an open blocker or open sub-issue as not workable." Add those
sections to § Files (the same six files, no new file). Add to § Tests: "each of those sections names `open blocker or
open sub-issue`". That phrase occurs in no target file today, so the row starts red.

### B2 — AC-4's "continue" clause has no test, and it reverses the ask's literal wording
Severity: B
Location: change.md § AC-4, "`/auto-work` and `/issues-work` continue with the rest of the backlog"; § Tests, AC-4
bullet ("the three named-issue paths name … and `is not claimed`").
Defect: the named-issue rows pin only the `not started: …` rows and `is not claimed`, so no test fails if a path ends
the run instead of continuing. The issue text says these paths "stop on such an issue with the SESSION verdict", so an
implementer working from the issue will write the stop. The spec's continue reading matches the existing
`clients/claude/commands/auto-work.md` outer-loop text ("work that one first, then continue with the rest of the
backlog") and `issues-work.md` ("prioritize that issue first"). But the spec does not say it is reading the ask that
way.
Material-because: an acceptance criterion (AC-4) is not tested (review contract, "Severities", B).
Proposed-edit: in § Tests, AC-4 bullet, replace "`is not claimed`" with "`is not claimed and the run continues`".
That phrase occurs in none of the three paths today, including Kiro's "is set aside and the run continues". In AC-4,
restate the clause as "`/auto-work` and `/issues-work` continue with the rest of the backlog, as their named-issue
wording does ("work that one first, then continue with the rest of the backlog")."

### C1 — The Kiro named-issue sentence can be written two ways
Severity: C
Location: change.md § AC-4, "Kiro `auto-work`: a number the operator names in the invoking message, DL-002".
Defect: `clients/kiro/prompts/auto-work.md` has no named-issue path today (its header says "this one reads none").
AC-4 states only the blocked case, so one implementer writes only the stop rule and another also adds Claude's
"work that one first" ordering.
Proposed-edit: append to AC-4 "; the Kiro sentence states only this rule and adds no work-it-first ordering". This
matches DL-002, "no argument parsing is added".

### C2 — The absent-issue stop that UB-2 protects has no test
Severity: C
Location: change.md § Tests, UB bullet, "Step 1 still names `not started: closed`".
Defect: UB-2 protects both of Step 1's stops, the closed one and the absent one. T2 edits Step 1, but only the closed
stop has a test row.
Proposed-edit: "Step 1 still names `not started: closed` and `not started: <the wrapper's error>`". That phrase is
present today in the `work-issue.md` Step 1 bullet "If X does not exist".

### D1 — AC-3 wording
Severity: D
Location: change.md § AC-3, "THEN SELECT SHALL skip it as a tracking parent in that entry".
Proposed-edit: "THEN SELECT SHALL skip it and record it as a tracking parent in that entry".

Verdict: NOT-READY
A=0 B=2 C=2 D=1
