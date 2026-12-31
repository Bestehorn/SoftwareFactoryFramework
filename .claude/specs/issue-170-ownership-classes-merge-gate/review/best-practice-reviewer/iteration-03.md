# Best-practice review — design, iteration 03 (delta, issue #170)

Sources: the vendors' official pages, fetched 2026-12-29. No MCP documentation server covers git, Claude Code or Kiro.
Delta scope: D12 "The branch" and `test_reftable_head_is_asked_of_git`; D8 and the requirements Glossary "Kiro backup"
with the two tolerant tests; DL-024 and DL-025. D4's pinned copies, the Rollback and Deployment bullets and the
`native-tools-over-shell.md` row change no external-technology choice.

## Closure of iteration 02

| Id | Status | Revised text |
|---|---|---|
| N-C1 | CLOSED | D12: `lib._git_bytes(args=["symbolic-ref", "--quiet", "HEAD"], cwd=root)`, "0 prints the full refname, read as the file's `ref:` line is (`refs/heads/<name>` is the branch)". A Grep of `requirements.md` and `design.md` finds no `--short`. Only DL-021 keeps it, and DL-025 supersedes DL-021. |
| N-D1 | NOT APPLIED | The brief lists it as not applied and not gating. It is wording (D), and it is not re-raised. |

## New findings

None.

## Checked without finding (changed text)

- D12, git-symbolic-ref (https://git-scm.com/docs/git-symbolic-ref). SYNOPSIS: `git symbolic-ref [-q] [--short]
  [--no-recurse] <name>`. `--quiet`: "Do not issue an error message if the <name> is not a symbolic ref but a detached
  HEAD; instead exit with non-zero status silently". DESCRIPTION: with one argument it "outputs its path, relative to
  the `.git/` directory", which is the full refname. NOTES: "exit with status 0 if the contents of the symbolic ref were
  printed correctly, with status 1 if the requested name is not a symbolic ref, or 128 if another error occurs". I
  measured this with git 2.53.0.windows.2 in a throwaway reftable repository. Both its `.git/HEAD` and its linked
  worktree's `.git/worktrees/<wt>/HEAD` read `ref: refs/heads/.invalid`. The results:
  - On branch `framework-update-v1` it prints `refs/heads/framework-update-v1` and exits 0. It does the same with a tag
    of that name present, which is the iteration-02 `heads/` case that dropping `--short` removes.
  - In the linked worktree it prints `refs/heads/framework-update-v2` and exits 0, so `cwd=root` reads the containing
    worktree's HEAD.
  - A detached HEAD exits 1 with `--quiet`. Without `--quiet` it exits 128 (`fatal: ref HEAD is not a symbolic ref`),
    which D12 would allow. So `--quiet` carries AC-8.3's "a detached HEAD included", and the design keeps it.
  - The output ends in a newline, and the test stub's `b"refs/heads/main\n"` includes one. So the test exercises the
    read of git's real output shape.
- D12, `hooklib._git_bytes`: its signature `(args, cwd, stdin=None, timeout=GIT_TIMEOUT_SECONDS) -> Tuple[int, bytes]`
  takes the named arguments D12 passes. It runs the fixed argv with no shell and `capture_output=True`. It raises
  `GitCallError` on `OSError` or `subprocess.SubprocessError`, and `TimeoutExpired` is a `SubprocessError`. So "git
  cannot start or finish" maps onto the raised exception exactly as D12 states.
- D8, the Kiro numbered backups (https://kiro.dev/docs/cli/v3/upgrade-agent/). The page says: "Each original file is
  copied to `<filename>.json.bak` as a backup", and "If a backup file already exists, numbered suffixes are used
  (`.bak.1`, `.bak.2`, etc.)". It also says "a V3 session upgrades pending V2-format agents when it starts".
  - The suffix is a decimal counter, so `.bak.10` is the backup after `.bak.9`. D8's "highest-numbered" is that
    numeric order.
  - The added cases tell it apart from both wrong readings. A text sort ranks `.bak.9` above `.bak.10`. That turns the
    restore case (a stale `.bak.9`, a matching `.bak.10`) into `changed since install`, and the managed case (a
    matching `.bak.9`, a non-matching `.bak.10`) into a restore. A fixed `.bak.1` fails both cases the same way.
  - The page does not say how the next number is chosen, and it says nothing about pruning backups. With backups only
    added, the next free number and the highest number plus one are the same file.

Verdict: READY
A+B = 0
CLEAN
