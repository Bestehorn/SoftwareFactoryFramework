"""The issue-filing gate (gate_filing): 0 = allow the command, 2 = block it.

A corpus-style suite in both directions over REAL body files written under `tmp_path`. The gate must read the
body-file argument as the shell passes it to the wrapper: a quoted path (every absolute path in a checkout whose
directory name holds a space needs quotes — measured as a block of a provenance-complete create call), a path
with a space, an `=`-joined value, the `-F` / `--description-file` spellings, a flag that the title merely
MENTIONS (measured as a fail-open of a provenance-free body), the LAST occurrence of a repeated flag (argparse
and pflag keep it), and only the first create call's own words when a later chained command — after `&&`, `;`,
`|` or an unquoted newline — passes a flag of its own. A create word counts only as the subcommand of a wrapper,
`gh` or `glab` call (#188): a double-quoted `"create-issue"` there is still the create call, while a create word in a
search phrase, a comment body, a commit message or `call issues/create-issue-artifact` creates no issue. Provenance
is read from the create call's own body only, a relative body file in the directory a preceding `cd` names, and a
`bash -c` string or a `$(...)` substitution is judged as a command; the launcher spawn at the end is the end-to-end
check.
`Origin: framework-release`, the update issue's own value (#93 design D1), is allowed in the body the update steps
render, written here as text because this suite is installed where `src/payload/` does not exist; every other
provenance decision stays as it was. The hold issue's body (#95 design D7) is allowed the same way, also as text.
In a clone whose mode record says `no-commit` and whose root record binds no companion (#172 AC-1.3, #186 UB-2) every
create call is refused, whatever its provenance, and with no record or a `committed` one every decision above stays as
it is (UB-1). In companion mode (#186 AC-4.2: a `no-commit` record and a root record naming a companion checkout) a
wrapper create is judged by its provenance as with no record, and a `gh`/`glab` create or an unsplittable command
holding a create word is still refused as no-commit.
Standard library + pytest only; Python 3.9 compatible.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import pytest

import gate_filing
import hooklib
import hooks

HOOKS_DIR = Path(__file__).resolve().parent.parent
ALLOW = 0
BLOCK = 2

GOOD = "good.md"
BAD = "bad.md"
SPAWNED = "spawned.md"
MISSING = "missing.md"
#: Provenance-free body files whose names hold a character `shlex` treats specially by default: `#` starts a
#: comment and `+` is no word character. Bash passes each name whole, and so does the wrapper's parser.
HASH_NAMED = "notes#1.md"
PLUS_NAMED = "bad+1.md"
#: A directory whose name carries a space, as a real checkout path does; its files are named absolute and quoted.
SPACED_DIR = "Code Workspace"
#: The directory a `cd` names before a create call, holding body files the project's top does not hold.
CD_DIR = "issue-wt"
REL_GOOD = "rel-good.md"
REL_BAD = "rel-bad.md"
#: A directory literally named `$WT`, holding `rel-bad.md`: the shell expands `cd "$WT"`, so the gate never reads it.
EXPANDING_DIR = "$WT"

PROVENANCE_COMPLETE = (
    "A body that carries every required provenance line.\n"
    "Origin: human-request\n"
    "Subject: process\n"
    "Filing-rationale: HUMAN-REQUEST — test\n"
)
PROVENANCE_FREE = "A plain issue body with no provenance lines at all.\n"
SPAWNED_WITHOUT_FROM = "Origin: spawned-discovery\nSubject: process\nFiling-rationale: OUT-OF-SCOPE — test\n"

BLOCK_MARKER = "BLOCKED by issue-filing-gate"
NOT_READABLE_MARKER = "is not readable from here"
INDIRECT_MARKER = "assembled from a source this hook cannot read"
NOT_READABLE_VALUE_RE = re.compile(r"--body-file '(?P<value>[^']*)' is not readable from here")

GITHUB_WRAPPER = "python scripts/github_wrapper.py"
GITLAB_WRAPPER = "python scripts/gitlab_wrapper.py"
CREATE = GITHUB_WRAPPER + ' create-issue --title "t"'
#: A create call without double quotes, to stand inside a double-quoted `bash -c` string.
PLAIN_CREATE = GITHUB_WRAPPER + " create-issue --title t"
TITLE_MENTION = GITHUB_WRAPPER + ' create-issue --title "fix --body-file parsing"'
COMMENT = GITHUB_WRAPPER + " comment-issue 5"
#: A `call` whose operation id holds `create-issue` inside a longer word: it creates an artifact, never an issue.
CALL_CREATE_ISSUE_ARTIFACT = GITHUB_WRAPPER + " call issues/create-issue-artifact --path issue_number=5"
PROVENANCE_ARGUMENT = '"Origin: human-request\nSubject: process\nFiling-rationale: HUMAN-REQUEST — test"'
INLINE_PROVENANCE = "--body " + PROVENANCE_ARGUMENT
#: The three provenance lines on one line, as a title could carry them.
PROVENANCE_ONE_LINE = "Origin: human-request Subject: process Filing-rationale: HUMAN-REQUEST — test"
#: A trailing comment holding an apostrophe: bash drops the comment, apostrophe and all, and so does the gate's
#: lexer (the `shlex` reader before #188 raised on it as an unclosed quote).
APOSTROPHE_COMMENT = "  # don't"
#: An unclosed double quote: the command cannot be split into words, so the raw-text judgement decides.
UNCLOSED_QUOTE = ' --label "wip'
#: A commit message passed through a heredoc inside a substitution, holding a create word and one apostrophe.
HEREDOC_COMMIT = "git commit -m \"$(cat <<'EOF'\nTeach the gate's create-issue judgement\nEOF\n)\""
#: A provenance-free `gh` create call: it reaches no wrapper, so only the program position finds it.
GH_PLAIN = "gh issue create -t t -b plain"
#: The outcomes of a command the lexer cannot split, besides a refusal (`BLOCK_MARKER`) and the two notes.
SILENT = "allowed without a note"
VERIFIED = "allowed after reading the provenance"


def decide(command: str, tmp_path: Path) -> hooklib.Decision:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    ctx = hooklib.Context(
        hooklib.Payload.parse(json.dumps(payload)), environ={}, hooks_dir=Path(HOOKS_DIR), cwd=Path(tmp_path)
    )
    return gate_filing.run(ctx)


def _write(path: Path, text: str) -> None:
    """UTF-8 with LF line ends, written as bytes so the platform cannot rewrite them."""
    path.write_bytes(text.encode("utf-8"))


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """The project directory (`tmp_path`, the gate's process cwd) holding every readable body file, relative
    names at its top and quoted absolute names inside a subdirectory whose name carries a space, the `cd`
    directory holding `rel-good.md` and `rel-bad.md` alone, and a directory named `$WT` holding `rel-bad.md`.
    `missing.md` is deliberately never written."""
    spaced = tmp_path / SPACED_DIR
    spaced.mkdir()
    for directory in (tmp_path, spaced):
        _write(directory / GOOD, PROVENANCE_COMPLETE)
        _write(directory / BAD, PROVENANCE_FREE)
    _write(tmp_path / SPAWNED, SPAWNED_WITHOUT_FROM)
    _write(tmp_path / HASH_NAMED, PROVENANCE_FREE)
    _write(tmp_path / PLUS_NAMED, PROVENANCE_FREE)
    cd_dir = tmp_path / CD_DIR
    cd_dir.mkdir()
    _write(cd_dir / REL_GOOD, PROVENANCE_COMPLETE)
    _write(cd_dir / REL_BAD, PROVENANCE_FREE)
    expanding = tmp_path / EXPANDING_DIR
    expanding.mkdir()
    _write(expanding / REL_BAD, PROVENANCE_FREE)
    return tmp_path


def render(template: str, project: Path) -> str:
    """Fill `{good}`, `{bad}` and `{missing}` with the POSIX absolute paths inside the spaced subdirectory, and
    `{cd_dir}` with the `cd` directory's."""
    spaced = project / SPACED_DIR
    return template.format(
        good=(spaced / GOOD).as_posix(),
        bad=(spaced / BAD).as_posix(),
        missing=(spaced / MISSING).as_posix(),
        cd_dir=(project / CD_DIR).as_posix(),
    )


def assert_verified_allow(decision: hooklib.Decision, command: str) -> None:
    """An allow that VERIFIED the provenance: exit 0 and neither fail-open note."""
    assert decision.exit_code == ALLOW, f"wrongly refused: {command!r}\n{decision.stderr}"
    assert NOT_READABLE_MARKER not in decision.stderr, decision.stderr
    assert INDIRECT_MARKER not in decision.stderr, decision.stderr


def assert_block(decision: hooklib.Decision, command: str) -> None:
    assert decision.exit_code == BLOCK, f"not blocked: {command!r}\n{decision.stderr}"
    assert BLOCK_MARKER in decision.stderr, decision.stderr


# ---------------------------------------------------------------------------------------------------------
# the ALLOW direction: a provenance-complete body file in every spelling the shell accepts
# ---------------------------------------------------------------------------------------------------------

ALLOW_TEMPLATES = (
    ("double-quoted-absolute-path-with-space", CREATE + ' --body-file "{good}"'),
    ("single-quoted-absolute-path-with-space", CREATE + " --body-file '{good}'"),
    ("equals-joined-double-quoted", CREATE + ' --body-file="{good}"'),
    ("equals-joined-unquoted-relative", CREATE + " --body-file=" + GOOD),
    ("unquoted-relative", CREATE + " --body-file " + GOOD),
    ("gh-dash-F-double-quoted", 'gh issue create --title "t" -F "{good}"'),
    ("gh-dash-F-unquoted-relative", "gh issue create -t t -F " + GOOD),
    ("glab-description-file-double-quoted", 'glab issue create --title "t" --description-file "{good}"'),
    # a REAL backslash then a REAL newline: bash's unquoted line continuation, removed before the words are split
    (
        "backslash-newline-continuation",
        "python scripts/github_wrapper.py create-issue --title t \\\n--body-file " + GOOD,
    ),
    ("backslash-crlf-continuation", CREATE + " --body-file \\\r\n" + GOOD),
    ("issue-create-split-by-continuation", "gh issue \\\ncreate --title t -F " + GOOD),
    ("repeated-flag-last-provenance-complete", CREATE + ' --body-file "{bad}" --body-file "{good}"'),
    (
        "then-and-chained-comment-call-provenance-free",
        CREATE + " --body-file " + GOOD + " && " + COMMENT + " --body-file " + BAD,
    ),
    (
        "then-semicolon-chained-git-commit-dash-F-provenance-free",
        CREATE + " --body-file " + GOOD + "; git commit -F " + BAD,
    ),
    (
        "then-or-chained-comment-provenance-free",
        CREATE + " --body-file " + GOOD + " || " + COMMENT + " --body-file " + BAD,
    ),
    ("then-piped-to-tee-dash-F-provenance-free", CREATE + " --body-file " + GOOD + " | tee -F " + BAD),
    # a REAL newline with no backslash before it: a command separator, not a continuation
    (
        "then-newline-separated-comment-provenance-free",
        CREATE + " --body-file " + GOOD + "\n" + COMMENT + " --body-file " + BAD,
    ),
    ("redirect-2-to-1-then-flag", CREATE + " 2>&1 --body-file " + GOOD),
    (
        "gh-chained-gh-comment-provenance-free",
        'gh issue create --title "t" -F ' + GOOD + " && gh issue comment 5 -F " + BAD,
    ),
    ("create-issue-inside-a-longer-word-reads-all-words", "python my-create-issue-tool.py --body-file " + GOOD),
    (
        "create-after-a-pipe",
        "python render.py | python scripts/github_wrapper.py create-issue -t t --body-file " + GOOD,
    ),
    ("inline-provenance-in-body", CREATE + " " + INLINE_PROVENANCE),
    ("inline-provenance-and-a-provenance-free-file", CREATE + " " + INLINE_PROVENANCE + " --body-file " + BAD),
    # the inline spellings of gh (`-b`), glab (`-d`) and the GitLab wrapper (`--description`, `=`-joined)
    ("gh-dash-b-inline-provenance", "gh issue create -t t -b " + PROVENANCE_ARGUMENT),
    ("glab-dash-d-inline-provenance", "glab issue create -t t -d " + PROVENANCE_ARGUMENT),
    (
        "gitlab-wrapper-description-equals-inline-provenance",
        GITLAB_WRAPPER + " issue create --title t --description=" + PROVENANCE_ARGUMENT,
    ),
    # #188 AC-3: a relative body file is read in the directory a preceding `cd` names
    ("cd-into-the-directory-holding-the-body-file", "cd " + CD_DIR + " && " + CREATE + " --body-file " + REL_GOOD),
    (
        "absolute-cd-then-activate-then-create",
        'cd "{cd_dir}" && source venv/Scripts/activate && ' + CREATE + " --body-file " + REL_GOOD,
    ),
    # #188 UB-3: a command string is judged as the command it is, to a nesting depth of 3
    ("bash-c-string-with-a-provenance-complete-body-file", "bash -c '" + PLAIN_CREATE + " --body-file " + GOOD + "'"),
    ("eval-nested-three-deep-provenance-complete", "eval eval eval " + PLAIN_CREATE + " --body-file " + GOOD),
    # #188 rework 1: a `#` inside a word starts no comment, a continuation inside a word joins it, `$'...'` decodes
    ("hash-inside-a-word-starts-no-comment", CREATE + " --label a#b --body-file " + GOOD),
    ("continuation-inside-the-flag-word", CREATE + " --body-fi\\\nle " + GOOD),
    (
        "ansi-c-quoted-inline-provenance",
        "gh issue create -t t -b $'Origin: human-request\\nSubject: process\\nFiling-rationale: HUMAN-REQUEST — test'",
    ),
)


@pytest.mark.parametrize("template", [t for _, t in ALLOW_TEMPLATES], ids=[i for i, _ in ALLOW_TEMPLATES])
def test_a_provenance_complete_body_is_allowed_in_every_spelling(project: Path, template: str) -> None:
    command = render(template, project)
    assert_verified_allow(decide(command, project), command)


@pytest.mark.parametrize(
    "command",
    [
        "python scripts/github_wrapper.py get-issue 569",
        "python scripts/github_wrapper.py comment-issue 5 --body-file " + BAD,
        'grep -n "create-issue --body-file" scripts/github_wrapper.py',
        'echo "gh issue create -F body.md"',
        "git grep -n 'issue create' -- .claude",
        "",
        CALL_CREATE_ISSUE_ARTIFACT + " -f name=plan -f body=text",
        # #188 AC-1: a create word that is no create call's subcommand creates nothing
        GITHUB_WRAPPER + ' issue search "issue create"',
        GITHUB_WRAPPER + " issue search 'create-issue body'",
        COMMENT + ' --body "the create-issue call failed"',
        GITLAB_WRAPPER + " issue comment 5 --body 'run issue create later'",
        'git commit -m "Teach create-issue to read a body file"',
        "python scripts/memory_compile.py search create-issue",
        "bash -c 'echo gh issue create'",
        # #188 rework 1: a heredoc inside a substitution ends at its delimiter, its apostrophe no quote
        HEREDOC_COMMIT,
        "eval eval eval echo create-issue",
        'git commit -m "scripts/github_wrapper.py create-issue reads a body file"',
        # #188 rework 2: a `case` pattern's `)` and a subshell's closing `)` close no substitution; `$((...))` runs no
        # command and holds no heredoc
        'git commit -m "$(case $v in a) echo "it\'s create-issue";; esac)"',
        'git commit -m "$( (echo a); echo "it\'s create-issue")"',
        'X=$((1<<2)); git commit -m "create-issue reads files"',
        # a `$((` with no matching `))` is a substitution whose command opens with a subshell, as bash reads it
        'git commit -m "$((echo a); echo "it\'s create-issue")"',
        # a nested `${...}` and an escaped `}` close no parameter: the default below is one word, and runs nothing
        "N=${X:-${Y} ; gh issue create -t t -b plain}",
        "N=${X:-\\} ; gh issue create -t t -b plain}",
        # #188 verify 03: a `case` argument opens no case statement; `$((...))` inside a substitution ends at its `))`;
        # four parameters in a row leave the parameter reader at depth zero
        'N=$(grep -c case notes.md); git commit -m "create-issue fix"',
        'for i in $(seq 1 $((n-1))); do echo "create-issue $i"; done',
        'cp "${SRC}" "${DST}" && echo "${A}" "${B}" && git commit -m "create-issue fix"',
    ],
    ids=[
        "non-create-wrapper-call",
        "comment-call-with-provenance-free-file",
        "grep",
        "echo",
        "git-grep",
        "empty",
        "call-create-issue-artifact",
        "wrapper-search-for-the-issue-create-phrase",
        "wrapper-search-for-the-create-issue-word",
        "comment-body-naming-create-issue",
        "gitlab-comment-body-naming-issue-create",
        "commit-message-naming-create-issue",
        "ledger-search-for-create-issue",
        "shell-string-echoing-issue-create",
        "commit-message-from-a-heredoc-in-a-substitution",
        "three-evals-deep-echoing-create-issue",
        "commit-message-naming-the-wrapper-and-create-issue",
        "commit-message-from-a-case-in-a-substitution",
        "commit-message-from-a-subshell-in-a-substitution",
        "commit-message-after-an-arithmetic-shift",
        "commit-message-from-a-subshell-opening-a-substitution",
        "create-words-after-a-nested-parameter-inside-a-default",
        "create-words-after-an-escaped-brace-inside-a-default",
        "commit-message-after-a-case-argument-in-a-substitution",
        "create-words-echoed-after-arithmetic-in-a-substitution",
        "commit-message-after-four-parameters",
    ],
)
def test_a_command_that_creates_nothing_is_allowed_without_a_note(project: Path, command: str) -> None:
    decision = decide(command, project)
    assert decision.exit_code == ALLOW, decision.stderr
    assert decision.stderr == ""


def test_a_non_string_command_reads_as_empty_and_is_allowed(project: Path) -> None:
    payload = {"tool_name": "Bash", "tool_input": {"command": ["gh", "issue", "create"]}}
    ctx = hooklib.Context(hooklib.Payload.parse(json.dumps(payload)), environ={}, hooks_dir=HOOKS_DIR, cwd=project)
    assert gate_filing.run(ctx).exit_code == ALLOW


# ---------------------------------------------------------------------------------------------------------
# the ALLOW direction, fail-open: a body this gate cannot read is allowed WITH the note that says so
# ---------------------------------------------------------------------------------------------------------


def test_a_quoted_missing_file_fails_open_and_names_the_value_without_its_quotes(project: Path) -> None:
    command = render(CREATE + ' --body-file "{missing}"', project)
    decision = decide(command, project)
    assert decision.exit_code == ALLOW, decision.stderr
    named = NOT_READABLE_VALUE_RE.search(decision.stderr)
    assert named is not None, decision.stderr
    assert named.group("value") == (project / SPACED_DIR / MISSING).as_posix()
    assert '"' not in named.group("value")


def test_an_unquoted_missing_file_fails_open(project: Path) -> None:
    decision = decide(CREATE + " --body-file " + MISSING, project)
    assert decision.exit_code == ALLOW, decision.stderr
    assert f"--body-file '{MISSING}' {NOT_READABLE_MARKER}" in decision.stderr


@pytest.mark.parametrize(
    "command",
    [
        CREATE + ' --body "$(cat notes.md)"',
        CREATE + ' --body "$BODY"',
        CREATE + " --body \"$(cat <<'EOF'\nplain\nEOF\n)\"",
        CREATE + ' --body "${BODY}"',
        CREATE + " --body $BODY",
        CREATE + " --body `cat notes.md`",
        # the shell removes the backslash before `$` inside backticks, so the inner body expands
        "N=`gh issue create -t t -b \\$HOME`",
    ],
    ids=[
        "command-substitution",
        "variable",
        "heredoc",
        "braced-variable",
        "unquoted-variable",
        "unquoted-backtick",
        "escaped-dollar-inside-a-backtick",
    ],
)
def test_an_indirectly_assembled_body_fails_open_with_the_indirect_note(project: Path, command: str) -> None:
    decision = decide(command, project)
    assert decision.exit_code == ALLOW, decision.stderr
    assert INDIRECT_MARKER in decision.stderr


@pytest.mark.parametrize(
    "template",
    [
        CREATE + ' --body-file "{good}',
        'python scripts/github_wrapper.py create-issue --title "unterminated --body-file',
        CREATE + " --body-file <(python render.py)",
        'cd "$WT" && ' + CREATE + " --body-file " + GOOD,
        'cd "$WT" && ' + CREATE + " --body-file " + REL_BAD,
        'cd "$WT" && cd ' + CD_DIR + " && " + CREATE + " --body-file " + REL_BAD,
    ],
    ids=[
        "unclosed-double-quote-around-the-value",
        "standalone-flag-at-the-end-of-an-unclosed-quote",
        "process-substitution-is-read-as-a-file-name",
        "relative-body-file-after-a-cd-whose-directory-expands",
        "an-expanding-cd-is-not-followed-into-a-directory-of-that-name",
        "a-relative-cd-after-an-expanding-one-stays-unknown",
    ],
)
def test_a_body_file_value_this_gate_cannot_resolve_fails_open(project: Path, template: str) -> None:
    """an unsplittable command's quoted or absent value, a value that names no file, or a relative value after a
    `cd` whose directory expands (#188 AC-3) — even where a directory literally named `$WT` holds that file, and
    after a relative `cd` from there — is the not-readable note"""
    decision = decide(render(template, project), project)
    assert decision.exit_code == ALLOW, decision.stderr
    assert NOT_READABLE_MARKER in decision.stderr


# ---------------------------------------------------------------------------------------------------------
# the BLOCK direction: a provenance-free body the gate CAN read, however the flag is spelled or placed
# ---------------------------------------------------------------------------------------------------------

BLOCK_TEMPLATES = (
    ("double-quoted-absolute-path-with-space", CREATE + ' --body-file "{bad}"'),
    ("single-quoted-absolute-path-with-space", CREATE + " --body-file '{bad}'"),
    ("equals-joined-double-quoted", CREATE + ' --body-file="{bad}"'),
    ("equals-joined-unquoted-relative", CREATE + " --body-file=" + BAD),
    ("unquoted-relative", CREATE + " --body-file " + BAD),
    ("gh-dash-F-unquoted", "gh issue create --title t -F " + BAD),
    ("glab-description-file-quoted", 'glab issue create --title "t" --description-file "{bad}"'),
    ("issue-create-split-by-continuation", "gh issue \\\ncreate --title t -F " + BAD),
    ("repeated-flag-last-provenance-free", CREATE + ' --body-file "{good}" --body-file "{bad}"'),
    (
        "then-and-chained-comment-provenance-complete",
        CREATE + ' --body-file "{bad}" && ' + COMMENT + ' --body-file "{good}"',
    ),
    (
        "then-and-chained-second-create-provenance-complete",
        CREATE + ' --body-file "{bad}" && ' + CREATE + ' --body-file "{good}"',
    ),
    (
        "then-newline-separated-comment-provenance-complete",
        CREATE + " --body-file " + BAD + "\n" + COMMENT + ' --body-file "{good}"',
    ),
    (
        "then-piped-comment-provenance-complete",
        CREATE + " --body-file " + BAD + " | " + COMMENT + " --body-file " + GOOD,
    ),
    ("good-then-redirect-2-to-1-then-last-flag-bad", CREATE + ' --body-file "{good}" 2>&1 --body-file ' + BAD),
    ("name-with-hash", CREATE + " --body-file " + HASH_NAMED),
    ("name-with-plus", CREATE + " --body-file " + PLUS_NAMED),
    ("title-mentions-the-flag-real-body-provenance-free", TITLE_MENTION + " --body-file " + BAD),
    ("title-mentions-the-flag-no-body-file", TITLE_MENTION + ' --body "plain text"'),
    ("inline-body-without-provenance", CREATE + ' --body "plain text"'),
    # a quote is no word character: the double-quoted create word is the create call the shell passes
    ("quoted-create-word", 'python scripts/github_wrapper.py "create-issue" --title "t" --body "plain text"'),
    ("no-body-at-all", "gh issue create --title t"),
    ("flag-as-the-last-word", CREATE + " --body-file"),
    (
        "repeated-flag-last-as-last-word-after-provenance-complete-file",
        CREATE + " --body-file " + GOOD + " --body-file",
    ),
    ("create-after-a-pipe", "python render.py | python scripts/github_wrapper.py create-issue -t t --body-file " + BAD),
    ("second-line-starts-with-a-text-tool", CREATE + " --body-file " + BAD + "\ngrep -n x y"),
    # a trailing comment holding an apostrophe is dropped, as bash drops it: the words before it decide
    ("comment-with-apostrophe-provenance-free-file", CREATE + " --body-file " + BAD + APOSTROPHE_COMMENT),
    (
        "comment-with-apostrophe-repeated-flag-last-provenance-free",
        CREATE + " --body-file " + GOOD + " --body-file " + BAD + APOSTROPHE_COMMENT,
    ),
    (
        "comment-with-apostrophe-dash-F-inside-a-label-is-no-flag",
        CREATE + " --label wip-F " + GOOD + APOSTROPHE_COMMENT,
    ),
    (
        "comment-with-apostrophe-body-file-inside-a-label-is-no-flag",
        CREATE + " --label wip--body-file --body plain" + APOSTROPHE_COMMENT,
    ),
    # #188 UB-4: a command that cannot be split into words keeps the raw-text judgement
    ("unsplittable-unclosed-quote-after-a-provenance-free-file", CREATE + " --body-file " + BAD + UNCLOSED_QUOTE),
    # #188 AC-2: the create call's own body decides, whatever the title, a leading or a chained command holds
    ("backtick-in-the-title", GITHUB_WRAPPER + ' create-issue --title "fix the `x` call" --body-file ' + BAD),
    ("after-an-echo", "echo x && " + CREATE + " --body-file " + BAD),
    ("after-a-printf-writing-the-body-file", "printf 'x' > " + BAD + " && " + CREATE + " --body-file " + BAD),
    (
        "provenance-only-in-the-title",
        GITHUB_WRAPPER + ' create-issue --title "' + PROVENANCE_ONE_LINE + '" --body-file ' + BAD,
    ),
    (
        "provenance-only-in-a-chained-comment",
        CREATE + " --body-file " + BAD + " && " + COMMENT + " " + INLINE_PROVENANCE,
    ),
    # every create call is judged: the second one's body lacks the lines
    ("second-create-call-provenance-free", CREATE + " --body-file " + GOOD + " && " + CREATE + " --body-file " + BAD),
    # #188 AC-3: the `cd` directory's body file is read; a `cd` inside a subshell moves nothing after it
    (
        "cd-into-the-directory-holding-a-provenance-free-body-file",
        "cd " + CD_DIR + " && " + CREATE + " --body-file " + REL_BAD,
    ),
    (
        "absolute-cd-then-activate-then-create-provenance-free",
        'cd "{cd_dir}" && source venv/Scripts/activate && ' + CREATE + " --body-file " + REL_BAD,
    ),
    ("cd-inside-a-subshell-moves-nothing", "(cd " + CD_DIR + ") && " + CREATE + " --body-file " + BAD),
    # #188 AC-4: an expansion outside the body is no indirection of the body
    ("single-quoted-inline-body-with-a-backtick", CREATE + " --body 'plain `x` text'"),
    (
        "after-a-heredoc-feeding-another-command",
        "cat > notes.md <<'EOF'\nsome notes, don't\nEOF\n" + CREATE + " --body-file " + BAD,
    ),
    # #188 UB-3: a create call inside a command string; one nested past the depth limit gets the raw-text judgement
    ("inside-a-bash-c-string", 'bash -c "' + PLAIN_CREATE + " --body 'plain'\""),
    ("inside-an-sh-lc-string", 'sh -lc "' + PLAIN_CREATE + " --body 'plain'\""),
    ("inside-an-eval", "eval " + PLAIN_CREATE + " --body-file " + BAD),
    ("inside-a-powershell-command", 'powershell -NoProfile -Command "' + PLAIN_CREATE + " --body-file " + BAD + '"'),
    ("inside-a-cmd-c-string", 'cmd /c "' + PLAIN_CREATE + " --body-file " + BAD + '"'),
    ("nested-past-the-depth-limit", "eval eval eval eval " + PLAIN_CREATE + " --body-file " + BAD),
    # the launch forms the framework's agents use: each is a create call
    ("venv-interpreter-exe", "venv/Scripts/python.exe scripts/github_wrapper.py create-issue -t t --body-file " + BAD),
    ("py-launcher-with-a-version", "py -3 scripts/github_wrapper.py create-issue --title t --body-file " + BAD),
    ("interpreter-option-with-a-value", "python -X utf8 scripts/github_wrapper.py create-issue --body-file " + BAD),
    ("behind-timeout", "timeout 60 " + PLAIN_CREATE + " --body-file " + BAD),
    ("inside-an-if", "if " + PLAIN_CREATE + " --body-file " + BAD + "; then echo ok; fi"),
    # `render` formats every template, so the brace group's braces are doubled here
    ("inside-a-brace-group", "{{ " + PLAIN_CREATE + " --body-file " + BAD + "; }}"),
    ("script-run-directly", "./scripts/github_wrapper.py create-issue --title t --body-file " + BAD),
    ("assignment-and-env-prefix", "PYTHONUTF8=1 env " + PLAIN_CREATE + " --body-file " + BAD),
    ("windows-separator-in-the-script-path", "python scripts\\github_wrapper.py create-issue --body-file " + BAD),
    ("gitlab-wrapper-issue-create", GITLAB_WRAPPER + ' issue create --title t --description "plain text"'),
    # #188 rework 1: a create call inside a substitution is a command the shell runs, judged as one
    ("inside-a-command-substitution", "N=$(" + PLAIN_CREATE + " --body-file " + BAD + ")"),
    ("inside-a-backtick-substitution", "N=`" + GH_PLAIN + "`"),
    ("inside-a-substitution-in-double-quotes", 'echo "$(' + PLAIN_CREATE + " --body-file " + BAD + ')"'),
    ("inside-a-process-substitution", "cat <(" + PLAIN_CREATE + " --body-file " + BAD + ")"),
    ("inside-a-substitution-after-a-cd", "cd " + CD_DIR + " && N=$(" + PLAIN_CREATE + " --body-file " + REL_BAD + ")"),
    ("after-a-heredoc-commit-message-in-a-substitution", HEREDOC_COMMIT + " && " + CREATE + " --body-file " + BAD),
    (
        "quotes-backticks-and-parentheses-inside-a-substitution",
        CREATE + ' --title "$(echo \')\' "(" `echo x`)" --body-file ' + BAD,
    ),
    # an escaped quote keeps the double-quoted title open: the flag inside it is text
    (
        "escaped-quote-keeps-the-title-open",
        CREATE + " --body-file " + BAD + ' --title "a \\" --body-file ' + GOOD + ' \\""',
    ),
    # `gh`/`glab` at the program position, after assignments, reserved words and prefix commands with their options
    ("gh-inside-an-eval", "eval " + GH_PLAIN),
    ("gh-after-an-assignment", "GH_REPO=o/r " + GH_PLAIN),
    ("gh-inside-an-if", "if " + GH_PLAIN + "; then :; fi"),
    ("gh-behind-env", "env " + GH_PLAIN),
    ("gh-behind-env-with-an-option-value", "env -u X " + GH_PLAIN),
    ("gh-behind-nohup-time-and-command", "nohup time -p command " + GH_PLAIN),
    ("glab-behind-exec-with-a-name", "exec -a x glab issue create -t t -d plain"),
    # past the depth limit the raw-text judgement decides, whatever the innermost command is
    ("past-the-depth-limit-whatever-the-innermost-command", "eval eval eval eval echo create-issue"),
    # a quoted wrapper path holding a space after the interpreter: this checkout's own shape
    (
        "spaced-wrapper-path-after-the-interpreter",
        'python "/opt/Code Workspace/scripts/github_wrapper.py" create-issue --title t --body-file ' + BAD,
    ),
    # the comment rule: a `$` and an apostrophe in a trailing comment are neither indirection nor quote
    ("comment-holding-a-variable-after-a-provenance-free-file", CREATE + " --body-file " + BAD + "  # it's $HOME"),
    # #188 rework 2: a `case` pattern's `)` closes no substitution, at the top level a `)` closes nothing
    ("inside-a-case-inside-a-substitution", 'X="$(case $v in a) ' + GH_PLAIN + ';; esac)"'),
    (
        "wrapper-inside-a-case-inside-a-substitution",
        'X="$(case $v in a) ' + PLAIN_CREATE + " --body-file " + BAD + ';; esac)"',
    ),
    ("inside-a-parenthesised-case-pattern-inside-a-substitution", 'X="$(case $v in (a) ' + GH_PLAIN + ';; esac)"'),
    ("inside-a-top-level-case", "case $v in a) " + GH_PLAIN + ";; esac"),
    # `$((...))` is arithmetic: its `<<` is a shift, not a heredoc
    ("after-an-arithmetic-shift", "X=$((1<<2)); " + PLAIN_CREATE + " --body-file " + BAD),
    ("arithmetic-shift-in-the-title", GITHUB_WRAPPER + ' create-issue --title "item $((1<<n))" --body-file ' + BAD),
    ("inside-a-subshell-opening-a-substitution", "N=$((" + GH_PLAIN + "); true)"),
    # #188 verify 03: the pins above in their blocking direction, and a substitution or backtick inside `$((...))` runs
    ("after-a-case-argument-in-a-substitution", "N=$(grep -c case notes.md); " + GH_PLAIN),
    ("after-arithmetic-inside-a-substitution", 'X="$(echo $((1<<2)); ' + GH_PLAIN + ')"'),
    (
        "four-parameters-in-the-title",
        GITHUB_WRAPPER + ' create-issue --title "${{A}}${{B}}${{C}}${{D}}" --body-file ' + BAD,
    ),
    ("inside-a-substitution-inside-arithmetic", "N=$(( $(" + GH_PLAIN + " | wc -l) + 1 ))"),
    ("inside-a-backtick-inside-arithmetic", "N=$(( `" + GH_PLAIN + "` + 1 ))"),
    (
        "wrapper-inside-a-substitution-inside-arithmetic",
        "N=$(( $(" + PLAIN_CREATE + " --body-file " + BAD + ") + 1 ))",
    ),
    ("inside-a-parameter-inside-arithmetic", "N=$(( ${{X:-$(" + GH_PLAIN + ")}} + 1 ))"),
    # a substitution inside `${...}` runs; `render` formats every template, so its braces are doubled here
    ("inside-a-parameter-default", "N=${{X:-$(" + PLAIN_CREATE + " --body-file " + BAD + ")}}"),
    ("inside-a-double-quoted-parameter-default", 'N="${{X:-$(' + GH_PLAIN + ')}}"'),
    # the command string of a create call is judged too: its second create call lacks the lines
    (
        "second-create-call-in-the-eval-string-of-a-create-call",
        "eval " + PLAIN_CREATE + " --body-file " + GOOD + " ';' " + GH_PLAIN,
    ),
    ("a-command-of-only-a-redirection-from-a-process-substitution", "true; < <(" + GH_PLAIN + ")"),
)


@pytest.mark.parametrize("template", [t for _, t in BLOCK_TEMPLATES], ids=[i for i, _ in BLOCK_TEMPLATES])
def test_a_readable_provenance_free_body_is_blocked(project: Path, template: str) -> None:
    command = render(template, project)
    assert_block(decide(command, project), command)


@pytest.mark.parametrize(
    "template, outcome",
    [
        ('echo "create-issue', SILENT),
        ('ls "unclosed', SILENT),
        (CREATE + " " + INLINE_PROVENANCE + UNCLOSED_QUOTE, VERIFIED),
        (CREATE + " --body-file " + GOOD + UNCLOSED_QUOTE, VERIFIED),
        (CREATE + " --body-file " + MISSING + " " + INLINE_PROVENANCE + UNCLOSED_QUOTE, VERIFIED),
        (CREATE + " --body-file " + MISSING + UNCLOSED_QUOTE, NOT_READABLE_MARKER),
        (CREATE + ' --body "$(cat notes.md)"' + UNCLOSED_QUOTE, INDIRECT_MARKER),
        (CREATE + " --body-file " + BAD + " --label 'wip", BLOCK_MARKER),
        (CREATE + " --body-file " + BAD + " --label $'wip", BLOCK_MARKER),
        (CREATE + " --body-file " + BAD + " >", BLOCK_MARKER),
        (CREATE + " --body-file " + BAD + " <<EOF", INDIRECT_MARKER),
        (CREATE + " --body-file " + BAD + " <<EOF\nno delimiter line", INDIRECT_MARKER),
        # `render` formats every template, so the brace is doubled here
        (CREATE + " --body-file " + BAD + " --label ${{wip", INDIRECT_MARKER),
        (CREATE + " --body-file " + BAD + " --label `wip", INDIRECT_MARKER),
        (CREATE + " --body-file " + BAD + " --label $(wip", INDIRECT_MARKER),
    ],
    ids=[
        "text-tool-first",
        "no-create-word",
        "inline-provenance",
        "readable-provenance-complete-file",
        "unreadable-file-and-inline-provenance",
        "unreadable-file",
        "inline-substitution",
        "unclosed-single-quote",
        "unclosed-ansi-c-quote",
        "redirection-without-a-target",
        "heredoc-without-a-body",
        "heredoc-without-a-delimiter-line",
        "unclosed-braced-parameter",
        "unclosed-backtick",
        "unclosed-substitution",
    ],
)
def test_an_unsplittable_command_keeps_the_raw_text_judgement(project: Path, template: str, outcome: str) -> None:
    """#188 UB-4: each way a command cannot be split, and each outcome of the raw-text judgement it then gets"""
    command = render(template, project)
    decision = decide(command, project)
    if outcome == BLOCK_MARKER:
        assert_block(decision, command)
    elif outcome == VERIFIED:
        assert_verified_allow(decision, command)
    elif outcome == SILENT:
        assert decision.exit_code == ALLOW, decision.stderr
        assert decision.stderr == ""
    else:
        assert decision.exit_code == ALLOW, decision.stderr
        assert outcome in decision.stderr, decision.stderr


@pytest.mark.parametrize(
    "command",
    ["$(" * 1000, "<(" * 1000, "$((" * 300, '${x:-"' * 1000, "eval " * 1000 + "x", "(" * 5000 + ")" * 5000],
    ids=[
        "substitutions",
        "process-substitutions",
        "arithmetic",
        "double-quoted-parameter-defaults",
        "evals",
        "subshells",
    ],
)
def test_input_nested_far_past_the_depth_limit_still_gets_a_decision(project: Path, command: str) -> None:
    """#188 UB-3: nesting far past the depth limit is judged on its raw text (here: no create word, so allowed),
    never a RecursionError"""
    decision = decide(command, project)
    assert decision.exit_code == ALLOW, decision.stderr


def test_a_spawned_origin_without_spawned_from_is_blocked_naming_the_line(project: Path) -> None:
    decision = decide(CREATE + " --body-file " + SPAWNED, project)
    assert_block(decision, SPAWNED)
    assert "missing required provenance line(s): Spawned-from:" in decision.stderr


def test_the_refusal_names_every_missing_line_and_the_rule(project: Path) -> None:
    decision = decide(CREATE + ' --body "plain text"', project)
    assert_block(decision, "plain")
    assert "Origin: Subject: Filing-rationale:" in decision.stderr
    assert "issue-filing-discipline.md" in decision.stderr
    assert "issue-intake agent" in decision.stderr, "the refusal names the delegate that emits the lines"


def test_a_crlf_payload_is_read_like_an_lf_one(project: Path) -> None:
    assert_block(decide(CREATE + " --body-file " + BAD + "\r\necho done\r\n", project), BAD)
    good = CREATE + " --body-file " + GOOD + "\r\n" + COMMENT + " --body-file " + BAD + "\r\n"
    assert_verified_allow(decide(good, project), good)


# ---------------------------------------------------------------------------------------------------------
# the body-file reader on its own: which words decide
# ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "command, expected",
    [
        (CREATE + ' --body-file "a b/c.md"', (True, "a b/c.md")),
        (CREATE + " --body-file=a.md", (True, "a.md")),
        (CREATE + " -F a.md -F b.md", (True, "b.md")),
        (CREATE + " -F a.md && x -F b.md", (True, "a.md")),
        (CREATE + " -F a.md\nx -F b.md", (True, "a.md")),
        (CREATE + " 2>&1 -F a.md", (True, "a.md")),
        (CREATE + " &>log -F a.md", (True, "a.md")),
        (CREATE + " --body-file", (False, "")),
        (CREATE + " --body x", (False, "")),
        ("x -F a.md", (False, "")),
        (TITLE_MENTION + " --body x", (False, "")),
        (CREATE + " -F a.md  # don't", (True, "a.md")),
        (CREATE + ' -F "a.md', (True, "")),
        ('python scripts/github_wrapper.py create-issue --title "unterminated --body-file', (True, "")),
        (CREATE + " --label wip-F a.md  # don't", (False, "")),
    ],
    ids=[
        "quoted-with-space",
        "equals-joined",
        "last-of-two",
        "chained-command-flag-ignored",
        "newline-separated-flag-ignored",
        "redirection-ampersand-separates-nothing",
        "ampersand-redirect-separates-nothing",
        "trailing-flag-has-no-value",
        "no-flag",
        "no-create-call-reads-nothing",
        "title-mention-is-no-flag",
        "comment-after-the-value",
        "fallback-quoted-value-is-present-but-unknown",
        "fallback-standalone-flag-without-value-is-present-but-unknown",
        "comment-after-a-label-holding-the-flag",
    ],
)
def test_bodyfile_argument_reads_the_words_the_shell_passes(command: str, expected: "tuple[bool, str]") -> None:
    assert gate_filing._bodyfile_argument(command) == expected


