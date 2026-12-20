# Parallel issue workers: orchestration, Kiro and Kiro Crew, host capacity, dependencies (2026-11-29)

**Scope.** What it takes to run several independent issue workers at once instead of one `/auto-work` loop. Eight
research lanes, each checked by an adversarial verifier: refuted claims dropped, corrected ones shown corrected,
unconfirmed ones marked *unverified* or *undocumented*. Vendor docs read 2026-11-27 to 2026-11-29.
Repository paths are product files. Nothing was changed.

**Citations.** A URL (without `https://`; §9 expands the abbreviated ones) or a repository path plus a section or
symbol follows each claim. "Inference:" marks reasoning. "KiroCrew `path`" is a file in github.com/kirodotdev/KiroCrew.

## 1. The answers in brief

**(a) Modify `/auto-work`, or add `/fleet-work`?** Both, but the loop that keeps N workers alive is not an agent
session. `/auto-work` already expects siblings: "Other agents are working this same backlog in parallel"
(`clients/claude/commands/auto-work.md`, non-negotiable 3), with per-session run state, `mkdir` issue locks, a
fail-closed claim and one worktree per issue. It needs hardening for N copies (§2). Missing is a launcher that keeps N
workers running, restarts them after API errors and sizes N from the host. Recommended: a standard-library dispatcher
starting headless workers (`claude -p`, `kiro-cli chat --no-interactive`), one `/work-issue <N>` per slot (§3, worker
shape), plus at most a thin `/fleet-work` that starts it. Inference: an LLM coordinator that watches workers breaks
"Never keep a session alive to watch another issue or a deploy" (`clients/common/docs/delivery.md` §3) and dies on the
same API errors as its workers.

**(b) Desktop child sessions?** For a fleet a person starts, not an unattended one. `start_session` starts fresh or
forked sessions, local or SSH; the desktop app refuses cloud targets (the app's tool contract as presented to a
session on 2026-11-29; the tool is otherwise undocumented, github.com/anthropics/claude-code/issues/105594 names it).
It is refused on a turn started by an automated event or another session's message (same contract;
github.com/anthropics/claude-code/issues/102762 quotes the refusal). Inference: a desktop parent cannot replace a
crashed worker without a user turn. The app is "interactive only" (code.claude.com/docs/en/desktop). Desktop scheduled
tasks start sessions unattended but skip a run while "the previous run was still in progress, or other scheduled tasks
were already running" (code.claude.com/docs/en/desktop-scheduled-tasks): a trigger, never N workers. Operator-started
desktop workers are the interim before the dispatcher (§8 stage 4).

**(c) How Kiro does it.** Outside Kiro Crew, no Kiro product works a backlog with a fleet. Kiro parallelizes inside a
session (sub-agents, spec waves, Workflows), across IDE sessions and in the cloud (10 concurrent cloud sessions per
user, one per issue labelled `kiro`); none selects, claims, or coordinates dependencies (§4.1).

**(d) Kiro Crew.** An Apache-2.0 gateway at 0.x (v0.13.1, 2026-11-22). Conductor mode splits a goal into independent
items, one worker session each, patrols deterministically and accepts results only on code-checked evidence; AIMD
admission covers sub-agents only. It does not solve dependencies: items must be independent and workers cannot see
siblings. Windows has no sandbox and no service install. Recommended: adopt its ideas now; pilot Crew bots over the
kiro-cli worker only on Linux, after §4.3's prerequisites; no Claude Code workers through it yet.

**(e) Sessions per host.** No fixed number. N is the minimum of independent host and external ceilings (§5.1, §5.4).
Measured here: before the Python hooks, "eight individually bounded suites from eight sessions saturated" an 8-vCPU
Windows host (`prompts/setup-claude.txt` changelog 2026-10-03). After them (landed 2026-10-03,
`docs/reports/stop-forensics-2026-10-10.md`), about 5 sessions on one 8-vCPU host lost about 41 h behind other
sessions' suites: 24 h behind a one-suite-per-host marker, at least 17 h behind 2 semaphore slots
(`docs/reports/wait-time-analysis-2026-10-25.md`). Inference: concurrent suites, not session count, bound both; each is
one host's snapshot, not a default. Recommended: a per-host admission controller before each SELECT and claim: AIMD
with hysteresis, floor 1, budget-derived ceiling, drain not kill (§5.3). Inference: a 10k backlog does not raise N.
Drain time = 10,000 ÷ min(N × issues per worker-day, landings per day, TPD ÷ quota tokens per issue). The steward
defers any PR whose files overlap its batch (`merge_steward.py` `plan`); with 31 of 40 merges touching a hot file
(§1 g) batches collapse to one PR, about 26 landings a day, so about 385 days on one trunk at any N. At the default
`batch_size` 4 with disjoint files the ceiling is about 104 a day, about 96 days (§5.4): landings bind first. 10k also breaks SELECT, which re-reads ALL open issues every iteration for the model to rank
(`clients/claude/agents/issue-work-orchestrator.md`, discipline A): about 100 list pages per worker per iteration, a
ranking no context holds. The dispatcher keeps one ranked, dependency-filtered queue instead (§3).

**(f) Dependencies and visible in-flight work.** A worker's reviewed spec and file list stay on an unpushed branch until
its one push (`clients/claude/commands/work-issue.md`, Step 5). SELECT compares footprints only with open PRs, as a
tie-break, and never reads the tracker's blocked-by graph. Recommended (§6.2): the branch pushed at spec approval (no
PR, so no CI run here), sibling specs read at CLASSIFY, footprint leases, blocked-by edges for the SELECT shortlist, a
`git merge-tree` check against sibling branches at every Remote Sync, `Depends-on` stacking, later a dispatcher board.

**(g) Other issues.** Ranked in §7. Top five: claims race across hosts on one forge login; no cost budget enforced
outside the agent; the steward drops to one PR per batch when queued PRs share a file (31 of the last 40 first-parent
merges on `main` changed `docs/findings-ledger.md` or `docs/forLLMConsumption.md`, by `git diff --name-only
<merge>^1 <merge>`); no revert when a deploy goes red; one write token reads untrusted issue text.

## 2. Where the framework stands today

