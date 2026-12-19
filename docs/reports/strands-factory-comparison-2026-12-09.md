# Strands Factory and this framework: a comparison (2026-12-09)

**Scope.** The operator asked for research on Strands Factory "so we understand the difference and similarities of this
approach to the one we have here." Method: three research lanes (Strands Factory; its ecosystem and sibling factories;
this framework plus the unbuilt fleet-keeper design). A verifier checked the first two lanes against primary sources;
its corrections are applied and its one refuted claim is dropped (§7). The third lane had no verifier; eight of its
claims were re-checked for this report (§7). "Inference:" marks reasoning. Citation keys are resolved in §7.
"research" is `docs/reports/parallel-issue-workers-research-2026-11-29.md`; "fleet" is
`docs/reports/fleet-keeper-design-2026-12-04.md` (unbuilt).

## 1. The answer in brief

Strands Factory is an open-source, experimental reference architecture for a "software factory": one autonomous
maintainer agent per deployment, in the operator's own AWS account on Amazon Bedrock AgentCore, started by GitHub
mentions, GitHub Actions, Slack, a portal, a CLI, ACP, MCP and schedules, with one durable session per issue, PR or
thread [sf:docs/architecture.md "One agent, many surfaces"; blog "How it works"]. The agent holds the
credentials and has no shell; commands run in a per-session EC2 sandbox that holds no secrets
[sf:docs/architecture.md "System overview"]. The bot has outside-contributor standing, and a maintainer approves every
change before it merges [blog "An outside contributor on GitHub", "A wider remit"]. The team's deployment, Strandly,
built the Rust Strands Harness and Harness SDK [blog].

**The three biggest similarities.**
1. The working agent does not decide that it is done. There, a critic grades the work against the skill's GOALS.md,
   which is kept out of the actor's prompt but sits in the shared sandbox; here, the adversarial verifier must return
   VERIFIED at PROOF_GATE, and Stop gates refuse a turn-end while the run records unfinished work.
2. Progress lives in durable artefacts, not in the model's memory. There, a snapshot keyed on the item and a git branch
   each new session reads; here, run-state files, the issue and the decision log.
3. Tests and logged decisions are the arbiter. There, "The tests, not the agent, decided whether the work was right",
   and people reviewed 291 logged decisions [blog "What made the Rust build work"]; here, red and green captures and
   `DL-NNN` entries.

**The three biggest differences.**
1. **A hosted service against installed instructions.** Strands Factory is a deployed system with sandboxes and its own
   surfaces. This framework is prompts, rules, hooks and scripts installed into a project and run in Claude Code or Kiro
   sessions on the operator's machine (`docs/forLLMConsumption.md` §Purpose).
