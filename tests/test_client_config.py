"""Client construction: key -> host derivation, options, and guardrails."""

from __future__ import annotations

import httpx
import pytest

from nombaone import AsyncNombaone, Nombaone, NombaoneError
from nombaone._constants import BASE_URLS

from .helpers import MockAPI


def _mock_client() -> httpx.Client:
    return httpx.Client(transport=MockAPI().transport())


def test_missing_key_raises_actionable_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NOMBAONE_API_KEY", raising=False)
    with pytest.raises(NombaoneError, match="Missing API key"):
        Nombaone()


def test_unknown_prefix_without_base_url_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NOMBAONE_API_KEY", raising=False)
    with pytest.raises(NombaoneError, match="Unrecognized API key format"):
        Nombaone("sk_test_not_a_nomba_key")


def test_unknown_prefix_with_base_url_is_allowed() -> None:
    with Nombaone(
        "sk_custom", base_url="https://proxy.internal", http_client=_mock_client()
    ) as client:
        assert client.base_url == "https://proxy.internal"
        # Unknown prefix + explicit base_url falls back to sandbox mode.
        assert client.mode == "sandbox"


def test_sandbox_key_derives_sandbox_host() -> None:
    with Nombaone("nbo_sandbox_abc", http_client=_mock_client()) as client:
        assert client.mode == "sandbox"
        assert client.base_url == BASE_URLS["sandbox"]


def test_live_key_derives_live_host() -> None:
    with Nombaone("nbo_live_abc", http_client=_mock_client()) as client:
        assert client.mode == "live"
        assert client.base_url == BASE_URLS["live"]


def test_explicit_base_url_wins_over_derived_host() -> None:
    with Nombaone(
        "nbo_live_abc", base_url="http://localhost:8600/", http_client=_mock_client()
    ) as client:
        # Trailing slash trimmed; /v1 is never in base_url.
        assert client.base_url == "http://localhost:8600"
        assert client.mode == "live"


def test_api_key_read_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NOMBAONE_API_KEY", "nbo_sandbox_from_env")
    with Nombaone(http_client=_mock_client()) as client:
        assert client.mode == "sandbox"


def test_explicit_key_beats_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NOMBAONE_API_KEY", "nbo_sandbox_from_env")
    with Nombaone("nbo_live_explicit", http_client=_mock_client()) as client:
        assert client.mode == "live"


def test_negative_max_retries_is_clamped_to_zero() -> None:
    with Nombaone("nbo_sandbox_abc", max_retries=-5, http_client=_mock_client()) as client:
        assert client._max_retries == 0


async def test_async_client_derives_host_and_closes() -> None:
    async with AsyncNombaone(
        "nbo_sandbox_abc", http_client=httpx.AsyncClient(transport=MockAPI().transport())
    ) as client:
        assert client.mode == "sandbox"
        assert client.base_url == BASE_URLS["sandbox"]
