"""Port of tests/test_tdd_gate.sh — the PreToolUse push gate (gate_tdd), 0 = allow the command, 2 = block it.

The bash suite is the SPECIFICATION; every one of its 44 `check` assertions appears here once, under the same
label, as a `check(label, expected, actual)` call. Two properties get more attention than anywhere else,
because this gate runs on EVERY Bash command and the two failure directions are asymmetric:
  * it must NEVER block a non-push command (commits included — they carry no evidence requirement),
    whatever the state of the library or the workflow;
  * it must ALWAYS block a push it cannot justify, including when its own library is broken.

The framework-root rows (issue #174, design D11) are not in the bash suite: under a root record a relative
CURRENT_SPEC is judged under the framework root first, and under Kiro, as without a record, under the project.

Standard library + pytest only; Python 3.9 compatible.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, Sequence

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import gate_tdd  # noqa: E402
import hooklib as lib  # noqa: E402

SID = "abcd1234-1111-2222-3333-444455556666"
RUN8 = "abcd1234"
ALLOW = 0
BLOCK = 2


def check(label: str, expected: int, actual: int) -> None:
    """One bash `check` == one pytest assertion, under the bash label."""
    assert actual == expected, f"{label}: expected exit {expected}, got {actual}"


# ---------------------------------------------------------------------------------------------------------
# The arena: a scratch project with the orchestrator tree, the conductor singleton dir and two spec dirs,
# exactly as the bash suite's reset_arena() lays them out.
# ---------------------------------------------------------------------------------------------------------


class Arena:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.orch = root / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME
        self.conductor = root / ".claude" / "agent-state" / lib.SINGLETON_DIRNAME
        self.spec = root / ".claude" / "specs" / "demo"
        self.spec_other = root / ".claude" / "specs" / "other"
        self.reset()

    def reset(self) -> None:
        shutil.rmtree(self.root / ".claude", ignore_errors=True)
        for folder in (
            self.orch,
            self.conductor,
            self.spec / "evidence" / "green",
            self.spec / "evidence" / "regress",
            self.spec_other / "evidence" / "green",
        ):
            folder.mkdir(parents=True, exist_ok=True)
        (self.orch / "registry.json").write_text("{}", encoding="utf-8")

    def workflow(self, target: Path, phase: str, current_spec: str) -> None:
        target.mkdir(parents=True, exist_ok=True)
        (target / lib.STATE_FILENAME).write_text(
            f"# Workflow state\nSESSION_ID: {SID}\nPhase: {phase}\nCURRENT_SPEC: {current_spec}\n",
            encoding="utf-8",
        )

    @staticmethod
    def tasksfile(spec_dir: Path, *lines: str) -> None:
        (spec_dir / "tasks.md").write_text("# Tasks\n" + "".join(line + "\n" for line in lines), encoding="utf-8")

    @staticmethod
    def write(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def payload(self, command: str) -> str:
        return json.dumps(
            {
                "session_id": SID,
                "cwd": str(self.root),
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": command},
            }
        )

    def run(self, command: str) -> int:
        """The gate's verdict on one command — the direct equivalent of `payload | bash spec-tdd-gate.sh`."""
        ctx = lib.Context(
            lib.Payload.parse(self.payload(command)),
            environ={},
            hooks_dir=HOOKS_DIR,
            cwd=self.root,
        )
        return gate_tdd.run(ctx).exit_code

    def git_init(self) -> None:
        subprocess.run(
            ["git", "init", "-q", "."],
            cwd=str(self.root),
            check=True,
            capture_output=True,
            text=True,
        )


@pytest.fixture()
def arena(tmp_path: Path) -> Arena:
    return Arena(tmp_path)


def make_newest(path: Path, *others: Path) -> None:
    """Give `path` an mtime strictly later than every `others` — the deterministic form of the suite's `touch`."""
    latest = max([p.stat().st_mtime for p in others if p.exists()] + [path.stat().st_mtime])
    stamp = latest + 100
    os.utime(str(path), (stamp, stamp))


# =========================================================================================================
# the library-free section — classification and bans, unaffected by workflow state
# =========================================================================================================


