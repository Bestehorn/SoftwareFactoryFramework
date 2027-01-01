# Design review — iteration 02 (delta) — lane spec-review (issue #186, tier M)

## Iteration 01 and R1–R10

| Item | Status | Text that shows it |
|---|---|---|
| B1 / R1 | FIXED; its new property is B1 below | AC-4.2 "judge every issue-create call of `github_wrapper.py` or `gitlab_wrapper.py` … CONTINUE TO refuse a `gh` or `glab` issue-create call, and an unsplittable command"; C6 "Two cases keep `_no_commit_refusal`"; Security (6); C7 rule row "judges a wrapper create by its provenance lines" |
| B2 / R2 | FIXED | AC-1.1 "sent to the companion after AC-3.2's two identity reads"; C3 step 6 "AC-1.1's requests are the verb's own, after them" |
| B3 / R3 | FIXED | C7 work-issue "X with no `Target:` line has no target item …", "with X's `Target:` URL where X has one" (discipline C: N's); intake "no `Target:` line where the dispatch gives none"; § Data |
| R4 | FIXED | AC-3.2 property "either identity read answered a 5xx, a 404 …"; mapping `test_an_uncompared_companion_refuses_every_tracker_verb` |
| R5 | FIXED | AC-7.1 phrase table; C7 rows name the verbs (DL-010) |
| R6 | FIXED | C9 text; § Files gains `github_api/commands/claim.py`, `gitlab_api/commands/issue.py` |
| R7 | FIXED | § Deviations flagged, the third-reader line |
| R8 | FIXED | C8 `_run_repository`, `_run_project`, as the bodies of `claims_repository` / `claims_project` are |
| R9 | FIXED | C8 steps 4 and 9 "keyed by kind and number" |
| R10 | FIXED | C4 step 3 "or that of the working directory's own `origin` … API requests still go only to `gitlab.hostname`"; § Data |
| C1 | FIXED | AC-2.1 "but a `call` whose path values name another repository or project"; its property |
| C2 | FIXED; residue C1 below | § Data "not a drive prefix `<letter>:`", "a drive-letter one included" |
| C3 | FIXED | C8 GitLab `config/gitlab.json` naming the target (`_write_clone_config`, `_exclude_config`) |
| C4 | FIXED | C3 step 2 "raised as `_bind_framework_root` raises it" |
| D1 | FIXED | design § Residuals Q001 line equals the requirements' |

### B1 — AC-4.2's property contradicts C6 on the unsplittable wrapper samples of `BLOCK_TEMPLATES`
Severity: B
Location: design.md § Correctness Properties AC-4.2; § C6; § Acceptance Criteria Mapping AC-4.2
Defect: the property decides "every wrapper sample of … `BLOCK_TEMPLATES` … as with no mode record", but `BLOCK_TEMPLATES` holds wrapper creates the lexer cannot split (`unsplittable-unclosed-quote-after-a-provenance-free-file`, `nested-past-the-depth-limit`): with no record they get the provenance refusal (`_raw_text_decision` → `_refusal`), under C6 `_no_commit_refusal` (the `UnsplittableCommandError` branch of `gate_filing.run`), so a gate built to C6 fails `test_companion_mode_judges_a_create_by_its_provenance`.
Evidence: `src/hooks/tests/test_gate_filing.py` `BLOCK_TEMPLATES` ("#188 UB-4: … keeps the raw-text judgement"); `test_committed_install_judges_provenance_as_before` compares whole decisions; `test_no_commit_blocks_every_create_call` keeps only `finds_create_calls` samples.
Material-because: AC-4.2 — its test contradicts its second clause ("an unsplittable command holding a create word, with `_no_commit_refusal`"): red on a conforming gate, or the gate bent to the test.
Proposed-edit: AC-4.2 property → "example: in companion mode every wrapper sample of `ALLOW_TEMPLATES`, `BLOCK_TEMPLATES` and `FAIL_OPEN_CREATE_TEMPLATES` that the lexer splits is decided as with no mode record (the control of `test_committed_install_judges_provenance_as_before`); a provenance-complete wrapper create with a `Target:` line is allowed; every `gh`/`glab` sample, and every sample the lexer cannot split whose raw text holds a create word (`UNSPLITTABLE_CREATE_TEMPLATES` and those rows of `BLOCK_TEMPLATES`), gets `_no_commit_refusal`'s answer."

### C1 — The grammar property's form can differ from § Data's reading
Severity: C
Location: design.md Hypothesis `test_remote_location_reads_the_url_grammar`; § Data, the origin grammar
Defect: an scp URL drawn with a one-letter host and no user (`a:o/r`) is a drive prefix by § Data (None), and a drive-letter path drawn with an empty first part (`C://h/o/r`) matches `URL_SCHEME_RE` (`[A-Za-z][A-Za-z0-9+.-]*://`), the scheme form; an oracle keyed on the strategy that drew the URL fails a conforming `remote_location`.
Proposed-edit: "exactly where § Data reads the text as the scheme or scp form, whatever strategy drew it, every part is a name …".

### C2 — GitLab step 3 does not say how the working directory's `origin` is read, or what its absence does
Severity: C
Location: design.md § C4 Step 3
Defect: the GitLab wrapper names the target by `gitlab.project_id`, never by `origin`; step 3 names no read of the working directory's `origin` and no outcome for one that is absent or that `remote_location` answers None for.
Proposed-edit: "… or, where `run_git(directory=Path.cwd(), args=GET_ORIGIN_URL)` succeeds and `remote_location` of its first line answers a location, that location's host; otherwise `gitlab.hostname`'s alone."

### C3 — AC-7.1's claim and release spans: no issue letter, and work-issue's release is bare
Severity: C
Location: design.md § C7 `work-issue.md` row; § Correctness Properties AC-7.1
Defect: C7 writes the spans with `<X>` at work-issue and `<N>` elsewhere, and work-issue's release as bare `release-issue` (GitLab `issue release`) while its No-commit block spells `release-issue <X> --run-id <run id>`; a plain release resolves the default run and is refused against a claim label naming this run (`github_api/commands/claim.py` module docstring, `release-issue`).
Proposed-edit: work-issue row "releases with `release-issue <X> --run-id <run id>` (GitLab `issue release <X> --run-id <run id>`)"; AC-7.1 property "the claim spans … the release spans, each with the site's issue letter".

### C4 — continue-work's companion re-claim names no run
Severity: C
Location: design.md § C7 `continue-work.md` row
Defect: `continue-work.md` resumes in a NEW session with its own run id, and a start whose claimer differs from the claim label's is refused, `--force` or not (`claim.py` module docstring, `start-issue`); the row's `--run-id <run id>` does not say it is the claiming run's, as Step 5's team sentence does.
Proposed-edit: "… with `start-issue <N> --run-id <run id>` (GitLab `issue start <N> --run-id <run id>`), the claiming run's `RUN_ID:` as `<run id>`, and nothing is re-enqueued."

### D1 — AC-1.1 cites reads AC-3.2 does not name
Severity: D
Location: requirements.md § AC-1.1
Defect: "after AC-3.2's two identity reads"; AC-3.2 names no read, only "the target under any name the forge resolves to it".
Proposed-edit: "after the two reads that tell the companion from the target (AC-3.2)".

Residuals: none proposed.

Verdict: NOT-READY (0 A, 1 B)
