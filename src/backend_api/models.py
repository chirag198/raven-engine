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


class CodeScanRequest(BaseModel):
    """Static code analysis scan request for SonarQube/SonarCloud."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "target": "https://github.com/owner/repository",
                    "project_key": "owner_repository",
                    "token": "squ_xxxxx",
                    "organization": "my-org",
                    "endpoint": "https://sonarcloud.io"
                },
                {
                    "target": "https://github.com/owner/repository"
                }
            ]
        }
    )

    target: str = Field(..., description="GitHub repository URL or project identifier")
    project_key: str | None = Field(
        default=None,
        description="SonarQube project key (auto-derived from GitHub URL if not provided)"
    )
    token: str | None = Field(
        default=None,
        description="SonarQube/SonarCloud authentication token (uses config default if not provided)"
    )
    organization: str | None = Field(
        default=None,
        description="SonarCloud organization key (uses config default if not provided)"
    )
    endpoint: str | None = Field(
        default=None,
        description="SonarQube/SonarCloud endpoint URL (uses config default if not provided)"
    )
    include_hotspots: bool = Field(
        default=True,
        description="Include security hotspots in results"
    )


class SonarQubeCredentialsRequest(BaseModel):
    """SonarQube/SonarCloud credentials validation request."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "token": "squ_xxxxx",
                    "organization": "my-org",
                    "endpoint": "https://sonarcloud.io"
                }
            ]
        }
    )

    token: str = Field(..., description="SonarQube/SonarCloud authentication token")
    organization: str | None = Field(
        default=None,
        description="SonarCloud organization key (required for SonarCloud)"
    )
    endpoint: str | None = Field(
        default=None,
        description="SonarQube/SonarCloud endpoint URL (defaults to sonarcloud.io)"
    )


class SonarQubeCredentialsResponse(BaseModel):
    """SonarQube/SonarCloud credentials validation response."""

    valid: bool = Field(..., description="Whether credentials are valid")
    user: str | None = Field(default=None, description="Username if valid")
    name: str | None = Field(default=None, description="Full name if valid")
    email: str | None = Field(default=None, description="Email if valid")
    error: str | None = Field(default=None, description="Error message if invalid")


class SonarQubeProjectsResponse(BaseModel):
    """SonarQube/SonarCloud projects list response."""

    status: str = Field(..., description="Request status: success or error")
    count: int = Field(default=0, description="Number of projects found")
    projects: list[dict] = Field(default=[], description="List of projects")
    error: str | None = Field(default=None, description="Error message if failed")


class CodeScanResponse(BaseModel):
    """Static code analysis scan response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "success",
                    "target": "https://github.com/owner/repository",
                    "project_key": "owner_repository",
                    "summary": {
                        "total_issues": 42,
                        "vulnerabilities": 5,
                        "bugs": 12,
                        "code_smells": 25,
                        "security_hotspots": 3
                    },
                    "vulnerabilities": [],
                    "bugs": [],
                    "code_smells": []
                }
            ]
        }
    )

    status: str = Field(..., description="Scan status: success or error")
    target: str = Field(..., description="Target that was scanned")
    project_key: str | None = Field(default=None, description="SonarQube project key")
    summary: dict | None = Field(default=None, description="Summary of issues by type and severity")
    vulnerabilities: list[dict] = Field(default=[], description="List of security vulnerabilities")
    bugs: list[dict] = Field(default=[], description="List of bugs")
    code_smells: list[dict] = Field(default=[], description="List of code smells (limited)")
    security_hotspots: list[dict] = Field(default=[], description="List of security hotspots")
    error: str | None = Field(default=None, description="Error message if scan failed")
