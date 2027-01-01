# Standards review — iteration 01 — issue #191 (tier M)

Lane: standards. Subject: `requirements.md`, `design.md` (DL-001 to DL-013). Checked against `.claude/rules/`
(coding-standards, tech-stack, dependencies, file-organization, no-environment-vars, use-git-wrapper-scripts,
project-specific, design-principles, post-activity, proportionality, document-user-prompts), `CLAUDE.md` "This
project", and the conventions of `install_mode.py`, `github_wrapper.py` / `gitlab_wrapper.py` `_refuse_no_commit`,
`github_api/commands/claim.py`, `gitlab_api/commands/issue.py`, `claim_label.py`, `hooklib.py`, `gate_claim.py`,
`test/forge*/ephemeral.py` and Rule 8 of `prompts/setup-claude.txt`.

Conforming, no finding: every changed file is product or project test (`src/`, `clients/`, `prompts/`, `test/`); none
is a `config/toolchain.json` destination. The list verb lives in `commands/claim.py`, as the `github_wrapper.py`
docstring's "A verb of an existing group is added by that group's module" requires. Keyword-only signatures, reused
exceptions (`ModeRecordError`, `GitHubAPIError`, `GitLabNoCommitRefusedError`), hooklib twin constants with a comment
naming the twin and the agreement test, the frozen dataclass, standard library only, Hypothesis already a declared dev
dependency, no environment variable, forge reads through the wrapper and `git ls-remote` as the forge suites already
do, ephemeral `sff-test-*` create and delete in the support modules only.

### B1 — The design's change list omits the documentation the change makes false
Severity: B
Location: design.md § Overview (the piece table); § C3; § C4
Defect: The only documentation the design updates is `install_mode.py`'s docstring and `gate_claim.py`'s, yet C1 to C5
  make these statements false: `docs/forLLMConsumption.md` — the `src/hooks/` bullet ("`gate_claim.py` allows an
  issue's worktree without a tracker claim"), the `install_mode.py` bullet (`get`/`set` without `claims`), the
  `github_api/` and `gitlab_api/` bullets (`start-issue`, `release-issue`, `issue start`, `issue release` refused in
  every no-commit install, "an unreadable mode record refuses them all") and the claim-label bullet; the module
  docstring of `github_wrapper.py` ("The no-commit install" paragraph: the same refused list, and "Every other
  subcommand is classified from its parsed arguments alone, reading no record", which `CLAIMS_READ` contradicts); the
  module docstring of `gitlab_wrapper.py` (its "The no-commit install" paragraph); the module docstrings of
  `github_api/commands/claim.py` (the per-verb request account) and `gitlab_api/commands/issue.py` (the verb synopsis,
  which gains `issue claims`).
Material-because: unmaintainable-by-rule `post-activity.md` — item 3 "Update docs in `docs/` for any changes. Keep
  `docs/forLLMConsumption.md` current", item 4 "Flag deviations between docs and implementation"; the comparable
  designs list the map as a changed file (#174 design file table row `docs/forLLMConsumption.md`; #170, #171, #177).
Proposed-edit: add to the Overview table the row
  `| C9 Documentation | docs/forLLMConsumption.md; the module docstrings of github_wrapper.py, gitlab_wrapper.py,
  github_api/commands/claim.py and gitlab_api/commands/issue.py | the claims member and get --claims (the
  install_mode.py bullet); the team branch of the claim verbs, the list verb, and the claim check and the list verb
  reading the record (the github_api/, gitlab_api/ and claim-label bullets, each wrapper's no-commit paragraph, the
  claim modules' verb accounts); the gate's team branch (the src/hooks/ bullet); the map kept under its cap |`.

### C1 — A failing `install_mode` import now refuses the two reads, unflagged
Severity: C
Location: design.md § C3 `_refuse_no_commit` step 1 (and § C4 "Steps 1 to 3 are C3's")
Defect: "A failing import refuses as today" now applies to `CLAIMS_READ` (the claim check, the list verb), which #172
  classified None and never imported for; DL-013 makes an unreadable record leave these reads on the target, but an
  import failure exits 2 for them, and § Deviations flagged names only the added record read
  (`design-principles.md` item 3: flag a behaviour change explicitly).
Material-because: a read of a committed install with a broken `install_mode.py` changes from a verdict to exit 2.
Proposed-edit: in C3 step 1 replace "A failing import refuses as today." with "A failing import refuses `REFUSED`,
  `OPENS_PULL` and `CLAIMS_WRITE` as today and returns None for `CLAIMS_READ`, as step 2 treats an unreadable record."

### D1 — A fifth copy of `GITHUB_MAX_PER_PAGE`
Severity: D
Location: design.md § C3 "The list verb"
Defect: The constant is already module-level in `_issue_list.py`, `issues.py`, `list_prs.py` and `pulls.py`;
  `claim.py` already imports `add_list_verb` from `_issue_list`.
Proposed-edit: "and `per_page` `_issue_list.GITHUB_MAX_PER_PAGE`".

## Residual candidates

- C: `prompts/setup-claude.txt`'s "In-progress claim" capability bullet (the wrapper verb list naming `issue start`
  "adds label + assigns" and `claim-check`) names no list verb and no team branch; it is not an AC-6.x site, so a
  restatement there is outside the ask → ledger row.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
A: 0 B: 1 C: 2 D: 1
