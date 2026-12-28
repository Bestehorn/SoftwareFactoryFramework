# Best-practice review: issue #168, VERIFY, implemented diff origin/main...60fb688

No documentation MCP server covers git, Python or GitHub Actions, so the sources are official web documentation, read
2026-12-28: git-scm.com `git`, `git-cat-file`, `git-fetch`, `git-symbolic-ref`, `git-config`, `gitcredentials`,
`git-init` and `BreakingChanges`; docs.github.com Actions `expressions` and `contexts`; the GitHub changelog of
2025-09-19 (Node 20 deprecation); peps.python.org PEP 619; and the GNU coreutils "cksum output modes" page. One
throwaway probe ran in the main checkout's `tmp/` (git 2.53.0.windows.1) and was deleted afterwards.

The diff's choices that match their documentation and raise no finding:
- `cat-file --batch`. "By default, the whole line is considered as an object". The answers are
  `<oid> SP <type> SP <size> LF <contents> LF` and `<object> SP missing LF`, which are what `parse_batch` reads. Any
  other answer (`ambiguous`) raises. `checked_path` refuses the rev-parse path forms `./`, `../`, a leading `/` and
  `:`.
- `fetch`:
  - Since Git 2.20, a tag update without `+` is rejected.
  - `--no-tags` turns off only the automatic tag following.
  - A pattern refspec takes exactly one `*` on each side.
  - `--no-auto-gc` is a documented spelling.
- Exit statuses. `symbolic-ref` exits 1 for "not a symbolic ref" and 128 for any other error. `merge-base
  --is-ancestor` exits 0 or 1, and any other status is an error.
- The isolation options:
  - An empty `credential.helper` "resets the helper list to empty".
  - `-c foo.bar=` sets the empty string.
  - `credential.interactive=false` is documented.
  - `--no-optional-locks` means the same as `GIT_OPTIONAL_LOCKS=0`.
- The cache. Every cache call names it with `--git-dir`. Bare repositories named that way "continue to work
  regardless of" `safe.bareRepository=explicit`, the planned Git 3.0 default.
- The checksum file. The untagged line is checksum, a space, the mode flag and the name. Only a backslash, a newline or
  a carriage return triggers escaping, and the path rule refuses all three.
- The workflow:
  - A property name may hold `-`, so `needs.installer-e2e.result` is valid.
  - `fail-fast: false` keeps one failed leg from cancelling the other.
- Python. The package uses no API newer than 3.9 (grep for `removeprefix`, `strict=`, `file_digest`, `match`/`case`,
  `| None` and `tomllib`).

### BPV-1 — The cache's hash algorithm comes from the machine's git default
Severity: C
Location: src/payload/scripts/framework_installer/git.py § `INIT_BARE` and `CacheGit.ensure`; design.md § D8 "Cache"
Defect: `init --quiet --bare` uses the object format set by `GIT_DEFAULT_HASH` or `init.defaultObjectFormat`
(git-init, `--object-format`). git-init also says: "At present, there is no interoperability between SHA-256
repositories and SHA-1 repositories."
- In the probe, `git -c init.defaultObjectFormat=sha256 --git-dir=<cache> init --quiet --bare` made a `sha256` cache.
- The engine's fetch (`--no-auto-gc --no-tags --quiet`) then exited 128 with `fatal: mismatched algorithms: client
  sha256; server sha1`.
- The cache is kept, so every later `install`, `plan` and `apply` on that clone fails the same way (exit 1) until
  the cache is deleted.
- BreakingChanges lists sha256 as the Git 3.0 default for new repositories, with "no planned release date".

The engine fails closed. No wrong file is written, which is why this is graded C.
Proposed-edit: if the framework source is held to SHA-1 (GitHub), read
`INIT_BARE = ("init", "--quiet", "--bare", "--object-format=sha1")`. D8 "Cache" would then read "made with
`git init --quiet --bare --object-format=sha1`", with the matching assertion in
`test_framework_installer_cache.py`. Otherwise add one line to `## Residuals`: "The cache's object format follows the
machine's git default; a SHA-256 default cannot fetch a SHA-1 source."

### BPV-2 — The new job pins actions that target Node.js 20, and Python 3.10 is past end of life
Severity: C
Location: .github/workflows/ci.yml § `installer-e2e`; design.md § D15 (the job's steps);
test/test_framework_install_ci_job.py `CHECKOUT_STEP`, `SETUP_PYTHON_STEP`, `PYTHON_VERSION`
Defect: the job uses `actions/checkout@v4`, `actions/setup-python@v5` and Python `3.10`.
- Run 52359291737 (main, success), forge job, step "Post Run actions/checkout@v4", printed: `##[warning]Node.js 20 is
  deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24:
  actions/checkout@v4, actions/setup-python@v5`.
- The GitHub changelog dates the removal of Node 20 from runners to September 23rd, 2026.
- PEP 619: "As of 2026-10-01, 3.10 has reached the end-of-life phase".

This is not A. The runner runs these actions on Node 24 and the jobs that use them are green (the run above). The pins
are the file's convention for every job, so moving only this job would split it.
Proposed-edit: none in this change. Record one findings-ledger row: "ci.yml pins Node-20 actions (checkout@v4,
setup-python@v5) and EOL Python 3.10 in every job; bump file-wide in one change."

Verdict: CLEAN
