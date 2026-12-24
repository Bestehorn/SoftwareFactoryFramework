# DevOps / operability review — issue #90 design, iteration 03 (delta)

## Iteration 2 findings

- **DO2-1 (B) — RESOLVED.** D9 "Writers" now keeps a record of the update steps only "while the newest tag is the tag
  it names and is newer than the calling working tree's installed tag", and says a listing from a working tree on
  that tag replaces it with `current` (D6 steps 1 and 2). That matches D6's order, where step 1 runs before step 2.
  Residuals, second bullet, gives #93 the defence on the same terms. DO3-1 tightens one clause of the restated text.
- **DO2-2 (C) — RESOLVED.** Scenario 7 carries the proposed step word for word. Traced against D4 and D6: the linked
  worktree's throttled call computes `decide(newest=v2026.01.06, installed=v2026.01.06)`, so step 1 gives `current`
  and exit 0. The main checkout's call has installed `v2026.01.05`, an `available` record and a tag dated 2026-01-06
  past its two-day age, so step 4 gives `available` and exit 10. Neither call writes (AC-2.2). The step lists
  nothing because the stamp is fresh, and `scripts/`, `.claude/hooks/`, `config/framework.json` and the marker reach
  the linked tree through the fixture's one commit. An `installed_tag` that read the main checkout's marker now
  fails this step.
- **DO2-3 (C) — RESOLVED.** Operability "Reset" carries the sentence. `framework_settings.TEMPORARY_PREFIX` is
  `.framework-settings-` and `TEMPORARY_SUFFIX` is `.tmp`, so the pattern it names is the file that
  `_write_atomically`'s `mkstemp` leaves when its `except` branches never run.
- **DO2-4 (C) — RESOLVED.** Operability "Diagnostics" carries the sentence.

## Delta

**How the `record-source` step fails visibly: no defect.** Each failure produces a signal in the same run:

- These failures exit 1 and write a message on standard error (D2 `main`), with nothing written (AC-7.2):
  - a failed `get-url`: no `origin`, a path that is no repository, git missing, or the timeout;
  - a refused write: `set_value`'s `MESSAGE_MIGRATE_FIRST` beside an old file, an invalid
    `config/framework.local.json`, or a `write_atomically` error.

  `set_value` writes only after `_raise_if_any`. `_parse_string` returns its text unchanged, so no `SettingsError`
  from `set_value` repeats the URL.
- If the agent misses the exit status, the empty `update.source_url` still fails two items of the Part 11 / PART 13
  checklist that D8 adds:
  - `get update.source_url` must print a URL;
  - the check's exit 14 is not among the accepted 0, 10, 11 and 12 (13 for `off`).

  `prompts/update.txt` step 8 runs "the setup prompt's checklist (every check run by you, in this worktree)" after
  step 7's `record-source`, so an update fails it before its push. A stored URL that the check refuses (`::`) fails
  the same item with exit 1.
- A plain `cp` of `templates/config/framework.json.template` later in the setup prompt would overwrite the file that
  Part 5.3 wrote, losing both keys, and would fail the same items. The prompt's prose already says to merge into the
  file "where it exists — Part 5.3's `set` may have written it".

**Scenario 7's two-worktree step: no defect.** See DO2-2 above.

**D9 "Writers": one clause overstates** (DO3-1).

### DO3-1 — "Writers" says a listing from a working tree on the record's tag always answers `current`
Severity: C
Location: design.md § D9 "Writers", fourth sentence
Defect: "From a working tree whose installed tag is not older than the record's tag, a listing or a throttled call
answers `current`" is true for a throttled call, which D4 decides with the record's tag as the newest. It is false for
a listing that finds a release newer than that working tree's installed tag. There D6 step 1 does not apply, and
step 2 keeps no record that names an older tag ("A record of the update steps for an older tag is replaced"). Steps 3
and 4 then record `held` `cooldown` or `available` for the new tag, with exit 11 or 10. The exit table and the keep
sentence before it are correct, and #93's obligation to keep its record does not change.
Proposed-edit: D9 "Writers", fourth sentence → "From a working tree whose installed tag is not older than the
record's tag, a throttled call answers `current`, and a listing replaces the record: with `current` while the listed
newest tag is not newer than that working tree's installed tag (D6 steps 1 and 2), else with the state D6 steps 3 and
4 decide; #93 owns keeping its record until the update lands."

CLEAN

Verdict: READY
