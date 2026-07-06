"""The success path: envelope unwrapping, response metadata, and wire wiring."""

from __future__ import annotations

import pytest

from nombaone import NOT_GIVEN, APIError, __version__

from .helpers import DummyModel, MockAPI, do_request, make_client

both = pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])


@both
async def test_success_unwraps_data_into_model(is_async: bool) -> None:
    mock = MockAPI().ok({"id": "nbo000000000001cus"})
    async with make_client(is_async, mock) as client:
        result = await do_request(client, "get", "/customers/x")
    assert isinstance(result, DummyModel)
    assert result.id == "nbo000000000001cus"


@both
async def test_last_response_exposes_request_id_and_raw(is_async: bool) -> None:
    mock = MockAPI().ok({"id": "x"}, request_id="req_abc123", status=201)
    async with make_client(is_async, mock) as client:
        result = await do_request(client, "post", "/customers", body={})
    assert result.last_response is not None
    assert result.last_response.request_id == "req_abc123"
    assert result.last_response.status_code == 201  # a 201 create is still success
    assert result.last_response.http_response is not None


@both
async def test_standard_headers_are_sent(is_async: bool) -> None:
    mock = MockAPI().ok({})
    async with make_client(is_async, mock) as client:
        await do_request(client, "get", "/customers")
    headers = mock.last.headers
    assert headers["authorization"] == "Bearer nbo_sandbox_unit_test_key"
    assert headers["accept"] == "application/json"
    assert headers["user-agent"] == f"nombaone-python/{__version__}"


@both
async def test_url_carries_v1_prefix_once(is_async: bool) -> None:
    mock = MockAPI().ok({})
    async with make_client(is_async, mock) as client:
        await do_request(client, "get", "/customers/x")
    assert mock.last.url == "http://api.test/v1/customers/x"
    assert mock.last.path == "/v1/customers/x"


@both
async def test_post_body_omits_not_given_but_keeps_explicit_none(is_async: bool) -> None:
    mock = MockAPI().ok({})
    async with make_client(is_async, mock) as client:
        await do_request(
            client,
            "post",
            "/customers",
            body={"name": "Ada", "phone": None, "unset": NOT_GIVEN},
        )
    assert mock.last.body == {"name": "Ada", "phone": None}
    assert mock.last.headers["content-type"] == "application/json"


@both
async def test_get_has_no_body_or_content_type(is_async: bool) -> None:
    mock = MockAPI().ok({})
    async with make_client(is_async, mock) as client:
        await do_request(client, "get", "/customers")
    assert mock.last.body is None
    assert "content-type" not in mock.last.headers


@both
async def test_query_drops_none_and_not_given(is_async: bool) -> None:
    mock = MockAPI().ok({})
    async with make_client(is_async, mock) as client:
        await do_request(
            client,
            "get",
            "/customers",
            query={"limit": 20, "cursor": None, "status": NOT_GIVEN, "email": "a@b.co"},
        )
    assert mock.last.query == {"limit": "20", "email": "a@b.co"}


@both
async def test_malformed_success_envelope_raises(is_async: bool) -> None:
    # A 2xx body that is not a NombaOne envelope (no `data`) must not be handed back.
    mock = MockAPI().raw(200, '{"unexpected": true}', headers={"content-type": "application/json"})
    async with make_client(is_async, mock, max_retries=0) as client:
        with pytest.raises(APIError) as exc_info:
            await do_request(client, "get", "/customers")
    assert exc_info.value.code == "SYSTEM_INTERNAL_ERROR"
