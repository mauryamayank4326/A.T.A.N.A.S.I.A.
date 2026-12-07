
import pytest


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "target_id",
    [
        "",
        "not-a-uuid",
        "localhost",
        "127.0.0.1",
        "-invalid.example",
    ],
)
async def test_invalid_scan_target_ids_are_rejected(
    e2e_client,
    target_id,
):
    response = await e2e_client.post(
        "/api/v1/scans",
        json={"target_id": target_id},
    )

    assert response.status_code == 422
