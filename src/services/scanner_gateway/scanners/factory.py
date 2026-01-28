from scanners.code_service import CodeScannerService
from scanners.system_service import SystemScannerService
from scanners.web_service import WebScannerService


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
        raise ValueError(f"Unknown scanner kind: {kind}")
