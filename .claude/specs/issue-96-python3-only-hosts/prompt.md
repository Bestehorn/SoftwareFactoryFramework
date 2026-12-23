# Prompt — issue #96: start every gate on hosts that have only python3

Derived from issue #96 (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/96); no interview.

Type: FEATURE
Tier: M — two hook registrations (the Claude exec-form one and the Kiro command strings) and the setup prompts, with
one design choice (where a per-host interpreter is recorded when the settings file is shared). Decision log DL-001.

## Goal

`registration_block` writes `"command": "python"`, only `selftest` falls back to `python3`, and the Kiro agents' hook
command strings and the setup prompts carry `python`, so on a macOS or Linux host whose PATH has only `python3` no
gate starts. Mac and Linux hosts are fleet hosts from the first release. Make the registered hooks start on such a
host, resolved one way for selftest, the Claude registration and the Kiro strings; keep the Claude registration
exec-form (no shell, no bash dependency).

## Scope (the ask, issue #96 draft AC-1..AC-5)

- AC-1: the project's registered hooks on a host whose PATH holds only python3 → every gate starts.
- AC-2: a host with python on PATH → the registered hooks start exactly as they do today.
- AC-3: registration and selftest resolve the interpreter through ONE shared function; the Claude registration stays
  exec-form with no shell and no bash dependency; the Kiro command strings use the same resolution.
- AC-4: the setup prompts install hook commands that follow the same rule.
- AC-5: the dispatcher suite runs a registered gate with a PATH holding only python3 and with one holding only python.

## For the design to settle (each a recorded decision with alternatives)

1. Where the per-host interpreter is recorded: `.claude/settings.json` is tracked and shared by every host,
   `.claude/settings.local.json` is gitignored and per tree; the Kiro agent descriptors are tracked too.
2. How a host whose shared entry names an interpreter it lacks still starts every gate, without a shell, a PATH edit
   or a bash dependency, and without running any gate twice on a host that has both interpreters.
3. What `registration --check` and `selftest` report on each kind of host.

## Integration points (by symbol)

- `src/hooks/hooks.py` — `registration_block`, `registration_check`, `_field_drift`, `_selftest_checks`,
  `_probe_interpreter`, `INTERPRETER_FLAGS`, `LAUNCHER`.
- `src/hooks/hooklib.py` — `python_interpreter` (today: the venv interpreter for project scripts).
- `src/hooks/kiro_hooks.py` header; `clients/kiro/agents/*.json` `hooks` blocks.
- `prompts/setup-claude.txt` Part 6.2 and the `hooks.py registration` block; `prompts/setup-kiro.txt` the hooks-bin
  section.
- Tests: `src/hooks/tests/test_dispatcher.py` (`test_registration_block_is_the_launcher_in_exec_form`,
  `test_registration_check_*`), the Kiro descriptor tests.

## Out of scope

- Host paths and the run-id derivation (H1, which follows this issue because both edit `hooks.py`), the venv
  interpreter used for project scripts, any change to which gates run.

## Tests and the end-to-end check

Runtime behaviour of the shipped hooks changes: the end-to-end check is `src/hooks/tests/test_dispatcher.py`
launching a registered gate as a real subprocess under a python3-only PATH and a python-only PATH, in CI's verify
job (`.github/workflows/ci.yml`), never a hand step.

Source: `docs/reports/fleet-keeper-design-2026-12-04.md` §8 need 8;
`docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F4.
