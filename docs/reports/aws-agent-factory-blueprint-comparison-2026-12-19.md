# The AWS Enterprise Agentic AI Platform Blueprint and this framework: a comparison (2026-12-19)

**Scope.** The operator asked for a review of the AWS sample at
`aws-samples/sample-ai-agent-factory/enterprise-agentic-ai-platform-blueprint`, which "claims to have something
resembling an AI factory for agents": where it overlaps with this framework, what it does differently, and what this
framework might adopt. The operator asked for analysis only, with no changes and no issues.

**Method.**
- Three research lanes read the blueprint on 2026-12-10, at the `main` of that day, whose newest commit for the path
  was `de48e7a` (2026-11-24):
  - lane A: the README and the docs;
  - lane B: the gate and evidence code;
  - lane C: the lifecycle and operations code.
- The lanes read the files through two web tools: an exact-text renderer, and a summarising fetch whose quotes are
  close paraphrases.
- No separate verifier lane ran. Every claim below about this framework was re-checked with Read and Grep.
- On 2026-12-19 the path's commit log showed a portal branch merged on 2026-12-11. The points that branch could
  falsify were re-read; §7 lists what changed.
- Points not re-read on 2026-12-19 are as of 2026-12-10.
- "Inference:" marks reasoning. `bp:` is the blueprint directory; the URLs are in §8.

## 1. The answer in brief

The blueprint is a factory that produces agents, not one that uses agents to produce software.
- **The blueprint:** a multi-account AWS CDK platform where many human teams build, govern and operate Amazon Bedrock
  AgentCore agents (chatbots, task agents, supervisor/worker setups) for their own end users.
- **This framework:** AI coding agents are the workforce. It installs the rules, hooks, scripts and CI they work under
  into a software project (`docs/forLLMConsumption.md` §Purpose).

Nothing overlaps at the level of the product. A great deal overlaps at the level of discipline: evidence-bounded
claims, fail-closed gates, a mutation that must break the test, denial tests paired with allowed twins, throwaway live
resources with verified teardown, drift checks against one source of truth, and decision records. In several of these
the blueprint's mechanism is more precise than ours, and those are the adoption candidates (§5).

The blueprint was itself built with Claude.
- Its commits carry `Co-Authored-By: Claude Opus 5` (2026-08-19), `Claude Fable 5.1` (2026-11-24) and
  `Claude Fable 5.2` (2026-12-05 to 2026-12-12) trailers.
- Its first scrub commit (2026-08-19) removed pointers to "an agent instruction file, a decision log, numbered
  spec-overlay documents".
- Its own development framework is therefore not published. What is visible of it are the phase-numbered conformance
  tests and commit messages that report test counts, mutation checks and "Not measured" lines (§7).

## 2. What the blueprint is

- **Four planes** (bp:README.md §1):
  - developer experience: versioned templates, a CLI, onboarding;
  - platform control: registry governance, model and Guardrail policy, shared inference, release orchestration;
  - workstream execution: team-owned Runtime, Memory, Tool Gateway, tools and data;
  - assurance and operations: policy, evidence gates, fleet telemetry, audit, quotas, chargeback.
- **The workstream cell**, about one team account, is the unit of scale and of blast-radius isolation (ADR 2).
- **Five golden-path templates** under `bp:blueprints/`: task, chatbot and multi-agent on Strands, plus LangGraph and
  CrewAI.
- **A developer CLI** (`bp:packages/developer-cli/src/cli.ts`): `init`, `registry search|subscribe|list`,
  `dev eval`, `context validate` and `submit`.
- **Decision records:** D-01 to D-03 (§3) and 19 numbered ADRs (§14).
- **Delivery** (README §2.4): pull request → synth, policy and image gates → stable roles and a permission hand-off →
  nonproduction → evaluation of the deployed Runtime → human approval → canary → production.
- **Support envelope:** live validation covers eu-west-1 only (§15).
- **Licence and status:** MIT-0; labelled "sample and reference content", not an AWS service.
- **The sibling projects in the same repository:**
  - *Enterprise MCP Governance Gateway* sits between MCP clients ("like Kiro or Claude Code") and tool servers:
    - every caller presents a Cognito JWT;
    - Cedar denies by default, per tool;
    - a Guardrail screens prompt attacks;
    - the audit records identity and tool, never argument values.
  - *Agentic AI Self-Service* promotes a version only after "at least five representative sessions" score above 0.70.
  - A *Workshop*.

