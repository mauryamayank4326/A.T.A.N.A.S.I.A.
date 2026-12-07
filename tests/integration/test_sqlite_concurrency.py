import asyncio

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.core.database import (
    create_database_engine,
    create_session_factory,
    dispose_database,
    initialize_database,
)
from app.models.exposed_port import ExposedPort
from app.models.scan import Scan
from app.models.target import Target
from app.services.persistence import reconnaissance as persistence_service
from app.services.persistence.reconnaissance import execute_scan_persistence
from app.services.recon.shodan import ShodanHostObservation, ShodanSearchResult


@pytest.fixture
async def sqlite_database(tmp_path):
    database_path = tmp_path / "concurrency_test.db"
    settings = Settings(
        app_name="M.A.U.R.Y.A. Test",
        environment="test",
        debug=False,
        database_url=f"sqlite+aiosqlite:///{database_path}",
    )
    engine = create_database_engine(settings)
    session_factory = create_session_factory(engine)

    try:
        await initialize_database(engine)
        yield engine, session_factory
    finally:
        await dispose_database(engine)


@pytest.fixture
async def scan_id(sqlite_database):
    _, session_factory = sqlite_database

    async with session_factory() as session:
        target = Target(domain="stress.example")
        session.add(target)
        await session.flush()

        scan = Scan(target_id=target.id)
        session.add(scan)
        await session.commit()

    return scan.id


def make_shodan_result(index: int) -> ShodanSearchResult:
    ip_address = f"198.51.100.{index + 1}"
    observation = ShodanHostObservation(
        ip=ip_address,
        port=22,
        transport="tcp",
        hostnames=("stress.example",),
        domains=("stress.example",),
        organization="Example Org",
        product="OpenSSH",
        timestamp=None,
    )

    return ShodanSearchResult(
        domain="stress.example",
        query="hostname:stress.example",
        total=1,
        observations=(observation,),
    )


async def persist_observation(
    session_factory: async_sessionmaker[AsyncSession],
    scan_id,
    index: int,
):
    async with session_factory() as session:
        return await execute_scan_persistence(
            session=session,
            scan_id=scan_id,
            shodan_result=make_shodan_result(index),
            tcp_observations=[],
        )


@pytest.mark.asyncio
async def test_database_uses_wal(sqlite_database):
    engine, _ = sqlite_database

    async with engine.connect() as connection:
        result = await connection.execute(text("PRAGMA journal_mode"))
        assert result.scalar_one().lower() == "wal"


@pytest.mark.asyncio
async def test_foreign_keys_are_enabled(sqlite_database):
    engine, _ = sqlite_database

    async with engine.connect() as connection:
        result = await connection.execute(text("PRAGMA foreign_keys"))
        assert result.scalar_one() == 1


@pytest.mark.asyncio
async def test_concurrent_read_sessions(sqlite_database):
    _, session_factory = sqlite_database

    async def read_database():
        async with session_factory() as session:
            result = await session.execute(text("SELECT 1"))
            return result.scalar_one()

    results = await asyncio.gather(*(read_database() for _ in range(10)))

    assert results == [1] * 10


@pytest.mark.asyncio
async def test_transaction_rollback_preserves_database(sqlite_database):
    _, session_factory = sqlite_database

    async with session_factory() as session:
        async with session.begin():
            await session.execute(text("CREATE TABLE IF NOT EXISTS rollback_probe (id INTEGER)"))

    with pytest.raises(RuntimeError):
        async with session_factory() as session:
            async with session.begin():
                await session.execute(text("INSERT INTO rollback_probe (id) VALUES (1)"))
                raise RuntimeError("simulated failure")

    async with session_factory() as session:
        result = await session.execute(text("SELECT COUNT(*) FROM rollback_probe"))

        assert result.scalar_one() == 0


