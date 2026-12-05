from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExportFormatInfo(BaseModel):
    name: str
    content_type: str
    description: str

class ExportTarget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: str


class ExportScan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ExportSubdomain(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hostname: str


class ExportExposedPort(BaseModel):
    model_config = ConfigDict(extra="forbid")

    host: str
    port: int = Field(ge=1, le=65535)
    protocol: str
    service_name: str | None = None


class ExportDiscoveredEmail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str
    source: str | None = None


class ExportObservations(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subdomains: list[ExportSubdomain]
    exposed_ports: list[ExportExposedPort]
    discovered_emails: list[ExportDiscoveredEmail]


class ExportSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subdomain_count: int = Field(ge=0)
    exposed_port_count: int = Field(ge=0)
    discovered_email_count: int = Field(ge=0)


class ReconnaissanceJSONReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    report_type: Literal["maurya_reconnaissance"] = (
        "maurya_reconnaissance"
    )
    generated_at: datetime
    target: ExportTarget
    scan: ExportScan
    observations: ExportObservations
    summary: ExportSummary