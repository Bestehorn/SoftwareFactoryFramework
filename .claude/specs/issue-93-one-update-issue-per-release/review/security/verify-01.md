# Security review — verify 01

Lane: security. Subject: the implemented diff `37995cd..073e2c3` (`src`, `test`, `clients`, `prompts`, `docs`) against
design.md § Security Considerations, § D2 to § D9, and the fixes of iterations 01 and 02.

## Findings

### C1 — The trunk fetch runs before `delivery.trunk` is checked as a ref part
Severity: C
Location: src/payload/scripts/framework_update_issue.py § `read_trunk`, `_name_setting` (design.md § D4 step 2, § D6
step 1, § D7)
Defect: `_name_setting` refuses only a leading `-`, so a `delivery.trunk` holding `:` or a leading `+` reaches
`git fetch --no-auto-gc <remote> <trunk>` as a `src:dst` refspec that writes, or with `+` force-writes, a local ref.
`framework_settings._ref_part`, which refuses `:` (`REF_FORBIDDEN_CHARACTERS`), runs only afterwards, inside
`read_settings(..., trunk=True)`. Iteration 01's "Checked and clean" said that both values pass `_ref_part` before
they are used, which is not what the code does. The value comes from the working tree's own `config/framework.json`,
which is as trusted as the script itself, so no trust boundary is crossed and nothing is exploitable.
Proposed-edit: in `read_delivery`, check `delivery.remote` and `delivery.trunk` with `_ref_part`'s rules before
`read_trunk`'s fetch (expose them as `framework_settings.ref_part`), and refuse a leading `+` in `delivery.trunk`.

## Checked and clean

- Credentials: the script reads no credential. `CREDENTIAL_FREE_OPTIONS` is `LISTING_OPTIONS` up to `ls-remote`,
  which is exactly `-c credential.helper= -c core.askPass=`, a value `test_framework_update_check.py` pins. The
  listing (`LISTING_ARGUMENTS`) and the notes fetch both carry these options, run under `listing_env()`, and run only
  after `url_refusals` has refused option-like URLs, `::` transports and user information. The notes fetch's
  `--git-dir` is a fresh `TemporaryDirectory`, so the project's local configuration does not apply to it.
- Processes: every `subprocess.run` gets an argv list with no shell, `stdin=DEVNULL` and a timeout
  (`WRAPPER_TIMEOUT_SECONDS`, `GIT_TIMEOUT_SECONDS`). Git's streams go to `TemporaryFile`s, so a timeout cannot hang
  on a pipe. Both calls and the `subprocess` import carry `nosec` notes that justify them. Error messages name the
  verb through `_verb`, which stops at the first option or number, plus the child's standard error. No body, token
  or argument value is logged.
- Untrusted input:
  - A title matters only through `TITLE_RE.fullmatch` plus `release_tag_key`.
  - Numbers must be positive integers that are not booleans (`_number_of`).
  - Branch refs are built only from validated tags, and refspec tags come from `release_tags`.
  - `ls-remote` tips and the trunk tip must fullmatch `OBJECT_NAME_RE`.
  - `update.mode` is limited to `UPDATE_MODES`, and `installed` passes `marker_text_tag`.
  - Bodies go through `--body-file` (GitHub) or as a single argv element (GitLab, `call -f description=...` cut at
    the first `=`). The body starts with `Origin:`, so argparse never reads it as an option.
- Fence: `render_body` uses a fence of `max(3, longest backtick run + 1)` backticks. The `MESSAGE_MIDDLE` case
  (a nested fence, `/close`, and a run of four) exercises it. `~~~` lines cannot close a backtick fence.
- Push and labels: every push has `--force-with-lease`. The create push uses the empty expect and counts only `*`
  as accepted. The takeover uses `:<X>`, with X validated, and pushes T only when X is its ancestor, otherwise X
  itself, so no history can be lost. The test at `LEASE_PREFIX` asserts that no push lacks a lease. Labels change
  only through `label-add`. The GitHub retitle sends title and body only, and the GitLab `call` sends no `labels`
  member.
- Close: `_create` closes only `own.number`, the number its own create printed, after commenting
  `Duplicate of #<lowest>`, and it never closes another issue.
- Order: in `take`, the hold is listed after the branch read and before `claim`. A claim refusal pushes nothing,
  and a refused or failed push releases the claim with the same run id and host. In `ask` mode, `label-add`
  precedes `retitle_issue` (iteration 01 B3).
- Merge gate: `prompts/update.txt` step 8 runs `hold-check` before both the direct merge and `enqueue-pr`, and
  merges only on 0 or 13. `hold-check` takes no lock. `EXIT_ERROR`, `EXIT_NOT_CONFIGURED` and usage errors all stop
  the merge, so it fails closed.
- Wrapper verbs: GitHub `issue list`, `list-prs` and `label create`, and GitLab `mr list` and `label create`, read,
  or create one label. They have no delete and no whole-set write. Path parameters are percent-encoded
  (`registry.quote`) and queries are urlencoded. A read-back error other than 404 propagates. `-X sff_test_marker`
  is forwarded only when the script itself carries it.
- Gate: `ORIGIN_RE` gains one alternative. `SPAWNED_RE`, `RATIONALE_RE` and `SUBJECT_RE` are unchanged, so the gate
  opens no new path.
- End-to-end token handling:
  - GitHub: `prepare_clone` writes the token file, the `credentials/` exclude line and `origin`. The helper string
    holds the file's path, never the token. The token is a local of a non-generator fixture.
  - GitLab: the token bytes are copied with `_write_owner_only` into `.git/sff-forge-token` and
    `credentials/gitlab-pat.txt`, the latter excluded.
  - Both setup commits add files by name only. Every clone and the bare source live under the session workspace,
    which `remove_tree` deletes in the fixture's `finally`. No token reaches a log or an assertion message.

Verdict: READY
