"""The dispatcher's own contract: gate discovery, a project's gate, the disable switch, the per-gate tool
matcher, the launcher, and the registration block. These are the properties two project runs asked for after
the first install (a fixed gate list, no way to switch a gate off, every non-shell tool allowed before any gate
ran, a missing dispatcher read as a block).

The per-host registration (issue #96): the shared block names `python`; a host whose PATH has `python3` but no
`python` records its own entries, naming `python3` and ending with the per-host marker, in the local settings file,
and a per-host entry steps aside on a host that has `python`. The subprocess cases start an entry as the harness
starts an exec-form entry — its `command` resolved on a restricted PATH that holds exactly the interpreter names the
case needs, spawned with its `args` and the payload on stdin."""

from __future__ import annotations

import ast
import copy
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union

import pytest

import hooklib as lib
import hooks

HOOKS_DIR = Path(__file__).resolve().parent.parent

#: The per-host marker as the design fixes it; the block test asserts `hooks.PER_HOST_MARKER` equals it.
MARKER = "--per-host"
SHARED_NAME = "python"
PER_HOST_NAME = "python3"
PYTHON_ONLY = (SHARED_NAME,)
PYTHON3_ONLY = (PER_HOST_NAME,)
BOTH = (SHARED_NAME, PER_HOST_NAME)
RESOLVER = "hook_interpreter"
LOCAL_SETTINGS = "settings.local.json"
PROJECT_DIR_ENV = "CLAUDE_PROJECT_DIR"
SYSTEMROOT = "SYSTEMROOT"
TEMP_VARIABLES = ("TMPDIR", "TEMP", "TMP")
PATH_VARIABLE = "PATH"

FIELD_HOOKS = "hooks"
FIELD_TYPE = "type"
FIELD_COMMAND = "command"
FIELD_ARGS = "args"
FIELD_MATCHER = "matcher"
FIELD_TIMEOUT = "timeout"
FIELD_ENV = "env"
FIELD_PERMISSIONS = "permissions"
PRE_TOOL_USE = "PreToolUse"

BYPASS_PAYLOAD = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit --no-verify -m x"}})
REMEDY = "{name} .claude/hooks/hooks.py registration --local"
LABEL_RESOLVES = "the hook interpreter `{name}` resolves on PATH"
LABEL_WORKS = "the hook interpreter `{name}` is a working interpreter"
LABEL_BLOCKS = "PreToolUse blocks `git commit --no-verify`"
LABEL_STARTS = "the registered hooks start on this host"
NO_INTERPRETER = "python or python3"
STORE_ALIAS = "C:\\Users\\someone\\AppData\\Local\\Microsoft\\WindowsApps\\python.exe"
STORE_ALIAS_REMEDY = ("Microsoft Store alias", "App execution aliases")
NO_PYTHON = "no python on PATH"
NOT_FOUND = "neither python nor python3 resolves to an executable on PATH (raised by the test's resolver)"
LIB_ERROR_TEXT = "ImportError: hooklib.py is truncated (set by the test)"
PYTHON3_PATH = "/opt/python/bin/python3"
PYTHON_PATH = "/opt/python/bin/python"
LOCAL_ARGV = ("hooks.py", "registration", "--local")
CHECK_ARGV = ("hooks.py", "registration", "--check")
INTERPRETER_ARGV = ("hooks.py", "interpreter")
ABSENT = "ABSENT"
SELFTEST_LINE_RE = re.compile(r"^  (PASS|FAIL|WARN)  (.*)$")
SELFTEST_SUMMARY = "hooks selftest ("

TEMP_ENV_BLOCK = {name: "/scratch/tmp/os-temp" for name in TEMP_VARIABLES}
PROJECT_HOOK = {
    FIELD_TYPE: "command",
    FIELD_COMMAND: SHARED_NAME,
    FIELD_ARGS: ["scripts/project_hooks.py", "pre-tool-use"],
    FIELD_TIMEOUT: 10,
}
#: Local settings files `registration --local` must refuse, each left byte for byte as it was (AC-1.5).
REJECTED_LOCAL_SETTINGS = {
    "a list": '[\n  {"hooks": {}}\n]\n',
    "a hooks array": '{\n  "hooks": []\n}\n',
    "an event object": '{\n  "hooks": {\n    "PreToolUse": {}\n  }\n}\n',
    "unreadable JSON": '{"hooks": {\n',
}


def _install(target: Path) -> Path:
    """The FRAMEWORK's hooks in a scratch project. A project's own gates (ORDER outside 10..90) stay out, so these
    tests judge the framework alone in a project that has gates of its own (one project measured this file
    failing on the first project gate it added)."""
    hooks_dir = target / ".claude" / "hooks"
    hooks_dir.mkdir(parents=True)
    for src in HOOKS_DIR.glob("*.py"):
        if not hooks._is_project_gate(src):
            shutil.copy(src, hooks_dir / src.name)
    return hooks_dir


def _framework(event: str, hooks_dir: Path = HOOKS_DIR) -> list:
    return [g for g in hooks.discover_gates(event, hooks_dir) if 10 <= g[1] <= hooks.PROJECT_ORDER_FLOOR]


def _spawn_args(args: List[str], payload: str, project: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project))
    env.pop("PYTHONPATH", None)
    return subprocess.run(
        [sys.executable, *args],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(project),
        env=env,
        timeout=60,
        check=False,
    )


def _spawn(event: str, payload: str, project: Path) -> subprocess.CompletedProcess:
    return _spawn_args(args=[*hooks.INTERPRETER_FLAGS, "-c", hooks.LAUNCHER, event], payload=payload, project=project)


def _present_in_order(event: str, expected: list[str]) -> None:
    """The framework's gates are discovered, in this relative order. A project's own gates (ORDER above 100, or
    below 10) may stand anywhere among them: three projects' first project gate broke an exact-list assertion."""
    names = [g[0] for g in hooks.discover_gates(event, HOOKS_DIR)]
    missing = [name for name in expected if name not in names]
    assert not missing, f"{event}: framework gates missing from discovery: {missing}; discovered {names}"
    positions = [names.index(name) for name in expected]
    assert positions == sorted(positions), f"{event}: framework gates out of order: {names}"