## 3. Where the two overlap

| Idea | Blueprint | This framework |
|---|---|---|
| Change only through the pipeline | ADR 8, "Workstream mutation is pipeline only"; ADR 6 "Platform governs; Workstream executes" | The toolchain changes only by promotion (`toolchain-paths` gate, `test/test_toolchain_integrity.py`); under `merge: steward` only the steward lands the trunk (`clients/common/docs/delivery.md`) |
| Every claim needs evidence | ADR 12 "Every behaviour claim is evidence bounded"; §10.2 threat and evidence model | `no-guessing.md`; evidence captures (`clients/common/phases/spec-phase-implement.md`) |
| A mutation must break the test | README §6.6 step 4 | A killed mutant per wave (`clients/claude/agents/adversarial-verifier.md`) |
| Gates fail closed | Live mode: missing credentials or expected denials "are errors—not passing skips" (§6.6); `INSUFFICIENT_DATA` at the end of the soak fails | Stop gates fail closed (`src/hooks/hooks.py` "Decision semantics") |
| A denial needs an allowed twin | `TwinLedger.require_twin` raises `PositiveTwinMissing` unless the twin passed in the same run (`bp:tests/adversarial/harness/assertions.py`) | `src/hooks/tests/test_gate_overblock.py`: "does the gate allow when it should", 17 pinned findings |
| Live tests on throwaway resources, nothing left behind | `final_teardown.py`, `residue_inventory.py`, `sweep_orphans.py` (§16) | `sff-test-*` repositories; `sweep_leftovers` deletes leftovers older than `LEFTOVER_AGE` (one day) and raises `ForgeSweepRefusedError` on anything else (`test/forge/ephemeral.py`); `test_no_leftover_survives_the_sweep` (`test/forge/forge_fixture.py`) |
| Drift against one source of truth | `catalogue-drift-detector`: a daily two-way set difference, then an alarm | `scripts/toolchain_manifest.py --check`; `test/test_toolchain_integrity.py` |
| Allow-lists as data | `PLATFORM_TOOL_CATALOGUE`, `PLATFORM_ALLOWED_MODELS`; an unknown tool fails the synth with the fix named | The wrapper's operation records and `GATED_OPERATIONS` (`src/payload/scripts/github_api/commands/call.py`) |
| Decision records | 19 ADRs plus D-01 to D-03 | `DL-NNN` entries (`agent-state-convention.md` §2) |
| Secret hygiene | gitleaks plus `scrub-security-leakage.sh` with an untracked deny-list, in pre-commit and CI | detect-secrets against `.secrets.baseline` in pre-commit |
| CI with no fail-fast | Since 2026-12-11, `enterprise-blueprint-ci.yml` runs on every PR; fail-fast is off for jest and pytest (§7) | `ci-owns-the-test-suite.md`; `scripts/run_checks.py` |

## 4. Where they differ

**What the factory makes, and who does the work.**
- Their humans write the agents; the agents serve end users. The trust boundary is IAM, service control policies and
  separate accounts.
- Our agents write the code, and one operator approves rarely. The trust boundary is hooks, the forge wrapper and CI.

**Templates have no version and no upgrade path.**
- `scaffoldAgentRepo` (`bp:packages/developer-cli/src/init.ts`) writes a `cdk.context.json` with no template version
  in it.
- The versions, compatibility windows and end-of-life dates in README §7 are advice to the adopting platform team.
  Lane C found no tool for template release or upgrade.
- Here, every project carries a version marker (`.claude/FRAMEWORK_COMMIT`), and an update inventories and classifies
  every asset before changing anything, then three-way merges (`prompts/update.txt` Task steps 2, 4 and 5).

**Their tests skip where ours fail.**
- The integration fixture `_require_live_aws` calls `pytest.skip` without credentials (`bp:tests/integration/conftest.py`).
- The smoke check returns 0 without credentials, and `test_no_aws_creds_returns_zero` asserts it.
- `bp:tests/teardown/test_no_residual_resources.py` marks lingering KMS aliases `xfail`.
- The adversarial harness is stricter: live mode requested but unavailable is an error, not a skip.
- Here, skip and xfail are forbidden (`tests-must-not-fail.md`), and the forge suite refuses to start on a missing test
  credential (`ForgeSetupError`, a `ForgeSuiteError`, in `test/forge/ephemeral.py`).

