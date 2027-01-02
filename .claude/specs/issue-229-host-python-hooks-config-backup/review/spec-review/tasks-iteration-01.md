# Tasks review — spec-review lane, iteration 01 (issue #229, tier M)

### C1
Severity: C
Location: tasks.md § Wave 1 (the sentence before the commands) and § Wave 3 (the sentence before the commands)
Defect: The two sentences that say what the unit commands hold do not match their globs. Wave 3's
`test/test_*_{contract,layout,agreement,instructions,budget}.py` and `test/test_*_texts.py` also collect
`test/test_e2e_layout.py` and `test/test_no_commit_work_texts.py`, which read none of the files wave 3 changes. Wave 3
also leaves out modules that load `hooklib.py` (`test/test_run_identity_parked.py`, `test/test_kiro_hook_commands.py`,
`test/test_gate_toolchain_paths.py`, `test/test_gate_fleet_stop_properties.py`). The wave 1/2 command leaves out
`test/test_framework_entries.py` and `test/test_gate_framework_paths_contract.py`, which load the installer engine and
so import `setup_hooks`. Red and green do not change: 3.6 edits only a comment and a docstring of `hooklib.py`, and the
two engine loaders read engine constants only.
Evidence: Glob of every brace and wildcard of the three commands: each one matches at least one file. Grep of the two
extra modules for the paths wave 3 changes finds no hit. `src/payload/test/framework_installer_fixtures.py`
`SIBLING_MODULES` (holds `setup_hooks`) and `load_installer`; `test/test_gate_framework_paths_contract.py` and
`test/test_framework_entries.py` call `fx.load_installer`.
Proposed-edit: In wave 1, delete "; they hold every module that loads or runs `setup_hooks.py` or loads
`test/git_hook_stubs.py`". In wave 3, replace "and the readers of the templates, of `src/hooks/` (the gate,
`hooklib.py`), of the three prompts, of the map and of `templates/README.md`" with "and the text, layout and
hook-runtime suites, as guards".

### C2
Severity: C
Location: tasks.md § Wave 2, task 2.2
Defect: "Red: `install` exits 0 today" conflicts with the third bullet of § Every wave, which says a seam of
`setup_hooks.py` is asserted before it is patched. The row patches `lookup_command` and `run_probe`, and today's
`setup_hooks.py` defines neither. So the row goes red on that assertion before `install` runs, not on the exit status.
Evidence: Grep over `src/` and `test/` finds no `lookup_command` and no `run_probe`. Design § Testing Strategy AC-3.1
(`test_install_fails_where_no_candidate_works`) says the row runs "with the seams of the sibling `setup_hooks`
patched".
Proposed-edit: "Red: `install` exits 0 today." → "Red: on the assertion that `setup_hooks` defines `lookup_command`
and `run_probe`."

### C3
Severity: C
Location: tasks.md § Wave 2, tasks 2.1 and 2.3 (and 3.3)
Defect: `host_command()` is used in 2.1 (`World.project()`), in 2.3 (the gate module's project fixtures) and in 3.3,
but no task says which module defines it. It exists nowhere today. `test/test_git_hooks.py` already loads
`test_setup_hooks.py` as a module, so 2.3's author can take 2.1's helper. 2.1 and 2.3 are TEST tasks that are
dispatched together, so that would make one of them depend on the other inside the same wave.
Evidence: Grep over `src/` and `test/` finds no `host_command`. `test/test_git_hooks.py` has `SETUP_HOOKS_TESTS =
load_by_path(path=SETUP_HOOKS_TESTS_PATH, ...)`. Design § Testing Strategy names `host_command()` once, with no
owning module.
Proposed-edit: In 2.3, after "write the record `host_command()` first", add "(the gate module's own `host_command()`,
built on `setup_hooks.select_command` loaded by path, not `test_setup_hooks.py`'s)".

### C4
Severity: C
Location: tasks.md § Wave 3, task 3.8
Defect: "the map's git-hooks sentence" does not point to one sentence. `docs/forLLMConsumption.md` has no
committed-install git-hooks sentence. It does have the no-commit passage that begins "The no-commit git hooks (issue
#179)", and the commands bullet "`git config core.hooksPath .githooks` (or `bash scripts/setup-hooks.sh`) — once per
clone". Requirements and design § Residuals route that bullet to the promotion run. So the implementer has to choose
where the new sentence goes.
Evidence: Grep of `docs/forLLMConsumption.md` for `git hooks`, `hooksPath` and `setup_hooks`; design C6, last
bullet.
Proposed-edit: "the map's git-hooks sentence" → "the map's git-hooks passage (the one that begins 'The no-commit git
hooks (issue #179)'; the once-per-clone bullet stays for the promotion run)".

### C5
Severity: C
Location: tasks.md § Wave 2, task 2.6
Defect: 2.6 restates the module docstring, USAGE, FILES and EXIT CODES. It does not restate the `--session-start` help
text in `_parser`, "print at most one line". That text becomes false once `session_start` prints a hooks-path line
and a command line.
Evidence: `src/payload/scripts/setup_hooks.py` `_parser`, `help="the session-start gate's form: judge from the top
level only, print at most one line"`. Design C4 says "The form now prints at most two lines".
Proposed-edit: "the module docstring, USAGE, FILES and EXIT CODES" → "the module docstring, USAGE, FILES, EXIT CODES
and `_parser`'s `--session-start` help".

Verdict: READY
