"""The dispatcher's own contract: gate discovery, a project's gate, the disable switch, the per-gate tool
matcher, the launcher, and the registration block. These are the properties two project runs asked for after
the first install (a fixed gate list, no way to switch a gate off, every non-shell tool allowed before any gate
ran, a missing dispatcher read as a block).

The per-host registration (issue #96): the shared block names `python`; a host whose PATH has `python3` but no
`python` records its own entries, naming `python3` and ending with the per-host marker, in the local settings file,
and a per-host entry steps aside on a host that has `python`. The subprocess cases start an entry as the harness
starts an exec-form entry — its `command` resolved on a restricted PATH that holds exactly the interpreter names the
case needs, spawned with its `args` and the payload on stdin.

The no-commit registration (issue #181): `registration --local --no-commit` records every entry in the local settings
file, each naming the hook interpreter and ending with the no-commit marker, and `registration --check` and the
self-test judge that file wherever `.claude/settings.json` holds no framework entry. A name the issue adds to hooks.py
is read only after an `assert hasattr(...)` naming it, and a new keyword only after an assertion on the signature, so
before the implementation lands each new case fails on an assertion, never on an import or attribute error.

The framework root (issue #182, design D6): a checkout whose git common directory holds a root record naming a usable
root that holds no dispatcher starts nothing, whatever the checkout holds; a registration written with the previous
launcher text still counts as the framework's entry, `registration --local` in either form replaces it, `--check`
names it, and it still starts the project's own dispatcher. `hooks.PREVIOUS_LAUNCHERS` is read only after an
`assert hasattr(...)` naming it."""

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
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple, Union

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
POST_TOOL_USE = "PostToolUse"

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

#: The no-commit marker as the design fixes it (issue #181, D1); the record test asserts `hooks.NO_COMMIT_MARKER`
#: equals it. The helpers the unchanged rows share use this literal, never the attribute.
NO_COMMIT = "--no-commit"
NO_COMMIT_REGISTRATION = "registration --local --no-commit"
NO_COMMIT_ARGV = ("hooks.py", "registration", "--local", NO_COMMIT)
NO_COMMIT_USAGE = (
    "python .claude/hooks/hooks.py registration --local --no-commit  # record every entry (settings.local.json)"
)
#: The command every local report names (AC-4.1); with no interpreter known it names the placeholder (design D3).
NO_COMMIT_REMEDY = "{name} .claude/hooks/hooks.py registration --local --no-commit"
UNKNOWN_INTERPRETER = "<hook interpreter>"
#: `_doubled_half`'s own remedy (AC-3.2): the words of the both-files report before the path of settings.json.
DOUBLED_REMEDY = "remove the framework entries from"
#: The line on a launcher hook pasted beside the full form names removing it from the local file by hand (AC-3.1).
BY_HAND = "by hand"
OLDER_FORM = "an older command form"
SHARED_SETTINGS = "settings.json"
LABEL_REGISTRATION = "settings.json registers exactly what `hooks.py registration` prints"
#: The scratch repository's git, as `test_hook_interpreter` runs it: a fixed identity, no signing.
GIT_OPTIONS = ("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false")
GIT_STATUS = ("status", "--porcelain", "--untracked-files=no")

#: The root record (issue #182, design D1): its file name in the git common directory and its one member.
ROOT_RECORD = "framework-root.json"
ROOT_MEMBER = "root"
#: The launcher text every registration written before issue #182 holds, verbatim (design D6, UB-3).
PREVIOUS_LAUNCHER = (
    "import os,sys,runpy;"
    "p=os.path.join(os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd(),'.claude','hooks','hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"
)
#: The `launch` field `--check` reports for a framework entry holding a previous launcher (design D6).
PREVIOUS_LAUNCH = "launch is 'a previous launcher'; registration prints 'the launcher'"
#: A stub dispatcher: it writes its own path to standard output, so a launcher spawn shows which dispatcher ran.
STUB_DISPATCHER = "import sys\nsys.stdout.write(__file__ + '\\n')\n"
#: The events whose entries the in-process previous-launcher row builds.
LAUNCHED_EVENTS = ("session-start", "pre-tool-use", "stop")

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
#: What a file the tests place holds: None leaves it absent, a str is written as it is, anything else as JSON.
FileContent = Union[None, str, Dict[str, Any]]
#: A `.claude/settings.json` that holds no framework entry (design D3): absent, a project's own hook, and a hook
#: whose script name ends with `hooks.py` but is not the dispatcher.
SHARED_FILES_WITHOUT_FRAMEWORK: Dict[str, FileContent] = {
    "absent": None,
    "project-guard": {
        FIELD_HOOKS: {
            PRE_TOOL_USE: [
                {FIELD_MATCHER: "Write|Edit", FIELD_HOOKS: [{**PROJECT_HOOK, FIELD_ARGS: ["scripts/project_guard.py"]}]}
            ]
        }
    },
    "format-hooks": {
        FIELD_HOOKS: {
            POST_TOOL_USE: [
                {
                    FIELD_MATCHER: "Edit",
                    FIELD_HOOKS: [{FIELD_TYPE: "command", FIELD_COMMAND: "python .claude/hooks/format_hooks.py"}],
                }
            ]
        }
    },
}
#: A `.claude/settings.json` that does not parse as an object: judged as today (UB-1).
BROKEN_SHARED_FILES = {"unreadable": "{not json", "a-list": "[]"}
#: An older dispatcher-path PreToolUse hook, in both spellings of UB-1: the path in `command`, and in `args` with `\`.
OLDER_DISPATCHER_HOOKS = {
    "command": {FIELD_TYPE: "command", FIELD_COMMAND: "python .claude/hooks/hooks.py pre-tool-use", FIELD_TIMEOUT: 60},
    "args": {
        FIELD_TYPE: "command",
        FIELD_COMMAND: SHARED_NAME,
        FIELD_ARGS: [".claude\\hooks\\hooks.py", "pre-tool-use"],
        FIELD_TIMEOUT: 60,
    },
}


def _install(target: Path, stub: bool = False) -> Path:
    """The FRAMEWORK's hooks in a scratch project. A project's own gates (ORDER outside 10..90) stay out, so these
    tests judge the framework alone in a project that has gates of its own (one project measured this file
    failing on the first project gate it added). With `stub`, only a stub `hooks.py` that writes its own path."""
    hooks_dir = target / ".claude" / "hooks"
    hooks_dir.mkdir(parents=True)
    if stub:
        (hooks_dir / "hooks.py").write_text(data=STUB_DISPATCHER, encoding="utf-8")
        return hooks_dir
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


def _spawn(event: str, payload: str, project: Path, launcher: Optional[str] = None) -> subprocess.CompletedProcess:
    """The registered launch of `event` in `project`: `launcher` is the program text, `hooks.LAUNCHER` when None."""
    program = hooks.LAUNCHER if launcher is None else launcher
    return _spawn_args(args=[*hooks.INTERPRETER_FLAGS, "-c", program, event], payload=payload, project=project)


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


def _as_no_commit(entry: Dict[str, Any], interpreter: str) -> Dict[str, Any]:
    """A shared entry as the no-commit block must print it: `command` the interpreter, `--no-commit` appended."""
    expected = copy.deepcopy(entry)
    for hook in expected[FIELD_HOOKS]:
        hook[FIELD_COMMAND] = interpreter
        hook[FIELD_ARGS] = [*hook[FIELD_ARGS], NO_COMMIT]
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
            "framework-paths",
        ],
    )
    _present_in_order("stop", ["spec-stop-gate", "no-idle-wait", "issue-loop-gate", "session-verdict"])
    _present_in_order("stop-failure", ["stop-failure-recorder"])
    _present_in_order("session-start", ["session-register", "scoped-temp-init", "continuous-work-reinject"])


def test_the_git_hooks_gate_runs_after_the_work_contract_is_reinjected() -> None:
    """The session-start gate that points `core.hooksPath` at the tracked `.githooks` is a framework gate, and it
    runs after the re-injection of the work contract: it shares no state with the gates before it."""
    _present_in_order(
        "session-start", ["session-register", "scoped-temp-init", "continuous-work-reinject", "git-hooks-path"]
    )


