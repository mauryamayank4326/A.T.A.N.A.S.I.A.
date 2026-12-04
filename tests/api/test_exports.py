import asyncio
import csv
import io
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.models import (
    DiscoveredEmail,
    ExposedPort,
    Scan,
    ScanStatus,
    Subdomain,
    Target,
)


def seed_export_scan(
    client: TestClient,
    *,
    subdomains: tuple[str, ...] = (),
    ports: tuple[tuple[str, int, str, str], ...] = (),
    emails: tuple[tuple[str, str], ...] = (),
) -> str:
    async def create_records() -> str:
        async with client.app.state.db_session_factory() as session:
            target = Target(domain=f"{uuid4().hex}.example")
            session.add(target)
            await session.flush()

            scan = Scan(target_id=target.id, status=ScanStatus.COMPLETED)
            session.add(scan)
            await session.flush()

            session.add_all(
                [Subdomain(scan_id=scan.id, fqdn=subdomain) for subdomain in subdomains]
            )
            session.add_all(
                [
                    ExposedPort(
                        scan_id=scan.id,
                        host=host,
                        port=port,
                        protocol=protocol,
                        service_name=service_name,
                    )
                    for host, port, protocol, service_name in ports
                ]
            )
            session.add_all(
                [
                    DiscoveredEmail(
                        scan_id=scan.id,
                        email_address=email,
                        source=source,
                    )
                    for email, source in emails
                ]
            )
            await session.commit()
            return str(scan.id)

    return asyncio.run(create_records())


def read_csv(response) -> list[list[str]]:
    return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))


def test_subdomain_export_contains_persisted_subdomains(client: TestClient):
    scan_id = seed_export_scan(
        client,
        subdomains=("api.example.test", "www.example.test"),
    )

    response = client.get(f"/api/v1/exports/scans/{scan_id}/subdomains.csv")

    assert response.status_code == 200
    rows = read_csv(response)
    assert rows[0] == ["subdomain", "scan_id"]
    assert set(map(tuple, rows[1:])) == {
        ("api.example.test", scan_id),
        ("www.example.test", scan_id),
    }


def test_port_export_contains_records_and_fields(client: TestClient):
    scan_id = seed_export_scan(
        client,
        ports=(("192.0.2.10", 443, "tcp", "https"),),
    )

    response = client.get(f"/api/v1/exports/scans/{scan_id}/ports.csv")

    assert response.status_code == 200
    assert read_csv(response) == [
        ["host", "port", "protocol", "service_name", "scan_id"],
        ["192.0.2.10", "443", "tcp", "https", scan_id],
    ]


def test_email_export_contains_records_and_fields(client: TestClient):
    scan_id = seed_export_scan(
        client,
        emails=(("security@example.test", "crtsh"),),
    )

    response = client.get(f"/api/v1/exports/scans/{scan_id}/emails.csv")

    assert response.status_code == 200
    assert read_csv(response) == [
        ["email", "source", "scan_id"],
        ["security@example.test", "crtsh", scan_id],
    ]


@pytest.mark.parametrize(
    ("filename", "headers"),
    [
        ("subdomains.csv", ["subdomain", "scan_id"]),
        ("ports.csv", ["host", "port", "protocol", "service_name", "scan_id"]),
        ("emails.csv", ["email", "source", "scan_id"]),
    ],
)
def test_export_without_records_returns_header_only_csv(
    client: TestClient,
    filename: str,
    headers: list[str],
):
    scan_id = seed_export_scan(client)

    response = client.get(f"/api/v1/exports/scans/{scan_id}/{filename}")

    assert response.status_code == 200
    assert read_csv(response) == [headers]


def test_export_unknown_scan_returns_404(client: TestClient):
    response = client.get(f"/api/v1/exports/scans/{uuid4()}/subdomains.csv")

    assert response.status_code == 404


def test_export_invalid_scan_id_returns_422(client: TestClient):
    response = client.get("/api/v1/exports/scans/not-a-uuid/subdomains.csv")

    assert response.status_code == 422


def test_export_response_is_an_attachment(client: TestClient):
    scan_id = seed_export_scan(client)

    response = client.get(f"/api/v1/exports/scans/{scan_id}/subdomains.csv")

    assert response.status_code == 200
    assert response.headers["content-disposition"] == (
        f'attachment; filename="scan-{scan_id}-subdomains.csv"'
    )


def test_formula_values_are_safe_in_all_exports(client: TestClient):
    scan_id = seed_export_scan(
        client,
        subdomains=("=formula.example",),
        ports=(("=formula.example", 443, "tcp", "https"),),
        emails=(("=formula@example.test", "source"),),
    )

    exports = (
        ("subdomains.csv", "'=formula.example"),
        ("ports.csv", "'=formula.example"),
        ("emails.csv", "'=formula@example.test"),
    )
    for filename, safe_value in exports:
        response = client.get(f"/api/v1/exports/scans/{scan_id}/{filename}")

        assert response.status_code == 200
        assert read_csv(response)[1][0] == safe_value
