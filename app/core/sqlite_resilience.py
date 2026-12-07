import asyncio
from collections.abc import Awaitable, Callable
from secrets import SystemRandom
from typing import TypeVar

from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar("T")


class SQLiteRetryExhaustedError(RuntimeError):
    """Raised when SQLite lock contention exceeds retry limits."""


def is_sqlite_busy_error(exc: OperationalError) -> bool:
    """
    Identify SQLite busy/locked errors.

    SQLite driver messages differ, so check both the underlying
    SQLite error code when available and a conservative message fallback.
    """
    original = exc.orig

    error_code = getattr(original, "sqlite_errorcode", None)

    # SQLITE_BUSY = 5; SQLITE_LOCKED = 6.
    if error_code is not None:
        primary_code = error_code & 0xFF
        if primary_code in {5, 6}:
            return True

    message = str(original).lower()
    return (
        "database is locked" in message
        or "database table is locked" in message
        or "database is busy" in message
    )


async def run_with_sqlite_busy_retry(
    session_factory: Callable[[], AsyncSession],
    operation: Callable[[AsyncSession], Awaitable[T]],
    *,
    max_attempts: int = 3,
    initial_delay_seconds: float = 0.05,
    max_delay_seconds: float = 0.5,
) -> T:
    """
    Run a complete transactional operation with bounded SQLite retries.

    Each attempt receives a fresh AsyncSession and transaction. The operation
    must perform the complete unit of work, must not commit or roll back the
    session, and must be safe to repeat after a failed attempt is rolled back.
    It must not perform non-transactional side effects such as sending email
    or starting a remote scan.

    Do not use this helper around ``persist_execution_report``: that function
    already owns its transaction. Retrying that workflow requires moving
    transaction ownership so a single layer owns the entire transaction.
    """
    if isinstance(max_attempts, bool) or max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    if initial_delay_seconds < 0 or max_delay_seconds < initial_delay_seconds:
        raise ValueError("Invalid retry delay configuration")

    for attempt in range(1, max_attempts + 1):
        try:
            async with session_factory() as session:
                async with session.begin():
                    return await operation(session)

        except OperationalError as exc:
            if not is_sqlite_busy_error(exc):
                raise

            if attempt == max_attempts:
                raise SQLiteRetryExhaustedError(
                    "SQLite remained busy after the configured retries"
                ) from exc

            base_delay = min(
                max_delay_seconds,
                initial_delay_seconds * (2 ** (attempt - 1)),
            )
            delay = base_delay + SystemRandom().uniform(0, base_delay * 0.25)
            await asyncio.sleep(delay)

    raise SQLiteRetryExhaustedError("SQLite retry loop exhausted")
