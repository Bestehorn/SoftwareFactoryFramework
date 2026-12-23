# Verifier report — issue 91, PR 151, head 42f3a5814206551015248d4dd16a0cab35c06791

REFUTED

Mutants ran in `.claude/worktrees/issue-91-verify` only, one at a time, each restored with
`git checkout HEAD -- <file>`. Tests ran through `python scripts/run_tests.py <files>` under
`suite_semaphore.py run`. Captures are quoted inline, because this report is the one file written.

## 1. Whole-suite verdict — FAILED-TO-REFUTE

- `wait-run 51345209261` returned success, exit 0. The run's head_sha equals the tree's HEAD.
- 7/7 jobs succeeded. The tests leg reported `6452 passed` and `1055 passed`, with nothing skipped, xfailed or
  deselected.
- The E2E module ran at 99% coverage. Its two missed lines, 190 and 248, are failure branches.
- The toolchain-path diff is empty, and the `templates/ci/` diff changes `#` lines only.
- Local runs over the 15 changed test files gave `1075 passed`, both before the mutants and after the restore.

## 2. Mutants — 40 applied, 29 killed, 11 survived

Paired test sets:
- **P1**: test_framework_settings, _e2e and _readers.
- **MS**: test_merge_steward and _e2e.
- **GL**: test_wrapper_delivery and test_gitlab_wrapper_compat.
- **BROAD**: the 15 changed test files.

Killed, with the failed count of each:
- **Wave 3:**
  - reverting the texts: 32;
  - the CI template comment, the setup ignore line, migrate in update.txt, the template `host` and `get
    delivery.merge` in work-issue.md: 1 each, each on the row that pins it.
- **Wave 2:**
  - reverting the readers: 241;
  - no strip: 1;
  - narrowed except: 6;
  - sys.modules entry: 1;
  - github exit 1: 2;
  - unset host reads as gitlab: 2;
  - no `_refuse_ignored_steward`: 2;
  - `_read_delivery(CONFIG_PATH)`: 76;
  - `LEGACY_DELIVERY` constant: 1.
- **Wave 1:**
  - accessor deleted: 97;
  - first layer wins: 5;
  - check-ignore rc 128: 1;
  - JSON error quotes the text: 2;
  - no os.replace: 1;
  - delete before read-back: 1;
  - no refuse_changes: 2;
  - no ref-name check: 1;
  - missing ref falls back: 2;
  - no token-file check: 3;
  - no placeholder check: 5;
  - no machine-scope check: 44;
  - no migrate-first refusal: 2;
  - ignored members unlisted: 1.

Survived. Each is REFUTED: its paired set stayed green, and so did BROAD.

| Id | Mutant (file, symbol) | Paired | BROAD |
|---|---|---|---|
| R1 | `framework_settings._command_check`: `check_files(trunk=False)` | P1 98 passed | 1075 passed |
| R2 | `_trunk_sources`: ref `<remote>/main`, ignoring `delivery.trunk` | P1 98 passed | 1075 passed |
| R3 | `_read`: token-type layer for every namespace | P1 98 passed | 1075 passed |
| R4 | `_token_or_none`: re-raises TokenMissingError | P1 98 passed | 1075 passed |
| R5 | `_object_of`: a non-object returns `{}` | P1 98 passed | 1075 passed |
| R6 | `_problems`: a non-object returns `[]` | P1 98 passed | 1075 passed |
| R7 | `_parse_boolean`: `text == "true"` | P1 98 passed | 1075 passed |
| R8 | `gitlab_wrapper._token_type`: a refusal returns PRIVATE | GL 174 passed | +5 GitLab files: 1346 passed |
| R9 | `merge_steward.load_settings`: only `""` reads as github | MS 140 passed | 1075 passed |
| R10 | `merge_steward._refuse_modes`: host check removed | MS 140 passed | 1075 passed |
| R11 | `merge_steward._refuse_steward_shapes`: reference_keywords check removed | MS 140 passed | 1075 passed |

## Refutations

- **R1 (AC-4.1)**
  - Scenario: the trunk's `config/framework.json` holds `{"delivery":{"merge":"queue"}}` and the checkout's copy is
    valid. `check --trunk` must exit 1; the mutant judges the checkout and exits 0.
  - Evidence: `test_trunk_reads_the_project_layer_from_the_remote_ref` asserts exit 0 only, with both copies valid.
