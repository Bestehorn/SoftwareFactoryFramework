# Verification 03 (delta): issue 188, rework 2

Verdict: REFUTED (V3-1 to V3-3 are B; V3-8 is the red suite on the head, outside the delta; V3-4 to V3-7 are C)

Head `5348e71a6da6b3cafd4f6a50daf816427a7d9c9c`, delta `0147e08..5348e71` (DL-006, DL-007).  # pragma: allowlist secret
CI head `640ef0e9905661eca12868c86d473870b8763b77` adds a forge-test log line; `git diff 5348e71 640ef0e -- src` is empty.  # pragma: allowlist secret
Probes call `run()` of the main, 0147e08 and 5348e71 gates on a scratch project; `bash -n` is rc 0 for every input
below unless stated; bash semantics come from `echo` twins. Prior evidence regenerated, not trusted.

## 1. Whole-suite verdict (`full-suite-03.txt`)

Run 52413415178 on 640ef0e: `failure`. `verify (tests)`: `1 failed, 8201 passed`, `src/payload/test/
test_framework_installer_git.py::test_redirecting_variables_ignored`, `AssertionError: install changed the decoy
repository (AC-3.4)` (the snapshot before install holds `.git/objects/maintenance.lock`, the one after does not);
`report` red on that check alone; the other seven jobs pass. Outside the delta: the test imports no `src/hooks`
module, the branch changes nothing under `src/payload`, the same `src/payload` passed `verify (tests)` in run
52409690960 (5348e71, red in `forge` only), and `ci grep` over 25 failed runs finds the assertion only here.
Affected tests (gate + dispatcher) at the head: `222 passed`, exit 0 (`affected-tests-03.txt`).

## 2. Verify 02 re-probed (exit, 0147e08 -> 5348e71)

- V2-1 resolved: `X="$(case $v in a) gh issue create -t t -b plain;; esac)"` and its wrapper/`bad.md` twin 0 silent
  -> 2; the `case` commit message 0 note -> 0 silent. Bash runs the inner command.
- V2-2 resolved: `X=$((1<<2)); … create-issue … bad.md`, `--title "item $((1<<n))"` 0 note -> 2;
  `X=$((1<<2)); git commit -m "create-issue reads files"` 0 note -> 0 silent.
- V2-3 resolved: `N=${X:-$(… bad.md)}`, `N="${X:-$(gh issue create -t t -b plain)}"` 0 silent -> 2.
- V2-4 resolved: `eval … create-issue -t a --body-file good.md ';' gh issue create -t t` 0 silent -> 2.
- V2-5 resolved: A4, G1, G2 2 -> 2, E17 0 silent -> 0 silent; N1 (3 failures), N2 (2) killed; N3 survives (V3-7).
- V2-6 resolved: E5 0 note -> 0 note; N7 killed (1). V2-7 resolved: D2, D5, D8 0 silent -> 0 silent; N8 killed (2).
- V2-8 resolved: E13 2 -> 2; N12 killed (1).

## 3. Mutants of the delta (`mutant-rework-2.txt`)

Each mutant is a copy of the 5348e71 gate under `tmp/`, installed as `gate_filing` by a conftest beside a marker test
(unmutated copy: `202 passed`); the worktree is never written. M0 = the 0147e08 gate: 11 failed, all `AssertionError`.
Killed: N1 N2 N7 N8 N12, K1 K2 K6 K11, A1 A2, P1 P2 P3 P5 P7 P8 P10, E1. Survived (`202 passed`): N3 K3 K4 K5 K7 K8
K8b K9 K10 K12 K13 A3 A4 A6 P4 P6 P9. K8 (a stray `esac` pops an empty list, IndexError) differs only on input bash
refuses (`true; esac; …`, `bash -n` rc 2): not a defect. The rest are graded below by the input that tells them apart.

## 4. Vacuity, red, coverage

No skip, xfail, deselection, mark filter or commented-out test; no config change; the one removed test line is an
`ids=` list the delta extended; the new depth test asserts the exit code. `red-rework-2.txt` (9) and
`red-rework-2b.txt` (2) fail on `AssertionError` only; M0 regenerates the 9 plus the two DL-007 pins, A2 the two 2b
ids. Coverage (`coverage-rework-2.txt`): `gate_filing.py` 98%, missed 312, 422-423, 650, 656, 662, 682, all wave-1
lines; every delta line and branch runs.

## Refutations (input: 5348e71 / mutant, or main / 0147e08 / 5348e71)

- V3-1 (B; AC-1, AC-2). K4 (`case` opened off command position) and K10 (every word keeps command position) survive.
  `N=$(grep -c case notes.md); gh issue create -t t -b plain`: 2 / 0 note; `N=$(grep -c case notes.md);
  git commit -m "create-issue fix"`: 0 silent / 0 note. Expected: a row with an unquoted `case` argument in a `$(…)`
  that fails under both.