# ---------------------------------------------------------------------------------------------------------
# #93 design D1: `Origin: framework-release`, the update issue's own value; every other decision unchanged
# ---------------------------------------------------------------------------------------------------------

ORIGIN_HUMAN_REQUEST = "human-request"
ORIGIN_SPAWNED_DISCOVERY = "spawned-discovery"
ORIGIN_SPAWNED_RESIDUAL = "spawned-residual"
ORIGIN_AGENT_SWEEP = "agent-sweep"
ORIGIN_FRAMEWORK_RELEASE = "framework-release"
#: The four Origin values the gate accepted before #93; the spawned ones need a `Spawned-from:` line.
EARLIER_ORIGINS = (ORIGIN_HUMAN_REQUEST, ORIGIN_SPAWNED_DISCOVERY, ORIGIN_SPAWNED_RESIDUAL, ORIGIN_AGENT_SWEEP)
SPAWNED_ORIGINS = (ORIGIN_SPAWNED_DISCOVERY, ORIGIN_SPAWNED_RESIDUAL)
RATIONALE_RESEARCH = "RESEARCH"
RATIONALE_DESIGN_OPTIONS = "DESIGN-OPTIONS"
RATIONALE_OUT_OF_SCOPE = "OUT-OF-SCOPE"
RATIONALE_HUMAN_REQUEST = "HUMAN-REQUEST"
#: The only four Filing-rationale values the gate accepts (UB-2).
RATIONALES = (RATIONALE_RESEARCH, RATIONALE_DESIGN_OPTIONS, RATIONALE_OUT_OF_SCOPE, RATIONALE_HUMAN_REQUEST)
#: Rationale words the gate refuses: the new Origin value is no rationale (#93 DL-007).
REFUSED_RATIONALES = ("FRAMEWORK-RELEASE", "framework-release", "DUPLICATE", "NONE")
#: The Origin values the refused rationales are tried with: an earlier one, and the new one (#93 DL-007).
REFUSED_RATIONALE_ORIGINS = (ORIGIN_HUMAN_REQUEST, ORIGIN_FRAMEWORK_RELEASE)
LINE_ORIGIN = "Origin:"
LINE_SUBJECT = "Subject:"
LINE_SPAWNED_FROM = "Spawned-from:"
LINE_RATIONALE = "Filing-rationale:"
SUBJECT_PROCESS = "process"
SPAWNED_FROM_ISSUE = "#93"
RATIONALE_REASON = "— test"
UNCHANGED_BODY_LEAD = "A body for the cases the update issue's Origin value leaves unchanged.\n"
MISSING_LINES_PREFIX = "missing required provenance line(s): "
LINE_END = "\n"

