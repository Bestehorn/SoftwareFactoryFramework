# Best-practice review — issue 209 design, iteration 03 (delta 95e4337..58c87bd)

No installed MCP documentation server covers git, CPython or mypy. These sources were used instead, accessed
2026-12-31:
- git-scm.com `git` (ENVIRONMENT), docs.python.org `pathlib` (General properties, `Path.resolve`), and CPython 3.14.2
  `Lib/subprocess.py` `_stdin_write`, all read in iteration 02;
- mypy.readthedocs.io "Protocols and structural subtyping";
- one local probe with mypy 2.4.1 under `--strict`, run in a self-deleting directory under the main checkout's `tmp/`.

## My iteration-02 findings

- **B1 → R2-B1: resolved.** § Testing Strategy now sets `GIT_CEILING_DIRECTORIES` to `tmp_path.parent`. The
  sentence after it matches git ENVIRONMENT ("should not chdir up into"; "will not exclude the current working
  directory"). It also matches the iteration-02 probe on git 2.53.0.windows.1:
  - with the ceiling at the parent and no repository, a run from `t` exited 128;
  - a run from `t/sub` below a repository at `t` printed `t`.

  The UB-11 subdirectory row now reaches the top-level branch. The child's new `session_start` step 1 judges it the
  same way, so the gate and the child agree.
- **C1 → R2-C6: resolved.** UB-2 names `OSError`, with `BrokenPipeError` on POSIX and `EINVAL` on Windows.
  `BrokenPipeError` is a subclass of `OSError`, so one handler covers both. The bpo-19612 comment in
  `subprocess.py` `_stdin_write` states the Windows case.
- **C2 → R2-C1: resolved.** C4 step 1 compares `Path(top.strip()).resolve()` with `ctx.project_dir.resolve()`.
  - `hooklib._git` returns git's standard output as text with its line end, which the strip removes, as
    `Context._candidates` already strips it.
  - Resolving both sides makes the forward-slash answer and the unresolved `Path(CLAUDE_PROJECT_DIR)` name one
    directory.
  - Case is folded on Windows (pathlib, General properties).

  `session_start` step 1 uses the same comparison.

## New technical claims in the delta

- **`GitAnswer(Protocol)` with read-only properties, satisfied by the frozen `GitResult`.** This holds.
  - mypy docs say protocol attributes are invariant and writable by default, and that the fix is "declaring
    `content` to be read-only ... using `@property`".
  - `framework_installer/git.py` declares `GitResult` as `@dataclass(frozen=True)` with `returncode: int`,
    `output: bytes` and `errors: str`.
  - `IsolatedGit.run(*, step: str, arguments: Sequence[str], options=(), names=None, timeout=...) -> GitResult` is
    the only `run`. `ProjectGit` inherits it and does not override it.
  - The probe reproduced these shapes under `mypy --strict`. Read-only `@property` members gave "Success: no issues
    found". Plain `returncode: int` members gave `[arg-type]`: `ProjectGit` is not a `GitRunner`. The extra keyword-only
    parameters, which have defaults, were accepted.
- **`resolves` is False when `<top>/.githooks` is not a directory.** This is consistent with the rest of the design.
  `enable` raises `NoHooksDirectoryError` before it reads the value. `session_start` step 3 then cannot answer 0 for
  a missing directory, and its step 4 names the path.
- **AC-4.3 unsets the local value before step 3's command.** This uses ordinary git-config behaviour, and the listing
  oracle does not depend on the host's system value: the local entry comes last (git-config FILES, checked in
  iteration 01).

## Contradictions of passed text

None found. The delta changes only the fix sites listed in `review/review-latest.md`. No claim that iteration 01 or
iteration 02 passed is restated in a way that git, CPython or mypy contradicts.

Counts: A 0, B 0, C 0, D 0.

Verdict: CLEAN