2. **Model-decided against fixed lifecycle.** Strands Factory has no workflow graph; one orchestrating agent decides
   how to delegate [blog "The model decides how to delegate"]. Here every issue follows one phase sequence; hooks read
   its recorded phase at turn end and gate specific steps (`clients/claude/agents/issue-work-orchestrator.md` "The
   Outer Loop"; `gate_claim.py`, `gate_tdd.py`).
3. **Who merges, and who coordinates.** There, a person approves every merge, and the docs and source read describe no
   claim, lock or queue across parallel sessions on one repository. Here, by default work lands with no person in the
   path, through claims, locks and the merge steward (`src/hooks/gate_claim.py`; `src/payload/scripts/merge_steward.py`
   docstring); branch protection under `direct` (`issue-work-orchestrator.md` D3) or the steward's `require_approval`
   (default off) puts an approval in front of landing.

## 2. Side by side

| Dimension | Strands Factory | This framework today | Fleet-keeper design (proposed, unbuilt) |
|---|---|---|---|
| Triggering and surfaces | GitHub @mention (polled every 5 min), GitHub Actions through OIDC (`pull_request` events denied), Slack, portal, CLI, ACP, MCP, schedules; each ingress authorises the caller first [sf:docs/using-strands-factory.md "Which surface should I use?"] | A person starts every new work session (`/auto-work`, `/work-issue <N>`, `claude --agent ...`); the commands carry `disable-model-invocation: true` (`clients/claude/commands/work-issue.md`); the run watchdog and `/supervise`, which can run unattended (`clients/claude/commands/supervise.md`), resume stalled sessions but start no new work; webhooks researched only (`docs/reports/webhook-triggers-analysis-2026-11-06.md`) | The OS starts one keeper per host; `/auto-work` ensures it runs; "Nobody ever starts a session" (fleet §1) |
| Where it runs and what it costs | Your AWS account: agent on an AgentCore microVM (8 h session maximum, 900 s idle stop: sf:infra/stacks/common.py); sandbox on Runtime instances (m7g.xlarge, m8g.xlarge or c7g.2xlarge, 40 GiB gp3) [sf:docs/operations.md "Limits"]. No cost published; AWS's generic Instances example, sandbox only: c7g.2xlarge for 3 h = $0.97 including the 12% management fee [aws-pricing]; EBS bills while stopped [aws-pricing], so sandboxes are deleted 5 days after last use [sf:docs/operations.md "The sandbox"]; plus tokens | The operator's machine; suite and steward tick in CI (`ci-owns-the-test-suite.md`; `merge_steward.py`). No spend or token budget enforced (§7; research §7 risk 2) | Same hosts; `--max-budget-usd` per leg, daily token and dollar ceilings (fleet §2, §4); CI-hosted workers rejected for the 6 h job limit (research §3) |
| Isolation, credentials, GitHub standing | Agent: write token, no shell; sandbox: shell, no secrets [sf:docs/architecture.md "System overview"]. Bot is no org member, pushes to its fork, triage on the main SDK repository only [blog]. Each write checked against `managed_repositories` and an operation allow-list, plus an audit job [sf:docs/architecture.md "Trust boundaries"]; 50 writes per rolling 24 h [sf:docs/deploy.md "Configure integrations"]. "does not prevent prompt injection; it limits what an injected instruction can reach" [sf:docs/security.md] | Worktree and branch per issue (`issue-work-orchestrator.md` PREPARE); no sandbox; `bypassPermissions` only in an isolated environment (`prompts/setup-claude.txt` Part 13.5); token in `credentials/github-pat.txt`; `call` refuses `GATED_OPERATIONS` (`github_api/commands/call.py`). Inference: Bash and file tools can read the token file. No injection handling (research §7 risk 5) | Job Object per leg; auto permission mode, no prompts, `denyInsteadOfPrompting`; issue numbers in prompts, never issue text; a separate fleet login (fleet §2, §3). No sandbox |
| Durability and resume | Session id derived from the item (`gh-<owner>-<repo>-<h8>-<kind>-<number>`) names snapshot, transcript and sandbox [sf:docs/architecture.md "A request, end to end"]; resume = snapshot load on a fresh microVM (sf:infra/stacks/common.py); the Rust build started a fresh session every nine hours that read the branch [blog] | `runs/<sid[:8]>/` state, last-wins fields (`clients/claude/docs/run-identity.md`); compaction re-inject (`gate_reinject.py`); watchdog `13,43 * * * *` (`hooklib.py`); StopFailure recorder and `/supervise` backoff (`supervisor.py`); Kiro lacks the last three (`clients/kiro/README.md`) | Stateless tick like the steward's "ONE TICK"; legs park (`Phase: PARKED`), resume with `claude -p --resume`; reboot recovery (fleet §2, §3) |
| Parallelism and capacity | One session and sandbox per item; per session at most 4 background tasks run, more queue, 2 h each; subagents cannot delegate (sf:harness/src/strandly/core/constants.py BACKGROUND_MAX_CONCURRENCY, SUBAGENT_MAX_DEPTH). AWS quota: 5,000 active sessions per account in us-east-1 and us-west-2 [aws-quotas]. No deployment-wide limit documented | Parallel dispatch inside a session; N sessions started by hand; `max(1, cores // 4)` suites per user (`suite_semaphore.py`); no launcher or sizer; about 20 workers downstream, 11 on one machine (research §2) | Per-host limit L by a red/yellow/green rule, learned p95 footprint, `admit.lock`, budgets, a WIP limit (fleet §4) |
| Coordination on one repository | In a session: one run, a new message supersedes the running turn, turns serialised under a lock (sf:harness/src/strandly/serve/agentcore_app.py, serve/turn.py). Across sessions: no claims, locks, dependency order or conflict detection in the docs or source read. Inference: PR mechanics and the human approver | `mkdir` lock per issue, fail-closed claim, `claim-before-worktree` gate (`gate_claim.py`); trains prefer non-overlapping PRs (`merge_steward.py`); conflicts to `code-merge-reviewer`. Gaps: two hosts on one login can both hold an issue; no heartbeat bound (research §2 items 2-3) | Exclusive ordered claim before a second host, blocked-by edges, a board issue with per-host heartbeats, a fleet watch releasing a dead host's claims (fleet §3) |
| Orchestration | One orchestrator decides delegation, count and tier (fast = Claude Haiku 5.5; advanced = Claude Fable 5.2, max effort: constants.py MODEL_TIERS); 14 skills [blog; sf:harness/src/strandly/skills/]; role tool narrowing is "a real capability gate, not a request", but "a capability cut, NOT a jail": a role that keeps `shell` still has a shell (constants.py) | Fixed sequence LOAD_ISSUES to RESOLVE; the model ranks issues and decides tier and design; leaf subagents from an allowlist, never nested (`issue-work-orchestrator.md`) | Selection by deterministic code (priority labels, age); "Dropped: a model session as the parent"; legs run `/work-issue` (fleet §1, §3) |
| Deciding when work is done | At stop, a critic with the actor's model, tools and sandbox and fresh memory grades against the skill's GOALS.md, "never put in the actor's prompt"; BYPASS, PASS or RETRY; 3 attempts (constants.py GOAL_MAX_ATTEMPTS), what a run returns after a third RETRY undocumented in the sources read; "If genuinely torn between PASS and RETRY, PASS"; a failed critic accepts the work (sf:harness/src/strandly/plugins/goal.py, skills/goals.py; [blog] diagram) | Stop gates refuse a turn-end while the run's recorded phase is not terminal or idle, and under steward or watcher delivery until `check-handoff` passes; a Stop gate that raises refuses (`src/hooks/hooks.py` "Decision semantics"; `gate_issue_loop.py` docstring). The proof bar is PROOF_GATE, applied by the orchestrator: a test per criterion, the CI run on the pushed SHA, verifier VERIFIED, E2E wired, 3 reject cycles (`issue-work-orchestrator.md`); no hook reads the verifier's verdict (Grep of `src/hooks/gate_*.py` for VERIFIED: none) | PARKED releases only a keeper-owned leg; legs without SessionStart hook events aborted; verify-on-exit for partial-hook clients (fleet §2, §8) |
| Specs, tests, evidence | GOALS.md per skill; implement asks that every changed behaviour has a test that fails without the change, spot-checked once [blog], plus gate output and a "findings ledger" in the PR body (sf:harness/src/strandly/skills/implement/GOALS.md). Rust spec: nearly 20,000 words, 77 binding decisions, 14 phases [blog]. No size rule documented | Tiers S/M/L with byte caps, scope frozen at review (`proportionality.md`); EARS criteria plus "SHALL CONTINUE TO" clauses (`spec-phase-design.md`); red captures checked by `red_for_right_reason.py`, green captures required green with no skip or xfail (`spec-phase-implement.md`); E2E is a pipeline script (`always-test-e2e.md`) | Unchanged |
| Review | code-review with parallel specialist passes; implement includes an independent review, at most two rounds, reasons for rejected findings (implement/GOALS.md); three reviewers per phase on the Rust build [blog] | Every A/B finding needs Material-because and a Proposed-edit (`clients/common/docs/review-contract.md`); six lanes in one message for M/L, caps 2/4/6 (`spec-phase-review.md`) | Unchanged; approval waits park |
| Delivery and merging | A maintainer approves every change before it merges; planned: a risk classifier (deterministic rules, then a small model) to auto-merge low-risk maintainer changes [blog "A wider remit"] | `merge: steward or direct` (`clients/common/docs/delivery.md` §1); trains of up to 4, the longest green prefix lands, the culprit leaves the queue (re-queued once by default: `retry_culprit_once`) (`merge_steward.py`); this repository runs `direct` (`CLAUDE.md`); no automatic revert (research §7 risk 4) | Legs park on the landing, one batched `check-landed`; steward for N > 1, `direct` caps L at 2 (fleet §3, §7) |
| Memory and learning | AgentCore Memory: team facts and per-person memory, "a convenience layer, not a private store" [sf:docs/security.md "Portal and CLI users"], fails open [sf:docs/architecture.md "Where state lives"]; a daily self-review job; planned: the agent proposes changes to its own skills, tested with Strands Evals [blog "Learning from its own work"] | Compiled: lessons of at most five lines with `Enforced-by`, ledger rows of at most 240 B, `DL-NNN` logs, `/compile-memory` promotes, enforces or archives (`use-lessons-learned.md`; `issue-filing-discipline.md`) | Adds `capacity.json` (fleet §2) |
| Clients and models | One agent per deployment; model, tools and prompt are code constants [sf:docs/architecture.md "One agent, many surfaces"]; default Claude Opus 5.5, effort medium, served from any Region [sf:docs/architecture.md "Models"; sf:docs/security.md] | Claude Code and Kiro twins sharing the hook runtime (`src/hooks/kiro_hooks.py`); Kiro gaps (`clients/kiro/README.md`); nothing pinned (research §7 risk 14) | Claude Code CLI reference worker, Kiro second, Codex third; pinned model and Claude Code version (fleet §2, §8) |
| Human in the loop | People direct work from GitHub, Slack and the portal; a maintainer approves every PR; a schedule made from a mention starts paused until the same person confirms [sf:docs/using-strands-factory.md "Schedule work"]; the portal is no boundary between team members [sf:docs/security.md] | A turn ends when done or on one of four Proven Exceptions; questions are five lines, batched, posted on the issue (`continuous-work.md`; `issue-tracking.md`) | `needs-answer`, a board issue, answers by comment from `answerers`, claim released after `answer_hold_hours` (fleet §3) |
| Scheduling | EventBridge schedules in plain language, at most hourly, 90-day expiry, 100 active jobs; the agent can schedule itself [sf:docs/using-strands-factory.md "Schedule work"] | No work schedules; `/supervise` can run on a Desktop scheduled task or `/loop 15m` (`supervise.md`); steward ticks by dispatch, `7,37 * * * *` safety net (`templates/ci/github-merge-steward.yml.template`) | Keeper tick every minute, forge pass every 5 minutes, a fleet-watch workflow (fleet §2) |
| Maturity and licence | Labelled experimental [blog "Run your own"]; fixes in `main` "with no versioned support" [sf:docs/security.md "Shared responsibility"]; Apache 2.0 [sf:README.md]; Strandly has run since the end of June, year not stated [blog] | Dated release tags up to v2026.12.05; installed toolchain is the 2026-11-26 release (`.claude/FRAMEWORK_COMMIT`); used on at least one downstream project (research §2); MIT (`LICENSE`) | Unbuilt; seven experiments first (fleet §6) |

## 3. Where the two approaches agree

| Agreement | Strands Factory | This framework |
|---|---|---|
| The actor never certifies its own work | Critic in fresh memory; GOALS.md never put in the actor's prompt (sf:harness/src/strandly/skills/goals.py), though every skill folder, GOALS.md included, is pushed into the sandbox the actor's tools use (sf:harness/src/strandly/skills/loader.py) | "The implementer never certifies its own work" (`spec-phase-implement.md`); verifier VERIFIED gates the PR (`issue-work-orchestrator.md` PROOF_GATE) |
| Loops are bounded | GOAL_MAX_ATTEMPTS = 3 (constants.py); at most two review rounds (implement/GOALS.md) | 3 reject cycles; review caps 2/4/6 (`proportionality.md`) |
| Resume from artefacts | Each nine-hour session found the build's state on the branch, not in earlier sessions [blog] | After a compaction, re-read the state and the spec (`continuous-work.md` "Context pressure") |
| A test that fails without the change | The implement goal in §2 [blog] | Red capture checked by `red_for_right_reason.py`; a killed mutant per wave (`clients/claude/agents/adversarial-verifier.md`) |
| Decisions logged for people | 291 decisions with context, options and choice; 24 revised [blog] | The `DL-NNN` schema (`agent-state-convention.md` §2) |
| Reviewers without the author's reasoning | Subagents get a brief and files, not the author's reasoning; three reviewers per phase [blog] | Each review lane is its own subagent and file (`parallel-by-default.md`; `agent-state-convention.md` §1c) |
| Controls in code, not in the prompt | Nothing the model runs can read or edit the allow-lists [sf:docs/architecture.md "Trust boundaries"] | Wrapper refusals (`call.py` GATED_OPERATIONS); PreToolUse and Stop gates (`src/hooks/`) |
| Findings recorded, not dropped | A "findings ledger" in the PR body (implement/GOALS.md) | `docs/findings-ledger.md` via `memory_compile.py ledger add` (`issue-filing-discipline.md`) |

## 4. Where they differ, and why each choice fits its setting

**Setting.** Strands Factory serves a team maintaining public open-source repositories with outside contributors; work
arrives from many people through mentions, Slack and a portal [blog]. This framework serves one operator running
several projects from their own hosts on Bedrock, where Claude cloud sessions are refused (fleet §8 client table).
Inference: many surfaces fit a team; here the issue is the one durable channel (`issue-tracking.md`), and the fleet
design keeps it so by taking answers as issue comments.

**Isolation.** Strands buys a strong property: "Model-generated commands never run where the agent's credentials are"
[sf:docs/architecture.md "System overview"]. The price is an AWS account, an instance and a 40 GiB volume per active session, and a TTL
the harness owns because AgentCore keeps stopped sessions indefinitely [sf:docs/operations.md "The sandbox"]. This
framework runs in local worktrees with the local toolchain and no cloud account; the price is that a session can reach
the token, and untrusted issue text meets a write token (research §7 risk 5).

**Orchestration.** Strands' work is varied (triage, review, reproduction, ports, release notes) and arrives as
conversation. Inference: a model-led orchestrator with 14 skills fits that work. Here the unit is one shape, issue to
landed merge to post-deploy verdict, and a fixed lifecycle lets hooks read the run's phase from state fields. Strands'
sibling factory at scale, the AWS Emulator, runs each agent team as a deterministic Step Functions workflow
[emulator]. A non-factory system points the same way: AWS Quick's product agent runtime uses a coordinator built "as
plain code, with no model in it" [quick]; how the Quick team's own software factory coordinates is undocumented [blog
"Other factories on Strands"]. The fleet design drops the model parent for the same reason (fleet §1).

