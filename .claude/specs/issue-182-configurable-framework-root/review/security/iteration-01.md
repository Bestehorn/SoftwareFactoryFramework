# Security review — design iteration 01 — issue #182

### X1 — An unusable root record silently turns off every gate in a configured target
Severity: B
Location: requirements.md § AC-3.3; design.md § D6 (`LAUNCHER`, the `r=` line, the last statement, bullet "Unusable record → `d`"); decision-log DL-011
Defect: In the layout this change builds, a target that holds no framework file (AC-5.2, E2E step 2), an unusable record (the mistyped or moved root of Requirement 3's story) sends the launcher to `<target>/.claude/hooks/hooks.py`. That file is absent, so the launcher exits 0 with no output on every event and the whole session runs with no gate. Claude Code never surfaces an exit-0 hook's stderr ("Claude never sees stderr from a hook that exits 0", code.claude.com/docs/en/hooks), so neither the operator nor the agent learns of it. The gates lost include `gate_no_env_vars`, whose Tier A blocks `export GITHUB_TOKEN=`, `GITLAB_TOKEN` and `AWS_*`, and `gate_tdd`'s refusal of `git commit --no-verify` (`NO_VERIFY`; its message: "a bypass is how a secret … "), the brake on skipping the pre-commit secret scan. The design is inconsistent with itself here: a record that is a file but cannot be opened already ends in a non-zero exit, which Claude Code reports as a `hook failed` notice while "the action proceeds" (D6 bullet 2). A malformed record, or one naming a missing directory, gets silence instead.
Material-because: security — a configuration slip disables the token and secret-scan guards for a whole session with no signal, and § Security considerations does not state it.
Proposed-edit: AC-3.3 → "IF the project directory is configured and the framework root is not usable, THEN the launcher SHALL start `<project>/.claude/hooks/hooks.py` when that file exists, and otherwise SHALL exit 1 with one line on standard error naming the root record; the hook runtime SHALL resolve every path as for a directory that is not configured; and no gate SHALL block for that reason." D6, the `r=` line → `"u=v and os.path.isabs(v) and (os.name!='nt' or v[1:3]==':/') and os.path.isdir(v);r=u and v or d;"`, and the last statement → `"os.path.isfile(p) and runpy.run_path(p,run_name='__main__') or f and os.path.exists(f) and not u and sys.exit('no usable framework root in '+f)"`. This uses single quotes only, with no backslash and no `${`. Exit 1 is a non-blocking error, so the session cannot wedge and DL-011's constraint holds. A usable root without a dispatcher still exits 0 (AC-1.1). D6 bullet 2, "Unusable record → `d`, today's path (AC-3.3)" → "Unusable record → `d`'s dispatcher when present, else exit 1 naming the record (a `hook failed` notice; the action proceeds) (AC-3.3)". The agreement test's unusable rows then assert that line for the launcher. This applies the ask's own AC-3 ("exit non-zero naming the path") to the launcher and adds no criterion id.

### X2 — The four readers disagree on a value with a raw line end, non-ASCII whitespace or an undecodable byte
Severity: C
Location: design.md § D1 Grammar; § D10 (`tr -d '\r\n'`, `[[:space:]]`)
Defect: D1 admits a raw CR or LF inside the value and strips tokens with Python's `str.strip()`. D10 deletes every CR and LF before it matches, and matches `[[:space:]]`. For `{"root": "/srv/fw<LF>"}` the launcher tests `/srv/fw\n`, finds no directory and falls back, while the git hook takes `/srv/fw` and runs that directory's venv. So D1's claim "the raw text and the decoded value are the same string for every reader, the bash ones included" is false. It is also false for U+00A0 around a token, and for an undecodable byte, which the Python readers replace and bash keeps. Whoever can write the record already controls the git directory (§ Security considerations), so this is an AC-4.3 correctness defect and cannot be exploited.
Proposed-edit: D1 Grammar: "hold no backslash and no control character except one final line end (LF or CRLF), and whitespace is space and tab only". D10: refuse a record holding a CR or LF anywhere but at its end, instead of deleting them with `tr`.

### X3 — D1 does not put the form test before the existence test for the Python resolvers
Severity: C
Location: design.md § D1 Usable; § D3; § D4
Defect: Two readers never touch a `//host/share` or `//?/…` value: the launcher, where `v[1:3]==':/'` short-circuits before `os.path.isdir`, and D10, where `case` runs before `[ ! -d ]`. D1 states its two conditions in no order, so `hooklib.framework_root` and `framework_settings.framework_roots` may call `is_dir()` on a UNC value. On Windows that opens an SMB connection on every hook event.
Proposed-edit: D1 Usable, append: "Every reader tests the form before it tests existence, so a value of any other form is never touched."

### X4 — In a target with its own pre-commit configuration, the framework's secret scan does not run, and the spec does not say so
Severity: C
Location: requirements.md § AC-2.4, § Residuals (the #179 line); design.md § Security considerations
Defect: With a record, `pre-commit` takes the target's own `.pre-commit-config.yaml` when one exists. In such a target the framework's `detect-secrets` hook (`templates/pre-commit-config.yaml.template`, `stages: [pre-commit]`) does not run at commit until #179 chains the two configurations. Neither the residual nor § Security considerations says so.
Proposed-edit: Residuals, the #179 line → "Chaining the target's own git hooks and pre-commit configuration with the framework's — until then a target with its own `.pre-commit-config.yaml` commits without the framework's secret scan: #179."

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
A=0 B=1 C=3 D=0
