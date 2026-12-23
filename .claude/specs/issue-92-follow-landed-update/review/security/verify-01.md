# Security review — verify 01 — issue #92, PR 152

Scope: `git diff origin/main...HEAD` of `src/hooks/hooklib.py`, `src/hooks/gate_reinject.py`,
`src/hooks/gate_issue_loop.py`, and the D10 texts the change edits.

## Design-review findings, as implemented

- **SE1-1, implemented.** `framework_follow_verdict` builds `ref = REMOTE_REFS_PREFIX + stale.ref` and passes it to
  `merge-base --is-ancestor`, `diff` and nothing else. `framework_follow_lines` prints
  `git -C "<project_dir>" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<ref>` (`FOLLOW_MOVE`).
  `framework_stale` gives `cat-file --batch` the full refname that `for-each-ref` printed, so rule 1 of
  `gitrevisions` resolves it before any `refs/tags/` candidate. Git ref-name rules forbid `..`, `^`, `:` and `@{`, so a
  fetched ref name cannot carry revision syntax into the argv, and the `refs/remotes/` prefix keeps it from being read
  as an option. Every D10 text names the trunk as `refs/remotes/...` in its `merge --ff-only`,
  `merge-base --is-ancestor HEAD` and `diff --quiet HEAD ... --` commands. The only short `origin/<main>` forms left
  are the landing check `merge-base --is-ancestor <sha> origin/<main>`, which is the recorded residual and ledger row.
  `test_stop_gates.py` asserts the full form.
- **SE1-2, implemented.** The text printed from the trunk is the branch name, and the first line of the trunk's
  `CONTRACT_VERSION` passed through `_first_line` and `WHITESPACE_RE.sub`. `str.splitlines` plus whitespace removal
  leaves no line separator, so the tagless key cannot add a `Name: value` line to the `AWAITING_USER` text, the heads
  or the decision log. On disk the key reaches only `framework_ack_file`, through `_safe_token`.
- **SE1-3, implemented.** `RELEASE_TAG_RE` uses `[0-9]` under `re.ASCII`. Its only use is `release_tag_key`, through
  `fullmatch`. `marker_tag` returns a field only when `release_tag_key` accepts it, so the `issue search` command and
  the comment carry only `v`, ASCII digits and dots.
- **SE1-4, implemented.** `_cannot_follow_lines` prescribes the comment `<hostname>: cannot follow <tag>: <verdict>`
  and names no path. The BLOCKED paths appear only in the hook output that goes into the agent's context.

## Checked, no finding

- **Subprocesses.** `_git_bytes` uses a list argv (`GIT_EXECUTABLE` first), no shell, `capture_output`,
  `timeout=GIT_TIMEOUT_SECONDS` and `check=False`. A start failure or a `TimeoutExpired` becomes `GitCallError`, and
  `framework_stale` and `framework_follow_verdict` catch it. The new git verbs are `cat-file --batch`,
  `merge-base --is-ancestor`, `diff --name-only` and `--no-optional-locks status`. None of them runs a filter, a
  textconv or an external diff. Neither gate calls `merge`, `checkout`, `reset` or `update-ref`, and
  `test_framework_follow.py` asserts that through its `subprocess.run` recorder (UB-5).
- **Batch parsing.** `_batch_answers` reads each blob by the size its header gives and matches answers by position.
  Only the `blob` type is read. A crafted blob therefore cannot shift the answers that follow it.
- **Files written.** The only new write is the cache entry, through `write_json_atomic` at the existing
  `.framework-stale.json` location. The ack file stays `run_dir / "framework-ack-" + _safe_token(key)`, under the
  registry-derived run directory, and the key is never empty. `_cached_answer` accepts only the six typed fields,
  and a cached `ref` reaches the argv only after the `refs/remotes/` prefix.
- **Registries.** `live_unparked_runs` only reads. A declared `state_dir` goes through `declared_run_dir`, the
  refactored `resolve_run_dir` rule, which behaves as before.
- **Printed command on a failed verdict.** UNCHECKED, BLOCKED, DIVERGED and HOLD print no move. FOLLOW's move is
  bounded by `--ff-only`, `--no-overwrite-ignore` and `--no-autostash` (D5). On git older than 2.27 it fails with an
  unknown option and changes nothing.

## Findings

### SV1-1 — The verdict's `diff` takes no `--`, so a root file named `HEAD` turns every verdict into UNCHECKED
Severity: C
Location: design.md § D3, BLOCKED (`hooklib._changed_touched_paths`)
Defect: `_changed_touched_paths` runs `diff --no-renames --name-only -z HEAD <ref>` with no `--`. When a
working-tree file is named `HEAD` or `refs/remotes/<remote>/<branch>`, git refuses the ambiguous argument and exits
128. `_git_output` raises `GitCallError`, the verdict becomes UNCHECKED, and the loop gate stops refusing for that
release. Reproduced on git 2.53.0.windows.1 in a scratch repository with a root file `HEAD`: the call printed
`fatal: ambiguous argument 'HEAD': both revision and filename` with exit 128, and with `--` appended it exited 0.
The failure is safe, because UNCHECKED forces and prints nothing (DL-011). Its cost is that the follow signal stays
silent for that checkout.
Proposed-edit: in `_changed_touched_paths`, use
`args=["diff", "--no-renames", "--name-only", "-z", "HEAD", ref, "--"]`. In design.md § D3, change
"`diff --no-renames --name-only -z HEAD <ref>`" to "`diff --no-renames --name-only -z HEAD <ref> --`".

## Residuals

None new. The unquoted trunk ref in the printed command, the short-name landing check and the reftable fingerprint
are already in design.md § Residuals and in `docs/findings-ledger.md`.

CLEAN

Verdict: READY