**Which way the done check fails.** Strands' critic leans to PASS and accepts the work when the critic itself fails
(goal.py). Inference: that fits a flow where a maintainer reviews every PR, where the critic is not the last line; the
blog's stated reason for the goal loop is that a reliable result matters more than speed [blog]. Here, by default no
person reviews before landing (a project can require one), so the Stop gates fail closed when a gate breaks (`hooks.py`
"Decision semantics"); the cost is that a broken gate stalls a run until its progress-aware block cap (default 8) lets
the turn end (`src/hooks/gate_issue_loop.py` docstring). Inference: the two are different checks: the gates read the
run's recorded state, the critic tests the work itself.

**Merge authority and coordination.** Strands documents no cross-session coordination: sessions are per item and a
person gates every merge. Autonomous selection from one backlog needs claims and a queue, and the sibling at scale shows it:
about 400 Emulator agents on one repository needed an issue claim and a merge gate with a 3-way merge, and still saw
semantic breaks between non-conflicting changes and a 39-hour release gap [emulator]. Downstream, 37 landings went into
a red pipeline over 50 h with no revert path (research §7 risk 4). Inference: a person in the path might have slowed
it; the cited gap is the missing revert path.

**Memory and spec size.** Strands keeps many people's facts in a store that fails open; here memory is compiled and
capped because the rules load into every session (`use-lessons-learned.md`; `test/test_instruction_corpus_budget.py`).
Strands' showcase spec was written by people and the strongest models for one large, low-ambiguity build, and the blog
names less well-defined work as its open question [blog]. Here the model writes a spec for every issue, so hard caps
bound what each review reads (`proportionality.md` "The caps are hard").

