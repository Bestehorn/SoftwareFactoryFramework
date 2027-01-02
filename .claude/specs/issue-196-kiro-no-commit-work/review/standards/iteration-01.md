# Standards review — design iteration 01 — issue #196

Lane: standards. Subject: `design.md` against `requirements.md` and DL-001 to DL-015.

### C1 — The design cites Rule 8's "no Part's own text changes" for PART 8A.1 and edits six Part texts without naming the distinction
Severity: C
Location: design.md § C3 (third bullet), § C7 (closing line); decisions/decision-log.md DL-011
Defect: DL-011 and C3 keep PART 8A.1 unedited because `prompts/setup-kiro.txt` Rule 8 says "no Part's own text changes for it", but C7 adds no-commit clauses to § 8.29, § 8.30, § 8.32, PART 8A.5, 9.4a and 9.4c. #194's nearest precedent, 9.4's Step A remedy, went through a Rule 8 block, not the Part. The design does not say which principle puts AC-6.4 in Rule 8's table and the C7 statements in the Parts.
Material-because: ambiguous conformance only. The two placements can be reconciled (setup-time divergence goes in Rule 8's table; a runtime clause written the same in both installs goes in the Part, as #172 did in `clients/claude/rules/keep-git-clean.md`), but a later change that reads DL-011 literally would push the C7 clauses into Rule 8, or the reverse.
Proposed-edit: replace C3's third bullet with: "Rule 8's table holds what setup writes differently in the no-commit mode, so the descriptor's write path (AC-6.4) is a PART 8A row clause and PART 8A.1 is not edited (DL-011). The C7 statements are written the same in both installs, each keyed by 'no-commit install', as #172's clauses are in `clients/claude/rules/keep-git-clean.md`, so they change no Part's text for the mode."

### C2 — § Residuals routes two items to the findings ledger; § Files does not name it
Severity: C
Location: design.md § Files ("Docs:"), § Residuals (second and fourth bullets)
Defect: two residuals say "is a findings-ledger row", and `issue-filing-discipline.md` requires each row to be written with `python scripts/memory_compile.py ledger add` and committed in the change it came from, before the push. § Files names only `docs/forLLMConsumption.md` under Docs.
Material-because: clarification only. The rows belong to the orchestrator's close-out, but with no file named for them they can be left out of the commit.
Proposed-edit: § Files, "Docs:" reads: "`docs/forLLMConsumption.md`; `docs/findings-ledger.md` (the two rows § Residuals names, written with `python scripts/memory_compile.py ledger add`)."

### D1 — The USAGE line places `--client` differently from `marker`'s
Severity: D
Location: design.md § C1, "The module docstring" → USAGE
Defect: the existing `marker` USAGE line in `src/payload/scripts/install_mode.py` is `marker [--client {claude,kiro}] --line ...`, with the optional client before the required option. C1 writes `worktree-install --path WORKTREE [--client {claude,kiro}]`.
Material-because: wording.
Proposed-edit: "USAGE: `worktree-install [--client {claude,kiro}] --path WORKTREE`, plus one sentence ..."

### D2 — A spec id is mixed into a bullet that reads as shipped text
Severity: D
Location: design.md § C2, PREPARE step 2, the failure-path bullet "the local lock is kept, as AC-2.8 keeps it for an escalation (DL-014)"
Defect: no file under `clients/kiro/` cites an AC or DL id. This bullet is the only C2 text bullet that puts a criterion id inside the statement instead of on the "Criteria:" line.
Material-because: wording.
Proposed-edit: the bullet reads "the local lock is kept (DL-014)." and the "Criteria:" line reads "AC-2.1, AC-2.2, AC-2.5, AC-2.8."

## Verdict

READY: 0 A, 0 B (2 C, 2 D). The design changes only product, test and docs files: `src/payload/scripts/install_mode.py`, `clients/kiro/`, `prompts/setup-kiro.txt`, `src/payload/test/`, `test/` and `docs/forLLMConsumption.md`. None of them is in `config/toolchain.json`, and nothing under `.github/workflows/`, `src/hooks/` or `clients/claude/` changes. The design follows the module's conventions (a client-keyed `DISPATCHER_OF` like `MARKER_OF`, `OPTION_CLIENT` with `choices=CLIENTS`, keyword-only named parameters, the Kiro section placed where the Claude twin has `# The no-commit install`). It has no line number and no measurement, and the pin it removes is documented as superseded.

CLEAN
