# Requirements — hold a rolled-back or skipped release in the lock (issue #171)

## Overview

Today the only record that a release must not be applied is a closed update issue on the forge
(`framework_update_issue.Filing._skipped`). After `git revert -m 1 <update merge>` of an update applied by hand with
`prompts/update.txt`, no closed update issue of the tag exists: `framework_update_check.decide` answers
`available <tag>` again and `Filing._create` files the update issue again.

This change records a hold in the installer lock `config/framework-lock.json` (#168), written in the same commit as
the rollback, and makes the update check, the update step `file` and the installer engine's `verify` honour it. The
closed-issue skip and the label hold stay as they are; the hold stands beside them.

Out of scope: side effects an applied release already took; rules loaded in running sessions; the forge hold label
(built, UB-2); withdrawing a release for every project (a fix release is tagged and
`update.minimum_release_age_days` limits the spread); release notes and the release workflow (#173).

## Glossary

- **Lock**: the installer engine's committed record, `config/framework-lock.json` with its checksum file
  `config/framework-lock.sha256` (`framework_installer.lock`). A project installed without the engine has no lock.
- **Hold**: a release tag the lock records as one not to apply.
- **Working tree's lock**: the lock in the working tree the update check runs from.
- **Trunk's lock**: the lock at the trunk ref the update steps read after their own fetch
  (`framework_update_issue.Delivery.trunk_ref`).
- **Newest tag**, **installed tag**: as the check's call contract defines them (`docs/framework-update-check.md`):
  the greatest release tag listed, and the greater release tag of the working tree's markers.
- **Update merge**: a merge commit whose lock records a release tag newer than the one the lock of its first parent
  records.
- **Previous commit**: the first parent of `HEAD`.
- **Rollback verb**: `python scripts/framework_install.py rollback --merge <commit>`.
- **Refused status**, **drift status**: the engine's exit statuses 22 and 20 (#168 design D10).

## Requirement 1 — The update check honours the lock's hold

**User story:** As the fleet keeper's tick, I want the check to answer `held` for a release the committed lock holds,
so that a rolled-back release is offered again on no machine, without asking the forge.

- AC-1.1 WHEN the newest tag is newer than the installed tag and the working tree's lock holds it, the check SHALL
  print `held <tag>: rolled-back (<source>)` and exit 11, after a listing and when it answers from the record alike,
  whatever the result file records for that tag and whatever the tag's cooldown.
- AC-1.2 WHEN the check answers as AC-1.1 says after a listing, it SHALL record
  `{"state": "held", "tag": "<tag>", "reason": "rolled-back"}` in the result file.
- AC-1.3 The check SHALL read the hold from the working tree's lock file alone: it SHALL make no forge call and start
  no process to read it.

## Requirement 2 — `file` honours the trunk's hold

**User story:** As the update steps, I want `file` to file nothing for a tag the trunk's lock holds, so that a clone
whose working tree lags the rollback does not open the update issue again.

- AC-2.1 WHEN the result file records `available <tag>`, `update.mode` at the trunk is not `off`, the trunk's
  installed tag is older than `<tag>` and the trunk's lock holds `<tag>`, `file` SHALL make no forge call, SHALL record
  `{"state": "held", "tag": "<tag>", "reason": "rolled-back"}`, and SHALL print `held <tag>: rolled-back` and exit
  11.

## Requirement 3 — A rollback writes the hold in its own commit

**User story:** As an operator rolling back an applied release, I want the rollback to record the hold in the commit
that rolls the release back, so that every machine reads the hold as soon as that commit reaches the trunk.

- AC-3.1 WHEN the rollback verb runs for an update merge that `HEAD` contains and whose lock records the release
  `HEAD`'s lock records, in a clean working tree, on a branch `apply` accepts (#168 design D2) for the release the
  merge's first parent records, the engine SHALL make exactly one commit on that branch, and that commit SHALL hold
  both:
  - the revert of the merge relative to its first parent, as `git revert -m 1` reverts it;
  - the lock of the merge's first parent, its holds being the merge's release tag and every hold of `HEAD`'s lock and
    of the first parent's lock that is newer than the first parent's release tag.

  It SHALL print `rolled back <tag> on <branch> at <commit>`, exit 0 and push nothing.
- AC-3.2 WHEN `plan --release <previous> --rollback` runs, `<previous>` ordering before the lock's release tag, the
  engine SHALL print the plan to `<previous>` as `plan` prints a plan, then one line `hold`, a TAB and the lock's
  release tag, and SHALL write nothing (#168 AC-4.7). WHEN `apply --release <previous> --rollback` runs, the lock it
  writes SHALL hold the lock's release tag, besides what #168 AC-5.2 records.
- AC-3.3 IF the rollback verb finds any of these, THEN it SHALL refuse with the refused status, naming the reason, and
  leave `HEAD`, the index and the working tree as they were:
  - no lock;
  - a `--merge` value that is not lower-case hexadecimal digits;
  - a commit that is not a merge `HEAD` contains, not an update merge, or one whose release is not the one `HEAD`'s
    lock records;
  - a branch #168 design D2 does not accept, or a working tree that is not clean;
  - a revert that leaves an unmerged path other than the two lock files.

  Any failure after the revert began SHALL leave them as they were too, with the error status, unless restoring them
  fails as well; then the error SHALL name both failures.
- AC-3.4 IF `plan` or `apply` is given `--rollback` with a tag that does not order before the lock's release tag,
  THEN it SHALL refuse with the refused status and write nothing.

## Requirement 4 — The backwards-tag integrity check

**User story:** As a maintainer, I want `verify` to fail on a lock whose release moved backwards without a hold, so
that a hand revert that skipped the rollback verb is caught when a maintainer runs `verify` on it.

- AC-4.1 IF the working tree's lock records a release tag that orders before the one the previous commit's lock
  records, and the working tree's lock holds no hold for that newer tag, THEN `verify` without `--offline` SHALL print
  `unheld rollback`, a TAB and the newer tag, and exit with the drift status, or with the error status when the
  release half of `verify` fails.
- AC-4.2 WHEN the previous commit is not in the repository, or holds no lock whose `release_tag` is a release tag,
  `verify` SHALL name nothing for this check.
- AC-4.3 The check SHALL read the previous commit's lock from the project's own repository: it SHALL open no network
  connection and read neither the bare cache nor the framework source.

## Requirement 5 — A newer release is any release

**User story:** As an operator, I want a hold to stop mattering once a newer release is listed, so that a hold never
blocks the fix release.

- AC-5.1 WHEN the newest tag is newer than every tag the working tree's lock holds, the check SHALL answer, exit and
  record exactly as it does for a lock with no hold.
- AC-5.2 WHEN `apply` writes the lock of a release, that lock SHALL hold exactly the holds of the lock it replaces
  that are newer than the release, and, with `--rollback`, the release tag of the lock it replaces.

## Unchanged behaviour

- UB-1 A closed update issue of a tag the trunk's lock does not hold SHALL CONTINUE TO make `file` record
  `held <tag>: skipped` (`Filing._skipped`), and the check SHALL CONTINUE TO keep that record while it names the
  newest tag and the working tree's lock does not hold that tag (`framework_update_check._is_kept`); a tag the lock
  holds answers as AC-1.1 and AC-2.1 state.
- UB-2 The label hold SHALL CONTINUE TO work as today: `take` records `held <tag>: hold` while an open issue carries
  `framework-update-hold`, and `hold-check`, `hold` and `release` answer as they do.
- UB-3 Tags SHALL CONTINUE TO be never deleted or moved: no verb of this change deletes or moves a tag in the project
  or in the bare cache.
- UB-4 A project with no lock, and a lock with no hold, SHALL CONTINUE TO behave as today in the check (its lines,
  exit statuses and records), in `file`, in `plan` and `apply` without `--rollback`, in `verify --offline`, in
  `status`, and in `verify` but for the `unheld rollback` line of AC-4.1. `plan` and `apply` without `--rollback`
  SHALL CONTINUE TO refuse a tag older than the lock's (#168 AC-4.3).
- UB-5 The lock SHALL CONTINUE TO carry `format` 1 and its five members; a lock with no hold SHALL CONTINUE TO render
  to the bytes `render_lock` gives it today; the checksum file SHALL CONTINUE TO hold one line per framework file and
  no other line (#168 AC-2.2).
- UB-6 `verify --offline` SHALL CONTINUE TO start no process, open no socket and read only the lock and the recorded
  paths (#168 AC-6.2).
- UB-7 The existing suites `src/payload/test/test_framework_update_check.py`, `test_framework_update_check_e2e.py`,
  `test_framework_update_issue.py`, `test_framework_installer_*.py`, `test/e2e_installer/` and
  `test/test_framework_update_*_texts.py` SHALL CONTINUE TO pass with no assertion removed or relaxed.

## Residuals

- A release honours a hold only when it carries this change: after a rollback to an earlier release, that release's
  check and `file` read no hold; there the closed update issue (UB-1) stays the only record.
- This repository has no lock (#168 design D1), so a rollback here is held by a closed update issue alone.
- The backwards-tag check runs only when an operator runs `verify` without `--offline`: no pipeline and no update step
  runs it. Project CI runs `verify --offline` (UB-6), and the GitHub pipeline PART 7 writes checks out one commit;
  running it there needs a history read in a CI check and a deeper checkout.
- `apply` of a held tag is not refused: the hold stops the check and `file` from offering it, not an operator.
- In a partial clone git fetches an object it lacks (`GIT_NO_LAZY_FETCH`); AC-4.3 holds for a full clone.
- AC-3.3's restore does not keep a local edit to an `assume-unchanged` entry, or an ignored file at a path the revert
  re-creates; `status` shows neither (design D4).

## User Prompts

The issue's own prompt, quoted in its body:

> use the issue intake agent to file the issues that are open and not on the backlog