#: Design D5's body as `scripts/framework_update_issue.py` renders it in `ask` mode for two releases crossed, the
#: second's message holding a backtick fence and a `/close` line, so its fence is four backticks long.
FRAMEWORK_RELEASE_ORIGIN_LINE = "Origin: framework-release"
FRAMEWORK_RELEASE_SUBJECT_LINE = "Subject: process"
FRAMEWORK_RELEASE_RATIONALE_LINE = (
    "Filing-rationale: HUMAN-REQUEST — update.mode ask files one issue per framework release"
)
FRAMEWORK_RELEASE_BODY = (
    f"{FRAMEWORK_RELEASE_ORIGIN_LINE}\n"
    f"{FRAMEWORK_RELEASE_SUBJECT_LINE}\n"
    f"{FRAMEWORK_RELEASE_RATIONALE_LINE}\n"
    "\n"
    "## Ask\n"
    "\n"
    "Apply framework release v2026.12.24 to this project, on the branch framework-update-v2026.12.24. The trunk has "
    "v2026.12.20.\n"
    "\n"
    "## Releases crossed\n"
    "\n"
    "### v2026.12.21\n"
    "\n"
    "```\n"
    "Name ci runs --sha and issue search in the remaining callers\n"
    "```\n"
    "\n"
    "### v2026.12.24\n"
    "\n"
    "````\n"
    "One framework-update issue per release across machines\n"
    "```\n"
    "python scripts/framework_update_issue.py file\n"
    "```\n"
    "/close\n"
    "````\n"
)
#: Each provenance line of the framework-release body: (the name a refusal gives it, the line).
FRAMEWORK_RELEASE_LINES = (
    (LINE_ORIGIN, FRAMEWORK_RELEASE_ORIGIN_LINE),
    (LINE_SUBJECT, FRAMEWORK_RELEASE_SUBJECT_LINE),
    (LINE_RATIONALE, FRAMEWORK_RELEASE_RATIONALE_LINE),
)
FRAMEWORK_RELEASE_FILE = "framework-release.md"
FRAMEWORK_RELEASE_CREATE = 'python scripts/github_wrapper.py create-issue --title "Framework update to v2026.12.24"'
LABEL_FRAMEWORK_UPDATE = "framework-update"