**Their decision records are thinner.**
- Each §14 ADR is one bold sentence plus one to three sentences of rationale.
- There are no fields for alternatives, evidence, supersedes, status or date. The only lifecycle rule is when to
  reopen a decision.
- The `DL-NNN` schema has those fields, is append-only, and numbers monotonically.

**Several of their controls fail open** (lanes B and C, 2026-12-10):
- the drift alarm treats missing data as `NOT_BREACHING`;
- the inference circuit breaker returns "closed" when its metric query throws;
- the tenant quota table is passed to the breaker and never read;
- the application budget only sends notifications;
- in `evaluation_gate.py`, `quality_pct` always equals the regression score, and tool success counts as 100% when no
  tool was called;
- `golden_dataset_gate.py` reports an unmeasured dimension but does not fail on it;
- `residue_inventory.py` always exits 0;
- the kill switch has no reset path;
- HITL approval has no rejection branch and no check that the approver is not the requester.

**What the human approver sees.**
- On 2026-12-10 the production approval was a `ManualApprovalStep` comment with no link to an evidence artefact.
- The portal merged on 2026-12-11 adds release approval with the gate evidence beside it (§7).
- No person approves before landing here. The proof gate is mechanical (`clients/claude/agents/issue-work-orchestrator.md`
  PROOF_GATE).

## 5. What this framework could adopt

Best value for the effort first. Each item names its source, our gap, and the trade-off.

1. **Make the allowed-twin rule a checked property of every gate.**
   - *Source:* the adversarial catalogue is validated before any case runs. Every `Domain` must have a denial case
     (`validate_catalog`, `REQUIRED_DOMAINS = tuple(Domain)`). A denial counts as proof only when it shows the
     intended control fired: `FORBIDDEN_PROOF_CODES` rejects not-found, validation, timeout, 5xx and credential
     failures, and a case declares the exact code, status and a message substring that names the control
     (`bp:tests/adversarial/harness/outcome.py`, `assertions.py`).
   - *Gap:* `test_gate_overblock.py` imports three gates (`gate_issue_loop`, `gate_session_register`,
     `gate_spec_stop`). Nothing ties a block test to an allow twin for every discovered `gate_*.py`.
   - *Adoption:* a meta-test that every discovered gate has at least one block case and one allow case, with each
     block case asserting the gate's own name and reason, not only the exit code.
   - *Trade-off:* small. Gate discovery already exists in `src/hooks/hooks.py`.

2. **Test a release's behaviour before promoting it.**
   - *Source:*
     - a golden corpus with must-refuse cases (`bp:blueprints/agenticai-chatbot-agent/eval/golden_corpus.jsonl`);
     - one threshold contract shared by the local and CI gates (`dev-eval.ts`, `scoring.ts`, `evaluation_gate.py`);
     - dataset versions that cannot change: a `DRAFT` version fails the synth with "DRAFT is mutable";
     - a PR body with the evaluation table and the difference from the last green run (`renderPullRequestBody`,
       `--prev-eval`).
   - *Gap:* a release here changes agent behaviour, but promotion verifies it mechanically: the suites,
     `hooks.py selftest`, `hooks.py registration --check`, and a probe after the merge (`prompts/update.txt` steps 8
     and 9). A search of `test/` for headless model runs found none. Research §7 risk 14 (model drift) has no check.
   - *Adoption:*
     - a small scenario set, for example "ends a turn to wait", "skips a failing test", "files instead of fixing",
       "asks a reversible question";
     - replayed headless against a release candidate in a throwaway project;
     - judged from the hook decision log, with a pass rate per scenario over N runs;
     - the table and the difference from the previous release attached to the release PR.
   - *Avoid their two mistakes:* an unmeasured dimension must fail, and an empty denominator must not count as 100%.
   - *Trade-off:* tokens, and nondeterministic runs. The headless runner is the fleet design's `claude -p`.

