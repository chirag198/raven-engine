"""Request and response models for scanner APIs."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class NmapScanType(str, Enum):
    """Nmap (system) scan types shown in Swagger/OpenAPI."""

    SYSTEM_QUICK = "system-quick"
    SYSTEM_FULL = "system-full"
    SYSTEM_VULN = "system-vuln"

    def __str__(self) -> str:
        return self.value


# Keep Literal for type hints where needed
NmapScanTypeLiteral = Literal["system-quick", "system-full", "system-vuln"]
NMAP_SCAN_TYPE_DESCRIPTION = (
    "Nmap scan variant: system-quick (fast port discovery), "
    "system-full (comprehensive scan), system-vuln (vulnerability/script scan)."
)


class ScanRequest(BaseModel):
    """Request for a system (nmap) scan."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "target": "192.168.1.100",
                    "scan_type": "system-quick",
                    "scan_id": "SCAN-2024-001",
                },
                {
                    "target": "target-machine",
                    "scan_type": "system-full",
                },
                {
                    "target": "raven-target",
                    "scan_type": "system-vuln",
                },
            ]
        }
    )

    target: str = Field(..., description="Target IP, hostname, or container name (e.g. raven-target)")
    scan_type: NmapScanType = Field(
        default=NmapScanType.SYSTEM_FULL,
        description=NMAP_SCAN_TYPE_DESCRIPTION,
    )
    scan_id: str | None = Field(
        default=None,
        description="Unique scan ID. Optional in demo mode (DEV_MODE=true); required in production. Must not reuse an existing scan_id.",
    )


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

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "target": "raven-target",
                    "vulnerability_context": {"vulnerabilities": [], "results": {}},
                    "user_consent_to_execute": False,
                },
                {
                    "target": "raven-target",
                    "scan_id": "scan-uuid-from-completed-scan",
                    "user_consent_to_execute": True,
                    "allow_dangerous_actions": False,
                },
            ]
        }
    )

    target: str = Field(..., description="Target container name or hostname (e.g. raven-target)")
    vulnerability_context: dict | None = Field(default=None, description="Vulnerabilities and nmap results; if omitted, scan_id can be used to load")
    scan_id: str | None = Field(default=None, description="Optional scan ID to load vulnerability_context from job result")
    selected_issue_ids: list[str] | None = Field(default=None, description="Optional list of issue IDs to mitigate; if omitted, all are considered")
    selected_vulnerabilities: list[dict] | None = Field(default=None, description="Optional list of selected vulnerability dicts")
    user_consent_to_execute: bool = Field(default=False, description="If True, run remediation commands on target; if False, dry run (run and return output with disclaimer)")
    allow_dangerous_actions: bool = Field(default=False, description="If True, allow commands that may disable firewall or modify OS files; requires explicit user confirmation")


class SystemRollbackRequest(BaseModel):
    """Request to run rollback for a previous system mitigation execution."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "target": "raven-target",
                    "commands": [
                        {"rollback_cmd": "ufw enable", "original_cmd": "ufw disable"},
                    ],
                    "allow_dangerous_actions": False,
                },
            ]
        }
    )

    target: str = Field(..., description="Target container name (e.g. raven-target)")
    commands: list[dict] = Field(..., description="List of command dicts with rollback_cmd (e.g. from previous mitigation response commands_executed)")
    allow_dangerous_actions: bool = Field(default=False, description="Allow dangerous rollback commands if needed")


# ============================================================================
# CodeQL Code Scan Models (Scanner Service)
# ============================================================================

class CodeQLScanRequest(BaseModel):
    """Request for code (CodeQL) scan via Scanner Service."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"source_path": "/app/input/code", "language": "python"},
                {"source_path": "/app/input/myapp", "language": "javascript"},
            ]
        }
    )

    source_path: str = Field(..., description="Path to source code root (directory)")
    language: str = Field(default="python", description="Primary language for CodeQL (python, javascript, etc.)")


# ============================================================================
# SonarQube/SonarCloud Code Scan Models
# ============================================================================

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


class SonarQubeScanRequest(BaseModel):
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


class SonarQubeScanResponse(BaseModel):
    """Static code analysis scan response from SonarQube/SonarCloud."""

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


# ============================================================================
# API Scan Models
# ============================================================================

class APIScanRequest(BaseModel):
    """Request for API vulnerability scan."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"target": "http://api:8080", "openapi_spec_url": None},
                {"target": "https://api.example.com", "openapi_spec_url": "https://api.example.com/openapi.json"},
            ]
        }
    )

    target: str = Field(..., description="API base URL (e.g. http://api:8080)")
    openapi_spec_url: str | None = Field(default=None, description="Optional OpenAPI spec URL to discover endpoints")


# ============================================================================
# AI Readiness Models
# ============================================================================

class AIReadinessResponse(BaseModel):
    """AI system readiness check response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ready": True,
                    "provider": "ollama",
                    "model": "mistral",
                    "message": "AI system is ready using OllamaLLM",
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


# ============================================================================
# Job Listing Models
# ============================================================================

class ScanSummaryItem(BaseModel):
    """Single scan job summary for list endpoint."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "status": "completed",
                    "target": "raven-target",
                    "scan_type": "system-full",
                    "created_at": "2024-01-15T10:00:00",
                    "started_at": "2024-01-15T10:00:01",
                    "completed_at": "2024-01-15T10:02:00",
                    "error": None,
                }
            ]
        }
    )

    job_id: str = Field(..., description="Scan ID (job_id)")
    status: str = Field(..., description="queued | processing | completed | failed")
    target: str = Field(..., description="Scan target")
    scan_type: str | None = Field(default=None, description="Nmap scan type if applicable")
    created_at: str | None = Field(default=None, description="Creation timestamp")
    started_at: str | None = Field(default=None, description="Start timestamp")
    completed_at: str | None = Field(default=None, description="Completion timestamp")
    error: str | None = Field(default=None, description="Error message if failed")


class ScanListResponse(BaseModel):
    """Response for GET /api/scans."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"scans": [], "total": 0}]
        }
    )

    scans: list[ScanSummaryItem] = Field(..., description="List of scans with status")
    total: int = Field(..., description="Total number of scans")


class MitigationSummaryItem(BaseModel):
    """Single mitigation job summary for list endpoint."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "job_id": "m-uuid-1234",
                    "status": "completed",
                    "source_code_path": "/app/input/code",
                    "sarif_report_path": "/app/input/report.sarif",
                    "created_at": "2024-01-15T10:00:00",
                    "progress": 100,
                    "error": None,
                }
            ]
        }
    )

    job_id: str = Field(..., description="Mitigation job ID (workflow_id)")
    status: str = Field(..., description="queued | running | completed | failed")
    source_code_path: str | None = Field(default=None, description="Source path")
    sarif_report_path: str | None = Field(default=None, description="SARIF report path")
    created_at: str | None = Field(default=None, description="Creation timestamp")
    progress: int = Field(default=0, description="Progress 0-100")
    error: str | None = Field(default=None, description="Error message if failed")


class MitigationListResponse(BaseModel):
    """Response for GET /api/mitigations."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"mitigations": [], "total": 0}]
        }
    )

    mitigations: list[MitigationSummaryItem] = Field(..., description="List of mitigations with status")
    total: int = Field(..., description="Total number of mitigations")
