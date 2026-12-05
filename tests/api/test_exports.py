import asyncio
import csv
import io
from datetime import datetime, timezone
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
from app.services.exports.json_export import JSONExportDataError


def seed_export_scan(
    client: TestClient,
    *,
    subdomains: tuple[str, ...] = (),
    ports: tuple[tuple[str, int, str, str | None], ...] = (),
    emails: tuple[tuple[str, str], ...] = (),
    started_at: datetime | None = None,
    completed_at: datetime | None = None,
) -> str:
    async def create_records() -> str:
        async with client.app.state.db_session_factory() as session:
            target = Target(domain=f"{uuid4().hex}.example")
            session.add(target)
            await session.flush()

            scan = Scan(
                target_id=target.id,
                status=ScanStatus.COMPLETED,
                started_at=started_at,
                completed_at=completed_at,
            )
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

async def test_json_export_returns_404_for_unknown_scan(
    async_client,
):
    response = await async_client.get(
        f"/api/v1/exports/scans/{uuid4()}.json"
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


async def test_json_export_rejects_invalid_scan_uuid(
    async_client,
):
    response = await async_client.get(
        "/api/v1/exports/scans/not-a-uuid.json"
    )

    assert response.status_code == 422


def test_json_export_returns_valid_report_for_existing_scan(
    client: TestClient,
):
    scan_id = seed_export_scan(
        client,
        subdomains=("api.example.test", "www.example.test"),
        ports=(("192.0.2.10", 443, "tcp", None),),
        emails=(("security@example.test", "crtsh"),),
        started_at=datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc),
        completed_at=datetime(2026, 12, 5, 9, 5, tzinfo=timezone.utc),
    )

    response = client.get(f"/api/v1/exports/scans/{scan_id}.json")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["schema_version"] == "1.0"
    assert body["report_type"] == "maurya_reconnaissance"
    assert body["scan"] == {
        "id": scan_id,
        "status": "completed",
        "started_at": "2026-12-05T09:00:00Z",
        "completed_at": "2026-12-05T09:05:00Z",
    }
    assert body["observations"] == {
        "subdomains": [
            {"hostname": "api.example.test"},
            {"hostname": "www.example.test"},
        ],
        "exposed_ports": [
            {
                "host": "192.0.2.10",
                "port": 443,
                "protocol": "tcp",
                "service_name": None,
            }
        ],
        "discovered_emails": [
            {"email": "security@example.test", "source": "crtsh"}
        ],
    }
    assert body["summary"] == {
        "subdomain_count": len(body["observations"]["subdomains"]),
        "exposed_port_count": len(body["observations"]["exposed_ports"]),
        "discovered_email_count": len(
            body["observations"]["discovered_emails"]
        ),
    }

    generated_at = datetime.fromisoformat(
        body["generated_at"].replace("Z", "+00:00")
    )
    assert generated_at.tzinfo is not None
    assert generated_at.utcoffset() is not None
    assert "credential" not in response.text.lower()
    assert "api_key" not in response.text.lower()


def test_json_export_preserves_empty_observation_arrays(client: TestClient):
    scan_id = seed_export_scan(client)

    response = client.get(f"/api/v1/exports/scans/{scan_id}.json")

    assert response.status_code == 200
    body = response.json()
    assert body["observations"] == {
        "subdomains": [],
        "exposed_ports": [],
        "discovered_emails": [],
    }
    assert body["summary"] == {
        "subdomain_count": 0,
        "exposed_port_count": 0,
        "discovered_email_count": 0,
    }


def test_json_export_hides_internal_error_details(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    scan_id = seed_export_scan(client)

    async def fail_report(session, scan_id):
        raise JSONExportDataError(
            "credential=private-token database=/internal/path"
        )

    monkeypatch.setattr(
        "app.api.routes.exports.build_scan_json_report",
        fail_report,
    )
    response = client.get(f"/api/v1/exports/scans/{scan_id}.json")

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "HTTP_ERROR",
            "message": "The request could not be completed.",
            "details": [],
        }
    }
    assert "private-token" not in response.text
    assert "/internal/path" not in response.text