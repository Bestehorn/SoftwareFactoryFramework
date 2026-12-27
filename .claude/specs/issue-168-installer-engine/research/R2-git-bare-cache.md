# R2 — bare cache, object reads, tag checks, checksums, atomic replace (spec-researcher, 2026-12-27)

## 1. Bare cache

- `git init --quiet --bare <cache>` then fetch, not `clone --bare`/`--mirror` (`--mirror` overwrites refs on update;
  git-clone docs). Precedent: `framework_update_issue.release_notes` (init + fetch into a temporary bare repo).
- Refresh (URL or local path):
  `git -c credential.helper= -c credential.interactive=false -c core.askPass= -c core.hooksPath=<empty dir>
  --git-dir=<cache> fetch --no-auto-gc --no-tags --quiet <url> refs/tags/v*:refs/tags/v*
  refs/heads/main:refs/remotes/framework/main`.
- No `+` on the tag refspec: since Git 2.20 a re-pointed tag is rejected without `+`/`--force` (git-fetch docs). main
  goes to `refs/remotes/...`. No `--depth` (ancestry needs history). `--no-tags` stops auto-following.
- `credential.helper=` resets the helper list (gitcredentials docs; `credential.c` clears `helpers`).
  `core.askPass=` alone is not enough (`prompt.c` `git_prompt` falls back to the terminal prompt);
  `credential.interactive=false` (Git ≥ 2.47, git-config docs) stops the prompt argv-only; `stdin=DEVNULL` does not
  (`compat/terminal.c` opens `/dev/tty` / `CONIN$`). SSH: `core.sshCommand=ssh -o BatchMode=yes` (untested).
- `core.hooksPath` matters: the `reference-transaction` hook runs on ref updates in a bare repo (githooks docs);
  git-config's recipe is `-c core.hooksPath=/dev/null`.
- `--git-dir=` keeps the cache usable under `safe.bareRepository=explicit` (safe.adoc).

## 2. Objects by name on stdin

- `git --git-dir=<cache> cat-file --batch [--buffer]`; input one `<rev>:<path>` per line ("as if fed to
  git-rev-parse"); output `<oid> SP <type> SP <size> LF <contents> LF`, or `<name> SP missing LF` / `ambiguous`
  (git-cat-file docs). Exact bytes: conversion only with `--filters`.
- Python: match answers by position; header == `name + b" missing"` → absent; else require
  `[0-9a-f]{40}([0-9a-f]{24})? (blob|tree|commit|tag) [0-9]+`, slice size bytes, require trailing LF.
- Reuse with one defect: `framework_settings._cat_file_batch` / `_next_answer` detect "missing" by splitting the
  header on spaces, so a missing `<tag>:a b.txt` raises; today's callers refuse whitespace (`_ref_part`); no path with
  spaces exists under `clients/`, `templates/`, `src/`.
- Listing: `git --git-dir=<cache> ls-tree -r -z --full-tree refs/tags/<tag> -- <trees>`; records
  `<mode> SP <type> SP <oid> TAB <path> NUL` expose 100755, 120000, gitlinks; oids can feed cat-file.
  `scripts/toolchain_manifest.py` `list_release` uses `--name-only`.
- MSYS path conversion rewrites path-like argv only when a Cygwin/MSYS context calls a native executable (msys2.org
  filesystem-paths; Git for Windows `MSYS_NO_PATHCONV`). Measured: `.claude/specs/issue-105-.../decision-log.md`
  DL-009 (`origin/main:.claude/FRAMEWORK_COMMIT` arrived rewritten from a Git Bash command line). Python `subprocess`
  → git.exe is not rewritten (`test/test_toolchain_integrity.py` `framework_blob` passes argv; Windows capture
  `.claude/specs/issue-10-forge-integration-tests/evidence/green/wave-4.txt` green). Hazard: names on the engine's
  own command line or typed by a person; stdin also gives one process for N objects (`framework_settings._cat_file_batch`).

## 3. Tag checks

- `git --git-dir=<cache> for-each-ref refs/tags/v*` (default format `%(objectname) SPC %(objecttype) TAB %(refname)`)
  parses with `framework_update_check.release_tags(listing=...)`. Remote alternative `ls-remote --tags --refs`
  (`framework_update_check.LISTING_OPTIONS`).
- Peel: `rev-parse --verify --quiet refs/tags/<tag>^{commit}` (`framework_update_issue.COMMIT_PEEL`).
- Ancestry: `merge-base --is-ancestor refs/tags/<tag>^{commit} refs/remotes/framework/main`: 0 true, 1 false, other =
  error (git-merge-base docs; `framework_update_issue.ANCESTOR_YES`, `ANCESTOR_NO`).
- Ordering: `framework_update_check.release_tag_key(tag=...)` → `(year, month, day, N)` or `None` (non-match or
  non-calendar date); `_greatest`, `newest_tag`, `release_tags`. `hooklib.RELEASE_TAG_RE` duplicates the regex.

## 4. sha256sum format

- Text mode line `<hex>␠␠<name>LF` (`*` for binary); names with backslash, newline or CR: line starts with `\` and each
  is escaped (coreutils "cksum output modes"; sha256sum(1)). November report §5.2 plans `config/toolchain.sha256`.
- Hash the blob bytes: matches what the engine writes from raw cat-file bytes; a checkout with `core.autocrlf=true`
  converts LF→CRLF for unattributed paths and those hashes differ. `.gitattributes` pins `text eol=lf` only for
  `.githooks/**`, `*.sh`, `src/hooks/**`, `.claude/hooks/**`, `templates/githooks/**`, `templates/*.sh.template`.
  Existing workaround: CRLF normalised before comparing (`test_toolchain_integrity.normalised`,
  `toolchain_manifest.normalised`).

## 5. Atomic replace on Windows

- `os.replace` atomic on success (Python docs); Windows `MoveFileExW` refuses while the destination is open
  (bpo-46003). Reuse `framework_settings._replace` (`REPLACE_ATTEMPTS = 5`, `REPLACE_PAUSE_SECONDS * attempt`, retry on
  `PermissionError`) via `framework_settings.write_atomically` (`mkstemp` beside target, fsync, cleanup, `SettingsError`).

## 6. Git subprocess helpers

- `framework_update_issue.GitRunner` (`run`, `check`): argv `[git, *arguments]`, `cwd=root`, env
  `framework_settings.isolated_git_env()`, `stdin=DEVNULL`, `TemporaryFile` outputs, timeout
  `framework_settings.GIT_TIMEOUT_SECONDS` (60), `GitStepError`; bare repo via `GIT_DIR_OPTION`. Cannot feed stdin.
- stdin: `framework_settings._cat_file_batch` (`input=bytes`, isolated env).
- Credential argv: `framework_update_check.LISTING_OPTIONS`, `framework_update_issue.CREDENTIAL_FREE_OPTIONS`.

## Caveats

- "No environment variable": existing code passes a child `env` mapping (`listing_env` drops askpass vars, sets
  `GIT_TERMINAL_PROMPT=0`; `isolated_git_env` strips `GIT_DIR` etc.) — a child mapping, not a shell variable.
- `credential.interactive` needs Git ≥ 2.47; installed version not checked.
- Not verified: `/dev/null` as `core.hooksPath` on Git for Windows; a `D:/…` path read as local, not scp-style.
- Executable bits: `write_atomically` uses `mkstemp`; 100755 files need a chmod from the ls-tree mode.
- Open: whether `--prune` deletes a tag withdrawn upstream.
