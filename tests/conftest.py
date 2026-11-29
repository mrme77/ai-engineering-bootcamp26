"""Isolated usage limits and fake provider clients shared by API tests."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

import main
from usage_limits import ModelRequestLimiter

TEST_API_TOKEN = "test-only-backend-access-token-32-characters"


@pytest.fixture(autouse=True)
def isolated_usage_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give each test a fresh limiter without changing production behavior."""
    monkeypatch.setattr(main, "request_limiter", ModelRequestLimiter())
    monkeypatch.setenv("ASK_API_TOKEN", TEST_API_TOKEN)


@pytest.fixture
def api_client() -> TestClient:
    """Provide authenticated API calls while production auth remains enabled."""
    return TestClient(main.app, headers={"Authorization": f"Bearer {TEST_API_TOKEN}"})


@pytest.fixture
def model_client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Replace the SDK client and supply dummy credentials and accounting."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    constructor = Mock()
    constructor.return_value.__enter__ = Mock(return_value=constructor.return_value)
    constructor.return_value.__exit__ = Mock(return_value=False)
    constructor.return_value.chat.completions.create.return_value = Mock(
        choices=[Mock(message=Mock(content="Hello!"))],
        usage=Mock(model_dump=Mock(return_value={"total_tokens": 25, "cost": 0.0000045})),
    )
    monkeypatch.setattr(main, "OpenAI", constructor)
    return constructor
