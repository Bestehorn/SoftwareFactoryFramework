# Security review — design iteration 02 — issue #92

## Iteration 1 findings

### SE1-1 — RESOLVED
Evidence: design.md § D3 runs every verdict call against `ref = "refs/remotes/" + stale.ref`. § D5 prints
`git -C "<project_dir>" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<stale.ref>` and cites
`gitrevisions` for why. § D6 restates the `test_stop_gates.py` expectation to `refs/remotes/origin/main`. § End-to-end
check, scenario 1, expects that exact line. § D10 says "Every command names the trunk `refs/remotes/<remote>/<main>`",
and its `keep-git-clean.md` row and both Remote Sync 1b rows spell out the full ref. requirements.md has it in Glossary
"Trunk ref", AC-2.2 and AC-2.5, and DL-009 records the decision. The stale signal could not be shadowed in the first
place: `hooklib.framework_stale` gives `cat-file --batch` the full refname from
`for-each-ref --format=%(refname) %(symref)`. So a tag `origin/main` now changes neither what is read nor what is moved.
Today seven product texts name the trunk by its short name: `keep-git-clean.md` "The one sanctioned move", both
orchestrators' Remote Sync 1b, `setup-claude.txt` Part 12.1 FRESHNESS paragraph, `setup-kiro.txt` 8.29, `update.txt`
step 9 and `MIGRATION.md` §3b. Each is a D10 row, so the D10 sentence covers all seven.
Remainder (C, does not gate): § Correctness Properties, the AC-2.4/AC-2.5 bullet, asserts the full ref only in the
`diff --quiet` form. A D10 text that kept `merge --ff-only <remote>/<main>` or `merge-base --is-ancestor HEAD
origin/<main>` would still pass. Proposed-edit: in that bullet, after "and no `ref:path`", add "; in every D10 section,
each `merge --ff-only` and `merge-base --is-ancestor HEAD` names a trunk that starts with `refs/remotes/`".

### SE1-2 — RESOLVED
Evidence: design.md § Security Considerations, the new "Trust" bullet. It says every fetched remote's trunk is a release
channel whose hooks run once it is followed. It says the trunk's branch name and `CONTRACT_VERSION` line are printed
unfiltered in the session-start head, the loop-gate head and the `AWAITING_USER` line, and that only the tag passes
`RELEASE_TAG_RE` before it reaches a command.

### SE1-3 — RESOLVED
Evidence: design.md § D1. `RELEASE_TAG_RE` uses `[0-9]` classes under `re.ASCII` and is applied with `fullmatch`, so a
trailing newline cannot match either. `release_tag_key` and `marker_tag` both go through it.

### SE1-4 — RESOLVED
Evidence: design.md § Security Considerations, "The host name". It names the audience: everyone who can read the forge's
issues, which on a public project is everyone. It also says the agent reads the comments only to find its own host and
tag. DL-010 and requirements.md AC-4.4 ("The comment SHALL NOT name the blocking paths") keep the paths off the issue.
§ D6 prescribes the comment `<host>: cannot follow <tag>: <verdict>`.

The iteration-1 residual (the orchestrator's short-name landing check) is in design.md § Residuals as a findings-ledger
row.

## New findings (delta: D3, D5, D6, D7, D8, Security Considerations, AC-2.2, AC-2.5, AC-4.4)

None of grade A or B. Each source of text that the revised design prints, or tells the agent to post or run:

- **The comment and the search.** `<host>: cannot follow <tag>: <verdict>` and
  `issue search "Framework update to <tag>" --kind issue` carry only three things:
  - `socket.gethostname()`, which the machine's administrator sets;
  - a tag that `RELEASE_TAG_RE.fullmatch` limits to `v`, ASCII digits and dots;
  - a module constant.

  Neither carries a path or any unfiltered trunk text, so a shell or markdown metacharacter has no way into either.
- **The FOLLOW command.** Its ref now starts with `refs/remotes/`, so it cannot be read as an option. Quoting of the
  branch name is still the § Residuals item iteration 1 passed, and this revision does not change it.
- **The tagless key.** When the trunk has no tag, the key comes from the trunk's `CONTRACT_VERSION`. It reaches a
  filesystem path only through `hooklib.framework_ack_file`, whose `_safe_token` keeps `[A-Za-z0-9._-]`. In the heads,
  the log detail and the `AWAITING_USER` text it is one line with all whitespace removed, so it cannot add a
  `Name: value` line to a state file.
- **The BLOCKED paths.** They are printed into the agent's context only. Each is a path the trunk touches, which the
  "Trust" bullet treats as trusted, and that the operator changed. They are decoded with `errors="replace"` and capped at
  `BLOCKED_PATH_LIMIT`.
- **The HOLD run ids.** They come from the local registries, where `gate_session_register` seeds them as `sid[:8]`.
  `hooklib.decision_log` writes them to `.hook-decisions/*.log`. No gate parses that file for fields; `hooks.py`
  selftest only checks that it exists.
- **The D8 cache.** A cached value is accepted only when it has the six fields, with string values and a boolean
  `contract_change`. The cache file sits in the state tree beside the run files, which only the local user writes.

No A or B is open: READY.

CLEAN
