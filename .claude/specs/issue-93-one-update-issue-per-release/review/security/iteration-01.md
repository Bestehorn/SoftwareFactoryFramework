# Security review — iteration 01

Lane: security. Subject: requirements.md, design.md (rev 1), decisions/decision-log.md.

### A1 — The hold fails open: the merge goes ahead on every `hold-check` status but 11
Severity: A
Location: requirements.md § AC-4.2; design.md § D7 (the `prompts/update.txt` sentence), § D3, § D2 exit table
Defect: the merge is refused only "while it exits 11", so `EXIT_ERROR` (a failed hold listing), `EXIT_BUSY` (the lock
held by a concurrent `file`, `take` or the session-start check of the same clone, which D3 holds for a whole run with
its forge calls and notes fetch) and `EXIT_NOT_CONFIGURED` all let the update merge without the hold ever being read,
although `take` treats the same list failure as an error and never claims.
Material-because: security — the one stop control that "stops updates at once on every machine" (report section 3)
lets a merge through exactly when it cannot read the hold, which is fail-open.
Proposed-edit: AC-4.2 to "...`hold-check` SHALL exit held while such an issue is open and 0 when none is; the merge of
`prompts/update.txt` SHALL run `hold-check` immediately before it and SHALL merge only when it exits 0 or off."; D7's
sentence to "run `python scripts/framework_update_issue.py hold-check` first; merge only when it exits 0 or 13; on any
other status do not merge and report the status: an open issue labelled `framework-update-hold` holds every update.";
and in D7 replace "`hold-check` takes the lock, reads" with "`hold-check` takes no lock (it writes no record), reads",
with AC-8.2's "Each step" restated as "Each step that writes a record".

### B1 — The notes fetch offers the configured credential helper's stored credential
Severity: B
Location: design.md § D5 (the `git fetch` command), § Security Considerations (Tokens)
Defect: the fetch is `git fetch --depth=1 --no-tags <url> ...` under `listing_env()`, which only drops the askpass
variables and sets `GIT_TERMINAL_PROMPT=0` (`framework_update_check._listing_env`); the system or global
`credential.helper` still runs on an authentication challenge, which #90 removed only by the argv options
`-c credential.helper= -c core.askPass=` (`LISTING_OPTIONS`; issue-90 design: "No stored credential is offered"), so
"No credential is used" and "the notes fetch use `listing_env()`, which carries no askpass" do not hold for a private,
moved or misspelled source repository.
Material-because: security — a stored credential for the source host is handed to git for a URL the project does not
own, contrary to the predecessor's credential-free contract this design claims to reuse.
Proposed-edit: D5 "then one `git -c credential.helper= -c core.askPass= fetch --depth=1 --no-tags <url>
refs/tags/<t>:refs/tags/<t> ...`"; Security Considerations "the listing and the notes fetch run with
`-c credential.helper= -c core.askPass=` under `listing_env()`: no helper, no askpass and no terminal prompt".

### B2 — Tag messages are interpreted by the forge, not inserted as text
Severity: B
Location: design.md § D5 (the body template and "A tag message is inserted as text; nothing in it is executed or
parsed"), § Security Considerations (Untrusted input)
Defect: the messages go raw into the body; the framework's own release tags (`git for-each-ref refs/tags/v*` in this
repository) carry framework issue references `#2` to `#85`, which both forges link to the PROJECT's unrelated issues of
those numbers ("By default, references generate a backlink", docs.github.com autolinked references), an `@name` line
would notify a project member, and GitLab executes quick-action lines of a description "when you save descriptions"
and "when you edit existing ones" (docs.gitlab.com/user/project/quick_actions) with the project token, so a `/close`
line in a crossed message closes O on the retarget's rewrite and D4 step 6 then records the release `skipped` (AC-5.4).
Material-because: security — text from a source outside the project (`update.source_url`) acts on the project's
tracker with the project's token, and the design states the opposite.
Proposed-edit: D5 template, each `<message of t>` replaced by the message inside a fenced code block, with the
sentence "Each message is set inside a fenced code block whose backtick fence is longer than the longest backtick run
in the message, so no line of it can close the fence (CommonMark: a closing fence is at least as long as the opening);
neither forge links a reference or mention in it and GitLab runs no quick action from a code block"; replace "nothing
in it is executed or parsed" by that sentence; Security Considerations "A tag message is set inside a fenced code
block (D5)."

### B3 — Ask mode's approval is lost when the retarget's label write fails
Severity: B
Location: design.md § D4 step 5 (first bullet), § D4 `waiting_for_approval`; requirements.md § AC-6.1, AC-3.6
Defect: the retarget retitles and rewrites O first and adds `framework-update-awaiting-approval` in a second call
(D2 table: two operations), so when O's older release was already approved (label removed) and the label write fails,
O is titled for the newer tag without the label, the next `file` stops at step 4 and records it with no repair, and
`take` step 2 finds no waiting label and takes a release nobody approved.
Material-because: security — one transient forge failure turns ask mode's operator approval into no approval for that
release, permanently (AC-6.1 contradicted).
Proposed-edit: D4 step 5 first bullet to "none → in `ask` mode first add `framework-update-awaiting-approval`
(AC-6.1), then retitle O to `Framework update to <tag>` and rewrite its body with D5's body for `<tag>`; record O with
`<tag>` (AC-5.2);" — a failure after the label leaves the older release waiting again, the safe direction.

### C1 — `GitRunner` names no timeout and no stream handling
Severity: C
Location: design.md § D2 (`GitRunner`), § D3
Defect: `WrapperRunner` has a bounded timeout but `GitRunner` (fetch, `ls-remote`, push, the notes fetch) has none,
and the lock is held for the whole run, so one hung git call keeps every other step and the check of that clone at
`EXIT_BUSY`; #90 bounds its git call and writes both streams to files because a remote helper outlives a kill on
Windows (`framework_update_check._run_listing`, issue-90 design "No pipes").
Proposed-edit: D2 "`GitRunner`: `git` with a fixed argv and no shell, the remote one element of it, standard input
closed, both streams to files and `framework_settings.GIT_TIMEOUT_SECONDS` as its timeout, as
`framework_update_check._run_listing`."

### Checked and clean

- `Origin: framework-release` opens no path `human-request` does not already open: `gate_filing.SPAWNED_RE` demands
  `Spawned-from` only for `spawned-*`, and UB-6 keeps it out of intake.
- Takeover: every push carries `--force-with-lease` (empty expect, or X read at step 4) and pushes T only when X is
  its ancestor, else X; no branch can be rewound or deleted.
- Least privilege: no new token scope; label creation is already required by the claim label (`claim.py`), PR and MR
  listing by the existing PR verbs.
- Argv and record inputs: titles pass `TITLE_RE` and `release_tag_key`, fetched refspecs are listing tags that
  `release_tags` validated, numbers are integers from the wrapper's JSON, `delivery.remote`/`trunk` pass
  `framework_settings._ref_part`; nothing reaches a shell.

Verdict: NOT-READY (1 A, 3 B)