## 5. What this framework could adopt

Smallest first; each names the open problem and its trade-off.

1. **A deterministic "removes, skips or edits existing tests" rule on every diff.** Source: the first rules of the
   planned risk classifier [blog "A wider remit"]. Problem: research §7 risk 11, "no check on edits to existing tests
   outside the task's files". Trade-off: legitimate refactors trip it; route hits to the verifier, do not refuse.
2. **A rolling forge-write cap per worker login.** Source: 50 writes per rolling 24 h, counted from the bot's public
   events [sf:docs/deploy.md "Configure integrations"]. Problems: risks 2 (runaway), 5 (injection reach), 6 (forge API
   budget). Trade-off: a fixed cap throttles a busy fleet; set it per login from measured rates.
3. **Keep the verifier's checklist out of the implementer's context.** Source: GOALS.md never enters the actor's prompt
   (goals.py) but is on the actor's sandbox filesystem (loader.py): out of context, not out of reach. Problem: risk 11;
   the study research §7 cites cut cheating edits to near zero by hiding the tests (arxiv.org/abs/2510.20270).
   Inference: hiding the verifier's procedure may help in the same way; that is untested. Trade-off: the implementer
   still needs the acceptance criteria; hide the procedure, not the spec. Inference: an implementer subagent can read
   `adversarial-verifier.md` today, as a Strands actor can read GOALS.md.