def test_registration_matcher_is_the_union_of_the_gates_tools(tmp_path: Path) -> None:
    """A project gate on WebFetch, a tool no framework gate names, joins the PreToolUse matcher without a
    hand-edited block."""
    hooks_dir = _install(tmp_path)
    framework = hooks.tool_matcher("pre-tool-use", hooks_dir)
    assert framework is not None and set(framework.split("|")) == {
        "Bash",
        "shell",
        "execute_bash",
        "execute_cmd",
        "executeBash",
        "mcp__ccd_session_mgmt__archive_session",
        "Edit",
        "MultiEdit",
        "NotebookEdit",
        "Write",
        "fs_write",
        "write",
    }, (
        "the shell tools of both hosts, which the same gates serve, the desktop app's archive tool, and the write "
        "tools of both hosts, which the framework-paths gate judges"
    )
    # Module names unique to this test: discover_gates imports by module name, and sys.modules keeps the first
    # module of a name for the whole pytest process, so two tests must not write different gates under one name.
    (hooks_dir / "gate_union_fetch.py").write_text(
        "import hooklib as lib\n"
        "HOOK = 'union-fetch'\nEVENT = 'pre-tool-use'\nORDER = 150\nTOOLS = {'WebFetch'}\n"
        "def run(ctx):\n    return lib.allow()\n",
        encoding="utf-8",
    )
    matcher = hooks.tool_matcher("pre-tool-use", hooks_dir)
    assert matcher is not None and set(matcher.split("|")) >= {"Bash", "WebFetch"}
    (hooks_dir / "gate_union_any.py").write_text(
        "import hooklib as lib\nHOOK = 'union-any'\nEVENT = 'pre-tool-use'\nORDER = 160\n"
        "def run(ctx):\n    return lib.allow()\n",
        encoding="utf-8",
    )
    assert hooks.tool_matcher("pre-tool-use", hooks_dir) is None, "a gate without TOOLS judges every tool"
    assert hooks._is_project_gate(hooks_dir / "gate_union_fetch.py")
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
    assert "\\" not in hooks.LAUNCHER, f"the launcher holds no backslash (design D6): {hooks.LAUNCHER!r}"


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
    project entry whose args name a `*hooks.py` script, a project hook whose args end with the per-host marker and
    one whose args end with `--no-commit`, neither holding the launcher, an entry that is not an object, an entry
    whose `hooks` is not an array, and a pasted copy of the shared entry. None of them is a per-host or a no-commit
    hook, so either form of `registration --local` keeps every one (AC-1.5, issue #181 UB-2)."""
    return {
        FIELD_ENV: dict(TEMP_ENV_BLOCK),
        FIELD_PERMISSIONS: {"allow": ["Bash(git status)"]},
        FIELD_HOOKS: {
            PRE_TOOL_USE: [
                {FIELD_MATCHER: "Write|Edit", FIELD_HOOKS: [dict(PROJECT_HOOK)]},
                {FIELD_MATCHER: "Bash", FIELD_HOOKS: [{**PROJECT_HOOK, FIELD_ARGS: ["scripts/own_gate.py", MARKER]}]},
                {
                    FIELD_MATCHER: "Bash",
                    FIELD_HOOKS: [{**PROJECT_HOOK, FIELD_ARGS: ["scripts/own_check.py", "--no-commit"]}],
                },
                "an entry that is not an object",
                {FIELD_MATCHER: "Read", FIELD_HOOKS: "not an array"},
                copy.deepcopy(shared[PRE_TOOL_USE][0]),
            ]
        },
    }


def _record(project: Path, interpreter: Any, full: bool) -> Tuple[int, str]:
    """`registration --local`, or with `full` its `--no-commit` form. The new keyword is passed only when asked for,
    so the rows of issue #96 call today's signature."""
    if full:
        return hooks.local_registration(project_dir=project, interpreter=interpreter, full=True)
    return hooks.local_registration(project_dir=project, interpreter=interpreter)


def _assert_a_second_run_changes_nothing(
    project: Path, interpreter: Any, local: Path, monkeypatch: pytest.MonkeyPatch, full: bool = False
) -> None:
    content = local.read_bytes()
    spy = _WriteSpy(real=lib.write_json_atomic)
    with monkeypatch.context() as patch:
        patch.setattr(lib, "write_json_atomic", spy)
        code, message = _record(project=project, interpreter=interpreter, full=full)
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


def _check_rejections(project: Path, answers: Tuple[Any, ...], full: bool = False) -> None:
    local = _local_file(project=project)
    local.parent.mkdir(parents=True, exist_ok=True)
    for kind, text in REJECTED_LOCAL_SETTINGS.items():
        content = text.encode("utf-8")
        local.write_bytes(content)
        for answer in answers:
            code, message = _record(project=project, interpreter=answer, full=full)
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
# The no-commit registration (issue #181), in process: the full local form, its judgement, the self-test lines.
# ---------------------------------------------------------------------------------------------------------


def _require_no_commit_names() -> None:
    assert hasattr(hooks, "NO_COMMIT_MARKER"), "hooks.NO_COMMIT_MARKER is not defined yet"
    assert hasattr(hooks, "NO_COMMIT_REGISTRATION"), "hooks.NO_COMMIT_REGISTRATION is not defined yet"


def _require_no_commit_keyword() -> None:
    parameters = inspect.signature(hooks.registration_block).parameters
    assert "no_commit" in parameters, f"registration_block takes no `no_commit` keyword yet: {list(parameters)}"


def _require_full_keyword() -> None:
    parameters = inspect.signature(hooks.local_registration).parameters
    assert "full" in parameters, f"local_registration takes no `full` keyword yet: {list(parameters)}"


def _require_registration_verdict() -> None:
    assert hasattr(hooks, "registration_verdict"), "hooks.registration_verdict is not defined yet"


def _require_local_registration_check() -> None:
    assert hasattr(hooks, "local_registration_check"), "hooks.local_registration_check is not defined yet"


def _answers() -> Tuple[Any, Any]:
    """The two fixed resolver answers, `python3` and `python`."""
    return (
        lib.HookInterpreter(name=PER_HOST_NAME, path=PYTHON3_PATH),
        lib.HookInterpreter(name=SHARED_NAME, path=PYTHON_PATH),
    )


def _shared_hooks() -> Dict[str, List[Dict[str, Any]]]:
    return json.loads(hooks.registration_block())[FIELD_HOOKS]


def _full_block(name: str) -> Dict[str, List[Dict[str, Any]]]:
    """The `hooks` object of the full local registration for the hook interpreter `name`, derived from the shared
    block: one entry per event, `command` that name and `--no-commit` appended to `args`."""
    return {key: [_as_no_commit(entry=entries[0], interpreter=name)] for key, entries in _shared_hooks().items()}


def _appended(settings: Dict[str, Any], block: Dict[str, List[Any]]) -> Dict[str, Any]:
    """`settings` with each event's entries of `block` appended, everything else as it was."""
    result = copy.deepcopy(settings)
    if not block:
        return result
    hooks_object = result.setdefault(FIELD_HOOKS, {})
    for key, entries in block.items():
        hooks_object.setdefault(key, []).extend(copy.deepcopy(entries))
    return result


def _own_local_settings() -> Dict[str, Any]:
    """`_local_settings_before` without its pasted copy of the shared entry: the project's own items, no launcher."""
    shared = _shared_hooks()
    own = _local_settings_before(shared=shared)
    pasted = shared[PRE_TOOL_USE][0]
    own[FIELD_HOOKS][PRE_TOOL_USE] = [entry for entry in own[FIELD_HOOKS][PRE_TOOL_USE] if entry != pasted]
    return own


def _place(path: Path, content: FileContent) -> None:
    """Leave `path` absent (None), holding `content` as it is (a str), or holding it as indented JSON."""
    if content is None:
        path.unlink(missing_ok=True)
    elif isinstance(content, str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data=content, encoding="utf-8")
    else:
        _write_json(path=path, data=content)


def _older_entry_settings(hook: Dict[str, Any]) -> Dict[str, Any]:
    return {FIELD_HOOKS: {PRE_TOOL_USE: [{FIELD_MATCHER: "Bash", FIELD_HOOKS: [dict(hook)]}]}}


def _check_verdict(project: Path, capsys: pytest.CaptureFixture) -> Tuple[int, str]:
    """`registration --check` through `main`, which prints exactly what `registration_verdict` returns: the report
    on stdout for exit 0, on stderr otherwise. -> (exit, everything printed)."""
    code, out, err = _main(argv=CHECK_ARGV, capsys=capsys)
    verdict = hooks.registration_verdict(project_dir=project)
    printed = out if code == 0 else err
    assert (code, printed) == verdict, f"--check prints its verdict {verdict}; exit {code}: {out}{err}"
    return code, out + err


# --- recording: `registration --local --no-commit` (AC-1.1, UB-2) ----------------------------------------


def _check_the_no_commit_names() -> None:
    assert hooks.NO_COMMIT_MARKER == NO_COMMIT, hooks.NO_COMMIT_MARKER
    assert hooks.NO_COMMIT_REGISTRATION == NO_COMMIT_REGISTRATION, hooks.NO_COMMIT_REGISTRATION
    assert NO_COMMIT_REGISTRATION in hooks.SUBCOMMANDS, f"SUBCOMMANDS names the new form: {hooks.SUBCOMMANDS}"
    usage = [" ".join(line.split()) for line in (hooks.__doc__ or "").splitlines()]
    assert " ".join(NO_COMMIT_USAGE.split()) in usage, f"the module docstring has the usage line `{NO_COMMIT_USAGE}`"


def _check_the_no_commit_block() -> None:
    """For each answer, the no-commit block is the shared block with `command` the answer and the marker appended to
    `args`, asserted as the per-host block is."""
    shared = _shared_hooks()
    for name in (PER_HOST_NAME, SHARED_NAME):
        full = json.loads(hooks.registration_block(interpreter=name, no_commit=True))[FIELD_HOOKS]
        assert list(full) == list(shared), f"{name}: the same events"
        for event in hooks.EVENTS:
            key = hooks.EVENT_KEYS[event]
            if key not in shared:
                continue
            _assert_shared_entry(event=event, entries=shared[key])
            assert full[key] == [_as_no_commit(entry=shared[key][0], interpreter=name)], f"{name}: {key}"


def _check_full_from_absent(project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    local = _local_file(project=project)
    code, message = _record(project=project, interpreter=interpreter, full=True)
    assert code == 0, message
    assert interpreter.name in message and LOCAL_SETTINGS in message, message
    written = json.loads(local.read_text(encoding="utf-8"))
    assert written == {FIELD_HOOKS: _full_block(name=interpreter.name)}, (
        f"AC-1.1 ({interpreter.name}): from an absent file, exactly the full local registration: {written}"
    )
    _assert_a_second_run_changes_nothing(
        project=project, interpreter=interpreter, local=local, monkeypatch=monkeypatch, full=True
    )


def _check_full_over_per_host(project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    local = _local_file(project=project)
    per_host = json.loads(hooks.registration_block(interpreter=PER_HOST_NAME))[FIELD_HOOKS]
    before = _local_settings_before(shared=_shared_hooks())
    _write_json(path=local, data=_appended(settings=before, block=per_host))
    code, message = _record(project=project, interpreter=interpreter, full=True)
    assert code == 0, message
    written = json.loads(local.read_text(encoding="utf-8"))
    expected = _appended(settings=before, block=_full_block(name=interpreter.name))
    assert written == expected, (
        f"AC-1.1, UB-2 ({interpreter.name}): the per-host record removed, one no-commit entry appended to each "
        "event, everything else as it was"
    )
    assert list(written) == list(before), "the other keys keep their place"
    _assert_a_second_run_changes_nothing(
        project=project, interpreter=interpreter, local=local, monkeypatch=monkeypatch, full=True
    )


def _check_plain_over_full(project: Path, answers: Tuple[Any, ...]) -> None:
    """UB-2: plain `registration --local` over the full form leaves what the host needs and every other item."""
    local = _local_file(project=project)
    before = _local_settings_before(shared=_shared_hooks())
    for answer in answers:
        _write_json(path=local, data=_appended(settings=before, block=_full_block(name=answer.name)))
        code, message = _record(project=project, interpreter=answer, full=False)
        assert code == 0, message
        needed = {} if answer.name == SHARED_NAME else json.loads(hooks.registration_block(interpreter=answer.name))
        expected = _appended(settings=before, block=needed.get(FIELD_HOOKS, {}))
        assert json.loads(local.read_text(encoding="utf-8")) == expected, (
            f"UB-2 ({answer.name}): plain `registration --local` removes the no-commit hooks and keeps every item"
        )


def _check_project_hook_beside_marked_hooks(project: Path, python3: Any, python: Any) -> None:
    """UB-2: a project hook added beside a per-host hook survives `--no-commit`, which removes the per-host hook, and
    then plain `registration --local`, which removes the no-commit hooks."""
    local = _local_file(project=project)
    before = _local_settings_before(shared=_shared_hooks())
    per_host = json.loads(hooks.registration_block(interpreter=PER_HOST_NAME))[FIELD_HOOKS]
    added = {**PROJECT_HOOK, FIELD_ARGS: ["scripts/after_the_gate.py"]}
    start = _appended(settings=before, block=per_host)
    assert _is_per_host_hook(hook=start[FIELD_HOOKS][PRE_TOOL_USE][-1][FIELD_HOOKS][0]), start
    start[FIELD_HOOKS][PRE_TOOL_USE][-1][FIELD_HOOKS].append(added)
    _write_json(path=local, data=start)
    kept = copy.deepcopy(before)
    kept[FIELD_HOOKS][PRE_TOOL_USE].append({**per_host[PRE_TOOL_USE][0], FIELD_HOOKS: [added]})
    code, message = _record(project=project, interpreter=python3, full=True)
    assert code == 0, message
    assert json.loads(local.read_text(encoding="utf-8")) == _appended(
        settings=kept, block=_full_block(name=PER_HOST_NAME)
    ), "UB-2: `--no-commit` removes the per-host hook and keeps the project hook beside it"
    code, message = _record(project=project, interpreter=python, full=False)
    assert code == 0, message
    assert json.loads(local.read_text(encoding="utf-8")) == kept, (
        "UB-2: plain `registration --local` removes the no-commit hooks and keeps the project hook"
    )


def _check_refused_full_write(project: Path, answers: Tuple[Any, ...], monkeypatch: pytest.MonkeyPatch) -> None:
    local = _local_file(project=project)
    _write_json(path=local, data={FIELD_ENV: dict(TEMP_ENV_BLOCK)})
    content = local.read_bytes()
    for answer in answers:
        with monkeypatch.context() as patch:
            patch.setattr(lib, "write_json_atomic", _refuse_write)
            code, message = _record(project=project, interpreter=answer, full=True)
        assert code == 2 and LOCAL_SETTINGS in message, f"a refused write ({answer.name}): exit {code}: {message}"
        assert local.read_bytes() == content, f"a refused write ({answer.name}) leaves the file as it was"


def _check_pasted_shared_block_passes(
    project: Path, python: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """UB-2: the shared block pasted into settings.json, `_local_settings_before` as the local file: `--check` for
    the answer `python` exits 0, as today."""
    block = json.loads(hooks.registration_block())
    _settings(project=project, block=block)
    _write_json(path=_local_file(project=project), data=_local_settings_before(shared=block[FIELD_HOOKS]))
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=python))
    code, out, err = _main(argv=CHECK_ARGV, capsys=capsys)
    assert code == 0, f"UB-2: a committed install beside the project's own local settings: exit {code}: {out}{err}"


def _check_no_commit_resolver_error(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    error = lib.HookInterpreterNotFoundError(message=NOT_FOUND, details={SHARED_NAME: None, PER_HOST_NAME: None})
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _raising(error=error))
    code, out, err = _main(argv=NO_COMMIT_ARGV, capsys=capsys)
    assert code == 2 and NOT_FOUND in out + err, (
        f"`{NO_COMMIT_REGISTRATION}`, a resolver error: exit {code}: {out}{err}"
    )
    assert list(project.iterdir()) == [], "a resolver error writes nothing"


def test_the_no_commit_registration_records_the_full_form(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-1.1, UB-2: `registration --local --no-commit` with a fixed answer records one no-commit entry per event,
    and each form of `registration --local` keeps every item of the local settings file it did not write."""
    _require_no_commit_names()
    _require_interpreter_keyword()
    _require_no_commit_keyword()
    _require_full_keyword()
    _check_the_no_commit_names()
    _check_the_no_commit_block()
    python3, python = _answers()
    for answer in (python3, python):
        _check_full_from_absent(
            project=_project(path=tmp_path / f"absent-{answer.name}"), interpreter=answer, monkeypatch=monkeypatch
        )
        _check_full_over_per_host(
            project=_project(path=tmp_path / f"before-{answer.name}"), interpreter=answer, monkeypatch=monkeypatch
        )
    _check_plain_over_full(project=_project(path=tmp_path / "plain"), answers=(python3, python))
    _check_project_hook_beside_marked_hooks(project=_project(path=tmp_path / "beside"), python3=python3, python=python)
    _check_rejections(project=_project(path=tmp_path / "rejected"), answers=(python3, python), full=True)
    _check_refused_full_write(
        project=_project(path=tmp_path / "unwritable"), answers=(python3, python), monkeypatch=monkeypatch
    )
    _check_pasted_shared_block_passes(
        project=_project(path=tmp_path / "pasted"), python=python, monkeypatch=monkeypatch, capsys=capsys
    )
    _check_no_commit_resolver_error(
        project=_project(path=tmp_path / "unresolved"), monkeypatch=monkeypatch, capsys=capsys
    )


# --- judging: `registration --check` where settings.json holds no framework entry (AC-2.1, AC-3.1, AC-4.1) --


def _local_cases(name: str) -> Dict[str, Tuple[FileContent, int]]:
    """The local settings file of each Local row of design D3, for the hook interpreter `name` -> (content, exit)."""
    full = _full_block(name=name)
    other = PER_HOST_NAME if name == SHARED_NAME else SHARED_NAME
    own = _own_local_settings()
    cases: Dict[str, Tuple[FileContent, int]] = {
        "the full local registration": ({FIELD_HOOKS: full}, 0),
        "the full local registration beside the project's own items": (_appended(settings=own, block=full), 0),
        "an event removed": ({FIELD_HOOKS: {key: value for key, value in full.items() if key != PRE_TOOL_USE}}, 1),
        "a per-host record alone": (json.loads(hooks.registration_block(interpreter=PER_HOST_NAME)), 1),
        f"the form recorded for `{other}`": ({FIELD_HOOKS: _full_block(name=other)}, 1),
        "no local settings file": (None, 2),
        "a local settings file without hooks": ({FIELD_ENV: dict(TEMP_ENV_BLOCK)}, 2),
        "only the project's own hooks": (own, 2),
    }
    cases.update({kind: (text, 2) for kind, text in REJECTED_LOCAL_SETTINGS.items()})
    return cases


def _check_local_rows(project: Path, interpreter: Any, label: str, capsys: pytest.CaptureFixture) -> None:
    local = _local_file(project=project)
    remedy = NO_COMMIT_REMEDY.format(name=interpreter.name)
    for case, (content, expected) in _local_cases(name=interpreter.name).items():
        _place(path=local, content=content)
        code, report = _check_verdict(project=project, capsys=capsys)
        where = f"settings.json {label}, {case} ({interpreter.name})"
        assert code == expected, f"{where}: exit {code}; design D3 says {expected}:\n{report}"
        assert str(local) in report, f"{where}: the report names {local}:\n{report}"
        assert expected == 0 or remedy in report, f"{where}: the report names `{remedy}`:\n{report}"


def _check_a_pasted_copy_is_drift(
    project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-3.1: an unmarked copy of the shared entry beside the full form is a second launcher hook for its event."""
    local = _local_file(project=project)
    pasted = {PRE_TOOL_USE: [_shared_hooks()[PRE_TOOL_USE][0]]}
    _write_json(path=local, data=_appended(settings={FIELD_HOOKS: _full_block(name=interpreter.name)}, block=pasted))
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    code, report = _check_verdict(project=project, capsys=capsys)
    remedy = NO_COMMIT_REMEDY.format(name=interpreter.name)
    where = f"AC-3.1, a pasted copy beside the full form ({interpreter.name})"
    assert code == 1 and str(local) in report and remedy in report, f"{where}: exit {code}:\n{report}"
    assert BY_HAND in report, f"{where}: the report names removing that hook from {local} {BY_HAND}:\n{report}"


def _check_a_moved_local_file(
    root: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-4.1: the check reads the file `hooklib.local_settings_file` names, here outside `<project>/.claude/` (the
    main checkout's file of a linked worktree on macOS and Linux), and its reports name that path."""
    project = _project(path=root / "project")
    _write_json(path=_local_file(project=project), data={FIELD_HOOKS: _full_block(name=interpreter.name)})
    elsewhere = root / "main-checkout" / ".claude" / LOCAL_SETTINGS
    remedy = NO_COMMIT_REMEDY.format(name=interpreter.name)
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    with monkeypatch.context() as patch:
        patch.setattr(hooks.lib, "local_settings_file", _answering(answer=elsewhere))
        code, report = _check_verdict(project=project, capsys=capsys)
        assert code == 2 and str(elsewhere) in report and remedy in report, (
            f"AC-4.1 ({interpreter.name}): nothing registers in {elsewhere}, whatever the project's own file holds; "
            f"exit {code}:\n{report}"
        )
        _write_json(path=elsewhere, data={FIELD_HOOKS: _full_block(name=interpreter.name)})
        code, report = _check_verdict(project=project, capsys=capsys)
        assert code == 0 and str(elsewhere) in report, (
            f"AC-2.1 ({interpreter.name}) in {elsewhere}: exit {code}:\n{report}"
        )


def _check_broken_shared_files(
    root: Path, name: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """UB-1: a settings.json that does not parse as an object is judged as today, never as the local file."""
    for label, text in BROKEN_SHARED_FILES.items():
        project = _project(path=root / label)
        shared_file = project / ".claude" / SHARED_SETTINGS
        _place(path=shared_file, content=text)
        monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
        code, report = _check_verdict(project=project, capsys=capsys)
        where = f"UB-1, settings.json {text!r} ({name})"
        assert code == 2 and str(shared_file) in report, f"{where}: exit 2 naming {shared_file}; exit {code}:\n{report}"
        assert NO_COMMIT not in report, f"{where}: the report does not name `{NO_COMMIT}`:\n{report}"


def _check_older_dispatcher_entries(
    root: Path, name: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """UB-1: a settings.json holding only an older dispatcher-path entry is a committed install, judged as today."""
    for label, hook in OLDER_DISPATCHER_HOOKS.items():
        project = _project(path=root / label)
        _place(path=project / ".claude" / SHARED_SETTINGS, content=_older_entry_settings(hook=hook))
        monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
        code, report = _check_verdict(project=project, capsys=capsys)
        where = f"UB-1, an older dispatcher path in `{label}` ({name})"
        assert code == 1 and OLDER_FORM in report, f"{where}: exit 1 naming {OLDER_FORM!r}; exit {code}:\n{report}"
        assert NO_COMMIT not in report, f"{where}: the report does not name `{NO_COMMIT}`:\n{report}"


def _check_local_without_an_interpreter(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    local = _local_file(project=project)
    error = lib.HookInterpreterNotFoundError(message=NOT_FOUND, details={SHARED_NAME: None, PER_HOST_NAME: None})
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _raising(error=error))
    code, report = _check_verdict(project=project, capsys=capsys)
    remedy = NO_COMMIT_REMEDY.format(name=UNKNOWN_INTERPRETER)
    where = "AC-4.1, Local, no interpreter"
    assert code == 2, f"{where}: exit {code}:\n{report}"
    assert NOT_FOUND in report and str(local) in report and remedy in report, (
        f"{where}: the report names the resolver's error, {local} and `{remedy}`:\n{report}"
    )


def _check_local_without_the_library(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    with monkeypatch.context() as patch:
        patch.setattr(hooks, "lib", None)
        patch.setattr(hooks, "LIB_ERROR", LIB_ERROR_TEXT)
        code, report = _check_verdict(project=project, capsys=capsys)
    assert code == 2 and LIB_ERROR_TEXT in report, f"AC-4.1, Local, no library: exit {code}:\n{report}"


def test_the_check_judges_the_full_local_registration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-2.1, AC-3.1, AC-4.1, UB-1: where `.claude/settings.json` holds no framework entry, `registration --check`
    judges the local settings file: every Local row of design D3, for both answers."""
    _require_registration_verdict()
    for answer in _answers():
        monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=answer))
        for label, shared_file in SHARED_FILES_WITHOUT_FRAMEWORK.items():
            project = _project(path=tmp_path / f"{answer.name}-{label}")
            _place(path=project / ".claude" / SHARED_SETTINGS, content=shared_file)
            monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
            _check_local_rows(project=project, interpreter=answer, label=label, capsys=capsys)
        _check_a_pasted_copy_is_drift(
            project=_project(path=tmp_path / f"{answer.name}-pasted"),
            interpreter=answer,
            monkeypatch=monkeypatch,
            capsys=capsys,
        )
        _check_a_moved_local_file(
            root=tmp_path / f"{answer.name}-moved", interpreter=answer, monkeypatch=monkeypatch, capsys=capsys
        )
        _check_broken_shared_files(
            root=tmp_path / f"{answer.name}-broken", name=answer.name, monkeypatch=monkeypatch, capsys=capsys
        )
        _check_older_dispatcher_entries(
            root=tmp_path / f"{answer.name}-older", name=answer.name, monkeypatch=monkeypatch, capsys=capsys
        )
    _check_local_without_an_interpreter(
        project=_project(path=tmp_path / "unresolved"), monkeypatch=monkeypatch, capsys=capsys
    )
    _check_local_without_the_library(
        project=_project(path=tmp_path / "no-library"), monkeypatch=monkeypatch, capsys=capsys
    )


# --- both files register (AC-3.2) ------------------------------------------------------------------------


def _check_both_files(
    project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    shared_file = project / ".claude" / SHARED_SETTINGS
    _settings(project=project, block=json.loads(hooks.registration_block()))
    local = _local_file(project=project)
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=interpreter))
    code, message = _record(project=project, interpreter=interpreter, full=True)
    assert code == 0, message
    code, report = _check_verdict(project=project, capsys=capsys)
    where = f"AC-3.2 ({interpreter.name})"
    assert code == 1, f"{where}: a registration in both files exits 1; exit {code}:\n{report}"
    assert str(shared_file) in report and str(local) in report, f"{where}: the report names both files:\n{report}"
    assert DOUBLED_REMEDY in report, f"{where}: the report names the remedy `{DOUBLED_REMEDY} ...`:\n{report}"
    code, message = _record(project=project, interpreter=interpreter, full=False)
    assert code == 0, message
    code, report = _check_verdict(project=project, capsys=capsys)
    assert code == 0, f"{where}: after plain `registration --local` one file registers; exit {code}:\n{report}"


def _check_an_unmarked_copy_is_not_doubled(
    project: Path, python: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    block = json.loads(hooks.registration_block())
    _settings(project=project, block=block)
    _write_json(path=_local_file(project=project), data={FIELD_HOOKS: copy.deepcopy(block[FIELD_HOOKS])})
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=python))
    code, report = _check_verdict(project=project, capsys=capsys)
    assert code == 0, (
        f"AC-3.2 (python): an unmarked copy of the shared block is judged as today; exit {code}:\n{report}"
    )


def test_the_check_reports_a_registration_in_both_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-3.2, DL-003: the printed block pasted into `.claude/settings.json` beside the file `--no-commit` wrote is a
    registration in both files, for both answers; plain `registration --local` resolves it."""
    _require_registration_verdict()
    _require_full_keyword()
    python3, python = _answers()
    for answer in (python3, python):
        _check_both_files(
            project=_project(path=tmp_path / answer.name), interpreter=answer, monkeypatch=monkeypatch, capsys=capsys
        )
    _check_an_unmarked_copy_is_not_doubled(
        project=_project(path=tmp_path / "pasted"), python=python, monkeypatch=monkeypatch, capsys=capsys
    )


def _check_both_files_without_an_interpreter(
    project: Path, python: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-3.2: both files register while no hook interpreter resolves; the remedy names `<hook interpreter>`."""
    shared_file = project / ".claude" / SHARED_SETTINGS
    _settings(project=project, block=json.loads(hooks.registration_block()))
    local = _local_file(project=project)
    _write_json(path=local, data={FIELD_HOOKS: _full_block(name=python.name)})
    error = lib.HookInterpreterNotFoundError(message=NOT_FOUND, details={SHARED_NAME: None, PER_HOST_NAME: None})
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _raising(error=error))
    code, report = _check_verdict(project=project, capsys=capsys)
    where = "AC-3.2, both files, no interpreter"
    remedy = f"`{UNKNOWN_INTERPRETER} .claude/hooks/hooks.py registration --local`"
    assert code == 1, f"{where}: exit 1; exit {code}:\n{report}"
    assert str(shared_file) in report and str(local) in report and DOUBLED_REMEDY in report, (
        f"{where}: the report names both files and `{DOUBLED_REMEDY} ...`:\n{report}"
    )
    assert remedy in report and NOT_FOUND in report, f"{where}: the report names {remedy} and the error:\n{report}"


def _check_a_committed_install_with_an_unreadable_local_file(
    project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """UB-1: a committed install whose local settings file is not readable JSON is judged as today: the per-host
    half names the file, the both-files half adds nothing, and the self-test lines are today's."""
    _settings(project=project, block=json.loads(hooks.registration_block()))
    local = _local_file(project=project)
    _place(path=local, content="{not json")
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=interpreter))
    code, report = _check_verdict(project=project, capsys=capsys)
    where = f"UB-1, a committed install, unreadable {local.name} ({interpreter.name})"
    assert code == 1 and str(local) in report, f"{where}: exit 1 naming {local}; exit {code}:\n{report}"
    assert DOUBLED_REMEDY not in report, f"{where}: no both-files line:\n{report}"
    _assert_today_lines(project=project, interpreter=interpreter, monkeypatch=monkeypatch, where=where)


def _check_a_non_object_shared_entry(
    project: Path, python: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """UB-1: a settings.json event array holding a non-object entry beside the framework's entries is a committed
    install, judged as today: the non-object entry is the project's own, never reported."""
    block = json.loads(hooks.registration_block())
    for entries in block[FIELD_HOOKS].values():
        entries.insert(0, "a project's own non-object entry")
    _settings(project=project, block=block)
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=python))
    assert hooks._shared_file_registers(project_dir=project), "UB-1: the framework's entries still register"
    code, report = _check_verdict(project=project, capsys=capsys)
    assert code == 0, f"UB-1, a non-object entry in settings.json (python): exit 0; exit {code}:\n{report}"


def test_the_check_survives_what_it_cannot_resolve_or_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """AC-3.2, UB-1: a registration in both files with no hook interpreter, a committed install whose local file is
    unreadable (both answers), and a settings.json holding a non-object hook entry each give a verdict, never a
    traceback."""
    _require_registration_verdict()
    python3, python = _answers()
    _check_both_files_without_an_interpreter(
        project=_project(path=tmp_path / "unresolved"), python=python, monkeypatch=monkeypatch, capsys=capsys
    )
    for answer in (python3, python):
        _check_a_committed_install_with_an_unreadable_local_file(
            project=_project(path=tmp_path / f"unreadable-{answer.name}"),
            interpreter=answer,
            monkeypatch=monkeypatch,
            capsys=capsys,
        )
    _check_a_non_object_shared_entry(
        project=_project(path=tmp_path / "non-object"), python=python, monkeypatch=monkeypatch, capsys=capsys
    )


# --- the self-test lines (AC-2.2, AC-3.2, AC-4.2, UB-1) ---------------------------------------------------


def _project_lines(
    project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch
) -> Tuple[List[Tuple[str, Optional[bool], str]], List[Tuple[str, bool, str]]]:
    """What `_registration_line` and `_hooks_start_line` add for the installed project `project`."""
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    registration: List[Tuple[str, Optional[bool], str]] = []
    hooks._registration_line(results=registration)
    start: List[Tuple[str, bool, str]] = []
    hooks._hooks_start_line(results=start, interpreter=interpreter)
    return registration, start


def _line_marks(lines: Sequence[Tuple[str, Optional[bool], str]]) -> List[Tuple[str, Optional[bool]]]:
    return [(label, ok) for label, ok, _detail in lines]


def _today_marks(project: Path, interpreter: Any) -> Tuple[Optional[bool], bool]:
    """The marks today's self-test gives a committed install: `registration_check` decides the registration line
    (PASS or WARN); the start line PASSes on a `python` host, else as `per_host_check` decides."""
    code, _report = hooks.registration_check(project_dir=project)
    registration = True if code == 0 else None
    if interpreter.name == SHARED_NAME:
        return registration, True
    holds, _detail = hooks.per_host_check(project_dir=project, interpreter=interpreter)
    return registration, holds


def _assert_today_lines(
    project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch, where: str
) -> Tuple[List[Tuple[str, Optional[bool], str]], List[Tuple[str, bool, str]]]:
    """Both lines are what today's self-test adds for the committed install `project`. -> (both lines)."""
    registration, start = _project_lines(project=project, interpreter=interpreter, monkeypatch=monkeypatch)
    want_registration, want_start = _today_marks(project=project, interpreter=interpreter)
    where = f"UB-1, {where} ({interpreter.name})"
    assert _line_marks(lines=registration) == [(LABEL_REGISTRATION, want_registration)], f"{where}: {registration}"
    assert _line_marks(lines=start) == [(LABEL_STARTS, want_start)], f"{where}: {start}"
    return registration, start


def _check_committed_lines(project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-1: a committed install, before and after the record its host needs: both lines as today, PASS and PASS
    once it is current."""
    _settings(project=project, block=json.loads(hooks.registration_block()))
    _assert_today_lines(project=project, interpreter=interpreter, monkeypatch=monkeypatch, where="nothing recorded")
    code, message = hooks.local_registration(project_dir=project, interpreter=interpreter)
    assert code == 0, message
    registration, start = _assert_today_lines(
        project=project, interpreter=interpreter, monkeypatch=monkeypatch, where="the record this host needs"
    )
    assert _line_marks(lines=registration) + _line_marks(lines=start) == [
        (LABEL_REGISTRATION, True),
        (LABEL_STARTS, True),
    ], f"UB-1, a current committed install ({interpreter.name}): {registration} {start}"


def _check_both_files_line(project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    shared_file = project / ".claude" / SHARED_SETTINGS
    _settings(project=project, block=json.loads(hooks.registration_block()))
    local = _local_file(project=project)
    _write_json(path=local, data={FIELD_HOOKS: _full_block(name=interpreter.name)})
    registration, start = _project_lines(project=project, interpreter=interpreter, monkeypatch=monkeypatch)
    where = f"AC-3.2, both files register ({interpreter.name})"
    assert _line_marks(lines=registration) == [(LABEL_REGISTRATION, None)], f"{where}: the line WARNs: {registration}"
    detail = registration[0][2]
    assert str(shared_file) in detail and str(local) in detail, f"{where}: it names both files: {detail}"
    assert DOUBLED_REMEDY in detail, f"{where}: it carries the remedy `{DOUBLED_REMEDY} ...`: {detail}"
    _registration, want_start = _today_marks(project=project, interpreter=interpreter)
    assert _line_marks(lines=start) == [(LABEL_STARTS, want_start)], f"UB-1, {where}: {start}"


def _check_full_local_lines(project: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    _write_json(path=_local_file(project=project), data={FIELD_HOOKS: _full_block(name=interpreter.name)})
    registration, start = _project_lines(project=project, interpreter=interpreter, monkeypatch=monkeypatch)
    where = f"AC-2.2, a current full local registration ({interpreter.name})"
    assert registration == [], f"{where}: no registration line: {registration}"
    assert _line_marks(lines=start) == [(LABEL_STARTS, True)], f"{where}: {start}"


def _check_unregistered_lines(root: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    remedy = NO_COMMIT_REMEDY.format(name=interpreter.name)
    for label in ("absent", "format-hooks"):
        project = _project(path=root / label)
        _place(path=project / ".claude" / SHARED_SETTINGS, content=SHARED_FILES_WITHOUT_FRAMEWORK[label])
        local = _local_file(project=project)
        registration, start = _project_lines(project=project, interpreter=interpreter, monkeypatch=monkeypatch)
        where = f"AC-4.2, nothing registers, settings.json {label} ({interpreter.name})"
        assert registration == [], f"{where}: no registration line: {registration}"
        assert _line_marks(lines=start) == [(LABEL_STARTS, False)], f"{where}: the start line FAILs: {start}"
        detail = start[0][2]
        assert str(local) in detail and remedy in detail, f"{where}: it names {local} and `{remedy}`: {detail}"
        _code, report = hooks.local_registration_check(project_dir=project, interpreter=interpreter)
        assert detail.split() == report.split(), f"{where}: it carries the local report:\n{detail}\n{report}"


def _check_committed_judgement_lines(root: Path, interpreter: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-1: a settings.json that does not parse as an object, or holds an older dispatcher-path entry, keeps
    today's lines; the registration line WARNs naming the file, or the older command form and not `--no-commit`."""
    for label, text in BROKEN_SHARED_FILES.items():
        project = _project(path=root / label)
        shared_file = project / ".claude" / SHARED_SETTINGS
        _place(path=shared_file, content=text)
        registration, _start = _assert_today_lines(
            project=project, interpreter=interpreter, monkeypatch=monkeypatch, where=f"settings.json {text!r}"
        )
        assert str(shared_file) in registration[0][2], f"UB-1, {text!r}: the WARN names {shared_file}: {registration}"
    for label, hook in OLDER_DISPATCHER_HOOKS.items():
        project = _project(path=root / f"older-{label}")
        _place(path=project / ".claude" / SHARED_SETTINGS, content=_older_entry_settings(hook=hook))
        registration, _start = _assert_today_lines(
            project=project, interpreter=interpreter, monkeypatch=monkeypatch, where=f"an older path in `{label}`"
        )
        detail = registration[0][2]
        assert OLDER_FORM in detail and NO_COMMIT not in detail, f"UB-1, an older path in `{label}`: {detail}"


def test_the_selftest_lines_follow_the_file_that_registers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.2, AC-3.2, AC-4.2, UB-1: `_registration_line` and `_hooks_start_line`, the hook interpreter fixed, follow
    the file that registers: a committed install as today, both files with a WARN, a current full local
    registration with no registration line and a PASS, and an unregistered checkout with a FAIL."""
    _require_local_registration_check()
    for answer in _answers():
        monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=answer))
        root = tmp_path / answer.name
        _check_committed_lines(project=_project(path=root / "committed"), interpreter=answer, monkeypatch=monkeypatch)
        _check_both_files_line(project=_project(path=root / "both"), interpreter=answer, monkeypatch=monkeypatch)
        _check_full_local_lines(project=_project(path=root / "full"), interpreter=answer, monkeypatch=monkeypatch)
        _check_unregistered_lines(root=root / "unregistered", interpreter=answer, monkeypatch=monkeypatch)
        _check_committed_judgement_lines(root=root / "judged", interpreter=answer, monkeypatch=monkeypatch)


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


def _paste_the_printed_block(path: RestrictedPath, command: str, project: Path) -> None:
    """A committed install, as issue #96 specified it: `.claude/settings.json` holds the block the installed copy's
    `registration` prints."""
    printed = _run_hooks_py(path=path, command=command, project=project, args=("registration",))
    assert printed.returncode == 0, f"`registration`: exit {printed.returncode}\n{printed.stdout}{printed.stderr}"
    _settings(project=project, block=json.loads(printed.stdout))


def test_the_selftest_judges_the_per_host_record(tmp_path: Path, restricted_paths: RestrictedPaths) -> None:
    """AC-1.3, AC-2.4: `hooks.py selftest` run by the scratch interpreter names it, exercises the entry that runs on
    this host, and judges the per-host record of a committed install (issue #181: its `.claude/settings.json` holds
    the printed block)."""
    python3_only = restricted_paths.get(names=PYTHON3_ONLY)
    project = tmp_path / "python3-host"
    _install(target=project)
    _paste_the_printed_block(path=python3_only, command=PER_HOST_NAME, project=project)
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
    _paste_the_printed_block(path=restricted_paths.get(names=PYTHON_ONLY), command=SHARED_NAME, project=shared_host)
    lines, report = _selftest(path=restricted_paths.get(names=PYTHON_ONLY), command=SHARED_NAME, project=shared_host)
    _assert_interpreter_lines(lines=lines, name=SHARED_NAME, report=report)
    assert _mark(lines=lines, label=LABEL_BLOCKS) == "PASS", report
    assert _mark(lines=lines, label=LABEL_STARTS) == "PASS", report
    _assert_no_failure(lines=lines, report=report)


# ---------------------------------------------------------------------------------------------------------
# The no-commit install end to end (issue #181, design § End-to-end check): a scratch git repository and its linked
# worktree that no `.claude/settings.json` registers, every entry started as the harness starts an exec-form entry.
# ---------------------------------------------------------------------------------------------------------


def _git(cwd: Path, no_hooks: Path, args: Tuple[str, ...]) -> str:
    """git in a scratch repository as `test_hook_interpreter._git` runs it: a fixed identity, and `core.hooksPath` an
    EMPTY directory so a machine-wide git hook cannot run against it. -> its stdout."""
    done = subprocess.run(
        ["git", *GIT_OPTIONS, "-c", f"core.hooksPath={no_hooks.as_posix()}", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, f"git {' '.join(args)}: exit {done.returncode}\n{done.stdout}{done.stderr}"
    return done.stdout


def _no_commit_checkout(root: Path, no_hooks: Path) -> Tuple[Path, Path]:
    """Step 1: the repository `main`, whose commit holds a README and the installed hooks and no settings.json, and
    its linked worktree `linked`. -> (main, linked)."""
    main = _project(path=root / "main")
    _git(cwd=main, no_hooks=no_hooks, args=("init", "-q"))
    _install(target=main)
    (main / "README.md").write_text(data="scratch\n", encoding="utf-8")
    # --force: a global excludes file must not decide what the scratch commit holds.
    _git(cwd=main, no_hooks=no_hooks, args=("add", "--force", "README.md", ".claude/hooks"))
    _git(cwd=main, no_hooks=no_hooks, args=("commit", "-q", "-m", "scratch"))
    linked = root / "linked"
    _git(cwd=main, no_hooks=no_hooks, args=("worktree", "add", "--detach", str(linked)))
    for checkout in (main, linked):
        assert (checkout / ".claude" / "hooks" / "hooks.py").is_file(), f"{checkout}: the committed hooks"
        assert not (checkout / ".claude" / SHARED_SETTINGS).exists(), f"{checkout}: no settings.json is created"
    return main, linked


def _check_nothing_recorded(main: Path, linked: Path, path: RestrictedPath) -> None:
    """Step 2, AC-4.1, AC-4.2: nothing recorded yet, on the python-only PATH."""
    remedy = NO_COMMIT_REMEDY.format(name=SHARED_NAME)
    for checkout in (main, linked):
        local = lib.local_settings_file(project_dir=checkout)
        run = _run_hooks_py(path=path, command=SHARED_NAME, project=checkout, args=CHECK_ARGV[1:])
        report = f"exit {run.returncode}\n{run.stdout}{run.stderr}"
        assert run.returncode != 0, f"AC-4.1, {checkout.name}: nothing registers, so --check fails:\n{report}"
        assert str(local) in report and remedy in report, (
            f"AC-4.1, {checkout.name}: the report names {local} and `{remedy}`:\n{report}"
        )
    local = lib.local_settings_file(project_dir=main)
    lines, report = _selftest(path=path, command=SHARED_NAME, project=main)
    mark, detail = lines.get(LABEL_STARTS, (ABSENT, ""))
    assert mark == "FAIL" and str(local) in detail and remedy in detail, (
        f"AC-4.2: `{LABEL_STARTS}` FAILs naming {local} and `{remedy}`:\n{report}"
    )
    assert report.startswith("exit 1\n"), f"AC-4.2: the self-test exits 1:\n{report}"


def _record_no_commit(main: Path, no_hooks: Path, path: RestrictedPath, name: str) -> Path:
    """Step 3, AC-1.2: `registration --local --no-commit` with the PATH's interpreter changes no tracked file, and no
    path but the local settings file appears. -> that file."""
    local = lib.local_settings_file(project_dir=main)
    assert _git(cwd=main, no_hooks=no_hooks, args=GIT_STATUS) == "", "the checkout is clean before the recording"
    before = _file_list(project=main)
    recorded = _run_hooks_py(path=path, command=name, project=main, args=NO_COMMIT_ARGV[1:])
    after = _file_list(project=main)
    assert recorded.returncode == 0, f"AC-1.1 ({name}): exit {recorded.returncode}\n{recorded.stdout}{recorded.stderr}"
    status = _git(cwd=main, no_hooks=no_hooks, args=GIT_STATUS)
    assert status == "", f"AC-1.2 ({name}): a tracked file changed:\n{status}"
    added, removed = sorted(set(after) - set(before)), sorted(set(before) - set(after))
    allowed = [local.relative_to(main).as_posix()]
    assert not removed and added in ([], allowed), (
        f"AC-1.2 ({name}): only {allowed} may appear; added {added}, removed {removed}"
    )
    assert local.is_file(), f"AC-1.1 ({name}): `{NO_COMMIT_REGISTRATION}` wrote no {local}"
    return local


def _launcher_hooks(settings: Dict[str, Any], key: str) -> List[Dict[str, Any]]:
    """The hooks of one event of a settings file whose `args` hold the launcher."""
    entries = settings.get(FIELD_HOOKS, {}).get(key, [])
    found = [hook for entry in entries if isinstance(entry, dict) for hook in entry.get(FIELD_HOOKS, [])]
    return [hook for hook in found if isinstance(hook, dict) and hooks.LAUNCHER in hook.get(FIELD_ARGS, [])]


def _assert_one_launcher_hook_per_event(main: Path, path: RestrictedPath, name: str, local: Path) -> Dict[str, Any]:
    """Step 3, AC-1.1, AC-3.1: each event `registration` prints holds exactly one launcher hook, naming the
    interpreter and ending with `--no-commit`, and no other event holds one. -> the local settings."""
    printed = _run_hooks_py(path=path, command=name, project=main, args=("registration",))
    assert printed.returncode == 0, f"`registration` ({name}): exit {printed.returncode}\n{printed.stderr}"
    events = sorted(json.loads(printed.stdout)[FIELD_HOOKS])
    settings = json.loads(local.read_text(encoding="utf-8"))
    launchers = {key: _launcher_hooks(settings=settings, key=key) for key in settings.get(FIELD_HOOKS, {})}
    assert sorted(key for key, found in launchers.items() if found) == events, (
        f"AC-3.1 ({name}): launcher hooks for exactly the events `registration` prints, {events}: {launchers}"
    )
    for key in events:
        found = launchers[key]
        assert len(found) == 1, f"AC-3.1 ({name}): {key} holds {len(found)} launcher hooks: {found}"
        assert found[0][FIELD_COMMAND] == name and found[0][FIELD_ARGS][-1:] == [NO_COMMIT], (
            f"AC-1.1 ({name}): {key} names `{name}` and ends with `{NO_COMMIT}`: {found[0]}"
        )
    return settings


def _assert_one_blocking_spawn(settings: Dict[str, Any], main: Path, path: RestrictedPath, name: str) -> None:
    """Step 3, AC-3.1: every PreToolUse hook started as the harness starts it; exactly one blocks the bypass. On the
    python-only PATH this also shows that a no-commit hook does not step aside."""
    pre_tool_use = [hook for entry in settings[FIELD_HOOKS].get(PRE_TOOL_USE, []) for hook in entry[FIELD_HOOKS]]
    runs = [_spawn_entry(hook=hook, payload=BYPASS_PAYLOAD, project=main, path=path) for hook in pre_tool_use]
    blocked = [run for run in runs if run.returncode == 2 and "forbidden" in run.stderr]
    outcomes = [(run.returncode, run.stderr) for run in runs]
    assert len(blocked) == 1, f"AC-3.1 ({name}): exactly one PreToolUse spawn blocks the bypass: {outcomes}"


def _assert_the_checks_pass(main: Path, path: RestrictedPath, name: str) -> None:
    """Step 3, AC-2.1, AC-2.2: `--check` exits 0, and the self-test exits 0 with no WARN and no FAIL line."""
    check = _run_hooks_py(path=path, command=name, project=main, args=CHECK_ARGV[1:])
    assert check.returncode == 0, f"AC-2.1 ({name}): exit {check.returncode}\n{check.stdout}{check.stderr}"
    lines, report = _selftest(path=path, command=name, project=main)
    assert _mark(lines=lines, label=LABEL_STARTS) == "PASS", f"AC-2.2 ({name}):\n{report}"
    flagged = [label for label, (mark, _detail) in lines.items() if mark in ("WARN", "FAIL")]
    assert not flagged and report.startswith("exit 0\n"), (
        f"AC-2.2 ({name}): no WARN and no FAIL line; got {flagged}\n{report}"
    )


def _check_the_linked_worktree(main: Path, linked: Path, path: RestrictedPath) -> None:
    """Step 4, AC-4.1: the linked worktree after the recording, on the python-only PATH. Where its local settings
    file is the main checkout's (macOS, Linux) it is registered; elsewhere (Windows) it names its own file."""
    local = lib.local_settings_file(project_dir=linked)
    check = _run_hooks_py(path=path, command=SHARED_NAME, project=linked, args=CHECK_ARGV[1:])
    report = f"exit {check.returncode}\n{check.stdout}{check.stderr}"
    if local.resolve() == lib.local_settings_file(project_dir=main).resolve():
        assert check.returncode == 0, f"AC-2.1, linked: it reads the main checkout's {local}:\n{report}"
        return
    remedy = NO_COMMIT_REMEDY.format(name=SHARED_NAME)
    assert check.returncode != 0 and str(local) in report and remedy in report, (
        f"AC-4.1, linked: --check fails naming its own {local} and `{remedy}`:\n{report}"
    )
    lines, selftest_report = _selftest(path=path, command=SHARED_NAME, project=linked)
    mark, detail = lines.get(LABEL_STARTS, (ABSENT, ""))
    assert mark == "FAIL" and str(local) in detail and remedy in detail, (
        f"AC-4.2, linked: `{LABEL_STARTS}` FAILs naming {local} and `{remedy}`:\n{selftest_report}"
    )


def test_a_no_commit_install_runs_its_gates_from_the_local_file(
    tmp_path: Path, restricted_paths: RestrictedPaths
) -> None:
    """The end-to-end check of issue #181 (AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-3.1, AC-4.1, AC-4.2): a repository and
    its linked worktree that no `.claude/settings.json` registers fail the checks, then `registration --local
    --no-commit` on a python3-only and then a python-only PATH registers every gate from the local settings file."""
    # git is a prerequisite of the framework, so its absence is a FAILURE of this suite, never a skip.
    assert shutil.which("git") is not None, "git must be on PATH: the scratch repository is a real one"
    no_hooks = tmp_path / "no-hooks"
    no_hooks.mkdir()
    main, linked = _no_commit_checkout(root=tmp_path, no_hooks=no_hooks)
    python_only = restricted_paths.get(names=PYTHON_ONLY)
    _check_nothing_recorded(main=main, linked=linked, path=python_only)
    for names, name in ((PYTHON3_ONLY, PER_HOST_NAME), (PYTHON_ONLY, SHARED_NAME)):
        path = restricted_paths.get(names=names)
        local = _record_no_commit(main=main, no_hooks=no_hooks, path=path, name=name)
        settings = _assert_one_launcher_hook_per_event(main=main, path=path, name=name, local=local)
        _assert_one_blocking_spawn(settings=settings, main=main, path=path, name=name)
        _assert_the_checks_pass(main=main, path=path, name=name)
    _check_the_linked_worktree(main=main, linked=linked, path=python_only)


# ---------------------------------------------------------------------------------------------------------
# The framework root (issue #182, design D6): the launcher under a root record, and registrations written with the
# previous launcher text (UB-3).
# ---------------------------------------------------------------------------------------------------------


def _write_root_record(target: Path, root: Path) -> Path:
    """Make `target` a configured checkout: a `.git` directory, its own common directory (design D1), holding the root
    record that names `root` in D1's `json.dumps` form. -> the record."""
    record = target / ".git" / ROOT_RECORD
    record.parent.mkdir(parents=True)
    record.write_text(data=json.dumps({ROOT_MEMBER: root.as_posix()}), encoding="utf-8")
    return record


def _previous_launcher() -> str:
    """`hooks.PREVIOUS_LAUNCHERS[0]`, asserted to be the launcher text of every earlier registration, verbatim."""
    assert hasattr(hooks, "PREVIOUS_LAUNCHERS"), "hooks.PREVIOUS_LAUNCHERS is not defined yet"
    assert hooks.PREVIOUS_LAUNCHERS[0] == PREVIOUS_LAUNCHER, f"UB-3: {hooks.PREVIOUS_LAUNCHERS!r}"
    assert hooks.LAUNCHER not in hooks.PREVIOUS_LAUNCHERS, "the launcher is not a previous launcher"
    return hooks.PREVIOUS_LAUNCHERS[0]


def _with_launcher(block: Dict[str, List[Dict[str, Any]]], launcher: str) -> Dict[str, List[Dict[str, Any]]]:
    """`block`, a `hooks` object, with `hooks.LAUNCHER` in every hook's args replaced by `launcher`: the same entries
    as a registration written with that text."""
    written = copy.deepcopy(block)
    for entries in written.values():
        for entry in entries:
            for hook in entry[FIELD_HOOKS]:
                hook[FIELD_ARGS] = [launcher if arg == hooks.LAUNCHER else arg for arg in hook[FIELD_ARGS]]
    return written


def _launcher_counts(settings: Dict[str, Any], launcher: str) -> Dict[str, int]:
    """event key -> how many hooks of that event hold `launcher` in their args, for the events that hold any."""
    counts: Dict[str, int] = {}
    for key, entries in settings.get(FIELD_HOOKS, {}).items():
        found = [
            hook
            for entry in entries
            if isinstance(entry, dict) and isinstance(entry.get(FIELD_HOOKS), list)
            for hook in entry[FIELD_HOOKS]
            if isinstance(hook, dict) and launcher in hook.get(FIELD_ARGS, [])
        ]
        if found:
            counts[key] = len(found)
    return counts


def test_a_usable_root_without_a_dispatcher_starts_nothing(tmp_path: Path) -> None:
    """AC-1.1, UB-2: a checkout whose root record names a usable root that holds no `.claude/hooks/hooks.py` exits 0
    with no output, although the checkout holds a dispatcher of its own (a stub that writes its path)."""
    root = tmp_path / "root"
    root.mkdir()
    target = tmp_path / "target"
    target_dispatcher = _install(target=target, stub=True) / "hooks.py"
    record = _write_root_record(target=target, root=root)
    started = _spawn(event="pre-tool-use", payload=BYPASS_PAYLOAD, project=target)
    assert (started.returncode, started.stdout, started.stderr) == (0, "", ""), (
        f"AC-1.1: {record} names {root}, which holds no dispatcher, so none starts (not {target_dispatcher}); "
        f"exit {started.returncode}\nstdout: {started.stdout!r}\nstderr: {started.stderr!r}"
    )


def test_a_previous_launcher_hook_counts_as_the_framework_entry() -> None:
    """UB-3, design D6: a hook holding the previous launcher is a launcher hook, a framework and a dispatcher entry,
    names the event after the launcher, and reports its launch as a previous launcher."""
    previous = _previous_launcher()
    for event in LAUNCHED_EVENTS:
        args = [*hooks.INTERPRETER_FLAGS, "-c", previous, event]
        hook = {FIELD_TYPE: "command", FIELD_COMMAND: SHARED_NAME, FIELD_ARGS: args, FIELD_TIMEOUT: 60}
        entry = {FIELD_HOOKS: [hook]}
        assert hooks._is_launcher_hook(hook=hook), f"UB-3 ({event}): a previous-launcher hook is a launcher hook"
        assert hooks._is_framework_entry(entry=entry), f"UB-3 ({event}): it is a framework entry"
        assert hooks._is_dispatcher_entry(entry=entry), f"UB-3 ({event}): it is a dispatcher entry"
        marked = [*args, MARKER]
        assert hooks._launch_event(args=marked) == event, f"UB-3 ({event}): the event follows the launcher: {marked}"
        launch = hooks._launch_fields(entry=entry)["launch"]
        assert launch == "a previous launcher", f"UB-3 ({event}): launch is {launch!r}"


def test_registration_local_replaces_previous_launcher_hooks(tmp_path: Path) -> None:
    """UB-3: `registration --local` over per-host hooks, and `registration --local --no-commit` over no-commit hooks,
    written with the previous launcher, each leave one new-launcher entry per event and the project's own items."""
    previous = _previous_launcher()
    python3, python = _answers()
    own = _own_local_settings()
    per_host = json.loads(hooks.registration_block(interpreter=PER_HOST_NAME))[FIELD_HOOKS]
    cases = [(python3, False, per_host)]
    cases += [(answer, True, _full_block(name=answer.name)) for answer in (python3, python)]
    for answer, full, block in cases:
        form = NO_COMMIT_REGISTRATION if full else "registration --local"
        project = _project(path=tmp_path / f"{'no-commit' if full else 'per-host'}-{answer.name}")
        local = _local_file(project=project)
        _write_json(path=local, data=_appended(settings=own, block=_with_launcher(block=block, launcher=previous)))
        code, message = _record(project=project, interpreter=answer, full=full)
        assert code == 0, f"`{form}` ({answer.name}): exit {code}: {message}"
        written = json.loads(local.read_text(encoding="utf-8"))
        where = f"UB-3, `{form}` over previous-launcher hooks ({answer.name})"
        assert _launcher_counts(settings=written, launcher=previous) == {}, f"{where}: the old hooks stay: {written}"
        current = _launcher_counts(settings=written, launcher=hooks.LAUNCHER)
        assert current == {key: 1 for key in block}, f"{where}: one new-launcher hook per event: {current}"
        assert written == _appended(settings=own, block=block), f"{where}: everything else as it was: {written}"


def test_registration_check_names_a_previous_launcher(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """UB-3: a `.claude/settings.json` holding the shared block written with the previous launcher still registers,
    and `registration --check` exits 1 naming a previous launcher for every event."""
    previous = _previous_launcher()
    project = _project(path=tmp_path / "project")
    shared = _shared_hooks()
    _settings(project=project, block={FIELD_HOOKS: _with_launcher(block=shared, launcher=previous)})
    monkeypatch.setenv(PROJECT_DIR_ENV, str(project))
    monkeypatch.setattr(hooks.lib, RESOLVER, _answering(answer=_answers()[1]))
    assert hooks._shared_file_registers(project_dir=project), "UB-3: the previous-launcher entries register"
    code, report = _check_verdict(project=project, capsys=capsys)
    assert code == 1, f"UB-3: a previous launcher is registration drift; exit {code}:\n{report}"
    missing = [key for key in shared if f"{key}: {PREVIOUS_LAUNCH}" not in report]
    assert not missing, f"UB-3: {missing} do not name `{PREVIOUS_LAUNCH}`:\n{report}"


def test_a_previous_launcher_starts_the_projects_dispatcher_under_a_record(tmp_path: Path) -> None:
    """UB-3: a registration written with the previous launcher ignores the root record and starts
    `<project>/.claude/hooks/hooks.py`, while the record names a usable root that holds a dispatcher too."""
    previous = _previous_launcher()
    root = tmp_path / "root"
    root_dispatcher = _install(target=root, stub=True) / "hooks.py"
    target = tmp_path / "target"
    target_dispatcher = _install(target=target, stub=True) / "hooks.py"
    _write_root_record(target=target, root=root)
    started = _spawn(event="pre-tool-use", payload=BYPASS_PAYLOAD, project=target, launcher=previous)
    report = f"exit {started.returncode}\nstdout: {started.stdout!r}\nstderr: {started.stderr!r}"
    assert started.returncode == 0 and started.stderr == "", f"UB-3: the stub dispatcher ran cleanly; {report}"
    assert Path(started.stdout.strip()) == target_dispatcher, (
        f"UB-3: {target_dispatcher} starts, not {root_dispatcher}; {report}"
    )
