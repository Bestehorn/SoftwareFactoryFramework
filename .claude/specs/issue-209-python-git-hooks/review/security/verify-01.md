# Security review — verify 01 (implemented diff 678a13c..fee74db, PR 218)

Lens: the hook program, the setup step's git calls and child environment, the session-start gate's child and output,
the installer's call of the setup step, and whether a foreign hooks directory or a planted file gains a run it did not
have before.

## Checked without finding

- **Hook program** (`templates/githooks/pre-commit`, byte-identical to `pre-push`). Every child is an argument list
  with no shell (`git_path`, `run_child`). `record_value` and `usable_value` apply the launcher's grammar, and
  `framework_root` refuses an unusable, unreadable or directory record before any tool starts. Tools come only from
  `<root>/venv/Scripts/<tool>.exe` or `<root>/venv/bin/<tool>`. `PrePushHook.read_input` drains standard input in
  fixed chunks and keeps none of it, so nothing from git's ref lines reaches a child. The steps match the bash hooks
  at 678a13c one for one, including the work tree's `.pre-commit-config.yaml`.
- **Setup step** (`setup_hooks.py`). The one config write is `WRITE_HOOKS_PATH`: fixed argv, `--local`, value
  `.githooks`. `local_git_env` drops `GIT_DIR`, `GIT_CONFIG`, `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT` and the
  numbered pairs, so neither a parent git nor a `-c` override can redirect the write or fake the read-back. A foreign
  value from `listing` reaches only `resolves` and the format strings. It never becomes an argument, a write target,
  or a path that is executed. `_entries` raises on anything that is not complete `scope NUL value NUL` entries.
- **Gate** (`gate_git_hooks.py`). The child is
  `[sys.executable, "-I", "-X", "utf8", <framework root>/scripts/setup_hooks.py, "--session-start"]`, with no shell,
  standard input closed, `SETUP_TIMEOUT_SECONDS` as its bound and the project as its working directory.
  `hooklib.framework_root` and `hooks.LAUNCHER` give the same answer: the project directory when there is no root
  record, and the record's value when there is one. So the gate runs a script from the same tree whose
  `.claude/hooks/hooks.py` already runs on that event. The printed text is the child's one line (a `core.hooksPath`
  value, or git's folded error) and the script path, with no environment value, credential or remote URL. When the
  enclosing repository fails git's ownership check, the gate's own `rev-parse` fails first and the gate allows
  silently.
- **Installer** (`enable_tracked_hooks`). `install` and `apply` reach it only after `checked_project_git` has refused
  a root that is not the top level, so the `--local` write cannot land in an enclosing repository. Its calls carry
  `ISOLATION_PREFIX` and `listing_env`. `own` writes the lock alone and starts no git.
- **Foreign directory, planted file.** No path executes anything under a foreign `core.hooksPath`. The change can only
  replace that value with `.githooks` at local scope, the DL-004 trade-off, which is unchanged. The automatic enable
  makes `.githooks/*` run in a clone where setup had not yet been run. It does so only from a session whose launcher
  has already run that tree's own hooks (or those of the framework root the operator recorded), or from an `install`
  or `apply` the operator started. In every case, repository content gets no capability it lacked in that session.
  A module planted in `.githooks/` (design § Security Considerations, "The hook program") needs the same write access
  as editing the hook itself.

## Findings

### C1 — The bandit evidence does not cover the hook program
Severity: C
Location: `scripts/run_checks.py` § `BANDIT_PATHS`; `.pre-commit-config.yaml` § bandit `files`
Defect: In CI run 52954935867, bandit scanned `src` and `scripts`, and the commit hook scans only `^src/`. Neither
scans `templates/githooks/pre-commit` or its installed `.githooks/` copies, an extensionless Python program that runs
on every commit. This review read it by hand and found argument lists only.
Residual: widening the scan is a mechanism outside the ask, so it goes to the findings ledger.

### C2 — The execute-bit step follows a symlink out of `.githooks`
Severity: C
Location: `src/payload/scripts/setup_hooks.py` § `_add_execute_bits`
Defect: `Path.is_file` and `Path.chmod` follow links. A tracked symlink in `.githooks/` therefore gets the user,
group and other execute bits (`EXECUTE_BITS`) set on its target outside the work tree, whatever the umask. The
retired `chmod +x "$HOOKS_DIR"/*` also followed links, so this change does not introduce it. The only effect is an
execute bit, so the impact stays at hardening.
Residual: skipping links (`path.is_symlink()`) would change UB-7's tested behaviour. It goes to the findings ledger
and stays out of this change.

Counts: A 0, B 0, C 2, D 0.

CLEAN
