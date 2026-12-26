
import httpx
import pytest

from mcp_server import backend_client


def make_response(status_code, text=""):
    return httpx.Response(
        status_code=status_code,
        text=text,
        request=httpx.Request(
            "GET",
            "http://backend.test/api/test",
        ),
    )


def test_401_returns_safe_authentication_error(monkeypatch):
    response = make_response(401, "SECRET INTERNAL DETAILS")

    monkeypatch.setattr(
        backend_client.httpx,
        "request",
        lambda **kwargs: response,
    )

    result = backend_client.backend_request(
        "GET", "/api/test", "test-token"
    )

    assert result["error"] is True
    assert result["status_code"] == 401
    assert result["detail"] == (
        "Authentication failed or access was denied."
    )
    assert "SECRET" not in result["detail"]


def test_500_does_not_expose_backend_response(monkeypatch):
    response = make_response(
        500,
        "SECRET DATABASE PASSWORD AND INTERNAL TRACE",
    )

    monkeypatch.setattr(
        backend_client.httpx,
        "request",
        lambda **kwargs: response,
    )

    result = backend_client.backend_request(
        "GET", "/api/test", "test-token"
    )

    assert result["error"] is True
    assert result["status_code"] == 500
    assert result["detail"] == (
        "Backend service error. Please try again later."
    )
    assert "SECRET" not in result["detail"]


def test_connection_error_is_sanitized(monkeypatch):
    def raise_connection_error(**kwargs):
        raise httpx.ConnectError(
            "SECRET INTERNAL URL",
            request=httpx.Request(
                "GET", "http://backend.test"
            ),
        )

    monkeypatch.setattr(
        backend_client.httpx,
        "request",
        raise_connection_error,
    )

    result = backend_client.backend_request(
        "GET", "/api/test", "test-token"
    )

    assert result["error"] is True
    assert result["detail"] == (
        "Unable to connect to the backend service."
    )
    assert "SECRET" not in result["detail"]


def test_timeout_error_is_sanitized(monkeypatch):
    def raise_timeout(**kwargs):
        raise httpx.TimeoutException("SECRET TIMEOUT DETAILS")

    monkeypatch.setattr(
        backend_client.httpx,
        "request",
        raise_timeout,
    )

    result = backend_client.backend_request(
        "GET", "/api/test", "test-token"
    )

    assert result["error"] is True
    assert result["detail"] == (
        "Backend request timed out. Please try again."
    )
    assert "SECRET" not in result["detail"]


def test_invalid_json_response_is_handled(monkeypatch):
    response = make_response(
        200,
        "This is not valid JSON",
    )

    monkeypatch.setattr(
        backend_client.httpx,
        "request",
        lambda **kwargs: response,
    )

    result = backend_client.backend_request(
        "GET", "/api/test", "test-token"
    )

    assert result["error"] is True
    assert result["status_code"] == 200
    assert result["detail"] == (
        "Backend returned an invalid response."
    )
