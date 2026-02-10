"""Request and response models for scanner APIs."""

from pydantic import BaseModel, ConfigDict, Field


class ScanRequest(BaseModel):
    """Generic scan request."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "target": "192.168.1.100",
                    "scan_type": "quick",
                    "scan_id": "SCAN-2024-001"
                },
                {
                    "target": "target-machine",
                    "scan_type": "full"
                }
            ]
        }
    )

    target: str = Field(..., description="Target IP, hostname, or network range")
    scan_type: str = Field(default="quick", description="Scan type: quick, full, or vuln")
    scan_id: str | None = Field(default=None, description="Optional scan ID from external system")


class WebScanRequest(BaseModel):
    """Web vulnerability scan request."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"target": "http://example.com"},
                {"target": "https://vulnerable-site.local:8080"}
            ]
        }
    )

    target: str = Field(..., description="Target URL for web scan")


class SQLInjectionRequest(BaseModel):
    """SQL injection test request."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "target": "http://example.com",
                    "test_urls": ["/login", "/search", "/user/profile"]
                },
                {"target": "http://example.com"}
            ]
        }
    )

    target: str = Field(..., description="Target URL for SQL injection testing")
    test_urls: list[str] | None = Field(default=None, description="Optional list of URLs to test")


class XSSTestRequest(BaseModel):
    """XSS vulnerability test request."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"target": "http://example.com", "test_forms": True},
                {"target": "http://example.com", "test_forms": False}
            ]
        }
    )

    target: str = Field(..., description="Target URL for XSS testing")
    test_forms: bool = Field(default=True, description="Whether to test form inputs")


class DirectoryScanRequest(BaseModel):
    """Directory enumeration request."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"target": "http://example.com", "wordlist": "common"},
                {"target": "http://example.com", "wordlist": "large"}
            ]
        }
    )

    target: str = Field(..., description="Target URL for directory enumeration")
    wordlist: str = Field(default="common", description="Wordlist to use: common, large, or custom")


class ConfigExposureRequest(BaseModel):
    """Configuration exposure test request."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "target": "http://example.com",
                    "files": [".env", "config.php", "web.config"]
                },
                {"target": "http://example.com"}
            ]
        }
    )

    target: str = Field(..., description="Target URL for configuration exposure testing")
    files: list[str] | None = Field(default=None, description="Optional list of config files to test")


class ScanResponse(BaseModel):
    """Async scan submission response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "queued",
                    "scan_id": "a1b2c3d4-e5f6-g7h8-i9j0-k1l2m3n4o5p6",
                    "message": "Scan submitted successfully",
                    "target": "192.168.1.100"
                }
            ]
        }
    )

    status: str = Field(..., description="Scan status: queued, processing, completed, failed")
    scan_id: str = Field(..., description="Unique scan identifier")
    message: str = Field(..., description="Status message")
    target: str = Field(..., description="Target that was scanned")


class VulnerabilityResponse(BaseModel):
    """Unified vulnerability scan response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "done",
                    "target": "target-machine",
                    "vulnerabilities": [
                        {
                            "title": "HTTP Service Exposed",
                            "description": "Port 80 is open",
                            "severity": "medium",
                            "location": "tcp://target-machine:80"
                        }
                    ],
                    "results": {"summary": {"critical": 0, "high": 0, "medium": 1}}
                }
            ]
        }
    )

    status: str = Field(..., description="Scan status")
    target: str = Field(..., description="Target that was scanned")
    vulnerabilities: list[dict] | None = Field(default=[], description="List of vulnerabilities found")
    results: dict | None = Field(default=None, description="Detailed scan results")


