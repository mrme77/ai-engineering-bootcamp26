"""Isolated usage limits and fake provider clients shared by API tests."""

from unittest.mock import Mock

import pytest

import main
from usage_limits import ModelRequestLimiter


@pytest.fixture(autouse=True)
def isolated_usage_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give each test a fresh limiter without changing production behavior."""
    monkeypatch.setattr(main, "request_limiter", ModelRequestLimiter())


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