def provenance_lines(*, origin: str, rationale: str) -> List[Tuple[str, str]]:
    """The provenance lines of a body for `origin`, each as (the name a refusal gives it, the line): `Spawned-from:`
    after a spawned origin."""
    lines = [(LINE_ORIGIN, f"{LINE_ORIGIN} {origin}")]
    if origin in SPAWNED_ORIGINS:
        lines.append((LINE_SPAWNED_FROM, f"{LINE_SPAWNED_FROM} {SPAWNED_FROM_ISSUE}"))
    lines.append((LINE_SUBJECT, f"{LINE_SUBJECT} {SUBJECT_PROCESS}"))
    lines.append((LINE_RATIONALE, f"{LINE_RATIONALE} {rationale} {RATIONALE_REASON}"))
    return lines


def body_of(*, lines: Sequence[Tuple[str, str]]) -> str:
    return UNCHANGED_BODY_LEAD + "".join(f"{line}{LINE_END}" for _, line in lines)


def decide_body(*, project: Path, name: str, body: str) -> Tuple[str, hooklib.Decision]:
    """The create call whose body file `name` in the project holds `body`, and the gate's decision on it."""
    _write(path=project / name, text=body)
    command = CREATE + " --body-file " + name
    return command, decide(command=command, tmp_path=project)