# ---------------------------------------------------------------------------------------------------------
# Restricted PATHs: a scratch directory holding exactly the interpreter names a case needs.
# ---------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class RestrictedPath:
    """One restricted PATH and a temp directory of its own (a child with no TEMP on Windows writes into the
    system's temp directory)."""

    directory: Path
    temp: Path

    def which(self, command: str) -> Optional[str]:
        return shutil.which(cmd=command, path=str(self.directory))

    def executable(self, command: str) -> str:
        """The absolute path the harness would start for `command`, asserted to lie inside the scratch directory
        (on Windows `shutil.which` searches the current directory first)."""
        found = self.which(command=command)
        assert found is not None, f"`{command}` does not resolve on the restricted PATH {self.directory}"
        assert Path(found).parent == self.directory, f"`{command}` resolved outside the restricted PATH: {found}"
        return found

    def env(self, project: Path) -> Dict[str, str]:
        environment = {PATH_VARIABLE: str(self.directory), PROJECT_DIR_ENV: str(project)}
        environment.update({name: str(self.temp) for name in TEMP_VARIABLES})
        if sys.platform == "win32":
            environment[SYSTEMROOT] = os.environ[SYSTEMROOT]
        return environment


class RestrictedPaths:
    """Builds each restricted PATH once per module: on Windows each one is a venv, which takes seconds."""

    def __init__(self, factory: pytest.TempPathFactory) -> None:
        self.factory = factory
        self.built: Dict[Tuple[str, ...], RestrictedPath] = {}

    def get(self, names: Tuple[str, ...]) -> RestrictedPath:
        if names not in self.built:
            root = self.factory.mktemp("path-" + "-".join(names))
            temp = root / "temp"
            temp.mkdir()
            self.built[names] = RestrictedPath(directory=_restricted_directory(root=root, names=names), temp=temp)
        return self.built[names]


def _restricted_directory(root: Path, names: Tuple[str, ...]) -> Path:
    """POSIX: a symlink per name to the running interpreter. Windows: a venv whose `Scripts` keeps only the
    redirector, as `python.exe` and/or copied to `python3.exe`, beside its `pyvenv.cfg` (the redirector starts
    `home`'s `python.exe` whatever its own name)."""
    if sys.platform == "win32":
        return _restricted_venv_scripts(root=root, names=names)
    directory = root / "bin"
    directory.mkdir()
    for name in names:
        (directory / name).symlink_to(sys.executable)
    return directory


