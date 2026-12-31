# spec-review-agent - design review, iteration 01 (issue #170)

### A1 - D10's lock breaks D1's rules for an owned or a dropped structured path
Severity: A
Location: design.md § D10 `apply` (`classes`, `framework_entries`, `left_to_merge`); § D4 "Paths judged"
Defect: D10 classes a structured path only "for each judged structured path", but D4 never judges a `project` path while D9/D10 keep its reason and its `framework_entries` record; and a judged path the target no longer carries gets class `structured` with no `framework_entries` record. Both break D1's rules ("every `reasons` key has the class `project`"; a `framework_entries` key's "class is `structured` or `project`"; "every `classes` key is a `files` key or a `framework_entries` key").
Evidence: `commands.py` `UpdatePlan.writes` renders `self.new_lock()` through `render_lock`, which raises on `_lock_problems` before `apply_changes`.
Material-because: wrong-behaviour: every `apply` after `own CLAUDE.md`, or to a release that drops a structured target, exits with the error status; AC-1.2 is contradicted.
Proposed-edit: D10 `classes`: "... `structured` for each judged structured path the target carries; `project`, with its reason and its unchanged `framework_entries` record, for each structured path the replaced lock records as `project`; no record for a judged path the target does not carry". `left_to_merge`: "the structured paths named so that the new lock records".

### B1 - AC-7.3 contradicts AC-5.1 and AC-5.2
Severity: B
Location: requirements.md § AC-7.3, AC-5.1, AC-5.2; design.md § D5 "Precedence" (DL-015)
Defect: AC-7.3 is unconditional, while AC-5.1 names a present seeded file "in no category, whatever the file's content and whatever the target release holds" and AC-5.2 names no project file. D5 sides with AC-5.1/5.2 for those, but for a MISSING seeded file with an unapplied overlay its step 3 gives `changed since install` against AC-5.1's "SHALL name a seeded file `add` when no file is at its path"; that `add` also has nothing to write when the target does not install the file (D5 table: "else unnamed").
Material-because: AC-5.1, AC-5.2 and AC-7.3 cannot all hold; `test_category_table_per_class` restates D5, not the requirements.
Proposed-edit: AC-7.3: "IF an overlay does not apply to the content of a path that is neither `project` nor a seeded path with a file at it, THEN ...". AC-5.1: "`plan` SHALL name a seeded file `add` when no file is at its path, the target release installs it and AC-7.3 does not apply."

