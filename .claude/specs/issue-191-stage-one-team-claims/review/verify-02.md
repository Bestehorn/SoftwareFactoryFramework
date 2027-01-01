# Verify 02 — issue #191, delta 310f6ac..2fdf365 (rework of verify-01 V1, V2, V3)

Delta-only verification of commit 2fdf365 (local, not pushed) against the REFUTED ids of `verify-01.md`. Captures:
`evidence/verify/*-02.txt`, each ending `exit=<code>`. Local runs name test files only; no suite was run.

## 1. Product unchanged

`git diff --name-only 310f6ac..2fdf365 -- src/payload/scripts src/hooks clients templates prompts scripts .githooks
.github CLAUDE.md config pyproject.toml`: empty. Outside `.claude/specs/issue-191-stage-one-team-claims/` the delta holds
only `src/payload/test/test_github_wrapper_team_claims.py` and `src/payload/test/test_gitlab_wrapper_team_claims.py`.
The product bytes are the ones CI run 53117543457 judged green at 310f6ac; no CI run exists yet for 2fdf365.

## 2. Mutants re-applied (each restored with `git checkout -- <file>`)

| Id | Claim | Mutation | Command (`scripts/run_tests.py ...`) | Result | Capture |
|---|---|---|---|---|---|
| M11 / V1 | AC-2.5, DL-015: an unanswered `repos/get` read refuses | `github_wrapper._repository_id`: `except UNANSWERED_REQUEST_ERRORS` -> `except ()` | `test_github_wrapper_team_claims.py test_github_wrapper_no_commit.py` | KILLED, `8 failed, 256 passed`: `test_a_bad_claims_place_refuses_every_claims_verb_with_exit_2[place-read-unanswered-*]` (4 verbs, `http.client.RemoteDisconnected` escapes `main`) and `[target-read-unanswered-*]` (4 verbs, `TimeoutError`); no other test failed | `mutant-wave-2-c3-unanswered-read-02.txt` |
| M12a / V2 | AC-3.1: a listed item that is no object is left out | `issue._claim_entry`: the `not isinstance(label, Mapping)` guard deleted | `test_gitlab_wrapper_team_claims.py test_gitlab_wrapper_no_commit.py test/test_gitlab_api_properties.py` | KILLED, `2 failed, 207 passed`: `test_the_list_verb_leaves_out_a_listed_item_that_is_no_object[a-string]`, `[an-array]` (`AttributeError: 'str'/'list' object has no attribute 'get'` in `claims_issue`) | `mutant-wave-2-c4-claim-entry-02.txt` |
| M12b / V3 | AC-2.5, DL-009: a `bool` is no numeric project ID | `_common.project_number`: the `isinstance(project_id, bool)` guard deleted | same three files | KILLED, `1 failed, 208 passed`: `test_a_boolean_project_id_is_not_the_project_1`, `AssertionError: exit 2 ... 'issue claims: the claims place 1 (...) is the target project; nothing was sent'`, `assert 2 == 0` | `mutant-wave-2-c4-project-number-02.txt` |

M12a and M12b were applied and run separately. Each kill is by the new tests alone. M11 and M12a ran concurrently on
disjoint files whose test files share no module (no `gitlab` text in the GitHub test files, no `github` text in the
GitLab ones).

Restored tree: the four wrapper test files plus `test/test_gitlab_api_properties.py`, `473 passed`, exit 0
(`restored-green-02.txt`; 464 of them are the `verify-rework-1.txt` set).

## 3. The new tests are not vacuous and weaken nothing

- No `skip`, `xfail`, `importorskip` or deselect in either test file (Grep). Every removed line of the delta
  (`git diff -U0 310f6ac..2fdf365`, lines starting `-`) is an import line, a docstring line, the old `Harness.run`
  signature, the old `fx.write_config(...)` call and the `LISTED_CLAIMS` literal row. No assertion was removed or
  relaxed. `LISTED_CLAIMS` now holds `THIS_CLAIMERS_ENTRY`, whose value is the removed literal, member for member.
- The GitHub rows run through the existing `test_a_bad_claims_place_refuses_every_claims_verb_with_exit_2` body (exit 2,
  no write, empty stdout, no request after the failing read, one log record naming the place), unchanged but for its
  docstring.
- The GitLab tests assert exit 0, the exact request list, no request naming the target (list test) and the printed
  entry list.

## 4. The test paths are product paths

- **V1.** `UnansweredReply.response` raises from the patched `HTTPSHandler.https_open`, where `do_open` raises. In
  CPython `urllib/request.py` `AbstractHTTPHandler.do_open`, `h.getresponse()` sits outside the
  `except OSError -> URLError` wrapper of `h.request`, so a `RemoteDisconnected` or a read timeout reaches the github
  `Transport._send` unwrapped. `_send` catches `HTTPError`, `URLError`, `ValueError` and `http.client.InvalidURL`, none of
  which is either exception. It is the raw exception `_repository_id` catches, and the same one `_run_command` already
  catches for handlers.
- **V2.** The item arrives through the fake host's labels answer and `claims_issue`'s
  `_claim_entry(label=label) for label in labels`, the production read of the place's labels.
- **V3, the `legacy` harness option.** `write_settings(legacy=False)` makes the call the old line made:
  `fx.write_config(root=root, config={FIELD_HOSTNAME: fx.HOST, FIELD_PROJECT_ID: project, FIELD_TOKEN: TOKEN})`.
  `legacy` defaults to `False`, and `legacy=True` appears once, in `test_a_boolean_project_id_is_not_the_project_1`
  (Grep). So every other test runs on the default path unchanged.
- **V3, the legacy route.** `gitlab_wrapper._load_config` reads `gitlab.project_id` through
  `framework_settings.read_settings`. Its `_project_reading` uses `config/framework.json` when that file exists
  (validated: `gitlab.project_id` is `KIND_STRING_OR_INTEGER`, whose `_is_integer` excludes `bool`). Otherwise
  `_add_legacy_layer` reads `config/gitlab.json`, where `_legacy_values` takes values "as the files hold them" with no
  kind check. The gitlab_wrapper usage text documents that fallback ("For one release an old config/gitlab.json still
  serves"). `_run` passes the raw `config[FIELD_PROJECT_ID]` to `_refuse_no_commit` -> `_refuse_claims_place` ->
  `project_number`. The legacy file is therefore the one shipped path by which a `bool` reaches the guard, and it is a
  real product path; the M12b kill shows the test reaches it. `issue._refuse_the_target_as_claims` calls
  `project_number` with `str` values only (`project=str(...)` and the record's place), so no second route exists. Not a
  finding.

## 5. Results

| Claim | Result |
|---|---|
| V1 (M11) closed: the unanswered place and target reads are pinned | FAILED-TO-REFUTE |
| V2 (M12a) closed: the non-object listed item is pinned | FAILED-TO-REFUTE |
| V3 (M12b) closed: the `bool` project ID is pinned through a product path | FAILED-TO-REFUTE |
| Product unchanged in the delta | FAILED-TO-REFUTE |
| New tests non-vacuous, no assertion weakened, default harness path unchanged | FAILED-TO-REFUTE |

Left for the orchestrator, not a refutation: 2fdf365 has no CI run yet. Its whole-suite verdict is owed on the push.

## Tree

All three mutations restored with `git checkout -- <file>`. `git status --porcelain` shows no tracked change. Untracked:
this report, the four `evidence/verify/*-02.txt` captures, and `evidence/REPORT.md`, which this verifier did not write.
No tmp/ file was created.

VERIFIED
