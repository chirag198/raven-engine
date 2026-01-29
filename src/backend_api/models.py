"""Request and response models for scanner APIs."""

from pydantic import BaseModel


class ScanRequest(BaseModel):
    """Generic scan request."""

    target: str
    scan_type: str = "quick"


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
