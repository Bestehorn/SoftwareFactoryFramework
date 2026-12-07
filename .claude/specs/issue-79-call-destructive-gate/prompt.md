# Prompt — issue #79: gate destructive and whole-set label records in `call` on both forges

Tier: M — both forges' `call` command, the class of records it refuses, a pattern test over both forges' registries,
and the forge-test teardown's exception; the issue's own tier, kept because the change spans two components and
the pattern test needs a designed scope (DL-001).

Kind: FEATURE (a new refusal class in an existing command).

## Goal

`call` sends any record whose ID is not in its forge's `GATED_OPERATIONS`, and neither list holds the destructive and
whole-set label records the issue lists under "Where". A bare `call repos/delete` names THIS repository, because
`path_values` defaults `owner`/`repo` to the origin.

> On 2026-11-29 a research agent working in this repository ran `python -I scripts/github_wrapper.py call repos/delete
> --path owner=x`. The product wrapper sent `DELETE /repos/x/SoftwareFactoryFramework` with the operator's token. It
> got 404 only because that repository does not exist. (issue #79, "Ask")

## Decisions (the operator's, and the reversible ones)

- Q1, the operator, 2026-12-07 (relayed; comment 7478618234): "Refuse outright (Recommended)" — option 1 in the
  refined form of comment 7420983606: `call` refuses the class outright on both forges; only a wrapper started with
  the forge suite's test marker (`-X sff_test_marker`) may send a class record, and only against an `sff-test-*`
  repository (GitHub `--path repo`) or project (GitLab `--path id=<namespace>/sff-test-*`); no new verb, no override
  option; the forge tests' teardown (`test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py`) is unchanged.
- Q2 (comment 7420811770): refused per member — `repos/update` with `visibility`, `private` or `archived`;
  `issues/update` and `plan#update-an-issue` with `labels`; GitLab `tenant-scale#update-a-project` with `visibility`.
  The same records without those members stay callable (UB-2).
- Q3 (same comment): `git/delete-ref` is in the class (its refusal names `delete-remote-branch`, which sends it); the
  GitLab token revoke/rotate records are not (ledger row 2026-11-11 stays open).

## Scope

The issue's AC-1 to AC-5, UB-1 to UB-3 and work items: both forges' `call` refuse the class before any request (exit
2, `EXIT_REFUSED`), with a message naming the ID, why, and the subcommand that sends it or that none does; tests show
every "Where" record refused and nothing sent; a test fails when a family record matching a destructive pattern is
neither gated nor explicitly allowed; docstrings and `docs/forLLMConsumption.md` name the refusals.

## Constraints

- UB: every subcommand that sends a class record keeps sending it (`delete-remote-branch` → `git/delete-ref`; GitLab
  `delete-branch` → `create#delete-repository-branch`; `update-issue` → `issues/update`; GitLab `issue` verbs →
  `plan#update-an-issue`); GET and out-of-class records stay callable; the forge tests still delete what they create.
- Standard library only; no toolchain file edited.

## Out of scope

The convenience-layer redesign; token revoke/rotate records; any subcommand's behaviour.

E2E: the forge suites (`forge`, `forge-gitlab` CI jobs) exercise the teardown's `call` delete through the marker
exception against `sff-test-*` repositories after the change.
