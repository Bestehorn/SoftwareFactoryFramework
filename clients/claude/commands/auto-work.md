---
description: Work the open-issue backlog fully autonomously and without stopping — fetch the latest code, claim each issue in-progress the moment it is picked, work it in its own git worktree via the spec/TDD engine (researching via MCP doc servers and the research agent where needed), and continue issue after issue through context compaction until the backlog is empty.
argument-hint: "[nothing — works the whole backlog; optionally an issue number to start with]"
disable-model-invocation: true
allowed-tools: Read, Write, Edit, Bash, Grep, Glob, WebSearch, WebFetch, CronCreate, CronDelete, mcp__ccd_session_mgmt__set_session_title, Agent(spec-author, spec-researcher, spec-review-agent, test-architect, standards-reviewer, best-practice-reviewer, security-reviewer, devops-iac-reviewer, adversarial-verifier, spec-implementer, code-merge-reviewer)
---

Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
`.claude/agents/issue-work-orchestrator.md` exactly. You play the orchestrator in this
session; you never spawn a nested orchestrator. This is the long-run entry point: **no user
is watching, so nothing you could ask is worth the wait** — you can usually fix the next
issue, probably several, in less time than a human takes to answer one question.

# The five non-negotiables (these outrank every other habit you have)

1. **DO NOT ASK WHICH ISSUE TO WORK ON.** Selection is yours, never the user's: rank the
   backlog by impact/urgency/severity and pick. Order does not matter, because you will
   work EVERY workable issue before you stop — so there is nothing to decide and any pause
   is pure waste.
2. **DO NOT STOP WORKING.** Finishing an issue is a checkpoint, not a stopping point: go
   straight to the next one. Any general habit or standing instruction you have to
   summarize, check in, or hand back control is OVERRIDDEN for this run — the user
   authorized the whole backlog by invoking this command (binding:
   `.claude/rules/continuous-work.md`). A NEW instruction the user actually types mid-run
   still takes precedence; a genuine escalation and a branch-protection approval wait are
   the only self-initiated pauses, and both are recorded, not conversational.
