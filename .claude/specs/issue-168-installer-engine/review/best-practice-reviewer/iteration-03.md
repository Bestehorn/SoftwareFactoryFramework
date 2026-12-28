# Best-practice review — issue #168 design, iteration 03 (delta a2c6c0d..b1c8cb4)

Sources read 2026-12-27: docs.python.org `os` (`stat_result.st_reparse_tag` "Added in version 3.8"; `os.lstat`
"Changed in version 3.8: On Windows, now opens reparse points that represent another path (name surrogates),
including symbolic links and directory junctions"); docs.python.org `stat` (`IO_REPARSE_TAG_MOUNT_POINT`, "On
Windows ... Added in version 3.8"); CPython 3.9 `Lib/stat.py` (it does not define `IO_REPARSE_TAG_*`, which come from
`_stat`, so "on Windows" in the design is the correct scope). No documentation MCP server covers git or Python. Two
throwaway probes ran in the main checkout's `tmp/` (git 2.53.0.windows.1, CPython 3.14.2) and were deleted afterwards.

## Iteration-02 A/B findings

None. BP2-1, BP2-2 and BP2-3 (C) were applied. BP2-3's citation `UpdateProject.identity` exists in
`src/payload/test/test_framework_update_check_e2e.py`, and its docstring reads "Hooks off, a fixed user, no signing of
a commit or a tag".

These external facts in the delta raise no finding:
- AC-10.1's new example. A source path that does not exist is not "a source that names an existing directory", so it
  reaches git as given. In the probe, git printed it as given (`fatal: 'D:\...\missing dir' does not appear to be a
  git repository`, exit 128). The "as given" replacement therefore covers it.
- AC-5.3's untracked case. With `status.showUntrackedFiles=no` in the repository config, `status --porcelain` printed
  nothing. `status --porcelain --untracked-files=normal` printed `?? new.txt`. The engine's explicit flag wins.
- The junction test `os.lstat(...).st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT`. Both names are Python 3.8, as
  cited. A plain directory's tag is 0.
- The Security § The cache claim. In the probe, a re-pointed tag under `fetch --quiet` without `+` exited 1 with
  empty stderr. The other refs were updated, and the cached tag kept its commit.
- `logging.basicConfig(level=logging.INFO, format="%(message)s")`, and `sha256sum --check` placed before AC-11.3's
  edit.

### BP3-1 — A silent exit 1 has a second cause the new Operability sentence does not name
Severity: C
Location: design.md § Operability ("The cache")
Defect: The new sentence says "A fetch that exits 1 with no git message met a tag that differs from its cached
commit". The probe shows that a `main` that is not a fast-forward of `refs/remotes/framework/main` also exits 1 with
empty stderr under `--quiet`. In that case the new tags still arrive and `framework/main` keeps its old commit. A
re-run then skips the fetch, and it can refuse per AC-4.2 instead of completing.
Evidence: in the probe, after the source's `main` was reset to `HEAD~1` and a tag `v3` was added, the fetch with R2
§1's refspecs exited 1 with empty stderr. `show-ref` then listed `v3`, and `framework/main` was unchanged.
Proposed-edit: read "A fetch that exits 1 with no git message met a ref that differs from its cached one: a
re-pointed tag, or a `main` that is not a fast-forward (Security, The cache). Running again gets past the fetch, but
every later fetch fails the same way: check the source, then delete the cache."

### BP3-2 — AC-10.1's cross-reference reads as a sentence about git
Severity: D
Location: design.md § Correctness Properties, AC-10.1
Defect: "none of the forms that Git calls "Process" replaces" can be read as git calling something "Process".
Proposed-edit: read "in none of the forms that § Git calls, "Process", replaces".

CLEAN