def missing_lines(*, stderr: str) -> List[str]:
    """The line names a refusal's first line gives as missing."""
    first = stderr.splitlines()[0] if stderr else ""
    return first.partition(MISSING_LINES_PREFIX)[2].split()


def refusal_origin_line(*, stderr: str) -> str:
    """The `Origin:` line of the provenance lines a refusal tells the filer to add."""
    found = [line.strip() for line in stderr.splitlines() if line.strip().startswith(f"{LINE_ORIGIN} ")]
    assert len(found) == 1, stderr
    return found[0]


def assert_each_line_is_required(*, project: Path, stem: str, body: str, lines: Sequence[Tuple[str, str]]) -> None:
    """UB-1: `body` without any one of its provenance `lines` is refused, the refusal naming that line."""
    for index, (name, line) in enumerate(lines):
        without = body.replace(f"{line}{LINE_END}", "", 1)
        assert without != body, f"{line!r} is no line of the body"
        command, decision = decide_body(project=project, name=f"{stem}-without-{index}.md", body=without)
        assert_block(decision=decision, command=command)
        assert name in missing_lines(stderr=decision.stderr), decision.stderr


def assert_rationale_refused(*, project: Path, name: str, origin: str, rationale: str) -> None:
    """UB-2: a body whose Filing-rationale is not one of the four is refused naming that line."""
    body = body_of(lines=provenance_lines(origin=origin, rationale=rationale))
    command, decision = decide_body(project=project, name=name, body=body)
    assert_block(decision=decision, command=command)
    assert LINE_RATIONALE in missing_lines(stderr=decision.stderr), decision.stderr


