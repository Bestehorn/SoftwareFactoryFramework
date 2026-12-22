# Standards review — design iteration 01

Lane: standards. Under the tier-M caps; no line numbers or measurements; no toolchain file in § Files.

### B1 — Hypothesis property test placed in the shipped suite
Severity: B
Location: design.md § Testing Strategy (the `test_github_api_claim_label.py` / `test_gitlab_api_claim_label.py` bullet); § Correctness Properties P4; § Files
Defect: P4's `hypothesis` test is put in `src/payload/test/`, which ships to projects; every shipped suite is pytest-only and Hypothesis properties live in `test/` (cross-wrapper decision X1).
Evidence: `tech-stack.md` § Core ("only the test suites need pytest"); `dependencies.md` rule 1; `test/test_github_api_comment_marker_properties.py` module docstring ("Hypothesis is a dev dependency, so this module lives in `test/` and is never installed into a project (cross-wrapper decision X1)"); `src/payload/test/test_github_api_ci_contract.py` docstring ("pytest-only (cross-wrapper decision X1)"); no module under `src/` imports `hypothesis`.
Material-because: unmaintainable-by-rule `tech-stack.md` — an installed project's shipped suite would import a package outside its declared test needs.
Proposed-edit: Replace the bullet with "`src/payload/test/test_github_api_claim_label.py` and `test_gitlab_api_claim_label.py` (pytest-only, cross-wrapper decision X1): the description round trip and the refusal of ids outside the pattern by examples; the claim record text never matches `CLAIM_STARTED_RE` and carries the marker once; `CLAIM_LABEL_PREFIX` equals a test literal — AC-1.5, AC-3.6, UB-5, UB-6. `test/test_github_api_claim_label_properties.py`: P4 on both copies (`hypothesis`)." P4's Oracle cell: "`hypothesis`, `test/test_github_api_claim_label_properties.py`". § Files New: `test/test_github_api_claim_label_properties.py` in place of the property half of the two payload modules.

