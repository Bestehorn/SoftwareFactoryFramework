# Best-practice review — issue #92 design, iteration 03 (delta)

Sources read 2026-12-23, official web documentation (no documentation MCP server covers git or the Python standard
library): git-scm.com/docs git-merge (current) and git-worktree (current). The iteration-2 citations of git-merge,
git, git-status, git-diff, gitrevisions, gitcli and the release notes stand, read the same day.

## Iteration-2 finding

- **BP2-1 (A) RESOLVED.** design.md § D10 now reads: "every fast-forward a text prescribes, in every row below, is
  D5's form `merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<remote>/<branch>` (DL-012)", and
  DL-012's Decision says the same. git-merge still documents `--overwrite-ignore` as "Silently overwrite ignored
  files from the merge result. This is the default behavior. Use --no-overwrite-ignore to abort.", so the flag is
  what closes the case, and the sentence puts it on every text, not only on the printed move.
  Each D10 row, checked against the section it changes in the worktree:
  - `keep-git-clean.md` "The one sanctioned move" names `git merge --ff-only <remote>/<main>` today. The row says
    "run the printed fast-forward", which is D5's form.
  - `setup-kiro.txt` 8.29 names the same bare form today. Its row is "the same".
  - Both orchestrators, Remote Sync 1b, name `git -C <checkout> merge --ff-only origin/<main>` today. The row says
    "FOLLOW runs the printed command". Where older hooks print no verdict ("P1 alone applies"), the D10 sentence
    still binds the form.
  - `MIGRATION.md` §3 (the D2 sentence) names no fast-forward. §3b's "The one sanctioned move of local main" bullet
    names `git merge --ff-only <remote>/<main>` today. That is the command the first fast-forward "done by hand"
    follows, and it falls under the D10 sentence.
  - `setup-claude.txt` Part 12.1's FRESHNESS paragraph names the bare form today, and falls under the sentence.
    Part 12.2b item 4 names no command today. Its row adds "the fast-forward under P1 and P2", which the sentence
    binds.
  - `update.txt` step 9 names `git -C <main checkout> merge --ff-only <remote>/<default>` today. Its row says "its D5
    form keeps the substring `merge --ff-only`", and that substring is still found by
    `test/test_framework_settings_texts.py` `STEP_9_FAST_FORWARD = "merge --ff-only"`.
  - Enforcement: Correctness Properties AC-2.4/AC-2.5/AC-3.7/AC-5.3 checks every AC-2.4 section, the same eight
    sections as the D10 rows other than §3. In each, every `merge --ff-only` must read
    `merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/`. That catches a text left in the bare form.
  - git-merge `merge.autoStash`: "This option can be overridden by the --no-autostash and --autostash options of
    git-merge[1]. Defaults to false". So `--no-autostash` keeps a configured autostash from turning a refusal into
    a stash, a move and a re-apply in each of these texts as well. Its git 2.27 floor is stated in § Operability.

## The changed text (DL-012, DL-013, the iteration-2 fixes)

- D4's parked test over both state files, the `workflow_state.md` mtime, and the single-run spec state depend on
  `run_is_released`, `parse_state` and `st_mtime`. None of them is an external-technology choice: they are the
  project's state contract and a file timestamp.
- The restated Checkout (DL-008) property uses a `git worktree add` checkout. It relies on two documented git
  facts, both correct:
  - A linked worktree has a `.git` file, not a directory: "These settings are made in a `.git` file located at the
    top directory of the linked worktree" (git-worktree DETAILS). So `is_main_checkout` is false there.
  - The fetched trunk is visible from that checkout: "all refs starting with `refs/` are shared, except for refs
    with the following prefixes: `refs/bisect/`, `refs/rewritten/`, `refs/worktree/`" (git-worktree REFS). So the
    clone is still stale there, and the property tests what it claims.
- The added AC-2.4 test clause fits git's grammar: every `merge-base --is-ancestor HEAD` and `diff --quiet HEAD`
  must name a `refs/remotes/` trunk. That is D5's gitrevisions point (rule 3 `refs/tags/<refname>` comes before
  rule 5 `refs/remotes/<refname>`), applied to the read-only checks.

## New findings

None.

READY — CLEAN
