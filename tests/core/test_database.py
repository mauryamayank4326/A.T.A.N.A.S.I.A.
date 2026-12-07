"""Tests for M.A.U.R.Y.A. asynchronous SQLite persistence."""

from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import Settings
from app.core.database import (
    SQLITE_BUSY_TIMEOUT_MS,
    create_database_engine,
    create_session_factory,
    dispose_database,
    initialize_database,
)
from app.models import Base
from app.services.persistence.database_diagnostics import (
    get_sqlite_diagnostics,
    get_wal_checkpoint_status,
)

EXPECTED_TABLES = {
    "targets",
    "scans",
    "subdomains",
    "exposed_ports",
    "discovered_emails",
}


@pytest.fixture
def database_settings(tmp_path: Path) -> Settings:
    """Create isolated test database settings."""
    database_path = tmp_path / "test.db"

    return Settings(
        app_name="M.A.U.R.Y.A. Test",
        environment="test",
        debug=False,
        database_url=f"sqlite+aiosqlite:///{database_path}",
    )


@pytest.fixture
async def database_engine(
    database_settings: Settings,
) -> AsyncGenerator[AsyncEngine, None]:
    """Create and dispose an isolated test database engine."""
    engine = create_database_engine(database_settings)

    try:
        yield engine
    finally:
        await dispose_database(engine)


async def _get_table_names(engine: AsyncEngine) -> set[str]:
    """Return the table names present in the database."""
    async with engine.connect() as connection:
        return await connection.run_sync(
            lambda sync_connection: set(inspect(sync_connection).get_table_names())
        )


def test_all_expected_models_are_registered() -> None:
    """Verify every expected model is registered on the declarative base."""
    assert EXPECTED_TABLES.issubset(set(Base.metadata.tables))


@pytest.mark.asyncio
async def test_database_connectivity(
    database_engine: AsyncEngine,
) -> None:
    """Verify initialization creates all registered model tables."""
    await initialize_database(database_engine)

    table_names = await _get_table_names(database_engine)

    async with database_engine.connect() as connection:
        result = await connection.execute(text("SELECT 1"))

        assert EXPECTED_TABLES.issubset(table_names)
        assert result.scalar_one() == 1


@pytest.mark.asyncio
async def test_initialize_database_is_idempotent(
    database_engine: AsyncEngine,
) -> None:
    """Verify initialization can run repeatedly without error."""
    await initialize_database(database_engine)
    await initialize_database(database_engine)

    table_names = await _get_table_names(database_engine)

    assert EXPECTED_TABLES.issubset(table_names)


@pytest.mark.asyncio
async def test_initialized_database_has_history_indexes(
    database_engine: AsyncEngine,
) -> None:
    """Verify history indexes exist in SQLite with their expected columns."""
    await initialize_database(database_engine)

    expected_indexes = {
        "scans": ("ix_scans_target_id_created_at", ("target_id", "created_at")),
        "subdomains": ("ix_subdomains_scan_id_created_at", ("scan_id", "created_at")),
        "exposed_ports": (
            "ix_exposed_ports_scan_id_created_at",
            ("scan_id", "created_at"),
        ),
        "discovered_emails": (
            "ix_discovered_emails_scan_id_created_at",
            ("scan_id", "created_at"),
        ),
    }

    async with database_engine.connect() as connection:
        for table, (expected_index, expected_columns) in expected_indexes.items():
            indexes = await connection.exec_driver_sql(f"PRAGMA index_list('{table}')")
            assert expected_index in {row[1] for row in indexes}

            index_columns = await connection.exec_driver_sql(
                f"PRAGMA index_info('{expected_index}')"
            )
            assert tuple(row[2] for row in index_columns) == expected_columns


@pytest.mark.asyncio
async def test_sqlite_wal_configuration(
    database_engine: AsyncEngine,
) -> None:
    """Verify that SQLite runtime configuration is correct."""
    async with database_engine.connect() as connection:
        journal_mode = await connection.execute(text("PRAGMA journal_mode"))
        synchronous = await connection.execute(text("PRAGMA synchronous"))
        foreign_keys = await connection.execute(text("PRAGMA foreign_keys"))

        assert journal_mode.scalar_one().lower() == "wal"
        assert synchronous.scalar_one() == 1
        assert foreign_keys.scalar_one() == 1


@pytest.mark.asyncio
async def test_sqlite_diagnostics_report_configured_values(
    database_engine: AsyncEngine,
) -> None:
    session_factory = create_session_factory(database_engine)

    async with session_factory() as session:
        diagnostics = await get_sqlite_diagnostics(session)
        checkpoint = await get_wal_checkpoint_status(session)

    assert diagnostics == {
        "journal_mode": "wal",
        "foreign_keys_enabled": True,
        "busy_timeout_ms": SQLITE_BUSY_TIMEOUT_MS,
    }
    assert set(checkpoint) == {"busy", "log_frames", "checkpointed_frames"}
    assert all(value >= 0 for value in checkpoint.values())


@pytest.mark.asyncio
async def test_sqlite_foreign_keys_are_enforced(
    database_engine: AsyncEngine,
) -> None:
    """Verify an observation cannot reference a nonexistent scan."""
    await initialize_database(database_engine)

    with pytest.raises(IntegrityError):
        async with database_engine.begin() as connection:
            await connection.execute(
                text(
                    """
                    INSERT INTO exposed_ports (
                        id, scan_id, host, port, protocol, created_at, updated_at
                    ) VALUES (
                        '00000000-0000-0000-0000-000000000001',
                        '00000000-0000-0000-0000-000000000002',
                        'example.com',
                        443,
                        'tcp',
                        '2026-01-01T00:00:00',
                        '2026-01-01T00:00:00'
                    )
                    """
                )
            )


@pytest.mark.asyncio
async def test_session_factory(
    database_engine: AsyncEngine,
) -> None:
    """Verify that the async session factory creates usable sessions."""
    session_factory = create_session_factory(database_engine)

    async with session_factory() as session:
        result = await session.execute(text("SELECT 1"))

        assert result.scalar_one() == 1
