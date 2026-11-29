"""Exercise Google access gating without contacting Google or OpenRouter."""

from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "streamlit_app.py"
CohortApp = tuple[AppTest, Mock, Mock, dict[str, object]]


@pytest.fixture
def cohort_app(
    monkeypatch: pytest.MonkeyPatch,
) -> CohortApp:
    """Supply a simulated Google identity and test-only server configuration."""
    monkeypatch.setenv("COHORT_ALLOWED_EMAILS", "learner@example.com")
    monkeypatch.setenv("ASK_API_URL", "https://backend.example")
    claims: dict[str, object] = {
        "email": "learner@example.com", "email_verified": True,
        "iss": "https://accounts.google.com",
    }
    user = Mock(is_logged_in=True)
    user.get.side_effect = claims.get
    monkeypatch.setattr("cohort_auth.st.user", user)
    post = Mock(return_value=httpx.Response(
        200, request=httpx.Request("POST", "https://backend.example/ask"),
        json={"answer": "Hello", "model": "gpt-4o-mini", "tokens_used": 10, "cost_usd": 0.000001},
    ))
    monkeypatch.setattr("ask_client.httpx.post", post)
    app = AppTest.from_file(APP_PATH)
    app.secrets["auth"] = {
        "redirect_uri": "http://localhost:8501/oauth2callback",
        "cookie_secret": "test-only-cookie-signing-secret-32-characters",
        "client_id": "test-client-id", "client_secret": "test-client-secret",
        "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration",
    }
    return app, user, post, claims


def test_signed_out_users_see_login_without_question_form(cohort_app: CohortApp, monkeypatch: pytest.MonkeyPatch) -> None:
    """Anonymous visitors cannot reach the paid request path."""
    app, user, post, _ = cohort_app
    user.is_logged_in = False
    login = Mock()
    monkeypatch.setattr("cohort_auth.st.login", login)
    app.run()
    assert not app.exception
    assert not app.text_area
    app.button(key="google_login").click().run()
    login.assert_called_once_with()
    post.assert_not_called()


def test_approved_user_can_submit_and_logout(cohort_app: CohortApp, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verified cohort members use authenticated server calls and can sign out."""
    app, _, post, _ = cohort_app
    logout = Mock()
    monkeypatch.setattr("cohort_auth.st.logout", logout)
    app.run()
    assert not app.exception
    app.text_area[0].input("Hello")
    app.button(key="ask_submit").click().run()
    assert not app.exception
    assert app.metric[0].value == "10"
    assert post.call_args.kwargs["headers"]["Authorization"].startswith("Bearer ")
    app.button(key="cohort_logout").click().run()
    logout.assert_called_once_with()


@pytest.mark.parametrize("updates", [
    {"email": "outsider@example.com"}, {"email": None},
    {"email_verified": False}, {"email_verified": "true"},
    {"iss": "https://untrusted.example"}, {"iss": None},
])
def test_unapproved_or_unverified_identity_cannot_submit(cohort_app: CohortApp, updates: dict[str, object]) -> None:
    """A login alone never grants access without verified Google membership."""
    app, _, post, claims = cohort_app
    claims.update(updates)
    app.run()
    assert not app.exception
    assert app.error
    assert not app.text_area
    assert app.button(key="cohort_logout")
    post.assert_not_called()


@pytest.mark.parametrize("allowlist", ["", "  ,  "])
def test_empty_cohort_configuration_fails_closed(
    cohort_app: CohortApp, monkeypatch: pytest.MonkeyPatch, allowlist: str,
) -> None:
    """An unconfigured cohort must not default to admitting all Google users."""
    app, _, post, _ = cohort_app
    monkeypatch.setenv("COHORT_ALLOWED_EMAILS", allowlist)
    app.run()
    assert not app.exception
    assert app.error
    assert not app.text_area
    post.assert_not_called()


@pytest.mark.parametrize("updates", [{"client_secret": ""}, {"cookie_secret": "short"}, {"server_metadata_url": "https://untrusted.example"}])
def test_incomplete_google_configuration_blocks_access(cohort_app: CohortApp, updates: dict[str, str]) -> None:
    """Missing secrets must not accidentally expose the question form."""
    app, _, post, _ = cohort_app
    app.secrets["auth"].update(updates)
    app.run()
    assert not app.exception
    assert app.error
    assert not app.text_area
    post.assert_not_called()


def test_allowlist_changes_apply_on_next_rerun(cohort_app: CohortApp, monkeypatch: pytest.MonkeyPatch) -> None:
    """Removing membership blocks a previously authenticated session."""
    app, _, post, _ = cohort_app
    app.run()
    assert app.text_area
    monkeypatch.setenv("COHORT_ALLOWED_EMAILS", "other@example.com")
    app.run()
    assert not app.text_area
    assert app.error
    post.assert_not_called()


def test_missing_auth_table_shows_setup_error(cohort_app: CohortApp) -> None:
    """Missing TOML configuration must stop access with a useful message."""
    app, _, post, _ = cohort_app
    app.secrets.pop("auth")
    app.secrets["other"] = {"configured": True}
    app.run()
    assert not app.exception
    assert "not configured" in app.error[0].value
    assert not app.text_area
    post.assert_not_called()
