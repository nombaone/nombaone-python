"""Errors are a feature: typed classes, codes, hints, and graceful degradation."""

from __future__ import annotations

import httpx
import pytest

from nombaone import (
    APIError,
    AuthenticationError,
    BadRequestError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
)

from .helpers import DummyModel, MockAPI, sync_client


def _get(mock: MockAPI):
    with sync_client(mock, max_retries=0) as client:
        return client._request("get", "/things/x", cast_to=DummyModel)


@pytest.mark.parametrize(
    ("status", "cls"),
    [
        (400, BadRequestError),
        (401, AuthenticationError),
        (403, PermissionDeniedError),
        (404, NotFoundError),
        (409, ConflictError),
        (422, ValidationError),
        (500, ServerError),
    ],
)
def test_status_maps_to_subclass(status: int, cls: type[APIError]) -> None:
    mock = MockAPI().fail(status, code="SOME_CODE", message="nope")
    with pytest.raises(cls) as exc_info:
        _get(mock)
    assert exc_info.value.status_code == status
    assert exc_info.value.code == "SOME_CODE"


def test_hint_is_surfaced_in_the_raised_message() -> None:
    mock = MockAPI().fail(
        404, code="CUSTOMER_NOT_FOUND", message="No such customer", hint="Check the id."
    )
    with pytest.raises(NotFoundError) as exc_info:
        _get(mock)
    assert str(exc_info.value) == "No such customer — Check the id."
    assert exc_info.value.hint == "Check the id."


def test_validation_error_carries_fields() -> None:
    mock = MockAPI().fail(
        422,
        code="CLIENT_VALIDATION_FAILED",
        fields={"email": ["Invalid email"]},
    )
    with pytest.raises(ValidationError) as exc_info:
        _get(mock)
    assert exc_info.value.fields == {"email": ["Invalid email"]}


def test_request_id_from_body_is_exposed() -> None:
    mock = MockAPI().fail(404, code="CUSTOMER_NOT_FOUND", request_id="req_body_123")
    with pytest.raises(NotFoundError) as exc_info:
        _get(mock)
    assert exc_info.value.request_id == "req_body_123"


def test_rate_limit_error_reads_headers() -> None:
    error = APIError.from_response(
        429,
        {"error": {"code": "RATE_LIMIT_EXCEEDED", "message": "slow down"}},
        httpx.Headers(
            {
                "retry-after": "12",
                "x-ratelimit-limit": "60",
                "x-ratelimit-remaining": "0",
            }
        ),
    )
    assert isinstance(error, RateLimitError)
    assert error.retry_after == 12.0
    assert error.limit == 60
    assert error.remaining == 0


def test_missing_code_falls_back_to_status_default() -> None:
    # Body has no code — the 404 default fills in.
    error = APIError.from_response(404, {"error": {"message": "gone"}}, httpx.Headers())
    assert isinstance(error, NotFoundError)
    assert error.code == "CLIENT_RESOURCE_NOT_FOUND"


def test_non_json_body_degrades_gracefully() -> None:
    # A proxy's HTML 502 page must not crash the parser.
    mock = MockAPI().raw(502, "<html>502 Bad Gateway</html>")
    with pytest.raises(ServerError) as exc_info:
        _get(mock)
    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "SYSTEM_UPSTREAM_ERROR"


def test_request_id_falls_back_to_header() -> None:
    error = APIError.from_response(
        500,
        "not an envelope",
        httpx.Headers({"x-request-id": "req_from_header"}),
    )
    assert error.request_id == "req_from_header"
    assert error.code == "SYSTEM_INTERNAL_ERROR"


def test_doc_url_is_passed_through_verbatim() -> None:
    # Pass whatever the wire says (backend may emit docs.nombaone.com).
    error = APIError.from_response(
        404,
        {"error": {"code": "CUSTOMER_NOT_FOUND", "docUrl": "https://docs.nombaone.com/errors#x"}},
        httpx.Headers(),
    )
    assert error.doc_url == "https://docs.nombaone.com/errors#x"
