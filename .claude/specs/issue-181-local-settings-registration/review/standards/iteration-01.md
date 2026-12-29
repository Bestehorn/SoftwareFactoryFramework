# Standards review — design iteration 01 — issue #181

### S1 — The usage line D2 prescribes is 121 columns and fails ruff E501
Severity: B
Location: design.md § D2, CLI paragraph (the module docstring usage line)
Defect: Indented as the module docstring's other usage lines (four spaces), the prescribed line
`python .claude/hooks/hooks.py registration --local --no-commit  # record the whole registration (settings.local.json)`
is 121 columns; `ruff check --stdin-filename src/hooks/hooks.py -` under the project profile reports
`E501 Line too long (121 > 120)`.
Material-because: unmaintainable-by-rule coding-standards.md (rule 7, line length 120, enforced by ruff): the text as
written turns CI's `verify (lint)` leg red.
Proposed-edit: replace the quoted usage line with
`python .claude/hooks/hooks.py registration --local --no-commit  # record every entry (settings.local.json)`
(the same ruff run: `All checks passed!`).

### S2 — Operability flags one changed verdict; the D3 and D4 tables change three
Severity: B
Location: design.md § Operability, first bullet
Defect: The bullet names "the one verdict that changes for an existing install" as the `selftest` FAIL where no file
registers on a `python` host, but the design also changes: (a) a `python3` host whose `.claude/settings.json` is
absent and whose local file holds only today's per-host record, whose gates start today: `--check` 2 becomes 1 and
`selftest` PASS-with-WARN becomes FAIL ("Local drift"), as the design's own Changed row for
`test_the_selftest_judges_the_per_host_record` states; (b) a `.claude/settings.json` holding only project hooks with
nothing local: `--check` 1 today (`registration_check` → `_field_drift` "no framework entry") becomes 2 ("Nothing
registers").
Material-because: unmaintainable-by-rule design-principles.md (rule 3: an unavoidable breaking change is flagged
explicitly); the release that ships this inherits an incomplete list of changed verdicts.
Proposed-edit: replace the bullet with "The verdicts that change for a checkout whose `.claude/settings.json` holds no
framework entry: where no file registers, `selftest` now FAILs on a `python` host too, and `--check` exits 2 also
where `.claude/settings.json` holds only project hooks (today 1); where the local file holds only the per-host record
(a `python3` host), `--check` exits 1 (today 2) and `selftest` FAILs (today PASS with a WARN) until
`registration --local --no-commit` runs."

### S3 — DL-004 to DL-006 cite a design section that no committed revision holds
Severity: B
Location: decisions/decision-log.md § DL-005 Evidence (also the first Evidence item of DL-004 and DL-006)
Defect: The Evidence cites design.md "Decision needed" items 1 to 8; the design.md of commit 91404bb carries only
`## Decisions needed` ("None open"), and the phrase occurs in no other file of the spec, so DL-005's only evidence,
and the alternatives behind its six accepted items, point at nothing.
Material-because: unmaintainable-by-rule agent-state-convention.md (§2 rule 3: every entry cites concrete evidence,
path + symbol; a decision whose driver cannot be cited is itself a defect).
Proposed-edit: the decision log's writer appends `DL-007` (Supersedes: the Evidence of DL-004, DL-005 and DL-006;
decisions unchanged) citing the sections that now carry them: design.md § D1 `NO_COMMIT_MARKER` and the hook
predicates (DL-004); § D2 CLI, § D3 rows "Nothing registers" and "Local drift", § D3 `_launcher_views`, § D3
Committed `_doubled_half`, § D4 (DL-005); requirements.md § Requirement 4 preamble and AC-4.1 (DL-006).

### S4 — `registration_block(...)` named where its parsed `hooks` object is meant
Severity: C
Location: design.md § D2 step 3; § D3 `local_registration_check`
Defect: `registration_block` returns JSON text; `_add_entries(settings, block)` and the comparison need the `hooks`
object, which `_add_per_host_entries` and `per_host_check` obtain today with `json.loads(...)[FIELD_HOOKS]`.
Proposed-edit: in both places write "the `hooks` object of `registration_block(interpreter=..., no_commit=True)`".

### S5 — "absent" in `_shared_file_registers` is not `registration_check`'s test
Severity: C
Location: design.md § D3 `_shared_file_registers`
Defect: `registration_check` treats `not path.is_file()` as missing; an "absent" read as "does not exist" sends a
non-file `settings.json` path to the committed judgement through the unreadable branch, while `registration_check`
reports it as missing, so the two readers of one file classify it by different tests.
Proposed-edit: "absent → `False`" becomes "not a file (`path.is_file()`, as `registration_check` tests it) → `False`".

NOT-CLEAN (0 A, 3 B)
