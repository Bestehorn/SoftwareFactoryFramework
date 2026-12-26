# Security review — issue #102 implementation (VERIFY), iteration 01

Lane: security. Reviewed: `git diff origin/main...HEAD -- . ':!.claude/specs'` at b99e535 (`merge_steward.py`,
`framework_settings.py`, the two steward CI templates, `delivery.md`, `forge_merge_steward.py`, `forge-suite.md`),
against design D1, D2, D6, D8, D9, D13 and UB-1.

## Checks asked for

- **A batch lands only on its exact tested base (UB-1, D6, D9): holds.** `Steward.finish` calls `land` on a batch
  that has nothing on the trunk only after `if not landed_upto and trains[0].base != trunk:` has failed to abandon it.
  `trunk` is the value the walk last fetched, and it is fetched again after every `land` (`trunk = self.fetch()`).
  `land` keeps `is_ancestor(ancestor=trunk, descendant=target.sha)` and the plain push
  `f"{target.sha}:refs/heads/{self.s.trunk}"` with no force. Take a batch stacked on train n of a batch that landed
  only up to L < n. After the re-fetch its base is not equal to the trunk, so it is abandoned (`delete_trains`), and
  trains L+1..n never reach the trunk through it. A batch whose predecessor is still in `flight.stack` only waits; its
  states are read and nothing is judged. `_finish_solo` fetches again before `_judge_solo`, which still requires
  `train.base == trunk`.
  - Deploy: `_landed_tip` is set to None right after a push and when `land` returns False.
    `after_batch_landed(sha=…)` notes a SHA only once its records are complete, and only by ancestry.
    `_deploy_landed` runs in `finally` and dispatches only `_landed_tip`, so no untested or non-recorded commit
    reaches `trigger_deploy`. `_do(..., self.host.trigger_deploy, sha=tip)` matches `trigger_deploy(self, sha: str)`
    on both adapters and on `FakeHost`.
- **The `batches_in_flight` input is validated (D1): holds.** `_refuse_batches_in_flight` refuses
  `isinstance(value, bool) or not isinstance(value, int) or value < MINIMUM_BATCHES_IN_FLIGHT` with a `ConfigError`
  that names `KEY_STEWARD_BATCHES_IN_FLIGHT`. `load_settings` reaches it through `_refuse_steward_shapes` for both
  settings forms. A float, a string and a boolean are all refused. A large value cannot loop the fill without end:
  every ordinary batch `build` returns lists at least one PR, `_choose` passes over every PR in `flight`, and a plan
  with no ordinary train ends the loop. So the fill ends once the queue is used up. The value is read only from the
  default branch's settings. The templates still check out the default branch, and their triggers are unchanged.
- **No command or ref is built from unvalidated input: holds.** The `Steward-Base` trailer text (`Train.base`) is
  used only in comparisons (`finish`, `_stack`, `_finish_solo`, `_judge_solo`, `_landing_due`), in `[:12]` slices
  in report lines (the same pattern as the abandon line it replaces), and in `status --json` through `json.dumps`.
  It never reaches git. The git argument `base` in `build` is `flight.stack[-1][-1].sha`, an object name from
  `for-each-ref --format=%(objectname)`, or the trunk from `rev-parse --verify`. It flows into `worktree add
  --detach`, the `{base}..{head}` scan, the `Steward-Base` trailer and `_fresh_batch(trunk=base)`, so a branch name
  stays `<train_prefix><UTC second><7 hex>`. `delete_trains` deletes only branches that `TRAIN_REF_RE` matched under
  `train_prefix`. The only new remote writes are those deletions and the trunk push.
- **Nothing logs or prints a credential: holds.** The new `Report.say` lines carry batch ids, train indices, PR
  numbers and SHA prefixes. `_do` forwards `**kwargs` and logs only `what`. The refactored forge helper
  `_steward_in_process` keeps the per-command credential helper and `read_test_token`, and it prints or logs neither.
  A scan of the 1,662 added lines for token prefixes, `token = "…"`, `password`, `secret`, `AKIA` and `Bearer `
  matches nothing.
- **The CI templates change no trigger, permission or concurrency (D13): holds.** In
  `templates/ci/github-merge-steward.yml.template` and `templates/ci/gitlab-delivery.gitlab-ci.yml.template`, every
  one of the 30 added or removed lines is a `#` comment, so no executable line changed (checked with
  `git diff -U0` and a filter for non-comment lines, which found none). `.github/workflows/` is not in the diff.

## Findings

None.

## Residuals

None new. The `train_prefix` push exposure (anyone who can push such a branch can have a green train landed, can
take a slot, or can stall a tick) and the missing train-run cap are already recorded in design.md § Residuals and
requirements.md § Out of scope. The implementation adds no path that widens either one.

CLEAN
A=0 B=0 C=0 D=0
Verdict: READY
