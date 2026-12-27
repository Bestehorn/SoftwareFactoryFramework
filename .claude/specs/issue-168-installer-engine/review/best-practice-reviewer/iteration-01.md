# Best-practice review — issue #168 design, iteration 01

Sources read 2026-12-27: the git 2.53.0.windows.1 HTML docs on this host (git-config `core.hooksPath`,
`credential.interactive`, `status.showUntrackedFiles`; git-fetch, tag updates since 2.20; git-status
`--untracked-files`, `??`); docs.pytest.org "customize" ("Options from multiple configfiles candidates are never
merged - the first match wins"); docs.github.com contexts (`needs.<job_id>.result`); docs.python.org tutorial §6.1.3;
the issue-90 best-practice review (`.claude/specs/issue-90-daily-update-check/review/best-practice/iteration-01.md`
BP1-1, `iteration-02.md` probe). No documentation MCP server covers git, Python or GitHub Actions. A throwaway probe
on this host (git 2.53.0.windows.1), deleted after the run, showed four things:
- the fetch from `Path.as_uri()` of a path with spaces works (`file:///D:/Code%20Workspace/...`);
- `--git-dir=<cache> init --quiet --bare` followed by the D8 fetch fills both refspecs;
- `cat-file --batch` answers `refs/tags/<tag>:a b.txt missing`;
- `ls-tree -r -z` gives `100644 blob <oid>\t<path>\0`.

These match the documentation and raise no finding: `credential.helper=`, `credential.interactive=false`,
`core.askPass=`, `core.hooksPath` at an empty directory, `--git-dir` for `safe.bareRepository`,
`merge-base --is-ancestor` 0/1, the untagged text-mode `sha256sum` line, `os.replace` with `_replace`'s retry,
`os.chmod` (Windows keeps only the read-only flag, and 0o644 and 0o755 both carry `S_IWRITE`), `test/e2e/pytest.ini`
as the configfile of a `test/e2e` run, and the matrix job with `fail-fast: false` judged by `needs.e2e.result` under
`if: always()`.

### BP1-1 — On Windows the fetch's timeout does not bound the call when git's streams are pipes
Severity: B
Location: design.md § Git calls ("Process"); § D9
Defect: D9 drops `GitRunner`, whose streams go to `TemporaryFile`s, for an own runner whose output handling the
design leaves open, and the stdin-fed sibling it would copy, `framework_settings._cat_file_batch`, uses
`capture_output=True`. With pipes, `subprocess.run` on Windows kills git at the timeout and then calls an unbounded
`communicate()`, which waits for every process holding the pipes. The helper a fetch starts (`git-remote-https`,
`git-upload-pack`) inherits git's standard error.
Evidence:
- CPython `subprocess.run`, `except TimeoutExpired`: `if _mswindows: exc.stdout, exc.stderr = process.communicate()`;
  bpo-43346 and bpo-44527.
- Issue-90 BP1-1, and its iteration-02 probe: files returned after 2.0 s, pipes after 8.2 s.
- `framework_update_check._run_listing` ("never to pipes") and `framework_update_issue.GitRunner`
  (`tempfile.TemporaryFile`).
Material-because: wrong-behaviour. On Windows, where this repository is developed and update runs execute, a stalled
`https` fetch holds `install`, `plan` and `apply` past `FETCH_TIMEOUT_SECONDS`, the bound the design states.
Proposed-edit: in "Process", after "Stdin is `DEVNULL`, or the batch names for `cat-file --batch`.", read "Standard
output and standard error each go to a `tempfile.TemporaryFile`, read from its start (`seek(0)`) after the call and
never to a pipe, as `GitRunner` and `framework_update_check._run_listing` do: on Windows a pipe keeps `run` waiting,
after the timeout's kill, for a helper that inherited it."

### BP1-2 — The end-to-end `apply` meets a tree that Python's bytecode cache made unclean
Severity: B
Location: design.md § Testing Strategy, End-to-end ("Projects", "Steps"); § Testing Strategy, Unit (`make_project`)
Defect: run as D14 runs it, from the worktree, `python scripts/framework_install.py apply` imports
`framework_installer.*`, `framework_update_check` and `framework_settings` from the worktree's `scripts/` before its
`status --porcelain` check (D4). CPython therefore writes `scripts/__pycache__/` and
`scripts/framework_installer/__pycache__/`, and `status --porcelain` lists both as `??`. The design gives the
temporary projects an `origin` and nothing else, so they lack the `__pycache__/` entry that the setup prompts'
`.gitignore` carries.
Evidence:
- Python tutorial §6.1.3: "Python caches the compiled version of each module in the `__pycache__` directory".
- git-status: "?? is used for untracked paths".
- The `prompts/setup-kiro.txt` `.gitignore` block holds `__pycache__/`, and setup-claude PART 3 takes "the standard
  Python ... entries from the Kiro standard".
- The update-check end-to-end fixture commits its own `.gitignore` (`test_framework_update_check_e2e.py` docstring).
Material-because: AC-11.2. `apply` in the clean worktree on `framework-update-<newer tag>` exits 22, AC-5.3's
not-clean refusal, in all three projects. The AC-11.3 cases after it never run.
Proposed-edit: in End-to-end "Projects", read "Claude-only, Kiro-only and dual git projects, each with an `origin` at
a missing path and a committed `.gitignore` holding `__pycache__/`, the Python entry of the setup prompts'
`.gitignore`, because the installed engine's imports write `__pycache__/` under `scripts/` before `apply` reads
`status --porcelain`." In the `make_project` bullet, add "with the same `.gitignore`".

### BP1-3 — A re-pointed tag fails the fetch without a reason, and a re-run proceeds
Severity: C
Location: design.md § Security Considerations ("The cache", first bullet)
Defect: without `+`, a re-pointed tag keeps its cached commit. The same fetch still updates every other ref and exits
1 with an empty standard error under `--quiet`. The call therefore fails with no reason, and a re-run finds the
requested tag cached and proceeds.
Evidence: git-fetch: "any updates will be rejected without `+` in the refspec (or `--force`)". In the probe, a tag
was re-pointed upstream and a new tag added. The D8 fetch exited 1 with an empty standard error, and `for-each-ref`
showed the old commit for the re-pointed tag, plus the new tag and the new `main`.
Proposed-edit: read "The fetch has no `+` (git-fetch), so a re-pointed tag keeps its cached commit. That fetch still
updates the other refs and exits 1, printing no reason under `--quiet`, and the call fails with `GitCallError`; a
re-run finds the tag cached."

### BP1-4 — The clean check depends on the user's `status.showUntrackedFiles`
Severity: C
Location: design.md § Git calls ("Calls", Project); requirements.md § Glossary "Clean"
Defect: `status --porcelain` lists untracked files only under the default setting. A user's
`status.showUntrackedFiles=no` lets an untracked file pass the check that the glossary defines as "no path is ...
untracked".
Evidence: git-status `--untracked-files`: "The default can be changed using the `status.showUntrackedFiles`
configuration variable"; with `no`, "git status will not list the untracked files".
Proposed-edit: in "Calls", Project, read "`status --porcelain --untracked-files=normal`".

NOT-CLEAN (0 A, 2 B)
