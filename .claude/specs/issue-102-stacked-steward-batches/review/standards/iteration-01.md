# Standards review — design iteration 01 — issue #102

### STD-B1 — design.md's User Prompts points to the Ask instead of capturing it
Severity: B
Location: design.md § User Prompts
Defect: The section quotes `/auto-work`, the issue's prompt and the Decision 9 answer, but in place of the issue's Ask
and draft acceptance criteria, which requirements.md § User Prompts quotes as prompts of this spec, it has the pointer
"quoted verbatim in `requirements.md` § User Prompts". #100's design.md § User Prompts quotes both verbatim.
Material-because: unmaintainable-by-rule document-user-prompts.md rule 1 — "`requirements.md` and `design.md` … each
have a "User Prompts" section that captures the verbatim prompts that drove the current state of the document".
Proposed-edit: Replace "The issue's Ask and draft acceptance criteria are quoted verbatim in `requirements.md` § User
Prompts." with the two blocks of requirements.md § User Prompts that begin "The issue's Ask (verbatim, from #102):" and
"The issue's draft acceptance criteria (verbatim, from #102):", each copied unchanged with its quote.

### STD-C1 — Two pseudo-code calls are positional, and D9's keyword call cannot go through `_do`
Severity: C
Location: design.md § D3, § D9
Defect: D3 rewrites `tick` with `reverify(trunk)` and `flight = finish(trunk)`, positional as in today's `tick`. D9
dispatches `trigger_deploy(sha=_landed_tip)` "through `_do`", but `Steward._do(self, what, action, *args)` forwards
positional arguments only (`action(*args)`). coding-standards.md rule 4 requires named parameters at every call site,
and the rest of the D3 and D6 pseudo-code already names its arguments.
Proposed-edit: In D3 write `reverify(trunk=trunk)` and `flight = finish(trunk=trunk)`. In D9 replace "one
`trigger_deploy(sha=_landed_tip)` through `_do`" with "one `trigger_deploy(sha=_landed_tip)` through `_do`, which
forwards keyword arguments as well (`action(*args, **kwargs)`)".

### STD-C2 — D14's own-repository choice has no decision-log entry
Severity: C
Location: design.md § D14, § Decisions; decisions/decision-log.md
Defect: D14 gives the stacked scenario a second provisioned repository (`stacked_queue`) instead of a second test on
`steward_queue`'s repository. That is a choice between alternatives: it adds a repository to every forge run and
edits `docs/forge-suite.md` (D13). DL-001 to DL-008 and the Decisions table do not record it, but
agent-state-convention.md §2 rule 4 says an entry is owed for "a design choice between alternatives".
Proposed-edit: Append "## DL-009 — <ISO-timestamp> — <agent> — phase:DESIGN / **Decision:** The stacked forge
scenario runs on its own provisioned `sff-test-*` repository (`stacked_queue`). / **Driver:** AC-5.3; UB-12 (#100's
rounds and asserts unchanged). / **Alternatives considered:** a second test on `steward_queue`'s repository, its
settings rewritten between the scenarios. / **Evidence:** `test/forge/forge_merge_steward.py` `steward_queue`;
`test/test_forge_suite_layout.py` `own_repository_problems`. / **Supersedes:** none / **Artifacts touched:**
design.md", and the Decisions row "| D14 | The stacked forge scenario has a repository of its own | DL-009 |".

### STD-D1 — D13's docstring numbers collide with the designs the module already cites
Severity: D
Location: design.md § D13 (the module docstring bullet)
Defect: The module's docstrings already cite earlier designs as bare "design D6" (`Steward.finish`,
`Steward._train_states`, `Steward._finish_solo`). Where that is ambiguous they write "issue #100 design D1"
(`_refuse_steward_shapes`). This design's D6 is a different section.
Proposed-edit: Replace "name this design's numbers in their docstrings" with "name this design's sections in their
docstrings as `issue #102 design D<n>`, as `_refuse_steward_shapes` names `issue #100 design D1`".

### STD-D2 — D0 cites a brief that is not in the repository
Severity: D
Location: design.md § D0 (the source of the invariants)
Defect: "the run's research brief at 949034c" names no path, and the spec directory has no such file. The invariants
are facts of the code at that commit.
Proposed-edit: Replace "(the run's research brief at 949034c)" with "(read from `src/payload/scripts/merge_steward.py`
at 949034c)".

NOT-CLEAN (0 A, 1 B)

A=0 B=1 C=2 D=2
Verdict: NOT-READY
