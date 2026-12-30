# Running issue workers without starting sessions: the fleet keeper (2026-12-04)

**Scope.** A design, not an implementation, for the operator's vision: one entry point that works the backlog through
one sub-session per issue, as many at once as the host's spare capacity allows, re-assessed whenever one finishes, with
no session ever started by a person. Method: four independent designs (an operating-system-scheduled tick, a long-lived
host supervisor, forge CI runners as the pool, a `/auto-work` model session as the parent), scored by three judges
(operator, reliability, framework fit), synthesized, then attacked by an adversarial critic whose twelve findings are
folded in below. All three judges picked the scheduled tick; the critic's fixes move its loop into one long-lived
standard-library process, which is the runner-up's strength. Evidence base:
`docs/reports/parallel-issue-workers-research-2026-11-29.md` (cited as "research"). "Inference:" marks reasoning.
Nothing was changed.

## 1. The design in brief

The operating system keeps the fleet alive, not a Claude session. One small standard-library process per host, the
**keeper** (`python scripts/fleet.py keep`), is started by Windows Task Scheduler at logon (a systemd user
service on Linux) and restarted when it dies. Once a minute it runs a **tick** built like the merge steward's "ONE
TICK" (`src/payload/scripts/merge_steward.py` docstring): every decision is re-derived from the tracker and the run
files, so a keeper that crashes loses nothing. A tick samples the host, sets the host's worker limit L, and fills free
slots. A slot runs one issue as a headless **leg**: `claude -p "/work-issue N --fleet"`. A leg ends at every wait
(PR CI, the merge queue, the trunk run, a question) with `Phase: PARKED`; the keeper resumes the same conversation with
`claude -p --resume <session-id>` when the tracker shows the event. Slots are used only for active work.

**Every worker is a session of a client application.** A leg is a Claude Code (later also Kiro or Codex) session in the
client's command-line mode: the same program, settings, model access path (here Amazon Bedrock), hooks, rules and
project instructions as an interactive session of that client. The keeper calls no model and holds no model credentials;
it only starts, resumes and stops client sessions, the step a person would otherwise take by opening one. `fleet.py
install` checks that the client's command-line mode reaches the model through the configured access path.

**Kept from the vision:** one entry point (`/auto-work` in a fleet-enabled project ensures the keeper is installed and
running, then shows its status); one sub-session per issue; their number set by spare capacity (one in a `merge: direct`
project until it adopts the merge steward); a re-assessment when one finishes and every few minutes. **Improved:**
nobody ever starts a session, including after a reboot, an API error or an answered question; a waiting issue costs no
slot and no tokens; the operator answers on the issue when the project adds a fleet account's token at install, else
only locally (`fleet.py answer`, or an agent session that runs it).

**Dropped:** a model session as the parent. Inference from research §1(b) and the desktop app's tool contract: the app
refuses to start sessions on any turn the user did not type, continues a parent only when none of its children is
still working (so it cannot refill one free slot), and a watchdog-resumed turn is automated, so after the first API
error the parent can never start a child again. A model parent also spends tokens on deterministic work and does not
return after a reboot.

## 2. The pieces

| Piece | What it is | Started by | State |
|---|---|---|---|
| Logon task | InteractiveToken; the only Windows start (no boot task, no stored password), needing no administrator; at sign-in and every 5 minutes checks the keeper's heartbeat file and starts or replaces a dead or hung keeper | `fleet.py install` | none |
| Keeper | `fleet.py keep`: one per host for all projects (host lock `~/.claude/fleet/host/keeper.lock`). Runs the tick loop, parents every leg in a Job Object (KILL_ON_JOB_CLOSE), holds `ES_CONTINUOUS \| ES_SYSTEM_REQUIRED` while any issue is in flight (active or parked), owns a console, writes a heartbeat file every tick | the logon task | host: samples, `capacity.json` (L, reason, learned footprints), the `STOP`, `DRAIN`, `PAUSE` files; all in gitignored paths |
| Tick | the loop body: reconcile, decide L, admit, resume, publish; a 5-minute internal deadline; three failing ticks → safe mode (status only), left after K healthy ticks | the keeper, every minute and at each leg exit | per project: `.claude/agent-state/fleet/` (an issue cache and `events.jsonl`, rebuildable from the tracker and run files) |
| Leg | `claude -p` in the main checkout (credentials, `.locks/` and worktrees are cwd-relative: research §3): `--session-id S` or `--resume S`, `--output-format stream-json --verbose --settings <fleet settings> --max-turns <cap>`, plus `--max-budget-usd <issue remainder>` where the project switches per-issue caps on; no `--permission-mode`, `--permission-prompts` or `--model`; never `--bare` | the keeper | the unchanged run-identity contract `runs/<S[:8]>/`, the transcript, a stream log |
| Tracker | the ordered claim record (each claimer posts host, run id and time; only the earliest live record holds); `needs-answer`; a `fleet-status` board issue with one comment and heartbeat per host; the `fleet-drain` label, and the `fleet-stop` label once a project switches stop-all on | — | everything another host or a person needs |
| Fleet watch | a scheduled CI workflow: flags a host whose board heartbeat is stale and releases its claims after `lease_hours` | CI | none |

