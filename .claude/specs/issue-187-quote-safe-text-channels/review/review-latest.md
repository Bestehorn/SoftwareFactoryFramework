# Design review — latest (issue #187)

Iteration: 01 (design.md and requirements.md at 65c1f93)
Verdict: NOT-CLEAN — 2 A, 9 B across five lanes

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| security | CLEAN | 0 | 0 | 2 | 0 |
| devops | CLEAN | 0 | 0 | 5 | 0 |
| standards | NOT-CLEAN | 0 | 2 | 2 | 1 |
| test-architect | NOT-CLEAN | 0 | 6 | 4 | 1 |
| best-practice | NOT-CLEAN | 2 | 1 | 2 | 0 |

## To apply (each by restating or removing text; test rows may be added)

- best-practice A1: the Python spelling of the quoted-term pattern becomes `(?:\A|(?<= ))"[^"]+"(?= |\Z)`.
- best-practice A2 = standards D1 = test-architect D1: `exclude_categories` in the AC-2.2 sketch.
- best-practice B1: D8 item 4 says cmd groups words only inside `"`; items 2 and 3 use `"` there.
- standards B1: named parameters at every call site the design writes (`read_text_file(text=path)`, a `TextReader`
  protocol for the injected reader, `mktemp(basename=)`, `reader(text=)`).
- standards B2 = devops C1: the reader's tests are `src/payload/test/test_github_api_text_file.py` and
  `test/test_github_api_text_file_properties.py` everywhere the design names them.
- test-architect B1: the driver property and the `no-query` refusal row are listed as changed rows.
- test-architect B2: `refuse_both_bodies` keeps today's text and appends a sentence naming the file options.
- test-architect B3: the reader's row, the GitLab compat rows and the steward row check that standard error names the
  option and the path; the golden row says "giving a missing file".
- test-architect B4: the four required pairs get a "neither given exits 2, no request" row.
- test-architect B5 = devops C2: the end-to-end title holds three role words, adjacent, one space apart; step 4 adds a
  negative phrase search on a pair that is adjacent nowhere and expects exit 10.
- test-architect B6: AC-2.4 excludes the `call` row.
- C findings applied as their lanes propose: security C1, C2 (residual); devops C3, C4, C5; standards C1, C2;
  test-architect C1 to C4; best-practice C1, C2 and its residual. `## Residuals` stays within ten lines.

## Next

Delta iteration 02 for standards, test-architect and best-practice; security and devops are CLEAN and are not re-run.