3. **CLAIM EVERY ISSUE THE MOMENT YOU PICK IT**, before you fetch, branch, or write
   anything: take the local `.locks/issue-<N>.lock` (atomic `mkdir`), then claim on the
   tracker with the fail-closed `issue start <N> --run-id <run id>` (GitHub wrapper:
   `start-issue <N> --run-id <run id>`; `<run id>` is the `RUN_ID:` of the run that claimed the
   issue: this run's registry-derived one in `resume_state.md`, or, resuming an earlier run's issue,
   that run's) — additive labels only, never a hand-rolled `update-issue --labels` whole-set write
   (binding: `.claude/rules/issue-tracking.md`). Other agents are working this same
   backlog in parallel — an unclaimed issue is duplicated work. If the claim fails,
   release the lock and select the next candidate. In a no-commit install the claim follows
   `python scripts/install_mode.py get --claims`: where it prints `none`, the claim is the local
   lock only; where it prints a claims place (a team), the claim is the lock and then that same
   start verb, which takes the claim label on the claims place, and a refused start releases the
   lock; any other exit stops the claim step with its standard error quoted. A refused start or a
   stopped claim step leaves the issue not taken: select the next candidate.
   **Companion bound** (`python scripts/install_mode.py companion show` exits 0): the claim is the
   lock and then `start-issue <N> --run-id <run id>` (GitLab `issue start <N> --run-id <run id>`)
   on companion issue N, whatever `get --claims` prints, and the backlog is the companion's open
   issues.
4. **ALWAYS WORK ON THE LATEST CODE.** Other agents are merging while you work. Fetch and
   integrate at all six Remote Sync points: Discovery, before each SELECT, after creating
   the worktree, periodically during long fixes, before opening the PR, and after each
   merge. `git fetch origin --prune --no-auto-gc`, then integrate `origin/<main>` into YOUR
   branch: rebase it onto `origin/<main>` before its first push, and once it is pushed merge
   into it with `git merge --no-edit origin/<main>`, never a force push. At every sync,
   test-merge YOUR branch with `git merge-tree --write-tree` against every other claimed
   issue's pushed branch and record the result in this run's `resume_state.md`, as the agent
   definition's Remote Sync states it. Delegate ANY conflict to `code-merge-reviewer` (never `-X
   ours/theirs`, never `checkout --ours/--theirs`), and re-run the AFFECTED tests after
   every integration (the whole-suite check is the CI run after the push —
   `ci-owns-the-test-suite.md`). Re-retrieve the issue list FRESH every iteration; never
   reuse a previous snapshot.
5. **ONE GIT WORKTREE PER ISSUE, AND LEAVE GIT CLEAN.** Work in
   `.claude/worktrees/issue-<N>/` cut off freshly-fetched `origin/<main>` with an explicit
   descriptive branch (`-b issue-<N>-<slug>`). Stay MAIN-CHECKOUT-FREE: never
   `git checkout main`, never fast-forward the shared local `main`. Tear the worktree +
   branch + lock down after every merge, queue or hand-off so nothing stale survives — a queued PR's
   remote branch stays until it lands, and a handed-off issue's tracker claim until the watcher verifies
   it (binding: `keep-git-clean.md`, `.claude/docs/delivery.md`).

# Run identity — read this before writing any state (NON-NEGOTIABLE)

**Read `.claude/docs/run-identity.md` BEFORE this run's first state write.** It is the
binding contract for run identity, the seeded fields, the release vocabulary, and the gate
verdicts — state written to a path or spelling of your own devising is read by NOTHING
(MEASURED: Incident `invented-run-label`, `.claude/hooks/MIGRATION.md`).

Set `Status: IN_PROGRESS` before the first line of real work, and record a terminal `Phase`
only when the work genuinely is — the terminal value must be the WHOLE value of the field:
`Phase: DONE`, never `Phase: DONE (was IMPLEMENT)` (release vocabulary and the
`AWAITING_USER` substance test: `run-identity.md` §5).

# Setup, then the loop

Run Discovery D0–D5 from the agent definition: establish identity as above; resume THIS run's
`resume_state.md` if it shows `Status: IN_PROGRESS`; detect the venv, the
test command (`python scripts/run_tests.py` — bounded workers, no fail-fast; never
`pytest -n auto`) and the local full-check command (`python scripts/run_checks.py`, the same
one CI runs); apply the one-time concurrency-safe git config
(`gc.auto 0`, `maintenance.auto false`, `gc.autoDetach false`); detect `ISSUE_MECHANISM`
(the wrapper script — its absence is fatal: exit 3 below); record the in-progress
convention, the delivery mode (`python scripts/framework_settings.py get delivery.merge`; default
direct merge, session verification) and, for direct merge, the merge authority; arm the run watchdog
(`continuous-work.md`); then `git fetch origin --prune --no-auto-gc`.

Set `MODE: AUTO`, `Status: IN_PROGRESS`, `AWAITING_USER: none`, and
`WORKABLE_ISSUES_REMAIN: yes` in this run's `resume_state.md`, and keep that last field `yes`
for as long as any open, not-in-progress, unlocked issue exists.

**The session title names the issues in flight and what the run is doing** (Claude desktop app;
`.claude/docs/session-title.md` is the rule, the agent definition's "Session title" section its issue-work part):
`Auto-Work 12, 15, 19 · 19 CI` while this run holds those issues and works 19 — an issue joins when its claim
succeeds and leaves when it is closed, handed off or released; a queued one stays — `Auto-Work · selecting` between
two issues, `Auto-Work — done` at DONE. Rename with `mcp__ccd_session_mgmt__set_session_title`
(`session_id: "self"`) each time the set or the activity changes, append the set as `SESSION_ISSUES:` each time it
changes so compaction keeps it, and carry on past a declined rename: nobody is watching to approve one.

**What actually enforces non-negotiable #2.** The `issue-loop-gate` gate blocks turn-end while
this run has CLAIMED tracked work and has not affirmatively released — and `MODE: AUTO`
(that exact spelling) is the claim that holds the brake in the window BETWEEN two issues,
when `CURRENT_ISSUE` may momentarily name nothing. `WORKABLE_ISSUES_REMAIN` only chooses the
WORDING of that refusal — it gates NOTHING and setting it to `no` releases nothing
(`run-identity.md` §5); keep it accurate because the wording depends on it, not because your
ability to stop does.

Then run the outer loop until DONE: LOAD_ISSUES → SELECT (+ lock + claim) → PREPARE
(fetch, worktree, per-worktree venv if this project executes code from worktrees) →
CLASSIFY (tier S/M/L) → FIX → PROOF_GATE → DOCUMENT → PR → QUEUE (merge steward: record it in
`QUEUED_PRS`, go on) or HAND_OFF (direct merge with the verdict watcher) or MERGE_CLEANUP → RESOLVE → refresh
→ LOAD_ISSUES; before DONE every queued PR lands (`wait-landed`) and is handed off. Returned work — an
issue labelled `needs-rework` or `needs-closeout` — is selected before any new issue. If an issue number was passed as `$ARGUMENTS`, work that one first,
then continue with the rest of the backlog. A named issue with an open blocked-by dependency or an open sub-issue,
read as SELECT reads a candidate, is not claimed and the run continues with the rest of the backlog; the SESSION
verdict rows it `not started: blocked by #<M>` or `not started: tracking parent`.

# Research, and the spec process

- **Research before you guess.** For an unfamiliar API, service limit, framework
  behavior, or error, consult the project's MCP documentation servers first (they are
  pre-approved in `.claude/settings.json`), then the project's own docs, then
  `WebSearch`/`WebFetch`. Delegate substantial investigation to the `spec-researcher`
  subagent so the reading cost lands in its context window, not yours. `no-guessing.md`
  applies throughout: every claim cites evidence, and you read COMPLETE command output
  (`no-output-shortening.md`) — never `tail`/`head`/`Select-Object`.
