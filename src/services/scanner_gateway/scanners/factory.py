"""Scanner Factory for dynamic scanner selection.

Factory pattern implementation for creating scanner instances
based on scan type. Supports system, web, and code scanning.
"""

from src.services.scanner_gateway.scanners.code_service import CodeScannerService
from src.services.scanner_gateway.scanners.system_service import SystemScannerService
from src.services.scanner_gateway.scanners.web_service import WebScannerService


class ScannerFactory:
    """Factory for creating scanner instances based on scan type.

    Supports three main scanner categories:
    - System: Network/host scanning (nmap, port scans)
    - Web: Web application vulnerability scanning (nikto)
    - Code: Static code analysis (SonarQube/SonarCloud)
    """

    @staticmethod
    def get_service(kind: str):
        """Get appropriate scanner service based on scan type.

        Args:
            kind: Scanner type identifier

        Returns:
            Scanner instance

        Raises:
            ValueError: If scanner kind is unknown

        Supported scan types:
            - "system", "system-quick", "system-full", "system-vuln": Network scanning
            - "web": Web vulnerability scanning
            - "code", "sonarqube", "sonarcloud": Static code analysis
        """
        kind = kind.lower()

        # System/Network scanners (nmap-based)
        if kind in ("system", "system-quick", "system-full", "system-vuln"):
            return SystemScannerService()

        # Web application scanner (nikto-based)
        if kind == "web":
            return WebScannerService()

        # Static code analysis (SonarQube/SonarCloud)
        if kind in ("code", "sonarqube", "sonarcloud"):
            return CodeScannerService()

        raise ValueError(f"Unknown scanner kind: {kind}")

    @staticmethod
    def get_supported_types() -> list[str]:
        """Get list of supported scan types.

        Returns:
            List of supported scan type strings
        """
        return [
            "system",
            "system-quick",
            "system-full",
            "system-vuln",
            "web",
            "code",
            "sonarqube",
            "sonarcloud",
        ]
