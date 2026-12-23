NOT-READY

## Iteration-1 B findings

- B1 RESOLVED. AC-7.2 now calls `steward_delegate` directly with the `capture` fake, in both forms. The fake is never called, and the log names the verb and the key or file. AC-7.3's `test_a_settings_error_exits_1` pins `gitlab.speed` and `config/framework.json`. Each is red today for the right reason: the GitHub `steward_delegate` reads only `DELIVERY_CONFIG`, so it calls the fake; the GitLab one returns `EXIT_DELIVERY_ELSEWHERE` (2), not 1; `{not json` raises from `json.loads`; and `_read_config` names `config/gitlab.json`, not `gitlab.speed`.
- B2 RESOLVED. In UB-3, four of the five cases sit beside `{"delivery": {"merge": "steward"}}`, and T3 repeats this.
- B3 RESOLVED. In E2E AC-9.2 step 2, `upstream` is the only remote. `Steward.deploy_guard` uses `self.fetch()` of `self.s.remote`.
- B4 RESOLVED. In Testing Strategy, every row with a `config/gitlab.json` token runs in its own git-initialised `tmp_path`. The compat writes go through `write_config`, which uses the token file and so needs no `check-ignore`. `token-trailing-newline` and `test_a_legacy_gitlab_json_still_serves` run in a git-initialised `tmp_path`. The forge clone ignores `config/` through `.git/info/exclude` (`ephemeral.py` `EXCLUDED_CONFIG`), so its legacy token still serves.
- B5 RESOLVED. UB-5 now has `test_the_other_verbs_read_no_setting`, and `github_wrapper_fixtures.Project` accepts further files.
- B6 RESOLVED. The phrase oracles of AC-5.13 are stated, and T7 cites them. The revision's own changes leave B1 and B2 below.

