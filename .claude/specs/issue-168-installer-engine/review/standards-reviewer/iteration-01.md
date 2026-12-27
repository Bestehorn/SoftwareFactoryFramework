# Standards review — iteration 01 (whole artefact)

### B1 — `IsolatedGit` drops the codebase's files-not-pipes rule for a git call that contacts a source
Severity: B
Location: design.md § Git calls (Process); § Decisions D9
Defect: The Process bullet fixes stdin and the timeouts but not where standard output and standard error go. D9 replaces
`framework_update_issue.GitRunner` and names only its stdin limit. So the codebase's rule does not carry over: a git
call that contacts a source writes both streams to a `tempfile.TemporaryFile`, never to pipes. That rule is in
`framework_update_check._run_listing` and in `GitRunner._started`, which the `release_notes` fetch uses, the fetch this
design lists under "Existing patterns followed". Its rationale is `.claude/specs/issue-90-daily-update-check/design.md`
D5 "No pipes".
Material-because: wrong-behaviour — on Windows, `subprocess.run` with pipes kills git at the timeout and then waits
with no bound until every pipe holder closes (CPython `subprocess.run` `except TimeoutExpired`; bpo-43346). Git's
remote helper inherits its standard error and outlives the kill (issue-90 D5). So `FETCH_TIMEOUT_SECONDS` does not
bound a stalled fetch in `install`, `plan`, `apply` or `verify`, which contradicts "Each call is bounded". The
end-to-end check fetches from a file URL and starts no remote helper, so it cannot catch this. Also
unmaintainable-by-rule `design-principles.md` (rule 4, established patterns).
Proposed-edit: in § Git calls, Process, after "Stdin is `DEVNULL`, or the batch names for `cat-file --batch`.", insert:
"Standard output and standard error each go to a `tempfile.TemporaryFile`, which is read from its start (`seek(0)`)
after the call and is never a pipe, as `framework_update_check._run_listing` and `framework_update_issue.GitRunner`
run them (issue-90 design D5, "No pipes")." In D9's `GitRunner` bullet, append: "`IsolatedGit` keeps its file-backed
output streams."

### C1 — "One module per engine module" is not what the test list holds
Severity: C
Location: design.md § Testing Strategy (Unit and component)
Defect: `test_framework_installer_cache.py` names no engine module, because `CacheGit` lives in `git.py`. `cli.py` and
`errors.py` have no test module. `.claude/rules/testing.md` rule 3 pairs each test module with its source module.
Proposed-edit: replace "one module per engine module:" with "one module per engine module, with
`test_framework_installer_cache.py` covering `git.CacheGit` and `test_framework_installer_commands.py` covering `cli`
as well:".

### C2 — Two current-state measurements in the design
Severity: C
Location: design.md § Decisions D11 (second bullet); § Security Considerations (Links in a release)
Defect: "None of the blobs under … at the current HEAD holds one (`git grep -I -l -P '\r$' HEAD` exits 1)" and "None
exists today: every entry under `clients/`, `src/` and `templates/` is `100644`" are measurements that a later commit
invalidates. `proportionality.md` ("Specs state behaviour, not measurements") puts measurements in evidence. Both
statements hold at fecdaf5: the grep exits 1, and all 410 entries under `clients/`, `src/`, `templates/` and
`prompts/` are `100644`.
Proposed-edit: delete both sentences. The refusals they support (CR LF blob, `120000`/`160000`) stand without them.

### C3 — The CI-job test does not name the existing workflow reader
Severity: C
Location: design.md § Testing Strategy (The CI job), `test/test_framework_install_ci_job.py`
Defect: `ci.yml` is parsed by `test/test_forge_suite_layout.py` `WorkflowReader` / `read_workflow`, and
`test/test_forge_gitlab_layout.py` reuses that module's helpers (`layout.job_named`, `needs_of`, `run_commands`).
PyYAML is not a dev dependency. The design does not say that the new test reuses those helpers, so it leaves room for
a second reader (`design-principles.md` rule 2).
Proposed-edit: append to the sentence about `test/test_framework_install_ci_job.py`: "through
`test_forge_suite_layout`'s `read_workflow`, `job_named`, `needs_of` and `run_commands`, as
`test_forge_gitlab_layout.py` does."

### C4 — D8 cites `framework_update_issue` constants that D9's reuse list omits
Severity: C
Location: design.md § Decisions D8 (Release check); § D9
Defect: D8 cites `framework_update_issue.ANCESTOR_YES` / `ANCESTOR_NO`, but D9's list of reused parts names only
`framework_update_check` and `framework_settings`. The design leaves open whether the engine imports
`framework_update_issue`.
Proposed-edit: in D8, replace "(AC-4.2; `framework_update_issue.ANCESTOR_YES` / `ANCESTOR_NO`)" with "(AC-4.2; exit 0
and 1, the values of `framework_update_issue.ANCESTOR_YES` / `ANCESTOR_NO`, which the engine defines in
`framework_installer.git`)", or add `framework_update_issue` with those two names to D9's reused parts.

### C5 — Residual: two `cat-file --batch` parsers ship
Severity: C
Location: design.md § Decisions D9; decision-log DL-006
Defect: After this change the shipped scripts hold two parsers of one git protocol. One is
`framework_settings._next_answer`, which keeps the space-splitting defect R2 §2 records. The other is the engine's
`parse_batch`. Moving `framework_settings` to one parser is outside the ask, so it belongs in `## Residuals`, routed to
a findings-ledger row (`issue-filing-discipline.md` branch 4).
Proposed-edit: add to design.md § Residuals: "`framework_settings._next_answer` keeps its space-splitting header read;
the engine ships its own `parse_batch` (D9). One parser for both is a ledger row."

NOT-CLEAN (0 A, 1 B)
