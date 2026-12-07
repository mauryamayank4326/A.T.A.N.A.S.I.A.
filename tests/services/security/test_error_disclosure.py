
from uuid import uuid4

import pytest

SENSITIVE_MARKERS = (
    "Traceback (most recent call last)",
    "/home/",
    "C:\\Users\\",
    "api_key=",
    "Authorization:",
)


@pytest.mark.asyncio
async def test_api_error_does_not_expose_internal_details(async_client):
    response = await async_client.post(
        "/api/v1/scans",
        json={"target_id": str(uuid4())},
    )

    assert response.status_code == 404

    response_text = response.text

    for marker in SENSITIVE_MARKERS:
        assert marker not in response_text
