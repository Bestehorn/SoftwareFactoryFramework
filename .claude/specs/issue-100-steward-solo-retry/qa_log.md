# Q&A log — issue #100

The interview was skipped: the prompt is derived from issue #100 (`prompt.md`).

## Q-001 — 2026-12-24T16:07Z — the test token for the steward's forge test (posted on issue #100)

The steward's forge test (AC-5) needs Workflows: write and Actions: write on the fine-grained token behind
`SFF_TEST_TOKEN`. Today `docs/forge-suite.md` lists Actions as read only and Workflows as not needed.

- Add both permissions to the test token (Recommended): the forge test lands with this issue, and the token table is
  updated to match.
- Leave the token as it is: this issue ships AC-1 to AC-4. The forge test and its token-table row wait on this issue
  until the token has them.

Note added 2026-12-24 from design review (devops OPS-C2), to be posted with the spec note: the test runs its train CI
in a private repository of the test organization, so that organization also needs GitHub-hosted Actions usage for
private repositories.

Answer: pending.