class MitigationRequest(BaseModel):
    """Vulnerability remediation workflow request."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "sarif_report_path": "/input/report.sarif",
                    "source_code_path": "/input/project",
                    "output_path": "/output",
                    "source_language": "python",
                    "scan_id": "SCAN-2024-001",
                    "mitigation_id": "REMEDY-2024-001"
                },
                {
                    "sarif_report_path": "input/vulnerabilities_report.sarif",
                    "source_code_path": "input/vulnerable_project"
                }
            ]
        }
    )

    sarif_report_path: str = Field(..., description="Path to SARIF vulnerability report")
    source_code_path: str = Field(..., description="Path to vulnerable source code")
    output_path: str = Field(default="output", description="Output directory for mitigation results")
    source_language: str = Field(default="python", description="Source code language")
    scan_id: str | None = Field(default=None, description="Optional scan ID to link mitigation")
    mitigation_id: str | None = Field(default=None, description="Optional mitigation ID from external system")


class MitigationResponse(BaseModel):
    """Vulnerability remediation workflow response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "accepted",
                    "workflow_id": "mitigation-uuid-12345",
                    "message": "Mitigation job submitted to Mitigator Service",
                    "output_path": "/output/mitigation-result",
                    "checkpoint_path": "/output/checkpoints"
                }
            ]
        }
    )

    status: str = Field(..., description="Job status: accepted, processing, completed, failed")
    workflow_id: str = Field(..., description="Unique mitigation job identifier")
    message: str = Field(..., description="Status message")
    output_path: str | None = Field(default=None, description="Path to mitigation output")
    checkpoint_path: str | None = Field(default=None, description="Path to saved checkpoints")


class SystemMitigationRequest(BaseModel):
    """Request for system (nmap) mitigation with optional execution on target."""

    target: str = Field(..., description="Target container name or hostname (e.g. raven-target)")
    vulnerability_context: dict | None = Field(default=None, description="Vulnerabilities and nmap results; if omitted, scan_id can be used to load")
    scan_id: str | None = Field(default=None, description="Optional scan ID to load vulnerability_context from job result")
    selected_issue_ids: list[str] | None = Field(default=None, description="Optional list of issue IDs to mitigate; if omitted, all are considered")
    selected_vulnerabilities: list[dict] | None = Field(default=None, description="Optional list of selected vulnerability dicts")
    user_consent_to_execute: bool = Field(default=False, description="If True, run remediation commands on target; if False, dry run (run and return output with disclaimer)")
    allow_dangerous_actions: bool = Field(default=False, description="If True, allow commands that may disable firewall or modify OS files; requires explicit user confirmation")


class SystemRollbackRequest(BaseModel):
    """Request to run rollback for a previous system mitigation execution."""

    target: str = Field(..., description="Target container name (e.g. raven-target)")
    commands: list[dict] = Field(..., description="List of command dicts with rollback_cmd (e.g. from previous mitigation response commands_executed)")
    allow_dangerous_actions: bool = Field(default=False, description="Allow dangerous rollback commands if needed")


class CodeScanRequest(BaseModel):
    """Request for code (CodeQL) scan."""

    source_path: str = Field(..., description="Path to source code root (directory)")
    language: str = Field(default="python", description="Primary language for CodeQL (python, javascript, etc.)")


class APIScanRequest(BaseModel):
    """Request for API vulnerability scan."""

    target: str = Field(..., description="API base URL (e.g. http://api:8080)")
    openapi_spec_url: str | None = Field(default=None, description="Optional OpenAPI spec URL to discover endpoints")


class AIReadinessResponse(BaseModel):
    """AI system readiness check response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ready": True,
                    "provider": "ollama",
                    "model": "mistral",
                    "message": "✅ AI system is ready using OllamaLLM",
                    "error": None
                },
                {
                    "ready": False,
                    "provider": "ollama",
                    "model": "mistral",
                    "message": "LLM initialized but invocation failed",
                    "error": "Connection timeout"
                }
            ]
        }
    )

    ready: bool = Field(..., description="Whether AI system is ready")
    provider: str = Field(..., description="LLM provider being used")
    model: str = Field(..., description="Model name")
    message: str = Field(..., description="Status message")
    error: str | None = Field(default=None, description="Error details if not ready")
