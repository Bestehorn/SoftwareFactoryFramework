# devops-iac-reviewer — iteration 01

### B1 — A git failure's reason is neither specified nor tested
Severity: B
Location: design.md § Git calls (Process); § Correctness Properties, AC-10.1; § Operability (The cache)
Defect: The Process bullet gives `GitCallError` only "the step's name, never the URL", so git's exit status and standard error are dropped, though they are the only cause a failed fetch has and they name the source (`'<path>' does not appear to be a git repository`, `unable to access '<url>'`). The AC-10.1 property asserts only "a git failure exits 1", so no test catches an error that prints no reason.
Material-because: AC-10.1 ("print the reason when it refuses or meets an error") is neither met by the text nor tested, and D14's step 4 then "stops the update with the reason it printed" on a bare step name.
Proposed-edit:
- Git calls → Process, replace "A failure raises `GitCallError` with the step's name, never the URL." with: "A failure raises `GitCallError` naming the step, git's exit status and git's standard error folded to one line, as `framework_update_issue.GitStepError` and `framework_update_check._listing` do. Each occurrence of the source string in that line is replaced by `<source>`."
- Correctness Properties → AC-10.1, replace "a git failure exits 1." with: "a git failure exits 1 with one reason line that names the step and carries git's message, and the source string does not appear in the output."
- Operability → The cache, append: "Running again does not cure a fetch that git rejects because a tag differs from the cached one: check the source, then delete the cache." (Since Git 2.20, a fetch rejects any update to `refs/tags/*` that has no `+` in the refspec: https://git-scm.com/docs/git-fetch. Contention on the ref lock, which the bullet already cures by running again, would otherwise look the same.)

### C1 — `sha256sum --check` in a Windows checkout
Severity: C
Location: design.md § Testing Strategy, End-to-end, Checksum oracle
Defect: The design runs the check "where `sha256sum` is on PATH", a condition on PATH rather than on the platform. On windows-latest, Git for Windows sets `core.autocrlf=true` (https://github.com/actions/checkout/issues/135). The files that `apply` leaves alone in the `git worktree add` checkout are therefore CRLF, and a raw `sha256sum --check` there fails. The digests still match, because they read CRLF as LF, and D11 already limits the raw match to "an LF checkout".
Proposed-edit: Replace "Where `sha256sum` is on PATH (asserted on Linux), `sha256sum --check` must pass." with "On Linux, `sha256sum` is on PATH (asserted) and `sha256sum --check` must pass in each project tree. On Windows the `hashlib` oracle alone applies."

### C2 — Rollback leaves the lock in locked projects
Severity: C
Location: design.md § Operability, Rollback
Defect: After a revert, the next update follows the lockless update.txt. Its step 4 inventory finds the engine "obsolete", but it never names `config/framework-lock.json` or `config/framework-lock.sha256`. Those two files stay behind and describe a file set that no longer applies.
Proposed-edit: Append to Rollback: "After a revert, a project's next update deletes `config/framework-lock.json` and `config/framework-lock.sha256` together with the engine."

### C3 — The framework file a project is told to edit fails its own pipeline
Severity: C
Location: design.md § Operability; requirements.md § Residuals (a framework file a project customizes)
Defect: `scripts/run_checks.py` is a file the lock records, and its MIGRATION NOTE tells a project to add its own checks to `CHECKS`. A project that does this after install fails `framework-verify` in its `lint` job on every pipeline until the next `apply`, which reports the file as `left to merge` (AC-11.3). The residual accepts this drift, but it does not name the file most likely to cause it.
Proposed-edit: Append an Operability bullet: "**Customized checks.** A project that adds entries to `CHECKS` in `scripts/run_checks.py` after install, as that file's MIGRATION NOTE invites, fails `framework-verify` until the next update's `apply`. This is the residual's drift case (#170)."

### C4 — Residual: the first layout `format` bump stops every locked update
Severity: C
Location: design.md § D5; § Operability, Recovery
Defect: The update run runs the project's installed engine against the newer release, and that engine refuses a `format` it does not know. The first release that raises `format` therefore stops D14's step 4 on every locked project, and Operability names no way past it.
Proposed-edit: Append to Recovery: "When `plan` refuses an unknown layout `format`, run `plan` and `apply` from `<framework>/src/payload/scripts/framework_install.py` in the project root. `apply` installs the newer engine." (If the conductor reads this as new scope, record it under Residuals instead.)

NOT-CLEAN (0 A, 1 B)
