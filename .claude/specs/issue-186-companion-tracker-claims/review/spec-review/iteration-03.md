# Design review — iteration 03 (delta) — lane spec-review (issue #186, tier M)

## Iteration 02 and S1–S5

| Item | Status | Text that shows it |
|---|---|---|
| B1 / S1 | FIXED; its sample classes are B1 below | AC-4.2 "every wrapper sample … that the lexer splits is decided as with no mode record"; "every sample the lexer cannot split whose raw text holds a create word (`UNSPLITTABLE_CREATE_TEMPLATES` and those rows of `BLOCK_TEMPLATES`), gets `_no_commit_refusal`'s answer"; "never from `CreateCall`" |
| C1 | FIXED; residue C3 below | Hypothesis "exactly where § Data reads the text as the scheme or scp form, whatever strategy drew it" |
| C2 | FIXED | C4 step 3 "`run_git(directory=Path.cwd(), args=GET_ORIGIN_URL)` … a failed read or a URL the grammar refuses offers no second host, and `gitlab.hostname`'s alone is compared" |
| C3 | FIXED | C7 work-issue "releases with `release-issue <X> --run-id <run id>` (GitLab `issue release <X> --run-id <run id>`)"; AC-7.1 "each with the site's issue letter" |
| C4 | FIXED | C7 continue-work "the claiming run's `RUN_ID:` as `<run id>`" |
| D1 | FIXED | AC-1.1 "after the two reads that tell the companion from the target (AC-3.2)" |
| S2 | FIXED; where it searches is B2 below | AC-7.1 "only that text, never the rest of the site, is searched" |
| S3 | FIXED | AC-3.2 property's GitLab `git@ssh.<h>:` clause; mapping `test_a_companion_on_the_target_origin_host_is_named` |
| S4 | FIXED | § Residuals: the pointer line first; ten physical lines, S5's line included |
| S5 | FIXED | C3/C4 step 6 `full_name` / `path_with_namespace` clauses; § Error handling `{problem}` and its row; § Security (1) and Fail direction; § Deviations "(DL-012)"; AC-3.2 clause; § Residuals former-name line |

The S5 check agrees with § Error handling (the uncompared row names "or the companion answers a name its `origin` does not hold"), § Security Considerations and the AC-3.2 property; C1 and C2 below are clarifications of it.

### B1 — AC-4.2's property puts a `BLOCK_TEMPLATES` sample in both classes
Severity: B
Location: design.md § Correctness Properties AC-4.2; § C6
Defect: `second-create-call-in-the-eval-string-of-a-create-call` (`eval <wrapper create> --body-file good.md ';' gh issue create -t t -b plain`) holds a wrapper create AND a `gh` create (`gate_filing._nested_commands`: "`eval <create call> ';' <create call>` has both judged"), so it is a "wrapper sample … decided as with no mode record" (the provenance refusal, `_refusal`) and a "`gh`/`glab` sample" (`_no_commit_refusal`) at once; C6 gives it `_no_commit_refusal` ("a command holding a `gh` or `glab` create call").
Material-because: AC-4.2 — `test_companion_mode_judges_a_create_by_its_provenance` holds that sample to two different decisions, so it is red on a gate built to C6 unless its author picks a class the property does not state.
Proposed-edit: AC-4.2 property → "in companion mode every sample of `ALLOW_TEMPLATES`, `BLOCK_TEMPLATES` and `FAIL_OPEN_CREATE_TEMPLATES` that the lexer splits and whose every create call is a wrapper's is decided as with no mode record (…); … every sample holding a `gh`/`glab` create call (`second-create-call-in-the-eval-string-of-a-create-call` among them), and every sample the lexer cannot split whose raw text holds a create word (…), gets `_no_commit_refusal`'s answer. The classes are read from the program word of each create call of the rendered sample (`gh`/`glab`, or a `*_wrapper.py` script), never from `CreateCall`."

### B2 — AC-7.1 finds a site "by its heading", but DL-013 puts `auto-work.md`'s texts under three
Severity: B
Location: design.md § Correctness Properties AC-7.1; § C7 intro and the `auto-work.md` row
Defect: the property searches only the Companion bound text of the site "found by its heading", while DL-013 gives a Companion bound text "at each place its row names", and `auto-work.md`'s places stand under three headings: non-negotiable 3 (claim span, `open issues`) under "# The five non-negotiables", "Keep issue N itself updated live" under "# Surviving a full context window", the ambiguous-issue drop (release span) under "# When you may stop"; the Companion bound text under any one of them lacks a phrase the row requires.
Material-because: AC-7.1 — `test_the_companion_tracker_at_each_site` is red for `auto-work.md` on a text built to C7, or drops its claim or its release clause.
Proposed-edit: "each site holds C7's **Companion bound** text at each place its C7 row names, each found under the heading or lead that place stands under (each sentence or bullet, from its `Companion bound` lead to its end), and only those texts, taken together and never the rest of the site, are searched for the phrases of its C7 row".

### C1 — A former name of the target meets two step-6 outcomes
Severity: C
Location: design.md § C3 step 6 (C4 step 6 inherits it)
Defect: a companion `origin` naming a former name of the target answers the target's `id` AND a `full_name` its `origin` does not hold; the text lists both outcomes with no order, and AC-3.2's "by a former name, the two reads only" holds only where both reads are made and the `id`s decide first.
Proposed-edit: after "Equal `id`s are `COMPANION_TARGET_REFUSAL`" insert ", judged after both reads and before the name, so a former name of the target is `COMPANION_TARGET_REFUSAL`".

### C2 — The name check's place beside the shared helper is unstated
Severity: C
Location: design.md § C3 step 6
Defect: `_repository_id` answers only the `id`, and `_compare_with_target` is also the claims caller's; a `full_name` check inside it would refuse a #191 claims place recorded by a former name (UB-2).
Proposed-edit: "…; the `full_name` check is the companion caller's, on the companion answer, outside `_compare_with_target`, which keeps #191's comparison".

### C3 — The grammar oracle omits § Data's empty host
Severity: C
Location: design.md Hypothesis `test_remote_location_reads_the_url_grammar`; § Data, the origin grammar
Defect: with local-path draws now judged by the oracle ("whatever strategy drew it"), its condition names parts and their count but not § Data's "None where the host is empty" (a scheme-form read of `<letter>:///o/r` has an empty authority).
Proposed-edit: "…, whatever strategy drew it, the host is not empty, every part is a name and there are two or more, else None, …".

Residuals: none proposed.

Verdict: NOT-READY (0 A, 2 B)
