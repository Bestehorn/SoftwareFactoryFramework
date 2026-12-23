# Design — issue #92: machines follow a landed framework update

Tier: M. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-001 onward).

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — operator
>
> > /auto-work
> >
> > The five non-negotiables: never ask which issue to do next; never stop until done; claim every issue
> > immediately; always work on the latest code; one worktree per issue and leave git clean.
>
> ## 2026-12-23 — orchestrator
>
> Selected #92 after #91 closed: it is unblocked, and it fixes an observed defect (`CONTRACT_VERSION` has been
> unchanged at every release tag since v2026.11.09, so no machine has ever been told about a release). Claimed at
> 2026-12-23T17:50:10Z, tier M. The issue's open questions are settled in DL-002 to DL-004.

## Overview

`hooklib.framework_stale` learns to read the release tag of the marker beside `CONTRACT_VERSION`, in the same batch
call. In a main checkout, a new `hooklib.framework_follow_verdict` turns a stale answer into one of five verdicts,
UNCHECKED being the one a failed git call gives (DL-011). A shared `hooklib.framework_follow_lines` words each
verdict once, for both gates. `gate_reinject` prints the lag and
the verdict at every session start. `gate_issue_loop` refuses a stop once per run and release, except on HOLD. The
rule, agent and prompt texts state the same precondition. The hooks still never move the checkout and never reach
the network.

## Design

### D1 — The stale signal (AC-1.1 to AC-1.5, UB-1, UB-2)

```python
MARKER_FILENAME = "FRAMEWORK_COMMIT"                           # <host.config_dir>/FRAMEWORK_COMMIT
RELEASE_TAG_RE = re.compile(r"v([0-9]{4})\.([0-9]{2})\.([0-9]{2})(?:\.([0-9]+))?", re.ASCII)  # used with fullmatch

class FrameworkStale(NamedTuple):
    ref: str               # "<remote>/<branch>", the form returned today
    trunk_contract: str    # the trunk's CONTRACT_VERSION; "" when the trunk has none
    local_contract: str    # the checkout's, as contract_version() reads it
    trunk_tag: str         # "" when the trunk's marker has no release tag
    local_tag: str         # "" when the checkout's marker is missing or has none
    contract_change: bool  # D2

def release_tag_key(tag: str) -> Optional[Tuple[int, int, int, int]]
def marker_tag(line: str) -> str
def local_marker(project_dir: Path, host: Host = CLAUDE) -> str
def framework_stale(project_dir: Path, local_version: str, host: Host = CLAUDE) -> Optional[FrameworkStale]
def framework_ack_key(stale: FrameworkStale) -> str            # trunk_tag, else trunk_contract
```

- `FrameworkStale` is a `typing.NamedTuple`, not a dataclass. Its first two fields sit where today's 2-tuple has the
  ref and the trunk's version, so `test_freshness_cache_spares_git_while_the_refs_are_unchanged` reads `first[1]`
  as before.
- **Breaking change** (design-principles.md 3): `framework_stale` and `framework_stale_cached` returned a pair, and a
  caller that unpacks it (`ref, version = stale`) now raises `ValueError`. The two in-repository callers,
  `gate_reinject.run` and `gate_issue_loop.run`, unpack it today and are rewritten here to read the fields by name.
- `release_tag_key` returns `(year, month, day, N)` as integers, with N = 0 when absent, or `None` when
  `RELEASE_TAG_RE.fullmatch` fails. `marker_tag` returns the third whitespace-separated field of a marker line when
  `release_tag_key` accepts it, else `""`. `local_marker` returns the first line of
  `project_dir / host.config_dir / MARKER_FILENAME`, stripped, or `""` when the file is absent. It reads the working
  tree, not HEAD.

`framework_stale` works in these steps:

1. `rev-parse --git-dir` and `for-each-ref --format=%(refname) %(symref) refs/remotes`, and the trunk ref of each
   remote, are unchanged.
2. The checkout's side is `local_version` (`unversioned` reads as `""`, as today) and
   `marker_tag(line=local_marker(project_dir=project_dir, host=host))`.
3. One `git cat-file --batch`, with two object names per trunk ref on standard input:
   `<ref>:<host.hooks_dir>/CONTRACT_VERSION` and `<ref>:<host.config_dir>/FRAMEWORK_COMMIT`. It runs through
   `_git_bytes`, a sibling of `_git` with the same fixed argv, no shell and `nosec` note, which takes bytes input and
   returns the exit status and the stdout bytes; `_git` and its signature are unchanged. The parser reads each
   header and then the blob by the size in its header: `<oid> SP <type> SP <size> LF <contents> LF`, or
   `<object> SP missing LF` (git-scm.com `git-cat-file`, BATCH OUTPUT). A CRLF marker or a
   two-line `CONTRACT_VERSION` therefore cannot shift the answers that follow. Each answer is matched to its object
   name by position.
4. A trunk's contract is the first line of its blob with all whitespace removed, as `contract_version` treats the
   checkout's. Its tag is `marker_tag` of the marker blob's first line. An unparseable tag reads as `""`, so that
   ref is judged by its contract only (AC-1.3).
5. A ref is stale when one of these holds:
   - its tag key exists, and the checkout's key is `None` or smaller;
   - its contract is non-empty and greater than the checkout's in string order. This is today's rule (UB-2).
6. Among the stale refs, the one with the greatest `(tag key or (), trunk contract)` wins. Ties go to the first in
   remote-name order, the order the refs are built in. The result is a `FrameworkStale` for that ref.

The function still makes three git calls in all, reads local tracking refs only, and fetches nothing (UB-1).

### D2 — The contract change (AC-3.1, AC-3.7)

- `contract_change` is true when `trunk_contract` is non-empty and differs from the checkout's contract (DL-002).
  A trunk without the file has no contract to change.
- `src/hooks/MIGRATION.md` §3 gains one sentence after "That is the whole deployment procedure.": "A release that
  changes the contract (state fields, gate vocabulary) bumps `CONTRACT_VERSION`, and its release notes say so: every
  machine then holds that release while another registered run there is live and not parked (§3b)."