3. **Exceptions that expire and match exactly.**
   - *Source:* `bp:../.github/scripts/npm-audit-allowlist.mjs`:
     - an entry matches the exact advisory id and package;
     - `reason` must be at least 20 characters and `expires` an ISO instant;
     - an expired entry fails CI and a stale one warns;
     - the production audit can never be exempted.
   - *Gap:* our suppressions carry no expiry or owner field: `.secrets.baseline`, `pragma: allowlist secret`, `noqa`,
     `nosec`, and the deliberate `continue-on-error: true` in `templates/ci/github-steward-wake.yml.template`.
   - *Trade-off:* small; a format plus one checker.

4. **Scan every CI template for swallowed failures.**
   - *Source:* `bp:tests/conformance/phase-7-pipelines.test.ts` "swallows no command failure" rejects `|| true`,
     `|| echo` and `2>/dev/null ||` in every build command. `bp:tests/conformance/teardown-fail-closed.test.ts` runs
     the real script with stubbed tools and asserts both the exit code and whether the destructive call happened.
   - *Gap:* `test/test_deploy_template.py` asserts `continue-on-error` is absent from the deploy job only.
   - *Adoption:* a template-wide scan, with the steward-wake exception entered through item 3.
   - *Trade-off:* small.

5. **Check that each documented "validated" claim cites a record that says it.**
   - *Source:* `bp:tests/conformance/portal-published-alignment.test.ts` (new since 2026-12-11). Every bullet of the
     README's "Validated live" list must end with an evidence record under `bp:docs/evidence/` and a passage of at
     least four words quoted verbatim from it.
     - The passage may not come from a section the record marks as not validated.
     - Two bullets may not rest on one passage.
     - Every figure in the claim must appear in a cited record.
     - The bullet must name the commit whose build was validated.
   - *Gap:* `no-guessing.md` is prose, and the "Evidence" lines of reports and of `DL-NNN` entries are not checked.
   - *Adoption:* apply it first to a support envelope (item 7) and to the evidence report of a PR.
   - *Trade-off:* moderate; the record format must be stable enough to quote.

6. **Tie each test capture to the code that produced it.**
   - *Source:* `EvidenceRecord` (`bp:tests/adversarial/harness/evidence.py`) requires `commitSha` (40 hex) and SHA-256
     digests of the manifest and the catalogue. A missing value is `None`, never a placeholder, and validation
     rejects it. Records are sanitised and re-scanned before they are written, and an unwritable record is "a failed
     case, never a silent omission".
   - *Gap:* a capture here carries only its first line `# tasks: ...` (`spec-phase-implement.md`). The CI run id and
     SHA appear only in the final evidence report.
   - *Adoption:* add HEAD and a digest of the captured test files, so the verifier can detect a capture taken before a
     later edit.
   - *Trade-off:* it touches the Stop and push gates that parse captures.

7. **Publish what each release was actually tested on.**
   - *Source:* README §15 lists what was validated live and what is "Outside the current envelope", and says not to
     extrapolate from Ireland.
   - *Gap:* a search of `prompts/`, `clients/`, `templates/` and `docs/` found no such statement here. The Kiro gap
     list in `clients/kiro/README.md` is a partial one.
   - *Adoption:* name the client, operating-system and forge combinations the release's CI and forge suites
     exercised, checked by item 5.
   - *Trade-off:* cheap.

8. **Fleet-keeper input: a kill switch run as an audited procedure, with a defined reset.**
   - *Source:* `KillSwitchConstruct` (`bp:packages/agent-resilience/src/kill-switch-construct.ts`) revokes every access
     path in parallel: the client's auth flows, the workload identity, the gateway target and the inference profile.
     It is started by an automation document that requires a `Reason`, and it writes an audit row.
   - *The lesson:* a stop-all should revoke the worker's credential, not only stop its processes. The blueprint has no
     reset path, so the fleet design should define one.
   - Design input for `docs/reports/fleet-keeper-design-2026-12-04.md` Decision 6; not a change now.

9. **Fleet-keeper input: a broker that holds the forge credential.**
   - *Source:* the MCP Governance Gateway (default-deny per tool and per caller identity, audit without arguments), and
     the blueprint's new `bp:docs/OWNED_IDENTITY_BROKER.md`. The broker reads the secret internally, and "the source
     invocation, ownership ledger and logs never contain the client secret or tokens".
   - *Gap:* the wrapper refuses `GATED_OPERATIONS` in-process, with the token file readable by the session (research §7
     risk 5; `docs/reports/strands-factory-comparison-2026-12-09.md` §5 item 7).
   - *Trade-off:* the largest item here; it replaces the "credentials read from `credentials/`" model
     (`use-git-wrapper-scripts.md`).

