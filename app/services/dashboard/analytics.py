from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    DiscoveredEmail,
    ExposedPort,
    Scan,
    ScanStatus,
    Subdomain,
    Target,
)
from app.schemas.analytics import (
    AssetAnalyticsResponse,
    AssetCategoryMetric,
    TargetAssetMetric,
)


def _status_value(status: object) -> str:
    value = getattr(status, "value", status)
    return str(value).lower()


async def get_analytics_overview(
    session: AsyncSession,
) -> dict[str, object]:
    # Count scans by status.
    status_statement = select(Scan.status, func.count(Scan.id)).group_by(Scan.status)
    status_result = await session.execute(status_statement)

    status_counts = {_status_value(status): int(count) for status, count in status_result.all()}

    # Include zero-count statuses for a stable chart contract.
    status_distribution = [
        {
            "status": _status_value(status),
            "count": status_counts.get(_status_value(status), 0),
        }
        for status in ScanStatus
    ]

    # Count all persisted scan records.
    total_scans_statement = select(func.count(Scan.id))
    total_scans = int((await session.execute(total_scans_statement)).scalar_one())

    # Count persisted reconnaissance records.
    subdomain_statement = select(func.count(Subdomain.id))
    total_subdomains = int((await session.execute(subdomain_statement)).scalar_one())

    port_statement = select(func.count(ExposedPort.id))
    total_exposed_ports = int((await session.execute(port_statement)).scalar_one())

    email_statement = select(func.count(DiscoveredEmail.id))
    total_discovered_emails = int((await session.execute(email_statement)).scalar_one())

    asset_distribution = [
        {
            "asset_type": "Subdomains",
            "count": total_subdomains,
        },
        {
            "asset_type": "Exposed Ports",
            "count": total_exposed_ports,
        },
        {
            "asset_type": "Discovered Emails",
            "count": total_discovered_emails,
        },
    ]

    port_distribution = await get_port_distribution(
        session,
        limit=10,
    )
    service_distribution = await get_service_distribution(
        session,
        limit=10,
    )

    return {
        "total_scans": total_scans,
        "scan_status_distribution": status_distribution,
        "total_subdomains": total_subdomains,
        "total_exposed_ports": total_exposed_ports,
        "total_discovered_emails": total_discovered_emails,
        "asset_distribution": asset_distribution,
        "port_distribution": port_distribution,
        "service_distribution": service_distribution,
    }


async def get_port_distribution(
    session,
    *,
    limit: int = 10,
) -> list[dict[str, int]]:
    """
    Return the most frequently observed exposed ports.

    Counts persisted ExposedPort observations, not unique hosts.
    """
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("limit must be an integer")

    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")

    statement = (
        select(
            ExposedPort.port.label("port"),
            func.count(ExposedPort.id).label("count"),
        )
        .group_by(ExposedPort.port)
        .order_by(
            func.count(ExposedPort.id).desc(),
            ExposedPort.port.asc(),
        )
        .limit(limit)
    )

    result = await session.execute(statement)

    return [
        {
            "port": row.port,
            "count": row.count,
        }
        for row in result.all()
    ]


async def get_service_distribution(
    session,
    *,
    limit: int = 10,
) -> list[dict[str, int | str]]:
    """
    Return the most frequently observed service names.

    NULL and empty service names are grouped as 'unknown'.
    """
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("limit must be an integer")

    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")

    normalized_service = func.coalesce(
        func.nullif(func.trim(ExposedPort.service_name), ""),
        "unknown",
    )

    statement = (
        select(
            normalized_service.label("service_name"),
            func.count(ExposedPort.id).label("count"),
        )
        .group_by(normalized_service)
        .order_by(
            func.count(ExposedPort.id).desc(),
            normalized_service.asc(),
        )
        .limit(limit)
    )

    result = await session.execute(statement)

    return [
        {
            "service_name": row.service_name,
            "count": row.count,
        }
        for row in result.all()
    ]


async def get_asset_analytics(session) -> AssetAnalyticsResponse:
    """
    Aggregate persisted asset observations globally and by target.

    Each category is queried independently to avoid inflated counts
    caused by joining multiple one-to-many relationships together.
    """

    # Include all targets, even those without discovered assets.
    target_statement = select(Target.id, Target.domain).order_by(Target.domain.asc())
    target_result = await session.execute(target_statement)

    target_counts: dict[str, dict[str, object]] = {}

    for row in target_result.all():
        target_key = str(row.id)
        target_counts[target_key] = {
            "target_id": target_key,
            "target_domain": row.domain,
            "subdomains": 0,
            "exposed_ports": 0,
            "discovered_emails": 0,
        }

    async def collect_counts(model, category: str) -> int:
        statement = (
            select(
                Target.id.label("target_id"),
                func.count(model.id).label("record_count"),
            )
            .select_from(model)
            .join(Scan, model.scan_id == Scan.id)
            .join(Target, Scan.target_id == Target.id)
            .group_by(Target.id)
        )

        result = await session.execute(statement)
        total = 0

        for row in result.all():
            count = int(row.record_count)
            target_key = str(row.target_id)

            # A target may have been removed or filtered by another
            # application-level process; do not create unknown targets.
            if target_key in target_counts:
                target_counts[target_key][category] = count

            total += count

        return total

    total_subdomains = await collect_counts(
        Subdomain,
        "subdomains",
    )
    total_exposed_ports = await collect_counts(
        ExposedPort,
        "exposed_ports",
    )
    total_discovered_emails = await collect_counts(
        DiscoveredEmail,
        "discovered_emails",
    )

    category_distribution = [
        AssetCategoryMetric(
            asset_type="Subdomains",
            count=total_subdomains,
        ),
        AssetCategoryMetric(
            asset_type="Exposed Ports",
            count=total_exposed_ports,
        ),
        AssetCategoryMetric(
            asset_type="Discovered Emails",
            count=total_discovered_emails,
        ),
    ]

    target_distribution = []

    for item in target_counts.values():
        subdomains = int(item["subdomains"])
        exposed_ports = int(item["exposed_ports"])
        discovered_emails = int(item["discovered_emails"])

        target_distribution.append(
            TargetAssetMetric(
                target_id=str(item["target_id"]),
                target_domain=str(item["target_domain"]),
                subdomains=subdomains,
                exposed_ports=exposed_ports,
                discovered_emails=discovered_emails,
                total_assets=(subdomains + exposed_ports + discovered_emails),
            )
        )

    target_distribution.sort(
        key=lambda item: (
            -item.total_assets,
            item.target_domain.lower(),
        )
    )

    return AssetAnalyticsResponse(
        total_subdomains=total_subdomains,
        total_exposed_ports=total_exposed_ports,
        total_discovered_emails=total_discovered_emails,
        total_asset_observations=(total_subdomains + total_exposed_ports + total_discovered_emails),
        category_distribution=category_distribution,
        target_distribution=target_distribution,
    )
