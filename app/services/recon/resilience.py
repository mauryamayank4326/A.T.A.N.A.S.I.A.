
import asyncio
import math
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int = 3
    initial_delay_seconds: float = 0.5
    max_delay_seconds: float = 4.0
    max_retry_after_seconds: float = 10.0
    jitter_seconds: float = 0.25

    def __post_init__(self) -> None:
        if (
            isinstance(self.max_attempts, bool)
            or not isinstance(self.max_attempts, int)
            or self.max_attempts < 1
        ):
            raise ValueError("max_attempts must be at least 1")

        values = (
            self.initial_delay_seconds,
            self.max_delay_seconds,
            self.max_retry_after_seconds,
            self.jitter_seconds,
        )

        if any(
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
            or value < 0
            for value in values
        ):
            raise ValueError("Retry delays cannot be negative")

        if self.max_delay_seconds < self.initial_delay_seconds:
            raise ValueError(
                "max_delay_seconds cannot be less than initial_delay_seconds"
            )


DEFAULT_RETRY_POLICY = RetryPolicy()

RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
RETRYABLE_METHODS = frozenset({"GET", "HEAD"})


def parse_retry_after(
    value: str | None,
    *,
    now: datetime | None = None,
) -> float | None:
    """Parse Retry-After as delta-seconds or an HTTP date."""
    if not value:
        return None

    try:
        seconds = float(value.strip())
        if math.isfinite(seconds) and seconds >= 0:
            return seconds
        return None
    except ValueError:
        pass

    try:
        retry_at = parsedate_to_datetime(value)
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)

        current = now or datetime.now(timezone.utc)
        return max(0.0, (retry_at - current).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None


def calculate_backoff(
    attempt: int,
    policy: RetryPolicy,
    *,
    jitter_fn: Callable[[float, float], float] = random.uniform,
) -> float:
    """Calculate capped exponential backoff with bounded jitter."""
    if (
        isinstance(attempt, bool)
        or not isinstance(attempt, int)
        or attempt < 1
    ):
        raise ValueError("attempt must be at least 1")

    base = min(
        policy.max_delay_seconds,
        policy.initial_delay_seconds * (2 ** (attempt - 1)),
    )

    jitter = jitter_fn(0.0, policy.jitter_seconds)
    return min(policy.max_delay_seconds, base + max(0.0, jitter))


def _retry_after_delay(
    response: httpx.Response,
    policy: RetryPolicy,
) -> float | None:
    parsed = parse_retry_after(response.headers.get("Retry-After"))
    if parsed is None:
        return None

    # Do not sleep longer than the configured maximum.
    return min(parsed, policy.max_retry_after_seconds)


def _is_retryable_transport_error(exc: Exception) -> bool:
    return isinstance(
        exc,
        httpx.TimeoutException
        | httpx.NetworkError
        | httpx.RemoteProtocolError,
    )


async def request_with_retry(
    request: Callable[[], Awaitable[httpx.Response]],
    *,
    method: str,
    policy: RetryPolicy = DEFAULT_RETRY_POLICY,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    jitter_fn: Callable[[float, float], float] = random.uniform,
) -> httpx.Response:
    """
    Execute a request with bounded retries.

    Only GET and HEAD are retried automatically. The callable should
    perform one request using an existing, configured HTTP client.

    HTTP responses are returned unchanged after the final attempt so
    provider-specific code can map status codes to its own exceptions.
    """
    normalized_method = method.upper()
    if normalized_method not in RETRYABLE_METHODS:
        raise ValueError(
            f"Automatic retries are not enabled for {normalized_method}"
        )

    for attempt in range(1, policy.max_attempts + 1):
        try:
            response = await request()
        except Exception as exc:
            if (
                not _is_retryable_transport_error(exc)
                or attempt == policy.max_attempts
            ):
                raise

            delay = calculate_backoff(
                attempt,
                policy,
                jitter_fn=jitter_fn,
            )
            await sleep(delay)
            continue

        if (
            response.status_code not in RETRYABLE_STATUS_CODES
            or attempt == policy.max_attempts
        ):
            return response

        retry_after = (
            _retry_after_delay(response, policy)
            if response.status_code == 429
            else None
        )

        delay = (
            retry_after
            if retry_after is not None
            else calculate_backoff(
                attempt,
                policy,
                jitter_fn=jitter_fn,
            )
        )

        await sleep(delay)

    raise RuntimeError("Retry loop exited unexpectedly")
