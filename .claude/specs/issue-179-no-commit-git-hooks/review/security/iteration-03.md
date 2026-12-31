# Security review — issue #179, design iteration 03 (delta 23b0a64..1217470)

## Iteration-02 findings

- C1 — resolved (DL-017). design.md § C2 step 1 says: "An empty `value` gives None, so the work tree's top is never
  the chained directory: nothing is chained and no mirror name is found." requirements.md § Glossary "Chained
  directory" says the same. A `null` value still gives `<common>/hooks` and `""` gives no directory, so the two cases
  stay apart. Two rows in § Correctness Properties hold this:
  - AC-2.1 `test_both_chained_directory_rules_agree` runs the template's rule and `setup_hooks.chained_directory`
    against the empty value. So the setup step and the repair cannot mirror a name the hook would resolve somewhere
    else.
  - AC-2.4's new row, "an empty recorded value, with stubs at the work tree's top", proves that no tracked file at the
    top runs.

  Chaining nothing grants less trust than git's `/<name>`.
- C2 — landed as a Residual, as DL-017 records. The scope freeze is cited, and AC-1.8 and AC-5.5 still name only
  `worktree`. There are three records:
  - § Residuals has the line "A `command`-scope value at setup or repair is recorded, then outranks the local value
    read back: ledger row, DL-017."
  - `docs/findings-ledger.md` has the row `no-commit hooksPath -c scope | a command-scope core.hooksPath at
    setup/repair outranks the local value | #179 review/security/iteration-02.md C2; DL-017 | ... | open`.
    `git log 3e8301c..1217470 -- docs/findings-ledger.md` lists 23b0a64, which committed it.
  - The decision log's DL-017 entry names both items and the alternatives it refused.

  The ledger row points to iteration-02 C2, which holds the full consequence: later commits chain the transient value.

## Mechanisms introduced by the revision

These are clean, with no finding:
- **`WorktreeValueError` (DL-016).** It changes only the class and the line text of a refusal that already failed
  closed before any write (§ C4 step 3.2, § C5 step 3.2). It prints only the config value and its scope, as
  `NotEffectiveError` did. It adds no read, no write and no child.
- **AC-1.2 and AC-5.2 leave out the `worktree` scope.** The wording now matches the refusal that comes first, so
  neither text allows a chain-record write for that scope.
- **The working directory of the hooks that run on a received push (§ C2 step 1).** The only change is a sentence.
  `top=Path.cwd()` is unchanged, and a relative value is joined to the directory git runs the hook in, as git-config's
  `core.hooksPath` text says git does. In `$GIT_DIR` nothing the push carries is a file the chain reads: a push writes
  objects and refs, not hooks. So the chain trusts no file that git would not run.
- **The failed-mirror-copy row (AC-1.9 `test_a_failed_mirror_copy_writes_no_chain_record`).** It strengthens the
  order "a refused value leaves nothing written": no chain record exists and the config bytes are unchanged after a
  failed copy.
- **Rollback (§ Operability).** The operator writes the local value now only where `git config --local --get
  core.hooksPath` still prints the framework hook directory. A target's own later value is no longer overwritten or
  unset. The steps are still the operator's, and `gate_tdd` still refuses an agent's write (UB-7). The note that
  running the printed `--hook-source` command undoes the rollback is information, not a new path.
- **Test seams.** Three seams change: `first_line` is now looked up at call time, the recorder takes a
  `python <script file name>` status key, and the AC-2.5 rows run with a `PureWindowsPath` hook. All three are seams
  or fixtures of the tests (`test/git_hook_stubs.py`, rows that patch the template in process). None takes input in
  an installed hook or the setup step.
- **The Glossary "Full checks" rewording** does not widen what runs: the target's configured tools and suite, as
  § Security Considerations "The full checks" already stated.

§ Security Considerations is unchanged by the delta and still matches C2 and C4 as revised.

There are no new findings: 0 A, 0 B, 0 C, 0 D.

CLEAN
