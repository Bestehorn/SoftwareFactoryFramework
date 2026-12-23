# Best-practice review — issue #92 design, iteration 01

Sources read 2026-12-23: git-scm.com/docs (git-merge, git-read-tree, git-status, git, git-diff, git-cat-file,
git-merge-base, gitcli, reftable, BreakingChanges), docs.python.org/3.9 (re, socket, datetime, subprocess, io). No
documentation MCP server covers git or the Python standard library; official web documentation was used.

### BP1-1 — The printed fast-forward silently overwrites an ignored file at a touched path
Severity: A
Location: design.md § D5, § D3 step 2, § D6 FOLLOW, § D10 (keep-git-clean.md row), § End-to-end check scenario 1;
requirements.md § AC-2.2
Defect: D5 says the printed `merge --ff-only` "refuses and changes nothing" when a touched path changed, and rests
the untracked case on read-tree `--reset` being "the one mode" that loses files; git-merge overwrites ignored files
by default, and D3's `git status` (no `--ignored`) never lists them, so such a checkout gets FOLLOW.
Evidence: git-merge `--overwrite-ignore`, `--no-overwrite-ignore`: "Silently overwrite ignored files from the merge
result. This is the default behavior. Use --no-overwrite-ignore to abort."; Git 1.7.9 release notes: "git checkout
and git merge learned --no-overwrite-ignore option to tell Git that untracked and ignored files are not expendable";
git-status `--ignored`: "Show ignored files as well" (off by default).
Material-because: data-loss — a machine-local file excluded by `.gitignore`, `.git/info/exclude` or the global
excludes file, at a path a trunk commit adds, is replaced without a refusal after a FOLLOW verdict.
Proposed-edit: wherever the command is printed or quoted (AC-2.2, D5, D6 FOLLOW, the keep-git-clean.md row of D10,
E2E scenario 1) read `git -C "<checkout>" merge --no-overwrite-ignore --ff-only <trunk ref>` (gitcli: "You SHOULD
give dashed options first and then arguments"). Replace D5's third bullet with: "An untracked file at a touched
path makes the merge refuse; `--no-overwrite-ignore` makes an ignored one refuse too, which git otherwise overwrites
silently (git-merge, `--overwrite-ignore`)." In D6's last paragraph replace "the text `merge --ff-only origin/main`"
with "the text `--ff-only origin/main`, to which the expected string of
`test_freshness_stale_framework_not_yet_told_blocks` is restated".

### BP1-2 — The hook's `git status` takes the index lock that other git processes need
Severity: B
Location: design.md § D3 step 2
Defect: D3 runs `git status` from a hook, at every session start of a stale checkout and at an unacknowledged Stop,
without `--no-optional-locks`, so it writes the refreshed index under `index.lock` while other sessions of the same
checkout run git.
Evidence: git-status BACKGROUND REFRESH: "When status is run in the background, the lock held during the write may
conflict with other simultaneous processes, causing them to fail. Scripts running status in the background should
consider using git --no-optional-locks status"; git(1) `--no-optional-locks`: "Do not perform optional operations
that require locks."
Material-because: wrong-behaviour — a sibling session's `git add` or `git commit` in the same checkout fails on an
existing `index.lock` while the hook's status is writing the index.
Proposed-edit: in D3 step 2 replace "`status --porcelain -z --untracked-files=all --no-renames`" with
"`--no-optional-locks status --porcelain -z --untracked-files=all --no-renames` (the global option before `status`)".

### BP1-3 — `merge.autoStash` turns the refusal into stash, move and re-apply
Severity: C
Location: design.md § D5
Defect: with `merge.autoStash=true`, a touched path dirtied after the verdict does not make the merge refuse: git
stashes, moves and re-applies the stash, possibly with conflicts.
Evidence: git-merge `merge.autoStash`: "automatically create a temporary stash entry before the operation begins,
and apply it after the operation ends ... might result in non-trivial conflicts. This option can be overridden by
the --no-autostash and --autostash options".
Proposed-edit: with BP1-1's edit, the command reads
`git -C "<checkout>" merge --no-autostash --no-overwrite-ignore --ff-only <trunk ref>`.

### BP1-4 — D5 quotes half of PRE-MERGE CHECKS; the other half reads against AC-2.1
Severity: C
Location: design.md § D5; § Correctness Properties AC-2.1
Defect: the quoted section goes on "git merge will also abort if there are any changes registered in the index
relative to the HEAD commit (Special narrow exceptions ...)", which read alone contradicts FOLLOW beside a staged
untouched path; the fast-forward carry-over is documented in git-read-tree "Two Tree Merge" ("we are in a
fast-forward situation", "the user may have local changes in them since $H", "makes sure that no local change is
lost"), and no test runs the real command with a staged untouched path.
Proposed-edit: D5 cites git-read-tree "Two Tree Merge" for local changes in untouched paths; E2E scenario 1 stages
an edit to an untouched path before the command and finds it still staged afterwards.

### BP1-5 — Diff and status paths are decoded strictly through `_git`'s text mode
Severity: C
Location: design.md § D3 ("Every call goes through `_git`")
Defect: `_git` decodes with the `io.TextIOWrapper` defaults (errors strict); git prints `-z` paths unmunged and only
"often" in UTF-8, so a path byte the encoding rejects raises `UnicodeDecodeError`, a `ValueError` that `_git` does
not catch, and `hooks.dispatch` turns it into an ABORTED refusal at Stop and a skipped gate at session start.
Evidence: git-diff `--name-only`: "The file names are often encoded in UTF-8"; Python subprocess: text mode uses
"the defaults for io.TextIOWrapper"; io.TextIOWrapper `errors`: 'strict' raises ValueError, "the default of None
has the same effect"; `src/hooks/hooklib.py` `_git`; `src/hooks/hooks.py` `dispatch`.
Proposed-edit: D3: "The diff and status calls run in bytes, as the batch call does (D1); paths are compared as
bytes and decoded with `errors="replace"` only for the report."

### BP1-6 — Residual: the refs fingerprint cannot see a reftable repository
Severity: C
Location: design.md § D8, § Residuals
Defect: `refs_fingerprint` hashes `packed-refs` and `refs/remotes/` only; a reftable repository keeps its refs in
`$GIT_DIR/reftable/` with `refs/` as a dummy, so a fetch never changes the fingerprint and the cache keeps
answering. Pre-existing (UB-3), not introduced by this change.
Evidence: git-scm.com reftable: "A collection of reftable files are stored in the $GIT_DIR/reftable/ directory";
`.git/refs/` is one of the "dummy files"; BreakingChanges: the default for newly created repositories "will be
changed from "files" to "reftable"" in Git 3.0, opt-in today through `init.defaultRefStorageFormat`.
Proposed-edit: § Residuals gains "Under the reftable ref format `refs_fingerprint` does not change on a fetch, so
the cache can hide a release; pre-existing."

### BP1-7 — `RELEASE_TAG_RE` accepts non-ASCII digits and a trailing newline
Severity: D
Location: design.md § D1
Defect: in a str pattern `\d` "Matches any Unicode decimal digit", and `$` matches "just before the newline at the
end of the string" (Python 3.9 re).
Proposed-edit: `RELEASE_TAG_RE = re.compile(r"v([0-9]{4})\.([0-9]{2})\.([0-9]{2})(?:\.([0-9]+))?")`, applied with
`fullmatch`.

NOT-CLEAN (1 A, 1 B)