@pytest.mark.asyncio
async def test_concurrent_independent_writes(sqlite_database):
    """Check that independent transactions complete under this test workload."""
    _, session_factory = sqlite_database

    async def write_probe(value: int):
        async with session_factory() as session:
            async with session.begin():
                await session.execute(
                    text("INSERT INTO concurrency_probe (value) VALUES (:value)"),
                    {"value": value},
                )

    async with session_factory() as session:
        async with session.begin():
            await session.execute(
                text(
                    "CREATE TABLE concurrency_probe "
                    "(id INTEGER PRIMARY KEY, value INTEGER NOT NULL)"
                )
            )

    await asyncio.gather(*(write_probe(value) for value in range(20)))

    async with session_factory() as session:
        result = await session.execute(text("SELECT COUNT(*) FROM concurrency_probe"))

        assert result.scalar_one() == 20


@pytest.mark.asyncio
async def test_persistence_concurrent_readers(sqlite_database, scan_id):
    _, session_factory = sqlite_database

    async def read_scan():
        async with session_factory() as session:
            return await session.scalar(select(Scan.id).where(Scan.id == scan_id))

    results = await asyncio.gather(*(read_scan() for _ in range(20)))

    assert results == [scan_id] * 20


@pytest.mark.asyncio
async def test_persistence_concurrent_writers_commit_all_records(sqlite_database, scan_id):
    engine, session_factory = sqlite_database

    results = await asyncio.gather(
        *(persist_observation(session_factory, scan_id, index) for index in range(10))
    )

    async with engine.connect() as connection:
        record_count = await connection.scalar(
            select(func.count()).select_from(ExposedPort).where(ExposedPort.scan_id == scan_id)
        )

    assert all(result.inserted == 1 for result in results)
    assert record_count == 10


@pytest.mark.asyncio
async def test_persistence_handles_50_concurrent_writes_and_wal_checkpoint(
    sqlite_database,
    scan_id,
):
    engine, session_factory = sqlite_database

    results = await asyncio.gather(
        *(persist_observation(session_factory, scan_id, index) for index in range(50))
    )

    async with engine.connect() as connection:
        record_count = await connection.scalar(
            select(func.count()).select_from(ExposedPort).where(ExposedPort.scan_id == scan_id)
        )
        checkpoint = (await connection.execute(text("PRAGMA wal_checkpoint(PASSIVE)"))).one()

    assert all(result.inserted == 1 for result in results)
    assert record_count == 50
    assert len(checkpoint) == 3
    assert all(isinstance(value, int) and value >= 0 for value in checkpoint)


@pytest.mark.asyncio
async def test_ten_injected_persistence_failures_leave_no_partial_rows(
    sqlite_database,
    scan_id,
    monkeypatch,
):
    engine, session_factory = sqlite_database
    persist_original = persistence_service.persist_reconnaissance_results

    async def persist_then_fail(
        session: AsyncSession,
        scan_id,
        shodan_result: ShodanSearchResult,
        tcp_observations,
    ):
        await persist_original(session, scan_id, shodan_result, tcp_observations)
        raise RuntimeError("injected failure after writes")

    monkeypatch.setattr(
        persistence_service,
        "persist_reconnaissance_results",
        persist_then_fail,
    )

    for index in range(10):
        with pytest.raises(RuntimeError, match="injected failure"):
            await persist_observation(session_factory, scan_id, index)

    async with engine.connect() as connection:
        record_count = await connection.scalar(
            select(func.count()).select_from(ExposedPort).where(ExposedPort.scan_id == scan_id)
        )

    assert record_count == 0


@pytest.mark.asyncio
async def test_twenty_repeated_observations_do_not_create_duplicates(
    sqlite_database,
    scan_id,
):
    engine, session_factory = sqlite_database

    results = await asyncio.gather(
        *(persist_observation(session_factory, scan_id, 0) for _ in range(20))
    )

    async with engine.connect() as connection:
        record_count = await connection.scalar(
            select(func.count()).select_from(ExposedPort).where(ExposedPort.scan_id == scan_id)
        )

    assert sum(result.inserted for result in results) == 1
    assert record_count == 1

    async with session_factory() as session:
        session.add(
            ExposedPort(
                scan_id=scan_id,
                host="198.51.100.1",
                port=22,
                protocol="tcp",
            )
        )
        with pytest.raises(IntegrityError):
            await session.flush()
        await session.rollback()
