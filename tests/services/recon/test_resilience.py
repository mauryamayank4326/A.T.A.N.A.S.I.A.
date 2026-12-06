"""Tests for bounded HTTP retry resilience."""

from datetime import datetime, timezone

import httpx
import pytest

from app.services.recon.resilience import (
    RetryPolicy,
    calculate_backoff,
    parse_retry_after,
    request_with_retry,
)


@pytest.fixture
def policy():
    return RetryPolicy(
        max_attempts=3,
        initial_delay_seconds=0.1,
        max_delay_seconds=1.0,
        max_retry_after_seconds=2.0,
        jitter_seconds=0.0,
    )


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "3"])
def test_retry_policy_rejects_invalid_attempt_count(value) -> None:
    with pytest.raises(ValueError, match="max_attempts"):
        RetryPolicy(max_attempts=value)


@pytest.mark.asyncio
async def test_successful_request_is_not_retried(policy):
    calls = 0

    async def request():
        nonlocal calls
        calls += 1
        return httpx.Response(200)

    async def no_sleep(_delay):
        pytest.fail("Sleep should not be called")

    response = await request_with_retry(
        request,
        method="GET",
        policy=policy,
        sleep=no_sleep,
    )

    assert response.status_code == 200
    assert calls == 1


@pytest.mark.asyncio
async def test_server_error_is_retried(policy):
    calls = 0
    delays = []

    async def request():
        nonlocal calls
        calls += 1
        status = 503 if calls == 1 else 200
        return httpx.Response(status)

    async def record_sleep(delay):
        delays.append(delay)

    response = await request_with_retry(
        request,
        method="GET",
        policy=policy,
        sleep=record_sleep,
    )

    assert response.status_code == 200
    assert calls == 2
    assert delays == [0.1]


@pytest.mark.asyncio
async def test_retry_stops_after_max_attempts(policy):
    calls = 0

    async def request():
        nonlocal calls
        calls += 1
        return httpx.Response(503)

    async def no_sleep(_delay):
        return None

    response = await request_with_retry(
        request,
        method="GET",
        policy=policy,
        sleep=no_sleep,
    )

    assert response.status_code == 503
    assert calls == policy.max_attempts


@pytest.mark.asyncio
async def test_timeout_is_retried(policy):
    calls = 0

    async def request():
        nonlocal calls
        calls += 1

        if calls == 1:
            raise httpx.ReadTimeout("temporary timeout")

        return httpx.Response(200)

    async def no_sleep(_delay):
        return None

    response = await request_with_retry(
        request,
        method="GET",
        policy=policy,
        sleep=no_sleep,
    )

    assert response.status_code == 200
    assert calls == 2


@pytest.mark.asyncio
async def test_authentication_failure_is_not_retried(policy):
    calls = 0

    async def request():
        nonlocal calls
        calls += 1
        return httpx.Response(401)

    async def no_sleep(_delay):
        pytest.fail("Authentication failures must not be retried")

    response = await request_with_retry(
        request,
        method="GET",
        policy=policy,
        sleep=no_sleep,
    )

    assert response.status_code == 401
    assert calls == 1


@pytest.mark.asyncio
async def test_429_respects_retry_after(policy):
    calls = 0
    delays = []

    async def request():
        nonlocal calls
        calls += 1

        if calls == 1:
            return httpx.Response(
                429,
                headers={"Retry-After": "1"},
            )

        return httpx.Response(200)

    async def record_sleep(delay):
        delays.append(delay)

    response = await request_with_retry(
        request,
        method="GET",
        policy=policy,
        sleep=record_sleep,
    )

    assert response.status_code == 200
    assert delays == [1.0]


@pytest.mark.asyncio
async def test_retry_after_is_capped(policy):
    calls = 0
    delays = []

    async def request():
        nonlocal calls
        calls += 1

        if calls == 1:
            return httpx.Response(
                429,
                headers={"Retry-After": "100"},
            )

        return httpx.Response(200)

    async def record_sleep(delay):
        delays.append(delay)

    await request_with_retry(
        request,
        method="GET",
        policy=policy,
        sleep=record_sleep,
    )

    assert delays == [policy.max_retry_after_seconds]


@pytest.mark.asyncio
async def test_post_is_not_retried(policy):
    async def request():
        return httpx.Response(200)

    with pytest.raises(ValueError):
        await request_with_retry(
            request,
            method="POST",
            policy=policy,
        )


def test_calculate_backoff_is_capped(policy):
    delay = calculate_backoff(
        10,
        policy,
        jitter_fn=lambda _low, _high: 0.0,
    )

    assert delay == policy.max_delay_seconds


def test_calculate_backoff_is_capped_with_bounded_jitter() -> None:
    policy = RetryPolicy(
        initial_delay_seconds=0.5,
        max_delay_seconds=1.0,
        jitter_seconds=0.25,
    )

    assert calculate_backoff(1, policy, jitter_fn=lambda low, high: 0.25) == 0.75
    assert calculate_backoff(10, policy, jitter_fn=lambda low, high: 0.25) == 1.0


def test_parse_retry_after_delta_seconds():
    assert parse_retry_after("3") == 3.0


def test_parse_retry_after_supports_seconds_and_http_date() -> None:
    now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)

    assert parse_retry_after("15", now=now) == 15.0
    assert parse_retry_after("Sun, 06 Dec 2026 12:00:30 GMT", now=now) == 30.0


def test_parse_retry_after_invalid_value():
    assert parse_retry_after("not-a-date") is None


@pytest.mark.asyncio
async def test_request_with_retry_retries_connect_error_then_returns_success() -> None:
    calls = 0

    async def request() -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectError("temporary outage")
        return httpx.Response(200)

    async def sleep(delay: float) -> None:
        pass

    response = await request_with_retry(
        request,
        method="HEAD",
        sleep=sleep,
        jitter_fn=lambda low, high: 0.0,
    )

    assert response.status_code == 200
    assert calls == 2


@pytest.mark.asyncio
async def test_request_with_retry_does_not_retry_arbitrary_exception() -> None:
    async def request() -> httpx.Response:
        raise RuntimeError("not transient")

    with pytest.raises(RuntimeError, match="not transient"):
        await request_with_retry(request, method="GET")
