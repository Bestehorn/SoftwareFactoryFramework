# Standards review — iteration 01 (issue #107, keeper core, tier L)

## Rulings on the brief

- Toolchain vs product: `.github/workflows/client-contract.yml` is a project file, and D16 may edit it. At 7cf23f8, `.claude/rules/project-specific.md` rule 1 says "This repository's own `.github/workflows/` are project files changed by ordinary PRs", and its table no longer lists `.github/workflows/`. That changed in 7efab31, which is an ancestor of a6c3869. `config/toolchain.json` `files` lists no workflow, and `gate_toolchain_paths.py` `run` refuses only listed paths. The issue's first work item also names client-contract.yml. No finding on the edit. The spec's citation is stale (C1).
- The `supervisor.project_dir` ban holds for K1. No K1 module calls it. `supervisor.judge` takes `project_dir` by keyword, and K1's only stage (D10) calls no `judge`. The hooklib entries K1 uses do not read the environment, with one exception: `default_host_root` calls `Path.home`, the OS home lookup that H1 defined. `hooklib.project_wrapper` reads the delivery namespace through `framework_settings.read_settings`. With `trunk` false and no gitlab namespace, that call starts no git process and reads no environment. One env-reading hook entry is missing from the ban (C2).
- Decision log: 16 entries, each a choice between alternatives with one-line Decision, Driver and Evidence, no phase narration, no line numbers. Its size is in the peers' range (issue-103 9,612 B, issue-104 8,919 B, issue-182 23,370 B). No finding.
- Proportionality: requirements.md (11,837 B) and design.md (44,394 B) are under the L caps. No line reference, duration or byte count found in the spec. No finding.
- Standard library and Python 3.9: all imports are standard library, `killpg` and `SIGBREAK` go through `getattr`, and `sys.stdlib_module_names` is test-only behind the `test_framework_settings_readers.py` assertion. Hypothesis is already a dev dependency. No finding.
- Conventions match: entry beside package, `_` private modules, `register(*, subparsers)` with a `handler` default (`github_wrapper.py`), the `__file__` check of `installed_clone.py` `_is_loaded_from`, one exception base per family as in hooklib. No finding.

## Findings

### C1 — The research fact and D16's citation of the toolchain rule are stale
Severity: C
Location: research/codebase.md § Documents against code (last bullet); design.md § D16
Defect: The bullet says the `project-specific.md` table lists `.github/workflows/` as toolchain. At the stated base a6c3869 the table does not list it, and rule 1 says the opposite. D16 justifies the edit only by what `config/toolchain.json` omits.
Proposed-edit: Replace the bullet with "`.claude/rules/project-specific.md` rule 1: this repository's own `.github/workflows/` are project files changed by ordinary PRs; `config/toolchain.json` lists no workflow." Replace D16's last sentence with "The workflow is a project file (`project-specific.md` rule 1; `config/toolchain.json` lists none)."

### C2 — The environment ban names `supervisor.project_dir` but not `hooklib.Context`
Severity: C
Location: design.md § D3 (last paragraph); § Correctness Properties P-5.1; § Security Considerations
Defect: `hooklib.Context.__init__` copies `os.environ` when it is given no `environ`, and `Context._candidates` reads `project_dir_env` from that copy. The P-5.1 AST oracle for AC-5.1 does not list `hooklib.Context`, so a later stage that builds one would read `CLAUDE_PROJECT_DIR` without failing the test. K1 builds none, because D10 uses `hooklib.agent_state_dir` directly.
Proposed-edit: In P-5.1, replace "`supervisor.project_dir`" with "`supervisor.project_dir`, `hooklib.Context`". At the end of D3's last paragraph, add: "`hooklib.Context` copies `os.environ` when it is given no `environ`, so no keeper module constructs one."

### C3 — Design call sites are written positionally
Severity: C
Location: design.md § D6 (`copy_of` release); § D3 (`supervisor.judge`)
Defect: D6 calls `release_tag_key(...)` and `marker_tag(...)` positionally, and D3 elides `judge`'s `request` and `now` (coding-standards.md rule 4). Issue #99's standards review C2 graded the same pattern C.
Proposed-edit: Write `hooklib.release_tag_key(tag=hooklib.marker_tag(line=hooklib.local_marker(project_dir=root, host=host)))` and `supervisor.judge(request=..., now=..., project_dir=..., host_root=...)`.