- V3-2 (B; AC-1, AC-2). A6 (an arithmetic expansion ends one character short) survives: no row puts `$((…))` inside a
  substitution. `for i in $(seq 1 $((n-1))); do echo "create-issue $i"; done`: 0 silent / 0 note;
  `X="$(echo $((1<<2)); gh issue create -t t -b plain)"`: 2 / 0 note. Expected: a row failing under A6.
- V3-3 (B; AC-2, AC-4). P9 (`parameter_depth` never decremented) survives: no row holds four `${…}`.
  `python scripts/github_wrapper.py create-issue --title "${A}${B}${C}${D}" --body-file bad.md`: 2 / 0 note;
  `cp "${SRC}" "${DST}" && echo "${A}" "${B}" && git commit -m "create-issue fix"`: 0 silent / 0 note. Expected: a
  row failing under P9.
- V3-4 (C; AC-2, regression). A `$(…)` or backtick inside `$((…))` is not judged: `N=$(( $(gh issue create -t t -b
  plain | wc -l) + 1 ))`, its backtick and wrapper/`bad.md` twins: 0 note / 2 / 0 silent. Expected 2: bash runs it
  (`$(( $(echo 3) + 1 ))` printed 4).
- V3-5 (C; AC-1, AC-2). A pattern word `case`, or `case` after `time`: `X="$(case $v in a) echo;; case) echo;; esac;
  gh issue create -t t -b plain)"` 0 note / 0 silent / 0 note; `X="$(time case $v in a) echo;; esac; gh …)"` 0 note /
  0 silent / 0 silent. Expected 2: bash runs the inner command after `esac`. The `case)` pattern in a commit message is
  the note on all three.
- V3-6 (C; AC-1). `N=${X:-'$(gh issue create -t t -b plain)'}`: 0 note / 0 silent / 2. Expected 0 silent: bash prints
  the default literally.
- V3-7 (C). Survivors told apart only by shapes no agent types (5348e71 / mutant): N3 `time case $v in a) echo;; esac;
  gh …` 2 / 0 silent; K3 `(cd issue-wt; case $v in a) echo;; esac; … rel-bad.md)` 2 / not-readable note; K5
  `N=$("case" x); gh …` 2 / note; K7, K8b an `esac` word before a second pattern 2 / 0 silent; K9 `case` after
  `then`/`do` in `$(…)` 2 / 0 silent; K12 `case` after a newline in `$(…)` 2 / 0 silent; K13 `$(<(true) case $v in a)
  gh …;; esac)` 0 silent / 2 (5348e71 matches bash); A3 `$((a*(b+c)))` then a create call in one `$(…)` 2 / 0 silent;
  A4 `X=$(( (1<<2) + 1 )); gh …` 2 / note; P4 `N="${X:-"}"}"; gh …` 2 / note; P6 ``N=${X:-`gh …`}`` 2 / 0 silent.
- V3-8 (suite claim, not a gate defect). Run 52413415178 on the head is red in `verify (tests)` (section 1).
  Expected: green. No line of the delta is behind it.

Confirmed as bash reads them: an `eval` re-splitting a wrapper call's inline body now blocks; `eval cd issue-wt ';'
… rel-bad.md` blocks (0147e08 note); `(case $v in a) cd issue-wt;; esac); … rel-bad.md` is the not-readable note
(0147e08 2); `X=$((gh …))` 0 silent (bash: an arithmetic error). Outside the delta, not graded: `timeout 60 bash -c
"gh issue create -t t -b plain"` main 2, 0147e08 and 5348e71 0 silent. No hang: 65 KB of `case x in a) ` 231 ms.

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Suite green on the head | `wait-run`, `get-jobs`, `ci grep` 52413415178 | REFUTED V3-8 (outside the delta) | full-suite-03.txt |
| V2-1 to V2-8 resolved | probes; N1 N2 N7 N8 N12 | FAILED-TO-REFUTE | this report |
| The delta's rows pin its branches | 37 mutants | REFUTED V3-1 V3-2 V3-3 | mutant-rework-2.txt |
| New lexing reads as bash (AC-1, AC-2) | probes vs bash | FAILED-TO-REFUTE on agent shapes; C: V3-4 to V3-7 | this report |
| Vacuity | grep, diff | FAILED-TO-REFUTE | this report |
| Red for the right reason | M0, A2 | FAILED-TO-REFUTE | mutant-rework-2.txt |
| Delta covered | coverage | FAILED-TO-REFUTE | coverage-rework-2.txt |

## Tree

The worktree's source and tests were never written by this run. `git status --porcelain` shows `REPORT.md` (untracked
before this run), this run's captures, and ` M src/payload/test/framework_installer_fixtures.py` (another writer's
uncommitted `maintenance.auto=false`, `gc.auto=0`, citing run 52413415178; not this run's, left as found). The
probe, mutant and harness files (main checkout `tmp/verify-03/`) are deleted.

REFUTED V3-1 V3-2 V3-3 V3-8
