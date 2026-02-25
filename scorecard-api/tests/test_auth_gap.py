"""Auth gap test — documents that fabricated user_id is not rejected.

This test is marked xfail because there is currently no Clerk JWT verification
on the backend. All API calls pass user_id as a query parameter, meaning any
client can fabricate a user_id and access other users' data.

When Clerk JWT middleware is added to the FastAPI backend, this test should
start passing and the xfail marker should be removed.
"""

import uuid

import pytest
from fastapi.testclient import TestClient


@pytest.mark.xfail(
    reason="Clerk JWT verification not yet implemented — user_id comes from "
    "query param, not a verified Clerk session. Any client can fabricate a "
    "user_id. See Error Report 2f, Issue #4.",
    strict=True,
)
class TestAuthGap:
    """Verify that fabricated user_id is rejected without a valid Clerk JWT."""

    def test_disputes_list_rejects_fabricated_user_id(self, client: TestClient, app):
        """Send a request to GET /api/v1/disputes with a fabricated user_id
        (not from a valid Clerk session) and assert the backend rejects it.

        Currently this returns 200 with empty results — it should return 401
        once Clerk JWT middleware is in place.
        """
        fabricated_user_id = f"fabricated_{uuid.uuid4().hex}"
        resp = client.get(
            "/api/v1/disputes",
            params={"user_id": fabricated_user_id},
        )
        # When Clerk JWT is implemented, this should be 401/403
        assert resp.status_code in (401, 403), (
            f"Expected 401/403 for fabricated user_id, got {resp.status_code}. "
            "Backend should verify Clerk JWT before accepting user_id."
        )

    def test_gaps_list_rejects_fabricated_user_id(self, client: TestClient, app):
        """GET /api/v1/gaps should also reject fabricated user_id."""
        fabricated_user_id = f"fabricated_{uuid.uuid4().hex}"
        resp = client.get(
            "/api/v1/gaps",
            params={"user_id": fabricated_user_id},
        )
        assert resp.status_code in (401, 403), (
            f"Expected 401/403 for fabricated user_id, got {resp.status_code}."
        )
