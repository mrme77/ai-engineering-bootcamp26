"""Bound model spending for the single-process bootcamp demo."""

from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException

MAX_QUESTION_CHARACTERS = 2_000
MAX_OUTPUT_TOKENS = 500
MAX_REQUESTS_PER_MINUTE = 5
WINDOW_SECONDS = 60


class ModelRequestLimiter:
    """Allow one active call and five accepted calls per rolling minute.

    Failed provider calls consume quota because they may incur charges.
    """

    def __init__(self) -> None:
        """Initialize process-local state guarded against concurrent threads."""
        self._lock: Lock = Lock()
        self._accepted_at: deque[float] = deque()
        self._in_flight: bool = False

    @contextmanager
    def slot(self) -> Iterator[None]:
        """Reserve a model call or reject it immediately with HTTP 429.

        Yields:
            Control while this request owns the only model-call slot.

        Raises:
            HTTPException: If the app is busy or its rolling quota is full.
        """
        with self._lock:
            now = monotonic()
            while self._accepted_at and self._accepted_at[0] <= now - WINDOW_SECONDS:
                self._accepted_at.popleft()
            if len(self._accepted_at) >= MAX_REQUESTS_PER_MINUTE:
                wait = max(1, ceil(self._accepted_at[0] + WINDOW_SECONDS - now))
                raise HTTPException(
                    status_code=429,
                    detail="The app has reached its five-request-per-minute limit. Please wait before trying again.",
                    headers={"Retry-After": str(wait)},
                )
            if self._in_flight:
                raise HTTPException(
                    status_code=429,
                    detail="The app is answering another question. Please try again shortly.",
                    headers={"Retry-After": "1"},
                )
            self._accepted_at.append(now)
            self._in_flight = True

        try:
            yield
        finally:
            with self._lock:
                self._in_flight = False


# shortcut: memory is process-local and resets on restart; use a shared store
# before running multiple workers or backend instances.
request_limiter = ModelRequestLimiter()
