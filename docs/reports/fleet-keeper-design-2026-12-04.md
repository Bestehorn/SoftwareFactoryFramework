# Running issue workers without starting sessions: the fleet keeper (2026-12-04)

**Scope.** A design, not an implementation, for the operator's vision: one entry point that works the backlog through
one sub-session per issue, as many at once as the host's spare capacity allows, re-assessed whenever one finishes, with
no session ever started by a person. Method: four independent designs (an operating-system-scheduled tick, a long-lived
host supervisor, forge CI runners as the pool, a `/auto-work` model session as the parent), scored by three judges
(operator, reliability, framework fit), synthesized, then attacked by an adversarial critic whose twelve findings are
folded in below. All three judges picked the scheduled tick; the critic's fixes move its loop into one long-lived
standard-library process, which is the runner-up's strength. Evidence base: `docs/reports/parallel-issue-workers-research-2026-11-29.md`
(cited as "research"). "Inference:" marks reasoning. Nothing was changed.

## 1. The design in brief

The operating system keeps the fleet alive, not a Claude session. One small standard-library process per host, the
**keeper** (`python scripts/fleet.py keep`), is started by Windows Task Scheduler at boot and at logon (a systemd user
service on Linux) and restarted when it dies. Once a minute it runs a **tick** built like the merge steward's "ONE
TICK" (`src/payload/scripts/merge_steward.py` docstring): every decision is re-derived from the tracker and the run
files, so a keeper that crashes loses nothing. A tick samples the host, sets the host's worker limit L, and fills free
slots. A slot runs one issue as a headless **leg**: `claude -p "/work-issue N --fleet"`. A leg ends at every wait (PR CI,
the merge queue, the trunk run, a question) with `Phase: PARKED`; the keeper resumes the same conversation with
`claude -p --resume <session-id>` when the tracker shows the event. Slots are used only for active work.

**Every worker is a session of a client application.** A leg is a Claude Code (or Kiro) session in the client's
command-line mode: the same program, settings, model access path (here Amazon Bedrock), hooks, rules and project
instructions as an interactive session of that client. The keeper calls no model and holds no model credentials; it
only starts, resumes and stops client sessions, the step a person would otherwise take by opening one. `fleet.py
install` checks that the client's command-line mode reaches the model through the configured access path.

**Kept from the vision:** one entry point (`/auto-work` in a fleet-enabled project ensures the keeper is installed and
running, then shows its status); one sub-session per issue; their number set by spare capacity; a re-assessment when one
finishes and every few minutes. **Improved:** nobody ever starts a session, including after a reboot, an API error or
an answered question; a waiting issue costs no slot and no tokens; the operator answers on the issue.

**Dropped:** a model session as the parent. Inference from research §1(b) and the desktop app's tool contract: the app
refuses to start sessions on any turn the user did not type, continues a parent only when none of its children is
still working (so it cannot refill one free slot), and a watchdog-resumed turn is automated, so after the first API
error the parent can never start a child again. A model parent also spends tokens on deterministic work and does not
return after a reboot.

## 2. The pieces