def _restricted_venv_scripts(root: Path, names: Tuple[str, ...]) -> Path:
    venv = root / "venv"
    created = subprocess.run(
        [sys.executable, "-m", "venv", "--without-pip", str(venv)],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert created.returncode == 0, created.stdout + created.stderr
    scripts = venv / "Scripts"
    redirector = scripts / f"{SHARED_NAME}.exe"
    for entry in list(scripts.iterdir()):
        if entry.name.lower() == redirector.name:
            continue
        if entry.is_dir():
            shutil.rmtree(entry)
        else:
            entry.unlink()
    for name in names:
        if name != SHARED_NAME:
            shutil.copy(redirector, scripts / f"{name}.exe")
    if SHARED_NAME not in names:
        redirector.unlink()
    return scripts


@pytest.fixture(scope="module")
def restricted_paths(tmp_path_factory: pytest.TempPathFactory) -> RestrictedPaths:
    return RestrictedPaths(factory=tmp_path_factory)


def _spawn_entry(
    hook: Dict[str, Any], payload: str, project: Path, path: RestrictedPath
) -> subprocess.CompletedProcess:
    """Start a settings hook as the harness starts an exec-form entry: its `command` resolved on PATH, spawned
    with its `args`, the payload on stdin."""
    return subprocess.run(
        [path.executable(command=hook[FIELD_COMMAND]), *hook[FIELD_ARGS]],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(project),
        env=path.env(project=project),
        timeout=120,
        check=False,
    )


def _run_hooks_py(
    path: RestrictedPath, command: str, project: Path, args: Tuple[str, ...]
) -> subprocess.CompletedProcess:
    """`<command> .claude/hooks/hooks.py <args>` in the scratch project, `command` resolved on the restricted PATH."""
    return subprocess.run(
        [path.executable(command=command), str(project / ".claude" / "hooks" / "hooks.py"), *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(project),
        env=path.env(project=project),
        timeout=600,
        check=False,
    )


# ---------------------------------------------------------------------------------------------------------
# In-process helpers for the per-host registration.
# ---------------------------------------------------------------------------------------------------------


def _require_interpreter_keyword() -> None:
    parameters = inspect.signature(hooks.registration_block).parameters
    assert "interpreter" in parameters, f"registration_block takes no `interpreter` keyword yet: {list(parameters)}"


def _project(path: Path) -> Path:
    path.mkdir(parents=True)
    return path


def _local_file(project: Path) -> Path:
    """The local settings file of a scratch project that is not a git checkout: the project's own."""
    assert hasattr(lib, "local_settings_file"), "hooklib.local_settings_file is not defined yet"
    path = lib.local_settings_file(project_dir=project)
    assert path == project / ".claude" / LOCAL_SETTINGS, path
    return path


def _answering(answer: Any) -> Callable[..., Any]:
    """A resolver fixed to one answer."""

    def resolve(*args: Any, **kwargs: Any) -> Any:
        return answer

    return resolve


def _raising(error: Exception) -> Callable[..., Any]:
    """A resolver that finds no interpreter."""

    def resolve(*args: Any, **kwargs: Any) -> Any:
        raise error

    return resolve


def _refuse_write(*args: Any, **kwargs: Any) -> bool:
    return False


class _WriteSpy:
    """Counts the writes `local_registration` asks for, and performs them."""

    def __init__(self, real: Callable[..., bool]) -> None:
        self.real = real
        self.calls = 0

    def __call__(self, *args: Any, **kwargs: Any) -> bool:
        self.calls += 1
        return self.real(*args, **kwargs)


def _main(argv: Tuple[str, ...], capsys: pytest.CaptureFixture) -> Tuple[int, str, str]:
    capsys.readouterr()
    code = hooks.main(argv=list(argv))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def _is_per_host_hook(hook: Any) -> bool:
    args = hook.get(FIELD_ARGS) if isinstance(hook, dict) else None
    return isinstance(args, list) and hooks.LAUNCHER in args and args[-1:] == [MARKER]


def _per_host_hooks(settings: Dict[str, Any], key: str) -> List[Dict[str, Any]]:
    entries = settings.get(FIELD_HOOKS, {}).get(key, [])
    return [hook for entry in entries for hook in entry.get(FIELD_HOOKS, []) if _is_per_host_hook(hook=hook)]


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _as_per_host(entry: Dict[str, Any], interpreter: str) -> Dict[str, Any]:
    """A shared entry as the per-host block must print it: `command` the interpreter, the marker appended."""
    expected = copy.deepcopy(entry)
    for hook in expected[FIELD_HOOKS]:
        hook[FIELD_COMMAND] = interpreter
        hook[FIELD_ARGS] = [*hook[FIELD_ARGS], MARKER]
    return expected


def _file_list(project: Path) -> List[str]:
    """Every path under the project, leaving out `__pycache__` directories (`-I` does not imply `-B`)."""
    return sorted(
        path.relative_to(project).as_posix()
        for path in project.rglob("*")
        if "__pycache__" not in path.relative_to(project).parts
    )


def _selftest_lines(stdout: str) -> Dict[str, Tuple[str, str]]:
    """label -> (PASS | FAIL | WARN, the detail lines that follow it) from a `hooks.py selftest` report."""
    lines: Dict[str, Tuple[str, str]] = {}
    label = ""
    for line in stdout.splitlines():
        match = SELFTEST_LINE_RE.match(line)
        if match:
            label = match.group(2)
            lines[label] = (match.group(1), "")
        elif label and not line.startswith(SELFTEST_SUMMARY):
            mark, detail = lines[label]
            lines[label] = (mark, detail + line.strip() + "\n")
    return lines


def _selftest(path: RestrictedPath, command: str, project: Path) -> Tuple[Dict[str, Tuple[str, str]], str]:
    run = _run_hooks_py(path=path, command=command, project=project, args=("selftest",))
    return _selftest_lines(stdout=run.stdout), f"exit {run.returncode}\n{run.stdout}{run.stderr}"


def _mark(lines: Dict[str, Tuple[str, str]], label: str) -> str:
    return lines.get(label, (ABSENT, ""))[0]


def _assert_interpreter_lines(lines: Dict[str, Tuple[str, str]], name: str, report: str) -> None:
    expected = [LABEL_RESOLVES.format(name=name), LABEL_WORKS.format(name=name)]
    found = [label for label in lines if label.startswith("the hook interpreter")]
    assert found == expected, f"the interpreter lines must name `{name}`; got {found}\n{report}"
    assert [_mark(lines=lines, label=label) for label in expected] == ["PASS", "PASS"], report


def _assert_no_failure(lines: Dict[str, Tuple[str, str]], report: str) -> None:
    """Every line of a self-test run passes or warns, and the run exits 0: today's checks hold on this host too."""
    failed = [label for label, (mark, _detail) in lines.items() if mark == "FAIL"]
    assert not failed and report.startswith("exit 0\n"), f"no self-test line may FAIL; got {failed}\n{report}"


class _WhichCallFinder(ast.NodeVisitor):
    """Every `shutil.which(...)` call of one module outside `hook_interpreter`, as `<file>:<line>:<col> in <scope>`."""

    def __init__(self, filename: str, tree: ast.AST) -> None:
        self.filename = filename
        self.module_names, self.function_names = _shutil_aliases(tree=tree)
        self.scope: List[str] = []
        self.found: List[str] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_scope(node=node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_scope(node=node)

    def visit_Call(self, node: ast.Call) -> None:
        if self._is_which(func=node.func) and RESOLVER not in self.scope:
            where = f"{self.filename}:{node.lineno}:{node.col_offset}"
            self.found.append(f"{where} in {'.'.join(self.scope) or '<module>'}")
        self.generic_visit(node)

    def _visit_scope(self, node: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def _is_which(self, func: ast.expr) -> bool:
        if isinstance(func, ast.Attribute):
            return func.attr == "which" and isinstance(func.value, ast.Name) and func.value.id in self.module_names
        return isinstance(func, ast.Name) and func.id in self.function_names


def _shutil_aliases(tree: ast.AST) -> Tuple[Set[str], Set[str]]:
    """The names `shutil` and `shutil.which` are bound to in one module."""
    modules = {"shutil"}
    functions: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules |= {alias.asname or alias.name for alias in node.names if alias.name == "shutil"}
        elif isinstance(node, ast.ImportFrom) and node.module == "shutil":
            functions |= {alias.asname or alias.name for alias in node.names if alias.name == "which"}
    return modules, functions


# ---------------------------------------------------------------------------------------------------------
# Gate discovery, the matcher, the launcher, the shared registration.
# ---------------------------------------------------------------------------------------------------------


def test_framework_gates_are_discovered_in_order() -> None:
    _present_in_order(
        "pre-tool-use",
        [
            "no-env-vars",
            "no-foreground-sleep",
            "spec-tdd-gate",
            "claim-before-worktree",
            "merge-steward",
            "issue-filing-gate",
            "archive-after-verdict",
        ],
    )
    _present_in_order("stop", ["spec-stop-gate", "no-idle-wait", "issue-loop-gate", "session-verdict"])
    _present_in_order("stop-failure", ["stop-failure-recorder"])
    _present_in_order("session-start", ["session-register", "scoped-temp-init", "continuous-work-reinject"])


def test_registration_matcher_is_the_union_of_the_gates_tools(tmp_path: Path) -> None:
    """A project gate on Write joins the PreToolUse matcher without a hand-edited block."""
    hooks_dir = _install(tmp_path)
    framework = hooks.tool_matcher("pre-tool-use", hooks_dir)
    assert framework is not None and set(framework.split("|")) == {
        "Bash",
        "shell",
        "execute_bash",
        "execute_cmd",
        "executeBash",
        "mcp__ccd_session_mgmt__archive_session",
    }, "the shell tools of both hosts, which the same gates serve, and the desktop app's archive tool"
    # Module names unique to this test: discover_gates imports by module name, and sys.modules keeps the first
    # module of a name for the whole pytest process, so two tests must not write different gates under one name.
    (hooks_dir / "gate_union_write.py").write_text(
        "import hooklib as lib\n"
        "HOOK = 'union-write'\nEVENT = 'pre-tool-use'\nORDER = 150\nTOOLS = {'Write', 'Edit'}\n"
        "def run(ctx):\n    return lib.allow()\n",
        encoding="utf-8",
    )
    matcher = hooks.tool_matcher("pre-tool-use", hooks_dir)
    assert matcher is not None and set(matcher.split("|")) >= {"Bash", "Write", "Edit"}
    (hooks_dir / "gate_union_any.py").write_text(
        "import hooklib as lib\nHOOK = 'union-any'\nEVENT = 'pre-tool-use'\nORDER = 160\n"
        "def run(ctx):\n    return lib.allow()\n",
        encoding="utf-8",
    )
    assert hooks.tool_matcher("pre-tool-use", hooks_dir) is None, "a gate without TOOLS judges every tool"
    assert hooks._is_project_gate(hooks_dir / "gate_union_write.py")
    assert not hooks._is_project_gate(hooks_dir / "gate_tdd.py")


def test_a_project_gate_joins_the_event_without_a_second_registration(tmp_path: Path) -> None:
    hooks_dir = _install(tmp_path)
    (hooks_dir / "gate_project_write.py").write_text(
        "import hooklib as lib\n"
        'HOOK = "project-write-gate"\n'
        'EVENT = "pre-tool-use"\n'
        "ORDER = 200\n"
        'TOOLS = {"Write", "Edit"}\n'
        "def run(ctx):\n"
        '    content = (ctx.payload.data.get("tool_input") or {}).get("content", "")\n'
        '    return lib.block("project-write-gate: no TODO markers") if "TODO" in content else lib.allow()\n',
        encoding="utf-8",
    )
    names = [g[0] for g in hooks.discover_gates("pre-tool-use", hooks_dir)]
    assert names[-1] == "project-write-gate" and len(names) == len(_framework("pre-tool-use")) + 1
    write_payload = json.dumps({"tool_name": "Write", "tool_input": {"file_path": "x.py", "content": "# TODO"}})
    decision = hooks.dispatch("pre-tool-use", write_payload, environ={}, cwd=tmp_path, hooks_dir=hooks_dir)
    assert decision.exit_code == 2 and "project-write-gate" in decision.stderr
    # The framework's shell gates do not see the Write call, and the project gate does not see a Bash call.
    bash_payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "echo TODO"}})
    assert hooks.dispatch("pre-tool-use", bash_payload, environ={}, cwd=tmp_path, hooks_dir=hooks_dir).exit_code == 0


def test_hooks_config_disables_a_gate_by_name(tmp_path: Path) -> None:
    hooks_dir = _install(tmp_path)
    (hooks_dir / hooks.CONFIG_FILENAME).write_text(json.dumps({"disabled_gates": ["spec-tdd-gate"]}), encoding="utf-8")
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit --no-verify -m x"}})
    assert hooks.dispatch("pre-tool-use", payload, environ={}, cwd=tmp_path, hooks_dir=hooks_dir).exit_code == 0
    (hooks_dir / hooks.CONFIG_FILENAME).unlink()
    assert hooks.dispatch("pre-tool-use", payload, environ={}, cwd=tmp_path, hooks_dir=hooks_dir).exit_code == 2


def test_a_broken_project_gate_does_not_take_the_framework_gates_down(tmp_path: Path) -> None:
    hooks_dir = _install(tmp_path)
    (hooks_dir / "gate_project_broken.py").write_text("this is not python\n", encoding="utf-8")
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit --no-verify -m x"}})
    decision = hooks.dispatch("pre-tool-use", payload, environ={}, cwd=tmp_path, hooks_dir=hooks_dir)
    assert decision.exit_code == 2 and "forbidden" in decision.stderr


def test_launcher_fails_open_without_a_dispatcher_and_decides_with_one(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push --no-verify"}})
    missing = _spawn("pre-tool-use", payload, empty)
    assert missing.returncode == 0, missing.stderr
    # UB-5: the per-host entry fails open the same way.
    per_host_args = [*hooks.INTERPRETER_FLAGS, "-c", hooks.LAUNCHER, "pre-tool-use", MARKER]
    missing_per_host = _spawn_args(args=per_host_args, payload=payload, project=empty)
    assert missing_per_host.returncode == 0, missing_per_host.stderr
    project = tmp_path / "project"
    _install(target=project)
    installed = _spawn("pre-tool-use", payload, project)
    assert installed.returncode == 2 and "forbidden" in installed.stderr


def test_registration_block_is_the_launcher_in_exec_form() -> None:
    block = json.loads(hooks.registration_block())
    for key in ("SessionStart", "PreToolUse", "Stop"):
        entry = block["hooks"][key][0]["hooks"][0]
        assert entry["command"] == "python"
        flags = len(hooks.INTERPRETER_FLAGS)
        assert entry["args"][:flags] == hooks.INTERPRETER_FLAGS and entry["args"][flags] == "-c"
        assert entry["args"][flags + 1] == hooks.LAUNCHER
    # A project gate without TOOLS judges every tool, and then the entry carries no matcher at all.
    matcher = block["hooks"]["PreToolUse"][0].get("matcher")
    assert matcher is None or "Bash" in matcher.split("|"), f"the shell tool must be matched; matcher was {matcher!r}"
    assert block["hooks"]["PreToolUse"][0]["hooks"][0]["args"][-1] == "pre-tool-use"
    assert "${" not in hooks.LAUNCHER and '"' not in hooks.LAUNCHER


def test_a_gate_written_after_a_discovery_is_discovered(tmp_path: Path) -> None:
    """The path finder caches a directory listing; discovery must drop that cache, or a gate written after the
    first discovery in a process is missed (the matcher test was flaky without it)."""
    hooks_dir = _install(tmp_path)
    before = [g[0] for g in hooks.discover_gates("pre-tool-use", hooks_dir)]
    (hooks_dir / "gate_late_arrival.py").write_text(
        "import hooklib as lib\nHOOK = 'late-arrival'\nEVENT = 'pre-tool-use'\nORDER = 170\nTOOLS = {'Bash'}\n"
        "def run(ctx):\n    return lib.allow()\n",
        encoding="utf-8",
    )
    after = [g[0] for g in hooks.discover_gates("pre-tool-use", hooks_dir)]
    assert "late-arrival" not in before and after[-1] == "late-arrival"


def _settings(project: Path, block: dict) -> None:
    (project / ".claude").mkdir(parents=True, exist_ok=True)
    (project / ".claude" / "settings.json").write_text(json.dumps(block, indent=2), encoding="utf-8")


def test_registration_check_compares_the_pasted_block(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    assert hooks.registration_check(project)[0] == 2, "no settings.json"
    _settings(project, {"permissions": {}, **json.loads(hooks.registration_block())})
    assert hooks.registration_check(project)[0] == 0, "the printed block, pasted"
    pasted = json.loads(hooks.registration_block())
    pasted["hooks"]["PreToolUse"][0]["matcher"] = "Bash"
    pasted["hooks"].setdefault("PostToolUse", []).append(
        {"matcher": "Edit", "hooks": [{"type": "command", "command": "npx prettier --write"}]}
    )
    _settings(project, pasted)
    code, report = hooks.registration_check(project)
    assert code == 1 and "PreToolUse: matcher is 'Bash'" in report
    assert "PostToolUse" not in report, "a project's own hook in the same file is not the framework's business"
    del pasted["hooks"]["Stop"]
    _settings(project, pasted)
    assert "Stop: no framework entry" in hooks.registration_check(project)[1]
    stale = json.loads(hooks.registration_block())
    stale["hooks"]["Notification"] = [stale["hooks"]["Stop"][0]]
    _settings(project, stale)
    assert "Notification: a framework entry" in hooks.registration_check(project)[1]


def test_registration_check_tolerates_the_projects_own_hooks(tmp_path: Path) -> None:
    """The setup prompt lets a project keep its own hooks beside the framework's (the "union"): an extra entry in
    a framework event and an event of its own are both fine, and the check passes."""
    project = tmp_path / "project"
    project.mkdir()
    block = json.loads(hooks.registration_block())
    own = {"type": "command", "command": "python", "args": ["scripts/project_guard.py"], "timeout": 10}
    block["hooks"]["PreToolUse"].append({"matcher": "Write|Edit", "hooks": [own]})
    block["hooks"]["Stop"].insert(0, {"hooks": [dict(own, args=["scripts/notify.py"])]})
    block["hooks"]["PostToolUse"] = [{"matcher": "Edit", "hooks": [dict(own, args=["scripts/fmt.py"])]}]
    _settings(project, block)
    code, report = hooks.registration_check(project)
    assert code == 0, report
    (project / ".claude" / "settings.json").write_text("{not json", encoding="utf-8")
    assert hooks.registration_check(project)[0] == 2


def test_registration_check_runs_from_the_command_line(tmp_path: Path, restricted_paths: RestrictedPaths) -> None:
    project = tmp_path / "project"
    _install(target=project)
    # The python-only PATH: the per-host half of --check asks the resolver, whose answer must not depend on the
    # PATH of the host that runs the suite.
    env = restricted_paths.get(names=PYTHON_ONLY).env(project=project)

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(project / ".claude" / "hooks" / "hooks.py"), "registration", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=60,
            check=False,
        )

    assert run("--check").returncode == 2, "nothing pasted yet"
    _settings(project, json.loads(run().stdout))  # the block THIS installation prints, pasted
    done = run("--check")
    assert done.returncode == 0, done.stdout + done.stderr


# ---------------------------------------------------------------------------------------------------------
# The per-host registration (issue #96).
# ---------------------------------------------------------------------------------------------------------


def test_only_the_resolver_looks_an_interpreter_up() -> None:
    """AC-3.1: no hook module looks an interpreter name up on PATH outside `hooklib.hook_interpreter`. `tests/` is
    left out (its spawn helper resolves the harness's `command` with `shutil.which`, and is not a hook)."""
    found: List[str] = []
    for path in sorted(HOOKS_DIR.glob("*.py")):
        if hooks._is_project_gate(path=path):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        finder = _WhichCallFinder(filename=path.name, tree=tree)
        finder.visit(tree)
        found += finder.found
    assert not found, f"only hooklib.hook_interpreter may look an interpreter up on PATH; found {found}"


def _assert_shared_entry(event: str, entries: List[Dict[str, Any]]) -> None:
    """UB-1, AC-3.3: one exec-form entry with today's launcher, flags, timeout and matcher."""
    assert len(entries) == 1, f"{event}: {entries}"
    entry = entries[0]
    assert entry.get(FIELD_MATCHER) == hooks.tool_matcher(event=event, hooks_dir=hooks.HERE), event
    assert len(entry[FIELD_HOOKS]) == 1, f"{event}: {entry}"
    hook = entry[FIELD_HOOKS][0]
    assert hook[FIELD_COMMAND] == hooks.SHARED_INTERPRETER, f"{event}: {hook}"
    assert hook[FIELD_ARGS] == [*hooks.INTERPRETER_FLAGS, "-c", hooks.LAUNCHER, event], f"{event}: {hook}"
    assert hook[FIELD_TIMEOUT] == hooks.REGISTRATION_TIMEOUTS[event], f"{event}: {hook}"


def test_the_per_host_block_differs_only_by_command_and_marker() -> None:
    """AC-2.1, AC-3.3, UB-1: the per-host block is the shared block with `command` = the host's interpreter and the
    marker appended to `args`; the shared block is today's."""
    assert hasattr(hooks, "SHARED_INTERPRETER"), "hooks.SHARED_INTERPRETER is not defined yet"
    assert hasattr(hooks, "PER_HOST_MARKER"), "hooks.PER_HOST_MARKER is not defined yet"
    assert hasattr(lib, "HOOK_INTERPRETERS"), "hooklib.HOOK_INTERPRETERS is not defined yet"
    _require_interpreter_keyword()
    assert hooks.PER_HOST_MARKER == MARKER
    assert hooks.SHARED_INTERPRETER == lib.HOOK_INTERPRETERS[0]
    assert hooks.registration_block(interpreter="python") == hooks.registration_block()
    shared = json.loads(hooks.registration_block())[FIELD_HOOKS]
    per_host = json.loads(hooks.registration_block(interpreter=PER_HOST_NAME))[FIELD_HOOKS]
    assert list(per_host) == list(shared), "the same events"
    for event in hooks.EVENTS:
        key = hooks.EVENT_KEYS[event]
        if key not in shared:
            continue
        _assert_shared_entry(event=event, entries=shared[key])
        assert per_host[key] == [_as_per_host(entry=shared[key][0], interpreter=PER_HOST_NAME)], key


def _local_settings_before(shared: Dict[str, Any]) -> Dict[str, Any]:
    """A local settings file a project already has: the `env` block `scoped-temp-init` writes, permissions, a
    project entry whose args name a `*hooks.py` script, a project hook whose args end with the marker but hold no
    launcher, an entry that is not an object, an entry whose `hooks` is not an array, and a pasted copy of the
    shared entry. None of them is a per-host hook, so `registration --local` keeps every one (AC-1.5)."""
    return {
        FIELD_ENV: dict(TEMP_ENV_BLOCK),
        FIELD_PERMISSIONS: {"allow": ["Bash(git status)"]},
        FIELD_HOOKS: {
            PRE_TOOL_USE: [
                {FIELD_MATCHER: "Write|Edit", FIELD_HOOKS: [dict(PROJECT_HOOK)]},
                {FIELD_MATCHER: "Bash", FIELD_HOOKS: [{**PROJECT_HOOK, FIELD_ARGS: ["scripts/own_gate.py", MARKER]}]},
                "an entry that is not an object",
                {FIELD_MATCHER: "Read", FIELD_HOOKS: "not an array"},
                copy.deepcopy(shared[PRE_TOOL_USE][0]),
            ]
        },
    }


def _assert_a_second_run_changes_nothing(
    project: Path, interpreter: Any, local: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    content = local.read_bytes()
    spy = _WriteSpy(real=lib.write_json_atomic)
    with monkeypatch.context() as patch:
        patch.setattr(lib, "write_json_atomic", spy)
        code, message = hooks.local_registration(project_dir=project, interpreter=interpreter)
    assert code == 0, message
    assert spy.calls == 0, f"a second run with the answer `{interpreter.name}` wrote the file again"
    assert local.read_bytes() == content, f"a second run with the answer `{interpreter.name}` changed the file"


def _check_writes_then_removes(project: Path, python3: Any, python: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    local = _local_file(project=project)
    shared = json.loads(hooks.registration_block())[FIELD_HOOKS]
    per_host = json.loads(hooks.registration_block(interpreter=PER_HOST_NAME))[FIELD_HOOKS]
    before = _local_settings_before(shared=shared)
    _write_json(path=local, data=before)

    code, message = hooks.local_registration(project_dir=project, interpreter=python3)
    assert code == 0, message
    assert PER_HOST_NAME in message and LOCAL_SETTINGS in message, message
    written = json.loads(local.read_text(encoding="utf-8"))
    expected = copy.deepcopy(before)
    for key, entries in per_host.items():
        expected[FIELD_HOOKS].setdefault(key, []).extend(copy.deepcopy(entries))
    assert written == expected, "AC-1.1/AC-1.5: one per-host entry per event appended, everything else as it was"
    assert list(written) == list(before), "the other keys keep their place"
    ok, report = hooks.per_host_check(project_dir=project, interpreter=python3)
    assert ok, f"AC-1.4: the project's own hooks and malformed entries are not per-host hooks: {report}"
    _assert_a_second_run_changes_nothing(project=project, interpreter=python3, local=local, monkeypatch=monkeypatch)

    # A project hook added to a per-host entry survives the removal of the per-host hook beside it.
    added = {**PROJECT_HOOK, FIELD_ARGS: ["scripts/after_the_gate.py"]}
    assert _is_per_host_hook(hook=written[FIELD_HOOKS][PRE_TOOL_USE][-1][FIELD_HOOKS][0]), written
    written[FIELD_HOOKS][PRE_TOOL_USE][-1][FIELD_HOOKS].append(added)
    _write_json(path=local, data=written)
    code, message = hooks.local_registration(project_dir=project, interpreter=python)
    assert code == 0, message
    kept = copy.deepcopy(before)
    kept[FIELD_HOOKS][PRE_TOOL_USE].append({**per_host[PRE_TOOL_USE][0], FIELD_HOOKS: [added]})
    assert json.loads(local.read_text(encoding="utf-8")) == kept, "AC-2.2: only the per-host hooks are removed"
    _assert_a_second_run_changes_nothing(project=project, interpreter=python, local=local, monkeypatch=monkeypatch)


def _check_rejections(project: Path, answers: Tuple[Any, ...]) -> None:
    local = _local_file(project=project)
    local.parent.mkdir(parents=True, exist_ok=True)
    for kind, text in REJECTED_LOCAL_SETTINGS.items():
        content = text.encode("utf-8")
        local.write_bytes(content)
        for answer in answers:
            code, message = hooks.local_registration(project_dir=project, interpreter=answer)
            assert code == 2 and LOCAL_SETTINGS in message, f"{kind} ({answer.name}): exit {code}: {message}"
            assert local.read_bytes() == content, f"{kind} ({answer.name}): the rejected file was changed"


def _check_emptied_hooks_object_is_dropped(project: Path, python3: Any, python: Any) -> None:
    """A file that held no hooks before `registration --local` holds none after the per-host hooks are removed: the
    emptied event arrays and `hooks` object go too, and the other keys stay as they were."""
    local = _local_file(project=project)
    before = {FIELD_ENV: dict(TEMP_ENV_BLOCK)}
    _write_json(path=local, data=before)
    for answer in (python3, python):
        code, message = hooks.local_registration(project_dir=project, interpreter=answer)
        assert code == 0, f"{answer.name}: {message}"
    assert json.loads(local.read_text(encoding="utf-8")) == before, "D3: an emptied `hooks` object is dropped"


def _check_failed_write(project: Path, python3: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    local = _local_file(project=project)
    _write_json(path=local, data={FIELD_ENV: dict(TEMP_ENV_BLOCK)})
    content = local.read_bytes()
    with monkeypatch.context() as patch:
        patch.setattr(lib, "write_json_atomic", _refuse_write)
        code, message = hooks.local_registration(project_dir=project, interpreter=python3)
    assert code == 2 and LOCAL_SETTINGS in message, f"a failed write: exit {code}: {message}"
    assert local.read_bytes() == content, "a failed write leaves the file as it was"


def _check_resolver_error(project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    error = lib.HookInterpreterNotFoundError(message=NOT_FOUND, details={SHARED_NAME: None, PER_HOST_NAME: None})
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _raising(error=error))
    code, out, err = _main(argv=LOCAL_ARGV, capsys=capsys)
    assert code == 2, f"a resolver error: exit {code}: {out}{err}"
    assert list(project.iterdir()) == [], "a resolver error writes nothing"


def test_local_registration_writes_removes_and_preserves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-1.1, AC-1.5, AC-2.2, AC-3.2: `registration --local` with a fixed answer."""
    assert hasattr(hooks, "local_registration"), "hooks.local_registration is not defined yet"
    assert hasattr(lib, "HookInterpreter"), "hooklib.HookInterpreter is not defined yet"
    assert hasattr(lib, "HookInterpreterNotFoundError"), "hooklib.HookInterpreterNotFoundError is not defined yet"
    assert hasattr(lib, RESOLVER), "hooklib.hook_interpreter is not defined yet"
    _require_interpreter_keyword()
    python3 = lib.HookInterpreter(name=PER_HOST_NAME, path=PYTHON3_PATH)
    python = lib.HookInterpreter(name=SHARED_NAME, path=PYTHON_PATH)
    _check_writes_then_removes(
        project=_project(path=tmp_path / "written"), python3=python3, python=python, monkeypatch=monkeypatch
    )
    absent = _project(path=tmp_path / "absent")
    code, message = hooks.local_registration(project_dir=absent, interpreter=python)
    assert code == 0, message
    assert not _local_file(project=absent).exists(), "AC-2.2: a shared host without a local settings file gets none"
    _check_rejections(project=_project(path=tmp_path / "rejected"), answers=(python3, python))
    _check_emptied_hooks_object_is_dropped(project=_project(path=tmp_path / "emptied"), python3=python3, python=python)
    _check_failed_write(project=_project(path=tmp_path / "unwritable"), python3=python3, monkeypatch=monkeypatch)
    _check_resolver_error(project=_project(path=tmp_path / "unresolved"), monkeypatch=monkeypatch, capsys=capsys)


def _check_per_host_drift(project: Path, python3: Any, python: Any) -> None:
    local = _local_file(project=project)
    ok, report = hooks.per_host_check(project_dir=project, interpreter=python3)
    assert not ok and REMEDY.format(name=PER_HOST_NAME) in report and LOCAL_SETTINGS in report, f"missing: {report}"
    ok, report = hooks.per_host_check(project_dir=project, interpreter=python)
    assert ok, f"a shared host without per-host entries: {report}"
    code, message = hooks.local_registration(project_dir=project, interpreter=python3)
    assert code == 0, message
    ok, report = hooks.per_host_check(project_dir=project, interpreter=python3)
    assert ok, f"equal: {report}"
    ok, report = hooks.per_host_check(project_dir=project, interpreter=python)
    assert not ok and REMEDY.format(name=SHARED_NAME) in report, f"present on a shared host: {report}"
    data = json.loads(local.read_text(encoding="utf-8"))
    duplicated = copy.deepcopy(data)
    duplicated[FIELD_HOOKS][PRE_TOOL_USE].append(copy.deepcopy(duplicated[FIELD_HOOKS][PRE_TOOL_USE][-1]))
    _write_json(path=local, data=duplicated)
    ok, report = hooks.per_host_check(project_dir=project, interpreter=python3)
    assert not ok and REMEDY.format(name=PER_HOST_NAME) in report, f"duplicated: {report}"
    _write_json(path=local, data=data)
    stale = _per_host_hooks(settings=data, key=PRE_TOOL_USE)
    assert stale, data
    stale[0][FIELD_TIMEOUT] = 1
    _write_json(path=local, data=data)
    ok, report = hooks.per_host_check(project_dir=project, interpreter=python3)
    assert not ok and REMEDY.format(name=PER_HOST_NAME) in report, f"stale: {report}"


def _check_the_check_command(
    project: Path, python3: Any, python: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    _settings(project=project, block=json.loads(hooks.registration_block()))
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=python3))
    code, out, err = _main(argv=CHECK_ARGV, capsys=capsys)
    assert code == 1 and "registration --local" in out + err, f"python3, no per-host entries: exit {code}: {out}{err}"
    written, message = hooks.local_registration(project_dir=project, interpreter=python3)
    assert written == 0, message
    code, out, err = _main(argv=CHECK_ARGV, capsys=capsys)
    assert code == 0, f"python3, per-host entries written: exit {code}: {out}{err}"
    assert hooks.registration_check(project_dir=project)[0] == 0, "UB-2: registration_check judges the shared file"
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=python))
    code, out, err = _main(argv=CHECK_ARGV, capsys=capsys)
    assert code == 1 and "registration --local" in out + err, (
        f"python, per-host entries present: exit {code}: {out}{err}"
    )
    error = lib.HookInterpreterNotFoundError(message=NOT_FOUND, details={SHARED_NAME: None, PER_HOST_NAME: None})
    monkeypatch.setattr(hooks.lib, RESOLVER, _raising(error=error))
    code, out, err = _main(argv=CHECK_ARGV, capsys=capsys)
    assert code == 1 and NOT_FOUND in out + err, f"D5: a resolver error fails --check: exit {code}: {out}{err}"


def _check_unreadable_files_fail(project: Path, answers: Tuple[Any, ...]) -> None:
    """AC-1.4: a local settings file `registration --local` refuses cannot pass the per-host check either."""
    local = _local_file(project=project)
    local.parent.mkdir(parents=True, exist_ok=True)
    for kind, text in REJECTED_LOCAL_SETTINGS.items():
        local.write_bytes(text.encode("utf-8"))
        for answer in answers:
            ok, report = hooks.per_host_check(project_dir=project, interpreter=answer)
            assert not ok and LOCAL_SETTINGS in report, f"{kind} ({answer.name}): {report}"


def test_registration_check_reports_per_host_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-1.4, UB-2: `per_host_check` on missing, stale and equal entries; `registration --check` adds it."""
    assert hasattr(hooks, "per_host_check"), "hooks.per_host_check is not defined yet"
    assert hasattr(hooks, "local_registration"), "hooks.local_registration is not defined yet"
    assert hasattr(lib, "HookInterpreter"), "hooklib.HookInterpreter is not defined yet"
    assert hasattr(lib, RESOLVER), "hooklib.hook_interpreter is not defined yet"
    python3 = lib.HookInterpreter(name=PER_HOST_NAME, path=PYTHON3_PATH)
    python = lib.HookInterpreter(name=SHARED_NAME, path=PYTHON_PATH)
    _check_per_host_drift(project=_project(path=tmp_path / "judged"), python3=python3, python=python)
    _check_unreadable_files_fail(project=_project(path=tmp_path / "unreadable"), answers=(python3, python))
    _check_the_check_command(
        project=_project(path=tmp_path / "checked"),
        python3=python3,
        python=python,
        monkeypatch=monkeypatch,
        capsys=capsys,
    )


def test_a_host_without_an_interpreter_is_reported(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-3.2: the self-test's first interpreter line FAILs with today's remedy; `hooks.py interpreter` exits 2."""
    assert hasattr(lib, "HookInterpreterNotFoundError"), "hooklib.HookInterpreterNotFoundError is not defined yet"
    assert hasattr(lib, "HookInterpreter"), "hooklib.HookInterpreter is not defined yet"
    assert hasattr(lib, RESOLVER), "hooklib.hook_interpreter is not defined yet"
    label = LABEL_RESOLVES.format(name=NO_INTERPRETER)
    cases: Tuple[Tuple[Dict[str, Optional[str]], Tuple[str, ...], Tuple[str, ...]], ...] = (
        ({SHARED_NAME: STORE_ALIAS, PER_HOST_NAME: None}, STORE_ALIAS_REMEDY, ()),
        ({SHARED_NAME: None, PER_HOST_NAME: None}, (NO_PYTHON,), STORE_ALIAS_REMEDY),
    )
    for details, present, absent in cases:
        error = lib.HookInterpreterNotFoundError(message=NOT_FOUND, details=details)
        monkeypatch.setattr(hooks.lib, RESOLVER, _raising(error=error))
        results: List[Tuple[str, bool, str]] = []
        hooks._selftest_checks(results=results)
        lines = {line[0]: line for line in results}
        assert label in lines, f"no `{label}` line in {[line[0] for line in results]}"
        _label, ok, detail = lines[label]
        assert ok is False, f"{details}: {detail}"
        assert all(text in detail for text in present), f"{details}: {detail}"
        assert not any(text in detail for text in absent), f"{details}: {detail}"
    code, out, err = _main(argv=INTERPRETER_ARGV, capsys=capsys)
    assert code == 2 and NOT_FOUND in err, f"no interpreter: exit {code}: {out}{err}"
    answer = lib.HookInterpreter(name=PER_HOST_NAME, path=PYTHON3_PATH)
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=answer))
    code, out, err = _main(argv=INTERPRETER_ARGV, capsys=capsys)
    assert code == 0 and out.strip() == f"{PER_HOST_NAME} {PYTHON3_PATH}", f"a fixed answer: exit {code}: {out}{err}"


def test_without_the_library_the_per_host_commands_refuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-3.5: without the library `registration --local` and `interpreter` exit 2 naming the library error, and
    `--check` keeps the shared file's code and says the per-host half was not checked."""
    project = _project(path=tmp_path / "project")
    local = project / ".claude" / LOCAL_SETTINGS
    monkeypatch.setattr(hooks, "lib", None)
    monkeypatch.setattr(hooks, "LIB_ERROR", LIB_ERROR_TEXT)
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    for argv in (LOCAL_ARGV, INTERPRETER_ARGV):
        code, out, err = _main(argv=argv, capsys=capsys)
        assert code == 2 and LIB_ERROR_TEXT in out + err, f"{' '.join(argv)}: exit {code}: {out}{err}"
        assert not local.exists(), f"{' '.join(argv)} wrote {local}"
    _settings(project=project, block=json.loads(hooks.registration_block()))
    code, out, err = _main(argv=CHECK_ARGV, capsys=capsys)
    assert code == 0 and "per-host" in out + err and "not checked" in out + err, f"--check: exit {code}: {out}{err}"
    assert not local.exists(), f"--check wrote {local}"


# ---------------------------------------------------------------------------------------------------------
# The per-host registration, started as the harness starts it (subprocess).
# ---------------------------------------------------------------------------------------------------------


def test_a_python3_only_path_starts_the_per_host_entry(tmp_path: Path, restricted_paths: RestrictedPaths) -> None:
    """AC-1.2, AC-5.1: `registration --local` run with the PATH's `python3` writes an entry that blocks."""
    path = restricted_paths.get(names=PYTHON3_ONLY)
    project = tmp_path / "project"
    _install(target=project)
    shared_hook = json.loads(hooks.registration_block())[FIELD_HOOKS][PRE_TOOL_USE][0][FIELD_HOOKS][0]
    assert path.which(command=shared_hook[FIELD_COMMAND]) is None, "the shared entry's command must not resolve"
    written = _run_hooks_py(path=path, command=PER_HOST_NAME, project=project, args=LOCAL_ARGV[1:])
    assert written.returncode == 0, written.stdout + written.stderr
    local = project / ".claude" / LOCAL_SETTINGS
    assert local.is_file(), f"`registration --local` wrote no {local}: {written.stdout}{written.stderr}"
    per_host = _per_host_hooks(settings=json.loads(local.read_text(encoding="utf-8")), key=PRE_TOOL_USE)
    assert len(per_host) == 1 and per_host[0][FIELD_COMMAND] == PER_HOST_NAME, per_host
    blocked = _spawn_entry(hook=per_host[0], payload=BYPASS_PAYLOAD, project=project, path=path)
    assert blocked.returncode == 2 and "forbidden" in blocked.stderr, f"exit {blocked.returncode}: {blocked.stderr}"


def test_a_python_only_path_starts_the_shared_entry(tmp_path: Path, restricted_paths: RestrictedPaths) -> None:
    """AC-5.2: on a python-only PATH the shared entry blocks the same command."""
    path = restricted_paths.get(names=PYTHON_ONLY)
    project = tmp_path / "project"
    _install(target=project)
    assert path.which(command=PER_HOST_NAME) is None, "a python-only PATH"
    shared = json.loads(hooks.registration_block())[FIELD_HOOKS][PRE_TOOL_USE][0][FIELD_HOOKS][0]
    blocked = _spawn_entry(hook=shared, payload=BYPASS_PAYLOAD, project=project, path=path)
    assert blocked.returncode == 2 and "forbidden" in blocked.stderr, f"exit {blocked.returncode}: {blocked.stderr}"


def test_a_per_host_entry_steps_aside_on_a_both_path(tmp_path: Path, restricted_paths: RestrictedPaths) -> None:
    """AC-2.3, AC-5.2: where `python` resolves, a per-host entry exits 0 with no output and writes no file."""
    path = restricted_paths.get(names=BOTH)
    project = tmp_path / "project"
    _install(target=project)
    path.executable(command=SHARED_NAME)
    _require_interpreter_keyword()
    per_host = json.loads(hooks.registration_block(interpreter=PER_HOST_NAME))[FIELD_HOOKS][PRE_TOOL_USE][0]
    before = _file_list(project=project)
    stepped = _spawn_entry(hook=per_host[FIELD_HOOKS][0], payload=BYPASS_PAYLOAD, project=project, path=path)
    assert (stepped.returncode, stepped.stdout, stepped.stderr) == (0, "", ""), (
        f"exit {stepped.returncode}: {stepped.stdout}{stepped.stderr}"
    )
    assert _file_list(project=project) == before, "a per-host entry that steps aside writes no file"


def test_the_selftest_judges_the_per_host_record(tmp_path: Path, restricted_paths: RestrictedPaths) -> None:
    """AC-1.3, AC-2.4: `hooks.py selftest` run by the scratch interpreter names it, exercises the entry that runs on
    this host, and judges the per-host record."""
    python3_only = restricted_paths.get(names=PYTHON3_ONLY)
    project = tmp_path / "python3-host"
    _install(target=project)
    lines, report = _selftest(path=python3_only, command=PER_HOST_NAME, project=project)
    _assert_interpreter_lines(lines=lines, name=PER_HOST_NAME, report=report)
    assert _mark(lines=lines, label=LABEL_BLOCKS) == "PASS", report
    mark, detail = lines.get(LABEL_STARTS, (ABSENT, ""))
    assert mark == "FAIL" and "registration --local" in detail, report
    written = _run_hooks_py(path=python3_only, command=PER_HOST_NAME, project=project, args=LOCAL_ARGV[1:])
    assert written.returncode == 0, written.stdout + written.stderr
    lines, report = _selftest(path=python3_only, command=PER_HOST_NAME, project=project)
    assert _mark(lines=lines, label=LABEL_STARTS) == "PASS", report
    _assert_no_failure(lines=lines, report=report)

    shared_host = tmp_path / "python-host"
    _install(target=shared_host)
    lines, report = _selftest(path=restricted_paths.get(names=PYTHON_ONLY), command=SHARED_NAME, project=shared_host)
    _assert_interpreter_lines(lines=lines, name=SHARED_NAME, report=report)
    assert _mark(lines=lines, label=LABEL_BLOCKS) == "PASS", report
    assert _mark(lines=lines, label=LABEL_STARTS) == "PASS", report
    _assert_no_failure(lines=lines, report=report)
