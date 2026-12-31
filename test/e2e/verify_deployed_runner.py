"""E2E: every entry's deployed runner against the app's settings (issue #99, design.md D9; requirements AC-7.4;
DL-007; renamed out of the e2e group by issue #103, design.md D10, requirements AC-4.2, AC-4.3).

One test, parametrized over ``cdk.accounts.load_accounts()`` with each entry's name as its id, runs
``cdk.verify.verify_entry`` with a ``boto3`` session of the entry's profile and region: D8's four read-only calls
against the entry's live account. Collecting this module reads only the accounts file; the session is built inside the
test body, so collection makes no AWS call and needs no credentials. A ``VerificationError`` fails the test with its
message, which lists every mismatch and never holds the webhook's ``url``, ``payloadUrl`` or ``secret`` (AC-7.3).

No ``python_files`` pattern matches this module's name: not the e2e suite's ``e2e_*.py`` (``test/e2e/pytest.ini``), so
the e2e group never collects it, and not the default ``test_*.py`` or ``*_test.py``, so the default run never does
(``test/test_e2e_layout.py``). pytest collects a file named on the command line whatever ``python_files`` says, so the
one command below collects it, with ``test/e2e/pytest.ini`` its configfile and the suite's ``conftest.py`` putting the
repository root on ``sys.path`` for ``cdk``. It runs on the operator's machine from merged main after
``python -m cdk.deploy deploy``, whose last step is the same verifier; CI holds no AWS access.

Run: ``python scripts/run_tests.py test/e2e/verify_deployed_runner.py -o addopts=``.
"""

from __future__ import annotations

import boto3.session
import pytest

from cdk.accounts import AccountEntry, load_accounts
from cdk.errors import VerificationError
from cdk.verify import verify_entry

#: The accounts file's entries, read once at collection: one test per entry, its id the entry's name (D9).
ACCOUNT_ENTRIES = load_accounts()


@pytest.mark.parametrize(
    argnames="entry", argvalues=ACCOUNT_ENTRIES, ids=[account_entry.name for account_entry in ACCOUNT_ENTRIES]
)
def test_the_deployed_runner_matches_the_settings(entry: AccountEntry) -> None:
    """AC-7.4: the verifier finds no mismatch between the entry's deployed runner and the app's settings."""
    session = boto3.session.Session(profile_name=entry.profile, region_name=entry.region)
    try:
        verify_entry(session=session, entry=entry)
    except VerificationError as error:
        pytest.fail(reason=str(error), pytrace=False)
