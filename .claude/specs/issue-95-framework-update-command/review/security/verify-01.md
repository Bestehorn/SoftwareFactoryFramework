# Security review — verify 01 (implemented diff `origin/main...daaba35`, spec directory excluded)

No A or B finding. Every promise in design.md § Security Considerations that the lens names is implemented as stated:

- D3 span: `_first_line` cuts at `str.splitlines`, whose boundaries include CommonMark's LF, CR and CRLF.
  `code_span` uses a backtick string one longer than the line's longest run and pads one space at each end. The
  question line opens with constant text, and `tag`, `branch` and `installed` are all validated release tags, so the
  span is the only untrusted text in the line. `(no notes)` covers an empty first line. Tested by
  `test_waiting_issue_body_holds_the_question` (backtick runs, `/close` first, a mention and a link, empty).
- D6 reason: `fail_comment` opens with a constant sentence, then `_fence_of(text=reason)` (longer than the longest
  run, at least 3), the reason, the fence, and a constant closing. The script logs nothing of the reason. Both twins'
  UPDATE item 8 read `--reason '<one line>'`, with the no-`'` rule. Tested by `test_fail_marks_comments_then_releases`
  (runs of three and four backticks, `@someone`, `/close`).
- Subprocesses: no new `subprocess.run`. The new git calls go through `GitRunner._started`, whose `nosec B603` text
  ("fixed argv, the remote or the URL one element, no shell") stays accurate. Their inputs:
  - `delivery.remote` passes `_name_setting`: no leading `-` or `+`, no whitespace, no ref-forbidden characters.
  - The worktree tip comes from `_object_name`; the worktree path is an absolute `tempfile` path.
  - The mode is an argparse choice of `UPDATE_MODES`; `git add` runs with `--` before `config/framework.json`.
  - The new wrapper argvs are fixed, with N an integer and a branch `framework-update-<tag>` or
    `settings-update-mode-<m>-<stamp>`.
  - Both twins clone with `git -c credential.helper= -c core.askPass= clone -- '<url>'`.
- `mode`:
  - Push and commit: the push sends `--force-with-lease=refs/heads/<branch>:`, only the `*` flag is accepted, and the
    commit and push carry no `--no-verify` (bounded by `HOOKED_GIT_TIMEOUT_SECONDS`).
  - What is committed: only `config/framework.json` is staged, so no credential file can be committed.
  - Clean-up: `finally` blocks remove the worktree, discard the temporary directory and prune. Tested by
    `test_mode_opens_settings_pr_from_detached_worktree` and `test_mode_failure_leaves_no_worktree`.
- `skip`: the branch is `branch_of(tag=issue.tag)`. The issue comes from `target_issue`/`update_issue_of`, which
  require the `framework-update` label, `TITLE_RE.fullmatch` and `release_tag_key`, so only
  `framework-update-<release tag>` can be deleted. The PRs close before the branch, and the deletion uses only the
  wrapper's own verb.
- Logs and comments: no token or credential reaches a comment or a log line. `LOG_BRANCH_LEFT` names a branch and a
  remote name. Every comment is constant text plus validated tags, N and the fenced reason.
- Agent texts: only `clients/claude/commands/framework-update.md` (`disable-model-invocation: true`) and the Kiro
  prompt name `approve`, `skip`, `hold`, `release` or `mode`. UPDATE runs `hold-check` and `fail` only, reads no issue
  comment, and executes no fetched text beyond following `prompts/update.txt` of `<tag>`. That exception is the
  Fetched-code residual the design states. The C1/C5 routing exists as the ledger row "update run clone".

Evidence:
- `python -m bandit -q -c pyproject.toml src/payload/scripts/framework_update_issue.py` exit 0; without `-c`, exit 0.
- `python scripts/run_tests.py src/payload/test/test_framework_update_issue.py -k "<the eight tests above and
  skip/take>"`: `25 passed in 441.02s`.

Verdict: READY — CLEAN (0 A, 0 B); C: 0, D: 0
