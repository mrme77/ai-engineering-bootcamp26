"""Verify spending limits at their boundaries without provider requests."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import main
import usage_limits
from usage_limits import ModelRequestLimiter


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Control the monotonic clock without sleeping."""
    current = [100.0]
    monkeypatch.setattr(usage_limits, "monotonic", lambda: current[0])
    return current


def test_sixth_request_is_blocked_until_oldest_request_expires(clock: list[float]) -> None:
    """Use a rolling window with a precise boundary and retry duration."""
    limiter = ModelRequestLimiter()
    for _ in range(5):
        with limiter.slot():
            pass
        clock[0] += 1.0
    clock[0] = 159.2
    with pytest.raises(HTTPException) as error:
        with limiter.slot():
            pytest.fail("A sixth call must not acquire a slot")
    assert error.value.status_code == 429
    assert error.value.headers == {"Retry-After": "1"}
    clock[0] = 160.0
    with limiter.slot():
        pass
    with pytest.raises(HTTPException) as next_error:
        with limiter.slot():
            pytest.fail("Only the oldest request has expired")
    assert next_error.value.headers == {"Retry-After": "1"}


def test_concurrent_request_is_rejected_without_consuming_quota(clock: list[float]) -> None:
    """Hold a slot on one thread and reject another caller without queuing."""
    limiter = ModelRequestLimiter()
    entered, release = Event(), Event()

    def hold_slot() -> None:
        """Keep the first call active until the test releases it."""
        with limiter.slot():
            entered.set()
            assert release.wait(timeout=5)

    with ThreadPoolExecutor(max_workers=1) as executor:
        active = executor.submit(hold_slot)
        try:
            assert entered.wait(timeout=5)
            with pytest.raises(HTTPException) as error:
                with limiter.slot():
                    pytest.fail("Concurrent calls must be rejected")
            assert error.value.status_code == 429
            assert error.value.headers == {"Retry-After": "1"}
        finally:
            release.set()
        active.result(timeout=5)
    for _ in range(4):
        with limiter.slot():
            pass


def test_failed_call_releases_slot_but_still_consumes_quota(clock: list[float]) -> None:
    """Failure must neither deadlock future callers nor refund a charged call."""
    limiter = ModelRequestLimiter()
    for _ in range(5):
        with pytest.raises(RuntimeError, match="provider failed"):
            with limiter.slot():
                raise RuntimeError("provider failed")
    with pytest.raises(HTTPException):
        with limiter.slot():
            pytest.fail("Failed calls still count toward the minute quota")


def test_api_rejects_sixth_question_before_calling_provider(model_client: Mock, clock: list[float], api_client: TestClient) -> None:
    """Direct API callers share the same quota as the browser UI."""
    client = api_client
    for _ in range(5):
        assert client.post("/ask", json={"question": "Hello"}).status_code == 200
    rejected = client.post("/ask", json={"question": "Hello"})
    assert rejected.status_code == 429
    assert rejected.headers["Retry-After"] == "60"
    assert model_client.return_value.chat.completions.create.call_count == 5
    assert client.get("/health").status_code == 200


def test_api_busy_rejection_does_not_call_provider(model_client: Mock, api_client: TestClient) -> None:
    """Enforce the concurrency guard at the route boundary."""
    with main.request_limiter.slot():
        response = api_client.post("/ask", json={"question": "Hello"})
    assert response.status_code == 429
    model_client.assert_not_called()


def test_invalid_inputs_do_not_consume_model_quota(model_client: Mock, clock: list[float], api_client: TestClient) -> None:
    """Reject oversized input before reserving quota; accept the exact maximum."""
    client = api_client
    for _ in range(6):
        assert client.post("/ask", json={"question": "x" * 2001}).status_code == 422
    for _ in range(5):
        assert client.post("/ask", json={"question": "x" * 2000}).status_code == 200
    assert model_client.return_value.chat.completions.create.call_count == 5
    assert model_client.return_value.chat.completions.create.call_args.kwargs["max_completion_tokens"] == 500
