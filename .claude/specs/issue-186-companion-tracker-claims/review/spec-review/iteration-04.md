# Design review — iteration 04 (delta, last of tier M) — lane spec-review (issue #186)

## Iteration 03 findings and T1–T3

| Item | Status | Text that shows it |
|---|---|---|
| B1 / T1 | FIXED | AC-4.2 "The classes are read from each sample's template …: a template holding `GH_PLAIN`, `gh issue` or `glab issue` is a `gh`/`glab` sample wherever that text stands (… or after a wrapper create, as in `second-create-call-in-the-eval-string-of-a-create-call`); one the lexer splits that holds a wrapper script and no such text … is a wrapper sample" |
| B2 / T2 | FIXED | AC-7.1 "at each place its C7 row names, each found under the heading or lead that place stands under …, and only those texts, taken together …, are searched" |
| T3 | FIXED | AC-1.1 property "the name comparison ignoring case (C3, C4 step 6) …"; mapping row adds `test_a_companion_named_in_other_case_runs_the_verb` (both new wrapper modules); DL-015 keeps requirements.md AC-1.1 frozen |
| C1 | FIXED | C3 step 6 "judged after both reads and before the name, so a former name of the target is `COMPANION_TARGET_REFUSAL`"; C4 step 6 "judged as C3's, before the name" |
| C2 | FIXED; residue C1 below | C3 step 6 "The `full_name` check is the companion caller's, on the companion answer, outside `_compare_with_target`" |
| C3 | FIXED | Hypothesis "… whatever strategy drew it, the host is not empty, every part is a name and there are two or more, else None" |

T1 checked against the gate and its tables. Every `gh`/`glab` row of `ALLOW_TEMPLATES` and `BLOCK_TEMPLATES` holds
`gh issue` or `glab issue` as text (`glab-behind-exec-with-a-name`, `issue-create-split-by-continuation` included).
None of the three tables holds `gh issue` text that `gate_filing._create_calls` does not find as a `gh` create. So the
template rule and C6 agree on every row. `second-create-call-in-the-eval-string-of-a-create-call` produces a wrapper
`CreateCall` at depth 0 and a `gh` one inside the `eval` string (`_nested_commands`), and both give it
`_no_commit_refusal`. The depth-limit rows (`nested-past-the-depth-limit`,
`past-the-depth-limit-whatever-the-innermost-command`) raise `UnsplittableCommandError` at `MAX_NESTING`. In the test
file's vocabulary the lexer does not split them (`lexer_splits`: "commands nested in it included"; the depth rows of
`UNSPLITTABLE_CREATE_TEMPLATES`), so they are in the unsplittable class. `run`'s first site gives them
`_no_commit_refusal`, as C6 states. A sample with no create call and neither text
(`create-issue-inside-a-longer-word-reads-all-words`) is in neither class. `run` allows it in both modes because
`calls` is empty, so no test expectation conflicts.

T2 checked against `clients/claude/commands/auto-work.md`. Its three places stand under "# The five non-negotiables",
"# Surviving a full context window" ("Keep issue N itself updated live") and "# When you may stop". Taken together,
the revised search finds the row's claim span, release span, `open issues` and `companion issue`.

T3: the in-process wrapper tests set the marker only where a test sets `sys._xoptions`
(`github_api/commands/_common.marker_set`). So an other-case companion is not caught by AC-8.1's prefix check in
`test_a_companion_named_in_other_case_runs_the_verb`.

No revised text introduces an A or a B.

### C1 — Where the companion caller gets the answer it checks
Severity: C
Location: design.md § C3 step 6
Defect: `_compare_with_target` is factored from `_refuse_the_target_as_claims`, whose reads go through
`_repository_id`. That helper returns only the integer `id` (`github_wrapper._repository_id`: `return identifier`). The
text places the `full_name` check "on the companion answer, outside `_compare_with_target`" but does not say how that
answer reaches the caller. An implementer can send a third `repos/get`, which "no read after the one that failed" and
AC-3.2's "the two reads only" do not foresee.
Proposed-edit: after "outside `_compare_with_target`" insert ", which hands the companion caller the body of its first
read, so no third read is sent".

### C2 — "never from … the gate's parse" beside "the lexer splits"
Severity: C
Location: design.md § Correctness Properties AC-4.2
Defect: the class sentence says the classes are "never from … `CreateCall` or the gate's parse". The wrapper class
then turns on whether "the lexer splits" a sample. The test file decides that with `lexer_splits`, which calls
`gate_filing._create_calls`. A by-name reading of "those rows of `BLOCK_TEMPLATES`" that misses
`nested-past-the-depth-limit` would hold it to the provenance refusal, not to `_no_commit_refusal`.
Proposed-edit: "never from the rendered sample's first word or `CreateCall`; whether the lexer splits a sample is
`lexer_splits`'s answer, so the depth-limit rows of `BLOCK_TEMPLATES` are among those it cannot split".

### D1 — AC-1.1 property's appended clause does not parse
Severity: D
Location: design.md § Correctness Properties AC-1.1
Defect: "…; the name comparison ignoring case (C3, C4 step 6), so for a companion whose `origin` spells …" has no verb.
Proposed-edit: "…, and the same holds, since the name comparison ignores case (C3, C4 step 6), for a companion whose
`origin` spells …".

Residuals: none proposed.

Counts: 0 A, 0 B, 2 C, 1 D.

Verdict: READY
