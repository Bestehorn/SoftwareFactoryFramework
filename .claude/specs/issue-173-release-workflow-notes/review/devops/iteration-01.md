# DevOps / IaC review — issue #173 — design iteration 01

### O1 — The procedure's draft redirect writes UTF-16 under Windows PowerShell 5.1
Severity: B
Location: design.md § D11 steps 4 and 5
Defect: Step 4 writes the draft with a shell `>` redirect and names no shell. In Windows PowerShell 5.1, `>` "is
functionally equivalent to piping to `Out-File` with no extra parameters" (learn.microsoft.com about_Redirection), and
`Out-File`'s `-Encoding` "default value is `unicode`", "UTF-16 with the little-endian byte order" (Out-File, 5.1). So
`tmp/release-notes.txt` holds UTF-16LE, and the message step 5 tags is not the draft. This repository is developed
on Windows (`tech-stack.md`), and D11 step 7 already pins one command to Git Bash for a shell reason.
Material-because: wrong-behaviour — following the documented procedure pushes a tag that `publish` refuses (AC-3.6,
`check_notes` reads UTF-8 lines). Every project's check has already listed that tag (requirements § Residuals), so a
correct draft ends on the delete-and-`.N` path.
Proposed-edit: in D11, before step 1: "Run every command of this procedure from Git Bash: a Windows PowerShell 5.1
`>` redirect writes UTF-16." In step 7, replace "dispatch it from Git Bash with" with "dispatch it with".

### O2 — The rollback text names a deletion the wrapper refuses and that withdraws nothing
Severity: C
Location: design.md § Operability "Rollback"
Defect: `call` refuses `repos/delete-release` outright outside the forge suite. It is in `DESTRUCTIVE_OPERATIONS` with
no subcommand, and `refuse_destructive` lets it through only under `marker_exception` (the test marker and a
`sff-test-` repository) (`src/payload/scripts/github_api/commands/call.py`). Deleting a release also changes nothing
a project reads (DL-003: projects read tags).
Proposed-edit: "Rollback: a wrong release is deleted on the repository's Releases page (`call` refuses
`repos/delete-release`, `DESTRUCTIVE_OPERATIONS`). That withdraws nothing from projects, which read the tag
(DL-003). Withdrawing a tag from every project is #171's question."

### O3 — A tag push runs the tagged commit's `release.yml`, not the default branch's
Severity: C
Location: design.md § D9 "Checkout"; § D11 step 7
Defect: "Each workflow run will use the version of the workflow that is present in the associated commit SHA or Git
ref of the event" (docs.github.com "Workflows"). A push's `GITHUB_SHA` is the "Tip commit pushed to the ref" ("Events
that trigger workflows", `push`). D9's "the tag only supplies data" holds for the tool but not for the YAML. A tag on
a commit without `release.yml` (any commit from before this change lands) starts no run. D11 step 7 names only the
more-than-three-tags cause. A dispatch runs the default branch's file ("only ... if the workflow file exists on the
default branch").
Proposed-edit: D9 "Checkout", append: "The workflow file that runs is the tagged commit's for a tag push and the
default branch's for a dispatch." D11 step 7: "No run started (more than three tags pushed at once, or a commit
without `release.yml`): dispatch it …".

### O4 — Step 7 deletes tags whose only fault was a running trunk run or a transient failure
Severity: C
Location: design.md § D11 step 7; § Operability "Failure"
Defect: D6 step 7 refuses a commit whose only run is `in_progress` (`TrunkCiError`), and D4 exits 1 for a
`ReleaseStepError` as well. `publish` keeps no state, so running the same tag again after the trunk run succeeds
publishes it. Even so, step 7 and Operability send every refused tag to deletion and a new `.N`, and that churns a tag
projects have already listed (requirements § Residuals). The installed wrapper has `rerun`
(`scripts/github_api/commands/ci.py` `CMD_RERUN`).
Proposed-edit: step 7: "Dispatch the tag again (or `rerun <id>`) once the cause has passed, and keep the tag, when it
was refused only because its commit's trunk run was still running, or when its run failed on a git or forge error
rather than a refusal. Delete any other refused tag …". In Operability "Failure", map the same two cases to "dispatched
again".

### O5 — Once the precondition is met, step 7's tag deletion is refused
Severity: C
Location: design.md § D11 steps 7 and 8
Defect: The tag ruleset's "Restrict deletions" rule is "selected by default": "only users with bypass permissions can
delete branches or tags whose name matches the pattern" (docs.github.com "Available rules for rulesets"). After step 8,
step 7's `git push origin :refs/tags/<T>` fails for anyone outside the bypass list.
Proposed-edit: step 8, append: "Name the releasing operator in the ruleset's bypass list; without it, step 7's tag
deletion is refused."

### O6 — The token tests must not use the tool's own root
Severity: C
Location: design.md § Testing Strategy, `test/test_framework_release.py` "The token"
Defect: D8 creates `credentials/github-pat.txt` under `root`, which is `Path(__file__).resolve().parents[1]` on the
command line, and refuses an existing file. A checkout that uses the wrapper holds that file
(`use-git-wrapper-scripts.md` "Credentials"). A token test run against the tool's own root therefore fails in such a
checkout, and in any other checkout it writes a credential file into the real tree.
Proposed-edit: "The token: against a `root` under `tmp_path`, never the tool's own root: `--token-stdin` creates the
file owner-only …".

### O7 — "A commit with no run" misnames the replaced run
Severity: D
Location: design.md § D11 step 2
Defect: A pending main run replaced under `ci.yml`'s concurrency is cancelled, not removed, and the listing shows it
with conclusion `cancelled`.
Proposed-edit: "… so a commit whose push run was cancelled, or that has none, is not releasable (AC-1.4)."

Verdict: NOT-READY
A=0 B=1 C=5 D=1
NOT-CLEAN (0 A, 1 B)
