import asyncio

import pytest

from app.models import (
    DiscoveredEmail,
    ExposedPort,
    Scan,
    ScanStatus,
    Subdomain,
    Target,
)
from app.schemas.analytics import AssetAnalyticsResponse
from app.services.dashboard.analytics import get_analytics_overview


@pytest.mark.asyncio
async def test_analytics_overview_returns_success(async_client):
    response = await async_client.get("/api/v1/analytics/overview")

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_analytics_overview_has_expected_fields(async_client):
    response = await async_client.get("/api/v1/analytics/overview")

    assert response.status_code == 200
    data = response.json()
    assert "total_scans" in data
    assert "scan_status_distribution" in data
    assert "total_subdomains" in data
    assert "total_exposed_ports" in data
    assert "total_discovered_emails" in data
    assert "asset_distribution" in data
    assert "port_distribution" in data
    assert "service_distribution" in data


@pytest.mark.asyncio
async def test_analytics_counts_are_non_negative(async_client):
    response = await async_client.get("/api/v1/analytics/overview")

    assert response.status_code == 200
    data = response.json()
    assert data["total_scans"] >= 0
    assert data["total_subdomains"] >= 0
    assert data["total_exposed_ports"] >= 0
    assert data["total_discovered_emails"] >= 0

    for item in data["scan_status_distribution"]:
        assert item["count"] >= 0

    for item in data["asset_distribution"]:
        assert item["count"] >= 0


@pytest.mark.asyncio
async def test_analytics_service_returns_exact_seeded_counts(db_session):
    target = Target(domain="analytics.example")
    db_session.add(target)
    await db_session.flush()

    pending_scan = Scan(target_id=target.id, status=ScanStatus.PENDING)
    completed_scan = Scan(target_id=target.id, status=ScanStatus.COMPLETED)
    db_session.add_all([pending_scan, completed_scan])
    await db_session.flush()

    db_session.add_all(
        [
            Subdomain(scan_id=pending_scan.id, fqdn="api.analytics.example"),
            Subdomain(scan_id=completed_scan.id, fqdn="www.analytics.example"),
            ExposedPort(
                scan_id=pending_scan.id,
                host="192.0.2.10",
                port=80,
                protocol="tcp",
                service_name="http",
            ),
            ExposedPort(
                scan_id=completed_scan.id,
                host="192.0.2.11",
                port=443,
                protocol="tcp",
                service_name="https",
            ),
            DiscoveredEmail(
                scan_id=pending_scan.id,
                email_address="admin@analytics.example",
                source="crtsh",
            ),
        ]
    )
    await db_session.commit()

    data = await get_analytics_overview(db_session)

    assert data["total_scans"] == 2
    assert data["total_subdomains"] == 2
    assert data["total_exposed_ports"] == 2
    assert data["total_discovered_emails"] == 1

    status_counts = {item["status"]: item["count"] for item in data["scan_status_distribution"]}
    assert status_counts == {
        "pending": 1,
        "running": 0,
        "completed": 1,
        "failed": 0,
    }

    asset_counts = {item["asset_type"]: item["count"] for item in data["asset_distribution"]}
    assert asset_counts == {
        "Subdomains": 2,
        "Exposed Ports": 2,
        "Discovered Emails": 1,
    }

    assert data["port_distribution"] == [
        {"port": 80, "count": 1},
        {"port": 443, "count": 1},
    ]
    assert data["service_distribution"] == [
        {"service_name": "http", "count": 1},
        {"service_name": "https", "count": 1},
    ]


@pytest.mark.asyncio
async def test_analytics_service_zero_record_behavior(db_session):
    data = await get_analytics_overview(db_session)

    assert data["total_scans"] == 0
    assert data["total_subdomains"] == 0
    assert data["total_exposed_ports"] == 0
    assert data["total_discovered_emails"] == 0
    assert all(item["count"] == 0 for item in data["scan_status_distribution"])
    assert all(item["count"] == 0 for item in data["asset_distribution"])


@pytest.mark.asyncio
async def test_asset_analytics_endpoint_returns_empty_response(async_client):
    response = await async_client.get("/api/v1/analytics/assets")

    assert response.status_code == 200
    data = response.json()
    parsed = AssetAnalyticsResponse.model_validate(data)

    assert data == parsed.model_dump(mode="json")
    assert {item["asset_type"] for item in data["category_distribution"]} == {
        "Subdomains",
        "Exposed Ports",
        "Discovered Emails",
    }
    assert data["total_subdomains"] == 0
    assert data["total_exposed_ports"] == 0
    assert data["total_discovered_emails"] == 0
    assert data["total_asset_observations"] == 0
    assert data["target_distribution"] == []


def test_asset_analytics_endpoint_includes_targets_without_observations(client):
    async def create_target():
        async with client.app.state.db_session_factory() as session:
            target = Target(domain="empty-assets.example")
            session.add(target)
            await session.commit()
            return str(target.id)

    target_id = asyncio.run(create_target())
    response = client.get("/api/v1/analytics/assets")

    assert response.status_code == 200
    data = response.json()
    parsed = AssetAnalyticsResponse.model_validate(data)

    assert data == parsed.model_dump(mode="json")
    assert len(data["target_distribution"]) == 1
    assert data["target_distribution"][0] == {
        "target_id": target_id,
        "target_domain": "empty-assets.example",
        "subdomains": 0,
        "exposed_ports": 0,
        "discovered_emails": 0,
        "total_assets": 0,
    }
