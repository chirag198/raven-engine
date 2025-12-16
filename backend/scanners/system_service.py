from typing import Any
from scanners.base import BaseScanner
from system_scanners.scanner import run_nmap_scan
import logging


logger = logging.getLogger(__name__)




class SystemScannerService(BaseScanner):
    """High-level service for system (network/host) scanning.


    Available scan_type values (string):
    - "quick" : quick/top-ports scan
    - "full" : full portspace (-p-)
    - "vuln" : version + default scripts (-sV -sC)


    The service normalizes results into a dict with keys:
    - status: "success" / "error"
    - target
    - results: raw nmap output (string) or error message
    """


    def scan(self, target: str, scan_type: str = "quick") -> Any:
        logger.info(f"SystemScannerService: scanning {target} (type={scan_type})")


        try:
            raw = run_nmap_scan(target, scan_type)
            return {
            "status": "success",
            "target": target,
            "results": raw
            }
        except Exception as e:
            logger.exception("System scan error")
            return {
            "status": "error",
            "target": target,
            "results": str(e)
            }