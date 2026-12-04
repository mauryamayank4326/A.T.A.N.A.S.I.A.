from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.services.exports.csv_export import (
    ExportScanNotFoundError,
    export_emails_csv,
    export_ports_csv,
    export_subdomains_csv,
)

router = APIRouter(
    prefix="/exports",
    tags=["Exports"],
)

CSV_CONTENT_TYPE = "text/csv; charset=utf-8"


def csv_response(
    content: bytes,
    filename: str,
) -> Response:
    return Response(
        content=content,
        media_type=CSV_CONTENT_TYPE,
        headers={
            "Content-Disposition": (f'attachment; filename="{filename}"'),
            "X-Content-Type-Options": "nosniff",
        },
    )


async def handle_export(export_function, session, scan_id, filename):
    try:
        content = await export_function(
            session=session,
            scan_id=scan_id,
        )
        return csv_response(content, filename)

    except ExportScanNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="Scan not found.",
        ) from exc


@router.get("/scans/{scan_id}/subdomains.csv")
async def download_subdomains(
    scan_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
):
    return await handle_export(
        export_subdomains_csv,
        session,
        scan_id,
        f"scan-{scan_id}-subdomains.csv",
    )


@router.get("/scans/{scan_id}/ports.csv")
async def download_ports(
    scan_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
):
    return await handle_export(
        export_ports_csv,
        session,
        scan_id,
        f"scan-{scan_id}-ports.csv",
    )


@router.get("/scans/{scan_id}/emails.csv")
async def download_emails(
    scan_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
):
    return await handle_export(
        export_emails_csv,
        session,
        scan_id,
        f"scan-{scan_id}-emails.csv",
    )
