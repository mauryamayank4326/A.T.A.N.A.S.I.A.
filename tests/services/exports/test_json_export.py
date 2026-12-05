from datetime import datetime, timezone

from app.schemas.exports import (
    ExportObservations,
    ExportScan,
    ExportSummary,
    ExportTarget,
    ReconnaissanceJSONReport,
)


def test_json_report_has_stable_schema_version():
    report = ReconnaissanceJSONReport(
        generated_at=datetime.now(timezone.utc),
        target=ExportTarget(domain="example.com"),
        scan=ExportScan(
            id="scan-123",
            status="completed",
        ),
        observations=ExportObservations(
            subdomains=[],
            exposed_ports=[],
            discovered_emails=[],
        ),
        summary=ExportSummary(
            subdomain_count=0,
            exposed_port_count=0,
            discovered_email_count=0,
        ),
    )

    data = report.model_dump(mode="json")

    assert data["schema_version"] == "1.0"
    assert data["report_type"] == "maurya_reconnaissance"
    assert data["target"]["domain"] == "example.com"


def test_json_report_preserves_empty_collections():
    report = ReconnaissanceJSONReport(
        generated_at=datetime.now(timezone.utc),
        target=ExportTarget(domain="example.com"),
        scan=ExportScan(
            id="scan-123",
            status="completed",
        ),
        observations=ExportObservations(
            subdomains=[],
            exposed_ports=[],
            discovered_emails=[],
        ),
        summary=ExportSummary(
            subdomain_count=0,
            exposed_port_count=0,
            discovered_email_count=0,
        ),
    )

    data = report.model_dump(mode="json")

    assert data["observations"] == {
        "subdomains": [],
        "exposed_ports": [],
        "discovered_emails": [],
    }


def test_json_report_keeps_null_values():
    from app.schemas.exports import ExportExposedPort

    port = ExportExposedPort(
        host="192.0.2.10",
        port=8443,
        protocol="tcp",
        service_name=None,
    )

    data = port.model_dump(mode="json")

    assert data["service_name"] is None
    assert data["port"] == 8443