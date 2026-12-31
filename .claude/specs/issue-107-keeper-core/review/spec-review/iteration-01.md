# Spec review - design iteration 01 - issue #107 (lane spec-review)

Checked against the code at 7cf23f8: every `hooklib` symbol the design names exists with the cited signature
(`fleet_heartbeat_path`, `write_json_atomic`, `release_tag_key`/`marker_tag`/`local_marker`, `agent_state_dir`,
`framework_root`, `project_wrapper`, `StateCache`, `mode_is_fleet`, `HEARTBEAT_FORMAT`, `FLEET_TICK_DEADLINE_SECONDS`);
`_heartbeat_ownership` ignores extra heartbeat keys; `_issue_list.cmd_issue_list` prints the API objects as answered;
the e2e copy list covers `github_wrapper.py`'s only local import (`framework_settings`). The four flagged report/code
conflicts are resolved defensibly against the issue: the issue leaves the package name to the spec; H1's
`HOST_ROOT_DIRNAME` is `.sff`; the issue body says "idles on an empty backlog until stopped"; `gate_toolchain_paths`
and `config/toolchain.json` list no workflow, and the implementation plan's "The job (X1's work)" gives
client-contract.yml the keeper-package trigger.

### B1 - A skipped tick never advances the schedule, so the loop records skipped ticks without waiting
Severity: B
Location: design.md § D8 (with § D7 `next_tick` table)
Defect: D7 decides "due" from `last_tick_started`, and D8 records every due tick `skipped` while `Keeper.abandoned`
lives, but a skipped tick starts nothing (no stage, no heartbeat, AC-2.6 "start no further tick"), so nothing advances
`last_tick_started`; `next_tick` then answers "due" on every loop pass and the loop records skipped ticks back to back,
each rewriting `status.json` (D15 "after every tick") and adding to the failing streak, with no wait between them.
Material-because: wrong-behaviour - a busy loop while a stage hangs, and AC-3.1's "configured number of consecutive
ticks" reached in loop passes instead of minutes.
Proposed-edit: D8, after "every due tick is recorded `skipped` (failing)": "A skipped tick sets `last_tick_started`
to the time it is recorded, so `next_tick` answers one per interval and the loop waits between skipped ticks as it
waits between ticks."

### C1 - "Forge pass" has two meanings
Severity: C
Location: requirements.md § Glossary (Tick); design.md § D10 step 4
Defect: the Glossary defines a forge pass as "a tick whose stages read the tracker", but D10 step 4 reads the tracker
on a rebuild in a tick D7 did not mark as a forge pass, so AC-2.3's "previous forge pass started" is ambiguous.
Proposed-edit: Glossary: "A **forge pass** is a tick `schedule.next_tick` marks as one (D7); a rebuild (AC-4.1) also
reads the tracker and is not a forge pass."

### C2 - `status` prints the last tick's projects, not each registered project
Severity: C
Location: requirements.md § AC-2.7; design.md § D14 (`status.py`)
Defect: `status` reads only the heartbeat, `status.json` and the condition files, so a project registered after the
last tick (by a `keep` that exited busy, or while no keeper runs) is not printed, which AC-2.7's "each registered
project's state" requires.
Proposed-edit: AC-2.7: "...its last tick and the state of each project that tick served, without taking...".

### C3 - AC-5.2 fails where D3 falls through to the next hooks directory
Severity: C
Location: requirements.md § AC-5.2; design.md § D3
Defect: AC-5.2 exits when "that directory lacks either"; D3 takes "the first candidate holding both", so a copy whose
`.claude/hooks` lacks `supervisor.py` and whose `.kiro/hooks-bin` is complete loads the Kiro hooks.
Proposed-edit: AC-5.2: "...from the first hooks directory of its own copy that holds both (D3's order) and, when
none does or a module loads from elsewhere, exit with failure naming the directories."

### C4 - Real-process tests take the working directory of the run
Severity: C
Location: design.md § Testing Strategy (the three real-process tests)
Defect: `scripts/toolchain_manifest.py` `LAYOUT` maps `src/payload/` to the root and `config/toolchain.json`
`not_installed` names no fleet path, so the promotion after this change installs `scripts/fleet.py` beside
`.claude/FRAMEWORK_COMMIT`; a real-process test whose working directory is CI's main checkout then registers the
repository (D14 step 3), and D6 hands the product `fleet.py` (release None) to the installed copy.
Proposed-edit: Testing Strategy: "Each real-process test runs with `cwd=tmp_path`, which is not a checkout."

### C5 - Bytecode caches meet the "writes nothing" oracles
Severity: C
Location: design.md § Correctness Properties P-2.7, P-UB-5
Defect: importing `fleet_keeper` and the hooks, and `hooklib._settings_module` executing the project's
`framework_settings.py` through `spec.loader.exec_module`, write `__pycache__` beside those files, so a directory or
tree snapshot that spans the copy changes although the keeper wrote nothing.
Proposed-edit: P-2.7 and P-UB-5 oracle: "snapshot of the host root and of the project's `.claude/agent-state/`".

### D
- D1: design.md § D6 "The parent takes no lock and writes nothing" contradicts D14 step 3, which writes the registry
  record before step 4 delegates; restate "writes nothing after the registry record of D14 step 3".
- D2: design.md § D6 "with a fallback `Copy` of release None for the product layout": `copy_of(root=src/payload)`
  already answers a `Copy` (`src/payload/scripts/fleet.py` is a file, no marker, release None); delete the clause.
- D3: design.md § D2 table: the module key `CLIENT` is a client-name `str` in `fleet_keeper.runtimes` and a
  `ForgeClient` subclass in `fleet_keeper.forges`; name the forge module's class attribute `FORGE_CLIENT`.

### Residuals
- On promotion, `src/payload/test/test_fleet_keeper.py` and `fleet_keeper_fixtures.py` map to `test/` under
  `toolchain_manifest.LAYOUT` unless `not_installed` names them, as it names `src/payload/test/test_github_api_*.py`;
  the promotion's concern (`prompts/update.txt`), not this change.

Counts: 0 A, 1 B, 5 C, 3 D.
Verdict: NOT-READY
