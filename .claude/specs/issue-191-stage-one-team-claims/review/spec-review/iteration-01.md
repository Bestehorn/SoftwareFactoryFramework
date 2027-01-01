# Spec review, iteration 01 — issue #191 (tier M, design review, lane spec-review)

### B1 — GitLab cannot give AC-2.2's "the claim label where the re-read shows none"
Severity: B
Location: requirements.md § AC-2.2, § AC-7.1; design.md § C4 "The team branch" (start), § Testing Strategy AC-2.2 row
Defect: C4's team start calls `_acquire` unchanged. When the create fails and the re-read shows no label, `_acquire` raises the create's own error again (`gitlab_api/commands/issue.py` `_acquire`, "absent, the create's error is raised"). That error is the transport's `<method> <url> answered <status>` line for `/projects/:id/labels`, which holds no label name, and the GitLab race judge (`test/forge_gitlab/forge_claim_race.py` `_refusal_problem`, `TRANSPORT_ANSWER`) does not count it as naming the label. But AC-2.2 and AC-7.1 require that refusal to name the claim label in both wrappers, and the AC-2.2 row `test_team_start_loses_a_concurrent_create` is not limited to GitHub. GitHub has `_refuse_unreadable_taken_label` for this case; GitLab has nothing like it.
Material-because: AC-2.2 is contradicted on GitLab, and the test paired with it cannot pass against C4 as written.
Proposed-edit: in AC-2.2 and AC-7.1, replace "or the claim label where the claims place's re-read shows none" with "or, where the claims place's re-read shows none, the claim label (GitHub, `_refuse_unreadable_taken_label`) or the create's own error (GitLab, `_acquire` as #101 leaves it)". In the AC-2.2 test row, after "or shows none, and the refusal names the claim label", add "(GitHub; GitLab raises the create's error)".

### C1 — AC-2.5's bad-`claims` clause does not say it applies only to a no-commit record
Severity: C
Location: requirements.md § AC-2.5, first sentence
Defect: "or its `claims` member is not a claims place" covers every record. Design C3 step 2 returns None for a `committed` record before it calls `read_claims` (UB-1). So a hand-written `{"mode": "committed", "claims": 5}` makes start claim on the target. That breaks the literal wording of AC-2.5, while UB-1 holds.
Proposed-edit: "IF the working directory's mode record cannot be read, or it holds `no-commit` and its `claims` member is not a claims place (AC-1.3), THEN …".

### C2 — No work text says what to do when `get --claims` exits 1, and the gate allows
Severity: C
Location: requirements.md § AC-6.1; design.md § C6 (the clause before the table), § Security Considerations "Fail direction"
Defect: take a readable `no-commit` record whose `claims` member is bad. `get --claims` exits 1 (AC-1.3) and `recorded_claims_place` returns None (AC-4.2). C5 then allows the worktree without running the wrapper, while start and release exit 2. AC-6.1 and C6 cover only "prints a place" and "prints none". "Fail direction" covers only an unreadable record.
Proposed-edit: add to AC-6.1 and to C6's clause: "Any other exit of `get --claims` stops the claim step, its standard error quoted, and the issue is not taken." Add to "Fail direction": "A bad `claims` member under a readable `no-commit` mode: the gate allows (AC-4.2), and the work text stops at `get --claims`."

### C3 — The hint for a label naming no claimer names a `call` that is refused and that addresses the target
Severity: C
Location: design.md § C3 `_team_start` (`_refuse_held_claim_label`), § C4 start (`_refuse_unless_named`)
Defect: both refusals append `_retire_hint`. For a label naming no claimer, that hint tells the operator to run `call issues/delete-label --path name=sff-claim-<N>` (GitLab `call plan#delete-a-project-label --path label_id=<id>`). In a no-commit install that `call` is refused (UB-3), and with no `--path owner=`/`repo=` (GitLab `id=`) it addresses the target, not the claims place.
Proposed-edit: add to C3 and C4: "In team mode, the hint for a label naming no claimer names the claims place and says that a person who can write there deletes the label there; the `call` form is not printed."

### C4 — A failing `install_mode` import now refuses the claim check in every install
Severity: C
Location: design.md § C3 `_refuse_no_commit` step 1 ("A failing import refuses as today"); § C4 ("Steps 1 to 3 are C3's")
Defect: `claim-check` was kind None and never imported `install_mode`. As `CLAIMS_READ`, a failing import makes it exit 2 in a committed install too. The gate then allows with its no-verdict note where it used to block. This goes against UB-1 and against DL-013's rule that a read goes on reading.
Proposed-edit: "A failing import refuses `REFUSED`, `OPENS_PULL` and `CLAIMS_WRITE` as today, and returns None for `CLAIMS_READ`."

### C5 — Under the test marker, a malformed GitHub place is refused without naming the marker
Severity: C
Location: design.md § C3 `_refuse_no_commit` steps 4 and 5; requirements.md § AC-5.1
Defect: step 4 (the form check) runs before step 5 (the marker check). With the marker set, the place `a/b/c` gets the form line, which does not name the test marker. AC-5.1 requires the marker to be named for every place that is not an `sff-test-*` repository. The AC-5.1 row tests only `owner/real`.
Proposed-edit: swap steps 4 and 5, so the marker step comes first and judges the last `/`-separated part of the place. C4 already puts its marker step first.

### D1 — "decimal number" and "ASCII digits" describe the same value differently
Severity: D
Location: requirements.md § AC-1.2
Proposed-edit: "nor a string of ASCII digits" (the words of `CLAIMS_PLACE_RE` and the AC-1.2 oracle).

### D2 — UB-4 reads as if `--strict` re-claims
Severity: D
Location: requirements.md § UB-4
Proposed-edit: "the refusal of a re-claim under `--strict`".

## Residual candidates (outside the ask, not findings)

- GitHub documents fine-grained tokens as not supporting "repositories where the user is an outside or repository collaborator" (docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens). Rule 8 names only the single-owner limit (AC-6.3). Ledger.
- A GitLab claims place that names the target by a former path (GitLab redirects renamed projects) passes C4's text check. This is the GitLab twin of the GitHub residual in design § Residuals. Ledger.
- `gate_claim.run`'s block message names `issue start <N>` without `--run-id`. This exists today in every install. Ledger.

Verdict: NOT-READY
A: 0 B: 1 C: 5 D: 2
