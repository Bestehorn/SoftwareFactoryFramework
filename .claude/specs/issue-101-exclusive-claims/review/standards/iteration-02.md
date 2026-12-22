# Standards review — design iteration 02 (delta)

Lane: standards. Delta `fc81e98..5856347` of `requirements.md` and `design.md`, the fix sites and DL-010 to DL-014.
Caps re-measured with `wc -c`: requirements.md 10,210 (≤ 20,000), design.md 37,417 (≤ 60,000). No toolchain file is
in § Files; the D10 rule change is made in the product file `clients/claude/rules/issue-tracking.md`
(`project-specific.md` rule 1).

## Iteration-01 findings

- B1 — RESOLVED. P4 is in `test/test_github_api_claim_label_properties.py` (`hypothesis`, X1); the payload bullet
  says "pytest only, cross-wrapper decision X1"; P4's Oracle cell reads "`hypothesis` (`test/`)"; § Files New lists
  the properties module. `hypothesis` is a declared dev dependency (`pyproject.toml`).
- B2 — RESOLVED. D2's lead: "One module, shipped as one text in both packages ... standard library only, importing
  neither package"; the colour and `resolve_claimer` moved to the commands modules; Testing Strategy pins "the two
  copies are byte-identical and import neither package". `claimer_host`/`claimer_run` raise
  `argparse.ArgumentTypeError`, standard library only.
- B3 — RESOLVED. D2's `claimer_host`/`claimer_run` are argparse `type` functions, exit 2 naming the option (the
  precedent `full_sha` in both `commands/_ci_contract.py` copies); only a defaulted host raises the claim error, exit 1;
  D4 routes `--claim-host` through `claimer_host`; D8 cites argparse's "the type converter is only applied if the
  default is a string" for the `None` defaults; AC-1.5 says "a given value as a usage error, UB-6". The GitLab
  package already refuses option values this way (`gitlab_api/commands/call.py`, `pipeline.py`).
- C1 — RESOLVED. `test/test_claim_texts.py` is gone from Testing Strategy, § Files and the AC-5 mapping row; the
  checks are `PRESENT_ROWS` rows and one span test in `test/test_wrapper_verb_instructions.py`.
- C2 — RESOLVED. D9: "each `run_together` decodes them as its own `run` does (GitLab: `STDOUT_ERRORS`,
  `STDERR_ERRORS`)"; both constants exist in `test/forge_gitlab/ephemeral.py`, and GitHub's `_invoke` decodes with
  `TEXT_ENCODING` (`test/forge/ephemeral.py`).
- C3 — RESOLVED. Operability "Rollout and breaking changes (`design-principles.md` §3)" flags the legacy-claim
  refusal, GitLab's release keeping other assignees, close-session Step 6 and the mixed-version and rollback cases.
- D1 — RESOLVED. D2 and D3 write `(*, claimer)`, `(*, description)`, `(*, host, run_id)` and
  `(*, labels, assignees, in_progress_label)`; D9's `run_together(*, argument_lists)` follows suit.

## New findings in the changed text

### C4 — Two payload test modules for one text, where the precedent pins both copies in one
Severity: C
Location: design.md § Testing Strategy (the `test_github_api_claim_label.py` / `test_gitlab_api_claim_label.py`
bullet); § Files New
Defect: With `claim_label.py` now one text (B2's fix), the bullet still names two modules for the same pins — byte
identity, import freedom, round trip, `CLAIM_STARTED_RE`, the prefix literal — so either both modules repeat them or
the split between them is unstated. The codebase pins a one-text module's two copies in ONE `test_github_api_*`
module: `src/payload/test/test_github_api_ci_contract.py` ("What is pinned, on each copy: the two copies ... are
byte-identical") and `test_github_api_comment_marker.py` (`GITHUB_COPY`, `GITLAB_COPY`, one `read_bytes` equality);
`test_gitlab_api_comment_marker.py` exists only for the GitLab wrapper's own marking, which for this change lives in
`test_gitlab_wrapper_compat.py`.
Proposed-edit: Restate the bullet's lead as "`src/payload/test/test_github_api_claim_label.py` (pytest only,
cross-wrapper decision X1), as `test_github_api_comment_marker.py` pins `comment_marker.py`: each copy loaded by path
inside the test body (`_load_by_path`): ..." (the rest unchanged); delete `src/payload/test/test_gitlab_api_claim_label.py`
from § Files New.

No other changed text violates a rule: the new type functions follow `full_sha`'s positional argparse-`type`
signature; `test/test_forge_support.py` and `test/test_forge_gitlab_support.py` already import `subprocess` and
replace it with a recorder (`_fake_subprocess_run`), so the `Popen` recorder follows them; the properties module
follows `test/test_github_api_comment_marker_properties.py`'s name and placement; `issues/delete-label` and
`plan#delete-a-project-label` are in neither `DESTRUCTIVE_OPERATIONS` (`github_api/commands/call.py`,
`gitlab_api/commands/call.py`), as Operability states.

CLEAN

Verdict: READY
A: 0 B: 0 C: 1 D: 0