| Mechanism | What it gives N runs | Source |
|---|---|---|
| Run identity | `runs/<sid[:8]>/` and a `registry.json` entry under an `mkdir` lock; gates resolve by `session_id` | `src/hooks/gate_session_register.py` `_upsert_registry`; `hooklib.py` `resolve_run_dir` |
| Issue lock | `.locks/issue-<N>.lock` by atomic `mkdir` before the remote claim | `clients/claude/agents/issue-work-orchestrator.md` SELECT 3 |
| Tracker claim | re-read, additive label and assignee, verify, exit 1 otherwise | `github_api/commands/claim.py` `cmd_start_issue`; `gitlab_api/commands/issue.py` `start_issue` |
| Worktree gate | `git worktree add … issue-<N>` blocked while unclaimed | `src/hooks/gate_claim.py` |
| Liveness | watchdog cron, StopFailure recorder, `/supervise` (5 min, then 15 × 2^(n−1), at most 6) | `hooklib.py` `WATCHDOG_CRON`; `gate_stop_failure.py`; `supervisor.py` `judge` |
| Host guard | `max(1, cores // 4)` suite slots per OS user, freed by the kernel | `src/payload/scripts/suite_semaphore.py` `default_cap` |
| Landing | steward trains, `Depends-on: #N`, overlap-aware batches | `src/payload/scripts/merge_steward.py` docstring "ONE TICK" |

A downstream project already ran about 20 workers across machines, 11 on one machine
(`docs/reports/red-pipeline-analysis-2026-11-02.md` §1).

**Missing:**

1. **No launcher or sizer.** Nothing in `src/` sets a worker count (grep).
2. **The claim is check-then-act.** GitHub verifies the label and "me" among the assignees, so a claim by the same
   login counts as "mine" (`claim.py` `_claim_is_held_by_another`); the orchestrator omits `--strict`. GitLab sends one
   `PUT` with `assignee_ids=[me]`, and `release_issue` unassigns everyone. Locks live in each clone's gitignored
   `.claude/agent-state/`. Inference: two hosts on one PAT can both hold an issue, and either's release frees both.
3. **No mechanism maintains the heartbeat.** SessionStart stamps `last_heartbeat` (`gate_session_register.py`
   `_upsert_registry`); after that it is "the AGENT's to maintain" (`clients/claude/docs/run-identity.md` §1), by prose
   alone, and no file declares the "next-heartbeat-by bound" the stale-reclaim rule cites. Inference: a crashed run's
   lock and claim are never reclaimable by rule.
