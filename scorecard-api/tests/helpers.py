"""Shared test assertion helpers for scorecard-api tests."""


def assert_error_response(resp, expected_status: int, expected_error_code: str) -> dict:
    """Assert an error response has the expected status and top-level error_code.

    The custom error handler in app/middleware/errors.py flattens dict details
    so error_code appears at the top level of the JSON body.

    Returns the response JSON for further assertions.
    """
    assert resp.status_code == expected_status, (
        f"Expected status {expected_status}, got {resp.status_code}: {resp.text}"
    )
    data = resp.json()
    assert data.get("error_code") == expected_error_code, (
        f"Expected error_code '{expected_error_code}', got '{data.get('error_code')}': {data}"
    )
    return data
