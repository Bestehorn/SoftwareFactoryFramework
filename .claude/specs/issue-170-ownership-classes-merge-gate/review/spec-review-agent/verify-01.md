# Spec review — VERIFY delta, iteration verify-01 (issue #170)

Subject: `git diff origin/main...HEAD -- src clients prompts templates test docs` at `a8f6016`, against the approved
`requirements.md` and `design.md`. Q-001 (refuse) is not counted. D1 to D15 are implemented as stated: the code adds
no behaviour beyond the design, no toolchain path is in the diff (UB-5), every test that the Acceptance Criteria
Mapping names exists, and the only removed assertions are the two `test_registration_matcher_is_the_union_of_the_gates_tools`
lines that "Pins that change" replaces with `WebFetch`. DL-027 to DL-035 cover the implementation choices found, except
C2.

### C1 — The `framework_install.py` USAGE says `verify` checks every locked file
Severity: C
Location: `src/payload/scripts/framework_install.py` module docstring, USAGE entry `verify`
Defect: The entry says `verify` "checks every framework file the lock records against its digest". But
`verifying.check_offline` skips each `merged`, `seeded` and `project` path, and `check_release` skips each `project`
path (`OFFLINE_SKIPPED_CLASSES`, `RELEASE_SKIPPED_CLASSES`; design D11, UB-6).
Material-because: The operator text that the VERIFY brief names contradicts the code. An operator who reads a clean
`verify --offline` takes it to cover a hand-edited merged or seeded file.
Proposed-edit: Replace "checks every framework file the lock records against its digest; without --offline it also
checks the lock against its release" with "checks each framework file the lock records against its digest, except a
merged, seeded or project file; without --offline it also checks the lock against its release, except a project file".

### C2 — Comparing sections without their trailing blank lines is a choice no DL records
Severity: C
Location: `src/payload/scripts/framework_installer/structured.py` `SectionFormat.value`, `_closed`; design D4 "A
customised framework entry"
Defect: D4 compares a section with the target's "as text with CR LF read as LF". The code drops the blank lines that
end each section before it compares them, so a copy's framework section that differs from the target's only in
trailing blank lines is not customised. The choice is needed: the union puts a blank line before an appended
section, and that line joins the section before it on the next read. A plain text comparison would therefore name the
file `changed since install` at the following update. Only the module docstring of
`test_framework_installer_structured.py` states this choice. No entry from DL-028 to DL-035 records it.
Material-because: D4 leaves this choice open, and `agent-state-convention.md` §2 rule 4 requires a decision-log entry
for such a choice.
Proposed-edit: Append a DL entry to `decisions/decision-log.md`. Decision: "A `CLAUDE.md` section is compared with
the target's without the blank lines that end it (`structured._closed`). The blank line that D4's union puts before an
appended section therefore does not make the section before it customised at the next update." Evidence:
"`structured.py` `SectionFormat.value`, `_closed`; `test_framework_installer_structured.py` module docstring".

### D1 — The gate's private helper calls lack the design's `noqa` marker
Severity: D
Location: `src/hooks/gate_framework_paths.py` `_reftable_branch` (`lib._git_bytes`) and `branch_of`
(`lib._git_dir_noexec`); design § Existing patterns followed
Defect: The design says that private library helpers are called with `# noqa: SLF001 — library helper`, as
`gate_merge_steward`, `gate_reinject` and `gate_tdd` call them. These two calls carry no marker.
`src/hooks/ruff.toml` does not select SLF, so lint is not affected.
Material-because: Wording and consistency only.
Proposed-edit: Append `  # noqa: SLF001 — library helper` to both call lines.

### D2 — Part 12.1 says the gate reads only the file system
Severity: D
Location: `prompts/setup-claude.txt` Part 12.1, the `gate_framework_paths.py` bullet
Defect: The bullet says the gate "Reads only the file system". For a reftable `HEAD` stub, the gate runs
`git symbolic-ref --quiet HEAD` (`_reftable_branch`, D12), as its own module docstring states.
Material-because: Wording.
Proposed-edit: "Reads only the file system (git only for a reftable `HEAD` stub) and fails open on a lock or HEAD it
cannot read, ...".

CLEAN — READY (0 A, 0 B)
