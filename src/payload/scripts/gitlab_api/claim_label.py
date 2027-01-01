"""The claimer and the claim label's texts (issue #101, design.md D2): one text, shipped byte for byte as
``github_api/claim_label.py`` and ``gitlab_api/claim_label.py``.

A claim of issue N creates the label ``CLAIM_LABEL_PREFIX`` + N and never applies it to an issue; both forges refuse a
second label of one name, so that creation orders concurrent claimers. ``issue_of_label`` reads N back from a label's
name (issue #191, design.md C3): the number of a name that is the whole of ``CLAIM_LABEL_RE``, the prefix then a number
in ASCII digits with no leading zero, and ``None`` for any other name. The label's description names the claimer, a
``Claimer`` of a host and a run id: ``description_of`` writes it as ``host=<host> run=<run>``
(``CLAIM_DESCRIPTION_FORMAT``) and ``claimer_of`` reads it back, answering ``None`` for any description that names no
claimer. A claimer id is ``CLAIMER_ID_RE`` within its cap: the host cap is Linux's ``HOST_NAME_MAX``
(man7.org/linux/man-pages/man2/gethostname.2.html), the run cap what remains of GitHub's "100 characters or fewer" for a
label description (docs.github.com/en/rest/issues/labels) after the description's own text and the host cap. No space,
``=`` or line break can enter an id, so a description reads back exactly and no line of the claim record comment
(``CLAIM_RECORD_FORMAT``) can begin with the steward's ``merge-steward:``. ``claimer_host`` and ``claimer_run`` are the
argparse ``type`` functions of ``--host`` / ``--claim-host`` and ``--run-id``: a value they refuse is a usage error
naming the option (exit 2).

A project installs only its host's package, so neither package can import the other: this module imports the standard
library only, nothing of either package and nothing relative, and ``test_github_api_claim_label.py`` asserts that the
two files are one text. The claim label's colour and ``resolve_claimer`` live in each package's commands module.

Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from typing import Optional

#: The claim label's name is this prefix and the issue's number (GitHub) or iid (GitLab); no caller text enters it.
CLAIM_LABEL_PREFIX = "sff-claim-"
#: A claim label's whole name, applied with ``re.fullmatch`` (so no trailing line feed matches, as ``$`` would let it):
#: ``CLAIM_LABEL_PREFIX`` then the number, an ASCII digit from 1 to 9 and ASCII digits after it. ``[0-9]``, not ``\d``,
#: so no non-ASCII digit matches.
CLAIM_LABEL_RE = re.compile(pattern=re.escape(pattern=CLAIM_LABEL_PREFIX) + r"([1-9][0-9]*)")
#: The group of ``CLAIM_LABEL_RE`` that holds the number.
CLAIM_LABEL_NUMBER_GROUP = 1
#: The run id of a claimer whose caller passes no ``--run-id``.
CLAIM_RUN_DEFAULT = "unnamed"
#: The claim record comment, formatted with the claimer's host and run id and the claim label's name. It starts with
#: ``Claimed``, so the steward's ``CLAIM_STARTED_RE`` (``^merge-steward: claim-started``) never matches it.
CLAIM_RECORD_FORMAT = "Claimed for host {host}, run {run}; claim label {label}."

#: A claimer id, host or run id, applied with ``re.fullmatch``: an ASCII letter or digit, then ASCII letters, digits,
#: ``.``, ``_`` and ``-``. No ``re.IGNORECASE``, so no non-ASCII letter matches an ASCII range.
CLAIMER_ID_RE = re.compile(pattern=r"[A-Za-z0-9][A-Za-z0-9._-]*")
#: The claim label's description, ``host=<host> run=<run>``.
CLAIM_DESCRIPTION_FORMAT = "host={host} run={run}"
#: The names of the description pattern's groups.
GROUP_HOST = "host"
GROUP_RUN = "run"
#: The whole description, applied with ``re.fullmatch``: ``CLAIM_DESCRIPTION_FORMAT`` with a ``CLAIMER_ID_RE`` group for
#: each id. The format's own text, ``host=`` and `` run=``, holds no character a pattern reads specially.
CLAIM_DESCRIPTION_RE = re.compile(
    pattern=CLAIM_DESCRIPTION_FORMAT.format(
        host=f"(?P<{GROUP_HOST}>{CLAIMER_ID_RE.pattern})",
        run=f"(?P<{GROUP_RUN}>{CLAIMER_ID_RE.pattern})",
    )
)

#: GitHub's limit on a label description: "Must be 100 characters or fewer." (docs.github.com/en/rest/issues/labels).
LABEL_DESCRIPTION_MAX_LENGTH = 100
#: The host cap, Linux's ``HOST_NAME_MAX``: "On Linux, HOST_NAME_MAX is defined with the value 64" (gethostname(2)).
CLAIMER_HOST_MAX_LENGTH = 64
#: The run cap: what remains of ``LABEL_DESCRIPTION_MAX_LENGTH`` after the description's own text and the host cap.
CLAIMER_RUN_MAX_LENGTH = (
    LABEL_DESCRIPTION_MAX_LENGTH - len(CLAIM_DESCRIPTION_FORMAT.format(host="", run="")) - CLAIMER_HOST_MAX_LENGTH
)


@dataclass(frozen=True)
class Claimer:
    """Who holds a claim: the host it was made on and the run that made it."""

    host: str
    run_id: str


def _is_claimer_id(*, value: str, cap: int) -> bool:
    """Whether ``value`` is a claimer id within ``cap`` characters: the whole of it matches ``CLAIMER_ID_RE``."""
    return len(value) <= cap and CLAIMER_ID_RE.fullmatch(string=value) is not None


def description_of(*, claimer: Claimer) -> str:
    """The claim label's description naming ``claimer``: ``host=<host> run=<run>`` (``CLAIM_DESCRIPTION_FORMAT``)."""
    return CLAIM_DESCRIPTION_FORMAT.format(host=claimer.host, run=claimer.run_id)