def test_framework_release_body_is_allowed(project: Path) -> None:
    """AC-1.6 (#93 design D1, D5): the create call the update steps make, its body file holding the body design D5
    renders, is allowed after the gate has read its provenance, from a quoted absolute path with a space and from a
    relative one. The body is this test's own text: the installed hooks suite has no `src/payload/` to import from."""
    spaced = project / SPACED_DIR / FRAMEWORK_RELEASE_FILE
    _write(path=spaced, text=FRAMEWORK_RELEASE_BODY)
    _write(path=project / FRAMEWORK_RELEASE_FILE, text=FRAMEWORK_RELEASE_BODY)
    for body_file in (f'"{spaced.as_posix()}"', FRAMEWORK_RELEASE_FILE):
        command = f"{FRAMEWORK_RELEASE_CREATE} --body-file {body_file} --labels {LABEL_FRAMEWORK_UPDATE}"
        assert_verified_allow(decision=decide(command=command, tmp_path=project), command=command)


def test_other_origins_and_rationales_unchanged(project: Path) -> None:
    """UB-1, UB-2 (#93 design D1): the four earlier Origin values still pass with each of the four rationale values, a
    spawned one with its Spawned-from line; a body without any one of its provenance lines, the framework-release
    body included, is still refused naming that line; a rationale outside the four is refused for the new Origin
    value too; and the refusal's Origin line lists framework-release beside the four earlier values."""
    for origin in EARLIER_ORIGINS:
        for rationale in RATIONALES:
            body = body_of(lines=provenance_lines(origin=origin, rationale=rationale))
            command, decision = decide_body(project=project, name=f"{origin}-{rationale}.md", body=body)
            assert_verified_allow(decision=decision, command=command)
        lines = provenance_lines(origin=origin, rationale=RATIONALE_HUMAN_REQUEST)
        assert_each_line_is_required(project=project, stem=origin, body=body_of(lines=lines), lines=lines)
    assert_each_line_is_required(
        project=project, stem=ORIGIN_FRAMEWORK_RELEASE, body=FRAMEWORK_RELEASE_BODY, lines=FRAMEWORK_RELEASE_LINES
    )
    for origin in REFUSED_RATIONALE_ORIGINS:
        for index, rationale in enumerate(REFUSED_RATIONALES):
            name = f"refused-{origin}-{index}.md"
            assert_rationale_refused(project=project, name=name, origin=origin, rationale=rationale)
    command = CREATE + " --body-file " + BAD
    decision = decide(command=command, tmp_path=project)
    assert_block(decision=decision, command=command)
    origin_line = refusal_origin_line(stderr=decision.stderr)
    for origin in (*EARLIER_ORIGINS, ORIGIN_FRAMEWORK_RELEASE):
        assert origin in origin_line, f"the refusal's Origin line {origin_line!r} does not list {origin}"


# ---------------------------------------------------------------------------------------------------------
# #95 design D7: the hold issue `/framework-update hold` creates when no update issue is open
# ---------------------------------------------------------------------------------------------------------

#: Design D7's `HOLD_BODY`, the body of the issue titled `Framework updates held`, as text: the installed hooks
#: suite has no `src/payload/` to import it from.
HOLD_ORIGIN_LINE = "Origin: human-request"
HOLD_SUBJECT_LINE = "Subject: process"
HOLD_RATIONALE_LINE = (
    "Filing-rationale: HUMAN-REQUEST — /framework-update hold holds every framework update until "
    "/framework-update release"
)
HOLD_BODY = (
    f"{HOLD_ORIGIN_LINE}\n"
    f"{HOLD_SUBJECT_LINE}\n"
    f"{HOLD_RATIONALE_LINE}\n"
    "\n"
    "## Hold\n"
    "\n"
    "While this issue is open with the label framework-update-hold, no machine takes or merges a framework update.\n"
    "`/framework-update release` closes it.\n"
)
HOLD_FILE = "framework-updates-held.md"
HOLD_CREATE = 'python scripts/github_wrapper.py create-issue --title "Framework updates held"'
LABEL_FRAMEWORK_UPDATE_HOLD = "framework-update-hold"


def test_hold_issue_body_is_allowed(project: Path) -> None:
    """AC-3.4 (#95 design D7): the create call `/framework-update hold` makes when no update issue is open, labelled
    `framework-update-hold` alone and its body file holding `HOLD_BODY`, is allowed after the gate has read its
    provenance, from a quoted absolute path with a space and from a relative one."""
    spaced = project / SPACED_DIR / HOLD_FILE
    _write(path=spaced, text=HOLD_BODY)
    _write(path=project / HOLD_FILE, text=HOLD_BODY)
    for body_file in (f'"{spaced.as_posix()}"', HOLD_FILE):
        command = f"{HOLD_CREATE} --body-file {body_file} --labels {LABEL_FRAMEWORK_UPDATE_HOLD}"
        assert_verified_allow(decision=decide(command=command, tmp_path=project), command=command)


# ---------------------------------------------------------------------------------------------------------
# #188 end to end: the installed gate, reached through the launcher the harness spawns
# ---------------------------------------------------------------------------------------------------------

PRE_TOOL_USE_EVENT = "pre-tool-use"
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
PYTHON_PATH_VARIABLE = "PYTHONPATH"
LAUNCH_TIMEOUT_SECONDS = 60
SEARCH_FOR_THE_CREATE_PHRASE = GITHUB_WRAPPER + ' issue search "issue create"'
PROVENANCE_FREE_CREATE = CREATE + ' --body "plain text"'


def _install_framework_hooks(*, project: Path) -> None:
    """The framework's hooks (not a project's own gates) in the scratch project's `.claude/hooks/`."""
    hooks_dir = project / ".claude" / "hooks"
    hooks_dir.mkdir(parents=True)
    for source in HOOKS_DIR.glob("*.py"):
        if not hooks._is_project_gate(path=source):
            shutil.copy(src=source, dst=hooks_dir / source.name)


def _launch(*, project: Path, command: str) -> subprocess.CompletedProcess:
    """The registered PreToolUse entry as the harness runs it: the launcher, the Bash payload on stdin."""
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    environment = dict(os.environ)
    environment[PROJECT_DIR_VARIABLE] = str(project)
    environment.pop(PYTHON_PATH_VARIABLE, None)
    return subprocess.run(
        [sys.executable, *hooks.INTERPRETER_FLAGS, "-c", hooks.LAUNCHER, PRE_TOOL_USE_EVENT],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(project),
        env=environment,
        timeout=LAUNCH_TIMEOUT_SECONDS,
        check=False,
    )


def test_the_installed_gate_judges_the_create_call_through_the_launcher(tmp_path: Path) -> None:
    """#188 E2E: in a scratch project holding the framework hooks, the launcher passes a search for the create phrase
    (the gate before #188 refused it) and refuses a provenance-free create call naming the gate."""
    project = tmp_path / "project"
    _install_framework_hooks(project=project)
    searched = _launch(project=project, command=SEARCH_FOR_THE_CREATE_PHRASE)
    assert searched.returncode == ALLOW, searched.stderr
    assert BLOCK_MARKER not in searched.stderr, searched.stderr
    refused = _launch(project=project, command=PROVENANCE_FREE_CREATE)
    assert refused.returncode == BLOCK, refused.stderr
    assert BLOCK_MARKER in refused.stderr, refused.stderr


# ---------------------------------------------------------------------------------------------------------
# #172 AC-1.3: a no-commit install files nothing on the target's tracker; UB-1: a committed one judges as before
# ---------------------------------------------------------------------------------------------------------

#: The mode record in the clone's git common directory, its member and its two modes, written here as text because
#: the installed hooks suite has no `src/payload/` to import `install_mode` from. Twins: `install_mode.RECORD_FILENAME`,
#: `install_mode.FIELD_MODE`, `install_mode.MODE_NO_COMMIT`, `install_mode.MODE_COMMITTED`, `install_mode.JSON_INDENT`.
GIT_DIR = ".git"
INSTALL_MODE_RECORD = "framework-install-mode.json"
INSTALL_MODE_FIELD = "mode"
MODE_NO_COMMIT = "no-commit"
MODE_COMMITTED = "committed"
INSTALL_MODE_JSON_INDENT = 2
#: The route a no-commit refusal names for anything not fixed now: one findings-ledger row.
LEDGER_ADD_COMMAND = "memory_compile.py ledger add"
#: A refusal is read as sentences, every whitespace run in it (its line wraps included) as one space.
SPACE = " "
SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+")
#: The other route a no-commit refusal names, all three words in one sentence: fixing the defect now.
FIXING_THE_DEFECT_NOW = (
    re.compile(r"\bfix\w*", re.IGNORECASE),
    re.compile(r"\bdefects?\b", re.IGNORECASE),
    re.compile(r"\bnow\b", re.IGNORECASE),
)
#: A table of samples: (id, template), each template rendered by `render`.
SampleTable = Sequence[Tuple[str, str]]
#: The sample tables below, named as the source of each sample; an id repeats across tables, never within one.
ALLOW_SOURCE = "allow/"
BLOCK_SOURCE = "block/"
FAIL_OPEN_SOURCE = "fail-open/"
UNSPLITTABLE_SOURCE = "unsplittable/"
UNSPLITTABLE_NON_CREATE_SOURCE = "unsplittable-non-create/"

