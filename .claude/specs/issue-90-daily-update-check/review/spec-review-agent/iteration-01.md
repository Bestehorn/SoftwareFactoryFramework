# Spec review — issue #90, iteration 01 (spec-review-agent: completeness and consistency)

### SR1-1 — A fresh stamp answers `available` for a release the checkout already runs
Severity: B
Location: requirements.md § AC-2.2, AC-4.5; design.md § D4 "Fresh at step 6 or 8", § D9 "Exit status", § End-to-end check scenario 1
Defect: The throttled path exits by the recorded state alone, so once `prompts/update.txt` step 9 fast-forwards the main checkout to the recorded tag, every call until the threshold passes exits `EXIT_AVAILABLE` for an installed release; scenario 1 builds that state (marker edited to `v2026.01.06` beside its `available` record) and asserts only the hook's silence.
Material-because: wrong-behaviour: it contradicts AC-4.2 (not newer than the installed tag → `current`), and D9 tells the keeper's tick that exit 10 means "the update steps (#93) may run".
Proposed-edit: AC-2.2 ends "… exit with the status of the recorded state (AC-4.5), except that a recorded tag not newer than the installed tag SHALL answer `current` and `EXIT_CURRENT`." D4 "Fresh" adds "when the record's tag is not newer than `installed_tag(root=root)`, it prints `current <tag> (recorded <stamp time>)` and exits `EXIT_CURRENT`". D9: "… while the stamp is fresh, from the record judged against the installed tag." Scenario 1, after the marker edit: "the check exits 0 with `(recorded `". Correctness Properties AC-2.2 adds "a fresh `available` record for the installed tag returns 0 without listing".

### SR1-2 — A configured askpass program still asks for a credential
Severity: B
Location: requirements.md § AC-3.1; design.md § D5 second bullet, § Security Considerations "No credential", § Correctness Properties AC-3.1
Defect: With the helper list empty, git asks `GIT_ASKPASS`, then `core.askPass`, then `SSH_ASKPASS`, and only then the terminal (git-scm.com `gitcredentials`, REQUESTING CREDENTIALS); git's `prompt.c` `git_prompt` runs the askpass it finds before it reads `GIT_TERMINAL_PROMPT`. D5's "a remote that wants a credential fails the call; it never waits" is false wherever an askpass is set in the environment or in git config: the listing waits on a credential prompt up to `GIT_TIMEOUT_SECONDS` and sends what it is given.
Material-because: issue AC-3 ("one credential-free `git ls-remote --tags`"); security.
Proposed-edit: AC-3.1 argv → `git -c credential.helper= -c core.askPass= ls-remote --tags --refs <update.source_url> refs/tags/v*`; environment → "`isolated_git_env()` without `GIT_ASKPASS` and `SSH_ASKPASS`, with `GIT_TERMINAL_PROMPT` set to `0`". D5 gains: "`-c core.askPass=` with `GIT_ASKPASS` absent: `git_prompt` takes the first askpass it finds and runs it only when it is non-empty, so none runs and `SSH_ASKPASS` is never reached." The AC-3.1 property asserts the argv and the absence of both variables.

### SR1-3 — The throttle test forbids the process the design starts before the throttle
Severity: B
Location: design.md § Correctness Properties AC-2.2; § D2 `run_check` step 5; § D3 "Where"
Defect: Step 5 runs `git rev-parse --git-common-dir` before step 6's throttle and the module's recorder "sees every process", yet the AC-2.2 property requires that a fresh stamp beside a valid record "starts no process".
Material-because: AC-2.2 (issue AC-2) is untested: its one unit test cannot pass against D2.
Proposed-edit: the AC-2.2 property → "… starts no process but D3's `git rev-parse --git-common-dir`, runs no `ls-remote`, and returns the record's status".

