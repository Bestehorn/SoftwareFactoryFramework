# DevOps / IaC review — issue #97, design iteration 02 (delta e142ca1..e9b61d1)

Fix sites: DO-C1 (design.md § D3, the `wait_landed` sentence) matches `Steward.wait_landed` in
`src/payload/scripts/merge_steward.py`, which prints `returned: {why}` and then `said[-1][:600]` of the comments that
start with `merge-steward:`. DO-C2 (design.md § Operability) matches the code it names: `github_api/transport.py`
`_http_failure` ("failed: HTTP {code}") and `gitlab_api/transport.py` `_send` ("answered {status}") raise the error
that `github_wrapper._run_command` and `gitlab_wrapper._report` log before they return `EXIT_API_ERROR = 1`, and
`merge_steward.http_json` raises `HostError` with the status. The other delta items with an operational effect hold:
`enqueue` posts `QUEUED_LINE` through `pr_comment` (requirements.md Requirement 3); `plan#create-a-snippet-note` is
in neither `GATED_OPERATIONS` nor `DESTRUCTIVE_OPERATIONS` of `gitlab_api/commands/call.py`, so the new UB-1 case
reaches `send`; the renamed property module is collected because `pyproject.toml` `testpaths` holds `test`.

### D1 — Operability says every non-blank comment gains the comment marker, an already-marked one included
Severity: D
Location: design.md § Operability
Defect: "Every comment either wrapper or the steward posts that holds a character other than white space gains the
hidden last line exactly once" also covers a text that already carries the comment marker, which AC-2.3 and AC-3.2
send unchanged.
Proposed-edit: replace that sentence's start with "Every comment either wrapper or the steward posts that holds a
character other than white space and does not carry the comment marker gains it as a hidden last line, exactly once;
a text that carries it is sent as it is;" and keep "nothing new is logged or configured."

CLEAN