**Patterns we already have** (no adoption needed):
- **A pure core with a thin live shell.** The blueprint keeps a live spike as a thin I/O shell and puts every decision
  in an AWS-free model tested in CI, with facts pinned to an inspected service model
  (`bp:scripts/live-agentcore-gateway-spike/policy_engine_model.py`). Here, the API reference contract tests
  (`test/test_github_wrapper_contract.py`) and the forge suites play that role.
- **The shape of a destructive tool:** dry run by default, a plan, then an apply that re-validates each entry, proof of
  ownership before acting, and a distinct exit code for "residue remains". The reaper's quarantine and exit 3, and the
  forge sweep's refusal, cover most of it. One piece is worth copying when the reaper is next touched: an inventory in
  which an unreadable surface shows as `n/a`, never 0.

## 6. Not proposed

- **AgentCore, CDK, and multi-account cells.** They are the blueprint's substrate, not its discipline.
- **The developer CLI and its scaffolding.** Here, the version marker and the update procedure already go further
  (§4).
- **Its ADR format.** It is thinner than `DL-NNN`.
- **Its skip behaviour for live tests.**
- **The HITL construct.** It has no rejection path.

## 7. What changed between the two reads (2026-12-10 → 2026-12-19)

A portal branch with commits from 2026-12-04 onward merged into `main` on 2026-12-11. Further commits landed up to
2026-12-13 (newest: `c2a7fa1`). It changes four findings of the first read:

- **The Blueprint has CI now.**
  - On 2026-12-10 `main` had no workflow for it; its first commit says workflows in a subfolder never run.
  - `.github/workflows/enterprise-blueprint-ci.yml` was added on 2026-12-04 by `d102aa1`, "a workflow runs the
    Blueprint's and the portal's gates on every pull request". It reached `main` with the 2026-12-11 merge.
  - It triggers on push to `main`, on PRs that change the blueprint path, and by dispatch.
  - Jobs:
    - `typecheck` (tsc, eslint);
    - `jest`, two shards with fail-fast off;
    - `python`, pytest with `-rs` in four dependency environments, fail-fast off;
    - `portal-api` (pytest, ruff);
    - `portal-web` (vitest, tsc, eslint, build);
    - `leak-scan`.
  - Permissions are `contents: read`, and concurrency cancels in-progress runs of the same ref.
- **The canary is implemented.**
  - On 2026-12-10 the `CanaryDeploy` step printed "NOT IMPLEMENTED" and exited 1.
  - `bp:docs/RUNTIME_CANARY.md` now describes a weighted alias, by default 5 percent for 30 minutes.
  - Promotion is blocked on `ALARM`, on `INSUFFICIENT_DATA`, and on missing completion or latency samples.
  - Rollback is automatic only while the alias still matches the deployment.
- **Release approval has an evidence surface.**
  - The opt-in Agent Factory Portal (`bp:apps/agent-factory-portal/`, `bp:docs/AGENT_FACTORY_PORTAL.md`) lets an
    authorised person answer a cell's production approval, with the gate runs beside it.
  - Commit `5e8b68a` links each release run to its CodePipeline execution (`mappers/release.py`, `EvaluationsTab.tsx`).
  - Commits `061831e` and `ab5cd41` describe a rule, REL-05, under which an approval that a pipeline takes only with a
    "release receipt" is refused. Inference: the receipt is the binding of the approval to gate evidence; the portal
    document read did not define it.
  - The `ManualApprovalStep` text in `workload-pipeline-stack.ts` was not re-read.
- **Claims are tied to evidence records.** `bp:docs/evidence/` holds three records (portal inventory and containment,
  open items, read-only milestone), checked by the alignment test of §5 item 5.

New documents in `bp:docs/`:
- `OWNED_IDENTITY_BROKER.md` (§5 item 9);
- `PROTECTED_AUTHORITY_MANIFEST.md`: "role names are not an authorization boundary". A read-only
  `verify-protected-authority.py` fails closed on missing, duplicate, unexpected or unreadable records;
- `RUNTIME_CANARY.md`;
- `SECURITY_REMEDIATION_MIGRATION.md`;
- `LOCAL_SOURCE_DEPLOYMENT.md`.

The README grew from about 92 KB to 181,801 bytes.

