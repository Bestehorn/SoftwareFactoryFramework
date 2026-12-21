# Change: `ci runs --sha` and `ci grep --sha` refuse anything but a full commit SHA

Tier: S. Kind: BUGFIX. E2E: the refusal is argparse's exit 2 inside the entry scripts' `main`, before any credential is
read or request sent; the entry-script test drives `main` on both forges in CI's `verify (tests)` leg, and the forge
suites (`test/forge/forge_ci_search.py`, `test/forge_gitlab/forge_ci_search.py`) keep driving `--sha` with the seed
commit's full SHA against `sff-test-*` repositories.

## User Prompts

> Question: "Make `ci runs --sha` refuse a short SHA instead of printing no runs?" Operator, 2026-12-21: "Fix it here"

## Ask

After the v2026.12.20 promotion, `ci runs --sha 574b4fc` printed `"runs": []` and exited 0, while the same commit's
full SHA found run 50646878305: GitHub's `head_sha` filter matched no run for a short SHA. A caller reading the empty
list concludes that no run exists. `--sha` is one option of the shared run filters (`add_run_filter_arguments` in
`commands/_ci_contract.py`), so both verbs on both forges take it. Make it refuse a value that is not a full commit SHA
with exit 2, the way the other malformed run filters are refused (DL-001).

## Acceptance criteria

- AC-1: WHEN `--sha` is given 40 or 64 hexadecimal characters (a SHA-1 or a SHA-256 object name), `ci runs` and
  `ci grep` SHALL read it as given, upper-case letters read as lower-case, and send it as today (GitHub `head_sha`,
  GitLab `sha`).
- AC-2: IF `--sha` is given any other text (a short SHA, a branch name, a length other than 40 or 64, a non-hexadecimal
  character, surrounding space, the empty text), THEN `ci runs` and `ci grep` SHALL exit 2 while parsing, before any
  credential is read or request sent, with argparse's message on standard error naming `--sha` and saying a full
  commit SHA is required.
- AC-3: The check SHALL be a type function of `commands/_ci_contract.py`, `full_sha`, the `type` of `--sha`, in both
  byte-identical copies; `HELP_SHA` SHALL say the full SHA is required and how to get it.

## Unchanged behaviour

- UB-1: Every other run filter, bound and positional SHALL CONTINUE TO read and refuse as it does
  (`test_github_api_ci_contract.py`'s `READINGS`, `REFUSALS`, `TYPED_VALUES`, `TYPED_REFUSALS` rows).
- UB-2: The two contract copies SHALL CONTINUE TO be one text importing the standard library only, and both entry
  scripts SHALL CONTINUE TO build the same `ci runs` and `ci grep` parsers.
- UB-3: No file `config/toolchain.json` lists SHALL be edited; the refusal reaches `scripts/` at the next promotion.

## Files

`src/payload/scripts/github_api/commands/_ci_contract.py`, `src/payload/scripts/gitlab_api/commands/_ci_contract.py`,
`src/payload/test/test_github_api_ci_contract.py`, the usage headers of `src/payload/scripts/github_wrapper.py` and
`src/payload/scripts/gitlab_wrapper.py`, `docs/forLLMConsumption.md` (the `ci runs` sentence).

## Tests

All in `src/payload/test/test_github_api_ci_contract.py`, on each contract copy.

- AC-1: `TYPED_VALUES` rows for `full_sha` (SHA-1, SHA-256, upper case read as lower case); the `READINGS` rows
  `runs-every-option` and `grep-run-filters` give a full SHA where they gave a short one.
- AC-2: `TYPED_REFUSALS` rows for `full_sha` (short, 39 and 41 characters, a non-hexadecimal character, surrounding
  space, empty); `REFUSALS` rows for a short SHA on both verbs and a branch name on `ci runs`, each naming `--sha`;
  `test_a_short_sha_is_refused_before_any_request` drives both entry scripts' `main` with no project and no route.
- AC-3: the `TYPED_*` rows load `full_sha` by name from each copy; `test_the_two_contract_copies_are_one_text`.
- UB-1, UB-2: the existing rows and tests, unedited but for the two `READINGS` values; UB-3:
  `test/test_toolchain_integrity.py`.

## Tasks

Wave 1 (red: T1, then green: T2, one commit).

- [x] T1 TEST: the rows and the entry-script test above. Files: `src/payload/test/test_github_api_ci_contract.py`.
  Validates: AC-1 to AC-3. Red: `full_sha` undefined, the full-SHA readings pass already, the short-SHA refusals exit 0.
- [x] T2 IMPL: `full_sha`, `--sha`'s `type`, `HELP_SHA`, the module docstring; the usage headers; the map's sentence.
  Files: both `_ci_contract.py` copies, both entry scripts, `docs/forLLMConsumption.md`. Validates: AC-1 to AC-3,
  UB-1 to UB-3.

## Residuals

- GitLab's pipeline `sha` filter states no format (`docs/api-reference/gitlab/rest/verify.md` "List project
  pipelines"); a short SHA there is refused because the contract is one text for both forges, not because GitLab was
  seen to match nothing.
