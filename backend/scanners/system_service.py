from typing import Any
from scanners.base import BaseScanner
from system_scanners.scanner import run_nmap_scan
import logging
from pinger.nmap_result_transformer import transform_nmap_xml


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
            raw_xml = run_nmap_scan(target, scan_type)

            # STEP 6 HAPPENS HERE
            formatted_results = transform_nmap_xml(
                xml_output=raw_xml,
                target=target
            )

            return {
                "status": "success",
                "target": target,
                "results": formatted_results
            }

        except Exception as e:
            logger.exception("System scan error")
            return {
                "status": "error",
                "target": target,
                "results": str(e)
            }
