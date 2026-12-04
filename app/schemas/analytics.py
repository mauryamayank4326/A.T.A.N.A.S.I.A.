from pydantic import BaseModel, ConfigDict, Field


class ScanStatusMetric(BaseModel):
    status: str
    count: int


class AssetDistributionMetric(BaseModel):
    asset_type: str
    count: int


class PortDistributionMetric(BaseModel):
    port: int = Field(ge=1, le=65535)
    count: int = Field(ge=0)


class ServiceDistributionMetric(BaseModel):
    service_name: str = Field(min_length=1)
    count: int = Field(ge=0)


class AnalyticsOverviewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_scans: int
    scan_status_distribution: list[ScanStatusMetric]
    total_subdomains: int
    total_exposed_ports: int
    total_discovered_emails: int
    asset_distribution: list[AssetDistributionMetric]
    port_distribution: list[PortDistributionMetric] = Field(default_factory=list)
    service_distribution: list[ServiceDistributionMetric] = Field(default_factory=list)


class AssetCategoryMetric(BaseModel):
    asset_type: str = Field(min_length=1)
    count: int = Field(ge=0)


class TargetAssetMetric(BaseModel):
    target_id: str
    target_domain: str
    subdomains: int = Field(ge=0)
    exposed_ports: int = Field(ge=0)
    discovered_emails: int = Field(ge=0)
    total_assets: int = Field(ge=0)


class AssetAnalyticsResponse(BaseModel):
    total_subdomains: int = Field(ge=0)
    total_exposed_ports: int = Field(ge=0)
    total_discovered_emails: int = Field(ge=0)
    total_asset_observations: int = Field(ge=0)
    category_distribution: list[AssetCategoryMetric] = Field(default_factory=list)
    target_distribution: list[TargetAssetMetric] = Field(default_factory=list)