**Fleet settings** (a settings file's `env` block, never shell variables): `CLAUDE_CODE_RETRY_WATCHDOG=1` ("retries
transient capacity errors indefinitely", Agent SDK reference; code.claude.com/docs/en/env-vars),
`CLAUDE_CODE_RETRY_WATCHDOG_MAX_WAIT_MS=1800000` (a per-request bound, so an outage ends a turn), and a lowered
`CLAUDE_CODE_MAX_OUTPUT_TOKENS` (the Bedrock quota reserves `max_tokens` at request start: research §5.4); no
permission key. The keeper's per-issue and daily caps and its stop-all switch are off by default and switched on per
project; by default the provider's own limits (Bedrock quotas, AWS budgets) bound spending.

**Hook check.** The keeper aborts a leg whose stream lacks the framework's SessionStart hook events (they precede
`system/init`, code.claude.com/docs/en/headless) or its new `runs/<S[:8]>/`: `--bare` "will become the default for -p
in a future release" (same page) and would silently drop every gate. The Claude Code version is not pinned: the keeper
records the model and client version each run reports, and this check covers a client release that makes `--bare` the
`-p` default.

**Session ids.** The keeper draws a uuid4 and redraws if `runs/<S[:8]>` exists, removing the run-id collision of
research §2 item 6 for fleet runs.

## 3. How it runs

