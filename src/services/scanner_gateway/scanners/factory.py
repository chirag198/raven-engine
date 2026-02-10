from src.services.scanner_gateway.scanners.api_scanner import APIVulnerabilityScanner
from src.services.scanner_gateway.scanners.code_service import CodeScannerService
from src.services.scanner_gateway.scanners.system_service import SystemScannerService
from src.services.scanner_gateway.scanners.web_service import WebScannerService


class ScannerFactory:
    @staticmethod
    def get_service(kind: str):
        kind = kind.lower()
        if kind in ("system", "system-quick", "system-full", "system-vuln"):
            return SystemScannerService()
        if kind == "web":
            return WebScannerService()
        if kind == "code":
            return CodeScannerService()
        if kind in ("api", "api-vuln"):
            return APIVulnerabilityScanner()
        raise ValueError(f"Unknown scanner kind: {kind}")
