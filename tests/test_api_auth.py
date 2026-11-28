"""Verify direct callers cannot bypass cohort access to spend model credits."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

import main
from ask_client import request_answer


@pytest.mark.parametrize("authorization", [None, "Bearer wrong-token", "Basic invalid", "Bearer"])
def test_unauthorized_calls_stop_before_key_lookup_or_model_work(
    monkeypatch: pytest.MonkeyPatch, model_client: Mock, authorization: str | None,
) -> None:
    """Require the server token even when question input itself is invalid."""
    lookup = Mock()
    monkeypatch.setattr(main, "get_api_key", lookup)
    headers = {} if authorization is None else {"Authorization": authorization}
    response = TestClient(main.app).post("/ask", json={"question": "Hello"}, headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    lookup.assert_not_called()
    model_client.assert_not_called()


@pytest.mark.parametrize("token", ["", "too-short"])
def test_unconfigured_backend_fails_closed(
    monkeypatch: pytest.MonkeyPatch, model_client: Mock, token: str,
) -> None:
    """Missing protection must never silently allow public provider requests."""
    monkeypatch.setenv("ASK_API_TOKEN", token)
    response = TestClient(main.app).post("/ask", json={"question": "Hello"})
    assert response.status_code == 503
    model_client.assert_not_called()
    assert TestClient(main.app).get("/health").status_code == 200


def test_rejected_auth_does_not_use_quota(model_client: Mock, api_client: TestClient) -> None:
    """Repeated unauthenticated attempts leave authenticated model quota intact."""
    public = TestClient(main.app)
    for _ in range(7):
        assert public.post("/ask", json={"question": "Hello"}).status_code == 401
    for _ in range(5):
        assert api_client.post("/ask", json={"question": "Hello"}).status_code == 200
    assert model_client.return_value.chat.completions.create.call_count == 5


@pytest.mark.parametrize("token", ["", "too-short"])
def test_ui_client_rejects_missing_token_without_request(
    monkeypatch: pytest.MonkeyPatch, token: str,
) -> None:
    """Do not issue unauthenticated HTTP calls when UI setup is incomplete."""
    monkeypatch.setenv("ASK_API_TOKEN", token)
    post = Mock()
    monkeypatch.setattr("ask_client.httpx.post", post)
    with pytest.raises(ValueError, match="ASK_API_TOKEN"):
        request_answer("https://backend.example", "Hello")
    post.assert_not_called()