- This change bumps `src/hooks/CONTRACT_VERSION` (DL-006): it changes the acknowledgement key and the gate
  messages, and today's hooks announce only a newer `CONTRACT_VERSION` (UB-2). Its release is a contract change.

### D3 — The verdict (AC-2.1, AC-3.2, AC-4.1 to AC-4.3)

```python
FOLLOW = "FOLLOW"
HOLD = "HOLD"
BLOCKED = "BLOCKED"
DIVERGED = "DIVERGED"
UNCHECKED = "UNCHECKED"      # a verdict git call failed: cannot tell, nothing forced, no refusal
BLOCKED_PATH_LIMIT = 10

class FollowVerdict(NamedTuple):
    verdict: str
    paths: Tuple[str, ...]   # BLOCKED: the changed touched paths, sorted, at most BLOCKED_PATH_LIMIT
    more: int                # BLOCKED: how many further changed touched paths exist
    runs: Tuple[str, ...]    # HOLD: the run ids that hold the release

def is_main_checkout(project_dir: Path) -> bool                 # (project_dir / GIT_DIRNAME).is_dir()
def framework_follow_verdict(*, project_dir: Path, stale: FrameworkStale, session: str) -> FollowVerdict
```

The verdict is computed only for a stale main checkout (DL-008). Every call goes through `_git_bytes` (D1) in
`project_dir`, with a fixed argv and no shell, against `ref = "refs/remotes/" + stale.ref`. Paths are compared as
bytes and decoded with `errors="replace"` only for the report. The checks run in this order, and the first that
applies decides:

1. **DIVERGED.** `merge-base --is-ancestor HEAD <ref>` exits 1. git-scm.com `git-merge-base`: "exit with status 0
   if true, or with status 1 if not. Errors are signaled by a non-zero status that is not 1".
2. **BLOCKED.** The touched paths are the output of `diff --no-renames --name-only -z HEAD <ref> --`. The changed paths
   come from `--no-optional-locks status --porcelain -z --untracked-files=all --no-renames`, the global option
   before `status` so the hook takes no `index.lock` (git-scm.com `git-status` BACKGROUND REFRESH: "Scripts running
   status in the background should consider using git --no-optional-locks status"). Each entry is `XY path`, and
   its path is the entry after its first three characters. `-z` means paths are neither quoted nor munged
   (git-scm.com `git-diff` `-z`; `git-status`: "no quoting or backslash-escaping is performed"). `--no-renames`
   gives one path per entry, and on the diff it also lists a renamed file's old path, which the fast-forward
   deletes. `--untracked-files=all` lists "individual files in untracked directories". A touched path with any
   status entry (modified, staged, deleted or untracked) makes the verdict BLOCKED.
3. **HOLD.** `stale.contract_change` holds, and `live_unparked_runs` (D4) returns at least one run.
4. **FOLLOW** otherwise.

Any other exit status of these three calls, or git failing to start, gives UNCHECKED: the report says the
checkout's state could not be read and nothing is forced, and the loop gate does not refuse (D6).

The verdict depends on the working tree, so it is never cached. The loop gate computes it only while the run's
acknowledgement for the release is absent (D6). These three calls are not part of `framework_stale`'s count (UB-1).

### D4 — Live and parked runs (AC-3.3 to AC-3.5)

```python
REGISTRY_FILENAME = "registry.json"
REGISTRY_HEARTBEAT = "last_heartbeat"
REGISTRY_STATE_DIR = "state_dir"
REGISTRY_RUN_ID = "run_id"
HEARTBEAT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"   # utc_stamp's format, read as UTC
PARKED_PHASES = frozenset({"PARKED"})
LIVE_WINDOW_SECONDS = 3 * 60 * 60

def declared_run_dir(*, state_dir: str) -> str                  # factored out of resolve_run_dir
def live_unparked_runs(*, project_dir: Path, session: str, now: Optional[float] = None) -> Tuple[str, ...]
```

- **Where.** For each host h of `CLAUDE` and `KIRO`, `<project_dir>/<h.config_dir>/agent-state/
  issue-work-orchestrator/registry.json`, the base `Context.state_base` builds for that host, when it exists
  (DL-007). `gate_session_register` registers every session there, whatever agent it runs. A registry that cannot
  be read, or is not an object, yields no runs.
- **Skipped.** In each registry, the entry keyed by `session` (AC-3.5), and every entry that is not an object.
- **State files.** In the run directory `<orch>/<declared_run_dir(state_dir=...) or "runs/" + key[:8]>`.
  `declared_run_dir` is `resolve_run_dir`'s rule for a declared `state_dir` (`RUNS_RELATIVE_RE`, no `..`, the
  trailing `/` removed, else `""`), factored out so both call it; identity resolution behaves as today. A run with no
  `resume_state.md` holds nothing.