- **R2 (AC-4.1)**
  - Scenario: `delivery.trunk` is `develop`, and `origin/develop` differs from `origin/main`. `--trunk` must read
    `origin/develop`; the mutant reads `origin/main`.
  - Evidence: no `--trunk` read runs with a non-default `delivery.trunk`. E2E step 10 varies `delivery.remote` only.
- **R3 (AC-5.4, "SHALL NOT open the old file of the other namespace")**
  - Scenario: under the mutant, a `delivery`-only read opens `config/gitlab.json` and the token file.
  - Evidence: `test_a_broken_old_file_fails_only_its_namespace` tests a broken or directory `gitlab.json`, and
    `_token_type_layers` swallows that error. No test records the open.
- **R4 (AC-5.7, AC-5.8)**
  - Scenario: a GitHub project with only `config/delivery.json` and no GitLab token. Under the mutant, `migrate`
    exits 1 and migrates nothing.
  - Evidence: no test migrates without a token. CI missed lines 1145-1146.
- **R5 (AC-5.3, "is not an object")**
  - Scenario: `config/delivery.json` holds `[]`. `get delivery.merge` must exit 1 naming the file; the mutant prints
    `direct`.
  - Evidence: only not-JSON bytes are tested. CI missed line 618.
- **R6 (AC-3.1)**
  - Scenario: `config/framework.json` holds `[]`. A read must raise naming the file; under the mutant it reads the
    defaults, and `check` exits 0.
  - Evidence: CI missed line 752.
- **R7 (AC-3.4)**
  - Scenario: `set delivery.steward.parallel_trains yes` must exit 1 and change nothing; the mutant writes `false`.
  - Evidence: CI missed line 1248.
- **R8 (AC-5.6, UB-5)**
  - Scenario: a legacy `config/gitlab.json` with `"token_type":"oauth"`. The wrapper must exit 1 naming the key and
    origin; the mutant sends a private token.
  - Evidence: CI missed gitlab_wrapper lines 313 and 316-317.
- **R9 (UB-4, "a null one ... reads as github")**
  - Scenario: `{"merge":"steward","host":null}`. The mutant raises ConfigError on host `'None'`.
  - Evidence: `test_merge_steward.py` has no null-host case.
- **R10 (UB-4, "refuse what load_settings refuses today")**
  - Scenario: a legacy `{"host":"bitbucket"}`, whose values pass unchecked (AC-5.2), must exit 2; the mutant accepts
    it.
  - Evidence: this changed line is unexercised: CI missed line 430. `REFUSED_DELIVERY_OBJECTS` has no host case.
- **R11 (UB-4, AC-7.4)**
  - Scenario: `reference_keywords: []` must exit 2; the mutant accepts it.
  - Evidence: this changed line is unexercised: CI missed line 443.

## 3. Vacuity — FAILED-TO-REFUTE

- The added lines carry no skip, xfail, importorskip, deselect, collect_ignore or commented-out test. Every
  `pytest.mark` is a parametrize.
- Each removed `def test_` is re-added, and its assertions are equal or stronger.

## 4. Red for the right reason — FAILED-TO-REFUTE, one plan deviation

- `red/wave-1.txt`: 95 failed, every one on an AssertionError that the accessor is absent.
- `red/wave-2.txt`: 1131 failed with no collection error. The KeyError rows are behavioural: the steward read the
  defaults.
- `red/wave-3.txt`: 34 failed. `tasks.md` expected one row to fail on an assertion, with every other row passing. In
  the capture:
  - `test_template_config_sends_private_token` failed on FileNotFoundError for the absent template;
  - `test_layout.py::test_every_framework_path_named_in_a_live_file_exists` also failed.

  Both failures come from the absent artefact, not from a test load error.
- Regenerated by reverting each wave: all three reverts failed on assertions (wave 2 also on behavioural KeyError),
  with no collection error.

## 5. Coverage of the change — REFUTED

- R4 to R8, R10 and R11: changed lines that no in-process CI test executes, and that no test falsifies.
- R1, R2, R3 and R9: lines that run in tests, but no test asserts what the criterion requires.

## Restoration

`git status --porcelain` in the verify tree was empty after every batch. HEAD is
42f3a5814206551015248d4dd16a0cab35c06791, and the post-restore run gave `1075 passed`. No `.kiro/` path was touched.

REFUTED R1 R2 R3 R4 R5 R6 R7 R8 R9 R10 R11
