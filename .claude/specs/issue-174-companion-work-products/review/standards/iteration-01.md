# Standards review — issue #174 design, iteration 01

Lens: `.claude/rules/`, `CLAUDE.md`, `docs/ProjectDesign.md`, the conventions of `install_mode.py`,
`framework_settings.py`, `framework_update_check.py`, the spec gates and the setup prompt. Every component the design
edits is a product path; none is listed in `config/toolchain.json` `files`. Shipped code stays standard library and
Python 3.9 (`suite_semaphore` is shipped Always and already imported by `framework_update_check`); Hypothesis is a
declared dev dependency already used by `src/payload/test/`.

### B-01 — `companion commit` fetches without `--no-auto-gc`
Severity: B
Location: design.md § D7 step 6 (reused by § D6 step 6)
Defect: The fetch is stated as `git -C P fetch origin`, while `keep-git-clean.md` § Concurrency-safe maintenance
requires `--no-auto-gc` on every fetch and every fetch the product ships carries it (`framework_installer/git.py`
`FETCH_OPTIONS`, `framework_update_issue.py` `NO_AUTO_GC`, the `merge_steward.py` fetches); the companion clone D10
makes with `git clone` also never receives the rule's `gc.auto 0` configuration, so the flag is its only guard.
Material-because: unmaintainable-by-rule `keep-git-clean.md` — the agents' only fetch of the companion runs through
this command, so an agent obeying the rule cannot.
Proposed-edit: in D7 step 6 replace "`git -C P fetch origin`" with "`git -C P fetch --no-auto-gc origin`".

### C-01 — D3's record text uses a literal member and a positional argument
Severity: C
Location: design.md § D3
Defect: "`json.dumps({"root": root.as_posix()})`" spells the member as a literal and passes `obj` positionally;
`framework_settings` already holds `ROOT_MEMBER` and calls `json.dumps(obj=...)` (`_json_text`), and
`coding-standards.md` rules 1 and 4 bind the code written from this text.
Proposed-edit: "`json.dumps(obj={ROOT_MEMBER: root.as_posix()})`".

### C-02 — D6 step 2 judges with a function that writes
Severity: C
Location: design.md § D3, § D6 step 2
Defect: Step 2 refuses where "the record text for `P` fails `write_root_record`'s judgement", writing nothing, but D3
exposes only `write_root_record`, so `install_mode` would have to call `framework_settings._record_value` and
`_is_usable_root`; no script under `src/payload/scripts/` calls another module's private name (grep for
`framework_settings._` and `framework_update_check._` outside the tests: none).
Proposed-edit: D3: "`write_root_record` first calls the public `refuse_root(*, root: Path) -> None`, which raises
`FrameworkRootError` naming the path where the text would not read back as a usable root; D6 step 2 calls it."

### C-03 — The commit message reaches git unnormalised
Severity: C
Location: design.md § D5 (`--message-file`), § D6 step 5, § D7 step 6
Defect: D5 reads the file as UTF-8 and drops a byte-order mark and one final line end
(`clients/common/docs/wrapper-text.md`), but D7 step 6 hands the file itself to `git commit -F <message file>`; D6
step 5's generated message names `-F <message>` with no file it may write (`file-organization.md` rule 4).
Proposed-edit: D6 step 5 and D7 step 6: "`git -C P commit -F - -- <paths>`, the message on standard input (D5's
normalised text; for the bind, `Hold the work products of <target>`)".

### C-04 — A relative `--path` is resolved, yet a test expects its refusal
Severity: C
Location: design.md § D6 step 2; § Testing strategy, bind refusals row
Defect: Step 2 sets `P = Path(--path).resolve()`, which makes a relative path absolute, while the refusals row
expects "a relative path" to exit 1, as D2's "accepts any absolute path" implies.
Proposed-edit: open D6 step 2 with "A `--path` that is not absolute is refused; then `P = Path(--path).resolve()`."

### C-05 — Exits 3 and 10 have no stated error classes
Severity: C
Location: design.md § D5 (exit statuses), § Error handling
Defect: `install_mode` signals every refusal through an `InstallModeError` subclass carrying `details`
(`coding-standards.md` rules 5 and 6) and `main` maps them all to exit 1; the design names `EXIT_NOT_PUSHED` and
`EXIT_NOT_BOUND` but neither the classes nor how `main` tells them apart.
Proposed-edit: D5 gains "Refusals raise subclasses of `InstallModeError` with `details`; the not-bound refusal of
`show` maps to `EXIT_NOT_BOUND`; a failed merge or push is carried as the command's result and maps to
`EXIT_NOT_PUSHED`."

### C-06 — Documentation to update misses texts this change makes stale
Severity: C
Location: design.md § Documentation to update
Defect: the `scripts/install_mode.py` entry of `templates/README.md` "Shipped Python" ("the setup prompt's Rules 6 and
8") and of the setup prompt's "Shipped Python" list ("Rules 6 and 8") name neither the companion commands nor Rule
9, and the module docstring's "it imports the first two from its own directory" is wrong once D5 imports
`suite_semaphore` (`post-activity.md` item 4).
Proposed-edit: add "- `templates/README.md` and `prompts/setup-claude.txt` "Shipped Python": the
`scripts/install_mode.py` entry names the companion commands and Rule 9, its cell still starting "Always".
`install_mode.py` docstring: the import sentence names `suite_semaphore`."

### C-07 — DL-013 cites headings the spec does not have
Severity: C
Location: decisions/decision-log.md § DL-013 (Evidence)
Defect: it cites "requirements.md § Acceptance criteria" and "design.md § Files"; the headings are
`## Requirements` and `## Components`.
Proposed-edit: the orchestrator appends a superseding entry citing "requirements.md § Requirements; design.md §
Components" (append-only, `agent-state-convention.md` §2 rule 1).

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