### B2 - `status` does not refuse what AC-1.5 says every verb refuses
Severity: B
Location: requirements.md § AC-1.5; design.md § D1 "Reading"
Defect: AC-1.5: "every verb that reads the lock SHALL refuse"; D1: "`read_lock_listing` (`status`) reads none of them", so `status`, which reads the lock (#168 AC-7.2), exits 0 on an unknown class; the only AC-1.5 test runs through `verify`.
Material-because: AC-1.5 contradicted and untested for `status`.
Proposed-edit: AC-1.5: "... THEN `plan`, `apply`, `verify` and `own` SHALL refuse the lock with the error status, as `lock.read_lock` refuses a malformed lock."

### B3 - Twelve Kiro descriptors have no `preToolUse` list for D13 to extend
Severity: B
Location: design.md § D13 "Kiro"; requirements.md § AC-8.1
Defect: D13 adds the `fs_write` entry to "Each `clients/kiro/agents/*.json` `hooks.preToolUse` list ... beside the `execute_bash` entry", but only 8 of the 20 descriptors hold one: `spec-author.json`, `code-merge-reviewer.json` and `test-architect.json` carry `"hooks": {}` with `"write"` in `tools`.
Material-because: AC-8.1 ("Each ... descriptor SHALL run its `preToolUse` hook for Kiro's write tools") is unmet as designed, and `test_every_descriptor_runs_pre_tool_use_for_fs_write` fails against D13.
Proposed-edit: D13: "Each `clients/kiro/agents/*.json` gains, in `hooks.preToolUse` (created where `hooks` holds none), the entry `{"command": kiro_command("preToolUse"), "matcher": "fs_write"}`; a descriptor with an `execute_bash` entry keeps it beside the new one."

### B4 - SectionFormat overwrites a project's tailored framework sections of CLAUDE.md
Severity: B
Location: design.md § D4 `SectionFormat`, union step 1; § Residuals "An edited framework section of `CLAUDE.md` ..."
Defect: identity by heading makes the target's `## Always` and `## Fleet conventions` replace the project's at every `apply`, and D14 forbids the hand merge. Projects tailor these sections: this repository's `CLAUDE.md` `## Always` lacks the Part 8.1 template's "profile and region passed explicitly" and its `use-doc-mcp-servers.md` line, the same AWS tailoring DL-011 keeps out of settings. Part 8.1 today: "MERGE (add missing sections; keep the project's content)".
Material-because: regression and data loss of project text, against the ask's Goal "An update must keep a project's customisations".
Proposed-edit: D4 SectionFormat: "Where the copy and the target hold one heading with different section text, the section is not rewritten: `plan` names `CLAUDE.md` `changed since install`, and `apply` leaves it as it was and lists it in `left_to_merge`, for the update run's merge (D14)". Delete "An edited framework section of `CLAUDE.md`, or" from the Residual.

### B5 - UB-2's engine half has no test
Severity: B
Location: design.md § Acceptance Criteria Mapping, row UB-2
Defect: the row cites "existing installer suites", but no `src/payload/test/test_framework_installer_*.py` or `test/e2e_installer/` test holds `hooks.config.json`, a `gate_*.py` or a project gate (grep: no match).
Material-because: unchanged behaviour UB-2 (the ask's UB-2) is not protected.
Proposed-edit: UB-2 row: "`…commands.py::test_project_gates_and_hooks_config_survive`: a `.claude/hooks/gate_local.py` and `.claude/hooks/hooks.config.json` byte-equal after `install`, `plan` and `apply`; `::test_allows_every_other_call` (project gate)". Add the test to Testing Strategy.

### C1 - D6's base-mismatch conflict is in neither AC-3.2 nor AC-3.3
Severity: C
Location: design.md § D6 "A base that is not the recorded one"; requirements.md § AC-3.3
Proposed-edit: AC-3.3: "IF the merge of AC-3.2 has a conflict, or the base's digest is not the path's recorded digest, THEN ...".

### C2 - AC-4.2 "nothing otherwise" vs D4's unparsable copy
Severity: C
Location: requirements.md § AC-4.2; design.md § D4 "`merge` or nothing"
Proposed-edit: AC-4.2 append: "A copy its format cannot parse is named `changed since install`."

### C3 - D1's older-engine claim fails for a structured path in `left_to_merge`
Severity: C
Location: design.md § D1 "No format bump"
Defect: today's `lock._lock_problems` refuses a `left_to_merge` path that is no `files` key, so an older engine refuses such a lock.
Proposed-edit: add to the sentence: "except a lock whose `left_to_merge` holds a structured path, which it refuses".

### C4 - D14's new sentence meets the memory compile
Severity: C
Location: design.md § D14
Defect: "A path `apply` merged is not merged by hand" meets `prompts/update.txt` "## The memory compile" item 2 (`CLAUDE.md` rewritten) and item 6 (the `hooks` block of `.claude/settings.json` replaced).
Proposed-edit: append to D14's text: "The memory compile's items 2 and 6 still apply to `CLAUDE.md` and to the `hooks` block of `.claude/settings.json`."

### C5 - AC-4.3 covers an owned structured file
Severity: C
Location: requirements.md § AC-4.3
Defect: the glossary defines a structured file by path; D9/D10 keep an owned one's old record.
Proposed-edit: "for each structured file whose class is `structured`".

### D1 - Positional calls in the design text
Severity: D
Location: design.md § D12 `lib._git([...], root)`; § D3 `read_target(cache, tag, trees, groups)`
Proposed-edit: `lib._git(args=[...], cwd=root)`; `read_target(cache=..., tag=..., trees=..., groups=...)` (coding-standards rule 4).

Verdict: NOT-READY - NOT-CLEAN (1 A, 5 B). A+B = 6
