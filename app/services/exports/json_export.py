from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    DiscoveredEmail,
    ExposedPort,
    Scan,
    Subdomain,
)
from app.schemas.exports import (
    ExportDiscoveredEmail,
    ExportExposedPort,
    ExportObservations,
    ExportScan,
    ExportSubdomain,
    ExportSummary,
    ExportTarget,
    ReconnaissanceJSONReport,
)


class JSONExportError(Exception):
    """Base exception for JSON export failures."""


class JSONExportScanNotFoundError(JSONExportError):
    """Raised when the requested scan does not exist."""


class JSONExportDataError(JSONExportError):
    """Raised when persisted data cannot form a valid report."""


def _require_aware_datetime(
    value: datetime | None,
) -> datetime | None:
    if value is None:
        return None

    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)

    return value


def _scan_status_value(status: object) -> str:
    value = getattr(status, "value", status)

    if not isinstance(value, str):
        raise JSONExportDataError("Scan status is not a valid string.")

    return value


async def build_scan_json_report(
    session: AsyncSession,
    scan_id: UUID,
) -> ReconnaissanceJSONReport:
    """
    Build a normalized JSON report from persisted scan observations.

    This function is read-only. It does not commit or modify ORM objects.
    """
    scan_statement = (
        select(Scan)
        .options(selectinload(Scan.target))
        .where(Scan.id == scan_id)
    )

    scan_result = await session.execute(scan_statement)
    scan = scan_result.scalar_one_or_none()

    if scan is None:
        raise JSONExportScanNotFoundError(
            f"Scan {scan_id} was not found."
        )

    if scan.target is None:
        raise JSONExportDataError(
            "The scan does not have an associated target."
        )

    subdomain_statement = (
        select(Subdomain)
        .where(Subdomain.scan_id == scan_id)
        .order_by(Subdomain.fqdn.asc(), Subdomain.id.asc())
    )

    port_statement = (
        select(ExposedPort)
        .where(ExposedPort.scan_id == scan_id)
        .order_by(
            ExposedPort.host.asc(),
            ExposedPort.port.asc(),
            ExposedPort.protocol.asc(),
            ExposedPort.id.asc(),
        )
    )

    email_statement = (
        select(DiscoveredEmail)
        .where(DiscoveredEmail.scan_id == scan_id)
        .order_by(DiscoveredEmail.email_address.asc(), DiscoveredEmail.id.asc())
    )

    subdomain_result = await session.execute(subdomain_statement)
    port_result = await session.execute(port_statement)
    email_result = await session.execute(email_statement)

    subdomains = [
        ExportSubdomain(hostname=item.fqdn)
        for item in subdomain_result.scalars().all()
    ]

    ports = [
        ExportExposedPort(
            host=item.host,
            port=item.port,
            protocol=item.protocol,
            service_name=item.service_name,
        )
        for item in port_result.scalars().all()
    ]

    emails = [
        ExportDiscoveredEmail(
            email=item.email_address,
            source=item.source,
        )
        for item in email_result.scalars().all()
    ]

    observations = ExportObservations(
        subdomains=subdomains,
        exposed_ports=ports,
        discovered_emails=emails,
    )

    return ReconnaissanceJSONReport(
        generated_at=datetime.now(timezone.utc),
        target=ExportTarget(domain=scan.target.domain),
        scan=ExportScan(
            id=str(scan.id),
            status=_scan_status_value(scan.status),
            started_at=_require_aware_datetime(scan.started_at),
            completed_at=_require_aware_datetime(scan.completed_at),
        ),
        observations=observations,
        summary=ExportSummary(
            subdomain_count=len(subdomains),
            exposed_port_count=len(ports),
            discovered_email_count=len(emails),
        ),
    )