# Issue #93: one framework-update issue per release across machines

- Source: https://github.com/Bestehorn/SoftwareFactoryFramework/issues/93 (Origin: human-request; Subject: product;
  Tier M).
- Depends on #91 (framework settings, closed) and #90 (the daily update check, closed: PR 153, merge 37995cd).
- Blocks #95 (the command and the update run).
- Design and decisions: `docs/reports/framework-self-update-coordination-2026-12-20.md`:
  - sections 2.3, 3 ("The hold"), 5 and 9 (answers 2, 3 and 6);
  - the call contract of the check, `docs/framework-update-check.md` ("Writers").

## Ask (verbatim from the issue)

When a machine's check reports "available `<tag>`", N machines sharing only a forge must end with ONE open issue
`Framework update to <tag>` and ONE worker holding the branch `framework-update-<tag>`. Every step is a deterministic
script step, on GitHub and GitLab alike.

> Use the issue intake agent to file the issues for the update mechanism

## Draft acceptance criteria (from the issue)

- AC-1 WHEN the list endpoint (never search) shows an open `framework-update` issue for this tag or a newer one, the
  script SHALL record "in progress, issue N" in the machine's result file and stop. Otherwise it SHALL create
  `Framework update to <tag>` with the label, the notes of every release crossed and `Origin: framework-release`, which
  the filing gate SHALL accept.
- AC-2 WHEN the list after creation shows more than one open issue for the tag, the lowest number SHALL stay and each
  machine SHALL close the one it created as a duplicate.
- AC-3 WHEN a worker has claimed the issue, it SHALL push `framework-update-<tag>` under the condition "must not
  exist" (`git push --force-with-lease=<ref>:`). IF the push is refused, it SHALL release the claim and return to
  other work. A dead holder's branch is taken over only when the issue shows no live claim.
- AC-4 WHILE any open issue carries `framework-update-hold`, the script SHALL neither claim nor merge; it checks before
  both.
- AC-5 The orchestrator SHALL rank the update issue first for the next free worker and interrupt nothing. At most one
  update issue is open:
  - a newer release retargets it before a PR exists, and waits once one exists;
  - an issue closed as "won't do" skips its tag, found by label and tag.

## Unchanged behaviour (from the issue)

- UB-1 The filing gate SHALL CONTINUE TO refuse a create call lacking the provenance lines.

## Work items (the issue's checklist)

- `framework-release` in `gate_filing.py`, its tests, the filing rule and the issue-draft template.
- The script steps: look, create, reconcile.
- Take: claim, conditional push, release on refusal; stale-holder takeover.
- The hold check before claim and before merge.
- The retarget and skip rules.
- The missing verbs in both wrappers: list open PRs/MRs by head branch, and a machine-readable issue list.
- The orchestrator's `SELECT` ranks the update issue first.
- The end-to-end check: a forge-facing test in an ephemeral `sff-test-*` repository with two racing claimers.
- Probe GitLab's response to creating an existing branch, and whether the list endpoint shows a new issue at once.
- Create the labels `framework-update`, `framework-update-hold` and the waiting-for-approval label: a label-create verb
  on the GitHub wrapper, called by setup and by the create step when a label is absent.

## Out of scope (from the issue)

The check that detects a release (#90), the ask/approve flow and the update run itself (#95).

## Open questions (from the issue), settled at CLASSIFY

The settlements come from the report and the code, and each is recorded in the decision log.

1. How a machine recognises the issue it created: the number `create` returned, or a marker in the body.
2. Who creates the labels: first use, or setup.