4. **Remove hot shared files instead of serialising around them.** Source: the Emulator replaced a shared registration
   file with a macro and capped agent-touched files at 5K lines, which about halved conflicts [emulator; fish].
   Problem: risk 3, where 31 of the last 40 merges changed the ledger or the docs map. Options: one file per ledger row,
   or the ledger written at landing. Trade-off: it changes `memory_compile.py`'s single-file window.
5. **A daily review of the factory's own day.** Source: Strandly's job over PRs that drew pushback, failed CI, stalled
   work and issues waiting on it [blog "Learning from its own work"]. Problems: risks 8 (human bottleneck) and 15
   (observability). Trade-off: daily tokens; the failed and stalled counts need no model and fit the keeper's board.
6. **A narrowly scoped worker identity with an independent audit.** Source: a fine-grained token whose repositories
   equal the managed set, branch protection the bot cannot bypass, and a job that asks GitHub what the bot did
   [sf:docs/security.md "Deployer checklist" items 5-6; sf:docs/architecture.md "Trust boundaries"]. Problems: Decision
   3 and risk 5. Trade-off: under `direct` the login needs merge rights. Inference from `src/hooks/gate_merge_steward.py`
   and the steward workflow's permissions: under the steward only the CI token merges, so the worker login can lack them.
7. **Run model-generated commands where the forge token is not.** Source: the agent/sandbox split
   [sf:docs/architecture.md "System overview"]. Problems: risk 5 and Decision 13. Locally: a broker under another OS
   user holds the token and serves the wrapper. Trade-off: the largest change here; it replaces the "credentials read
   from `credentials/`" model (`use-git-wrapper-scripts.md`); Strands pays an instance per session for this property.

