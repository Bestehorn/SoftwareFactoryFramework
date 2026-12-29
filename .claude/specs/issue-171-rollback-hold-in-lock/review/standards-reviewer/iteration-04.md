# Standards review — design, iteration 04, delta mode (issue #171)

## Iteration-03 findings

- C1 resolved. D4 step 4 says that `resolve_commit` returns its answer only when `COMMIT_ID_RE` fully matches it,
  and otherwise raises `GitCallError` with `MESSAGE_NOT_COMMIT`. It also says that both constants move to `git.py`,
  and the `git.py` row lists both. Only `commands.py` defines or uses them (Grep over `src/`), so the move breaks no
  import. `git.py` already keeps its messages as `MESSAGE_*` constants and its patterns as `*_RE` (`BATCH_HEADER_RE`).
- C2 resolved. D2 names `lock_holds`, `read_lock`, `_lock_problems`, D4 step 5 and `previous_release` (D7), and the
  D1 "`Lock`" bullet points `_lock_problems` at the same reading. This matches `lock.py` `read_lock`, which runs
  `_lock_problems` on the `Lock` it builds.
- C3 resolved. The bullet takes the values `fx.GitFixture.identity` names. `ProjectFixture` is a `GitFixture` whose
  `hooks` is `fx.no_hooks`, the empty directory. AC-3.3's stand-in picks the call by `fx.git_call_of`
  (`GitCall.command`) and passes every other call to `fx.REAL_RUN`. `IsolatedGit.run` maps `subprocess.TimeoutExpired`
  to `GitCallError`, as the text says.
- D1 resolved. AC-4.1 uses `MISSING_SOURCE_NAME`, as `test_framework_installer_commands.py` defines it.

## New findings (changed regions and fix sites only)

### B1 — requirements.md § Residuals is eleven lines long; the cap is ten
Severity: B
Location: requirements.md § Residuals
Defect: This delta adds a bullet about AC-3.3's restore (`assume-unchanged`, the ignored file). That takes the section
from nine non-blank lines to eleven, which breaks `proportionality.md` § Scope freeze, "`## Residuals` (≤ 10 lines)".
design.md § Residuals is ten lines.
Material-because: unmaintainable-by-rule proportionality.md (§ Scope freeze caps Residuals at ten lines). This lane
graded the same overage B in `issue-43-gitlab-package-records` (standards iteration-01), `issue-63-gitlab-request-forms`
(standards iteration-01 B1) and `issue-97-comment-marker` (standards iteration-03).
Proposed-edit: replace the two-line bullet "- In a partial clone, git fetches an object the history read or the revert
lacks from the promisor remote (`GIT_NO_LAZY_FETCH`); AC-4.3 holds for a full clone." with the one line "- In a
partial clone git fetches an object it lacks (`GIT_NO_LAZY_FETCH`); AC-4.3 holds for a full clone." (105 columns),
which leaves the section at ten lines.

### C1 — `previous_release`, now a named caller of the guarded reading, has no module
Severity: C
Location: design.md § D2 "`lock_holds(data)`"; § D7 "The check" and "Nothing to compare"; § Components; § Data flow,
`verify`
Defect: This delta makes `previous_release()` D2's caller of the guarded reading, in place of `check_history`, and
gives it AC-4.2's `None`. But no Components row lists it, and the Data flow `verify` line goes `check_offline` →
`check_history` without it. So the design does not say whether it is a `VerifyCommand` method in `commands.py` or a
`ProjectGit` method in `git.py`. Every other new reader has its row (`working_tree_holds`, `trunk_holds`,
`lock_from_bytes`, `IsolatedGit.read_objects`). D7 has it read "on the project's `ProjectGit`" from inside
`VerifyCommand.run`, and D4 step 5 reads `M`'s tag in the verb, so it belongs with the verb.
Proposed-edit: in D7 "The check", write `VerifyCommand.previous_release()` in place of `previous_release()`. Add
`VerifyCommand.previous_release` to the `framework_installer/commands.py` row. In Data flow `verify`, write
"(without `--offline`) `previous_release` → `check_history`".

Verdict: NOT-CLEAN (0 A, 1 B)
