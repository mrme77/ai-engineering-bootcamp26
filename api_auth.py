"""Authenticate calls from the Streamlit server before any model work."""

import os
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer = HTTPBearer(auto_error=False)


def require_api_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> None:
    """Reject missing or incorrect server tokens, failing closed if unconfigured.

    Args:
        credentials: The caller's HTTP Bearer credentials.

    Raises:
        HTTPException: If server configuration or caller credentials are invalid.
    """
    expected = os.environ.get("ASK_API_TOKEN", "").strip()
    if len(expected) < 32:
        raise HTTPException(status_code=503, detail="Backend access protection is not configured.")
    if credentials is None or not compare_digest(
        credentials.credentials.encode("utf-8"), expected.encode("utf-8")
    ):
        raise HTTPException(
            status_code=401,
            detail="Valid backend access credentials are required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
