# Tasks review 01 — spec-review-agent (issue #93, tier M)

Every design § Files row is owned by exactly one task per wave; every path not marked new exists and every path
marked new does not; no task edits a toolchain path; dependencies are acyclic and point only backwards; tasks.md is
under its cap and carries no line number, byte count or duration. No A or B finding.

### C1 — The wave-1 green capture leaves out suites that read the parser group and usage blocks wave 1 edits
Severity: C
Location: tasks.md § Wave 1 (the wave's "Green adds" list)
Defect: T-1.12 adds `issue list` to the `issue` group that `claim.register` builds (beside
`_issue_search.add_search_verb`), and T-1.12 and T-1.13 add usage lines to both entry scripts, but the green list
omits the suites that read exactly those parts: `src/payload/test/test_github_api_issue_search.py`
(`test_the_usage_entry_names_the_options_the_exit_codes_and_the_forge_rules` builds `wrapper._build_parser()`, finds
the `issue` group and reads the `issue search` usage entry up to the next usage line),
`src/payload/test/test_gitlab_api_issue_search.py` (`search_usage_entry` and `exit_codes_paragraph` of the GitLab
wrapper's docstring), and `test/test_wrapper_verb_instructions.py` (`GITLAB_WRAPPER_FILE` reads
`src/payload/scripts/gitlab_wrapper.py` whole for a pinned phrase). A break there surfaces first in CI or in wave 3's
green, after wave 1's commit.
Material-because: none (C): the affected-test duty of `post-activity.md` item 1.
Proposed-edit: append `src/payload/test/test_github_api_issue_search.py src/payload/test/test_gitlab_api_issue_search.py
test/test_wrapper_verb_instructions.py` to the wave-1 "Green adds" list. To hold the tasks cap, delete the per-task
"Red: `python scripts/run_tests.py <path>`" clause of T-1.1 to T-1.9: each repeats its task's `Files:` path, the
wave-1 Red capture runs it, and `spec-phase-tasks.md` requires `Files:` and `Validates:` per task, not a command.

### C2 — The toolchain-path check diffs the working tree against origin/main's current tip
Severity: C
Location: tasks.md § Final checks (the toolchain-path diff item)
Defect: `git diff origin/main --name-only -- <paths>` shows "the changes you have in your working tree relative to the
named <commit>" (git-scm.com/docs/git-diff), so a promotion or any other toolchain commit landing on origin/main after
this branch's base prints its files although no task touched them; the check then fails falsely, and the obvious
repair is a hand edit of toolchain files, which `project-specific.md` rule 1 forbids.
Material-because: none (C): a false failure of a final check.
Proposed-edit: replace `git diff origin/main --name-only --` with `git diff --merge-base origin/main --name-only --`
("If --merge-base is given, instead of using <commit>, use the merge base of <commit> and HEAD", same page; the
host's git is 2.53, which has the option).

### C3 — The final checks omit post-activity item 4
Severity: C
Location: tasks.md § Final checks
Defect: `post-activity.md` items 1, 2, 3 and 5 each have a counterpart (the wave captures, `run_checks.py --group lint
--group types --group security`, the map's cap, `tmp/`), but item 4, "Flag deviations between docs and
implementation", has none, while T-3.8 and T-2.2 write the docs and the docstring contract the implementation must
match.
Material-because: none (C): the checklist the lane was asked to match.
Proposed-edit: restate the map item as "Docs match the implementation, any deviation flagged (`post-activity.md`
item 4), and the map is under its cap: `python scripts/run_tests.py test/test_instruction_corpus_budget.py -k
test_llm_map_within_cap` passes."

Verdict: READY
