import logging
import os
from typing import Any

import requests

from settings import Settings
from src.infra.pinger.nmap_result_transformer import transform_nmap_xml
from src.services.scanner_gateway.scanners.base import BaseScanner

logger = logging.getLogger(__name__)
config = Settings()


class SystemScannerService(BaseScanner):
    """High-level service for system (network/host) scanning.
    
    Uses remote Scanner Service container via HTTP API.
    Connects to scanner-service:8100 on internal docker network.
    """
    
    # Scanner service endpoint - set to localhost for testing, scanner-service for docker
    SCANNER_SERVICE_URL = os.getenv(
        "SCANNER_SERVICE_URL",
        "http://scanner-service:8100"  # Docker network
    )

    def scan(self, target: str, scan_type: str = "system-full") -> Any:
        """Execute system scan via remote Scanner Service.
        
        Args:
            target: Target IP, hostname, or network range
            scan_type: Scan type (quick, full, vuln)
            
        Returns:
            Scan results as dictionary
        """
        logger.info("SystemScannerService: scanning %s (%s)", target, scan_type)

        try:
            # Map scan_type to nmap variant (quick, full, vuln); default to full for unknown
            _st = scan_type.lower()
            if "quick" in _st:
                nmap_type = "quick"
            elif "vuln" in _st:
                nmap_type = "vuln"
            elif "full" in _st:
                nmap_type = "full"
            else:
                nmap_type = "full"
            
            # Call remote scanner service
            logger.debug(f"Calling scanner service: {self.SCANNER_SERVICE_URL}/scan/nmap")
            
            response = requests.post(
                f"{self.SCANNER_SERVICE_URL}/scan/nmap",
                json={"target": target, "scan_type": nmap_type},
                timeout=config.timeouts.system_scan_timeout,
            )
            
            response.raise_for_status()
            scan_result = response.json()
            
            # Extract XML output from scanner service response
            raw_xml = scan_result.get("output", "")
            
            # Transform nmap XML to vulnerability report
            final_results = transform_nmap_xml(xml_output=raw_xml, target=target)
            
            return final_results

        except requests.exceptions.ConnectionError as e:
            logger.error(f"Cannot connect to scanner service at {self.SCANNER_SERVICE_URL}: {e}")
            return {
                "status": "error",
                "error": f"Scanner service unavailable: {str(e)}",
                "message": "Ensure scanner-service is running in docker and accessible",
                "target": target,
                "scanType": scan_type,
            }
        except requests.exceptions.Timeout:
            logger.error(f"Scanner service request timeout after {config.timeouts.system_scan_timeout}s")
            return {
                "status": "error",
                "error": f"Scan timeout after {config.timeouts.system_scan_timeout} seconds",
                "target": target,
                "scanType": scan_type,
            }
        except requests.exceptions.HTTPError as e:
            logger.error(f"Scanner service error: {e.response.status_code}")
            return {
                "status": "error",
                "error": f"Scanner service error: {str(e)}",
                "target": target,
                "scanType": scan_type,
            }
        except Exception as e:
            logger.exception("System scan error")
            return {
                "status": "error",
                "error": str(e),
                "target": target,
                "scanType": scan_type,
            }
