"""Require Google identity and explicit cohort membership in Streamlit."""

import logging
import os
from collections.abc import Mapping

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

GOOGLE_METADATA_URL = "https://accounts.google.com/.well-known/openid-configuration"
logger = logging.getLogger(__name__)


def require_cohort_login() -> None:
    """Stop rendering before the question form unless cohort access is verified.

    An empty allowlist or missing Google configuration grants nobody access.
    Membership is checked on every rerun, including each question submission.
    """
    allowed = {
        email.strip().casefold()
        for email in os.environ.get("COHORT_ALLOWED_EMAILS", "").split(",")
        if email.strip()
    }
    if not allowed:
        st.error("Cohort access is not configured. Ask the administrator to set COHORT_ALLOWED_EMAILS.")
        st.stop()

    try:
        auth = st.secrets["auth"]
    except (StreamlitSecretNotFoundError, KeyError) as exc:
        logger.warning("Google sign-in configuration unavailable: %s", type(exc).__name__)
        st.error("Google sign-in is not configured. Ask the administrator to configure the auth secrets file.")
        st.stop()

    required = ("redirect_uri", "cookie_secret", "client_id", "client_secret")
    if (
        not isinstance(auth, Mapping)
        or any(not isinstance(auth.get(key), str) or not auth[key].strip() for key in required)
        or len(auth["cookie_secret"]) < 32
        or auth.get("server_metadata_url") != GOOGLE_METADATA_URL
    ):
        st.error("Google sign-in configuration is incomplete. Ask the administrator to check the auth secrets file.")
        st.stop()

    if not st.user.is_logged_in:
        st.write("Sign in with your approved Google account to access the study cohort.")
        st.button("Sign in with Google", on_click=st.login, key="google_login", type="primary")
        st.stop()

    st.sidebar.button("Sign out", on_click=st.logout, key="cohort_logout")
    email = st.user.get("email")
    if (
        not isinstance(email, str)
        or st.user.get("email_verified") is not True
        or st.user.get("iss") not in ("https://accounts.google.com", "accounts.google.com")
        or email.casefold() not in allowed
    ):
        st.error("This Google account is not approved for the study cohort. Contact the administrator for access.")
        st.stop()
