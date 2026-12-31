# Security review — issue #106 — design iteration 02 (delta)

## Iteration-01 B1 (brace / `$` expansion bypass) — RESOLVED

Evidence: a disposable probe implemented `simple_commands`, `is_drain_invocation` and `is_drain_command` as design.md
§ D5 states them (`FORBIDDEN_ANYWHERE = ("\\", "`", "$")`, `FORBIDDEN_UNQUOTED = frozenset("<>()#{}*?[")`, the three
quoting states, every `-C` consumed with its word, exactly two non-dash push words, the second `<B>` or `HEAD:<B>`). It
ran 46 strings with `<B>` = `issue-106`. For each string the scanner allowed, GNU bash 5.2.37 (x86_64-pc-msys) printed
the argv git would receive, with `git` shadowed by a `printf '[%s]'` function.

- Refused, every iteration-01 exploit: `git push {origin,--force} <B>`, `{origin,:main}`,
  `git -C {.,-c,core.hooksPath=x} add -A`, `origin${IFS}--force`, and `git commit {-m,x,-n}`.
- Refused, the word-forming shapes the brief lists: `--fo''rce`, `"-"f`, `"+<B>"`, `'+'<B>`, `<B>:main`, `HEAD:main`,
  `HEAD":"main`, `<B> main`, `<B> <B>`, `<B>" "--force`, `:<B>`, `-- <B>`, `--repo=evil`, `--push-option=x`, `-o x`,
  `--receive-pack='sh -c id'`, `--exec=id`, the abbreviation `--set-up`, `git "-c" …`, `git '-c' 'core.hooksPath=x' …`,
  `"git -c core.hooksPath=x" commit`, `--git-dir=x`, `-Cx`, `! git push …`, `$'--force'`, `2>x`, a trailing CR, and
  `origin "" <B>`.
- Allowed, with bash's argv equal word for word to the scanner's words: `git -C . -C .. push origin <B>`;
  `git -C -c -C core.hooksPath=x commit -m x` (argv `[-C][-c][-C][core.hooksPath=x][commit]…`). Real git reads both
  values as directories: `git -C -c status` gave `fatal: cannot change to '-c': No such file or directory`, exit 128.
  Also allowed: `git -''C . push …`, `g''it push origin <B>`, `-u`, `--set-upstream origin HEAD:<B>`,
  `origin "HEAD:<B>"`, the three-command drain with `-m "wip; a | b > c"`, and a quoted newline in `-m`.
- Tilde stays legal. `git push ~ <B>` printed `[push][/d/Users/…][<B>]`, and `~-` printed the inherited `OLDPWD` path as
  one word. POSIX Shell Command Language §2.6.1 treats a tilde expansion "as if quoted", so it is not split and not
  globbed. It cannot add a word and cannot form an option, and the remote word it can change is iteration-01 C4's
  residual, now in design.md § Residuals.

Why closed: once `$`, the backtick and the backslash are refused anywhere, and `{ } * ? [ ( ) < > #` are refused
unquoted, only two of bash's word transformations remain: tilde expansion, which yields one word, and quote removal,
which the scanner performs itself. So the words the scanner compares are the argv git receives. The git-option clause,
the push-option clause and the refspec clause of AC-3.3 now hold for every string above.

## Iteration-01 C2 (log detail) — applied

design.md § D5 `<who>` is `run=… tool=…`, and "no log line holds the command text". Operability "Logs" says the same,
and DL-011 records it. By step 8 the tool name has passed step 1 and is one of `TOOLS`, so the field cannot carry
payload text or a line break into the decision log.

## The revision's new text — no new A or B

- `FleetStopError(lib.FleetError)`: no `except … FleetError` exists in `src/hooks` (the grep finds only the class
  definitions `hooklib.FleetError` and `hooklib.FleetSessionIdError`). `is_drain_command` catches its own
  `NotDrainCommandError`, so the re-parenting changes no fail direction.
- Operability "Rollback" (`disabled_gates` in `hooks.config.json`): `hooks.dispatch` reads `hooks.disabled_gates(directory)`
  on every call, but a stopped leg cannot write that file through a routed tool. Step 8 refuses every write that is not
  the state file, and `git add`, `git commit` and `git push` write no work-tree file. The new text therefore opens no
  path by which the leg could switch the gate off.
- Security Considerations "Trust boundary" now limits its claim to the tools the matcher routes, and that is accurate.
  The `"matcher"` in `templates/framework-entries/settings.json.template` holds no `PowerShell`, and no gate in
  `src/hooks` declares one. The requirements residual that leaves PowerShell and MCP tools unrefused is the widest gap
  left, but it is routed (a ledger row and a K2 #110 comment), and UB-6 freezes the matcher. Under the cooperative trust
  model, with K6 #117's kill as the hard stop, this gap is not a defect of this change.
- The new refused rows and `POISON` entries (`{-f,x}`, `{a,b}`, `*`, `$x`, `${ id; }`, the three refspec rows, the three
  globs) are each refused by `FORBIDDEN_ANYWHERE` or `FORBIDDEN_UNQUOTED` as written, or by the two-word push rule, which
  agrees with the probe above. `MESSAGE` no longer holds `$` (iteration-01 C1 applied).
- The new `Edit` test, with `file_path` `src/x.py` and `path` the state file, pins the first-non-empty rule of
  `TARGET_FIELDS` to a refusal.

### C1 — Iteration-01 C5 (the `gate_tdd` brace blind spot) is not routed yet
Severity: C
Location: design.md § Residuals; decisions/decision-log.md
Defect: Iteration-01 C5 is not in design.md § Residuals, not in the decision log and not in `docs/findings-ledger.md`. A
grep for `brace|gate_tdd.*classify` over those files and the spec finds it only in the review files. That finding is
`gate_tdd.classify("git commit {-m,x,-n}")` returning `bypass=''`. During a stop the new scanner refuses that string
(probe: REFUSE). Outside a stop the gap is today's behaviour.
Proposed-edit: one `python scripts/memory_compile.py ledger add` row committed with this change, or a line in DL-011
saying why it is not routed.

CLEAN

Verdict: READY (A+B = 0)
