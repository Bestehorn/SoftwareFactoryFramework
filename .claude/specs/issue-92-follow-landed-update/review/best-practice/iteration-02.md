# Best-practice review — issue #92 design, iteration 02 (delta)

Sources read 2026-12-23, official web documentation (no documentation MCP server covers git or the Python standard
library): git-scm.com/docs git-merge (current, /2.26.0 which serves the 2.25.0 page, /2.27.0), git, git-status,
git-diff, gitrevisions, gitcli, git-init (/2.27.0, /2.28.0); git/git `Documentation/RelNotes` 1.6.6, 2.15.0, 2.27.0.

## Iteration-1 findings

- **BP1-1 (A) RESOLVED** at every site its edit named: AC-2.2, D5's command and third bullet, D6's restated
  `test_freshness_stale_framework_not_yet_told_blocks` expectation, the D10 `keep-git-clean.md` row (and the
  `setup-kiro.txt` 8.29 row, "the same"), E2E scenario 1. The same move in the other D10 texts is BP2-1.
- **BP1-2 (B) RESOLVED.** D3 step 2 runs `--no-optional-locks status --porcelain -z --untracked-files=all
  --no-renames`. `_git` builds `["git", *args]` (`src/hooks/hooklib.py` `_git`) and D1 gives `_git_bytes` the same
  argv, so the option sits where git(1) SYNOPSIS places global options, before `<command>`.
- **BP1-3 (C) RESOLVED.** D5's command and its `merge.autoStash` bullet.
- **BP1-4 (C) RESOLVED.** D5's last bullet cites git-read-tree "Two Tree Merge"; Correctness Properties AC-2.1 runs
  the printed command beside a modified and a staged untouched path and finds both changes still there.
- **BP1-5 (C) RESOLVED.** D3: "Every call goes through `_git_bytes` (D1)"; "Paths are compared as bytes and decoded
  with `errors="replace"` only for the report."
- **BP1-6 (C) RESOLVED.** design.md § Residuals, the reftable line.
- **BP1-7 (D) RESOLVED.** D1: `[0-9]`, `re.ASCII`, "used with fullmatch".

## The command form (DL-009)

`git -C "<checkout>" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<remote>/<branch>` is valid
as written.

- `-C <path>` is a global option and comes before `<command>` (git(1) SYNOPSIS; `-C`: "Run as if git was started in
  <path> instead of the current working directory").
- All three are git-merge options: `--ff-only` ("When not possible, refuse to merge and exit with a non-zero
  status"), `--overwrite-ignore, --no-overwrite-ignore`, and `--autostash, --no-autostash`. Under `merge.autoStash`:
  "This option can be overridden by the --no-autostash and --autostash options". git-merge states no exclusion
  between `--ff-only` and either of the other two. `--ff-only` shares its entry only with `--ff` and `--no-ff`, and
  the command gives neither.
- Order: every dashed option comes before the one argument, as gitcli asks ("You SHOULD give dashed options first
  and then arguments"). No git-merge entry makes its effect depend on the order of these three options.
- Since which version:
  - `--ff-only` since 1.6.6 (RelNotes 1.6.6: "git merge (and git pull) learned --ff-only option").
  - `--no-overwrite-ignore` since 1.7.9 (RelNotes 1.7.9, cited in iteration 1).
  - `--no-autostash` since 2.27.0 (RelNotes 2.27.0: "git merge learns the --autostash option"). It is first
    documented on git-scm.com/docs/git-merge/2.27.0; the 2.25.0 page, served for /2.26.0, does not have it.
  - So the command needs git 2.27 or later. The design's fixtures already need 2.28: `git init -b` is first
    documented on git-scm.com/docs/git-init/2.28.0, and the 2.27.0 page does not have it.
- The status option: git(1) `--no-optional-locks`, "Do not perform optional operations that require locks". It
  exists since 2.15.0 (RelNotes 2.15.0: "The new "--no-optional-locks" option can be passed to Git to disable
  them").
- The full ref: D5's citation matches gitrevisions. Rule 3 is `refs/tags/<refname>` and rule 5 is
  `refs/remotes/<refname>`, so the tag comes first.
- AC-2.5's `diff --quiet HEAD refs/remotes/<remote>/<main> -- <paths>` is git-diff's
  `<commit> <commit> [--] [<path>...]` form. `--quiet` "Implies --exit-code", which "exits with 1 if there were
  differences".

## New findings

### BP2-1 — The fast-forward the other texts name keeps the form that overwrites ignored files
Severity: A
Location: design.md § D10 (the sentence "Every command names the trunk `refs/remotes/<remote>/<main>` (DL-009)",
and the rows for `prompts/update.txt` step 9, `src/hooks/MIGRATION.md` §3b and `prompts/setup-claude.txt`
Part 12.1); decision DL-009
Defect: DL-009 puts the two safety flags on "the printed move" only, and D10 asks the other texts only for the full
ref. As a result, `prompts/update.txt` step 9, whose own instruction "run `git -C <main checkout> merge --ff-only
<remote>/<default>`" D10 keeps as "fast-forward (`merge --ff-only`)", becomes
`merge --ff-only refs/remotes/<remote>/<default>` without `--no-overwrite-ignore`. `MIGRATION.md` §3b (whose
command the first fast-forward "done by hand" follows) and Part 12.1's FRESHNESS paragraph name the same bare form
today.
Evidence: git-merge `--overwrite-ignore`: "Silently overwrite ignored files from the merge result. This is the
default behavior. Use --no-overwrite-ignore to abort."; `prompts/update.txt` step 9 (a command the update agent runs
from the text, not one a hook printed); `src/hooks/MIGRATION.md` §3b "The one sanctioned move of local main" and
"the first fast-forward on a machine is done by hand"; `prompts/setup-claude.txt` Part 12.1 `REVISION_NOTICE.md`
bullet.
Material-because: data-loss — the machine that runs the update fast-forwards its main checkout with step 9's
command, and git replaces an ignored file there at a path the release adds without refusing. This is BP1-1's case,
reached by a command that no hook verdict guards.
Proposed-edit: in D10 replace "Every command names the trunk `refs/remotes/<remote>/<main>` (DL-009)." with "Every
command names the trunk `refs/remotes/<remote>/<main>` (DL-009). Every fast-forward a text names, including
`prompts/update.txt` step 9, `MIGRATION.md` §3b and `setup-claude.txt` Part 12.1, reads
`merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<remote>/<main>`, the form D5 prints." Step 9
keeps the substring `merge --ff-only` that `test/test_framework_settings_texts.py` `STEP_9_FAST_FORWARD` looks for.

NOT-CLEAN (1 A, 0 B)
