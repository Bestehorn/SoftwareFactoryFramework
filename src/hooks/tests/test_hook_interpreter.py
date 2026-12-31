"""The hook-interpreter resolver and its helpers in hooklib.py (issue #96, design D1).

`hook_interpreter` answers which interpreter a hook starts on this host: `python` when it resolves to a real
executable that is not the Microsoft Store alias, else `python3`. `local_settings_file` names the
`.claude/settings.local.json` Claude Code reads for the project, so a per-host record lands where it loads: in a
linked worktree on macOS and Linux the main checkout's, otherwise the project's own. Both are called directly — the
resolver with a fake `which`, the settings file against scratch git repositories — so no case depends on the PATH
of the machine running the suite. `python_interpreter` (the interpreter for project scripts) and the default
behaviour of `write_json_atomic` are pinned as they are.

A name this issue adds to hooklib is read only after an `assert hasattr(...)` naming it, and the new `sort_keys`
keyword of `write_json_atomic` only after an assertion on its signature, so before the implementation lands the
module collects and each new case fails on an assertion, never on an import or attribute error.

Issue #209 (design C4) adds the `names` keyword of `hook_interpreter`, so the git-hook gate asks for its one
interpreter through the same resolver; each case that passes it asserts the keyword on the signature first, the same
way.
"""

from __future__ import annotations

import inspect
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pytest

import hooklib as lib

WINDOWS = os.name == "nt"
PYTHON = "python"
PYTHON3 = "python3"
#: on Windows the resolver asks for `<name>.exe`: exec form starts only a real executable there, and a bare-name
#: lookup also matches a `.bat` or `.cmd` shim (pyenv-win installs `.bat` shims)
EXE_SUFFIX = ".exe" if WINDOWS else ""
STORE_DIR = "C:\\Users\\x\\AppData\\Local\\Microsoft\\WindowsApps"
STORE_PYTHON = STORE_DIR + "\\python.exe"
STORE_PYTHON3 = STORE_DIR + "\\python3.exe"
REAL_PYTHON = "C:\\Python312\\python.exe" if WINDOWS else "/usr/bin/python"
REAL_PYTHON3 = "C:\\Python312\\python3.exe" if WINDOWS else "/usr/bin/python3"
PYENV_SHIM = "C:\\Users\\x\\.pyenv\\pyenv-win\\shims\\python.bat"
RESOLVER_NAMES = (
    "HOOK_INTERPRETERS",
    "HookInterpreter",
    "HookInterpreterError",
    "HookInterpreterNotFoundError",
    "is_store_alias",
    "hook_interpreter",
)
LOCAL_SETTINGS = Path(".claude") / "settings.local.json"
GIT_DIRNAME = ".git"
GIT_OPTIONS = ("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false")
VENV_WINDOWS = Path("venv") / "Scripts" / "python.exe"
VENV_POSIX = Path("venv") / "bin" / "python"
UNSORTED = {"zeta": 1, "alpha": {"yankee": 2, "bravo": 3}}
ORIGINAL_JSON = '{"kept": true}\n'
#: the keyword of `hook_interpreter` that limits the names it resolves (issue #209, design C4)
NAMES_KEYWORD = "names"


def lookup(name: str) -> str:
    """The name the resolver asks `which` for on this platform."""
    return name + EXE_SUFFIX


ASKED = {lookup(name=PYTHON), lookup(name=PYTHON3)}


class RecordingWhich:
    """A fake `shutil.which`: answers from a table keyed by the name it is asked, and records every name asked."""

    def __init__(self, answers: Dict[str, str]) -> None:
        self.answers = answers
        self.asked: List[str] = []

    def __call__(self, cmd: str) -> Optional[str]:
        self.asked.append(cmd)
        return self.answers.get(cmd)


# =========================================================================================================
# The resolver (AC-3.1, AC-3.2, UB-3)
# =========================================================================================================