#: Create calls of this file whose body the gate cannot read: allowed with a note today.
FAIL_OPEN_CREATE_TEMPLATES = (
    ("quoted-missing-body-file", CREATE + ' --body-file "{missing}"'),
    ("unquoted-missing-body-file", CREATE + " --body-file " + MISSING),
    ("command-substitution-body", CREATE + ' --body "$(cat notes.md)"'),
    ("variable-body", CREATE + ' --body "$BODY"'),
    ("relative-body-file-after-a-cd-whose-directory-expands", 'cd "$WT" && ' + CREATE + " --body-file " + GOOD),
)
#: Create calls of this file the lexer cannot split, each judged on its raw text today: the provenance-complete ones
#: allowed, the unreadable and indirect ones allowed with a note, the provenance-free ones refused.
UNSPLITTABLE_CREATE_TEMPLATES = (
    ("inline-provenance-then-an-unclosed-quote", CREATE + " " + INLINE_PROVENANCE + UNCLOSED_QUOTE),
    ("provenance-complete-file-then-an-unclosed-quote", CREATE + " --body-file " + GOOD + UNCLOSED_QUOTE),
    (
        "provenance-complete-file-nested-past-the-depth-limit",
        "eval eval eval eval " + PLAIN_CREATE + " --body-file " + GOOD,
    ),
    ("unreadable-file-then-an-unclosed-quote", CREATE + " --body-file " + MISSING + UNCLOSED_QUOTE),
    ("inline-substitution-then-an-unclosed-quote", CREATE + ' --body "$(cat notes.md)"' + UNCLOSED_QUOTE),
    ("provenance-free-file-then-an-unclosed-single-quote", CREATE + " --body-file " + BAD + " --label 'wip"),
    ("provenance-free-file-then-a-heredoc-without-a-body", CREATE + " --body-file " + BAD + " <<EOF"),
    ("create-word-nested-past-the-depth-limit", "eval eval eval eval echo create-issue"),
)
#: Commands of this file the lexer cannot split whose raw text holds no create word outside a leading text tool.
UNSPLITTABLE_NON_CREATE_TEMPLATES = (
    ("text-tool-first", 'echo "create-issue'),
    ("no-create-word", 'ls "unclosed'),
)


def record_install_mode(*, project: Path, mode: Optional[str]) -> None:
    """A `.git` directory in the project, holding the mode record `install_mode.py set --mode <mode>` writes, or no
    record when `mode` is None."""
    git_dir = project / GIT_DIR
    git_dir.mkdir(exist_ok=True)
    if mode is not None:
        text = json.dumps(obj={INSTALL_MODE_FIELD: mode}, indent=INSTALL_MODE_JSON_INDENT) + LINE_END
        _write(path=git_dir / INSTALL_MODE_RECORD, text=text)


def rendered_samples(*, project: Path, tables: Sequence[Tuple[str, SampleTable]]) -> List[Tuple[str, str]]:
    """Each (source, table) row's samples as (the source and the id, the rendered command)."""
    return [
        (source + name, render(template=template, project=project))
        for source, table in tables
        for name, template in table
    ]


def lexer_splits(*, command: str) -> bool:
    """Whether the gate's lexer splits `command` into words, commands nested in it included."""
    try:
        gate_filing._create_calls(command=command, directories=None)
    except gate_filing.UnsplittableCommandError:
        return False
    return True


def finds_create_calls(*, command: str) -> bool:
    """Whether the lexer splits `command` and `_create_calls` finds an issue-create call in it."""
    return lexer_splits(command=command) and bool(gate_filing._create_calls(command=command, directories=None))


def raw_text_creates(*, command: str) -> bool:
    """Whether the raw text of `command` holds a create word (`CREATE_RE`, continuations removed) outside a leading
    text tool (`TEXT_TOOL_RE`): the design's reading of a command the lexer cannot split."""
    joined = gate_filing.CONTINUATION_RE.sub("", command)
    return gate_filing.TEXT_TOOL_RE.match(command) is None and gate_filing.CREATE_RE.search(joined) is not None


def names_fixing_the_defect_now(*, text: str) -> bool:
    """Whether one sentence of `text` names a fix, the defect and now."""
    sentences = SENTENCE_END_RE.split(SPACE.join(text.split()))
    return any(all(word.search(sentence) for word in FIXING_THE_DEFECT_NOW) for sentence in sentences)


def no_commit_refusal_problems(*, decision: hooklib.Decision) -> List[str]:
    """What the decision lacks of AC-1.3's refusal: a block that names the no-commit mode, fixing the defect now and
    `memory_compile.py ledger add`, and that is not the provenance refusal. Empty when it lacks nothing."""
    text = SPACE.join(decision.stderr.split())
    checks = (
        (decision.exit_code == BLOCK, f"exit {decision.exit_code}, not {BLOCK}"),
        (MODE_NO_COMMIT in text, f"names no {MODE_NO_COMMIT!r}"),
        (names_fixing_the_defect_now(text=text), "names no fixing of the defect now"),
        (LEDGER_ADD_COMMAND in text, f"names no {LEDGER_ADD_COMMAND!r}"),
        (MISSING_LINES_PREFIX.strip() not in text, "is the provenance refusal"),
    )
    return [problem for holds, problem in checks if not holds]


def no_commit_refusal_failures(*, project: Path, samples: Sequence[Tuple[str, str]]) -> List[str]:
    """One line per sample the gate does not refuse with AC-1.3's refusal: its name, what the decision lacks and the
    first line of its standard error."""
    failures = []
    for name, command in samples:
        decision = decide(command=command, tmp_path=project)
        problems = no_commit_refusal_problems(decision=decision)
        if problems:
            first = decision.stderr.splitlines()[0] if decision.stderr else ""
            failures.append(f"{name}: {'; '.join(problems)} | stderr: {first!r}")
    return failures


def test_no_commit_blocks_every_create_call(project: Path) -> None:
    """AC-1.3: in a project whose clone records `no-commit`, every create call `_create_calls` finds among this file's
    samples is refused with the no-commit refusal, whatever its provenance lines: the provenance-complete samples the
    gate allows today, the provenance-free ones it refuses today and the ones whose body it cannot read."""
    record_install_mode(project=project, mode=MODE_NO_COMMIT)
    tables = (
        (ALLOW_SOURCE, ALLOW_TEMPLATES),
        (BLOCK_SOURCE, BLOCK_TEMPLATES),
        (FAIL_OPEN_SOURCE, FAIL_OPEN_CREATE_TEMPLATES),
    )
    creates = [
        (name, command)
        for name, command in rendered_samples(project=project, tables=tables)
        if finds_create_calls(command=command)
    ]
    assert any(name.startswith(ALLOW_SOURCE) for name, _ in creates), "no provenance-complete create call is judged"
    assert any(name.startswith(FAIL_OPEN_SOURCE) for name, _ in creates), "no unreadable-body create call is judged"
    failures = no_commit_refusal_failures(project=project, samples=creates)
    report = LINE_END.join(failures)
    assert not failures, f"{len(failures)} of {len(creates)} create calls not refused as no-commit:\n{report}"


def test_no_commit_blocks_an_unsplittable_create(project: Path) -> None:
    """AC-1.3: in a project whose clone records `no-commit`, a command the lexer cannot split whose raw text holds a
    create word outside a leading text tool is refused with the no-commit refusal, whatever its provenance lines; an
    unsplittable command that a text tool leads, or that holds no create word, is still allowed without a note."""
    record_install_mode(project=project, mode=MODE_NO_COMMIT)
    creates = rendered_samples(project=project, tables=((UNSPLITTABLE_SOURCE, UNSPLITTABLE_CREATE_TEMPLATES),))
    for name, command in creates:
        assert not lexer_splits(command=command), f"{name}: the lexer splits it"
        assert raw_text_creates(command=command), f"{name}: its raw text holds no create word outside a text tool"
    failures = no_commit_refusal_failures(project=project, samples=creates)
    report = LINE_END.join(failures)
    assert not failures, f"{len(failures)} of {len(creates)} unsplittable creates not refused as no-commit:\n{report}"
    others = rendered_samples(
        project=project, tables=((UNSPLITTABLE_NON_CREATE_SOURCE, UNSPLITTABLE_NON_CREATE_TEMPLATES),)
    )
    for name, command in others:
        assert not lexer_splits(command=command), f"{name}: the lexer splits it"
        decision = decide(command=command, tmp_path=project)
        assert decision.exit_code == ALLOW, f"{name}: {decision.stderr}"
        assert decision.stderr == "", f"{name}: {decision.stderr}"


@pytest.mark.parametrize("mode", [None, MODE_COMMITTED], ids=["git-dir-without-a-record", "committed-record"])
def test_committed_install_judges_provenance_as_before(project: Path, mode: Optional[str]) -> None:
    """UB-1: with a `.git` that holds no mode record, or one that records `committed`, the gate decides every sample of
    this file exactly as in the same project with no `.git` at all: the provenance-complete samples allowed after
    reading their provenance, the provenance-free ones refused naming their missing lines, the rest as their rows above
    say; no decision names the no-commit mode."""
    tables = (
        (ALLOW_SOURCE, ALLOW_TEMPLATES),
        (BLOCK_SOURCE, BLOCK_TEMPLATES),
        (FAIL_OPEN_SOURCE, FAIL_OPEN_CREATE_TEMPLATES),
        (UNSPLITTABLE_SOURCE, UNSPLITTABLE_CREATE_TEMPLATES),
        (UNSPLITTABLE_NON_CREATE_SOURCE, UNSPLITTABLE_NON_CREATE_TEMPLATES),
    )
    samples = rendered_samples(project=project, tables=tables)
    before = [decide(command=command, tmp_path=project) for _, command in samples]
    record_install_mode(project=project, mode=mode)
    after = [decide(command=command, tmp_path=project) for _, command in samples]
    changed = [name for (name, _), earlier, later in zip(samples, before, after) if later != earlier]
    assert not changed, f"decided otherwise with the record: {changed}"
    for (name, command), decision in zip(samples, after):
        assert MODE_NO_COMMIT not in decision.stderr, f"{name}: {decision.stderr}"
        if name.startswith(ALLOW_SOURCE):
            assert_verified_allow(decision=decision, command=command)
        elif name.startswith(BLOCK_SOURCE):
            assert_block(decision=decision, command=command)
            assert MISSING_LINES_PREFIX in decision.stderr, f"{name}: {decision.stderr}"