Changed oracles are falsifiable and red for the right reason: AC-5.5 `PASTE_`, AC-5.10 refused-run leak, UB-3, UB-5, and `test_the_configuration_is_validated` in framework.json form (today's `load_settings` accepts a top-level `delivery` member). Wave order holds: TEST before IMPL in waves 1 to 3. Files are disjoint within each wave. T11 names the E2E module and the `verify` job.

### B1 — AC-5.13's "whether or not they install a wrapper" has no oracle
Severity: B
Location: design.md § Correctness Properties, AC-5.13; tasks.md T7
Defect: a prompt that copies the accessor only inside the wrapper branch passes the row. It still names `scripts/framework_settings.py` elsewhere, in Part 7.1 and in Part 11 item 14 (`check`).
Evidence: `setup-claude.txt` Part 5.3 lets the operator "skip the wrappers". The defect SR-B5 found, a steward with no accessor, would come back undetected.
Material-because: AC-5.13 ("whether or not they install a wrapper").
Proposed-edit: AC-5.13 first clause: "each prompt's accessor copy (setup-claude Part 5.3, setup-kiro Part 6.2) holds `src/payload/scripts/framework_settings.py` and `whether or not a wrapper is installed`, and the prompt names `templates/config/framework.json.template`;"

### B2 — The AC-5.13 token-template oracle fails on D8's own setup-claude text
Severity: B
Location: design.md § D8, setup prompts table, `setup-claude.txt` Part 5.3 row; § Correctness Properties, AC-5.13
Defect: D8 writes Part 5.3 as "stub `credentials/gitlab-pat.txt(.template)`". That text does not contain the substring `credentials/gitlab-pat.txt.template` that the oracle requires of the GitLab copy step, and no other setup-claude site D8 lists names it.
Material-because: wrong-behaviour. With T9 written as D8 states, the AC-5.13 row is red in wave 3's green run.
Proposed-edit: in D8's `setup-claude.txt` Part 5.3 row, replace "stub `credentials/gitlab-pat.txt(.template)`" with "stub `credentials/gitlab-pat.txt` and `credentials/gitlab-pat.txt.template`".

### B3 — The old-file scan flags a steward hint that D9 leaves unchanged
Severity: B
Location: design.md § D9 `src/payload/scripts/merge_steward.py`; tasks.md T6
Defect: the non-JSON `HostError` in `merge_steward.http_json` ends "Set steward.cookie_file in config/delivery.json". That is a string part of an f-string concatenation, so `test_no_reader_opens_an_old_file` flags it. D9 and T6 change only the enqueue refusal and the docstrings.
Material-because: wrong-behaviour. Once `config/framework.json` exists the old files answer nothing (D8 step 4), so the hint sends the operator to a file nobody reads, and the AC-7.5 row fails in wave 2's green run.
Proposed-edit: D9 `merge_steward.py`, after the enqueue-refusal sentence: "The non-JSON `HostError` of `http_json` ends `Set delivery.steward.cookie_file`." T6, third bullet: "the enqueue refusal, the `http_json` cookie hint and the docstrings name the keys."

## C and D
- C1 AC-7.2, GitHub arm, first case: with `host: bitbucket`, a `steward_delegate` that reads the host unchecked also returns 2 (`EXIT_DELIVERY_ELSEWHERE`), calls nothing, and logs the verb and `delivery.host` (D9's mismatch text). The `{not json` case proves the clause. Restate the first case as "the log names the verb, `config/framework.json` and `delivery.host`".
- C2 AC-5.12: the oracle checks only "copies no `config/framework.json`". Restate it as "copies no `config/framework.json` from the template and stubs no `credentials/gitlab-pat.txt` where an old file exists".

## Coverage

|Criterion|Task|Wave|Status|
|---|---|---|---|
|AC-1.1|T1|1|COVERED|
|AC-1.2|T1|1|COVERED|
|AC-1.3|T1|1|COVERED|
|AC-1.4|T1|1|COVERED|
|AC-2.1|T1|1|COVERED|
|AC-2.2|T1|1|COVERED|
|AC-2.3|T1|1|COVERED|
|AC-2.4|T1|1|COVERED|
|AC-2.5|T1|1|COVERED|
|AC-2.6|T1|1|COVERED|
|AC-3.1|T1|1|COVERED|
|AC-3.2|T1|1|COVERED|
|AC-3.3|T1|1|COVERED|
|AC-3.4|T1|1|COVERED|
|AC-3.5|T1|1|COVERED|
|AC-3.6|T1|1|COVERED|
|AC-3.7|T1|1|COVERED|
|AC-4.1|T1|1|COVERED|
|AC-4.2|T1|1|COVERED|
|AC-4.3|T1|1|COVERED|
|AC-4.4|T1|1|COVERED|
|AC-5.1|T1|1|COVERED|
|AC-5.2|T1|1|COVERED|
|AC-5.3|T1|1|COVERED|
|AC-5.4|T1|1|COVERED|
|AC-5.5|T1|1|COVERED|
|AC-5.6|T3,T4|2|COVERED|
|AC-5.7|T1|1|COVERED|
|AC-5.8|T1|1|COVERED|
|AC-5.9|T1|1|COVERED|
|AC-5.10|T1|1|COVERED|
|AC-5.11|T1|1|COVERED|
|AC-5.12|T7|3|COVERED (C2)|
|AC-5.13|T7|3|GAP (B1, B2)|
|AC-5.14|T7|3|COVERED|
|AC-6.1|T1|1|COVERED|
|AC-6.2|T1|1|COVERED|
|AC-6.3|T4|2|COVERED|
|AC-7.1|T3|2|COVERED|
|AC-7.2|T4|2|COVERED (C1)|
|AC-7.3|T4|2|COVERED|
|AC-7.4|T4|2|COVERED|
|AC-7.5|T4|2|COVERED (B3: design site)|
|AC-7.6|T7,T11|3,final|COVERED|
|AC-8.1|T7|3|COVERED|
|AC-8.2|T7|3|COVERED|
|AC-8.3|T7|3|COVERED|
|AC-9.1|T1|1|COVERED|
|AC-9.2|T4|2|COVERED|
|UB-1|T3,T4|2|COVERED|
|UB-2|T1,T3|1,2|COVERED|
|UB-3|T3|2|COVERED|
|UB-4|T4|2|COVERED|
|UB-5|T4|2|COVERED|

Verdict: NOT-READY, NOT-CLEAN (0 A, 3 B); 53 COVERED, 1 GAP.