def _check_found(label: str, answers: Dict[str, str], name: str, path: str) -> None:
    fake = RecordingWhich(answers=answers)
    answer = lib.hook_interpreter(which=fake)
    assert answer.name == name, f"{label}: the hook interpreter is `{name}`, got `{answer.name}`"
    assert answer.path == path, f"{label}: the path is what `which` answered for `{name}`, got {answer.path!r}"
    assert fake.asked, f"{label}: the resolver looks the names up through the `which` it is given"
    assert fake.asked[0] == lookup(name=PYTHON), f"{label}: `python` is asked first, asked {fake.asked}"
    assert set(fake.asked) <= ASKED, f"{label}: only {sorted(ASKED)} are asked on this platform, asked {fake.asked}"
    if name == PYTHON3:
        assert set(fake.asked) == ASKED, f"{label}: both names are asked before `python3` wins, asked {fake.asked}"


def _check_missing(label: str, answers: Dict[str, str], details: Dict[str, Optional[str]]) -> None:
    fake = RecordingWhich(answers=answers)
    with pytest.raises(lib.HookInterpreterNotFoundError) as caught:
        lib.hook_interpreter(which=fake)
    error = caught.value
    assert isinstance(error, lib.HookInterpreterError), f"{label}: the error is a HookInterpreterError"
    assert error.details == details, f"{label}: `details` maps each name to what it resolved to, got {error.details}"
    message = str(error)
    assert re.search(r"\bpython\b", message), f"{label}: the message names `python`: {message!r}"
    assert re.search(r"\bpython3\b", message), f"{label}: the message names `python3`: {message!r}"
    for resolved in details.values():
        if resolved is not None:
            assert resolved in message, f"{label}: the message names what was found, {resolved!r}: {message!r}"
    assert set(fake.asked) == ASKED, f"{label}: both names are asked before giving up, asked {fake.asked}"


def test_the_resolver_prefers_python_then_python3() -> None:
    """`python` when it resolves to an executable that is not the Store alias, else `python3`; neither (or only
    aliases) raises an error naming both names and what each resolved to. On Windows the names asked are
    `python.exe` and `python3.exe`, so a `.bat` shim found under the bare name is never the answer."""
    for name in RESOLVER_NAMES:
        assert hasattr(lib, name), f"hooklib defines `{name}` (design D1)"
    assert lib.HOOK_INTERPRETERS == (PYTHON, PYTHON3), "the order is the preference; [0] is the shared interpreter"
    assert issubclass(lib.HookInterpreterNotFoundError, lib.HookInterpreterError)
    assert issubclass(lib.HookInterpreterError, Exception)
    assert lib.HookInterpreterError(message="no hook interpreter").details is None, "`details` defaults to None"
    assert lib.HookInterpreterNotFoundError(message="no hook interpreter").details is None
    assert lib.is_store_alias(path=STORE_PYTHON) is True, "the WindowsApps path is the Store alias"
    assert lib.is_store_alias(path=REAL_PYTHON) is False, "a real installation is not the Store alias"

    found: Dict[str, Tuple[Dict[str, str], str, str]] = {
        "both resolve": ({lookup(name=PYTHON): REAL_PYTHON, lookup(name=PYTHON3): REAL_PYTHON3}, PYTHON, REAL_PYTHON),
        "only python3 resolves": ({lookup(name=PYTHON3): REAL_PYTHON3}, PYTHON3, REAL_PYTHON3),
        "python is the Store alias": (
            {lookup(name=PYTHON): STORE_PYTHON, lookup(name=PYTHON3): REAL_PYTHON3},
            PYTHON3,
            REAL_PYTHON3,
        ),
    }
    if WINDOWS:
        found["python is only a .bat shim"] = (
            {PYTHON: PYENV_SHIM, lookup(name=PYTHON3): REAL_PYTHON3},
            PYTHON3,
            REAL_PYTHON3,
        )
    for label, (answers, name, path) in found.items():
        _check_found(label=label, answers=answers, name=name, path=path)

    missing: Dict[str, Tuple[Dict[str, str], Dict[str, Optional[str]]]] = {
        "neither resolves": ({}, {PYTHON: None, PYTHON3: None}),
        "only the Store alias of python resolves": (
            {lookup(name=PYTHON): STORE_PYTHON},
            {PYTHON: STORE_PYTHON, PYTHON3: None},
        ),
        "both are Store aliases": (
            {lookup(name=PYTHON): STORE_PYTHON, lookup(name=PYTHON3): STORE_PYTHON3},
            {PYTHON: STORE_PYTHON, PYTHON3: STORE_PYTHON3},
        ),
    }
    for label, (answers, details) in missing.items():
        _check_missing(label=label, answers=answers, details=details)


