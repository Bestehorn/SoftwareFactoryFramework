# Tasks review — standards lane — iteration 01

Subject: `tasks.md` at worktree HEAD 4d7d00d, against `design.md` (approved iteration 03) and `requirements.md`.

## Determinations asked for

- **`.github/workflows/release.yml` (T8) may be written by this issue.** Three sources define the toolchain as the
  manifest's list: root `CLAUDE.md` § This project ("The TOOLCHAIN is every file listed in `config/toolchain.json`"),
  the first sentence of `project-specific.md` rule 1 ("listed in `config/toolchain.json`"), and the manifest itself.
  `config/toolchain.json` `files` names no `.github/workflows/` path, and its `not_installed` entry `templates/ci/*`
  reads ".github/workflows/ci.yml is the project's own". The `.github/workflows/` cell of `project-specific.md`'s
  table contradicts this. That contradiction is already the open findings-ledger row "workflow ownership docs"
  (`docs/findings-ledger.md`) and a `requirements.md` § Residuals line, so it is not raised again here. The gate
  would not refuse the edit: `.claude/hooks/gate_toolchain_paths.py` `run` blocks only when
  `files.get(relative)` is not None and otherwise returns `lib.allow()`. `test/test_toolchain_integrity.py`
  parametrizes only over `MANIFEST["files"]`. Issue commits outside any `framework-update-*` branch have edited
  `ci.yml` before (6ef2a00, d88fe12, a5fb869, 60fb688). `templates/ci/` would be the wrong home:
  `file-organization.md` says `templates/` holds files "shipped verbatim", and this workflow must not ship.
- **`scripts/framework_release.py` (T6) is a repository tool, not toolchain.** `file-organization.md` describes
  `scripts/` as holding "this repository's own tools and the installed toolchain scripts", and `project-specific.md`
  rule 4 says the same. The precedent is `scripts/toolchain_manifest.py`, whose docstring reads "A repository tool,
  like scripts/api_reference/: it is never listed under `files`". The manifest does not list the file, so the gate
  and the integrity test leave it alone. Nothing in `prompts/update.txt` step 4/5 touches it: its `remove` applies
  only to paths the lock records. Its test is `test/test_framework_release.py`, which follows the
  `test/test_toolchain_manifest.py` precedent.
- **Test placement (`testing.md`) conforms.**
  - T1 is in `src/payload/test/`, beside the shipped script it tests.
  - T4 and T7 are in `test/`, the suite for this repository's own tools and workflows. T7 follows the
    `test/test_framework_install_ci_job.py` `_layout` precedent.
  - T5 is in `test/forge/`: `pytest.ini` collects `forge_*.py`, and T5 provisions an ephemeral repository as
    `forge_merge_steward.py` does (rule 5).
  - Every test file and symbol that a capture or task names exists in the worktree.
- **The ledger rows (T10) conform.** T10 writes them with `python scripts/memory_compile.py ledger add --subject
  --finding --evidence --why`, which matches the tool's `--help` and `issue-filing-discipline.md`, and commits them
  before the push. `docs/findings-ledger.md` has no existing row for any of the three subjects.
- **The pushes conform.** Each wave makes one commit, and T10 is the only step that pushes ("push once").
- **The size conforms.** `tasks.md` is 13,014 bytes (`wc -c`), under the M cap of 15,000. It carries no line
  numbers, byte counts or durations.
- **The Files of every task are permitted.** None is a `files` key of `config/toolchain.json`. Within each wave the
  tasks own disjoint files, and the declared operations T6 relies on exist in the product registry
  (`actions/list-workflow-runs`, `repos/list-releases`, `repos/create-release`, `call.py` `--raw-field-file`).

## Findings

### B1 — UB-1 is in no TEST task's `Validates:`
Severity: B
Location: tasks.md § Wave 1 T1; § Coverage, row UB-1
Defect: UB-1 appears only in the Validates of T10 (VERIFY) and in the Coverage table. The phase rule requires
every unchanged-behaviour clause to appear in at least one TEST task's `Validates:`.
Material-because: unmaintainable-by-rule `.claude/specs/_workflow/phases/spec-phase-tasks.md` § Rules,
"Traceability". It reads: "Every acceptance criterion and every unchanged-behaviour clause appears in at least one
TEST task's `Validates:`".
Proposed-edit: in T1, replace "every other row unedited (UB-2, UB-4)." with "every other row unedited (UB-2, UB-4);
`src/payload/test/test_framework_update_check.py` and `src/payload/test/test_framework_update_check_e2e.py` not
edited, run in this wave's green (UB-1)." Then replace T1's "Validates: AC-3.2, AC-3.4, AC-4.1, AC-4.2, UB-2, UB-3,
UB-4" with "Validates: AC-3.2, AC-3.4, AC-4.1, AC-4.2, UB-1, UB-2, UB-3, UB-4". Finally, replace the Coverage row
"| UB-1 | `test_framework_update_check.py`, `test_framework_update_check_e2e.py` unedited in wave 1's green; T3; T10 |"
with "| UB-1 | T1 (`test_framework_update_check.py`, `test_framework_update_check_e2e.py` unedited in wave 1's green);
T3; T10 |".

### C1 — T9 validates no criterion, which the phase rule says gets a task deleted
Severity: C
Location: tasks.md § Wave 3 T9
Defect: `spec-phase-tasks.md` says "A task that validates nothing is deleted". T9 says "no criterion of its own",
but other sources require it: `post-activity.md` item 3 (docs and the map), the requirements' Scope ("the release
procedure") and design § D11. The text should name the rule that keeps it, so that nobody deletes it under the
traceability rule.
Proposed-edit: replace "Validates: no criterion of its own (§ D11); the wave's green map readers and
`test/test_layout.py`" with "Validates: no criterion (§ D11); kept by `post-activity.md` item 3 and the
requirements' Scope, 'the release procedure'; checked by the wave's green map readers and `test/test_layout.py`".

### C2 — T10's diff check leaves out T10's own file
Severity: C
Location: tasks.md § Close T10
Defect: the check says "`git diff origin/main --stat` names only the files of T1 to T9 and this spec directory".
T10 also commits `docs/findings-ledger.md` before the push. A diff taken after that commit fails the check as
written.
Proposed-edit: replace "names only the files of T1 to T9 and this spec directory" with "names only the files of
T1 to T10 and this spec directory".

Verdict: NOT-READY
A=0 B=1 C=2 D=0
