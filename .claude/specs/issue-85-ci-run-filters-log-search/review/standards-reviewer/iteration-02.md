# Standards review — design iteration 02 (issue #85), delta of 916368a

## Iteration-1 findings at their fix sites

- B1 — resolved. design.md § D2 "Why two copies", § Testing Strategy and § Acceptance Criteria Mapping name
  `test_github_api_ci_contract.py`, `test_github_api_ci_group.py` and `test_gitlab_api_ci.py`. No old name remains in
  design.md, requirements.md or the decision log. `config/toolchain.json` `not_installed` holds
  `src/payload/test/test_github_api_*.py` and `src/payload/test/test_gitlab_api_*.py`, as the new Testing Strategy
  paragraph says.
- B2 — resolved. `print_document` is gone. In D2 each handler writes the driver's document with its own package's
  `_common.print_json`, and D8 says the same. `github_api/commands/_common.py` and `gitlab_api/commands/_common.py`
  both define `print_json(*, value)`.
- C1 — resolved. D2's reuse paragraph now ends with the "imported ... where it is defined, never redefined" sentence.

## Changed regions

No new A or B.

### C1 — AC-4.2's "send no further request" reads, for `--max-runs`, as also stopping the requests of the runs already selected
Severity: C
Location: requirements.md § AC-4.2; design.md § D6 steps 1 and 5
Defect: D6 step 1 meets `--max-runs` when the runs are selected (the extra listed row, or a further run id), and the
selected runs' jobs listings and log reads are still sent after that. Read literally, AC-4.2 forbids those requests.
D6 step 5's "a bound stopped work that remained, the request is never sent" reads the bound as stopping only the work
beyond it. AC-3.1's default (the newest run is searched) needs that reading. So the design is right and the AC wording
is the outlier.
Proposed-edit: in requirements.md AC-4.2, replace "SHALL send no further request" with "SHALL send no request for the
work beyond that bound".

CLEAN