### SR1-4 — AC-1.5 contradicts AC-1.3 and AC-1.4 where they overlap
Severity: C
Location: requirements.md § AC-1.5
Defect: Mode `off` or an empty URL beside a negative interval or age exits `EXIT_OFF` / `EXIT_NOT_CONFIGURED` by AC-1.3/AC-1.4 and `EXIT_ERROR` by AC-1.5; D2 runs steps 2 and 3 before step 4.
Proposed-edit: "IF a settings file is refused, THEN …; WHERE `update.mode` is not `off` and `update.source_url` is not empty, IF an interval or age is negative, or the URL starts with `-` or holds `::`, THEN …".

### SR1-5 — An update meets the mode question too
Severity: C
Location: design.md § D1 last paragraph
Defect: "a project updated with `prompts/update.txt`, which is never asked the question" is false: update step 1 says the setup prompt's "global execution rules … govern this task", and setup-claude Rule 7 / setup-kiro Rule 6 sit under `## GLOBAL EXECUTION RULES`.
Proposed-edit: "A project updated with `prompts/update.txt` meets the question of Rule 7 too (update step 1) unless `config/framework.json` sets `update.mode`; unanswered, the default `ask` stands and the check runs once its URL is recorded."

### SR1-6 — A record valid by D3 can lack its state's members
Severity: C
Location: design.md § D3 "valid"; § D6
Defect: Validity checks only `state` and `tag`, so an `in-progress` record without `issue`, or a `held` one without `reason`, passes the throttle, is kept by D6 step 2, and leaves its D6 line without a value.
Proposed-edit: "… whose `tag` is a release tag and whose other members are those of its D3 row: `issue` a positive integer that is no boolean, `waiting_for_approval` a boolean, `reason` one of its row's, `until` a `YYYY-MM-DD` date"; the AC-2.3 property adds "an `in-progress` record without `issue`".

### SR1-7 — The recorded URL is the origin as configured, userinfo included
Severity: C
Location: requirements.md § AC-7.2, AC-7.3; design.md § D8 Part 5.3 and update step 7 rows
Defect: `git remote get-url` prints the configured URL, so an origin `https://<user>:<token>@<host>/…` lands in the committed `config/framework.json`.
Proposed-edit: AC-7.2 "… what `git -C <framework> remote get-url origin` prints, without the `<user>[:<password>]@` part of an `https://` URL".

### SR1-8 — No decode error reaches the hook
Severity: C
Location: design.md § D7 step 2; § Correctness Properties AC-5.1 to AC-5.4
Defect: `hooklib.read_text` decodes with `errors="replace"`, so "`ValueError` (a decode error included)" never sees one, and a record whose non-UTF-8 byte sits in a member the hook does not check still prints, while the property expects "a file that is … not UTF-8" to print nothing.
Proposed-edit: D7 step 2 → "`lib.read_text` (an undecodable byte reads as U+FFFD), then `json.loads`; `ValueError` gives `""`"; the property → "a file whose `tag` holds a byte that is not UTF-8".

### SR1-9 — Residual: a checkout that has not followed a landed release reads it as available
Severity: C
Location: design.md § Residuals
Defect: The installed tag is the working tree's marker, so on a machine whose main checkout has not yet followed (#92 HOLD or BLOCKED) a listing records `available` for a release the trunk already carries.
Proposed-edit: add to § Residuals: "A checkout that has not followed a landed release (#92) reports it `available`; the update steps (#93) tell that from a new release."

### SR1-10 — "standard input SHALL be closed"
Severity: D
Location: requirements.md § AC-3.1; design.md § D3 "Where"
Proposed-edit: "standard input SHALL be the null device" (D5: `stdin=subprocess.DEVNULL`).

### SR1-11 — AC-7.2 sets an answer the skipped question never gave
Severity: D
Location: requirements.md § AC-7.2
Proposed-edit: "set `update.mode` to the answer when the question was asked and answered" (as the D8 Part 5.3 row says).

Coverage: issue AC-1 to AC-5, UB-1, UB-2 and the work items each map to a requirement, a D-element and a named test (design.md § Acceptance Criteria Mapping). The cited `framework_settings`, `suite_semaphore`, `ci_outage_mode`, `hooklib`, `gate_reinject` and `kiro_hooks` symbols, the six caller sections and the setup and update prompt sites match the design's description.

NOT-CLEAN (0 A, 3 B)
Verdict: NOT-READY