| Piece | What it is | Started by | State |
|---|---|---|---|
| Boot task | Task Scheduler, Password logon type (the Windows password is stored once at install; S4U has "no access to either the network or encrypted files", learn.microsoft.com principal-logontype); RestartOnFailure 3 times; no per-minute repetition, so a changed password costs one failed logon per boot, not 1,440 a day | `fleet.py install` | none |
| Logon task | InteractiveToken; every 5 minutes checks the keeper's heartbeat file and starts or replaces a dead or hung keeper; reports the boot task's last logon failure on the board | `fleet.py install` | none |
| Keeper | `fleet.py keep`: one per host for all projects (host lock `~/.claude/fleet/host/keeper.lock`). Runs the tick loop, parents every leg in a Job Object (KILL_ON_JOB_CLOSE), holds `ES_CONTINUOUS \| ES_SYSTEM_REQUIRED` while any issue is in flight (active or parked), owns a console, writes a heartbeat file every tick | the tasks | host: samples, `capacity.json` (L, reason, learned footprints), the `STOP`, `DRAIN`, `PAUSE` files; all in gitignored paths |
| Tick | the loop body: reconcile, decide L, admit, resume, publish; a 5-minute internal deadline; three failing ticks → safe mode (status only), left after K healthy ticks | the keeper, every minute and at each leg exit | per project: `.claude/agent-state/fleet/` (an issue cache and `events.jsonl`, rebuildable from the tracker and run files) |
| Leg | `claude -p` in the main checkout (credentials, `.locks/` and worktrees are cwd-relative: research §3): `--session-id S` or `--resume S`, `--output-format stream-json --verbose --permission-mode auto --permission-prompts none --settings <fleet settings> --model <pinned id> --max-budget-usd <issue remainder> --max-turns <cap>`; never `--bare` | the keeper | the unchanged run-identity contract `runs/<S[:8]>/`, the transcript, a stream log |
| Tracker | the claim; `needs-answer`; a `fleet-status` board issue with one comment and heartbeat per host; `fleet-stop` / `fleet-drain` labels | — | everything another host or a person needs |
| Fleet watch | a scheduled CI workflow: flags a host whose board heartbeat is stale and releases its claims after `lease_hours` | CI | none |

**Fleet settings** (a settings file's `env` block, never shell variables): `CLAUDE_CODE_RETRY_WATCHDOG=1` ("retries
transient capacity errors indefinitely", Agent SDK reference; code.claude.com/docs/en/env-vars),
`CLAUDE_CODE_RETRY_WATCHDOG_MAX_WAIT_MS=1800000` (a per-request bound, so an outage ends a turn), a lowered
`CLAUDE_CODE_MAX_OUTPUT_TOKENS` (the Bedrock quota reserves `max_tokens` at request start: research §5.4),
`permissions.denyInsteadOfPrompting: true`.

**Hook check.** The keeper aborts a leg whose stream lacks the framework's SessionStart hook events (they precede
`system/init`, code.claude.com/docs/en/headless) or its new `runs/<S[:8]>/`: `--bare` "will become the default for -p
in a future release" (same page) and would silently drop every gate. The Claude Code version is pinned.

**Session ids.** The keeper draws a uuid4 and redraws if `runs/<S[:8]>` exists, removing the run-id collision of
research §2 item 6 for fleet runs.

## 3. How it runs

**Install once.** `python scripts/fleet.py install`: writes host-local config under `~/.claude/fleet/` (never into the
checkout, so the framework fast-forward stays possible), creates the labels and the board issue through the wrapper,
registers the two tasks (asking for the Windows password once), runs `selftest` (locks exclude each other, a job kill
takes the whole `claude` tree, the Claude Code version, a `--bare` credential probe, the power plan's sleep settings),
starts the keeper. L starts at 1.

**Steady state.** Every minute a host sample; every 5 minutes, or at once after a leg exits, a forge pass:
`STOP`/labels and `call rate-limit/get`, reconcile, admit, publish. Admission order: (1) due resumes (event arrived,
answer found, API pause over); (2) `needs-rework` and `needs-closeout`; (3) at most one new issue, chosen
deterministically by priority labels and age, with blocked-by edges read for the shortlist only (`call
issues/list-dependencies-blocked-by`, declared in `github_api/families/issues.py`). Prompts carry issue numbers and
ids, never issue text. Parked PRs are checked with one batched `check-landed <pr> <pr> …` (`merge_steward.py`,
`nargs="+"`). Inference: about 25 forge calls a pass with ten parked issues, against 360–480 calls an hour for each
`wait-landed` waiter today (research §5.4).

**A leg parks and resumes.** At a wait the leg appends `Phase: PARKED` and `PARKED_ON: ci <run> | landing #<PR> |
trunk <run> | approval #<PR> | answer` and ends with its SESSION verdict. The Stop gates accept PARKED only for `MODE:
SINGLE_ISSUE_FLEET` while the keeper records the leg as its own (no live keeper, no release). When the event arrives
the keeper resumes S with `/continue-work [fleet] <event>`. QUEUED stays a non-release (`clients/common/docs/delivery.md` §3).

**A worker finishes.** The kernel frees the slot, the keeper reads the run's last fields by the hooklib rules (DONE or
HANDED_OFF closes the record; PARKED records the watch; unreleased schedules a resume; three clean exits without
progress become `needs-answer`), then decides L again and refills the slot if L allows.