- **Live.** `abs(now - newest) <= LIVE_WINDOW_SECONDS`, where `newest` is the latest of `last_heartbeat` parsed
  with `HEARTBEAT_FORMAT` (an unparseable value counts as absent) and the `st_mtime` of `resume_state.md` and of
  `workflow_state.md`. The registry `status` is not read: `gate_session_register._upsert_registry` seeds every
  session `starting`, and nothing writes `active`. This departs from run-identity.md §1 ("an active status plus a
  fresh last_heartbeat") for this check only (DL-007); the orchestrator's lock reclaim keeps §1.
- **Parked** (DL-012) when `run_is_released(status=..., phase=..., awaiting=..., mode=...)` holds for each state file
  that exists, read with `parse_state`. `resume_state.md` gives all four fields. `workflow_state.md` gives its own
  `Status` and `Phase`, with `AWAITING_USER` and `MODE` from `resume_state.md`, else its own, as
  `gate_spec_stop.run` reads `AWAITING_USER`. Released means an idle `Status`, a terminal `Status` or `Phase`, a
  hand-off `Phase` under a single-issue `MODE`, or a substantive `AWAITING_USER`, so a loop run at `HANDED_OFF` is
  not parked. A run whose either file has a `Phase`, stripped and upper-cased, in `PARKED_PHASES` is parked too.
  `PARKED` is #104's value, read here ahead of it; run-identity.md §5 lists it once #104 lands.
- **Single-run spec state** (DL-013). For each host,
  `<project_dir>/<h.config_dir>/agent-state/<SINGLETON_DIRNAME>/<STATE_FILENAME>`, when it exists, counts as one
  run named `spec-conductor`. It holds when `run_is_released` does not hold for its
  own fields, its `Phase` is not in `PARKED_PHASES`, `abs(now - st_mtime) <= LIVE_WINDOW_SECONDS`, and its
  `SESSION_ID` field does not name `session` (AC-3.5). A file without a `SESSION_ID` line holds.
- **Result.** The `run_id` of each live, unparked entry (else the key's first eight characters), and
  `spec-conductor` when a single-run spec state holds, sorted and without repeats.
- **The window** is three hours: the longest a working run goes without writing is a queued PR's `wait-landed`,
  which `gate_issue_loop._brake_message` (Phase `QUEUED`) bounds with "Not landed after 3 hours". A dead run read as
  live delays a contract change by one window; a live run read as dead lets the checkout move under it.

### D5 — Who moves (UB-5)

The agent moves the checkout, told by the hook message, as today. No hook runs `merge`, `checkout`, `reset` or
`update-ref`. The printed command is

    git -C "<project_dir>" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<stale.ref>

It names the full ref D3 checked, so no tag or local branch of the short name stands in for it (git-scm.com
`gitrevisions`: `refs/tags/<refname>` matches before `refs/remotes/<refname>`), and the ref can never start with `-`.
It refuses and changes nothing when the checkout diverged, or a touched path changed, after the verdict:

- git-scm.com `git-merge`, `--ff-only`: "resolve the merge as a fast-forward when possible. When not possible,
  refuse to merge and exit with a non-zero status."
- `git-merge`, PRE-MERGE CHECKS: "git pull and git merge will stop without doing anything when local uncommitted
  changes overlap with files that git pull/git merge may need to update."
- An untracked file at a touched path makes the merge refuse; `--no-overwrite-ignore` makes an ignored one refuse
  too, which git otherwise overwrites ("Silently overwrite ignored files from the merge result. This is the default
  behavior. Use --no-overwrite-ignore to abort.", `git-merge`).
- `--no-autostash` overrides a configured `merge.autoStash`, which would otherwise stash, move and re-apply instead
  of refusing (`git-merge`, `merge.autoStash`).
- A staged or modified path the release does not touch is carried forward, not refused: `git-read-tree` "Two Tree
  Merge" is the fast-forward case, in which "the user may have local changes in them since $H" and the merge "makes
  sure that no local change is lost".

### D6 — The messages (AC-2.2, AC-2.3, AC-3.6, AC-4.4, AC-5.2, UB-4)

`hooklib.framework_follow_lines(*, project_dir, stale, verdict, host, wrapper) -> List[str]` words each verdict once
for both gates. `wrapper` is the text of `hooklib.wrapper_text(project_dir)`, the logic of today's
`gate_issue_loop._wrapper_text`, moved so both gates share it. In the lines below, `<ref>` is
`refs/remotes/<stale.ref>`, `<tag>` is `stale.trunk_tag`, and `<host>` is `socket.gethostname()`.

- **FOLLOW.** "The checkout is strictly behind `<ref>` and no path the fast-forward touches is modified, staged or
  untracked". For a contract change it adds ", and no other registered run of this clone is live and not parked".
  Then the indented command (D5); "the one sanctioned move of local main (keep-git-clean.md); it refuses and changes
  nothing if that stopped being true"; then "read `<host.hooks_dir>/REVISION_NOTICE.md`".
- **HOLD.** "This release changes CONTRACT_VERSION, and runs `<runs>` of this clone are live and not parked.
  Nothing to do: the checkout follows once they finish, park or fall silent."
- **BLOCKED.** "The fast-forward touches paths that are modified, staged or untracked here: `<paths>`", plus "and N
  more" when `more` is non-zero.
- **DIVERGED.** "HEAD is not an ancestor of `<ref>`: this checkout holds commits the trunk does not."
- **UNCHECKED.** "The checkout's state could not be read, so no move is offered. Nothing is forced."
- **BLOCKED and DIVERGED** continue: "Nothing is forced. Ask the operator in the five-line shape to bring the
  checkout forward." Where `<tag>` is non-empty (D7) they also say: "Then report it once on the update issue: run
  `python <wrapper> issue search "Framework update to <tag>" --kind issue`. On an issue whose title is exactly
  that, open or closed, add one comment `<host>: cannot follow <tag>: <verdict>`, unless a comment naming `<host>`
  and `<tag>` is already there. With no such issue, do nothing." The comment names no path (DL-010).

**`gate_reinject`**:

- `framework_stale_cached` is called as today. When it is not `None`, the gate prints the head:
  `FRAMEWORK STALE: <ref> carries release <trunk tag>; this checkout runs <local tag>`. A missing tag reads
  `no release tag`. When the contracts differ, it adds `; CONTRACT_VERSION <local> -> <trunk>`. This head is the lag
  report (AC-5.2), printed in a linked worktree too.
- In a main checkout (`is_main_checkout`), `framework_follow_verdict` runs with `session=ctx.session_id`, and the
  verdict's lines follow the head. In a linked worktree nothing follows it (DL-008).
- When stale, the gate's existing log line (`INJECTED`, `BROKEN`, `UNREGISTERED`, `UNREGISTERED_SINGLETON`) also
  carries `framework=<verdict> trunk=<key>`, the verdict left out in a linked worktree. The working-tree note at the
  end of the gate is unchanged.

**`gate_issue_loop`**, in its FRAMEWORK FRESHNESS block, at the same place after the releases and the contract
handshake, in a main checkout only (a linked worktree never refuses on freshness, DL-008):

1. `key = framework_ack_key(stale=stale)` and `ack = framework_ack_file(run_dir=run_dir, version=key)`. Keyed on the
   tag, one refusal covers the release (UB-4). With no trunk tag, the key is the trunk's contract, as today.
2. With `ack` present, nothing happens, as today.
3. Otherwise the verdict is computed, and then:
   - **HOLD or UNCHECKED:** `ctx.log(HOOK, "FRAMEWORK_<verdict>", "run=<sid8> trunk=<key>")`, with
     ` held_by=<runs>` on HOLD, and the gate falls through. Neither writes an acknowledgement, so the verdict is
     computed again at every Stop while it lasts, and the run is told once it clears.
   - **At the cap:** the auto-acknowledgement and `FRAMEWORK_AUTO_ACK` line of today, then the fall-through (UB-4).
   - **Otherwise:** `block_or_stand_down` with
     `_freshness_message(ctx=ctx, run_dir=run_dir, stale=stale, verdict=verdict)`. The `BLOCK` detail names the
     verdict and the key.
4. `_freshness_message` reads, in order:
   - the head: `REFUSING the stop — <ref> carries FRAMEWORK REVISION <key>; this checkout runs <local tag, else the
     local contract>`, then today's sentence that the rules, phase fragments, agents and hooks were replaced;
   - the verdict's lines;
   - for BLOCKED and DIVERGED, today's `AWAITING_USER: waiting for the checkout to be updated to framework <key>`
     instruction;
   - the acknowledgement file to create;
   - "Do not end the turn to report having read this."

The `test_stop_gates.py` freshness fixture (a main checkout, no marker, a newer trunk `CONTRACT_VERSION`, only the
current session registered) gives FOLLOW and the key `NEW_FRAMEWORK`. Its one expectation of the old command, in
`test_freshness_stale_framework_not_yet_told_blocks`, is restated to
`"merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/origin/main"` (DL-009).

### D7 — The update-issue report (AC-4.4)

- The title is `UPDATE_ISSUE_TITLE = "Framework update to {tag}"`, the exact title of the coordination report §5
  step 2.
- The wrapper's `issue search` matches titles, bodies and comments of issues and PRs, open and closed
  (`github_wrapper.py issue search --help`; the GitLab wrapper has the same verb), and `--kind issue` keeps issues.
  The agent therefore keeps only an exact title match, and checks its comments for this host and tag before it
  posts.
- With no release tag on the trunk there is no update issue to name, and the report step is left out.

### D8 — The cache (UB-3)

- **Key.** `{"fingerprint", "hooks_dir", "local", "marker"}`, where `marker` is
  `local_marker(project_dir=project_dir, host=host)`, a file read that starts no process. A fast-forward changes
  the marker, so a moved checkout misses.
- **Value.** A JSON object of the `FrameworkStale._fields`, or `null`. Every key and value field name, `marker`
  included, and the entry's `key` and `result` names, are module constants.
- **Read.** A matching key with `null` answers `None`. A matching key whose object holds exactly the six fields,
  with string values and a boolean `contract_change`, answers that `FrameworkStale`. Anything else is a miss: the
  check runs and the entry is rewritten. An entry written by today's code has no `marker` in its key, so it never
  matches and its two-element list is never read.
- Without a fingerprint or a cache directory, the call is uncached, as today.

### D9 — Kiro parity (AC-5.1)

- **Paths.** Every path comes from a `Host`:
  - the marker, `<config_dir>/FRAMEWORK_COMMIT` (`.kiro/FRAMEWORK_COMMIT`);
  - the contract, `<hooks_dir>/CONTRACT_VERSION` (`.kiro/hooks-bin/CONTRACT_VERSION`), on both the checkout and the
    trunk side;
  - the registries, one per host (D4), so on a project with both clients a run of either holds the move;
  - the notice, under `ctx.host.hooks_dir`.

  The new code holds no `.claude` literal.
- **The gates on Kiro.** `kiro_hooks.EVENTS` maps `agentSpawn` to `session-start` and `stop` to `stop` under
  `host=hooks.lib.KIRO`, so `gate_reinject` runs at every `agentSpawn` (`hooks.REINJECT_SOURCES` holds `""`) and
  `gate_issue_loop` at `stop`, whose block goes to stdout as `{"decision": "block", "reason": ...}` with exit 0. The
  Kiro orchestrator's step 1b sentence "Kiro has no Stop-time handshake to enforce this" is therefore restated (D10).

### D10 — The texts (AC-2.4, AC-2.5, AC-3.7, AC-5.3)

Each text states the precondition in the same words:

- **P1:** "strictly behind" the trunk ref, and "no path the fast-forward touches is modified, staged or untracked".
- **P2:** a release that changes `CONTRACT_VERSION` waits while another registered run of this clone is "live and
  not parked".

None keeps the clean-checkout condition: no section holds `prints nothing`, `no uncommitted changes`,
`clean, strictly-behind` or `clean and strictly behind`. Every command names the trunk `refs/remotes/<remote>/<main>`
(DL-009), and every fast-forward a text prescribes, in every row below, is D5's form
`merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<remote>/<branch>` (DL-012). Where a text tells
the agent to act, P2 is the verdict the hooks print (D6): on FOLLOW run the printed command, on HOLD wait. Where the
checkout's hooks predate this change and print no verdict, P1 alone applies.

| File | Section | Substance |
|---|---|---|
| `clients/claude/rules/keep-git-clean.md` | "The one sanctioned move" | STALE means the trunk's `.claude/FRAMEWORK_COMMIT` names a newer release or its `.claude/hooks/CONTRACT_VERSION` is newer; on FOLLOW (P1, P2) run the printed fast-forward, which is reversible, moves no other branch and refuses unchanged when P1 no longer holds; on BLOCKED or DIVERGED nothing is forced: ask the operator, report once on the update issue. The paragraph stays near its current length (`test/test_instruction_corpus_budget.py`) |
| `prompts/setup-kiro.txt` | 8.29 `keep-git-clean.md`, "The one sanctioned move" | the same, with `.kiro/FRAMEWORK_COMMIT` and `.kiro/hooks-bin/CONTRACT_VERSION` |
| `clients/claude/agents/issue-work-orchestrator.md` | Remote Sync 1b | a release landed when `git -C <checkout> diff --quiet HEAD refs/remotes/origin/<main> -- .claude/FRAMEWORK_COMMIT .claude/hooks/CONTRACT_VERSION` exits non-zero (no `ref:path` argument); P1 is checked with `merge-base --is-ancestor HEAD refs/remotes/origin/<main>` and the touched paths; P2 as above; FOLLOW runs the printed command and reads `REVISION_NOTICE.md`; HOLD waits; BLOCKED or DIVERGED asks the operator in five lines, reports once on the update issue and continues; "the loop gate enforces this once per release if you skip it" |
| `clients/kiro/agents/issue-work-orchestrator.md` | Remote Sync 1b | the same with the `.kiro` paths; its `diff --stat` over `.kiro/steering .kiro/agents .kiro/hooks-bin` and the sentence "(Kiro has no Stop-time handshake …)" are replaced by the comparison above and the loop-gate sentence |
| `src/hooks/MIGRATION.md` | §3 | the D2 sentence |
| `src/hooks/MIGRATION.md` | §3b | the check compares the marker's release tag and `CONTRACT_VERSION` with every fetched trunk ref; the five verdicts, UNCHECKED refusing no stop, in a main checkout only; P1, P2; one refusal per run and release; HOLD only logs; the update-issue report |
| `prompts/setup-claude.txt` | Part 12.1, the `REVISION_NOTICE.md` bullet's FRESHNESS paragraph | as §3b, in brief: a newer release tag or `CONTRACT_VERSION` on a fetched trunk; the verdict; P1, P2; `framework-ack-<tag>` stops the repeat |
| `prompts/setup-claude.txt` | Part 12.2b item 4, "Other machines" | the freshness check fires on a newer release tag as well as a newer `CONTRACT_VERSION`; the fast-forward under P1 and P2 |
| `prompts/update.txt` | step 9 | this machine fast-forwards under P1 and P2, else records it as the PR's single post-merge step; "the update issue closes when its PR has landed; every other machine follows on its own and reports its own lag at session start". The step keeps its opening words "9. Bring THIS machine's main checkout forward" and its order: the fast-forward (its D5 form keeps the substring `merge --ff-only`), then `migrate`, then `hooks.py selftest` |

## Testing Strategy

The `pyproject.toml` `testpaths` collect every new module, and CI's `verify` job runs them in its `tests` leg. Each
module holds its expected strings in module constants and is mypy-clean.

- **`src/hooks/tests/test_framework_follow.py`** (new): hooklib's new functions and both gates, in-process. Its git
  fixture follows `test_stop_gates.Freshness` (`git init -b main`, `core.hooksPath=<an empty directory>`, the
  identity options, a trunk made with `update-ref refs/remotes/origin/main`). A recorder of `subprocess.run` in
  `hooklib` sees every git process. Git is asserted on PATH, never skipped.
- **`src/hooks/tests/test_framework_follow_e2e.py`** (new), § End-to-end check.
- **`test/test_framework_follow_texts.py`** (new): phrase tests over the D10 sections, each found by its heading.
- **Unchanged:** `src/hooks/tests/test_reinject.py`; the freshness section of `src/hooks/tests/test_stop_gates.py`
  but for the one expectation D6 restates; `test/test_framework_settings_texts.py` and
  `test/test_setup_prompts_hook_interpreter.py`, which pin step 9's opening words and order (D10) and Part 12.
- **No property-based test.** AC-1.2's tag order is checked exhaustively over a grid of tags against Python's tuple
  order, without Hypothesis, which the hook suite does not use.

## End-to-end check

E2E: `src/hooks/tests/test_framework_follow_e2e.py`, run by CI's `verify` job in its `tests` leg
(`.github/workflows/ci.yml`, `run_checks.py --group tests`).

**The fixture.**

- A bare `remote.git` (`git init --bare -b main`) and a `publisher` clone.
- The publisher's first commit holds:
  - a copy of `src/hooks` under `.claude/hooks`, made as `test_reinject.copy_hooks` makes it, with
    `CONTRACT_VERSION` holding `C-1`;
  - `.claude/FRAMEWORK_COMMIT` naming `v2026.12.21.2`;
  - a `.gitignore` naming `.claude/agent-state/`.
- A `machine` clone of the bare remote. A release is a publisher commit whose marker names `v2026.12.21.10` and
  which adds `.claude/rules/follow.md`, pushed; the machine then runs `git fetch origin`.
- Every git call passes the fixture's identity options.
- The dispatcher runs as `sys.executable <machine>/.claude/hooks/hooks.py session-start | stop`, with `cwd` the
  machine clone and the payload on stdin (`session_id`, `cwd`, `hook_event_name`, and `source: startup` for session
  start). `CLAUDE_PROJECT_DIR`, `KIRO_PROJECT_DIR`, `PYTHONPATH` and both block-cap variables are removed from the
  child's environment, and the call has a bounded timeout.
- Every event of a scenario carries the `session_id` of its first session start. After that session start, the
  test appends `Status: IN_PROGRESS` and `CURRENT_ISSUE: 1` to the seeded `resume_state.md`, so the loop gate holds
  the run.
- **The baseline.** Once its own setup is done, after the first session start, each scenario captures HEAD and
  `git status --porcelain`; "unchanged" compares against that baseline, so the files the first session start
  writes (`.claude/settings.local.json`, `__pycache__`) do not count.

**The scenarios.**

1. **`test_follow_then_the_printed_command_brings_the_checkout_current`** (AC-2.1, AC-2.2, AC-2.3, AC-5.2).
   - Session start prints `FRAMEWORK STALE`, both tags and the exact line
     `git -C "<machine>" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/origin/main`.
   - Stop exits 2 with `framework-ack-v2026.12.21.10` in stderr.
   - The test runs that command as an argv, which exits 0.
   - The next session start prints `Continuous work is in force` and no `FRAMEWORK STALE`, and its stderr holds no
     `skipped after an internal error`.
2. **`test_hold_waits_for_a_live_run_and_follows_once_it_parks`** (AC-3.2 to AC-3.6).
   - The release also sets `CONTRACT_VERSION` to `C-2`. The registry gains a second entry as the seed writes one
     (`status: starting`, `last_heartbeat` now), whose `resume_state.md` records `Status: IN_PROGRESS`, a loop `MODE`
     and `Phase: FIX`, beside the seeded `workflow_state.md`.
   - Session start prints the head, `Nothing to do` and that run's id, and no `merge --ff-only`.
   - Stop's stderr holds no `FRAMEWORK REVISION`, and the hook decision log
     `.claude/agent-state/issue-work-orchestrator/.hook-decisions/<UTC date>.log` (`hooklib.decision_log`) holds a
     `FRAMEWORK_HOLD` line.
   - HEAD is unchanged. Once the other run appends `Phase: PARKED`, session start prints the `merge --ff-only` line.
3. **`test_blocked_names_the_path_the_host_and_the_update_issue`** (AC-4.2, AC-4.4). The machine holds an
   untracked `.claude/rules/follow.md` of its own. Session start prints the head, `modified, staged or untracked
   here`, that path, `socket.gethostname()` and `Framework update to v2026.12.21.10`. Stop exits 2, and its stderr
   names `framework-ack-v2026.12.21.10` and the `AWAITING_USER` instruction. HEAD and `git status --porcelain` are
   unchanged (UB-5).
4. **`test_diverged_reports_and_forces_nothing`** (AC-4.1). The machine commits locally. Session start prints the
   head and `HEAD is not an ancestor of`, and HEAD is unchanged.
5. **`test_kiro_host_follows_through_kiro_hooks`** (AC-5.1). The same fixture with `.kiro/hooks-bin` and
   `.kiro/FRAMEWORK_COMMIT`.
   - `kiro_hooks.py agentSpawn` prints the FOLLOW command and `.kiro/hooks-bin/REVISION_NOTICE.md`.
   - `kiro_hooks.py stop` exits 0 with stdout `{"decision": "block", ...}`, whose reason names
     `framework-ack-v2026.12.21.10`.

Scenarios 1 and 3 also find the session-start output under the cap that `test_reinject.py` case 6c asserts. The
check uses only local git and child processes, so it runs offline.

## Correctness Properties

All are example tests in `test_framework_follow.py` unless another module is named.

- **AC-1.1:** trunk tag newer with equal contracts, and trunk tag newer with an older trunk contract, are both
  stale. The checkout's marker edited on disk, not committed, is what is compared.
- **AC-1.2:** over a grid of tags (two years, months, days, and N absent, `.0`, `.2`, `.10`), `release_tag_key`
  orders every pair as the integer tuples do. The grid includes a pair whose string order is the reverse. A
  `v2026.12.21` checkout and a `v2026.12.21.0` trunk are not stale.
- **AC-1.3:** a missing checkout marker and a tagless marker are older than a tagged trunk. A trunk marker reading
  `sha 2026-12-21 latest` is ignored, so an equal contract is not stale.
- **AC-1.4:** the recorder sees one `cat-file --batch` whose input holds both object names per ref. With a CRLF
  marker blob and a two-line `CONTRACT_VERSION` blob on the first of two remotes, and the greatest tag on the second,
  the result is the second remote's ref, tag and contract.
- **AC-1.5:** every `FrameworkStale` field is checked, and `FrameworkStale` is a tuple subclass with `_fields`.
- **AC-2.1:** FOLLOW holds beside a modified and a staged path that the release does not touch. The printed command,
  run as an argv, then exits 0, and both changes remain (D5).
- **AC-2.2, AC-5.2:** for each verdict, `gate_reinject` prints the head with both tags (`no release tag` for a
  missing one) and the verdict's D6 sentence (`strictly behind`, `Nothing to do`, `modified, staged or untracked
  here`, `HEAD is not an ancestor of`, `could not be read`). FOLLOW adds the command, then the notice path. With
  differing contracts, the head holds `CONTRACT_VERSION <local> -> <trunk>`.
- **AC-2.3:** parametrized over FOLLOW, BLOCKED and DIVERGED, the loop gate refuses once and names
  `framework-ack-<tag>`; BLOCKED and DIVERGED also give the `AWAITING_USER` instruction; after the acknowledgement it
  falls through to the brake. A trunk with no tag keys the file on its contract.
- **Checkout (DL-008):** in a `git worktree add` checkout of a stale clone, with a run seeded there that has claimed
  work (`Status: IN_PROGRESS`, a `CURRENT_ISSUE`, its contract acknowledged), session start prints the head and no
  verdict sentence; the loop gate's refusal is the brake's (`records itself as UNFINISHED`, no `FRAMEWORK
  REVISION`); and the recorder sees no `merge-base` call.
- **AC-2.4, AC-2.5, AC-3.7, AC-5.3** (`test/test_framework_follow_texts.py`): each section AC-2.4 lists holds P1's
  phrases and `live and not parked`, and none holds `prints nothing`, `no uncommitted changes`,
  `clean, strictly-behind` or `clean and strictly behind`, whitespace-normalized. In each, every `merge --ff-only`
  reads `merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/`, and every `merge-base --is-ancestor
  HEAD` and `diff --quiet HEAD` names a trunk starting with `refs/remotes/`. Both orchestrators hold the
  `diff --quiet` form with both paths and no `ref:path`, and the Kiro one names the loop gate. `MIGRATION.md` §3
  holds the D2 sentence, and `update.txt` step 9 the D10 one.
- **AC-3.1:** contracts equal → no change; differing → change; trunk without the file → no change.
- **AC-3.2 to AC-3.5:** `test_hold_while_another_run_is_live_and_unparked`, parametrized. The other run's registry
  `status` is `starting`, its `resume_state.md` records `Status: IN_PROGRESS` and a single-issue or loop `MODE`, and
  its `workflow_state.md` is the one `gate_session_register` seeds (`Status: NOT_STARTED`), unless the case says
  otherwise; a field a case names is written to `resume_state.md`. Modification times are set with `os.utime`, and
  `now` is passed in.
  - Holding, with exactly one fresh source and the other two outside the window: a fresh `last_heartbeat`; a fresh
    `resume_state.md` mtime; a fresh `workflow_state.md` mtime. Also: the working `resume_state.md` beside the seeded
    `workflow_state.md`; a loop-mode `Phase: HANDED_OFF`; a run in the other host's registry; a spec run whose
    `resume_state.md` is at `NOT_STARTED` and whose `workflow_state.md` records `Status: IN_PROGRESS`,
    `Phase: IMPLEMENT`.
  - Not holding: all three sources outside the window; `Status: NOT_STARTED`; `Phase: DONE`; `Status: COMPLETED`;
    a single-issue `Phase: HANDED_OFF`; a substantive `AWAITING_USER`; `Phase: PARKED` in either file; that spec run
    with `workflow_state.md` at `Status: COMPLETED`; no `resume_state.md`, beside a `workflow_state.md` that records
    `Status: IN_PROGRESS` and `Phase: IMPLEMENT`; the current session's own entry; an
    unparseable registry.
  - The single-run spec state (DL-013) holds when it is unreleased, fresh and its `SESSION_ID` names another
    session, and when it has no `SESSION_ID` line. It holds as `("spec-conductor",)`, from `.claude` and, with the
    session on the Claude host, from `.kiro`. It does not hold when its `SESSION_ID` is the current session's, at
    `Status: COMPLETED`, at `Phase: PARKED`, or with its mtime outside the window.
  - A release that is no contract change gives FOLLOW beside a live run.
- **AC-3.6:** HOLD at session start names the run ids and says `Nothing to do`. The loop gate returns no freshness
  refusal, writes one `FRAMEWORK_HOLD` line per Stop, and writes no acknowledgement.
- **AC-4.1 to AC-4.3:**
  - a local commit gives DIVERGED, even with a dirty touched path;
  - a modified, a staged, a deleted and an untracked touched path each give BLOCKED naming it;
  - a trunk rename with a modified old path gives BLOCKED;
  - more changed paths than `BLOCKED_PATH_LIMIT` give that many and `more`;
  - with a contract change and a live unparked run, a local commit gives DIVERGED and an untracked touched path gives
    BLOCKED;
  - a `merge-base` exit status other than 0 and 1 (from the recorder) gives UNCHECKED, no refusal and no
    `framework-ack-*` file;
  - a second call after the working tree changes, with the same refs, gives the new verdict;
  - with a checkout that is not stale, the recorder sees no `merge-base` or `diff` call from either gate.
- **AC-4.4:** the BLOCKED and DIVERGED lines hold `socket.gethostname()`, `issue search "Framework update to <tag>"
  --kind issue`, "Nothing is forced", "five-line", "already there" and "do nothing", and the comment they prescribe
  names the host and the verdict and no path. With no trunk tag, they hold no `issue search`.
- **AC-5.1:** the Kiro host reads `.kiro/FRAMEWORK_COMMIT` and `.kiro/hooks-bin/CONTRACT_VERSION`, and an AST
  scan of the new functions finds no `.claude` string. The E2E Kiro scenario covers the rest.
- **AC-6.1:** § End-to-end check.
- **UB-1:** with two remotes, and with three, the recorder sees at most three git processes per `framework_stale`,
  and none of `fetch`, `pull`, `ls-remote` or `remote update`.
- **UB-2:** equal tags and a newer trunk contract are stale; the existing `test_stop_gates.py` case stays.
- **UB-3:** a changed marker misses; a cache file in today's form (`"result": [ref, version]`, key without `marker`)
  misses and is rewritten; a `FrameworkStale` round-trips; the existing cache case stays.
- **UB-4:** at the cap the notice is acknowledged by the gate and the brake decides; the existing told-once case
  stays.
- **UB-5:** the recorder sees no `merge`, `checkout`, `reset` or `update-ref` from either gate in any verdict, and
  the E2E BLOCKED, DIVERGED and HOLD scenarios find HEAD unchanged.

## Security Considerations

- **No network, no shell.** Every hook git call reads local objects and refs with a fixed argv; object names go to
  `cat-file` on standard input. The agent makes the update-issue report through the project wrapper (DL-004).
- **Untrusted text.** Paths and run ids from the working tree and the registries are printed into the agent's
  context, at most `BLOCKED_PATH_LIMIT` paths. A registry `state_dir` is accepted only through `declared_run_dir`.
- **Trust.** Every fetched remote's trunk is a release channel: following it runs its hooks at the next event. Its
  branch name and the first line of its `CONTRACT_VERSION` are printed raw, as the release's own text, in the
  session-start head, the loop-gate head and the `AWAITING_USER` line. Only the marker's tag is filtered, by
  `RELEASE_TAG_RE`, before it reaches a command.
- **The host name** and the verdict go on an issue of the project's own forge, which everyone who can read its
  issues reads, on a public project everyone; no path goes there (DL-010). The agent reads that issue's comments
  only to find its own host and tag.

## Operability

- **Diagnostics.** Session start prints the lag every time, and the verdict in a main checkout, and logs both. The
  loop gate logs `FRAMEWORK_<verdict>`, `FRAMEWORK_AUTO_ACK` and each refusal's `BLOCK` line (D6).
- **Cost.** `framework_stale` keeps its three git processes, served from the cache. The verdict adds three, only
  in a stale main checkout and, at Stop, only while the release is unacknowledged. While HOLD lasts, every Stop of a
  held run computes the verdict again, because HOLD writes no acknowledgement.
- **Git version.** The printed fast-forward needs git 2.27 or later, the first with `merge --no-autostash`
  (git RelNotes 2.27.0: "git merge learns the --autostash option").
- **Rollback.** A bad release, this one included, is rolled back by a newer release promoted with
  `prompts/update.txt`, which pins the newest tag (step 1); every machine follows it like any release. A revert of
  the framework-update PR on the trunk names an older tag and reaches no machine. Under older hooks, an entry in the
  new cache form misses under the old key. A project gate that unpacks the old pair changes with this release (D1).

## Files

| File | Change |
|---|---|
| `src/hooks/hooklib.py` | D1 to D4, D6 to D8: `FrameworkStale`, `release_tag_key`, `marker_tag`, `local_marker`, `_git_bytes`, `framework_stale`, `framework_ack_key`, `FollowVerdict`, `is_main_checkout`, `framework_follow_verdict`, `declared_run_dir` (called by `resolve_run_dir`), `live_unparked_runs`, `framework_follow_lines`, `wrapper_text`, `framework_stale_cached`, the constants |
| `src/hooks/CONTRACT_VERSION` | D2, bumped (DL-006) |
| `src/hooks/gate_reinject.py` | D1, D6: the FRAMEWORK STALE block reads the fields by name; the log line |
| `src/hooks/gate_issue_loop.py` | D1, D6: `_freshness_message`, the FRAMEWORK FRESHNESS block reads the fields by name; `_wrapper_text` moves to `hooklib.wrapper_text` |
| `src/hooks/tests/test_stop_gates.py` | D6: the one restated expectation |
| `src/hooks/MIGRATION.md` | D2 (§3), D10 (§3b) |
| `clients/claude/rules/keep-git-clean.md` | D10 |
| `clients/claude/agents/issue-work-orchestrator.md`, `clients/kiro/agents/issue-work-orchestrator.md` | D10, Remote Sync 1b |
| `prompts/setup-kiro.txt` | D10, 8.29 |
| `prompts/setup-claude.txt` | D10, Part 12.1 and Part 12.2b |
| `prompts/update.txt` | D10, step 9 |
| `src/hooks/tests/test_framework_follow.py` | new |
| `src/hooks/tests/test_framework_follow_e2e.py` | new |
| `test/test_framework_follow_texts.py` | new |

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `framework_stale` | `test_a_newer_trunk_tag_is_stale_whatever_the_contract` |
| AC-1.2 | `release_tag_key` | `test_release_tags_order_as_integer_tuples` |
| AC-1.3 | `marker_tag`, `framework_stale` | `test_a_missing_or_tagless_marker_is_older_and_a_bad_trunk_tag_is_ignored` |
| AC-1.4 | `framework_stale` | `test_one_batch_reads_marker_and_contract_by_size` |
| AC-1.5 | `FrameworkStale` | `test_the_stale_value_names_ref_tags_contracts_and_the_change` |
| AC-2.1 | `framework_follow_verdict` | `test_follow_when_strictly_behind_and_touched_paths_clean` |
| AC-2.2 | `gate_reinject` | `test_session_start_prints_the_lag_and_the_verdict`, E2E scenario 1 |
| AC-2.3 | `gate_issue_loop` | `test_the_loop_gate_refuses_once_per_release`, E2E scenarios 1 and 3 |
| Glossary "Checkout" | `is_main_checkout`, both gates | `test_a_linked_worktree_gets_the_lag_line_only` |
| AC-2.4, AC-2.5 | D10 texts | `test_every_text_states_the_follow_precondition`, `test_no_text_keeps_the_clean_checkout_precondition`, `test_both_orchestrators_compare_the_marker_with_diff_quiet`, `test_the_kiro_orchestrator_names_the_loop_gate` |
| AC-3.1 | D2 | `test_a_contract_change_is_a_differing_contract_version` |
| AC-3.2 to AC-3.5 | `live_unparked_runs` | `test_hold_while_another_run_is_live_and_unparked`, E2E scenario 2 |
| AC-3.6 | both gates | `test_hold_only_logs_at_stop_and_names_the_runs`, E2E scenario 2 |
| AC-3.7 | `MIGRATION.md` §3 | `test_migration_md_says_a_contract_change_bumps_contract_version` |
| AC-4.1 | D3 | `test_diverged_when_head_is_not_an_ancestor`, E2E scenario 4 |
| AC-4.2 | D3 | `test_blocked_names_each_changed_touched_path`, E2E scenario 3 |
| AC-4.3 | D3 | `test_the_verdict_order_and_no_cache`, `test_a_failed_verdict_call_is_unchecked` |
| AC-4.4 | `framework_follow_lines` | `test_blocked_and_diverged_name_the_host_and_the_update_issue`, E2E scenario 3 |
| AC-5.1 | `Host` paths, `kiro_hooks.py` | `test_kiro_paths_come_from_the_host`, E2E scenario 5 |
| AC-5.2 | `gate_reinject` | `test_session_start_prints_the_lag_and_the_verdict`, E2E scenarios 2 to 4 |
| AC-5.3 | `prompts/update.txt` | `test_update_step_9_closes_on_landing_and_each_machine_reports_its_lag` |
| AC-6.1 | E2E | `test_framework_follow_e2e.py` |
| UB-1 | `framework_stale` | `test_the_check_starts_at_most_three_git_processes_and_no_fetch` |
| UB-2 | `framework_stale` | `test_freshness_stale_framework_not_yet_told_blocks`, `test_a_newer_contract_alone_is_still_stale` |
| UB-3 | `framework_stale_cached` | `test_freshness_cache_spares_git_while_the_refs_are_unchanged`, `test_a_moved_marker_or_an_old_cache_entry_misses` |
| UB-4 | `gate_issue_loop` | `test_freshness_told_once_falls_through_to_the_brake`, `test_at_cap_the_notice_auto_acks_and_falls_through` |
| UB-5 | both gates | `test_no_hook_moves_the_checkout`, E2E scenarios 2 to 4 |

## Residuals

- The printed command carries the trunk ref unquoted, as today, and a ref name that holds shell characters is not
  refused.
- An unreadable registry holds nothing. Choosing among duplicate update issues is #93's.
- The installed hook suite (`hook-suite`) runs the new tests only after promotion.
- A long HOLD, two loop runs that never park, shows only in the hook decision log and at session start (DO1-5).
- Under the reftable ref format, `refs_fingerprint` does not change on a fetch, so the cache can hide a release;
  pre-existing (UB-3, BP1-6).
- Outside this change, the orchestrator's landing check `merge-base --is-ancestor <merge-sha> origin/<main>`
  resolves the short name, which a tag `origin/main` overrides (SE1 residual); a findings-ledger row.
