# Spec review — issue #90, iteration 02, delta (spec-review-agent: completeness and consistency)

## Iteration 01 findings

- **SR1-1 RESOLVED.** AC-2.2: "exit with the status (AC-4.5) of the state that AC-4.2 to AC-4.4 decide with the
  record's tag as the newest tag"; D4 "Fresh at step 6 or 8": `decide(newest=<the record's tag>,
  installed=installed_tag(root=root), …)`; D9: "from the record judged against this working tree's installed tag";
  scenario 1: "the check exits 0 with `current v2026.01.06 (recorded `"; Correctness AC-2.2: "a fresh `available`
  record for the installed tag returns 0 without listing".
- **SR1-2 RESOLVED.** AC-3.1 argv holds `-c core.askPass=`, environment "without `GIT_ASKPASS` and `SSH_ASKPASS`"; D5
  "No askpass"; Correctness AC-3.1 sentinel mapping; Security "no askpass program runs". Matches git `prompt.c`
  `git_prompt`: an empty `core.askPass` is non-NULL, so `SSH_ASKPASS` is not consulted, and `*askpass` is false.
- **SR1-3 RESOLVED.** Correctness AC-2.2: "starts no process but D3's `git rev-parse --git-common-dir`, runs no
  `ls-remote`".
- **SR1-4 RESOLVED.** AC-1.5: "WHERE `update.mode` is not `off` and `update.source_url` is not empty, IF …";
  Correctness AC-1.3, AC-1.4: "`off` with an interval of -1 returns 13, and an empty URL with an interval of -1
  returns 14".
- **SR1-5 RESOLVED.** D1: "meets the question of Rule 7 too (update step 1) unless `config/framework.json` sets
  `update.mode`". This agrees with `prompts/update.txt` step 5 ("Apply the setup prompt") and "Settings" item 1 ("The
  rest of Part 5.3 … then apply"), so the answer reaches `set update.mode`.
- **SR1-6 RESOLVED.** D3 "valid": "whose other members are those of its D3 row: `issue` a positive integer that is no
  boolean, …"; Correctness AC-2.3: "or that is `in-progress` without `issue`".
- **SR1-7 RESOLVED.** AC-7.2: "with the user information of an `http://` or `https://` URL removed"; AC-7.3: "user
  information removed"; the D8 Part 5.3 and step 7 rows; AC-1.5 refuses such a URL.
- **SR1-8 RESOLVED.** D7 step 2: "`lib.read_text(…)`, which reads a byte that is not UTF-8 as U+FFFD"; Correctness
  AC-5.1 to AC-5.4: "a record whose `tag` holds a byte that is not UTF-8" (`hooklib.read_text`, `errors="replace"`).
- **SR1-9 RESOLVED.** § Residuals: "A checkout that has not followed a landed release (#92) reports it `available`;
  #93 tells that from a new release."
- **SR1-10 RESOLVED.** AC-3.1: "Its standard input SHALL be the null device"; D3 "Where": "standard input the null
  device".
- **SR1-11 RESOLVED.** AC-7.2: "set `update.mode` to the answer when the question was asked and answered".

The other focus points hold against the code. Temp-file output: with no pipe, CPython's Windows timeout path in `run`
starts no reader thread, so the wait after the kill is the wait for git. `framework_settings.write_atomically`: the
accessor's three callers of `_write_atomically` are its only callers, and no test or other module names it.
`TEMPORARY_PREFIX` `.framework-settings-` and `TEMPORARY_SUFFIX` `.tmp` match the AC-3.5 property. The
`toolchain_manifest.LAYOUT` row `("src/payload/", "")` maps the new script.

## New findings

### SR2-1 — An upper-case scheme gets past the user-information refusal
Severity: C
Location: requirements.md § AC-1.5, AC-7.2; design.md § D5 "The URL"
Defect: AC-1.5 and D5 refuse "an `http://` or `https://` URL holding user information". Read as a case-sensitive
prefix test, that misses `HTTPS://`, but git accepts the scheme in any case. Run here (git 2.53.0.windows.1):
`git -c credential.helper= -c core.askPass= ls-remote --tags --refs "HTTPS://user:tok@127.0.0.1:9/x.git"` started the <!-- pragma: allowlist secret -->
https transport and printed `fatal: unable to access 'HTTPS://127.0.0.1:9/x.git/': Failed to connect`. The user
information was parsed out of the URL as its credential.
Proposed-edit: in AC-1.5, AC-7.2 and D5 "The URL", "an `http://` or `https://` URL holding user information" →
"an `http://` or `https://` URL, its scheme in any case, holding user information".

### SR2-2 — The Part 11 checklist expects the URL the copy step no longer records
Severity: C
Location: design.md § D8, the `prompts/setup-claude.txt` Part 11 and `prompts/setup-kiro.txt` PART 13 rows
Defect: The checklist item says `get update.source_url` prints "the framework's `origin` URL", but AC-7.2 and the
Part 5.3 row record that URL "with the user information … removed". For an `origin` that holds user information, the
item fails on a correct value, and recording the origin as it is to make the item pass commits the credential.
Proposed-edit: Part 11 row: "… and `get update.source_url` the framework's `origin` URL with its user information
removed (Part 5.3)".

### SR2-3 — D9 says the check keeps the update steps' record where D6 step 1 replaces it
Severity: C
Location: design.md § D9 "Writers"
Defect: D9 says "The check keeps a record of the update steps while the newest tag is the tag it names". D6 step 1,
however, records `current` over that record when the caller's installed tag is not older, as in the update's own
worktree (§ Residuals, second bullet). AC-6.2 makes this sentence the contract that #93 reads.
Proposed-edit: "… while the newest tag is the tag it names and is newer than the calling working tree's installed
tag (D6 steps 1 and 2)."

### SR2-4 — Two decision-log entries contradict the revised design
Severity: D
Location: decisions/decision-log.md § DL-006, DL-007; design.md § D1 last paragraph, § D3 "Writes"
Defect: D1 reverses DL-006 ("a project brought current by `prompts/update.txt` is never asked"), and D3 reverses
DL-007 ("its own atomic writer, rather than importing … `framework_settings._replace`"). Neither has a superseding
entry (`agent-state-convention.md` §2, rule 1).
Proposed-edit: append one entry that supersedes both clauses: an update meets Rule 7's question (D1), and the check
writes through `framework_settings.write_atomically` (D3, ST1-1).

CLEAN
Verdict: READY
