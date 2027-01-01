# Adversarial verification — issue 176, iteration 01

Head `2f2ac1942101ff29a9a0c76322bdbac84bba2ecd` (PR 223, base `1332d53`), tier S. Each mutant was applied alone, the
same text to both templates (or to `src/payload/scripts/setup_hooks.py`), and restored from a byte copy afterwards.
Paired rows: the 36 #176 and iteration-01 A1 rows of `test/test_git_hooks.py` (a `-k` selection, baseline 36 passed);
the 14 `push.default` and B1 rows of `src/payload/test/test_setup_hooks.py` (baseline 14 passed);
`test/e2e_installer/e2e_no_commit_git_hooks.py` (`--workers 1 -o addopts=`).

## Mutants

| Id | Mutant | Rows | Result |
|---|---|---|---|
| M01 | drop `LeakGuard(...).judge()` | hooks; e2e | killed: 29 failed; e2e 1 (step 10) |
| M02 | invert held (`if not is_held`) | hooks | killed: 3 (both held rows, clean merge) |
| M03 | `NOT_REMOTES = ()` | hooks | SURVIVED: 36 passed |
| M04 | `fold = False` | hooks | killed: 1 (mixed case, ignorecase true) |
| M05 | `startswith(entry)`, no `/` boundary | hooks | killed: 1 (near misses `scriptsx/app.py`, `venv.txt`) |
| M06 | drop `--diff-filter=d` | hooks | killed: 1 (added before the tip) |
| M07 | `-m` in place of `-c` | hooks | SURVIVED: 36 passed |
| M08 | oids `[0-9a-fA-F]` | hooks | killed: 1 (upper-case line) |
| M09 | missing exclude file read as `b""` | hooks | SURVIVED: 36 passed |
| M10 | judge a zero local oid | hooks | killed: 2 (delete-only, sha1 and sha256) |
| M11 | guard after the chained hook | hooks | killed: 28 |
| M12 | `["git", *arguments]` in `query_git` | hooks | killed: 1 (V-A1 push row, the stand-in marker holds `started` twice) |
| M13 | skip the `push.default` read-back | setup | killed: 2 (both read-back rows) |
| M14 | `set_push_default` in `_repair_no_commit` | setup | killed: 1 (session start, no-commit) |
| M15 | drop `--root` | hooks; e2e | SURVIVED: 36 passed; e2e 8 passed |
| M16 | drop `^<remote oid>` in `new_commits` | hooks | SURVIVED: 36 passed |
| M17 | holders without the remote oid | hooks | killed: 1 |
| M18 | holders without the tracking refs | hooks | killed: 1 |
| M19 | drop the `set_push_default` call | setup; e2e | killed: 5; e2e 1 (step 9) |
| M20 | `WHY_MISSING` reads "names no framework path" | hooks | SURVIVED: 36 passed |
| M21 | guard in the committed `PrePushHook.check` | all of `test_git_hooks.py` | killed: 14 committed rows (UB-1) |

The 14 required mutants are M01 to M14 (M14 = `_repair_no_commit`); 6 of the 21 survive.

## Probes

