# Tasks review — standards lane — iteration 01 (tasks.md at 9ddd429)

### B1 — T11 plans a CI red on a commit the plan never pushes, contrary to DL-016
Severity: B
Location: tasks.md § Wave 2, T11
Defect: T11 says its red "is proven in CI's `forge` and `forge-gitlab` jobs, on a commit that holds T11 and not T12 to T17", but wave 2 is one commit that holds T11 with T12 to T17 (`parallel-by-default.md` "One commit per wave"; `spec-phase-implement.md` step 3), T22 pushes once, and `.github/workflows/ci.yml` (`on: push: branches: [main]`, `pull_request`) runs only a pushed head, so the step needs the test-only push that DL-016 rejected.
Material-because: unmaintainable-by-rule `ci-owns-the-test-suite.md` ("Never push 'to see if CI passes'", push once), and it contradicts DL-016, committed with it.
Proposed-edit: replace "Its red is not captured locally: the forge credentials are CI's only, so the red is proven in CI's `forge` and `forge-gitlab` jobs, on a commit that holds T11 and not T12 to T17." with "No red capture (DL-016): the forge credentials are CI's only and CI sees the batch once, after T12 to T17; T11's red is the T5, T7 and T10 rows that refuse `--title-file`, `--description-file` and `--phrase` today."

### B2 — No capture declares T11, so the push gate refuses T22's push
Severity: B
Location: tasks.md § Wave 2 (capture paragraph), T11, T22
Defect: wave 2's capture runs "every module but T11's" and T11 has no red, yet the implement phase marks every task of the wave `[x]` and declares each on the green capture's `# tasks:` line; T11 ticked with no capture that runs anything of it is refused by `spec-tdd-gate` (`src/hooks/gate_tdd.py` `_judge_push`, "is marked complete but no capture covers it") and by `gate_spec_stop.py`, while T22 ("Depends: T1 to T21") is the push.
Material-because: unmaintainable-by-rule `.claude/specs/_workflow/phases/spec-phase-implement.md` (step 2's `# tasks: <every task id of the wave, TEST and IMPL>`; "a task marked `[x]` with no capture that declares it is refused").
Proposed-edit: in wave 2's capture paragraph, after "every module but T11's;" insert "the green capture also runs `test/test_forge_suite_layout.py` and `test/test_forge_gitlab_layout.py`, which collect T11's modules with no credential (`test_the_forge_path_collects_every_forge_test`, `test_the_gitlab_forge_path_collects_every_gitlab_forge_test`) and bound what they reach, so its `# tasks:` line declares T11, as issue #84's wave 3 declared its forge cases;".

### B3 — No task keeps the map current for `text_file.py`, `wrapper-text.md` and the changed `issue search`
Severity: B
Location: tasks.md § Wave 3, T19 (no task owns `docs/forLLMConsumption.md`)
Defect: the map names `issue search QUERY` and its document (`commands/_search_contract.py`), the shared package-root module `comment_marker.py` in both packages, and `clients/common/`'s docs (`delivery.md`, `review-contract.md`); this change makes `QUERY` optional, adds `--query-file`, `--phrase` and the document's `query`, adds `text_file.py` in both packages and `clients/common/docs/wrapper-text.md`, and no task owns the map edit, where issue-97's F.2, issue-85 and issue-101 each gave it to a task.
Material-because: unmaintainable-by-rule `post-activity.md` (item 3: "Update docs in `docs/` for any changes. Keep `docs/forLLMConsumption.md` current").
Proposed-edit: in T19, after "Part 8 and Rung 2" insert "; the map's `issue search` line (`--query-file`, `--phrase`, the document's `query`), a `text_file.py` line beside the comment marker's, and `wrapper-text.md` beside `delivery.md` and `review-contract.md`, the map under its cap", and add `docs/forLLMConsumption.md` to T19's Files.

### B4 — The design's residuals are routed nowhere
Severity: B
Location: tasks.md § Close, T22 (no task owns `docs/findings-ledger.md`)
Defect: design § Residuals names items left out of this change (F8, F10, F12, F17, no Windows PowerShell 5.1 CI job, the filing hook's exact `--description-file` spelling, the Kiro intake's `fs_write` pre-approval); `python scripts/memory_compile.py search` finds none of them (`quoting`, `steward_arguments`, `PowerShell`, `fs_write`, `executePwsh`, `BODYFILE_FLAGS`, `label name`, `#187`: no hits), and no task routes them, where issue-84's 3.4 and issue-101's final DOC task did.
Material-because: unmaintainable-by-rule `issue-filing-discipline.md` § The findings ledger (an unfiled finding is a row written with the tool and "committed in the change they came from, before its push") and `proportionality.md` § Scope freeze ("routed per `issue-filing-discipline.md`").
Proposed-edit: in T22, before "push once" insert "each item of design § Residuals routed per `issue-filing-discipline.md`, a row written with `python scripts/memory_compile.py ledger add` for each item neither fixed nor filed, committed before the push;" and replace T22's "Files: none" with "Files: `docs/findings-ledger.md` (by the tool)".

### C1 — Six tasks exceed the phase's one-to-three-files size
Severity: C
Location: tasks.md § Wave 2 T8, T10, T17; § Wave 3 T19, T20, T21
Defect: `spec-phase-tasks.md` § Size reads "one to three files, one behaviour"; T8, T10, T17 and T19 own four files, T21 five, T20 six. T8, T10 and T17 pair byte-identical or twin copies that one behaviour keeps together (T17's `_search_contract.py` copies must stay one text), so only the prose tasks split cleanly.
Proposed-edit: split T20 into agents (`issue-intake-agent`, `product-management-agent`, `issue-work-orchestrator`) and commands (`work-issue`, `close-session`, `framework-update`), and T21 into agents (the two JSON descriptors and `issue-work-orchestrator.md`) and prompts (`close-session`, `framework-update`), each keeping its Depends and criteria; leave the paired-copy tasks as they are.

### D1 — DOC tasks name "Serves:" where the phase's traceability field is "Validates:"
Severity: D
Location: tasks.md § Wave 3, T19, T20, T21
Defect: `spec-phase-tasks.md` § Traceability: "Every task names its `Files:` and its `Validates:` criteria"; issue-97 and issue-101 use "Documents:" for a DOC task.
Proposed-edit: replace "Serves:" with "Validates:" in T19, T20 and T21.

NOT-CLEAN (0 A, 4 B)
