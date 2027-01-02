# Q&A log — issue #186

## Q001 — 2027-01-01T11:07:58Z — asked on #186 (comment posted from the run)

With a companion repository bound, each piece of work on the target gets an issue on the companion's tracker, and
the session ends when its pull request on the target is open and the target's CI is green; the target's maintainers
merge later. When should the companion issue close?

- When the pull request is open (Recommended): the session closes it at its end with a comment linking the pull
  request; if the maintainers ask for changes, the issue is reopened.
- When the maintainers merge it: the issue stays open, labelled as waiting on the maintainers, and a later run closes
  it once it sees the pull request merged (or returns it when closed unmerged).

Answer: pending. The design proceeds on the recommended option (DL-002).
