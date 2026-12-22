# DevOps / IaC review — issue #97, design iteration 01

### C1 — `wait_landed`'s printed excerpt now shows the comment marker line, and D3 does not say so
Severity: C
Location: design.md § D3
Defect: When a PR comes back, `Steward.wait_landed` prints the start of the last comment that starts with
`merge-steward:` (`print(said[-1][:600])`, `src/payload/scripts/merge_steward.py`). On a marked comment that fits the
excerpt, the printed text now ends in `<!-- software-factory-framework -->`. D3 says "No reader changes" and AC-3.3
covers only which comments are selected, so this change to operator-visible output is unstated.
Proposed-edit: append to D3: "`wait_landed`'s `returned:` output prints the selected comment as stored, so it shows
the comment marker line; no reader is changed for this."

### C2 — Operability leaves out failure reporting and the order of rollout and rollback steps
Severity: C
Location: design.md § Operability
Defect: The section says "nothing new is logged" but not where a forge's refusal of a marked body shows up (the empty
body's marker-only text of `## Residuals` is the case it names), and it does not say why the promotion and a revert
need no order of steps even though the trunk's steward and a promotion branch's wrappers run different releases.
Proposed-edit: replace the section's text with: "It deploys by a release and its promotion (`prompts/update.txt`). The
two `comment_marker.py` modules ship inside the `github_api/` and `gitlab_api/` packages, which the setup prompts copy
whole, and `scripts/toolchain_manifest.py` maps them under its `src/payload/` row. Every comment either wrapper or the
steward posts gains a hidden last line, and nothing new is logged or configured. A forge that refuses a marked body is
reported the way every refusal is reported today: the wrapper writes its error line naming the HTTP status and exits
1, and the steward's `http_json` raises `HostError`. The steward's readers do not change (D3), so a steward of the
previous release reads marked comments the way it reads unmarked ones (AC-3.3), and neither the promotion nor a
rollback needs its steps in any order. Rollback is a revert and a release. Comments already posted keep their hidden
line."

CLEAN
