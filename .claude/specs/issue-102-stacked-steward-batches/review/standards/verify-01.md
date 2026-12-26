# Standards review — verify iteration 01 — issue #102

Scope: `git diff origin/main...HEAD -- . ':!.claude/specs'` (9 files), checked against `.claude/rules/`, `CLAUDE.md`,
design.md D1 to D14 and tasks.md Conventions.

## Findings

### STD-V-1 — `World.__init__` keys `retry_culprit_once` with a literal although the module has a constant for it
Severity: C
Location: src/payload/test/test_merge_steward.py § `World.__init__` (the `pinned` settings)
Defect: The rewritten line `pinned: Dict[str, Any] = {"retry_culprit_once": False}` keys the settings document with a
string literal. The module already defines `RETRY_CULPRIT_ONCE = "retry_culprit_once"`, and the new keys of the same
block use constants (`DELIVERY_STEWARD_MEMBER`, `STEWARD_BATCHES_IN_FLIGHT`). The literal was already there before this
change (`{"retry_culprit_once": False, **(steward_settings or {})}`), and older rows of the module use it too
(`make_world(steward_settings={"retry_culprit_once": True})`). So it is unclear whether this breaks
`coding-standards.md` rule 1: the line carries the literal forward but does not introduce it.
Proposed-edit: Replace `{"retry_culprit_once": False}` with `{RETRY_CULPRIT_ONCE: False}`.

## Conformance checked (no finding)

- Named arguments (rule 4): every new call site names its arguments, for example
  `self._landed_upto(trains=trains, trunk=trunk)`, `self.git.is_ancestor(ancestor=trunk, descendant=target.sha)`,
  `self.after_batch_landed(sha=target.sha)`, `self.reverify(trunk=trunk)`, `self.build(base=base, chosen=chosen)`,
  and `_steward_in_process(repository=..., steward_settings=...)` in the forge module. The exceptions are callees that
  rule out naming. Builtins with positional-only parameters: `next`, `str.lstrip`, `dict.setdefault`, `list.count`.
  Varargs helpers whose signatures already existed or that the design names: `git(cwd, *args)`,
  `World.set_batch(trains, *states)` (design § Testing Strategy) and `Steward._do(what, action, *args, **kwargs)`.
  The single-line `_do` call sites (for example
  `self._do(f"PR #{number}: -label {label}", self.host.pr_remove_label, number, label)`) pass `what` and `action`
  positionally, and `_deploy_landed` does the same.
- Keyword-only signatures that design D2, D4, D5 and D8 and tasks.md Conventions name: `_stack(self, *, ordinary)`,
  `plan(self, *, trunk, base, flight, solo_allowed)`, `_choose(self, *, queued, flight, solo_allowed)` and
  `_finish_solo(self, *, batches, stack, settled)`. `build(self, base, chosen, *, solo=False)` matches D4 as written.
- JSON-field constants (rule 1):
  - D11: `STATUS_FIELD_BASE`.
  - D1: `STEWARD_BATCHES_IN_FLIGHT`, `KEY_STEWARD_BATCHES_IN_FLIGHT` and `MINIMUM_BATCHES_IN_FLIGHT`, placed beside
    `KEY_STEWARD_OVERLAP_EXEMPT_PATHS`.
  - The forge module: `MEMBER_BATCH_SIZE`, `MEMBER_BATCHES_IN_FLIGHT` and `TRAILER_BASE`.
  - The new `_STEWARD_ROWS` row names its key as a literal, as every other row of that table does.
- Docstrings (D13): `finish`, `plan`, `_choose`, `build`, `land`, `_finish_solo` and `_landing_due` each name
  `issue #102 design D<n>`. So do `Flight`, `_stack`, `_deploy_landed`, `_free_slot`, `tick`, `after_batch_landed`,
  `_do` and `Settings.batches_in_flight`.
- Suppressions: the only added line with a suppression is `finish`'s `# noqa: C901`, which `origin/main` already has.
  No `type: ignore`, `nosec` or `pragma` was added.
- Line length: no added line in the merge_steward, test_merge_steward or forge diffs is longer than 120 characters
  (searched for `^\+.{121,}$`: no hits). `evidence/green/checks.txt` records ruff check, ruff format, mypy and bandit
  as passing.
- Imports and errors: imports are absolute and standard library only (`typing.Set`, and the forge module's `abc` and
  `contextlib`), so there is no dependency change. `_refuse_batches_in_flight` raises the existing `ConfigError`,
  naming the key and the value.
- Class names (rule 9): the hierarchy is visible in the names, `StewardQueue` → `FailingPrStewardQueue` and
  `StackedStewardQueue`.
- Product and toolchain: every path is a product file or a project file (`project-specific.md` table). None is a
  toolchain path. The branch's commit messages carry no attribution (searched
  `git log origin/main..HEAD --format=%B`: no hits).
- Docs: `docs/forLLMConsumption.md` says nothing about one batch at a time, and `prompts/setup-claude.txt` Part 7.1
  leaves the list of keys to `schema`. Neither is out of date.

## Residuals

- C, outside this ask: the train entry in `Steward.status` still has the literal keys `"train"`, `"branch"`, `"prs"`
  and `"ci"` and the positional call `self.host.ci_state(t.branch, t.sha)`, both from `origin/main`. This diff only
  re-wrapped them to add `STATUS_FIELD_BASE` (`coding-standards.md` rules 1 and 4). It can become a findings-ledger row
  if the conductor routes it.

CLEAN

A=0 B=0 C=1 D=0
Verdict: READY
