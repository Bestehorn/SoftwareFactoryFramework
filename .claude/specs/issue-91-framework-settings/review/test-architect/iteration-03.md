READY

## Iteration-2 B findings

- B1 RESOLVED. The AC-5.13 row of § Correctness Properties now says that each prompt's accessor copy (setup-claude Part 5.3, setup-kiro Part 6.2) holds `src/payload/scripts/framework_settings.py` and `whether or not a wrapper is installed`. Both D8 rows carry that phrase, T7 cites both sections, and T9 repeats the phrase. The row is red today for the right reason. A Grep of `prompts/` finds none of the phrase, the source path, `framework.json.template` or `gitlab-pat.txt`. Both headings exist (`### Part 5.3 — Git repository wrapper scripts`, `### Part 6.2 — Stub credentials and wrappers`), so the row fails on missing text and not on a missing section.
- B2 RESOLVED. D8's Part 5.3 row now stubs `credentials/gitlab-pat.txt` and `credentials/gitlab-pat.txt.template`, and the setup-kiro Part 6.2 row names both.
- B3 RESOLVED. In D9, the non-JSON `HostError` of `http_json` ends `Set delivery.steward.cookie_file`, and T6 names the cookie hint. `cookie_file` is a `STEWARD_DEFAULTS` name. No test pins the old hint (Grep of `src/` and `test/`). The other non-docstring strings of `merge_steward.py` that name an old file are `CONFIG_PATH`, the gitlab branch of `read_token` and the enqueue refusal. D9 replaces all three. The remaining hit is a `#` comment.

## Changed oracles: falsifiable and red for the right reason

- AC-5.10, the refused-run leak. D8 step 4 refuses the run because the token stripped by rule 1 differs from the token as held. The `nothing written` clause also fails an implementation that skips the strip, writes the files and is caught only at read-back. An assertion on the token without its LF also covers the held value and its `repr`. Wave 1 is red because the module is absent.
- AC-5.12. Today `prompts/update.txt` has no `## Settings` section, and step 9 has no `migrate`, so the row is red on missing text. Every token the oracle names appears in D8 item 1. See C2.
- AC-5.13: see B1 and B2.
- AC-7.2. The rows are red today:
  - The GitHub `steward_delegate` reads only `DELIVERY_CONFIG`, so with only `config/framework.json` it calls the fake.
  - The GitLab one returns `EXIT_DELIVERY_ELSEWHERE` (2), not 1.
  - `{not json` raises from `json.loads` in both wrappers.

  After the change, `bitbucket` is outside D2's allowed `""`, `github` and `gitlab`, so the error names `config/framework.json` and `delivery.host`. D9's mismatch text names no file, so the first case now tells a checked read from an unchecked one. Both `steward_delegate` take positional-or-keyword parameters, so the named-argument call works today.
- AC-7.4, `framework.json` form. Today `load_settings` reads `steward` and the modes from the top level, so `{"delivery": ...}` yields defaults with no `ConfigError`, and the row is red.
- AC-7.4, legacy form beside an absent `framework.json`. An implementation that does not refuse the `ignored` entry `delivery.steward` (or `delivery.steward.batch_sise`) runs on defaults. `merge: steward` with default steward settings passes every later check of `load_settings`, so `pytest.raises(ConfigError)` catches the SR2-B1 defect. Today the row is red because `load_settings` reads only the path it is given. That is the right reason, but it contradicts tasks.md (C1).
- AC-7.5. In the six scanned readers, every non-docstring string that names an old file falls into one of three groups:
  - a constant D9 removes (`DELIVERY_CONFIG` in hooklib and both wrappers, `CONFIG_FILE`, `CONFIG_PATH`);
  - code D9 replaces (`_read_config`, the gitlab branch of `read_token`);
  - a message D9 rewrites (the gate refusal, the GitHub mismatch, the enqueue refusal, the cookie hint).

  The exception is the GitLab mismatch message (C3). In `transport.py` the old names appear only in docstrings and in the field comment, which T6 owns.

## C and D

- C1. Wave 2's red-run note says that "the legacy rows … pass". The steward's legacy cases of `test_the_configuration_is_validated` (now five, `{"steward": "x"}` included) fail in the red run, because today's `load_settings` reads only `path`, and in that form `path` is the absent `framework.json`. The same holds for any `test_a_legacy_delivery_json_is_read_as_today` row in that form. An author who follows the note instead would call `load_settings(<dir>/delivery.json)`. That raises for the wrong reason after the change (strict project-file validation) and cannot fail on SR2-B1. Proposed edit: add a fifth bullet to the wave 2 red list: "the legacy-form cases of `test_the_configuration_is_validated` and `test_a_legacy_delivery_json_is_read_as_today`, because today's `load_settings` reads only the file it is given, never the `delivery.json` beside it". Then make the closing sentence "The other legacy rows, the fail-open rows …".
- C2. In AC-5.12, "it comes before the marker step" fails a positional reading on D8's own layout. The section follows "## Delivery", which comes after step 7. Restate it as "the section says the commit lands `before step 7 writes the marker`".
- C3. The GitLab `steward_delegate` mismatch `logger.error` names `config/delivery.json` in a plain string, which the AC-7.5 scan flags. D9 covers it only as "reads `delivery.host` as the GitHub wrapper does". Restate the D9 bullet as "reads `delivery.host`, and names it in the mismatch message, as the GitHub wrapper does". In T6's GitLab bullet: "`steward_delegate` names `delivery.host` in its mismatch message and refuses a settings error with exit 1".

## Waves

TEST tasks come before IMPL tasks in every wave: T1→T2, T3/T4→T5/T6, T7→T8/T9/T10. Within each wave, file ownership is disjoint:
- wave 1: T1 owns the three new test modules, T2 the accessor;
- wave 2: T3 owns hooks tests, T4 payload tests, `test_framework_settings_readers.py` and the E2E module, T5 the hooks, T6 the five scripts;
- wave 3: T7 owns tests, T8 templates, T9 prompts, T10 clients and the map.

Shared files change hands only across waves. The final wave, T11, names `test_framework_settings_e2e.py` and the `verify` job.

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
|AC-5.13|T7|3|COVERED|
|AC-5.14|T7|3|COVERED|
|AC-6.1|T1|1|COVERED|
|AC-6.2|T1|1|COVERED|
|AC-6.3|T4|2|COVERED|
|AC-7.1|T3|2|COVERED|
|AC-7.2|T4|2|COVERED|
|AC-7.3|T4|2|COVERED|
|AC-7.4|T4|2|COVERED (C1)|
|AC-7.5|T4|2|COVERED (C3)|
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

Verdict: TEST-READY, CLEAN (0 A, 0 B); 54 COVERED, 0 GAP.