# =========================================================================================================
# The `names` keyword: the git-hook gate asks for its one interpreter (issue #209, design C4; AC-3.4, AC-3.5)
# =========================================================================================================

BOTH_REAL = {lookup(name=PYTHON): REAL_PYTHON, lookup(name=PYTHON3): REAL_PYTHON3}


def _assert_names_keyword() -> None:
    parameters = inspect.signature(lib.hook_interpreter).parameters
    assert NAMES_KEYWORD in parameters, "hook_interpreter takes a `names` keyword (issue #209, design C4)"


def test_the_resolver_resolves_only_the_names_given() -> None:
    """With `names` the resolver looks up those names only, first to last; a name not given is never asked, and never
    the answer, even where it resolves to a real executable."""
    _assert_names_keyword()
    found: Dict[str, Tuple[Tuple[str, ...], Dict[str, str], str, str]] = {
        "python alone, both resolve": ((PYTHON,), BOTH_REAL, PYTHON, REAL_PYTHON),
        "python3 alone, both resolve": ((PYTHON3,), BOTH_REAL, PYTHON3, REAL_PYTHON3),
        "python3 before python, both resolve": ((PYTHON3, PYTHON), BOTH_REAL, PYTHON3, REAL_PYTHON3),
        "python3 before python, python3 is the Store alias": (
            (PYTHON3, PYTHON),
            {lookup(name=PYTHON): REAL_PYTHON, lookup(name=PYTHON3): STORE_PYTHON3},
            PYTHON,
            REAL_PYTHON,
        ),
    }
    for label, (names, answers, name, path) in found.items():
        fake = RecordingWhich(answers=answers)
        answer = lib.hook_interpreter(which=fake, names=names)
        assert answer.name == name, f"{label}: the hook interpreter is `{name}`, got `{answer.name}`"
        assert answer.path == path, f"{label}: the path is what `which` answered for `{name}`, got {answer.path!r}"
        given = {lookup(name=given_name) for given_name in names}
        assert fake.asked, f"{label}: the resolver looks the names up through the `which` it is given"
        assert fake.asked[0] == lookup(name=names[0]), f"{label}: `{names[0]}` is asked first, asked {fake.asked}"
        assert set(fake.asked) <= given, f"{label}: only {sorted(given)} are asked, asked {fake.asked}"


def test_the_resolver_keys_the_error_details_by_the_names_given() -> None:
    """When no name given resolves to an executable other than the Store alias, `details` maps exactly those names
    to what each resolved to; a name not given is neither asked nor a key, even where it would resolve."""
    _assert_names_keyword()
    missing: Dict[str, Tuple[Tuple[str, ...], Dict[str, str], Dict[str, Optional[str]]]] = {
        "python alone resolves to nothing, python3 is real": (
            (PYTHON,),
            {lookup(name=PYTHON3): REAL_PYTHON3},
            {PYTHON: None},
        ),
        "python alone is the Store alias, python3 is real": (
            (PYTHON,),
            {lookup(name=PYTHON): STORE_PYTHON, lookup(name=PYTHON3): REAL_PYTHON3},
            {PYTHON: STORE_PYTHON},
        ),
        "python3 alone resolves to nothing, python is real": (
            (PYTHON3,),
            {lookup(name=PYTHON): REAL_PYTHON},
            {PYTHON3: None},
        ),
        "python3 before python, neither resolves": ((PYTHON3, PYTHON), {}, {PYTHON3: None, PYTHON: None}),
    }
    for label, (names, answers, details) in missing.items():
        fake = RecordingWhich(answers=answers)
        with pytest.raises(lib.HookInterpreterNotFoundError) as caught:
            lib.hook_interpreter(which=fake, names=names)
        error = caught.value
        assert error.details == details, f"{label}: `details` is keyed by the names given, got {error.details}"
        expected = [lookup(name=given_name) for given_name in names]
        assert fake.asked == expected, f"{label}: each name given is asked once, in order, asked {fake.asked}"