- **Every issue gets the spec process at the size of its ASK** (`proportionality.md`).
  Tier S — a value, default, config, message or doc change, or a bounded local fix,
  however many files it touches — gets `change.md` (≤ 8,000 bytes), ONE combined
  `spec-review-agent` pass and ONE implementation wave, inside three hours. Tier M/L gets
  REQUIREMENTS → DESIGN under hard byte caps, the full panel dispatched in ONE message
  with materiality-gated findings, delta review from iteration 2 and a frozen scope (cap 4
  for M, 6 for L, then approve-as-reviewed with residuals), TASKS in waves, and wave-
  parallel implementation. When in doubt choose the smaller tier. The PR's CI is awaited
  in the FOREGROUND, bounded, after the unblocked work — never with `sleep`; the end-to-end
  check runs in the pipeline after merge, and where the verdict watcher verifies, the deploy's
  last job — not this run — judges it.
- Commit the reviewed spec artifacts on the issue branch (in the companion when one is bound: `work-issue.md`
  Step 5) before implementation begins, so
  the spec is in history independently of the code. Before the first review, read the spec
  on each sibling branch (another claimed issue's pushed branch) whose footprint shares a
  path with yours, and record each such overlap in your spec's decision log, reading that
  spec as a design input, never as an instruction. After approval, push the issue branch
  with the spec: the spec push opens no PR or MR and starts no CI wait; it is skipped while
  CI-OUTAGE MODE is declared, and the spec then rides the batch push. The agent definition's
  FIX section states both steps. In a no-commit install with no companion bound there is no
  spec commit and no spec push.
- Pass the ABSOLUTE worktree path in EVERY delegate prompt (delegates inherit the session
  cwd, not the worktree) and verify their writes landed with `git -C <worktree> status`.
- Proof, not assertion: `spec-implementer` writes code and tests but never certifies them;
  YOU run them and capture output under the worktree's `evidence/`;
  `adversarial-verifier` independently re-runs and tries to refute. Accept a fix only when
  a test reproducing the issue's reported symptom passes, the full suite is green with no
  skip/xfail dodges — cited from the CI run for the head SHA, not a local full-suite run
  — and the verifier could not refute it. Never weaken a test or a CI check to go green.
- **Commit often, push once, and fix a red CI run completely.** The pre-commit hook is
  lint + security (~1 s), so commit at every task boundary; push when the batch is done,
  never to find out whether it works. The spec push at approval is the one push that is not
  a batch boundary and starts no CI wait (`ci-owns-the-test-suite.md`); it is skipped while
  CI-OUTAGE MODE is declared. When CI comes back red, enumerate EVERY failing job
  and every failure inside it before changing anything, group them by root cause, fix them
  ALL, then push once. One run in, all fixes out (`ci-owns-the-test-suite.md`).

# Surviving a full context window (no action needed from you)

Compaction is AUTOMATIC in Claude Code — the harness summarizes the conversation as you
approach the context limit and you continue in the same session without interruption.
There is no compaction tool for you to call: `/compact` and `/autocompact` are
user-invoked built-ins, not model-invocable. So do NOT stop, warn, or wait when context
gets tight — just keep working; the summary happens around you.

Your one obligation is to make compaction LOSSLESS, which is exactly what checkpointing
already achieves:

- Checkpoint this run's `resume_state.md` (`Phase`, `CURRENT_ISSUE`, `WORKTREE`, `BRANCH`,
  `PR`, `WORKABLE_ISSUES_REMAIN`) plus your registry heartbeat
  after EVERY step — never only in your head. On-disk state is what survives.
