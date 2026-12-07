
import uuid

import pytest


@pytest.mark.asyncio
async def test_missing_scan_csv_export_returns_404(e2e_client):
    missing_scan_id = str(uuid.uuid4())

    response = await e2e_client.get(
        f"/api/v1/exports/scans/{missing_scan_id}/ports.csv"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_missing_scan_json_export_returns_404(e2e_client):
    missing_scan_id = str(uuid.uuid4())

    response = await e2e_client.get(
        f"/api/v1/exports/scans/{missing_scan_id}.json"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_invalid_scan_id_is_rejected(e2e_client):
    response = await e2e_client.get(
        "/api/v1/exports/scans/not-a-uuid/ports.csv"
    )

    assert response.status_code in {400, 404, 422}
