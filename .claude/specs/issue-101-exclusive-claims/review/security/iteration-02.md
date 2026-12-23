# Security review — issue #101, design iteration 02

Lane: security. Delta `fc81e98..5856347` of requirements.md and design.md: the fix sites and the changed text.

## Iteration-01 findings

- C1 (the host id disclosure) — RESOLVED: design.md § Security Considerations "Disclosure" carries the proposed text.
- C2 (`CLAIMER_ID_RE`, ASCII and whole-string) — RESOLVED: D2 gives `[A-Za-z0-9][A-Za-z0-9._-]*` (ASCII only) under
  `re.fullmatch`; "Input handling" says "(ASCII, whole string)"; DL-011.
- D1 (the permissions in the trust bullet) — RESOLVED: "Trust" names GitHub Issues write or Pull requests write and
  GitLab Planner or above, which is D1's role list.

## New findings

### C3 — `claimer_of` is not bounded to what `claimer_host` and `claimer_run` accept
Severity: C
Location: design.md § D2 (`claimer_of`, `CLAIM_DESCRIPTION_RE`); § Operability "A stuck claim"
Defect: D2 now bounds a given id by `CLAIMER_ID_RE` and two separate caps. It says only that `CLAIM_DESCRIPTION_RE`
is a whole-string pattern, not that its host and run are `CLAIMER_ID_RE` within those caps. A label description is
forge data that any label manager can write (§ Security Considerations "Trust"). `host=<a 70-character name> run=x`
fits GitHub's 100 characters, can read back as a claimer, and `claimer_host` refuses it with exit 2. The new
stuck-claim route sends a label that names a claimer to `--claim-host H`, which then cannot name this one. It offers
the delete only for "a label whose description names no claimer". The text a refusal repeats as "the holder" is
bounded by nothing the design states.
Evidence: design.md D2 (the `Claimer`, `CLAIMER_ID_RE` and `claimer_host` bullets); D3 table row 2 ("refuse, naming
the holder"); Operability ("a label whose description names no claimer only by deleting it"); requirements.md
AC-3.2 and AC-3.5 ("no claimer the wrapper can read").
Proposed-edit: in D2, replace "reads it back with the whole-string pattern `CLAIM_DESCRIPTION_RE` and answers `None`
for a description that names no claimer." with "reads it back with the whole-string pattern `CLAIM_DESCRIPTION_RE`,
whose host and run are `CLAIMER_ID_RE` within their caps, and answers `None` for any other description, so every
claimer it reads is one that `claimer_host` and `claimer_run` accept."

### C4 — The disclosure offers a choice the texts do not give, and leaves out that the comment stays
Severity: C
Location: design.md § Security Considerations "Disclosure"
Defect: "An operator who does not want the host name made public passes `--host`" covers only a verb run by hand.
Every D10 site passes `--run-id` alone, so every claim an agent makes publishes the machine's host name. The claim
record comment also stays on the issue after the claim ends. D4 and D7 delete only the label, and on GitHub
`call issues/delete-comment` is refused outside `sff-test-*` repositories. The sentence describes a control the main
path does not have. A host name of the `<instance-id>.<region>.compute.internal` form that DL-011 cites publishes the
instance and its region.
Evidence: design.md D10 ("Every site below runs its verb with `--run-id <run id>`"); D4 table and D7 (no comment
write); `src/payload/scripts/github_api/commands/call.py` `DESTRUCTIVE_OPERATIONS` (`issues/delete-comment`); DL-011
Alternatives.
Proposed-edit: replace "An operator who does not want the host name made public passes `--host`." with "The texts
pass no `--host` (D10), so every claim they make publishes the host name. The claim record comment stays on the issue
after the claim ends, as no verb deletes it. A verb run by hand with `--host` publishes that id instead."

## Checked with no finding

- The stuck-claim delete route: `issues/delete-label` (`github_api/families/issues.py`) and
  `plan#delete-a-project-label` (`gitlab_api/families/plan.py`) exist and are in neither `DESTRUCTIVE_OPERATIONS`
  map, so the Operability statement is true. The verbs' own deletion scope ("Deletion") is unchanged.
- D7's `404`: `merge_steward.py` `http_json` answers `{}` for a `DELETE` that gets `404`.
- The parser errors: `argparse.ArgumentTypeError`, as in the precedent `_ci_contract.full_sha`, which repeats the
  value with `!r`. The value is the caller's own input and holds no secret.
- `_invoke_together`: argv as a list, with no shell and no `env` (as `_invoke` does), and every started process
  killed and waited for when one fails to start or times out. The wrappers read their tokens from the clone's
  `credentials/github-pat.txt` and `config/gitlab.json` (`ephemeral.py` `_write_clone_credential`,
  `_write_clone_config`), so no argv and no `ForgeCommandError` text holds a token.

Verdict: READY
A: 0 B: 0 C: 2 D: 0