**Install once.** `python scripts/fleet.py install`: writes host-local config under `~/.claude/fleet/` (never into the
checkout, so the framework fast-forward stays possible), creates the labels and the board issue through the wrapper,
registers the logon task (no Windows password is stored), runs `selftest` (locks exclude each other, a job kill
takes the whole `claude` tree, a `--bare` credential probe, the power plan's sleep settings, which gates are live in
each client's headless run), starts the keeper. L starts at 1.

**Steady state.** Every minute a host sample; every 5 minutes, or at once after a leg exits, a forge pass:
`STOP`/labels and `call rate-limit/get`, reconcile, admit, publish. Admission order: (1) due resumes (event arrived,
answer found, API pause over); (2) `needs-rework` and `needs-closeout`; (3) at most one new issue, chosen
deterministically by priority labels and age, issues that overlap work in flight waiting, with blocked-by edges
read for the shortlist only (`call
issues/list-dependencies-blocked-by`, declared in `github_api/families/issues.py`). Prompts carry issue numbers and
ids, never issue text. Parked PRs are checked with one batched `check-landed <pr> <pr> …` (`merge_steward.py`,
`nargs="+"`). Inference: about 25 forge calls a pass with ten parked issues, against 360–480 calls an hour for each
`wait-landed` waiter today (research §5.4).

**A leg parks and resumes.** At a wait the leg appends `Phase: PARKED` and `PARKED_ON: ci <run> | landing #<PR> |
trunk <run> | approval #<PR> | answer` and ends with its SESSION verdict. The Stop gates accept PARKED only for `MODE:
SINGLE_ISSUE_FLEET` while the keeper records the leg as its own (no live keeper, no release). When the event arrives
the keeper resumes S with `/continue-work [fleet] <event>`. QUEUED stays a non-release
(`clients/common/docs/delivery.md` §3).

**A worker finishes.** The kernel frees the slot, the keeper reads the run's last fields by the hooklib rules (DONE or
HANDED_OFF closes the record, for a client that lacks a gate only after the tracker corroborates the release
(`check-handoff`, `check-landed`, the checklist count), else the issue goes back to the queue; PARKED records the watch;
unreleased schedules a resume, except for a leg that stopped on permission denials, which the board shows as blocked by
the client's settings and the keeper does not retry; three clean exits without progress become `needs-answer`), then
decides L again and refills the slot if L allows.

**A worker needs an answer.** The leg posts the question on its issue, adds `needs-answer`, records `AWAITING_USER`,
keeps claim and branch, and parks on `answer`. The board lists open questions. With a fleet account's
token added at install, the operator comments on the issue from any device (or `fleet.py answer N "..."`); one `call
issues/list-comments-for-repo --query since=<oldest open question>` per pass finds it, and it counts only from a login
in `answerers` that is not the fleet's login. Without a fleet account the fleet runs on the project's existing token and
accepts answers only locally (`fleet.py answer N "..."` on the fleet's machine, or an agent session that runs it),
because `issues/create-comment` is not gated (`github_api/commands/call.py` `GATED_OPERATIONS`) and any comment by a
shared login would pass as the operator's. After `answer_hold_hours` the claim
is released (question, label and branch stay), and a fresh leg picks the issue up first when the answer arrives.

**API errors and outages.** Per request, Claude Code retries 429/529 up to the 30-minute bound; then the leg exits
unreleased. Two legs failing in one category, or a failing `--bare` probe, set a **host PAUSE** that probes with a
capped backoff forever and consumes no per-issue attempt. Otherwise the per-issue backoff of `supervisor.py` `judge`
(5 min, then 15 × 2^(n−1), at most 6) applies, counted only while other legs succeed. `authentication_failed` and
`cloud_credential_error` pause the host until the credential is refreshed (no session opened); `billing_error` and
`account_on_hold` stop the fleet. Push and forge credential failures are host PAUSE kinds too, shown once on the board,
not one question per issue. Measured cost of today's alternative: 17 API-error turn deaths idled a median 7.5 h
(wait-time report).

**Stopping a leg.** Cooperative, through the hook layer the framework owns: the keeper writes
`~/.claude/fleet/stop/<S>`, a fleet-mode PreToolUse gate refuses further tool calls with "park now", and the leg parks
on `drain`. A hard job kill follows only after a bound (15 minutes); its resume first repairs the worktree (a stale
`index.lock`, an unfinished rebase) and then continues. Inference from learn.microsoft.com GenerateConsoleCtrlEvent: a
console control event does not reach a detached process, so it is not the stop channel. A per-session lock keeps S from
ever running twice.

**Reboot and sleep.** The logon task starts the keeper at sign-in (no Windows password is stored and there is no
boot task), and a sign-out ends the keeper's job and its legs; no admission until the tracker's claims
match the local records; interrupted legs resume without counting as failed attempts; L restarts at min(previous, 2).
The keeper's execution state stops idle sleep while issues are in flight, and the logon task sets WakeToRun and allows
battery starts. Inference: without this, a host whose legs are all parked on CI would sleep and resume nothing until
morning.

**Capacity drops.** L goes down within minutes; running legs drain, not die. Shedding happens only when available memory
stays under 5%: the youngest leg (preferring one in a wait) is stopped cooperatively and resumes first when L rises.

**A framework upgrade.** Each pass the keeper checks `hooklib.framework_stale_cached` (no process spawned). On a change
it sets DRAIN: no admissions, legs park at their next wait, and fleet-mode branches of `gate_reinject.py` and
`gate_issue_loop.py` tell legs that the keeper, not they, fast-forwards the checkout. With no active leg it runs the
sanctioned `git merge --ff-only` of the clean, strictly-behind main checkout (`keep-git-clean.md`). If that precondition
fails at `drain_max_hours`, it lifts DRAIN, keeps running on the old toolchain and posts the blocker once.

**A second host.** Same install, from the first release: several hosts, each with several workers. Hosts share only
the tracker and the pushed issue branches (other workers read in-flight specs from them and test-merge against them):
the claim is exclusive through the ordered claim record (each claimer posts host, run id and time; only the earliest
live record holds; a release removes only its own), each host edits only its own board comment (its lease), candidates
are ordered by a rendezvous hash of issue and host, a parked issue resumes on the host holding its transcript, and the
fleet watch releases a dead host's claims after `lease_hours`.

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
footprint⌋, the forge budget, and, where a project switches its daily caps on, the daily token budget and the daily
dollar budget). The daily caps are off by default; by default spending is bounded by the provider's own limits (Bedrock
quotas, AWS budgets). **WIP limit:** no new issue while issues
parked on machine events (CI, landing, trunk) reach `wip_limit`, or while the steward queue exceeds 3 × `batch_size`;
issues parked on a question do not count. Inference: landings (about 26–104 a day, research §5.4) bind before the host
does, so past about five workers more workers mostly lengthen the queue until the steward changes of Decision 9 land
(append-only shared files such as the findings ledger and the docs map leave the overlap test, a failed PR is retried
alone beside the next batch, several stacked batches run in flight, default 2). Inference: with a 55-minute CI, two
stacked batches of four raise the ceiling from about 104 to about 208 landings a day when nothing fails.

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
   approval waits; questions on the issue; no watchdog, title or archive calls); Step 5 pushes the issue branch with the
   reviewed spec at spec approval, without opening a PR; every Remote Sync runs `git merge-tree --write-tree` against
   the other in-flight branches; `continue-work.md` accepts `[fleet]`;
   `auto-work.md` fleet mode = ensure the keeper and show status.
7. New `src/payload/scripts/fleet/` with `fleet.py` (keep, tick, status, stop, drain, answer, adopt, install, selftest),
   templates for the logon task, the settings and the systemd units, and a scheduled fleet-watch workflow template.
8. `test/e2e/` check: the real keeper with a fake standard-library `claude` against an ephemeral `sff-test-*` repository
   (admit, park, land, answer, kill and resume, stop).
9. In the first release (several hosts from the start), the ordered claim record (each claimer posts host, run id and
   time; only the earliest live record holds; a release removes only its own); in the first release that admits a
   client whose hooks only partly work, verify-on-exit (§8 item 5).
   Later: Kiro parity (a Kiro `work-issue` prompt and deterministic run identity;
   research §2 item 7).
10. `src/payload/scripts/merge_steward.py` (Decision 9): append-only shared files leave the overlap test in `plan`, a
    failed PR is retried alone in its own train beside the next batch and leaves the queue on a second failure, and
    several stacked batches run in flight (a setting, default 2).

## 6. Experiments before building (one worker on an `sff-test-*` issue each)

