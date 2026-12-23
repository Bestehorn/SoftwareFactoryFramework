# Security review — issue #101, VERIFY iteration 01

Lane: security. The implemented diff `9e52239..9b0d08a`, read at `9b0d08a` (`git show HEAD:<path>`), against
design.md D2, D3, D4, D7, D9 and § Security Considerations.

## Findings

None at A or B. No C or D finding either: each item below was checked against the code, and the code does what the
design says.

## Checked with no finding

- Claimer ids at the boundary: `claim_label.py` `claimer_host` / `claimer_run` are the argparse `type` of `--host`,
  `--claim-host` and `--run-id` in both wrappers (`claim.py` `_add_claimer_arguments`, `_add_release_issue_arguments`;
  `issue.py` `_add_claimer_options`, `_register_claims`). `_is_claimer_id` checks the cap and applies `CLAIMER_ID_RE`
  with `re.fullmatch`. The pattern has ASCII ranges only and no `re.IGNORECASE`, so a space, `=`, a line break, `@`,
  `#` or any shell metacharacter is refused with exit 2. A defaulted `socket.gethostname()` goes through the same
  check in each `resolve_claimer` (exit 1, nothing written). The two `claim_label.py` copies are byte-identical
  (`git diff HEAD:… HEAD:…` printed nothing).
- Forge text read back: `claimer_of` accepts only a whole-string `CLAIM_DESCRIPTION_RE` match whose ids pass the same
  caps. It is a linear pattern with no nested quantifier, so a long GitLab description cannot cause backtracking. A
  description that is not text, or names no claimer, gives holder `None`, and that is refused (fail-closed) on start
  and on plain release. GitHub repeats a description that names no claimer only through `json.dumps` (`_holder_text`,
  ASCII-escaped), and in `details` through the entry script's `json.dumps`. GitLab never repeats the description
  (`_label_names`). The holder host in a refusal's `--claim-host` hint has passed `CLAIMER_ID_RE`, so the suggested
  command contains nothing a shell would interpret.
- Path parameters: the label name is `CLAIM_LABEL_PREFIX` plus the `type=int` issue number or iid, with no caller
  text. Both registries percent-encode path values (`github_api/registry.py` `quote`; `gitlab_api/registry.py`
  `quote(safe="")`, which refuses `.`, `..` and empty segments). GitLab sends `include_ancestor_groups` as `false`
  (`registry._text`), and its retire deletes by the read's integer `id`.
- Overriding another claim: on GitHub, `--force` bypasses only the foreign-assignee check and the legacy-claim check.
  `_refuse_held_claim_label` refuses a live label that names another claimer or none, whether or not `--force` is
  given. `--claim-host H` retires only a label that names host H (`_release_retires`; GitLab `release_issue`) and
  otherwise writes nothing. A plain release of another claimer's label is refused with no write. Both forges' issue
  steps remove only the token's own login or user. Spoofing a claimer id is open to anyone who can manage labels, as
  § Security Considerations "Trust" states. The texts allow a takeover only after an explicit go-ahead
  (`work-issue.md` Step 2).
- Steward: `issue_release_claim` deletes `/labels/sff-claim-<number>` on both adapters. `number` is an `int` from
  `referenced_issues` (`int(...)` over `\d+`). `http_json` answers a `404` on a `DELETE` as `{}`, and any other error
  is raised before the in-progress label is removed, so the release fails closed. The headers stay out of the URL and
  the error text (as before this change).
- Logs and errors: no added line contains a token, header or credential path (the added lines contain no
  `ghp_`/`glpat-`/`Bearer`/`PRIVATE-TOKEN`/`secret`). The new texts are the claimer ids, the label name, and the
  create error that `_acquire_claim_label` logs, which is the forge answer the entry script would print anyway. GitLab
  `_refuse_legacy_claim` repeats issue label titles and usernames as the pre-existing `_verify_claim` already does.
- Concurrent forge runner: `_invoke_together` passes each argv as a list with no `shell`, `stdin=DEVNULL`, and the
  same inherited environment as `_invoke`. On a start failure or a timeout it kills every process not yet answered and
  finishes each one's `communicate()` (`_stop_processes`), then raises `ForgeCommandError`, whose text is the argv,
  which holds no token. GitLab `run_together` reuses it (`_REUSED._invoke_together`). The race tests pass no
  `--path owner=`/`repo=`/`id=`, so every write goes to the clone's ephemeral `sff-test-*` origin, and they import no
  `subprocess`.
- Dependencies: the shipped modules import the standard library only (`argparse`, `re`, `dataclasses`, `socket`,
  `json`).

Verdict: READY
A: 0 B: 0 C: 0 D: 0

CLEAN
