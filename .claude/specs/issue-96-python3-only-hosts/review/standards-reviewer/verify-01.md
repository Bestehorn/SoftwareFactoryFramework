# Standards review — issue #96, VERIFY 01 (implemented diff f975a98..dce489d, specs excluded)

### B1 — New shipped call sites in hooks.py pass keyword-capable stdlib arguments positionally
Severity: B
Location: `src/hooks/hooks.py` § `_read_local_settings`, `_add_per_host_entries`, `_canonical`, `local_registration`,
  `per_host_check`
Defect: The added lines `json.loads(path.read_text(encoding="utf-8"))`, `json.loads(registration_block(interpreter=name))`,
  `json.dumps(data, sort_keys=True)`, `copy.deepcopy(original)` and
  `json.loads(registration_block(interpreter=interpreter.name))` pass `s`, `obj` and `x` positionally. The same change
  names these arguments in hooklib: `write_json_atomic` now calls `json.dump(obj=data, fp=handle, ...)` and
  `os.replace(src=..., dst=...)`.
Material-because: unmaintainable-by-rule `coding-standards.md` (rule 4, "Named parameters at all call sites", under
  the "NO EXCEPTIONS" heading); issue-101 standards verify B1 graded the same positional `json.dumps` in shipped code
  as B.
Proposed-edit: `json.loads(s=path.read_text(encoding="utf-8"))`; `json.loads(s=registration_block(interpreter=name))`;
  `json.dumps(obj=data, sort_keys=True)`; `copy.deepcopy(x=original)`;
  `json.loads(s=registration_block(interpreter=interpreter.name))`. (The keyword forms were run in the venv:
  `json.loads(s=...)`, `json.dumps(obj=..., sort_keys=True)` and `copy.deepcopy(x=...)` all return.)

### B2 — New tests call the module's own helpers positionally
Severity: B
Location: `src/hooks/tests/test_dispatcher.py` § `test_local_registration_writes_removes_and_preserves`,
  `test_registration_check_reports_per_host_drift`, `test_without_the_library_the_per_host_commands_refuse`,
  `test_a_python3_only_path_starts_the_per_host_entry`, `test_a_python_only_path_starts_the_shared_entry`,
  `test_a_per_host_entry_steps_aside_on_a_both_path`, `test_the_selftest_judges_the_per_host_record`
Defect: The added lines call `_install(project)` and `_install(shared_host)` (five sites) and
  `_project(tmp_path / "<name>")` (eight sites: "written", "absent", "rejected", "unwritable", "unresolved", "judged",
  "checked", "project") positionally. `_install(target: Path)` and `_project(path: Path)` accept the keyword, and
  every other helper call the change adds is already named.
Material-because: unmaintainable-by-rule `coding-standards.md` (rule 4); issue-97 standards verify ST-B1 graded
  positional helper calls in added test lines as B, holding that the rule outranks the file's older positional style.
Proposed-edit: in the added lines only, `_install(project)` becomes `_install(target=project)`,
  `_install(shared_host)` becomes `_install(target=shared_host)`, and each `_project(tmp_path / "<name>")` becomes
  `_project(path=tmp_path / "<name>")`.

### B3 — Two implementation commit subjects exceed 72 characters
Severity: B
Location: commits `dce489d` and `10366f1` § subject line
Defect: "Build the Kiro hook commands from one builder and teach the prompts registration --local" is 88 characters,
  and "Record per-host hook entries with registration --local and judge them in the self-test" is 86 characters
  (measured with `git log --format=%s f975a98..dce489d`). The other seven subjects are 72 characters or fewer. No
  message carries an attribution trailer.
Material-because: unmaintainable-by-rule `no-ai-attribution.md` ("commit subjects imperative, ≤72 chars, describing
  the change"); issue-101 standards verify B2 graded the same defect as B.
Proposed-edit: reword `dce489d` to "Add kiro_command and the registration --local step to the prompts" (65 characters),
  and `10366f1` to "Add registration --local and judge the per-host record in the self-test" (71 characters).
  `origin/issue-96-python3-only-hosts` already contains `dce489d`, so the reword means a rebase of the issue branch
  followed by `git push --force-with-lease` of that branch alone. That push is the conductor's call under
  `continuous-work.md` Exception 1.

### C1 — New test code passes keyword-capable stdlib arguments positionally
Severity: C
Location: `src/hooks/tests/test_dispatcher.py` § `_write_json`, `_as_per_host`, `_restricted_venv_scripts`,
  `_restricted_directory`, `RestrictedPaths.get`, `SELFTEST_LINE_RE`, `test_only_the_resolver_looks_an_interpreter_up`,
  the monkeypatch calls of the `_check_*` helpers; `src/hooks/tests/test_hook_interpreter.py` § `_check_missing`,
  `_git`, `test_write_json_atomic_*`; `test/test_kiro_hook_commands.py` § `_descriptor_hook_commands`
Defect: The rule-4 wording also covers `json.dumps(data, indent=2)`, `json.loads(...)`, `copy.deepcopy(entry)`,
  `shutil.copy(redirector, ...)`, `shutil.rmtree(entry)`, `symlink_to(sys.executable)`, `mktemp("path-" ...)`,
  `re.compile(r"...")`, `re.search(r"...", message)`, `subprocess.run([...])`, `ast.parse(...)`, `finder.visit(tree)`,
  `monkeypatch.setattr(lib, "write_json_atomic", spy)` and `monkeypatch.setenv(PROJECT_DIR_ENV, ...)`.
  `test_setup_prompts_hook_interpreter.py` names all of these arguments. Following the issue-79 verify C1 precedent
  for stdlib calls in tests, this does not gate.
Material-because: none; it does not gate.
Proposed-edit: name the arguments, e.g. `json.dumps(obj=data, indent=2)`, `json.loads(s=...)`, `copy.deepcopy(x=...)`,
  `shutil.copy(src=redirector, dst=...)`, `shutil.rmtree(path=entry)`, `re.compile(pattern=r"...")`,
  `re.search(pattern=..., string=message)`, `subprocess.run(args=[...], ...)`,
  `monkeypatch.setattr(target=lib, name="write_json_atomic", value=spy)`,
  `monkeypatch.setenv(name=PROJECT_DIR_ENV, value=...)`.

### C2 — Unchanged settings reads in hooks.py keep string literals beside the new FIELD_* constants
Severity: C
Location: `src/hooks/hooks.py` § `_is_framework_entry`, `registration_check` (both outside the diff)
Defect: The change adds `FIELD_HOOKS`, `FIELD_ARGS` and `FIELD_COMMAND`. Two unchanged functions of the same module
  still read the same settings fields as literals: `entry.get("hooks", [])`, `hook.get("args")`,
  `hook.get("command", "")`, `data.get("hooks")` and `json.loads(registration_block())["hooks"]`. The fix is small
  and clear (`issue-filing-discipline.md` branch 2), but it lies outside the diff.
Material-because: none; it does not gate.
Proposed-edit: in those two functions, replace each literal with `FIELD_HOOKS`, `FIELD_ARGS` or `FIELD_COMMAND`.

Verdict: NOT-CLEAN (0 A, 3 B)