**A worker needs an answer.** The leg posts the question on its issue, adds `needs-answer`, records `AWAITING_USER`,
keeps claim and branch, and parks on `answer`. The board lists open questions. The operator comments on the issue from
any device (or `fleet.py answer N "..."`). One `call issues/list-comments-for-repo --query since=<oldest open
question>` per pass finds it. It counts only from a login in `answerers` that is not the fleet's login; a **separate
fleet forge login** is a precondition, because `issues/create-comment` is not gated (`github_api/commands/call.py`
`GATED_OPERATIONS`) and any comment by a shared login would pass as the operator's. After `answer_hold_hours` the claim
is released (question, label and branch stay), and a fresh leg picks the issue up first when the answer arrives.

**API errors and outages.** Per request, Claude Code retries 429/529 up to the 30-minute bound; then the leg exits
unreleased. Two legs failing in one category, or a failing `--bare` probe, set a **host PAUSE** that probes with a
capped backoff forever and consumes no per-issue attempt. Otherwise the per-issue backoff of `supervisor.py` `judge`
(5 min, then 15 × 2^(n−1), at most 6) applies, counted only while other legs succeed. `authentication_failed` and
`cloud_credential_error` pause the host until the credential is refreshed (no session opened); `billing_error` and
`account_on_hold` stop the fleet. Push and forge credential failures are host PAUSE kinds too, shown once on the board,
not one question per issue. Measured cost of today's alternative: 17 API-error turn deaths idled a median 7.5 h (wait-time report).

**Stopping a leg.** Cooperative, through the hook layer the framework owns: the keeper writes `~/.claude/fleet/stop/<S>`,
a fleet-mode PreToolUse gate refuses further tool calls with "park now", and the leg parks on `drain`. A hard job kill
follows only after a bound (15 minutes); its resume first repairs the worktree (a stale `index.lock`, an unfinished
rebase) and then continues. Inference from learn.microsoft.com GenerateConsoleCtrlEvent: a console control event does
not reach a detached process, so it is not the stop channel. A per-session lock keeps S from ever running twice.

**Reboot and sleep.** The boot task starts the keeper before anyone signs in; no admission until the tracker's claims
match the local records; interrupted legs resume without counting as failed attempts; L restarts at min(previous, 2).
The keeper's execution state stops idle sleep while issues are in flight, and the tasks set WakeToRun and allow battery
starts. Inference: without this, a host whose legs are all parked on CI would sleep and resume nothing until morning.

**Capacity drops.** L goes down within minutes; running legs drain, not die. Shedding happens only when available memory
stays under 5%: the youngest leg (preferring one in a wait) is stopped cooperatively and resumes first when L rises.

**A framework upgrade.** Each pass the keeper checks `hooklib.framework_stale_cached` (no process spawned). On a change it
sets DRAIN: no admissions, legs park at their next wait, and fleet-mode branches of `gate_reinject.py` and
`gate_issue_loop.py` tell legs that the keeper, not they, fast-forwards the checkout. With no active leg it runs the
sanctioned `git merge --ff-only` of the clean, strictly-behind main checkout (`keep-git-clean.md`). If that precondition
fails at `drain_max_hours`, it lifts DRAIN, keeps running on the old toolchain and posts the blocker once.

**A second host.** Same install. Hosts share only the tracker: the claim becomes exclusive first (an ordered claim
record, or the per-host login), each host edits only its own board comment (its lease), candidates are ordered by a
rendezvous hash of issue and host, a parked issue resumes on the host holding its transcript, and the fleet watch
releases a dead host's claims after `lease_hours`.

## 4. The capacity rule

