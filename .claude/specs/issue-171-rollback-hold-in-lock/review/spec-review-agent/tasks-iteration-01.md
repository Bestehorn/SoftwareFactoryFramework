# Tasks review — spec-review-agent — iteration 01

### C1 — Three wave runs leave out the suites that pin what the wave's IMPL task rewrites
Severity: C
Location: tasks.md § Wave 4 run command and 4.4; § Wave 2 run command and 2.4; § Wave 5 run command and 5.5
Defect: 4.4 rewrites the update steps' `held` row and the Writers text of `docs/framework-update-check.md` and of the
call-contract docstring. Two suites pin those exact lines: `test/test_framework_update_command_texts.py::test_docs_name_the_verbs`
(one `held` row naming `scripts/framework_update_issue.py` whose last cell names `skip`, and `WRITERS_SENTENCE`) and
`test/test_framework_update_issue_texts.py::test_docs_name_the_script` (its `WRITERS_SENTENCE` in both texts). Wave 4 runs
neither of them. They first run in Wave 5, and no Wave 5 task owns the doc. In the same way, 2.4 rewrites `read_lock`
(the new member and the `lock_from_bytes` factoring), which every `plan`/`apply`/`verify` row of
`test_framework_installer_commands.py` reads, and Wave 2's run leaves that module out. 5.5 says "under its cap", which
`test/test_instruction_corpus_budget.py` asserts, and Wave 5's run leaves that test out too.
Material-because: risk to UB-7. A regression from a wave's IMPL task gets past that wave's green run. CI still catches it.
Proposed-edit: add `src/payload/test/test_framework_installer_commands.py src/payload/test/test_framework_installer_verifying.py`
to Wave 2's command, `test/test_framework_update_command_texts.py test/test_framework_update_issue_texts.py` to Wave 4's
command, and `test/test_instruction_corpus_budget.py` to Wave 5's command.

### C2 — The preamble's docstring rule tells 1.3 and 2.5 to write the call contract, which 4.4 owns
Severity: C
Location: tasks.md § preamble ("Each IMPL task updates the module docstring ..."); 1.3, 2.5, 4.4
Defect: The module docstring of `src/payload/scripts/framework_update_check.py` is THE CALL CONTRACT that
`test_the_call_contract_is_stated` and `test_docs_name_the_script` read. Under the preamble's rule, 1.3 and 2.5 write
`rolled-back` into it in Waves 1 and 2. That duplicates 4.4, leaves the doc and the docstring stating different contracts
until Wave 4, and makes 4.2's docstring case pass in Wave 4's red run.
Material-because: two implementers can each read the preamble and edit the contract, and 4.2's docstring case can no
longer fail in its red run.
Proposed-edit: end the preamble sentence with "; the module docstring of `src/payload/scripts/framework_update_check.py`
is the call contract, and only 4.4 writes it."

### C3 — No task updates the entry script's USAGE for the new verb and option
Severity: C
Location: tasks.md § 5.5 (the verb from 4.3, the option from 3.4)
Defect: The docstring of `src/payload/scripts/framework_install.py` lists every verb with its options under USAGE, and
the verbs that exit 22 under "Exit status". After 3.4 and 4.3 it names neither `rollback --merge COMMIT` nor
`--rollback`. No task lists the file: the preamble's rule only covers files a task writes, and design D8's docstring list
leaves this file out.
Material-because: risk that the shipped script's USAGE contradicts its parser (`post-activity.md` rule 4, docs out of
step with the implementation).
Proposed-edit: 5.5 reads "the map's installer bullet names `rollback --merge <commit>`, `--rollback` and the hold, the
map under its cap; the USAGE of `src/payload/scripts/framework_install.py` names `rollback --merge COMMIT` and
`--rollback` on `plan` and `apply`, and its Exit status line names `rollback` under 22. — Files:
docs/forLLMConsumption.md, src/payload/scripts/framework_install.py — Validates: AC-3.1, AC-3.2"

### D1 — 2.4 cites D1 and D6 only
Severity: D
Location: tasks.md § 2.4
Defect: `LOCK_PATH`/`FIELD_HELD_RELEASES` taken from the check come from D2, and `lock_from_bytes` comes from D4 step 5.
Proposed-edit: replace "(D1, D6)" with "(D1, D2, D4 step 5, D6)".

Checked and no finding raised: (1) Inside every wave each task writes different files, and no wave depends on a later
one. Wave 4's 4.1 uses Wave 3's `apply --rollback`, Wave 5's 5.1 uses Wave 4's verb, and 4.3 and 5.3 use Wave 1's
`read_objects`/`resolve_commit`/`is_ancestor` and Wave 2's `lock_from_bytes`/`held_after`. (2) Every AC-n and UB-n appears
in a TEST task's `Validates:`. (3) Every task has one to three files. Every product file the design changes is listed
(`CacheGit`/`ProjectGit` are in `git.py`, `UpdatePlan` is in `commands.py`). Every fixture and existing test that a task
names exists. (4) The `(pins)` tasks 1.2 and 5.2 meet the phase rules. Each validates a clause (UB-7), comes before the
IMPL it guards (1.4 is a refactor; nothing tests the 5.4 and 5.5 texts, per design § Residuals), and owns files no other
task of its wave writes. Each wave's red capture is still red for the right reason, because 1.1 and 5.1 add assertions
that fail. (5) F.1 names the script and the CI job that runs it (`ci.yml` `verify` job, `tests` leg).

Verdict: CLEAN (0 A, 0 B)
