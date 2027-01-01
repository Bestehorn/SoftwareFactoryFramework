# Tasks review — iteration 01 (spec-review-agent, combined lens)

Reviewed: `tasks.md` at 9fe3ee1 against `requirements.md`, `design.md` (d6c2bce) and DL-024 to DL-026.

### A1 — Rule 8's kept list names #176, which the trunk has already removed
Severity: A
Location: tasks.md § Wave 2, task 2.4 and task 2.1 (T4, its Red line)
Defect: `origin/main` at 859c318 (PR #223, issue #176) now reads Rule 8's sentence as "…not yet available: the
  per-issue worktree's install (#178), the update of this install (#183), and the work session's tracker writes and
  merge (#172)." and puts the guard's "does not cover" paragraph directly after the table. This branch is based on
  1332d53 and is not pushed, and Remote Sync rebases it onto `origin/<main>` before its first push
  (`issue-work-orchestrator.md` "Stay in sync"). After that, 2.4's "#176, #183 and #172 kept" and T4's oracle (P-7.2
  "names #176") cannot both hold, and "the sentence after the table" names the guard paragraph.
Material-because: regression. On the integrated head T4 is red unless 2.4 puts "the leak guard (#176)" back, which
  reverts #176's landed Rule 8 text. The trunk's `RULE_8_TEXT` / `test_rule_8_keeps_its_text` pins that text.
Proposed-edit: 2.4 → "Rule 8's sentence "The no-commit mode also lacks capabilities …" without "the per-issue
  worktree's install (#178), ", its other clauses as the base holds them"; 2.1 → "T4 P-7.2 (the sentence names #183
  and #172 and not #178)" and Red "…differs at Rule 8's "lacks capabilities" sentence". Delete "#176" from design D8's
  first bullet and from P-7.2 in the same way. This is a removal and adds no scope.

### A2 — F.1 runs the verifier before the CI run it must read
Severity: A
Location: tasks.md § Final, F.1 steps 5 to 7
Defect: Step 5 gives the `adversarial-verifier` "the head's CI run of step 7" as its whole-suite verdict. That run
  does not exist until step 7's push and `create-pr`, because `ci.yml` runs on `pull_request` and on pushes to `main`
  only. Without a run, the verifier's own procedure falls back to a local suite run (`adversarial-verifier.md` step 1:
  "Run the suite locally only when no CI run exists for the SHA"). `spec-phase-implement.md` and the orchestrator's
  tier M pipeline both order it push → CI verdict → VERIFY → EVIDENCE_REPORT.
Material-because: wrong-behaviour. Step 5 needs the output of step 7, so run in order it either has no verdict or
  runs the full suite locally, which step 5 itself and `ci-owns-the-test-suite.md` forbid.
Proposed-edit: reorder F.1 as follows. Steps 1 to 4 stay. "5. One push; `create-pr`; the PR's `ci` run … (today's
  step 7 up to the `get-logs` check)". "6. The `adversarial-verifier` on the pushed head, given that run's id as its
  whole-suite verdict, its report under `evidence/verify/`; a fix it causes reopens its task and goes out in one more
  push, whose run is awaited as step 5's". "7. `evidence/REPORT.md` naming each wave's red and green captures, the
  final capture, the verifier's report, and the run's id and SHA, with `evidence/ci-verdict.txt`, committed and
  pushed; `tmp/` emptied". Delete "every fix it causes made before the push" and "the whole-suite verdict being the
  head's CI run of step 7, never a local run".

### C1 — Task 2.5 claims criteria and a pair it does not have
Severity: C
Location: tasks.md § Wave 2, task 2.5
Defect: D10 has no § Testing Strategy row. AC-1.3 names Step 3 and `## PREPARE` step 2, not the map, and AC-5.1 is
  the end-to-end file. No TEST task asserts 2.5's new phrases, because `test_install_mode_texts.py`
  `MAP_BULLET_PHRASES` pins only the existing ones.
Proposed-edit: "— Validates: none (D10; `post-activity.md` item 3) — Pair: none; this wave's command keeps the map's
  existing pins green".

### C2 — The final capture declares no task id
Severity: C
Location: tasks.md § Final, F.1 step 2
Defect: `gate_tdd._judge_push` refuses a push when a ticked task has no capture (`hooklib.capture_for_task`: the file
  `evidence/green/<id>.txt` or a `# tasks:` header naming the id). `evidence/green/final.txt` carries no header, so a
  ticked F.1 blocks the evidence push.
Proposed-edit: "captured in `evidence/green/final.txt`, first line `# tasks: F.1`".

### C3 — The evidence push's own run is not awaited
Severity: C
Location: tasks.md § Final, F.1 step 7 ("committed and pushed with the verdict")
Defect: `remote-ci-must-pass.md` says a push is not finished until the run on the pushed SHA succeeds, and the
  evidence push starts a new `pull_request` run.
Proposed-edit: "…committed and pushed, that push's run awaited as the first; `tmp/` emptied".

### D1 — F.1's Files list is incomplete
Severity: D
Location: tasks.md § Final, F.1 Files
Proposed-edit: add `evidence/green/final.txt`, `evidence/verify/` and "`docs/archive/findings-ledger-*.md` (by the
  tool, on roll-over)".

Checked and clean: the cap (under 15,000 B); no line numbers, measurements or hedge words. D1 to D5, D7, D8 and D10
each have an IMPL task, and D6 and D9 are "no change" by design. Each § Files entry has exactly one owning task, and
no task writes a `config/toolchain.json` key, `src/hooks/`, `clients/kiro/`, `templates/` or `.github/workflows/`.
Files are disjoint within each wave, and wave 2 depends only on wave 1. Every AC and UB is in a TEST task's
`Validates:`. The wave commands hold every module that runs, loads or reads `install_mode.py` or an edited text. The
symbols, helpers, wrapper verbs and text anchors the tasks cite all exist. The red lines are assertion failures:
`run_main` catches argparse's `SystemExit`, and `require` asserts.

Verdict: NOT-CLEAN (2 A, 0 B)
