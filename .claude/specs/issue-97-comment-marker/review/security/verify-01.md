# Security review — issue #97, VERIFY delta (a90e595..6f9d55d, src test docs)

Reviewed: both `comment_marker.py` copies, both `registry.send` marking sites, both `call.py` refusal orders, the
steward's `marked_text` and its three comment writers, and the new and changed unit, property and forge tests.

No findings.

- The marker is not used as proof of authorship. `carries_marker` has no production caller in `src/`; its tests and
  the forge suites are the only ones. Its docstring, the module docstring and `docs/forLLMConsumption.md` each say
  it is no proof of authorship.
- Marking cannot bypass or change a refusal.
  - GitHub `cmd_call` decides every refusal before `registry.send`: `refuse_gated`, `refuse_raw_body`,
    `refuse_destructive` and `check_call`. Inside `send`, marking runs after `_check_names` and touches only the
    `body` member, so `expand`'s path checks see the same values.
  - GitLab `prepare_call` runs `refuse_gated` first and `registry.encode` on the unmarked values; `send` marks only
    afterwards.
  - `plan#create-a-merge-request-note` is still refused with no request sent
    (`test_call_still_refuses_the_merge_request_note`).
  - A raw `--input` body for a JSON comment write is refused in both wrappers, so no raw path sends an unmarked
    comment body.
- Input handling:
  - `marked_members` copies the mapping and replaces only a `str` `body`. A non-`str` value (`-F` JSON, a `--file`
    path) is copied as given.
  - The caller's mapping is not changed (`test_marked_members_marks_only_a_text_body` checks this with a deep copy).
  - Both wrappers rebind a local name and leave the caller's values alone.
- Injection: the marker is a constant added after `"\n\n"`, and no part of the comment text goes into it. A text
  that already holds the marker is sent unchanged (AC-2.3). The remaining display effects (an unclosed fence, a note
  that is only quick actions) are already listed as residuals.
- Secrets and logging: no product code gains a log line.
  - The new GitLab test token `glpat-gitlab-api-comment-marker-test` follows the per-module fake-token precedent, <!-- pragma: allowlist secret -->
    carries `# pragma: allowlist secret`, and is written only under `tmp_path` with the socket guard on.
  - The fake hex IDs (`HEAD_SHA`, `DISCUSSION_ID`, `COMMIT_ID`) carry the pragma and are not credentials.
  - The forge assertion messages print comment bodies and rendered HTML, never a token.

CLEAN