# ---------------------------------------------------------------------------------------------------------
# companion mode (issue #186 AC-4.2, UB-2, UB-3): a no-commit install whose root record names a companion checkout
# ---------------------------------------------------------------------------------------------------------

#: The root record in the clone's git common directory and its one member, as `install_mode.py companion bind` writes
#: it: `json.dumps({"root": <path>})` and a line feed. Twins: `framework_settings.ROOT_RECORD_FILE_NAME`,
#: `framework_settings.ROOT_MEMBER`.
ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
#: The companion checkout the root record names: a directory inside the project.
COMPANION_DIR = "companion-checkout"
#: The hook reader of companion mode (issue #186 design C2), asserted before it is called.
COMPANION_MODE_READER = "companion_mode"
#: A sample's class, read from its template (design § Correctness Properties AC-4.2): a `gh` or `glab` issue command
#: wherever it stands, else a wrapper script.
FORGE_CLI_TEXT_RE = re.compile(r"\b(?:gh|glab) issue\b")
WRAPPER_SCRIPT_NAMES = ("github_wrapper.py", "gitlab_wrapper.py")
SAMPLE_WRAPPER = "wrapper"
SAMPLE_FORGE_CLI = "gh-or-glab"
SAMPLE_UNSPLITTABLE = "unsplittable"
#: Every create sample of this file, each classified by `sample_class`.
COMPANION_SAMPLE_TABLES = (
    (ALLOW_SOURCE, ALLOW_TEMPLATES),
    (BLOCK_SOURCE, BLOCK_TEMPLATES),
    (FAIL_OPEN_SOURCE, FAIL_OPEN_CREATE_TEMPLATES),
    (UNSPLITTABLE_SOURCE, UNSPLITTABLE_CREATE_TEMPLATES),
)
#: A companion issue's `Target:` line (issue #186 design § Data): directly after the provenance lines, the target item's
#: URL.
TARGET_LINE_LEAD = "Target: "
TARGET_GITHUB_FILE = "target-github.md"
TARGET_GITLAB_FILE = "target-gitlab.md"
#: Provenance-complete wrapper creates whose body file names the target item: (id, body file, target item URL,
#: template).
TARGET_LINE_CREATES = (
    (
        "github-wrapper-create-naming-the-target-issue",
        TARGET_GITHUB_FILE,
        "https://github.com/owner/target/issues/7",
        CREATE + " --body-file " + TARGET_GITHUB_FILE,
    ),
    (
        "gitlab-wrapper-create-naming-the-target-issue",
        TARGET_GITLAB_FILE,
        "https://gitlab.example.com/group/target/-/issues/7",
        GITLAB_WRAPPER + " issue create --title t --description-file " + TARGET_GITLAB_FILE,
    ),
)
#: The cases of `test_companion_mode_judges_a_create_by_its_provenance`.
CASE_WRAPPER = "wrapper-creates-judged-as-with-no-record"
CASE_TARGET_LINE = "a-wrapper-create-naming-the-target-item-is-allowed"
CASE_FORGE_CLI = "gh-and-glab-creates-refused-as-no-commit"
CASE_UNSPLITTABLE = "unsplittable-creates-refused-as-no-commit"
COMPANION_CASES = (CASE_WRAPPER, CASE_TARGET_LINE, CASE_FORGE_CLI, CASE_UNSPLITTABLE)


def record_companion_mode(*, project: Path) -> None:
    """The project's clone in companion mode (issue #186 Glossary): the no-commit mode record and, beside it, the root
    record `install_mode.py companion bind` writes, naming a companion checkout directory inside the project. Asserts
    that `hooklib.companion_mode` reads it so, so a wrong decision after it is the gate's, never this set-up's."""
    record_install_mode(project=project, mode=MODE_NO_COMMIT)
    companion = project / COMPANION_DIR
    companion.mkdir()
    text = json.dumps(obj={ROOT_MEMBER: companion.as_posix()}) + LINE_END
    _write(path=project / GIT_DIR / ROOT_RECORD_NAME, text=text)
    assert hasattr(hooklib, COMPANION_MODE_READER), f"hooklib has no {COMPANION_MODE_READER}"
    assert hooklib.companion_mode(project_dir=project), f"{project} is not in companion mode"


def sample_class(*, template: str, command: str) -> Optional[str]:
    """The class of a rendered sample, read from its template and never from its first word or its create calls: a
    command the lexer cannot split whose raw text holds a create word; else one whose template holds a `gh` or `glab`
    issue command wherever it stands; else one whose template holds a wrapper script, so every create call in it is a
    wrapper's; else None."""
    if not lexer_splits(command=command):
        return SAMPLE_UNSPLITTABLE if raw_text_creates(command=command) else None
    if FORGE_CLI_TEXT_RE.search(string=template) is not None:
        return SAMPLE_FORGE_CLI
    if any(name in template for name in WRAPPER_SCRIPT_NAMES):
        return SAMPLE_WRAPPER
    return None


def class_samples(*, project: Path, wanted: str) -> List[Tuple[str, str]]:
    """The samples of `COMPANION_SAMPLE_TABLES` of class `wanted`, each as (the source and the id, the command)."""
    samples: List[Tuple[str, str]] = []
    for source, table in COMPANION_SAMPLE_TABLES:
        for name, template in table:
            command = render(template=template, project=project)
            if sample_class(template=template, command=command) == wanted:
                samples.append((source + name, command))
    return samples


def assert_sources(*, samples: Sequence[Tuple[str, str]], wanted: str, sources: Sequence[str]) -> None:
    """Each of `sources` gives at least one sample of class `wanted`, so no case below is judged on nothing."""
    for source in sources:
        assert any(name.startswith(source) for name, _ in samples), f"no {wanted} sample comes from {source!r}"


def assert_decided_as_with_no_record(*, project: Path) -> None:
    """AC-4.2, UB-3: every wrapper sample is decided in companion mode exactly as in the same project with no `.git`
    at all: the provenance-complete ones allowed after reading their provenance, the provenance-free ones refused
    naming their missing lines, the unreadable ones allowed with their note."""
    samples = class_samples(project=project, wanted=SAMPLE_WRAPPER)
    assert_sources(samples=samples, wanted=SAMPLE_WRAPPER, sources=(ALLOW_SOURCE, BLOCK_SOURCE, FAIL_OPEN_SOURCE))
    before = [decide(command=command, tmp_path=project) for _, command in samples]
    record_companion_mode(project=project)
    after = [decide(command=command, tmp_path=project) for _, command in samples]
    changed = [
        f"{name} | stderr: {(later.stderr.splitlines() or [''])[0]!r}"
        for (name, _), earlier, later in zip(samples, before, after)
        if later != earlier
    ]
    report = LINE_END.join(changed)
    assert not changed, (
        f"{len(changed)} of {len(samples)} wrapper samples decided otherwise in companion mode:\n{report}"
    )
    for (name, command), decision in zip(samples, after):
        assert MODE_NO_COMMIT not in decision.stderr, f"{name}: {decision.stderr}"
        if name.startswith(ALLOW_SOURCE):
            assert_verified_allow(decision=decision, command=command)
        elif name.startswith(BLOCK_SOURCE):
            assert_block(decision=decision, command=command)
            assert MISSING_LINES_PREFIX in decision.stderr, f"{name}: {decision.stderr}"


def assert_target_line_creates_allowed(*, project: Path) -> None:
    """AC-4.2: a provenance-complete wrapper create whose body names the target item on a `Target:` line after the
    provenance lines is allowed after reading its provenance, with no record and in companion mode alike."""
    commands: List[Tuple[str, str]] = []
    for name, body_file, url, template in TARGET_LINE_CREATES:
        _write(path=project / body_file, text=PROVENANCE_COMPLETE + TARGET_LINE_LEAD + url + LINE_END)
        commands.append((name, render(template=template, project=project)))
    for _, command in commands:
        assert_verified_allow(decision=decide(command=command, tmp_path=project), command=command)
    record_companion_mode(project=project)
    for _, command in commands:
        assert_verified_allow(decision=decide(command=command, tmp_path=project), command=command)


def assert_refused_as_no_commit(*, project: Path, wanted: str, sources: Sequence[str]) -> None:
    """AC-4.2: in companion mode every sample of class `wanted` gets the no-commit refusal (#172 AC-1.3), whatever its
    provenance lines."""
    samples = class_samples(project=project, wanted=wanted)
    assert_sources(samples=samples, wanted=wanted, sources=sources)
    record_companion_mode(project=project)
    failures = no_commit_refusal_failures(project=project, samples=samples)
    report = LINE_END.join(failures)
    assert not failures, f"{len(failures)} of {len(samples)} {wanted} samples not refused as no-commit:\n{report}"


@pytest.mark.parametrize("case", COMPANION_CASES)
def test_companion_mode_judges_a_create_by_its_provenance(project: Path, case: str) -> None:
    """AC-4.2, UB-2, UB-3: in a project whose clone is in companion mode — a `no-commit` mode record and a root record
    naming a companion checkout — every wrapper sample of this file is decided exactly as with no mode record, the
    provenance-free ones still refused naming their missing lines (UB-3), and a provenance-complete wrapper create
    naming the target item on a `Target:` line is allowed; every `gh`/`glab` sample, and every sample the lexer cannot
    split whose raw text holds a create word, still gets the no-commit refusal. A no-commit record with no root record
    is `test_no_commit_blocks_every_create_call`'s (UB-2)."""
    if case == CASE_WRAPPER:
        assert_decided_as_with_no_record(project=project)
    elif case == CASE_TARGET_LINE:
        assert_target_line_creates_allowed(project=project)
    elif case == CASE_FORGE_CLI:
        assert_refused_as_no_commit(project=project, wanted=SAMPLE_FORGE_CLI, sources=(ALLOW_SOURCE, BLOCK_SOURCE))
    else:
        assert_refused_as_no_commit(
            project=project, wanted=SAMPLE_UNSPLITTABLE, sources=(UNSPLITTABLE_SOURCE, BLOCK_SOURCE)
        )
