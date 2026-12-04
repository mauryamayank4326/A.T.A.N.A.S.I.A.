import pytest

from app.models import DiscoveredEmail, ExposedPort, Subdomain, Target
from app.services.dashboard.analytics import get_asset_analytics


@pytest.mark.asyncio
async def test_asset_analytics_returns_zeroes_for_empty_database(db_session):
    result = await get_asset_analytics(db_session)

    assert result.total_subdomains == 0
    assert result.total_exposed_ports == 0
    assert result.total_discovered_emails == 0
    assert result.total_asset_observations == 0
    assert result.target_distribution == []


@pytest.mark.asyncio
async def test_asset_analytics_includes_targets_without_assets(db_session):
    target = Target(domain="empty-assets.example")
    db_session.add(target)
    await db_session.flush()

    result = await get_asset_analytics(db_session)

    matching = [item for item in result.target_distribution if item.target_id == str(target.id)]
    assert len(matching) == 1
    assert matching[0].total_assets == 0


@pytest.mark.asyncio
async def test_asset_analytics_calculates_target_totals(db_session, scan_factory):
    scan = await scan_factory()
    db_session.add_all(
        [
            Subdomain(scan_id=scan.id, fqdn="api.analytics.example"),
            Subdomain(scan_id=scan.id, fqdn="www.analytics.example"),
            ExposedPort(
                scan_id=scan.id,
                host="192.0.2.10",
                port=443,
                protocol="tcp",
                service_name="https",
            ),
            DiscoveredEmail(
                scan_id=scan.id,
                email_address="admin@analytics.example",
                source="crtsh",
            ),
        ]
    )
    await db_session.flush()

    result = await get_asset_analytics(db_session)

    assert result.total_subdomains == 2
    assert result.total_exposed_ports == 1
    assert result.total_discovered_emails == 1
    assert result.total_asset_observations == (
        result.total_subdomains + result.total_exposed_ports + result.total_discovered_emails
    )
    assert len(result.target_distribution) == 1
    for target in result.target_distribution:
        assert target.total_assets == (
            target.subdomains + target.exposed_ports + target.discovered_emails
        )
