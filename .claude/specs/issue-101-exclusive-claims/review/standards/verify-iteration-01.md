# Standards review — VERIFY iteration 01 (implemented diff)

Lane: standards. Diff `9e52239..9b0d08a` (HEAD `9b0d08ac`), files read at HEAD with `git show`.

What the launcher asked for and found conformant:

- No toolchain file changed: none of the diff's paths is in `config/toolchain.json` `files`.
- The two `claim_label.py` copies are one blob and import the standard library only.
- `ruff check` and `ruff format --check` pass on all 19 changed `.py` files.
- No `print(`, `os.path`, relative import, environment access, skip/xfail or literal JSON-key subscript on an added
  line.
- No AI attribution in the 12 commit messages.
- The Claude and Kiro copies of the orchestrator, auto-work and close-session change the same sites with
  `--run-id <run id>`.
- D2, D4, D7 and D8 are implemented as designed: the `None` defaults, the retire by `label_id`, the steward's label
  `DELETE` first, and the `STEP_6_CLAUDE` rows.

## Findings

### B1 — A positional `json.dumps` call in the shipped GitHub claim command
Severity: B
Location: `src/payload/scripts/github_api/commands/claim.py` § `_holder_text`
Defect: `return f"no claimer (its description is {json.dumps(label.description)})"` passes `obj` positionally. Every
sibling commands module names it: `commands/call.py` `json.dumps(obj=name)`, `commands/issues.py`
`json.dumps(obj=needle)`, `commands/_common.py` `print_json` (`json.dumps(obj=value, indent=JSON_INDENT)`).
Material-because: unmaintainable-by-rule `coding-standards.md`. Rule 4 says "Named parameters at all call sites.", and
`json.dumps` takes `obj=`.
Proposed-edit: in `_holder_text`, replace `json.dumps(label.description)` with `json.dumps(obj=label.description)`.

### B2 — A commit subject over the 72-character limit
Severity: B
Location: commit `9cf2c6b` (Wave 1) § subject line
Defect: "Add the claim label module, the steward label retire and the concurrent forge runner" is 84 characters. The
other eleven subjects in the range run from 32 to 70.
Material-because: unmaintainable-by-rule `no-ai-attribution.md`: "commit subjects imperative, ≤72 chars, describing
the change".
Proposed-edit: reword the subject to "Add the claim label module, steward label retire and race runner" (64 characters)
and leave the body unchanged. `git branch -r --contains 9cf2c6b` answers `origin/issue-101-exclusive-claims`, so the
commit is pushed. The reword rewrites pushed history and needs a force push of the feature branch, which is
`continuous-work.md` Proven Exception 1. If that is not taken, the conductor records the rejection in the decision
log.

### C1 — GitLab claim errors pass their message positionally
Severity: C
Location: `src/payload/scripts/gitlab_api/commands/issue.py` § `resolve_claimer`, `_refuse_not_open`,
`_refuse_foreign_assignee`, `_refuse_legacy_claim`, `_refuse_unless_named`, `_verify_claim_label`, `_integer_id`
Defect: Eight added or changed raises pass their message positionally. Examples: `GitLabClaimError(f"issue #{iid} is
held elsewhere: …")` and `GitLabAPIError(f"{operation_id} answered a {kind} without an integer {FIELD_ID!r}")`.
Rule 4 asks for names, and `GitLabAPIError.__init__(self, message, status_code=0, details=None)` accepts `message=`.
The package's own convention points the other way: no `GitLabAPIError`/`GitLabClaimError` call at `9e52239` names
its message (in `transport.py`, `registry.py`, `pipeline.py`, `container_registry.py`, `_issue_search.py` or
`issue.py`). Only the shared `_ci_contract` exceptions (`CiUsageError(message=…)`) do. The rule and the package
convention disagree, so this is ambiguous conformance.
Proposed-edit: none in this change. Naming only the new sites would split one module's style, so a package-wide
`message=` pass is a findings-ledger row.

### D1 — The GitLab claimer options' help is shorter than GitHub's
Severity: D
Location: `src/payload/scripts/gitlab_api/commands/issue.py` § `_add_claimer_options`; `github_api/commands/claim.py`
§ `HOST_HELP`, `RUN_ID_HELP`
Defect: GitHub's help states the id alphabet and the cap. GitLab's says only "the claimer's host id (default: this
machine's host name)". Behaviour is the same on both sides, because `claim_label._claimer_id`'s exit-2 message names
the alphabet and the cap.
Proposed-edit: append ": ASCII letters, digits, '.', '_' and '-', starting with a letter or digit" and the cap to the
two GitLab help strings.

## Residuals

- These sites still name `issue start <N>` without `--run-id`:
  - `prompts/setup-claude.txt`: Part 13.1b item 1, Part 13.1c item 3, and the deterministic-claim paragraph.
  - `prompts/setup-kiro.txt`: the `@auto-work` five-non-negotiables paragraph.

  D10 leaves them unchanged ("no statement there becomes false"). They describe the installed texts, which carry
  `--run-id`, and a claim made without it is run `unnamed` (R8). They break no rule.

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY
A: 0 B: 2 C: 1 D: 1