The client-contract suite (`test/client_contract/`, #99) judges items 1, 2, 5 and 7 and the §2 Hook check; its dated
results follow the items they judge.

1. A blocking Stop hook in `-p`: does it keep the turn going? (research M8)
   Result 2026-12-29: turn-continues proven; Claude Code 2.1.358, run 52563430475.
2. `--session-id S` registers `runs/<S[:8]>/`; `--resume S` reuses it without reseeding.
   Result 2026-12-29: settings-again proven, session-id proven, single-seed proven;
   Claude Code 2.1.358, run 52563430475.
3. Start at sign-in: the logon task reaches Git Bash, the AWS profile and `credentials/`; after a Windows Update restart
   with automatic restart sign-on on, that automatic sign-in fires the logon task like a manual one.
4. A job kill takes the whole `claude` tree; the cooperative stop gate parks a leg within the bound.
5. Park and resume: released only while the keeper owns the leg; tokens of a cold resume against a `wait-landed`
   session over the same wait.
   Result 2026-12-29: cold-not-above-held refuted; Claude Code 2.1.358, run 52563430475. After the same 400-second
   wait a cold resume spent 21,121 quota tokens, almost all of it cache creation, while the held session's step spent
   234: the resume rebuilds the prompt cache the held session keeps warm, so a PR CI wait stays in-session (G2 #108).
6. Answer by comment, in a project with a fleet account's token: found by one `since` call within a pass, the leg
   resumed.
7. Signals: `total_cost_usd` and usage present on Bedrock; the peak memory of a full issue; a broken AWS profile takes
   the pause path.
   Result 2026-12-29: cost-and-usage proven, resume-total proven, broken-profile proven (category
   `cloud_credential_error`); Claude Code 2.1.358, run 52563430475. The peak memory is not judged.

The §2 Hook check, Result 2026-12-29: session-start-events proven, run-directory proven, seeded-line proven;
Claude Code 2.1.358, run 52563430475.

## 7. How the 16 decisions stand

All 16 are decided in §9, which records each question, the verbatim answer and the decision. As proposed here: 1 (an
OS-started keeper that opens, resumes and stops the worker sessions and calls no model, `/auto-work` as the front
door), 2 (headless legs resumed by session id), 7 (Kiro Crew's ideas, here its AIMD and memory floor, with no
dependency on Kiro Crew), 11 (one `/work-issue` per issue as parking legs, the issues chosen by the keeper). Open here,
now decided: 4 (the issue branch pushed with the reviewed spec at spec approval, no PR), 5 (issues that overlap work in
flight wait; `git merge-tree --write-tree` against the other in-flight branches at every Remote Sync), 9 (append-only
shared files leave the overlap test, a failed PR is retried alone beside the next batch, several stacked batches run in
flight, default 2). Changed from this design: 3 (both account modes; with a fleet account's token answers arrive as the
operator's comments, without one only locally), 6 (per-issue and daily caps and a stop-all switch, all off by default
and switched on per project; by default the provider's own limits bound spending), 8 (the merge steward whenever more
than one worker runs; a project in `direct` mode runs one worker until it adopts the steward), 10 (neither the model
nor the client version is pinned; the keeper records both per run), 12 (several machines, each with several workers,
from the first release), 13 (no permission mode or rules of the framework's own; a worker runs under its client's
configured permission settings). Added in this design and decided: 14
(start at sign-in only, no stored Windows password, no boot task), 15 (a client with partial hooks may be a worker, its
results verified on exit), 16 (one shared instruction source in `clients/common/`, rendered into each client's layout,
before a third client is added).

## 8. Portability: operating systems and clients (added 2026-12-07)

Method: six research lanes (OpenAI clients, Kiro, Claude surfaces, OS portability, other agent CLIs, the framework's own
portability), each checked by an adversarial verifier; corrected claims are given corrected. The Windows rows of §2
(logon task, Job Object, power request, `ctypes` sampling) are one platform's instance of the design, not
the design.

**The keeper is not a Windows program.** It is one standard-library Python file. What differs per operating system sits
behind four adapters chosen at start by `sys.platform`, plus one installer template per OS; the repository already
branches this way (`suite_semaphore.py` `_try_lock`: `msvcrt.locking` / `fcntl.flock`; `wait_for.py` `pid_alive`).

| Adapter | Windows | macOS | Linux | WSL2 / container |
|---|---|---|---|---|
| Autostart | logon task only (InteractiveToken, at sign-in; no administrator and no stored password). `RestartOnFailure` reportedly fires only when the action cannot launch (third-party reports), so the logon task's 5-minute heartbeat check is the restart path | LaunchAgent with `RunAtLoad`, `KeepAlive`, `ProcessType Interactive` (the default throttles CPU and I/O: launchd.plist(5)); starts at login only | systemd user unit plus `loginctl enable-linger` (starts at boot without login; upstream polkit allows self-linger) | WSL2: start from a Windows task (systemd services "will NOT keep your WSL instance alive", learn.microsoft.com wsl/systemd); container: `--init` plus a restart policy |
| Keep awake | `PowerSetRequest` (on Modern Standby on battery it ends 5 minutes after the sleep timeout) | `caffeinate -i -w <pid>` or an IOKit assertion; lid close cannot be blocked | `systemd-inhibit`; blocking sleep from a lingering service needs admin (polkit `inhibit-block-sleep`) | the host's job |
| Process tree | Job Object, `KILL_ON_JOB_CLOSE` | own process group, `os.killpg`, orphans reaped at keeper start | `systemd-run --user --scope`, `cgroup.kill` | process group plus subreaper / the container's cgroup |
| Host sampler | `GetSystemTimes`, `GlobalMemoryStatusEx`, `GetPerformanceInfo` | `sysctl`, `vm_stat`; no documented memory-pressure signal (pressure = none) | `/proc/stat`, `MemAvailable`, `/proc/pressure/*`, cgroup `memory.peak` | the VM's or cgroup's numbers, marked as such |

**The reboot guarantee differs by OS, and the board states it.** Windows: back at the next sign-in, and after a
Windows Update restart when automatic restart sign-on is on. Linux: back at boot with linger. macOS: back at login (a
LaunchDaemon before login loses the login Keychain that holds client logins, and FileVault blocks every unattended
reboot: fdesetup(8)). Containers: the restart policy.

**Clients play one of three roles.** A *worker* is a headless CLI the keeper launches and resumes. A *front end* is
where the operator installs, watches and answers. Everything else is neither. With a fleet account, answers by issue
comment need no client at all; without one, answers arrive only locally (`fleet.py answer`, or an agent session that
runs it).

| Client | Worker | Front end | Gaps for a fleet leg |
|---|---|---|---|
| Claude Code CLI (Windows, macOS, Linux) | yes, the reference worker: `claude -p`, `--resume`, stream-json, hooks run without `--bare` | yes (`/auto-work`) | `--resume` restores neither the permission mode nor `--settings` (code.claude.com sessions): `--settings` is passed again and no permission mode is passed, so a resumed leg starts from the same configured mode as a new one; raise transcript retention past the longest park; with auto mode configured, on Bedrock only Sonnet 5+, Opus 4.7+, Haiku 5.5 and Fable run in it and others start in Manual, which the keeper reports and does not change |
| Claude desktop app, VS Code, JetBrains | no: "Desktop is interactive only" (code.claude.com desktop) | yes; Desktop `/resume` opens CLI sessions on the same computer, and its terminal pane runs `fleet.py status` | a person resuming a parked leg must go through `fleet.py adopt N`, or two processes write one session |
| Claude cloud sessions, Remote Control | no: refused on Amazon Bedrock | no on Bedrock | Claude's self-hosted environments (public beta, Team and Enterprise) are a vendor runner model to compare against later |
| Kiro CLI (Windows 11, macOS, Linux) | yes, after porting: `kiro-cli chat --no-interactive`, `@prompt`, `--resume-id`, stream-json; V3 headless runs load hooks from 2.27.1 (kiro.dev headless) | yes (`@auto-work`) | pin the harness (`--v3`); convert the framework's object-form V2 agent hooks (`/upgrade-agent`); a Stop-hook block in headless V3 is undocumented; session ids are not settable (read them from the stream or exit message); a stored `kiro-cli login`, never `KIRO_API_KEY`; Kiro skills take `$ARGUMENTS` in the CLI, so `work-issue` ports as a skill |
| Kiro IDE, Kiro cloud sessions | no | IDE: yes | cloud sessions have no claim |
| Codex CLI (Windows, macOS, Linux) | yes, after porting: `codex exec --json`, `codex exec resume <id>`, hooks GA since 2026-05-14 with a Stop block and a PreToolUse deny (learn.chatgpt.com hooks) | yes (a skill) | new or changed hooks are "skipped until trusted", so a toolchain promotion disarms the gates unless hooks are managed (system file, `requirements.toml`); hook errors fail open; `.git` and `.codex` are read-only and the network is off in `workspace-write`; the id is a UUIDv7 the caller cannot set, so its first 8 hex digits repeat for about 65 s and `sid[:8]` run ids collide; no budget flag, tokens only; AGENTS.md is capped at 32 KiB by default against a 100,000-byte rule corpus; OpenAI models only (its Bedrock provider lists only OpenAI models) |
| ChatGPT (web, mobile, desktop), Codex cloud | no: cloud tasks take no follow-up message (openai/codex#24777), so nothing parks or resumes; no `credentials/` | desktop Codex mode can run the fleet skills; web and mobile reach the fleet only through the issue | — |
| Other CLIs | candidates with both gates: Qwen Code, Factory Droid and Junie document hooks in headless runs; Copilot CLI, Goose (1.37+), Gemini CLI need the hook experiment. Tool gates only: Cline, OpenCode, Kilo, Antigravity. Not a worker: Aider, Amp | most have an interactive mode | with Bedrock: OpenCode, Goose, Factory, Cline, Aider |

**What the framework needs to serve every client** (Inference from the lanes, smallest first):

1. A client-neutral state root (`~/.sff/` for the host, a neutral directory per project) instead of `.claude/` or
   `.kiro/`: Codex keeps `.codex` read-only inside its sandbox.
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
client with known gaps), Codex third (a new client port, started after the shared instruction source of item 6 lands),
others on demand; each client waits only on its adapter, not on proven gates.

**Decisions this added, now decided (§9):** a client with partial hooks may be a worker under verify-on-exit
(Decision 15), so item 5 ships in the first release that admits one and the order above waits only on each client's
adapter; the instruction source moves to one canonical tree in `clients/common/` with a renderer before a third client
is added, and the Codex adapter starts after it lands (Decision 16).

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

**Answer, 2026-12-19:** "We implement a Keeper caps + stop-all mechanism, but by default, both of these are OFF. This
means, it can be switched on for a project, but in general it is off and we rely on mechanisms in the provider to do
this. The reasoning here is vey simple: Projects can run on different machines and there is no way to sync the usage of
tokens across different client machines. Hence, any mechanism we have here ultimately relies on a backend mechanism to
properly cap spending."

**Decided:** the keeper implements per-issue and daily caps and a stop-all switch; all are off by default and switched
on per project; by default spending is bounded by the provider's own limits (Bedrock quotas, AWS budgets). Recorded
consequences: per-issue caps need no cross-machine sync (an issue runs on one machine at a time), so the reason applies
to the daily caps; the stop-all label lives on the forge and works across machines, so a project must switch it on
before it can be used in an emergency. §2 "Fleet settings" and §4 "Ceiling" change accordingly.

**Decision 7, asked 2026-12-19:** "what should the framework do with Kiro Crew?" Options: adopt its ideas only
(recommended); pilot Crew on Linux as the supervisor of Kiro workers; use Crew bots for triage only.

**Answer, 2026-12-19:** "Adopt its ideas only". **Decided:** no dependency on Kiro Crew; the keeper takes over its
ideas (one-at-a-time admission with multiplicative cut, a memory reserve and learned footprint, code-checked
acceptance, a deterministic patrol, per-item budgets, a rebuildable log).

**Decision 8, asked 2026-12-19:** "when must a project land fleet work through the merge steward?" Options: whenever
more than one worker runs (recommended); allow direct merges up to two workers.

**Answer, 2026-12-19:** "Whenever N > 1". **Decided:** a project lands fleet work through the merge steward whenever
more than one worker runs; a project in `merge: direct` runs one worker until it adopts the steward. This repository
runs `direct` today, so it adopts the steward before running more than one worker.

**Decision 9, asked 2026-12-19:** "how should the merge steward keep up as landings rise?" Options: small steward
changes (do not count append-only shared files as overlap; retest a failed batch without the culprit) (recommended);
concurrent batches; a native merge queue or merge trains.

**Operator's follow-up, 2026-12-19:** "Can we do mix of the "small steward changes" and the concurrent batches?
Avoiding the blockade due to failed batched is of utmost importance, but also parallelizing the batch evaluation and
processing is an important feature. Can we do both?"

**Clarification, 2026-12-19:** yes; the two combine. What the steward does today (`src/payload/scripts/merge_steward.py`):
`tick` plans a new batch only when `finish` reports none in flight, so one batch is in flight at a time, while the up to
four prefix trains inside a batch already run their CI in parallel (`parallel_trains`). The blockade is the retry: a
failed PR is re-queued once (`after_red_train`, `retry_culprit_once`) with its original queue time, so `plan` puts it at
the head of the next batch and a deterministic failure costs a whole round in which nothing lands. The combined option:
(1) append-only shared files (the findings ledger, the docs map) no longer count as overlap in `plan`; (2) a failed PR
is retried ALONE, in its own train beside the next batch, never at its head, and leaves the queue on a second failure,
so no PR can stop the others; (3) several batches in flight, each built on top of the previous batch's last train
(speculative stacking, as GitLab merge trains and Zuul do), so every landed state is still the exact state CI tested; a
batch whose predecessor lands only partly is rebuilt, which costs CI runs; the number in flight is a setting (default
2) bounded by the project's CI concurrency. Inference: with a 55-minute CI, two stacked batches of four raise the
ceiling from about 104 to about 208 landings a day when nothing fails. A landed change that breaks the deploy is a
different blockade, handled by the red-pipeline report's revert-first option (F1), which these 16 decisions do not
cover. Decision 9 re-asked: do both (recommended), or the small changes only.

**Answer, 2026-12-19:** "Do both". **Decided:** the steward exempts append-only shared files from the overlap test,
retries a failed PR alone beside the next batch (out of the queue on a second failure), and runs several stacked
batches in flight (a setting, default 2).

**Decision 10, asked 2026-12-19:** "should workers run a pinned model and client version, or follow aliases?" Options:
pin the full model id and the client version and record both per run (recommended); use aliases.

**Operator's follow-up, 2026-12-19:** "I do not understand the question. Is this about the model that is being used or
the client application that is run on the client?"

**Clarification, 2026-12-19:** both, as two separate things. (1) The model: the language model a worker talks to. A full
id names one model (on Bedrock, an inference-profile id such as `global.anthropic.claude-opus-5-5`); an alias such as
`opus` means whatever the client maps it to today, and aliases "update over time" (code.claude.com model-config). (2)
The client version: the release of the command-line program that runs the worker session (the Claude Code CLI, later
Kiro CLI or Codex CLI), not the desktop app the operator uses. It updates itself by default, and releases change
behaviour the fleet depends on: since v2.1.302 a `-p` run starts in Manual permission mode, and `--bare`, which skips
every hook, "will become the default for -p in a future release" (code.claude.com headless). Pinning means a project
names both, every run records both, and a change is a deliberate edit. Decision 10 re-asked: pin both (recommended),
or let both float.

**Answer, 2026-12-19:** "Isn't the model / model ID chosen in the client? For instance, in Claude Desktop or Claude
Code, each session has a model ID that is selected by the user and therefore used for the inference? TO my
understanding, both of these are outside the control of the framework. If the user has chosen model X instead of model
Y, then our framework will have to still work and continue working. If there is an update for Claude Code and that
update is installed while sessions run, then these sessions will get interrupted by the client update and ideally
restarted by the client once operations return."

**Decided:** the framework pins neither. A worker starts without a `--model` flag and runs the model its client is
configured to use; it runs whatever client version is installed. Claude Code installs updates in the background and
they "take effect the next time you start Claude Code" (code.claude.com setup, Auto-updates), so a running worker keeps
its version and the next resume of a parked worker starts the new one. What the framework still does, without
controlling either: the keeper records the model and client version each run reports; it passes the permission mode on
every launch, so a changed client default does not matter; it aborts a worker whose hooks did not load (§2 "Hook
check"), which covers a client release that makes `--bare` the `-p` default; and it reports, never changes, a
configured model that cannot run unattended in the chosen permission mode (on Bedrock, auto mode supports only Sonnet 5
or later, Opus 4.7 or later, Haiku 5.5 and the Fable models, and otherwise starts in Manual: code.claude.com
permission-modes). §2 "Leg" drops `--model <pinned id>` and §5.5 pinning goes.

**Decision 11, asked 2026-12-19:** "should each worker session handle one issue, or loop through issues itself?"
Options: one issue per worker session, the keeper selects issues (recommended); each worker loops like today's
`/auto-work`.

**Answer, 2026-12-19:** "One issue per worker". **Decided:** the keeper ranks the backlog and picks the issues; each
worker session claims one issue, runs `/work-issue N --fleet` for it, and ends when the issue is done or parked.

**Decision 12, asked 2026-12-19:** "where should workers run?" Options: one machine now, built so a second machine
can join later (recommended); several machines from the start; CI-hosted or cloud workers.

**Answer, 2026-12-19:** "We need to support running this framework on several machines each with several parallel
workers from the start. There is no way around this as I will update project that run in this setup."

**Decided:** several machines, each with several workers, from the first release. Consequences: the ordered claim
record (each claimer posts host, run id and time; only the earliest live record holds; a release removes only its own)
ships in the first release rather than before a second host; so do the per-host board heartbeat as a lease, the
rendezvous ordering of candidates across hosts, the fleet-watch workflow that releases a dead host's claims, and the
`git merge-tree` checks against pushed sibling branches (Decisions 4 and 5). §3 "A second host" becomes part of the
first build.

**Decision 13, asked 2026-12-19:** "which permission mode should unattended workers run in?" Options: auto mode with
prompts turned off plus the project allowlist (recommended); `dontAsk` plus the allowlist; bypass permissions.

**Answer, 2026-12-19:** "This is somewhat similar to the question about model IDs: typically this is defined by a
setting in the client. For instance, Claude Desktop has a setting for the permission mode which ranges through values
from "read-only" to "bypass permissions". Kiro now has a similar set of settings. I do not understand why we would have
another set of permissions build into the framework. In general, our workers should a.) adhere to the settings in the
client and b.) run as autonomously as possible within the boundaries of these settings."

**Decided:** the framework sets no permission mode and carries no permission rules of its own. A worker runs under the
permission settings its client is configured with and works as autonomously as they allow. For Claude Code that is
`permissions.defaultMode` in the user's `~/.claude/settings.json` or in managed settings, plus the client's allow and
deny rules; a project file cannot set `auto` or `bypassPermissions` ("don't take effect from project or local
settings", code.claude.com settings). Kiro and Codex use their own settings. The keeper passes no `--permission-mode`
and no `--permission-prompts`, and its fleet settings carry no permission key: §2 "Leg" and "Fleet settings" drop them,
and the Decision 10 sentence "it passes the permission mode on every launch" is superseded. Because no flag is passed, a
new worker and a resumed one start from the same configured mode (`--resume` restores no permission mode: §8). What the
keeper still does without changing anything: with no mode configured, "claude -p or Agent SDK runs start in Manual
mode" (code.claude.com permission-modes), where a call that needs approval is denied rather than asked; the keeper
counts each worker's permission denials (§4) and shows on the board a worker that stopped on them as blocked by the
client's settings, and does not retry it.

**Decision 14, asked 2026-12-19:** "after an unattended Windows reboot, should the fleet come back before anyone signs
in?" Options: start at sign-in only, no password stored, the fleet returns when you next sign in (recommended); store
the Windows password in an administrator boot task, the fleet returns right after the reboot, and a password change
stops the boot start until the password is entered again.

**Answer, 2026-12-19:** "Start at sign-in only". **Decided:** no Windows password is stored and there is no boot task.
The logon task (InteractiveToken, at sign-in and a heartbeat check every 5 minutes) is the only Windows start, which
also needs no administrator; §2 drops the "Boot task" row, §3 "Reboot and sleep" starts the keeper at sign-in, and §8
"Autostart" reads "logon task" for Windows. While the operator stays signed in, a locked screen does not stop the
fleet; a sign-out ends the keeper's job and its workers, and they resume at the next sign-in as interrupted, not
failed. A restart that Windows Update starts can still come back without anyone present: with automatic restart sign-on
on ("If you don't configure this policy setting, it's enabled by default", learn.microsoft.com winlogon-automatic-
restart-sign-on-arso), "the user will automatically be logged in via the Autologon mechanism" and the session locked.
Inference, to be confirmed in §6: that sign-in fires the logon task like a manual one. The board states the guarantee:
Windows returns at the next sign-in, and after a Windows Update restart when automatic restart sign-on is on.

**Operator's follow-up, 2026-12-19:** "On Q14: isn't this reboot question also depending on the client being restarted?
When I reboot, Kiro or Claude Desktop would have to be restarted before we can "auto continue", right?"

**Clarification, 2026-12-19:** today, yes: a desktop session does not continue after a reboot by itself, because its
watchdog lives in the app's process. In the design, no: the workers are the clients' command-line programs (Claude
Code CLI, Kiro CLI), which the keeper starts and resumes itself (`--resume <id>`; a session is a file on disk), and the
desktop apps and IDEs are front ends only (§8), so none of them has to be open for work to continue. What a reboot
does depend on is each worker client's own login surviving it without a person: a stored login (`kiro-cli login`,
`claude setup-token`, or the CLI's own model-access configuration). A login that expires and needs a browser stops
the workers until the operator renews it; the keeper reports that and changes nothing, as in Decisions 10 and 13.
Measured on the operator's machine 2026-12-19: `kiro-cli.exe` is installed (`%LOCALAPPDATA%\Kiro-Cli`); there is no
`claude` command on the path, the only Claude Code program found is the copy inside the desktop app's folder
(`%APPDATA%\Claude\claude-code\2.1.170`), and `~/.claude/settings.json` configures no model access (its keys are the
permission mode and two workflow switches). So a Claude Code worker on that machine needs the standalone CLI installed
with its own model access configured, a prerequisite `fleet.py install` checks and reports. Also measured: that file
sets `permissions.defaultMode` to `bypassPermissions`, so under Decision 13 a Claude Code worker there runs in bypass
permissions. Decision 14 stands as decided.

**Decision 15, asked 2026-12-19:** "may a client whose hooks only partly work be a worker?" Options: only clients whose
gates `selftest` proves in a headless run, so Claude Code CLI first and Kiro or Codex once their gates are proven
(recommended); also clients with partial hooks, with the keeper re-checking every result on the tracker after the
worker exits and some rules moved server-side, so Kiro and Codex join sooner but a gate that did not run is caught only
afterwards.

**Answer, 2026-12-19:** "Allow, check after". **Decided:** a client whose hooks only partly work may be a worker, and
§8 item 5 becomes part of the first release that admits one. `selftest` still runs headless per client and records
which gates are live; the board shows each client's coverage. For a worker whose client lacks a gate, the keeper
verifies on exit: it re-reads the run's state file with `hooklib` and corroborates every release on the tracker
(`check-handoff`, `check-landed`, the checklist count) before counting it; a result that does not hold up is not
counted and its issue goes back to the queue. The rules that bind every client move server-side (branch protection,
CI rerunning every check, the filing-provenance check moved from `gate_filing.py` into the wrapper's `create-issue`).
What stays a residual: a rule a missing gate enforces mid-run, and that no server-side check covers, is caught only
when the result is checked. The order in §8 (Claude Code CLI, then Kiro, then Codex) no longer waits on proven gates,
only on each client's adapter.

**Decision 16, asked 2026-12-19:** "should the framework's instructions be written once and generated for each client
before a third client is added?" Options: one shared source in `clients/common/`, rendered into each client's layout,
built before Codex is added, so every later rule change is made once (recommended); keep one hand-kept copy per client
and add a third for Codex, so nothing moves now but each change is made three times.

**Answer, 2026-12-19:** "Shared source first". **Decided:** before a third client is added, the framework's rules,
agents and commands move into one canonical source under `clients/common/`, and a renderer generates each client's
layout from it (`CLAUDE.md` and `.claude/`, `.kiro/`, `AGENTS.md` and `.agents/`), with commands as Agent Skills
(`SKILL.md`), as §8 item 6 describes. Today `clients/common/` holds only the spec-workflow phases, `delivery.md` and
`review-contract.md`, and no renderer exists. The move is product work under `clients/` and `src/`; the Codex adapter
starts after it lands. All 16 decisions are now answered.