4. **No early visibility.** No spec push before Step 7; LOAD_ISSUES fetches no PR files and no dependency edges.
5. **Documented but absent or stale.** `/close-session` Step 6 cites a `--run-id` "removal guard" nothing implements.
   `/loop 15m /supervise` cannot run: `supervise.md` sets `disable-model-invocation: true`, which a scheduled fire
   delivers "as plain text" (code.claude.com/docs/en/scheduled-tasks); the Desktop scheduled task beside it
   (`supervise.md`; `prompts/setup-claude.txt` Part 6.1) skips runs while another task runs, and its expansion of such
   a command is *undocumented*. `supervisor.py` says watchdogs expire after 7 days (now 30).
   "Subagents cannot nest" (now three layers, code.claude.com/docs/en/sub-agents) stands in both orchestrators (check
   Kiro's own rule first) and `prompts/setup-claude.txt` Part 13.2. The Kiro orchestrator says to update a registry
   `current_issue` that the same file and `run-identity.md` §1 say does not exist.
6. **Run-id width.** `sid[:8]` is 32 bits and seeds only when absent. Inference: about a 1% collision chance over 10,000
   sessions in one clone, the colliding session inheriting a dead run's state.
7. **Kiro identity is a heuristic**: the newest `starting` entry with a matching `cwd`
   (`clients/kiro/agents/issue-work-orchestrator.md`, "Run identity & registry"). Inference: N Kiro sessions started
   together in one clone collide.

## 3. Orchestration options compared

| Option | Unattended? | Restart after API error | Capacity control | Visibility | Kiro parity | Hard blockers |
|---|---|---|---|---|---|---|
| N manual `/auto-work` (today) | No | watchdog, `/supervise` per clone | operator | desktop titles | by hand | cross-host claim race; no sizing |
| Fan-out inside `/auto-work` (subagents, Workflow) | partly | dies with the parent | 20 subagents, 16 workflow agents | one session | no | subagents share the parent `session_id`, no SessionStart: no per-worker brake or watchdog (code.claude.com/docs/en/hooks) |
| `/fleet-work` on desktop child sessions | No | by hand | coordinator | sidebar | none | start refused on automated turns; not scriptable; Windows SSH target fails (github.com/anthropics/claude-code/issues/105594) |
| Agent teams | No | teammates not resumable | the lead | CLI panes | none | experimental; not in Desktop or `-p`; no worktree isolation (code.claude.com/docs/en/agent-teams); about 7x a session's tokens with teammates in plan mode (code.claude.com/docs/en/costs) |
| Agent view `claude --bg` | Yes | supervisor restarts crashes; all stop at shutdown | none | `claude agents --json` | none | research preview; own worktree unless `worktree.bgIsolation: "none"` (code.claude.com/docs/en/agent-view) |
| Stdlib dispatcher, headless `claude -p` | Yes | relaunch with `--resume <id>` | AIMD (§5) | stream-json, status file | yes (`@auto-work`) | stay non-bare; set a permission mode (code.claude.com/docs/en/headless) |
| Kiro CLI instances | with a dispatcher | error record with `retryErrorType`, `--resume-id` | none | stream-json | native | V3 auto-upgrade dirties worktrees; trust prompt per folder (§4.1) |
| Kiro Crew | Yes | `session_retry`, `session_continue` | AIMD for sub-agents only | dashboard | Kiro only | Windows gaps; fail-open hook launcher; settings collision on Claude (§4.3) |
| Several hosts, one dispatcher each | Yes | per host | AIMD per host on shared throttles (§5.3) | tracker, per-host status files | yes | claim race (§2 item 2); no fleet-wide cap or view |
| CI-hosted workers (claude-code-action, `use_bedrock`; or self-hosted) | Yes | job re-run; transcript kept as artifact | concurrent jobs (§5.4) | job logs | no | 6 h per GitHub-hosted job, 5 days self-hosted (docs.github.com/en/actions/reference/limits) vs a 22.7 h median issue; credentials written to `credentials/` from a secret; default-`GITHUB_TOKEN` pushes trigger no CI (code.claude.com/docs/en/github-actions) |
| Kiro cloud sessions | Yes | none documented | 10 per user | the PR | Kiro only | no claim; `.kiro/` hooks *undocumented* (§4.1) |

**Recommendation: a standard-library dispatcher launching hardened headless workers.**

- Inference, from the table: the only option combining unattended running, survival of the coordinator, no
  coordination tokens, Bedrock, Windows and Kiro parity.
- The docs name it: "run the CLI as a subprocess with the `-p` flag and `--output-format json`"
  (code.claude.com/docs/en/agent-sdk/overview). The Agent SDK needs Python 3.10+ and a dependency
  (code.claude.com/docs/en/agent-sdk/hosting), which `tech-stack.md` forbids in shipped code.
- Cloud sessions, Projects, Remote Control and Channels are unavailable on Bedrock
  (code.claude.com/docs/en/claude-code-on-the-web, /claude-projects, /remote-control, /channels).
- The designed "Host supervisor" (`docs/reports/merge-velocity-chess-2026-10-25.md`, "Integration with the five
  wait-time changes and B–G") is built only in its resume half (`/supervise`, `src/hooks/supervisor.py`); "Start
  sessions for `needs-rework` and ready issues" is unbuilt. The dispatcher builds it, reusing `supervisor.py` `judge`.

**Worker shape** (Decision 11). (i) N looping `/auto-work` workers: a loop's DONE waits until every PR in
`QUEUED_PRS` has landed (`clients/common/docs/delivery.md` §3), `MODE: AUTO` holds the brake between issues, and none
of `/auto-work`'s three exits is a drain ("When you may stop"), so "drain, do not kill" (§5.3) has no stop path. (ii)
One `/work-issue <N>` process per slot, the dispatcher selecting from one snapshot: exit frees the slot, a drain starts
no process, `MODE: SINGLE_ISSUE` releases at `HANDED_OFF` (`clients/claude/docs/run-identity.md` §5), a context lasts
one issue, one SELECT per host. Kiro has no `work-issue` prompt (`clients/kiro/prompts/`). Under the steward a
`/work-issue` process also waits in `wait-landed` until its PR lands (`clients/claude/commands/work-issue.md` Step 8),
so the controller counts waiting workers apart from active ones. Recommended: (ii); (i) only for the measurement stage.

**What the dispatcher must pin** (code.claude.com/docs/en/headless unless noted):

- Start workers in the main checkout: credentials, `.locks/` and `.claude/worktrees/` are cwd-relative
  (`github_wrapper.py` `CREDENTIALS_FILE`).
- Never `--bare`: it skips hooks, binds no messaging inbox (code.claude.com/docs/en/cross-session-messaging) and "will
  become the default for -p in a future release".
- Set a permission mode (Decision 13): `-p` starts in Manual since v2.1.302; auto mode on Bedrock needs Sonnet 5+,
  Opus 4.7+, Haiku 5.5 or Fable (code.claude.com/docs/en/permission-modes).
- Settings through `--settings` or the settings `env` block, never shell exports: `CLAUDE_CODE_RETRY_WATCHDOG=1` keeps
  retrying 429/529 (code.claude.com/docs/en/env-vars); `crossSessionInbound` is irrelevant to headless workers.
- Read `system/api_retry`: `rate_limit` and `overloaded` shrink N; `authentication_failed`, `billing_error` and
  `account_on_hold` stop the fleet.
- **Liveness is the dispatcher's.** A `-p` run exits when its turn ends, waiting only for background commands,
  subagents, Monitor watches and self-paced `/loop` wakeups; session tasks fire "only while Claude Code is running and
  idle" (code.claude.com/docs/en/scheduled-tasks). Inference: the fixed-cron watchdog (`hooklib.py` `WATCHDOG_CRON`)
  never fires headless, and `/supervise` (`SendMessage`) has no live session to reach. The dispatcher relaunches each
  `due` run of `python .claude/hooks/supervisor.py scan --json` with `--resume`; headless workers skip the watchdog.
- Open, testable with one worker (§5.5 M8): does a blocking Stop hook keep a `-p` turn going? `-p` runs project hooks
  without `--bare`, and `claude -p "/goal …"` "runs the loop to completion", `/goal` being a session-scoped Stop hook
  (code.claude.com/docs/en/goal); Inference: the loop gate acts in `-p` too. `/goal` cannot share that prompt with the
  command, built-ins being recognized only at the start of a user message (`auto-work.md`, "Belt and braces"); §5.5 M8
  also tests it as the first `--input-format stream-json` message.

## 4. Kiro

### 4.1 Today's products

| Surface | Runs in parallel | Coordination | Issue intake | Source |
|---|---|---|---|---|
| Sub-agents | tasks in one session | DAG fixed upfront; no documented cap | none | kiro.dev/docs/custom-agents/subagents/ |
| Spec "Run all tasks" | tasks of one spec | dependency graph, waves | none | kiro.dev/docs/specs/ |
| Workflows (opt-in) | steps, each its own session | `parallel`, `watch` on a PR; at most 50 static steps | none | kiro.dev/docs/workflows/authoring/ |
| Agent Focus Mode (experimental) | IDE sessions | none | none | kiro.dev/docs/ide/experimental/focus-mode/ |
| Cloud sessions / Kiro Web | 10 concurrent cloud sessions per user; beyond 10 *undocumented* | none documented | `kiro` label or `/kiro` comment; "Kiro never merges changes automatically" | kiro.dev/docs/cloud-sessions/; kiro.dev/docs/web/github/; kiro.dev/docs/web/ |

Kiro's own parallel build "used separate Git worktrees", the main session relaying cross-component issues
(kiro.dev/blog/introducing-workflows/).

**Facts that touch the framework's Kiro port:**

- **"Four concurrent subagents" is unsourced.** `clients/kiro/prompts/auto-work.md`, two `clients/kiro/agents/` files
  and `prompts/setup-kiro.txt` state it; only a third-party V2-era post does
  (luizmachado.dev/en/posts/utilizando-sub-agents-com-o-kiro-cli).
- **The agent files are V2.** "CLI V3 ignores toolsSettings" (kiro.dev/docs/custom-agents/subagents/); the
  orchestrator JSON uses `toolsSettings.subagent` and a `preToolUse` matcher `execute_bash`, the V3 shell selector is
  `shell` (kiro.dev/docs/custom-agents/configuration-reference/). Whether the shell gates fire is *unverified*.
- **Auto-upgrade.** Since CLI 2.37.0 (2026-10-30) the V2-to-V3 agent upgrade rewrites agent files in place with a
  `.json.bak` (kiro.dev/changelog/cli/). Inference: every fresh worktree is dirtied unless the port ships V3 agents or
  sets `chat.enableAutoAgentUpgrade false`.
- **Headless without environment variables.** A stored login beats `KIRO_API_KEY`; a first message `@<prompt-name>`
  runs that prompt under `--no-interactive` from 2.33 (kiro.dev/docs/cli/headless/).
- **Sessions** are keyed by directory, one process each; concurrent sessions *undocumented*
  (kiro.dev/docs/cli/chat/session-management/). **Workspace trust** is asked once per folder from 2.33.0, so per
  worktree; a headless exemption is *undocumented* (kiro.dev/changelog/cli/page/2/).
- **No watchdog.** No StopFailure event and no cron trigger (kiro.dev/docs/hooks/types/; `clients/kiro/README.md`); V3
  Stop hooks can return `{"decision":"block"}` (kiro.dev/docs/cli/2x-reference/). Inference: the dispatcher becomes
  Kiro's watchdog via the stream-json error record and `--resume-id`.
- **Rate limits are unpublished**; users hit "run fewer sessions at the same time"
  (github.com/kirodotdev/Kiro/issues/12496). **Prior art:** Bugyo, kiro-cli sessions over ACP, one worktree each
  (github.com/Sannrox/bugyo).

### 4.2 Kiro Crew in depth

**Architecture.** One asyncio Gateway (port 5476, loopback by default) multiplexes chat, cron, webhook and bot sessions
onto ACP harnesses (KiroCrew `docs/architecture/overview.md`). Twelve harnesses include kiro-cli, KAS and Claude Code;
the default is KAS (`docs/system-specs/modules/harness-parity.md`). It needs a Kiro plan and sign-in, every reasoning
call costs credits (kiro.dev/crew/), and per-task cost is "hard to tell" (kiro.dev/blog/conductor-mode).

**Conductor mode.**
- Crew Mode in 0.3.0 (*unverified*), renamed Ultra Mode in 0.12.0 (2026-11-05, kiro.dev/changelog/crew/0-12/), GA as
  conductor mode in 0.13.0 (2026-11-19); not in LTS (kiro.dev/changelog/crew/0-13/).
- An append-only crew log (source of truth) from which the work and session ledgers rebuild (KiroCrew
  `src/kiro_crew/docs/work-ledger.md`); one worker *session* per item, "never a sub-agent"
  (`docs/system-specs/modules/crew-mode.md`).
- Items must be "Independent — it does not consume another item's output": no dependency field, rounds the only
  ordering, 32 open items per conductor, a per-goal `concurrency_cap` (`work-ledger.md`).
- `accept_eval` checks evidence (`pr_checks`, `pr_merged`, `git_commit`, `file`, `human_approval`); three failures
  reject an item. Worker and conductor fields are disjoint, "enforced by the tools rather than by a rule".
- Workers get neither the goal nor sibling items and "can't message each other directly"; a deterministic patrol skips
  the model turn when nothing needs attention (conductor-mode blog). Bot workers share the bot's memory; lessons are
  global by default (`src/kiro_crew/docs/memory-and-learning.md`).

**Pipeline conductor**, nearest to `/auto-work` at fleet scale: a generated kiro-cli agent with a `gh_issues` source,
one worker session per item, a 90 s patrol, `max_in_flight` 32, `credit_budget_per_item` 100; "Forge labels and
assignees are the cross-operator lock", like `start-issue`. Never offered in an agent roster
(`docs/system-specs/modules/pipeline-conductor.md`); Inference: internal tooling.

**Bots.** Persistent agents, each with a worktree on `crew/<bot>/<repo>` and its own memory; new bots start in Trust;
`max_workers` 1 to 32, 0 unlimited (kiro.dev/docs/crew/bots/how-bots-work/; `src/kiro_crew/docs/session-control.md`).

**Capacity.** AIMD starts at a ceiling of 32, halves on at least 2 corroborated pressure signals per 5 s sample, adds 1
per clean 30 s window, floor 1; provider 429s never cut host caps (`docs/system-specs/modules/adaptive-concurrency.md`).
Memory admission keeps 2 GB free after each start (`src/kiro_crew/docs/dynamic-subagent-sizing.md`). Both cover
sub-agents only; worker sessions get count caps (20 creates per 300 s, 500 live: `session-control.md`). Cross-host
admission is undocumented (`src/kiro_crew/docs/remote-crew.md`).

**Windows.** No Crew OS sandbox, no `service install`, no command crons, inert CPU limits; `kirocrew pod` via Task
Scheduler has "no restart on crash" (`docs/guides/windows-install.md`); for 24/7 the docs point to Docker, Kiro Cloud
or Linux (kiro.dev/docs/crew/running-24-7/).

**Maturity.** v0.14.0-rc.5 since 2026-11-26 (github.com/kirodotdev/KiroCrew/releases); about 1.8k open issues on
2026-11-29 (the Issues tab), one a P1 gateway segfault (github.com/kirodotdev/KiroCrew/issues/44699); a 25.7 GB
process leak fixed 2026-11-01 (github.com/kirodotdev/KiroCrew/issues/11789). Vendor claim: 1,000 PRs in a week from
30 to 50 sessions on 6 to 10 machines, conflict handling not described (kiro.dev/blog/software-factory-1000-prs/).

**Risks.** Tool calls auto-approved by default; the default sandbox leaves `~/.aws`, `~/.ssh` and `~/.config/gh`
readable (`src/kiro_crew/docs/security-model.md`). The Windows installer auto-updates, defeating pinning. Issue Radar
*replaces* assignee sets (`docs/system-specs/modules/issue-radar.md`), against the additive claim rule.

### 4.3 Integration options

| Option | Shape | Prerequisites | Verdict |
|---|---|---|---|
| D. Adopt the ideas | disjoint writer fields, code-checked acceptance with three strikes, deterministic patrol, AIMD plus memory admission, per-item budgets, a rebuildable log | none | **Recommended now** |
| A. Crew bots supervise kiro-cli workers | one bot per slot, the framework's `issue-work-orchestrator` agent, the tracker claim as lock | Linux or Docker; Kiro plan; kiro-cli selected explicitly; a fail-closed hook launcher (today `.kiro/hooks-bin/kiro_hooks.py` resolves from `os.getcwd()` and runs nothing if absent: `clients/kiro/agents/issue-work-orchestrator.json` `hooks`); exclusive claims (§2) | Pilot after the prerequisites |
| C. Bots for triage and pipeline health only | read-only triage bot, script crons, `ci-red-triage`; steward and watcher stay in CI | 24/7 Linux gateway | Optional |
| B. Crew drives Claude Code workers | `claude-agent-acp` adapter | the temp-dir block moved out of `.claude/settings.local.json`, where Crew withholds its tools or drops CLAUDE.md (KiroCrew `docs/system-specs/modules/claude-code-provider.md`; `src/hooks/gate_scoped_temp.py`); `permissions.allow` bypasses Crew's gate | Not now |

## 5. Host capacity

### 5.1 Sizing model

Inference, after Kubernetes requests and Kiro Crew's auto-sizing: N_host(t) = min over r ∈ {CPU, memory/commit,
process creation} of ⌊(Capacity_r − Background_r(t) − Reserve_r) / footprint_r,p95⌋, and N_fleet = min(Σ N_host,
the external ceilings of §5.4).

Why N moves (Inference): workers wait 66.5% of the time, but merges, compactions and suites burst, so p95 decides;
memory grows with age; antivirus and backups vary by hour; a CDK synth outweighs a Python suite; the desktop app adds
a GPU core and about 255 `git status` polls per session-hour (wait-time report, both figures).

Measured footprints: about 930 MB per session with children over about 20 macOS sessions; 25 Linux sessions at
10.61 GB summed RSS (github.com/anthropics/claude-code/issues/105268). On Windows desktop, 8 sessions held 121
`node.exe` and 34.5 GB committed on a 31 GB machine, idle sessions keeping their MCP servers
(github.com/anthropics/claude-code/issues/101376). "1 GiB RAM, 5 GiB disk, and 1 CPU per agent" is a floor
(code.claude.com/docs/en/agent-sdk/hosting). Before the hook migration a Bash call spawned a login shell of about 21
processes (`prompts/setup-claude.txt` changelog 2026-10-03); per-gate CPU costs are recorded in no repository file.

### 5.2 Signals a standard-library controller can read

- **Windows** via `ctypes`: CPU busy and privileged share (GetSystemTimes); commit, free memory, process count
  (GetPerformanceInfo); queue length from a long-lived `typeperf -si 5`; per-worker CPU-s and process creations from
  Job Objects (learn.microsoft.com, §9).
- **Linux**: `/proc/pressure/*` (docs.kernel.org/accounting/psi.html) and the runnable count in `/proc/loadavg`.
- **Workload latency**: suite-slot wait; a canary `git status` against a low-N baseline. **External throttles**:
  429/529 retries, `x-ratelimit-remaining`, CI queue time.
- **Stop signals, not congestion**: 401/403 (17 turns killed this way idled 95 h, wait-time report); an Anthropic
  self-set spend limit (HTTP 400) or tier spend cap (429 `enforced_spend_limit_reached`, no retry-after:
  platform.claude.com/docs/en/api/rate-limits).
- **Candidate thresholds**: ready threads per processor above 2 "with some frequency" (techcommunity.microsoft.com);
  free memory below 5% of RAM; a canary ratio above 1.5 (Netflix Gradient2 tolerance).

### 5.3 Admission control (research level)

1. **Actuator.** A worker takes a slot before SELECT and claim and releases it at process exit (worker shape, §3): OS
   file locks like the suite semaphore, but counting every held slot. `SuiteSlot.try_acquire` scans only `range(cap)`
   and the cap is fixed in `__init__`, so lowering it neither stops admission nor reaches waiters.
2. **AIMD on a small integer.** +1 after a green period, only while the limit binds
   (github.com/Netflix/concurrency-limits); −1 on sustained yellow; halve on red (rfc-editor.org/rfc/rfc5681). Smooth
   with an EWMA and hold a dwell time: the kubelet's 5-minute transition period exists "to protect against oscillation"
   (kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/).
3. **Floor 1; ceiling** = min(operator cap file, memory ceiling, N_tpd, N_forge), N_tpd = ⌊TPD_remaining ÷ (quota
   tokens per worker-hour × hours to reset)⌋ (rate from §5.5 M5), N_forge likewise from `x-ratelimit-remaining`. A
   daily quota is a budget, not a congestion signal: AIMD sees it only as throttling once spent, when every worker stops
   until the reset (§5.4). A configured ceiling only narrows the auto-sized value, as in Kiro Crew
   (kiro.dev/docs/crew/features/subagents/).
4. **Slow start, one admission per epoch.** Lagging signals overshoot: ninja on the damped load average peaked at load
   562, make 4.4 on the runnable count at 132 (github.com/ninja-build/ninja/issues/2218; lwn.net/Articles/913253/).
5. **Drain, do not kill.** A lower limit stops new claims only; with a 22.7 h median issue span (wait-time report),
   fast relief comes from inner actuators (the suite cap, deferring heavy steps). Last resort: shed the youngest worker
   with a clean `issue release`, like GNU parallel's `--memfree` (gnu.org/software/parallel/parallel.html).
6. **Across hosts**, each runs its own AIMD on the shared throttles; AIMD converges to a fair split under equal
   feedback (cs.wustl.edu/~jain/papers/cong_av.htm). Fit the Universal Scalability Law to issues per hour
   (arxiv.org/abs/0808.1431); Inference: conflicts and rebases are its coherency cost.

Inner-limiter gap: named-file test runs take no slot yet spawn xdist workers (`run_tests.py` `build_command`, `main`).

### 5.4 External limits that cap N whatever the host

| Limit | Value | Source |
|---|---|---|
| Bedrock Opus 5.5 TPM | global cross-region 30M per source Region, adjustable; on-demand 15M, not adjustable | docs.aws.amazon.com/general/latest/gr/bedrock.html |
| Bedrock tokens per day | 700M cross-model, per account per Region; listed not adjustable, support raises it with TPM | same; docs.aws.amazon.com/bedrock/latest/userguide/quotas-runtime.html |
| Bedrock counting | input + `max_tokens` reserved at start; output burns down 10x; cache reads free | docs.aws.amazon.com/bedrock/latest/userguide/quotas-token-burndown.html |
| Anthropic API, Start tier Opus 5.5 | 4,000 RPM, 2M ITPM, 400k OTPM; ramp limits; spend caps $500 / $1,000 / $200,000 a month | platform.claude.com/docs/en/api/rate-limits |
| Subscription | one pool; "ten agents in parallel uses quota roughly ten times as fast" | code.claude.com/docs/en/agent-view |
| GitHub REST | 5,000/h per user across tokens; `GITHUB_TOKEN` 1,000/h per repo; content creation 80/min, 500/h | docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api |
| GitHub-hosted jobs | Free 20, Pro 40, Team 60, Enterprise 500 concurrent | docs.github.com/en/actions/reference/limits |
| GitLab.com | 2,000 requests/min per user; proposed Free 5,000/h planned for January 2027 | docs.gitlab.com/user/gitlab_com/rate_limits/ |
| Merge steward | one batch in flight, `batch_size` 4 by default (`STEWARD_DEFAULTS`); overlapping PRs deferred; with a 55-min CI about 26 landings/day at one PR per batch (24 h ÷ 55 min), about 104 at four, against about 24 arrivals | `merge_steward.py` `Steward.tick`, `plan`; merge-velocity report |

Inference from these:
- **The daily Bedrock quota can bind first.** Ten workers at about 60k quota tokens a minute (3 requests × (5k input +
  1.5k output × 10)) use about 864M a day, above the 700M default. The per-day count is "estimated based on on-demand
  pricing" and varies with "cache usage" (docs.aws.amazon.com/bedrock/latest/userguide/quotas-runtime.html), so M5
  measures it before it sets a default. `CLAUDE_CODE_MAX_OUTPUT_TOKENS` lowers the reservation;
  AWS's example drops the initial deduction from 36,000 to 5,250 for the same final charge.
- **The forge budget binds at modest N.** `wait-landed` makes about 360–480 calls an hour per waiter: 10–13 waiters
  exhaust 5,000/h. Steward ticks (about 2 calls per queued PR plus 3 per evaluated PR) pass `GITHUB_TOKEN`'s 1,000/h at
  a queue of 100–150. `http_json` raises on 403/429, so a rate-limited `wait-landed` exits 1, outside its 0/10/11
  contract (`Steward.wait_landed`).

### 5.5 Measurements needed before defaults

**M1** host at N = 0 for 24 h. **M2** p95 footprint per worker by phase and age, desktop vs headless (Job Objects).
**M3** step test at N = 1, 2, 3 …, each through a suite run, fitted to the USL (knee N*). **M4** M3 at other hours.
**M5** quota tokens per worker (CloudWatch, `InvocationThrottles`) and the account's real TPM/TPD. **M6** forge calls
per issue (`x-ratelimit-used`). **M7** train failure rate, landings per worker-day. **M8** one headless worker run to
DONE (the Stop gate in `-p`). **M9** the controller's own cost.

## 6. Dependencies and cross-issue visibility

The steward covers the late end: trains, `Depends-on: #<PR>`, overlap-aware batches, `queue-conflict` drops. Late
conflicts cost 31 chess sessions 99 re-syncs and 98 `code-merge-reviewer` dispatches (merge-velocity report, "Branches
drift and collide").

### 6.1 Catalogue

| # | Mechanism | Prior art | Change in the framework |
|---|---|---|---|
| M1 | Blocked-by graph read at LOAD_ISSUES | GitHub dependencies, GA 2025-08-21 (github.blog/changelog/2025-08-21-dependencies-on-issues/); GitLab `blocks` is Premium/Ultimate (docs.gitlab.com/user/work_items/linked_items/); Zuul DAG (zuul-ci.org/docs/zuul/latest/gating.html) | Readable today: wrapper `call issues/list-dependencies-blocked-by --path issue_number=<N>` (`families/issues.py`, `commands/call.py`); at 10k one call per issue is 10,000 calls against 5,000/h: read the SELECT shortlist, or add a paged GraphQL `Issue.blockedBy` record; `Blocked-by: #N` text on GitLab Free |
| M2 | Edges proposed at intake and CLASSIFY | detectors confuse link types (arxiv.org/abs/2204.12893) | advisory until confirmed |
| M3 | Intent at spec approval | Copilot's agent opens a draft PR shortly after assignment (docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/troubleshoot-coding-agent) | Push the branch at spec approval (Decision 4); a draft PR needs a CI draft filter: `[skip ci]` leaves required checks Pending (docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs), and the steward fails an enqueued draft (`Steward.eligibility`) |
| M4 | Footprint lines and a lease on the issue | Mergify scopes, file patterns or build-system data (docs.mergify.com/merge-queue/monorepo/) | `footprint:` and `footprint-lease-until:` lines from `tasks.md` `Files:`; SELECT orders around live leases |
| M5 | Exact merge check between in-flight branches | Crystal's speculative merging; MergeGym | `git merge-tree --write-tree` against sibling branches and queued PR heads at Remote Sync; Git 2.38+, `--stdin` from 2.39 exits 0 for both outcomes, so parse each status (git-scm.com/docs/git-merge-tree) |
| M6 | Stacking | Zuul `Depends-On`, Gerrit chains | branch off the blocker's PR head with `Depends-on`; also fixes a loop branching off a trunk without its own queued PRs (`delivery.md` §3; PREPARE 2) |
| M7 | Interface section in tier M/L specs | ParallACT | siblings see symbol-level changes |
| M8 | Derived read-only work board | Crew's work ledger | the dispatcher alone renders one pinned issue, like `delivery-status` (`agent-state-convention.md` §1c) |
| M9 | Fewer hot files | news fragments | exempt `merge=union` paths from the steward overlap test; fragment the docs map, `CONTRACT_VERSION`, setup-prompt changelogs |
| M10 | Conflict-minimising selection | Cassandra (web.engr.oregonstate.edu, ICSE 2013) | top issue disjoint from leases and open blockers; greedy first |

**Evidence that decides between them:**
- **Disjoint files are no guarantee.** In MergeGym, 79 of 167 textual conflicts (47.3%) across 715 PR pairs had
  disjoint authored file sets (base drift). A hard footprint gate removed a median 91.7% of collisions at 65% longer
  makespan; an exact `merge-tree` replay took a median 0.02 s (arxiv.org/abs/2610.04779). Inference: M5 beats a hard
  M4, and authored-diff footprints, the steward's `pr_files` test included, miss base-drift conflicts.
- **Reading sibling specs beats chatting.** In ParallACT, contradictory-task success fell from 62% (single-agent
  oracle) to 16%; message channels reached 20–22%, each agent given its partner's full requirement verbatim 56%
  (arxiv.org/abs/2611.00314). Inference: M3 and M7 matter more than messaging.
- **Messaging is a notice, not the record.** Same-machine cross-session messages work on Bedrock from v2.1.248, at
  most 50 queued; cross-machine needs Remote Control, absent on Bedrock (code.claude.com/docs/en/cross-session-messaging).

### 6.2 Recommended combination, by scale

1. **Two to five workers, one host:** M4 as a SELECT ordering input; M5 against local sibling refs (worktrees share
   refs, nothing to push); at CLASSIFY and design, the specs of overlapping in-flight siblings read from those refs
   (`git show <sibling-branch>:.claude/specs/<feature>/`, ParallACT at zero cost); M1 read-only.
2. **Several hosts:** add M3, M5 against pushed branches, M1 edges written at intake and CLASSIFY, M6.
3. **Many workers:** add M8 and M10 in the dispatcher, M7 mandatory for tiers M and L, steward batches by scope. The
   tracker stays the cross-host source of truth; Crew ledgers and agent-team task lists live on one host.

### 6.3 What works against visibility today

Step 5's "Do NOT push it on its own" keeps the spec local for up to the 24 h tier-M tripwire (Inference from
`proportionality.md`, "Time tripwires"), while its issue comment names a branch not yet on the remote. Dependencies are
judged from prose; `Depends-on` exists only on PRs. Conflicts first surface at train build; Remote Sync rebases on
trunk, never against siblings.

## 7. Other issues going forward: ranked risk register

N columns are Inference unless cited.

| # | Risk | N=5 | N=50 | N=500 | Evidence | Mechanism or gap |
|---|---|---|---|---|---|---|
| 1 | Claim races across hosts on one login | locks hold in a clone | duplicates at fleet start; all rank one snapshot | tracker fails as lock service | `claim.py` `_claim_is_held_by_another`; GitLab `release_issue` | **Gap:** ordered claim record, or one identity per worker (Decision 3) |
| 2 | Cost runaway | subscription windows | runaways × 50 | needs budgeting | multi-agent systems use about 15x chat tokens (anthropic.com/engineering/multi-agent-research-system); 16 agents cost about $20,000 (anthropic.com/engineering/building-c-compiler); `src/` reads no cost | **Gap.** `--max-budget-usd` is print-mode only; "spend can pass the cap" (code.claude.com/docs/en/cli-reference) |
| 3 | Steward batch collapse | fine | arrivals exceed about 26/day; unbounded queue | — | `Steward.plan` defers any overlap; 31 of the last 40 merges changed the ledger or docs map (§1 g); a retried culprit heads the next batch, so a deterministic failure lands nothing (`after_red_train`) | **Gap:** exempt union files; retest without the culprit, as merge trains do (docs.gitlab.com/ci/pipelines/merge_trains/) |
| 4 | Red deploy blast radius | forward fix | landings/h × time to restore | must be automatic | 37 landings into red over 50 h, culprit known in 3 h (red-pipeline §1–2) | **Gap:** no revert; the wrapper refuses `revertPullRequest` by design (`github_api/graphql_only.py`); options F1/F3 |
| 5 | One write token reads untrusted issue text | one token | × 50 | × 500 | a public issue hijacked an agent via the GitHub MCP server (invariantlabs.ai/blog/mcp-github-vulnerability); no injection handling in `clients/`, `prompts/`, `templates/`, `src/hooks/` | **Gap:** repo-scoped token, hidden-character filter, read-only triage split |
| 6 | Forge API budget | ok | 10–13 waiters exhaust 5,000/h | exhausted | §5.4 | **Partial:** wrapper backoff; none in the steward |
| 7 | Host saturation | 8 bounded suites saturate 8 vCPU; queueing near 5 | multi-host | — | §5.1 | **Partial:** static semaphore |
| 8 | Human decision bottleneck | five windows | questions outpace answers | needs an inbox | 131 of 1,318 build hours waited for a human (wait-time report); review time +441.5% (faros.ai/blog/ai-acceleration-whiplash-takeaways) | **Partial:** batched questions, `needs you` titles; no fleet inbox |
| 9 | Semantic conflicts passing CI | rare | grows with pairs in flight | dominant | green trains of #566 and #1494 broke the deploy (red-pipeline R5) | **Partial:** trains; F5 unbuilt |
| 10 | Flaky tests amplified | nuisance | many fixers, one flake | constant red trains | `tests-must-not-fail.md` forbids the flake excuse | **Partial:** one culprit retry; no flake owner |
| 11 | Test gaming | review catches | copied fleet-wide | — | over 79% of Claude models' cheating edits tests; hiding tests drops it to near zero (arxiv.org/abs/2510.20270) | **Gap:** no check on edits to existing tests outside the task's files |
| 12 | Prioritisation, fairness | irrelevant | herding; hard issues starve | needs a dispatcher | 20 agents with locks gave "the effective throughput of two or three" (cursor.com/blog/scaling-agents) | **Gap** |
| 13 | Backlog self-amplification | visible | spawn ratio decides | same | 60% of issues spawned (`issue-filing-discipline.md`) | **Covered** (`issue-filing-gate`) |
| 14 | Model and version drift | consistent | mixed | mixed | aliases "update over time" (code.claude.com/docs/en/model-config); nothing pinned; Kiro agents ship `"model": null` | **Gap** |
| 15 | Observability and audit | titles | per-host views break | telemetry | Bedrock cost needs OpenTelemetry or a gateway; transcripts kept 30 days (code.claude.com/docs/en/costs) | **Partial** |
| 16 | Disk per worktree | — | about 1.5 GB per CDK venv | — | `per-worktree-venv.md` §6; its run cap is prose only | **Gap** |
| 17 | Backlog size breaks SELECT | fine | N × ~100 list pages per iteration at 10k | ranking impossible in context | `issue-work-orchestrator.md` discipline A | **Gap:** a dispatcher-held ranked queue |
| 18 | Framework upgrade under a running fleet | the shared checkout moves under its workers | each worker refused at turn end until it acknowledges | — | `gate_issue_loop.py` contract handshake, framework freshness; `keep-git-clean.md` "The one sanctioned move" | **Gap:** a rolling upgrade (§8 stage 4) |

Also: GitHub ignores `merge=union` server-side and `pull_request` workflows skip a conflicted PR
(github.com/orgs/community/discussions/9288; docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows),
so a ledger-only conflict still blocks PR CI.

## 8. Recommended path in stages

1. **Fix now** (small and clear, fix-first rule): the four-subagent wording (§4.1); every stale text of §2 item 5; the
   `delivery-status` issue the docs call open and the code keeps closed (`merge_steward.py` `_status_issue`); a
   fail-closed Kiro hook launcher.
2. **Make N copies of `/auto-work` safe** (prerequisite for every option): exclusive claim (an ordered record with
   host, run id and time; a sole-assignee check only with separate identities) and guarded release; a mechanical
   heartbeat with a declared bound and a cross-host lease; blocked-by edges for the SELECT shortlist through `call`;
   deterministic Kiro run identity; V3 Kiro agents.
3. **Measure** M1–M9 on one host with workers started by a throwaway script; record tokens per issue by tier.
4. **Build the dispatcher** (stdlib): slots, AIMD, `--resume` restarts, per-issue and daily budgets, stop-all, a
   rolling framework upgrade (drain, fast-forward once, restart), a status file, a thin `/fleet-work`.
5. **Visibility and delivery:** §6.2 levels 1–2; steward: exempt union files, retest without the culprit, back off on
   403/429; revert first (F1) and an environment-health state (F3) before landings rise.
6. **Defer** the work board and conflict-minimising selection (until several hosts run), a Kiro Crew pilot, GitHub App
   tokens, webhook-driven waits. Drop agent teams, desktop coordinators and Claude cloud sessions as substrates (§3).

### Decisions for you

Decided 2026-12-19: the operator answered these 13 decisions and three more, one at a time; the questions, the
verbatim answers and what each settled are in `docs/reports/fleet-keeper-design-2026-12-04.md` §9. The list below is
the question set as first asked.

1. **Where the keep-alive loop lives.** (Recommended) Stdlib dispatcher plus thin `/fleet-work`: unattended, no
   coordination tokens, Kiro parity. · LLM coordinator on desktop child sessions: cannot refill slots unattended. ·
   Agent-view daemon (the fallback): research preview; with `bgIsolation: "none"` a session "still asks before
   committing or switching branches" (code.claude.com/docs/en/agent-view).
2. **Worker runtime.** (Recommended) Headless `claude -p`: scriptable, resumable, hooks run; no titles. · `claude
   --bg`: command expansion undocumented. · Desktop sessions: visible; manual restarts.
3. **Forge identity and claim.** (Recommended) One identity plus an ordered claim record: each claimer posts `claim:
   <host> <run-id> <ISO time>`, re-reads, and goes on only if its record is the earliest live one; a release removes
   only its own. A sole-assignee check cannot separate two workers on one login, both `me` (`claim.py`
   `_claim_is_held_by_another`), and `--strict` is still read-then-write. · One identity per worker or host (bots,
   GitHub App tokens): the assignee check then separates workers; more setup. · Unchanged: one host only.
4. **Spec visibility.** (Recommended) Push the issue branch at spec approval, no PR: CI here runs only on `push` to
   `main` and on `pull_request` (`.github/workflows/ci.yml` `on:`), so it costs no run; Step 5's "A push triggers a CI
   run" holds where branch pipelines run (GitLab, unless `workflow:rules` excludes them). · Draft PR: listed, but
   `ci.yml` runs on drafts and `templates/ci/` has no draft filter (M3). · Push-once: free, invisible.
5. **Footprint rule.** (Recommended) Ordering input plus exact `merge-tree` check: catches base drift. · Hard
   exclusion at SELECT: 65% longer makespan in MergeGym. · Tie-break as today.
6. **Budgets.** (Recommended) Per-issue and daily fleet caps plus stop-all in the dispatcher. · Provider caps only:
   the whole fleet stops at once. · None.
7. **Kiro Crew.** (Recommended) Adopt the ideas only: no 0.x dependency. · Linux pilot over kiro-cli: a native Kiro
   supervisor, one more platform. · Triage only: small gain.
8. **Delivery mode for fleets.** (Recommended) Require `merge: steward` when N > 1: no self-cancelling trunk CI. · Allow
   `direct` up to N = 2: simpler; in `direct` chess saw 29 of 34 trunk runs cancelled (merge-velocity report). This
   repository runs `direct` (`CLAUDE.md` "This project"), so the first option means adopting the steward here first.
9. **Steward throughput past about 20 workers.** (Recommended) Exempt union files, retest without the culprit: small
   change. · Concurrent batches: redesign. · Native merge queue or trains: GitHub Enterprise Cloud or org-owned public
   repos only (github.blog/changelog/2023-07-12-pull-request-merge-queue-is-now-generally-available/);
   GitLab Premium.
10. **Model pinning.** (Recommended) Full model id in managed settings, recorded per run: drift is detectable. ·
    Aliases: newest model, silent changes.
11. **Worker shape.** (Recommended) One `/work-issue <N>` per slot, the dispatcher selects: slot = process, clean
    drain. · N looping `/auto-work`: needs a drain exit; holds a process until every queued PR lands.
12. **Where workers run.** (Recommended) One host now, the dispatcher host-agnostic so a second host adds a dispatcher.
    · Several hosts now: needs the exclusive claim first. · CI-hosted or cloud workers: a 6 h job limit, per-job
    credentials.
13. **Permission mode for unattended workers.** (Recommended) `--permission-mode auto --permission-prompts none` plus
    the project allowlist: a classifier reviews each action of a worker reading untrusted issue text (§7 risk 5;
    code.claude.com/docs/en/headless). · `bypassPermissions`: no check at all. · `dontAsk` plus an allowlist:
    deterministic, every unlisted call denied.

## 9. Sources

Every source is cited inline, URLs without `https://`; the abbreviated ones in full:
https://code.claude.com/docs/en/claude-projects · https://code.claude.com/docs/en/remote-control ·
https://code.claude.com/docs/en/channels ·
https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getsystemtimes ·
https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-performance_information ·
https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects ·
https://techcommunity.microsoft.com/blog/askperf/an-overview-of-processor-bottlenecks/372650 ·
https://web.engr.oregonstate.edu/~sarmaa/wp-content/uploads/2020/08/2486788.2486884.pdf (Cassandra).
