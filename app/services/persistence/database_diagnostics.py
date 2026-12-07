from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def get_sqlite_diagnostics(
    session: AsyncSession,
) -> dict[str, object]:
    """Collect SQLite journal, foreign-key, and busy-timeout settings."""
    dialect_name = session.bind.dialect.name if session.bind else ""

    if dialect_name != "sqlite":
        raise ValueError("SQLite diagnostics require a SQLite session")

    journal_result = await session.execute(text("PRAGMA journal_mode"))
    foreign_keys_result = await session.execute(text("PRAGMA foreign_keys"))
    busy_timeout_result = await session.execute(text("PRAGMA busy_timeout"))

    return {
        "journal_mode": journal_result.scalar_one(),
        "foreign_keys_enabled": bool(foreign_keys_result.scalar_one()),
        "busy_timeout_ms": busy_timeout_result.scalar_one(),
    }


async def get_wal_checkpoint_status(
    session: AsyncSession,
) -> dict[str, int]:
    """
    Inspect WAL checkpoint status using PASSIVE mode.

    PASSIVE does not force readers to finish or block them waiting
    for a more aggressive checkpoint.
    """
    dialect_name = session.bind.dialect.name if session.bind else ""

    if dialect_name != "sqlite":
        raise ValueError("WAL checkpoint inspection requires SQLite")

    result = await session.execute(text("PRAGMA wal_checkpoint(PASSIVE)"))
    busy, log_frames, checkpointed_frames = result.one()

    return {
        "busy": int(busy),
        "log_frames": int(log_frames),
        "checkpointed_frames": int(checkpointed_frames),
    }
