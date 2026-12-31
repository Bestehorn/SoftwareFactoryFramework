# Security review — iteration 01 (issue #174, commit a5a72e9)

### B1 — The moved token leaves the reach of the `Read(./credentials/**)` deny rule
Severity: B
Location: design.md § D6 step 3 (Machine files), § D10 "The bind"; DL-012
Defect: The bind moves `credentials/` to `<companion>/credentials/`, but the token's one enforced guard, the deny rule `Read(./credentials/**)` that Rule 8 merges into the target's `.claude/settings.local.json` (row "Parts 0.2, 5.1"), matches only `<cwd>/credentials/**` ("`path` or `./path` — Path relative to current directory", code.claude.com/docs/en/permissions), while D9's paragraph sends agents to read under `<companion>`.
Material-because: security — in every bound session the token is readable into the model context and transcripts; Part 5.1 itself says the `Read(...)` deny rules "keep secrets out of context; keep them".
Proposed-edit: D10 "The bind", after "written again with `install_mode.py instructions --from`": "and Part 5.1's deny rule follows the moved file: `Read(//<companion>/credentials/**)`, the checkout's absolute path in the `//` form of the permissions documentation, merged into the target's `.claude/settings.local.json` as Part 5.1's rules are." Name it in the `test_companion_texts.py` row and Security considerations "Credentials".

### B2 — An existing companion off the target's forge, or with no forge, is bound unjudged
Severity: B
Location: design.md § D10 "An existing companion" and "With no forge, only an existing companion is offered"; requirements.md AC-1.1
Defect: Only "a companion on the target's forge" is read for privacy, and with no forge an existing companion is still offered, so a companion on another host, or any companion of a forge-less target, is bound and pushed to without a forge reporting it private.
Material-because: security — the bind pushes specs, ledger, lessons and map (never pushed at stage 1) to a repository whose visibility nobody judged, contrary to AC-1.1 "an existing repository the forge reports private".
Proposed-edit: replace "a companion on the target's forge is read with … one that is not private is not bound, and the report says so" with "the companion's `origin` must name a repository on the target's forge, read with …; one on another host, or one the forge does not report private, is not bound, and the report says so"; replace "With no forge, only an existing companion is offered." with "With no forge, Rule 9 is not applied: the install stays at stage 1 and the report says so."

### B3 — GitHub's `private` is true for an internal repository
Severity: B
Location: design.md § D10 "An existing companion" (`repos/get` (`private`)); § Security considerations "Privacy"
Defect: The read judges GitHub's `private`, which is also true for a repository whose `visibility` is `internal`, readable by every enterprise member: the REST reference gives `visibility` as "public, private, internal" (docs.github.com/en/enterprise-cloud@latest/rest/repos/repos), and internal repositories carry `private: true` (github.com/cli/cli/issues/12900; integrations/terraform-provider-github pull 3123).
Material-because: security — an existing companion in an organisation whose default visibility is internal passes the check, and every work product is readable enterprise-wide.
Proposed-edit: "read with `repos/get` (`visibility`) or `tenant-scale#retrieve-a-project` (`visibility`); one whose `visibility` is not `private` is not bound".

### B4 — The move follows symbolic links and junctions out of both checkouts
Severity: B
Location: design.md § D6 step 3 (the plan), step 4 (copies), step 7 (deletes)
Defect: The plan takes "a file that exists and is hidden" and acts on `<checkout>/<relative>` and `P/<relative>` with no rule that the resolved path lies inside that checkout; `Path.is_file` follows links (docs.python.org, pathlib `is_file`), so a `credentials/`, `docs/archive/` or spec directory that is a symbolic link or Windows junction, or such a link committed in an existing companion, makes the bind commit bytes from outside the target, write the token outside `P`, and delete through the link.
Material-because: security — the bind deletes and writes files outside both working trees: a `credentials/` junction shared by several projects loses every project's token at step 7.
Proposed-edit: step 3, after "each a file that exists and is hidden": "whose resolved path lies strictly below its checkout's resolved top, as `install_mode._is_under` judges a `hidden_paths` entry, and whose destination's nearest existing parent resolves strictly below `P`; a path that fails is a conflict of the plan, named and never read". Add to the move row: "a `credentials` directory link → exit 1 naming it, nothing moved".

### C1 — The ignore judgement does not judge what is moved
Severity: C
Location: design.md § D6 steps 2 and 4; requirements.md AC-1.4
Defect: `git check-ignore` runs only where `P` holds a `.gitignore`, on a probe `credentials/<name>` rather than each machine file the plan moves, and never against the seeded `.gitignore`; a `config/.gitignore` re-including `framework.local.json` is not caught, and a `P` with no `.gitignore` is seeded where AC-1.4 reads it as a refusal.
Proposed-edit: step 2: "every machine file of the plan, by its own path, and `.claude/agent-state/<name>`"; step 4: "where `P` had no `.gitignore`, the same judgement runs after the seed and before any machine file is copied". Residual: the rule lives only in the committed `.gitignore`, which a collaborator's push can drop and `companion commit` merges in (an `info/exclude` copy would be a mechanism).

### C2 — `--spec` "one path part" admits a Windows drive
Severity: C
Location: design.md § D7 step 2; § Security considerations "Input"
Defect: `PureWindowsPath("C:").parts` is `('C:',)` and `PureWindowsPath("D:/work/target-companion/.claude/specs") / "C:"` is `C:` (run in this review with `python -I -c`), so the slug passes and `target.json` is written outside `P`.
Proposed-edit: "`SLUG` is one path part with no drive and no anchor, not `.`, `..` or `_workflow`, and `P/.claude/specs/SLUG` resolves to a directory directly under `P/.claude/specs` resolved"; add `C:` to the commit refusals.

### C3 — `target` keeps the user part of ssh and scp-like URLs
Severity: C
Location: design.md § D8 `target`; requirements.md AC-4.1
Defect: `strip_user_information` matches only http, https, ftp and ftps (`USER_INFORMATION_SCHEME_RE`), so `ssh://git@host/o/r.git` and `git@host:o/r.git` keep `git@`: no credential (git reads none from those forms), but not AC-4.1's literal "without user information"; a local-path `origin` records a machine path with the account name. Git's own text is safe: git 2.53 printed `unable to access 'https://127.0.0.1:9/x.git/'` for a URL holding `someuser:S3CRETTOKEN@`.
Proposed-edit: D8 `target`: "`strip_user_information` of the URL, and the `<user>@` before the host removed from an `ssh://` or scp-like `<user>@<host>:<path>` URL"; add an scp-like `origin` to the commit row.

### C4 — The security note understates who runs code in a bound session
Severity: C
Location: design.md § Security considerations "Who chooses the code the hooks run"
Defect: The equivalence with "a committed install's target" omits that every `companion commit` merges `origin`'s branch unreviewed, so a collaborator's push to `.claude/hooks/` or `scripts/` runs at each teammate's next tool call beside their moved `credentials/`; and privacy is judged only by Rule 9, never by a bind run by hand.
Proposed-edit: append: "`companion commit` merges a collaborator's runtime change without review, and that code runs beside the moved credentials: write access to the companion is granted only to those trusted with every bound contributor's token. Privacy is judged once, by Rule 9; a bind run by hand pushes to whatever `origin` the checkout has."

NOT-CLEAN (0 A, 4 B)

Verdict: NOT-READY
