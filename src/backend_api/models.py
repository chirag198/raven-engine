"""Request and response models for scanner APIs."""

from pydantic import BaseModel, Field


class ScanRequest(BaseModel):
    """Generic scan request."""

    target: str
    scan_type: str = "quick"
    scan_id: str | None = Field(default=None, description="Optional scan ID from external system")


class WebScanRequest(BaseModel):
    """Web vulnerability scan request."""

    target: str


class SQLInjectionRequest(BaseModel):
    """SQL injection test request."""

    target: str
    test_urls: list[str] | None = None


class XSSTestRequest(BaseModel):
    """XSS vulnerability test request."""

    target: str
    test_forms: bool = True


class DirectoryScanRequest(BaseModel):
    """Directory enumeration request."""

    target: str
    wordlist: str = "common"


class ConfigExposureRequest(BaseModel):
    """Configuration exposure test request."""

    target: str
    files: list[str] | None = None


class ScanResponse(BaseModel):
    """Async scan submission response."""

    status: str
    scan_id: str
    message: str
    target: str


class VulnerabilityResponse(BaseModel):
    """Unified vulnerability scan response."""

    status: str
    target: str
    vulnerabilities: list[dict] | None = []
    results: dict | None = None


class MitigationRequest(BaseModel):
    """Vulnerability remediation workflow request."""

    sarif_report_path: str
    source_code_path: str
    output_path: str = "output"
    source_language: str = "python"
    scan_id: str | None = Field(default=None, description="Optional scan ID to link mitigation")
    mitigation_id: str | None = Field(default=None, description="Optional mitigation ID from external system")


class MitigationResponse(BaseModel):
    """Vulnerability remediation workflow response."""

    status: str
    workflow_id: str
    message: str
    output_path: str | None = None
    checkpoint_path: str | None = None


class AIReadinessResponse(BaseModel):
    """AI system readiness check response."""

    ready: bool
    provider: str
    model: str
    message: str
    error: str | None = None