def test_the_resolver_without_names_resolves_hook_interpreters() -> None:
    """The keyword's default is HOOK_INTERPRETERS, so a call without it is the call every existing caller makes: the
    same answer, the same names asked, the same error and details as passing HOOK_INTERPRETERS explicitly."""
    parameters = inspect.signature(lib.hook_interpreter).parameters
    assert NAMES_KEYWORD in parameters, "hook_interpreter takes a `names` keyword (issue #209, design C4)"
    default = parameters[NAMES_KEYWORD].default
    assert default == lib.HOOK_INTERPRETERS, f"`names` defaults to HOOK_INTERPRETERS, got {default!r}"

    found: Dict[str, Tuple[Dict[str, str], List[str]]] = {
        "both resolve": (BOTH_REAL, [lookup(name=PYTHON)]),
        "only python3 resolves": ({lookup(name=PYTHON3): REAL_PYTHON3}, [lookup(name=PYTHON), lookup(name=PYTHON3)]),
        "python is the Store alias": (
            {lookup(name=PYTHON): STORE_PYTHON, lookup(name=PYTHON3): REAL_PYTHON3},
            [lookup(name=PYTHON), lookup(name=PYTHON3)],
        ),
    }
    for label, (answers, asked) in found.items():
        implicit = RecordingWhich(answers=answers)
        explicit = RecordingWhich(answers=answers)
        without = lib.hook_interpreter(which=implicit)
        passed = lib.hook_interpreter(which=explicit, names=lib.HOOK_INTERPRETERS)
        assert without == passed, f"{label}: the same answer without `names`, got {without} and {passed}"
        assert implicit.asked == asked, f"{label}: the names asked are as before, asked {implicit.asked}"
        assert explicit.asked == asked, f"{label}: passing the default asks the same, asked {explicit.asked}"

    missing: Dict[str, Dict[str, str]] = {
        "neither resolves": {},
        "both are Store aliases": {lookup(name=PYTHON): STORE_PYTHON, lookup(name=PYTHON3): STORE_PYTHON3},
    }
    for label, answers in missing.items():
        with pytest.raises(lib.HookInterpreterNotFoundError) as implicit_caught:
            lib.hook_interpreter(which=RecordingWhich(answers=answers))
        with pytest.raises(lib.HookInterpreterNotFoundError) as explicit_caught:
            lib.hook_interpreter(which=RecordingWhich(answers=answers), names=lib.HOOK_INTERPRETERS)
        implicit_error = implicit_caught.value
        explicit_error = explicit_caught.value
        assert implicit_error.details == explicit_error.details, f"{label}: the same details without `names`"
        assert implicit_error.details is not None, f"{label}: the error carries `details`"
        assert set(implicit_error.details) == set(lib.HOOK_INTERPRETERS), (
            f"{label}: without `names` the details are keyed by HOOK_INTERPRETERS, got {implicit_error.details}"
        )
        assert str(implicit_error) == str(explicit_error), f"{label}: the same message without `names`"


# =========================================================================================================
# The local settings file (design D1) and the refs fingerprint of a linked worktree
# =========================================================================================================