### C4 — Constants the keeper should reuse are named only by their values
Severity: C
Location: design.md § D7 (heartbeat); § D10 step 2; § D5 and § D14 (exit codes)
Defect: D4 builds paths from the hooklib symbols, so the layout keeps one definition. D7, D10 and D14 do not do the same: they give `keeper_id`, `beat_at`, `SESSION_ID`, `PHASE`, `PARKED_ON` and `EXIT_BUSY` 75 as values. `hooklib.FLEET_FIELD_KEEPER_ID`, `FLEET_FIELD_BEAT_AT`, `STATE_SESSION_ID`, `STATE_PHASE`, `STATE_PARKED_ON`, `STATE_MODE` and `suite_semaphore.EXIT_BUSY` already define them (coding-standards.md rule 1; design-principles.md rule 2).
Proposed-edit: In D7, after "writes the heartbeat", add "its fields named by `hooklib.FLEET_FIELD_KEEPER_ID` and `FLEET_FIELD_BEAT_AT`". In D10 step 2, replace "from `SESSION_ID`, `CURRENT_ISSUE`, `PHASE` and `PARKED_ON`" with "from `hooklib.STATE_SESSION_ID`, the keeper's `STATE_CURRENT_ISSUE` (hooklib defines none), `hooklib.STATE_PHASE` and `STATE_PARKED_ON`". In D14, replace "`EXIT_BUSY` 75" with "`EXIT_BUSY` (`suite_semaphore.EXIT_BUSY`, 75)".

### C5 — `snapshot.liveness` restates the gates' heartbeat test with a different rule
Severity: C
Location: design.md § D14 (`snapshot.liveness`)
Defect: hooklib `_heartbeat_ownership` (#104 D2 checks 8 and 9) has two conditions. Both `keeper_id` and `beat_at` must be non-empty strings, and `abs(now - beat)` must be at most `FLEET_HEARTBEAT_STALE_SECONDS`. D14's `running` only asks that `beat_at` parse and be "younger than" the bound. So `status` reports `running` for a heartbeat the gates treat as not live: one with an empty `keeper_id`, or one dated past the bound in the future. Restating the test is right, because the hooklib function is private and UB-1 freezes `src/hooks/`. But the restated rule should be the same (design-principles.md rule 4).
Proposed-edit: Replace "`running` for a heartbeat whose `beat_at` parses with `hooklib.HEARTBEAT_FORMAT` and is younger than `hooklib.FLEET_HEARTBEAT_STALE_SECONDS`, `stale` for an older or unparseable one" with "`running` for a heartbeat whose `hooklib.FLEET_HEARTBEAT_FIELDS` are non-empty strings and whose `beat_at` parses with `hooklib.HEARTBEAT_FORMAT` and lies within `hooklib.FLEET_HEARTBEAT_STALE_SECONDS` of `now` either way (the gates' checks 8 and 9), `stale` for any other heartbeat file".

### C6 — One test module stands for the whole package
Severity: C
Location: design.md § Testing Strategy; § Files
Defect: testing.md rule 3 maps one test module to one source module. The package precedent is several test modules named by area (`test_github_api_*.py`, `test_github_wrapper_*.py`). The issue's Where names `test_fleet_keeper.py`, so having that file conforms. What the design does not say is where a later issue's module is tested. If every sibling extends this one file, Requirement 5's user story ("edit no module another open issue owns") fails for the tests.
Proposed-edit: In Testing Strategy, after the fixtures sentence, add: "A module a later issue adds to a discovered package brings its own test module, which uses `fleet_keeper_fixtures.py`; `test_fleet_keeper.py` covers the modules K1 ships."

### D1 — `status` "prints"
Severity: D
Location: design.md § D14 (`status.py`)
Defect: The codebase writes command output with `sys.stdout.write` (`github_api/commands/_common.py` `write_line`) under coding-standards.md rule 3.
Proposed-edit: Replace "prints" with "writes to standard output (as `write_line`)".

0 A, 0 B, 6 C, 1 D.
Verdict: READY
