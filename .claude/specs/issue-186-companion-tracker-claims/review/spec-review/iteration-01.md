# Design review — iteration 01 — lane spec-review (issue #186, tier M)

### B1 — A `gh`/`glab` issue create reaches the target's tracker in companion mode
Severity: B
Location: requirements.md § AC-4.2; design.md § C6 Filing gate, § C7 `issue-filing-discipline.md` bullet, § Security Considerations (6)
Defect: C6 lifts `_no_commit_refusal` for every create call in companion mode, so a `gh issue create` / `glab issue create` carrying the provenance lines is allowed, and those CLIs file on the working directory's remote, the target.
Evidence: `src/hooks/gate_filing.py` `_create_arguments` counts a `FORGE_CLIS` program as a create call; `run` blocks it today only through `lib.no_commit_install` → `_no_commit_refusal`; `CreateCall` records no program, so C6's `and not lib.companion_mode(...)` frees both kinds; `issue-intake-agent.md` I.2/I.3 are `gh`/`glab` fallbacks.
Material-because: security / Requirement 3 — a write to the target's tracker the ask forbids, which #172 AC-1.3 blocks mechanically and the Security Considerations' "every path" list omits.
Proposed-edit: AC-4.2 → "…the `issue-filing-gate` SHALL judge every issue-create call of `github_wrapper.py` or `gitlab_wrapper.py` by its provenance lines, as in a committed install, and SHALL CONTINUE TO refuse a `gh` or `glab` issue-create call, and an unsplittable command holding a create word, with `_no_commit_refusal`." C6 → "In companion mode a create call whose program is a wrapper script reaches `_judge_call` (`CreateCall` records whether it is); a `gh`/`glab` create call and `_raw_text_creates` keep `_no_commit_refusal`." Security (6) → "the filing gate judges wrapper creates and refuses `gh`/`glab` creates". The rule bullet → "judges a wrapper create by its provenance lines".

### B2 — AC-1.1 sends every request to the companion; the design reads the target first
Severity: B
Location: requirements.md § AC-1.1; design.md § C3 step 6, § C4 step 6, § Correctness Properties AC-1.1
Defect: every tracker verb in companion mode sends `repos/get` (GitLab "Retrieve a project") of the target before its own requests, and the AC-1.1 property asserts only "every request after the identity reads", so AC-1.1 as written is contradicted and tested in a weaker form.
Evidence: design C3 step 6 ("`repos/get` of the companion and then of the target … AC-1.1's requests are the verb's own, after them"); § Testing Strategy ("no write to the target" is every target request being a `GET`); DL-003.
Material-because: AC-1.1 is contradicted by the design that claims it; a verifier reading AC-1.1 fails the implementation.
Proposed-edit: AC-1.1 → "…the wrapper SHALL run it as a committed install runs it, every request of the verb sent to the companion after AC-3.2's two identity reads, and an issue number it is given naming the companion issue. …"

### B3 — The `Target:` line has no source at filing and no rule when absent
Severity: B
Location: design.md § C7 (`work-issue.md` bullet, orchestrator bullet, `issue-intake-agent.md` bullet); requirements.md § AC-4.1, § AC-7.2
Defect: intake writes `Target: <target item URL>` unconditionally, yet neither dispatching site (work-issue's defect clause, orchestrator discipline C) hands it a URL; and work-issue Step 1 and Step 7 take the URL "from X's `Target:` line" with no rule for a companion issue that has none (one a person filed, or any filed before this release).
Evidence: design C7 bullets as quoted; `clients/claude/agents/issue-intake-agent.md` "Issue Mechanism Detection" and "Drafting Phase" take no target input; design C8 step 5 writes the line by hand.
Material-because: AC-4.1 and AC-7.2 cannot be met as designed — intake has no URL to write and a session on an issue without the line has no `Refs` value — so the text author must guess (wrong-behaviour).
Proposed-edit: work-issue bullet, after "its URL from X's `Target:` line": "; X with no `Target:` line has no target item: Step 1 reads none and Step 7's body carries no `Refs` line". The defect clause and discipline C: "…to `issue-intake-agent`, with X's `Target:` URL where X has one". Intake bullet: "…the body carries `Target: <target item URL>`, the URL its dispatch gives, directly after the provenance lines, and no `Target:` line where the dispatch gives none (AC-4.1)."

### C1 — AC-2.1 "every request to the target" excludes nothing
Severity: C
Location: requirements.md § AC-2.1; design.md § Correctness Properties AC-2.1
Defect: a `call` of a non-tracker record whose path values name another repository (setup Rule 9's `call repos/get --path owner=… --path repo=…`) goes where it names, as #172 leaves it (`github_api/commands/call.py` `path_values`).
Proposed-edit: AC-2.1 → "…every request it sends to the target, but a `call` whose path values name another repository or project".

### C2 — The origin grammar reads a drive-letter path as the scp form
Severity: C
Location: design.md § Data, the origin grammar; § Correctness Properties, `test_remote_location_reads_the_url_grammar`
Defect: `C:/Users/me/x-companion` holds no `/` before its first `:`, so the scp rule reads host `c` and parts, while the property says a local path answers None; the wrapper refuses it either way (host neither `github.com` nor `gitlab.hostname`), so only the property is ambiguous.
Proposed-edit: Scp form → "(no scheme, and not a drive prefix `<letter>:`): …".

### C3 — C8's GitLab companion settings are not what a bind leaves
Severity: C
Location: design.md § C8, `test/forge_gitlab/ephemeral.py` `prepare_companion_checkout`
Defect: the bind moves the hidden `config/framework.json` (`install_mode.py` docstring, `companion bind`); the forge clone's legacy `config/gitlab.json` is excluded by `config/` (`_exclude_config`), no hidden path, so it stays, and a legacy file serves only while git ignores it (`framework_settings._refuse_unless_ignored`).
Proposed-edit: "(its `origin` the companion project, its `config/gitlab.json` naming the target project and its exclude line written as `prepare_clone` writes them, `_write_clone_config`, `_exclude_config`; the git token helper in its local config)".

### C4 — `CompanionRecordError` from `bound_companion` has no C3/C4 step
Severity: C
Location: design.md § C3 step 2, § C4
Defect: C1 says `bound_companion` raises `CompanionRecordError`; step 2 names only import failure and `ModeRecordError`. `_bind_framework_root` refuses the same record first (`framework_settings.framework_roots`), so the case is unreachable but unstated.
Proposed-edit: step 2 → "…a `CompanionRecordError` is raised as `_bind_framework_root` raises it."

### D1 — The Q001 residual reads differently in the two files
Severity: D
Location: requirements.md § Residuals line 4; design.md § Residuals line 4
Defect: requirements say the option "reopens the companion issue … nothing here detects that"; design says it "reopens nothing".
Proposed-edit: design line 4 → the requirements' sentence verbatim.

Residuals: none proposed.

Verdict: NOT-READY (0 A, 3 B)