**Signals.** Each minute, a 10-second burst of 2-second samples: on Windows through `ctypes` (GetSystemTimes,
GlobalMemoryStatusEx, GetPerformanceInfo), on Linux `/proc/stat`, MemAvailable and `/proc/pressure/*` (research §5.2).
Per leg, every 30 s from its Job Object: peak memory, CPU seconds, processes. From the streams: `system/api_retry` by
category, permission denials. From `suite_semaphore.py`: each wait for a suite slot. From the forge: `/rate_limit`.

**A leg's peak is learned, not read off the current moment.** A waiting worker uses almost nothing and then spikes when
it runs tests, so "free right now" overbooks the host. Footprint = p95 of the Job Object peak over the last 20 legs,
seeded at 2 GB until five are measured (references: about 930 MB per session, eight Windows desktop sessions committing
34.5 GB: research §5.1).

**Decision, each forge pass, over the last 15 minutes** (defaults until measurements replace them):

| State | Condition | Action |
|---|---|---|
| Red | available memory p5 < 8%, commit p95 > 92%, Linux memory pressure > 10, or 3+ throttles | L = max(1, ⌊L/2⌋); no increase for 30 min |
| Yellow | CPU p95 > 90%, available memory p5 < 15%, suite-slot wait p95 > 10 min, or 1–2 throttles | L − 1, at most once per 15 min |
| Green | CPU p95 < 70%, memory p5 > 25%, no suite wait over 2 min, no throttle, all L slots busy with work ready, newest leg at least 30 min old | L + 1 |

**Admission** happens under a host-wide `admit.lock` held until the new leg owns its slot (closing the check-then-act
race of `SuiteSlot`, research §5.3 item 1), one new issue per pass, the next only after the newest leg's first model
reply. One L per host, shared by every project. **Ceiling** = min(cap file, N_mem = ⌊(0.85 × RAM − non-fleet use) ÷
footprint⌋, the daily token budget, the daily dollar budget, the forge budget). **WIP limit:** no new issue while issues
parked on machine events (CI, landing, trunk) reach `wip_limit`, or while the steward queue exceeds 3 × `batch_size`;
issues parked on a question do not count. Inference: landings (about 26–104 a day, research §5.4) bind before the host
does, so past about five workers more workers mostly lengthen the queue until the steward's hot-file collapse is fixed.

**Accounting.** An issue's spend is the latest cumulative `total_cost_usd` of its conversation (a resumed run reports
"the conversation's whole total", code.claude.com/docs/en/headless), never a sum; a killed leg's spend comes from its
transcript. Quota tokens = input + cache-write input + 10 × output (docs.aws.amazon.com quotas-token-burndown).

## 5. What changes in the framework (smallest first)

1. `src/payload/scripts/suite_semaphore.py`: log each slot wait; export the lock primitive.
2. `src/hooks/supervisor.py`: `judge` reused by the keeper; `/supervise` stays for desktop sessions.
3. The wrappers' transport: a hidden agent marker on every comment the framework writes.
4. `src/hooks/hooklib.py` `run_is_released(status, phase, awaiting, mode)`: gains the session and project so PARKED
   releases only a live fleet leg; `run-identity.md` §5 gains PARKED; adversarial gate tests.
5. Fleet-mode branches in `gate_reinject.py`, `gate_issue_loop.py`, `gate_claim.py` (a fleet-owned lock counts as live)
   and a fleet stop gate; a test that fleet texts contain no `wait-landed`, `CronCreate` or `merge --ff-only`.
6. `clients/claude/commands/work-issue.md`: a "Fleet leg" section (park instead of the CI, `wait-landed`, trunk and
   approval waits; questions on the issue; no watchdog, title or archive calls); `continue-work.md` accepts `[fleet]`;
   `auto-work.md` fleet mode = ensure the keeper and show status.
7. New `src/payload/scripts/fleet/` with `fleet.py` (keep, tick, status, stop, drain, answer, adopt, install, selftest),
   templates for the tasks, the settings and the systemd units, and a scheduled fleet-watch workflow template.
8. `test/e2e/` check: the real keeper with a fake standard-library `claude` against an ephemeral `sff-test-*` repository
   (admit, park, land, answer, kill and resume, stop).
9. Later: the exclusive claim before host 2; Kiro parity (a Kiro `work-issue` prompt and deterministic run identity;
   research §2 item 7).

