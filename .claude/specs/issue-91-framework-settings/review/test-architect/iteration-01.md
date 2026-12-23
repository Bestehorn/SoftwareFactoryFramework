NOT-READY

### B1 — The settings-error oracles of AC-7.2 and AC-7.3 pass on an earlier refusal
Severity: B
Location: design.md § Correctness Properties, AC-7.2; AC-7.3 (`test_a_settings_error_exits_1`)
Defect: each oracle is an exit code that a refusal before the code under test already gives.
Evidence: `github_wrapper.main` returns 2 on `_load_token`/`_detect_repo` before `steward_delegate`; `gitlab_wrapper._run` calls `_load_config` first, whose whole-file read (D3) refuses `host: bitbucket` with 1; today's wrapper exits 1 without `config/gitlab.json`, so `test_a_settings_error_exits_1` passes red.
Material-because: AC-7.2, and AC-7.3's "a refusal SHALL name the key and its origin", are unproven.
Proposed-edit: AC-7.2: "it calls each wrapper's `steward_delegate(...)` as `test_wrapper_delivery.py` does, with `{"delivery": {"host": "bitbucket"}}` in `config/framework.json`, then with a `{not json` `config/delivery.json` and no project file: it returns 2 (GitHub) or 1 (GitLab), the fake `subprocess.run` is never called, nothing is raised, and the log names the verb and `delivery.host` or `config/delivery.json`." AC-7.3: "an unknown `gitlab.speed` exits 1 and the log names `gitlab.speed` and `config/framework.json`."

### B2 — Nothing shows that the hooks read through the accessor
Severity: B
Location: design.md § Correctness Properties, AC-7.1 and UB-3
Defect: a `delivery_settings` that parses `config/framework.json` itself passes every listed case; the `sys.modules` check holds trivially when nothing is loaded.
Evidence: AC-7.1's cases need only the file's values; every UB-3 case expects `DELIVERY_DEFAULTS` with no valid settings file.
Material-because: AC-7.1 (load the accessor by path, answer from its `read_settings`).
Proposed-edit: UB-3, after "`{not json`.": "In every other case `config/framework.json` holds `{"delivery": {"merge": "steward"}}`, so a reader that bypasses the accessor answers `steward` and fails."

