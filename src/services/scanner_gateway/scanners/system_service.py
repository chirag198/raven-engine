import logging
from typing import Any

from src.infra.pinger.nmap_result_transformer import transform_nmap_xml
from src.services.scanner_gateway.scanners.base import BaseScanner
from src.services.scanner_gateway.scanners.system_scanners.scanner import run_nmap_scan

logger = logging.getLogger(__name__)


class SystemScannerService(BaseScanner):
    """High-level service for system (network/host) scanning."""

    def scan(self, target: str, scan_type: str = "system-full") -> Any:
        logger.info("SystemScannerService: scanning %s (%s)", target, scan_type)

        try:
            # Always run full scan for system-full
            raw_xml = run_nmap_scan(target, "full")

            # ✅ STEP 6 (THIS IS CORRECT)
            final_results = transform_nmap_xml(xml_output=raw_xml, target=target)

            # ✅ RETURN AS-IS (NO WRAPPING)
            return final_results

        except Exception as e:
            logger.exception("System scan error")
            return {
                "status": "error",
                "error": str(e),
                "target": target,
                "scanType": scan_type,
            }