def _git(cwd: Path, no_hooks: Path, args: List[str]) -> None:
    # `core.hooksPath` points at an EMPTY directory so a machine-wide git hook cannot run against the scratch
    # repositories (the reason test_stop_gates.Freshness does the same).
    subprocess.run(
        ["git", *GIT_OPTIONS, "-c", f"core.hooksPath={no_hooks.as_posix()}", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )


def _settings_of(root: Path) -> Path:
    return (root / LOCAL_SETTINGS).resolve()


def _gitdir_file(project: Path, gitdir: Path) -> Path:
    """A project whose `.git` is a `gitdir:` file naming `gitdir`, as git writes it for a linked worktree."""
    project.mkdir(parents=True)
    (project / GIT_DIRNAME).write_text(f"gitdir: {gitdir.as_posix()}\n", encoding="utf-8")
    return project


def _own_file_layouts(root: Path, no_hooks: Path) -> Dict[str, Path]:
    """Every layout whose local settings file is the project's own, on every platform."""
    plain = root / "plain"
    plain.mkdir(parents=True)
    garbage = root / "garbage"
    garbage.mkdir()
    (garbage / GIT_DIRNAME).write_text("this is not a gitdir pointer\n", encoding="utf-8")
    store_without_commondir = root / "store-without-commondir" / GIT_DIRNAME
    store_without_commondir.mkdir(parents=True)
    bare_gitdir = root / "bare.git" / "worktrees" / "x"
    bare_gitdir.mkdir(parents=True)
    (bare_gitdir / "commondir").write_text("../..\n", encoding="utf-8")
    separate = root / "separate"
    separate_store = root / "separate-store" / GIT_DIRNAME
    separate_store.parent.mkdir()  # git refuses a separate git dir whose parent does not exist
    _git(
        cwd=root, no_hooks=no_hooks, args=["init", "-q", "--separate-git-dir", separate_store.as_posix(), str(separate)]
    )
    assert (separate / GIT_DIRNAME).is_file(), "git init --separate-git-dir writes a gitdir file"
    assert not (separate_store / "commondir").exists(), "a separate git dir has no commondir"
    return {
        "a directory with no .git": plain,
        "a .git file holding garbage": garbage,
        "a .git file naming a missing git dir": _gitdir_file(
            project=root / "dangling", gitdir=root / "missing" / GIT_DIRNAME / "worktrees" / "x"
        ),
        "a git dir without commondir": _gitdir_file(project=root / "no-commondir", gitdir=store_without_commondir),
        "a common dir not named .git": _gitdir_file(project=root / "bare-worktree", gitdir=bare_gitdir),
        "a main checkout made with --separate-git-dir": separate,
    }


def test_the_local_settings_file_of_a_linked_worktree(tmp_path: Path) -> None:
    """The main checkout's own file; for its linked worktree the main checkout's file on POSIX (Claude Code keeps
    the local file there) and the worktree's own on Windows; every other layout keeps the project's own file. The
    worktree's refs fingerprint is the main checkout's."""
    # git is a prerequisite of the framework, so its absence is a FAILURE of this suite, never a skip.
    assert shutil.which("git") is not None, "git must be on PATH: the scratch repositories are real ones"
    no_hooks = tmp_path / "no-hooks"
    no_hooks.mkdir()
    main = tmp_path / "main"
    main.mkdir()
    linked = tmp_path / "linked"
    _git(cwd=main, no_hooks=no_hooks, args=["init", "-q"])
    (main / "README.md").write_text("scratch\n", encoding="utf-8")
    _git(cwd=main, no_hooks=no_hooks, args=["add", "README.md"])
    _git(cwd=main, no_hooks=no_hooks, args=["commit", "-q", "-m", "scratch"])
    _git(cwd=main, no_hooks=no_hooks, args=["update-ref", "refs/remotes/origin/main", "HEAD"])
    _git(cwd=main, no_hooks=no_hooks, args=["worktree", "add", "--detach", str(linked)])
    assert (linked / GIT_DIRNAME).is_file(), "a linked worktree's .git is a gitdir file"

    fingerprint = lib.refs_fingerprint(project_dir=linked)
    assert fingerprint is not None, "a linked worktree has a refs fingerprint"
    assert fingerprint == lib.refs_fingerprint(project_dir=main), "the worktree reads the main checkout's refs"

    own = _own_file_layouts(root=tmp_path / "layouts", no_hooks=no_hooks)
    assert hasattr(lib, "local_settings_file"), "hooklib defines `local_settings_file` (design D1)"
    assert lib.local_settings_file(project_dir=main).resolve() == _settings_of(root=main), "the main checkout's own"
    expected = linked if WINDOWS else main
    assert lib.local_settings_file(project_dir=linked).resolve() == _settings_of(root=expected), (
        "a linked worktree: its own file on Windows, the main checkout's on macOS and Linux"
    )
    for label, project in own.items():
        assert lib.local_settings_file(project_dir=project).resolve() == _settings_of(root=project), (
            f"{label}: the project's own local settings file"
        )


# =========================================================================================================
# Unchanged: the interpreter for project scripts (UB-4)
# =========================================================================================================


def test_python_interpreter_is_unchanged(tmp_path: Path) -> None:
    """The venv interpreter when `venv/Scripts/python.exe` or `venv/bin/python` is a file under the project (the
    Windows layout first, on every platform), else the running interpreter."""
    bare = tmp_path / "bare"
    bare.mkdir()
    assert lib.python_interpreter(project_dir=bare) == sys.executable, "no venv: the running interpreter"
    layouts: Dict[str, Tuple[List[Path], Path]] = {
        "posix-venv": ([VENV_POSIX], VENV_POSIX),
        "windows-venv": ([VENV_WINDOWS], VENV_WINDOWS),
        "both-venv-layouts": ([VENV_POSIX, VENV_WINDOWS], VENV_WINDOWS),
    }
    for label, (files, chosen) in layouts.items():
        project = tmp_path / label
        for relative in files:
            (project / relative).parent.mkdir(parents=True, exist_ok=True)
            (project / relative).write_text("", encoding="utf-8")
        assert lib.python_interpreter(project_dir=project) == str(project / chosen), label
    hollow = tmp_path / "hollow"
    (hollow / VENV_POSIX).mkdir(parents=True)
    (hollow / VENV_WINDOWS).mkdir(parents=True)
    assert lib.python_interpreter(project_dir=hollow) == sys.executable, "a directory is not an interpreter"


# =========================================================================================================
# write_json_atomic: the key order and the failed replace (design D3 step 4)
# =========================================================================================================


def test_write_json_atomic_keeps_insertion_order_when_asked(tmp_path: Path) -> None:
    """`sort_keys=False` writes the keys in insertion order, at every level."""
    assert "sort_keys" in inspect.signature(lib.write_json_atomic).parameters, (
        "write_json_atomic takes a `sort_keys` keyword (design D3)"
    )
    target = tmp_path / "settings.local.json"
    assert lib.write_json_atomic(path=target, data=UNSORTED, sort_keys=False) is True
    text = target.read_text(encoding="utf-8")
    assert text == json.dumps(UNSORTED, indent=2) + "\n", "the same format as the sorted write, keys unsorted"
    loaded = json.loads(text)
    assert list(loaded) == ["zeta", "alpha"]
    assert list(loaded["alpha"]) == ["yankee", "bravo"]


def test_write_json_atomic_sorts_keys_by_default(tmp_path: Path) -> None:
    """Without the keyword the keys are sorted, as every existing caller relies on."""
    target = tmp_path / "state.json"
    assert lib.write_json_atomic(path=target, data=UNSORTED) is True
    text = target.read_text(encoding="utf-8")
    assert text == json.dumps(UNSORTED, indent=2, sort_keys=True) + "\n"
    loaded = json.loads(text)
    assert list(loaded) == ["alpha", "zeta"]
    assert list(loaded["alpha"]) == ["bravo", "yankee"]


def test_write_json_atomic_removes_its_temp_file_when_the_replace_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed replace returns False, leaves the target as it was, and leaves no temp file beside it."""
    directory = tmp_path / "out"
    directory.mkdir()
    target = directory / "settings.local.json"
    target.write_text(ORIGINAL_JSON, encoding="utf-8")

    def refuse(*args: object, **kwargs: object) -> None:
        raise OSError("replace refused")

    monkeypatch.setattr(os, "replace", refuse)
    written = lib.write_json_atomic(path=target, data=UNSORTED)
    monkeypatch.undo()
    assert written is False, "a failed replace is reported as False"
    assert target.read_text(encoding="utf-8") == ORIGINAL_JSON, "the target stays as it was"
    left = sorted(entry.name for entry in directory.iterdir())
    assert left == [target.name], f"no temp file is left beside the target, found {left}"