Not proposed: AgentCore as the worker substrate (Decision 12 below).

**What this framework already does more strictly** (the Strands side is what the sources read contain):
- The turn-end brake fails closed when a gate breaks; there the critic, which re-runs the work itself, leans to PASS and
  accepts on critic failure (goal.py). Inference: these are different checks: the gates read recorded state, the
  critic tests the work.
- Red-for-right-reason captures and a killed mutant per wave, against one spot-check [blog].
- Hard spec byte caps and a scope freeze (`proportionality.md`); none documented there.
- The fix-first filing evaluation and `issue-filing-gate` provenance lines (`issue-filing-discipline.md`); no filing
  rule documented there.
- Memory compiled, capped and enforced by tests or hooks, against a store that fails open.

## 6. What it means for the open fleet decisions

Numbers 1-13 are research §8 "Decisions for you"; 14-16 are the three added (fleet §7, §8).

| # | Decision | What the comparison adds |
|---|---|---|
| 1 | Where the keep-alive loop lives | The Emulator, the sibling at scale, uses deterministic Step Functions workflows [emulator]; Quick's product runtime (not its factory) uses a model-free coordinator [quick]. Supports the standard-library keeper |
| 2 | Worker runtime | Strands resumes by loading a snapshot named by a deterministic id, and its microVM caps a session at 8 h, so long work crosses processes by design. Supports headless legs resumed by session id |
| 3 | Forge identity and claim | A dedicated bot with outside-contributor standing, a token scoped to the managed repositories, an audit job. Supports the separate fleet login, scoped narrowly (§5 item 6). On the claim it offers nothing; the Emulator claims, mechanism undocumented [emulator] |
| 4 | Spec visibility | Each nine-hour Rust session found its place on the branch, which held the code and the spec [blog]. Supports pushing the issue branch at spec approval |
| 5 | Footprint rule | Removing hot files halved Emulator conflicts, and semantic breaks still passed between non-conflicting changes [emulator]. Supports footprint as an ordering input plus §5 item 4, not hard exclusion |
| 6 | Budgets | A forge-write cap, ingress Lambda reserved concurrency 0 as the off switch, AWS budgets [sf:docs/deploy.md "Configure integrations"; sf:docs/security.md "Shut it off", "Deployer checklist"]; no per-task dollar cap documented. Supports stop-all and daily caps; adds a write cap (§5 item 2) |
| 8 | Delivery mode for fleets | A person approves every Strands merge; the Emulator needed a merge gate at 400 agents and still lost 39 hours to one broken build [emulator]. Supports the steward for N > 1, and revert-first before landings rise |
| 9 | Steward throughput | Supports exempting union files; §5 item 4 goes further |
| 10 | Model pinning | The model is pinned in code and the config secret (`STRANDLY_MODEL`, `STRANDLY_EFFORT`), subagent tiers are constants [sf:docs/architecture.md "Models"]. Supports pinned ids recorded per run |
| 11 | Worker shape | One session per item [sf:docs/architecture.md "A request, end to end"]. Supports one `/work-issue <N>` per slot |
| 12 | Where workers run | Strands is the cloud option the research did not score: its agent runs on a microVM capped at 8 h per session (sf:infra/stacks/common.py), its sandbox on Runtime instances of up to 14 days [aws-sessions]. AWS's generic Instances example puts a 3 h c7g.2xlarge session at $0.97 (EC2 plus a 12% management fee) [aws-pricing], before the agent microVM, the 40 GiB EBS volume, the NAT gateway, the other services and tokens; a full per-session cost is undocumented. Inference: "one host now" stands |
| 13 | Permission mode for unattended workers | Strands limits reach: no shell where the token is, tools narrowed per role. Auto mode reviews actions but leaves the token in reach (§5 item 7) |
| 15 | Partial-hook clients as workers | The critic checks the outside world (reruns tests, asks GitHub whether the PR exists) [blog]: verify-on-exit. Inference: a critic that fails open suggests the verifier here should fail closed |
| 16 | One instruction source before a third client | One agent whose behaviour is code, each skill a `SKILL.md` plus `GOALS.md`, deployments differing only in identity [sf:docs/architecture.md "One agent, many surfaces"]. Supports one canonical tree with skills as the unit (fleet §8 item 6) |

