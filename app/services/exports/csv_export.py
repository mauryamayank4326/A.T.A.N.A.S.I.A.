import csv
import io
from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    DiscoveredEmail,
    ExposedPort,
    Scan,
    Subdomain,
)


class ExportError(Exception):
    """Base exception for export operations."""


class ExportScanNotFoundError(ExportError):
    """Raised when the requested scan does not exist."""


class ExportDataError(ExportError):
    """Raised when export data cannot be prepared."""


def sanitize_csv_value(value: Any) -> str:
    """
    Convert a value to a spreadsheet-safe CSV string.

    Formula-leading characters are prefixed with an apostrophe.
    """
    if value is None:
        return ""

    text = str(value)

    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text

    return text


def serialize_csv(
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
) -> bytes:
    """
    Serialize records into UTF-8 CSV bytes with a BOM.
    """
    buffer = io.StringIO(newline="")

    writer = csv.writer(
        buffer,
        dialect="excel",
        quoting=csv.QUOTE_MINIMAL,
    )

    writer.writerow(headers)

    for row in rows:
        writer.writerow([sanitize_csv_value(value) for value in row])

    return buffer.getvalue().encode("utf-8-sig")


async def _ensure_scan_exists(
    session: AsyncSession,
    scan_id: UUID,
) -> Scan:
    scan = await session.get(Scan, scan_id)

    if scan is None:
        raise ExportScanNotFoundError("The requested scan does not exist.")

    return scan


async def export_subdomains_csv(
    session: AsyncSession,
    scan_id: UUID,
) -> bytes:
    await _ensure_scan_exists(session, scan_id)

    statement = select(Subdomain).where(Subdomain.scan_id == scan_id).order_by(Subdomain.id.asc())

    result = await session.execute(statement)
    records = result.scalars().all()

    rows = [
        (
            record.fqdn,
            str(record.scan_id),
        )
        for record in records
    ]

    return serialize_csv(
        headers=("subdomain", "scan_id"),
        rows=rows,
    )


async def export_ports_csv(
    session: AsyncSession,
    scan_id: UUID,
) -> bytes:
    await _ensure_scan_exists(session, scan_id)

    statement = (
        select(ExposedPort)
        .where(ExposedPort.scan_id == scan_id)
        .order_by(
            ExposedPort.host.asc(),
            ExposedPort.port.asc(),
        )
    )

    result = await session.execute(statement)
    records = result.scalars().all()

    rows = [
        (
            record.host,
            record.port,
            record.protocol,
            record.service_name,
            str(record.scan_id),
        )
        for record in records
    ]

    return serialize_csv(
        headers=(
            "host",
            "port",
            "protocol",
            "service_name",
            "scan_id",
        ),
        rows=rows,
    )


async def export_emails_csv(
    session: AsyncSession,
    scan_id: UUID,
) -> bytes:
    await _ensure_scan_exists(session, scan_id)

    statement = (
        select(DiscoveredEmail)
        .where(DiscoveredEmail.scan_id == scan_id)
        .order_by(DiscoveredEmail.id.asc())
    )

    result = await session.execute(statement)
    records = result.scalars().all()

    rows = [
        (
            record.email_address,
            record.source,
            str(record.scan_id),
        )
        for record in records
    ]

    return serialize_csv(
        headers=(
            "email",
            "source",
            "scan_id",
        ),
        rows=rows,
    )