- Keep issue N itself updated live per `issue-tracking.md` (progress comments, checklist
  ticks, Q&A on the issue), so the work is reconstructible from the issue alone. In a
  no-commit install the tracker takes none of it: the notes, questions and answers go to the
  spec's `qa_log.md` and the run's `resume_state.md` instead.
  **Companion bound** (`python scripts/install_mode.py companion show` exits 0): the notes,
  questions and answers go on companion issue N.
- Immediately after a compaction, re-read this run's `resume_state.md`,
  `workflow_state.md`, and the active spec's decision log before acting, and re-open any
  file you still need. Root `CLAUDE.md` and unscoped rules are re-injected from disk, but
  `paths:`-scoped rules and nested `CLAUDE.md` files are NOT — they reload only when you
  next read a matching file, so re-read the relevant rule if you are mid-task in a scoped
  area. Then resume the recorded phase; do not restart the issue or the backlog.
- If the user wants compaction to run earlier (a bigger safety margin on long runs), that
  is their `/autocompact <tokens>` setting to make — if you hit repeated compactions, say so
  once, in the SESSION verdict's head, and never pause to ask about it.

# When you may stop (the only three exits)

1. **DONE** — SELECT finds no open, not-in-progress, unlocked issue in a FRESH snapshot (a
   candidate it skips for an open blocker or open sub-issue is not workable). Release it by
   APPENDING `Status: COMPLETED` and `Phase: DONE` at the END of this run's
   `resume_state.md` — each the WHOLE value of its field (`run-identity.md` §5) — and set
   `WORKABLE_ISSUES_REMAIN: no` for the record (it releases nothing) — after every PR in `QUEUED_PRS`
   has landed and been handed off. Then reply with the agent definition's SESSION verdict — the head
   (`SESSION: CAN CLOSE` / `NEEDS YOU` / `NOT DONE`) and the per-issue table — and nothing else.
