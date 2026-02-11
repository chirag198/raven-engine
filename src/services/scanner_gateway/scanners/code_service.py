"""SonarQube/SonarCloud Code Scanner Service.

Provides static code analysis via SonarQube/SonarCloud API integration.
Supports both SonarCloud (cloud-based) and self-hosted SonarQube instances.

Features:
- Project creation and import from GitHub
- Issue fetching (vulnerabilities, bugs, code smells)
- SARIF format conversion for standardized output
- Support for multiple languages (Python, Java, JavaScript, TypeScript, etc.)
"""

import logging
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

import requests

from settings import Settings
from src.services.scanner_gateway.scanners.base import BaseScanner

logger = logging.getLogger(__name__)


class SonarQubeClient:
    """HTTP client for SonarQube/SonarCloud API.

    Handles authentication and API requests to SonarQube/SonarCloud.
    """

    def __init__(
        self,
        endpoint: str = None,
        token: str = None,
        organization: str = None,
    ):
        """Initialize SonarQube client.

        Args:
            endpoint: SonarQube/SonarCloud API endpoint
            token: Authentication token
            organization: Organization key (required for SonarCloud)
        """
        config = Settings()

        self.endpoint = (endpoint or config.tools.sonarqube_endpoint).rstrip("/")
        self.token = token or config.tools.sonarqube_token
        self.organization = organization or config.tools.sonarqube_organization

        # Determine if this is SonarCloud or self-hosted
        self.is_sonarcloud = "sonarcloud.io" in self.endpoint

        # Session for connection pooling
        self.session = requests.Session()
        if self.token:
            # SonarQube uses token as username with empty password
            self.session.auth = (self.token, "")

    def _request(self, method: str, path: str, **kwargs) -> dict:
        """Make authenticated API request.

        Args:
            method: HTTP method (GET, POST, etc.)
            path: API path (e.g., "/api/issues/search")
            **kwargs: Additional request arguments

        Returns:
            JSON response as dictionary
        """
        url = f"{self.endpoint}{path}"

        try:
            response = self.session.request(method, url, timeout=60, **kwargs)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            logger.error(f"SonarQube API error: {e.response.status_code} - {e.response.text}")
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"SonarQube connection error: {e}")
            raise

    def get_projects(self, query: str = None) -> list[dict]:
        """List projects in organization.

        Args:
            query: Optional search query

        Returns:
            List of project dictionaries
        """
        params = {"ps": 100}  # Page size
        if self.organization:
            params["organization"] = self.organization
        if query:
            params["q"] = query

        response = self._request("GET", "/api/projects/search", params=params)
        return response.get("components", [])

    def get_project(self, project_key: str) -> dict | None:
        """Get single project by key.

        Args:
            project_key: Project key/ID

        Returns:
            Project dictionary or None if not found
        """
        params = {"project": project_key}
        if self.organization:
            params["organization"] = self.organization

        try:
            response = self._request("GET", "/api/project_analyses/search", params=params)
            analyses = response.get("analyses", [])
            if analyses:
                return {"key": project_key, "lastAnalysis": analyses[0]}
            return {"key": project_key, "lastAnalysis": None}
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                return None
            raise

    def get_issues(
        self,
        project_key: str,
        types: list[str] = None,
        severities: list[str] = None,
        statuses: list[str] = None,
    ) -> list[dict]:
        """Fetch issues for a project.

        Args:
            project_key: Project key
            types: Issue types (VULNERABILITY, BUG, CODE_SMELL, SECURITY_HOTSPOT)
            severities: Severity levels (BLOCKER, CRITICAL, MAJOR, MINOR, INFO)
            statuses: Issue statuses (OPEN, CONFIRMED, REOPENED, RESOLVED, CLOSED)

        Returns:
            List of issue dictionaries
        """
        params = {
            "componentKeys": project_key,
            "ps": 500,  # Page size (max)
        }

        if self.organization:
            params["organization"] = self.organization
        if types:
            params["types"] = ",".join(types)
        if severities:
            params["severities"] = ",".join(severities)
        if statuses:
            params["statuses"] = ",".join(statuses)

        all_issues = []
        page = 1

        while True:
            params["p"] = page
            response = self._request("GET", "/api/issues/search", params=params)

            issues = response.get("issues", [])
            all_issues.extend(issues)

            total = response.get("total", 0)
            if len(all_issues) >= total or not issues:
                break
            page += 1

            # Safety limit to prevent infinite loops
            if page > 100:
                logger.warning("Reached maximum page limit for issues")
                break

        return all_issues

    def get_security_hotspots(self, project_key: str) -> list[dict]:
        """Fetch security hotspots for a project.

        Args:
            project_key: Project key

        Returns:
            List of security hotspot dictionaries
        """
        params = {
            "projectKey": project_key,
            "ps": 500,
        }

        if self.organization:
            params["organization"] = self.organization

        try:
            response = self._request("GET", "/api/hotspots/search", params=params)
            return response.get("hotspots", [])
        except requests.exceptions.HTTPError:
            # Hotspots API may not be available in all versions
            logger.warning("Security hotspots API not available")
            return []

    def create_project(self, project_key: str, name: str) -> dict:
        """Create a new project.

        Args:
            project_key: Unique project key
            name: Display name

        Returns:
            Created project dictionary
        """
        params = {
            "project": project_key,
            "name": name,
        }

        if self.organization:
            params["organization"] = self.organization

        response = self._request("POST", "/api/projects/create", params=params)
        return response.get("project", {})

    def validate_credentials(self) -> dict:
        """Validate API credentials.

        Returns:
            Dictionary with validation status and user info
        """
        try:
            response = self._request("GET", "/api/authentication/validate")
            if response.get("valid"):
                # Get user info
                user_response = self._request("GET", "/api/users/current")
                return {
                    "valid": True,
                    "user": user_response.get("login"),
                    "name": user_response.get("name"),
                    "email": user_response.get("email"),
                }
            return {"valid": False, "error": "Invalid credentials"}
        except Exception as e:
            return {"valid": False, "error": str(e)}