def claimer_of(*, description: str) -> Optional[Claimer]:
    """The claimer the claim label's description ``description`` names, or ``None`` when it names none: the whole
    description is not ``CLAIM_DESCRIPTION_RE``, or its host or run id is over its cap. Every claimer it answers is one
    that ``claimer_host`` and ``claimer_run`` accept."""
    match = CLAIM_DESCRIPTION_RE.fullmatch(string=description)
    if match is None:
        return None
    host = match.group(GROUP_HOST)
    run_id = match.group(GROUP_RUN)
    if not _is_claimer_id(value=host, cap=CLAIMER_HOST_MAX_LENGTH):
        return None
    if not _is_claimer_id(value=run_id, cap=CLAIMER_RUN_MAX_LENGTH):
        return None
    return Claimer(host=host, run_id=run_id)


def issue_of_label(*, name: str) -> Optional[int]:
    """The issue number (GitHub) or iid (GitLab) the claim label named ``name`` is for, or ``None`` when ``name`` is no
    claim label's: the whole of it is not ``CLAIM_LABEL_RE``."""
    match = CLAIM_LABEL_RE.fullmatch(string=name)
    if match is None:
        return None
    return int(match.group(CLAIM_LABEL_NUMBER_GROUP))


def _claimer_id(*, value: str, cap: int) -> str:
    """``value`` as given when it is a claimer id within ``cap`` characters; else ``argparse.ArgumentTypeError``,
    which the parser reports as ``argument <option>: <message>``, a usage error (exit 2)."""
    if not _is_claimer_id(value=value, cap=cap):
        raise argparse.ArgumentTypeError(
            f"{value!r} is not a claimer id: an ASCII letter or digit, then ASCII letters, digits, '.', '_' or '-', "
            f"at most {cap} characters"
        )
    return value


def claimer_host(value: str) -> str:
    """``--host`` and ``--claim-host``: a host within ``CLAIMER_ID_RE`` and ``CLAIMER_HOST_MAX_LENGTH``, given back as
    given; another value is a usage error (exit 2). argparse passes the text positionally."""
    return _claimer_id(value=value, cap=CLAIMER_HOST_MAX_LENGTH)


def claimer_run(value: str) -> str:
    """``--run-id``: a run id within ``CLAIMER_ID_RE`` and ``CLAIMER_RUN_MAX_LENGTH``, given back as given; another
    value is a usage error (exit 2). argparse passes the text positionally."""
    return _claimer_id(value=value, cap=CLAIMER_RUN_MAX_LENGTH)
