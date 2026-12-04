# Prompt — issue #78: instructions naming missing wrapper verbs, and four GitHub verb defects

Tier: S — instruction and doc corrections in the assets the issue lists, plus four bounded fixes inside existing GitHub
wrapper verbs; no new verb and no new GitLab verb (a missing verb is pointed at an existing verb or a `call` record).

Kind: BUGFIX.

## Goal

Framework assets tell agents to run verbs or options neither product wrapper has (`remove-label --run-id`,
`get-variable`, a wrapper `check-pr`), GitHub spellings that exit 2 on GitLab (`create-issue`, `delete-remote-branch`),
and capabilities GitLab lacks (a checklist toggle, an MR description at `mr create`); and four GitHub verbs misbehave:
`get-logs --failed-only` prints nothing on a red run, `release-issue` rewrites the whole label set, `--body-file` turns
CRLF into LF, `wait-run` defaults to 3,600 s, above the 600 s tool ceiling.

> "File the three" — operator, 2026-11-30, on decision 11 of `docs/reports/forge-convenience-layer-2026-11-29.md`
> ("one small change for the section 4 gaps")

## Scope

The issue's fourteen work items: the ten asset corrections (each names only what its forge's wrapper provides, or says
how on the other forge) and the four verb fixes (AC-2 to AC-5 of the issue).

## Constraints

- Every existing verb keeps its argv and exit codes; `get-logs` without `--failed-only` prints every archive entry.
- Standard library only; no toolchain file (`config/toolchain.json`) edited.
- Test-first: each verb fix has a test that fails before it; each asset correction a phrase test.

## Out of scope

The convenience-layer redesign (its own tier-M spec, decision 11); GitLab `issue start`/`assign`/`release` replacing
assignees (not one of the four GitHub defects; DL-002 of the run log, a ledger row).

E2E: not applicable for the prose (`always-test-e2e.md`); the verb fixes are exercised through the wrapper's entry
script against the fake host in CI's tests leg.