class CodeScannerService(BaseScanner):
    """Code scanner service using SonarQube/SonarCloud.

    Provides static code analysis by:
    1. Connecting to SonarQube/SonarCloud API
    2. Fetching existing analysis results (issues, vulnerabilities)
    3. Converting to standardized SARIF format

    For new projects, analysis must be triggered via CI/CD integration
    or sonar-scanner CLI. This service fetches results after analysis.
    """

    def __init__(self):
        """Initialize code scanner with default configuration."""
        config = Settings()
        self.enabled = config.tools.sonarqube_enabled
        self.default_client = SonarQubeClient() if self.enabled else None

    def scan(
        self,
        target: str,
        project_key: str = None,
        token: str = None,
        organization: str = None,
        endpoint: str = None,
        include_hotspots: bool = True,
        **kwargs,
    ) -> dict[str, Any]:
        """Execute code scan via SonarQube/SonarCloud.

        Args:
            target: GitHub repo URL or project identifier
            project_key: SonarQube project key (derived from target if not provided)
            token: SonarQube token (uses config default if not provided)
            organization: SonarCloud organization (uses config default if not provided)
            endpoint: SonarQube endpoint (uses config default if not provided)
            include_hotspots: Include security hotspots in results
            **kwargs: Additional scan parameters

        Returns:
            Scan results dictionary with issues in SARIF-compatible format
        """
        logger.info(f"CodeScannerService: analyzing {target}")

        # Create client with provided or default credentials
        try:
            client = SonarQubeClient(
                endpoint=endpoint,
                token=token,
                organization=organization,
            )
        except Exception as e:
            return self._error_response(target, f"Failed to initialize client: {e}")

        # Validate credentials first
        validation = client.validate_credentials()
        if not validation.get("valid"):
            return self._error_response(
                target,
                f"Invalid credentials: {validation.get('error', 'Unknown error')}"
            )

        # Derive project key from target if not provided
        if not project_key:
            project_key = self._derive_project_key(target)

        logger.info(f"Fetching issues for project: {project_key}")

        try:
            # Fetch all relevant issues
            issues = client.get_issues(
                project_key=project_key,
                types=["VULNERABILITY", "BUG", "CODE_SMELL"],
                statuses=["OPEN", "CONFIRMED", "REOPENED"],
            )

            # Fetch security hotspots if requested
            hotspots = []
            if include_hotspots:
                hotspots = client.get_security_hotspots(project_key)

            # Get project info
            project_info = client.get_project(project_key)

            # Convert to standardized format
            results = self._format_results(
                target=target,
                project_key=project_key,
                issues=issues,
                hotspots=hotspots,
                project_info=project_info,
            )

            return results

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                return self._error_response(
                    target,
                    f"Project '{project_key}' not found. Ensure the project exists and has been analyzed."
                )
            return self._error_response(target, f"API error: {e}")
        except Exception as e:
            logger.exception("Code scan error")
            return self._error_response(target, str(e))

    def _derive_project_key(self, target: str) -> str:
        """Derive project key from target URL or identifier.

        Args:
            target: GitHub URL or identifier

        Returns:
            Project key string
        """
        # If it's a GitHub URL, extract owner/repo
        if "github.com" in target:
            parsed = urlparse(target)
            path = parsed.path.strip("/")
            # Remove .git suffix if present
            if path.endswith(".git"):
                path = path[:-4]
            # Convert to project key format (owner_repo)
            return path.replace("/", "_")

        # Otherwise, use as-is (already a project key)
        return target

    def _format_results(
        self,
        target: str,
        project_key: str,
        issues: list[dict],
        hotspots: list[dict],
        project_info: dict | None,
    ) -> dict[str, Any]:
        """Format scan results in standardized structure.

        Args:
            target: Original target
            project_key: SonarQube project key
            issues: List of issues from API
            hotspots: List of security hotspots
            project_info: Project metadata

        Returns:
            Formatted results dictionary
        """
        # Categorize issues by type
        vulnerabilities = [i for i in issues if i.get("type") == "VULNERABILITY"]
        bugs = [i for i in issues if i.get("type") == "BUG"]
        code_smells = [i for i in issues if i.get("type") == "CODE_SMELL"]

        # Count by severity
        severity_counts = {
            "BLOCKER": 0,
            "CRITICAL": 0,
            "MAJOR": 0,
            "MINOR": 0,
            "INFO": 0,
        }
        for issue in issues:
            severity = issue.get("severity", "INFO")
            severity_counts[severity] = severity_counts.get(severity, 0) + 1

        # Convert to SARIF-compatible format
        sarif_results = self._convert_to_sarif(issues, hotspots)

        return {
            "status": "success",
            "target": target,
            "project_key": project_key,
            "scan_time": datetime.utcnow().isoformat(),
            "summary": {
                "total_issues": len(issues),
                "vulnerabilities": len(vulnerabilities),
                "bugs": len(bugs),
                "code_smells": len(code_smells),
                "security_hotspots": len(hotspots),
                "by_severity": severity_counts,
            },
            "vulnerabilities": [self._format_issue(i) for i in vulnerabilities],
            "bugs": [self._format_issue(i) for i in bugs],
            "code_smells": [self._format_issue(i) for i in code_smells[:50]],  # Limit code smells
            "security_hotspots": [self._format_hotspot(h) for h in hotspots],
            "sarif": sarif_results,
            "project_info": {
                "key": project_key,
                "last_analysis": project_info.get("lastAnalysis") if project_info else None,
            },
        }

    def _format_issue(self, issue: dict) -> dict:
        """Format single issue for output.

        Args:
            issue: Raw issue from API

        Returns:
            Formatted issue dictionary
        """
        return {
            "key": issue.get("key"),
            "rule": issue.get("rule"),
            "severity": issue.get("severity"),
            "type": issue.get("type"),
            "message": issue.get("message"),
            "component": issue.get("component"),
            "line": issue.get("line"),
            "effort": issue.get("effort"),
            "debt": issue.get("debt"),
            "tags": issue.get("tags", []),
            "creation_date": issue.get("creationDate"),
        }

    def _format_hotspot(self, hotspot: dict) -> dict:
        """Format security hotspot for output.

        Args:
            hotspot: Raw hotspot from API

        Returns:
            Formatted hotspot dictionary
        """
        return {
            "key": hotspot.get("key"),
            "rule": hotspot.get("securityCategory"),
            "vulnerability_probability": hotspot.get("vulnerabilityProbability"),
            "message": hotspot.get("message"),
            "component": hotspot.get("component"),
            "line": hotspot.get("line"),
            "status": hotspot.get("status"),
        }

    def _convert_to_sarif(
        self,
        issues: list[dict],
        hotspots: list[dict],
    ) -> dict:
        """Convert SonarQube issues to SARIF format.

        SARIF (Static Analysis Results Interchange Format) is a standard
        format for static analysis tools output.

        Args:
            issues: List of issues
            hotspots: List of security hotspots

        Returns:
            SARIF-formatted dictionary
        """
        # Map SonarQube severity to SARIF level
        severity_map = {
            "BLOCKER": "error",
            "CRITICAL": "error",
            "MAJOR": "warning",
            "MINOR": "note",
            "INFO": "note",
        }

        sarif_results = []

        for issue in issues:
            sarif_result = {
                "ruleId": issue.get("rule", "unknown"),
                "level": severity_map.get(issue.get("severity", "INFO"), "note"),
                "message": {
                    "text": issue.get("message", "No message"),
                },
                "locations": [],
            }

            # Add location if available
            if issue.get("component"):
                location = {
                    "physicalLocation": {
                        "artifactLocation": {
                            "uri": issue.get("component", "").split(":")[-1],
                        },
                    },
                }
                if issue.get("line"):
                    location["physicalLocation"]["region"] = {
                        "startLine": issue.get("line"),
                    }
                sarif_result["locations"].append(location)

            sarif_results.append(sarif_result)

        # Add hotspots as results
        for hotspot in hotspots:
            sarif_result = {
                "ruleId": f"security-hotspot:{hotspot.get('securityCategory', 'unknown')}",
                "level": "warning",
                "message": {
                    "text": hotspot.get("message", "Security hotspot"),
                },
                "locations": [],
            }

            if hotspot.get("component"):
                location = {
                    "physicalLocation": {
                        "artifactLocation": {
                            "uri": hotspot.get("component", "").split(":")[-1],
                        },
                    },
                }
                if hotspot.get("line"):
                    location["physicalLocation"]["region"] = {
                        "startLine": hotspot.get("line"),
                    }
                sarif_result["locations"].append(location)

            sarif_results.append(sarif_result)

        return {
            "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
            "version": "2.1.0",
            "runs": [
                {
                    "tool": {
                        "driver": {
                            "name": "SonarQube",
                            "informationUri": "https://sonarqube.org",
                        },
                    },
                    "results": sarif_results,
                },
            ],
        }

    def _error_response(self, target: str, error: str) -> dict[str, Any]:
        """Create error response.

        Args:
            target: Original target
            error: Error message

        Returns:
            Error response dictionary
        """
        return {
            "status": "error",
            "target": target,
            "error": error,
            "vulnerabilities": [],
            "scan_time": datetime.utcnow().isoformat(),
        }

    def validate_credentials(
        self,
        token: str,
        organization: str = None,
        endpoint: str = None,
    ) -> dict[str, Any]:
        """Validate SonarQube credentials.

        Args:
            token: SonarQube token
            organization: SonarCloud organization
            endpoint: SonarQube endpoint

        Returns:
            Validation result dictionary
        """
        try:
            client = SonarQubeClient(
                endpoint=endpoint,
                token=token,
                organization=organization,
            )
            return client.validate_credentials()
        except Exception as e:
            return {"valid": False, "error": str(e)}

    def list_projects(
        self,
        token: str = None,
        organization: str = None,
        endpoint: str = None,
    ) -> dict[str, Any]:
        """List available projects.

        Args:
            token: SonarQube token
            organization: SonarCloud organization
            endpoint: SonarQube endpoint

        Returns:
            Dictionary with projects list
        """
        try:
            client = SonarQubeClient(
                endpoint=endpoint,
                token=token,
                organization=organization,
            )
            projects = client.get_projects()
            return {
                "status": "success",
                "count": len(projects),
                "projects": [
                    {
                        "key": p.get("key"),
                        "name": p.get("name"),
                        "qualifier": p.get("qualifier"),
                        "visibility": p.get("visibility"),
                    }
                    for p in projects
                ],
            }
        except Exception as e:
            return {"status": "error", "error": str(e), "projects": []}
