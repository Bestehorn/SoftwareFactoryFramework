# DevOps / IaC review — design iteration 02 (issue #85), delta of 916368a

## Iteration-1 findings at their fix sites

- B1 — resolved. design.md § D2, § Testing Strategy (table and the paragraph after it) and § Acceptance Criteria
  Mapping name `test_github_api_ci_contract.py`, `test_github_api_ci_group.py` and `test_gitlab_api_ci.py`; no old
  name is left in requirements.md, design.md or the decision log. `scripts/toolchain_manifest.py` `names` matches a
  `not_installed` entry with `fnmatch.fnmatchcase`, and `config/toolchain.json` lists
  `src/payload/test/test_github_api_*.py` and `src/payload/test/test_gitlab_api_*.py`, so a promotion's regeneration
  keeps all three paths out of `files`. No existing module carries any of the three names.
- C1 — resolved: the Requirement 6 story and both E2E lines.
- C2 — resolved: D9's third bullet names `prompts/setup-claude.txt` Part 5.3 ("Required wrapper subcommands") and
  `prompts/setup-kiro.txt` Part 6.2 ("Required minimum subcommands"), and both headings exist.
- C3 — resolved: the second line of design.md § Residuals sends git-push.md's interim route to a ledger row.

Delta checks with no defect. Spec B1's Rung 0 fix holds:
- `docs/ci-capacity-ladder.md` is in no `config/toolchain.json` entry, so the toolchain-paths gate does not refuse
  the wording edit.
- `prompts/setup-claude.txt` Part 8.2 ports the ladder from the Kiro 8.25 text, so the `prompts/setup-kiro.txt` Rung 0
  copy reaches projects on both hosts.
- No test pins the two Rung 0 copies as identical (`test/test_wrapper_verb_instructions.py` has Rung 1 sections
  only), so letting them differ breaks nothing.
- The restated suffixes match both the product `ci.py` and the installed `scripts/github_api/commands/ci.py`
  (`_runner_suffix`, `_job_line`). So the ladder, read here on the installed wrapper, names output that wrapper
  prints today.

Unchanged CI path: the `forge` and `forge-gitlab` jobs run on `pull_request`, and each suite's `pytest.ini` collects
`forge_*.py`. `hypothesis` is in `pyproject.toml`'s dev dependencies.

## Findings

### C1 — Nothing routes the post-promotion edit of this repository's own two files
Severity: C
Location: design.md § Residuals, second line
Defect: the line says `.claude/commands/git-push.md` and `docs/ci-capacity-ladder.md` keep today's verbs "until the
release holding the verbs is promoted". But `prompts/update.txt` regenerates neither file (it names neither), so
switching them to `ci runs --sha` after the promotion is a hand edit. The ledger row the line names covers only
git-push.md's interim route.
Proposed-edit: replace "git-push.md's interim route `call actions/list-workflow-runs-for-repo --query
head_sha=<sha>` is a findings-ledger row." with "one findings-ledger row records git-push.md's interim route
`call actions/list-workflow-runs-for-repo --query head_sha=<sha>` and, after the promotion, `ci runs --sha` in both
files."

### C2 — The restated Rung 0 suffix does not say how an empty runner name prints
Severity: C
Location: design.md § D9, fourth bullet
Defect: shapes (B) and (C) of the Rung 0 table turn on an "empty" runner name. `_runner_suffix` prints that case as
`runner=(none)` (`ci.py` `NO_RUNNER`) and a missing label list as `labels=-` (`NO_LABELS`), and the restated
`[runner=<name> labels=<labels>]` mentions neither.
Proposed-edit: after "`[runner=<name> labels=<labels>]`" insert "(`runner=(none)` for an empty name, `labels=-` for
none)".

### C3 — The point the author flagged: AC-4.2's "send no further request" beside `--max-runs`
Severity: C
Location: requirements.md § AC-4.2; design.md § D6 steps 1 and 5
Defect: in D6 step 1, `--max-runs` is met at the run selection, and the verb then sends the selected runs' jobs
listings and log requests, as AC-3.1 and AC-3.2 require. Read literally, AC-4.2 forbids every request once a bound
is reached, which for the run bound would search nothing. The design reads the run bound as allowing no request for
a run past the searched ones, and the other three bounds as the step-5 checks. That is the reading AC-4.1 states
("bound the runs it searches"), and the AC-4.2 test oracle is D6's. No behaviour, CI or operational effect follows,
so the conflict is wording only.
Proposed-edit: in AC-4.2, replace "SHALL send no further request" with "SHALL send no request beyond the bound (for
the run bound, none for a run past the searched ones)".

CLEAN
