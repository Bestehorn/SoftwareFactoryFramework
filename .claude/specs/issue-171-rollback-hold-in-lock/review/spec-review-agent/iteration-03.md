# spec-review-agent — design review iteration 03 (delta), issue #171

## Iteration-02 findings

- C1 is resolved. Step 4 reads `H` with `rev-parse --verify --quiet HEAD`, and the restore is `git reset --hard --quiet H --`. git/git `builtin/reset.c` `parse_args` takes `rev = argv[0]` when `argv[1]` is `--` and leaves the pathspec empty, so `if (!pathspec.nr) remove_branch_state(...)` still runs.
- C2 is resolved. `ProcessRecord.git_commands` lists `processes` only. `IsolatedGit._started` passes the names as a file object, and `stdin_bytes` reads that object for each `Popen`, so the AC-4.3 oracle counts each process once.
- D1 is resolved. Data flow now reads "A failure in steps 7 to 9 resets to `H`".

## Delta claims checked against the code

- `repository_state` has the members `the staged entries` (`ls-files --stage`) and `the index file`. Its `every ref` is `for-each-ref`, which does not list the `ORIG_HEAD` that `reset_refs` writes, so after the restore that member stays as it was.
- The `WorldSpec` docstring says the trunk and the working tree are "set apart". `World.configure_identity` sets `user.name`, `user.email` and `commit.gpgSign`, and the design adds `core.autocrlf` separately. The local setting is needed because `isolated_git_env` keeps the host's git config.
- `test_verify_no_lock` names `(tmp_path / "no-framework.git").as_uri()`. `VerifyCommand.run` prints the offline report before `release_report` reads the source, and a failed fetch raises `GitCallError`, which exits 1 (`test_exit_statuses_per_verb`). So D7's order and AC-4.1's error branch match the code.
- `release_commit` goes through `cache.check`, which raises `GitCallError` on any non-zero exit today. `on_main` maps `ANCESTOR_YES`/`ANCESTOR_NO` and raises on any other status. Both match D4 step 4.
- On the author's flag about `H`, see D2 below. It is a wording issue, not a defect: AC-5.1 quantifies over holds, and D4's `H` is a commit id in another section. No behaviour or test oracle changes.

## New findings

### C1 — The case "a post-commit hook that outlasts the commit's bound" names no way to provoke it
Severity: C
Location: design.md § Correctness Properties AC-3.3; § D4, the paragraph after step 10
Defect: The bound is `HOOKED_GIT_TIMEOUT_SECONDS = 600` (`framework_update_issue`). No test in `src/payload/test` shortens that bound; they only `require` it and `getattr` it. A real hook would have to run longer than the bound. When `subprocess.run` times out it kills only git, so the hook keeps running while the restore runs. The design does name a seam for the failing `add` and the failing restore, but none for this case.
Proposed-edit: Append to the AC-3.3 sentence that begins "The failing `git add` and the failing restore are provoked by…": "and the post-commit case by the same stand-in, which runs the real `commit` and then raises `subprocess.TimeoutExpired` for it (`IsolatedGit.run` maps it to `GitCallError`)".

### C2 — requirements.md does not record the exception D4 now makes to AC-3.3
Severity: C
Location: requirements.md § Residuals; design.md § D4, the paragraph after step 10; design.md § Residuals
Defect: AC-3.3 says a failure after the revert began "SHALL leave them as they were". The changed D4 text names two cases the restore does not keep: an `assume-unchanged` edit and an ignored file at a path the revert re-creates. That exception appears in design.md § Residuals but not in requirements.md § Residuals. requirements.md § Residuals already carries the design's other limits on criteria (the partial clone limit on AC-4.3, the `--offline` limit on AC-4).
Proposed-edit: Add to requirements.md § Residuals: "AC-3.3's restore does not keep a local edit to an `assume-unchanged` entry, or an ignored file at a path the revert re-creates; `status` shows neither (design D4)."

### D1 — D2 names `check_history` as a caller of the guarded reading, but D7 turns `previous` into a tag before `check_history` gets it
Severity: D
Location: design.md § D2 `lock_holds(data)`
Defect: D7 makes `previous` `None` when the document's `release_tag` fails the guarded reading, and only then passes it to `check_history(lock, previous)`. So the call happens in `previous_release()`. `lock_holds` also calls the guarded reading, and the list leaves it out.
Proposed-edit: "`read_lock`, D4 step 5 and `check_history` call it." → "`lock_holds`, `read_lock`, D4 step 5 and `previous_release` (D7) call it."

### D2 — AC-5.1 writes `decide(holds=H)` with `H` unbound there, while D4 binds `H` to a commit id
Severity: D
Location: design.md § Correctness Properties AC-5.1
Defect: The quantifier talks about "holds", but the call uses `H`. D4 and Data flow now use `H` for the id of `HEAD`.
Proposed-edit: "for every holds `S` and every newest tag newer than each tag in `S`, `decide(holds=S)` equals `decide(holds=())`, its other arguments the same."

Verdict: CLEAN (0 A, 0 B)
