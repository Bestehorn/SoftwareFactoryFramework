# Spec review — issue #90, iteration 03, delta (spec-review-agent: completeness and consistency)

## Iteration 02 findings

- **SR2-1 RESOLVED.** AC-1.5: "an `http://` or `https://` URL, its scheme matched without regard to case, holding user
  information"; AC-7.2: "the scheme matched without regard to case"; D5 "The URL": "its scheme matched without regard
  to case (git hands `HTTPS://` to its https helper)"; D2 `strip_user_information`, the one definition D5 refers to
  ("one that `strip_user_information` changes"); Correctness AC-1.5 and AC-7.2, AC-7.3 both list
  `HTTPS://user:token@example.invalid/r.git`. <!-- pragma: allowlist secret -->
- **SR2-2 RESOLVED.** D8 Part 11 row: "`get update.source_url` prints a URL holding no user information"; AC-7.4:
  "`update.source_url` holding no user information"; the text test holds `no user information`.
- **SR2-3 RESOLVED.** D9 "Writers": "while the newest tag is the tag it names and is newer than the calling working
  tree's installed tag"; § Residuals, second bullet, agrees. The added sentence after it raises SR3-1.
- **SR2-4 RESOLVED.** DL-011 "Supersedes: DL-007 (its atomic-writer part only)"; DL-013 "Supersedes: DL-006 (its
  'never asked' clause; the default `ask` stands)".

## Delta checked with no finding

- **`record-source` and AC-6.2.** The Glossary takes the form out of "Check" ("is not the check"), so AC-1.3 to AC-3.5
  and AC-6.2's "takes no argument" bind only the no-argument form, and D2 `main` routes no argument to `run_check`.
  The usage exit 2 matches D9's row 2. `framework_settings.set_value` writes through `_write_atomically`, emits
  nothing and logs nothing. Its refusals (`MESSAGE_MIGRATE_FIRST`, `_raise_if_any`) name keys and files. `_parse_string`
  accepts any text for a string key. So AC-7.2's "print one fixed line that holds no URL" and "never the URL" hold
  on every path through it.
- **The prompts.** `suite_semaphore.py` is installed at setup Part 2.2 (Kiro PART 2.2) and `framework_settings.py` at
  Part 5.3, before the D8 row's `record-source` call. In an update, "Settings" item 1 runs the rest of Part 5.3 after
  `migrate`, and step 7 runs after step 5's copy. So the script and its two imports are present at every call.
  The text-test phrases are present in the Part 5.3 and step 7 rows.
- **New URL cases.** `ssh://git@…` and `git@…:r.git` hold no `http(s)` scheme, so `strip_user_information` leaves them
  as they are. The AC-1.5 "not refused" cases and the AC-7.2 "stored unchanged" cases therefore agree with D2.

## New findings

### SR3-1 — D9 says a listing answers `current` even when it finds a newer release
Severity: C
Location: design.md § D9 "Writers", the sentence "From a working tree whose installed tag is not older than the
record's tag, …"
Defect: That sentence says "a listing or a throttled call answers `current`, and a listing replaces the record with
`current` (D6 steps 1 and 2)". That is true of a throttled call (D4 uses the record's tag as the newest tag) and of a
listing whose newest tag is the record's tag. It is false of a listing whose newest tag is newer than the installed
tag. There, D6 step 1 does not apply, and step 2 replaces the record ("A record of the update steps for an older tag
is replaced"). Steps 3 and 4 then record `held` `cooldown` or `available` for the newer tag. AC-6.2 makes this
paragraph the contract #93 reads.
Material-because: a clarification of the AC-6.2 contract; the sentence before it states the rule correctly.
Proposed-edit: replace "a listing or a throttled call answers `current`, and a listing replaces the record with
`current` (D6 steps 1 and 2)" with "a throttled call answers `current`, and a listing whose newest tag is the record's
tag answers `current` and replaces the record with it (D6 step 1); a listing of a newer tag replaces it as D6 step 2
says".

### SR3-2 — `remote get-url` records this machine's `insteadOf` rewrite in a project-scoped key
Severity: C
Location: requirements.md § AC-7.2; design.md § D2 `record_source`, § Residuals ("An `origin` that is a path on one
machine …")
Defect: git-scm.com `git-remote`, `get-url`: "Configurations for `insteadOf` and `pushInsteadOf` are expanded here."
So `record-source` stores the URL as this machine's `url.<base>.insteadOf` rewrites it, for example an `ssh` form in
place of the `https` origin. It commits that URL to `config/framework.json`, where the key is project-scoped (D1). A
machine that cannot reach that form then exits 1 on every listing. The stripping still removes a credential that such
a rewrite puts into an `https` URL. This is the same class as the existing path residual, which does not name the
rewrite.
Material-because: a risk worth one sentence; changing the command would go beyond the frozen AC-7.2 ("SHALL run
`git -C <framework> remote get-url origin`").
Proposed-edit: in § Residuals, replace "An `origin` that is a path on one machine is recorded as it is; on another
machine the listing then exits 1." with "An `origin` that is a path on one machine, or that its `url.<base>.insteadOf`
rewrites (`remote get-url` expands it), is recorded as that machine sees it; a machine that cannot reach that form
then exits 1 on each listing."

CLEAN
Verdict: READY
