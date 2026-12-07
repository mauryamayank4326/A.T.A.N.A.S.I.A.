
import pytest


@pytest.mark.asyncio
async def test_scan_creation_returns_pending_scan(e2e_client, e2e_target_id):
    response = await e2e_client.post(
        "/api/v1/scans",
        json={"target_id": str(e2e_target_id)},
    )

    assert response.status_code == 201

    payload = response.json()

    assert "id" in payload
    assert payload.get("target_id") == str(e2e_target_id)
    assert payload.get("status") == "pending"
