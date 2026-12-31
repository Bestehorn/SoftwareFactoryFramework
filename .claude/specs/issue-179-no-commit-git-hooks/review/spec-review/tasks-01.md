# Tasks review — iteration 01 (spec-review lane), issue 179

Reviewed: `tasks.md` at 46e3b2a against `requirements.md`, `design.md` (with the delta ca96f45..46e3b2a) and the code.

Verdict: READY — 0 A, 0 B, 5 C, 1 D.

Checked with no finding: C1 to C3 own T-11, C4 and C5 T-5, the gate T-6, C6 T-7, C7 T-12, the e2e T-10 and T-14,
the docs and ledger rows T-13; every AC and UB id is in a task's `Validates`; each wave's files are disjoint and each
task reads only its own wave's pair or earlier waves; T-11 alone owns both templates (byte-identical today, `cmp`);
the seven T-13 rows are design § Residuals' first bullet, and the `-c` scope row exists in `docs/findings-ledger.md`;
`tasks.md` holds no line number, duration or byte count and is under its cap. Both design edits are correct: the
iteration-03 revision (870673d) changed the glossary's chained directory, and from `<common>` the program's
`git rev-parse --git-common-dir` prints `.`, which `git_path` joins to the working directory, so `chained_directory`
joins `.husky/_` to `<common>`.

### C1 — The `<common>` row's chained stub cannot read a top there
Severity: C
Location: tasks.md § Wave 2 T-8 (design § Correctness Properties AC-2.1, § Testing Strategy "chained stub")
Defect: The chained stub logs "the top that `git rev-parse --show-toplevel` prints", and in a git directory that
command fails (`fatal: this operation must be run in a work tree`, exit 128, git 2.53.0.windows.1, run in this
clone's `.git`); a stub that needs the top writes no log, and the row's "the stub at `<common>/.husky/_/commit-msg`
logs" fails for a reason of the fixture, not of the code under test.
Material-because: risk: a red or green capture that fails on the fixture.
Proposed-edit: in T-8, "with the row that starts the `commit-msg` mirror copy from `<common>`," becomes "with the row
that starts the `commit-msg` mirror copy from `<common>`, whose chained stub logs an empty top where
`git rev-parse --show-toplevel` fails,".

### C2 — A ledger finding holds `$GIT_DIR`, which the shell expands
Severity: C
Location: tasks.md § Wave 3 T-13, the `no-commit received push` row
Defect: T-13's command template double-quotes its arguments, and in the Git Bash shell a double-quoted `$GIT_DIR`
expands to the empty string, so the row is written as "chain a relative value from , but …"; single quotes are no
remedy, because the same finding holds an apostrophe ("push's"). `scripts/memory_compile.py` `ledger add` takes the
text only as `--finding` (its parser has no file channel), and `ledger_add` writes the cell as given.
Material-because: risk: a wrong ledger row committed with the change.
Proposed-edit: in that row, "chain a relative value from $GIT_DIR" becomes "chain a relative value from the git
directory (GIT_DIR)".

### C3 — T-14's merge condition names a subset of the run's jobs
Severity: C
Location: tasks.md § Final T-14
Defect: "Both green, with the `lint`, `types` and `security` legs, is the merge condition" leaves out the `forge`,
`forge-gitlab` and `e2e` jobs, which `.github/workflows/ci.yml` job `report` requires
(`needs: [verify, forge, forge-gitlab, installer-e2e, e2e]`, each non-success sets its status to 1);
`remote-ci-must-pass.md` makes the run's successful terminal state the condition.
Material-because: risk: a merge on a red run read as green.
Proposed-edit: that sentence becomes "The run's `report` job green, every job included, is the merge condition; the
`installer-e2e` job on both runners is the end-to-end verdict and the `verify` job's `tests` leg the whole-suite
verdict."

### C4 — Wave 1's runs leave out a consumer T-1 names
Severity: C
Location: tasks.md § Notes, first bullet; § Wave 1 T-1
Defect: T-1 says that `test/e2e_installer/e2e_git_hooks.py` stays green with the changed helper (it reads
`recorded_calls`), but wave 1's red and green runs name only `test/test_git_hooks.py` and
`test/test_framework_root_agreement.py` for T-1, so that module first runs in wave 2, after wave 1's commit.
Material-because: risk: a consumer regression committed one wave before it is seen.
Proposed-edit: in the first Notes bullet, "`test/test_framework_root_agreement.py` (for T-1)" becomes
"`test/test_framework_root_agreement.py`, `test/e2e_installer/e2e_git_hooks.py` (for T-1)".

### C5 — The README's checks table contradicts the no-commit hooks
Severity: C
Location: tasks.md § Wave 3 T-13 (`templates/README.md` § "Where checks run (the contract these templates
implement)")
Defect: That table says the `pre-commit` hook runs ruff, ruff-format, bandit and the secret scan, and that the suite
runs at the push only under the CI-outage marker ("the exception"); after this change a no-commit commit runs no
framework check and every no-commit push runs the full checks, and T-13 names only the `scripts/setup_hooks.py` row
and the "Git hooks pattern" paragraph. The other git-hooks texts grep finds under `docs/` (outside `reports/` and
`archive/`) stay true: the framework-root bullet of `docs/forLLMConsumption.md`, and its how-to-run line, which
describes this repository's installed toolchain (`config/toolchain.json` still installs `scripts/setup-hooks.sh`).
Material-because: risk: a doc that contradicts the shipped behaviour (`post-activity.md` item 4).
Proposed-edit: T-13's `templates/README.md` sentence gains "; the sentence below the 'Where checks run' table says
that its rows are the committed install's and that the no-commit hooks are the 'Git hooks pattern' paragraph's".

### D1 — T-8 does not say where AC-2.6's install-mode cases come from
Severity: D
Location: tasks.md § Wave 2 T-8 (design § Correctness Properties AC-2.6)
Defect: The design's "#209's `MALFORMED_RECORDS`" is a constant of `src/payload/test/test_setup_hooks.py`, T-2's file;
`test/test_git_hooks.py` defines no such list.
Material-because: wording.
Proposed-edit: in T-8, "AC-2.2 to AC-2.8 (" becomes "AC-2.2 to AC-2.8 (AC-2.6's install-mode cases copied as its own
literals from `src/payload/test/test_setup_hooks.py` `MALFORMED_RECORDS`; ".

CLEAN