## 6. Experiments before building (one worker on an `sff-test-*` issue each)

1. A blocking Stop hook in `-p`: does it keep the turn going? (research M8)
2. `--session-id S` registers `runs/<S[:8]>/`; `--resume S` reuses it without reseeding.
3. Unattended start: after a reboot with nobody signed in, the Password-logon task reaches Git Bash, the AWS profile and
   `credentials/`; then the logon task alone.
4. A job kill takes the whole `claude` tree; the cooperative stop gate parks a leg within the bound.
5. Park and resume: released only while the keeper owns the leg; tokens of a cold resume against a `wait-landed`
   session over the same wait.
6. Answer by comment: found by one `since` call within a pass, the leg resumed.
7. Signals: `total_cost_usd` and usage present on Bedrock; the peak memory of a full issue; a broken AWS profile takes
   the pause path.

## 7. Effect on the research report's 13 decisions

Settled: 1 (an OS-started keeper, `/auto-work` as the front door), 2 (headless legs resumed by session id), 6 (per-issue
remainder, daily caps, stop file and label), 7 (Kiro Crew's ideas, here its AIMD and memory floor), 10 (pinned model and
Claude Code version), 11 (one `/work-issue` per issue as parking legs), 12 (one host now), 13 (auto mode, no prompts,
`denyInsteadOfPrompting`, no issue text in prompts). Changed: 3 (a separate fleet login is now needed even on one host,
for answers), 8 (parking frees slots in `direct` mode; the steward for N > 1 still stands; `direct` caps L at 2). Open:
4, 5, 9 (now the binding limit). New: store the Windows password in the boot task (the fleet returns after an unattended
reboot) or rely on the logon task only (it returns at the next sign-in).

## 8. Portability: operating systems and clients (added 2026-12-07)

Method: six research lanes (OpenAI clients, Kiro, Claude surfaces, OS portability, other agent CLIs, the framework's own
portability), each checked by an adversarial verifier; corrected claims are given corrected. The Windows rows of §2
(boot task, logon task, Job Object, power request, `ctypes` sampling) are one platform's instance of the design, not
the design.

**The keeper is not a Windows program.** It is one standard-library Python file. What differs per operating system sits
behind four adapters chosen at start by `sys.platform`, plus one installer template per OS; the repository already
branches this way (`suite_semaphore.py` `_try_lock`: `msvcrt.locking` / `fcntl.flock`; `wait_for.py` `pid_alive`).

| Adapter | Windows | macOS | Linux | WSL2 / container |
|---|---|---|---|---|
| Autostart | boot task: Administrators only (learn.microsoft.com BootTrigger) plus a stored password; else a logon task. `RestartOnFailure` reportedly fires only when the action cannot launch (third-party reports), so the logon task's 5-minute heartbeat check is the restart path | LaunchAgent with `RunAtLoad`, `KeepAlive`, `ProcessType Interactive` (the default throttles CPU and I/O: launchd.plist(5)); starts at login only | systemd user unit plus `loginctl enable-linger` (starts at boot without login; upstream polkit allows self-linger) | WSL2: start from a Windows task (systemd services "will NOT keep your WSL instance alive", learn.microsoft.com wsl/systemd); container: `--init` plus a restart policy |
| Keep awake | `PowerSetRequest` (on Modern Standby on battery it ends 5 minutes after the sleep timeout) | `caffeinate -i -w <pid>` or an IOKit assertion; lid close cannot be blocked | `systemd-inhibit`; blocking sleep from a lingering service needs admin (polkit `inhibit-block-sleep`) | the host's job |
| Process tree | Job Object, `KILL_ON_JOB_CLOSE` | own process group, `os.killpg`, orphans reaped at keeper start | `systemd-run --user --scope`, `cgroup.kill` | process group plus subreaper / the container's cgroup |
| Host sampler | `GetSystemTimes`, `GlobalMemoryStatusEx`, `GetPerformanceInfo` | `sysctl`, `vm_stat`; no documented memory-pressure signal (pressure = none) | `/proc/stat`, `MemAvailable`, `/proc/pressure/*`, cgroup `memory.peak` | the VM's or cgroup's numbers, marked as such |

