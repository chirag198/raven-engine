"""Service abstraction layer for scanning operations.

This module provides a clean interface between the API and the underlying
scanner implementations, decoupling them from direct factory access.
"""

import logging
from typing import Any

from src.services.scanner_gateway.scanners.factory import ScannerFactory
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ScanService:
    """Service abstraction for scanning operations.

    Provides a high-level interface to the scanning subsystem, handling
    scanner initialization, validation, and error handling.

    This class acts as a gateway between API endpoints and scanner
    implementations, allowing scanners to be swapped or modified without
    affecting the API layer.
    """

    # Supported scan types
    SYSTEM_SCANS = ("system", "system-quick", "system-full", "system-vuln")
    WEB_SCANS = ("web",)
    CODE_SCANS = ("code", "codeql")
    SONARQUBE_SCANS = ("sonarqube", "sonarcloud")
    API_SCANS = ("api", "api-vuln")
    ALL_SCAN_TYPES = SYSTEM_SCANS + WEB_SCANS + CODE_SCANS + SONARQUBE_SCANS + API_SCANS

    @classmethod
    def is_valid_scan_type(cls, scan_type: str) -> bool:
        """Check if a scan type is supported.

        Args:
            scan_type: The scan type to validate.

        Returns:
            True if the scan type is supported, False otherwise.
        """
        return scan_type.lower() in cls.ALL_SCAN_TYPES

    @classmethod
    def execute_scan(
        cls,
        category: str,
        target: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute a scan operation.

        Args:
            category: Category of scan (system, web, code, etc.).
            target: Target to scan (URL, IP, file path, etc.).
            **kwargs: Additional scanner-specific options (e.g., scan_type variant).

        Returns:
            Scan results as a dictionary.

        Raises:
            ValueError: If category is not supported.
            Exception: If scan execution fails (from scanner).

        Example:
            result = ScanService.execute_scan(
                category="web",
                target="http://example.com"
            )
        """
        logger.info(f"Executing {category} scan on {target}")

        # Validate scan type
        if not cls.is_valid_scan_type(category):
            logger.error(f"Invalid scan type: {category}")
            raise ValueError(
                f"Invalid scan type: {category}. "
                f"Supported types: {', '.join(cls.ALL_SCAN_TYPES)}"
            )

        # Get scanner and execute
        try:
            scanner = ScannerFactory.get_service(category)
            logger.debug(f"Using scanner: {scanner.__class__.__name__}")
            result = scanner.scan(target=target, **kwargs)
            logger.info(f"✅ {category} scan completed successfully")
            return result
        except Exception as e:
            logger.error(f"❌ {category} scan failed: {e}", exc_info=True)
            raise

    @classmethod
    def execute_system_scan(
        cls,
        target: str,
        variant: str = "system-quick",
    ) -> dict[str, Any]:
        """Execute a system/network scan.

        Args:
            target: Target IP, hostname, or network range.
            variant: System scan variant (quick, full, vuln).

        Returns:
            System scan results.

        Raises:
            Exception: If scan fails.
        """
        return cls.execute_scan("system", target, scan_type=variant)

    @classmethod
    def execute_web_scan(
        cls,
        target: str,
    ) -> dict[str, Any]:
        """Execute a web vulnerability scan.

        Args:
            target: Target URL to scan.

        Returns:
            Web scan results with vulnerabilities.

        Raises:
            Exception: If scan fails.
        """
        return cls.execute_scan("web", target)

    @classmethod
    def execute_code_scan(
        cls,
        target: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute a static code analysis scan.

        Args:
            target: File path or repository to analyze.
            **kwargs: Additional analysis options.

        Returns:
            Code analysis results.

        Raises:
            Exception: If scan fails.
        """
        return cls.execute_scan("code", target, **kwargs)

    @classmethod
    def execute_api_scan(
        cls,
        target: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute API vulnerability scan (over-exposure, IDOR).

        Args:
            target: API base URL.
            **kwargs: openapi_spec_url, auth_headers, timeout.

        Returns:
            API scan results with vulnerabilities.
        """
        return cls.execute_scan("api", target, **kwargs)

    @classmethod
    def execute_sonarqube_scan(
        cls,
        target: str,
        project_key: str = None,
        token: str = None,
        organization: str = None,
        endpoint: str = None,
        include_hotspots: bool = True,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute SonarQube/SonarCloud code analysis.

        This method fetches existing analysis results from SonarQube/SonarCloud.
        The project must already be analyzed in SonarCloud.

        Args:
            target: GitHub repo URL or project identifier.
            project_key: SonarQube project key (derived from target if not provided).
            token: SonarQube token (uses config default if not provided).
            organization: SonarCloud organization (uses config default if not provided).
            endpoint: SonarQube endpoint (uses config default if not provided).
            include_hotspots: Include security hotspots in results.
            **kwargs: Additional analysis options.

        Returns:
            SonarQube analysis results with issues.

        Raises:
            Exception: If scan fails.
        """
        logger.info(f"Executing SonarQube scan on {target}")

        try:
            scanner = ScannerFactory.get_service("sonarqube")
            logger.debug(f"Using scanner: {scanner.__class__.__name__}")
            result = scanner.scan(
                target=target,
                project_key=project_key,
                token=token,
                organization=organization,
                endpoint=endpoint,
                include_hotspots=include_hotspots,
                **kwargs,
            )
            logger.info("SonarQube scan completed successfully")
            return result
        except Exception as e:
            logger.error(f"SonarQube scan failed: {e}", exc_info=True)
            raise