### B3 — AC-9.2 passes for a steward that ignores `delivery.remote`
Severity: B
Location: design.md § End-to-end check, `test_deploy_guard_reads_trunk_and_remote_from_framework_json` step 2
Defect: with an `origin` naming the same bare repository (the first E2E test's checkout), a steward fetching `origin` admits the same tip.
Evidence: `merge_steward.Steward.fetch` fetches `self.s.remote`.
Material-because: AC-9.2.
Proposed-edit: step 2: "... `upstream` is the bare repository and the checkout's only remote; it has no `origin`."

### B4 — Rows reading a `config/gitlab.json` token judge differently locally and in CI
Severity: B
Location: design.md § Testing Strategy, `test_framework_settings.py` and `test_gitlab_wrapper_compat.py` bullets; AC-5.7, AC-5.8, AC-5.10
Defect: outside a repository of its own, `git check-ignore` answers from whatever encloses tmp_path, and no row's tmp_path is made one.
Evidence: `.claude/settings.local.json` sets `TMPDIR` to this checkout's `tmp\os-temp`, ignored by `tmp/*`; `git check-ignore -q config/gitlab.json` there exited 0. On `ubuntu-latest` tmp_path is in no repository (exit 128, refused by D7). `migrate` reads the token through `gitlab_token` (D8 step 2).
Material-because: AC-5.7, AC-5.8, AC-5.10 rows pass locally and fail in `verify` (wrong-behaviour).
Proposed-edit: append to the first bullet: "Every row that puts a token in `config/gitlab.json` runs in a tmp_path initialised as its own git repository, whose `.gitignore` names that file except in the AC-6.2 rows." Compat bullet: replace "no git repository. Under AC-6.2 that file's token is refused" with "no repository of its own, where `git check-ignore` answers from whatever encloses it".

### B5 — UB-5's "other verbs read no setting" has no test
Severity: B
Location: design.md § Correctness Properties, UB-5
Defect: every GitHub golden case runs with no settings file, so a wrapper reading the settings for every verb passes.
Evidence: `github_wrapper_fixtures.Project` writes only `credentials/github-pat.txt` and `.git/config`.
Material-because: UB-5.
Proposed-edit: append: "In B1's GitHub arm, `GET_ISSUE_1` through `main` in `fx.enter_project`, beside the refused `config/framework.json`, exits 0."

### B6 — Two clauses of AC-5.13 have no stated oracle
Severity: B
Location: design.md § Correctness Properties, AC-5.12–5.14; tasks.md T7
Defect: "the phrase rows below" give oracles for AC-8.x only; none names the token-file stub or the kept `config/gitlab.json` ignore line.
Material-because: AC-5.13.
Proposed-edit: "AC-5.13: each prompt names `scripts/framework_settings.py` and `templates/config/framework.json.template`; its GitLab copy step names `credentials/gitlab-pat.txt` and `credentials/gitlab-pat.txt.template`; each PART 3 `.gitignore` block holds `config/framework.local.json` and `config/gitlab.json`."

### C and D
- C1 tasks.md § Red for the right reason: "rows that pin unchanged behaviour ... pass in the red run" contradicts Wave 1's "every row fails". Restate "In waves 2 and 3, rows that pin ...".
- C2 Testing Strategy: cite `test_merge_steward.py` `IDENTITY` whole (`commit.gpgsign=false`, `init.defaultBranch=main`); this machine sets no `init.defaultBranch`.
- C3 tasks.md Wave 2: `World` rows reading only defaults pass red (the deploy-guard row). Restate "the `World` rows that depend on a non-default value".
- C4 Testing Strategy: `test_delivery_verb_through_main` merges its `delivery` object into the file `write_config` returns; both `steward_project` forms run `install_accessor`.
- C5 AC-5.4: a `read_text`/`read_bytes` spy misses `open()`. Restate "the other namespace's old file is a directory, so any open raises".
- C6 AC-7.5: scan `src/hooks/gate_merge_steward.py` too; its refusal names `config/delivery.json`.
- C7 AC-8.3 row: D8 has step 9 delete `config/gitlab.json`, outside the `## Settings` exception. Restate "the `## Settings` section and step 9's `migrate` sentence".
- C8 AC-5.8: "on the second call" depends on call order. Restate "raise once `config/framework.json` exists on disk".
- C9 E2E step 9's machine file makes step 10's `set` refuse (AC-3.4). Append "then the machine file is restored".
- C10 compat legacy `token-trailing-newline`: pin a phrase only the character refusal holds (both refusals name the file).
- D1 AC-4.2: delete "The recorder sees no command that reads the checkout's file afterwards".
- D2 AC-8.1: name D10's rows by their new text; "(a)"/"(a*)" live only in a gitignored file.

## Coverage

Every criterion is in a TEST task's `Validates:`; TEST precedes IMPL per wave, files disjoint; T11 names the E2E and the `verify` job. Tests: design § Acceptance Criteria Mapping.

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
|AC-5.7|T1|1|COVERED (B4)|
|AC-5.8|T1|1|COVERED (B4)|
|AC-5.9|T1|1|COVERED|
|AC-5.10|T1|1|COVERED (B4)|
|AC-5.11|T1|1|COVERED|
|AC-5.12|T7|3|COVERED|
|AC-5.13|T7|3|GAP (B6)|
|AC-5.14|T7|3|COVERED|
|AC-6.1|T1|1|COVERED|
|AC-6.2|T1|1|COVERED|
|AC-6.3|T4|2|COVERED|
|AC-7.1|T3|2|GAP (B2)|
|AC-7.2|T4|2|GAP (B1)|
|AC-7.3|T4|2|COVERED (B1)|
|AC-7.4|T4|2|COVERED|
|AC-7.5|T4|2|COVERED|
|AC-7.6|T7,T11|3,final|COVERED|
|AC-8.1|T7|3|COVERED|
|AC-8.2|T7|3|COVERED|
|AC-8.3|T7|3|COVERED|
|AC-9.1|T1|1|COVERED|
|AC-9.2|T4|2|GAP (B3)|
|UB-1|T3,T4|2|COVERED|
|UB-2|T1,T3|1,2|COVERED|
|UB-3|T3|2|COVERED|
|UB-4|T4|2|COVERED|
|UB-5|T4|2|GAP (B5)|

Verdict: NOT-READY, NOT-CLEAN (0 A, 6 B); 49 COVERED, 5 GAP.
