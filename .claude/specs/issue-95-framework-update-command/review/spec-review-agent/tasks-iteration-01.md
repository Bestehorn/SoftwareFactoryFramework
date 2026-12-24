# Tasks review, iteration 01: spec-review-agent (completeness and consistency)

What passed: every design § Files entry has exactly one owning task (T-1.1 to T-1.9, T-2.1, T-2.2). The wave-1 tasks
own disjoint files, and wave 2 depends only on T-1.4. No task names a toolchain path. Every existing file, symbol and
test the tasks cite exists in the worktree (`_read`, `assert_verified_allow`, `test_framework_release_body_is_allowed`,
`test_busy_lock_does_nothing`, `test_forge_classes_send_each_operation_argv`, `test_docstring_states_every_status`,
`test_select_takes_update_issue_first`, `test_docs_name_the_script`, `test_llm_map_within_cap`, the two layout suites,
`ci.yml` jobs `forge`/`forge-gitlab`, every ledger subject). The mixed-suite red command has precedent: #93's
wave-1 capture, `configfile: pyproject.toml`. Every AC and UB id is in the coverage table.

### B1 — B — tasks.md § Wave 1, the Green command

Defect: the command says it adds "the suites that read an edited text", but it leaves out suites that read files this
wave edits:
- `test/test_setup_prompts_hook_interpreter.py`: `test_no_text_says_python_resolves_everywhere` scans every file of
  `prompts/` (`STALE_SITES` holds `PROMPTS_DIR`), and T-1.6 and T-1.8 edit three of those files.
  `test_setup_kiro_checks_the_interpreter_before_the_descriptors` reads `setup-kiro.txt` up to 8A.1.
- `test/test_toolchain_manifest.py`: `test_update_step_7_names_the_toolchain_manifest_step` cuts `update.txt`'s
  numbered steps, which T-1.6 edits. `test_the_map_names_the_manifest_command_of_the_promotion` reads the map that
  T-1.9 edits.
- `test/test_agent_rule_references.py`: `_bodies` parametrizes every `clients/<client>/agents/*.md`, and that includes
  both orchestrator twins of T-1.5.
- The map rows of the wrapper contract suites, which read the `docs/forLLMConsumption.md` that T-1.9 edits:
  `test_github_wrapper_contract.py::test_the_map_names_the_class_call_refuses`,
  `test_gitlab_wrapper_contract.py::test_the_map_names_the_request_forms` and `::test_the_map_names_the_destructive_class`,
  `test_github_graphql_contract.py::test_the_map_names_the_graphql_call` and
  `test_gitlab_graphql_contract.py::test_the_map_names_the_graphql_call`.

Evidence: the symbols named above, in the files named. The first item of tasks.md § Final checks ("The affected tests
are green: the wave-1 green capture") depends on this capture.
Material-because: unmaintainable-by-rule `post-activity.md` rule 1, which requires the AFFECTED tests. A text
regression in these suites is first seen in CI and costs a second run (`ci-owns-the-test-suite.md`), while the final
check passes on a capture that never ran them.
Proposed-edit: append to the Green command: `test/test_setup_prompts_hook_interpreter.py test/test_toolchain_manifest.py
test/test_agent_rule_references.py test/test_github_wrapper_contract.py::test_the_map_names_the_class_call_refuses
test/test_gitlab_wrapper_contract.py::test_the_map_names_the_request_forms
test/test_gitlab_wrapper_contract.py::test_the_map_names_the_destructive_class
test/test_github_graphql_contract.py::test_the_map_names_the_graphql_call
test/test_gitlab_graphql_contract.py::test_the_map_names_the_graphql_call`. `scripts/run_tests.py` `needs_slot` splits
each argument at `::`, so it accepts node ids.

### C1 — C — tasks.md § Wave 2, T-2.1 and T-2.2

Defect: "through `test/forge/ephemeral.py` as `forge_framework_update.py` uses it" does not say where the reused
machinery comes from. The machine setup (`_machine`, `_framework_source`, `_setup_commit`), the bounded re-list
(`_await_issue_listed`, `LIST_DEADLINE_SECONDS`) and the module fixture (`update_machines`) are private to
`test/forge/forge_framework_update.py`. None of them is in `ephemeral.py`, and no task owns either file. One
implementer will import another forge module's private names, and another will restate them.
Proposed-edit: "... as `forge_framework_update.py` uses it, with the machine setup and the bounded re-list written in
the new module; `forge_framework_update.py` and the support module are not edited."

### C2 — C — tasks.md § Final checks, the Residuals item

Defect: the ledger rows are already in the worktree but not committed (`git status --porcelain` prints
` M docs/findings-ledger.md`). No task and no wave commit names that file, and "committed with this change" does not
say which commit takes it (`issue-filing-discipline.md`: committed in the change, before its push).
Proposed-edit: "... are committed with wave 1's commit and referenced from `evidence/REPORT.md`, not re-added."

### D1 — D — tasks.md § T-1.1, the `test_forge_classes_send_each_operation_argv` bullet

Defect: the ids "(AC-2.1, AC-2.4, AC-3.1, AC-5.3)" are copied from D2's heading. D2's four operations serve `approve`
(AC-2.1), `skip` (AC-2.4), `mode` (AC-3.1) and `release`'s label removal (AC-3.5, D7). `fail` (AC-5.3) uses only #93's
`add_label`, `comment_issue` and `release` (D6).
Proposed-edit: "(AC-2.1, AC-2.4, AC-3.1, AC-3.5)".

Verdict: NOT-READY
Counts: A 0, B 1, C 2, D 1
