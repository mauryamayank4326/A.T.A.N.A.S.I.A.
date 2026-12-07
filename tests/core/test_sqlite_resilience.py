import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.sqlite_resilience import (
    is_sqlite_busy_error,
    run_with_sqlite_busy_retry,
)


def make_operational_error(message: str) -> OperationalError:
    return OperationalError(
        "statement",
        {},
        Exception(message),
    )


def test_detects_database_locked():
    exc = make_operational_error("database is locked")

    assert is_sqlite_busy_error(exc) is True


def test_detects_database_busy():
    exc = make_operational_error("database is busy")

    assert is_sqlite_busy_error(exc) is True


def test_does_not_retry_other_operational_errors():
    exc = make_operational_error("no such table: scans")

    assert is_sqlite_busy_error(exc) is False


@pytest.mark.asyncio
async def test_busy_operation_retries_after_rolling_back_attempt():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    attempts = 0
    attempt_sessions: list[AsyncSession] = []
    attempt_transactions = []

    def tracking_session_factory() -> AsyncSession:
        session = session_factory()
        attempt_sessions.append(session)
        return session

    async def operation(session: AsyncSession) -> int:
        nonlocal attempts
        attempts += 1
        transaction = session.get_transaction()
        assert transaction is not None
        attempt_transactions.append(transaction)
        await session.execute(text("INSERT INTO retry_probe (value) VALUES (1)"))

        if attempts == 1:
            raise make_operational_error("database is locked")

        return attempts

    try:
        async with engine.begin() as connection:
            await connection.execute(text("CREATE TABLE retry_probe (value INTEGER NOT NULL)"))

        result = await run_with_sqlite_busy_retry(
            tracking_session_factory,
            operation,
            max_attempts=2,
            initial_delay_seconds=0,
            max_delay_seconds=0,
        )

        async with engine.connect() as connection:
            row_count = await connection.scalar(text("SELECT COUNT(*) FROM retry_probe"))

        assert result == 2
        assert row_count == 1
        assert len(attempt_sessions) == 2
        assert attempt_sessions[0] is not attempt_sessions[1]
        assert attempt_transactions[0] is not attempt_transactions[1]
    finally:
        await engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize("attempts", [0, -1, True])
async def test_invalid_attempt_count_is_rejected(attempts):
    async def operation(_session: AsyncSession) -> None:
        return None

    with pytest.raises(ValueError, match="max_attempts must be at least 1"):
        await run_with_sqlite_busy_retry(
            lambda: None,
            operation,
            max_attempts=attempts,
        )
