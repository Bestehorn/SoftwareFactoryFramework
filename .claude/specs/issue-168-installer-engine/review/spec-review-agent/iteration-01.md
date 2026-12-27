# spec-review-agent — design review iteration 01 (issue #168)

### A1 — Step 2's "already current" stop never fires for a project whose lock lists a left-to-merge path
Severity: A
Location: design.md § Decisions D14 (the `prompts/update.txt` step 2 sentence)
Defect: D14 defines "no delta" as "step 4's `plan` names no path", but at the installed tag `plan` names every left-to-merge path `changed since install` (AC-4.5: the merged file differs from the target digest AC-5.2 recorded), so a project with one merged customisation is never current.
Material-because: wrong-behaviour — `clients/claude/agents/issue-work-orchestrator.md` and its Kiro twin, `## UPDATE` item 7, treat step 2's stop for `<tag>` as returned work (a fix PR or `reverify`; under `verification: session` RESOLVE closes N); with this sentence that run re-applies the same release instead, opens a PR whose only change is the marker date, and the returned defect is never worked; a hand run at the installed release opens the same PR.
Proposed-edit: replace the step 2 sentence with "On a project with a lock (`config/framework-lock.json`), no delta means that step 4's `plan` names no path other than a `changed since install` path that the lock lists as left to the update run's merge, and that the inventory of the assets the lock does not record finds none."

### B1 — The shipped layout's `kiro` and `shared` rows are compared with nothing the setup prompts install
Severity: B
Location: design.md § Testing Strategy "Shipped layout"; § Acceptance Criteria Mapping AC-1.1
Defect: `test/test_framework_install_layout.py` compares only the `claude` rows with `LAYOUT`, the `kiro` rewrite with setup-kiro `### 8A.1` and the `MIGRATION.md` exclusion; the `kiro` rows' source → target pairs and the `shared` rows are checked only for resolving against `git ls-files`, and every AC-1.1 test runs on the fixture `layout.json`.
Material-because: AC-1.1 (the Kiro layout where `.kiro/` is present, and the shared files) is not tested for the layout that ships: a wrong target in any `kiro` or `shared` row that the end-to-end release commits do not touch passes every listed test.
Proposed-edit: in "Shipped layout", replace "checks four things" with "checks six things" and add two bullets: "its `kiro` rows map `clients/kiro/agents/` → `.kiro/agents/`, `clients/kiro/prompts/` → `.kiro/prompts/`, `src/hooks/` → `.kiro/hooks-bin/` and the `clients/common/` phases and docs to the targets setup-kiro `### 8A.1`, `### 8A.2` and `### 8A.5` copy them to;" and "each `shared` row's target is the install path `LAYOUT` gives its source."

### C1 — D14's step 7 sentence says `apply` wrote the toolchain manifest
Severity: C
Location: design.md § D14 (step 7 sentence)
Defect: placed after "A project that keeps a toolchain manifest regenerates it …", the words "does not write it here: `apply` wrote it in step 5" take the toolchain manifest as their antecedent, which D1 says the engine never writes.
Proposed-edit: "A project with a lock does not write the lock here: `apply` wrote `config/framework-lock.json` and `config/framework-lock.sha256` in step 5, and they are committed no later than the marker."

### C2 — D5's "no two rows give one target" refuses D6's own table
Severity: C
Location: design.md § D5 (the validity list)
Defect: read against the row field `target`, the rule refuses D6, whose `clients/claude/docs/` and `clients/common/docs/` rows both target `.claude/docs/` (as `LAYOUT` does); Data flow step 2 ("a target named twice") means a file-level collision.
Proposed-edit: replace the bullet with "no two rows map a blob to one install path;".

### C3 — AC-10.1 gives a completed `verify` that finds drift the success status
Severity: C
Location: requirements.md § Requirement 10 AC-10.1
Defect: "Each verb SHALL exit with the success status when it completes" contradicts AC-6.1 and AC-10.2, under which a completed `verify` that finds drift exits with the drift status.
Proposed-edit: "Each verb SHALL exit with the success status when it completes, and `verify` with the status AC-6.1 and AC-10.2 give its result. It SHALL exit with a non-zero status and print the reason when it refuses or meets an error."

### C4 — AC-11.5's "write only inside its temporary directory" is broader than the run can keep
Severity: C
Location: requirements.md § Requirement 11 AC-11.5; design.md § Testing Strategy, End-to-end "Install" and "Repository check"
Defect: `install` runs from this checkout's `src/payload/scripts/framework_install.py`, so the interpreter writes `__pycache__/` beside it, outside the temporary directory; the design's oracle checks `.claude .kiro config` only.
Proposed-edit: AC-11.5 second sentence: "It SHALL create every repository and project inside its temporary directory, and SHALL leave this repository's `.claude/`, `.kiro/` and `config/` unchanged."

### C5 — Residual: an update at the installed tag turns drift into a left-to-merge path
Severity: C
Location: requirements.md § Residuals, first bullet
Defect: at the installed tag a hand-edited path the lock does not list differs, so `plan` names it `changed since install` (AC-4.5), `apply` lists it as left to merge (AC-5.2), and `verify --offline` then passes on it (AC-6.1); closing this needs a mechanism outside the ask.
Proposed-edit: append to the first residual: "An update run at the installed release moves such a drifted path into that list."

### D1 — D10 names the wrong logging precedent
Severity: D
Location: design.md § D10; § Existing patterns followed
Defect: `framework_update_check.main` configures no logging; the module's `if __name__ == "__main__":` block calls `logging.basicConfig(level=logging.INFO, format="%(message)s")`.
Proposed-edit: "which the entry script configures as the `__main__` block of `framework_update_check.py` does".

### D2 — D13's templates sentence overstates
Severity: D
Location: design.md § D13 (last sentence)
Defect: `github-deploy.yml.template` names `run_checks.py --group e2e` and `github-merge-steward.yml.template` names `pull_request`, both in comments.
Proposed-edit: "No `templates/ci/` template runs on a pull or merge request: they hold the deploy, the merge steward and its wake-up job."

### D3 — `apply`'s check order differs from D8's
Severity: D
Location: design.md § Data flow `apply` step 1; § D8 "Order"
Defect: D8 runs the branch and clean-tree checks before the cache; `apply` step 1 runs `plan`'s checks, the cache included, first.
Proposed-edit: "It runs `plan`'s git-free checks, then D2's branch check and `status --porcelain` (AC-5.3), then the cache checks, all before any write (D8 "Order")."

NOT-CLEAN (1 A, 1 B)