def test_non_git_command_allowed(arena: Arena) -> None:
    check("a non-git command -> allow", ALLOW, arena.run("pytest test/"))


def test_git_status_allowed(arena: Arena) -> None:
    check("'git status' -> allow", ALLOW, arena.run("git status"))


def test_commit_no_verify_blocked(arena: Arena) -> None:
    check(
        "'git commit --no-verify' -> BLOCK",
        BLOCK,
        arena.run("git commit --no-verify -m x"),
    )


def test_commit_dash_n_blocked(arena: Arena) -> None:
    check("'git commit -n' -> BLOCK", BLOCK, arena.run("git commit -n -m x"))


def test_push_no_verify_blocked(arena: Arena) -> None:
    check("'git push --no-verify' -> BLOCK", BLOCK, arena.run("git push --no-verify"))


def test_push_dash_n_is_dry_run_allowed(arena: Arena) -> None:
    check(
        "'git push -n' (dry-run, not a bypass) -> allow",
        ALLOW,
        arena.run("git push -n"),
    )


def test_stash_push_is_not_a_remote_push(arena: Arena) -> None:
    check(
        "'git stash push' is not a remote push -> allow",
        ALLOW,
        arena.run("git stash push"),
    )


def test_plain_commit_no_workflow_allowed(arena: Arena) -> None:
    check("plain commit, no workflow at all -> allow", ALLOW, arena.run("git commit -m x"))


def test_plain_push_no_workflow_allowed(arena: Arena) -> None:
    check("plain push, no workflow at all -> allow", ALLOW, arena.run("git push"))


def test_commit_is_free_mid_implementation(arena: Arena) -> None:
    """Commits NEVER owe evidence, even mid-implementation with nothing proven: commit early, commit often."""
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    check(
        "IMPLEMENT, unproven task: a COMMIT is still free",
        ALLOW,
        arena.run("git commit -m x"),
    )
    # A commit whose MESSAGE mentions pushing must be classified by the stripped command, not the quote.
    check(
        'commit -m "prepare for push" -> allow (not a push)',
        ALLOW,
        arena.run('git commit -m "prepare for push"'),
    )


# =========================================================================================================
# evidence enforcement — on the PUSH
# =========================================================================================================


def test_checked_task_without_capture_blocks_push(arena: Arena) -> None:
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    check(
        "IMPLEMENT, checked task, NO capture -> BLOCK push",
        BLOCK,
        arena.run("git push"),
    )
    # Global options must not defeat classification: every orchestrator push is `git -C <worktree> push`.
    check("'git -C . push' is still a push -> BLOCK", BLOCK, arena.run("git -C . push"))