Not informed: Decision 7 (Kiro Crew) and Decision 14 (storing the Windows password for a boot start). Inference: a
hosted runtime removes the reboot question, at the price Decision 12 describes.

**The trade-off.** Adopting Strands Factory wholesale buys credential isolation, event triggers and a team surface, and
gives up autonomous landing, the gate-enforced lifecycle and the Claude Code and Kiro clients, for an AWS deployment.
Rejecting it outright leaves its cheapest lessons unused: §5 items 1 to 6 fit inside the current design.

## 7. Sources

**Strands and AWS** (read 2026-12-09):
- `[blog]` A. Bailiss, M. K. Meral, "Strands Factory: how we build software with autonomous agents", November 30, 2026,
  https://strandsagents.com/blog/introducing-strands-factory
- `sf:` https://github.com/strands-agents/devtools/tree/main/strands-factory/ : README.md; docs/architecture.md,
  operations.md, security.md, using-strands-factory.md, deploy.md; harness/src/strandly/core/constants.py,
  plugins/goal.py, skills/goals.py, skills/implement/GOALS.md, serve/agentcore_app.py, serve/turn.py;
  infra/stacks/common.py
- Rust Harness and SDK: https://strandsagents.com/blog/strands-agents-rust-harness-sdk/
- `[aws-sessions]` https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-how-it-works.html
  and runtime-sessions.html; `[aws-quotas]` .../bedrock-agentcore-limits.html; `[aws-pricing]` https://aws.amazon.com/bedrock/agentcore/pricing/