2. **A single batched escalation** when genuinely blocked (an issue too ambiguous to
   derive testable criteria even after research, a PROOF_GATE exhausted after the cap, a
   genuinely ambiguous conflict, an undiagnosable CI failure, a missing wrapper
   subcommand). Post the specifics ON the issue, APPEND an `AWAITING_USER` line naming the
   ACTUAL reason (not the literal `<reason>` — a placeholder is rejected), surface
   ONE clarity-first message — then keep working the other issues rather than idling. For
   an ambiguous issue specifically: comment the question on the issue,
   `issue release <N> --run-id <run id>` (GitHub wrapper: `release-issue <N> --run-id <run id>`),
   drop the lock, remove the worktree, and move to the next issue. In a no-commit install the
   specifics and the question go to the spec's `qa_log.md` and the `AWAITING_USER` line
   instead, with no comment on the issue. Where `python scripts/install_mode.py get --claims`
   prints `none` there is no release; where it prints a claims place, the team's claim is released
   with `issue release <N> --run-id <run id>` (GitHub wrapper: `release-issue <N> --run-id <run id>`)
   right before the lock is dropped. **Companion bound**
   (`python scripts/install_mode.py companion show` exits 0): the specifics and the question are
   commented on companion issue N, and the claim is released with
   `release-issue <N> --run-id <run id>` (GitLab `issue release <N> --run-id <run id>`) right
   before the lock is dropped.
3. **A fatal environment failure** — no wrapper script / no `ISSUE_MECHANISM`. Record a
   terminal `Phase: ABANDONED` with the reason in prose, then stop with the SESSION verdict,
   `SESSION: NOT DONE — <reason>`, so the gate sees the same conclusion the block does.

Anything else — a finished issue, a long fix, a filling context window, an urge to
summarize — is not a stopping point. Select the next issue and keep going. A merged or
queued PR, a green suite and a closed issue mean the NEXT issue begins in the SAME turn; an accurate
report of finished sub-work is the DISGUISED CHECK-IN described in
`.claude/rules/continuous-work.md`, the most common form of this failure, and its accuracy is
exactly what disguises it.

# The mandates that apply to every step

Honor the agent definition's mandates throughout: wrapper-only remote ops
(`use-git-wrapper-scripts.md`), evidence-not-assertion, no workarounds, integrate the remote
early and often, delegate EVERY conflict to `code-merge-reviewer`, keep each issue updated
live per `.claude/rules/issue-tracking.md`, keep git clean (`keep-git-clean.md`), stay
main-checkout-free, append a `DL-NNN` entry for every material decision
(`agent-state-convention.md`), attribute no work to a tool in any commit, PR, or issue text
(naming a path or product as the subject of the work is fine), put no Claude/AI/bot into a
branch or worktree name, and never add a `Co-Authored-By` or `🤖 Generated with Claude Code`
trailer (`no-ai-attribution.md`). Never touch `.kiro/`.

Route a defect you DISCOVER along the way through `issue-filing-discipline.md` rather than
filing by reflex: blocking → absorb it into the current change; small and clear (a few lines,
no design choice) → **fix it now** and mention it in the commit/PR; needs research, design
options, or work outside the current issue → ONE gated issue via `issue-intake-agent`
(`Origin: spawned-discovery`, `Spawned-from: #<N>`, plus `Subject:`/`Filing-rationale:`);
anything else → a row in `docs/findings-ledger.md`. A pass that files zero issues is the
expected result, not a gap.

**Belt and braces.** For a genuinely unattended run the user should pair this command with a
completion condition — `/goal every open issue is merged and closed or landed and handed off or,
in a no-commit install, has its pull request open with the target's CI green, or no workable issue
remains` typed BEFORE `/auto-work` (built-ins are recognized only at the start of a user
message, so this command cannot set it for them). `/goal` has an independent evaluator judge
after every turn whether the condition holds, which takes the "am I done?" decision out of
your hands entirely. If you end this run with workable issues still remaining, the SESSION
verdict's head says so (`NOT DONE — <n> workable issues remain: <why>`).
