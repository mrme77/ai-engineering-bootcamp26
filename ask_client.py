"""Authenticated HTTP client for the backend, without provider credentials."""

import os

import httpx
from pydantic import ValidationError

from api_models import AskResponse


def request_answer(api_url: str, question: str) -> AskResponse:
    """Call the backend once and validate its answer and accounting.

    Args:
        api_url: The backend base URL, configured on the Streamlit server.
        question: The learner's question.

    Returns:
        The validated answer and reported usage.

    Raises:
        ValueError: If the backend fails or returns an invalid response.
    """
    token = os.environ.get("ASK_API_TOKEN", "").strip()
    if len(token) < 32:
        raise ValueError("Backend access is not configured. Ask the administrator to set ASK_API_TOKEN.")
    try:
        response = httpx.post(
            f"{api_url.rstrip('/')}/ask",
            json={"question": question},
            headers={"Authorization": f"Bearer {token}"},
            timeout=45.0,
        )
        response.raise_for_status()
        return AskResponse.model_validate(response.json())
    except httpx.TimeoutException as exc:
        raise ValueError("The request timed out. Check the backend before trying again; the call may have been charged.") from exc
    except httpx.HTTPStatusError as exc:
        messages = {
            401: "Backend access was rejected. Ask the administrator to check ASK_API_TOKEN on both services.",
            422: "Enter a question between 1 and 2,000 characters and try again.",
            429: "The app is busy or has reached its five-question-per-minute limit. Wait a minute before trying again.",
            503: "The backend is missing its access token or OpenRouter key. Ask the administrator to check its environment settings.",
            502: "The provider response failed validation or could not be completed. Check the backend logs; the call may have been charged.",
            504: "The model request timed out. Check the backend before trying again; the call may have been charged.",
        }
        raise ValueError(messages.get(exc.response.status_code, "The backend could not complete the request. Check its logs.")) from exc
    except (httpx.RequestError, httpx.InvalidURL) as exc:
        raise ValueError("Cannot reach the backend. Start FastAPI and check ASK_API_URL.") from exc
    except (ValidationError, ValueError) as exc:
        raise ValueError("The backend returned an invalid answer or usage report. Check its /ask response.") from exc