- `[emulator]` M. Goldberg, "'Twas the night before launch, and our agents weren't building", 2026-11-25,
  https://builder.aws.com/content/3MawPzTog5FnZnWPMchvKJpDnaj/twas-the-night-before-launch-and-our-agents-werent-building
- `[fish]` M. Goldberg, "Teach an agent to fish and it will maintain your code for a lifetime", 2026-11-19,
  https://builder.aws.com/content/3MLGDWXY8MA3cdDNL2o1P9yjyP4/teach-an-agent-to-fish-and-it-will-maintain-your-code-for-a-lifetime
- `[quick]` "Agentic OS: How AWS Quick runs and coordinates agents", 2026-12-07,
  https://aws.amazon.com/blogs/machine-learning/agentic-os-how-aws-quick-runs-and-coordinates-agents/

**Corrections applied** (verifier and critic). 14 skills (the lane's 15 is refuted). The stuck-runs threshold is 480
minutes in code (sf:infra/stacks/common.py STUCK_RUN_MINUTES); sf:docs/operations.md "Observability" still says 30
minutes; the code is used here. The critic is Strands Factory's own validator on the SDK's GoalLoop: goal.py subclasses
`strands.vended_plugins.goal.GoalLoop` and gives it a tool-using critic (sf:harness/src/strandly/plugins/goal.py,
`build_goal_loop`). The Emulator's conflict-per-fix statement covers the shared `tests/all.rs` period only.

**Unverified, not used.** Vendor benchmarks (28% lower token cost; 77% less than Claude Code on Terminal-Bench 2.1) and
the Strands Evals τ²-bench gain. AgentCore Memory prices. A deployment-wide session
limit and a cost per session are undocumented in the sources read.

**This repository, re-checked for this report** (Grep and Read): `src/hooks/hooklib.py` WATCHDOG_CRON
`"13,43 * * * *"`; `src/payload/scripts/merge_steward.py` `"batch_size": 4`; `src/payload/scripts/suite_semaphore.py`
`max(1, cores // 4)`; `disable-model-invocation: true` in seven `clients/claude/commands/` files; no `max-budget` or
`total_cost_usd` in `src/`, `clients/` or `prompts/`; `github_api/commands/call.py` GATED_OPERATIONS;
`issue-work-orchestrator.md` "Cap 3 reject cycles"; `src/hooks/gate_issue_loop.py` block counter "default 8"; and
`LICENSE` "MIT License". Other claims about this framework rest on the lane's reading of the cited files.