Real git 2.53.0.windows.1, scratch clones and bare remotes under the worktree's `tmp/`, the shipped `pre-push` copied
from the byte backup, exclude `/venv/`, `/scripts/`, `/.claude`, `/CLAUDE.md`. Refused, naming ref, path and commit:
S01 a path reached only through a merge's second parent; S02 a path the merge commit adds; S03 `git mv` of a pushed
file into `scripts/`; S04 a symlink at `.claude/link`, a gitlink at `scripts/sub`; S06 a newline path, `scripts/café
x.py`, `SCRIPTS/X.py` (init's `core.ignorecase` true); S07 an annotated and a lightweight tag; S08 a new ref whose leak
commit sits on another local branch; S09 a root commit adding `CLAUDE.md`; S10c a new `.claude/new.json` (DL-008
residual). Passed the guard, then stopped only by `ERROR: no venv interpreter found`: S05 a type change of `src/conf`
(control); S10a a branch at the upstream tip; S10b a change of held `.claude` files, one named `my file ü.json`; S10d a
fast-forward of the upstream; S07c and S11 (V5, V6). The guard refused none of the target's own held or upstream work.

## Findings

### V1 — B — the root-commit clause is proven by no row
Evidence: M15 (`"--root"` removed from `CHANGED_PATHS_QUERY`) leaves 36 of 36 guard rows and 8 of 8 e2e rows green.
Probe S09 with the M15 hook: an orphan branch whose root commit adds `CLAUDE.md`, `git push origin fresh`, prints no
`BLOCKED` line; the shipped hook prints `refs/heads/fresh carries the framework path CLAUDE.md`. Every guard world
starts from the empty `EMPTY_COMMIT` of `World.no_commit_checkout`, and the e2e target pushes its first commit before
step 10.
Defect: change.md Terms "a root commit against the empty tree" has no test, so a change that reopens the leak on a
repository's first push passes CI.

### V2 — B — DL-003's new-commit exclusions are proven by no row
Evidence: M03 (`NOT_REMOTES = ()`) and M16 (no `^<remote oid>`) leave 36 of 36 green. Probe S10a with the M03 hook:
another clone adds and later deletes `.claude/gone.json` upstream; `git push origin work:refs/heads/copy` of a branch at
`origin/main` prints `refs/heads/work carries the framework path .claude/gone.json`; the shipped hook passes it.
`test_a_clean_merge_of_an_upstream_branch_passes` and both `held` rows pass through `LeakGuard.unheld`, since the
upstream holds every path they add, never through `new_commits`.
Defect: AC-2 for the upstream's own history, and Terms "New commit", have no row that fails without them. DL-003 rejects
M03 by name ("it judges the upstream's own history").

### V3 — C — the `-c` merge clause is unpinned
Evidence: M07 survives. In the clean-merge row, `origin/main` holds `.claude/settings.json`, so `-m` and `-c` give the
same verdict. No row has a merged path that differs from one parent only and that nothing holds.
Defect: DL-004's merge clause ("the paths that differ from every parent") rests on no test.

### V4 — C — AC-5's "and why" is unasserted for the exclude cases
Evidence: M09 and M20 survive. `test_an_exclude_file_that_gives_no_framework_path_refuses_the_push` asserts only
`framework paths cannot be read` and the exclude path.
Defect: a missing file can name the wrong reason. Exit 1, the named file and nothing started stay held.

### V5 — C — a ref that names a tree or a blob is judged by nothing
Evidence: probe S07c, `git tag v-tree <tree holding scripts/x.py>`, then `git push origin refs/tags/v-tree`, prints no
`BLOCKED` line: `new_commits` runs `git rev-list <tree>`, which lists nothing.
Defect: outside the Terms, which count commits only. It needs plumbing; no `git add -f` path reaches it.

### V6 — C — a commit any remote-tracking ref reaches is never judged
Evidence: probe S11. A leak commit is pushed with hooks off to a second remote `fork` and fetched. Then
`git push origin side` prints no `BLOCKED` line: `--not --remotes` spans every remote, and `refs/remotes/fork/side`
holds the path.
Defect: this is DL-003 as designed. The path reaches it only after an unguarded push, which the residuals already name
(`--no-verify`, another clone).

## Vacuity, #179 rows, red captures

The diff's test files add no skip, xfail, deselect or commented-out assert; their only marks are `parametrize` and
`usefixtures`. The A1 rows change input only: pushed lines of the checkout's own commit, which drops the every-byte
input, as iteration-01 A1 allows. The B1 rows add only the expected `push.default` line, and AC-5.2's row still
requires one line. `test_both_exclude_grammars_agree` loads `install_mode.py` by path and requires copy == source ==
case for every line and data case. In the red captures (31 + 10 + 3 failures) every failure is an `AssertionError` on
behaviour: a push exiting 0, a missing grammar name, or `push.default` unset. None is a collection or import error.

## CI

Run 53046620370, `head_sha` 2f2ac19 = worktree HEAD; `wait-run`: `completed`, `success`. Jobs, each `success`: e2e,
verify (lint), verify (types), verify (security), verify (tests), forge, forge-gitlab, installer-e2e (ubuntu-latest),
installer-e2e (windows-latest), report.

Tree: every mutation is restored byte for byte. Before this report, `git status --porcelain` was empty, `git diff` was
empty and HEAD was unchanged. The scratch files under `tmp/` are deleted.

Verdict: REFUTED (V1, V2)