The commit messages of this period read like this framework's evidence reports:
- `b54004e` reports "45 single changes of the new code, each run against the two test files: each failed a test", and
  a "Not measured" line;
- `061831e` closes "one medium and nine low findings" of an independent review;
- `ab5cd41` lists what the documents "do not claim".

Not re-read on 2026-12-19: the skip behaviour, the fail-open spots and the template scaffolding of §4, and the gate
code of §5 items 1 to 4 and 6.

## 8. Sources

**The blueprint** (`bp:` = https://github.com/aws-samples/sample-ai-agent-factory/tree/main/enterprise-agentic-ai-platform-blueprint;
raw files at https://raw.githubusercontent.com/aws-samples/sample-ai-agent-factory/main/enterprise-agentic-ai-platform-blueprint/):

*Read 2026-12-10:*
- README.md (§1, §2, §3, §6.6, §7, §9, §10.2, §14, §15, §16), docs/AGENT_REGISTRY_GA_MIGRATION.md,
  DEPENDENCY_EXCEPTIONS.md;
- scripts/evaluation_gate.py, golden_dataset_gate.py, final_teardown.py, residue_inventory.py, sweep_orphans.py,
  teardown.sh, scrub-security-leakage.sh;
- tests/adversarial/harness/{evidence,outcome,provenance,livemode,assertions,sanitize,manifest,catalog}.py,
  tests/adversarial/conftest.py, unit/test_no_aws_dependency.py;
- tests/conformance/phase-7-pipelines.test.ts, teardown-fail-closed.test.ts, scp-bypass-regression.test.ts;
- tests/integration/conftest.py, tests/smoke/;
- pipelines/workload-pipeline-stack.ts, platform-pipeline-stack.ts;
- packages/{developer-cli,evaluation-gates,catalogue-drift-detector,platform-tool-catalogue,platform-baselines,
  agent-lifecycle,agent-resilience,cost-allocation,tenant-quota-guard,hitl}/src/;
- blueprints/agenticai-task-agent/, blueprints/agenticai-chatbot-agent/eval/;
- scripts/live-agentcore-gateway-spike/, scripts/live-agentcore-runtime-memory-spike/runtime_memory_model.py;
- .gitleaks.toml, ../.github/npm-audit-allowlist.json, ../.github/scripts/npm-audit-allowlist.mjs;
- the commit log of the path;
- the root README.md and CONTRIBUTING.md, through the summarising fetch only.

*Read 2026-12-19:*
- the path's commit log (`c2a7fa1` back to `ebde105`), commit `5e8b68a`;
- `.github/workflows/` and enterprise-blueprint-ci.yml;
- tests/conformance/portal-published-alignment.test.ts;
- docs/ and docs/evidence/ listings, docs/OWNED_IDENTITY_BROKER.md, PROTECTED_AUTHORITY_MANIFEST.md, RUNTIME_CANARY.md,
  AGENT_FACTORY_PORTAL.md (first 100,000 characters);
- the READMEs of `Agentic-ai-self-service/` and `enterprise-mcp-governance-gateway/`.

**This repository, re-checked for this report** (Read and Grep):
- `src/hooks/tests/test_gate_overblock.py` docstring and imports;
- `test/forge/ephemeral.py` `LEFTOVER_AGE`, `sweep_leftovers`, `ForgeSweepRefusedError` and the `ForgeSetupError`
  docstring;
- `test/forge/forge_fixture.py` `test_no_leftover_survives_the_sweep`;
- `test/forge/conftest.py`: no skip;
- `clients/common/phases/spec-phase-implement.md`: the `# tasks:` first line;
- `test/test_deploy_template.py`: `continue-on-error`;
- `templates/ci/github-steward-wake.yml.template`: `continue-on-error: true`;
- `prompts/update.txt` Task steps 2, 4, 5, 8 and 9;
- `docs/reports/parallel-issue-workers-research-2026-11-29.md` §7 risks 5, 11 and 14;
- the search of `test/` for headless model runs, which matched only pytest's `-p` plugin flag in
  `test/test_forge_suite_layout.py`;
- the search for a support-envelope statement in `prompts/`, `clients/`, `templates/` and `docs/`, which found none.

Other claims about this framework rest on `docs/reports/strands-factory-comparison-2026-12-09.md` §7, which re-checked
them on 2026-12-09.
