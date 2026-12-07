from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.core.database import (
    create_database_engine,
    create_session_factory,
    dispose_database,
    initialize_database,
)
from app.models import ExposedPort, Scan, ScanStatus, Target
from app.services.orchestration.persistence import ReconnaissanceReportError
from app.services.orchestration.reconnaissance import ReconTask
from app.services.orchestration.scan_runner import run_scan_lifecycle
from app.services.recon.shodan import (
    ShodanHostObservation,
    ShodanSearchResult,
)
from app.services.recon.tcp_probe import TCPPortObservation, TCPPortStatus


@pytest.fixture
async def session_factory(
    tmp_path: Path,
) -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    settings = Settings(
        environment="test",
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'scan-lifecycle.db'}",
    )
    engine = create_database_engine(settings)

    try:
        await initialize_database(engine)
        yield create_session_factory(engine)
    finally:
        await dispose_database(engine)


@pytest.mark.asyncio
async def test_scan_lifecycle_persists_results_and_marks_failure(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with session_factory() as session:
        successful_target = Target(domain="success.example")
        failed_target = Target(domain="failure.example")
        session.add_all([successful_target, failed_target])
        await session.flush()

        successful_scan = Scan(target_id=successful_target.id)
        failed_scan = Scan(target_id=failed_target.id)
        session.add_all([successful_scan, failed_scan])
        await session.commit()

        successful_scan_id = successful_scan.id
        failed_scan_id = failed_scan.id

    async def successful_shodan_task() -> ShodanSearchResult:
        return ShodanSearchResult(
            domain="success.example",
            query="hostname:success.example",
            total=1,
            observations=(
                ShodanHostObservation(
                    ip="203.0.113.10",
                    port=443,
                    transport="tcp",
                    hostnames=("success.example",),
                    domains=("success.example",),
                    organization="Example Org",
                    product="nginx",
                    timestamp=None,
                ),
            ),
        )

    async def successful_tcp_task() -> tuple[TCPPortObservation, ...]:
        return (
            TCPPortObservation(
                host="203.0.113.20",
                port=8080,
                status=TCPPortStatus.OPEN,
                latency_ms=12.5,
                service_name="http-proxy",
                service_confidence="high",
            ),
        )

    successful_tasks = [
        ReconTask(name="shodan", execute=successful_shodan_task),
        ReconTask(name="tcp_ports", execute=successful_tcp_task),
    ]
    report = await run_scan_lifecycle(
        session_factory=session_factory,
        scan_id=str(successful_scan_id),
        tasks=successful_tasks,
    )

    assert report.completed_successfully

    async with session_factory() as session:
        saved_scan = await session.get(Scan, successful_scan_id)
        observations = list(
            await session.scalars(
                select(ExposedPort).where(ExposedPort.scan_id == successful_scan_id)
            )
        )

    assert saved_scan is not None
    assert saved_scan.status is ScanStatus.COMPLETED
    assert len(observations) == 2
    assert {
        (observation.host, observation.port, observation.protocol, observation.service_name)
        for observation in observations
    } == {
        ("203.0.113.10", 443, "tcp", None),
        ("203.0.113.20", 8080, "tcp", "http-proxy"),
    }

    async def failing_shodan_task() -> ShodanSearchResult:
        raise RuntimeError("Simulated Shodan failure.")

    failing_tasks = [
        ReconTask(name="shodan", execute=failing_shodan_task),
        ReconTask(name="tcp_ports", execute=successful_tcp_task),
    ]

    with pytest.raises(ReconnaissanceReportError, match="requires a ShodanSearchResult"):
        await run_scan_lifecycle(
            session_factory=session_factory,
            scan_id=str(failed_scan_id),
            tasks=failing_tasks,
        )

    async with session_factory() as session:
        failed_scan = await session.get(Scan, failed_scan_id)
        failed_observations = list(
            await session.scalars(
                select(ExposedPort).where(ExposedPort.scan_id == failed_scan_id)
            )
        )

    assert failed_scan is not None
    assert failed_scan.status is ScanStatus.FAILED
    assert failed_observations == []