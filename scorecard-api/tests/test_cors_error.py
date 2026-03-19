"""Tests for CORSSafeExceptionMiddleware.

Verifies that unhandled exceptions from inner middleware still produce
structured JSON 500 responses that CORSMiddleware can wrap with
Access-Control-Allow-Origin headers.
"""

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.testclient import TestClient

from app.middleware.errors import CORSSafeExceptionMiddleware


class _BrokenMiddleware(BaseHTTPMiddleware):
    """Middleware that always raises — simulates an inner middleware crash."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        raise RuntimeError("middleware exploded")


def _make_app(*, broken_middleware: bool = False) -> FastAPI:
    """Build a minimal app with the same middleware ordering as production."""
    app = FastAPI()

    @app.get("/ok")
    def ok_route():
        return {"status": "ok"}

    @app.get("/boom")
    def boom_route():
        raise RuntimeError("route exploded")

    if broken_middleware:
        app.add_middleware(_BrokenMiddleware)

    app.add_middleware(CORSSafeExceptionMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    return app


class TestMiddlewareException:
    """When an inner middleware raises, the response is structured JSON 500
    with CORS headers."""

    def test_middleware_crash_returns_500_json(self):
        client = TestClient(_make_app(broken_middleware=True), raise_server_exceptions=False)
        resp = client.get("/ok", headers={"Origin": "http://localhost:3000"})
        assert resp.status_code == 500
        data = resp.json()
        assert data["error_code"] == "INTERNAL_ERROR"
        assert "correlation_id" in data

    def test_middleware_crash_has_cors_headers(self):
        client = TestClient(_make_app(broken_middleware=True), raise_server_exceptions=False)
        resp = client.get("/ok", headers={"Origin": "http://localhost:3000"})
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"

    def test_middleware_crash_has_json_content_type(self):
        client = TestClient(_make_app(broken_middleware=True), raise_server_exceptions=False)
        resp = client.get("/ok", headers={"Origin": "http://localhost:3000"})
        assert "application/json" in resp.headers.get("content-type", "")


class TestNormalRouteError:
    """Route-level exceptions still work normally with CORS headers."""

    def test_route_error_has_cors_headers(self):
        client = TestClient(_make_app(), raise_server_exceptions=False)
        resp = client.get("/boom", headers={"Origin": "http://localhost:3000"})
        assert resp.status_code == 500
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"


class TestPreflight:
    """OPTIONS preflight requests pass through correctly."""

    def test_preflight_ok(self):
        client = TestClient(_make_app())
        resp = client.options(
            "/ok",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"

    def test_preflight_with_broken_middleware(self):
        client = TestClient(_make_app(broken_middleware=True), raise_server_exceptions=False)
        resp = client.options(
            "/ok",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        # Preflight is handled by CORSMiddleware before reaching inner middleware
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"


class TestNormalFlow:
    """CORSSafeExceptionMiddleware does not interfere with normal requests."""

    def test_successful_request_unchanged(self):
        client = TestClient(_make_app())
        resp = client.get("/ok", headers={"Origin": "http://localhost:3000"})
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"