def test_phase_design_is_outside_the_gate(arena: Arena) -> None:
    arena.workflow(arena.conductor, "DESIGN", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    check("phase DESIGN (outside IMPLEMENT/VERIFY) -> allow", ALLOW, arena.run("git push"))


def test_lowercase_implement_still_gates(arena: Arena) -> None:
    """The phase match is a WORD, uppercased — `implement` gates, `NOT_IMPLEMENTED` does not."""
    arena.workflow(arena.conductor, "implement", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    check(
        "lowercase 'Phase: implement' still gates -> BLOCK",
        BLOCK,
        arena.run("git push"),
    )


def test_not_implemented_is_not_an_implement_phase(arena: Arena) -> None:
    arena.workflow(arena.conductor, "NOT_IMPLEMENTED", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    check(
        "'NOT_IMPLEMENTED' is not an implement phase -> allow",
        ALLOW,
        arena.run("git push"),
    )


def test_no_current_spec_is_transient(arena: Arena) -> None:
    arena.workflow(arena.conductor, "IMPLEMENT", "")
    check("no CURRENT_SPEC recorded -> allow (transient)", ALLOW, arena.run("git push"))


def test_clean_green_capture_allows(arena: Arena) -> None:
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    arena.write(arena.spec / "evidence" / "green" / "3.txt", "5 passed in 1.2s\n")
    check("checked task with clean green capture -> allow", ALLOW, arena.run("git push"))


def test_wave_capture_covers_every_task_it_names(arena: Arena) -> None:
    """A WAVE capture (`# tasks:` header) covers every task it names — and only those."""
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 1.1 TEST: parser", "- [x] 1.2 IMPL: parser")
    arena.write(
        arena.spec / "evidence" / "green" / "wave-1.txt",
        "# tasks: 1.1, 1.2\n7 passed in 1.3s\n",
    )
    check("wave capture naming both checked tasks -> allow", ALLOW, arena.run("git push"))


def test_wave_capture_covers_only_the_tasks_it_names(arena: Arena) -> None:
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(
        arena.spec,
        "- [x] 1.1 TEST: parser",
        "- [x] 1.2 IMPL: parser",
        "- [x] 2.1 IMPL: writer",
    )
    arena.write(
        arena.spec / "evidence" / "green" / "wave-1.txt",
        "# tasks: 1.1, 1.2\n7 passed in 1.3s\n",
    )
    check("checked task no wave capture names -> BLOCK push", BLOCK, arena.run("git push"))


def test_checked_heading_needs_no_capture(arena: Arena) -> None:
    """A checked HEADING whose children are checked must not demand its own capture."""
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] **1. Heading**", "- [x] 1.1 Leaf")
    arena.write(arena.spec / "evidence" / "green" / "1.1.txt", "5 passed in 1.2s\n")
    check(
        "checked heading needs no capture of its own -> allow",
        ALLOW,
        arena.run("git push"),
    )


def test_pure_test_task_red_capture_is_its_evidence(arena: Arena) -> None:
    """A pure TEST task's red capture IS its evidence."""
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 2. Write the failing test")
    arena.write(arena.spec / "evidence" / "red" / "2.txt", "1 failed in 0.3s\n")
    check("TEST task with red capture -> allow", ALLOW, arena.run("git push"))


def test_failed_and_passed_counts_block(arena: Arena) -> None:
    """THE MEASURED FAIL-OPEN. The old predicate's escape clause was satisfied by "5 passed", so a capture
    reporting BOTH counts was allowed. Real pytest output almost always reports both."""
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    arena.write(arena.spec / "evidence" / "green" / "3.txt", "3 failed, 5 passed in 2.1s\n")
    check("'3 failed, 5 passed' -> BLOCK (was ALLOWED)", BLOCK, arena.run("git push"))


def test_errors_and_passed_counts_block(arena: Arena) -> None:
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    arena.write(arena.spec / "evidence" / "green" / "3.txt", "2 errors, 5 passed in 2.1s\n")
    check("'2 errors, 5 passed' -> BLOCK", BLOCK, arena.run("git push"))


def test_zero_failed_does_not_over_block(arena: Arena) -> None:
    """...while a zero count must NOT over-block, which is why the predicate needs no escape clause."""
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    arena.write(arena.spec / "evidence" / "green" / "3.txt", "0 failed, 5 passed in 2.1s\n")
    check("'0 failed, 5 passed' -> allow (no over-block)", ALLOW, arena.run("git push"))


def test_skip_counter_is_a_vacuous_green(arena: Arena) -> None:
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    arena.write(arena.spec / "evidence" / "green" / "3.txt", "4 passed, 1 skipped in 1.0s\n")
    check(
        "capture containing a SKIP -> BLOCK (vacuous green)",
        BLOCK,
        arena.run("git push"),
    )


def test_comment_mentioning_failures_is_not_a_failure(arena: Arena) -> None:
    """The two measured OVER-block escapes: comment lines are stripped, and predicates anchor on a
    SUMMARY COUNTER — a test merely NAMED like a skip must not read as one."""
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    arena.write(
        arena.spec / "evidence" / "green" / "3.txt",
        "# earlier this run: 3 failed, now fixed\n5 passed in 1.2s\n",
    )
    check(
        "comment mentioning failures is not a failure -> allow",
        ALLOW,
        arena.run("git push"),
    )


def test_test_named_skipped_is_not_a_skip(arena: Arena) -> None:
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    arena.write(
        arena.spec / "evidence" / "green" / "3.txt",
        "test_reports_skipped_reason PASSED\n5 passed in 1.2s\n",
    )
    check(
        "a test NAMED ...skipped... is not a skip -> allow",
        ALLOW,
        arena.run("git push"),
    )


# =========================================================================================================
# CI-OUTAGE MODE — a push with no CI run behind it owes a full-suite capture
# =========================================================================================================


def test_ci_outage_mode_owes_a_green_full_suite_capture(arena: Arena) -> None:
    arena.workflow(arena.conductor, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")
    arena.write(arena.spec / "evidence" / "green" / "3.txt", "5 passed in 1.2s\n")
    arena.git_init()
    marker = arena.root / ".git" / "ci-outage-mode"
    marker.touch()
    regress = arena.spec / "evidence" / "regress" / "full.txt"

    check("outage declared, NO regress capture -> BLOCK", BLOCK, arena.run("git push"))
    arena.write(regress, "3 failed, 90 passed in 60s\n")
    check("outage declared, RED full-suite capture -> BLOCK", BLOCK, arena.run("git push"))
    arena.write(regress, "93 passed in 61s\n")
    check(
        "outage declared, GREEN full-suite capture -> allow",
        ALLOW,
        arena.run("git push"),
    )
    marker.unlink()
    regress.unlink()
    check("outage cleared -> no regress capture owed", ALLOW, arena.run("git push"))


# =========================================================================================================
# identity — a push must never be judged on ANOTHER run's spec
# =========================================================================================================


def test_push_is_judged_on_this_sessions_own_run(arena: Arena) -> None:
    """A sibling run, touched LAST, whose spec is fully proven. This session's own run points at a spec with a
    checked task and NO capture. An mtime-borrowing gate reads the sibling's state and ALLOWS the push."""
    registry = {SID: {"session_id": SID, "run_id": RUN8, "state_dir": f"runs/{RUN8}/"}}
    (arena.orch / "registry.json").write_text(json.dumps(registry), encoding="utf-8")
    own = arena.orch / "runs" / RUN8
    arena.write(own / lib.RESUME_FILENAME, f"SESSION_ID: {SID}\nStatus: IN_PROGRESS\n")
    arena.workflow(own, "IMPLEMENT", ".claude/specs/demo")
    arena.tasksfile(arena.spec, "- [x] 3. Do the thing")

    sibling = arena.orch / "runs" / "99999999"
    arena.write(sibling / lib.RESUME_FILENAME, "SESSION_ID: someone-else\nStatus: IN_PROGRESS\n")
    arena.workflow(sibling, "IMPLEMENT", ".claude/specs/other")
    arena.tasksfile(arena.spec_other, "- [x] 9. Their thing")
    other_capture = arena.spec_other / "evidence" / "green" / "9.txt"
    arena.write(other_capture, "5 passed in 1.0s\n")
    make_newest(sibling / lib.STATE_FILENAME, own / lib.STATE_FILENAME)  # newest, so an mtime rung would pick it
    check(
        "sibling's proven spec does NOT excuse my unproven one",
        BLOCK,
        arena.run("git push"),
    )

    # And the converse: my OWN proven spec is honoured even when a sibling is unproven and newer.
    arena.write(arena.spec / "evidence" / "green" / "3.txt", "5 passed in 1.0s\n")
    other_capture.unlink()
    make_newest(sibling / lib.STATE_FILENAME, own / lib.STATE_FILENAME)
    check(
        "my own proven spec is honoured despite a newer sibling",
        ALLOW,
        arena.run("git push"),
    )


# =========================================================================================================
# a framework root (issue #174, design D11) — a relative CURRENT_SPEC is judged under the root first
# =========================================================================================================
#
# Not in the bash suite. The rooted arena: Arena's project tree as a target clone (`git init`, GIT_IDENTITY and an
# empty hooks directory) whose root record, in issue #182 design D1's text, names a framework root beside it. The
# conductor's workflow state is seeded where the context reads agent state — under the root for Claude Code, under
# the target for Kiro, which never reads the record (#182 design D5, UB-4) — at IMPLEMENT with a RELATIVE
# CURRENT_SPEC. A spec is one checked task with one capture: passing, or reporting failures (red evidence). The
# process works in an empty directory, so the resolver's last candidate, the value as given, names nothing. Without a
# record every row above is today's verdict (UB-3).

ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
TARGET_DIRNAME = "target"
FRAMEWORK_ROOT_DIRNAME = "root"
ELSEWHERE_DIRNAME = "elsewhere"
NO_HOOKS_DIRNAME = "no-hooks"
SPEC_SLUG = "s"
ROOTED_TASK_ID = "1.1"
ROOTED_TASKS = f"# Tasks\n- [x] {ROOTED_TASK_ID} TEST: the rooted row\n"
PASSING_CAPTURE = "5 passed in 1.0s\n"
FAILING_CAPTURE = "3 failed, 5 passed in 2.1s\n"
PUSH = "git push"
GIT = "git"
GIT_TIMEOUT_SECONDS = 60
GIT_REQUIRED = "git must be on PATH: the rooted arena is a git checkout"
#: Hooks off, a fixed user and no signing, as `UpdateProject.identity` gives them.
GIT_IDENTITY = (
    "-c",
    "user.name=test",
    "-c",
    "user.email=test@example.invalid",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "core.autocrlf=false",
)


def git(*, repository: Path, args: Sequence[str]) -> None:
    """One git call in `repository`, with GIT_IDENTITY and an empty hooks directory beside it; an assertion names the
    call and its output when it does not exit 0."""
    no_hooks = repository.parent / NO_HOOKS_DIRNAME
    no_hooks.mkdir(exist_ok=True)
    completed = subprocess.run(
        args=[GIT, "-C", str(repository), *GIT_IDENTITY, "-c", f"core.hooksPath={no_hooks.as_posix()}", *args],
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == 0, (
        f"git {' '.join(args)} in {repository} exited {completed.returncode}: {completed.stdout}{completed.stderr}"
    )


class RootedArena(Arena):
    """Arena's project tree as a target clone whose root record names `framework`, and the conductor's workflow state
    at IMPLEMENT, recording the relative spec, where the context reads agent state under `host`."""

    def __init__(self, root: Path, framework: Path, host: lib.Host) -> None:
        super().__init__(root=root)
        self.framework = framework
        self.host = host
        framework.mkdir(parents=True)
        git(repository=root, args=("init", "-q"))
        self.write(
            path=root / ".git" / ROOT_RECORD_NAME, text=json.dumps(obj={ROOT_MEMBER: framework.as_posix()}) + "\n"
        )
        self.state_base = lib.agent_state_dir(directory=root if host == lib.KIRO else framework, host=host)
        self.spec_value = f"{host.config_dir}/specs/{SPEC_SLUG}"
        self.workflow(target=self.state_base / lib.SINGLETON_DIRNAME, phase="IMPLEMENT", current_spec=self.spec_value)

    def seed_spec(self, *, home: Path, passing: bool) -> Path:
        """The relative spec under `home`: one checked task and its capture, passing or reporting failures."""
        spec_dir = home / self.spec_value
        self.write(path=spec_dir / "tasks.md", text=ROOTED_TASKS)
        capture = PASSING_CAPTURE if passing else FAILING_CAPTURE
        self.write(path=spec_dir / "evidence" / "green" / f"{ROOTED_TASK_ID}.txt", text=capture)
        return spec_dir

    def context(self, command: str) -> lib.Context:
        return lib.Context(
            payload=lib.Payload.parse(text=self.payload(command=command)),
            host=self.host,
            environ={},
            hooks_dir=HOOKS_DIR,
            cwd=self.root,
        )

    def decide(self, command: str) -> lib.Decision:
        return gate_tdd.run(ctx=self.context(command=command))

    def run(self, command: str) -> int:
        return self.decide(command=command).exit_code


@pytest.fixture()
def elsewhere(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The process's working directory an empty directory: the value as given resolves to nothing there."""
    directory = tmp_path / ELSEWHERE_DIRNAME
    directory.mkdir()
    monkeypatch.chdir(path=directory)
    return directory


def rooted_arena(*, tmp_path: Path, host: lib.Host) -> RootedArena:
    assert shutil.which(GIT) is not None, GIT_REQUIRED
    return RootedArena(root=tmp_path / TARGET_DIRNAME, framework=tmp_path / FRAMEWORK_ROOT_DIRNAME, host=host)


def same_path(*, found: Path, expected: Path) -> bool:
    return found.resolve() == expected.resolve()


def assert_rooted(*, arena: RootedArena) -> None:
    """The arena is as its row needs it: `hooklib.framework_root` reads the record as the framework root, the context
    takes its framework root from it except under Kiro, and reads the workflow state where the arena seeded it."""
    found = lib.framework_root(project_dir=arena.root)
    assert same_path(found=found, expected=arena.framework), f"the record names {arena.framework}; read: {found}"
    ctx = arena.context(command=PUSH)
    reader = arena.root if arena.host == lib.KIRO else arena.framework
    assert same_path(found=ctx.framework_root, expected=reader), f"framework root {ctx.framework_root}, not {reader}"
    assert same_path(found=ctx.state_base, expected=arena.state_base), f"agent state read at {ctx.state_base}"


@pytest.mark.usefixtures("elsewhere")
def test_rooted_relative_spec_is_judged_under_the_root(tmp_path: Path) -> None:
    """AC-2.2, D11: a root record naming a root whose `.claude/specs/s/` holds red evidence, the spec nowhere else,
    and a relative CURRENT_SPEC -> the push is judged on the root's spec and BLOCKED, naming it"""
    arena = rooted_arena(tmp_path=tmp_path, host=lib.CLAUDE)
    spec_dir = arena.seed_spec(home=arena.framework, passing=False)
    assert_rooted(arena=arena)
    decision = arena.decide(command=PUSH)
    check("rooted: red evidence under the root, relative CURRENT_SPEC -> BLOCK push", BLOCK, decision.exit_code)
    assert str(spec_dir) in decision.stderr, decision.stderr


@pytest.mark.usefixtures("elsewhere")
@pytest.mark.parametrize(argnames="root_passing", argvalues=(False, True), ids=("root-red", "root-green"))
def test_rooted_spec_in_both_roots_judges_the_roots(tmp_path: Path, root_passing: bool) -> None:
    """AC-2.2, D11: the spec under the root and under the project directory, one red and the other green -> the
    push gate's verdict is the root's spec's"""
    arena = rooted_arena(tmp_path=tmp_path, host=lib.CLAUDE)
    arena.seed_spec(home=arena.framework, passing=root_passing)
    arena.seed_spec(home=arena.root, passing=not root_passing)
    assert_rooted(arena=arena)
    check(
        f"rooted: spec in both roots, the root's {'green' if root_passing else 'red'} -> the root's verdict",
        ALLOW if root_passing else BLOCK,
        arena.run(command=PUSH),
    )


@pytest.mark.usefixtures("elsewhere")
@pytest.mark.parametrize(argnames="project_passing", argvalues=(False, True), ids=("project-red", "project-green"))
def test_rooted_spec_under_kiro_judges_the_project_directory(tmp_path: Path, project_passing: bool) -> None:
    """UB-5 (pins): the same record under the Kiro host, the spec under the project directory and under the root,
    one red and the other green -> the push gate's verdict is the project directory's spec's: Kiro's framework root
    is the project directory, so today's resolver and D11's give this answer alike"""
    arena = rooted_arena(tmp_path=tmp_path, host=lib.KIRO)
    arena.seed_spec(home=arena.root, passing=project_passing)
    arena.seed_spec(home=arena.framework, passing=not project_passing)
    assert_rooted(arena=arena)
    check(
        f"rooted, Kiro: spec in both roots, the project's {'green' if project_passing else 'red'} -> its verdict",
        ALLOW if project_passing else BLOCK,
        arena.run(command=PUSH),
    )


# =========================================================================================================
# fail-closed on a broken library — but ONLY for pushes
# =========================================================================================================
#
# The dispatcher is spawned exactly as the harness spawns it (`python <copy>/hooks.py pre-tool-use`, payload on
# stdin) from a copy of the hooks directory whose library is broken two ways:
#   partial — hooklib.py truncated before `def selftest` (the header of hooklib.py promises that a caller which
#             can call selftest() imported the whole module, so a truncated copy fails closed on a push);
#   missing — hooklib.py absent altogether.
# A PUSH must be refused (exit 2); an ordinary command and a commit must still run (exit 0); the bypass bans
# must still fire (exit 2).

VARIANTS = ("partial", "missing")


def broken_hooks_copy(tmp_path: Path, variant: str) -> Path:
    copy = tmp_path / f"broken-{variant}" / "hooks"
    copy.mkdir(parents=True)
    for source in HOOKS_DIR.iterdir():
        if source.is_file() and (source.suffix == ".py" or source.name in ("CONTRACT_VERSION", "REVISION_NOTICE.md")):
            shutil.copy(str(source), str(copy / source.name))
    library = copy / "hooklib.py"
    if variant == "partial":
        text = library.read_text(encoding="utf-8")
        cut = text.index("\ndef selftest")
        library.write_text(text[:cut] + "\n", encoding="utf-8")
    else:
        library.unlink()
    return copy


def spawn_dispatcher(copy: Path, project: Path, command: str) -> int:
    payload = json.dumps(
        {
            "session_id": SID,
            "cwd": str(project),
            "tool_name": "Bash",
            "tool_input": {"command": command},
        }
    )
    env: Dict[str, str] = {
        k: v
        for k, v in os.environ.items()
        if k
        not in (
            "PYTHONPATH",
            "PYTHONSAFEPATH",
            "CLAUDE_PROJECT_DIR",
            "KIRO_PROJECT_DIR",
        )
    }
    completed = subprocess.run(
        [sys.executable, str(copy / "hooks.py"), "pre-tool-use"],
        input=payload,
        cwd=str(project),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return completed.returncode


@pytest.mark.parametrize("variant", VARIANTS)
def test_broken_library_refuses_a_push(tmp_path: Path, variant: str) -> None:
    copy = broken_hooks_copy(tmp_path, variant)
    project = tmp_path / "project"
    project.mkdir()
    check(
        f"{variant} library: a PUSH is refused",
        BLOCK,
        spawn_dispatcher(copy, project, "git push"),
    )


@pytest.mark.parametrize("variant", VARIANTS)
def test_broken_library_lets_a_non_push_run(tmp_path: Path, variant: str) -> None:
    """The critical asymmetry: an ordinary command must still run. A gate that refused every Bash call when its
    library broke would be removed by the first person it inconvenienced."""
    copy = broken_hooks_copy(tmp_path, variant)
    project = tmp_path / "project"
    project.mkdir()
    check(
        f"{variant} library: a NON-push still runs",
        ALLOW,
        spawn_dispatcher(copy, project, "pytest test/"),
    )


@pytest.mark.parametrize("variant", VARIANTS)
def test_broken_library_leaves_a_commit_free(tmp_path: Path, variant: str) -> None:
    """A COMMIT never reaches the library, so a broken library must not tax it either."""
    copy = broken_hooks_copy(tmp_path, variant)
    project = tmp_path / "project"
    project.mkdir()
    check(
        f"{variant} library: a COMMIT is still free",
        ALLOW,
        spawn_dispatcher(copy, project, "git commit -m x"),
    )


@pytest.mark.parametrize("variant", VARIANTS)
def test_broken_library_commit_bypass_ban_still_fires(tmp_path: Path, variant: str) -> None:
    """...and the bypass bans must still fire, since they sit above the library section."""
    copy = broken_hooks_copy(tmp_path, variant)
    project = tmp_path / "project"
    project.mkdir()
    check(
        f"{variant} library: the commit --no-verify ban still fires",
        BLOCK,
        spawn_dispatcher(copy, project, "git commit --no-verify -m x"),
    )


@pytest.mark.parametrize("variant", VARIANTS)
def test_broken_library_push_bypass_ban_still_fires(tmp_path: Path, variant: str) -> None:
    copy = broken_hooks_copy(tmp_path, variant)
    project = tmp_path / "project"
    project.mkdir()
    check(
        f"{variant} library: the push --no-verify ban still fires",
        BLOCK,
        spawn_dispatcher(copy, project, "git push --no-verify"),
    )
