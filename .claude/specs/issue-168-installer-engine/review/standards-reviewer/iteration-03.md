# Standards review — iteration 03 (delta a2c6c0d..b1c8cb4)

- Iteration-02 A/B: none. Its C1 and C2 are applied: § Existing patterns followed now quotes
  `logging.basicConfig(level=logging.INFO, format="%(message)s")`, matching `framework_update_check.py`'s `__main__`
  block, and § Git calls "Process" cites `framework_update_issue.GitRunner.check`, whose
  `f"{step} exited {result.returncode}: {result.errors}"` is the format described.
- Checked in the delta: `UpdateProject.identity` exists in `src/payload/test/test_framework_update_check_e2e.py`
  and sets `core.hooksPath` to an empty directory, a fixed `user.name`/`user.email`, `commit.gpgsign=false`,
  `tag.gpgsign=false`, `tag.forceSignAnnotated=false`, `core.autocrlf=false` and `init.defaultBranch`, as the
  Steps bullet says. The renamed AC-11.5 test name matches AC-11.5's two clauses. `Path.resolve().as_posix()` keeps
  the source handling on `pathlib`. No delta text adds a dependency, an environment variable or a relative import.

### C1 — The junction check names `os.lstat` where the pathlib form gives the same field
Severity: C
Location: design.md § Security, "Paths from tree listings and the lock" (`target_on_disk`)
Defect: The new sentence prescribes `os.lstat` for a filesystem call. `coding-standards.md` rule 8 asks for
`pathlib.Path` for filesystem work, and `Path.lstat()` returns the same `os.stat_result`, `st_reparse_tag` included.
`reap_agent_temp.py` calls `os.lstat`, so the codebase has precedent for both forms, which makes this ambiguous
rather than a violation.
Proposed-edit: replace "an entry whose `os.lstat` `st_reparse_tag` is" with "an entry whose `Path.lstat()`
`st_reparse_tag` is".

### C2 — The framework fixture still commits and tags without the helper's options the delta adopts
Severity: C
Location: design.md § Testing Strategy, End-to-end (AC-11), "Framework fixture"
Defect: The delta has the project commits use `UpdateProject.identity`'s options (hooks off, a fixed user, no
signing), as review-latest's "End-to-end commits reuse the commit options of the helper" asked. The unchanged
Framework fixture bullet still commits and tags with only `-c core.autocrlf=false` and `-c user.name=...
-c user.email=...`. So a global hooks or signing setting still applies to the fixture's commits and tags, which is
the condition the reuse exists to exclude. Two option sets now exist for one purpose.
Proposed-edit: replace "It commits them with `-c core.autocrlf=false` and `-c user.name=... -c user.email=...`
options, and tags the commit `v2000.01.01`." with "It commits and tags with the options of `UpdateProject.identity`,
`core.autocrlf=false` among them, and tags the first commit `v2000.01.01`."

CLEAN