**The reboot guarantee differs by OS, and the board states it.** Windows: back before sign-in with an administrator
and a stored password, else at the next sign-in. Linux: back at boot with linger. macOS: back at login (a LaunchDaemon
before login loses the login Keychain that holds client logins, and FileVault blocks every unattended reboot:
fdesetup(8)). Containers: the restart policy.

**Clients play one of three roles.** A *worker* is a headless CLI the keeper launches and resumes. A *front end* is
where the operator installs, watches and answers. Everything else is neither. Answers by issue comment need no client
at all.

| Client | Worker | Front end | Gaps for a fleet leg |
|---|---|---|---|
| Claude Code CLI (Windows, macOS, Linux) | yes, the reference worker: `claude -p`, `--resume`, stream-json, hooks run without `--bare` | yes (`/auto-work`) | `--resume` restores neither the permission mode nor `--settings` (pass them again: code.claude.com sessions); raise transcript retention past the longest park; auto mode on Bedrock only on Sonnet 5+, Opus 4.7+, Haiku 5.5, Fable |
| Claude desktop app, VS Code, JetBrains | no: "Desktop is interactive only" (code.claude.com desktop) | yes; Desktop `/resume` opens CLI sessions on the same computer, and its terminal pane runs `fleet.py status` | a person resuming a parked leg must go through `fleet.py adopt N`, or two processes write one session |
| Claude cloud sessions, Remote Control | no: refused on Amazon Bedrock | no on Bedrock | Claude's self-hosted environments (public beta, Team and Enterprise) are a vendor runner model to compare against later |
| Kiro CLI (Windows 11, macOS, Linux) | yes, after porting: `kiro-cli chat --no-interactive`, `@prompt`, `--resume-id`, stream-json; V3 headless runs load hooks from 2.27.1 (kiro.dev headless) | yes (`@auto-work`) | pin the harness (`--v3`); convert the framework's object-form V2 agent hooks (`/upgrade-agent`); a Stop-hook block in headless V3 is undocumented; session ids are not settable (read them from the stream or exit message); a stored `kiro-cli login`, never `KIRO_API_KEY`; Kiro skills take `$ARGUMENTS` in the CLI, so `work-issue` ports as a skill |
| Kiro IDE, Kiro cloud sessions | no | IDE: yes | cloud sessions have no claim |
| Codex CLI (Windows, macOS, Linux) | yes, after porting: `codex exec --json`, `codex exec resume <id>`, hooks GA since 2026-05-14 with a Stop block and a PreToolUse deny (learn.chatgpt.com hooks) | yes (a skill) | new or changed hooks are "skipped until trusted", so a toolchain promotion disarms the gates unless hooks are managed (system file, `requirements.toml`); hook errors fail open; `.git` and `.codex` are read-only and the network is off in `workspace-write`; the id is a UUIDv7 the caller cannot set, so its first 8 hex digits repeat for about 65 s and `sid[:8]` run ids collide; no budget flag, tokens only; AGENTS.md is capped at 32 KiB by default against a 100,000-byte rule corpus; OpenAI models only (its Bedrock provider lists only OpenAI models) |
| ChatGPT (web, mobile, desktop), Codex cloud | no: cloud tasks take no follow-up message (openai/codex#24777), so nothing parks or resumes; no `credentials/` | desktop Codex mode can run the fleet skills; web and mobile reach the fleet only through the issue | — |
| Other CLIs | candidates with both gates: Qwen Code, Factory Droid and Junie document hooks in headless runs; Copilot CLI, Goose (1.37+), Gemini CLI need the hook experiment. Tool gates only: Cline, OpenCode, Kilo, Antigravity. Not a worker: Aider, Amp | most have an interactive mode | with Bedrock: OpenCode, Goose, Factory, Cline, Aider |

**What the framework needs to serve every client** (Inference from the lanes, smallest first):

1. A client-neutral state root (`~/.sff/` for the host, a neutral directory per project) instead of `.claude/` or `.kiro/`:
   Codex keeps `.codex` read-only inside its sandbox.
2. A run id derived from the whole session id, not `sid[:8]` (`gate_session_register.py`), because of time-ordered ids.
3. A `WorkerRuntime` adapter per client: start, resume, parse the stream, classify errors, report usage, and prove the
   hooks are live by their side effect (the new `runs/<id>/` and the `.hook-decisions` line), not by Claude's stream
   events.
4. A hook adapter per client, the size of `src/hooks/kiro_hooks.py` (2,978 bytes beside 110 KB of shared runtime).
5. Verify-on-exit for a client whose hooks are partial: the keeper re-reads the state file with `hooklib` and
   corroborates every release on the tracker (`check-handoff`, `check-landed`, the checklist count) before counting it;
   rules that bind every client move server-side (branch protection, CI rerunning every check, the filing-provenance
   check moved from `gate_filing.py` into the wrapper's `create-issue`).
6. Instructions written once: one canonical source in `clients/common/` rendered to `CLAUDE.md`/`.claude/`, `.kiro/`
   and `AGENTS.md`/`.agents/`, with commands as Agent Skills (`SKILL.md`, read by Claude Code from `.claude/skills/`, by
   Codex and Kiro CLI 3.7.1+ from `.agents/skills/`). Today the two clients are near-full twins: `clients/claude/`
   about 547 KB and `clients/kiro/` about 467 KB against 40 KB in `clients/common/`; a third client in today's style
   adds about 500 KB more.
7. Each client's login stored by the client itself (`claude setup-token` through a settings `env` block, `kiro-cli
   login`, `codex login` with the file store), so no shell variable is needed (`no-environment-vars.md`).
8. Found in passing: the hook registration runs `"command": "python"` (`src/hooks/hooks.py` `registration_block`) while
   only `selftest` falls back to `python3`; on a host that has only `python3` every gate fails to start (untested).

**Order.** Claude Code CLI first (the reference worker, on all three operating systems), Kiro second (an existing
client with known gaps), Codex third (a new client port), others on demand.

**Decisions this adds:** whether a client with partial hooks may be a worker under verify-on-exit, or only clients
whose gates are proven by `selftest`; whether to move the instruction source to one canonical tree with a renderer
before adding a third client.

## 9. Decisions: questions and answers (verbatim)

The 16 decisions are the research report's 13 (§8 "Decisions for you") plus three added here: storing the Windows
password for a boot start (§7), clients with partial hooks as workers, and one shared instruction source (§8). They are
asked one at a time, at the operator's request ("I will try to answer them one by one", 2026-12-09).

**Decision 1, asked 2026-12-09:** "what keeps the fleet of workers running? Something has to start a worker per issue,
restart crashed ones and refill free slots, without you starting sessions." Options: fleet keeper (recommended);
/auto-work parent session; Claude agent view daemon.

**Answer, 2026-12-09:** "I think there is a misunderstanding here: a session always needs to have some sort of
"Context" inside a client application like Kiro, Claude Desktop, Claude Code etc. as these client applications define
the "access path" over which the workers access the large language models. Hence, a session always runs in the context
of one of these client applications."

**Clarification, 2026-12-15:** the design agrees: every worker is a session of the client application, in its
command-line mode (§1, "Every worker is a session of a client application"); the question is only what starts those
sessions when nobody is there. Decision 1 re-asked in that form (options: fleet keeper, recommended; a Claude session;
Claude's background daemon).

**Answer, 2026-12-15:** "Fleet keeper". **Decided:** a small helper program started by the operating system opens,
resumes and stops the worker sessions; it calls no model.

**Decision 2, asked 2026-12-15:** "how should each worker session run, now that the fleet keeper opens them?" Options:
headless sessions, `claude -p` resumed by session id (recommended); Claude Code background sessions, `claude --bg`.

**Answer, 2026-12-15:** "Headless sessions". **Decided:** each worker is a headless client session (`claude -p`, later
`kiro-cli chat --no-interactive` and `codex exec`), resumed by its session id.

**Decision 3, asked 2026-12-15:** "which GitHub account should the workers use?" Options: a separate fleet account,
scoped to the managed repositories (recommended); your own account plus an ordered claim record; unchanged (one machine
only).

**Operator's follow-up, 2026-12-15:** "On decision 3: Does this mean I need to create one account per project or do I
just need one account for the agents and this account is then used by all projects? Is this just about separating my
comments from any comments by the agents? Because to be quite honest: I have not written a single comment or did any
manual commit myself in probably 12 months. I leave all of that to the agents."

**Clarification, 2026-12-15:** one fleet account serves every project. A fine-grained GitHub token covers one owner (a
user or an organization) and selected repositories, so the account needs one token per owner; GitHub's terms allow
"no more than one free machine account in addition to your free Personal Account" (docs.github.com GitHub Terms of
Service, Account Requirements); GitLab creates bot users for project and group access tokens (docs.gitlab.com token
overview). The separation is about four things, not only comments: answers (a comment by the operator's account,
typed or posted by an agent session the operator steers, counts as an answer; a comment by the fleet account is the
fleet's own), API budget (5,000 requests an hour per user, research §5.4), reach (a token limited to the managed
repositories bounds what injected issue text can do, research §7 risk 5) and audit (what the fleet did is one
account's history). Exclusive claims across two machines need the ordered claim record either way, because every
worker shares the fleet account. Without a separate account, answers must reach the fleet locally (`fleet.py answer`
on the fleet's machine, or an agent session that runs it), never by comment. Decision 3 re-asked with these two
options.

**Operator's follow-up, 2026-12-19:** "Is this a decision for the framework or is this a decision for the project
which develops the framework?"

**Clarification, 2026-12-19:** the 16 decisions are framework (product) decisions: the fleet ships in `src/`,
`clients/` and `templates/` to every project, and this repository gets it like any other project, after a release and
its promotion (`project-specific.md`). Six of them also leave a setting each project or machine fills in at install:

| # | Framework decides | Each project or machine sets |
|---|---|---|
| 3 | how the fleet handles a forge account (mechanism, default) | which account and tokens, per owner |
| 6 | the budget mechanism and stop-all | the caps |
| 8 | whether a fleet of more than two needs the merge steward | whether the project adopts the steward (this repository runs `direct`) |
| 10 | pinning and recording the model | which model id |
| 12 | one host now, a second host later | which machines |
| 14 | both start modes supported | whether that machine stores the Windows password |

The other ten are framework-only. Decision 3 re-asked at the framework level: support both account modes
(recommended), or require a separate fleet account.

**Answer, 2026-12-19:** "Support both". **Decided:** at install a project may add a fleet account's token; with one,
answers arrive as comments from the operator's account and the fleet has its own API budget and limited reach;
without one, the fleet runs on the project's existing token and accepts answers only locally (`fleet.py answer`, or an
agent session that runs it). Which mode each project uses is set at install.

**Decision 4, asked 2026-12-19:** "when should a worker's reviewed spec become visible to the other workers?" Options:
push the issue branch at spec approval, no PR (recommended); open a draft PR at spec approval; keep push-once (today).

**Answer, 2026-12-19:** "Push branch at approval". **Decided:** a worker pushes its issue branch, with the reviewed
spec, when the spec is approved, without opening a PR; other workers read in-flight specs from the remote branches.
Changes `clients/claude/commands/work-issue.md` Step 5 ("Do NOT push it on its own"). On GitLab, whether the early push
starts a branch pipeline is a per-project setting.

**Decision 5, asked 2026-12-19:** "how should the fleet handle issues that touch the same files?" Options: prefer
non-overlapping issues and test-merge against sibling branches at every sync (recommended); never run two overlapping
issues at once; tie-break as today.

**Answer, 2026-12-19:** "Prefer + test-merge". **Decided:** the keeper orders candidates so issues that overlap work
in flight wait; each worker runs `git merge-tree --write-tree` against the other in-flight branches at every Remote
Sync and reacts to a conflict before it reaches the merge queue.

**Decision 6, asked 2026-12-19:** "how should the fleet bound what it spends?" Options: per-issue and daily caps plus a
stop-all switch, enforced by the keeper (recommended); provider limits only; no limits.
