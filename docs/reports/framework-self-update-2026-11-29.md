# Installing and updating the framework from its releases (2026-11-29)

Discussion report; nothing was changed. Every claim names its source; "(unverified)" marks what was not checked.
Method: three judges scored four designs (operator effort, safety, maintainability), a critic listed 24 gaps; the
recommendation combines the designs (Appendix B) and answers the gaps (Appendix A). Those outputs are not kept in
the repository.

## 1. Summary

The ask (quoted in part; the full prompt is not recorded): updates "should only require pointing the agent to the
repo … Since we now have dedicated releases, we should use those"; install works the same way, the agent finds the
instructions itself, decides on its own when a newer release applies and updates beside other work, and no update
prompts remain.

**The answer: yes.** Once section 8 is built and each project moved over once (section 7), you give the agent the
repository URL (for an install also the release-signing key's fingerprint); it reads a short README section, fetches
the newest signed release tag and runs the engine inside; no prompt is pasted. Updates start on their own and arrive
as pull requests. Left to you: six decisions first (section 9), then signing each release, approving non-mechanical
updates and the steps of section 7. The update prompts retire in Phase 7.

**How the recommendation works**

1. **Release tag.** A release is a signed git tag `vYYYY.MM.DD[.N]` on main. Only tagged content ships.
2. **Instructions for agents in the repository.** A short, fixed "For agents" section in the README says how to find,
   fetch and verify the newest release. Every further step comes from inside the verified release.
3. **One engine in each release.** `sff.py`, the installer and updater, is one Python file that uses only the
   standard library. It installs, plans, applies and verifies.
4. **A lock file in the project.** Each project commits which release it runs, and the checksum and owner of every
   installed file.
5. **An update check.** At most once a day, at moments the agent already uses the network, one credential-free
   `git ls-remote --tags`. Hooks only read the cached answer.
6. **The update as its own run.** The session whose push first creates the branch `framework-update-<tag>` runs the
   update on its own, in a worktree on that branch, ending in a pull request (PR) through the project's own CI. Work
   sessions go on.
7. **Customisations survive.** Framework files are replaced only when unchanged, shared files are merged three ways,
   project files are never touched.

**Your first question** (were the projects' convenience functions checked before building on the bare API?) is
answered by [the convenience-layer report](forge-convenience-layer-2026-11-29.md): they had not been compared one by
one (only chess's wrapper was used, keeping the verbs installed assets call: its §1); that report is the comparison
and the proposal.

The work is above tier L ([proportionality.md](../../.claude/rules/proportionality.md)), so it is split into issues:
phases 0 to 7, 16 to 23 agent-days by the designs' estimate (unverified). Phase 0 can land now as one small change:
`update.txt` installs the newest release tag instead of main, and setup records what it installed.

**Terms used below.** *Project*: a repository that runs the framework (the four of section 3 and this one). *Dual
project*: one running Claude Code and Kiro. *Trunk*: a project's main branch on its remote (`master` in ccet).
*Marker*: `.claude/FRAMEWORK_COMMIT` (Kiro: `.kiro/FRAMEWORK_COMMIT`), the `<sha> <date>` line a hand update writes.
*Lock*: the proposed committed record of the installed release and its files (5.2). *Engine*: the proposed installer
and updater `sff.py`. *Claim*: creating the update branch first, which only one machine can win. *Ring*: projects
that get a release together; the first, this repository, is the *canary*. *Hold*: a recorded stop of the spread.
*Registered run*: a session with its own state file, watchdog and stop gates. *Fast-forward*: `git merge --ff-only`
of a main checkout to its trunk, the only sanctioned move of a shared main
([keep-git-clean.md](../../.claude/rules/keep-git-clean.md)). *Steward*: chess's merge mode, a queue that merges PRs
one at a time. *Midway*: the corporate sign-in in front of gitlab.aws.dev (AWSBedrockGateway `config/delivery.json`).

## 2. What the design must satisfy

| # | Requirement | Source |
|---|---|---|
| R1 | No update prompts; install and update start from the repository URL; the agent finds the instructions | the ask |
| R2 | The agent decides whether the project runs the newest release, and updates in parallel with other work | the ask |
| R3 | Releases are the unit of distribution; GitHub today, other hosts later | the ask |
| R4 | Claude Code and Kiro | the framework ships both (`clients/`) |
| R5 | Windows hosts; standard library only in shipped code | [tech-stack.md](../../.claude/rules/tech-stack.md); PR #1 (an export carried CRLF hooks), PR #9 (`os.replace` raised `PermissionError`) |
| R6 | No environment variables; credentials only from `credentials/` | [no-environment-vars.md](../../.claude/rules/no-environment-vars.md) |
| R7 | Several sessions share one checkout; nothing lands on main unasked, only a PR through the project's CI | keep-git-clean.md, [remote-ci-must-pass.md](../../.claude/rules/remote-ci-must-pass.md) |
| R8 | Customisations survive | hand updates of 96 to 204 files (section 3) |
| R9 | Verify before running; fetched text is data | [lessons-learned.md](../lessons-learned.md) 2026-11-12: `git credential fill` printed a real token |
| R10 | No network call inside a hook | hooks run on every event ([hooks](https://code.claude.com/docs/en/hooks)) |
| R11 | A bad release must not reach every project at once | velocity root cause RC5 and session-endings point 4 (both in section 3) |
| R12 | Background work must not die with its session | [stop-forensics](stop-forensics-2026-10-10.md): 0 of 82 background tasks woke the model |
| R13 | Automated end-to-end test; this repository's toolchain changes only by promotion | [always-test-e2e.md](../../.claude/rules/always-test-e2e.md), [project-specific.md](../../.claude/rules/project-specific.md) |

## 3. Today

**Install.** The operator attaches the framework as a folder beside the project and pastes a setup prompt
([prompts/README.md](../../prompts/README.md)): `setup-claude.txt` has 257,853 bytes, `setup-kiro.txt` 271,755
(checkout sizes with CRLF, as below). Neither writes `.claude/FRAMEWORK_COMMIT`, so a fresh install records no base
for a later merge. No shipped file records the framework's URL ([update.txt](../../prompts/update.txt) line 3 names
the repository only).

**Update.** `update.txt` (27,802 bytes) has nine steps: pin the framework's HEAD, stop if nothing changed, worktree,
inventory, three-way merge, compile memory, marker, merge a green PR, fast-forward. For a dual project step 1 reads
both setup prompts, 529,608 bytes. Pinning HEAD would ship main's 12 commits since v2026.11.26.1 (`git rev-list
--count v2026.11.26.1..origin/main`). This repository promotes differently: PR #76 wrote files out of the tag with
`git cat-file blob`, changed 5 files and merged 8 min 52 s after opening (`get-pr 76`).

**Detection.** `framework_stale` ([hooklib.py](../../src/hooks/hooklib.py)) compares `CONTRACT_VERSION` with the copy
on the project's own fetched trunk and never reads the framework. The value is `2026.11.02-delivery-8` in
`src/hooks/CONTRACT_VERSION` of all five release tags, so no release was ever announced. chess's clean main is
1,631 commits behind its trunk with `delivery-5` on both sides, and is silent too. `REVISION_NOTICE.md` expires by
date; ccet's and Insights Analyzer's expired on 2026-11-15.

**Measured pain.**
- No project but this one (v2026.11.26.1, `config/toolchain.json` `release_tag`) runs a release; the newest install
  elsewhere is from 2026-10-31.
- The last hand updates changed 96 (AWSBedrockGateway), 109 (ccet), 121 (chess, PR #1409) and 204 (Insights
  Analyzer) files and took 2.7 to 3.6 hours from first branch commit to merge (chess 3.6, AWSBedrockGateway 2.9,
  Insights Analyzer 2.7; ccet's squash merge 7f992ebe keeps no branch commits: unverified).
- Updates turned project guard tests red: Insights Analyzer 15dd00a9d, chess 3eae33ec40, ccet ba882bbb (an earlier
  update, #1169).
- chess printed its close-out verdict in 36 of 95 close-out turns before PR #1409, 0 of 10 after
  ([session-endings](session-endings-analysis-2026-11-01.md) point 4). Its outdated `delivery-5` verdict watcher
  rejected all 37 good merges ([red-pipeline](red-pipeline-analysis-2026-11-02.md) R2). After one release went into
  three projects on 2026-09-06 to 08, their weekly tokens rose about 9 to 21 times; the velocity analysis blames the
  release's content ([velocity](velocity-root-cause-analysis-2026-09-30.md), root cause RC5).

| Project | Installed (marker) | Behind v2026.11.26.1 | Clients | Main customisations | Main update risk |
|---|---|---|---|---|---|
| chess (GitHub, steward) | 5a18930, 2026-10-29 | 295 commits | Claude Code, Kiro | own wrapper; MCP tools in 14 of 20 agents; 2 project gates; local fixes (`--claimant`, #1520) | overwriting local fixes; 15 files in CRLF (13 `.kiro/hooks/*.kiro.hook`, 2 `.claude/rules`); `.kiro/hooks-bin` differs from `.claude/hooks` in 5 modules, lacks 2; instructions at 108,322 bytes (main checkout 108,390; cap 100,000) |
| AWSBedrockGateway (gitlab.aws.dev) | b5ccd93, 2026-10-31 | 294 | Claude Code | own GitLab wrapper and a frozen GitHub fork; 20 hook files differing from b5ccd93 (8 tests), divergences `MIGRATION.md` records; 9 project hook modules | instructions at 98,814 bytes (main checkout 96,210); Midway expiring mid-run |
| ccet (GitHub, trunk `master`) | 510b377, 2026-10-10 | 297 | Claude Code (Kiro frozen, #601) | renamed wrapper without a claim verb; claim-of-record protocol (#619) with its own `gate_claim.py` | the framework's `gate_claim` would allow every worktree; text assuming `origin/main` |
| Insights Analyzer (gitlab.aws.dev) | 510b377, 2026-10-09 | 297 | Claude Code, Kiro | own GitLab wrapper; 4 project gates; 445 tracked `.kiro/agent-state` files | local main diverged (2 ahead, 816 behind); 50 steering files (Kiro limit 32) |

Distances: `git rev-list --count <marker>..v2026.11.26.1`. "Instructions": CLAUDE.md plus unscoped rules, counted
like `test_instruction_corpus_budget.py`, on each trunk; main checkouts trail by 1,631 (chess), 1,221
(AWSBedrockGateway) and 816 (Insights Analyzer) commits, and chess's 2 project gates are on its trunk only. The
wrappers are compared in the convenience report §2. The Kiro-only folders Isengard-Windows-Setup, LinkedIn and
TechSummit 2026 carry no marker.

## 4. What the platforms give us

### 4.1 Claude Code

| Fact | Source |
|---|---|
| Hook exit 0 succeeds, 2 blocks, other codes proceed unless `onFailure: "block"` (v2.1.295+); `SessionStart` can add context | [hooks](https://code.claude.com/docs/en/hooks) |
| CLAUDE.md and unscoped rules reload after compaction | [memory](https://code.claude.com/docs/en/memory), [context-window](https://code.claude.com/docs/en/context-window) |
| Custom subagents start in the background by default in interactive sessions (not under `-p` or the Agent SDK); a foreground one blocks the parent | [sub-agents](https://code.claude.com/docs/en/sub-agents) |
| In a worktree, `CLAUDE_PROJECT_DIR` still points at the project root | [worktrees](https://code.claude.com/docs/en/worktrees) |
| `claude --bg` sessions run under a supervisor process and survive a closed terminal; one moves into a `.claude/worktrees/` worktree before its first edit | [agent-view](https://code.claude.com/docs/en/agent-view) |
| A subagent in a `.claude/worktrees/` worktree loads neither its CLAUDE.md nor its rules; a desktop-app worktree session does | [worktrees](https://code.claude.com/docs/en/worktrees) |
| Plugins: an update reaches a live session after `/reload-plugins`; third-party marketplaces do not auto-update by default; enabling in project settings installs nothing; cloud sessions skip repository marketplaces; CLAUDE.md is not loaded; subagents ignore `hooks`, `mcpServers`, `permissionMode` | [loading](https://code.claude.com/docs/en/plugins/loading), [components](https://code.claude.com/docs/en/plugins/components), sub-agents |
| The framework's hook launcher exits 0 when `hooks.py` is missing: a half-written tree fails open | [hooks.py](../../src/hooks/hooks.py) `LAUNCHER` |

`claude --bg` belongs to agent view, a research preview (agent-view). **Not provided:** a pin or merge of project
files, rules in plugins, installation on clone, Kiro.

### 4.2 Kiro

| Fact | Source |
|---|---|
| Powers have no project scope, only global and per-agent inclusion (`includePowers`) ([configuration](https://kiro.dev/docs/configuration/)), and are updated by hand; an imported skill is a one-time copy | [powers](https://kiro.dev/docs/powers/installation/), [skills](https://kiro.dev/docs/skills/) |
| CLI 3.0.0 (2026-11-03) made V3, the new agent engine, the default; since 2.37.0 V3 rewrites V2-format agents in place, leaving `.json.bak`; a non-interactive V3 run of a V2 agent exits 4 | [changelog](https://kiro.dev/changelog/cli/), [upgrade-agent](https://kiro.dev/docs/cli/v3/upgrade-agent/) |
| CLI 3.1.0+ loads at most 32 `file://` resources and 100,000 characters per agent | [configuration-reference](https://kiro.dev/docs/custom-agents/configuration-reference/) |
| IDE 1.0 replaced `.kiro.hook` files with v1 `.kiro/hooks/*.json`; manual hooks are not migrated (a manual steering file runs as `/<filename>`) | [whats-new-v1](https://kiro.dev/docs/ide/whats-new-v1/hooks/) |
| A standalone v1 SessionStart hook fires in the IDE and CLI V3; agent-profile hooks run in the CLI only; a V3 Stop hook can return `{"decision": "block"}` | [hook types](https://kiro.dev/docs/hooks/types/), [2x-reference](https://kiro.dev/docs/cli/2x-reference/), [configuration-reference](https://kiro.dev/docs/custom-agents/configuration-reference/#hooks-field) |
| Interactive V3 sessions ask to trust a folder (2.33+); `--trust-workspace` covers one launch (2.34+); non-interactive runs are not asked; writes into `.kiro/agents` or `hooks` always ask | [permissions](https://kiro.dev/docs/permissions/) |
| Newest: CLI 3.6.0, IDE 1.5.11; this machine runs kiro-cli 2.5.0 | changelog, `kiro-cli --version` |

**The framework's Kiro side.** The 20 agents in `clients/kiro/agents/` use `toolsSettings`, which V3 ignores
([subagents](https://kiro.dev/docs/custom-agents/subagents)); `setup-kiro.txt` PART 9 writes `.kiro.hook` files.
[clients/kiro/README.md](../../clients/kiro/README.md) (prompts take no arguments, no slash commands) and
[kiro_hooks.py](../../src/hooks/kiro_hooks.py) (no compaction hook) are stale. **Not provided:** a per-project
package or pin, update detection, a merge, URL install from the CLI, unattended agent writes, a minimum-version key.

### 4.3 Release distribution

**This repository today.** Tags are annotated and unsigned (`git tag -v v2026.11.26`: "error: no signature found");
there are no Release objects (`call repos/list-releases`: `[]`), no immutable releases and no rulesets. The
repository is public: `git -c credential.helper= ls-remote --tags <url>` lists the tags with no credential.

| Host | Offers | Missing for us | Source |
|---|---|---|---|
| GitHub | asset digests; immutable releases lock tag and assets, with an attestation; tag rulesets | a mutable re-upload changes the digest; verification uses `gh release verify` / `verify-asset` (Sigstore libraries: unverified); anonymous REST: 60 calls/hour | [digests](https://github.blog/changelog/2025-06-03-releases-now-expose-digests-for-release-assets/), [re-upload](https://github.com/orgs/community/discussions/161656), [immutable](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases), [conventions](../api-reference/github/conventions.md) |
| GitLab | `releases/permalink/latest`; package checksums; protected tags | attestations need the Ultimate tier (Experiment) | [verify](../api-reference/gitlab/rest/verify.md) (releases), [package](../api-reference/gitlab/rest/package.md) (checksums), [create](../api-reference/gitlab/rest/create.md) (protected tags), [security-platform](../api-reference/gitlab/rest/security-platform.md) (attestations) |
| Plain git (any host, mirror, `file://`) | SSH-signed tags checked by `git verify-tag`; the hash chain covers every file | no "latest" (sort by name); one signature per tag | [verify-tag](https://git-scm.com/docs/git-verify-tag), [git-config](https://git-scm.com/docs/git-config) (`gpg.format=ssh`, `gpg.ssh.allowedSignersFile`) |

copier works on the same three-way model ([copier](https://copier.readthedocs.io/en/stable/updating/)), but it is a
third-party package (R5).

## 5. The proposed mechanism

### 5.1 First install: "point the agent at the repository"

The operator writes one sentence naming the URL, the clients and the fingerprint of the release-signing SSH key:
"Install the SoftwareFactoryFramework from `<url>` for Claude Code / Kiro / both, signer `SHA256:…`". Then:

1. The agent reads only the README's "For agents" section, as data. Its six fixed lines say: find the newest release
   tag, never main; fetch and verify it; run the engine from the tag in plan-only mode; this repository's own
   CLAUDE.md and `.claude/` serve framework development, not the target.
2. `git -c credential.helper= ls-remote --tags <url> "refs/tags/v*"` lists releases; the newest wins; yanked
   (withdrawn) tags are skipped.
3. The tag goes into a bare cache (a repository without a checkout) and is checked with `git verify-tag` against the
   fingerprint in the sentence, or the signers another project on this machine pinned for that URL.
4. `sff.py`, read out of the tag, runs `install --plan-only`: it detects forge, trunk, clients and labels and writes
   nothing. One batched question of at most five lines follows; reversible choices are decided and logged.
5. `.gitignore` entries first (credentials, venv), then the venv with pinned check tools and per-clone git settings.
6. Claim, worktree, `apply`, the judgement tasks of the notes' Migration heading (Appendix A), then checks:
   `sff.py verify`, `hooks.py selftest`, lint, types, security, affected tests, `kiro-cli agent validate`.
7. One push, a PR through the new wrapper (the agent stops once for you to paste the forge token into `credentials/`,
   the sensitive-information exception of [continuous-work.md](../../.claude/rules/continuous-work.md); convenience
   `auth check` verifies it), a bounded wait, the merge. Without a forge: local checks, rebase, `--ff-only`, under the
   same merge rule (decision 1).

**Why the first read is safe.** The URL came from the operator in chat. The README section only points at the
release. No code runs before the signature matches a key the operator named; the engine first only plans; the
result lands as a reviewable PR. Residual: the README sits on unsigned main, and without a fingerprint the agent
trusts whichever key signed the first release it sees.

### 5.2 The lock

| File | Holds |
|---|---|
| `config/toolchain.json` (extended here; a new file in the four other projects) | release tag, each file's source and class, framework URLs, project profile, overlays, update policy, the settings entries the framework owns |
| `config/toolchain.sha256` (new, `sha256sum` format) | one checksum per framework file and per merged file's unmodified base |
| `.claude/FRAMEWORK_COMMIT`, `<hooks folder>/RELEASE` (new) | `<sha> <date>` as today; the tag name |

Checksums sit in plain text: detect-secrets 1.5.0 flags quoted hex in JSON, not a `sha256sum` line (string scans,
this repository's baseline). The JSON keeps its name: the integrity test, the project gate `gate_toolchain_paths`
and its writer `toolchain_manifest.py` use it. chess's `config/toolchains.json` is unrelated, one letter away.

### 5.3 The update check

- **When:** `sff.py status --refresh`, at most once per 24 hours per clone, from the orchestrator's Remote Sync step,
  `/close-session` and `/continue-work`, which already use the network. Never inside a hook.
- **Cost:** one `git ls-remote --tags`; a fetch only for a new tag; no API call, token or rate limit. This is the
  convenience report's decision 9 read, done by the engine: no wrapper `release latest` needed (the GitLab transport
  refuses github.com, its §3.12).
- **Result:** a cache file; exit 0 current, 10 available, 11 installed release yanked, 20 local drift, 1 error,
  2 usage (0 to 2 as in the convenience report's principle 4; 10, 11, 20 are the engine's own). "Available" also
  needs the ring's waiting time passed, the previous ring healthy, and no hold.
- **Hooks:** the session-start hook only reads the cache file (today it starts git on a cache miss,
  `gate_reinject.run`). `framework_stale` compares RELEASE instead of `CONTRACT_VERSION`, so a contract change
  (convenience decision 4) is announced by the notes' Contract-bump field; a feature branch gets rebase advice from
  the merge base.

### 5.4 The update run

1. **Claim.** If a `framework-update-*` PR is open, stop (no wrapper verb lists PRs today: `call`, or the convenience
   report's core-later `pr list --head`). Otherwise push an empty, dated commit to
   `framework-update-<tag>`, on the condition that the branch does not exist yet; exactly one machine wins.
2. **Where it runs.** The winner starts the update as its own registered run, so issue work never waits. Preferred: a
   separate `claude --bg` session, once a test run shows it loads the project's hooks and arms its watchdog
   (unverified). Fallback: `/framework-update` at close-out. Never a subagent of the work session: background ones
   die with it (R12), foreground ones block it through CI waits. Its working folder stays the main checkout, so agent
   discovery cannot load the unmerged release's agents; but a `claude --bg` session enters a worktree before its first
   edit (4.1), and whether it then loads that worktree's agents is unverified.
3. **Plan.** The installed engine verifies the tag (signature against the pinned signers, name, date, ancestry; no
   downgrade without `--rollback`) and plans each file.
4. **Apply** in the worktree only, then the checks of 5.1 step 6.
5. **Deliver.** One push; a PR through the project's own wrapper (GitLab needs the convenience layer's
   `pr create --body-file`: `mr create` takes no description) with the plan, the notes of every release crossed, the
   conflicts and a "Framework feedback" section; bounded waits; the merge per decision 1 (under the steward: queued
   until it lands).
6. **Reach live sessions.** Hooks run from the main checkout, so nothing changes until it fast-forwards. That needs
   only "nothing modified or untracked in a path the fast-forward touches", no longer a fully clean checkout (today's
   rule blocks this very checkout, which holds untracked reports). Hooks change at the next event, agents at the next
   delegation, rules at compaction.

### 5.5 How customisations are kept

| Class | Owner | Update rule |
|---|---|---|
| managed | framework | replace if unchanged since install, else a conflict for the agent |
| merged | shared | three-way merge of old release (with the recorded overlays), new release and project copy |
| structured | shared, per entry | settings hook and permission entries, CLAUDE.md and `.gitignore` blocks: union; the framework removes only entries it recorded as its own |
| seeded | project after first write | written only when absent |
| project | project | never touched: project gates and rules, wrapper extensions (convenience principle 8); a fork only until its verbs migrate (principle 11) |
| tolerant | Kiro agents until Phase 5 | Kiro's own rewrite is undone only when the `.json.bak` equals the committed file |

*Overlays* store recurring customisations as data: a parameter (ccet's `master`), an added front-matter line (the
`tools:` line differs from the release in 15 chess, 10 ccet and 18 Insights Analyzer agents), an exclusion, a
literal replacement. A gate refuses edits of framework files outside an update branch and names the overlay route or
`sff.py own <path> --reason`.

### 5.6 Kiro

One engine and one lock serve both trees, which ends chess's `.kiro/hooks-bin` lag.
- **Detection:** a standalone v1 `.kiro/hooks/sff-session-start.json`; an agent-profile hook does not reach the IDE.
- **Updater:** its own session, `kiro-cli chat --agent framework-updater --trust-workspace`. Kiro asks before each
  write into `.kiro/agents` and `.kiro/hooks`, so a Kiro-hosted updater cannot install them unattended (whether the
  engine's shell writes trigger that prompt: unverified). In a dual project the Claude Code updater writes both trees.
- **Clean checkout:** until the framework ships V3 or "universal" agents (readable by both engines), every V3 launch
  rewrites `.kiro/agents/*.json` and blocks the fast-forward; release CI checks this with `kiro-cli agent upgrade
  <folder> --dry-run`.
- **Limits:** steering globs stay under 32 files and 100,000 characters (chess's main checkout loads 44 files,
  133,397 characters; 137,061 on its trunk). The release data records a minimum Kiro version, checked against
  `kiro-cli --version`.

### 5.7 Other hosts

Only the git protocol touches the framework, and trust rests on the tag signature, not the host, so the lock can
list mirrors, a new host or a `file://` path. The project's own forge stays separate (its wrapper, CI and Midway).
Project CI never fetches the framework: `sff.py verify --offline` checks files against the committed checksums.

### 5.8 Rollback

Before the merge, close the PR. After it, `git revert -m 1 <merge>` or `sff.py plan --release <previous> --rollback`;
both write a hold into the lock in the same commit, so the next check does not re-apply the bad release. Tags are
never deleted or moved: a fix release's signed tag message yanks the bad one, and an unsigned hold in the framework's
`config/rollout.json` stops further spread without the key. Not covered: side effects taken, rules already loaded.

## 6. Definitions the decisions use

**Mechanical** means: no conflict, no class or signer change, nothing yanked, green CI and a passed *capability
check*, which compares the wrapper verbs a release needs with the project's wrapper and CI calls (the migration table
of the convenience report's principle 11, read against the project wrapper's `verbs --json`, principle 9).
**Ring health:** selftest green, trunk CI green on the next 3 PRs, close-out rate no worse, tokens per closed issue
within 1.5 times (collection unverified).

## 7. Moving the existing projects

- **Step 0a (settled, section 9):** move the projects' local fixes into the framework: chess
  `start-issue --claimant` (898aa108f4) and its trunk-copy delivery read (07c7d1dfe8); ccet's registry
  verify-after-write and Insights Analyzer's #364 step 0 (commits for these two unverified).
- **Step 0b (decision 5):** one hand update per project with `update.txt` pinned to a release tag, so adoption
  starts from a known release.
- **PR A, "adopt",** changes no installed content: a file equal to a release file becomes managed, one equal to an
  earlier framework version becomes merged, any other becomes project. It proposes overlays.
- **PR B** is the normal update; its `CONTRACT_VERSION` sorts above every project's, so the installed
  `framework_stale` announces it.

| Order | Project | Waits for | Notes |
|---|---|---|---|
| 0 | this repository (canary) | Phase 2 | the PR #76 hand promotion becomes `sff.py update` |
| 1 | ccet | Phases 3, 4 | overlays for `master`, the wrapper name, `tools:` grants; `gate_claim.py` stays project |
| 2 | AWSBedrockGateway | Phases 3, 4 | `MIGRATION.md` divergences become merged or project files; memory compiled |
| 3 | Insights Analyzer | Phase 5 | diverged main needs you once per machine; `.kiro/agent-state` untracked |
| 4 | chess | Phase 5, the convenience report's core-now verbs | PR B goes through the merge queue; the steward switch `update.txt` opens as a second PR ("PR 2") becomes a step PR B records for after its merge; CRLF fixed in its own commit |
| – | Kiro-only folders | decision 6 | |

| When | Steps left for you |
|---|---|
| per release | read the printed delta; `git tag -s`; push the tag |
| once per project | the install sentence; at most one batched answer; approve the install PR, or PR A and PR B |
| once per clone or machine | the forge token in `credentials/`; Kiro folder trust; Claude Code workspace trust (interactive runs; [worktrees](https://code.claude.com/docs/en/worktrees)); the user-level `crossSessionInbound: accept`, which an update cannot set (update.txt Delivery item 5) |
| steady state | nothing for a mechanical update; approving the others; a fast-forward on a dirty or diverged machine; Midway renewal |

## 8. Phased plan

| Phase | Delivers | Usable on its own as | Size | Depends on |
|---|---|---|---|---|
| 0 | `update.txt` pins the newest tag; setup writes `FRAMEWORK_COMMIT`; README "For agents"; stale Kiro texts fixed; a release | no unreleased content ships | S | none |
| 0b | one hand update per project | drift stops meanwhile | a prompt per project | 0 |
| 1 | signing, signer rotation, tag ruleset, RELEASE file, notes, `build_release.py prepare` (prints the delta), release workflow | verifiable releases | M | 0 |
| 2 | engine, cache, lock, classes, worktree-aware paths gate, `verify --offline`, bootstrap, end-to-end test on Ubuntu and Windows | this repository promotes with `sff.py update` | L (3 issues) | 1 |
| 3 | update check, staleness by RELEASE, claim, updater run, the two test runs (background session, worktree rules), rollback hold, ring evidence, relaxed fast-forward | this repository updates itself | M | 2; convenience `pr list --head`, and `pr create --body-file` on GitLab |
| 4 | overlays, rules moved out of the prompts, capability check, feedback collection | customised projects update mechanically | M to L | 2; convenience-layer spec |
| 5 | Kiro parity (5.6) | Kiro trees stop drifting | M | 2 |
| 6 | `adopt`, then one issue per project | adopted projects update themselves | an issue per project | 3, 4; 5 for dual |
| 7 | `update.txt` retired; setup prompts become authoring guides; Stop hooks with `onFailure: "block"` | no update prompts | S (estimate) | 6 |

Sizes per proportionality.md; the designs estimate 16 to 23 agent-days in total (unverified).

## 9. Decisions for the operator

1. **May agents merge an update on their own?** (a) Only mechanical ones (recommended; section 6: no conflict, no
   ownership or signer change, nothing withdrawn, needed wrapper verbs present, CI green): most releases need nothing
   from you, the rest wait for your approval. (b) You approve every merge: one approval per project and release.
   (c) Agents only report a new release: you start each update.
2. **What proves a release comes from you?** (a) You sign each release tag with either of two SSH keys, after
   reading the printed changes (recommended): a hijacked GitHub account alone cannot ship, a lost key is survivable;
   you keep two keys safe. (b) Also signed commits on main: a signing key on every machine. (c) Only GitHub's tag
   protection and immutable releases: trust rests on the account, so agents never merge alone.
3. **How fast does a release spread?** (a) In stages on evidence (recommended): this repository; ccet once this one
   is healthy and 2 days have passed; the rest once ccet is healthy and 5 more have passed; any agent can stop it. A
   bad release reaches one or two projects; the last wait longest. (b) Fixed time windows: on schedule, healthy or
   not. (c) All at once: a bad release hits all, as on 2026-09-06 to 08 (section 3). (d) You start each stage by hand.
4. **May an update run in its own background session?** The only non-blocking way found is a separate `claude --bg`
   session, a research preview (4.1). (a) Yes, once a Phase 3 test run shows it loads the project's hooks and arms its
   watchdog (recommended): updates run beside work, as asked; until then at close-out. (b) No: every update waits for
   a close-out.
5. **One last hand update per project now, with `update.txt` pinned to a release tag?** It runs the prompt to be
   retired once more. (a) Yes (recommended): four runs of 2.7 to 3.6 hours each (section 3); drift stops and the
   move-over starts from a known release. (b) No: drift grows until Phase 6.
6. **Bring the Kiro-only folders (Isengard-Windows-Setup, LinkedIn, TechSummit 2026) under the updater?** (a) No
   (recommended): no work; they keep their files and get no updates. (b) Yes, after Kiro parity (Phase 5): one
   adoption issue each.

**Settled, not asked.** Local fixes move into the framework before adoption (Step 0a), or adoption overwrites them
([design-principles.md](../../.claude/rules/design-principles.md) rule 3: avoid breaking changes). Claude Code plugins
wait: no rules, no install on clone (4.1), gates outside review, and decision S1 of the
[self-hosting proposal](self-hosting-proposal-2026-11-07.md) (in-repo install pinned to a release tag) reversed; the
judges scored that design lowest (Appendix B).

The wrapper decisions are in section 6 of the convenience report; answer its decision 9 with 5.3 here, which puts the
same tag read in the engine.

## 10. Risks and what is still unverified

**Risks.**
- The first adoption is large (294 to 297 commits behind; past hand updates 96 to 204 files); Step 0b shrinks it.
- A lost key stops updates (two signers mitigate). `git.exe` started from Python can miss `ssh-keygen`; the engine
  sets `gpg.ssh.program`, and a Windows job tests it.
- Textual merges miss conflicts of meaning; guards and instruction caps can go red (chess is over the cap already).
- During a fast-forward the tree is briefly mixed, and a missing `hooks.py` fails open until Phase 7.
- Dirty touched paths or a diverged main block the fast-forward; Kiro drifts until Phase 5.
- Midway can expire mid-update; a corporate `core.hooksPath` conflicts with `.githooks`.
- A hijacked account plus an unread delta, or a stolen key plus green CI, can land in auto-merge projects.

**Unverified.** Whether a `claude --bg` session loads the project's hooks and arms its watchdog; whether such a
session, once in the update worktree, loads its agents and rules (a subagent there does not, 4.1); `[skip ci]` on the
claim push; a confirmation prompt before the downloaded engine runs; whether a local Kiro session survives a closed
terminal (not documented), re-asks for trust in a new worktree, or prompts for the engine's shell writes; the health
and token collection; the minimum git for SSH checks (about 2.34); release equivalents of chess's #1520 fixes;
instruction sizes after the merges; the projects' detect-secrets baselines; the effort estimate.

## Appendix A. Mechanics worth keeping

**Engine** (`src/payload/scripts/sff.py`, run as `python -I -X utf8`): `install [--plan-only]`, `adopt`, `status
[--refresh]`, `plan --release <tag> [--rollback]`, `apply` (clean `framework-update-*` worktree only, never commits),
`verify [--offline]`, `claim`, `own <path> --reason <text>`, `doctor [--clone --fix]`, `update`. `<tag>:<path>`
names reach git on stdin, because Git Bash rewrites path-like arguments. Framework git calls add `--git-dir=<cache>
-c credential.helper= -c core.hooksPath=<empty folder> -c gpg.ssh.program=<Git's ssh-keygen>`. The engine never
contacts the project's remote, never pushes, reads no environment variable and nothing in `credentials/`. The cache
is never checked out (no repeat of the PR #1 CRLF export); `apply` retries `os.replace` on `PermissionError`.

**Claim.** `git push --force-with-lease=refs/heads/framework-update-<tag>: origin
refs/sff/claim/<tag>:refs/heads/framework-update-<tag>`. The empty expected value means "must not exist"; a plain
push lets both racers win, because git reports an up-to-date ref as success. The commit carries Claimant-Machine,
Session-Id and Claimed-At (GitLab adds `-o ci.skip`; without a forge, a lock file replaces the push). After 24 hours
without a PR another machine takes over with a fast-forward push.

**Lock fields** added to `config/toolchain.json`: `release_tag` (`legacy` before adoption), `classes`, `source`,
`profile` (clients, forge, trunk, delivery, wrapper, checks, labels, Kiro active or frozen), `overlays`, `policy`
(update mode, auto_merge, ring, hold), `permissions_owned`. The existing sections stay string-valued, as
`toolchain_manifest.string_section` requires (a tool of this repository only; whether the engine takes it over is open).

**Release data and pipeline.** `templates/release/` holds data only: layout, adoption index, migrations, wrapper
contract, owned permissions, pinned check tools, minimum versions, `allowed_signers`, `notes/<tag>.md` (Contract-bump,
Breaking, Removed, Migration, Operator-steps). A tag push is refused unless signed, annotated, on main, with green
trunk CI, RELEASE equal to the tag, and signer changes verified against the old signers.

**Gates and rollback.** The issue-loop handshake prints the notes of every crossed release instead of the
date-expiring REVISION_NOTICE. A shipped `gate_framework_paths` replaces this
repository's project gate `gate_toolchain_paths` (no `src/hooks/` copy), which resolves targets against the main
checkout and so never matches a file in a worktree. A lock whose tag moved backwards without a hold fails
the integrity check; the previous engine stays readable from the cache.

**The critic's 24 gaps, grouped, and the answer.** Updater lifetime: own run. Project CI: committed checksums.
Worktrees: containing-worktree gate, merge-base advice. Signer rotation: old-key commit. Clean checkout: touched
paths only. Bootstrap: venv, `doctor`, `delivery: local`. Pushes: the engine never touches the project's remote.
Claims: dated commit, leased takeover. Rings and rollback: health evidence, hold. Merge bases: committed bytes,
per-file adoption bases. Trust: minimal README, fingerprint, delta read. Kiro and Windows: corrected claims, a
Windows job. Release cutting: `prepare`. Operator steps: section 7.

## Appendix B. The four designs and the judges' scores

| Design | Operator effort | Safety | Maintain-ability | Fatal flaws named by the judges |
|---|---|---|---|---|
| A. Release bundle: immutable GitHub Releases with archive, manifest and `sff.py`; a committed lock | 8 | 8 | 7 | none |
| B. Plugin plus companion: agents, commands, skills and hooks as a Claude Code plugin; a sync script for the rest | 4 | 4 | 3 | updates need `/reload-plugins`; the `sff:` prefix breaks every name; gates outside the reviewed repository, none on a clone without the plugin, and one untracked settings line turns them off; contradicts S1 |
| C. Signed-tag sync: copier-style render and `git merge-file` from signed tags, git protocol only | 7 | 7 | 8 | none |
| D. Agent-native kit: `INSTALL.md`, `UPDATE.md` and a manifest, carried out by an agent | 6 | 4 | 5 | release prose run as procedure, signatures optional; customised files kept or overwritten by judgement; not reproducible |

The operator-effort judge chose A, the safety judge A with C's signed tags, the maintainability judge C with A's
lock. The recommendation builds on A with C's trust root and git-object reads, D's interim fix, plain-text checksums
and two-PR adoption, and B's list of changes never merged automatically.

## Sources

Besides the inline links: [gate_reinject.py](../../src/hooks/gate_reinject.py),
[gate_toolchain_paths.py](../../.claude/hooks/gate_toolchain_paths.py),
[orchestrator](../../clients/claude/agents/issue-work-orchestrator.md) (Remote Sync). Project facts: read-only git
and `python -I`; forge facts: GET calls of the wrapper.