### B2 — `claim_label.py` cites the one-text precedent but cannot be one text
Severity: B
Location: design.md § D2 (the module's lead, the colour bullet, `resolve_claimer`)
Defect: D2 names `comment_marker.py` as its precedent, yet gives each copy its own colour constant and has `resolve_claimer` raise the package's error (importing `github_api.errors` / `gitlab_api.errors`), so the two copies of the claimer grammar differ and no test can pin them as one text.
Evidence: `github_api/comment_marker.py` docstring ("one text, shipped byte for byte ... imports the standard library only, nothing of either package"); the same pattern in `commands/_ci_contract.py` and `_search_contract.py`, pinned byte-identical by `src/payload/test/test_github_api_ci_contract.py`; `design-principles.md` §4; `coding-standards.md` §9.
Material-because: unmaintainable-by-rule `design-principles.md` — two unpinned copies of `CLAIMER_ID_RE`, `CLAIM_DESCRIPTION_FORMAT` and `CLAIM_RECORD_FORMAT` are free to diverge between the forges.
Proposed-edit: D2's lead: "One module, shipped as one text in both packages as `github_api/claim_label.py` and `gitlab_api/claim_label.py` (the precedent is `comment_marker.py`, issue #97 D1): standard library only, importing neither package; it holds:". Take the colour bullet and `resolve_claimer` out of the list into one sentence after it: "Each package's commands module (`claim.py`, `issue.py`) holds its claim label's colour constant and `resolve_claimer`, which raises the package's claim error." Testing Strategy, claim-label bullet: add "the two copies are byte-identical and import neither package".

### B3 — A malformed option value exits 1 where the wrappers' usage errors exit 2
Severity: B
Location: design.md § D2 (`resolve_claimer`), § D4 (`--claim-host` "checked like a claimer id"); requirements.md AC-1.5 with UB-6
Defect: A given `--host`, `--run-id` or `--claim-host` outside `CLAIMER_ID_RE` exits 1 from the handler. The wrappers refuse every malformed option value in the parser instead, with exit 2 naming the argument, and UB-6 keeps usage errors at exit 2.
Evidence: `github_api/commands/_ci_contract.py` `full_sha`, `positive_count` (`argparse.ArgumentTypeError`, `EXIT_USAGE`); `_search_contract.py` `start_instant`; `call.py` `assignment`; `.claude/specs/ci-runs-full-sha/change.md` (a short `--sha` exits 2); `claim.py` `_add_issue_number_argument` (`type=int`: `start-issue x` already exits 2).
Material-because: UB-6 — one verb would answer malformed arguments with exit 2 (the issue number) or exit 1 (the new options).
Proposed-edit: In D2 replace "a given or defaulted id outside `CLAIMER_ID_RE` or its length raises the package's claim error naming the option (`GitHubAPIError`, `GitLabClaimError`: exit 1, nothing written; AC-1.5)" with "a given value outside `CLAIMER_ID_RE` or its length is refused by the parser through an argparse `type` (`claimer_id` in `claim_label.py`, the precedent `_ci_contract.full_sha`), exit 2 naming the option; a defaulted host outside them raises the package's claim error naming `--host`, exit 1; nothing is written either way (AC-1.5, UB-6)". D8's `None` defaults stay (argparse applies `type` to string defaults only).

### C1 — `test/test_claim_texts.py` repeats the PRESENT-row mechanism
Severity: C
Location: design.md § Testing Strategy (`test/test_claim_texts.py`); § Files New; § Acceptance Criteria Mapping, AC-5 row
Defect: "each D10 site's verb carries `--run-id`" is what `PRESENT_ROWS` / `test_a_site_names_the_forge_spelling` of `test/test_wrapper_verb_instructions.py` checks for these same files (issues #84 and #85 added their rows there), and that module is already in § Files Changed.
Proposed-edit: "`test/test_wrapper_verb_instructions.py`: one `PRESENT_ROWS` row per D10 site naming its verb with `--run-id`, and a test that no code span in the D10 files runs a start or release verb with an argument but without it — AC-5.1, AC-5.2"; delete `test/test_claim_texts.py` from § Files New; in the AC-5 mapping row put `test/test_wrapper_verb_instructions.py` in its place.

### C2 — GitLab `run_together` reuses a text-mode process helper
Severity: C
Location: design.md § D9, Concurrency bullet
Defect: GitLab's `SubprocessWrapperRunner.run` (`test/forge_gitlab/ephemeral.py`) does not use `_invoke`: it captures bytes and decodes standard output with `surrogateescape`. Reusing `_invoke_together`, which sits beside GitHub's text-mode `_invoke`, gives GitLab's `run_together` a different decoding from its `run`.
Proposed-edit: Append to the bullet: "GitLab's `run_together` decodes each process's streams as its `run` does."

### C3 — The breaking changes are described but not flagged as breaking
Severity: C
Location: design.md § Operability, Rollout bullet
Defect: `design-principles.md` §3 requires a breaking change to be flagged explicitly. The start's refusal of a same-login legacy claim, GitLab's `issue release` keeping other assignees and close-session Step 6 moving to the release verb change what callers observe; Rollout names only the first, not as breaking.
Proposed-edit: "Breaking changes (`design-principles.md` §3): a claim made by a wrapper before this change is a legacy claim, which a new start refuses until it is released, or forced on GitHub (D6); GitLab's `issue release` keeps other assignees (AC-3.3); the texts' Step 6 releases with the release verb (D10)."

### D1 — Signatures written positionally
Severity: D
Location: design.md § D2, § D3
Defect: `resolve_claimer(host, run_id)`, `description_of(claimer)`, `claimer_of(description)` and `carries_legacy_claim(labels, assignees, in_progress_label)` read as positional. Every function of both packages is keyword-only and called with named parameters (`coding-standards.md` §4; `claim.py`, `comment_marker.py`).
Proposed-edit: Write them `(*, host, run_id)`, `(*, claimer)`, `(*, description)` and `(*, labels, assignees, in_progress_label)`.

NOT-CLEAN (0 A, 3 B)

Verdict: NOT-READY
A: 0 B: 3 C: 3 D: 1
