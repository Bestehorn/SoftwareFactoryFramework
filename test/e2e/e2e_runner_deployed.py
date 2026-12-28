"""E2E: every entry's deployed runner against the app's settings (issue #99, design.md D9; requirements AC-7.4;
DL-007).

One test, parametrized over ``cdk.accounts.load_accounts()`` with each entry's name as its id, runs
``cdk.verify.verify_entry`` with a ``boto3`` session of the entry's profile and region: D8's four read-only calls
against the entry's live account. Collecting this module reads only the accounts file; the session is built inside the
test body, so collection makes no AWS call and needs no credentials. A ``VerificationError`` fails the test with its
message, which lists every mismatch and never holds the webhook's ``url``, ``payloadUrl`` or ``secret`` (AC-7.3).

``test/e2e/pytest.ini`` (``python_files = e2e_*.py``) collects this module; the default configuration collects only
``test_*.py`` modules, so the default run never does (``test/test_e2e_layout.py``). It runs on the operator's machine
from merged main after ``python -m cdk.deploy deploy``, whose last step is the same verifier; CI holds no AWS access.

Run: ``python scripts/run_checks.py --group e2e``.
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
