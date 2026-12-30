# spec-review-agent - design review, iteration 02 (delta, issue #170)

## Closure of iteration 01

| ID | Status | Revised text |
|---|---|---|
| A1 | CLOSED | D10 `classes`: "`structured` for each judged structured path the target carries; `project` for each structured path the replaced lock records as `project`. A judged path the target does not carry gets no record"; `framework_entries`: "... and the unchanged record of each owned structured path"; `left_to_merge`: "the structured paths named so that the new lock records". Every D1 rule now holds for an owned or a dropped structured path. Tested by `test_apply_keeps_project_class_and_reason` ("`CLAUDE.md` its `framework_entries` record, and `apply` exits 0") and `test_apply_unions_structured_files` ("leaves no record"). |
| B1 | CLOSED | AC-7.3: "a path that is neither a project file nor a seeded file with a file at its path"; AC-5.1: "`add` when no file is at its path, the target release installs it, and AC-7.3 does not apply". These agree with D5's precedence steps 1 to 3 and with its `seeded` row. |
| B2 | CLOSED | AC-1.5: "`plan`, `apply`, `verify` and `own` SHALL refuse"; D1 "Reading" names the same four; `test_read_lock_refuses_unknown_class_or_kind`: "exit 1 through `plan`, `apply`, `verify` and `own`". |
| B3 | CLOSED | D13: "gains, in `hooks.preToolUse` (created where `hooks` holds none), the entry ...". Grep of `clients/kiro/agents/`: the 12 descriptors without `preToolUse` all hold `"hooks": {}`, and the other 8 all hold a `preToolUse` list. |
| B4 | CLOSED | D4 "A customised framework entry (AC-4.2)": the file is named `changed since install` and `apply` "leaves it as it was and records it in `left_to_merge`". The Residual no longer says that an edited framework section is overwritten. **Author's flag:** the new AC-4.2 condition stays inside the ask. It adds no category, verb, record or mechanism. It reuses `changed since install` and `left_to_merge`, and it reduces the cases in which the engine writes a file. It also serves the Goal "An update must keep a project's customisations" and issue AC-3 "keep every project entry". |
| B5 | CLOSED | UB-2 row: "`…commands.py::test_project_gates_and_hooks_config_survive`; `::test_allows_every_other_call` (project gate)", and the same test is listed in Testing Strategy. |
| C1 | CLOSED | AC-3.3: "or the base does not match the path's recorded digest". |
| C2 | CLOSED | AC-4.2: "when its project copy cannot be parsed". |
| C3 | CLOSED | D1: "except one whose `left_to_merge` holds a structured path, which its `_lock_problems` refuses". This matches `lock._lock_problems` ("`left_to_merge` names ..., which `files` does not name"). |
| C4 | CLOSED | D14: "The memory compile's items keep their own rules for `CLAUDE.md` and the `hooks` block of `.claude/settings.json`." |
| C5 | CLOSED | AC-4.3: "for each structured file whose class is `structured`". |
| D1 | CLOSED | D3: `read_target(cache=..., tag=..., trees=..., groups=...)`. D12 no longer calls `lib._git`. |

Other code claims in the changed text check out:
- D12 runs `subprocess.run` with a fixed argv, as `hooklib._git` does.
- `_git_dir_noexec(project_dir=...)` has that signature and returns the git directory or the `gitdir:` target.
- The D4 dispatcher test matches `hooks._is_dispatcher_entry` and `DISPATCHER_PATHS` (both separators).
- The `git symbolic-ref` exit statuses 0, 1 and 128 are those of git-scm.com/docs/git-symbolic-ref, EXIT STATUS.
- The Kiro backup naming matches kiro.dev/docs/cli/v3/upgrade-agent ("numbered suffixes are used (`.bak.1`, `.bak.2`, etc.)").

## New findings

### NB1 - AC-4.2's new `apply` clause has no test
Severity: B
Location: design.md § Testing Strategy `test_framework_installer_commands.py`; § Acceptance Criteria Mapping, row AC-4.2
Defect: The revised AC-4.2 says "`apply` SHALL leave such a file byte-for-byte as it was, and SHALL record it as left to the update run's merge". No test runs `apply` on such a file. The AC-4.2 row cites only `…structured.py` unit tests, which check the outcome and never run `apply`. Every `…commands.py` structured case is a clean union. So the one path that puts a structured path into `left_to_merge` goes untested. That path depends on D10 giving it a `framework_entries` record, and without that record D1's rule makes `render_lock` raise (iteration 01's A1).
Material-because: AC-4.2 is not tested on its `apply` half.
Proposed-edit: In Testing Strategy add `test_apply_leaves_a_customised_structured_file`. Its setup is a `CLAUDE.md` with a tailored `## Always` section and a `.claude/settings.json` that does not parse. Its assertions:
- `plan` prints `changed since install` for each file;
- after `apply`, both files are byte-equal to what they were;
- the new lock lists both paths in `left_to_merge`, with the target's identities in `framework_entries`;
- `apply` exits 0.

Add that test to the AC-4.2 row of the mapping.

### NC1 - AC-1.2 still reclasses an owned structured file as `structured`
Severity: C
Location: requirements.md § AC-1.2; design.md § D10 `classes`
Defect: AC-1.2 says the class is "`structured` for a structured file". It keeps `project` only for a file "that the target release installs". A structured file is never installed: #168 D6 keeps it out of the layout, and the glossary's verb for it is "carries". D10 and `test_apply_keeps_project_class_and_reason` keep an owned `CLAUDE.md` as `project`, so the design and the test agree with each other and only the requirement's wording differs.
Proposed-edit: AC-1.2, second sentence: "A file that the replaced lock records as `project` SHALL stay `project`, with its reason, in the lock `apply` writes, when the target release installs it or it is a structured file."

Verdict: NOT-READY - NOT-CLEAN (0 A, 1 B). A+B = 1
