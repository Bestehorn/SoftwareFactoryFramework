# spec-review-agent - design review, iteration 03 (delta, issue #170)

## Closure of iteration 02

| ID | Status | Revised text |
|---|---|---|
| NB1 | CLOSED | Testing Strategy: `test_apply_leaves_a_customised_structured_file`. It uses a tailored `## Always` section in `CLAUDE.md` and a `.claude/settings.json` that is not JSON. `plan` names both `changed since install`. `apply` leaves both byte-equal and exits 0. The new lock lists both in `left_to_merge`, with the target's identities in `framework_entries`. The AC-4.2 row cites it. This matches AC-4.2's `apply` clause and D10 (`left_to_merge`: "the structured paths named so that the new lock records"). It also meets D1's rule that `left_to_merge` paths are `files` or `framework_entries` keys. Today `UpdatePlan.new_lock` (`commands.py`) never refuses on `changed since install`, so exit 0 is reachable. |
| NC1 | CLOSED | AC-1.2: "... stay `project`, with its reason, ..., when the target release installs it or it is a structured file". This matches D10 `classes` ("`project` for each structured path the replaced lock records as `project`"), D10 `framework_entries` ("the unchanged record of each owned structured path") and `test_apply_keeps_project_class_and_reason`. |

## The delta's code claims, checked

- D12: `hooklib._git_bytes(args, cwd, stdin=None, timeout=GIT_TIMEOUT_SECONDS) -> Tuple[int, bytes]` returns the status and does not raise on a non-zero exit. It raises `GitCallError` on `OSError` or `SubprocessError`, and `TimeoutExpired` is one. So status 1 reaches the gate as a detached HEAD (AC-8.3), and 128 or a raised `GitCallError` allows the call (AC-8.5). The named-argument call matches the signature, and gates import the library as `import hooklib as lib`. DL-025 supersedes DL-021 for the `subprocess.run` call and `--short`.
- D4: `hooks.LAUNCHER` (a str) and `hooks.DISPATCHER_PATHS` (`(".claude/hooks/hooks.py", ".claude\\hooks\\hooks.py")`) exist, and `_is_dispatcher_entry` reads exactly these two. A Grep of `src/payload/scripts/` for imports of `hooks` or `hooklib` finds none, so "the engine imports nothing from `src/hooks/`" holds, and the pin test is the right guard.
- The new Kiro backup cases separate a numeric maximum from a text sort (`.bak.9` > `.bak.10` as text) and from a fixed `.bak.1`, in both directions. They agree with the glossary's "Kiro backup" and with D8.
- The Testing Strategy anchors exist. `src/hooks/tests/test_dispatcher.py` has `HOOKS_DIR = Path(__file__).resolve().parent.parent`, `fx.load_installer(*, monkeypatch)` returns an `Installer`, and `test/test_framework_install_layout.py` calls `fx.load_installer(monkeypatch=patch)`. `project.BRANCH_PREFIX = "framework-update-"`.
- Components row `clients/claude/rules/native-tools-over-shell.md`: the "Why" sentence ("Write and Edit tools spawn nothing and fire no hook") is the only copy in the product, and no test pins it. A Grep outside the spec finds it only there and in the installed `.claude/rules/` copy, which changes by promotion.
- The requirements and the design still agree on the changed text. AC-1.2 matches D10, AC-4.2 matches D4 and D10, AC-4.3 matches D10 `framework_entries`, and AC-8.2 and AC-8.3 match D12's status reading. I found no new contradiction, apart from C1 below, which is wording that D10 and a test already settle.

## New findings

### C1 - D9's "Project" bullet still keeps a `project` record only while the target installs it
Severity: C
Location: design.md § D9 "Project"
Defect: The restated AC-1.2 also keeps an owned structured file `project`. D9 still says the new lock "keeps its class and reason while the target installs it (AC-1.2), and drops its record when the target does not". A structured file is never installed (#168 D6). Read alone, D9 drops an owned `CLAUDE.md`'s class and keeps its `framework_entries` record, which D1's rule refuses. D10 and `test_apply_keeps_project_class_and_reason` settle it the other way, so only D9's wording is behind.
Proposed-edit: D9 "Project": "The new lock keeps its class and reason while the target installs it or it is a structured path (AC-1.2, D10), and drops the record of a `files` path the target does not install."

### C2 - `test_reftable_head_is_asked_of_git` does not state what proves that status 0 is read as a branch
Severity: C
Location: design.md § Testing Strategy "The gate" `test_reftable_head_is_asked_of_git`
Defect: Dropping `--short` changes git's status-0 output to the full refname. The gate must now strip `refs/heads/`, and D12 says it reads the output "as the file's `ref:` line is". The only status-0 case, `(0, b"refs/heads/main\n")`, is "that branch". If the oracle is the exit status, it is 2 whether the gate reads `main`, keeps the prefix, or treats status 0 as detached. A gate that is wrong in any of these ways refuses every write in a reftable update worktree (UB-1). If the test instead asserts on `branch_of`, it catches the error. The text does not say which oracle it uses.
Proposed-edit: "`(0, b"refs/heads/main\n")` gives `branch_of` the branch `main` and is refused; `(0, b"refs/heads/framework-update-v1\n")` is allowed; `(1, b"")` is refused as detached, ...".

### D1 - Line breaks left by the delta's edits
Severity: D
Location: design.md § Testing Strategy, opening paragraph ("A new module or name is read / only after"); § Correctness Properties AC-4.1, AC-4.2 (the line "... `changed since install`. Otherwise the union's identities ...")
Proposed-edit: re-wrap both paragraphs to the file's 120-column width.

Verdict: READY
A+B = 0
