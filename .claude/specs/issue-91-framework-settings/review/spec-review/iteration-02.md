NOT-READY

# Spec-review lane, design iteration 02 (delta): issue #91

## Iteration-1 A/B findings

| Id | State | Evidence (revised text) |
|---|---|---|
| A1 | RESOLVED | AC-5.12: "Where an old file exists, the update SHALL write no `config/framework.json` and no token file before `migrate` runs." D8 update item 1: "step 5 copies no `config/framework.json` from the template and stubs no `credentials/gitlab-pat.txt`: `migrate` writes them." The AC-5.12 row of § Correctness Properties pins the sentence. |
| B1 | RESOLVED | AC-3.5: "WHILE the project file is absent and `config/delivery.json` or `config/gitlab.json` exists". D5 "`set` beside an old file": "With no file at all, `set` creates the project file (AC-3.3)." |
| B2 | RESOLVED | AC-5.5: "IF `config/gitlab.json` exists and the token file holds no token (AC-6.1)". D3 layer 3 and D7 "The token-type layer" say the same. The AC-5.5 row adds the `PASTE_` stub case, which still answers `bearer`. D8 step 5 writes the machine file before the token file, so each intermediate state resolves the same token type. |
| B3 | RESOLVED | T4 and § Testing Strategy name `World.__init__`, `test_a_closing_keyword_is_never_a_reference_keyword` and `test_a_direct_project_tick_is_green_and_lands_nothing`. No other `ms.load_settings` call in `src/payload/test/` or `test/` passes a delivery-shaped file: the two `absent.json` calls hold no file, and `test_the_configuration_is_validated` gets both forms in T4. |
| B4 | RESOLVED, but the fix site carries B1 below | UB-4: "apart from an empty `host`, or a null one in `config/delivery.json`, which it now reads as github (UB-2)". This matches D9 step 3 and D4 (a null `host` in the project file is refused by kind). |
| B5 | RESOLVED | AC-5.13: "SHALL install the accessor, whether or not they install a wrapper". D8 Part 5.3 row: "whether or not a wrapper is installed". The `setup-kiro.txt` Part 6.2 row says the same. |

## New findings

### B1: A legacy `steward` that is not an object is no longer refused, which contradicts the restated UB-4
Severity: B
Location: design.md § D9 `merge_steward.load_settings` step 2; design.md § D7 "No checks on values" (the steward bullet); requirements.md § UB-4, AC-7.4
Defect: today `load_settings` refuses `{"steward": "x"}` or `{"steward": null}` with `'steward' must be an object`. D7 skips such a member and lists it in `Settings.ignored` as `delivery.steward`. D9 step 2 raises only for `ignored` entries that start with `PREFIX_STEWARD`, which D1 defines as `"delivery.steward."`, and `delivery.steward` does not start with that. So the steward runs on the defaults. UB-4, restated in this revision, now names an empty or null `host` as its only exception.
Evidence: `src/payload/scripts/merge_steward.py` `load_settings` (`if not isinstance(extra, dict): raise ConfigError(f"{path}: 'steward' must be an object")`); D1 `PREFIX_STEWARD = "delivery.steward."`; D7's listing example `delivery.steward`. The legacy cases of `test_the_configuration_is_validated` (AC-7.4 row) do not include this input.
Material-because: UB-4 is contradicted. It is also a regression: a mistyped legacy steward block silently runs on the defaults, which is exactly the failure today's check exists to prevent.
Proposed-edit: D9 step 2: "An `ignored` entry `delivery.steward` raises today's `'steward' must be an object`. Entries starting with `PREFIX_STEWARD` raise today's `unknown steward setting(s) [...]`, with the names after the prefix." D7 steward bullet: "refuses the `Settings.ignored` entries that are `delivery.steward` or start with `delivery.steward.`". AC-7.4: "`load_settings` SHALL refuse a `delivery.steward` entry of `Settings.ignored` and every entry under it". AC-7.4 row of § Correctness Properties: the legacy form also runs `{"steward": "x"}`.

### C1: DL-005 still records the two conditions this revision narrowed
Severity: C
Location: decisions/decision-log.md § DL-005
Defect: DL-005 says "the old token_type applies while credentials/gitlab-pat.txt is absent" and "set of a project key refuses in legacy mode". The revised AC-5.5 ("holds no token") and AC-3.5 ("and an old file exists") changed both, and no later entry supersedes DL-005.
Proposed-edit: append a DL entry with `Supersedes: DL-005` that restates both conditions as AC-5.5 and AC-3.5 now give them (`agent-state-convention.md` §2 rule 1).

### C2: AC-5.13's "whether or not they install a wrapper" has no oracle
Severity: C
Location: design.md § Correctness Properties, the AC-5.13 row
Defect: the row checks only that each setup prompt names `scripts/framework_settings.py`. A prompt that copies the accessor inside a wrapper-only sentence passes, and that is the B5 defect from iteration 1.
Proposed-edit: AC-5.13 row: "the sentence of Part 5.3 (Kiro: Part 6.2) that copies `scripts/framework_settings.py` holds `whether or not`".

## Checked in the changed text, no finding

- D8 update item 1. On the second `migrate` that the rebase rule triggers, the token file already holds the token and the machine file already holds the type, so the invariant still holds. The main checkout's step-9 `migrate` moves only the token and its type (D8 step 4).
- D1 and D9 `_settings_module`. Returning `None` for an absent file and letting load errors propagate into `delivery_settings`'s one `except Exception` keeps UB-3. `HOOKS_DIR` in `test_delivery_gates.py` is `src/hooks`, so both `install_accessor` sources resolve.
- E2E. Step 9 restores the machine file before step 10. In AC-9.2, `deploy-guard` fetches `+refs/heads/<trunk>:refs/remotes/<remote>/<trunk>` (`Steward.fetch`) and prints "the tip of" and "superseded". `EXIT_REFUSED` is 4.
- AC-7.2 and UB-5. `capture` (`test_wrapper_delivery.py`), `GET_ISSUE_1` and `fx.enter_project` exist. `test_a_delivery_verb_delegates_to_the_steward` fakes `subprocess.run` globally, and a delivery read without `--trunk` makes no git call (D3, D7), so its single-call assertion holds.
- `test/test_framework_settings_readers.py` follows `test/test_gitlab_api_properties.py`'s `sys.stdlib_module_names` precedent, on CI's Python 3.10 (`.github/workflows/ci.yml`).

NOT-CLEAN (0 A, 1 B)
